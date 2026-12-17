"""Statements of law, checked against the official text before anyone reads them (D127).

On the first real run, a finding said what 18 U.S.C. 2256 defines "as best known
without checking the current code", and nothing checked it: gates 6 to 8 read
only the statements a step declared, and this one was in the prose. These hold:

  the form       a finding that cites the Code or the CFR, names outside law, or
                 says it did not check, is sent to PL; one that does none of
                 these is not
  the lookup     each citation is the corpus's own section, in force, or a
                 recorded reason it is not; nothing is searched or recalled
  the judge      points at lines and never types the law; a pointer at a law it
                 was not given is refused and the statement counts as unchecked
  the checker    is a separate call that sees each statement and its passage,
                 and not the finding or the judge's reasoning
  the claim      carries each statement into gates 6, 7 and 8 and is shown
                 only if the checker confirms it; is written from the rewrite;
                 is withheld when it depends on a statement nobody could check;
                 and is dropped, with the passage, when the checked law shows it
                 is wrong
  research       a research answer that states the law gets the separate check
                 it never had, and the corpus record gate 8 asks for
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
import analyse  # noqa: E402
import build_corpus  # noqa: E402
import current_law  # noqa: E402
import law_check  # noqa: E402
import model as model_mod  # noqa: E402
import pipeline  # noqa: E402

FIXTURES = os.path.join(ROOT, 'tests', 'data', 'current-law')
TMP = None
CORPUS = None

DPPA = '18 U.S.C. 2721'
TEXT = ('SEC. 2. DRIVER RECORDS.\n'
        '(a) The Secretary shall publish guidance on driver records under 18 U.S.C. 2721.\n')

FINDING = {'title': 'The guidance relies on a federal rule it does not describe',
           'substance': 'The bill cites 18 U.S.C. 2721. As best known without checking, that '
                        'law may only cover State employees.',
           'kind': 'notice', 'severity': 'minor', 'confidence': 'medium', 'level': 'text',
           'sentences': [1], 'records': ['r1'], 'outside_law': [DPPA]}

STATEMENT = ('Under 18 U.S.C. 2721(a), a State department of motor vehicles and its '
             'officers, employees and contractors may not knowingly disclose personal '
             'information from motor vehicle records.')
REWRITTEN = ('The bill cites 18 U.S.C. 2721. That law bars a State department of motor '
             'vehicles and its officers, employees and contractors from knowingly '
             'disclosing personal information from motor vehicle records.')


def setUpModule():
    global TMP, CORPUS
    TMP = tempfile.mkdtemp()
    path = build_corpus.build_from_fixtures(FIXTURES, os.path.join(TMP, 'fixture.sqlite'))
    CORPUS = current_law.Corpus(path)


def tearDownModule():
    shutil.rmtree(TMP, ignore_errors=True)


def judged(statements=None, unchecked=(), rewritten=REWRITTEN, depends=False):
    return {'statements': statements if statements is not None else [
        {'statement': STATEMENT, 'candidate': 'C1', 'lines': [2], 'phrase': ''}],
        'unchecked': list(unchecked), 'rewritten': rewritten,
        'depends_on_unchecked': depends}


def checked(*verdicts):
    return {'checks': [{'statement': 'S%d' % n, 'verdict': v, 'why': 'the words say so'}
                       for n, v in enumerate(verdicts, 1)]}


class Law(model_mod.Model):
    """One finding from P04; PL's two calls answered by what the test sets."""

    name = 'law'

    def __init__(self, judge=None, check=None, finding=FINDING):
        self.judge = judge if judge is not None else judged()
        self.check = check if check is not None else checked('supports')
        self.finding = finding
        self.requests = []

    def complete(self, request):
        self.requests.append(request)
        if request.step == law_check.STEP:
            if request.unit.endswith('#' + law_check.CHECK_PART):
                return json.dumps(self.check)
            return json.dumps(self.judge)
        if request.step == 'P04':
            return json.dumps({'findings': [dict(self.finding)]})
        if request.step == 'P11':
            carried = json.loads(request.prompt.split('WRITTEN INPUT:\n')[1]
                                 .split('\n\nWRITE IN THIS REGISTER')[0])
            return json.dumps({'written': [{'id': i['id'], 'text': i['substance']}
                                           for i in carried], 'held': []})
        return '{}'

    def calls(self, part=''):
        return [r for r in self.requests if r.step == law_check.STEP and
                (r.unit.endswith('#' + part) if part else '#' not in r.unit)]

    def written(self):
        p11 = [r for r in self.requests if r.step == 'P11']
        if not p11:
            return []
        return json.loads(p11[0].prompt.split('WRITTEN INPUT:\n')[1]
                          .split('\n\nWRITE IN THIS REGISTER')[0])

    def spent(self):
        return 0.0


