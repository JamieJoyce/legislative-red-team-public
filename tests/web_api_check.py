"""The HTTP routes of api/web.py, including the play-once rule over HTTP (D104).

Not named test_*.py on purpose: it needs FastAPI, which the plain test run does
not have. `tools/check.py` runs it as its own check, with the Python that has
`api/requirements.txt` installed (var/venv locally, the runner's Python in
continuous integration), and fails if that Python cannot import FastAPI.

  var/venv/bin/python -m unittest tests/web_api_check.py
"""
import json
import os
import sys
import threading
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))

from fastapi.testclient import TestClient  # noqa: E402

import durable  # noqa: E402
import fetch_text  # noqa: E402
import identify  # noqa: E402
import code_citation  # noqa: E402
import page_link  # noqa: E402
import title_search  # noqa: E402
import live  # noqa: E402
import version_match  # noqa: E402
import accounts  # noqa: E402
import mailer  # noqa: E402
import reports  # noqa: E402
import shares  # noqa: E402
import web  # noqa: E402
sys.path.insert(0, ROOT)
from tests import web_fixture  # noqa: E402

# Every replaceable part of the server at a safe test value before any test:
# no comparison with official versions (the real one reads Congress.gov and
# GovInfo), a signed-in reader (D167), mail recorded and never sent.
web_fixture.fresh()

# What the stand-in fetcher returns: the provenance api/fetch_text.py records.
SOURCE = {'measure_id': '119-s-5653', 'text_version_id': '119-s-5653-is',
          'citation': 'S. 5653', 'version': 'is', 'version_name': 'Introduced in Senate',
          'title': 'A bill to test.', 'source': 'govinfo', 'source_id': 'BILLS-119s5653is',
          'url': 'https://www.govinfo.gov/content/pkg/BILLS-119s5653is/xml/BILLS-119s5653is.xml',
          'sha256': 'a' * 64,
          'retrieved_at': '2026-11-18T12:00:00Z', 'public': True}
FETCHED_TEXT = 'S. 5653\nSEC. 1. Short title.\nThis Act may be cited as the Test Act.\n'
ASKED = []


def runs(entries):
    """The library's entries that are runs of the tool, without the demo's six examples (D183)."""
    return [e for e in entries if e.get('source') != 'demo']


def fake_fetch(value):
    """Answers as fetch_text.official_text does, with no network."""
    ASKED.append(value)
    if 'nonesuch' in value:
        raise identify.Unresolvable('Congress.gov has no S. 99999 in the 119th Congress.',
                                    'not_found')
    if 'down' in value:
        raise fetch_text.Unavailable('Congress.gov is not answering.', 'congress.gov')
    if 'huge' in value:
        raise fetch_text.TooLarge('The official file is over 64 MB.')
    return fetch_text.Fetched(FETCHED_TEXT, dict(SOURCE, input=value))

GATE = threading.Event()


SEEN = {}
SEEN_TEXT = []


def fake_analyse(text, the_model, register, on_event, **options):
    """Emits a little progress, waits until the test lets it finish, then returns."""
    SEEN.update(options)
    SEEN_TEXT.append(text)
    on_event('intake', {'characters': len(text), 'text': text, 'sections': []})
    on_event('leads', {'step': 'P04', 'unit': 'sec1',
                       'leads': [{'id': 'P04/sec1/1', 'path': 'sec1'},
                                 {'id': 'P04/sec1/2', 'path': 'sec1'}]})
    GATE.wait(5)
    return {'state': 'done', 'register': register,
            'findings': [{'claim_id': 'P04/sec1/1', 'text': 'Shown.'}],
            'leads': [{'id': 'P04/sec1/1', 'path': 'sec1'},
                      {'id': 'P04/sec1/2', 'path': 'sec1'}],
            'parts': {}}


