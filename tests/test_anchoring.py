"""Quotes come from the measure, never from the model.

Gate 1 refused nine findings on a live run of one short bill because the model
had retyped the measure's words and changed them. Project lead, November 17,
2026: "there must be something we can do structurally other than prompt and say
'copy verbatim' which seems to fail."

The structure is a pointer. A finding carries a sentence number and, where only
a few words matter, a phrase inside that sentence. The tool slices the words out
of its own copy. These tests hold that: no prompt asks for the measure's words,
a wrong pointer costs precision rather than the finding, and a pointer that
addresses nothing leaves the claim with no quote so gate 1 refuses it.
"""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))
import analyse  # noqa: E402
import pipeline  # noqa: E402

TEXT = ('The Administrator may issue guidance under 5 U.S.C. 552. '
        'Any guidance takes effect on publication.')
SECTIONS = {'sec2/a': TEXT}


def anchored(**finding):
    claim = {'unit': 'sec2/a', 'records': [], 'claim_id': 'c1'}
    claim.update(finding)
    return analyse.anchor([claim], SECTIONS, 'v1')[0]['quotes']


class TheWordsComeFromTheMeasure(unittest.TestCase):

    def test_every_quote_is_a_substring_of_the_section(self):
        for finding in ({'sentences': [1]},
                        {'sentences': [1, 2]},
                        {'sentences': [1], 'phrase': 'may'},
                        {'sentences': [2], 'phrase': 'takes effect'},
                        {'sentences': [1], 'phrase': 'not in the text at all'}):
            for quote in anchored(**finding):
                self.assertIn(quote['quoted_text'], TEXT, finding)

    def test_the_span_matches_the_words(self):
        for quote in anchored(sentences=[1, 2]):
            self.assertEqual(TEXT[quote['char_start']:quote['char_end']],
                             quote['quoted_text'])

    def test_a_sentence_number_quotes_that_sentence(self):
        got = anchored(sentences=[2])
        self.assertEqual(got[0]['quoted_text'],
                         'Any guidance takes effect on publication.')

    def test_a_phrase_narrows_to_the_words_that_matter(self):
        self.assertEqual(anchored(sentences=[1], phrase='may')[0]['quoted_text'],
                         'may')

    def test_a_phrase_typed_loosely_still_lands_on_the_right_words(self):
        for loose in ('Under 5 U.S.C.  552', '5 USC 552', 'under 5 usc 552'):
            got = anchored(sentences=[1], phrase=loose)
            self.assertIn(got[0]['quoted_text'], ('under 5 U.S.C. 552', '5 U.S.C. 552'),
                          loose)


class AWrongPointerCostsPrecisionNotTheFinding(unittest.TestCase):

    def test_a_phrase_that_is_not_there_falls_back_to_the_sentence(self):
        got = anchored(sentences=[1], phrase='shall issue guidance')
        self.assertEqual(got[0]['quoted_text'],
                         'The Administrator may issue guidance under 5 U.S.C. 552.')

    def test_a_sentence_number_out_of_range_leaves_no_quote(self):
        self.assertEqual(anchored(sentences=[9]), [])

    def test_a_sentence_number_that_is_not_a_number_leaves_no_quote(self):
        self.assertEqual(anchored(sentences=['two']), [])

    def test_no_pointer_at_all_leaves_no_quote(self):
        self.assertEqual(anchored(sentences=[]), [])


class NoPromptAsksForTheMeasuresWords(unittest.TestCase):
    """The one prompt that did was P07's `quote`, which nothing read."""

    def test_no_prompt_asks_for_a_quote_field(self):
        folder = os.path.join(ROOT, 'api', 'prompts')
        for name in sorted(os.listdir(folder)):
            if not name.endswith('.txt'):
                continue
            with open(os.path.join(folder, name), encoding='utf-8') as handle:
                self.assertNotIn('"quote"', handle.read(), name)

    def test_the_steps_that_find_things_ask_for_sentence_numbers(self):
        for step in ('P04', 'P06'):
            with open(os.path.join(ROOT, 'api', 'prompts', step + '.txt'),
                      encoding='utf-8') as handle:
                body = handle.read()
            self.assertIn('"sentences"', body, step)
            self.assertIn('"phrase"', body, step)


