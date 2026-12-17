"""The nine gates: that each one refuses what it exists to refuse.

A gate nobody tests is a comment, and these nine are the only thing between a
model's fluent invention and the reader. So every gate here is tested twice: on
a claim that should pass, and on a claim built to break exactly that gate and
nothing else. The passing claim is shared, which is what makes the second half
mean anything: if a planted failure is caught by some other gate as well, the
test is not measuring what it says it is.

Three properties beyond the individual gates:

  an unimplemented gate withholds rather than passing,
  a failure on the run's own strings withholds the whole run,
  one bad claim does not cost the others.
"""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import copy
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))
import analysis_schema as schema  # noqa: E402
import gates  # noqa: E402
import style  # noqa: E402

SECTION_TEXT = ('The Administrator may issue guidance to carry out this section. '
                'Any guidance issued shall take effect on publication.')
AUTHORITY_TEXT = ('No agency shall issue a rule except on notice published in the '
                  'Federal Register, and after an opportunity for comment.')
PASSAGE = 'No agency shall issue a rule except on notice published in the Federal Register'
SHA = 'b' * 64

# Computed, never written out by hand: an offset typed by a person is the exact
# mistake gate 1 exists to catch, and a fixture carrying one would test nothing.
QUOTE = 'Any guidance issued shall take effect on publication.'
QUOTE_START = SECTION_TEXT.index(QUOTE)
QUOTE_END = QUOTE_START + len(QUOTE)


def coverage_record():
    return {
        'coverage_id': 'cov-1', 'run_id': 'run-1',
        'claim_actor': 'the Administrator', 'claim_duty': 'report to Congress',
        'claim_subject': 'guidance issued under section 4',
        'claim_kind': 'finding', 'verdict': 'none_found',
        'lexical_pass': True, 'semantic_pass': True,
        'searched_at': '2026-11-16T00:00:00Z', 'recheck_due': False,
        'sources': [{'source': 'United States Code', 'source_version': '2024 edition'}],
        'provisions': [],
        'search_terms': {'actor': ['administrator'], 'duty': ['report'],
                         'subject': ['guidance']},
        'settled': True,
    }


def good_claim():
    """A finding that passes every gate. Every failing case below starts here."""
    return {
        'claim_id': 'f1', 'claim_kind': 'finding',
        'strings': [
            ('title', 'Guidance takes effect with no notice to the public.', 'plain', 'title'),
            ('plain', 'The bill lets the agency issue guidance that takes effect the day it '
                      'is published. Readers get no warning and no chance to comment.',
             'plain', 'prose'),
        ],
        'quotes': [{'section_id': 'sec4', 'char_start': QUOTE_START,
                    'char_end': QUOTE_END, 'quoted_text': QUOTE}],
        'records': [{'rec_id': 'r-100', 'index_version': 'ba8270ef'}],
        'from_plain_review': False,
        'world_claims': [{'statement': 'The agency issued 14 guidance documents in 2025.',
                          'source': 'agency annual report', 'date': '2026-03-01'}],
        'law_statements': [{
            'statement': 'A rule usually requires notice and comment.',
            'citation': '5 U.S.C. 553', 'authority_sha256': SHA,
            'quoted_passage': PASSAGE,
            'rec_id': 'r-200', 'record_status': 'current',
            'written_by': 'writer-a', 'checked_by': 'checker-b',
            'checker_verdict': 'supports'}],
        'claims_absence': False, 'coverage_id': None, 'amendment': None,
    }


def good_result(claims=None):
    return {
        'run': {'run_id': 'run-1', 'kind': 'pipeline', 'status': 'running'},
        'sections': {'sec4': SECTION_TEXT},
        'authorities': {SHA: AUTHORITY_TEXT},
        'coverage': {'cov-1': coverage_record()},
        'claims': claims if claims is not None else [good_claim()],
        'run_strings': [],
    }


def failed_gates(result):
    return sorted({f['gate'] for f in gates.run_gates(result)['failures']})


class TheBaselinePasses(unittest.TestCase):
    """Everything below rests on this, so it is checked first and in detail."""

    def test_a_well_formed_finding_passes_every_gate(self):
        report = gates.run_gates(good_result())
        self.assertEqual(report['failures'], [], gates.explain(report))
        self.assertEqual(report['status'], 'complete')
        self.assertEqual(report['shown'], ['f1'])

    def test_the_quote_really_is_in_the_section(self):
        claim = good_claim()
        quote = claim['quotes'][0]
        self.assertEqual(SECTION_TEXT[quote['char_start']:quote['char_end']],
                         quote['quoted_text'])
        self.assertGreater(quote['char_start'], 0, 'a quote at 0 would not test the offsets')

    def test_the_passage_really_is_in_the_authority(self):
        self.assertIn(PASSAGE, AUTHORITY_TEXT)


