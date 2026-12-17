"""D146: one follow-up call for a finding withheld for a missing passage, record or scope."""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))

import analyse  # noqa: E402
import gates  # noqa: E402
import model as model_mod  # noqa: E402
import pipeline  # noqa: E402
import recovery  # noqa: E402

TEXT = ('The Attorney General shall release the records within 30 days. '
        'The Attorney General may withhold the names of victims.')
SECTIONS = {'sec1': TEXT}
CONTEXT = {'measure': TEXT, 'sections': SECTIONS}


class Model(object):
    def __init__(self, reply):
        self.reply = reply
        self.requests = []

    def complete(self, request):
        self.requests.append(request)
        if isinstance(self.reply, Exception):
            raise self.reply
        return json.dumps(self.reply)


def finding(**over):
    claim = {'claim_id': 'P04/sec1/1', 'claim_kind': 'finding', 'step': 'P04', 'unit': 'sec1',
             'title': 'Victims names may be released', 'substance': 'The law says may.',
             'level': 'text', 'sentences': [], 'phrase': '', 'quotes': [],
             'records': [], 'strings': [], 'absence_scope': None}
    claim.update(over)
    return claim


def gate_input(claim):
    return {'text': TEXT, 'sections': dict(SECTIONS, measure=TEXT), 'claims': [claim],
            'run_strings': []}


def run(claim, reply):
    model = Model(reply)
    inputs = gate_input(claim)
    verdict = gates.run_gates(inputs)
    verdict, record = recovery.recover(inputs, verdict, CONTEXT, model, SECTIONS, 'v1', TEXT,
                                       analyse.anchor)
    return verdict, record, model


class AMissingPassageIsAskedForOnce(unittest.TestCase):
    def test_the_finding_is_shown_once_it_points_at_a_sentence(self):
        verdict, record, model = run(finding(), {'sentences': [2], 'phrase': 'may withhold'})
        self.assertEqual(len(model.requests), 1)
        self.assertTrue(model.requests[0].unit.endswith(recovery.SUFFIX))
        self.assertIn('P04/sec1/1', verdict['shown'])
        self.assertEqual(record[0]['supplied'], [1])
        self.assertTrue(record[0]['shown'])

    def test_a_reply_that_still_points_at_nothing_leaves_it_withheld(self):
        verdict, record, model = run(finding(), {'sentences': []})
        self.assertEqual(len(model.requests), 1)
        self.assertIn('P04/sec1/1', verdict['withheld'])
        self.assertFalse(record[0]['shown'])

    def test_a_missing_provision_may_answer_with_where(self):
        claim = finding(absence_scope='in_this_section')
        verdict, record, _ = run(claim, {'where': 'After the release deadline.'})
        self.assertIn('P04/sec1/1', verdict['shown'])
        self.assertEqual(claim['where'], 'After the release deadline.')

    def test_the_model_being_unavailable_is_recorded_not_raised(self):
        verdict, record, _ = run(finding(), model_mod.ModelUnavailable('down'))
        self.assertIn('P04/sec1/1', verdict['withheld'])
        self.assertIn('down', record[0]['problem'])


class B5AnOverwideAbsenceIsRestatedWithinScope(unittest.TestCase):
    def claim(self):
        return finding(sentences=[1], absence_scope='in_this_measure')

    def test_restated_to_what_the_step_read(self):
        claim = self.claim()
        analyse.anchor([claim], SECTIONS, 'v1', measure=TEXT)
        limit = pipeline.ABSENCE_SCOPE_LIMIT['P04']
        verdict, record, _ = run(claim, {'absence': limit, 'holds': True})
        self.assertEqual(claim['absence_scope'], limit)
        self.assertIn('P04/sec1/1', verdict['shown'])

    def test_not_restated_when_it_does_not_hold(self):
        claim = self.claim()
        analyse.anchor([claim], SECTIONS, 'v1', measure=TEXT)
        verdict, _, _ = run(claim, {'absence': pipeline.ABSENCE_SCOPE_LIMIT['P04'],
                                    'holds': False})
        self.assertIn('P04/sec1/1', verdict['withheld'])


class OnlyTheseThreeGatesAreAsked(unittest.TestCase):
    def test_a_finding_with_another_failure_is_not_asked(self):
        claim = finding(world_claims=[{'statement': 'Treasury holds records.', 'source': '',
                                       'date': ''}])
        verdict, record, model = run(claim, {'sentences': [2]})
        self.assertEqual(model.requests, [])
        self.assertEqual(record, [])

    def test_a_cue_is_not_asked(self):
        cue = {'claim_id': 'P09/cue/1', 'claim_kind': 'cue', 'records': [], 'strings': []}
        _, record, model = run(cue, {'records': ['x']})
        self.assertEqual(model.requests, [])

    def test_an_invented_pattern_id_is_refused(self):
        claim = finding(sentences=[2], records=[{'rec_id': 'x', 'index_version': ''}])
        analyse.anchor([claim], SECTIONS, '', measure=TEXT)
        for record in claim['records']:
            record['index_version'] = ''
        verdict, record, model = run(claim, {'records': ['not-a-pattern-it-was-given']})
        self.assertEqual(len(model.requests), 1)
        self.assertEqual(record[0]['supplied'], [])
        self.assertIn('P04/sec1/1', verdict['withheld'])


if __name__ == '__main__':
    unittest.main()
