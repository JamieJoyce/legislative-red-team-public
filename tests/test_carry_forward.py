"""The pipeline feeds itself, and the waves do not change what it feeds.

Two steps fan out over findings rather than over sections: P08 traces the
consequences of each critical finding, and P10 checks each statement that the
law requires, forbids or supplies nothing against current law. Neither can know
its units before the run, so both read `context`, and until November 17, 2026
nothing wrote to it. `units_for` returned no units, both steps ran zero times,
and nothing raised: the report simply had two empty entries. The pipeline tests
did not catch it because their fixture handed the context in by hand, so the
only path that was ever exercised was the one production never took.

These tests run the pipeline on a context with nothing seeded, which is what
the server does, and hold that the steps after the skeptic get their material
from the steps before it.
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
import model as model_mod  # noqa: E402
import pipeline  # noqa: E402

SECTION = 'The Administrator may issue guidance under 5 U.S.C. 552.'


def finding(**over):
    item = {'title': 'The guidance carries no deadline of any kind',
            'plain': 'The bill does not say when.', 'professional': 'No deadline.',
            'kind': 'defect', 'severity': 'critical', 'confidence': 'high',
            'level': 'text', 'sentences': [1], 'phrase': 'may',
            'records': ['r1'], 'claims_absence': True,
            # It says something about the law it cites, so the check of
            # statements of law has work too (D127).
            'outside_law': ['5 U.S.C. 552']}
    item.update(over)
    return item


class Replies(model_mod.Model):
    """One reply per step, and a count of how many ran at once."""

    name = 'replies'

    def __init__(self, by_step=None, default=None, delay=0.0):
        self.by_step = dict(by_step or {})
        self.delay = delay
        self.default = default if default is not None else json.dumps(
            {'findings': [finding()]})
        self.requests = []
        self.peak = 0
        self._live = 0
        self._lock = threading.Lock()

    def complete(self, request):
        with self._lock:
            self._live += 1
            self.peak = max(self.peak, self._live)
            self.requests.append(request)
        try:
            if self.delay:
                time.sleep(self.delay)
            return self.by_step.get(request.step, self.default)
        finally:
            with self._lock:
                self._live -= 1

    def steps_run(self):
        return sorted(set(r.step for r in self.requests))


def bare_context(sections=2):
    """What the server builds: the measure, its sections and the skeptic's seed.

    The seed is fixed so that two runs of the same context send the same
    prompts: the skeptic's order is drawn from it (roadmap substep 6.7.4).
    """
    return {'measure': 'SEC. 2. GUIDANCE.\n' + SECTION,
            'sections': dict(('sec%d' % n, SECTION) for n in range(1, sections + 1)),
            'skeptic_seed': 7}


def accepted(verdict, **over):
    """A skeptic verdict that substep 6.7 accepts: argued, and pointing at the text."""
    item = {'verdict': verdict, 'case_against': 'The deadline may be set elsewhere.',
            'sentences': [1], 'why': 'The sentence sets no deadline.'}
    if verdict == 'downgraded':
        item['severity'] = 'minor'
    item.update(over)
    return item


class TheStepsAfterTheSkepticActuallyRun(unittest.TestCase):

    def test_s08_and_s10_run_on_a_context_with_nothing_seeded(self):
        the_model = Replies()
        report = pipeline.run(bare_context(), the_model)
        ran = dict((e['step'], len([r for r in e['results']
                                    if r['status'] == 'complete'])) for e in report)
        self.assertGreater(ran['P08'], 0, 'consequence tracing ran on nothing')
        self.assertGreater(ran['P10'], 0, 'the current law check ran on nothing')

    def test_every_step_runs(self):
        the_model = Replies()
        pipeline.run(bare_context(), the_model)
        self.assertEqual(the_model.steps_run(), sorted(pipeline.RUN_STEPS))

    def test_one_unit_per_critical_finding(self):
        the_model = Replies()
        pipeline.run(bare_context(sections=3), the_model)
        criticals = len([r for r in the_model.requests if r.step == 'P08'])
        # Seven finding steps and the plain review (the whole-bill review added
        # beside the lenses, D137, and the conflicts step's findings, D147), seven
        # of which run once and one per section, each returning one critical finding.
        self.assertEqual(criticals, 7 + 3)

    def test_nothing_critical_means_s08_runs_on_nothing_and_says_so(self):
        the_model = Replies(default=json.dumps(
            {'findings': [finding(severity='minor', claims_absence=False)]}))
        report = pipeline.run(bare_context(), the_model)
        self.assertEqual([r for r in the_model.requests if r.step == 'P08'], [])
        s08 = next(e for e in report if e['step'] == 'P08')
        self.assertEqual(s08['results'], [])


class TheSkepticDecidesWhatGoesOn(unittest.TestCase):

    def test_a_dropped_finding_is_not_traced(self):
        ids = []

        class Skeptic(Replies):
            def complete(self, request):
                if request.step == 'P07':
                    carried = json.loads(request.prompt.split('FINDINGS:\n')[1]
                                         .split('\n\nMEASURE')[0])
                    ids.extend(f['id'] for f in carried)
                    return json.dumps({'verdicts': [dict(accepted('dropped'), id=f['id'])
                                                     for f in carried]})
                return Replies.complete(self, request)

        the_model = Skeptic()
        pipeline.run(bare_context(), the_model)
        self.assertTrue(ids, 'the skeptic was sent no findings')
        self.assertEqual([r for r in the_model.requests if r.step == 'P08'], [])

    def test_a_downgraded_finding_is_no_longer_critical(self):
        findings = pipeline.findings_from(
            [{'step': 'P04', 'results': [{'unit': 'sec1', 'status': 'complete',
                                          'output': {'findings': [finding()]}}]}])
        report = [{'step': 'P07', 'results': [{'unit': '', 'status': 'complete',
                                               'output': {'verdicts': [
                                                   dict(accepted('downgraded'),
                                                        id=findings[0]['id'])]}}]}]
        survived = pipeline.after_the_skeptic(findings, report,
                                              {'measure': SECTION})
        # D143 (audit item C2): one level at a time, so critical to minor lands on significant.
        self.assertEqual(survived[0]['severity'], 'significant')
        self.assertTrue(survived[0]['downgraded_by_skeptic'])

    def test_a_finding_with_no_verdict_is_kept(self):
        findings = pipeline.findings_from(
            [{'step': 'P04', 'results': [{'unit': 'sec1', 'status': 'complete',
                                          'output': {'findings': [finding()]}}]}])
        self.assertEqual(len(pipeline.after_the_skeptic(findings, [])), 1)

    def test_the_skeptic_is_not_sent_the_index_records(self):
        the_model = Replies()
        pipeline.run(bare_context(), the_model)
        sent = next(r for r in the_model.requests if r.step == 'P07')
        carried = sent.prompt.split('FINDINGS:\n')[1].split('\n\nMEASURE')[0]
        self.assertNotIn('records', carried)
        self.assertNotIn('r1', carried)


class AFindingIdSaysWhereItCameFrom(unittest.TestCase):

    def test_the_id_is_step_unit_and_position(self):
        got = pipeline.findings_from(
            [{'step': 'P04', 'results': [{'unit': 'sec2/a', 'status': 'complete',
                                          'output': {'findings': [finding(), finding()]}}]}])
        self.assertEqual([f['id'] for f in got], ['P04/sec2/a/1', 'P04/sec2/a/2'])

    def test_a_step_that_does_not_find_things_contributes_no_findings(self):
        got = pipeline.findings_from(
            [{'step': 'P01', 'results': [{'unit': '', 'status': 'complete',
                                          'output': {'findings': [finding()]}}]}])
        self.assertEqual(got, [])

    def test_a_step_that_did_not_complete_contributes_no_findings(self):
        got = pipeline.findings_from(
            [{'step': 'P04', 'results': [{'unit': 'sec1', 'status': 'no_reply',
                                          'problem': 'x'}]}])
        self.assertEqual(got, [])

    def test_the_ids_are_the_same_on_a_second_run(self):
        entry = [{'step': 'P06', 'results': [{'unit': '', 'status': 'complete',
                                              'output': {'findings': [finding()]}}]}]
        self.assertEqual([f['id'] for f in pipeline.findings_from(entry)],
                         [f['id'] for f in pipeline.findings_from(entry)])


class RunningConcurrentlyChangesNothingButTheClock(unittest.TestCase):

    def test_the_same_prompts_are_sent_either_way(self):
        one, many = Replies(), Replies()
        pipeline.run(bare_context(sections=4), one, workers=1)
        pipeline.run(bare_context(sections=4), many, workers=8)
        self.assertEqual(sorted(r.key() for r in one.requests),
                         sorted(r.key() for r in many.requests))

    def test_one_worker_runs_one_call_at_a_time(self):
        one = Replies()
        pipeline.run(bare_context(sections=4), one, workers=1)
        self.assertEqual(one.peak, 1)

    def test_more_workers_run_more_at_once(self):
        many = Replies(delay=0.02)
        pipeline.run(bare_context(sections=4), many, workers=8)
        self.assertGreater(many.peak, 1)

    def test_the_cap_is_respected(self):
        capped = Replies(delay=0.02)
        pipeline.run(bare_context(sections=12), capped, workers=3)
        self.assertLessEqual(capped.peak, 3)

    def test_a_step_never_starts_before_what_it_depends_on_has_finished(self):
        order = []
        lock = threading.Lock()

        class Watched(Replies):
            def complete(self, request):
                reply = Replies.complete(self, request)
                with lock:
                    order.append(request.step)
                return reply

        pipeline.run(bare_context(sections=4), Watched(), workers=8)
        for step, needs in pipeline.DEPENDS_ON.items():
            # A step that streams starts on what has finished while the rest is
            # still running (D137); `NoStepPassesWhatItStreamsFrom` holds it.
            if step not in order or step in pipeline.STREAMING:
                continue
            first = order.index(step)
            for need in needs:
                self.assertNotIn(need, order[first:],
                                 '%s ran a call of %s after %s started'
                                 % (need, need, step))


class TheConcurrencyCapComesFromTheEnvironment(unittest.TestCase):

    def setUp(self):
        self.was = os.environ.get('LRT_CONCURRENCY')

    def tearDown(self):
        if self.was is None:
            os.environ.pop('LRT_CONCURRENCY', None)
        else:
            os.environ['LRT_CONCURRENCY'] = self.was

    def test_the_default_is_used_when_nothing_is_set(self):
        os.environ.pop('LRT_CONCURRENCY', None)
        self.assertEqual(pipeline.concurrency(), pipeline.DEFAULT_CONCURRENCY)

    def test_a_number_is_honoured(self):
        os.environ['LRT_CONCURRENCY'] = '2'
        self.assertEqual(pipeline.concurrency(), 2)

    def test_nonsense_falls_back_to_the_default_rather_than_crashing_a_run(self):
        for bad in ('', 'lots', '0', '-4'):
            os.environ['LRT_CONCURRENCY'] = bad
            self.assertGreaterEqual(pipeline.concurrency(), 1, bad)


class AStepWarmsItsCacheBeforeFanningOut(unittest.TestCase):
    """Why the fan-out is in two rounds and not one.

    Every unit of a step sends the same stable prefix, 28,967 tokens for
    section review. On the GRANITE run of November 17, 2026 all eight units
    were fired together, so six of them wrote that prefix and two read it, and
    the wasted writes were about a third of the run's cost (D100). The first
    unit now goes alone and the rest read what it wrote.
    """

    class Timed(Replies):
        def __init__(self, **kw):
            Replies.__init__(self, **kw)
            self.spans = []
            self._guard = threading.Lock()

        def complete(self, request):
            began = time.time()
            reply = Replies.complete(self, request)
            with self._guard:
                self.spans.append((request.step, request.unit, began, time.time()))
            return reply

    def spans_for(self, step, model):
        return [s for s in model.spans if s[0] == step]

    def test_the_first_unit_finishes_before_any_other_unit_starts(self):
        the_model = self.Timed(delay=0.05)
        pipeline.run(bare_context(sections=8), the_model, workers=8)
        spans = self.spans_for('P04', the_model)
        self.assertEqual(len(spans), 8)
        first = min(spans, key=lambda s: s[2])
        others = [s for s in spans if s is not first]
        self.assertEqual(len(others), 7)
        for step, unit, began, ended in others:
            self.assertGreaterEqual(
                began, first[3],
                '%s started before the cache-warming unit %s finished'
                % (unit, first[1]))

    def test_the_rest_still_run_together(self):
        """The saving must not cost the parallelism."""
        the_model = self.Timed(delay=0.05)
        pipeline.run(bare_context(sections=8), the_model, workers=8)
        spans = self.spans_for('P04', the_model)
        first = min(spans, key=lambda s: s[2])
        others = [s for s in spans if s is not first]
        overlapping = max(
            sum(1 for o in others if o[2] <= s[2] < o[3]) for s in others)
        self.assertGreater(overlapping, 1, 'the remaining units ran one at a time')

    def test_a_single_unit_step_is_not_slowed_by_this(self):
        """One unit is its own first round and there is no second."""
        the_model = self.Timed(delay=0.05)
        pipeline.run(bare_context(sections=1), the_model, workers=8)
        self.assertEqual(len(self.spans_for('P04', the_model)), 1)

    def test_every_step_in_a_wave_still_warms_at_the_same_time(self):
        """Different steps send different prefixes, so they do not contend.

        Stated as elapsed time rather than as overlapping instants. Comparing
        a latest start against an earliest end is true only within thread
        start-up jitter, and that version of this test failed once under a
        busy machine on a half millisecond. Four calls of 0.2 seconds take
        about 0.2 together and 0.8 one after another, and the threshold, three
        calls' worth, sits well clear of both. The calls were 0.05 seconds until
        November 19, 2026, when thread start-up on a busy continuous integration
        runner took one run to 0.189 against a limit of 0.15; the ratio the test
        demands is unchanged, only the margin against jitter is larger.
        """
        delay = 0.2
        the_model = self.Timed(delay=delay)
        pipeline.run(bare_context(sections=4), the_model, workers=8)
        # Four of the branches that run once and start together (interaction back
        # since D137; since D147 purpose and promises runs before them, so the
        # whole-bill review stands in for it); the limit below is unchanged.
        branch = [s for s in the_model.spans
                  if s[0] in ('P03', 'P05', 'P06', pipeline.WHOLE_BILL)]
        self.assertEqual(len(branch), 4)
        elapsed = max(s[3] for s in branch) - min(s[2] for s in branch)
        self.assertLess(elapsed, 3 * delay,
                        'the four branches took %.3fs, which is close to the %.3fs of '
                        'running them one at a time' % (elapsed, 4 * delay))

    def test_the_same_calls_are_still_made(self):
        one, two = Replies(), Replies()
        pipeline.run(bare_context(sections=5), one, workers=1)
        pipeline.run(bare_context(sections=5), two, workers=8)
        self.assertEqual(sorted(r.key() for r in one.requests),
                         sorted(r.key() for r in two.requests))



class TheSkepticStreams(unittest.TestCase):
    """D137: it starts on a lens's findings as soon as that lens finishes, and
    nothing after it starts until it has reviewed every lens."""

    def test_it_starts_before_a_slow_lens_finishes_and_finishes_after_it(self):
        spans = []
        lock = threading.Lock()

        class Slow(Replies):
            def complete(self, request):
                began = time.time()
                if request.step == pipeline.WHOLE_BILL:
                    time.sleep(0.5)
                reply = Replies.complete(self, request)
                with lock:
                    spans.append((request.step, request.unit, began, time.time()))
                return reply

        pipeline.run(bare_context(sections=2), Slow(), workers=8)
        whole_end = max(s[3] for s in spans if s[0] == pipeline.WHOLE_BILL)
        skeptic = [s for s in spans if s[0] == 'P07']
        self.assertLess(min(s[2] for s in skeptic), whole_end,
                        'the skeptic waited for the slowest lens')
        self.assertTrue(any('-PW-' in s[1] for s in skeptic),
                        'the slow lens\'s findings were never reviewed')
        after = [s for s in spans if s[0] in ('P08', 'P11', pipeline.CONSOLIDATE)]
        self.assertGreater(min(s[2] for s in after), max(s[3] for s in skeptic))


if __name__ == '__main__':
    unittest.main()
