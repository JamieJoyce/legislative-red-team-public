"""A bill given by its public law number or a U.S. Code citation (roadmap M2 step 3.3).

The modules are `api/identify.py` (reading a law number or a citation, and
`resolve_law`), `api/code_citation.py` (the laws in a section's source credit),
`tools/build_corpus.py` (`credit_laws`, which builds that table from the Code's
XML) and `api/fetch_text.py` (fetching a law's bill, and files from before the
103rd Congress, which are named without it). No test touches the network.

The source credit below is 5 U.S.C. 552's as the Office of the Law Revision
Counsel published it at release point 119-142, cut to its first three laws.
"""
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'tests'))

import build_corpus  # noqa: E402
import code_citation  # noqa: E402
import fetch_text  # noqa: E402
import identify  # noqa: E402
from infra.object_store import ObjectStore  # noqa: E402
from test_fetch import API, FakeHttp, ok  # noqa: E402

NS = 'http://xml.house.gov/schemas/uslm/1.0'
CREDIT_552 = (
    '<sourceCredit xmlns="%s">(<ref href="/us/pl/89/554">Pub. L. 89\u2013554</ref>, '
    '<date date="1966-09-06">Sept. 6, 1966</date>, <ref href="/us/stat/80/383">80 Stat. 383</ref>; '
    '<ref href="/us/pl/90/23/s1">Pub. L. 90\u201323, \u00a7 1</ref>, <date date="1967-06-05">June 5, '
    '1967</date>, <ref href="/us/stat/81/54">81 Stat. 54</ref>; <ref href="/us/pl/93/502">Pub. L. '
    '93\u2013502</ref>, \u00a7\u00a7 1\u20133, <date date="1974-11-21">Nov. 21, 1974</date>, '
    '<ref href="/us/stat/88/1561-1564">88 Stat. 1561\u20131564</ref>.)</sourceCredit>' % NS)
# 42 U.S.C. 1983 opens with the Revised Statutes, which have no public law number.
CREDIT_1983 = ('<sourceCredit xmlns="%s">(R.S. \u00a7 1979; <ref href="/us/pl/96/170">Pub. L. '
               '96\u2013170, \u00a7 1</ref>, <date date="1979-12-29">Dec. 29, 1979</date>, '
               '<ref href="/us/stat/93/1284">93 Stat. 1284</ref>.)</sourceCredit>' % NS)
# 18 U.S.C. 1030: "Added" by the law that follows.
CREDIT_1030 = ('<sourceCredit xmlns="%s">(Added <ref href="/us/pl/98/473/tII/s2102/a">Pub. L. '
               '98\u2013473, title II, \u00a7 2102(a)</ref>, <date date="1984-10-12">Oct. 12, '
               '1984</date>, <ref href="/us/stat/98/2190">98 Stat. 2190</ref>.)</sourceCredit>' % NS)


class ReadingTheInput(unittest.TestCase):

    def test_law_numbers_in_the_forms_people_write(self):
        for given in ('Pub. L. 118-5', 'P.L. 118-5', 'PL 118-5', 'Public Law 118-5',
                      'Pub. L. No. 118-5', 'pl-118-5', 'Pub. L. 118\u20135'):
            law = identify.parse(given)
            self.assertIsInstance(law, identify.LawWanted, given)
            self.assertEqual((law.congress, law.number, law.kind), (118, 5, 'pub'), given)
            self.assertEqual(law.law_id, 'pl-118-5')
        self.assertEqual(identify.parse('Private Law 118-1').kind, 'priv')
        self.assertEqual(identify.parse('pvtl-118-1').law_id, 'pvtl-118-1')

    def test_code_citations_in_the_forms_people_write(self):
        for given, expected in (('5 U.S.C. 552', ('5', '552')),
                                ('5 USC 552(b)(3)', ('5', '552')),
                                ('5 U.S.C. \u00a7 552a', ('5', '552a')),
                                ('42 U.S.C. sec. 2000e-2', ('42', '2000e-2')),
                                ('42 U.S.C. 1983 et seq.', ('42', '1983')),
                                ('usc-5-552', ('5', '552'))):
            with self.assertRaises(identify.CodeCitationGiven) as caught:
                identify.parse(given)
            self.assertEqual((caught.exception.title, caught.exception.section), expected, given)
            self.assertEqual(caught.exception.given, given)

    def test_a_bill_number_is_still_a_bill_number(self):
        self.assertIsInstance(identify.parse('S. 5653'), identify.Wanted)


