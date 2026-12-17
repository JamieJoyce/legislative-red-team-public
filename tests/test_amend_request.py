"""Amendments drafted on request (roadmap M1 step 7), against a stub model.

Three properties carry the weight here:

  the order of the fixes is enforced, not only asked for: the source's own fix,
  then the reader's, then a generated one, and a reply that skips one without a
  reason is held;

  an amendment that does not apply cleanly is held with the reason, never shown;

  one request is at most one model call, and none when it is refused first.
"""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))
import amend  # noqa: E402
import amend_request as ar  # noqa: E402
import model as model_mod  # noqa: E402

BILL = """SECTION 1. SHORT TITLE.
This Act may be cited as the Example Act.

SEC. 2. GUIDANCE.
(a) In General.--The Administrator shall issue guidance to carry out this section.
(b) Effect.--Any guidance issued takes effect on publication.
(1) A person affected has 30 days to seek review.
(2) The Administrator may extend that period.
(c) Review.--The Administrator reviews guidance every year.
"""

TEXT = amend.normalized(BILL)
FID = 'P04/sec2/b/1/1'
SENTENCE = 'A person affected has 30 days to seek review.'

LIBRARY = {
    'pat-a': {
        'id': 'pat-a',
        'fix': 'Give the person enough time to seek review.',
        'fixes': [
            {'record_id': 'R1', 'fix': 'Set the review period at 60 days.', 'whose': 'source'},
            {'record_id': 'R2', 'fix': 'Let the period run from notice.', 'whose': 'reader'},
            {'record_id': 'R3', 'fix': 'Advice nobody has checked since 1912.',
             'whose': 'source'},
        ],
        'fixes_not_offered': [{'record_id': 'R3', 'why': 'its source carries a currency flag'}],
        'usable': ['fixes'],
    },
}


def finding(records=('pat-a',), plain=False):
    _, sections = ar.sections_for_gates(TEXT)
    start = sections['sec2/b/1'].find(SENTENCE)
    return {
        'claim_id': FID, 'claim_kind': 'finding', 'step': 'P04', 'unit': 'sec2/b/1',
        'title': 'People have only 30 days to ask for a review of guidance.',
        'kind': 'risk', 'severity': 'significant', 'level': 'text',
        'substance': 'The review window is short.',
        'text': 'The law gives people 30 days to ask for a review.',
        'strings': [('title', 'People have only 30 days to ask for a review of guidance.',
                     'plain', 'title')],
        'quotes': [{'section_id': 'sec2/b/1', 'char_start': start,
                    'char_end': start + len(SENTENCE), 'quoted_text': SENTENCE}],
        'records': [{'rec_id': r, 'index_version': 'v1'} for r in records],
        'from_plain_review': plain, 'absence_scope': None, 'claims_absence': False,
    }


def result(**more):
    out = {'state': 'done', 'register': 'plain', 'text': TEXT,
           'findings': [finding()], 'withheld': {'P04/sec2/b/2/1': [2]}}
    out.update(more)
    return out


def edit(phrase='30 days', insert='60 days', op='strike_and_insert', target='sec2/b/1',
         sentence=1):
    return {'op': op, 'target': target, 'sentence': sentence, 'phrase': phrase,
            'insert': insert}


def reply(basis='B1', instructions=None, passed_over=(), text=None, **more):
    out = {'basis': basis, 'passed_over': list(passed_over),
           'instructions': [edit()] if instructions is None else instructions,
           'text': ('The law would give people 60 days to ask for a review, '
                    'not 30 days.') if text is None else text}
    out.update(more)
    return out


class Replies(model_mod.Model):
    """Answers every request with one fixed reply, and counts the requests."""
    name = 'replies'

    def __init__(self, answer):
        self.answer = answer if isinstance(answer, str) else json.dumps(answer)
        self.requests = []

    def complete(self, request):
        self.requests.append(request)
        return self.answer


def draft(answer, the_result=None, reader_fix='', library=LIBRARY):
    the_model = Replies(answer)
    got = ar.draft(the_result or result(), FID, the_model, reader_fix=reader_fix,
                   library=library, records={})
    return got, the_model