class Routes(unittest.TestCase):

    def setUp(self):
        GATE.clear()
        web_fixture.fresh(ANALYSE=fake_analyse, FETCH=fake_fetch)
        del ASKED[:]
        self.client = TestClient(web.app)

    def tearDown(self):
        GATE.set()
        web_fixture.fresh()

    def test_the_shared_reset_records_mail_and_refuses_unknown_names(self):
        sent = web_fixture.fresh()
        web.SEND_MAIL('a@example.org', 'Subject', 'Body')
        self.assertEqual(sent, [('a@example.org', 'Subject', 'Body')])
        with self.assertRaises(AttributeError):
            web_fixture.fresh(NO_SUCH_PART=1)

    def start(self, **body):
        body.setdefault('text', 'SEC. 1. A.\nText.')
        return self.client.post('/analyses', json=body)

    def wait_done(self, run_id, seconds=5.0):
        end = time.time() + seconds
        while time.time() < end:
            got = self.client.get('/analyses/' + run_id).json()
            if got['state'] != 'running':
                return got
            time.sleep(0.02)
        self.fail('the run did not finish')

    def test_the_figures_are_counted_and_named(self):
        got = self.client.get('/figures')
        self.assertEqual(got.status_code, 200)
        self.assertEqual(sorted(got.json()), ['index_records', 'law_sections', 'patterns'])
        self.assertGreater(got.json()['patterns'], 0)

    def test_the_knowledge_base_reads_the_tools_own_material(self):
        got = self.client.get('/knowledge')
        self.assertEqual(got.status_code, 200)
        body = got.json()
        self.assertEqual(sorted(body), ['coi', 'method', 'patterns', 'sources', 'standards',
                                        'style', 'tensions'])
        self.assertEqual(len(body['method']['checks']), 9)
        self.assertEqual(len(body['patterns']), front_figures_count())
        self.assertEqual(len(body['coi']['types']), 14)

    def test_the_library_ends_with_the_demos_six_examples(self):
        entries = self.client.get('/library').json()['entries']
        self.assertEqual([e['id'] for e in entries[-6:]],
                         ['demo-efta', 'demo-saa', 'demo-gnd', 'demo-granite', 'demo-baaja',
                          'demo-dncpledge'])
        one = self.client.get('/library/demo-efta')
        self.assertEqual(one.status_code, 200)
        self.assertIn('analysis', one.json()['demo'])
        self.assertEqual(self.client.get('/library/demo-nothing').status_code, 404)

    def test_text_starts_a_run(self):
        got = self.start()
        self.assertEqual(got.status_code, 202)
        body = got.json()
        self.assertEqual(body['state'], 'running')
        self.assertEqual(body['events'], '/analyses/%s/events' % body['id'])

    def test_a_link_is_fetched_and_analysed(self):
        link = 'https://www.congress.gov/bill/119th-congress/senate-bill/5653'
        got = self.start(text='', url=link)
        self.assertEqual(got.status_code, 202)
        self.assertEqual(ASKED, [link])
        self.assertEqual(got.json()['source']['text_version_id'], '119-s-5653-is')
        run_id = got.json()['id']
        GATE.set()
        done = self.wait_done(run_id)
        # The analysis ran on the official text, and its result records where
        # that text came from and that it is public (D105).
        self.assertEqual(SEEN_TEXT[-1], FETCHED_TEXT)
        source = done['result']['source']
        self.assertEqual(source['text_version_id'], '119-s-5653-is')
        self.assertEqual(source['source_id'], 'BILLS-119s5653is')
        self.assertTrue(source['public'])

    def test_a_bill_number_is_fetched_too(self):
        got = self.start(text='', bill='S. 5653')
        self.assertEqual(got.status_code, 202)
        self.assertEqual(ASKED, ['S. 5653'])

    def test_the_first_event_says_what_official_text_was_fetched(self):
        """Spec section 3: "Getting the official text" comes before intake."""
        run_id = self.start(text='', bill='S. 5653').json()['id']
        threading.Timer(0.3, GATE.set).start()
        with self.client.stream('GET', '/analyses/%s/events' % run_id) as stream:
            body = ''.join(stream.iter_text())
        self.assertLess(body.index('event: source'), body.index('event: intake'))
        self.assertIn('"text_version_id": "119-s-5653-is"', body)

    def test_pasted_text_has_no_source_event_and_no_source(self):
        run_id = self.start().json()['id']
        threading.Timer(0.3, GATE.set).start()
        with self.client.stream('GET', '/analyses/%s/events' % run_id) as stream:
            body = ''.join(stream.iter_text())
        self.assertNotIn('event: source', body)
        self.assertNotIn('source', self.wait_done(run_id)['result'])

    def test_a_bill_that_cannot_be_resolved_is_refused_with_the_reason(self):
        got = self.start(text='', bill='S. 99999 nonesuch')
        self.assertEqual(got.status_code, 422)
        self.assertEqual(got.json()['reason'], 'not_found')
        self.assertIn('no S. 99999', got.json()['error'])

    def test_a_service_that_is_down_is_a_503_and_starts_nothing(self):
        got = self.start(text='', bill='S. 5653 down')
        self.assertEqual(got.status_code, 503)
        self.assertEqual(got.json()['reason'], 'unavailable')
        self.assertEqual(got.json()['service'], 'congress.gov')

    def test_a_file_too_large_to_be_a_bill_is_a_413(self):
        got = self.start(text='', bill='huge')
        self.assertEqual(got.status_code, 413)
        self.assertEqual(got.json()['reason'], 'too_large')

    def test_nothing_is_fetched_for_an_unknown_register(self):
        got = self.start(text='', bill='S. 5653', register='breezy')
        self.assertEqual(got.status_code, 400)
        self.assertEqual(ASKED, [])

    def test_a_pasted_text_that_is_an_official_version_runs_as_that_version(self):
        # D165: every section has the official version's words, so the official
        # text is analyzed and the run is official, as if the bill were named.
        pasted = []

        def same(text):
            pasted.append(text)
            return version_match.Match(
                version_match.SAME, {'text_version_id': '119-s-5653-is', 'citation': 'S. 5653'},
                fetch_text.Fetched(FETCHED_TEXT, dict(SOURCE)))
        web.MATCH = same
        got = self.start(text='S. 5653 as I copied it\nSEC. 1. Short title.')
        self.assertEqual(got.status_code, 202)
        reply = got.json()
        self.assertEqual(pasted, ['S. 5653 as I copied it\nSEC. 1. Short title.'])
        self.assertEqual(reply['match']['outcome'], 'same')
        self.assertEqual(reply['source']['text_version_id'], '119-s-5653-is')
        GATE.set()
        self.wait_done(reply['id'])
        self.assertEqual(SEEN_TEXT[-1], FETCHED_TEXT)

    def test_a_pasted_text_that_differs_runs_as_given_and_says_how(self):
        web.MATCH = lambda text: version_match.Match(
            version_match.DIFFERS, {'text_version_id': '119-s-5653-is', 'citation': 'S. 5653'},
            differ=['sec3'], added=['sec9'], matching=4, sections=6)
        got = self.start(text='SEC. 1. A.\nMy own text.')
        reply = got.json()
        self.assertNotIn('source', reply)
        self.assertEqual(reply['match']['differ'], ['section 3'])
        self.assertEqual(reply['match']['added'], ['section 9'])
        GATE.set()
        self.wait_done(reply['id'])
        self.assertEqual(SEEN_TEXT[-1], 'SEC. 1. A.\nMy own text.')

    def test_a_comparison_that_fails_never_stops_the_analysis(self):
        def broken(text):
            raise ValueError('a bug in the comparison')
        web.MATCH = broken
        got = self.start(text='SEC. 1. A.\nText.')
        self.assertEqual(got.status_code, 202)
        self.assertEqual(got.json()['match']['outcome'], 'unchecked')

    def test_an_uncompared_text_is_not_said_to_differ_from_an_official_bill(self):
        # Review of D167: when the comparison failed, whether the text is an
        # official bill is not known, and the refusal must not say it is not.
        web.ACCOUNT = web.no_account
        def broken(text):
            raise ValueError('Congress.gov is not answering')
        web.MATCH = broken
        got = self.start(text='SEC. 1. A.\nText.')
        self.assertEqual(got.status_code, 401)
        self.assertEqual(got.json()['match']['outcome'], 'unchecked')
        self.assertEqual(got.json()['error'], web.SIGN_IN_NEEDED_UNCHECKED)
        self.assertNotIn('does not match', got.json()['error'])

    def test_a_draft_from_a_reader_not_signed_in_is_refused_and_nothing_runs(self):
        # D167: reader-supplied text is private, and a private draft needs an account.
        web.ACCOUNT = web.no_account
        web.MATCH = lambda text: version_match.Match(
            version_match.DIFFERS, {'text_version_id': '119-s-5653-is', 'citation': 'S. 5653'},
            differ=['sec3'], matching=4, sections=5)
        seen = len(SEEN_TEXT)
        got = self.start(text='SEC. 1. A.\nMy own draft.')
        self.assertEqual(got.status_code, 401)
        self.assertEqual(got.json()['reason'], 'sign_in_needed')
        self.assertEqual(got.json()['match']['differ'], ['section 3'])
        self.assertEqual(got.json()['error'], web.SIGN_IN_NEEDED)
        self.assertEqual(len(SEEN_TEXT), seen)
        self.assertEqual(web.RUNS._runs, {})

    def test_a_draft_is_refused_without_an_account_when_nothing_compares_it(self):
        web.ACCOUNT = web.no_account
        got = self.start(text='SEC. 1. A.\nMy own draft.')
        self.assertEqual(got.status_code, 401)
        self.assertNotIn('match', got.json())
        self.assertEqual(got.json()['error'], web.SIGN_IN_NEEDED_UNCHECKED)

    def test_a_pasted_official_version_needs_no_account(self):
        # D166 point 1: an official bill is public and needs no account.
        web.ACCOUNT = web.no_account
        web.MATCH = lambda text: version_match.Match(
            version_match.SAME, {'text_version_id': '119-s-5653-is', 'citation': 'S. 5653'},
            fetch_text.Fetched(FETCHED_TEXT, dict(SOURCE)))
        self.assertEqual(self.start(text='S. 5653 pasted').status_code, 202)

    def test_a_bill_by_number_needs_no_account(self):
        web.ACCOUNT = web.no_account
        self.assertEqual(self.start(text='', bill='S. 5653').status_code, 202)

    def test_a_bill_named_by_number_is_not_compared(self):
        asked = []
        web.MATCH = lambda text: asked.append(text)
        self.assertEqual(self.start(text='', bill='S. 5653').status_code, 202)
        self.assertEqual(asked, [])

    def test_a_fetched_text_is_not_held_to_the_request_body_guard(self):
        """MAX_REQUEST_CHARACTERS guards what a client sends; a fetched bill has no cap."""
        long_text = 'SEC. 1. A.\n' + 'x' * (web.MAX_REQUEST_CHARACTERS + 10)
        web.FETCH = lambda value: fetch_text.Fetched(long_text, dict(SOURCE))
        self.assertEqual(self.start(text='', bill='S. 5653').status_code, 202)

    def test_a_title_answers_with_the_matches_to_choose_from(self):
        asked = []

        def fake_search(query):
            asked.append(query)
            if 'Nothing' in query:
                return []
            return [{'measure_id': '119-s-2557', 'congress': 119, 'type': 's', 'number': 2557,
                     'citation': 'S. 2557', 'title': query, 'version': 'is', 'date': None}]

        def titled(value):
            raise identify.TitleGiven(value)

        web.FETCH, web.TITLE_SEARCH = titled, fake_search
        try:
            r = self.start(text='', bill='Some Transparency Act')
            self.assertEqual(r.status_code, 422)
            self.assertEqual(r.json()['reason'], 'choose')
            self.assertEqual(r.json()['matches'][0]['measure_id'], '119-s-2557')
            r = self.start(text='', bill='Nothing Matches Act')
            self.assertEqual(r.json()['reason'], 'no_match')
            self.assertEqual(asked, ['Some Transparency Act', 'Nothing Matches Act'])
        finally:
            web.TITLE_SEARCH = title_search.search

    def test_a_code_citation_offers_the_laws_in_its_source_credit(self):
        # Roadmap M2 step 3.3: never a guess; the reader chooses the law.
        asked = []

        def fake_lookup(title, section):
            asked.append((title, section))
            if section == '99999':
                raise identify.Unresolvable('No such section.', 'not_found')
            return {'citation': '5 U.S.C. 552', 'heading': 'Public information',
                    'status': '', 'matches': [
                        {'measure_id': 'pl-114-185', 'congress': 114, 'citation': 'Pub. L. 114-185',
                         'title': '\u00a7 2; 130 Stat. 538', 'date': '2016-06-30'}]}

        def cited(value):
            raise identify.CodeCitationGiven('5', value.split()[-1], value)

        web.FETCH, web.CODE_LOOKUP = cited, fake_lookup
        try:
            r = self.start(text='', bill='5 U.S.C. 552')
            self.assertEqual(r.status_code, 422)
            body = r.json()
            self.assertEqual(body['reason'], 'choose')
            self.assertEqual(body['citation'], '5 U.S.C. 552')
            self.assertEqual(body['matches'][0]['measure_id'], 'pl-114-185')
            self.assertIn('5 U.S.C. 552 (Public information)', body['error'])
            r = self.start(text='', bill='5 U.S.C. 99999')
            self.assertEqual(r.json()['reason'], 'not_found')
            self.assertEqual(asked, [('5', '552'), ('5', '99999')])
        finally:
            web.CODE_LOOKUP = code_citation.lookup

    def test_a_house_or_senate_page_offers_the_bills_it_names(self):
        # Roadmap M2 step 3.4 (D163, D164): one bill or several, the reader chooses,
        # and a bill's name that matched no bill is said.
        def fake_read(url):
            if 'empty' in url:
                raise identify.Unresolvable('That page names no bill.', 'no_bill_on_page')
            return {'matches': [{'measure_id': '119-hr-4405', 'congress': 119,
                                 'citation': 'H.R. 4405',
                                 'title': 'Epstein Files Transparency Act', 'date': None,
                                 'note': 'Linked from the page.'}],
                    'unmatched': ['Privacy Act'] if 'names' in url else []}

        def paged(value):
            raise identify.PageGiven(value)

        web.FETCH, web.PAGE_READ = paged, fake_read
        try:
            r = self.start(text='', url='https://www.house.gov/story')
            self.assertEqual(r.status_code, 422)
            self.assertEqual(r.json()['reason'], 'choose')
            self.assertEqual(r.json()['matches'][0]['measure_id'], '119-hr-4405')
            self.assertEqual(r.json()['error'], 'That page names this bill. Is it the one you mean?')
            r = self.start(text='', url='https://www.house.gov/names')
            self.assertEqual(r.json()['error'], 'That page names this bill. Is it the one you '
                             'mean? It also names the Privacy Act, but no bill with that title '
                             'was found.')
            self.assertEqual(r.json()['unmatched'], ['Privacy Act'])
            r = self.start(text='', url='https://www.house.gov/empty')
            self.assertEqual(r.json()['reason'], 'no_bill_on_page')
        finally:
            web.PAGE_READ = page_link.matches

    def test_text_and_link_together_are_refused(self):
        self.assertEqual(self.start(url='https://www.govinfo.gov/x').status_code, 400)
        self.assertEqual(self.start(text='', url='https://www.govinfo.gov/x',
                                    bill='S. 1').status_code, 400)
        self.assertEqual(ASKED, [])

    def test_nothing_at_all_is_refused(self):
        self.assertEqual(self.start(text='').status_code, 400)

    def test_an_unknown_register_is_refused(self):
        got = self.start(register='breezy')
        self.assertEqual(got.status_code, 400)
        self.assertEqual(sorted(got.json()['register']), ['plain', 'professional'])

    def test_an_unknown_research_depth_is_refused(self):
        """D139: quick or deep, nothing else."""
        got = self.start(research='medium')
        self.assertEqual(got.status_code, 400)
        self.assertEqual(sorted(got.json()['research']), ['deep', 'quick'])

    def test_the_research_depth_reaches_the_analysis(self):
        run_id = self.start(research='quick').json()['id']
        GATE.set()
        self.wait_done(run_id)
        self.assertEqual(SEEN.get('research'), 'quick')

    def test_an_unknown_analysis_is_not_found(self):
        self.assertEqual(self.client.get('/analyses/nope').status_code, 404)
        self.assertEqual(self.client.get('/analyses/nope/events').status_code, 404)

    def test_the_stream_carries_the_run_and_ends_with_done(self):
        run_id = self.start().json()['id']
        threading.Timer(0.3, GATE.set).start()
        with self.client.stream('GET', '/analyses/%s/events' % run_id) as stream:
            body = ''.join(stream.iter_text())
        self.assertIn('event: intake', body)
        self.assertIn('event: leads', body)
        self.assertIn('event: done', body)
        self.assertIn('"set_aside": ["P04/sec1/2"]', body)

    def test_a_finished_run_has_no_stream_only_its_result(self):
        run_id = self.start().json()['id']
        GATE.set()
        got = self.wait_done(run_id)
        self.assertEqual(got['state'], 'done')
        self.assertEqual(got['result']['findings'][0]['claim_id'], 'P04/sec1/1')
        again = self.client.get('/analyses/%s/events' % run_id)
        self.assertEqual(again.status_code, 410)
        self.assertEqual(again.json()['result'], '/analyses/%s' % run_id)

    def test_a_reconnect_resumes_after_the_last_event_it_saw(self):
        run_id = self.start().json()['id']
        time.sleep(0.2)
        threading.Timer(0.3, GATE.set).start()
        with self.client.stream('GET', '/analyses/%s/events' % run_id,
                                headers={'Last-Event-ID': '1'}) as stream:
            body = ''.join(stream.iter_text())
        self.assertNotIn('event: intake', body)
        self.assertIn('event: leads', body)

    def test_no_run_is_capped_or_refused_for_cost(self):
        # D83 and D100: the quote is the price, never a limit.
        self.start()
        self.assertIn('budget_cents', SEEN)
        self.assertIsNone(SEEN['budget_cents'])

    def test_a_bill_longer_than_the_demo_servers_limit_is_accepted(self):
        got = self.start(text='SEC. 1. A.\n' + 'x' * 450000)
        self.assertEqual(got.status_code, 202)

    def test_a_run_is_given_the_index_version(self):
        """Gate 2 withholds every finding whose records do not name the index
        version, so a run started without it shows nothing at all."""
        run_id = self.start().json()['id']
        GATE.set()
        self.wait_done(run_id)
        self.assertEqual(SEEN.get('index_version'), durable.index_version())
        self.assertTrue(SEEN['index_version'])


