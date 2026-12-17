"""D136 and D137: the whole-bill review ranks the measure, beside every lens at full depth.

D136 made one whole-bill call the finding step, replaced adversarial review with it,
retired interaction and capped section review. D137 reversed the losses at the
project lead's direction ("We NEVER want to sacrifice depth"): every lens runs again
at full depth, and the whole-bill review is a step of its own, PW, with no cap.
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))
import analyse  # noqa: E402
import pipeline  # noqa: E402

SECTION = 'The Attorney General may withhold records that name victims.'


def context(sections=3):
    return {'measure': 'SEC. 2. RELEASE.\n' + SECTION,
            'sections': dict(('sec%d' % n, SECTION) for n in range(1, sections + 1))}


class TheWholeBillReviewRunsBesideTheLenses(unittest.TestCase):

    def test_it_is_its_own_step_beside_every_lens(self):
        for step in ('P04', 'P05', 'P06', pipeline.WHOLE_BILL):
            self.assertIn(step, pipeline.RUN_STEPS)
            self.assertIn(step, pipeline.DEPENDS_ON['P07'])
        self.assertEqual(pipeline.RETIRED, ())

    def test_it_reads_every_finding_pattern_and_the_cited_law(self):
        for stage in ('S03_definitions', 'S07_interpretation', 'S09_adversarial'):
            self.assertIn(stage, pipeline.READS[pipeline.WHOLE_BILL])
        for want in ('measure', 'current_law'):
            self.assertIn(want, pipeline.DATA_FOR[pipeline.WHOLE_BILL])

    def test_it_ranks_with_no_cap(self):
        prompt = pipeline.load_prompt(pipeline.WHOLE_BILL)
        self.assertIn('Return every finding, the most serious first, with no limit', prompt)
        self.assertNotIn('at most 22', prompt.split('\n', 9)[-1])

    def test_its_rank_is_kept_on_the_finding(self):
        report = [{'step': pipeline.WHOLE_BILL, 'results': [{'unit': '', 'status': 'complete',
                   'output': {'findings': [{'rank': 1, 'title': 't', 'substance': 's',
                                            'sentences': [1]}]}}]}]
        self.assertEqual(analyse.claims_from(report)[0]['rank'], 1)


class EveryLensIsBackAtFullDepth(unittest.TestCase):

    def test_section_review_runs_once_per_section(self):
        self.assertEqual(pipeline.units_for('P04', context()), ['sec1', 'sec2', 'sec3'])
        self.assertNotIn('at most 10', pipeline.load_prompt('P04'))

    def test_interaction_and_adversarial_review_have_their_own_instructions(self):
        self.assertIn('how courts and agencies are likely to read its key terms',
                      pipeline.load_prompt('P05'))
        self.assertIn('the way a skilled adversary would', pipeline.load_prompt('P06'))


if __name__ == '__main__':
    unittest.main()
