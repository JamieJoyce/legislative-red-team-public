"""D131: what the second real run of the Epstein Files Act found, fixed.

  writing       is sent its findings in batches that run together, so no call
                runs out of room before it writes (the run's writing step was
                sent all 70 and wrote none); the library's second register too
  limits        a reply may use 32,000 tokens, and 64,000 when it searches the web
                (the run's stakeholder step ran out mid-research at 16,000)
  scheduling    a step starts as soon as what it depends on has finished, and
                releases its other units as soon as its own first unit returns,
                never waiting on a step it does not depend on (the run held
                research two and a quarter minutes behind a stakeholder call)
  stakeholders  start after classification, not after the skeptic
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
sys.path.insert(0, os.path.join(ROOT, 'tests'))
import analyse  # noqa: E402
import anthropic_model as am  # noqa: E402
import model as model_mod  # noqa: E402
import pipeline  # noqa: E402
from test_research import FakeSdk, message, research_request  # noqa: E402
import types  # noqa: E402

B = types.SimpleNamespace
SECTION = 'The Administrator may issue guidance under 5 U.S.C. 552.'


def finding(n):
    return {'title': 'Finding %d about the guidance' % n, 'substance': 'Substance %d.' % n,
            'kind': 'defect', 'severity': 'minor', 'confidence': 'high', 'level': 'text',
            'sentences': [1], 'records': ['r1']}


class Timed(model_mod.Model):
    """Records when each call starts and ends; some steps are slow."""

    name = 'timed'

    def __init__(self, slow=None, findings=1):
        self.slow = dict(slow or {})
        self.findings = findings
        self.spans = []
        self.requests = []
        self.lock = threading.Lock()

    def complete(self, request):
        began = time.time()
        time.sleep(self.slow.get(request.step, 0.02))
        with self.lock:
            self.requests.append(request)
            self.spans.append((request.step, request.unit, began, time.time()))
        if request.step == 'P11':
            carried = json.loads(request.prompt.split('WRITTEN INPUT:\n')[1]
                                 .split('\n\nWRITE IN THIS REGISTER')[0])
            return json.dumps({'written': [{'id': i['id'], 'text': 'Written.'}
                                           for i in carried], 'held': []})
        if request.step in pipeline.FIND_STEPS:
            return json.dumps({'findings': [finding(n) for n in range(self.findings)]})
        return '{}'

    def first_start(self, step):
        return min(s[2] for s in self.spans if s[0] == step)

    def last_end(self, step):
        return max(s[3] for s in self.spans if s[0] == step)


def context(sections=3):
    return {'measure': 'SEC. 2. GUIDANCE.\n' + SECTION,
            'sections': dict(('sec%d' % n, SECTION) for n in range(1, sections + 1)),
            'skeptic_seed': 7}


class WritingIsBatched(unittest.TestCase):

    def test_batches_hold_at_most_the_batch_size_and_every_item(self):
        items = [{'id': 'F%02d' % n} for n in range(25)]
        got = pipeline.writing_units(items)
        self.assertEqual(sorted(got), ['write-01', 'write-02', 'write-03'])
        self.assertTrue(all(len(v) <= pipeline.WRITING_BATCH for v in got.values()))
        self.assertEqual(sorted(i['id'] for v in got.values() for i in v),
                         [i['id'] for i in items])

    def test_every_finding_is_written_across_the_batches(self):
        model = Timed(findings=4)
        report = pipeline.run(context(sections=3), model)
        p11 = [r for r in model.requests if r.step == 'P11']
        self.assertGreater(len(p11), 1, 'the writing step was sent one call')
        claims = analyse.apply_writing(analyse.claims_from(report), report, 'plain')
        survived = [c for c in claims if c.get('text')]
        self.assertEqual(len(survived), len(claims))


class OutputLimits(unittest.TestCase):

    def test_a_research_call_may_use_64000_and_any_other_32000(self):
        reply = message([B(type='text', text='{"answers": []}')])
        with FakeSdk([reply, message([B(type='text', text='{}')])]) as sdk:
            model = am.AnthropicModel()
            model.complete(research_request())
            model.complete(model_mod.Request('P04', 'sec1', model_mod.STRONG, 'p'))
        self.assertEqual([s['max_tokens'] for s in sdk.sent], [64000, 32000])


class NoStepWaitsOnAStepItDoesNotNeed(unittest.TestCase):

    def test_the_skeptic_does_not_wait_for_slow_stakeholders(self):
        model = Timed(slow={'P09': 0.6})
        pipeline.run(context(), model, workers=8)
        self.assertLess(model.first_start('P07'), model.last_end('P09'))

    def test_a_step_releases_its_units_without_waiting_for_another_steps_first(self):
        # Sixteen workers and a slower P09, not eight and 0.6 seconds: on
        # November 30, 2026 a busy continuous integration runner finished the
        # last P04 unit 0.15 seconds after P09, because the section units of
        # every finding step queued for eight workers. The claim is about what
        # P04's units wait for, not about a full pool.
        model = Timed(slow={'P09': 1.2})
        pipeline.run(context(sections=4), model, workers=16)
        p04 = sorted(s for s in model.spans if s[0] == 'P04')
        later = [s[2] for s in model.spans if s[0] == 'P04' and s[1] != p04[0][1]]
        self.assertLess(max(later), model.last_end('P09'))

    def test_stakeholders_start_with_the_finding_steps(self):
        # Sixteen workers, not eight: on November 24, 2026 a busy continuous
        # integration runner started P09 thirty milliseconds after the skeptic,
        # because every worker was taken by section units. The claim is about
        # what P09 waits for, not about a full pool.
        model = Timed(slow={'P09': 0.3})
        pipeline.run(context(), model, workers=16)
        self.assertLess(model.first_start('P09'), model.first_start('P07'))


if __name__ == '__main__':
    unittest.main()
