"""D130: interaction gets the law, every claim of absence is searched, and a time estimate.

  interaction    P05 is shown the current official text of the sections the
                 measure cites or amends, points at sentences, and returns
                 findings, which reach the skeptic, the gates and the reader.
                 Before D130 its "readings" and "interactions" were read by
                 nothing.
  absence        a research answer that says no law supplies something, and a
                 bigger-picture row marked partly or untouched, are searched by
                 P10 like a finding (substep 6.10.1). A row's reach is set by
                 what the search found (6.10.6), and the bigger picture reaches
                 the live screen only after that.
  time           the run's expected length, from measured calls and the
                 dependency graph, is sent with the text (M1 step 10).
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
import timing  # noqa: E402

FIXTURES = os.path.join(ROOT, 'tests', 'data', 'current-law')
TMP = None
CORPUS = None
DPPA = '18 U.S.C. 2721'
TEXT = ('SEC. 2. DRIVER RECORDS.\n'
        '(a) The Secretary shall study driver records and report under 18 U.S.C. 2721.\n')

FRAME = {'claim_actor': 'State department of motor vehicles',
         'claim_duty': 'not disclose',
         'claim_subject': 'personal information in motor vehicle records',
         'terms': {'actor': ['state department of motor vehicles', 'officer', 'employee'],
                   'duty': ['disclose', 'make available'],
                   'subject': ['motor vehicle record', 'personal information']}}

ROWS = [{'part': 'Sale of driver data by State offices', 'reach': 'untouched',
         'note': 'No federal law stops a State motor vehicle office from selling driver data.',
         'claims_absence': True, 'about_law': True},
        {'part': 'Study of driver records', 'reach': 'reached',
         'note': 'The bill orders the study.'}]


def setUpModule():
    global TMP, CORPUS
    TMP = tempfile.mkdtemp()
    CORPUS = current_law.Corpus(build_corpus.build_from_fixtures(
        FIXTURES, os.path.join(TMP, 'fixture.sqlite')))


def tearDownModule():
    shutil.rmtree(TMP, ignore_errors=True)


def dppa_label():
    found = CORPUS.search(current_law.terms_from(FRAME))
    return next(c['label'] for c in found['candidates'] if c['citation'] == DPPA)


class Mapped(model_mod.Model):
    """P09 returns a bigger picture; P10 answers what the test sets."""

    name = 'mapped'

    def __init__(self, verdict='none_found', checked=None, rows=ROWS):
        self.verdict = verdict
        self.checked = checked
        self.rows = rows
        self.requests = []
        self.events = []

    def complete(self, request):
        self.requests.append(request)
        if request.step == 'P09':
            return json.dumps({'stakeholders': [], 'cues': [],
                               'bigger': {'issue': 'Driver privacy',
                                          'lead': 'Even if this worked exactly as written, '
                                                  'States could still sell driver data.',
                                          'map': self.rows}})
        if request.step == 'P10':
            if request.unit.endswith('#frame'):
                return json.dumps(FRAME)
            if request.unit.endswith('#check'):
                return json.dumps(self.checked)
            provisions = [] if self.verdict == 'none_found' else [
                {'candidate': dppa_label(), 'lines': [2], 'phrase': '',
                 'binds_actor': 'a State department of motor vehicles',
                 'reach_note': 'It bars disclosure of personal information, with exceptions.'}]
            return json.dumps(dict(FRAME, verdict=self.verdict, provisions=provisions,
                                   rewritten='State offices are partly covered.'))
        return '{}'

    def spent(self):
        return 0.0


def run(model):
    return analyse.analyse(TEXT, model, index_version='test-index', corpus=CORPUS,
                           on_event=lambda kind, data: model.events.append((kind, data)))


def check(*found):
    return {'checks': [{'provision': 'P%d' % n, 'finding': f, 'why': 'the words'}
                       for n, f in enumerate(found, 1)]}


class InteractionIsGivenTheLawAndReturnsFindings(unittest.TestCase):

    def test_the_prompt_carries_the_cited_section_and_the_numbered_measure(self):
        prompt = pipeline.prompt_for('P05', {'measure': TEXT, 'sections': {},
                                             'corpus': CORPUS})
        self.assertIn('CURRENT LAW, the official text', prompt)
        self.assertIn('%s, Prohibition on release' % DPPA, prompt)
        self.assertIn('one numbered sentence per line', prompt)
        self.assertIn('"findings"', prompt)
        self.assertNotIn('"interactions"', prompt)

    def test_what_classification_says_the_measure_amends_comes_first(self):
        context = {'measure': TEXT, 'corpus': CORPUS,
                   'carry': {'classification': {'amends': ['5 U.S.C. 552']}}}
        self.assertEqual(law_check.measure_citations(context)[:2], ['5 U.S.C. 552', DPPA])

    def test_no_corpus_and_no_citation_are_said_not_assumed(self):
        self.assertIn('not loaded', law_check.current_law_block({'measure': TEXT}))
        self.assertIn('cites no section', law_check.current_law_block(
            {'measure': 'SEC. 1. The agency may act.', 'corpus': CORPUS}))

    def test_a_cited_section_the_corpus_lacks_is_named_as_unavailable(self):
        block = law_check.current_law_block(
            {'measure': 'Under 18 U.S.C. 2256 and 18 U.S.C. 2721.', 'corpus': CORPUS})
        self.assertIn('not available, so do not assume what they say: 18 U.S.C. 2256', block)

    def test_its_findings_reach_the_findings(self):
        report = [{'step': 'P05', 'results': [{'unit': '', 'status': 'complete', 'output': {
            'findings': [{'title': 'A reading', 'substance': 's', 'sentences': [1]}]}}]}]
        self.assertEqual([f['id'] for f in pipeline.findings_from(report)],
                         ['P05/measure/1'])


class EveryClaimOfAbsenceIsSearched(unittest.TestCase):

    def test_a_row_marked_untouched_and_an_answer_claiming_absence_are_sent_to_p10(self):
        report = [{'step': 'P09', 'results': [{'unit': '', 'status': 'complete', 'output': {
            'bigger': {'map': ROWS}}}]},
                  {'step': 'P08', 'results': [{'unit': 'P06/measure/1', 'status': 'complete',
                                               'output': {'q': 'q', 'answers': [
                                                   {'heading': 'No law', 'detail': 'None.',
                                                    'absence': 'beyond_this_measure'}]}}]}]
        got = current_law.other_absence_claims(report)
        self.assertEqual(sorted(got), ['P06/measure/1#inq1', 'P09/bigger/1'])
        self.assertEqual(got['P09/bigger/1']['claim_kind'], 'bigger_picture_row')
        self.assertEqual(got['P06/measure/1#inq1']['claim_kind'], 'inquiry_answer')

    def test_a_row_that_found_nothing_keeps_its_reach_with_the_bounded_note(self):
        model = Mapped(verdict='none_found')
        result = run(model)
        rows = result['parts']['bigger_picture']['map']
        self.assertEqual([r['reach'] for r in rows], ['untouched', 'reached'])
        self.assertIn('as of', rows[0]['checked'])
        record = next(iter(result['coverage'].values()))
        self.assertEqual(record['claim_kind'], 'bigger_picture_row')

    def test_a_row_current_law_covers_is_shown_as_reached_naming_the_law(self):
        result = run(Mapped(verdict='displaced', checked=check('supplies_in_full')))
        row = result['parts']['bigger_picture']['map'][0]
        self.assertEqual(row['reach'], 'reached')
        self.assertEqual(row['covered_by'][0]['citation'], DPPA)
        self.assertIn(DPPA, row['checked'])

    def test_a_row_partly_covered_is_shown_as_partly_rewritten(self):
        result = run(Mapped(verdict='partial', checked=check('covers_part')))
        row = result['parts']['bigger_picture']['map'][0]
        self.assertEqual(row['reach'], 'partly')
        self.assertEqual(row['note'], 'State offices are partly covered.')

    def test_a_row_the_search_did_not_settle_is_shown_with_a_bounded_note(self):
        """D143 (audit item B4): searched and not settled is shown, not withheld."""
        result = run(Mapped(verdict='displaced', checked=check('does_not_address')))
        rows = result['parts']['bigger_picture']['map']
        self.assertEqual(sorted(r['part'] for r in rows),
                         ['Sale of driver data by State offices', 'Study of driver records'])
        unsettled = [r for r in rows if r.get('unsettled')]
        self.assertEqual([r['part'] for r in unsettled], ['Sale of driver data by State offices'])
        self.assertEqual(result['bigger_picture_withheld'], [])

    def test_the_live_screen_gets_the_bigger_picture_only_after_the_checks(self):
        model = Mapped()
        run(model)
        kinds = [(k, d.get('part') or d.get('phase') or d.get('step')) for k, d in model.events]
        sent = kinds.index(('part', 'bigger_picture'))
        self.assertLess(kinds.index(('phase', 'checks')), sent)
        data = [d['data'] for k, d in model.events
                if k == 'part' and d['part'] == 'bigger_picture'][0]
        self.assertEqual(data['map'][0]['reach'], 'untouched')
        self.assertTrue(data['map'][0]['checked'])


class TheTimeEstimate(unittest.TestCase):

    def plan(self, **units):
        return [{'step': s, 'units': units.get(s, 1)} for s in pipeline.order()]

    def test_it_is_sent_with_the_text_and_kept_in_the_result(self):
        model = Mapped()
        result = run(model)
        intake = [d for k, d in model.events if k == 'intake'][0]
        self.assertEqual(intake['estimated_seconds'], result['estimated_seconds'])
        self.assertGreater(result['estimated_seconds'], 0)

    def test_steps_that_wait_on_each_other_add_up(self):
        flat = dict((s, 10.0) for s in pipeline.RUN_STEPS)
        seconds = timing.estimate(self.plan(), workers=32, measured=flat)
        longest_chain = ['P01', 'P04', 'P07', 'P08', 'PL', 'P11']
        self.assertGreaterEqual(seconds, 10 * len(longest_chain))
        self.assertLess(seconds, 10 * len(pipeline.RUN_STEPS) + timing.AFTER_PIPELINE_SECONDS)

    def test_more_units_than_the_pool_take_more_rounds(self):
        flat = dict((s, 10.0) for s in pipeline.RUN_STEPS)
        # Research, whose units all go at once (D132), so 33 is a second round.
        few = timing.estimate(self.plan(P08=32), workers=32, measured=flat)
        many = timing.estimate(self.plan(P08=33), workers=32, measured=flat)
        self.assertEqual(many - few, 10)

    def test_section_review_sends_one_unit_first_then_the_rest(self):
        flat = dict((s, 10.0) for s in pipeline.RUN_STEPS)
        one = timing.estimate(self.plan(P04=1), workers=32, measured=flat)
        two = timing.estimate(self.plan(P04=2), workers=32, measured=flat)
        self.assertEqual(two - one, 10)

    def test_an_unmeasured_step_gets_a_stated_default(self):
        self.assertEqual(timing.call_seconds('PL', measured={}), timing.DEFAULT_CALL_SECONDS)
        self.assertEqual(timing.call_seconds('P09', measured={}),
                         timing.DEFAULT_RESEARCH_CALL_SECONDS)


if __name__ == '__main__':
    unittest.main()