class ResolvingALaw(unittest.TestCase):

    class Api(object):
        def __init__(self, answers):
            self.answers, self.asked = answers, []

        def get(self, path):
            self.asked.append(path)
            return self.answers.get(path)

    def test_a_law_becomes_the_bill_that_enacted_it_newest_version(self):
        api = self.Api({'/law/118/pub/5': {'bill': {'type': 'HR', 'number': '3746',
                                                     'congress': 118}}})
        wanted = identify.resolve_law(identify.parse('Pub. L. 118-5'), api)
        self.assertEqual(wanted.measure_id, '118-hr-3746')
        self.assertIsNone(wanted.version)
        self.assertEqual(wanted.prefer, 'enr')
        self.assertEqual(wanted.given, 'Pub. L. 118-5')
        self.assertEqual(api.asked, ['/law/118/pub/5'])

    def test_a_law_opens_its_enrolled_text_even_when_it_is_undated(self):
        # Pub. L. 119-38 as Congress.gov listed it on November 28, 2026: the
        # enrolled bill has no date, so the newest dated version is another one.
        texts = {'textVersions': [
            {'date': None, 'type': 'Enrolled Bill', 'formats': [
                {'type': 'Formatted XML',
                 'url': 'https://www.congress.gov/119/bills/hr4405/BILLS-119hr4405enr.xml'}]},
            {'date': '2025-11-19T05:00:00Z', 'type': 'Received in Senate', 'formats': [
                {'type': 'Formatted XML',
                 'url': 'https://www.congress.gov/119/bills/hr4405/BILLS-119hr4405rds.xml'}]}]}
        api = self.Api({'/law/119/pub/38': {'bill': {'type': 'HR', 'number': '4405'}},
                        '/bill/119/hr/4405': {'bill': {'title': 'Epstein Files Transparency Act'}},
                        '/bill/119/hr/4405/text': texts})
        wanted = identify.resolve_law(identify.parse('Pub. L. 119-38'), api)
        self.assertEqual(identify.confirm(wanted, api).version, 'enr')
        # Given by its bill number, a bill that became law opens the same text (D161).
        api.answers['/bill/119/hr/4405']['bill']['laws'] = [{'number': '119-38',
                                                            'type': 'Public Law'}]
        self.assertEqual(identify.confirm(identify.parse('H.R. 4405 (119th Congress)'), api).version,
                         'enr')
        # A version the reader names is the one given.
        self.assertEqual(identify.confirm(identify.parse('H.R. 4405 rds (119th Congress)'),
                                          api).version, 'rds')
        # A bill that did not become law keeps the newest dated version (D115): an
        # enrolled bill can be vetoed.
        del api.answers['/bill/119/hr/4405']['bill']['laws']
        self.assertEqual(identify.confirm(identify.parse('H.R. 4405 (119th Congress)'), api).version,
                         'rds')

    def test_a_law_congress_gov_does_not_have_is_refused(self):
        with self.assertRaises(identify.Unresolvable) as caught:
            identify.resolve_law(identify.parse('Pub. L. 118-9999'), self.Api({}))
        self.assertEqual(caught.exception.reason, 'not_found')
        self.assertIn('Pub. L. 118-9999', caught.exception.message)


class SourceCredits(unittest.TestCase):

    def test_every_numbered_law_in_order_with_its_date_and_page(self):
        laws = build_corpus.credit_laws(ET.fromstring(CREDIT_552))
        self.assertEqual([l['citation'] for l in laws],
                         ['Pub. L. 89-554', 'Pub. L. 90-23', 'Pub. L. 93-502'])
        self.assertEqual(laws[0]['date'], '1966-09-06')
        self.assertEqual(laws[2]['stat'], '88 Stat. 1561-1564')
        self.assertEqual(laws[1]['parts'], ['\u00a7 1'])
        self.assertEqual([l['opens'] for l in laws], [True, False, False])
        # Nothing the tool writes carries an en dash (standing rule 8).
        self.assertNotIn('\u2013', json.dumps(laws, ensure_ascii=False))

    def test_a_credit_opening_with_something_else_marks_no_law_first(self):
        laws = build_corpus.credit_laws(ET.fromstring(CREDIT_1983))
        self.assertEqual([l['citation'] for l in laws], ['Pub. L. 96-170'])
        self.assertFalse(laws[0]['opens'])

    def test_added_by_counts_as_listed_first(self):
        self.assertTrue(build_corpus.credit_laws(ET.fromstring(CREDIT_1030))[0]['opens'])