class EachGateRefusesWhatItExistsToRefuse(unittest.TestCase):
    def one(self, change, kind='finding'):
        claim = good_claim()
        claim['claim_kind'] = kind
        change(claim)
        return failed_gates(good_result([claim]))

    def test_gate_1_a_quote_not_in_the_text(self):
        def change(c):
            invented = 'The Administrator shall report to Congress.'
            c['quotes'][0]['quoted_text'] = invented
            c['quotes'][0]['char_end'] = c['quotes'][0]['char_start'] + len(invented)
        self.assertEqual(self.one(change), [1])

    def test_gate_1_a_quote_in_a_section_that_does_not_exist(self):
        self.assertEqual(self.one(lambda c: c['quotes'][0].__setitem__('section_id', 'sec9')), [1])

    def test_gate_1_a_span_that_does_not_match_the_quote(self):
        self.assertEqual(self.one(lambda c: c['quotes'][0].__setitem__('char_end', 999)), [1])

    def test_gate_1_a_quote_at_the_wrong_place_in_the_right_section(self):
        """The hardest case: real text, real section, wrong offsets."""
        def change(c):
            c['quotes'][0]['char_start'] = 0
            c['quotes'][0]['char_end'] = len(c['quotes'][0]['quoted_text'])
        self.assertEqual(self.one(change), [1])

    def test_gate_2_a_finding_with_no_record_is_shown_since_d141(self):
        """D141, audit item B1: a finding that matches no pattern is shown, unlabeled."""
        self.assertEqual(self.one(lambda c: c.__setitem__('records', [])), [])

    def test_gate_2_a_cue_with_no_record_is_still_withheld(self):
        def change(c):
            c['records'] = []
            c['claim_kind'] = 'cue'
        self.assertEqual(self.one(change), [2])

    def test_gate_2_a_record_with_no_index_version(self):
        self.assertEqual(self.one(lambda c: c['records'][0].pop('index_version')), [2])

    def test_gate_2_the_plain_review_is_the_stated_alternative(self):
        def change(c):
            c['records'] = []
            c['from_plain_review'] = True
        self.assertEqual(self.one(change), [])

    def test_gate_2_does_not_reach_a_bigger_picture_row(self):
        """The roadmap says every *finding*, and a row is not one."""
        def change(c):
            c['records'] = []
            c['reach'] = 'reached'
        self.assertEqual(self.one(change, kind='bigger_picture_row'), [])

    def test_gate_3_a_fact_with_no_source(self):
        self.assertEqual(self.one(lambda c: c['world_claims'][0].pop('source')), [3])

    def test_gate_3_a_fact_with_no_date(self):
        self.assertEqual(self.one(lambda c: c['world_claims'][0].pop('date')), [3])

    def test_gate_5_an_amendment_with_nothing_to_apply(self):
        """Gate 5 runs for real since D47; tests/test_amend.py exercises the executor."""
        def change(c):
            c['amendment'] = {'source': 'source_fix', 'instructions': []}
        self.assertEqual(self.one(change), [5])

    def test_gate_6_a_passage_not_in_the_authority(self):
        def change(c):
            c['law_statements'][0]['quoted_passage'] = 'No agency shall ever issue a rule'
        self.assertEqual(self.one(change), [6])

    def test_gate_6_a_statement_of_law_with_no_passage(self):
        self.assertEqual(self.one(lambda c: c['law_statements'][0].__setitem__(
            'quoted_passage', '')), [6])

    def test_gate_6_an_authority_that_was_never_stored(self):
        self.assertEqual(self.one(lambda c: c['law_statements'][0].__setitem__(
            'authority_sha256', 'f' * 64)), [6])

    def test_gate_7_nobody_checked_it(self):
        self.assertEqual(self.one(lambda c: c['law_statements'][0].__setitem__(
            'checked_by', '')), [7])

    def test_gate_7_the_writer_checked_its_own_claim(self):
        self.assertEqual(self.one(lambda c: c['law_statements'][0].__setitem__(
            'checked_by', 'writer-a')), [7])

    def test_gate_7_the_passage_contradicts_the_claim(self):
        self.assertEqual(self.one(lambda c: c['law_statements'][0].__setitem__(
            'checker_verdict', 'contradicts')), [7])

    def test_gate_7_the_passage_does_not_address_the_claim(self):
        self.assertEqual(self.one(lambda c: c['law_statements'][0].__setitem__(
            'checker_verdict', 'does_not_address')), [7])

    def test_gate_7_the_passage_is_more_hedged_than_the_claim(self):
        """Working principle 3: "usually" is not "always", and this is where that is caught."""
        self.assertEqual(self.one(lambda c: c['law_statements'][0].__setitem__(
            'checker_verdict', 'more_hedged')), [7])

    def test_gate_8_a_statement_of_law_resting_on_no_record(self):
        self.assertEqual(self.one(lambda c: c['law_statements'][0].__setitem__('rec_id', '')), [8])

    def test_gate_8_a_superseded_record(self):
        self.assertEqual(self.one(lambda c: c['law_statements'][0].__setitem__(
            'record_status', 'superseded')), [8])

    def test_gate_8_an_unreviewed_record(self):
        """Pass 5 of the merge has not reached it, so it cannot be shown as law."""
        self.assertEqual(self.one(lambda c: c['law_statements'][0].__setitem__(
            'record_status', 'unreviewed')), [8])

    def test_gate_9_a_claim_of_absence_with_no_search(self):
        self.assertEqual(self.one(lambda c: c.__setitem__('claims_absence', True)), [9])

    def test_gate_9_a_claim_of_absence_with_a_search_passes(self):
        def change(c):
            c['claims_absence'] = True
            c['coverage_id'] = 'cov-1'
        self.assertEqual(self.one(change), [])

    def test_gate_9_a_stale_search(self):
        claim = good_claim()
        claim['claims_absence'] = True
        claim['coverage_id'] = 'cov-1'
        result = good_result([claim])
        result['coverage']['cov-1']['recheck_due'] = True
        self.assertEqual(failed_gates(result), [9])

    def test_gate_9_a_search_that_ran_neither_pass(self):
        claim = good_claim()
        claim['claims_absence'] = True
        claim['coverage_id'] = 'cov-1'
        result = good_result([claim])
        result['coverage']['cov-1']['lexical_pass'] = False
        result['coverage']['cov-1']['semantic_pass'] = False
        self.assertEqual(failed_gates(result), [9])

    def test_gate_9_a_search_naming_no_source_searched(self):
        """Without it the claim cannot be worded to its bound, which is the whole point."""
        claim = good_claim()
        claim['claims_absence'] = True
        claim['coverage_id'] = 'cov-1'
        result = good_result([claim])
        result['coverage']['cov-1']['sources'] = []
        self.assertEqual(failed_gates(result), [9])

    def test_gate_9_a_bigger_picture_row_marked_untouched(self):
        def change(c):
            c['reach'] = 'untouched'
            c['records'] = []
            c['about_law'] = True
        self.assertEqual(self.one(change, kind='bigger_picture_row'), [9])

    def test_gate_9_a_bigger_picture_row_marked_partly(self):
        """D26: saying how far something reaches is the same claim with a boundary on it."""
        def change(c):
            c['reach'] = 'partly'
            c['records'] = []
            c['about_law'] = True
        self.assertEqual(self.one(change, kind='bigger_picture_row'), [9])

    def test_gate_9_a_context_row_needs_no_search_since_d143(self):
        """D143 (audit item B4): a row not about current law is context."""
        def change(c):
            c['reach'] = 'untouched'
            c['records'] = []
        self.assertEqual(self.one(change, kind='bigger_picture_row'), [])

    def test_gate_9_a_row_marked_reached_needs_nothing(self):
        def change(c):
            c['reach'] = 'reached'
            c['records'] = []
        self.assertEqual(self.one(change, kind='bigger_picture_row'), [])

    def test_gate_9_a_coverage_record_attached_to_a_claim_that_asserts_no_absence(self):
        self.assertEqual(self.one(lambda c: c.__setitem__('coverage_id', 'cov-1')), [9])


