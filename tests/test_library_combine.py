"""A pattern merged twice keeps both merges.

A wave merges whatever records reach it, so a pattern already merged by an earlier run can be
merged again from different records. Wave 1 and the pilot share 28 patterns that way.

`build_library.py` used to keep the last entry it read and drop the earlier one without a word.
It never bit, because the pilot's three files are disjoint, and adding wave 1 would have dropped
165 items. A pass 4 agent found it by noticing that its own worked example merged a pattern its
live task also merged.

These tests hold the combining, and hold the one thing combining cannot do.
"""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'knowledge-index', 'tools'))
import build_library  # noqa: E402

IDX = os.path.join(ROOT, 'knowledge-index')
LISTS = ('sources', 'cases', 'added_cues', 'added_checks', 'fixes', 'tradeoffs', 'law',
         'findings', 'drafting_notes')


def entries_by_pattern():
    out = {}
    for rel in build_library.MERGED:
        path = os.path.join(IDX, rel)
        if not os.path.exists(path):
            continue
        with open(path, encoding='utf-8') as handle:
            for line in handle:
                if line.strip():
                    e = json.loads(line)
                    out.setdefault(e['pattern_id'], []).append(e)
    return out


def library():
    with open(os.path.join(IDX, 'pattern-library.json'), encoding='utf-8') as handle:
        return json.load(handle)


class APatternMergedTwiceKeepsBoth(unittest.TestCase):
    def setUp(self):
        self.by_id = entries_by_pattern()
        self.twice = {k: v for k, v in self.by_id.items() if len(v) > 1}
        self.lib = {p['id']: p for p in library()['patterns']}

    def test_the_pilot_and_wave_1_really_do_overlap(self):
        """If this ever drops to zero the tests below stop testing anything."""
        self.assertEqual(len(self.twice), 28)

    def test_every_item_of_every_merge_survives(self):
        for pid, entries in self.twice.items():
            for field in LISTS:
                for e in entries:
                    for item in e.get(field) or []:
                        self.assertIn(item, self.lib[pid][field],
                                      '%s lost an item of %s' % (pid, field))

    def test_the_overwrite_would_have_lost_a_measurable_amount(self):
        """165 items, so this is not a theoretical tidy-up."""
        lost = 0
        for pid, entries in self.twice.items():
            for e in entries[:-1]:
                lost += sum(len(e.get(f) or []) for f in LISTS)
        self.assertGreater(lost, 100)

    def test_an_identical_item_is_kept_once(self):
        for pid in self.twice:
            for field in LISTS:
                items = self.lib[pid][field]
                keys = [json.dumps(i, sort_keys=True, ensure_ascii=False) for i in items]
                self.assertEqual(len(keys), len(set(keys)), '%s %s' % (pid, field))

    def test_the_build_records_how_many_were_merged_twice(self):
        self.assertEqual(library()['built_from']['merged_more_than_once'], 28)


class TheOneFieldThatCannotBeCombined(unittest.TestCase):
    """Two runs cannot both be right about which section a reader meets a pattern in, so a
    disagreement is refused rather than settled by the order the files load."""

    def test_the_two_runs_agree_on_level_for_every_shared_pattern(self):
        for pid, entries in entries_by_pattern().items():
            if len(entries) > 1:
                self.assertEqual(len({e['level'] for e in entries}), 1, pid)

    def test_a_disagreement_would_stop_the_build(self):
        a = {'pattern_id': 'x', 'level': 'text', 'note': ''}
        b = {'pattern_id': 'x', 'level': 'bigger_picture', 'note': ''}
        for field in LISTS:
            a[field] = []
            b[field] = []
        with self.assertRaises(SystemExit):
            build_library.combine([a, b])

    def test_agreement_does_not_stop_it(self):
        a = {'pattern_id': 'x', 'level': 'text', 'note': 'one.'}
        b = {'pattern_id': 'x', 'level': 'text', 'note': 'two.'}
        for field in LISTS:
            a[field] = []
            b[field] = []
        out = build_library.combine([a, b])
        self.assertEqual(out['level'], 'text')
        self.assertIn('one.', out['note'])
        self.assertIn('two.', out['note'])


