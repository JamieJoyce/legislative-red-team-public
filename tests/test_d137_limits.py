"""D137, part 1: four limits fixed and every limit a run reaches recorded.

The review of every prompt and setting for limits found most were never reached
on the Epstein Files Act, so they stay as safety nets, and four that were reached
or broke a rule are fixed: current law was cut at 6,000 characters (5 U.S.C. 552
is 50,808), research used its whole allowance of page reads, questions came back
at exactly the prompt's ceiling, and the writer hid findings it could not fit to
the style guide, against D84.
"""
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import analyse  # noqa: E402
import build_corpus  # noqa: E402
import current_law  # noqa: E402
import law_check  # noqa: E402
import model as model_mod  # noqa: E402
import pipeline  # noqa: E402

FIXTURES = os.path.join(ROOT, 'tests', 'data', 'current-law')


class CurrentLawIsGivenWhole(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.corpus = current_law.Corpus(build_corpus.build_from_fixtures(
            FIXTURES, os.path.join(cls.tmp, 'f.sqlite')))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_a_long_section_is_not_cut(self):
        row = self.corpus.get('5 U.S.C. 552')
        block = law_check.current_law_block({'measure': 'Under 5 U.S.C. 552.',
                                             'corpus': self.corpus})
        self.assertIn(row['text'][-200:], block)
        self.assertNotIn('the rest of this section is not shown', block)

    def test_what_the_total_leaves_out_is_named_and_recorded(self):
        was = law_check.CURRENT_LAW_TOTAL_CHARS
        law_check.CURRENT_LAW_TOTAL_CHARS = 10
        try:
            context = {'measure': 'Under 5 U.S.C. 552.', 'corpus': self.corpus}
            self.assertIn('not shown for length: 5 U.S.C. 552',
                          law_check.current_law_block(context))
            hits = analyse.limits_hit([], context)
            self.assertEqual(hits[0]['left_out'], ['5 U.S.C. 552'])
        finally:
            law_check.CURRENT_LAW_TOTAL_CHARS = was


class ResearchGoesDeeperAndSaysWhenItRunsOut(unittest.TestCase):

    def test_the_allowance_is_raised(self):
        tools = pipeline.RESEARCH_TOOLS['P08']
        self.assertEqual(tools[model_mod.WEB_SEARCH]['max_uses'], 10)
        self.assertEqual(tools[model_mod.WEB_FETCH]['max_uses'], 15)

    def test_a_call_that_used_its_whole_allowance_is_recorded(self):
        report = [{'step': 'P08', 'results': [{'unit': 'P06/measure/1', 'status': 'complete',
                                               'output': {}, 'research': {'counts': {
                                                   'web_search_requests': 3,
                                                   'web_fetch_requests': 15}}}]}]
        hits = analyse.limits_hit(report, {})
        self.assertEqual([(h['limit'], h['used'], h['allowed']) for h in hits],
                         [('web_fetch per call', 15, 15)])


class QuestionsAreNotCapped(unittest.TestCase):

    def test_the_prompt_asks_for_every_question_the_text_raises(self):
        prompt = pipeline.load_prompt('P03')
        self.assertNotIn('8 to 12', prompt)
        self.assertIn('as many as the measure calls for', prompt)


if __name__ == '__main__':
    unittest.main()
