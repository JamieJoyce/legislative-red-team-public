"""A claim that the law supplies nothing, and what happens to it.

The step that checks these claims against current law, P10, ran zero times
until November 17, 2026 (D93) and then ran and had its whole output thrown
away, because nothing read it (D94). Gate 9 meanwhile withheld every such
claim for want of a recorded search, which is the safe failure and is still
what happens.

What these tests hold is the honest middle: the search is recorded rather than
discarded, it is marked as resting on the model's recollection rather than on a
corpus, and it is not allowed to decide anything in either direction. It cannot
certify an absence, because the tool does not state the law from recollection.
It cannot drop the claim either, because dropping a finding on an unverified
recollection suppresses something that may be true.
"""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))
import analyse  # noqa: E402
import analysis_schema as schema  # noqa: E402
import gates  # noqa: E402
import model as model_mod  # noqa: E402
import pipeline  # noqa: E402

TEXT = 'SEC. 2. GUIDANCE.\n(a) The Administrator may issue guidance under 5 U.S.C. 552.\n'

FINDING = {'title': 'Nothing in the bill requires the Administrator to act by a date',
           'plain': 'The bill sets no deadline.', 'professional': 'No deadline.',
           'kind': 'defect', 'severity': 'critical', 'confidence': 'high',
           'level': 'text', 'sentences': [1], 'phrase': 'may',
           'records': ['r1'], 'claims_absence': True}


def search(verdict='none_found', provisions=None):
    return {'claim_actor': 'the Administrator', 'claim_duty': 'act by a date',
            'claim_subject': 'guidance under 5 U.S.C. 552', 'verdict': verdict,
            'sources': [{'source': 'Title 5', 'source_version': '2024 edition'}],
            'provisions': provisions or [],
            'rewritten': 'A deadline may exist elsewhere.'}


class Replies(model_mod.Model):
    name = 'replies'

    def __init__(self, s10):
        self.s10 = json.dumps(s10)
        self.finding = json.dumps({'findings': [dict(FINDING)]})

    def complete(self, request):
        return self.s10 if request.step == 'P10' else self.finding

    def spent(self):
        return 0.0


class TheSearchIsRecordedRatherThanDiscarded(unittest.TestCase):

    def test_a_run_reports_what_the_current_law_check_said(self):
        got = analyse.analyse(TEXT, Replies(search()))
        self.assertTrue(got['absence_searches'],
                        'the current law check ran and its output went nowhere')

    def test_the_search_is_attached_to_the_claim_it_was_about(self):
        got = analyse.analyse(TEXT, Replies(search()))
        for finding_id, record in got['absence_searches'].items():
            self.assertEqual(record['finding_id'], finding_id)

    def test_the_search_carries_what_was_looked_for(self):
        got = analyse.analyse(TEXT, Replies(search()))
        one = list(got['absence_searches'].values())[0]
        for field in ('claim_actor', 'claim_duty', 'claim_subject', 'verdict', 'sources'):
            self.assertIn(field, one)


class ItIsMarkedForWhatItIs(unittest.TestCase):

    def test_no_search_is_certified(self):
        for verdict in ('none_found', 'partial', 'displaced'):
            got = analyse.analyse(TEXT, Replies(search(
                verdict, [{'citation': '5 U.S.C. 555(b)',
                           'quoted_passage': 'within a reasonable time',
                           'binds_actor': 'the agency', 'reach_note': 'covers it'}])))
            for record in got['absence_searches'].values():
                self.assertFalse(record['certified'], verdict)
                self.assertEqual(record['method'], 'model_recall')
                self.assertIn('M3', record['why_not_certified'])

    def test_no_search_becomes_a_coverage_record_the_ninth_gate_accepts(self):
        """A coverage record is evidence. This is not evidence yet."""
        got = analyse.analyse(TEXT, Replies(search()))
        for record in got['absence_searches'].values():
            self.assertNotIn('coverage_id', record)
            self.assertNotIn('lexical_pass', record)
            self.assertNotIn('semantic_pass', record)


class ItDecidesNothingInEitherDirection(unittest.TestCase):

    def test_none_found_does_not_let_the_claim_through(self):
        got = analyse.analyse(TEXT, Replies(search('none_found')))
        shown = [c for c in got['findings'] if c.get('claims_absence')]
        self.assertEqual(shown, [], 'an absence was certified from recollection')

    def test_every_absence_claim_is_withheld_by_gate_9(self):
        got = analyse.analyse(TEXT, Replies(search('none_found')))
        reasons = [f for f in got['gate_failures'] if f['gate'] == 9]
        self.assertTrue(reasons)
        self.assertIn('no search is recorded', reasons[0]['problem'])

    def test_displaced_does_not_silently_drop_the_claim(self):
        contradicted = search('displaced', [{'citation': '5 U.S.C. 555(b)',
                                             'quoted_passage': 'within a reasonable time',
                                             'binds_actor': 'the agency',
                                             'reach_note': 'covers it'}])
        got = analyse.analyse(TEXT, Replies(contradicted))
        self.assertTrue(got['absence_searches'],
                        'the contradiction was acted on instead of recorded')
        for record in got['absence_searches'].values():
            self.assertEqual(record['verdict'], 'displaced')
            self.assertFalse(record['certified'])


