"""Roadmap M2 step 5 (D165): which official version a pasted text is.

The project lead's ruling: printing details are removed, then the text is
compared with official versions section by section; it is the same version only
when every section's words match, otherwise the reader is told the closest
version and which sections differ. No percentage, no cutoff.
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))
import bill_xml  # noqa: E402
import fetch_text  # noqa: E402
import intake  # noqa: E402
import version_match as vm  # noqa: E402

TODAY = '2026-11-30'

# One version as GPO's XML file renders it.
XML_COPY = """119th CONGRESS
1st Session
H. R. 4405
IN THE HOUSE OF REPRESENTATIVES
July 15, 2025
Mr. Khanna introduced the following bill
A BILL
To require the Attorney General to release documents.
Be it enacted by the Senate and House of Representatives of the United States of America in Congress assembled,
SEC. 1. Short title.
This Act may be cited as the "Epstein Files Transparency Act".
SEC. 2. Release of records.
(a) In general.--Not later than 30 days after the date of enactment, the Attorney General shall make public all records, including rights-of-way maps and child sexual abuse materials (CSAM) as defined under 18 U.S.C. 2256.
SEC. 3. Report to Congress.
Within 15 days of completion of the release, the Attorney General shall submit a report.
"""

# The same version as GPO's plain text file prints it: the banner, a heading in
# capitals, quotation marks in the typesetting convention, a word broken across
# a line, "(CSAM)" opening a line, and the attestation after the last section.
PLAIN_COPY = """[Congressional Bills 119th Congress]
[From the U.S. Government Publishing Office]
[H.R. 4405 Engrossed in House (EH)]

119th CONGRESS
  1st Session
                                H. R. 4405

_______________________________________________________________________

                                 AN ACT

To require the Attorney General to release documents.

    Be it enacted by the Senate and House of Representatives of the
United States of America in Congress assembled,

SECTION 1. SHORT TITLE.

    This Act may be cited as the ``Epstein Files Transparency Act''.

SEC. 2. RELEASE OF RECORDS.

    (a) In General.--Not later than 30 days after the date of enactment,
the Attorney General shall make public all records, including rights-of-
way maps and child sexual abuse materials
(CSAM) as defined under 18 U.S.C. 2256.

SEC. 3. REPORT TO CONGRESS.

    Within 15 days of completion of the release, the Attorney General
shall submit a report.

            Passed the House of Representatives November 18, 2025.

            Attest:

                                                                 Clerk.
119th CONGRESS
  1st Session
                                H. R. 4405
