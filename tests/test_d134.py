"""D134: a problem that can harm people is found, rated, labelled and titled as one.

Project lead, November 19, 2026, on the Epstein Files Act's finding that the
Attorney General "may" hide survivors' identifying and medical information but
never must, which the second run rated important, labelled good to know and
titled "hide parts of records": "this is in fact an extremely egregious
oversight in terms of the fact that there are named entities who could be
severely harmed". The demo had rated it critical; its prompt's rating guidance
was lost when that prompt became separate steps. These hold:

  harm first    every finding step reports who could be harmed and how, and the
                house rules decide severity, kind and title from it
  the demo's    "a pattern match is not a finding" and the deciding questions on
  guidance      who holds an open choice are back in the house rules
  the skeptic   may raise a rating as well as lower one, on the same evidence
  set aside     what the skeptic drops is kept with its reasons, to be checked
  titles        are written for the reader by the writing step
  the law       a statement that overreaches is restated at the law's own
                strength and checked again, not the finding withheld
"""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import json
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, os.path.join(ROOT, 'tests'))
import analyse  # noqa: E402
import build_corpus  # noqa: E402
import current_law  # noqa: E402
import law_check  # noqa: E402
import model as model_mod  # noqa: E402
import pipeline  # noqa: E402
import test_law_check as tlc  # noqa: E402

MEASURE = ('SEC. 2. RELEASE.\n'
           '(a) The Attorney General may withhold records that contain victims\' names.\n')


class TheRulesStartFromWhoCouldBeHarmed(unittest.TestCase):

    def test_the_rules_carry_harm_kinds_titles_and_the_demos_guidance(self):
        # The rating rules are their own module since D135; titles stay in the style guide.
        rules = pipeline.house_rules() + pipeline.rating_rules()
        for words in ('Start from who could be harmed.',
                      'A title leads with the people affected',
                      'A pattern match is not a finding.',
                      'is the person or body who holds the choice someone the measure relies on, '
                      'or someone the measure is aimed at',
                      'a tradeoff is never critical',
                      'Officials may hide survivors\' names in the Epstein files, but they do not '
                      'have to.'):
            self.assertIn(words, rules)

    def test_every_finding_step_reports_who_could_be_harmed(self):
        for step in ('P04', 'P05', 'P06'):
            self.assertIn('"harm": who could be harmed', pipeline.load_prompt(step), step)
        self.assertIn('"harm"', pipeline.load_prompt(pipeline.PLAIN_REVIEW))

    def test_the_skeptic_is_shown_the_harm_and_may_raise(self):
        self.assertIn('harm', pipeline.FOR_THE_SKEPTIC)
        prompt = pipeline.load_prompt('P07')
        self.assertIn('"raised"', prompt)
        self.assertIn('raise it', prompt)

    def test_the_writer_writes_the_title(self):
        self.assertIn('"title": the finding\'s title written in the register',
                      pipeline.load_prompt('P11'))


class TheSkepticMayRaise(unittest.TestCase):

    finding = {'id': 'P04/sec2/1', 'severity': 'significant'}

    def verdict(self, **over):
        item = {'verdict': 'raised', 'case_against': 'Another provision may protect them.',
                'sentences': [2], 'severity': 'critical', 'why': 'Nothing requires it.'}
        item.update(over)
        return item

    def test_a_raise_with_evidence_to_a_higher_rating_is_accepted(self):
        got = pipeline.judge(self.verdict(), self.finding, MEASURE)
        self.assertTrue(got['accepted'], got['why_not'])
        self.assertEqual(got['severity'], 'critical')

    def test_a_raise_that_is_not_higher_is_refused(self):
        got = pipeline.judge(self.verdict(severity='minor'), self.finding, MEASURE)
        self.assertFalse(got['accepted'])

    def test_a_raise_pointing_at_nothing_is_refused(self):
        got = pipeline.judge(self.verdict(sentences=[]), self.finding, MEASURE)
        self.assertFalse(got['accepted'])

    def test_a_raised_finding_carries_the_new_rating_onward(self):
        findings = [dict(self.finding, title='t', substance='s')]
        report = [{'step': 'P07', 'results': [{'unit': 'pass-01', 'status': 'complete',
                                               'output': {'verdicts': [
                                                   dict(self.verdict(), id='P04/sec2/1')]}}]}]
        kept = pipeline.after_the_skeptic(findings, report,
                                          {'measure': MEASURE, 'skeptic_plan': {
                                              'order': ['P04/sec2/1'], 'repeat': [],
                                              'labels': {}, 'seed': 1}})
        self.assertEqual(kept[0]['severity'], 'critical')
        self.assertTrue(kept[0]['raised_by_skeptic'])


