"""A measure given by its title (roadmap M2 step 3.2): matches to choose from, never a guess."""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'api'))

import fetch_text  # noqa: E402
import identify  # noqa: E402
import title_search  # noqa: E402

PAYLOAD = {'count': 4, 'results': [
    {'packageId': 'BILLS-119hr4405eh', 'title': 'Epstein Files Transparency Act',
     'dateIssued': '2025-11-19T00:00:00Z'},
    {'packageId': 'BILLS-119hr4405ih', 'title': 'Epstein Files Transparency Act (introduced)',
     'dateIssued': '2025-07-15T00:00:00Z'},
    {'packageId': 'BILLS-119s2557is', 'title': 'Epstein Files Transparency Act',
     'dateIssued': '2025-07-29'},
    {'packageId': 'CREC-2025-07-15', 'title': 'Not a bill'},
]}


class FakeHttp(object):
    def __init__(self, status=200, body=None):
        self.status = status
        self.body = json.dumps(PAYLOAD).encode('utf-8') if body is None else body
        self.posted = []

    def post(self, url, body, headers=None):
        self.posted.append((url, json.loads(body.decode('utf-8')), headers))
        return fetch_text.Response(self.status, 'api.govinfo.gov', 'application/json', self.body)


class Titles(unittest.TestCase):

    def test_a_title_is_recognized_and_a_number_is_not_mistaken_for_one(self):
        with self.assertRaises(identify.TitleGiven) as caught:
            identify.parse('Epstein Files Transparency Act')
        self.assertEqual(caught.exception.query, 'Epstein Files Transparency Act')
        self.assertTrue(identify.parse('H.R. 4405').measure_id.endswith('-hr-4405'))
        # A number that does not read as one is refused with its reason, not searched.
        with self.assertRaises(identify.Unresolvable):
            identify.parse('119 S. 5653 (118th Congress)')
        self.assertFalse(identify.looks_like_title('hr'))

    def test_the_canonical_identifier_a_match_carries_opens_the_measure(self):
        self.assertEqual(identify.parse('119-s-2557').measure_id, '119-s-2557')

    def test_the_query_asks_for_every_word_in_the_bills_collection(self):
        q = title_search.query_for("Epstein Files Transparency Act", 119)
        self.assertEqual(q, 'collection:BILLS AND title:Epstein AND title:Files AND '
                            'title:Transparency AND title:Act AND congress:119')
        with self.assertRaises(identify.Unresolvable):
            title_search.query_for('  ,. ')

    def test_one_match_per_measure_with_its_newest_text(self):
        got = title_search.matches_from(PAYLOAD)
        self.assertEqual([m['measure_id'] for m in got], ['119-hr-4405', '119-s-2557'])
        self.assertEqual(got[0]['version'], 'eh')
        self.assertEqual(got[0]['date'], '2025-11-19')
        self.assertEqual(got[0]['citation'], 'H.R. 4405')
        self.assertEqual(got[1]['citation'], 'S. 2557')

    def test_the_search_posts_the_query_and_never_names_the_key_in_an_error(self):
        http = FakeHttp()
        got = title_search.search('Epstein Files Transparency Act', http)
        self.assertEqual(len(got), 2)
        url, body, headers = http.posted[0]
        self.assertTrue(url.startswith(title_search.SEARCH + '?api_key='))
        self.assertIn('title:Epstein', body['query'])
        self.assertEqual(headers['Content-Type'], 'application/json')

    def test_a_service_that_refuses_or_fails_is_reported_not_guessed_around(self):
        for status in (401, 403, 500):
            with self.assertRaises(fetch_text.Unavailable) as caught:
                title_search.search('Some Act', FakeHttp(status=status, body=b''))
            self.assertNotIn('api_key', caught.exception.message)
        with self.assertRaises(fetch_text.Unavailable):
            title_search.search('Some Act', FakeHttp(body=b'<html>'))

    def test_no_results_is_an_empty_list(self):
        self.assertEqual(title_search.search('Some Act', FakeHttp(body=b'{"results": []}')), [])


if __name__ == '__main__':
    unittest.main()
