"""The live screen's events, and the rule that a run plays once (D104).

docs/spec-live-analysis.md is the spec. Project lead, November 18, 2026: "this
should only run once someone uploads a bill. And then if someone returns to the
bill in the available example library, they should not see this play out again.
They should only see the output."

These hold three things. The run's log exists only while it runs and is gone
once it ends, so nothing can watch a finished run. The stream carries progress
and final parts, and never the words of a possible problem, because the skeptic
and the gates have not passed it yet. And watching can never break a run.
"""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import json
import os
import sys
import threading
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))
import analyse  # noqa: E402
import live  # noqa: E402
import model as model_mod  # noqa: E402
import pipeline  # noqa: E402

SECTION = 'The Administrator shall issue guidance within 30 days.'
MEASURE = 'SEC. 2. GUIDANCE.\n(a) ' + SECTION
TITLE = 'The bill sets no consequence for missing the thirty day deadline'
FINDING = {'title': TITLE,
           'substance': 'The bill gives a deadline and attaches no penalty to missing it.',
           'kind': 'defect', 'severity': 'minor', 'confidence': 'high',
           'level': 'text', 'sentences': [1], 'records': ['r1']}


class Stub(model_mod.Model):
    """A model that answers every step with something of the right shape."""

    name = 'stub'

    def complete(self, request):
        step = request.step
        if step == 'P01':
            return json.dumps({'short': 'Guidance Act', 'vehicle': 'bill',
                               'force': 'binding-if-enacted',
                               'banner': 'This bill would require guidance.'})
        if step == 'P02':
            return json.dumps({'stated': [], 'marketed': [], 'ladder': {},
                               'promises': [{'p': 'Guidance in 30 days', 'v': 'paper'}]})
        if step == 'P03':
            return json.dumps({'questions': [{'ty': 'timing', 'q': 'What if it is late?',
                                              'a': 'Nothing happens.'}]})
        if step == 'P04':
            return json.dumps({'findings': [dict(FINDING)]})
        if step == 'P06':
            return json.dumps({'findings': [], 'conflicts': [], 'conf_note': 'None found.'})
        if step == 'P09':
            return json.dumps({'stakeholders': [{'id': 'agency', 'role': 'The agency',
                                                 'g': 'Subject', 'want': 'Time.'}],
                               'bigger': {'issue': 'Guidance', 'lead': 'Even if this worked',
                                          'map': []}})
        if step == 'P11':
            return json.dumps({'written': [{'id': 'P04/sec2/a/1',
                                            'text': 'The law sets no penalty.'}],
                               'held': []})
        return json.dumps({'findings': []})

    def spent(self):
        return 0.0


class Recorder(object):
    def __init__(self):
        self.events = []
        self.lock = threading.Lock()

    def __call__(self, kind, data):
        with self.lock:
            self.events.append((kind, data))

    def kinds(self):
        return [k for k, _ in self.events]


def drain(q, timeout=2.0):
    out = []
    while True:
        item = q.get(timeout=timeout)
        if item is live.END:
            return out
        out.append(item)