class TheNumberedTextReachesTheModel(unittest.TestCase):

    def test_a_section_is_shown_one_numbered_sentence_per_line(self):
        shown, parts = pipeline.numbered(TEXT)
        self.assertEqual(len(parts), 2)
        self.assertTrue(shown.startswith('[1] The Administrator'))
        self.assertIn('\n[2] Any guidance', shown)

    def test_the_numbers_in_the_prompt_are_the_numbers_anchor_resolves(self):
        context = {'measure': TEXT, 'sections': dict(SECTIONS)}
        prompt = pipeline.prompt_for('P04', context, 'sec2/a')
        self.assertIn('[2] Any guidance takes effect on publication.', prompt)
        self.assertEqual(anchored(sentences=[2])[0]['quoted_text'],
                         'Any guidance takes effect on publication.')

    def test_an_abbreviation_does_not_split_a_sentence(self):
        _, parts = pipeline.numbered(TEXT)
        self.assertIn('5 U.S.C. 552', parts[0])


class LocateIsForgivingButNeverInvents(unittest.TestCase):

    def test_words_that_are_absent_are_not_located(self):
        self.assertIsNone(pipeline.locate(TEXT, 'the Secretary shall'))

    def test_an_empty_phrase_is_not_located(self):
        self.assertIsNone(pipeline.locate(TEXT, ''))
        self.assertIsNone(pipeline.locate(TEXT, '   '))
        self.assertIsNone(pipeline.locate(TEXT, '.,;'))

    def test_a_located_span_is_exactly_the_texts_own_words(self):
        span = pipeline.locate(TEXT, 'ISSUE   guidance')
        self.assertEqual(TEXT[span[0]:span[1]], 'issue guidance')


class GateOneCatchesAPointerThatAddressesNothing(unittest.TestCase):
    """The hole the pointer opened: a bad number leaves no passage at all, and
    a loop over passages would pass an empty list without looking."""

    def result_with(self, **claim):
        base = {'claim_id': 'c1', 'claim_kind': 'finding', 'unit': 'sec2/a',
                'level': 'text', 'quotes': [], 'records': [],
                'from_plain_review': False}
        base.update(claim)
        return {'text': TEXT, 'sections': dict(SECTIONS), 'authorities': {},
                'coverage': {}, 'claims': [base], 'run_strings': []}

    def test_a_text_finding_with_no_passage_fails_gate_1(self):
        import gates
        failures = gates.gate_1(self.result_with())
        self.assertEqual(len(failures), 1)
        self.assertIn('carries no passage', failures[0]['problem'])

    def test_a_finding_that_is_not_about_the_text_needs_no_passage(self):
        import gates
        self.assertEqual(gates.gate_1(self.result_with(level='bigger_picture')), [])

    def test_an_out_of_range_number_is_refused_end_to_end(self):
        import gates
        claim = {'claim_id': 'c1', 'claim_kind': 'finding', 'unit': 'sec2/a',
                 'level': 'text', 'records': [], 'sentences': [9],
                 'from_plain_review': False}
        anchored_claim = analyse.anchor([claim], SECTIONS, 'v1')[0]
        failures = gates.gate_1({'text': TEXT, 'sections': dict(SECTIONS),
                                 'authorities': {}, 'coverage': {},
                                 'claims': [anchored_claim], 'run_strings': []})
        self.assertEqual(len(failures), 1)

    def test_a_good_number_passes_gate_1_end_to_end(self):
        import gates
        claim = {'claim_id': 'c1', 'claim_kind': 'finding', 'unit': 'sec2/a',
                 'level': 'text', 'records': [], 'sentences': [1],
                 'phrase': 'may issue guidance', 'from_plain_review': False}
        anchored_claim = analyse.anchor([claim], SECTIONS, 'v1')[0]
        self.assertEqual(gates.gate_1({'text': TEXT, 'sections': dict(SECTIONS),
                                       'authorities': {}, 'coverage': {},
                                       'claims': [anchored_claim],
                                       'run_strings': []}), [])


