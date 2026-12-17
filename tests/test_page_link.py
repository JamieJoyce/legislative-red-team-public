"""A link to a house.gov or senate.gov page, read for the bills it names (M2 step 3.4, D162 to D164).

The module is `api/page_link.py`. No test touches the network: the address
lookup and the connection are replaced, so the checks that keep the server from
reading a private address are tested without one.
"""
import json
import os
import socket
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))
sys.path.insert(0, ROOT)

import datetime  # noqa: E402

import fetch_text  # noqa: E402
import identify  # noqa: E402
import page_link  # noqa: E402

TODAY = datetime.date(2026, 11, 28)


def resolver(table):
    """getaddrinfo answered from {host: [address, ...]}; an unknown host does not resolve."""
    def resolve(host, port, family=0, kind=0):
        if host not in table:
            raise socket.gaierror('unknown')
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, '', (a, 0)) for a in table[host]]
    return resolve


class Pages(page_link.PageHttp):
    """PageHttp with its connection replaced: answers {(host, path): (status, headers, body)}."""

    def __init__(self, table, answers):
        page_link.PageHttp.__init__(self, resolver(table))
        self.answers = answers
        self.opened = []

    def open(self, scheme, host, address, port, path):
        self.opened.append((scheme, host, address, port, path))
        return self.answers[(host, path)]


class Api(object):
    def __init__(self, bills):
        self.bills, self.asked = bills, []

    def get(self, path):
        self.asked.append(path)
        title = self.bills.get(path)
        return {'bill': {'title': title}} if title else None


class FetchingWithCare(unittest.TestCase):

    def refused(self, fn):
        with self.assertRaises(page_link.PageRefused) as caught:
            fn()
        return caught.exception.reason

    def test_only_web_links_on_their_usual_ports(self):
        self.assertEqual(self.refused(lambda: page_link.checked('ftp://house.gov/x')), 'not_a_link')
        self.assertEqual(self.refused(lambda: page_link.checked('https://house.gov:8443/x')),
                         'unusual_port')
        self.assertEqual(self.refused(lambda: page_link.checked('https://u:p@house.gov/x')),
                         'not_a_link')
        self.assertEqual(page_link.checked('https://Khanna.House.gov/a?b=1'),
                         ('https', 'khanna.house.gov', 443, '/a?b=1'))

    def test_only_house_gov_and_senate_gov_pages_are_read(self):
        # D162: "No, cut a news page." D163: "finding legislation from senate and house websites".
        for url in ('https://www.nytimes.com/x', 'https://house.gov.example.com/x',
                    'https://notsenate.gov/x', 'https://example.com/house.gov'):
            self.assertEqual(self.refused(lambda: page_link.checked(url)), 'unsupported_site', url)
        for url in ('https://house.gov/', 'https://www.senate.gov/x', 'https://clerk.house.gov/Votes',
                    'https://www.grassley.senate.gov/news'):
            page_link.checked(url)

    def test_a_redirect_off_house_gov_and_senate_gov_is_refused(self):
        pages = Pages({'www.house.gov': ['93.184.216.34'], 'news.example': ['93.184.216.35']},
                      {('www.house.gov', '/a'): (302, {'location': 'https://news.example/'}, b'')})
        self.assertEqual(self.refused(lambda: pages.get('https://www.house.gov/a')),
                         'unsupported_site')
        self.assertEqual(len(pages.opened), 1)

    def test_a_private_or_local_address_is_never_read(self):
        for address in ('127.0.0.1', '10.0.0.5', '192.168.1.1', '169.254.169.254', '::1',
                        '100.64.0.1', '0.0.0.0'):
            resolve = resolver({'inside.example': ['93.184.216.34', address]})
            self.assertEqual(self.refused(lambda: page_link.public_addresses('inside.example',
                                                                             resolve)),
                             'private_address', address)
        self.assertEqual(page_link.public_addresses('news.example',
                                                    resolver({'news.example': ['93.184.216.34']})),
                         ['93.184.216.34'])

    def test_a_redirect_to_a_private_address_is_refused(self):
        pages = Pages({'www.house.gov': ['93.184.216.34'], 'inside.house.gov': ['10.0.0.5']},
                      {('www.house.gov', '/a'): (302, {'location': 'http://inside.house.gov/'}, b'')})
        self.assertEqual(self.refused(lambda: pages.get('https://www.house.gov/a')),
                         'private_address')
        self.assertEqual(len(pages.opened), 1)

    def test_the_connection_goes_to_the_address_checked(self):
        pages = Pages({'www.house.gov': ['93.184.216.34']},
                      {('www.house.gov', '/a'): (301, {'location': '/b'}, b''),
                       ('www.house.gov', '/b'): (200, {'content-type': 'text/html'}, b'<p>x</p>')})
        url, kind, body = pages.get('https://www.house.gov/a')
        self.assertEqual((url, body), ('https://www.house.gov/b', b'<p>x</p>'))
        self.assertEqual([o[2] for o in pages.opened], ['93.184.216.34', '93.184.216.34'])

    def test_too_many_redirects_and_errors_are_refused(self):
        loop = Pages({'clerk.house.gov': ['93.184.216.34']},
                     {('clerk.house.gov', '/'): (302, {'location': '/'}, b'')})
        self.assertEqual(self.refused(lambda: loop.get('https://clerk.house.gov/')), 'page_not_read')
        gone = Pages({'clerk.house.gov': ['93.184.216.34']}, {('clerk.house.gov', '/'): (404, {}, b'')})
        self.assertEqual(self.refused(lambda: gone.get('https://clerk.house.gov/')), 'page_not_read')
        self.assertEqual(self.refused(lambda: Pages({}, {}).get('https://nowhere.senate.gov/')),
                         'no_such_site')


