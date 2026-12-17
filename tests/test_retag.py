"""The re-tag of wave 1, and what it measured. Decision D48 and the brief corrections.

Pass 1 of wave 1 failed two of its five spot-check limits. The project lead answered the question
that carried two thirds of the failure, the brief was corrected, thirteen worked examples were
added, and all 1,082 records were tagged again. Both runs are kept, which is what makes this a
controlled comparison rather than a replacement.

These tests hold the result so it cannot quietly stop being true, and so that a later wave cannot
read the second run's numbers as if the first had never happened:

  pass1/   the first run, on the brief before D48: pattern_evidence 12 percent, patterns 17
  retag/   the second run, on the corrected brief: both inside their limits

They also hold the two things about the method that a reader could otherwise get wrong: the
samples are different draws, and the cross-model diagnostic was run with an instruction the first
one did not have, so its two figures are not like for like.
"""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import json
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, 'knowledge-index', 'tools')
sys.path.insert(0, TOOLS)
import check_tags  # noqa: E402

WAVE = os.path.join(ROOT, 'knowledge-index', 'merge', 'wave1')
PASS1 = os.path.join(WAVE, 'pass1')
RETAG = os.path.join(WAVE, 'retag', 'pass1')
BATCHES = ['wave1-rest-%03d.jsonl' % i for i in range(1, 15)]


def tags(folder, names=None):
    out = {}
    for name in (names or BATCHES):
        with open(os.path.join(folder, name), encoding='utf-8') as handle:
            for line in handle:
                if line.strip():
                    t = json.loads(line)
                    out[t['record_id']] = t
    return out


PILOT_TAGGED = ['knowledge-index/merge/pilot/round8/pilot-loophole-001.jsonl',
                'knowledge-index/merge/pilot/round4/pilot-redflag-001.jsonl']
_BATCHES_CACHE = []


def rebuilt_batch(n):
    """Batch n of wave 1, rebuilt from the committed index exactly as the run built it."""
    if not _BATCHES_CACHE:
        import merge_worklist
        skip = merge_worklist.tagged_ids(','.join(os.path.join(ROOT, p) for p in PILOT_TAGGED))
        flags, sizing = merge_worklist.flags(), merge_worklist.sizing()
        views = [merge_worklist.view(r, flags, sizing) for r in merge_worklist.records()
                 if r['type'] in merge_worklist.WAVES[1] and r['record_id'] not in skip]
        size = merge_worklist.BATCH
        _BATCHES_CACHE.extend(views[i:i + size] for i in range(0, len(views), size))
    return _BATCHES_CACHE[n - 1]


def compare(folder, second):
    """Run the project's own comparison tool and parse the figures it prints."""
    first = ','.join(os.path.join(folder, n) for n in BATCHES)
    out = subprocess.run([sys.executable, os.path.join(TOOLS, 'compare_tags.py'),
                          first, os.path.join(folder, second)],
                         capture_output=True, check=True).stdout.decode('utf-8')
    figures = {}
    for line in out.split('\n'):
        line = line.strip()
        for role in ('pattern_evidence', 'cue', 'statement_of_law', 'technique'):
            if line.startswith(role + ' ') and 'differs on' in line:
                figures[role] = int(line.split('differs on')[1].split('(')[0])
        if line.startswith('patterns disagree:'):
            figures['patterns'] = int(line.split(':')[1].split('(')[0])
        if line.startswith('level differs'):
            figures['level'] = int(line.split(':')[1])
        if line.endswith('records compared'):
            figures['n'] = int(line.split()[0])
    return figures


