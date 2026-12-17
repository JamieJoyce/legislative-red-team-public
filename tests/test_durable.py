"""An analysis as a durable job, without a database. M1 steps 1 and 3.

What these hold, in the order the roadmap gives the reasons:

  - a run that stops part way resumes from its checkpoints and never pays twice
    for a call it already made, whether it stopped because the process died or
    because a call failed;
  - a stored result is carried forward only while nothing upstream of it ran
    again, so a retried section still reaches the skeptic;
  - a job is retried automatically, and ends as complete, partial or failed by
    a rule written down once;
  - a finished result becomes rows of the analysis records, with the reader's
    register in its own column and the other left for D105;
  - the live event log is never handed to the database.

The same logic against a real PostgreSQL is tests/store_db_check.py, run by
api/schema/verify_store.sh, which is not part of tools/check.py.
"""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import json
import os
import re
import sys
import threading
import time
import unittest
import uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))
sys.path.insert(0, os.path.join(ROOT, 'tests'))
import analyse  # noqa: E402
import durable  # noqa: E402
import jobs  # noqa: E402
import live  # noqa: E402
import model as model_mod  # noqa: E402
import pipeline  # noqa: E402
from test_live import FINDING, Stub  # noqa: E402

MEASURE = ('SEC. 2. GUIDANCE.\n(a) The Administrator shall issue guidance within 30 days.\n'
           'SEC. 3. REPORTS.\n(a) The Secretary shall report each year.\n'
           'SEC. 4. FUNDS.\n(a) Such sums as may be necessary are authorized.\n')
RUN_ID = '0d9c1f5e-5d7a-4c38-9d2b-7c8b2f6b9a01'
PATTERN = 'shall-may-ambiguity'


class Crash(BaseException):
    """Stands in for the process dying: nothing in the job runner catches it."""


class Counting(Stub):
    """The stub model of test_live, counting every call, with failures on demand.

    `fail(step, unit)` true: the call raises ModelUnavailable, which the
    pipeline records as `no_reply`. `crash(step, unit)` true: it raises Crash,
    which nothing catches, as if the server stopped mid call.
    """

    def __init__(self, fail=None, crash=None):
        self.fail = fail
        self.crash = crash
        self.asked = []
        self.calls = []
        self.lock = threading.Lock()

    def complete(self, request):
        key = (request.step, request.unit)
        with self.lock:
            self.asked.append(key)
        if self.crash and self.crash(*key):
            raise Crash('the server stopped')
        if self.fail and self.fail(*key):
            raise model_mod.ModelUnavailable('no reply this time')
        if request.step == 'P11':
            ids = sorted(set(re.findall(r'P0[46]/[a-z0-9/]+/\d+', request.prompt)))
            reply = json.dumps({'written': [{'id': i, 'text': 'Written for ' + i} for i in ids],
                                'held': []})
        elif request.step == 'P04':
            finding = dict(FINDING, records=[PATTERN])
            reply = json.dumps({'findings': [finding]})
        else:
            reply = Stub.complete(self, request)
        with self.lock:
            self.calls.append({'step': request.step, 'unit': request.unit, 'cost_usd': 0.01})
        return reply

    def spent(self):
        return round(sum(c['cost_usd'] for c in self.calls), 6)


class FakeOps(object):
    """The seven database operations `durable.process` uses, in a dictionary.

    Checkpoint values go through json both ways, as jsonb does, so a value that
    would not survive the database does not survive here either.
    """

    def __init__(self):
        self.saved = {}
        self.stages = []
        self.outcomes = []
        self.running_runs = []
        self.lock = threading.Lock()

    def checkpoints(self, job_id):
        return [(s, u, json.loads(v)) for (j, s, u), v in sorted(self.saved.items())
                if j == job_id]

    def checkpoint(self, job_id, step, unit, value):
        with self.lock:
            self.saved[(job_id, step, unit)] = json.dumps(value)

    def running(self, run_id):
        self.running_runs.append(run_id)

    def stage(self, run_id, step, status, cost):
        with self.lock:
            self.stages.append((step, status, cost))

    def retry(self, job_id, reason, delay):
        self.outcomes.append(('retry', reason, delay))

    def fail(self, job_id, run_id, reason):
        self.outcomes.append(('failed', reason))

    def finish(self, job_id, run_id, outcome, result, rows):
        json.dumps(result, default=str)
        self.outcomes.append((outcome, result, rows))