def run(the_model, corpus=None):
    return analyse.analyse(TEXT, the_model, index_version='test-index',
                           corpus=CORPUS if corpus is None else corpus)


def ours(result):
    return [f for f in result['findings'] if f['step'] == 'P04']


def failures(result, gate):
    return [f for f in result['gate_failures'] if f['gate'] == gate]


class CitationsAreReadByForm(unittest.TestCase):

    def test_the_forms_a_finding_uses(self):
        self.assertEqual(law_check.citations_in(
            'defined under 18 U.S.C. 2256(8) and section 2721 of title 18, United States '
            'Code, and 16 C.F.R. 312.5, and 42 U.S.C. 2000ee-2, and 18 USC 2252-2252A'),
            ['18 U.S.C. 2256', '42 U.S.C. 2000ee-2', '18 U.S.C. 2252-2252A',
             '18 U.S.C. 2721', '16 CFR 312.5'])

    def test_a_finding_about_the_measure_alone_is_not_sent(self):
        self.assertFalse(law_check.needs_check({'title': 'No deadline',
                                                'substance': 'The section sets no date.'}))

    def test_a_citation_a_named_law_or_a_hedge_is_sent(self):
        self.assertTrue(law_check.needs_check({'substance': 'Under 5 U.S.C. 552 it is open.'}))
        self.assertTrue(law_check.needs_check({'substance': 'x', 'outside_law': ['FOIA']}))
        self.assertTrue(law_check.needs_check(
            {'substance': 'As best known without checking the current code, it defines it.'}))


class TheLookupIsTheCorpusOrAReason(unittest.TestCase):

    def test_a_section_in_force_is_found(self):
        found, missing = law_check.resolve(CORPUS, [DPPA])
        self.assertEqual([r['citation'] for r in found], [DPPA])
        self.assertEqual(missing, [])

    def test_a_section_not_in_the_corpus_is_recorded_not_guessed(self):
        found, missing = law_check.resolve(CORPUS, ['18 U.S.C. 2256'])
        self.assertEqual(found, [])
        self.assertIn('no section with this citation', missing[0]['why'])

    def test_a_range_is_tried_as_its_two_ends(self):
        found, missing = law_check.resolve(CORPUS, ['18 U.S.C. 2702-2721'])
        self.assertEqual([r['citation'] for r in found], ['18 U.S.C. 2702', DPPA])
        self.assertEqual(missing, [])

    def test_no_corpus_is_said(self):
        found, missing = law_check.resolve(None, [DPPA])
        self.assertEqual(found, [])
        self.assertIn('no current-law corpus', missing[0]['why'])