class BothRunsAreKept(unittest.TestCase):
    """A controlled comparison needs both results. Deleting the failed run would leave the
    corrected brief looking like it had always worked."""

    def test_the_first_run_is_still_here(self):
        for name in BATCHES + ['check.jsonl', 'diagnostic-sonnet.jsonl', 'check.sample.json']:
            self.assertTrue(os.path.exists(os.path.join(PASS1, name)), name)

    def test_the_second_run_is_here(self):
        for name in BATCHES + ['check.jsonl', 'diagnostic-sonnet.jsonl', 'check.sample.json']:
            self.assertTrue(os.path.exists(os.path.join(RETAG, name)), name)

    def test_both_runs_cover_every_wave_1_record_the_pilot_did_not(self):
        self.assertEqual(len(tags(PASS1)), 1082)
        self.assertEqual(len(tags(RETAG)), 1082)
        self.assertEqual(set(tags(PASS1)), set(tags(RETAG)))

    def test_every_file_of_the_second_run_is_valid(self):
        """Checked against batches rebuilt here from the committed index, not against the
        scratch copies in build/, so this holds on a clean checkout and also proves the tags
        still line up with the records they were written from."""
        ids = check_tags.pattern_ids()
        for i, name in enumerate(BATCHES, 1):
            batch = rebuilt_batch(i)
            with open(os.path.join(RETAG, name), encoding='utf-8') as handle:
                lines = [l for l in handle.read().split('\n') if l.strip()]
            self.assertEqual(check_tags.check(batch, lines, ids), [], name)

    def test_the_batches_rebuild_to_the_same_records_in_the_same_order(self):
        """Both runs tagged the same work. If the index moved under them, this is where it shows."""
        for i, name in enumerate(BATCHES, 1):
            ids = [r['record_id'] for r in rebuilt_batch(i)]
            for folder in (PASS1, RETAG):
                with open(os.path.join(folder, name), encoding='utf-8') as handle:
                    got = [json.loads(l)['record_id'] for l in handle if l.strip()]
                self.assertEqual(got, ids, '%s %s' % (folder, name))


# What the first run measured, at the time it measured it. These are the numbers in
# ../README.md and in decision D55, and they cannot be recomputed today: see below.
PASS1_RECORDED = {'n': 150, 'pattern_evidence': 18, 'patterns': 25, 'cue': 4,
                  'statement_of_law': 6, 'technique': 9, 'level': 5}


class TheFirstRunsFigureCannotBeRecomputed(unittest.TestCase):
    """A trap worth a test of its own.

    `compare_tags.py` leaves the tagger's worked examples out of the comparison, because both
    taggings were shown their answers. Thirteen of the eighteen records the first run disagreed
    on were then made worked examples, which is what pass 1 of the plan says to do with them. So
    running the comparison again today drops those thirteen and reports a far smaller figure for
    a run that has not changed.

    The recorded figure stays the true one for that run. Anyone re-running the tool and finding a
    better number has measured the example list, not the tagging.
    """

    def setUp(self):
        self.now = compare(PASS1, 'check.jsonl')

    def test_recomputing_today_compares_fewer_records(self):
        self.assertLess(self.now['n'], PASS1_RECORDED['n'])

    def test_the_missing_records_are_exactly_the_ones_that_became_examples(self):
        with open(os.path.join(ROOT, 'knowledge-index', 'agents', 'tagger', 'examples',
                               'input.json'), encoding='utf-8') as handle:
            examples = {r['record_id'] for r in json.load(handle)}
        with open(os.path.join(PASS1, 'check.sample.json'), encoding='utf-8') as handle:
            drawn = {r['record_id'] for r in json.load(handle)}
        self.assertEqual(self.now['n'], len(drawn) - len(drawn & examples))
        self.assertEqual(len(drawn & examples), 13)

    def test_recomputing_flatters_the_run_that_failed(self):
        """Which is why the recorded figure, and not a fresh run of the tool, is what D55 and the
        first run's README report."""
        self.assertLess(self.now['pattern_evidence'], PASS1_RECORDED['pattern_evidence'])

    def test_the_recorded_figures_failed_two_limits(self):
        self.assertGreater(PASS1_RECORDED['pattern_evidence'], 15)   # 10 percent of 150
        self.assertGreater(PASS1_RECORDED['patterns'], 22)           # 15 percent of 150