def job(attempts=1, max_attempts=5, register='plain', budget=None):
    return {'job_id': 'job-1', 'attempts': attempts, 'max_attempts': max_attempts,
            'payload': durable.payload(RUN_ID, MEASURE, register, 'idx-test', budget)}


def clean_run():
    """One whole run, no failures, for comparison."""
    the_model = Counting()
    result = analyse.analyse(MEASURE, the_model, index_version='idx-test')
    return the_model, result


class ACarriedResultIsNotPaidForAgain(unittest.TestCase):
    """pipeline.run's `done` as a mapping: the stored results themselves."""

    def test_every_unit_stored_means_no_call_at_all(self):
        first = Counting()
        stored = {}
        pipeline.run({'measure': MEASURE, 'sections': sections()}, first,
                     on_unit=lambda s, u, r: stored.__setitem__((s, u), r))
        second = Counting()
        report = pipeline.run({'measure': MEASURE, 'sections': sections()}, second,
                              done=stored)
        self.assertEqual(second.asked, [])
        self.assertEqual(len(pipeline.findings_from(report)), 3)

    def test_on_unit_hears_every_unit_that_ran_once(self):
        heard = []
        the_model = Counting()
        pipeline.run({'measure': MEASURE, 'sections': sections()}, the_model,
                     on_unit=lambda s, u, r: heard.append((s, u)))
        self.assertEqual(sorted(heard), sorted(the_model.asked))
        self.assertEqual(len(heard), len(set(heard)))

    def test_on_unit_is_not_told_about_a_carried_unit(self):
        stored = {}
        pipeline.run({'measure': MEASURE, 'sections': sections()}, Counting(),
                     on_unit=lambda s, u, r: stored.__setitem__((s, u), r))
        heard = []
        pipeline.run({'measure': MEASURE, 'sections': sections()}, Counting(), done=stored,
                     on_unit=lambda s, u, r: heard.append((s, u)))
        self.assertEqual(heard, [])

    def test_a_checkpoint_that_cannot_be_written_stops_the_run(self):
        """Unlike a watcher, a checkpoint failure is not swallowed: carrying on
        would pay for calls whose results would not be kept."""
        def broken(step, unit, result):
            raise IOError('the database went away')
        self.assertRaises(IOError, pipeline.run, {'measure': MEASURE, 'sections': sections()},
                          Counting(), on_unit=broken)

    def test_a_retried_section_reaches_the_skeptic_again(self):
        """The rule that keeps a resumed run honest. Section sec3/a failed, so the
        skeptic and everything after it ran without its finding. On the retry it
        answers, and the skeptic's stored verdicts are from before it existed,
        so they are not carried: the skeptic runs again."""
        stored = {}
        keep = (lambda s, u, r: stored.__setitem__((s, u), r)
                if durable.keeps(r) else None)
        pipeline.run({'measure': MEASURE, 'sections': sections()},
                     Counting(fail=lambda s, u: (s, u) == ('P04', 'sec3/a')), on_unit=keep)
        self.assertNotIn(('P04', 'sec3/a'), stored)
        self.assertIn(('P07', 'pass-P04-01'), stored)

        second = Counting()
        pipeline.run({'measure': MEASURE, 'sections': sections()}, second, done=stored,
                     on_unit=keep)
        asked = set(second.asked)
        self.assertIn(('P04', 'sec3/a'), asked)
        self.assertIn(('P07', 'pass-P04-01'), asked, 'P07')
        # Writing follows the skeptic, so it runs again, in batches (D131).
        self.assertIn(('P11', 'write-01'), asked, 'P11')
        # Stakeholders read only the measure and wait only on classification
        # since D131, so a failed section does not make them run again.
        for untouched in [('P01', ''), ('P02', ''), ('P03', ''), ('P06', ''),
                          ('P09', ''), ('P04', 'sec2/a'), ('P04', 'sec4/a')]:
            self.assertNotIn(untouched, asked, untouched)

    def test_the_pairs_form_still_skips_without_a_result(self):
        report = pipeline.run({'measure': MEASURE, 'sections': sections()}, Counting(),
                              done=[('P04', 'sec2/a')])
        p04 = [e for e in report if e['step'] == 'P04'][0]['results']
        self.assertEqual([r['status'] for r in p04 if r['unit'] == 'sec2/a'], ['already_done'])