class AnUnimplementedGateWithholds(unittest.TestCase):
    """The property that keeps an unbuilt gate from becoming a silent pass.

    The list is empty since D47 built the amendment executor and turned gate 5
    on, so the property itself is exercised by injecting an entry, in
    tests/test_amend.py under TheFailClosedMechanismStillWorks. What is left
    here guards the shape of the list, so an entry added later cannot name a
    gate that does not exist or arrive without a reason.
    """

    def test_every_gate_runs_today(self):
        self.assertEqual(gates.UNIMPLEMENTED, {})

    def test_every_unimplemented_gate_is_a_real_gate(self):
        for number in gates.UNIMPLEMENTED:
            self.assertIn(number, gates.GATES)
            self.assertIn(number, gates.ALL_GATES)

    def test_each_one_says_why(self):
        for number, reason in gates.UNIMPLEMENTED.items():
            self.assertGreater(len(reason), 60, 'gate %d gives no reason' % number)

    def test_a_gate_that_cannot_apply_an_amendment_still_withholds_it(self):
        claim = good_claim()
        claim['amendment'] = {'source': 'source_fix', 'instructions': []}
        report = gates.run_gates(good_result([claim]))
        self.assertEqual(report['withheld'], {'f1': [5]})
        self.assertEqual(report['shown'], [])
        self.assertEqual(report['status'], 'partial')

    def test_it_does_not_touch_a_claim_it_is_not_subject_to(self):
        """A finding with no amendment is not withheld by the amendment gate."""
        report = gates.run_gates(good_result())
        self.assertEqual(report['shown'], ['f1'])