class ReadingThePage(unittest.TestCase):

    def test_the_words_without_scripts_and_the_links(self):
        text, links = page_link.page_text(
            b'<html><script>var x="H.R. 1";</script><p>See <a href="https://www.congress.gov/'
            b'bill/119th-congress/house-bill/4405">the bill</a> &amp; S.&nbsp;12.</p></html>',
            'text/html; charset=utf-8')
        self.assertNotIn('H.R. 1', text)
        self.assertIn('S. 12', text)
        self.assertEqual(links, ['https://www.congress.gov/bill/119th-congress/house-bill/4405'])

    def test_a_file_that_is_not_a_page_is_refused(self):
        with self.assertRaises(page_link.PageRefused):
            page_link.page_text(b'%PDF-1.7', 'application/pdf')

    def test_bills_in_order_links_first_each_once(self):
        found = page_link.candidates(
            'The 118th Congress passed H.R. 3746, and S.J.Res. 12 failed. Again, H.R. 3746. '
            'Compare 410 U.S. 113.',
            ['https://www.congress.gov/bill/119th-congress/house-bill/4405', '/about'], TODAY)
        # D164: a page naming another Congress offers that Congress and the current one.
        self.assertEqual([w.measure_id for w, _how in found],
                         ['119-hr-4405', '118-hr-3746', '119-hr-3746', '118-sjres-12',
                          '119-sjres-12'])
        self.assertEqual(found[0][1], 'Linked from the page.')
        self.assertEqual(found[1][1], 'Named on the page, which says the 118th Congress.')
        self.assertEqual(found[2][1], 'Named on the page without a Congress; read as the '
                                      'current one, the 119th.')

    def test_a_hyphen_between_the_letters_and_the_number(self):
        found = page_link.candidates('Rep. X filed HR-4405 and H.R.-9694.', [], TODAY)
        self.assertEqual([w.measure_id for w, _how in found], ['119-hr-4405', '119-hr-9694'])

    def test_a_page_naming_no_congress_or_several_reads_the_current_one_and_says_so(self):
        found = page_link.candidates('The 118th Congress and the 119th Congress saw S. 5653.', [], TODAY)
        self.assertEqual([w.measure_id for w, _how in found], ['119-s-5653'])
        self.assertIn('read as the current one', found[0][1])

    def test_a_page_naming_the_current_congress_offers_it_once(self):
        found = page_link.candidates('In the 119th Congress, S. 5653.', [], TODAY)
        self.assertEqual([(w.measure_id, how) for w, how in found],
                         [('119-s-5653', 'Named on the page, which says the 119th Congress.')])


class SlowPages(unittest.TestCase):
    """The whole fetch has one deadline, not one per socket operation (review of D162)."""

    def test_a_page_sent_slowly_is_cut_off_at_the_deadline(self):
        import threading
        import time
        server = socket.socket()
        server.bind(('127.0.0.1', 0))
        server.listen(1)
        stop = threading.Event()

        def trickle():
            conn, _ = server.accept()
            conn.recv(4096)
            conn.sendall(b'HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n'
                         b'Content-Length: 1000000\r\n\r\n')
            while not stop.is_set():
                try:
                    conn.sendall(b'x')
                except OSError:
                    break
                time.sleep(0.05)
            conn.close()

        thread = threading.Thread(target=trickle)
        thread.start()
        saved = page_link.TIMEOUT_SECONDS
        page_link.TIMEOUT_SECONDS = 1
        try:
            http = page_link.PageHttp()
            http.deadline = time.monotonic() + 1
            began = time.monotonic()
            with self.assertRaises(OSError):
                http.open('http', 'localhost', '127.0.0.1', server.getsockname()[1], '/')
            self.assertLess(time.monotonic() - began, 3)
        finally:
            page_link.TIMEOUT_SECONDS = saved
            stop.set()
            thread.join()
            server.close()

    def test_redirects_share_one_deadline(self):
        now = [0.0]

        class Hops(Pages):
            def open(self, scheme, host, address, port, path):
                self.remaining()
                now[0] += 8
                return 302, {'location': '/next'}, b''

        pages = Hops({'www.senate.gov': ['93.184.216.34']}, {})
        pages.clock = lambda: now[0]
        with self.assertRaises(fetch_text.Unavailable):
            pages.get('https://www.senate.gov/start')
        self.assertEqual(now[0], 24)


