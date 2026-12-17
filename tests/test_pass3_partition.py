"""Stage A of pass 3: splitting a novel pool that does not fit one agent's context.

The pass reads the whole pool at once because two records with the same mechanism phrase can be
different failures and two with different phrases can be one. The pilot's pool was 63 records and
fitted. Wave 1's is 455, about 440,000 tokens of full records, so it does not.

The three-stage answer is in docs/m0-merge-plan.md, pass 3, substep 1a. These tests hold the two
properties that make it safe, because nothing else would catch either:

  1. A partition cannot lose a record, duplicate one, invent one, or hand a bucket to the
     clusterer that will not fit. The tool refuses all four rather than writing tasks quietly.
  2. The compact pool an agent reads carries the same records as the full task it replaces, so
     stage A and stage B cannot drift apart.
"""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'knowledge-index', 'tools'))
import pass3_partition  # noqa: E402
import pass3_task  # noqa: E402

RETAG = 'knowledge-index/merge/wave1/retag/pass1'
TAGS = [os.path.join(RETAG, 'wave1-rest-%03d.jsonl' % i) for i in range(1, 15)]


def pool():
    return pass3_partition.found(TAGS, '-')


def partition_of(ids, per=60, unsure=None):
    buckets = []
    ids = list(ids)
    for n, i in enumerate(range(0, len(ids), per), 1):
        buckets.append({'name': 'bucket-%02d' % n, 'why': 'a reason', 'record_ids': ids[i:i + per]})
    return {'buckets': buckets, 'unsure': unsure or []}


class TheCompactPoolCarriesTheSameRecords(unittest.TestCase):
    """Stage A reads a tenth of what stage B reads. If the two were built from different pools,
    stage A could partition records stage B never sees, or miss some it does."""

    def setUp(self):
        self.found = pool()

    def test_the_pool_is_built_by_pass_3s_own_function(self):
        self.assertEqual(self.found, pass3_task.pool(TAGS, None))

    def test_every_pool_record_appears_once_in_the_compact_form(self):
        with tempfile.TemporaryDirectory() as d:
            task, _ = pass3_partition.compact(self.found, d)
        ids = [r['record_id'] for r in task['records']]
        self.assertEqual(sorted(ids), sorted(self.found))
        self.assertEqual(len(ids), len(set(ids)))

    def test_it_carries_the_phrases_and_what_grouping_needs(self):
        with tempfile.TemporaryDirectory() as d:
            task, _ = pass3_partition.compact(self.found, d)
        for r in task['records']:
            self.assertTrue(r['mechanisms'])
            for key in ('title', 'group', 'source_id'):
                self.assertIn(key, r)
        self.assertEqual(len(task['existing_patterns']), 331)
        self.assertEqual(len(task['existing_groups']), 19)

    def test_it_is_far_smaller_than_the_task_it_replaces(self):
        """The whole reason the stage exists. A tenth is the order that matters, not the exact
        figure, so the test holds a margin rather than a number that drifts."""
        with tempfile.TemporaryDirectory() as d:
            _, small = pass3_partition.compact(self.found, os.path.join(d, 'a'))
            pass3_task.build(self.found, os.path.join(d, 'b'))
            big = os.path.join(d, 'b', 'task.json')
            self.assertLess(os.path.getsize(small) * 3, os.path.getsize(big))


class APartitionCannotLoseARecord(unittest.TestCase):
    def setUp(self):
        self.ids = sorted(pool())

    def check(self, part):
        return pass3_partition.check_partition(part, set(self.ids))

    def test_a_whole_partition_passes(self):
        self.assertEqual(self.check(partition_of(self.ids)), [])

    def test_a_missing_record_is_refused(self):
        part = partition_of(self.ids)
        part['buckets'][0]['record_ids'] = part['buckets'][0]['record_ids'][1:]
        self.assertTrue(any('in no bucket' in p for p in self.check(part)))

    def test_a_record_in_two_buckets_is_refused(self):
        part = partition_of(self.ids)
        part['buckets'][1]['record_ids'].append(part['buckets'][0]['record_ids'][0])
        self.assertTrue(any('more than one bucket' in p for p in self.check(part)))

    def test_a_record_that_is_not_in_the_pool_is_refused(self):
        part = partition_of(self.ids)
        part['buckets'][0]['record_ids'].append('NOT-A-RECORD-001')
        self.assertTrue(any('not in the pool' in p for p in self.check(part)))

    def test_a_bucket_too_big_for_one_task_is_refused(self):
        self.assertTrue(any('will not fit' in p for p in self.check(partition_of(self.ids, 200))))

    def test_a_bucket_with_no_reason_is_refused(self):
        part = partition_of(self.ids)
        part['buckets'][0]['why'] = ''
        self.assertTrue(any('no reason' in p for p in self.check(part)))

    def test_two_buckets_may_not_share_a_name(self):
        part = partition_of(self.ids)
        part['buckets'][1]['name'] = part['buckets'][0]['name']
        self.assertTrue(any('share a name' in p for p in self.check(part)))

    def test_unsure_may_not_name_a_record_outside_the_pool(self):
        part = partition_of(self.ids, unsure=[{'record_id': 'NOT-A-RECORD-001',
                                               'bucket': 'bucket-01', 'also_fits': 'bucket-02',
                                               'why': 'x'}])
        self.assertTrue(any('outside the pool' in p for p in self.check(part)))