class EveryStepAskedForSentencesIsShownThem(unittest.TestCase):
    """The defect the first live run found, caught at its own shape.

    D92 added `"sentences"` to P04 and P06 and numbered the text for P04 only.
    P06 reads the whole measure, which was sent unnumbered, so it had nothing
    to point into: on the GRANITE run of November 17, 2026 all four of its
    text findings carried no pointer and gate 1 withheld every one (D100).
    A prompt that asks for a number must be shown the numbers.
    """

    def prompt_body(self, step):
        name = pipeline.PROMPT_FILE.get(step, step + '.txt')
        with open(os.path.join(ROOT, 'api', 'prompts', name),
                  encoding='utf-8') as handle:
            return handle.read()

    def test_a_prompt_asking_for_sentences_has_its_step_registered(self):
        for step in pipeline.STEP_IDS:
            path = os.path.join(ROOT, 'api', 'prompts', step + '.txt')
            if not os.path.exists(path):
                continue
            if '"sentences"' in self.prompt_body(step):
                self.assertIn(step, pipeline.POINTS_AT_SENTENCES,
                              '%s asks for sentence numbers and is not in '
                              'POINTS_AT_SENTENCES, so it is shown unnumbered text'
                              % step)

    def test_every_registered_step_really_asks_for_sentences(self):
        for step in pipeline.POINTS_AT_SENTENCES:
            self.assertIn('"sentences"', self.prompt_body(step), step)

    def test_every_registered_step_is_actually_shown_numbered_text(self):
        context = {'measure': TEXT, 'sections': dict(SECTIONS),
                   'carry': {'findings': [{'id': 'x', 'title': 'A finding.'}]}}
        for step in pipeline.POINTS_AT_SENTENCES:
            unit = pipeline.units_for(step, context)[0]
            prompt = pipeline.prompt_for(step, context, unit)
            self.assertIn('one numbered sentence per line', prompt, step)
            self.assertIn('[1] ', prompt, step)

    def test_adversarial_review_is_shown_the_measure_numbered(self):
        context = {'measure': TEXT, 'sections': dict(SECTIONS),
                   'carry': {'findings': [{'id': 'x', 'title': 'A finding.'}]}}
        prompt = pipeline.prompt_for('P06', context)
        self.assertIn('MEASURE, one numbered sentence per line', prompt)
        self.assertIn('[2] Any guidance takes effect on publication.', prompt)

    def test_a_step_that_does_not_point_still_gets_plain_text(self):
        context = {'measure': TEXT, 'sections': dict(SECTIONS)}
        # P05 points at sentences since D130 and purpose and promises since D147,
        # so stakeholders and the bigger picture stands in.
        prompt = pipeline.prompt_for('P09', context)
        self.assertIn('MEASURE:', prompt)
        self.assertNotIn('one numbered sentence per line', prompt)


class AWholeMeasurePointerIsAnchoredAndPassesGateOne(unittest.TestCase):

    def anchored(self, **finding):
        claim = {'unit': '', 'records': [], 'claim_id': 'P06/measure/1',
                 'level': 'text', 'claim_kind': 'finding', 'from_plain_review': False}
        claim.update(finding)
        return analyse.anchor([claim], {}, 'v1', measure=TEXT)[0]

    def test_a_number_resolves_against_the_measure(self):
        got = self.anchored(sentences=[2])
        self.assertEqual(got['quotes'][0]['quoted_text'],
                         'Any guidance takes effect on publication.')

    def test_the_span_is_recorded_under_the_measure_id(self):
        got = self.anchored(sentences=[1])
        self.assertEqual(got['quotes'][0]['section_id'], pipeline.MEASURE_UNIT)

    def test_gate_1_accepts_it_when_the_measure_is_given_as_a_section(self):
        import gates
        claim = self.anchored(sentences=[1], phrase='may')
        result = {'text': TEXT, 'sections': {pipeline.MEASURE_UNIT: TEXT},
                  'authorities': {}, 'coverage': {}, 'claims': [claim],
                  'run_strings': []}
        self.assertEqual(gates.gate_1(result), [])

    def test_a_section_pointer_is_unaffected(self):
        claim = {'unit': 'sec2/a', 'records': [], 'claim_id': 'P04/sec2/a/1',
                 'level': 'text', 'sentences': [1], 'phrase': 'may'}
        got = analyse.anchor([claim], SECTIONS, 'v1', measure=TEXT)[0]
        self.assertEqual(got['quotes'][0]['section_id'], 'sec2/a')
        self.assertEqual(got['quotes'][0]['quoted_text'], 'may')


if __name__ == '__main__':
    unittest.main()