class TheBasesComeInTheRoadmapsOrder(unittest.TestCase):

    def test_source_then_reader_then_the_index_readers_proposal(self):
        bases, not_offered = ar.bases_for(finding(), 'Make it 90 days.', LIBRARY, {})
        self.assertEqual([(b['id'], b['tier'], b['kind']) for b in bases], [
            ('B1', 'source_fix', 'pattern_fix'),
            ('B2', 'source_fix', 'source_fix'),
            ('B3', 'reader_fix', 'reader_fix'),
            ('B4', 'reader_fix', 'index_reader_fix')])
        self.assertEqual(bases[2]['fix'], 'Make it 90 days.')

    def test_a_fix_d87_withholds_is_not_offered_and_says_why(self):
        bases, not_offered = ar.bases_for(finding(), '', LIBRARY, {})
        self.assertNotIn('Advice nobody has checked since 1912.', [b['fix'] for b in bases])
        self.assertEqual(len(not_offered), 1)
        self.assertIn('currency flag', not_offered[0]['why'])

    def test_fixes_the_pattern_does_not_list_as_usable_are_not_offered(self):
        library = {'pat-a': dict(LIBRARY['pat-a'], usable=[])}
        bases, not_offered = ar.bases_for(finding(), '', library, {})
        self.assertEqual([b['kind'] for b in bases], ['pattern_fix'])
        self.assertEqual(len(not_offered), 3)

    def test_the_one_contradicted_fix_waits_for_version_2(self):
        pid = 'no-protection-from-later-implied-override'
        bases, not_offered = ar.bases_for(finding(records=(pid,)), '')
        self.assertEqual(bases, [])
        self.assertEqual(not_offered[0]['from'], pid)
        self.assertIn('D88', not_offered[0]['why'])

    def test_a_vetted_fix_from_the_real_library_comes_first(self):
        bases, _ = ar.bases_for(finding(records=('shall-may-ambiguity',)), 'Mine.')
        self.assertEqual(bases[0]['kind'], 'pattern_fix')
        self.assertEqual(bases[0]['from'], 'shall-may-ambiguity')
        self.assertTrue(bases[0]['fix'].startswith('Use shall for required acts'))
        self.assertEqual([b['tier'] for b in bases][-1], 'reader_fix')

    def test_an_index_record_cited_directly_gives_its_fixes(self):
        records = {'REC-1': {'source_fix': 'Name the official.', 'reader_fix': '',
                             'currency_flag': ''},
                   'REC-2': {'source_fix': 'Old.', 'reader_fix': 'Older.',
                             'currency_flag': 'case law not checked'}}
        bases, not_offered = ar.bases_for(finding(records=('REC-1', 'REC-2')), '', {},
                                          records)
        self.assertEqual([(b['kind'], b['fix']) for b in bases],
                         [('source_fix', 'Name the official.')])
        self.assertEqual(sorted(n['fix'] for n in not_offered), ['Old.', 'Older.'])

    def test_the_same_fix_twice_is_offered_once(self):
        bases, _ = ar.bases_for(finding(), 'Give the person enough time to seek review.',
                                LIBRARY, {})
        self.assertEqual([b['fix'] for b in bases].count(
            'Give the person enough time to seek review.'), 1)


