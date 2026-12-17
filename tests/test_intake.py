"""Intake: normalizing, fingerprinting and the section tree. M1 step 4.

The tree is tested against the four measures in demo/texts/, which hold each
bill's text with its nesting depth already marked. That makes them ground truth
for structure rather than a guess, and it means these tests fail if the parser
drifts away from real bill text rather than away from a fixture someone wrote to
match the parser.
"""
import glob
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))
import intake  # noqa: E402


def measure_text(name):
    """Reconstruct a measure's text from demo/texts/<name>.txt.

    Those files store one block per line as `depth|kind|text`. Stripping the two
    prefix fields gives back the text as a reader would paste it, with the
    quotation marks around inserted language intact. The depth field is the
    bill's real nesting, which is what makes these useful here.
    """
    lines = []
    path = os.path.join(ROOT, 'demo', 'texts', name + '.txt')
    with open(path, encoding='utf-8') as handle:
        for line in handle:
            line = line.rstrip('\n')
            if not line:
                continue
            parts = line.split('|', 2)
            lines.append(parts[2] if len(parts) == 3 else line)
    return '\n'.join(lines)


class Normalizing(unittest.TestCase):
    def test_page_furniture_goes(self):
        raw = 'SECTION 1. SHORT TITLE.\n[[Page 1707]]\n<DOC>\n______\nThis Act may be cited.'
        out = intake.normalize(raw)
        self.assertNotIn('Page 1707', out)
        self.assertNotIn('<DOC>', out)
        self.assertNotIn('______', out)
        self.assertIn('This Act may be cited.', out)

    def test_inline_notes_go(self):
        self.assertEqual(
            intake.normalize('The term <<NOTE: President. >>means a thing.'),
            'The term means a thing.')

    def test_line_numbers_go_but_a_leading_figure_stays(self):
        self.assertEqual(intake.normalize('  12  The agency shall act.'),
                         'The agency shall act.')
        # A paragraph that opens with a figure keeps it: one space is not a
        # line-number gutter.
        self.assertEqual(intake.normalize('30 days after enactment.'),
                         '30 days after enactment.')

    def test_typeset_quotes_and_dashes_fold(self):
        out = intake.normalize('``quoted\u2019\u2019 and \u2014dash\u2014')
        self.assertNotIn('``', out)
        self.assertNotIn('\u2014', out)
        self.assertIn('"quoted"', out)

    def test_blank_lines_are_dropped(self):
        self.assertEqual(intake.normalize('a\n\n\n\nb'), 'a\nb')

    def test_nothing_is_truncated(self):
        # The demo capped text at 60,000 characters and 1,200 blocks. Both are
        # gone, so a long text survives whole.
        raw = '\n'.join('SEC. %d. A HEADING.' % i for i in range(1, 3001))
        out = intake.normalize(raw)
        self.assertEqual(len(out.split('\n')), 3000)
        self.assertEqual(len(intake.section_tree(raw)), 3000)


class Fingerprinting(unittest.TestCase):
    def test_spacing_and_page_furniture_do_not_change_the_hash(self):
        a = 'SECTION 1. SHORT TITLE.\nThis Act may be cited.'
        b = 'SECTION  1.   SHORT TITLE.\n[[Page 3]]\n\n\nThis Act may be cited.  '
        self.assertEqual(intake.fingerprint(a), intake.fingerprint(b))

    def test_a_changed_word_changes_the_hash(self):
        a = 'The agency shall act.'
        b = 'The agency may act.'
        self.assertNotEqual(intake.fingerprint(a), intake.fingerprint(b))

    def test_the_hash_is_stable_across_calls(self):
        text = measure_text('saa')
        self.assertEqual(intake.fingerprint(text), intake.fingerprint(text))


# Demo documents that are not bills or resolutions (D148, the DNC pledge).
NOT_LEGISLATION = ('dncpledge',)

class TheSectionTree(unittest.TestCase):
    def test_the_saa_yields_only_its_own_units(self):
        paths = [u['path'] for u in intake.section_tree(measure_text('saa'))]
        self.assertEqual(
            paths,
            ['preamble', 'sec1', 'sec2', 'sec2/a', 'sec2/b', 'sec3', 'sec3/a', 'sec3/b'])

    def test_quoted_law_is_never_parsed_as_the_bills_own_structure(self):
        """The failure this guards against would misfile findings.

        The Surveillance Accountability Act's section 2(a) quotes a whole new
        section 3119 with its own subsections (a) to (e). If those were parsed as
        units, a finding anchored at sec2/a would be reported against the amended
        law instead of the bill, and the bill's own section 3 would collide with
        the quoted section 3119's numbering.
        """
        for name in ('saa', 'efta', 'gnd', 'granite'):
            for unit in intake.section_tree(measure_text(name)):
                self.assertFalse(unit['path'].startswith('sec3119'), (name, unit['path']))
                self.assertFalse(unit['path'].startswith('sec1979'), (name, unit['path']))

    def test_real_nesting_is_kept_where_the_bill_has_it(self):
        paths = [u['path'] for u in intake.section_tree(measure_text('efta'))]
        for expected in ('sec2/a', 'sec2/a/1', 'sec2/a/9', 'sec2/b', 'sec2/b/1', 'sec2/c'):
            self.assertIn(expected, paths)

    def test_every_measure_opens_with_a_preamble_and_has_a_top_level_unit(self):
        """A bill has sections; a resolution has Whereas clauses. Both are valid.

        The demo's DNC pledge (D148, the first of the two entries with that
        number) is a party document, not a measure of Congress: it has neither,
        and its units come from demo/texts/dncpledge.json. Every bill and
        resolution is still held to this.
        """
        for path in glob.glob(os.path.join(ROOT, 'demo', 'texts', '*.txt')):
            name = os.path.basename(path)[:-4]
            if name in NOT_LEGISLATION:
                continue
            paths = [u['path'] for u in intake.section_tree(measure_text(name))]
            self.assertEqual(paths[0], 'preamble', name)
            tops = [p for p in paths if '/' not in p and p != 'preamble']
            self.assertTrue(tops, '%s has no top-level unit' % name)

    def test_a_resolution_scopes_each_whereas_clause_separately(self):
        """Without its own container, clause two's paragraph (1) would collide
        with clause one's, and two different passages would share a path."""
        paths = [u['path'] for u in intake.section_tree(measure_text('gnd'))]
        self.assertIn('whereas1', paths)
        self.assertIn('whereas2', paths)
        self.assertIn('resolved', paths)
        self.assertNotIn('sec1', paths)
        self.assertIn('whereas1/1', paths)

    def test_headings_are_pulled_off_the_text(self):
        units = {u['path']: u for u in intake.section_tree(measure_text('saa'))}
        self.assertEqual(units['sec1']['heading'], 'SHORT TITLE.')
        self.assertEqual(units['sec2/a']['heading'], 'In General')

    def test_character_spans_point_into_the_normalized_text(self):
        text = measure_text('saa')
        norm = intake.normalize(text)
        for unit in intake.section_tree(text):
            self.assertLessEqual(unit['char_end'], len(norm), unit['path'])
            self.assertLessEqual(unit['char_start'], unit['char_end'], unit['path'])

    def test_paths_are_unique_within_a_measure(self):
        for name in ('saa', 'efta', 'gnd', 'granite'):
            paths = [u['path'] for u in intake.section_tree(measure_text(name))]
            self.assertEqual(len(paths), len(set(paths)), name)