class ARunPlaysOnce(unittest.TestCase):

    def test_events_are_numbered_in_order_and_timed(self):
        run = live.Run('r', 'plain', 10)
        a = run.emit('intake', {'characters': 10})
        b = run.emit('step_started', {'step': 'P01'})
        self.assertEqual((a['seq'], b['seq']), (1, 2))
        self.assertEqual(b['data']['seq'], 2)
        self.assertIn('t', b['data'])

    def test_a_watcher_who_joins_late_gets_everything_so_far_then_the_rest(self):
        run = live.Run('r', 'plain', 10)
        run.emit('intake', {})
        run.emit('step_started', {'step': 'P01'})
        q = run.watch()
        run.emit('step_finished', {'step': 'P01'})
        run.finish({'findings': []}, [], [], '/analyses/r')
        got = drain(q)
        self.assertEqual([e['event'] for e in got],
                         ['intake', 'step_started', 'step_finished', 'done'])

    def test_a_reconnecting_watcher_gets_only_what_it_missed(self):
        run = live.Run('r', 'plain', 10)
        for i in range(5):
            run.emit('unit_started', {'unit': str(i)})
        q = run.watch(after=3)
        run.fail('stopped')
        self.assertEqual([e['seq'] for e in drain(q)], [4, 5, 6])

    def test_a_finished_run_cannot_be_watched(self):
        run = live.Run('r', 'plain', 10)
        run.emit('intake', {})
        run.finish({'findings': []}, [], [], '/analyses/r')
        self.assertRaises(live.Finished, run.watch)
        self.assertRaises(live.Finished, run.watch, 0)

    def test_the_log_is_thrown_away_when_the_run_ends(self):
        for end in ('finish', 'fail'):
            run = live.Run('r', 'plain', 10)
            run.emit('intake', {})
            self.assertEqual(run.log_length(), 1)
            if end == 'finish':
                run.finish({'findings': []}, [], [], '/analyses/r')
            else:
                run.fail('stopped')
            self.assertIsNone(run.log_length(), end)

    def test_nothing_is_recorded_after_the_end(self):
        run = live.Run('r', 'plain', 10)
        run.finish({'findings': []}, [], [], '/analyses/r')
        self.assertIsNone(run.emit('unit_started', {}))

    def test_a_finished_run_reads_as_its_result_and_offers_no_stream(self):
        run = live.Run('r', 'plain', 10)
        self.assertIn('events', run.summary())
        run.finish({'findings': [], 'state': 'done'}, [], [], '/analyses/r')
        summary = run.summary()
        self.assertEqual(summary['state'], 'done')
        self.assertNotIn('events', summary)
        self.assertEqual(summary['result']['state'], 'done')

    def test_every_watcher_hears_the_end(self):
        run = live.Run('r', 'plain', 10)
        queues = [run.watch() for _ in range(3)]
        run.finish({'findings': []}, ['a'], ['b'], '/analyses/r')
        for q in queues:
            last = drain(q)[-1]
            self.assertEqual(last['event'], 'done')
            self.assertEqual(last['data']['cleared'], ['a'])
            self.assertEqual(last['data']['set_aside'], ['b'])


class ThePipelineSaysWhatItIsDoing(unittest.TestCase):

    def run_pipeline(self, on_event):
        context = {'measure': MEASURE, 'sections': {'sec2/a': SECTION},
                   'register': 'plain'}
        return pipeline.run(context, Stub(), on_event=on_event, workers=1)

    def test_every_step_starts_and_finishes(self):
        rec = Recorder()
        self.run_pipeline(rec)
        started = [d['step'] for k, d in rec.events if k == 'step_started']
        finished = [d['step'] for k, d in rec.events if k == 'step_finished']
        self.assertEqual(sorted(started), sorted(pipeline.RUN_STEPS))
        self.assertEqual(sorted(finished), sorted(pipeline.RUN_STEPS))

    def test_every_unit_that_starts_also_finishes(self):
        rec = Recorder()
        self.run_pipeline(rec)
        pairs = lambda kind: sorted((d['step'], d['unit']) for k, d in rec.events if k == kind)
        self.assertEqual(pairs('unit_started'), pairs('unit_finished'))
        self.assertIn(('P04', 'sec2/a'), pairs('unit_started'))

    def test_leads_carry_the_ids_the_gates_use_and_the_finding_steps_words(self):
        rec = Recorder()
        report = self.run_pipeline(rec)
        leads = [lead for k, d in rec.events if k == 'leads' for lead in d['leads']]
        self.assertEqual(sorted(l['id'] for l in leads),
                         sorted(f['id'] for f in pipeline.findings_from(report)))
        # Since D137 a lead carries the finding step's title, rating and kind,
        # shown at once as still being checked.
        self.assertEqual(leads[0]['id'], 'P04/sec2/a/1')
        self.assertEqual(leads[0]['path'], 'sec2/a')
        self.assertEqual(leads[0]['title'], TITLE)

    def test_a_watcher_that_raises_does_not_break_the_run(self):
        def broken(kind, data):
            raise RuntimeError('the screen went away')
        report = self.run_pipeline(broken)
        self.assertEqual(pipeline.unfinished(report), [])

    def test_without_a_watcher_nothing_changes(self):
        context = {'measure': MEASURE, 'sections': {'sec2/a': SECTION}, 'register': 'plain'}
        a = pipeline.run(context, Stub(), workers=1)
        b = pipeline.run(dict(context), Stub(), workers=1, on_event=Recorder())
        self.assertEqual(json.dumps(a, sort_keys=True, default=str),
                         json.dumps(b, sort_keys=True, default=str))