class SignedIn(unittest.TestCase):
    """Roadmap M2 step 7 (D167 to D169): sign-in by emailed link, and drafts only their owner opens."""

    def setUp(self):
        GATE.set()
        self.mail = web_fixture.fresh(ANALYSE=fake_analyse, FETCH=fake_fetch,
                                      ACCOUNT=web.account_id, EMAIL=web.account_email)

    @property
    def sent(self):
        """(to, body) of each email recorded, as these tests read them."""
        return [(to, body) for to, _subject, body in self.mail]

    def tearDown(self):
        web_fixture.fresh()

    def test_the_owner_shares_a_draft_by_email_and_takes_it_back(self):
        # D175: "Share with named people by email (recommended)".
        mine = self.signed_in('a@example.org')
        run_id = mine.post('/analyses', json={
            'text': 'SEC. 1. SHORT TITLE.\nThis Act may be cited as the Plain Rules Act.'}).json()['id']
        self.finished(mine, run_id)
        self.assertTrue(mine.get('/analyses/' + run_id).json()['yours'])
        added = mine.post('/analyses/%s/shares' % run_id, json={'email': ' B@Example.org '})
        self.assertEqual(added.status_code, 201)
        self.assertEqual([x['email'] for x in added.json()['shared_with']], ['b@example.org'])
        self.assertTrue(added.json()['told'])
        to, subject, body = self.mail[-1]
        self.assertEqual(to, 'b@example.org')
        self.assertIn('a@example.org shared a private draft analysis with you', body)
        self.assertIn('Plain Rules Act', body)
        self.assertIn('/analysis/' + run_id, body)
        # The person it was shared with opens it, sees it listed, and is not its owner.
        theirs = self.signed_in('b@example.org')
        opened = theirs.get('/analyses/' + run_id)
        self.assertEqual(opened.status_code, 200)
        self.assertFalse(opened.json()['yours'])
        self.assertEqual([d['id'] for d in theirs.get('/account/drafts').json()['shared']], [run_id])
        # They may not publish it, share it, or see who else has it.
        self.assertEqual(theirs.post('/analyses/%s/library' % run_id,
                                     json={'consent': True}).status_code, 403)
        self.assertEqual(theirs.post('/analyses/%s/shares' % run_id,
                                     json={'email': 'c@example.org'}).status_code, 403)
        self.assertEqual(theirs.get('/analyses/%s/shares' % run_id).status_code, 403)
        # A third account still cannot open it.
        self.assertEqual(self.signed_in('c@example.org').get('/analyses/' + run_id).status_code, 404)
        # Taken back: at once, the next request is refused.
        removed = mine.delete('/analyses/%s/shares/b@example.org' % run_id)
        self.assertEqual(removed.json(), {'shared_with': []})
        self.assertEqual(theirs.get('/analyses/' + run_id).status_code, 404)
        self.assertEqual(theirs.get('/account/drafts').json()['shared'], [])

    def test_the_app_may_send_the_delete_that_takes_a_share_back(self):
        # Found in the browser: the preflight for Remove was refused (D175).
        got = TestClient(web.app).options('/analyses/x/shares/b@example.org', headers={
            'Origin': 'http://127.0.0.1:5173', 'Access-Control-Request-Method': 'DELETE'})
        self.assertEqual(got.status_code, 200)
        self.assertIn('DELETE', got.headers['access-control-allow-methods'])

    def test_sharing_refuses_what_it_cannot_do(self):
        mine = self.signed_in('a@example.org')
        run_id = mine.post('/analyses', json={
            'text': 'SEC. 1. SHORT TITLE.\nThis Act may be cited as the Plain Rules Act.'}).json()['id']
        self.finished(mine, run_id)
        self.assertEqual(mine.post('/analyses/%s/shares' % run_id,
                                   json={'email': 'not an email'}).status_code, 422)
        self.assertEqual(mine.post('/analyses/%s/shares' % run_id,
                                   json={'email': 'a@example.org'}).status_code, 422)
        self.assertEqual(TestClient(web.app).post('/analyses/%s/shares' % run_id,
                                                  json={'email': 'b@example.org'}).status_code, 401)
        # An official bill has no owner: anyone with its address already opens it.
        bill = mine.post('/analyses', json={'bill': 'S. 5653'}).json()['id']
        self.assertEqual(mine.post('/analyses/%s/shares' % bill,
                                   json={'email': 'b@example.org'}).status_code, 409)
        # Sharing twice tells nobody twice.
        mine.post('/analyses/%s/shares' % run_id, json={'email': 'b@example.org'})
        again = mine.post('/analyses/%s/shares' % run_id, json={'email': 'b@example.org'})
        self.assertIsNone(again.json()['told'])
        self.assertEqual(sum(1 for to, _ in self.sent if to == 'b@example.org'), 1)

    def test_removing_a_share_does_not_reset_the_hourly_email_limit(self):
        # Found in review: sharing and removing one address 60 times sent 60 emails.
        mine = self.signed_in('a@example.org')
        run_id = mine.post('/analyses', json={
            'text': 'SEC. 1. SHORT TITLE.\nThis Act may be cited as the Plain Rules Act.'}).json()['id']
        self.finished(mine, run_id)
        codes = []
        for _ in range(shares.SHARE_EMAILS_PER_HOUR + 5):
            codes.append(mine.post('/analyses/%s/shares' % run_id,
                                   json={'email': 'b@example.org'}).status_code)
            mine.delete('/analyses/%s/shares/b@example.org' % run_id)
        self.assertEqual(codes, [201] * shares.SHARE_EMAILS_PER_HOUR + [429] * 5)
        self.assertEqual(sum(1 for to, _ in self.sent if to == 'b@example.org'),
                         shares.SHARE_EMAILS_PER_HOUR)

    def signed_in(self, email):
        client = TestClient(web.app)
        got = client.post('/account/sign-in', json={'email': email, 'next': '/analyze'})
        self.assertEqual(got.status_code, 202)
        token = self.sent[-1][1].split('/sign-in?token=')[1].split()[0]
        opened = client.post('/account/verify', json={'token': token})
        self.assertEqual(opened.status_code, 200)
        self.assertEqual(opened.json(), {'email': email, 'next': '/analyze'})
        self.assertIn('httponly', opened.headers['set-cookie'].lower())
        return client

    def finished(self, client, run_id):
        end = time.time() + 5
        while time.time() < end:
            got = client.get('/analyses/' + run_id).json()
            if got.get('state') != 'running':
                return got
            time.sleep(0.02)
        self.fail('the run did not finish')

    def test_only_listed_testers_start_work_while_the_tester_list_is_set(self):
        # D193: until checkout exists, the hosted site lets only listed addresses
        # start an analysis or draft an amendment. Reading stays open.
        self.assertIsNone(web.runner_list(''))
        self.assertEqual(web.runner_list(' A@Example.org, b@example.org ,'),
                         {'a@example.org', 'b@example.org'})
        saved = web.RUNNERS
        web.RUNNERS = web.runner_list('A@Example.org')
        try:
            body = {'text': 'SEC. 1. SHORT TITLE.\nThis Act may be cited as the Tester Act.'}
            nobody = TestClient(web.app).post('/analyses', json=body)
            self.assertEqual(nobody.status_code, 401)
            self.assertEqual(nobody.json()['reason'], 'sign_in_needed')
            stranger = self.signed_in('b@example.org').post('/analyses', json=body)
            self.assertEqual(stranger.status_code, 403)
            self.assertEqual(stranger.json()['reason'], 'not_a_tester')
            self.assertIn('open to read', stranger.json()['error'])
            # D203: drafting amendments is for the invited list too.
            amend = self.signed_in('b@example.org').post('/analyses/x/findings/P04/1/amendments')
            self.assertEqual(amend.status_code, 403)
            listed = self.signed_in('a@example.org').post('/analyses', json=body)
            self.assertEqual(listed.status_code, 202)
            self.assertEqual(TestClient(web.app).get('/library').status_code, 200)
        finally:
            web.RUNNERS = saved

    def test_a_signed_in_reader_runs_a_draft_that_only_they_can_open(self):
        mine = self.signed_in('a@example.org')
        started = mine.post('/analyses', json={
            'text': 'SEC. 1. SHORT TITLE.\nThis Act may be cited as the Plain Rules Act.'})
        self.assertEqual(started.status_code, 202)
        run_id = started.json()['id']
        self.assertEqual(self.finished(mine, run_id)['state'], 'done')
        self.assertNotIn('owner', mine.get('/analyses/' + run_id).json())
        drafts = mine.get('/account/drafts').json()['drafts']
        self.assertEqual([(d['id'], d['title']) for d in drafts], [(run_id, 'Plain Rules Act')])
        # Another account, and a browser not signed in, are told it does not exist.
        theirs = self.signed_in('b@example.org')
        self.assertEqual(theirs.get('/analyses/' + run_id).status_code, 404)
        self.assertEqual(theirs.get('/account/drafts').json()['drafts'], [])
        self.assertEqual(theirs.post('/analyses/%s/library' % run_id,
                                     json={'consent': True}).status_code, 404)
        nobody = TestClient(web.app)
        self.assertEqual(nobody.get('/analyses/' + run_id).status_code, 404)
        self.assertEqual(nobody.get('/analyses/%s/events' % run_id).status_code, 404)

    def test_a_finished_analysis_says_when_it_was_made_and_on_which_index(self):
        # Roadmap M2 step 6.
        started = TestClient(web.app).post('/analyses', json={'bill': 'S. 5653'})
        got = self.finished(TestClient(web.app), started.json()['id'])
        fresh = got['freshness']
        self.assertEqual(fresh['index_version'], web.index_version())
        self.assertFalse(fresh['recheck'])
        self.assertTrue(fresh['started_at'].endswith('Z'))
        self.assertTrue(fresh['finished_at'].endswith('Z'))

    def test_a_reader_reports_a_problem_with_a_finding_and_the_lead_is_emailed(self):
        # Roadmap M2 step 10 (D167).
        os.environ['LRT_REPORTS_TO'] = 'lead@example.org'
        try:
            client = TestClient(web.app)
            run_id = client.post('/analyses', json={'bill': 'S. 5653'}).json()['id']
            result = self.finished(client, run_id)['result']
            finding = result['findings'][0]['claim_id']
            got = client.post('/analyses/%s/findings/%s/reports' % (run_id, finding),
                              json={'what': 'The quote is from the wrong section.',
                                    'contact': 'reader@example.org'})
            self.assertEqual(got.status_code, 201)
            to, body = self.sent[-1]
            self.assertEqual(to, 'lead@example.org')
            self.assertIn('The quote is from the wrong section.', body)
            self.assertIn('/analysis/' + run_id, body)
            self.assertIn('reader@example.org', body)
            # Only the lead's account lists them.
            self.assertEqual(client.get('/reports').status_code, 404)
            self.assertEqual(self.signed_in('someone@example.org').get('/reports').status_code, 404)
            listed = self.signed_in('lead@example.org').get('/reports').json()['reports']
            self.assertEqual([(r['finding_id'], r['emailed']) for r in listed], [(finding, True)])
            # Nothing to say, or no such finding, is refused.
            self.assertEqual(client.post('/analyses/%s/findings/%s/reports' % (run_id, finding),
                                         json={'what': '  '}).status_code, 422)
            self.assertEqual(client.post('/analyses/%s/findings/NOPE/reports' % run_id,
                                         json={'what': 'x'}).status_code, 404)
        finally:
            del os.environ['LRT_REPORTS_TO']

    def test_past_the_hourly_limit_reports_are_kept_but_not_emailed(self):
        # D172.
        os.environ['LRT_REPORTS_TO'] = 'lead@example.org'
        try:
            client = TestClient(web.app)
            run_id = client.post('/analyses', json={'bill': 'S. 5653'}).json()['id']
            finding = self.finished(client, run_id)['result']['findings'][0]['claim_id']
            for n in range(reports.EMAILS_PER_HOUR + 3):
                got = client.post('/analyses/%s/findings/%s/reports' % (run_id, finding),
                                  json={'what': 'Report %d.' % n})
                self.assertEqual(got.status_code, 201)
            listed = web.REPORTS.listing()
            self.assertEqual(len(listed), reports.EMAILS_PER_HOUR + 3)
            self.assertEqual(sum(1 for r in listed if r['emailed']), reports.EMAILS_PER_HOUR)
            self.assertEqual(len(self.sent), reports.EMAILS_PER_HOUR)
        finally:
            del os.environ['LRT_REPORTS_TO']

    def test_reports_go_to_the_addresses_the_project_lead_gave(self):
        # D171, D173.
        saved = os.environ.pop('LRT_REPORTS_TO', None)
        try:
            self.assertEqual(web.reports_to(), ['no-reply@societylibrary.com'])  # D173
        finally:
            if saved is not None:
                os.environ['LRT_REPORTS_TO'] = saved

    def test_a_report_is_kept_when_the_email_fails(self):
        os.environ['LRT_REPORTS_TO'] = 'lead@example.org'
        try:
            client = TestClient(web.app)
            run_id = client.post('/analyses', json={'bill': 'S. 5653'}).json()['id']
            finding = self.finished(client, run_id)['result']['findings'][0]['claim_id']

            def broken(to, subject, body):
                raise mailer.NotSent('the mail server could not be reached')
            web.SEND_MAIL = broken
            got = client.post('/analyses/%s/findings/%s/reports' % (run_id, finding),
                              json={'what': 'Wrong.'})
            self.assertEqual(got.status_code, 201)
            self.assertEqual([r['emailed'] for r in web.REPORTS.listing()], [False])
        finally:
            del os.environ['LRT_REPORTS_TO']

    def test_a_link_works_once(self):
        self.signed_in('a@example.org')
        token = self.sent[-1][1].split('/sign-in?token=')[1].split()[0]
        again = TestClient(web.app).post('/account/verify', json={'token': token})
        self.assertEqual(again.status_code, 400)
        self.assertEqual(again.json()['reason'], 'link_not_valid')

    def test_signing_out_ends_it(self):
        client = self.signed_in('a@example.org')
        self.assertEqual(client.get('/account').json(), {'email': 'a@example.org'})
        client.post('/account/sign-out')
        self.assertEqual(client.get('/account').status_code, 401)
        self.assertEqual(client.post('/analyses', json={'text': 'SEC. 1. A.\nDraft.'}).json()['reason'],
                         'sign_in_needed')

    def test_an_official_bill_needs_no_account_and_has_no_owner(self):
        client = TestClient(web.app)
        started = client.post('/analyses', json={'bill': 'S. 5653'})
        self.assertEqual(started.status_code, 202)
        self.assertEqual(self.finished(TestClient(web.app), started.json()['id'])['state'], 'done')

    def test_a_mail_failure_is_said(self):
        def broken(to, subject, body):
            raise mailer.NotSent('the mail server could not be reached')
        web.SEND_MAIL = broken
        got = TestClient(web.app).post('/account/sign-in', json={'email': 'a@example.org'})
        self.assertEqual(got.status_code, 503)
        self.assertEqual(got.json()['reason'], 'not_sent')

    def test_a_bad_address_is_refused(self):
        got = TestClient(web.app).post('/account/sign-in', json={'email': 'nope'})
        self.assertEqual(got.status_code, 422)
        self.assertEqual(self.sent, [])


