"""Analysing a bill from a link or a number: the resolver, the fetcher and the bill XML.

Roadmap M2 steps 2 to 4 and docs/spec-live-analysis.md section 3. The modules
are `api/identify.py`, `api/fetch_text.py` and `api/bill_xml.py`.

No test here touches the network. The fixtures in tests/data/fetch/ are real
files as GovInfo served them on November 18, 2026, cut down so they stay small:

  BILLS-119s5653is-excerpt.xml   S. 5653 as introduced, the bill XML: its form,
                                 section 1 with five of its table of contents
                                 entries, and sections 1101 and 2233, each whole.
                                 Cut from the source's own bytes, nothing retyped.
  BILLS-119s5653is-excerpt.htm   The same sections of GPO's plain text page of
                                 the same version, with the same table entries.
  BILLS-119sres10ats.xml         S. Res. 10 as agreed to, whole (2 KB).
  BILLS-119hconres1eh.xml        H. Con. Res. 1 as engrossed, whole (2 KB).

The whole of S. 5653 was fetched and checked once when this was built: its 62,237
words from the XML match GPO's plain text word for word except that GPO prints
the official title twice, and its 921 units have one repeated path, at the
item level ((aa), (bb)) that the intake does not yet tell from clauses.
"""
import json
import os
import re
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))
sys.path.insert(0, ROOT)

import bill_xml  # noqa: E402
import fetch_text  # noqa: E402
import identify  # noqa: E402
import intake  # noqa: E402
from infra.object_store import ObjectStore  # noqa: E402

DATA = os.path.join(ROOT, 'tests', 'data', 'fetch')


def fixture(name):
    with open(os.path.join(DATA, name), 'rb') as handle:
        return handle.read()


def words(text):
    text = text.lower().replace('\u2014', ' ').replace('\u2019', "'")
    return re.findall(r'[a-z0-9]+', text)


# ------------------------------------------------------------------ bill XML