class AConfirmedStatementIsShown(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.model = Law()
        cls.result = run(cls.model)
        cls.finding = ours(cls.result)[0]

    def test_the_finding_is_shown_and_passes_gates_6_to_8(self):
        self.assertEqual(len(ours(self.result)), 1)
        for gate in (6, 7, 8):
            self.assertEqual(failures(self.result, gate), [], gate)

    def test_it_carries_the_statement_with_the_passage_from_the_official_text(self):
        law = self.finding['law_statements'][0]
        self.assertEqual(law['citation'], DPPA)
        self.assertIn('shall not knowingly disclose', law['quoted_passage'])
        self.assertIn(law['quoted_passage'], self.result['authorities'][law['authority_sha256']])
        self.assertEqual((law['written_by'], law['checked_by']),
                         (law_check.WRITER, law_check.CHECKER))
        self.assertEqual((law['rec_id'], law['record_status']), ('corpus:' + DPPA, 'current'))

    def test_the_writing_step_is_given_the_rewrite_not_the_hedge(self):
        self.assertEqual([i['substance'] for i in self.model.written()], [REWRITTEN])
        self.assertEqual(self.finding['substance'], REWRITTEN)
        self.assertNotIn('without checking', self.finding['text'])

    def test_the_judge_is_shown_the_cited_section_with_numbered_lines(self):
        prompt = self.model.calls()[0].prompt
        self.assertIn('C1  %s' % DPPA, prompt)
        self.assertIn('[2] (a) In General.', prompt)

    def test_the_checker_does_not_see_the_finding_or_the_judges_reasoning(self):
        prompt = self.model.calls(law_check.CHECK_PART)[0].prompt
        self.assertIn(STATEMENT, prompt)
        self.assertNotIn('As best known', prompt)
        self.assertNotIn(REWRITTEN, prompt)

    def test_the_result_says_what_the_check_did(self):
        self.assertEqual(self.result['law_check']['findings_checked'], 1)
        self.assertEqual(self.result['law_check']['confirmed'], 1)
        self.assertEqual(self.result['law_check']['rewritten'], 1)

    def test_it_runs_after_the_skeptic_and_before_the_writing(self):
        order = pipeline.order()
        self.assertLess(order.index('P07'), order.index(law_check.STEP))
        self.assertLess(order.index(law_check.STEP), order.index('P11'))


class WhatIsNotConfirmedIsNotShown(unittest.TestCase):

    def test_a_statement_the_checker_does_not_confirm_withholds_the_finding(self):
        for verdict in ('contradicts', 'does_not_address', 'more_hedged'):
            result = run(Law(check=checked(verdict)))
            self.assertEqual(ours(result), [], verdict)
            self.assertTrue(failures(result, 7), verdict)

    def test_a_checker_that_says_nothing_withholds_it_too(self):
        result = run(Law(check={'checks': []}))
        self.assertEqual(ours(result), [])

    def test_a_finding_that_rests_on_an_unchecked_statement_is_shown_labeled(self):
        """D143 (audit item B3): shown, labeled, no longer withheld by gate 6."""
        result = run(Law(judge=judged(statements=[], rewritten='',
                                      unchecked=['That law defines child pornography.'],
                                      depends=True)))
        self.assertEqual([f['unchecked_law'] for f in ours(result)],
                         [['That law defines child pornography.']])
        self.assertFalse(failures(result, 6))

    def test_an_unchecked_statement_the_finding_stands_without_is_taken_out(self):
        model = Law(judge=judged(statements=[], unchecked=['It may cover employees only.'],
                                 rewritten='The bill cites 18 U.S.C. 2721.'))
        result = run(model)
        self.assertEqual([f['substance'] for f in ours(result)],
                         ['The bill cites 18 U.S.C. 2721.'])

    def test_a_pointer_at_a_law_it_was_not_given_is_refused(self):
        model = Law(judge=judged(statements=[{'statement': 'It says so.', 'candidate': 'C9',
                                              'lines': [1]}], depends=True))
        result = run(model)
        # D143: the refused statement is not shown as checked law; the finding is
        # shown, labeled as resting on it.
        self.assertEqual([f['unchecked_law'] for f in ours(result)], [['It says so.']])
        self.assertFalse(any(l.get('statement') == 'It says so.'
                             for f in ours(result) for l in f.get('law_statements') or []))
        self.assertEqual(model.calls(law_check.CHECK_PART), [],
                         'nothing was left to check, so no checker call is paid for')

    def test_a_line_it_was_not_shown_is_refused(self):
        model = Law(judge=judged(statements=[{'statement': STATEMENT, 'candidate': 'C1',
                                              'lines': [9999]}], depends=True))
        # D143: refused as checked law; the finding is shown, labeled as resting on it.
        shown = ours(run(model))
        self.assertEqual([f['unchecked_law'] for f in shown], [[STATEMENT]])
        self.assertFalse(any(l.get('statement') == STATEMENT
                             for f in shown for l in f.get('law_statements') or []))


class TheLawCanShowAFindingIsWrong(unittest.TestCase):

    def judge(self):
        return judged(statements=[{'statement': STATEMENT, 'candidate': 'C1', 'lines': [2],
                                   'undermines': True}])

    def test_a_confirmed_undermining_statement_drops_the_finding_with_the_passage(self):
        model = Law(judge=self.judge())
        result = run(model)
        self.assertEqual(ours(result), [])
        gone = result['shown_wrong_by_law'][0]
        self.assertEqual(gone['shown_wrong_by'][0]['citation'], DPPA)
        self.assertIn('shall not knowingly disclose', gone['shown_wrong_by'][0]['quoted_passage'])
        self.assertEqual(model.written(), [], 'the writer was asked to write a wrong finding')

    def test_one_the_checker_does_not_confirm_drops_nothing_but_is_still_not_shown(self):
        result = run(Law(judge=self.judge(), check=checked('does_not_address')))
        self.assertEqual(result['shown_wrong_by_law'], [])
        self.assertEqual(ours(result), [])


class AFindingWithNoLawIsNotChecked(unittest.TestCase):

    def test_no_call_is_made(self):
        plain = dict(FINDING, substance='The section sets no date.', outside_law=[])
        model = Law(finding=plain)
        result = run(model)
        self.assertEqual(model.calls(), [])
        self.assertEqual(len(ours(result)), 1)


class AResearchAnswerGetsTheSeparateCheck(unittest.TestCase):

    PASSAGE = 'shall not knowingly disclose or otherwise make available to any person'

    def answer(self, url='https://uscode.house.gov/view.xhtml?req=18-2721'):
        return {'claim_id': 'P06/measure/1#inq1', 'claim_kind': 'inquiry_answer',
                'law_statements': [{'statement': 'It bars disclosure.', 'citation': url,
                                    'url': url, 'quoted_passage': self.PASSAGE,
                                    'written_by': 'P08', 'checked_by': '',
                                    'checker_verdict': None, 'rec_id': '',
                                    'record_status': None}]}

    def run_answer(self, verdict):
        carried = {'kind': 'answer', 'id': 'P06/measure/1#inq1',
                   'statements': [{'statement': 'It bars disclosure under 18 U.S.C. 2721.',
                                   'citation': 'https://uscode.house.gov/x',
                                   'passage': self.PASSAGE, 'around': self.PASSAGE,
                                   'record_citations': [DPPA]}]}
        context = {'carry': {'law_claims': {carried['id']: carried}}, 'corpus': CORPUS}
        model = Law(check=checked(verdict))
        result = law_check.run_unit(carried['id'], context, model)
        report = [{'step': law_check.STEP, 'results': [result]}]
        answer = self.answer()
        law_check.attach([], [answer], report)
        return answer['law_statements'][0], model

    def test_a_confirmed_answer_gets_the_checker_and_the_current_record(self):
        law, model = self.run_answer('supports')
        self.assertEqual(len(model.calls(law_check.CHECK_PART)), 1)
        self.assertEqual(model.calls(), [], 'an answer needs no judge')
        self.assertEqual((law['checked_by'], law['checker_verdict']),
                         (law_check.CHECKER, 'supports'))
        self.assertEqual((law['rec_id'], law['record_status']), ('corpus:' + DPPA, 'current'))

    def test_a_passage_not_in_the_corpus_gets_no_record(self):
        self.assertIsNone(law_check.corpus_record(CORPUS, [DPPA], 'words found nowhere'))

    def test_the_verdict_is_carried_whatever_it_is(self):
        law, _ = self.run_answer('contradicts')
        self.assertEqual(law['checker_verdict'], 'contradicts')


class TheQuoteCoversTheNewCalls(unittest.TestCase):

    def test_the_step_is_quoted(self):
        rows = analyse.plan_for({'measure': TEXT, 'sections': {'sec2/a': TEXT}})
        row = next(r for r in rows if r['step'] == law_check.STEP)
        self.assertGreaterEqual(row['units'], law_check.CALLS_PER_CLAIM)
        self.assertTrue(row['assumed'])


if __name__ == '__main__':
    unittest.main()


class TheStatutesAtLargeAreCitedAndFound(unittest.TestCase):
    """D130: a public law's sections, as enacted, from the Statutes at Large."""

    def test_public_law_citations_are_read_in_their_usual_forms(self):
        self.assertEqual(law_check.citations_in(
            'section 3 of Public Law 118\u20132, Pub. L. 116-283, sec. 6305, and P.L. 99-272'),
            ['Pub. L. 118-2, sec. 3', 'Pub. L. 116-283, sec. 6305', 'Pub. L. 99-272'])

    def test_a_section_of_a_public_law_is_found_as_enacted(self):
        found, missing = law_check.resolve(CORPUS, ['Pub. L. 118-2, sec. 3'])
        self.assertEqual([r['citation'] for r in found], ['Pub. L. 118-2, sec. 3'])
        self.assertEqual(found[0]['source'], 'stat')
        self.assertIn('COVID', found[0]['heading'] + found[0]['text'])
        self.assertIn('as enacted', CORPUS.source_version('stat'))

    def test_a_whole_public_law_is_named_as_such(self):
        _, missing = law_check.resolve(CORPUS, ['Pub. L. 118-2'])
        self.assertIn('whole public law', missing[0]['why'])

    def test_the_absence_search_reaches_the_statutes_when_the_corpus_holds_them(self):
        self.assertIn('stat', CORPUS.present())
        self.assertNotIn('United States Statutes at Large',
                         current_law.not_searched_for(CORPUS))