class TheAnalysisStreamsOnlyWhatIsFinal(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.rec = Recorder()
        cls.result = analyse.analyse(MEASURE, Stub(), on_event=cls.rec)

    def test_the_text_comes_first_before_any_model_call(self):
        kind, data = self.rec.events[0]
        self.assertEqual(kind, 'intake')
        self.assertIn('GUIDANCE', data['text'])
        paths = [s['path'] for s in data['sections']]
        self.assertIn('sec2/a', paths)
        for section in data['sections']:
            self.assertLessEqual(section['char_start'], section['char_end'])

    def test_each_part_arrives_after_the_step_that_makes_it_final(self):
        order = []
        for kind, data in self.rec.events:
            if kind == 'step_finished':
                order.append(('finished', data['step']))
            if kind == 'part':
                order.append(('part', data['part']))
        for step, part in (('P01', 'classification'), ('P02', 'purpose'),
                           ('P03', 'questions'), ('P09', 'stakeholders'),
                           ('P10', 'bigger_picture')):
            self.assertLess(order.index(('finished', step)), order.index(('part', part)), part)

    def test_conflicts_of_interest_are_never_streamed(self):
        parts = [d['part'] for k, d in self.rec.events if k == 'part']
        self.assertNotIn('conflicts', parts)
        self.assertIn('conflicts', self.result['parts'])

    def test_finding_words_are_streamed_only_as_provisional_leads(self):
        # D137: the project lead chose to show findings as soon as a lens returns,
        # marked as still being checked. Their words travel in `leads` and in no
        # other event; the finished result is what replaces them.
        seen = []
        for kind, data in self.rec.events:
            if TITLE in json.dumps(data, default=str):
                seen.append(kind)
        self.assertEqual(set(seen), {'leads'})

    def test_internal_step_results_are_not_streamed(self):
        for kind, data in self.rec.events:
            if kind == 'step_finished':
                self.assertEqual(sorted(data), ['step'])

    def test_the_result_carries_the_text_so_it_reads_without_the_stream(self):
        self.assertIn('GUIDANCE', self.result['text'])
        self.assertIn('sec2/a', [s['path'] for s in self.result['section_spans']])

    def test_the_result_carries_the_parts_and_every_lead(self):
        self.assertEqual(self.result['parts']['classification']['short'], 'Guidance Act')
        self.assertEqual([l['id'] for l in self.result['leads']], ['P04/sec2/a/1'])


class StartingARun(unittest.TestCase):

    def wait(self, run, seconds=5.0):
        end = time.time() + seconds
        while run.state == live.RUNNING and time.time() < end:
            time.sleep(0.01)

    def test_a_run_ends_with_which_leads_were_shown_and_which_set_aside(self):
        def fake(text, the_model, register, on_event, **options):
            on_event('leads', {'step': 'P04', 'unit': 'sec1', 'leads': [
                {'id': 'P04/sec1/1', 'path': 'sec1'}, {'id': 'P04/sec1/2', 'path': 'sec1'}]})
            return {'state': 'done', 'findings': [{'claim_id': 'P04/sec1/1'}],
                    'leads': [{'id': 'P04/sec1/1', 'path': 'sec1'},
                              {'id': 'P04/sec1/2', 'path': 'sec1'}]}
        registry = live.Registry()
        run = live.start(registry, 'text', 'plain', lambda: None, analyse_fn=fake)
        q = None
        try:
            q = run.watch()
        except live.Finished:
            pass
        self.wait(run)
        self.assertEqual(run.state, live.DONE)
        self.assertIs(registry.get(run.id), run)
        if q is not None:
            done = drain(q)[-1]
            self.assertEqual(done['data']['cleared'], ['P04/sec1/1'])
            self.assertEqual(done['data']['set_aside'], ['P04/sec1/2'])
        self.assertRaises(live.Finished, run.watch)

    def test_a_fetched_text_announces_its_source_first_and_the_result_keeps_it(self):
        """Spec section 3: for a link or a bill number, the first event says
        which official text was fetched, before intake; the result records it."""
        gate = threading.Event()

        def fake(text, the_model, register, on_event, **options):
            self.assertNotIn('source', options)          # analyse is not handed it
            on_event('intake', {'characters': len(text), 'text': text, 'sections': []})
            gate.wait(5)
            return {'state': 'done', 'findings': [], 'leads': []}
        source = {'text_version_id': '119-s-5653-is', 'public': True}
        run = live.start(live.Registry(), 'text', 'plain', lambda: None, analyse_fn=fake,
                         source=source)
        q = run.watch()
        gate.set()
        self.wait(run)
        kinds = [e['event'] for e in drain(q)]
        self.assertEqual(kinds[:2], ['source', 'intake'])
        self.assertEqual(run.result['source'], source)

    def test_a_failure_is_a_finished_run_too(self):
        def boom(text, the_model, register, on_event, **options):
            raise ValueError('no reply')
        run = live.start(live.Registry(), 'text', 'plain', lambda: None, analyse_fn=boom)
        self.wait(run)
        self.assertEqual(run.state, live.FAILED)
        self.assertIn('no reply', run.summary()['error'])
        self.assertRaises(live.Finished, run.watch)

    def test_a_run_over_budget_fails_rather_than_finishing(self):
        def priced(text, the_model, register, on_event, **options):
            return {'state': 'over_budget'}
        run = live.start(live.Registry(), 'text', 'plain', lambda: None, analyse_fn=priced)
        self.wait(run)
        self.assertEqual(run.state, live.FAILED)



class TheSkepticsVerdictsAreStreamed(unittest.TestCase):
    """D137: each first-pass verdict is sent as the skeptic gives it, by finding id."""

    def test_an_accepted_verdict_is_sent_by_id(self):
        plan = {'labels': {'P04/sec2/a/1': 'Fabc123'}}
        context = {'measure': 'SEC. 2. GUIDANCE.\nThe agency may act.', 'skeptic_plan': plan,
                   'carry': {'findings': {'pass-P04-01': [{'id': 'Fabc123',
                                                            'severity': 'significant'}]}}}
        result = {'unit': 'pass-P04-01', 'status': 'complete', 'output': {'verdicts': [
            {'id': 'Fabc123', 'verdict': 'raised', 'severity': 'critical',
             'case_against': 'Maybe not.', 'sentences': [2]}]}}
        self.assertEqual(pipeline.skeptic_verdicts(result, context),
                         [{'id': 'P04/sec2/a/1', 'verdict': 'raised', 'severity': 'critical'}])

    def test_the_repeat_pass_and_refused_verdicts_send_nothing(self):
        context = {'measure': 'm', 'skeptic_plan': {'labels': {'A': 'F1'}},
                   'carry': {'findings': {}}}
        repeat = {'unit': 'repeat-P04-01', 'status': 'complete',
                  'output': {'verdicts': [{'id': 'F1', 'verdict': 'confirmed'}]}}
        refused = {'unit': 'pass-P04-01', 'status': 'complete',
                   'output': {'verdicts': [{'id': 'F1', 'verdict': 'dropped'}]}}
        self.assertEqual(pipeline.skeptic_verdicts(repeat, context), [])
        self.assertEqual(pipeline.skeptic_verdicts(refused, context), [])


if __name__ == '__main__':
    unittest.main()