class WhatIsWithheldAndWhatIsNot(unittest.TestCase):
    def test_one_bad_claim_does_not_cost_the_others(self):
        bad = good_claim()
        bad['claim_id'] = 'f2'
        bad['records'][0].pop('index_version')   # gate 2
        report = gates.run_gates(good_result([good_claim(), bad]))
        self.assertEqual(report['shown'], ['f1'])
        self.assertEqual(sorted(report['withheld']), ['f2'])
        self.assertEqual(report['status'], 'partial')

    def test_nothing_can_withhold_a_whole_run_any_more(self):
        """Gate 4 was the only gate that produced a run-scoped failure.

        Since D84 it withholds nothing, so `run_held` cannot become true from
        any gate in the list. The field and the machinery stay, because a later
        gate may need them and a dead branch is cheaper than a missing one, but
        nothing reaches it today and this test says so rather than leaving the
        reader to discover it.
        """
        result = good_result()
        result['run_strings'] = [('summary', 'The bill moves fast ' + style.EM_DASH
                                  + ' too fast, notwithstanding the subsection',
                                  'plain', 'prose')]
        report = gates.run_gates(result)
        self.assertFalse(report['run_held'])
        self.assertEqual(report['shown'], ['f1'])
        self.assertEqual([f for f in report['failures'] if f['claim_id'] is None], [])

    def test_dense_plain_language_does_not_withhold_anything(self):
        """Reading grade is a goal, not a gate (project lead, D84).

        Withholding a true finding because the prose around it is dense costs
        the reader the information and gains them nothing. Claude had the
        run-level average emptying an entire analysis, which was the only gate
        that could do that; now none can.
        """
        claims = []
        for n in range(4):
            claim = good_claim()
            claim['claim_id'] = 'f%d' % n
            claim['strings'] = [
                ('plain', 'Notwithstanding any other provision of law, the Administrator '
                          'may promulgate regulations.', 'plain', 'prose')]
            claims.append(claim)
        report = gates.run_gates(good_result(claims))
        grade_failures = [f for f in report['failures'] if 'grade' in f['problem']]
        self.assertEqual(grade_failures, [], 'a reading grade withheld something')
        self.assertFalse(report['run_held'], 'a reading grade held the whole run')

    def test_no_gate_can_empty_a_whole_result_any_more(self):
        """The run-level average was the only one, and it no longer withholds."""
        claims = []
        for n in range(3):
            claim = good_claim()
            claim['claim_id'] = 'g%d' % n
            claim['strings'] = [('plain', 'The agency may issue guidance that takes effect '
                                          'at once.', 'plain', 'prose')]
            claims.append(claim)
        report = gates.run_gates(good_result(claims))
        self.assertFalse(report['run_held'])
        self.assertEqual(sorted(report['shown']), ['g0', 'g1', 'g2'])

    def test_a_grade_problem_is_classed_as_advisory(self):
        dense = ('Notwithstanding any other provision of law, the Administrator may '
                 'promulgate such regulations as are determined necessary.')
        blocking, advisory = style.split_problems(style.check_string(dense, 'plain'))
        self.assertTrue(any('grade' in a for a in advisory))
        self.assertFalse(any('grade' in b for b in blocking))

    def test_nothing_reports_a_grade_anywhere(self):
        """There is no audience for a readability score; the eval runner measures style."""
        report = gates.run_gates(good_result())
        self.assertNotIn('style_advice', report)
        self.assertFalse(hasattr(gates, 'style_advice'))

    def test_a_failing_claim_is_never_shown_with_a_warning(self):
        """The roadmap's own words: held back, not shown with a warning."""
        bad = good_claim()
        bad['records'][0].pop('index_version')   # gate 2
        report = gates.run_gates(good_result([bad]))
        self.assertNotIn('f1', report['shown'])
        self.assertEqual(report['shown'], [])

    def test_every_failure_names_a_gate_and_a_problem(self):
        bad = good_claim()
        bad['records'][0].pop('index_version')   # gate 2
        for failure in gates.run_gates(good_result([bad]))['failures']:
            self.assertIn(failure['gate'], gates.GATES)
            self.assertTrue(failure['problem'].strip())

    def test_explain_names_every_failure(self):
        bad = good_claim()
        bad['records'][0].pop('index_version')   # gate 2
        lines = gates.explain(gates.run_gates(good_result([bad])))
        self.assertTrue(any('gate 2' in line for line in lines), lines)

    def test_nothing_raises_on_an_empty_result(self):
        report = gates.run_gates({})
        self.assertEqual(report['status'], 'complete')
        self.assertEqual(report['shown'], [])

    def test_nothing_raises_on_a_claim_missing_every_optional_field(self):
        report = gates.run_gates({'claims': [{'claim_id': 'x', 'claim_kind': 'cue'}]})
        self.assertEqual(report['withheld'], {'x': [2]})