class StoredRuns(unittest.TestCase):
    """The routes over a store that keeps results, as store.PostgresStore does."""

    class Kept(object):
        def __init__(self, summary, existing=None):
            self.summary = summary
            self.existing = existing

        def start(self, text, register, **options):
            self.started = (text, options)
            return self.existing

        def read(self, run_id):
            return self.summary if run_id == 'r1' else None

        def live(self, run_id):
            return None

    def tearDown(self):
        web.STORE = None

    def test_a_run_resumed_after_a_restart_has_no_stream_to_join(self):
        """Its log was never kept, so there is nothing to replay; the screen
        reads the result when the run finishes."""
        web.STORE = self.Kept({'id': 'r1', 'state': 'running'})
        got = TestClient(web.app).get('/analyses/r1/events')
        self.assertEqual(got.status_code, 409)
        self.assertEqual(got.json()['result'], '/analyses/r1')

    def test_a_stored_finished_run_has_no_stream_only_its_result(self):
        web.STORE = self.Kept({'id': 'r1', 'state': 'done', 'result': {}})
        client = TestClient(web.app)
        self.assertEqual(client.get('/analyses/r1/events').status_code, 410)
        self.assertEqual(client.get('/analyses/r1').json()['state'], 'done')
        self.assertEqual(client.get('/analyses/r2/events').status_code, 404)

    def test_the_same_text_again_is_the_run_that_exists(self):
        web.NEEDS_CREDENTIAL = False
        web.STORE = self.Kept(None, existing={'id': 'r1', 'state': 'done', 'register': 'plain',
                                              'result': '/analyses/r1', 'existing': True})
        got = TestClient(web.app).post('/analyses', json={'text': 'SEC. 1. A.'})
        self.assertEqual(got.status_code, 200)
        self.assertTrue(got.json()['existing'])

    def test_a_stored_run_is_given_the_fetched_text_and_its_source(self):
        """store.PostgresStore records the text version as the run's subject and
        carries the source into the job, so it reaches the stored result."""
        web.NEEDS_CREDENTIAL = False
        web.FETCH = fake_fetch
        kept = self.Kept(None, existing={'id': 'r1', 'state': 'running', 'register': 'plain',
                                         'result': '/analyses/r1', 'existing': False})
        web.STORE = kept
        try:
            got = TestClient(web.app).post('/analyses', json={'bill': 'S. 5653'})
        finally:
            web.FETCH = None
        self.assertEqual(got.status_code, 202)
        text, options = kept.started
        self.assertEqual(text, FETCHED_TEXT)
        self.assertEqual(options['source']['text_version_id'], '119-s-5653-is')