def sections():
    import intake
    got = intake.intake(MEASURE)
    return dict((u['path'], u['text']) for u in got['units'] if u['text'].strip())


class WhatACheckpointHolds(unittest.TestCase):
    def test_a_unit_that_may_answer_next_time_is_not_kept(self):
        for status in durable.RETRYABLE:
            self.assertFalse(durable.keeps({'status': status}))

    def test_a_unit_that_had_nothing_to_work_on_is_kept(self):
        """With the same material it would have nothing again, and not keeping
        it would make every step after it run again on every resume."""
        self.assertTrue(durable.keeps({'status': 'no_context'}))
        self.assertTrue(durable.keeps({'status': 'complete'}))

    def test_the_value_round_trips_with_its_cost(self):
        value = durable.stored_value({'step': 'P04', 'unit': 'sec2/a', 'status': 'complete',
                                      'output': {'findings': []}}, 0.25)
        done, costs = durable.carried_from([('P04', 'sec2/a', json.loads(json.dumps(value)))])
        self.assertEqual(done[('P04', 'sec2/a')], {'status': 'complete',
                                                   'output': {'findings': []}})
        self.assertEqual(costs[('P04', 'sec2/a')], 0.25)

    def test_a_checkpoint_holds_no_event(self):
        """The play-once rule as a property of what is saved: the unit's result,
        never the stream that showed it."""
        value = durable.stored_value({'status': 'complete', 'output': {}}, 0)
        self.assertEqual(set(value), {'status', 'output', 'cost_usd'})


class WhereAJobGoes(unittest.TestCase):
    def test_an_attempt_that_raised_is_retried_while_attempts_remain(self):
        self.assertEqual(durable.decide(None, 'ValueError: x', 1, 5)[0], 'retry')
        self.assertEqual(durable.decide(None, 'ValueError: x', 5, 5)[0], 'failed')

    def test_an_unanswered_unit_is_retried_then_accepted_as_partial(self):
        result = {'state': 'done', 'unfinished': [('P04', 'sec2/a', 'no_reply', 'x')]}
        self.assertEqual(durable.decide(result, None, 2, 5)[0], 'retry')
        self.assertEqual(durable.decide(result, None, 5, 5)[0], 'partial')

    def test_a_unit_that_could_not_run_at_all_is_not_retried(self):
        result = {'state': 'done', 'unfinished': [('P08', '', 'no_prompt', 'x')]}
        self.assertEqual(durable.decide(result, None, 1, 5)[0], 'partial')

    def test_a_run_refused_for_its_price_is_not_retried(self):
        self.assertEqual(durable.decide({'state': 'over_budget'}, None, 1, 5)[0], 'failed')

    def test_a_clean_run_is_complete(self):
        self.assertEqual(durable.decide({'state': 'done', 'unfinished': []}, None, 1, 5),
                         ('complete', ''))

    def test_outcomes_name_run_statuses(self):
        import analysis_schema
        for outcome in ('complete', 'partial', 'failed'):
            self.assertIn(durable.run_status(outcome), analysis_schema.RUN_STATUSES)

    def test_stage_status(self):
        self.assertEqual(durable.stage_status([], 0), 'skipped')
        self.assertEqual(durable.stage_status(['complete', 'no_reply'], 2), 'failed')
        self.assertEqual(durable.stage_status(['no_context'], 1), 'skipped')
        self.assertEqual(durable.stage_status(['complete'], 1), 'complete')