class BillXml(unittest.TestCase):

    def setUp(self):
        self.xml = fixture('BILLS-119s5653is-excerpt.xml')
        self.text = bill_xml.render(self.xml)
        self.lines = self.text.split('\n')

    def test_the_words_are_gpos_words(self):
        """Every word of GPO's own plain text of the same sections, in order.

        GPO prints the official title a second time under "A BILL"; the XML
        has it once. That is the only difference."""
        page = fetch_text.text_from_page(fixture('BILLS-119s5653is-excerpt.htm'))
        theirs = words(page)
        title = words('To prescribe permitting reform, and for other purposes.')
        first = [i for i in range(len(theirs)) if theirs[i:i + len(title)] == title][0]
        del theirs[first:first + len(title)]
        self.assertEqual(words(self.text), theirs)

    def test_the_enacting_clause_comes_before_section_one(self):
        at = self.lines.index(bill_xml.ENACTING)
        self.assertTrue(self.lines[at + 1].startswith('SECTION 1. Short title'))

    def test_units_open_their_lines_with_label_and_heading(self):
        self.assertIn('(a) Short title.--This Act may be cited as the ``Bipartisan American '
                      "Affordability and Jobs Act of 2026''.", self.lines)
        self.assertIn('SEC. 1101. Purposes; procedure; savings provision.', self.lines)

    def test_quoted_law_is_marked_on_every_line_and_closed_on_the_last(self):
        self.assertIn("``(3) to enrich''; and", self.lines)
        self.assertIn('``SEC. 2. Purposes; procedure; savings provision.', self.lines)
        self.assertTrue(any(line.startswith("``(c) Savings provision.--") and line.endswith("''.")
                            for line in self.lines))

    def test_the_intake_reads_the_bills_own_structure(self):
        paths = [u['path'] for u in intake.section_tree(self.text)]
        self.assertEqual(paths, [
            'preamble', 'sec1', 'sec1/a', 'sec1/b',
            'sec1101', 'sec1101/1', 'sec1101/2', 'sec1101/2/A', 'sec1101/2/B', 'sec1101/2/C',
            'sec1101/3',
            'sec2233', 'sec2233/a', 'sec2233/b', 'sec2233/c', 'sec2233/c/1', 'sec2233/c/2',
            'sec2233/c/2/A', 'sec2233/c/2/B', 'sec2233/c/3', 'sec2233/d', 'sec2233/d/1',
            'sec2233/d/1/A', 'sec2233/d/1/B', 'sec2233/d/2', 'sec2233/d/2/A', 'sec2233/d/2/B'])

    def test_gpos_plain_text_reads_worse_than_the_xml(self):
        """Why the XML is preferred: GPO prints sec. 2233(d)(2) as "(2)(A) precludes",
        which files (A) under paragraph (1). The XML says where it belongs."""
        page = fetch_text.text_from_page(fixture('BILLS-119s5653is-excerpt.htm'))
        paths = [u['path'] for u in intake.section_tree(page)]
        self.assertNotIn('sec2233/d/2/A', paths)
        self.assertIn('sec2233/d/2/A', [u['path'] for u in intake.section_tree(self.text)])

    def test_the_header_names_the_measure(self):
        self.assertEqual(bill_xml.parse_header(self.xml),
                         {'congress': 119, 'legis_num': 'S. 5653', 'stage': 'Introduced-in-Senate'})

    def test_a_simple_resolution_reads_resolved_that(self):
        text = bill_xml.render(fixture('BILLS-119sres10ats.xml'))
        self.assertIn('Resolved, That the House of Representatives be notified', text)
        self.assertEqual([u['path'] for u in intake.section_tree(text)], ['preamble', 'resolved'])

    def test_a_concurrent_resolution_names_the_chamber_that_concurs(self):
        text = bill_xml.render(fixture('BILLS-119hconres1eh.xml'))
        self.assertIn('Resolved by the House of Representatives (the Senate concurring), '
                      'That pursuant to clause 4', text)
        # The attestation is a signature, not the measure.
        self.assertNotIn('Clerk', text)

    def test_hidden_elements_are_left_out(self):
        text = bill_xml.render(fixture('BILLS-119hconres1eh.xml'))
        # Its official title is marked display="no" in the form.
        self.assertNotIn('Regarding consent to assemble', text)

    def test_what_is_not_bill_xml_is_refused(self):
        with self.assertRaises(bill_xml.NotBillXml):
            bill_xml.render(b'<html><body>Error</body></html>')
        with self.assertRaises(bill_xml.NotBillXml):
            bill_xml.render(b'not xml at all')
        with self.assertRaises(bill_xml.NotBillXml):
            bill_xml.render(b'<?xml version="1.0"?><!DOCTYPE bill [<!ENTITY a "aaaa">]>'
                            b'<bill><legis-body>&a;</legis-body></bill>')

    def test_a_quote_inside_quoted_law_takes_single_marks(self):
        xml = (b'<bill><legis-body><section><enum>2.</enum><header>Terms</header>'
               b'<text>Section 3 is amended to read:</text><quoted-block>'
               b'<paragraph><enum>(1)</enum><text>The term <quote>agency</quote> means a unit.'
               b'</text></paragraph><after-quoted-block>.</after-quoted-block></quoted-block>'
               b'</section></legis-body></bill>')
        self.assertIn("``(1) The term `agency' means a unit.''.", bill_xml.render(xml).split('\n'))

    def test_a_body_that_hides_its_enacting_clause_is_obeyed(self):
        xml = (b'<bill><legis-body display-enacting-clause="no-display-enacting-clause">'
               b'<section><enum>1.</enum><text>Text.</text></section></legis-body></bill>')
        self.assertNotIn('Be it enacted', bill_xml.render(xml))


# ----------------------------------------------------------------- the resolver