class BillNames(unittest.TestCase):
    """D164: a bill's name on the page, matched only to a measure with that title."""

    def test_names_are_read_with_their_shorter_forms(self):
        names = page_link.bill_names(
            "Today Senator Cornyn's FOIA Clarification Act would amend the Freedom of "
            "Information Act. No Veteran Left Behind: Housing Retention Act of 2026 and the "
            "21st Century Cures Act. The Act. Technology The One Big Beautiful Bill Act.")
        self.assertEqual([n for n, _forms in names],
                         ["Today Senator Cornyn's FOIA Clarification Act",
                          'Freedom of Information Act', 'Housing Retention Act of 2026',
                          '21st Century Cures Act', 'One Big Beautiful Bill Act'])
        self.assertIn('FOIA Clarification Act', names[0][1])
        self.assertEqual(names[1][1], ['Freedom of Information Act', 'Information Act'])

    def test_a_name_is_read_once(self):
        names = page_link.bill_names('The Illegal War Refund Act. And the Illegal War Refund '
                                     'Act of 2026.')
        self.assertEqual([n for n, _forms in names], ['Illegal War Refund Act'])

    def test_same_title_ignores_case_the_year_the_and_a_lead_in(self):
        self.assertTrue(page_link.has_title('Illegal War Refund Act', 'The Illegal War Refund Act'))
        self.assertTrue(page_link.has_title('No Veteran Left Behind: Housing Retention Act',
                                            'Housing Retention Act of 2026'))
        self.assertTrue(page_link.has_title('Children’s Health Act of 2025',
                                            "Children's Health Act"))
        # Measured on November 30, 2026: these came back from the title search for
        # "Privacy Act" and "One Big Beautiful Bill Act", and are not offered.
        self.assertFalse(page_link.has_title(
            'Digital Accountability and Transparency to Advance Privacy Act', 'Privacy Act'))
        self.assertFalse(page_link.has_title('Brand USA Restoration Act',
                                             'One Big Beautiful Bill Act'))

    def test_the_shorter_forms_are_tried_until_one_has_measures(self):
        asked = []

        def search(title):
            asked.append(title)
            return [{'title': 'FOIA Clarification Act', 'measure_id': '119-s-9'}] \
                if title == 'FOIA Clarification Act' else []
        found = page_link.measures_named(
            "Senator Cornyn's FOIA Clarification Act",
            ["Senator Cornyn's FOIA Clarification Act", "Cornyn's FOIA Clarification Act",
             'FOIA Clarification Act', 'Clarification Act'], search)
        self.assertEqual((found[0], [m['measure_id'] for m in found[1]]),
                         ('FOIA Clarification Act', ['119-s-9']))
        self.assertEqual(asked[-1], 'FOIA Clarification Act')

    def test_a_name_that_finds_nothing_is_said_without_the_sentence_before_it(self):
        self.assertEqual(page_link.measures_named(
            'Khanna Introduces the Illegal War Refund Act',
            ['Khanna Introduces the Illegal War Refund Act'], lambda t: []),
            ('Illegal War Refund Act', []))
        self.assertEqual(page_link.said('Department of the Interior Act'),
                         'Department of the Interior Act')
        self.assertEqual(page_link.said('FOIA Clarification Act'), 'FOIA Clarification Act')

    def test_the_note_quotes_the_form_that_matched(self):
        body = b'<p>Rep. Khanna Introduces the Illegal War Refund Act today.</p>'
        got = page_link.matches('https://khanna.house.gov/story', page_at('khanna.house.gov', body),
                                Api({}), TODAY, titled({'Illegal War Refund Act': [
                                    ('119-hr-10498', 'H.R. 10498', 'Illegal War Refund Act')]}))
        self.assertEqual(got['matches'][0]['note'],
                         'Named on the page as the Illegal War Refund Act.')