class WhatTheSkepticSetsAsideIsKept(unittest.TestCase):

    def test_the_record_holds_the_finding_and_the_skeptics_case(self):
        claims = [{'claim_id': 'P04/sec2/1', 'title': 'Survivors may be named',
                   'substance': 'It is allowed, not required.', 'kind': 'risk',
                   'severity': 'critical', 'harm': 'Survivors could be named.'}]
        review = {'by_finding': {'P04/sec2/1': {
            'verdict': 'dropped', 'accepted': True, 'passage': ['words'], 'missing': '',
            'case_against': 'Another law protects them.', 'why': 'Section 3 covers it.'}}}
        kept, dropped, set_aside = analyse.apply_skeptic(claims, review)
        self.assertEqual((kept, dropped), ([], ['P04/sec2/1']))
        self.assertEqual(set_aside[0]['severity'], 'critical')
        self.assertEqual(set_aside[0]['harm'], 'Survivors could be named.')
        self.assertEqual(set_aside[0]['skeptic']['why'], 'Section 3 covers it.')
        self.assertEqual(set_aside[0]['skeptic']['passage'], ['words'])


class TheWriterTitlesTheFinding(unittest.TestCase):

    def test_the_written_title_replaces_the_analysts_and_is_kept(self):
        claims = [{'claim_id': 'P04/sec2/1', 'title': 'The bill lets the Attorney General '
                   'hide parts of records but never requires it.'}]
        report = [{'step': 'P11', 'results': [{'status': 'complete', 'output': {'written': [
            {'id': 'P04/sec2/1', 'title': "Officials may hide survivors' names, but they do "
                                          "not have to.", 'text': 'Written.'}]}}]}]
        got = analyse.apply_writing(claims, report, 'plain')[0]
        self.assertEqual(got['title'], "Officials may hide survivors' names, but they do "
                                       "not have to.")
        self.assertTrue(got['title_as_found'].startswith('The bill lets'))


class AnOverreachIsRestatedNotWithheld(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.corpus = current_law.Corpus(build_corpus.build_from_fixtures(
            tlc.FIXTURES, os.path.join(cls.tmp, 'f.sqlite')))
        tlc.CORPUS = cls.corpus

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    class Law(tlc.Law):
        def __init__(self, second='supports', holds=True):
            tlc.Law.__init__(self, check=tlc.checked('more_hedged'))
            self.second = second
            self.holds = holds

        def complete(self, request):
            if request.step == law_check.STEP and request.unit.endswith('#restate'):
                self.requests.append(request)
                return json.dumps({'statements': [{'label': 'S1', 'statement':
                                                   'The law bars knowing disclosure by a '
                                                   'State motor vehicle office.'}],
                                   'rewritten': 'Restated substance.',
                                   'finding_still_holds': self.holds})
            if request.step == law_check.STEP and request.unit.endswith('#check2'):
                self.requests.append(request)
                return json.dumps(tlc.checked(self.second))
            return tlc.Law.complete(self, request)

    def test_a_restated_statement_the_checker_confirms_is_shown(self):
        result = tlc.run(self.Law(), corpus=self.corpus)
        found = tlc.ours(result)
        self.assertEqual(len(found), 1)
        law = found[0]['law_statements'][0]
        self.assertEqual(law['checker_verdict'], 'supports')
        self.assertIn('knowing disclosure', law['statement'])
        self.assertEqual(found[0]['substance'], 'Restated substance.')

    def test_one_still_not_confirmed_is_withheld(self):
        result = tlc.run(self.Law(second='more_hedged'), corpus=self.corpus)
        self.assertEqual(tlc.ours(result), [])

    def test_one_whose_finding_no_longer_holds_is_dropped(self):
        result = tlc.run(self.Law(holds=False), corpus=self.corpus)
        self.assertEqual(tlc.ours(result), [])
        self.assertEqual(len(result['shown_wrong_by_law']), 1)



class TheRatingRulesReachOnlyTheStepsThatRate(unittest.TestCase):
    """D135: broken out by role, not sent to every step."""

    def test_only_the_finding_steps_and_the_skeptic_get_them(self):
        marker = 'RATING RULES.'
        for step in pipeline.RUN_STEPS:
            try:
                prefix = pipeline.stable_prefix(step)
            except pipeline.PromptMissing:
                continue
            self.assertEqual(marker in prefix, step in pipeline.RATING_STEPS, step)

    def test_the_house_rules_no_longer_carry_them(self):
        rules = pipeline.house_rules()
        self.assertNotIn('Start from who could be harmed.', rules)
        self.assertNotIn('A pattern match is not a finding.', rules)
        self.assertIn('A title leads with the people affected', rules)

    def test_a_defect_is_not_called_a_mistake(self):
        rules = pipeline.rating_rules()
        # D143 (audit item C8): the demo's definitions; intent is still never asserted.
        self.assertIn('"defect" (an error on any reading)', rules)
        self.assertIn('Say nothing about whether a defect was intended', rules)
        self.assertNotIn('mistake', rules.lower())


if __name__ == '__main__':
    unittest.main()