class WhatWave1AddedToTheLibrary(unittest.TestCase):
    def setUp(self):
        self.lib = library()

    def test_the_originals_are_all_still_there(self):
        """A subset now, not the whole. D64 added 202 proposed patterns beside them.

        What must never change is that none of the 331 is lost, so this counts
        the vetted ones rather than the library.
        """
        vetted = [p for p in self.lib['patterns'] if p.get('vetting') == 'project_lead_vetted']
        self.assertEqual(len(vetted), 331)

    def test_far_more_patterns_carry_content_than_before_the_wave(self):
        """The pilot left 32 carrying merged content."""
        self.assertGreater(sum(1 for p in self.lib['patterns'] if p['merged']), 100)

    def test_the_third_level_value_reached_the_library(self):
        levels = {p['level'] for p in self.lib['patterns'] if p.get('level')}
        self.assertIn('around_the_text', levels)

    def test_a_pattern_may_carry_a_drafting_note_and_no_evidence(self):
        """Which the brief says is the usual shape for a pattern a drafting manual bears on."""
        self.assertTrue(any(p.get('drafting_notes') and not p.get('sources')
                            for p in self.lib['patterns']))


if __name__ == '__main__':
    unittest.main()


class AFixOnAnUnaffirmedOldSourceIsNotOffered(unittest.TestCase):
    """Project lead, D87: "when it comes to currency with no more modern item
    affirming or amending, it may be worthwhile omit for JUST that use case."

    Scoped to fixes, deliberately. A fix is advice to a drafter and advice
    implicitly claims it works now. A case is a dated account of what a court
    did and is honest as that. A check is a question. A statement of law is
    already withheld by gate 8 until pass 5 labels it current.
    """

    def setUp(self):
        import json as _json
        with open(os.path.join(ROOT, 'knowledge-index', 'pattern-library.json'),
                  encoding='utf-8') as handle:
            self.lib = _json.load(handle)['patterns']
        self.records = {}
        with open(os.path.join(ROOT, 'knowledge-index', 'records.jsonl'),
                  encoding='utf-8') as handle:
            for line in handle:
                if line.strip():
                    r = _json.loads(line)
                    self.records[r['record_id']] = r

    def test_some_fixes_are_withheld(self):
        withheld = sum(len(p.get('fixes_not_offered') or []) for p in self.lib)
        self.assertGreater(withheld, 0)

    def test_every_withheld_fix_rests_on_a_flagged_record(self):
        for pattern in self.lib:
            for entry in pattern.get('fixes_not_offered') or []:
                record = self.records.get(entry['record_id'])
                self.assertTrue((record.get('currency_flag') or '').strip(),
                                '%s withheld a fix on an unflagged record' % pattern['id'])

    def test_every_withheld_fix_says_why(self):
        for pattern in self.lib:
            for entry in pattern.get('fixes_not_offered') or []:
                self.assertIn('currency flag', entry['why'])
                self.assertIn('pass 5', entry['why'])

    def test_nothing_is_deleted_only_not_offered(self):
        """Working principle 4: no detail is cut."""
        for pattern in self.lib:
            withheld = len(pattern.get('fixes_not_offered') or [])
            if withheld:
                self.assertGreaterEqual(len(pattern.get('fixes') or []), withheld,
                                        '%s lost a fix instead of withholding it'
                                        % pattern['id'])

    def test_a_pattern_whose_every_fix_is_withheld_does_not_offer_fixes(self):
        for pattern in self.lib:
            fixes = pattern.get('fixes') or []
            withheld = pattern.get('fixes_not_offered') or []
            if fixes and len(withheld) == len(fixes):
                self.assertNotIn('fixes', pattern['usable'], pattern['id'])

    def test_a_pattern_with_an_affirmed_fix_still_offers_it(self):
        offering = [p for p in self.lib if 'fixes' in p['usable']]
        self.assertTrue(offering, 'every fix was withheld, which is too broad')

    def test_cases_are_not_withheld_for_being_old(self):
        """A case is a dated account, not a claim about present law (D31)."""
        for pattern in self.lib:
            self.assertNotIn('cases_not_offered', pattern)

    def test_checks_are_not_withheld_either(self):
        self.assertNotIn('added_checks_not_offered', self.lib[0])

    def test_the_original_fix_field_is_untouched(self):
        """The 331 patterns' own `fix` text is the project lead's, with no source
        attached, so there is nothing to check its currency against. This rule
        reaches the fixes the merge added, not their vetted content.
        """
        import json as _json
        with open(os.path.join(ROOT, 'knowledge-index', 'existing_patterns.json'),
                  encoding='utf-8') as handle:
            originals = {p['id']: p for p in _json.load(handle)['patterns']}
        for pattern in self.lib:
            if pattern['id'] in originals:
                self.assertEqual(pattern.get('fix'), originals[pattern['id']].get('fix'),
                                 '%s had its own fix altered' % pattern['id'])