class CodeLookup(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.path = os.path.join(self.tmp, 'corpus.sqlite')
        db = sqlite3.connect(self.path)
        db.execute('CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)')
        db.execute("INSERT INTO meta VALUES ('usc_label', 'current through 119-142')")
        db.executescript(build_corpus.CREDITS_SCHEMA)
        for citation, credit in (('5 U.S.C. 552', CREDIT_552), ('42 U.S.C. 1983', CREDIT_1983)):
            db.execute('INSERT INTO usc_credits VALUES (?, ?, ?, ?)',
                       (citation, 'A heading', '',
                        json.dumps(build_corpus.credit_laws(ET.fromstring(credit)))))
        db.execute("INSERT INTO usc_credits VALUES ('1 U.S.C. 1', 'Words', '', '[]')")
        db.execute('INSERT INTO usc_credits VALUES (?, ?, ?, ?)',
                   ('18 U.S.C. 1028A', 'Aggravated identity theft', '',
                    json.dumps(build_corpus.credit_laws(ET.fromstring(CREDIT_552)))))
        db.commit()
        db.close()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_the_laws_are_offered_newest_first_and_the_first_listed_is_marked(self):
        found = code_citation.lookup('5', '552', self.path)
        self.assertEqual(found['citation'], '5 U.S.C. 552')
        ids = [m['measure_id'] for m in found['matches']]
        self.assertEqual(ids, ['pl-93-502', 'pl-90-23', 'pl-89-554'])
        notes = [m.get('note') for m in found['matches']]
        self.assertEqual(notes, [None, None, "Listed first in the section's source credit."])
        # Each choice is a law number the bill field reads.
        for m in found['matches']:
            self.assertIsInstance(identify.parse(m['measure_id']), identify.LawWanted)

    def test_a_section_numbered_with_a_capital_letter_is_found(self):
        # The parser lowercases "1028A"; the Code writes it with a capital.
        title, section = identify.code_citation('18 U.S.C. 1028A')
        found = code_citation.lookup(title, section, self.path)
        self.assertEqual(found['citation'], '18 U.S.C. 1028A')
        self.assertEqual(found['heading'], 'Aggravated identity theft')
        self.assertTrue(found['matches'])

    def test_a_section_the_code_does_not_have_is_refused(self):
        with self.assertRaises(identify.Unresolvable) as caught:
            code_citation.lookup('5', '99999', self.path)
        self.assertEqual(caught.exception.reason, 'not_found')
        self.assertIn('current through 119-142', caught.exception.message)

    def test_a_section_whose_credit_names_no_law_is_refused(self):
        with self.assertRaises(identify.Unresolvable) as caught:
            code_citation.lookup('1', '1', self.path)
        self.assertEqual(caught.exception.reason, 'no_law')

    def test_no_corpus_is_said_plainly(self):
        with self.assertRaises(identify.Unresolvable) as caught:
            code_citation.lookup('5', '552', os.path.join(self.tmp, 'none.sqlite'))
        self.assertEqual(caught.exception.reason, 'no_corpus')


class FetchingALaw(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.store = ObjectStore(os.path.join(self.tmp, 'objects'))
        self.index = fetch_text.SourceIndex(os.path.join(self.tmp, 'sources'))

    def tearDown(self):
        for root, dirs, files in os.walk(self.tmp):
            for name in dirs + files:
                os.chmod(os.path.join(root, name), 0o755)
        shutil.rmtree(self.tmp)

    def api(self, path, payload):
        url = API + path + '?format=json'
        return url, ok(json.dumps(payload).encode(), url, 'application/json')

    def test_a_law_from_before_1993_is_fetched_from_its_older_file_name(self):
        page_url = 'https://www.congress.gov/102/bills/HR5006/BILLS-hr5006enr.htm'
        page = (b'<html><body><pre>H.R.5006\n\nOne Hundred Second Congress\n\nAN ACT\n\n'
                b'SECTION 1. SHORT TITLE.\n\nThis Act may be cited as a test.</pre></body></html>')
        answers = dict([
            self.api('/law/102/pub/190', {'bill': {'type': 'HR', 'number': '5006'}}),
            self.api('/bill/102/hr/5006', {'bill': {'title': 'An Act for a test.'}}),
            self.api('/bill/102/hr/5006/text', {'textVersions': [
                {'date': '1992-10-23T04:00:00Z', 'type': 'Enrolled Bill',
                 'formats': [{'type': 'Formatted Text', 'url': page_url}]}]}),
            (page_url, ok(page, page_url, 'text/html')),
        ])
        got = fetch_text.official_text('Pub. L. 102-190', http=FakeHttp(answers), store=self.store,
                                       index=self.index, sleep=lambda s: None,
                                       clock=lambda: '2026-11-28T12:00:00Z')
        self.assertEqual(got.source['text_version_id'], '102-hr-5006-enr')
        self.assertEqual(got.source['source'], 'congress.gov')
        self.assertIn('SHORT TITLE', got.text)

    def test_congress_gov_down_for_a_law_is_unavailable_and_says_why(self):
        url = API + '/law/118/pub/5?format=json'
        answers = {url: fetch_text.Unavailable('no answer', 'x')}
        with self.assertRaises(fetch_text.Unavailable) as caught:
            fetch_text.official_text('Pub. L. 118-5', http=FakeHttp(answers), store=self.store,
                                     index=self.index, sleep=lambda s: None)
        self.assertIn('Laws are looked up through Congress.gov', caught.exception.message)

    def test_the_older_file_name_is_read_for_its_version(self):
        self.assertEqual(identify.version_of_url(
            'https://www.congress.gov/101/bills/S1/BILLS-s1pcs.htm'), 'pcs')
        self.assertEqual(identify.version_of_url(
            'https://www.congress.gov/119/bills/s5653/BILLS-119s5653is.xml'), 'is')


if __name__ == '__main__':
    unittest.main()