class Writer(object):
    """A stub model whose writing step writes every finding it is given."""

    name = 'writer'

    def complete(self, request):
        import json
        import re
        register = re.search(r'WRITE IN THIS REGISTER: (\w+)', request.prompt).group(1)
        ids = sorted(set(re.findall(r'P04/[a-z0-9/]+', request.prompt)))
        return json.dumps({'written': [{'id': i, 'text': '%s: %s' % (register, i)} for i in ids],
                           'held': []})

    def spent(self):
        return 0.0


def finished_analyse(text, the_model, register, on_event, **options):
    """A run that finishes at once, with one shown finding and a conflict of interest."""
    on_event('intake', {'characters': len(text), 'text': text, 'sections': []})
    return {'state': 'done', 'register': register, 'subject_hash': str(hash(text)),
            'findings': [{'claim_id': 'P04/sec1/1', 'title': 'T', 'substance': 'S',
                          'text': 'Shown.', 'severity': 'minor'}],
            'leads': [{'id': 'P04/sec1/1', 'path': 'sec1'}],
            'parts': {'classification': {'short': 'A Short Act'},
                      'conflicts': {'conflicts': [{'name': 'A Person'}], 'conf_note': ''}},
            'quote': {'quoted_cents': 700}}


class Library(unittest.TestCase):
    """The second register and the example library over HTTP (D105), in memory."""

    def setUp(self):
        web_fixture.fresh(ANALYSE=finished_analyse, MAKE_MODEL=Writer, FETCH=fake_fetch)
        self.client = TestClient(web.app)

    def tearDown(self):
        web_fixture.fresh()

    def start(self, text='SEC. 1. A.\nText.', **body):
        body['text'] = text
        return self.client.post('/analyses', json=body).json()['id']

    def settled(self, run_id, seconds=5.0):
        end = time.time() + seconds
        while time.time() < end:
            got = self.client.get('/analyses/' + run_id).json()
            if (got.get('register_states') or {}).get('professional') == 'ready':
                return got
            time.sleep(0.02)
        self.fail('the second register was not written')

    def test_a_finished_run_carries_both_registers(self):
        got = self.settled(self.start())
        self.assertEqual(got['register_states'], {'plain': 'ready', 'professional': 'ready'})
        self.assertEqual(got['result']['findings'][0]['texts'],
                         {'plain': 'Shown.', 'professional': 'professional: P04/sec1/1'})

    def test_an_upload_without_consent_is_private_and_not_listed(self):
        got = self.settled(self.start())
        self.assertEqual(got['library']['state'], 'private')
        self.assertEqual(runs(self.client.get('/library').json()['entries']), [])

    def test_consent_sent_with_the_text_enters_the_library(self):
        run_id = self.start(library_consent=True)
        got = self.settled(run_id)
        self.assertEqual(got['library']['state'], 'entered')
        entries = runs(self.client.get('/library').json()['entries'])
        self.assertEqual([e['title'] for e in entries], ['A Short Act'])
        self.assertNotIn(run_id, json.dumps(entries))

    def test_a_fetched_bill_enters_without_consent_with_its_citation_and_file(self):
        """A bill given by number or link is official text: the fetch's `source`,
        with `public: true`, reaches the store, and the entry shows where it came from."""
        for given in ({'bill': 'S. 5653'},
                      {'url': 'https://www.congress.gov/bill/119th-congress/senate-bill/5653'}):
            web.RUNS = live.Registry()
            run_id = self.start(text='', **given)
            got = self.settled(run_id)
            self.assertEqual(got['library']['source'], 'official')
            self.assertFalse(got['library']['consent'])
            self.assertEqual(got['library']['state'], 'entered')
            self.assertEqual(got['result']['source']['text_version_id'], '119-s-5653-is')
            entries = runs(self.client.get('/library').json()['entries'])
            self.assertEqual(len(entries), 1)
            row = entries[0]
            self.assertEqual(row['source'], 'official')
            self.assertEqual(row['citation'], 'S. 5653')
            self.assertEqual(row['version_name'], 'Introduced in Senate')
            self.assertEqual(row['text_version_id'], '119-s-5653-is')
            self.assertEqual(row['source_url'], SOURCE['url'])
            entry = self.client.get(got['library']['entry']).json()
            self.assertEqual(entry['citation'], 'S. 5653')
            self.assertEqual(entry['source_url'], SOURCE['url'])
            self.assertEqual(entry['result']['source']['url'], SOURCE['url'])
            self.assertTrue(entry['result']['source']['public'])

    def test_the_same_words_pasted_stay_private_without_consent(self):
        """Pasted text is an upload even when it is word for word the official text."""
        got = self.settled(self.start(text=FETCHED_TEXT))
        self.assertEqual(got['library'], {'state': 'private', 'source': 'upload',
                                          'consent': False})
        self.assertNotIn('source', got['result'])
        self.assertEqual(runs(self.client.get('/library').json()['entries']), [])
        consented = self.settled(self.start(text=FETCHED_TEXT, library_consent=True))
        self.assertEqual(consented['library']['state'], 'entered')
        row = runs(self.client.get('/library').json()['entries'])[0]
        self.assertEqual(row['source'], 'upload')
        self.assertNotIn('citation', row)

    def test_consent_at_the_finish_and_no_taking_it_back(self):
        run_id = self.start()
        self.settled(run_id)
        given = self.client.post('/analyses/%s/library' % run_id, json={'consent': True})
        self.assertEqual(given.status_code, 200)
        self.assertEqual(given.json()['library']['state'], 'entered')
        taken = self.client.post('/analyses/%s/library' % run_id, json={'consent': False})
        self.assertEqual(taken.status_code, 409)
        self.assertIn('permanent', taken.json()['error'])

    def test_consent_for_an_unknown_run_is_not_found(self):
        got = self.client.post('/analyses/nope/library', json={'consent': True})
        self.assertEqual(got.status_code, 404)

    def test_consent_must_say_yes_or_no(self):
        run_id = self.start()
        got = self.client.post('/analyses/%s/library' % run_id, json={})
        self.assertEqual(got.status_code, 422)

    def test_an_entry_opens_as_output_only(self):
        run_id = self.start(library_consent=True)
        address = self.settled(run_id)['library']['entry']
        got = self.client.get(address)
        self.assertEqual(got.status_code, 200)
        entry = got.json()
        self.assertEqual(entry['state'], 'done')
        self.assertNotIn('events', entry)
        self.assertNotIn('quote', entry['result'])
        # D119: nothing is held back, conflicts of interest included.
        self.assertEqual(entry['result']['held_for_review'], [])
        self.assertEqual(self.client.get('/library/%s' % run_id).status_code, 404)
        self.assertEqual(self.client.get('/library/nope').status_code, 404)

    def test_the_live_stream_of_a_library_entry_is_gone(self):
        run_id = self.start(library_consent=True)
        self.settled(run_id)
        self.assertEqual(self.client.get('/analyses/%s/events' % run_id).status_code, 410)


if __name__ == '__main__':
    unittest.main()


def front_figures_count():
    """The number of patterns in the tool's library, counted as the front page counts it."""
    import figures
    return figures.count_patterns()