class TheRomanNumeralAmbiguity(unittest.TestCase):
    """(i) is both the ninth letter and the first lower roman numeral.

    Which one it is depends on what is already open, so this is the piece of the
    parser most likely to be wrong, and it cannot be tested on the four demo
    measures because none of them runs a subsection list as far as (i).
    """

    def test_i_after_h_is_the_ninth_subsection(self):
        raw = 'SEC. 1. A HEADING.\n' + '\n'.join(
            '(%s) Text for %s.' % (c, c) for c in 'abcdefghi')
        paths = [u['path'] for u in intake.section_tree(raw)]
        self.assertIn('sec1/h', paths)
        self.assertIn('sec1/i', paths)
        self.assertNotIn('sec1/h/i', paths)

    def test_i_inside_a_subparagraph_is_a_clause(self):
        raw = ('SEC. 1. A HEADING.\n'
               '(a) First.\n'
               '(1) A paragraph.\n'
               '(A) A subparagraph.\n'
               '(i) A clause.\n'
               '(ii) Another clause.\n')
        paths = [u['path'] for u in intake.section_tree(raw)]
        self.assertIn('sec1/a/1/A/i', paths)
        self.assertIn('sec1/a/1/A/ii', paths)

    def test_a_deeper_level_closes_when_its_parent_moves_on(self):
        raw = ('SEC. 1. A HEADING.\n'
               '(a) First.\n'
               '(1) A paragraph.\n'
               '(A) A subparagraph.\n'
               '(b) Second subsection.\n')
        paths = [u['path'] for u in intake.section_tree(raw)]
        self.assertIn('sec1/a/1/A', paths)
        self.assertIn('sec1/b', paths)
        self.assertNotIn('sec1/a/1/A/b', paths)


class WhatBillXmlAndTablesOfContentsLookLike(unittest.TestCase):
    """Two shapes found when the fetcher was built on S. 5653 (roadmap M2 step 4)."""

    def test_a_table_of_contents_does_not_open_sections(self):
        raw = ('SECTION 1. SHORT TITLE; TABLE OF CONTENTS.\n'
               '(a) Short Title.--This Act may be cited as the Test Act.\n'
               '(b) Table of Contents.--The table of contents for this Act is as follows:\n'
               'Sec. 1. Short title; table of contents.\n'
               'Sec. 2. Definitions.\n'
               'SEC. 2. DEFINITIONS.\n'
               'In this Act, the term "agency" means an agency.\n')
        units = intake.section_tree(raw)
        self.assertEqual([u['path'] for u in units], ['sec1', 'sec1/a', 'sec1/b', 'sec2'])
        self.assertIn('Sec. 2. Definitions.', units[2]['text'])

    def test_a_draft_that_writes_sec_in_mixed_case_still_has_sections(self):
        raw = 'Sec. 1. Short title.\nThis Act is the Test Act.\nSec. 2. Definitions.\nWords.\n'
        self.assertEqual([u['path'] for u in intake.section_tree(raw)], ['sec1', 'sec2'])

    def test_a_label_alone_on_its_line_opens_its_unit(self):
        """Bill XML gives a paragraph with no words of its own as "(2)", its
        subparagraph's words on the next line."""
        raw = ('SEC. 1. SAVINGS.\n'
               '(d) Savings clause.--Nothing in this section--\n'
               '(1) affects any authority--\n'
               '(A) to require notice; or\n'
               '(B) to enforce requirements; or\n'
               '(2)\n'
               '(A) precludes any consultation; or\n'
               '(B) affects any authority to require changes.\n')
        paths = [u['path'] for u in intake.section_tree(raw)]
        self.assertEqual(paths, ['sec1', 'sec1/d', 'sec1/d/1', 'sec1/d/1/A', 'sec1/d/1/B',
                                 'sec1/d/2', 'sec1/d/2/A', 'sec1/d/2/B'])
        self.assertEqual(len(paths), len(set(paths)))


if __name__ == '__main__':
    unittest.main()
