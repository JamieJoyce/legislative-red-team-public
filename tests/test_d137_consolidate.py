"""D137, part 3: consolidation groups what every lens found and ranks it once.

It merges and orders; it does not rate, add or drop. A merged finding takes the
highest severity any finding in its group was given, keeps the others attached,
and the writer writes it once.
"""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))
import analyse  # noqa: E402
import pipeline  # noqa: E402


def claim(cid, severity, step='P04'):
    return {'claim_id': cid, 'step': step, 'title': 'T ' + cid, 'severity': severity,
            'found_by': ['pipeline']}


def pk(*groups):
    return [{'step': pipeline.CONSOLIDATE, 'results': [{'unit': '', 'status': 'complete',
                                                        'output': {'groups': list(groups)}}]}]


class ConsolidationMergesAndRanks(unittest.TestCase):

    def test_a_group_folds_into_one_with_the_highest_rating_and_its_sources(self):
        shown = [claim('P04/sec2/c/1/1', 'significant'), claim('P06/measure/1', 'critical', 'P06'),
                 claim('P05/measure/3', 'significant', 'P05'), claim('P04/sec3/1', 'minor')]
        report = pk({'rank': 1, 'keep': 'P04/sec2/c/1/1',
                     'merge': ['P06/measure/1', 'P05/measure/3'], 'why': 'Survivors.'},
                    {'rank': 2, 'keep': 'P04/sec3/1', 'merge': [], 'why': 'Report.'})
        kept, merged = analyse.consolidate(shown, report)
        self.assertEqual([c['claim_id'] for c in kept], ['P04/sec2/c/1/1', 'P04/sec3/1'])
        top = kept[0]
        self.assertEqual(top['severity'], 'critical')
        self.assertEqual(top['severity_as_found'], 'significant')
        self.assertEqual(top['rank'], 1)
        self.assertEqual(sorted(m['claim_id'] for m in top['merged_from']),
                         ['P05/measure/3', 'P06/measure/1'])
        self.assertEqual(merged['P06/measure/1'], ['P04/sec2/c/1/1'])

    def test_a_kept_finding_the_gates_withheld_is_replaced_by_one_that_passed(self):
        shown = [claim('P06/measure/1', 'critical', 'P06')]
        kept, _ = analyse.consolidate(shown, pk({'rank': 1, 'keep': 'P04/x',
                                                 'merge': ['P06/measure/1'], 'why': ''}))
        self.assertEqual([c['claim_id'] for c in kept], ['P06/measure/1'])

    def test_a_finding_it_did_not_group_is_left_as_it_was(self):
        shown = [claim('A', 'minor'), claim('B', 'critical')]
        kept, merged = analyse.consolidate(shown, pk({'rank': 1, 'keep': 'B', 'merge': [],
                                                      'why': ''}))
        self.assertEqual(sorted(c['claim_id'] for c in kept), ['A', 'B'])
        self.assertEqual(merged, {})
        self.assertNotIn('merged_from', kept[0])

    def test_without_consolidation_nothing_changes(self):
        shown = [claim('A', 'minor')]
        self.assertEqual(analyse.consolidate(shown, []), (shown, {}))


class ItRunsAfterTheSkepticAndBeforeWriting(unittest.TestCase):

    def test_its_place_in_the_graph(self):
        # D139: and after research, which decides the findings the skeptic held.
        self.assertEqual(pipeline.DEPENDS_ON[pipeline.CONSOLIDATE], ('P07', 'P08'))
        self.assertIn(pipeline.CONSOLIDATE, pipeline.DEPENDS_ON['P11'])
        self.assertIn(pipeline.CONSOLIDATE, pipeline.RATING_STEPS)

    def test_the_prompt_merges_and_ranks_and_does_not_rate(self):
        prompt = pipeline.load_prompt(pipeline.CONSOLIDATE)
        self.assertIn('When unsure, keep them apart.', prompt)
        self.assertIn('Every finding id below must appear in exactly one group.', prompt)

    def test_a_merged_finding_is_not_written(self):
        context = {'measure': 'm', 'carry': {}}
        report = pk({'rank': 1, 'keep': 'A', 'merge': ['B'], 'why': ''})
        self.assertEqual(pipeline.merged_away(report), ['B'])

    def test_nothing_to_consolidate_means_no_call(self):
        self.assertEqual(pipeline.units_for(pipeline.CONSOLIDATE, {'carry': {}}), [])


if __name__ == '__main__':
    unittest.main()