class Parse(unittest.TestCase):
    TODAY = identify.datetime.date(2026, 11, 18)

    def wanted(self, value):
        w = identify.parse(value, self.TODAY)
        return (w.measure_id, w.version)

    def test_bill_numbers_in_the_forms_people_write(self):
        for value, expected in [
                ('S. 5653', '119-s-5653'), ('HR9694', '119-hr-9694'),
                ('H.R. 9694', '119-hr-9694'), ('h r 9694', '119-hr-9694'),
                ('S.J.Res. 12', '119-sjres-12'), ('H. Con. Res. 1', '119-hconres-1'),
                ('H.Res. 5', '119-hres-5'), ('S. Res. 10', '119-sres-10'),
                ('S.Con.Res. 3', '119-sconres-3'), ('H.J.Res. 7', '119-hjres-7')]:
            self.assertEqual(self.wanted(value), (expected, None), value)

    def test_the_current_congress_unless_one_is_given(self):
        self.assertEqual(self.wanted('S. 5653 (118th Congress)'), ('118-s-5653', None))
        self.assertEqual(self.wanted('118th Congress H.R. 1'), ('118-hr-1', None))
        self.assertEqual(self.wanted('119 S. 5653'), ('119-s-5653', None))
        self.assertFalse(identify.parse('S. 5653', self.TODAY).congress_given)

    def test_a_congress_begins_on_january_third_of_an_odd_year(self):
        self.assertEqual(identify.current_congress(identify.datetime.date(2027, 1, 2)), 119)
        self.assertEqual(identify.current_congress(identify.datetime.date(2027, 1, 3)), 120)
        self.assertEqual(identify.current_congress(identify.datetime.date(2025, 6, 1)), 119)

    def test_a_version_can_be_named(self):
        self.assertEqual(self.wanted('S. 5653 IS'), ('119-s-5653', 'is'))
        self.assertEqual(self.wanted('119-hr-9694-ih'), ('119-hr-9694', 'ih'))
        self.assertEqual(self.wanted('BILLS-119s5653is'), ('119-s-5653', 'is'))

    def test_links_from_congress_gov_and_govinfo(self):
        for link, expected in [
                ('https://www.congress.gov/bill/119th-congress/senate-bill/5653', ('119-s-5653', None)),
                ('https://www.congress.gov/bill/119th-congress/senate-bill/5653/text/is?format=txt',
                 ('119-s-5653', 'is')),
                ('https://www.congress.gov/bill/118th-congress/house-joint-resolution/7/text',
                 ('118-hjres-7', None)),
                ('congress.gov/bill/119th-congress/house-bill/1', ('119-hr-1', None)),
                ('https://www.govinfo.gov/app/details/BILLS-119s5653is', ('119-s-5653', 'is')),
                ('https://www.govinfo.gov/content/pkg/BILLS-119s5653is/xml/BILLS-119s5653is.xml',
                 ('119-s-5653', 'is')),
                ('https://www.congress.gov/119/bills/s5653/BILLS-119s5653is.xml', ('119-s-5653', 'is')),
                ('https://www.govinfo.gov/link/bills/119/s/5653?link-type=html&bill-version=is',
                 ('119-s-5653', 'is')),
                ('https://www.govinfo.gov/link/bills/119/hres/12', ('119-hres-12', None))]:
            self.assertEqual(self.wanted(link), expected, link)

    def refused(self, value):
        with self.assertRaises(identify.Unresolvable) as caught:
            identify.parse(value, self.TODAY)
        return caught.exception.reason

    def test_what_cannot_be_read_is_refused_never_guessed(self):
        self.assertEqual(self.refused(''), 'empty')
        self.assertEqual(self.refused('hr'), 'not_a_number')
        for page in ('https://www.house.gov/bill', 'https://khanna.house.gov/media/x',
                     'https://www.grassley.senate.gov/news'):
            with self.assertRaises(identify.PageGiven):       # read for the bills it names (D163)
                identify.parse(page, self.TODAY)
        for page in ('https://example.com/news/s-5653', 'https://www.nytimes.com/x',
                     'https://house.gov.example.com/x'):
            self.assertEqual(self.refused(page), 'unsupported_site')    # not a news page (D162)
        self.assertEqual(self.refused('https://www.congress.gov/members'), 'not_a_bill_link')
        self.assertEqual(self.refused('https://www.govinfo.gov/app/collection/bills'),
                         'not_a_bill_link')
        self.assertEqual(self.refused('S. 5653 zz'), 'unknown_version')
        self.assertEqual(self.refused('P.L. 119'), 'not_a_law')
        self.assertEqual(self.refused('50 U.S.C. App. 2401'), 'not_a_citation')
        self.assertEqual(self.refused('https://www.congress.gov/amendment/119th-congress/'
                                      'senate-amendment/1'), 'amendment')
        self.assertEqual(self.refused('ftp://congress.gov/bill'), 'not_a_link')
        self.assertEqual(self.refused('119 S. 5653 (118th Congress)'), 'not_a_number')