class OneAttempt(unittest.TestCase):

    def setUp(self):
        self.ops = FakeOps()
        self.registry = live.Registry()

    def process(self, the_model, **kw):
        return durable.process(job(**kw), self.ops, self.registry, lambda: the_model)

    def test_a_clean_run_is_written_once_with_every_unit_checkpointed(self):
        the_model = Counting()
        self.assertEqual(self.process(the_model), 'complete')
        self.assertEqual(sorted((s, u) for (_, s, u) in self.ops.saved),
                         sorted(set(the_model.asked)))
        outcome, result, rows = self.ops.outcomes[-1]
        self.assertEqual(outcome, 'complete')
        self.assertEqual(result['state'], 'done')
        self.assertEqual(len(rows['findings']), len(result['findings']))
        self.assertEqual(self.ops.running_runs, [RUN_ID])

    def test_a_fetched_texts_source_reaches_the_stored_result(self):
        """A measure given as a link or a number carries its provenance in the
        job, and the stored result records it, so the library can see it is
        public (D105)."""
        source = {'text_version_id': '119-s-5653-is', 'source': 'govinfo', 'public': True}
        the_job = job()
        the_job['payload'] = durable.payload(RUN_ID, MEASURE, 'plain', 'idx-test', None, source)
        self.assertEqual(durable.process(the_job, self.ops, self.registry, lambda: Counting()),
                         'complete')
        self.assertEqual(self.ops.outcomes[-1][1]['source'], source)

    def test_pasted_text_has_no_source(self):
        self.assertNotIn('source', job()['payload'])
        self.process(Counting())
        self.assertNotIn('source', self.ops.outcomes[-1][1])

    def test_a_crash_resumes_without_paying_twice(self):
        """The reason the queue exists. The process dies during the second
        section; the next attempt asks only for what was never answered."""
        os.environ['LRT_CONCURRENCY'] = '1'
        try:
            first = Counting(crash=lambda s, u: (s, u) == ('P04', 'sec3/a'))
            self.assertRaises(Crash, self.process, first)
            kept = set((s, u) for (_, s, u) in self.ops.saved)
            self.assertIn(('P01', ''), kept)
            self.assertNotIn(('P04', 'sec3/a'), kept)

            second = Counting()
            self.assertEqual(self.process(second, attempts=2), 'complete')
        finally:
            del os.environ['LRT_CONCURRENCY']
        self.assertFalse(kept & set(second.asked), kept & set(second.asked))
        whole, clean = clean_run()
        self.assertEqual(sorted(kept | set(second.asked)), sorted(set(whole.asked)))
        _, result, _ = self.ops.outcomes[-1]
        self.assertEqual([f['claim_id'] for f in result['findings']],
                         [f['claim_id'] for f in clean['findings']])

    def test_the_cost_of_a_resumed_run_includes_what_earlier_attempts_paid(self):
        os.environ['LRT_CONCURRENCY'] = '1'
        try:
            self.assertRaises(Crash, self.process,
                              Counting(crash=lambda s, u: (s, u) == ('P04', 'sec3/a')))
            self.process(Counting(), attempts=2)
        finally:
            del os.environ['LRT_CONCURRENCY']
        whole, clean = clean_run()
        _, result, _ = self.ops.outcomes[-1]
        self.assertAlmostEqual(result['actual_cost_usd'], clean['actual_cost_usd'])

    def test_an_unanswered_unit_sends_the_job_back_with_backoff(self):
        self.assertEqual(self.process(Counting(fail=lambda s, u: s == 'P03')), 'retry')
        kind, reason, delay = self.ops.outcomes[-1]
        self.assertIn('P03', reason)
        self.assertEqual(delay, jobs.backoff_seconds(1))
        self.assertNotIn(('job-1', 'P03', ''), self.ops.saved)

        second = Counting()
        self.assertEqual(self.process(second, attempts=2), 'complete')
        self.assertIn(('P03', ''), second.asked)
        self.assertNotIn(('P04', 'sec2/a'), second.asked)

    def test_when_attempts_run_out_the_result_is_kept_as_partial(self):
        self.assertEqual(self.process(Counting(fail=lambda s, u: s == 'P03'),
                                      attempts=5, max_attempts=5), 'partial')
        outcome, result, _ = self.ops.outcomes[-1]
        self.assertEqual(durable.run_status(outcome), 'partial')
        self.assertTrue(result['unfinished'])

    def test_an_attempt_that_raised_on_the_last_try_fails_the_run(self):
        def boom(*a, **k):
            raise ValueError('nothing works')
        run = self.registry.create('plain', 10, run_id=RUN_ID)
        outcome = durable.process(job(attempts=5, max_attempts=5), self.ops, self.registry,
                                  lambda: Counting(), analyse_fn=boom)
        self.assertEqual(outcome, 'failed')
        self.assertIn('nothing works', self.ops.outcomes[-1][1])
        self.assertEqual(run.state, live.FAILED)

    def test_a_run_over_its_budget_fails_at_once(self):
        def priced(*a, **k):
            return {'state': 'over_budget'}
        outcome = durable.process(job(attempts=1), self.ops, self.registry,
                                  lambda: Counting(), analyse_fn=priced)
        self.assertEqual(outcome, 'failed')

    def test_the_viewer_of_a_run_started_here_hears_it_and_its_end(self):
        run = self.registry.create('plain', len(MEASURE), run_id=RUN_ID)
        q = run.watch()
        self.process(Counting())
        kinds = []
        while True:
            item = q.get(timeout=2)
            if item is live.END:
                break
            kinds.append(item['event'])
        self.assertEqual(kinds[0], 'intake')
        self.assertEqual(kinds[-1], 'done')
        self.assertEqual(run.state, live.DONE)
        self.assertRaises(live.Finished, run.watch)

    def test_a_run_resumed_after_a_restart_has_no_log_and_still_finishes(self):
        """Nothing is in this process's memory for it, so there is nothing to
        replay and nobody to tell. It finishes, and the result is stored."""
        self.assertEqual(self.process(Counting()), 'complete')
        self.assertIsNone(self.registry.get(RUN_ID))

    def test_the_database_never_hears_an_event(self):
        self.process(Counting())
        outcome, result, rows = self.ops.outcomes[-1]
        for (_, step, unit), value in self.ops.saved.items():
            # `research` is what a research step looked up, which a resumed run
            # needs to check its sources (D114); the conflicts step researches on
            # every run (D121). It is not an event, and only a step given the
            # research tools may store it.
            allowed = {'status', 'output', 'problem', 'cost_usd'}
            # Since D139 the Questions step researches too, with deep research.
            if step in pipeline.RESEARCH_TOOLS or pipeline.tools_for(step, {}):
                allowed.add('research')
            self.assertEqual(set(json.loads(value)) - allowed, set(), step)
        self.assertNotIn('events', result)

    def test_every_step_records_its_start_and_its_finish(self):
        self.process(Counting())
        started = [s for s, status, _ in self.ops.stages if status == 'running']
        finished = dict((s, status) for s, status, _ in self.ops.stages if status != 'running')
        self.assertEqual(sorted(started), sorted(pipeline.RUN_STEPS))
        self.assertEqual(finished['P04'], 'complete')
        self.assertEqual(finished['P08'], 'skipped')       # nothing was critical
        self.assertAlmostEqual(dict((s, c) for s, st, c in self.ops.stages
                                    if st != 'running')['P04'], 0.03)

    def test_the_run_is_given_the_index_version(self):
        """Gate 2 withholds every finding whose records do not say which index
        they came from, so a run without it shows nothing."""
        self.process(Counting())
        _, result, _ = self.ops.outcomes[-1]
        self.assertTrue(result['findings'])
        for f in result['findings']:
            self.assertEqual({r['index_version'] for r in f['records']}, {'idx-test'})