class TheSecondRunPasses(unittest.TestCase):
    def setUp(self):
        self.f = compare(RETAG, 'check.jsonl')

    def test_the_sample_was_150_records(self):
        self.assertEqual(self.f['n'], 150)

    def test_every_gated_role_is_inside_its_limit(self):
        for role in ('pattern_evidence', 'cue', 'statement_of_law', 'technique'):
            self.assertLessEqual(self.f[role], 15, role)

    def test_pattern_evidence_improved_by_more_than_half(self):
        """12 percent to 4, against the figure the first run recorded at the time."""
        self.assertLessEqual(self.f['pattern_evidence'], 8)
        self.assertLess(self.f['pattern_evidence'], PASS1_RECORDED['pattern_evidence'] / 2)

    def test_the_pattern_match_is_inside_its_limit(self):
        self.assertLessEqual(self.f['patterns'], 22)

    def test_level_disagreement_went_up_and_is_recorded_rather_than_hidden(self):
        """The cost of pushing a failure outside a bill's wording into a two-value field. The
        agents predicted it before it was measured, and it is in the README as a cost."""
        self.assertGreater(self.f['level'], PASS1_RECORDED['level'])


class WhatTheSecondRunChangedAcrossTheWholeWave(unittest.TestCase):
    """Measured on all 1,082 records, not on a sample, because both runs covered all of them."""

    def setUp(self):
        self.old = tags(PASS1)
        self.new = tags(RETAG)

    def role(self, d, name):
        return {i for i, t in d.items() if name in t['roles']}

    def test_the_widened_test_added_evidence_and_still_refused_some(self):
        old, new = self.role(self.old, 'pattern_evidence'), self.role(self.new, 'pattern_evidence')
        self.assertGreater(len(new - old), 50, 'D48 should add evidence records')
        self.assertTrue(new ^ old)
        self.assertTrue(old - new, 'a test that only ever adds has stopped refusing anything')

    def test_the_novel_pool_grew(self):
        """Which is why pass 3 cannot run as a single task and needs its pool partitioned."""
        def novel(d):
            return {i for i, t in d.items() if t['novel_mechanism'].strip()}
        self.assertGreater(len(novel(self.new)), len(novel(self.old)))

    def test_the_level_gap_is_counted_and_not_guessed_at(self):
        """The brief asks for the words so the size of the gap is a number someone can act on."""
        said = [t for t in self.new.values() if 'Level: neither fits' in t['note']]
        self.assertGreater(len(said), 100)
        for t in said:
            self.assertIn('pattern_evidence', t['roles'], t['record_id'])


class TheMethodIsRecordedHonestly(unittest.TestCase):
    """Two things a later reader could get wrong, held here rather than only in prose."""

    def test_the_two_samples_are_different_draws(self):
        """So the two runs' figures are two measurements of one wave, not one measurement twice."""
        def drawn(folder):
            with open(os.path.join(folder, 'check.sample.json'), encoding='utf-8') as handle:
                return {r['record_id'] for r in json.load(handle)}
        first, second = drawn(PASS1), drawn(RETAG)
        self.assertEqual(len(first), 150)
        self.assertEqual(len(second), 150)
        self.assertNotEqual(first, second)

    def test_no_worked_example_was_drawn_into_the_second_sample(self):
        """Held for the second run only. The first run's sample was drawn when the thirteen
        records it went on to disagree about were not yet examples, and making them examples is
        what the plan says to do with them."""
        with open(os.path.join(ROOT, 'knowledge-index', 'agents', 'tagger', 'examples',
                               'input.json'), encoding='utf-8') as handle:
            examples = {r['record_id'] for r in json.load(handle)}
        with open(os.path.join(RETAG, 'check.sample.json'), encoding='utf-8') as handle:
            drawn = {r['record_id'] for r in json.load(handle)}
        self.assertEqual(drawn & examples, set())
        self.assertEqual(len(drawn), 150)

    def test_the_wave_readme_says_the_diagnostic_is_not_like_for_like(self):
        """The second diagnostic's agents were told to read every plain description, which the
        first one's were not. Comparing the two figures without that caveat would be wrong."""
        with open(os.path.join(WAVE, 'retag', 'README.md'), encoding='utf-8') as handle:
            text = handle.read()
        self.assertIn('not like for like', text)


if __name__ == '__main__':
    unittest.main()