class FakeApi(object):
    """Answers Congress.gov API paths from a dict; a path not in it is a 404."""

    def __init__(self, answers):
        self.answers = answers
        self.asked = []

    def get(self, path):
        self.asked.append(path)
        return self.answers.get(path)


TEXT_LIST = {'textVersions': [
    {'date': '2025-01-03T05:00:00Z', 'type': 'Introduced in House',
     'formats': [{'type': 'Formatted XML', 'url': 'https://www.congress.gov/119/bills/hr1/BILLS-119hr1ih.xml'}]},
    {'date': None, 'type': 'Enrolled Bill',
     'formats': [{'type': 'Formatted XML', 'url': 'https://www.congress.gov/119/bills/hr1/BILLS-119hr1enr.xml'}]},
    {'date': '2025-05-20T04:00:00Z', 'type': 'Engrossed in House',
     'formats': [{'type': 'Formatted Text', 'url': 'https://www.congress.gov/119/bills/hr1/BILLS-119hr1eh.htm'},
                 {'type': 'Formatted XML', 'url': 'https://www.congress.gov/119/bills/hr1/BILLS-119hr1eh.xml'}]},
]}


class Confirm(unittest.TestCase):

    def api(self, text=TEXT_LIST):
        return FakeApi({'/bill/119/hr/1': {'bill': {'title': 'One Big Act'}},
                        '/bill/119/hr/1/text': text})

    def test_the_newest_dated_version_is_chosen_and_the_others_listed(self):
        got = identify.confirm(identify.parse('H.R. 1'), self.api())
        self.assertEqual(got.text_version_id, '119-hr-1-eh')
        self.assertEqual(got.package_id, 'BILLS-119hr1eh')
        self.assertEqual(got.version_name, 'Engrossed in House')
        self.assertEqual(got.title, 'One Big Act')
        self.assertEqual(got.confirmed_by, 'congress.gov api')
        self.assertEqual([v['version'] for v in got.versions], ['eh', 'ih', 'enr'])
        self.assertEqual(got.formats['htm'], 'https://www.congress.gov/119/bills/hr1/BILLS-119hr1eh.htm')

    def test_a_version_asked_for_is_the_one_given(self):
        got = identify.confirm(identify.parse('119-hr-1-enr'), self.api())
        self.assertEqual(got.text_version_id, '119-hr-1-enr')

    def test_a_version_the_measure_does_not_have_is_refused_with_the_list(self):
        with self.assertRaises(identify.Unresolvable) as caught:
            identify.confirm(identify.parse('119-hr-1-rs'), self.api())
        self.assertEqual(caught.exception.reason, 'no_such_version')
        self.assertIn('eh (Engrossed in House)', caught.exception.message)

    def test_a_measure_congress_gov_does_not_have_is_refused(self):
        with self.assertRaises(identify.Unresolvable) as caught:
            identify.confirm(identify.parse('S. 99999'), self.api())
        self.assertEqual(caught.exception.reason, 'not_found')
        self.assertIn('read as the current one', caught.exception.message)

    def test_a_measure_with_no_text_yet_is_refused(self):
        with self.assertRaises(identify.Unresolvable) as caught:
            identify.confirm(identify.parse('H.R. 1'), self.api(text={'textVersions': []}))
        self.assertEqual(caught.exception.reason, 'no_text_yet')


# ------------------------------------------------------------------ the fetcher