class TheRecords(unittest.TestCase):

    def claim(self, **more):
        base = {'claim_id': 'P04/sec2/a/1', 'title': 'No deadline penalty', 'kind': 'defect',
                'severity': 'minor', 'confidence': 'high', 'text': 'The law sets no penalty.',
                'quotes': [{'section_id': 'sec2/a', 'char_start': 4, 'char_end': 9,
                            'quoted_text': 'Admin'}],
                'records': [{'rec_id': PATTERN, 'index_version': 'idx'}]}
        base.update(more)
        return base

    def rows(self, register='plain', **more):
        return durable.records_from(RUN_ID, {'register': register,
                                             'findings': [self.claim(**more)]}, 'idx')

    def test_the_chosen_register_goes_in_its_own_column_and_the_other_waits(self):
        plain = self.rows('plain')['findings'][0]
        self.assertEqual(plain['plain_summary'], 'The law sets no penalty.')
        self.assertEqual(plain['professional_detail'], '')
        pro = self.rows('professional')['findings'][0]
        self.assertEqual(pro['professional_detail'], 'The law sets no penalty.')
        self.assertEqual(pro['plain_summary'], '')

    def test_a_finding_row_has_a_stable_id(self):
        a = self.rows()['findings'][0]['finding_id']
        b = self.rows()['findings'][0]['finding_id']
        self.assertEqual(a, b)
        uuid.UUID(a)

    def test_the_quote_and_the_record_are_linked(self):
        rows = self.rows()
        self.assertEqual(rows['links'][0]['quoted_text'], 'Admin')
        ref = rows['refs'][0]
        self.assertEqual(ref['rec_id'], PATTERN)
        self.assertEqual(ref['source_id'], 'knowledge-index/pattern-library.json')
        self.assertEqual(ref['index_version'], 'idx')
        self.assertEqual(rows['findings'][0]['family'], 'obligation')

    def test_a_value_the_database_would_refuse_is_listed_not_written(self):
        rows = self.rows(severity='catastrophic')
        self.assertEqual(rows['findings'], [])
        self.assertIn('severity', rows['not_written'][0]['why'])

    def test_a_quote_whose_span_does_not_match_its_words_is_not_linked(self):
        rows = self.rows(quotes=[{'section_id': 's', 'char_start': 0, 'char_end': 3,
                                  'quoted_text': 'four'}])
        self.assertEqual(rows['links'], [])
        self.assertEqual(len(rows['findings']), 1)

    def test_an_id_not_in_the_index_is_not_pointed_at(self):
        rows = self.rows(records=[{'rec_id': 'NOT-A-REAL-ID-0001', 'index_version': 'idx'}])
        self.assertEqual(rows['refs'], [])
        self.assertIn('not in the knowledge index', rows['not_written'][0]['why'])

    def test_a_record_id_from_the_records_file_is_found(self):
        with open(os.path.join(ROOT, 'knowledge-index', 'records.jsonl'), encoding='utf-8') as h:
            first = json.loads(h.readline())
        found = durable.index_lookup([first['record_id']])
        self.assertEqual(found[first['record_id']]['source_id'], first['source_id'])
        self.assertEqual(found[first['record_id']]['locator'], first['locator'])


