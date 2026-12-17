"""M0 step 10: every record and pattern routed to the pipeline stages that read it.

These are the knowledge stages of `knowledge-index/workflow.json`, not the pipeline steps of
roadmap M1 step 6: both are numbered P01 to P11 and they do not correspond, and
`READS` in `api/pipeline.py` maps one to the other (`tests/test_pipeline.py` holds that apart). What a
pipeline step sees still comes from this file, through that mapping, so two things matter: the rule is the one `workflow.json`
declares and not a convenient variant of it, and the one place where the declared record counts
disagree with the rule stays at exactly the size it is, so it cannot drift without someone looking.
"""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import collections
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDX = os.path.join(ROOT, 'knowledge-index')
sys.path.insert(0, os.path.join(IDX, 'tools'))
import idx  # noqa: E402
import route  # noqa: E402


def load(*parts):
    with open(os.path.join(*parts), encoding='utf-8') as handle:
        return json.load(handle)


class TheCommittedRoutingIsWhatTheInputsProduce(unittest.TestCase):
    def test_it_is_reproducible(self):
        self.assertEqual(route.build(), load(IDX, 'routing.json'))

    def test_the_rule_is_copied_from_the_stage_map(self):
        """Not paraphrased. If the declared rule changes, this file is rebuilt from it."""
        self.assertEqual(load(IDX, 'routing.json')['rule'],
                         load(IDX, 'workflow.json')['routing']['rule'])

    def test_every_stage_in_the_map_is_in_the_routing_in_order(self):
        want = [s['stage_id'] for s in load(IDX, 'workflow.json')['stages']]
        self.assertEqual([s['stage_id'] for s in load(IDX, 'routing.json')['stages']], want)


class TheRuleIsTheDeclaredRule(unittest.TestCase):
    """family stage, plus type stage when it differs, plus the remedy stage when it carries a fix."""

    def setUp(self):
        routing = load(IDX, 'workflow.json')['routing']
        self.by_family = routing['by_family']
        self.by_type = routing['by_type']
        self.remedy = 'S11_remedy'

    def one(self, family, typ, source_fix='', reader_fix=''):
        record = {'family': {'existing': family, 'proposed_new': ''}, 'type': typ,
                  'source': {'fix': source_fix}, 'reader': {'fix': reader_fix}}
        return route.stages_for_record(record, self.by_family, self.by_type, self.remedy)

    def test_a_family_alone_gives_one_stage(self):
        self.assertEqual(self.one('definitions', 'method_or_lens'), ['S03_definitions'])

    def test_a_type_that_differs_adds_its_stage(self):
        self.assertEqual(self.one('definitions', 'loophole'),
                         ['S03_definitions', 'S09_adversarial'])

    def test_a_type_that_agrees_adds_nothing(self):
        """No stage is listed twice, however many ways a record reaches it."""
        got = self.one('market', 'empirical_finding')
        self.assertEqual(len(got), len(set(got)))

    def test_a_fix_adds_the_remedy_stage(self):
        self.assertIn(self.remedy, self.one('definitions', 'method_or_lens', source_fix='do X'))
        self.assertIn(self.remedy, self.one('definitions', 'method_or_lens', reader_fix='do X'))

    def test_a_blank_fix_does_not(self):
        self.assertNotIn(self.remedy, self.one('definitions', 'method_or_lens', source_fix='   '))

    def test_a_record_with_no_family_and_an_unmapped_type_reaches_no_stage(self):
        self.assertEqual(self.one('', 'method_or_lens'), [])

    def test_a_record_with_no_family_still_reaches_its_types_stage(self):
        self.assertEqual(self.one('', 'loophole'), ['S09_adversarial'])