class TheNineAreTheRoadmapsNine(unittest.TestCase):
    """The gates are a copy of a list in docs/roadmap.md, so they are held to it."""

    def setUp(self):
        with open(os.path.join(ROOT, 'docs', 'roadmap.md'), encoding='utf-8') as handle:
            text = handle.read()
        start = text.index('## How version 1 is checked')
        self.section = text[start:text.index('**Evaluation.**', start)]

    def test_there_are_exactly_nine(self):
        self.assertEqual(sorted(gates.GATES), list(range(1, 10)))
        self.assertEqual(sorted(gates.ALL_GATES), list(range(1, 10)))

    def test_the_roadmap_still_lists_nine(self):
        numbered = [line for line in self.section.splitlines()
                    if line[:2] in ['%d.' % n for n in range(1, 10)]]
        self.assertEqual(len(numbered), 9, numbered)

    def test_the_rule_the_gates_implement_is_still_the_rule(self):
        self.assertIn('held back, not shown with a warning', self.section)

    def test_each_gate_has_a_description(self):
        for number in range(1, 10):
            self.assertTrue(gates.GATES[number].strip())


class TheStyleCheck(unittest.TestCase):
    def test_the_thresholds_are_the_working_principles(self):
        """7.1: plain language at about a 7th grade reading level."""
        self.assertEqual(style.RULES['plain']['grade_avg'], 7.5)
        self.assertGreater(style.RULES['plain']['grade_max'], 7.5)

    def test_a_professional_sentence_may_be_longer_than_a_plain_one(self):
        self.assertGreater(style.RULES['pro']['sentence'], style.RULES['plain']['sentence'])

    def test_the_sentence_splitter_does_not_break_at_a_citation(self):
        self.assertEqual(len(style.sentences('The rule is in 5 U.S.C. 553 and it still binds.')), 1)

    def test_a_dash_is_refused_at_both_levels(self):
        for level in style.LEVELS:
            problems = style.check_string('The agency moves fast ' + style.EM_DASH
                                          + ' too fast for comment.', level)
            self.assertTrue(any('dash' in p for p in problems), (level, problems))

    def test_jargon_is_refused_in_plain_and_allowed_in_professional(self):
        text = 'The subsection does not say what happens when the agency misses the date.'
        self.assertTrue(any('subsection' in p for p in style.check_string(text, 'plain')))
        self.assertEqual([p for p in style.check_string(text, 'professional')
                          if 'subsection' in p], [])

    def test_a_label_is_not_held_to_sentence_rules(self):
        self.assertEqual(style.check_string('Agency discretion', 'plain', 'label'), [])

    def test_an_unknown_level_or_kind_is_refused_rather_than_ignored(self):
        self.assertTrue(style.check_string('Some text here that is long enough.', 'casual'))
        self.assertTrue(style.check_string('Some text here that is long enough.', 'plain', 'poem'))

    def test_an_empty_string_fails(self):
        self.assertTrue(style.check_string('   ', 'plain'))

    def test_the_rules_carry_their_provenance(self):
        self.assertIn('demo/style/style.json', style.RULES['_provenance'])


class ItDoesNotMutateWhatItIsGiven(unittest.TestCase):
    def test_running_the_gates_changes_nothing(self):
        result = good_result()
        before = copy.deepcopy(result)
        gates.run_gates(result)
        self.assertEqual(result, before)