class Versions(unittest.TestCase):
    def test_the_index_version_is_the_manifest_hash(self):
        with open(os.path.join(ROOT, 'knowledge-index', 'manifest.json'), encoding='utf-8') as h:
            self.assertEqual(durable.index_version(), json.load(h)['records_sha256'])

    def test_the_pipeline_version_is_a_hash_and_covers_the_prompts(self):
        self.assertRegex(durable.pipeline_version(), r'^[0-9a-f]{64}$')
        self.assertTrue(os.path.isdir(os.path.join(ROOT, 'api', 'prompts')))
        for name in durable.PIPELINE_FILES:
            self.assertTrue(os.path.exists(os.path.join(ROOT, 'api', name)), name)


class ResumedModelCounts(unittest.TestCase):
    def test_spent_adds_earlier_attempts(self):
        inner = Counting()
        resumed = durable.ResumedModel(inner, 0.5)
        resumed.complete(model_mod.Request('P01', '', model_mod.SMALL, 'x'))
        self.assertAlmostEqual(resumed.spent(), 0.51)
        self.assertEqual(durable.unit_cost(resumed, 'P01', ''), 0.01)


class TheMemoryStore(unittest.TestCase):
    def test_start_read_and_live(self):
        gate = threading.Event()

        def slow(text, the_model, register, on_event, **options):
            gate.wait(2)
            return {'state': 'done', 'findings': [], 'leads': []}
        store = live.MemoryStore(live.Registry(), lambda: None, slow)
        reply = store.start('text', 'plain')
        self.assertFalse(reply['existing'])
        self.assertEqual(store.read(reply['id'])['state'], live.RUNNING)
        self.assertIsNotNone(store.live(reply['id']))
        gate.set()
        end = time.time() + 2
        while store.read(reply['id'])['state'] == live.RUNNING and time.time() < end:
            time.sleep(0.01)
        self.assertEqual(store.read(reply['id'])['state'], live.DONE)
        self.assertIsNone(store.read('nope'))


class NothingStoresTheEventLog(unittest.TestCase):
    """docs/spec-live-analysis.md section 2, held in the schema itself."""

    def test_no_table_or_column_is_named_for_events(self):
        folder = os.path.join(ROOT, 'api', 'schema')
        for name in sorted(os.listdir(folder)):
            if not name.endswith('.sql'):
                continue
            with open(os.path.join(folder, name), encoding='utf-8') as handle:
                code = '\n'.join(line.split('--')[0] for line in handle)
            self.assertNotRegex(code.lower(), r'\bevents?\b|event_log|\blog\b', name)

    def test_the_database_module_never_touches_a_run_log(self):
        with open(os.path.join(ROOT, 'api', 'store.py'), encoding='utf-8') as handle:
            code = handle.read()
        self.assertNotIn('.emit(', code)
        self.assertNotIn('_log', code)


if __name__ == '__main__':
    unittest.main()