class TheBucketsAreRealClustererTasks(unittest.TestCase):
    """Stage B runs the existing clusterer unchanged, so a bucket has to be exactly the shape
    that agent already reads."""

    def test_each_bucket_is_built_by_pass_3s_own_builder(self):
        found = pool()
        ids = sorted(found)[:120]
        part = partition_of(ids, 60)
        with tempfile.TemporaryDirectory() as d:
            made = pass3_partition.write_buckets(part, {i: found[i] for i in ids}, d)
            self.assertEqual([n for _, n, _ in made], [60, 60])
            for name, _, _ in made:
                with open(os.path.join(d, name, 'task.json'), encoding='utf-8') as handle:
                    task = json.load(handle)
                for key in ('existing_groups', 'existing_patterns', 'already_proposed', 'records'):
                    self.assertIn(key, task, key)
                self.assertTrue(all('record' in r and 'mechanisms' in r for r in task['records']))

    def test_the_buckets_together_hold_every_pool_record_exactly_once(self):
        found = pool()
        part = partition_of(sorted(found), 70)
        with tempfile.TemporaryDirectory() as d:
            made = pass3_partition.write_buckets(part, found, d)
            seen = []
            for name, _, _ in made:
                with open(os.path.join(d, name, 'task.json'), encoding='utf-8') as handle:
                    seen += [r['record_id'] for r in json.load(handle)['records']]
        self.assertEqual(sorted(seen), sorted(found))


class TwoPartitionsAreComparedOnRecordPairs(unittest.TestCase):
    """The measure the pilot used for the clusterer. Reported, never gating."""

    def test_a_partition_agrees_with_itself_completely(self):
        part = partition_of(sorted(pool()))
        r = pass3_partition.compare(part, part)
        self.assertEqual(r['agreement'], 100.0)
        self.assertEqual(r['together_in_one_only'], 0)

    def test_moving_one_record_shows_up_as_disagreement(self):
        ids = sorted(pool())
        a = partition_of(ids, 60)
        b = json.loads(json.dumps(a))
        moved = b['buckets'][0]['record_ids'].pop()
        b['buckets'][1]['record_ids'].append(moved)
        r = pass3_partition.compare(a, b)
        self.assertLess(r['agreement'], 100.0)
        self.assertGreater(r['together_in_one_only'], 0)

    def test_a_coarser_partition_disagrees_with_a_finer_one(self):
        ids = sorted(pool())[:120]
        r = pass3_partition.compare(partition_of(ids, 120), partition_of(ids, 60))
        self.assertLess(r['agreement'], 100.0)
        self.assertEqual(r['records'], 120)


if __name__ == '__main__':
    unittest.main()