class NothingClaimsAGateDoesWhatItDoesNotDo(unittest.TestCase):
    """Prose about a gate drifting from the gate.

    The project lead ruled on November 17, 2026 that the reading level is "a
    goal, not a gate to prevent any information from displaying if it fails".
    Gate 4 was emptied that day and `GATE_4_WITHHOLDS` set to False. The
    consequence was not carried into `api/credits.py`, which went on reasoning
    that gate 4 withholds a whole run, and Claude then argued from that stale
    sentence back to the project lead as though it were current (D98).

    Nothing caught it, because no check compares what a module says about a
    gate with what the gate does. This one does, for the claim that was wrong.
    """

    PHRASES = ('withholds a whole run', 'withholds the whole run',
               'withhold a whole run', 'withholds everything')

    def modules(self):
        folder = os.path.join(ROOT, 'api')
        for name in sorted(os.listdir(folder)):
            if name.endswith('.py'):
                with open(os.path.join(folder, name), encoding='utf-8') as handle:
                    yield name, handle.read()

    def test_gate_4_withholds_nothing_and_no_module_says_otherwise(self):
        self.assertFalse(gates.GATE_4_WITHHOLDS)
        self.assertEqual(gates.gate_4({}), [])
        for name, source in self.modules():
            for line in source.splitlines():
                if 'gate 4' not in line.lower():
                    continue
                for phrase in self.PHRASES:
                    self.assertNotIn(
                        phrase, line.lower(),
                        '%s says gate 4 %s, and GATE_4_WITHHOLDS is False. The project '
                        'lead ruled the reading level is a goal, not a gate.'
                        % (name, phrase))

    def test_no_gate_returns_a_failure_without_a_claim_for_style(self):
        """A run-level hold now means a claim with no id, not a style failure."""
        result = {'text': 'x', 'sections': {'s': 'x'}, 'authorities': {}, 'coverage': {},
                  'claims': [], 'run_strings': [('a', 'The bill does a thing.', 'plain',
                                                 'prose')]}
        self.assertEqual([f for f in gates.run_gates(result)['failures']
                          if f['claim_id'] is None], [])
        self.assertFalse(gates.run_gates(result)['run_held'])


if __name__ == '__main__':
    unittest.main()


class CuesAreTheThirdThingShown(unittest.TestCase):
    """D49 added the `around_the_text` level, which reaches a reader as a cue.

    A cue asserts nothing: the procedural fact, where it came from, and the
    question to ask, with no severity and no confidence (D39, working principle
    3.17). What these check is that it cannot slip past the gates by not being
    a finding.
    """

    def cue(self, **over):
        claim = {'claim_id': 'c1', 'claim_kind': 'cue',
                 'records': [{'rec_id': 'r-9', 'index_version': 'ba8270ef'}],
                 'strings': [('question', 'Did this bill move faster than its committee '
                                          'stage usually allows?', 'plain', 'question')]}
        claim.update(over)
        return claim

    def test_a_well_formed_cue_passes_every_gate(self):
        report = gates.run_gates(good_result([self.cue()]))
        self.assertEqual(report['failures'], [], gates.explain(report))
        self.assertEqual(report['shown'], ['c1'])

    def test_gate_2_reaches_a_cue_although_the_roadmap_says_finding(self):
        """A cue with no record is the model's own idea of what is worth asking."""
        report = gates.run_gates(good_result([self.cue(records=[])]))
        self.assertEqual(sorted({f['gate'] for f in report['failures']}), [2])

    def test_a_cue_is_in_the_list_gate_2_applies_to(self):
        self.assertIn('cue', gates.GATE_2_APPLIES_TO)
        self.assertIn('finding', gates.GATE_2_APPLIES_TO)

    def test_style_withholds_nothing_from_a_cue_either(self):
        bad = self.cue(strings=[('question', 'Did the subsection move fast?',
                                 'plain', 'question')])
        report = gates.run_gates(good_result([bad]))
        self.assertNotIn(4, {f['gate'] for f in report['failures']})

    def test_a_cue_is_a_claim_kind_the_schema_knows(self):
        self.assertIn('cue', schema.CLAIM_KINDS)

    def test_the_three_pattern_levels_each_have_somewhere_to_go(self):
        for level in schema.PATTERN_LEVELS:
            self.assertIn(schema.LEVEL_GOES_TO[level], schema.CLAIM_KINDS, level)

    def test_around_the_text_goes_to_a_cue(self):
        self.assertEqual(schema.LEVEL_GOES_TO['around_the_text'], 'cue')