def titled(table):
    """A title search answered from {words: [(measure_id, citation, title), ...]}."""
    def search(title):
        return [{'measure_id': m, 'congress': int(m.split('-')[0]), 'citation': c, 'title': t,
                 'date': '2026-11-01'} for m, c, t in table.get(title, [])]
    return search


def page_at(host, body):
    return Pages({host: ['93.184.216.34']},
                 {(host, '/story'): (200, {'content-type': 'text/html'}, body)})


class Matches(unittest.TestCase):

    def test_each_bill_is_confirmed_and_one_congress_gov_lacks_is_left_out(self):
        api = Api({'/bill/119/hr/4405': 'Epstein Files Transparency Act'})
        got = page_link.matches(
            'https://www.house.gov/story',
            page_at('www.house.gov', b'<p>H.R. 4405 and H.R. 99999 in the 119th Congress</p>'),
            api, TODAY, titled({}))
        self.assertEqual([m['measure_id'] for m in got['matches']], ['119-hr-4405'])
        self.assertEqual(got['matches'][0]['title'], 'Epstein Files Transparency Act')
        self.assertEqual(got['matches'][0]['citation'], 'H.R. 4405')
        self.assertEqual(sorted(api.asked), ['/bill/119/hr/4405', '/bill/119/hr/99999'])

    def test_a_page_with_no_bill_is_refused(self):
        with self.assertRaises(page_link.PageRefused) as caught:
            page_link.matches('https://www.house.gov/story',
                              page_at('www.house.gov', b'<p>Nothing here.</p>'),
                              Api({}), TODAY, titled({}))
        self.assertEqual(caught.exception.reason, 'no_bill_on_page')

    def test_every_number_on_the_page_is_looked_up_and_shown(self):
        # D164: every bill found is shown; there is no cap.
        body = ' '.join('H.R. %d' % n for n in range(1, 60)).encode()
        api = Api(dict(('/bill/119/hr/%d' % n, 'Bill %d' % n) for n in range(1, 60)))
        got = page_link.matches('https://www.house.gov/story', page_at('www.house.gov', body),
                                api, TODAY, titled({}))
        self.assertEqual(len(api.asked), 59)
        self.assertEqual([m['citation'] for m in got['matches']],
                         ['H.R. %d' % n for n in range(1, 60)])

    def test_names_add_their_measures_and_report_the_ones_not_found(self):
        body = (b'<p>Rep. Khanna introduced the Illegal War Refund Act, which amends the '
                b'Privacy Act. See also H.R. 4405.</p>')
        search = titled({
            'Illegal War Refund Act': [('119-hr-10498', 'H.R. 10498', 'Illegal War Refund Act')],
            'Privacy Act': [('118-s-3337', 'S. 3337', 'Digital Accountability and Transparency '
                                                       'to Advance Privacy Act')]})
        got = page_link.matches('https://khanna.house.gov/story',
                                page_at('khanna.house.gov', body),
                                Api({'/bill/119/hr/4405': 'Epstein Files Transparency Act'}),
                                TODAY, search)
        self.assertEqual([m['measure_id'] for m in got['matches']],
                         ['119-hr-4405', '119-hr-10498'])
        self.assertEqual(got['matches'][1]['note'],
                         'Named on the page as the Illegal War Refund Act.')
        self.assertEqual(got['unmatched'], ['Privacy Act'])

    def test_a_page_whose_names_find_nothing_says_which_names(self):
        with self.assertRaises(page_link.PageRefused) as caught:
            page_link.matches('https://www.house.gov/story',
                              page_at('www.house.gov', b'<p>The FOIA Clarification Act.</p>'),
                              Api({}), TODAY, titled({}))
        self.assertIn('the FOIA Clarification Act', caught.exception.message)


class BusySearch(unittest.TestCase):
    """GovInfo's search answering 429 is asked again after a wait (D164)."""

    def test_a_429_is_asked_again_and_a_lasting_one_is_reported(self):
        class Http(object):
            def __init__(self, statuses):
                self.statuses = list(statuses)

            def post(self, url, body, headers=None):
                return fetch_text.Response(self.statuses.pop(0), 'api.govinfo.gov',
                                           'application/json', b'{}')
        waits = []
        got = fetch_text.post_with_retry(Http([429, 429, 200]), 'https://api.govinfo.gov/search',
                                         b'{}', None, waits.append)
        self.assertEqual((got.status, len(waits)), (200, 2))
        got = fetch_text.post_with_retry(Http([429] * fetch_text.SEARCH_ATTEMPTS),
                                         'https://api.govinfo.gov/search', b'{}', None,
                                         lambda s: None)
        self.assertEqual(got.status, 429)


if __name__ == '__main__':
    unittest.main()
