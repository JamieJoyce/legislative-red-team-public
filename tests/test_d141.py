"""D141: the project lead's first rulings on the methods audit (docs/methods-audit.md).

Each test holds one ruled change in place, so a later edit cannot quietly undo it.
"""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))

import pipeline  # noqa: E402


def prompt(name):
    with open(os.path.join(ROOT, 'api', 'prompts', name), encoding='utf-8') as handle:
        return pipeline.strip_comments(handle.read())


class A1TheWholeBillReviewKeepsSharedLimits(unittest.TestCase):
    def test_the_shared_limit_clause_is_gone(self):
        self.assertNotIn('every law of this kind shares', prompt('PW.txt'))


class A2OnlyStepsWithoutToolsAreToldTheyCannotBrowse(unittest.TestCase):
    def test_the_placeholder_is_always_filled(self):
        for browses in (False, True):
            self.assertNotIn('{{BROWSING}}', pipeline.house_rules(browses))

    def test_a_step_with_no_tools_cannot_browse(self):
        self.assertIsNone(pipeline.tools_for('P04', {}))
        prefix = pipeline.stable_prefix('P04', context={})
        self.assertIn(pipeline.NO_BROWSING, prefix)
        self.assertNotIn(pipeline.BROWSING, prefix)

    def test_a_research_step_is_told_it_fetched_its_facts(self):
        for step in ('P08', 'P09'):
            prefix = pipeline.stable_prefix(step, context={})
            self.assertIn(pipeline.BROWSING, prefix, step)
            self.assertNotIn(pipeline.NO_BROWSING, prefix, step)

    def test_the_questions_step_follows_the_research_depth(self):
        deep = pipeline.stable_prefix('P03', context={'research': 'deep'})
        quick = pipeline.stable_prefix('P03', context={'research': 'quick'})
        self.assertIn(pipeline.BROWSING, deep)
        self.assertIn(pipeline.NO_BROWSING, quick)


class A5TheQuestionsStepGetsTheRatingRules(unittest.TestCase):
    def test_p03_is_a_rating_step(self):
        self.assertIn('P03', pipeline.RATING_STEPS)
        self.assertIn(pipeline.rating_rules(), pipeline.stable_prefix('P03', context={}))


class B10EveryFittingPatternIsApplied(unittest.TestCase):
    def test_the_demo_sentence_is_back_word_for_word(self):
        sentence = 'Apply every one that fits this measure whatever its subject:'
        with open(os.path.join(ROOT, 'evaluation-set', 'runner', 'prompts', 'p2.txt'),
                  encoding='utf-8') as handle:
            self.assertTrue(sentence in handle.read())
        block = pipeline.knowledge_block('P04')
        self.assertTrue(block and sentence in block)


class C1TheSkepticHasNoQuota(unittest.TestCase):
    def test_no_quota_and_no_restatement_drop(self):
        text = prompt('P07.txt')
        self.assertNotIn('expected to drop', text)
        self.assertNotIn('restates another finding', text)


class C7AllFifteenMechanismsAreBack(unittest.TestCase):
    def test_each_demo_mechanism_line_is_in_the_rating_rules_word_for_word(self):
        with open(os.path.join(ROOT, 'evaluation-set', 'runner', 'prompts', 'p2.txt'),
                  encoding='utf-8') as handle:
            lines = handle.read().split('\n')
        start = [i for i, line in enumerate(lines) if line.startswith('open_term: ')][0]
        mechanisms = lines[start:start + 15]
        self.assertTrue(mechanisms[-1].startswith('insider_role: '))
        rules = pipeline.rating_rules()
        for line in mechanisms:
            self.assertIn(line, rules)


class C12ConsolidationKeepsTheClearestWording(unittest.TestCase):
    def test_keep_is_not_the_most_hedged(self):
        text = prompt('PK.txt')
        self.assertIn('most clearly and correctly, not the most hedged', text)
        self.assertNotIn('most specific and complete', text)


if __name__ == '__main__':
    unittest.main()
