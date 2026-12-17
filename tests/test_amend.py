"""The instruction catalogue and executor, and gate 5 now that it runs.

The executor is the only thing that can say an amendment applies cleanly, so
these tests carry gate 5's weight. Two things matter more than the happy paths:

  an instruction that does not apply leaves the measure untouched, because a
  half edited bill shown to a reader is worse than no amendment at all, and

  an ambiguous instruction fails rather than picking an occurrence. The measure
  says to strike language that is in two places, so there are two amended texts
  and the tool cannot say which one it would be showing.
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))
import amend  # noqa: E402
import gates  # noqa: E402
import intake  # noqa: E402

BILL = """SECTION 1. SHORT TITLE.
This Act may be cited as the Example Act.

SEC. 2. GUIDANCE.
(a) In General.--The Administrator shall issue guidance to carry out this section.
(b) Effect.--Any guidance issued takes effect on publication.
(1) A person affected has 30 days to seek review.
(2) The Administrator may extend that period.
(c) Review.--The Administrator reviews guidance every year.
"""


def apply_one(instruction, text=BILL):
    return amend.apply_instruction(text, instruction)


def line_with(text, needle):
    return [l for l in text.split('\n') if needle in l]


class TheCatalogueApplies(unittest.TestCase):
    def test_strike_removes_the_string(self):
        text, result = apply_one({'op': 'strike', 'target': 'sec2/b/1',
                                  'text': ' to seek review'})
        self.assertEqual(result['status'], 'applied')
        self.assertIn('A person affected has 30 days.', text)

    def test_strike_and_insert_replaces_it(self):
        text, result = apply_one({'op': 'strike_and_insert', 'target': 'sec2/b/1',
                                  'text': '30 days', 'insert': '60 days'})
        self.assertEqual(result['status'], 'applied')
        self.assertIn('60 days', text)
        self.assertNotIn('30 days', text)

    def test_strike_each_and_insert_replaces_every_one_in_the_unit(self):
        text, result = apply_one({'op': 'strike_each_and_insert', 'target': 'sec2',
                                  'text': 'Administrator', 'insert': 'Secretary'})
        self.assertEqual(result['status'], 'applied')
        self.assertEqual(result['matches'], 3)
        self.assertNotIn('Administrator', text)

    def test_strike_each_and_insert_stays_inside_the_cited_unit(self):
        """Scope is only the cited unit, which is the trap the spec names."""
        text, result = apply_one({'op': 'strike_each_and_insert', 'target': 'sec2/b',
                                  'text': 'Administrator', 'insert': 'Secretary'})
        self.assertEqual(result['status'], 'applied')
        self.assertIn('Secretary', text)
        self.assertTrue(line_with(text, '(c) Review.--The Administrator'),
                        'subsection (c) is outside (b) and must be untouched')

    def test_insert_after_text(self):
        text, result = apply_one({'op': 'insert_after_text', 'target': 'sec2/b/1',
                                  'text': '30 days', 'insert': ', or longer if extended,'})
        self.assertEqual(result['status'], 'applied')
        self.assertIn('30 days, or longer if extended, to seek review', text)

    def test_insert_before_text(self):
        text, result = apply_one({'op': 'insert_before_text', 'target': 'sec2/b/1',
                                  'text': '30 days', 'insert': 'not less than '})
        self.assertEqual(result['status'], 'applied')
        self.assertIn('not less than 30 days', text)

    def test_add_at_end(self):
        text, result = apply_one({'op': 'add_at_end', 'target': 'sec2',
                                  'insert': '(d) Sunset.--This section expires in 2030.'})
        self.assertEqual(result['status'], 'applied')
        self.assertIn('(d) Sunset.', text)

    def test_strike_unit_removes_the_unit_and_its_children(self):
        text, result = apply_one({'op': 'strike_unit', 'target': 'sec2/b'})
        self.assertEqual(result['status'], 'applied')
        self.assertEqual(line_with(text, 'A person affected'), [],
                         'a child of the struck unit must go with it')
        self.assertTrue(line_with(text, '(c) Review.'))

    def test_replace_unit(self):
        text, result = apply_one({'op': 'replace_unit', 'target': 'sec2/c',
                                  'insert': '(c) Review.--The Administrator reviews '
                                            'guidance every 180 days.'})
        self.assertEqual(result['status'], 'applied')
        self.assertIn('every 180 days', text)

    def test_repeal_keeps_a_marker_saying_nothing_revives(self):
        text, result = apply_one({'op': 'repeal', 'target': 'sec2/c'})
        self.assertEqual(result['status'], 'applied')
        self.assertIn('1 U.S.C. 108', result['note'])

    def test_redesignate_renumbers(self):
        text, result = apply_one({'op': 'redesignate', 'target': 'sec2/b',
                                  'relabel': {'1': '2', '2': '3'}})
        self.assertEqual(result['status'], 'applied')
        self.assertEqual(result['matches'], 2)
        self.assertTrue(line_with(text, '(2) A person affected'))
        self.assertTrue(line_with(text, '(3) The Administrator may extend'))

    def test_redesignate_does_not_overwrite_a_label_it_is_about_to_move(self):
        """(1) becomes (2) while (2) becomes (3). Reading first is what makes it safe."""
        text, _ = apply_one({'op': 'redesignate', 'target': 'sec2/b',
                             'relabel': {'1': '2', '2': '3'}})
        self.assertEqual(len(line_with(text, '(2) ')), 1)
        self.assertEqual(len(line_with(text, '(3) ')), 1)

    def test_every_operation_in_the_catalogue_is_reachable(self):
        for op in amend.OPERATIONS:
            _, result = apply_one({'op': op, 'target': 'sec2/b/1', 'text': '30 days',
                                   'insert': 'X', 'relabel': {'1': '9'}})
            self.assertNotEqual(result['status'], 'unparsed', op)


class WhatDoesNotApplyChangesNothing(unittest.TestCase):
    def test_an_ambiguous_strike_is_refused_rather_than_guessed(self):
        text, result = apply_one({'op': 'strike_and_insert', 'target': 'sec2',
                                  'text': 'guidance', 'insert': 'advice'})
        self.assertEqual(result['status'], 'ambiguous')
        self.assertGreater(result['matches'], 1)
        self.assertEqual(text, intake.normalize(BILL))

    def test_a_string_that_is_not_there(self):
        text, result = apply_one({'op': 'strike', 'target': 'sec2/b',
                                  'text': 'ninety days'})
        self.assertEqual(result['status'], 'no_match')
        self.assertEqual(text, intake.normalize(BILL))

    def test_a_unit_that_is_not_there(self):
        text, result = apply_one({'op': 'strike_unit', 'target': 'sec9/z'})
        self.assertEqual(result['status'], 'target_missing')
        self.assertEqual(text, intake.normalize(BILL))

    def test_an_operation_outside_the_catalogue(self):
        text, result = apply_one({'op': 'rewrite_nicely', 'target': 'sec2'})
        self.assertEqual(result['status'], 'unparsed')
        self.assertEqual(text, intake.normalize(BILL))

    def test_an_instruction_missing_what_it_needs(self):
        text, result = apply_one({'op': 'strike_and_insert', 'target': 'sec2/b/1',
                                  'text': '30 days'})
        self.assertEqual(result['status'], 'unparsed')
        self.assertEqual(text, intake.normalize(BILL))

    def test_redesignate_without_a_relabel_map(self):
        text, result = apply_one({'op': 'redesignate', 'target': 'sec2/b'})
        self.assertEqual(result['status'], 'unparsed')
        self.assertEqual(text, intake.normalize(BILL))

    def test_every_status_in_the_spec_is_producible(self):
        self.assertEqual(sorted(amend.STATUSES),
                         sorted(('applied', 'ambiguous', 'no_match', 'target_missing',
                                 'unparsed')))


class TheSpansReferToTheNormalizedText(unittest.TestCase):
    """The bug this class exists for: section_tree normalizes before it parses, so
    its offsets index the normalized text. Slicing the caller's own text with them
    reads the wrong characters wherever normalizing changed a length, and it does
    so silently. Found by one catalogue test that happened to straddle a changed
    span; everything else passed while being wrong."""

    def test_a_raw_text_is_amended_at_the_right_place(self):
        raw = 'SEC. 2. GUIDANCE.\n(a) In General.--A person has   30 days   to seek review.\n'
        text, result = amend.apply_instruction(
            raw, {'op': 'strike_and_insert', 'target': 'sec2/a',
                  'text': '30 days', 'insert': '60 days'})
        self.assertEqual(result['status'], 'applied')
        self.assertIn('60 days', text)
        self.assertNotIn('30 days', text)

    def test_the_text_that_comes_back_is_normalized(self):
        raw = 'SEC. 2. GUIDANCE.\n(a) In General.--A person has   30 days   to seek review.\n'
        text, _ = amend.apply_instruction(
            raw, {'op': 'strike_and_insert', 'target': 'sec2/a',
                  'text': '30 days', 'insert': '60 days'})
        self.assertEqual(text, intake.normalize(text), 'normalize must be idempotent here')

    def test_normalizing_twice_changes_nothing(self):
        self.assertEqual(intake.normalize(intake.normalize(BILL)), intake.normalize(BILL))


class ScopeIsTheCitedUnitAndWhatIsUnderIt(unittest.TestCase):
    def setUp(self):
        self.units = intake.section_tree(BILL)

    def test_a_units_scope_covers_its_children(self):
        own = amend.lead_in_of(self.units, 'sec2/b')
        full = amend.scope_of(self.units, 'sec2/b')
        self.assertGreater(full[1], own[1], 'the scope must reach past the lead in')

    def test_lead_in_only_narrows_to_the_matter_preceding(self):
        """"in the matter preceding subparagraph (A)" is this flag."""
        text, result = apply_one({'op': 'strike', 'target': 'sec2/b', 'lead_in_only': True,
                                  'text': '30 days'})
        self.assertEqual(result['status'], 'no_match',
                         'that string is in a child, not in the lead in')
        self.assertEqual(text, intake.normalize(BILL))

    def test_a_missing_unit_has_no_scope(self):
        self.assertIsNone(amend.scope_of(self.units, 'sec4'))


class AnAmendmentRunsInOrderAndStopsAtAFailure(unittest.TestCase):
    def test_each_instruction_sees_the_one_before(self):
        report = amend.apply_amendment(BILL, [
            {'op': 'strike_and_insert', 'target': 'sec2/b/1',
             'text': '30 days', 'insert': '60 days'},
            {'op': 'strike_and_insert', 'target': 'sec2/b/1',
             'text': '60 days', 'insert': '90 days'}])
        self.assertTrue(report['applied'], report['results'])
        self.assertIn('90 days', report['text'])

    def test_it_stops_at_the_first_failure(self):
        report = amend.apply_amendment(BILL, [
            {'op': 'strike', 'target': 'sec2/b', 'text': 'ninety days'},
            {'op': 'strike_and_insert', 'target': 'sec2/b/1',
             'text': '30 days', 'insert': '60 days'}])
        self.assertFalse(report['applied'])
        self.assertEqual(report['stopped_at'], 0)
        self.assertEqual(len(report['results']), 1,
                         'the rest would only report consequences of the first failure')

    def test_a_failed_amendment_returns_the_original_text(self):
        report = amend.apply_amendment(BILL, [
            {'op': 'strike_and_insert', 'target': 'sec2/b/1',
             'text': '30 days', 'insert': '60 days'},
            {'op': 'strike', 'target': 'sec2/b', 'text': 'ninety days'}])
        self.assertFalse(report['applied'])
        self.assertEqual(report['text'], intake.normalize(BILL),
                         'a half edited measure must never reach a reader')

    def test_an_amendment_with_no_instructions_does_not_count_as_applied(self):
        self.assertFalse(amend.apply_amendment(BILL, [])['applied'])


class Confidence(unittest.TestCase):
    def one(self, instructions):
        return amend.apply_amendment(BILL, instructions)['confidence']

    def test_all_applied_by_rule_is_high(self):
        self.assertEqual(self.one([{'op': 'strike_and_insert', 'target': 'sec2/b/1',
                                    'text': '30 days', 'insert': '60 days'}]), 'high')

    def test_a_model_classified_instruction_lowers_it_to_medium(self):
        self.assertEqual(self.one([{'op': 'strike_and_insert', 'target': 'sec2/b/1',
                                    'text': '30 days', 'insert': '60 days',
                                    'model_classified': True}]), 'medium')

    def test_an_ambiguous_instruction_is_low(self):
        self.assertEqual(self.one([{'op': 'strike_and_insert', 'target': 'sec2',
                                    'text': 'guidance', 'insert': 'advice'}]), 'low')

    def test_a_structural_failure_is_not_shown(self):
        self.assertEqual(self.one([{'op': 'strike_unit', 'target': 'sec9'}]), 'not_shown')

    def test_no_instructions_is_not_shown(self):
        self.assertEqual(amend.confidence_of([]), 'not_shown')

    def test_every_level_in_the_spec_is_reachable(self):
        self.assertEqual(sorted(amend.CONFIDENCE),
                         sorted(('high', 'medium', 'low', 'not_shown')))


class FailuresThatAreFindingsAboutTheBill(unittest.TestCase):
    def test_a_string_that_is_not_there_is_a_finding(self):
        report = amend.apply_amendment(BILL, [{'op': 'strike', 'target': 'sec2/b',
                                               'text': 'ninety days'}])
        self.assertTrue(amend.findings_from(report['results']))

    def test_an_ambiguous_instruction_is_a_finding(self):
        report = amend.apply_amendment(BILL, [{'op': 'strike_and_insert', 'target': 'sec2',
                                               'text': 'guidance', 'insert': 'advice'}])
        self.assertTrue(any('more than one reading' in f
                            for f in amend.findings_from(report['results'])))

    def test_a_redesignation_warns_about_cross_references(self):
        report = amend.apply_amendment(BILL, [{'op': 'redesignate', 'target': 'sec2/b',
                                               'relabel': {'1': '2', '2': '3'}}])
        self.assertTrue(any('cross reference' in f
                            for f in amend.findings_from(report['results'])))

    def test_a_clean_simple_edit_produces_no_finding(self):
        report = amend.apply_amendment(BILL, [{'op': 'strike_and_insert', 'target': 'sec2/b/1',
                                               'text': '30 days', 'insert': '60 days'}])
        self.assertEqual(amend.findings_from(report['results']), [])


class GateFiveNowRuns(unittest.TestCase):
    def claim(self, instructions, source='source_fix'):
        return {'claim_id': 'f1', 'claim_kind': 'finding',
                'records': [{'rec_id': 'r-1', 'index_version': 'v1'}],
                'amendment': {'source': source, 'instructions': instructions}}

    def result(self, claim, text=BILL):
        return {'text': text, 'sections': {}, 'authorities': {}, 'coverage': {},
                'claims': [claim], 'run_strings': []}

    def test_nothing_is_unimplemented_any_more(self):
        self.assertEqual(gates.UNIMPLEMENTED, {})

    def test_a_clean_amendment_passes(self):
        claim = self.claim([{'op': 'strike_and_insert', 'target': 'sec2/b/1',
                             'text': '30 days', 'insert': '60 days'}])
        self.assertEqual(gates.gate_5(self.result(claim)), [])

    def test_an_ambiguous_amendment_is_withheld(self):
        claim = self.claim([{'op': 'strike_and_insert', 'target': 'sec2',
                             'text': 'guidance', 'insert': 'advice'}])
        failures = gates.gate_5(self.result(claim))
        self.assertEqual(len(failures), 1)
        self.assertIn('ambiguous', failures[0]['problem'])

    def test_an_amendment_with_no_instructions_is_withheld(self):
        self.assertTrue(gates.gate_5(self.result(self.claim([]))))

    def test_an_amendment_with_no_source_is_withheld(self):
        claim = self.claim([{'op': 'strike_and_insert', 'target': 'sec2/b/1',
                             'text': '30 days', 'insert': '60 days'}], source=None)
        self.assertTrue(gates.gate_5(self.result(claim)))

    def test_a_result_with_no_measure_text_withholds_rather_than_passing(self):
        claim = self.claim([{'op': 'strike_and_insert', 'target': 'sec2/b/1',
                             'text': '30 days', 'insert': '60 days'}])
        self.assertTrue(gates.gate_5(self.result(claim, text='')))

    def test_a_claim_with_no_amendment_is_untouched(self):
        self.assertEqual(gates.gate_5(self.result({'claim_id': 'f1',
                                                   'claim_kind': 'finding'})), [])


class TheFailClosedMechanismStillWorks(unittest.TestCase):
    """UNIMPLEMENTED is empty now, so the property is tested by injecting an entry.

    Without this, emptying the dict would have quietly retired the rule that an
    unbuilt gate withholds, and the next gate added would pass by default.
    """

    def setUp(self):
        self.saved = dict(gates.UNIMPLEMENTED)

    def tearDown(self):
        gates.UNIMPLEMENTED.clear()
        gates.UNIMPLEMENTED.update(self.saved)

    def test_an_entry_withholds_every_claim_the_gate_is_subject_to(self):
        gates.UNIMPLEMENTED[5] = 'held for this test, which is reason enough and then some'
        claim = {'claim_id': 'f1', 'claim_kind': 'finding',
                 'amendment': {'source': 'source_fix',
                               'instructions': [{'op': 'strike_and_insert',
                                                 'target': 'sec2/b/1',
                                                 'text': '30 days', 'insert': '60 days'}]}}
        result = {'text': BILL, 'claims': [claim]}
        failures = gates.gate_5(result)
        self.assertEqual(len(failures), 1)
        self.assertIn('held for this test', failures[0]['problem'])

    def test_it_still_leaves_alone_a_claim_the_gate_does_not_reach(self):
        gates.UNIMPLEMENTED[5] = 'held for this test, which is reason enough and then some'
        result = {'text': BILL, 'claims': [{'claim_id': 'f1', 'claim_kind': 'finding'}]}
        self.assertEqual(gates.gate_5(result), [])


if __name__ == '__main__':
    unittest.main()