class SourceOverReaderOverGenerated(unittest.TestCase):

    def test_the_source_fix_is_drafted_and_shown(self):
        got, the_model = draft(reply('B1'), reader_fix='Make it 90 days.')
        self.assertEqual(got['state'], 'drafted', got)
        self.assertEqual(got['source'], 'source_fix')
        self.assertEqual(got['basis']['kind'], 'pattern_fix')
        self.assertEqual(got['changes'][0]['before'].count('30 days'), 1)
        self.assertIn('60 days', got['changes'][0]['after'])
        self.assertEqual(len(the_model.requests), 1)

    def test_the_reader_fix_is_used_when_no_source_fix_stands_behind_the_finding(self):
        plain = result(findings=[finding(records=(), plain=True)])
        got, _ = draft(reply('B1'), the_result=plain, reader_fix='Make it 60 days.')
        self.assertEqual(got['state'], 'drafted', got)
        self.assertEqual(got['source'], 'reader_fix')
        self.assertEqual(got['basis']['from'], 'reader')

    def test_generated_only_when_nothing_stands_behind_it(self):
        plain = result(findings=[finding(records=(), plain=True)])
        got, the_model = draft(reply('generated'), the_result=plain)
        self.assertEqual(got['state'], 'drafted', got)
        self.assertEqual(got['source'], 'generated')
        self.assertIn('None. No fix stands behind this finding', the_model.requests[0].prompt)

    def test_skipping_the_source_fix_without_a_reason_is_held(self):
        got, _ = draft(reply('B3'), reader_fix='Make it 60 days.')
        self.assertEqual(got['state'], 'held')
        self.assertIn('B1, B2', got['reasons'][0])
        self.assertNotIn('instructions', got)

    def test_skipping_it_with_a_reason_for_each_is_drafted_as_the_readers(self):
        why = [{'basis': 'B1', 'why': 'It does not say how long.'},
               {'basis': 'B2', 'why': 'The reader asked for a different period.'}]
        got, _ = draft(reply('B3', passed_over=why), reader_fix='Make it 60 days.')
        self.assertEqual(got['state'], 'drafted', got)
        self.assertEqual(got['source'], 'reader_fix')
        self.assertEqual(got['passed_over'][0]['basis'], 'B1')

    def test_generating_past_every_basis_needs_a_reason_for_every_one(self):
        why = [{'basis': 'B1', 'why': 'No.'}, {'basis': 'B2', 'why': 'No.'}]
        got, _ = draft(reply('generated', passed_over=why))
        self.assertEqual(got['state'], 'held')
        self.assertIn('B3', got['reasons'][0])

    def test_a_basis_it_was_never_given_is_held(self):
        got, _ = draft(reply('B9'))
        self.assertEqual(got['state'], 'held')
        self.assertIn('not one of the bases', got['reasons'][0])

    def test_the_prompt_lists_the_bases_in_order_with_the_house_rules(self):
        _, the_model = draft(reply('B1'), reader_fix='Make it 90 days.')
        prompt = the_model.requests[0].prompt
        self.assertIn('WRITING STYLE GUIDE', prompt)
        self.assertIn('WRITE IN THIS REGISTER: plain', prompt)
        self.assertLess(prompt.index('B1 [source_fix]'), prompt.index('B3 [reader_fix]'))
        self.assertIn('UNIT sec2/b/1', prompt)
        self.assertIn('[1] ' + SENTENCE, prompt)
        self.assertNotIn('UNIT sec1', prompt)
        self.assertEqual(the_model.requests[0].model, model_mod.STRONG)


class WhatFailsIsHeldWithTheReason(unittest.TestCase):

    def test_an_edit_the_executor_finds_ambiguous_names_gate_5(self):
        text = amend.normalized(BILL.replace(
            '(1) A person affected has 30 days to seek review.',
            '(1) A person affected has 30 days to seek review, and 30 days is final.'))
        the_result = result(text=text)
        the_result['findings'][0]['quotes'] = []
        the_result['findings'][0]['level'] = 'bigger_picture'
        got, _ = draft(reply('B1'), the_result=the_result)
        self.assertEqual(got['state'], 'held')
        self.assertTrue(any('gate 5' in r and 'ambiguous' in r for r in got['reasons']),
                        got['reasons'])

    def test_words_that_are_not_in_the_sentence_are_held_not_widened(self):
        got, _ = draft(reply('B1', instructions=[edit(phrase='ninety days')]))
        self.assertEqual(got['state'], 'held')
        self.assertIn('are not in sentence 1 of sec2/b/1', got['reasons'][0])

    def test_a_unit_that_is_not_in_the_measure_is_held(self):
        got, _ = draft(reply('B1', instructions=[edit(target='sec9/z')]))
        self.assertEqual(got['state'], 'held')
        self.assertIn('not a unit of this measure', got['reasons'][0])

    def test_a_structural_edit_on_a_missing_unit_is_held_by_gate_5(self):
        got, _ = draft(reply('B1', instructions=[
            {'op': 'add_at_end', 'target': 'sec9', 'insert': '(d) New text.'}]))
        self.assertEqual(got['state'], 'held')
        self.assertTrue(any('gate 5' in r for r in got['reasons']), got['reasons'])

    def test_a_sentence_number_out_of_range_is_held(self):
        got, _ = draft(reply('B1', instructions=[edit(sentence=4)]))
        self.assertEqual(got['state'], 'held')
        self.assertIn('sentence 4 is not in sec2/b/1', got['reasons'][0])

    def test_an_edit_that_changes_nothing_is_held(self):
        got, _ = draft(reply('B1', instructions=[edit(insert='30 days')]))
        self.assertEqual(got['state'], 'held')
        self.assertIn('changes nothing', got['reasons'][0])

    def test_an_amendment_with_no_written_text_is_held(self):
        got, _ = draft(reply('B1', text=''))
        self.assertEqual(got['state'], 'held')
        self.assertIn('no written text', got['reasons'][0])

    def test_no_instruction_is_held(self):
        got, _ = draft(reply('B1', instructions=[]))
        self.assertEqual(got['state'], 'held')

    def test_the_model_saying_no_edit_can_answer_it_is_held_with_its_reason(self):
        got, _ = draft({'basis': 'generated', 'instructions': [],
                        'held': 'The problem is in another law.'})
        self.assertEqual(got['state'], 'held')
        self.assertIn('The problem is in another law.', got['reasons'][0])

    def test_a_reply_that_is_not_json_is_held(self):
        got, _ = draft('I would extend the deadline.')
        self.assertEqual(got['state'], 'held')
        self.assertIn('could not be read', got['reasons'][0])

    def test_a_model_with_no_reply_is_held(self):
        class Gone(model_mod.Model):
            def complete(self, request):
                raise model_mod.ModelUnavailable('no recorded reply')
        got = ar.draft(result(), FID, Gone(), library=LIBRARY, records={})
        self.assertEqual(got['state'], 'held')


