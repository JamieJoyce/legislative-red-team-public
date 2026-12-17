"""D142: held findings shown with their question (B2), and cues shown (A4)."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))

import analyse  # noqa: E402
import gates  # noqa: E402


def cue(**over):
    base = {'pattern_id': 'no-comparative-print',
            'fact_plain': 'The bill came with no document showing how it changes current law.',
            'fact_professional': 'No comparative print accompanied the measure.',
            'provenance': 'Congress.gov bill record',
            'question_plain': 'Can a reader see what the bill changes without piecing it together?',
            'question_professional': 'Is a comparative print available to members before the vote?',
            'records': ['rec-001']}
    base.update(over)
    return base


def report(cues):
    return [{'step': 'P09', 'results': [{'status': 'complete', 'output': {'cues': cues}}]}]


class A4CuesAreReadAndChecked(unittest.TestCase):
    def test_a_good_cue_becomes_a_cue_claim(self):
        claims, refused = analyse.cue_claims(report([cue()]), 'v1')
        self.assertEqual(refused, {})
        self.assertEqual(claims[0]['claim_kind'], 'cue')
        self.assertEqual(claims[0]['records'], [{'rec_id': 'rec-001', 'index_version': 'v1'}])

    def test_a_cue_that_asserts_is_refused(self):
        _, refused = analyse.cue_claims(report([cue(question_plain='The bill has no print.')]))
        self.assertIn('P09/cue/1', refused)

    def test_a_cue_with_a_severity_is_refused(self):
        _, refused = analyse.cue_claims(report([cue(severity='critical')]))
        self.assertIn('P09/cue/1', refused)

    def test_a_cue_with_no_record_is_refused(self):
        _, refused = analyse.cue_claims(report([cue(records=[])]))
        self.assertIn('P09/cue/1', refused)

    def test_gate_2_still_holds_a_cue_to_its_record(self):
        claims, _ = analyse.cue_claims(report([cue()]), '')
        verdict = gates.run_gates({'claims': claims})
        self.assertIn('P09/cue/1', verdict['withheld'])

    def test_a_cue_that_passes_is_shown_with_no_severity(self):
        claims, _ = analyse.cue_claims(report([cue()]), 'v1')
        verdict = gates.run_gates({'claims': claims})
        shown = analyse.shown_cues(claims, verdict['shown'])
        self.assertEqual(len(shown), 1)
        self.assertNotIn('severity', shown[0])
        self.assertTrue(shown[0]['question_plain'].endswith('?'))

    def test_no_cues_means_an_empty_list(self):
        claims, refused = analyse.cue_claims([])
        self.assertEqual((claims, refused), ([], {}))


class B2TheHeldQuestionIsAboutPlausibility(unittest.TestCase):
    def test_the_skeptic_example_is_the_lead_question(self):
        with open(os.path.join(ROOT, 'api', 'prompts', 'P07.txt'), encoding='utf-8') as handle:
            text = handle.read()
        self.assertIn('Would other agencies outside of the Justice Department potentially '
                      'hold Epstein records?', text)
        self.assertNotIn('Which agencies outside the department hold these records?', text)


if __name__ == '__main__':
    unittest.main()
