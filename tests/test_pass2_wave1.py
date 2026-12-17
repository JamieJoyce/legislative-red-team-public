"""Pass 2 of wave 1, and the defect that nine agents found by reading and no check caught.

The resolver's worked examples are generated rather than committed, because a committed copy
would embed the sources' own words and source files are never edited (repository rule 6). Nothing
in the folder assembly generated them, so every pass 2 agent in the pilot and in this wave judged
its links with the examples' records and pattern entries missing.

The cost was measured rather than guessed: three bundles were judged again with the examples
present. Eight verdicts of 206 changed, seven of them from rejected to confirmed, and every one
of the pass's three rejected cue links flipped. That direction is why the run without the
examples remains the result: it is the stricter one, and the brief's own prose asks for
strictness on cue links.

These tests hold that result, and hold the three things that would quietly undo it.
"""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import json
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PASS2 = os.path.join(ROOT, 'knowledge-index', 'merge', 'wave1', 'pass2')
BUNDLES = ['a-definitions', 'b-process', 'c-mechanics', 'd-response',
           'e-delegation', 'f-symbolic', 'g-conflict', 'h-small']
# The three cue links the pass rejected, and what each became once the examples were present.
CUE_REJECTIONS = {
    ('LUCELEGIPR22p20-051', 'conference-rewrites'): 'confirmed',
    ('LUCELEGIPR22p3-036', 'title-or-heading-at-odds-with-the-text'): 'confirmed',
    ('SEIDASSELMFLp6-023', 'tollgate-provision'): 'confirmed',
}


def load(folder, names):
    out = {}
    for name in names:
        path = os.path.join(PASS2, folder, name + '.jsonl')
        if not os.path.exists(path):
            continue
        with open(path, encoding='utf-8') as handle:
            for line in handle:
                if line.strip():
                    v = json.loads(line)
                    out[(v['record_id'], v['pattern_id'])] = v
    return out


class TheResultIsTheRunWithoutTheExamples(unittest.TestCase):
    def setUp(self):
        self.first = load('verdicts', BUNDLES)

    def test_every_link_has_exactly_one_verdict(self):
        self.assertEqual(len(self.first), 602)

    def test_the_combined_file_is_the_eight_task_files(self):
        with open(os.path.join(PASS2, 'verdicts.jsonl'), encoding='utf-8') as handle:
            joined = [json.loads(l) for l in handle if l.strip()]
        self.assertEqual(len(joined), 602)
        self.assertEqual({(v['record_id'], v['pattern_id']) for v in joined}, set(self.first))

    def test_every_rejection_carries_what_keeps_its_record(self):
        """A rejection without a mechanism or a cue destination loses the record, which rule 4 of
        the brief promises cannot happen."""
        for key, v in self.first.items():
            if v['verdict'] == 'rejected':
                self.assertTrue(v['mechanism'].strip() or v['cue_instead'].strip(), key)

    def test_the_second_half_device_carries_most_of_the_novel_pool(self):
        """72 of the 105 phrases come from confirmed links. The schema still describes the field
        as belonging to rejections only, which is why this is held here."""
        phrases = [v for v in self.first.values() if v['mechanism'].strip()]
        confirmed = [v for v in phrases if v['verdict'] == 'confirmed']
        self.assertGreater(len(confirmed), len(phrases) - len(confirmed))

    def test_a_cue_rejection_names_where_the_cue_does_belong(self):
        for key, v in self.first.items():
            if v['verdict'] == 'rejected' and v['cue_instead'].strip():
                self.assertIn(v['cue_instead'],
                              ['whole-bill', 'other-group'] + [k[1] for k in self.first], key)


class TheBlindRunIsKeptAndAgrees(unittest.TestCase):
    def test_the_blind_run_covers_every_link(self):
        self.assertEqual(len(load('blind', ['blind-' + b for b in BUNDLES])), 602)

    def test_the_two_runs_differ_on_about_four_percent(self):
        first = load('verdicts', BUNDLES)
        blind = load('blind', ['blind-' + b for b in BUNDLES])
        differ = [k for k in first if k in blind and first[k]['verdict'] != blind[k]['verdict']]
        self.assertLessEqual(len(differ), 40, 'worse than the run this result rests on')
        self.assertGreater(len(differ), 0, 'two identical runs would mean they were not blind')


class WhatTheMissingExamplesCost(unittest.TestCase):
    """Kept as evidence, because the question of whether to ship the examples as they stand is
    open and should be decided on measurement rather than on unease."""

    def setUp(self):
        self.first = load('verdicts', BUNDLES)
        self.fixed = load('with-examples', ['fixed-' + b for b in
                                            ('g-conflict', 'b-process', 'f-symbolic')])

    def test_the_re_judged_bundles_are_kept(self):
        self.assertEqual(len(self.fixed), 206)

    def test_the_change_is_small_and_mostly_one_way(self):
        changed = [k for k in self.fixed if k in self.first
                   and self.fixed[k]['verdict'] != self.first[k]['verdict']]
        self.assertLessEqual(len(changed), 20)
        to_confirmed = [k for k in changed if self.fixed[k]['verdict'] == 'confirmed']
        self.assertGreater(len(to_confirmed), len(changed) - len(to_confirmed),
                           'the measured direction was toward confirming')

    def test_every_rejected_cue_link_flipped_when_the_examples_were_present(self):
        """Three of three. This is the finding that decided which run is the result."""
        rejected_cues = [k for k, v in self.first.items()
                         if v['verdict'] == 'rejected' and v['cue_instead'].strip()]
        self.assertEqual(sorted(rejected_cues), sorted(CUE_REJECTIONS))
        for key, became in CUE_REJECTIONS.items():
            self.assertIn(key, self.fixed, key)
            self.assertEqual(self.fixed[key]['verdict'], became, key)

    def test_the_readme_says_why_the_stricter_run_is_the_result(self):
        with open(os.path.join(PASS2, 'README.md'), encoding='utf-8') as handle:
            text = handle.read()
        self.assertIn('It is the stricter run', text)
        self.assertIn('11 of 13', text)


if __name__ == '__main__':
    unittest.main()