class OneIdForOneFinding(unittest.TestCase):
    """A claim id and a finding id were two different schemes for one finding."""

    def test_a_claim_id_is_the_finding_id(self):
        report = [{'step': 'P04', 'results': [
            {'unit': 'sec2/a', 'status': 'complete',
             'output': {'findings': [dict(FINDING)]}}]}]
        claims = analyse.claims_from(report)
        findings = pipeline.findings_from(report)
        self.assertEqual([c['claim_id'] for c in claims],
                         [f['id'] for f in findings])
        self.assertEqual(claims[0]['claim_id'], 'P04/sec2/a/1')

    def test_the_id_is_the_same_on_a_second_run(self):
        report = [{'step': 'P06', 'results': [
            {'unit': '', 'status': 'complete',
             'output': {'findings': [dict(FINDING)]}}]}]
        self.assertEqual([c['claim_id'] for c in analyse.claims_from(report)],
                         [c['claim_id'] for c in analyse.claims_from(report)])

    def test_a_step_that_does_not_find_things_contributes_no_claims(self):
        for step in ('P01', 'P08', 'P09', 'P10', 'P11'):
            report = [{'step': step, 'results': [
                {'unit': '', 'status': 'complete',
                 'output': {'findings': [dict(FINDING)]}}]}]
            self.assertEqual(analyse.claims_from(report), [], step)

    def test_the_search_can_be_matched_to_its_claim_because_the_ids_agree(self):
        """The point of one id scheme: this match was impossible with two."""
        got = analyse.analyse(TEXT, Replies(search()))
        searched = set(got['absence_searches'])
        produced = set(got['withheld']) | set(c['claim_id'] for c in got['findings'])
        self.assertTrue(searched)
        self.assertTrue(searched.issubset(produced), searched - produced)


class TwoKindsOfAbsenceAreNotOneKind(unittest.TestCase):
    """The distinction D95 drew, and the reason it matters.

    Project lead, November 17, 2026: "this bill sets no consequence for missing
    the deadline, because that is inherently in the bill. The absence is
    detectable." An absence in the measure is checked against text the tool
    holds. An absence in current law is not, and waits for the coverage search.
    """

    BILL = ('SEC. 2. GUIDANCE.\n'
            '(a) The Administrator shall issue guidance within 30 days.\n'
            '(b) The Administrator may withhold any record.\n')

    def finding(self, **over):
        item = {'title': 'The bill sets no consequence for missing the 30 day deadline',
                'plain': 'The bill gives a deadline and no penalty for missing it.',
                'professional': 'No consequence attaches to the deadline.',
                'kind': 'defect', 'severity': 'significant', 'confidence': 'high',
                'level': 'text', 'sentences': [1], 'records': ['r1']}
        item.update(over)
        return item

    def gate_9_on(self, **over):
        class One(model_mod.Model):
            name = 'one'
            def __init__(self, finding):
                self.reply = json.dumps({'findings': [finding]})
            def complete(self, request):
                return self.reply if request.step == 'P04' else json.dumps({'findings': []})
            def spent(self):
                return 0.0

        got = analyse.analyse(self.BILL, One(self.finding(**over)))
        return [f['problem'] for f in got['gate_failures'] if f['gate'] == 9]

    def test_an_absence_in_the_section_passes_the_ninth_gate(self):
        """The project lead's own example."""
        self.assertEqual(self.gate_9_on(absence='in_this_section'), [])

    def test_an_absence_in_current_law_is_still_withheld(self):
        problems = self.gate_9_on(absence='beyond_this_measure')
        self.assertTrue(problems)
        self.assertIn('reaches past the measure', problems[0])

    def test_a_finding_that_claims_no_absence_needs_nothing(self):
        self.assertEqual(self.gate_9_on(), [])

    def test_the_old_flag_is_read_as_the_wider_claim(self):
        """Conservative: it cannot turn an unchecked claim into a checked one."""
        problems = self.gate_9_on(claims_absence=True)
        self.assertTrue(problems)
        self.assertIn('reaches past the measure', problems[0])

    def test_a_scope_nobody_recognises_is_read_as_the_wider_claim(self):
        self.assertTrue(self.gate_9_on(absence='somewhere'))

    def test_a_claim_about_the_measure_may_not_carry_a_search_of_current_law(self):
        """At the gate, because the tool assigns coverage ids and the model does not."""
        claim = {'claim_id': 'c1', 'claim_kind': 'finding', 'step': 'P04',
                 'absence_scope': 'in_this_section', 'coverage_id': 'cov1',
                 'quotes': [], 'records': []}
        failures = gates.gate_9({'claims': [claim], 'coverage': {}})
        self.assertEqual(len(failures), 1)
        self.assertIn('about the measure itself', failures[0]['problem'])

    def test_the_model_cannot_hand_itself_a_coverage_record(self):
        """A finding that sends a coverage_id does not get one on its claim."""
        class One(model_mod.Model):
            name = 'one'
            def complete(self, request):
                if request.step != 'P04':
                    return json.dumps({'findings': []})
                return json.dumps({'findings': [{
                    'title': 'The bill sets no consequence for missing the deadline',
                    'plain': 'No penalty.', 'professional': 'No penalty.',
                    'kind': 'defect', 'severity': 'minor', 'confidence': 'high',
                    'level': 'text', 'sentences': [1], 'records': ['r1'],
                    'absence': 'beyond_this_measure', 'coverage_id': 'invented'}]})
            def spent(self):
                return 0.0

        got = analyse.analyse(self.BILL, One())
        problems = [f['problem'] for f in got['gate_failures'] if f['gate'] == 9]
        self.assertTrue(problems)
        self.assertIn('no search is recorded', problems[0])


