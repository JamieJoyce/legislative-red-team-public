"""D147: classification (D1), purpose and promises (D2), questions (D3) and conflicts (D4)."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))

import pipeline  # noqa: E402

MEASURE = 'It is the sense of the House that records should be public.'
CARRY = {'classification': {'force': 'none'},
         'purpose': {'promises': [{'p': 'Release the records', 'v': 'paper'}]},
         'questions': [{'q': 'Who holds the records?', 'a': 'The Treasury may.'}]}


def context(register='plain'):
    return {'measure': MEASURE, 'sections': {'sec1': MEASURE}, 'register': register,
            'carry': dict(CARRY)}


class D1TheDemoRuleOnForce(unittest.TestCase):
    def test_every_finding_step_reads_the_classification_and_the_rule(self):
        for step in ('P03', 'P04', 'P05', 'P06', pipeline.WHOLE_BILL):
            unit = 'sec1' if step == 'P04' else ''
            text = pipeline.data_section(step, context(), unit)
            self.assertIn('CLASSIFICATION: {"force": "none"}', text, step)
            self.assertIn(pipeline.NO_FORCE_RULE, text, step)

    def test_the_rule_is_the_demos_word_for_word(self):
        with open(os.path.join(ROOT, 'evaluation-set', 'runner', 'prompts', 'p2.txt'),
                  encoding='utf-8') as handle:
            self.assertIn(pipeline.NO_FORCE_RULE, handle.read())


class D2PurposeAndBrokenPromises(unittest.TestCase):
    def test_finding_steps_read_the_purpose_and_promises(self):
        text = pipeline.data_section('P05', context())
        self.assertIn('PURPOSE AND PROMISES:', text)
        self.assertIn('Release the records', text)
        self.assertIn(pipeline.PURPOSE_RULE, text)

    def test_a_broken_promise_becomes_a_finding(self):
        body = pipeline.load_prompt('P02')
        self.assertIn('"findings"', body)
        self.assertIn('A gap between a promise and the text is a finding', body)
        self.assertIn('Do not call it a broken promise', body)
        self.assertIn('"paper", "partly", "absent" or "contradicted"', body)
        self.assertIn('P02', pipeline.FIND_STEPS)
        self.assertIn('P02', pipeline.RATING_STEPS)

    def test_carry_forward_carries_the_purpose_and_the_questions(self):
        report = [{'step': 'P02', 'results': [{'status': 'complete', 'unit': '',
                                               'output': {'stated': [], 'promises': [{'p': 'x'}]}}]},
                  {'step': 'P03', 'results': [{'status': 'complete', 'unit': '',
                                               'output': {'questions': [{'q': 'y?'}]}}]}]
        ctx = {'measure': MEASURE}
        pipeline.carry_forward(ctx, report)
        self.assertEqual(ctx['carry']['purpose']['promises'], [{'p': 'x'}])
        self.assertEqual(ctx['carry']['questions'], [{'q': 'y?'}])


class D3QuestionsOnlyInProfessional(unittest.TestCase):
    def test_plain_runs_do_not_send_or_wait_for_them(self):
        self.assertNotIn('YOUR EARLIER QUESTIONS AND ANSWERS', pipeline.data_section('P06', context('plain')))
        self.assertNotIn('P03', pipeline.depends_on('P06', {'register': 'plain'}))

    def test_professional_runs_do(self):
        text = pipeline.data_section('P06', context('professional'))
        self.assertIn('Who holds the records?', text)
        self.assertIn('P03', pipeline.depends_on(pipeline.WHOLE_BILL, {'register': 'professional'}))


class D4ConflictsBecomeRatedFindings(unittest.TestCase):
    def test_the_conflicts_step_returns_findings_with_safeguards(self):
        body = pipeline.load_prompt(pipeline.CONFLICTS)
        self.assertIn('"findings"', body)
        self.assertIn('"safeguards"', body)
        self.assertIn('A second way to enforce the measure, such as a right to sue.', body)
        self.assertIn(pipeline.CONFLICTS, pipeline.FIND_STEPS)
        self.assertIn(pipeline.CONFLICTS, pipeline.RATING_STEPS)
        self.assertIn(pipeline.CONFLICTS, pipeline.DEPENDS_ON[pipeline.SKEPTIC_STEP])


if __name__ == '__main__':
    unittest.main()