GOVINFO_XML = ('https://www.govinfo.gov/content/pkg/BILLS-119s5653is/xml/BILLS-119s5653is.xml')
GOVINFO_HTM = ('https://www.govinfo.gov/content/pkg/BILLS-119s5653is/html/BILLS-119s5653is.htm')
CONGRESS_XML = 'https://www.congress.gov/119/bills/s5653/BILLS-119s5653is.xml'
API = fetch_text.CONGRESS_API
S5653_TEXT = {'textVersions': [{'date': '2026-09-30T04:00:00Z', 'type': 'Introduced in Senate',
                                'formats': [{'type': 'Formatted XML', 'url': CONGRESS_XML}]}]}


def ok(body, url, kind='application/xml'):
    return fetch_text.Response(200, url, kind, body)


class FakeHttp(object):
    """The network, answered from a dict of address to Response or exception."""

    def __init__(self, answers):
        self.answers = answers
        self.asked = []

    def get(self, url, headers=None):
        self.asked.append((url, dict(headers or {})))
        answer = self.answers.get(url)
        if answer is None:
            return fetch_text.Response(404, url, 'text/html', b'')
        if isinstance(answer, Exception):
            raise answer
        return answer


def congress_answers():
    return {
        API + '/bill/119/s/5653?format=json': ok(json.dumps(
            {'bill': {'title': 'To prescribe permitting reform, and for other purposes.'}}).encode(),
            API + '/bill/119/s/5653?format=json', 'application/json'),
        API + '/bill/119/s/5653/text?format=json': ok(json.dumps(S5653_TEXT).encode(),
                                                      API + '/bill/119/s/5653/text?format=json',
                                                      'application/json'),
    }