"""


class PrintingDetails(unittest.TestCase):

    def test_two_files_of_one_version_have_the_same_sections(self):
        self.assertEqual(vm.sections(XML_COPY), vm.sections(PLAIN_COPY))
        self.assertEqual(list(vm.sections(XML_COPY)),
                         ['title', 'preamble', 'sec1', 'sec2', 'sec3'])

    def test_one_changed_word_is_a_changed_section(self):
        changed = XML_COPY.replace('Within 15 days', 'Within 45 days')
        differ, missing, added = vm.compare(vm.sections(changed), vm.sections(XML_COPY))
        self.assertEqual((differ, missing, added), (['sec3'], [], []))

    def test_an_added_section_before_the_attestation_is_added(self):
        more = PLAIN_COPY.replace('            Passed the House',
                                  'SEC. 4. MORE.\n\n    Something new.\n\n            Passed the House')
        self.assertEqual(vm.compare(vm.sections(more), vm.sections(XML_COPY)), ([], [], ['sec4']))

    def test_a_reader_is_told_sections_by_name(self):
        self.assertEqual([vm.label(k) for k in ('sec3', 'sec1101', 'whereas2', 'resolved',
                                                'preamble', 'title')],
                         ['section 3', 'section 1101', 'Whereas clause 2', 'the resolving clause',
                          'the text before the first section', 'the long title'])


class Attestation(unittest.TestCase):
    """The attestation is cut only where its whole printed shape is (review of D165)."""

    BODY = ('A BILL\nTo do things.\nBe it enacted by the Senate and House of Representatives '
            'of the United States of America in Congress assembled,\n'
            'SEC. 1. SHORT TITLE.\nThis Act may be cited as the Test Act.\n'
            'SEC. 2. NOTICE.\nThe Secretary shall send notice to the\n%s\n'
            'SEC. 3. MONEY.\nThere is authorized $5,000,000.\n')

    def test_a_wrapped_signature_line_inside_the_measure_does_not_end_it(self):
        # The reviewer's case: a sentence wrapping to a line that reads exactly
        # "Speaker of the House of Representatives." ended the comparison, so a
        # changed amount in a later section was called the same version.
        for wrapped in ('Speaker of the House of Representatives.',
                        'President of the Senate pro tempore.',
                        'Passed the House of Representatives on the date of enactment.'):
            text = self.BODY % wrapped
            self.assertEqual(list(vm.sections(text)),
                             ['title', 'preamble', 'sec1', 'sec2', 'sec3'])
            changed = text.replace('$5,000,000', '$900,000,000')
            self.assertEqual(vm.compare(vm.sections(changed), vm.sections(text)),
                             (['sec3'], [], []))

    def test_an_enrolled_measure_ends_at_its_signature_lines(self):
        text = self.BODY % 'Congress.'
        signed = text + ('Speaker of the House of Representatives.\n'
                         'Vice President of the United States and\nPresident of the Senate.\n')
        self.assertEqual(vm.sections(signed), vm.sections(text))

    def test_an_engrossed_measure_ends_at_passed_and_attest(self):
        text = self.BODY % 'Congress.'
        for tail in ('Passed the Senate February 21 (legislative day, February\n20), 2025.\n'
                     'Attest:\nSecretary.\n119th CONGRESS\n1st Session\nS. 9\nAN ACT\n'
                     'To do things.\n',
                     'Attest:\nClerk.\n'):
            self.assertEqual(vm.sections(text + tail), vm.sections(text))


class LongTitle(unittest.TestCase):
    """The long title is part of the measure and is compared (review of D165)."""

    def test_a_changed_long_title_differs(self):
        changed = PLAIN_COPY.replace('To require the Attorney General',
                                     'To permit the Attorney General')
        self.assertEqual(vm.compare(vm.sections(changed), vm.sections(XML_COPY)),
                         (['title'], [], []))

    def test_the_kind_of_measure_is_not_compared(self):
        self.assertEqual(vm.long_title(PLAIN_COPY), vm.long_title(XML_COPY))
        self.assertEqual(vm.long_title(XML_COPY.replace('A BILL', 'AN ACT')),
                         vm.long_title(XML_COPY))

    def test_a_text_without_a_long_title_is_not_told_it_is_missing(self):
        body = 'Be it enacted' + PLAIN_COPY.split('Be it enacted', 1)[1]
        self.assertNotIn('title', vm.sections(body))
        self.assertEqual(vm.compare(vm.sections(body), vm.sections(XML_COPY)), ([], [], []))


class Header(unittest.TestCase):

    def test_the_congress_and_number_printed_at_the_top(self):
        self.assertEqual(vm.header_measure(PLAIN_COPY, TODAY).measure_id, '119-hr-4405')

    def test_an_enrolled_bill_spells_its_congress(self):
        enrolled = ('One Hundred Nineteenth Congress of the United States of America\n'
                    'AT THE FIRST SESSION\nH.R.4405\nAn Act\nTo require.\n')
        self.assertEqual(vm.header_measure(enrolled, TODAY).measure_id, '119-hr-4405')
        self.assertEqual(vm._congress_in_words('Twenty-First'), 121)

    def test_a_number_without_a_congress_is_not_a_header(self):
        self.assertIsNone(vm.header_measure('H. R. 4405\nSEC. 1. A.\nText.', TODAY))
        self.assertIsNone(vm.header_measure('SEC. 1. A.\nText.', TODAY))


def fetched(version, text, date):
    return fetch_text.Fetched(text, {
        'measure_id': '119-hr-4405', 'text_version_id': '119-hr-4405-' + version,
        'citation': 'H.R. 4405', 'version': version, 'version_name': version.upper(),
        'version_date': date, 'title': 'Epstein Files Transparency Act',
        'format': 'bill_dtd_xml', 'source_id': 'BILLS-119hr4405' + version})


class FakeLibrary(object):
    """Official versions from a table, with no network."""

    def __init__(self, listed, stored=(), plain=None, down=False):
        self.listed = listed            # {text_version_id: Fetched}
        self._stored = list(stored)
        self.plain = plain or {}        # {source_id: text}
        self.down = down
        self.plain_asked = []

    def versions_of(self, wanted):
        if self.down:
            raise fetch_text.Unavailable('Congress.gov is not answering.', 'congress.gov')
        return [k for k in self.listed if k.startswith(wanted.measure_id)]

    def official(self, text_version_id):
        f = self.listed[text_version_id]
        return f, vm.sections(f.text)

    def plain_text(self, f):
        self.plain_asked.append(f.source['source_id'])
        text = self.plain.get(f.source['source_id'])
        return vm.sections(text) if text else None

    def stored(self):
        return list(self._stored)


class Matching(unittest.TestCase):

    def test_versions_with_the_same_words_open_the_enrolled_one_and_name_the_rest(self):
        lib = FakeLibrary({'119-hr-4405-ih': fetched('ih', XML_COPY, '2025-07-15'),
                           '119-hr-4405-eh': fetched('eh', XML_COPY, '2025-11-18'),
                           '119-hr-4405-enr': fetched('enr', XML_COPY, None)})
        got = vm.match(PLAIN_COPY, lib, TODAY)
        self.assertEqual(got.outcome, vm.SAME)
        self.assertEqual(got.version['text_version_id'], '119-hr-4405-enr')
        self.assertEqual([v['version'] for v in got.also], ['eh', 'ih'])
        self.assertEqual(got.fetched.text, XML_COPY)

    def test_a_changed_word_names_the_closest_version_and_the_section(self):
        older = XML_COPY.replace('Not later than 30 days', 'Not later than 90 days')
        lib = FakeLibrary({'119-hr-4405-ih': fetched('ih', older, '2025-07-15'),
                           '119-hr-4405-eh': fetched('eh', XML_COPY, '2025-11-18')})
        mine = PLAIN_COPY.replace('Within 15 days', 'Within 45 days')
        got = vm.match(mine, lib, TODAY)
        self.assertEqual(got.outcome, vm.DIFFERS)
        self.assertEqual(got.version['version'], 'eh')
        self.assertEqual(got.describe()['differ'], ['section 3'])
        self.assertEqual((got.matching, got.sections), (4, 5))
        self.assertIsNone(got.fetched)

    def test_the_plain_text_file_is_compared_when_the_xml_differs(self):
        # GPO's two files of H.R. 1 as enrolled differ in a formula and a
        # table (November 30, 2026); matching either file is a match.
        xml_says = XML_COPY.replace('submit a report', 'submit a report (table A B)')
        lib = FakeLibrary({'119-hr-4405-eh': fetched('eh', xml_says, '2025-11-18')},
                          plain={'BILLS-119hr4405eh': PLAIN_COPY})
        self.assertEqual(vm.match(PLAIN_COPY, lib, TODAY).outcome, vm.SAME)

    def test_a_text_with_no_header_is_compared_with_every_stored_version(self):
        lib = FakeLibrary({'119-hr-4405-eh': fetched('eh', XML_COPY, '2025-11-18')},
                          stored=['119-hr-4405-eh'])
        body = 'Be it enacted' + PLAIN_COPY.split('Be it enacted', 1)[1]
        self.assertEqual(vm.match(body, lib, TODAY).outcome, vm.SAME)

    def test_an_unrelated_draft_matches_nothing_and_fetches_no_plain_text(self):
        lib = FakeLibrary({'119-hr-4405-eh': fetched('eh', XML_COPY, '2025-11-18')},
                          stored=['119-hr-4405-eh'])
        got = vm.match('SEC. 1. BANANAS.\nThe Secretary shall count bananas.\n', lib, TODAY)
        self.assertEqual(got.outcome, vm.NONE)
        self.assertEqual(lib.plain_asked, [])

    def test_services_down_with_a_header_is_unchecked_not_a_guess(self):
        got = vm.match(PLAIN_COPY, FakeLibrary({}, down=True), TODAY)
        self.assertEqual(got.outcome, vm.UNCHECKED)
        self.assertIn('not answering', got.reason)


class FoundOnTheWay(unittest.TestCase):
    """Two errors the comparison of GPO's two files found, November 30, 2026."""

    def test_a_wrapped_line_beginning_section_is_not_a_section(self):
        # S. 5653 as introduced, plain text: "...issued under\nsection 6.\n" and
        # "...in\nsection 3809.5 of title 43" each opened a false section.
        text = ('SEC. 2201. ACCELERATING CLAIMS.\n(a) In general.--Under regulations issued '
                'under\nsection 6.\n(b) Terms.--As defined in\nsection 3809.5 of title 43.\n'
                'SEC. 2202. NEXT.\nText.\n')
        paths = [u['path'].split('/')[0] for u in intake.section_tree(text)]
        self.assertEqual(sorted(set(paths)), ['sec2201', 'sec2202'])

    def test_a_fraction_keeps_its_whole_number_apart(self):
        # H.R. 1 as enrolled, section 50102: "12<fraction>1/2</fraction> percent"
        # was rendered "121/2 percent".
        xml = (b'<bill><legis-body><section><enum>1.</enum><text>not less than '
               b'12<fraction>1/2</fraction> percent, and <fraction>1/4</fraction> mile'
               b'</text></section></legis-body></bill>')
        self.assertIn('not less than 12 1/2 percent, and 1/4 mile', bill_xml.render(xml))


if __name__ == '__main__':
    unittest.main()