class ThePartitionersWorkedExample(unittest.TestCase):
    """The example teaches a judgment that resists a rule: which records a later reader must see
    together. These tests hold the two things that would make it teach the wrong thing."""

    AGENT = os.path.join(ROOT, 'knowledge-index', 'agents', 'partitioner')

    def setUp(self):
        with open(os.path.join(self.AGENT, 'examples', 'pool.json'), encoding='utf-8') as handle:
            self.pool = json.load(handle)
        with open(os.path.join(self.AGENT, 'examples', 'expected.json'), encoding='utf-8') as h:
            self.expected = json.load(h)

    def test_the_example_partition_passes_the_same_check_a_real_one_does(self):
        ids = {r['record_id'] for r in self.pool['records']}
        self.assertEqual(pass3_partition.check_partition(self.expected, ids), [])

    def test_no_example_record_is_in_the_wave_the_agent_will_partition(self):
        """An agent handed its own answers is measuring nothing. The example is drawn from the
        pilot's pool, which shares no record with any wave's."""
        mine = {r['record_id'] for r in self.pool['records']}
        self.assertEqual(mine & set(pool()), set())

    def test_the_example_shows_the_group_field_being_overruled(self):
        """Rule 4 is the one most likely to be ignored, so the example has to show it: two
        records with the same mechanism phrase under different group names, in one bucket."""
        by = {r['record_id']: r for r in self.pool['records']}
        for bucket in self.expected['buckets']:
            phrases = {}
            for rid in bucket['record_ids']:
                for phrase in by[rid]['mechanisms']:
                    phrases.setdefault(phrase, []).append(by[rid]['group'])
            for phrase, groups in phrases.items():
                if len(groups) > 1 and len(set(groups)) > 1:
                    return
        self.fail('no bucket shows one mechanism grouped across two different group values')

    def test_the_example_records_an_unsure_record_in_the_more_general_bucket(self):
        self.assertTrue(self.expected['unsure'])
        placed = {u['record_id']: u['bucket'] for u in self.expected['unsure']}
        for bucket in self.expected['buckets']:
            for rid in bucket['record_ids']:
                if rid in placed:
                    self.assertEqual(placed[rid], bucket['name'], rid)

    def test_the_brief_states_the_safety_rule_and_not_only_the_sizes(self):
        with open(os.path.join(self.AGENT, 'BRIEF.md'), encoding='utf-8') as handle:
            brief = handle.read()
        self.assertIn('A bucket does not have to be right. It has to be safe.', brief)
        self.assertIn('put them together', brief)
        self.assertNotIn('docs/', brief)


class TheTwoPartitionsOfWave1(unittest.TestCase):
    """Stage A ran twice over the same 523 records. Both are kept: the one that ran, and the one
    that is used as a recall net for stage C, which is the only evidence of where the running
    partition may have split a cluster."""

    STAGE_A = os.path.join(ROOT, 'knowledge-index', 'merge', 'wave1', 'pass3', 'stage-a')

    def part(self, name):
        with open(os.path.join(self.STAGE_A, name), encoding='utf-8') as handle:
            return json.load(handle)

    def test_both_partitions_are_kept(self):
        for name in ('partition-a.json', 'partition-b.json', 'pool.json', 'README.md'):
            self.assertTrue(os.path.exists(os.path.join(self.STAGE_A, name)), name)

    def committed_pool(self):
        """The pool the two partitions were actually made from, which is the one committed
        beside them. Rebuilding it from the tags without pass 2's verdicts gives a different and
        smaller pool, and checking a partition against that would fail for the wrong reason."""
        with open(os.path.join(self.STAGE_A, 'pool.json'), encoding='utf-8') as handle:
            return {r['record_id'] for r in json.load(handle)['records']}

    def test_the_committed_pool_is_the_one_after_pass_2(self):
        self.assertEqual(len(self.committed_pool()), 523)
        self.assertGreater(len(self.committed_pool()), len(pool()))

    def test_both_cover_the_pool_exactly_once(self):
        ids = self.committed_pool()
        for name in ('partition-a.json', 'partition-b.json'):
            self.assertEqual(pass3_partition.check_partition(self.part(name), ids), [], name)

    def test_the_readme_does_not_quote_the_flattering_number_alone(self):
        """Raw pair agreement is 90 percent because most pairs are apart in both. The figures
        that mean something are the Jaccard and the adjusted Rand index."""
        with open(os.path.join(self.STAGE_A, 'README.md'), encoding='utf-8') as handle:
            text = handle.read()
        self.assertIn('should not be quoted on its own', text)
        self.assertIn('Adjusted Rand index', text)
        self.assertIn('41 percent', text)

    def test_the_agreement_is_what_the_readme_says(self):
        r = pass3_partition.compare(self.part('partition-a.json'), self.part('partition-b.json'))
        self.assertEqual(r['records'], 523)
        self.assertGreater(r['agreement'], 85)
        a, b = (pass3_partition.pairs(self.part(n))
                for n in ('partition-a.json', 'partition-b.json'))
        jaccard = 100.0 * len(a & b) / len(a | b)
        self.assertGreater(jaccard, 30)
        self.assertLess(jaccard, 60, 'if this rose sharply the recall net may no longer be needed')

    def test_the_partition_that_ran_is_the_safer_one(self):
        """B folded a small family into a neighbour, which the clusterer can undo. A split a
        group of 91, which nothing downstream can undo. The brief's rule is to err toward
        together, so B ran."""
        a, b = self.part('partition-a.json'), self.part('partition-b.json')
        self.assertEqual(len(b['buckets']), 8)
        self.assertEqual(len(a['buckets']), 9)
        self.assertTrue(all(len(x['record_ids']) >= 50 for x in b['buckets']))