class ACueAsksRatherThanAsserts(unittest.TestCase):
    def good(self):
        return {'cue_id': 'c1', 'run_id': 'r1', 'ordinal': 1, 'pattern_id': 'rushed-passage',
                'fact_plain': 'The bill was reported and passed on the same day.',
                'fact_professional': 'The measure was reported and passed on the same day.',
                'provenance': 'Luce, Legislative Procedure, 1922',
                'question_plain': 'Did anyone outside the committee get to read it?',
                'question_professional': 'Was there opportunity for outside review?',
                'records': [{'rec_id': 'r-9'}], 'shown': True}

    def test_a_well_formed_cue_has_no_problems(self):
        self.assertEqual(schema.check_cue(self.good()), [])

    def test_a_question_that_does_not_ask(self):
        cue = self.good()
        cue['question_plain'] = 'Nobody outside the committee got to read it.'
        self.assertTrue(any('question mark' in p for p in schema.check_cue(cue)))

    def test_a_cue_may_not_carry_a_severity(self):
        cue = self.good()
        cue['severity'] = 'critical'
        self.assertTrue(any('no severity' in p for p in schema.check_cue(cue)))

    def test_a_cue_may_not_carry_a_confidence(self):
        cue = self.good()
        cue['confidence'] = 'high'
        self.assertTrue(any('no confidence' in p for p in schema.check_cue(cue)))

    def test_a_cue_may_not_claim_an_absence(self):
        cue = self.good()
        cue['claims_absence'] = True
        self.assertTrue(any('claims nothing' in p for p in schema.check_cue(cue)))

    def test_a_shown_cue_rests_on_a_record(self):
        cue = self.good()
        cue['records'] = []
        self.assertTrue(any('index record' in p for p in schema.check_cue(cue)))

    def test_an_unshown_cue_may_still_be_gathering_its_records(self):
        cue = self.good()
        cue['records'] = []
        cue['shown'] = False
        self.assertEqual([p for p in schema.check_cue(cue) if 'index record' in p], [])

    def test_the_ddl_does_not_police_the_question_mark(self):
        """A question mark tests punctuation, not whether a cue asserts.

        It was a database constraint for one commit. Working principle 9.9:
        where a judgment resists statement as a rule, teach it by worked
        examples. check_cue still warns, where a warning can be weighed.
        """
        with open(os.path.join(ROOT, 'api', 'schema', '003_cues.sql'), encoding='utf-8') as h:
            ddl = h.read()
        self.assertNotIn('cue_asks_rather_than_asserts check', ddl)
        self.assertIn('working principle 9.9', ddl.lower())

    def test_the_ddl_has_nowhere_to_put_a_severity(self):
        """The rule is kept by the column that does not exist, not by a constraint."""
        with open(os.path.join(ROOT, 'api', 'schema', '003_cues.sql'), encoding='utf-8') as h:
            ddl = h.read()
        table = ddl[ddl.index('create table cue ('):ddl.index('create index cue_run')]
        self.assertNotIn('severity', table)
        self.assertNotIn('confidence', table)


class StyleWithholdsNothing(unittest.TestCase):
    """Project lead, D84: withhold what the grounds cannot be shown for.

    Not "withhold what is untrue": no gate can tell. Each checks whether the
    grounds are present, so a true finding with no cited record is withheld and
    a false one that is well sourced passes.

    The measurement that decided it: as a blocker, gate 4 would have suppressed
    16 percent of the demo's own hand-written plain language, 157 of 179 for
    "does not end as a sentence". A gate that withholds one string in six of its
    own reference material protects a reader from nothing.
    """

    def ugly(self):
        claim = good_claim()
        claim['strings'] = [
            ('title', 'notwithstanding the subsection', 'plain', 'title'),
            ('plain', 'The agency moves fast ' + style.EM_DASH + ' too fast for comment',
             'plain', 'prose')]
        return claim

    def test_a_finding_written_badly_is_still_shown(self):
        report = gates.run_gates(good_result([self.ugly()]))
        self.assertEqual([f for f in report['failures'] if f['gate'] == 4], [])
        self.assertEqual(report['shown'], ['f1'])

    def test_even_a_dash_does_not_withhold(self):
        """A true finding held back over a punctuation mark was the old behaviour."""
        report = gates.run_gates(good_result([self.ugly()]))
        self.assertFalse(report['run_held'])

    def test_the_gate_is_recorded_as_withholding_nothing_rather_than_dropped(self):
        self.assertIn(4, gates.GATES)
        self.assertFalse(gates.GATE_4_WITHHOLDS)
        self.assertIn('withholds nothing', gates.GATES[4])

    def test_the_lint_still_exists_for_the_writing_step(self):
        """Substep 6.11 rewrites once; this is what it calls."""
        problems = gates.style_check(good_result([self.ugly()]))
        self.assertTrue(problems)
        for entry in problems:
            self.assertIn('problem', entry)

    def test_the_lint_is_not_called_by_the_gates(self):
        report = gates.run_gates(good_result([self.ugly()]))
        self.assertNotIn('style', str(sorted(report)))

    def test_what_still_withholds_is_about_truth(self):
        claim = self.ugly()
        claim['records'][0].pop('index_version')
        report = gates.run_gates(good_result([claim]))
        self.assertEqual(sorted({f['gate'] for f in report['failures']}), [2])