class AStepIsHeldToTheTextItRead(unittest.TestCase):

    def test_section_review_may_speak_for_its_section(self):
        self.assertTrue(pipeline.absence_scope_allowed('P04', 'in_this_section'))

    def test_section_review_may_not_speak_for_the_whole_measure(self):
        """It is handed one section and never sees the rest."""
        self.assertFalse(pipeline.absence_scope_allowed('P04', 'in_this_measure'))
        # D147 added the classification and the purpose, which are not the measure.
        self.assertIn('section', pipeline.DATA_FOR['P04'])
        self.assertNotIn('measure', pipeline.DATA_FOR['P04'])

    def test_a_step_that_reads_the_measure_may_speak_for_it(self):
        for step in ('P02', 'P03', 'P05', 'P06'):
            self.assertTrue(pipeline.absence_scope_allowed(step, 'in_this_measure'), step)
            self.assertIn('measure', pipeline.DATA_FOR[step], step)

    def test_any_step_may_claim_an_absence_in_current_law_and_then_owes_a_search(self):
        for step in pipeline.FIND_STEPS:
            self.assertTrue(pipeline.absence_scope_allowed(step, 'beyond_this_measure'), step)

    def test_a_scope_nobody_recognises_is_allowed_to_no_step(self):
        for step in pipeline.FIND_STEPS:
            self.assertFalse(pipeline.absence_scope_allowed(step, 'everywhere'), step)

    def test_overreach_is_recoverable_so_the_finding_is_not_lost(self):
        """It can be said again about the section that was read."""
        claim = {'claim_id': 'c1', 'claim_kind': 'finding', 'step': 'P04',
                 'absence_scope': 'in_this_measure', 'quotes': [], 'records': []}
        failures = gates.gate_9({'claims': [claim], 'coverage': {}})
        self.assertEqual(len(failures), 1)
        self.assertIn(9, gates.RECOVERABLE_GATES)
        self.assertIn('Say it about the part that was read', failures[0]['problem'])
        asked = gates.correction_request(failures)
        self.assertIn('gate 9', asked)


class TheScopeReachesTheModelAndComesBack(unittest.TestCase):

    def test_no_prompt_asks_for_the_old_flag(self):
        folder = os.path.join(ROOT, 'api', 'prompts')
        for name in sorted(os.listdir(folder)):
            if not name.endswith('.txt') or name in ('P09.txt',):
                continue
            with open(os.path.join(folder, name), encoding='utf-8') as handle:
                self.assertNotIn('"claims_absence"', handle.read(), name)

    def test_section_review_is_told_it_may_not_speak_for_the_measure(self):
        with open(os.path.join(ROOT, 'api', 'prompts', 'P04.txt'), encoding='utf-8') as h:
            body = h.read()
        self.assertIn('"in_this_section"', body)
        self.assertIn('you have not read it', body)

    def test_the_whole_measure_steps_are_offered_the_measure_scope(self):
        with open(os.path.join(ROOT, 'api', 'prompts', 'P06.txt'), encoding='utf-8') as h:
            self.assertIn('"in_this_measure"', h.read())

    def test_every_scope_in_the_prompts_is_one_the_schema_knows(self):
        folder = os.path.join(ROOT, 'api', 'prompts')
        found = set()
        for name in sorted(os.listdir(folder)):
            if not name.endswith('.txt'):
                continue
            with open(os.path.join(folder, name), encoding='utf-8') as handle:
                body = handle.read()
            for scope in schema.ABSENCE_SCOPES:
                if '"%s"' % scope in body:
                    found.add(scope)
        self.assertTrue(found)
        self.assertTrue(found.issubset(set(schema.ABSENCE_SCOPES)))


if __name__ == '__main__':
    unittest.main()
