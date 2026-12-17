"""Pass 5: a statement of law is bound to a passage read in full from an authority.

Working principle 3.9 is the rule these tests exist for: a citation is never
attached from memory or from a search snippet, and hedges in the source are kept
at the same strength. So the checker has to be able to say no, and the one
worked topic has to keep its hedge where the Court put it.
"""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'knowledge-index', 'tools'))
import authority  # noqa: E402
import check_law  # noqa: E402

TOPIC = 'may-permissive-or-imperative'


def topic():
    path = os.path.join(ROOT, 'knowledge-index', 'current-law', 'topics', TOPIC + '.json')
    with open(path, encoding='utf-8') as handle:
        return json.load(handle)


class TheQuoteCheck(unittest.TestCase):
    def test_whitespace_is_the_only_thing_normalized(self):
        self.assertEqual(check_law.squeeze('a b\nc'), 'abc')
        self.assertEqual(check_law.squeeze('A.B,'), 'A.B,')
        self.assertNotEqual(check_law.squeeze('May'), check_law.squeeze('may'))

    def test_a_quote_that_is_not_in_the_authority_fails(self):
        bad = dict(topic())
        bad['supports'] = [{'quote': 'The word may is always and in every case permissive.',
                            'supports_sentence': 'x'}]
        problems = check_law.check_topic(bad)
        self.assertTrue(any('not in the stored authority' in p for p in problems), problems)

    def test_a_quote_too_short_to_rely_on_is_refused(self):
        bad = dict(topic())
        bad['supports'] = [{'quote': 'may is permissive', 'supports_sentence': 'x'}]
        problems = check_law.check_topic(bad)
        self.assertTrue(any('too short' in p for p in problems), problems)

    def test_a_quote_must_say_which_sentence_it_supports(self):
        bad = dict(topic())
        bad['supports'] = [dict(bad['supports'][0])]
        bad['supports'][0]['supports_sentence'] = ''
        self.assertTrue(any('which sentence' in p for p in check_law.check_topic(bad)))

    def test_a_checked_topic_with_no_passage_rests_on_nothing(self):
        bad = dict(topic())
        bad['supports'] = []
        self.assertTrue(any('rests on nothing' in p for p in check_law.check_topic(bad)))

    def test_a_checked_topic_whose_authority_is_not_stored_fails(self):
        bad = dict(topic())
        bad['authority_short_name'] = 'nothing-was-ever-stored-here'
        self.assertTrue(any('is not stored' in p for p in check_law.check_topic(bad)))

    def test_a_topic_needing_work_must_say_why(self):
        bad = {'topic_id': 't', 'question': 'q', 'state': 'needs_work',
               'assigns_status': 'unreviewed'}
        self.assertTrue(any('must say why' in p for p in check_law.check_topic(bad)))

    def test_a_topic_needing_work_states_no_rule(self):
        bad = {'topic_id': 't', 'question': 'q', 'state': 'needs_work',
               'assigns_status': 'unreviewed', 'why_it_needs_work': 'because',
               'rule': 'may is permissive'}
        self.assertTrue(any('states no rule' in p for p in check_law.check_topic(bad)))

    def test_a_topic_needing_work_leaves_its_statements_unreviewed(self):
        bad = {'topic_id': 't', 'question': 'q', 'state': 'needs_work',
               'assigns_status': 'current', 'why_it_needs_work': 'because'}
        self.assertTrue(any('unreviewed' in p for p in check_law.check_topic(bad)))

    def test_an_unknown_state_is_refused(self):
        bad = dict(topic())
        bad['state'] = 'probably fine'
        self.assertTrue(any('state is' in p for p in check_law.check_topic(bad)))