class AMissingCitationIsRecoveredNotLost(unittest.TestCase):
    """Project lead, D86: "If the model forgot to cite its record, double check
    to make sure there is a record and then produce it."

    The step was given a closed list of patterns, so a finding from that step
    came from something on it. That turns an open question, where did this come
    from, into a closed one, which of these, and a closed question has an answer
    that can be checked instead of trusted.
    """

    def test_a_step_has_a_closed_list_of_candidates(self):
        ids = gates.candidate_patterns('P06')
        self.assertTrue(ids)
        self.assertEqual(len(ids), len(set(ids)))

    def test_the_question_carries_the_list(self):
        asked = gates.ask_which_pattern('P06', {'title': 'x'})
        for pattern_id in gates.candidate_patterns('P06')[:3]:
            self.assertIn(pattern_id, asked)

    def test_the_question_allows_an_empty_answer(self):
        """Dropping the finding is a real answer and better than naming a wrong pattern."""
        asked = gates.ask_which_pattern('P06', {'title': 'x'})
        self.assertIn('reply with an empty list', asked)

    def test_a_step_that_was_given_nothing_cannot_be_asked(self):
        self.assertIsNone(gates.ask_which_pattern('P07', {'title': 'x'}))

    def test_an_id_the_step_was_given_is_accepted(self):
        real = gates.candidate_patterns('P06')[0]
        got = gates.accept_citation('P06', [real])
        self.assertEqual(got['accepted'], [real])
        self.assertTrue(got['usable'])

    def test_an_id_the_step_was_never_given_is_refused(self):
        """Asking a model for a citation it did not supply invites invention."""
        got = gates.accept_citation('P06', ['no-such-pattern-anywhere'])
        self.assertEqual(got['accepted'], [])
        self.assertEqual(got['invented'], ['no-such-pattern-anywhere'])
        self.assertFalse(got['usable'])

    def test_one_invented_id_spoils_the_answer(self):
        real = gates.candidate_patterns('P06')[0]
        got = gates.accept_citation('P06', [real, 'invented-one'])
        self.assertFalse(got['usable'], 'a half invented answer must not be used')

    def test_a_pattern_from_another_step_is_refused(self):
        """A real pattern id is still wrong if this step was not shown it."""
        other = [p for p in gates.candidate_patterns('P09')
                 if p not in gates.candidate_patterns('P06')]
        if other:
            self.assertFalse(gates.accept_citation('P06', [other[0]])['usable'])


class RecoverableAndTerminalAreSeparated(unittest.TestCase):
    def test_every_gate_is_one_or_the_other_or_withholds_nothing(self):
        covered = set(gates.RECOVERABLE_GATES) | set(gates.TERMINAL_GATES) | {4}
        self.assertEqual(sorted(covered), list(range(1, 10)))

    def test_the_two_terminal_gates_say_why(self):
        for gate in gates.TERMINAL_GATES:
            self.assertIn(gate, gates.TERMINAL_BECAUSE)
            self.assertGreater(len(gates.TERMINAL_BECAUSE[gate]), 60)

    def test_a_missing_citation_is_recoverable(self):
        self.assertIn(2, gates.RECOVERABLE_GATES)

    def test_a_checker_saying_it_contradicts_is_not(self):
        """Retrying would be asking for a passage that says what we want."""
        self.assertIn(7, gates.TERMINAL_GATES)
        self.assertIn('the thing this gate exists to prevent', gates.TERMINAL_BECAUSE[7])

    def test_a_superseded_record_is_not_recoverable_either(self):
        self.assertIn(8, gates.TERMINAL_GATES)

    def test_a_claim_with_a_terminal_failure_is_not_retried_at_all(self):
        claim = good_claim()
        claim['records'] = []                                   # gate 2, recoverable
        claim['law_statements'][0]['record_status'] = 'superseded'   # gate 8, terminal
        report = gates.run_gates(good_result([claim]))
        self.assertEqual(gates.to_correct(report), {},
                         'a claim that cannot be saved was queued for a retry')

    def test_a_claim_with_only_recoverable_failures_is_queued(self):
        claim = good_claim()
        claim['records'][0].pop('index_version')
        report = gates.run_gates(good_result([claim]))
        queued = gates.to_correct(report)
        self.assertEqual(sorted(queued), ['f1'])
        self.assertTrue(all(f['gate'] in gates.RECOVERABLE_GATES for f in queued['f1']))

    def test_the_request_says_what_is_missing_and_forbids_rewriting(self):
        claim = good_claim()
        claim['records'][0].pop('index_version')
        report = gates.run_gates(good_result([claim]))
        asked = gates.correction_request(gates.to_correct(report)['f1'])
        self.assertIn('do not reword a finding', asked)
        self.assertIn('gate 2', asked)