class Fetch(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.store = ObjectStore(os.path.join(self.tmp, 'objects'))
        self.index = fetch_text.SourceIndex(os.path.join(self.tmp, 'sources'))
        self.xml = fixture('BILLS-119s5653is-excerpt.xml')

    def tearDown(self):
        for root, dirs, files in os.walk(self.tmp):
            for name in dirs + files:
                os.chmod(os.path.join(root, name), 0o755)
        shutil.rmtree(self.tmp)

    def fetch(self, value, answers, clock='2026-11-18T20:00:00Z'):
        self.http = FakeHttp(answers)
        return fetch_text.official_text(value, http=self.http, store=self.store, index=self.index,
                                        today=identify.datetime.date(2026, 11, 18),
                                        sleep=lambda s: None, clock=lambda: clock)

    def test_the_xml_is_fetched_stored_and_converted(self):
        answers = dict(congress_answers(), **{GOVINFO_XML: ok(self.xml, GOVINFO_XML)})
        got = self.fetch('S. 5653', answers)
        self.assertEqual(got.text, bill_xml.render(self.xml))
        source = got.source
        self.assertEqual(source['text_version_id'], '119-s-5653-is')
        self.assertEqual(source['measure_id'], '119-s-5653')
        self.assertEqual(source['source'], 'govinfo')
        self.assertEqual(source['source_id'], 'BILLS-119s5653is')
        self.assertEqual(source['url'], GOVINFO_XML)
        self.assertEqual(source['format'], 'bill_dtd_xml')
        self.assertEqual(source['retrieved_at'], '2026-11-18T20:00:00Z')
        self.assertEqual(source['confirmed_by'], 'congress.gov api')
        self.assertTrue(source['public'])
        self.assertFalse(source['reused'])
        # The file as retrieved, under its own hash, and the record beside it.
        self.assertEqual(self.store.get(source['sha256']), self.xml)
        record = json.loads(self.store.get(source['record']).decode('utf-8'))
        self.assertEqual(record['sha256'], source['sha256'])
        self.assertEqual(record['url'], GOVINFO_XML)
        self.assertEqual(self.index.latest('119-s-5653-is'), source['record'])

    def test_the_key_goes_in_a_header_never_in_an_address_or_a_record(self):
        answers = dict(congress_answers(), **{GOVINFO_XML: ok(self.xml, GOVINFO_XML)})
        got = self.fetch('S. 5653', answers)
        api_calls = [(u, h) for u, h in self.http.asked if u.startswith(API)]
        self.assertTrue(api_calls)
        for url, headers in api_calls:
            self.assertNotIn('key', url.lower())
            self.assertIn('X-Api-Key', headers)
        for url, headers in self.http.asked:
            if not url.startswith(API):
                self.assertNotIn('X-Api-Key', headers)       # GovInfo is never sent it
        self.assertNotIn('api_key', json.dumps(got.source).lower())

    def test_a_stored_version_is_read_from_the_store_without_the_network(self):
        answers = dict(congress_answers(), **{GOVINFO_XML: ok(self.xml, GOVINFO_XML)})
        first = self.fetch('S. 5653', answers)
        again = self.fetch('https://www.govinfo.gov/app/details/BILLS-119s5653is', {})
        self.assertEqual(self.http.asked, [])
        self.assertEqual(again.text, first.text)
        self.assertTrue(again.source['reused'])
        self.assertEqual(again.source['retrieved_at'], first.source['retrieved_at'])

    def test_a_stored_file_never_changes_and_a_new_retrieval_is_a_new_record(self):
        answers = dict(congress_answers(), **{GOVINFO_XML: ok(self.xml, GOVINFO_XML)})
        first = self.fetch('S. 5653', answers, clock='2026-11-18T20:00:00Z')
        # Asked by number, the version is confirmed first and then found stored.
        second = self.fetch('S. 5653', answers, clock='2026-11-19T20:00:00Z')
        self.assertTrue(second.source['reused'])
        self.assertEqual(second.source['record'], first.source['record'])
        path = os.path.join(self.store.folder, first.source['sha256'][:2], first.source['sha256'])
        self.assertFalse(os.stat(path).st_mode & 0o222)

    def test_an_error_page_is_not_taken_for_the_text(self):
        """GovInfo answers a missing package by redirecting to /error with a 200."""
        error = ok(b'<html>Error</html>', 'https://www.govinfo.gov/error', 'text/html')
        answers = dict(congress_answers(), **{GOVINFO_XML: error,
                                              CONGRESS_XML: ok(self.xml, CONGRESS_XML)})
        got = self.fetch('S. 5653', answers)
        self.assertEqual(got.source['source'], 'congress.gov')
        self.assertEqual(got.source['url'], CONGRESS_XML)

    def test_a_file_naming_another_measure_is_refused(self):
        other = self.xml.replace(b'<legis-num>S. 5653</legis-num>', b'<legis-num>S. 5654</legis-num>')
        page = fixture('BILLS-119s5653is-excerpt.htm')
        answers = dict(congress_answers(), **{GOVINFO_XML: ok(other, GOVINFO_XML),
                                              CONGRESS_XML: ok(other, CONGRESS_XML),
                                              GOVINFO_HTM: ok(page, GOVINFO_HTM, 'text/html')})
        got = self.fetch('S. 5653', answers)
        self.assertEqual(got.source['format'], 'text_fallback')
        self.assertTrue(got.text.lstrip().startswith('119th CONGRESS'))

    def test_plain_text_is_the_fallback_after_both_xml_files(self):
        page = fixture('BILLS-119s5653is-excerpt.htm')
        answers = dict(congress_answers(), **{GOVINFO_HTM: ok(page, GOVINFO_HTM, 'text/html')})
        got = self.fetch('S. 5653', answers)
        self.assertEqual((got.source['source'], got.source['format']), ('govinfo', 'text_fallback'))
        self.assertNotIn('[Congressional Bills', got.text)
        self.assertIn('SEC. 1101. PURPOSES', got.text)

    def test_congress_gov_down_is_confirmed_through_govinfo(self):
        link = 'https://www.govinfo.gov/link/bills/119/s/5653?link-type=xml'
        answers = {
            API + '/bill/119/s/5653?format=json': fetch_text.Response(
                429, API + '/bill/119/s/5653?format=json', 'application/json', b''),
            link: ok(self.xml, GOVINFO_XML),          # the link service redirects to the file
        }
        got = self.fetch('S. 5653', answers)
        self.assertEqual(got.source['confirmed_by'], 'govinfo')
        self.assertEqual(got.source['text_version_id'], '119-s-5653-is')
        self.assertEqual(got.source['version_name'], 'Introduced in Senate')
        self.assertEqual(got.source['title'], 'To prescribe permitting reform, and for other purposes.')
        # Tried twice before giving up on Congress.gov, and the file downloaded once.
        asked = [u for u, _h in self.http.asked]
        self.assertEqual(asked.count(API + '/bill/119/s/5653?format=json'), fetch_text.ATTEMPTS)
        self.assertEqual(asked.count(link), 1)
        self.assertNotIn(GOVINFO_XML, asked)

    def test_both_services_down_is_unavailable_and_nothing_is_stored(self):
        down = fetch_text.Unavailable('no answer', 'x')
        answers = {API + '/bill/119/s/5653?format=json': down,
                   'https://www.govinfo.gov/link/bills/119/s/5653?link-type=xml': down}
        with self.assertRaises(fetch_text.Unavailable) as caught:
            self.fetch('S. 5653', answers)
        self.assertIn('try again', caught.exception.message.lower())
        self.assertFalse(os.path.exists(self.store.folder))

    def test_govinfo_not_having_it_is_not_reported_as_no_such_bill(self):
        """With Congress.gov down, GovInfo's silence proves nothing."""
        down = fetch_text.Unavailable('no answer', 'x')
        answers = {API + '/bill/119/s/5653?format=json': down}
        with self.assertRaises(fetch_text.Unavailable):
            self.fetch('S. 5653', answers)

    def test_no_file_anywhere_is_unavailable_with_what_was_tried(self):
        with self.assertRaises(fetch_text.Unavailable) as caught:
            self.fetch('S. 5653', congress_answers())
        self.assertIn('BILLS-119s5653is', caught.exception.message)

    def test_a_measure_that_does_not_exist_is_unresolvable(self):
        with self.assertRaises(identify.Unresolvable):
            self.fetch('S. 99999', congress_answers())


class Download(unittest.TestCase):
    """fetch_text.Http, the one place the network is touched, with urlopen replaced."""

    def setUp(self):
        self.real = fetch_text.urllib.request.urlopen

    def tearDown(self):
        fetch_text.urllib.request.urlopen = self.real

    def test_a_file_over_the_limit_is_refused_while_downloading(self):
        class Reply(object):
            status = 200
            headers = {'Content-Type': 'application/xml'}

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read(self, n):
                return b'x' * n                     # as much as is asked for: endless

            def geturl(self):
                return GOVINFO_XML

        fetch_text.urllib.request.urlopen = lambda request, timeout: Reply()
        with self.assertRaises(fetch_text.TooLarge):
            fetch_text.Http().get(GOVINFO_XML)

    def test_no_answer_is_unavailable_and_names_the_host_only(self):
        def refuse(request, timeout):
            raise fetch_text.urllib.error.URLError('refused')
        fetch_text.urllib.request.urlopen = refuse
        with self.assertRaises(fetch_text.Unavailable) as caught:
            fetch_text.Http().get(API + '/bill/119/s/1?format=json')
        self.assertEqual(caught.exception.service, 'api.congress.gov')

    def test_requests_say_who_is_asking_and_wait_a_bounded_time(self):
        seen = {}

        class Reply(object):
            status = 200
            headers = {'Content-Type': 'application/xml'}

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read(self, n):
                return b'<bill/>'

            def geturl(self):
                return GOVINFO_XML

        def answer(request, timeout):
            seen['agent'] = request.get_header('User-agent')
            seen['timeout'] = timeout
            return Reply()
        fetch_text.urllib.request.urlopen = answer
        self.assertEqual(fetch_text.Http().get(GOVINFO_XML).body, b'<bill/>')
        self.assertEqual(seen, {'agent': fetch_text.USER_AGENT,
                                'timeout': fetch_text.TIMEOUT_SECONDS})


class Keys(unittest.TestCase):

    def test_the_key_in_use_is_named_never_shown(self):
        self.assertIn(fetch_text.key_in_use(), ('congress_gov', 'api_data_gov', 'demo'))


if __name__ == '__main__':
    unittest.main()