class NoWorkedExampleRecordIsInTheLivePool(unittest.TestCase):
    """A clusterer agent handed a record it can read the answer for is not doing the work.

    The clusterer's seven worked-example records were chosen when the pool was the pilot's 206
    records, and five of them turned out to be in wave 1's pool of 523, because wave 1 reaches
    sources the pilot never touched. One agent found it by noticing a record in both files; no
    check did. The plan asserted the opposite in writing.

    This test is deliberately about any wave's pool and not about wave 1's, so the same drift
    cannot happen again when wave 2 reaches further still.
    """

    def example_records(self):
        import pass3_task
        with tempfile.TemporaryDirectory() as d:
            return {r['record_id'] for r in pass3_task.build_examples(d)['records']}

    def wave_pool(self, wave):
        """Every record a wave's pass 1 would send to the novel pool, before pass 2 runs."""
        import merge_worklist
        skip = merge_worklist.tagged_ids(','.join(os.path.join(ROOT, p) for p in (
            'knowledge-index/merge/pilot/round8/pilot-loophole-001.jsonl',
            'knowledge-index/merge/pilot/round4/pilot-redflag-001.jsonl')))
        return {r['record_id'] for r in merge_worklist.records()
                if r['type'] in merge_worklist.WAVES[wave] and r['record_id'] not in skip}

    def test_the_plan_no_longer_claims_the_examples_are_outside_every_pool(self):
        with open(os.path.join(ROOT, 'docs', 'm0-merge-plan.md'), encoding='utf-8') as handle:
            plan = handle.read()
        self.assertNotIn("The example records come from sources outside the wave's own pool, so "
                         "no agent is handed its own answers", plan)

    # Six example records are wave 1 records; five of those six reached the novel pool, which is
    # where a clusterer agent could read its own answer. The sixth was tagged in wave 1 and did
    # not reach the pool, so no clusterer saw it.
    IN_WAVE_1 = {'BLACCONSIL11p10-043', 'BLACCONSIL11p3-019', 'BLACCONSIL11p3-060',
                 'BLACCONSIL11p4-003', 'BLACCONSIL11p7-023', 'ENTRNEUMTTAAp3-057'}
    SEEN_BY_A_CLUSTERER = IN_WAVE_1 - {'BLACCONSIL11p3-019'}

    def test_the_overlap_with_wave_1_is_recorded_and_has_not_grown(self):
        """Named, so that a later run cannot quietly add one."""
        self.assertEqual(self.example_records() & self.wave_pool(1), self.IN_WAVE_1)

    def test_exactly_the_five_named_records_reached_a_clusterer(self):
        with open(os.path.join(ROOT, 'knowledge-index', 'merge', 'wave1', 'pass3', 'stage-a',
                               'pool.json'), encoding='utf-8') as handle:
            committed = {r['record_id'] for r in json.load(handle)['records']}
        self.assertEqual(self.example_records() & committed, self.SEEN_BY_A_CLUSTERER)

    def test_a_later_wave_is_checked_before_it_runs(self):
        """Wave 2 is drafting_principle and best_practice. If an example record falls in it, this
        fails before anyone builds a bucket, which is the point."""
        overlap = self.example_records() & self.wave_pool(2)
        self.assertEqual(overlap, set(),
                         'clusterer example records inside wave 2: %s' % sorted(overlap))


class RecordsThatMayHoldNothingNovel(unittest.TestCase):
    """A clusterer agent found a pool record both of whose mechanisms are already covered.

    A confirmed pass 2 link contributes a phrase only when the record carries a second failure
    the matched pattern does not reach. Where one record has two such links and nothing else,
    each link's leftover can be the other link's match, and the record reaches a pool defined as
    failures no pattern covers. The pool builder cannot tell the difference without reading, so
    it reports the shape and the reading is recorded here.
    """

    def found(self):
        return pass3_partition.found(
            TAGS, 'knowledge-index/merge/wave1/pass2/verdicts.jsonl')

    def test_only_four_records_of_523_are_in_that_shape(self):
        import pass3_task
        self.assertEqual(pass3_task.fully_confirmed(self.found()),
                         ['GLUCOCONPULU15p1-025', 'GLUCOCONPULU15p1-030',
                          'LUCELEGIPR22p18-013', 'POLLTECHRAALp1-007'])

    def test_the_reporter_does_not_filter_the_pool(self):
        """Two of the four do carry a third mechanism neither confirmed pattern reaches, so
        dropping them automatically would lose real candidates. The pool keeps all four."""
        self.assertEqual(len(self.found()), 523)

    def test_a_record_with_a_pass_1_phrase_is_never_flagged(self):
        import pass3_task
        flagged = set(pass3_task.fully_confirmed(self.found()))
        for rid, items in self.found().items():
            if any(src == 'pass 1' for src, _ in items):
                self.assertNotIn(rid, flagged, rid)