class TheEditIsTheMeasuresOwnWords(unittest.TestCase):

    def test_a_loosely_typed_phrase_strikes_the_measures_exact_words(self):
        got, _ = draft(reply('B1', instructions=[edit(phrase='30  DAYS')]))
        self.assertEqual(got['state'], 'drafted', got)
        self.assertEqual(got['instructions'][0]['text'], '30 days')

    def test_every_instruction_is_marked_as_classified_by_the_model(self):
        got, _ = draft(reply('B1'))
        self.assertTrue(all(i['model_classified'] for i in got['instructions']))
        self.assertEqual(got['confidence'], 'medium')

    def test_two_instructions_each_see_the_text_the_one_before_left(self):
        got, _ = draft(reply('B1', instructions=[
            edit(phrase='30 days', insert='60 days'),
            edit(phrase='60 days', insert='60 days after notice')]))
        self.assertEqual(got['state'], 'drafted', got)
        self.assertIn('60 days after notice', got['changes'][1]['after'])

    def test_it_is_written_in_the_analysis_register(self):
        got, the_model = draft(reply('B1'), the_result=result(register='professional'))
        self.assertEqual(got['register'], 'professional')
        self.assertIn('WRITE IN THIS REGISTER: professional', the_model.requests[0].prompt)

    def test_style_problems_are_reported_and_withhold_nothing(self):
        got, _ = draft(reply('B1', text='More time.'))
        self.assertEqual(got['state'], 'drafted', got)
        self.assertTrue(got['style']['problems'])


class RefusedBeforeAnyModelCall(unittest.TestCase):

    def refused(self, the_result, finding_id=FID, reader_fix=''):
        the_model = Replies(reply('B1'))
        with self.assertRaises(ar.NotDraftable) as caught:
            ar.draft(the_result, finding_id, the_model, reader_fix=reader_fix,
                     library=LIBRARY, records={})
        self.assertEqual(the_model.requests, [])
        return caught.exception.code

    def test_an_unknown_finding(self):
        self.assertEqual(self.refused(result(), 'P04/sec9/1'), 'no_finding')

    def test_a_withheld_finding(self):
        self.assertEqual(self.refused(result(), 'P04/sec2/b/2/1'), 'withheld')

    def test_an_unfinished_analysis(self):
        self.assertEqual(self.refused(result(state='over_budget')), 'unfinished')

    def test_an_analysis_without_its_text(self):
        self.assertEqual(self.refused(result(text='')), 'no_text')

    def test_a_reader_fix_that_is_too_long(self):
        self.assertEqual(self.refused(result(), reader_fix='x' * 2001), 'too_long')


if __name__ == '__main__':
    unittest.main()
