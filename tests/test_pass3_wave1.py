"""Pass 3 of wave 1: the proposals, and the things that would quietly spoil them.

Nothing this pass produces enters the library. It ends with a list the project lead approves,
and these tests hold the four facts about that list which nothing else would catch.
"""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'knowledge-index', 'tools'))
import pass3_reconcile  # noqa: E402

PASS3 = os.path.join(ROOT, 'knowledge-index', 'merge', 'wave1', 'pass3')
# Patterns that exist only inside the clusterer's worked example. Three wave 1 proposals file
# records under them, so the library build must create them or those records are lost.
EXAMPLE_ONLY = {'borrowed-text-unfitted-to-its-new-setting',
                'duty-that-cannot-be-performed-as-written',
                'misplaced-modifier-changes-the-rule'}


def result():
    with open(os.path.join(PASS3, 'candidate-patterns.json'), encoding='utf-8') as handle:
        return json.load(handle)


class TheListTheProjectLeadApproves(unittest.TestCase):
    def setUp(self):
        self.r = result()

    def test_nothing_was_lost_between_the_buckets_and_the_list(self):
        c = self.r['counts']
        self.assertEqual(c['proposals_before_reconciling'], 279)
        self.assertEqual(len(self.r['proposals']), c['after'])
        self.assertEqual(c['after'] + sum(len(p.get('merged_with', [])) for p in self.r['proposals']),
                         c['proposals_before_reconciling'])

    def test_every_pool_record_is_still_accounted_for(self):
        """523 records went in. A record in no proposal is a record the library loses."""
        with open(os.path.join(PASS3, 'stage-a', 'pool.json'), encoding='utf-8') as handle:
            pool = {r['record_id'] for r in json.load(handle)['records']}
        got = {r for p in self.r['proposals'] for r in p['record_ids']}
        self.assertEqual(got, pool)

    def test_the_counts_are_what_the_readme_says(self):
        c = self.r['counts']
        self.assertEqual(c['new_patterns'], 202)
        self.assertEqual(c['additions_to_library_patterns'], 69)
        self.assertEqual(c['no_pattern'], 6)


class ThePatternsThatMustBeCreated(unittest.TestCase):
    """Three proposals file records under a pattern that is in no library, only in a worked
    example. Eight records sit on it, four of them the example records that should never have
    been in the pool. If the library build forgets, they disappear."""

    def test_each_one_carries_the_warning(self):
        flagged = [p for p in result()['proposals'] if p.get('pattern_id') in EXAMPLE_ONLY]
        self.assertEqual(len(flagged), 3)
        for p in flagged:
            self.assertIn('not in the library', p.get('warning', ''), p['address'])

    def test_the_eight_records_are_named_somewhere_a_reader_will_look(self):
        with open(os.path.join(PASS3, 'README.md'), encoding='utf-8') as handle:
            text = handle.read()
        for pid in EXAMPLE_ONLY:
            self.assertIn(pid, text, pid)

    def test_none_of_the_three_is_in_the_library(self):
        with open(os.path.join(ROOT, 'knowledge-index', 'existing_patterns.json'),
                  encoding='utf-8') as handle:
            have = {p['id'] for p in json.load(handle)['patterns']}
        self.assertEqual(EXAMPLE_ONLY & have, set())


class BothReconciliationsAreKeptAndValid(unittest.TestCase):
    def task(self):
        return pass3_reconcile.gather(os.path.join(PASS3, 'stage-b'), '/tmp/pass3-test-gather')[0]

    def test_all_four_runs_are_kept(self):
        for folder, names in (('stage-c', ('reconciled-a.json', 'reconciled-b.json')),
                              ('stage-c-first-run', ('reconciled-a.json', 'reconciled-b.json'))):
            for name in names:
                self.assertTrue(os.path.exists(os.path.join(PASS3, folder, name)),
                                '%s/%s' % (folder, name))

    def test_every_run_accounts_for_every_proposal(self):
        task = self.task()
        for folder in ('stage-c', 'stage-c-first-run'):
            for name in ('reconciled-a.json', 'reconciled-b.json'):
                with open(os.path.join(PASS3, folder, name), encoding='utf-8') as handle:
                    self.assertEqual(pass3_reconcile.check_decisions(json.load(handle), task), [],
                                     '%s/%s' % (folder, name))

    def test_the_two_corrected_runs_made_the_same_merges(self):
        """Which is the evidence that the re-run on the corrected task was worth making."""
        def merges(name):
            with open(os.path.join(PASS3, 'stage-c', name), encoding='utf-8') as handle:
                return {tuple(sorted([m['keep']] + list(m['with'])))
                        for m in json.load(handle)['merges']}
        self.assertEqual(merges('reconciled-a.json'), merges('reconciled-b.json'))
        self.assertEqual(len(merges('reconciled-a.json')), 2)

    def test_the_corrected_runs_declined_a_merge_the_defective_ones_made(self):
        """With pattern_id present both runs could see a third bucket filing self waiver
        material under the library's waiver-authority, and both kept the pair apart."""
        def merges(folder, name):
            with open(os.path.join(PASS3, folder, name), encoding='utf-8') as handle:
                return {tuple(sorted([m['keep']] + list(m['with'])))
                        for m in json.load(handle)['merges']}
        pair = ('delay-attendance-and-blocking-the-vote/20',
                'enactment-steps-and-the-text-that-counts/7')
        self.assertIn(pair, merges('stage-c-first-run', 'reconciled-a.json'))
        self.assertIn(pair, merges('stage-c-first-run', 'reconciled-b.json'))
        self.assertNotIn(pair, merges('stage-c', 'reconciled-a.json'))
        self.assertNotIn(pair, merges('stage-c', 'reconciled-b.json'))


class TheCheckerIsStrictWhereItMatters(unittest.TestCase):
    def test_a_lost_proposal_is_refused(self):
        task = pass3_reconcile.gather(os.path.join(PASS3, 'stage-b'), '/tmp/pass3-test-gather2')[0]
        with open(os.path.join(PASS3, 'stage-c', 'reconciled-a.json'), encoding='utf-8') as handle:
            d = json.load(handle)
        d['kept'] = d['kept'][1:]
        self.assertTrue(any('neither kept nor merged' in p
                            for p in pass3_reconcile.check_decisions(d, task)))

    def test_a_proposal_both_merged_away_and_kept_is_refused(self):
        task = pass3_reconcile.gather(os.path.join(PASS3, 'stage-b'), '/tmp/pass3-test-gather3')[0]
        with open(os.path.join(PASS3, 'stage-c', 'reconciled-a.json'), encoding='utf-8') as handle:
            d = json.load(handle)
        d['kept'] = d['kept'] + [d['merges'][0]['with'][0]]
        self.assertTrue(pass3_reconcile.check_decisions(d, task))

    def test_a_merge_survivor_also_listed_as_kept_is_accepted(self):
        """Unambiguous, and loses nothing. One reconciler wrote it that way and refusing the
        whole reconciliation over it would be brittle."""
        task = pass3_reconcile.gather(os.path.join(PASS3, 'stage-b'), '/tmp/pass3-test-gather4')[0]
        with open(os.path.join(PASS3, 'stage-c', 'reconciled-a.json'), encoding='utf-8') as handle:
            d = json.load(handle)
        d['kept'] = d['kept'] + [d['merges'][0]['keep']]
        self.assertEqual(pass3_reconcile.check_decisions(d, task), [])


if __name__ == '__main__':
    unittest.main()