class TheNineHundredAndSixtySix(unittest.TestCase):
    """The one place the declared counts and the rule disagree, held at its exact size.

    S02_structure declares 3,174 records and the rule produces 2,208. The difference is 966, which
    is exactly the number of records the rule cannot route, so the declared count had swept every
    unroutable record into the structure stage. The declared number is the wrong one: of those 966,
    most are method_or_lens records whose own proposed families are interpretive canons, rules
    versus standards, and legislative history, which belong at the interpretation stage.

    They are waiting for pass 3 of the merge to propose their families and for those to be added to
    by_family. Nothing inherits them in the meantime.
    """

    def setUp(self):
        self.routing = load(IDX, 'routing.json')

    def test_exactly_that_many_records_reach_no_stage(self):
        self.assertEqual(self.routing['totals']['records_at_no_stage'], 966)
        self.assertEqual(len(self.routing['records_at_no_stage']), 966)

    def test_every_one_of_them_has_an_empty_existing_family(self):
        ids = set(self.routing['records_at_no_stage'])
        for r in list(idx.each_record()):
            if r['record_id'] in ids:
                self.assertEqual(r['family'].get('existing') or '', '', r['record_id'])

    def test_the_declared_shortfall_is_exactly_them(self):
        s = next(x for x in self.routing['stages'] if x['stage_id'] == 'S02_structure')
        self.assertEqual(s['declared_records'] - s['records'],
                         self.routing['totals']['records_at_no_stage'])

    def test_no_other_stage_disagrees_with_its_declared_count(self):
        for s in self.routing['stages']:
            if s['stage_id'] == 'S02_structure' or s['declared_records'] is None:
                continue
            self.assertEqual(s['records'], s['declared_records'], s['stage_id'])

    def test_no_stage_silently_inherits_them(self):
        ids = set(self.routing['records_at_no_stage'])
        for s in self.routing['stages']:
            self.assertEqual(set(s['record_ids']) & ids, set(), s['stage_id'])

    def test_they_carry_a_proposed_family_instead(self):
        """Which is why pass 3 is what unblocks them, not a routing default."""
        ids = set(self.routing['records_at_no_stage'])
        proposed = sum(1 for r in list(idx.each_record())
                       if r['record_id'] in ids and (r['family'].get('proposed_new') or '').strip())
        self.assertGreater(proposed, 900, 'most of them should name a family the library lacks')


class WhatReachedAStage(unittest.TestCase):
    def setUp(self):
        self.routing = load(IDX, 'routing.json')

    def test_every_record_is_routed_or_counted_as_unrouted(self):
        total = self.routing['totals']
        self.assertEqual(total['routed'] + total['records_at_no_stage'], total['records'])
        self.assertEqual(total['records'], len(list(idx.each_record())))

    def test_no_record_id_appears_twice_within_one_stage(self):
        for s in self.routing['stages']:
            self.assertEqual(len(s['record_ids']), len(set(s['record_ids'])), s['stage_id'])

    def test_every_pattern_is_routed_by_its_family(self):
        """All 19 families are in the map, so no pattern is left out, proposed or vetted."""
        placed = collections.Counter()
        for s in self.routing['stages']:
            for pid in s['pattern_ids']:
                placed[pid] += 1
        # The library since D64, which is the 331 vetted plus 202 proposed, and
        # which is what the pipeline reads.
        patterns = load(IDX, 'pattern-library.json')['patterns']
        self.assertEqual(len(placed), len(patterns))
        self.assertEqual(set(placed.values()), {1}, 'a pattern belongs to one family, so one stage')

    def test_the_counts_match_the_lists(self):
        for s in self.routing['stages']:
            self.assertEqual(s['records'], len(s['record_ids']), s['stage_id'])
            self.assertEqual(s['patterns'], len(s['pattern_ids']), s['stage_id'])

    def test_the_intake_stage_reads_no_records(self):
        """P01 is intake: it normalizes the measure's text and consults no knowledge."""
        s = next(x for x in self.routing['stages'] if x['stage_id'] == 'S01_intake')
        self.assertEqual(s['records'], 0)


class ItIsCommittedRatherThanComputedAtRunTime(unittest.TestCase):
    def test_the_check_refuses_a_routing_that_is_not_what_the_inputs_produce(self):
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            saved = os.path.join(d, 'routing.json')
            with open(os.path.join(IDX, 'routing.json'), encoding='utf-8') as handle:
                text = handle.read()
            with open(saved, 'w', encoding='utf-8') as handle:
                handle.write(text)
            try:
                with open(os.path.join(IDX, 'routing.json'), 'w', encoding='utf-8') as handle:
                    handle.write(text.replace('"records": 2208', '"records": 9999', 1))
                r = subprocess.run([sys.executable,
                                    os.path.join(IDX, 'tools', 'route.py'), '--check'],
                                   capture_output=True, text=True)
                self.assertNotEqual(r.returncode, 0, r.stdout)
                self.assertIn('not what the inputs produce', r.stdout)
            finally:
                with open(os.path.join(IDX, 'routing.json'), 'w', encoding='utf-8') as handle:
                    handle.write(text)

    def test_the_reason_it_is_committed_is_written_down(self):
        with open(os.path.join(IDX, 'tools', 'route.py'), encoding='utf-8') as handle:
            doc = handle.read()
        self.assertIn('would stop measuring the prompt', doc)


if __name__ == '__main__':
    unittest.main()