class TheWorkedTopic(unittest.TestCase):
    def test_it_passes_its_own_check(self):
        self.assertEqual(check_law.check_topic(topic()), [])

    def test_its_quote_really_is_in_the_stored_authority(self):
        got = topic()
        text = authority.stored_text(got['authority_short_name'])
        self.assertIsNotNone(text)
        self.assertIn(check_law.squeeze(got['supports'][0]['quote']), check_law.squeeze(text))

    def test_the_stored_authority_is_the_opinion_it_claims_to_be(self):
        text = authority.stored_text(topic()['authority_short_name'])
        self.assertIn('KINGDOMWARE', text.upper())

    def test_the_rule_keeps_the_hedge_where_the_court_put_it(self):
        """One qualifier, and it is on shall.

        "Unlike the word may, which implies discretion, the word shall usually
        connotes a requirement." The usually modifies what shall connotes. The
        clause about may is unqualified, and a rule that treats the sentence as
        hedging may has inverted it. Claude did exactly that in the first draft
        and the project lead caught it, so the rule now has to say where the
        qualifier sits.
        """
        rule = topic()['rule']
        self.assertIn('usually', rule)
        self.assertIn('no qualifier', rule)
        for overstatement in ('always', 'in every case', 'absolutely', 'never'):
            self.assertNotIn(overstatement, rule.lower(), rule)

    def test_the_rule_uses_the_courts_own_verb_for_may(self):
        """implies, not means. Strengthening the verb is what 3.9 forbids here."""
        rule = topic()['rule']
        self.assertIn('implying discretion', rule)
        self.assertIn('not with means', rule)

    def test_how_the_hedge_was_read_is_written_down(self):
        self.assertIn('inverts the sentence', topic()['how_the_hedge_was_read'])

    def test_it_records_that_the_official_url_is_not_where_it_was_read(self):
        got = topic()
        self.assertNotEqual(got['authority_url_official'],
                            got['authority_url_retrieved_from'])
        self.assertIn('404', got['why_the_official_url_is_not_where_this_was_read'])

    def test_the_lead_it_did_not_rely_on_is_recorded_as_a_lead(self):
        self.assertIn('not relied on', topic()['not_relied_on'])

    def test_it_carries_the_hash_of_what_was_read(self):
        got = topic()
        self.assertEqual(len(got['sha256']), 64)


class TheExtractor(unittest.TestCase):
    def test_a_curly_quote_is_decoded_rather_than_left_as_a_control_byte(self):
        text = authority.stored_text(TOPIC and 'kingdomware-579us162-slip')
        self.assertNotIn(chr(0x93), text)
        self.assertNotIn(chr(0x94), text)
        self.assertIn('“', text)

    def test_it_reads_html_without_the_markup(self):
        got = authority.extract_html(b'<html><style>x{}</style><p>Hello &amp; well.</p>')
        self.assertIn('Hello', got)
        self.assertNotIn('<p>', got)
        self.assertNotIn('x{}', got)

    def test_every_status_pass_5_assigns_is_named(self):
        self.assertEqual(sorted(check_law.STATUSES),
                         sorted(('current', 'superseded', 'unreviewed')))


class TheArchiveIsUsedReadOnly(unittest.TestCase):
    """The project lead's rule: refer to captures that exist, do not make new ones.

    It cannot store an archived error page, it makes nothing here an
    outward-facing write, and federal sources are already crawled heavily. The
    residual risk is written into authority.snapshots: a live document never
    captured will not be captured by us either.
    """

    def setUp(self):
        self.archived = topic()['archived']

    def test_the_tool_has_no_way_to_ask_for_a_capture(self):
        self.assertFalse(hasattr(authority, 'archive'))
        with open(os.path.join(ROOT, 'knowledge-index', 'tools', 'authority.py'),
                  encoding='utf-8') as handle:
            source = handle.read()
        self.assertNotIn('web.archive.org/save', source)

    def test_only_two_hundred_captures_are_returned(self):
        with open(os.path.join(ROOT, 'knowledge-index', 'tools', 'authority.py'),
                  encoding='utf-8') as handle:
            self.assertIn('filter=statuscode:200', handle.read())

    def test_the_capture_read_was_taken_before_the_withdrawal(self):
        read = self.archived['what_was_read']
        self.assertLess(read['captured'], '2026')
        self.assertIn('404', read['state_today'])

    def test_the_topic_cites_the_dated_capture_and_not_a_year_alias(self):
        self.assertIn('/20181110055352id_/', topic()['authority_url_retrieved_from'])

    def test_two_captures_agree_on_the_bytes(self):
        self.assertIn('same sha256', self.archived['what_was_read']['corroboration'])

    def test_the_durable_official_url_has_an_existing_capture(self):
        durable = self.archived['durable_official_publication']
        self.assertIn('web.archive.org', durable['existing_capture'])
        self.assertIn('boundvolumes', durable['url'])

    def test_what_was_submitted_is_recorded_rather_than_tidied_away(self):
        said = self.archived['nothing_was_submitted_for_saving']
        self.assertIn('One save request was made before the instruction', said)
        self.assertIn('No save was ever submitted for the withdrawn url', said)

    def test_the_residual_risk_is_written_down(self):
        self.assertIn('never been captured', authority.snapshots.__doc__)

    def test_no_outbound_request_carries_the_project_name(self):
        """A third party's access log is no place for the user's information."""
        self.assertNotIn('legislative', authority.USER_AGENT.lower())
        self.assertNotIn('red-team', authority.USER_AGENT.lower())
