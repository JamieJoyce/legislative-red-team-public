"""The skeptic is built to resist agreeing (roadmap M1 substep 6.7).

A model asked to review tends to agree. The roadmap names four protections,
and these tests hold each one (the fifth, the test on planted false findings,
belongs to the evaluation project, D106):

  6.7.1  it sees the finding and the measure, not the writer's reasoning,
         confidence or wording, and is not told another model wrote it
  6.7.2  it argues the strongest case that the finding is wrong first
  6.7.3  a confirm points at the passage that makes the finding true, a drop
         at the passage or the missing fact that makes it false, and a verdict
         without that is not accepted: it counts as no verdict
  6.7.4  the findings go in a different order on each run, drawn from a seed
         recorded with the run, and a sample goes twice to see if the verdicts
         agree; a sampled finding whose verdicts disagree keeps no verdict

Every test uses a stub model.
"""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))
sys.path.insert(0, os.path.join(ROOT, 'tests'))
import analyse  # noqa: E402
import pipeline  # noqa: E402
from test_plain_review import (MEASURE, SECTION_A, Scripted, carried,  # noqa: E402
                               pipeline_finding)

CASE = 'Another sentence of the measure may set the penalty.'


def finding(fid, severity='significant', unit='sec2/a', sentences=(1,)):
    return {'id': fid, 'unit': unit, 'step': fid.split('/')[0],
            'severity': severity, 'sentences': list(sentences),
            'substance': 'The deadline has no penalty.', 'title': 'A title.'}


def judged(verdict, severity='significant'):
    return pipeline.judge(verdict, {'severity': severity}, MEASURE)


def many_sections(n):
    return dict(('sec%d' % i, [pipeline_finding(substance='Finding number %d.' % i)])
                for i in range(1, n + 1))


def context_for(n, seed=5):
    return {'measure': MEASURE,
            'sections': dict(('sec%d' % i, SECTION_A) for i in range(1, n + 1)),
            'skeptic_seed': seed}


class TheSkepticIsBlind(unittest.TestCase):
    """6.7.1."""

    def sent(self):
        the_model = Scripted()
        pipeline.run({'measure': MEASURE, 'sections': {'sec2/a': SECTION_A},
                      'skeptic_seed': 3}, the_model)
        return [r for r in the_model.calls('P07') if pipeline.pass_of(r.unit) == ''][0]

    def test_it_is_not_sent_the_writers_confidence_reasoning_or_headline(self):
        for item in carried(self.sent().prompt):
            for key in ('confidence', 'records', 'title', 'who_gains', 'absence',
                        'claims_absence', 'step', 'plain', 'professional'):
                self.assertNotIn(key, item)
        self.assertNotIn('confidence', pipeline.FOR_THE_SKEPTIC)
        self.assertNotIn('title', pipeline.FOR_THE_SKEPTIC)

    def test_ids_are_opaque_labels_that_name_no_step(self):
        # `F` and six characters drawn from the seed and the id since D137.
        for item in carried(self.sent().prompt):
            self.assertRegex(item['id'], r'^F[0-9a-f]{6}$')

    def test_it_is_sent_the_claim_the_section_and_the_measures_own_words(self):
        # Each lens's findings go in their own batches since D137, so gather them all.
        the_model = Scripted()
        pipeline.run({'measure': MEASURE, 'sections': {'sec2/a': SECTION_A},
                      'skeptic_seed': 3}, the_model)
        items = [i for r in the_model.calls('P07') if pipeline.pass_of(r.unit) == ''
                 for i in carried(r.prompt)]
        pipeline_item = next(i for i in items if i['section'] == 'sec2/a')
        self.assertEqual(pipeline_item['substance'],
                         'The bill gives a deadline and attaches no penalty to missing it.')
        self.assertEqual(pipeline_item['passage'],
                         'The Administrator shall issue guidance within 30 days.')
        plain_item = next(i for i in items if i['section'] == 'the whole measure')
        self.assertIn(plain_item['passage'], MEASURE)

    def test_the_prompt_does_not_say_anyone_wrote_the_findings(self):
        prompt = pipeline.load_prompt('P07').lower()
        for phrase in ('another reviewer', 'another model', 'produced by', 'written by',
                       'plain review', 'their reasoning'):
            self.assertNotIn(phrase, prompt)

    def test_it_is_shown_the_measure_numbered_to_point_into(self):
        self.assertIn('MEASURE, one numbered sentence per line', self.sent().prompt)


class ItArguesAgainstFirst(unittest.TestCase):
    """6.7.2."""

    def test_the_prompt_asks_for_the_case_against_before_the_verdict(self):
        body = pipeline.load_prompt('P07')
        self.assertIn('strongest case that the finding is wrong', body)
        self.assertLess(body.index('"case_against"'), body.index('"verdict"'))

    def test_a_verdict_with_no_case_against_is_not_accepted(self):
        got = judged({'verdict': 'confirmed', 'sentences': [4]})
        self.assertFalse(got['accepted'])
        self.assertIn('no case against', got['why_not'])
        self.assertFalse(judged({'verdict': 'confirmed', 'sentences': [4],
                                 'case_against': '   '})['accepted'])


class AVerdictMustCarryItsEvidence(unittest.TestCase):
    """6.7.3."""

    def test_a_confirm_that_points_at_a_sentence_is_accepted_with_its_words(self):
        got = judged({'verdict': 'confirmed', 'case_against': CASE, 'sentences': [4],
                      'phrase': 'within 30 days'})
        self.assertTrue(got['accepted'])
        self.assertEqual(got['passage'], ['within 30 days'])

    def test_the_passage_is_always_the_measures_own_words(self):
        got = judged({'verdict': 'confirmed', 'case_against': CASE, 'sentences': [4, 6],
                      'phrase': 'not in the measure at all'})
        self.assertTrue(got['accepted'])
        for words in got['passage']:
            self.assertIn(words, MEASURE)

    def test_a_confirm_with_no_sentence_is_not_accepted(self):
        got = judged({'verdict': 'confirmed', 'case_against': CASE})
        self.assertFalse(got['accepted'])

    def test_a_confirm_cannot_rest_on_a_missing_fact(self):
        got = judged({'verdict': 'confirmed', 'case_against': CASE,
                      'missing': 'A penalty.'})
        self.assertFalse(got['accepted'])

    def test_a_pointer_at_nothing_is_not_accepted(self):
        for numbers in ([99], [4, 99], ['four'], [0]):
            got = judged({'verdict': 'confirmed', 'case_against': CASE,
                          'sentences': numbers})
            self.assertFalse(got['accepted'], numbers)

    def test_a_drop_rests_on_a_passage_and_an_outside_fact_is_a_hold(self):
        """D139: a drop that rested only on a fact the measure does not give is
        refused; the skeptic reads the text alone, so such a finding is held for
        research instead, and a hold must name the fact."""
        self.assertTrue(judged({'verdict': 'dropped', 'case_against': CASE,
                                'sentences': [6]})['accepted'])
        fact = 'Which office enforces the deadline?'
        self.assertFalse(judged({'verdict': 'dropped', 'case_against': CASE,
                                 'missing': fact})['accepted'])
        got = judged({'verdict': 'held', 'case_against': CASE, 'missing': fact})
        self.assertTrue(got['accepted'])
        self.assertEqual(got['missing'], fact)
        self.assertFalse(judged({'verdict': 'held', 'case_against': CASE,
                                 'sentences': [6]})['accepted'])

    def test_a_drop_with_neither_is_not_accepted(self):
        got = judged({'verdict': 'dropped', 'case_against': CASE, 'why': 'Not true.'})
        self.assertFalse(got['accepted'])

    def test_a_downgrade_must_lower_the_severity(self):
        base = {'verdict': 'downgraded', 'case_against': CASE, 'sentences': [6]}
        self.assertTrue(judged(dict(base, severity='minor'))['accepted'])
        self.assertFalse(judged(dict(base, severity='significant'))['accepted'])
        self.assertFalse(judged(dict(base, severity='critical'))['accepted'])
        self.assertFalse(judged(dict(base))['accepted'])
        self.assertFalse(judged(dict(base, severity='low'))['accepted'])

    def test_an_unknown_verdict_is_not_accepted(self):
        self.assertFalse(judged({'verdict': 'agreed', 'case_against': CASE,
                                 'sentences': [4]})['accepted'])

    def test_no_prompt_asks_the_skeptic_to_retype_the_measure(self):
        body = pipeline.load_prompt('P07')
        self.assertIn('"sentences"', body)
        self.assertIn('"missing"', body)
        self.assertNotIn('"quote"', body)

    def test_a_refused_drop_keeps_the_finding_and_says_why(self):
        def bare_drop(item, unit):
            return {'verdict': 'dropped', 'why': 'I do not think so.'}
        result = analyse.analyse(MEASURE, Scripted(plain=[], verdict=bare_drop),
                                 index_version='v1', skeptic_seed=2)
        self.assertEqual([f['claim_id'] for f in result['findings']], ['P04/sec2/a/1'])
        self.assertEqual(result['dropped_by_skeptic'], [])
        reason = result['skeptic']['not_accepted']['P04/sec2/a/1']
        self.assertIn('no case against', reason)
        self.assertFalse(result['findings'][0]['skeptic']['accepted'])

    def test_an_accepted_drop_removes_the_finding(self):
        def drop(item, unit):
            return {'verdict': 'dropped', 'case_against': CASE, 'sentences': [6]}
        result = analyse.analyse(MEASURE, Scripted(plain=[], verdict=drop),
                                 index_version='v1', skeptic_seed=2)
        self.assertEqual(result['findings'], [])
        self.assertEqual(result['dropped_by_skeptic'], ['P04/sec2/a/1'])

    def test_an_accepted_downgrade_lowers_what_is_shown(self):
        def lower(item, unit):
            return {'verdict': 'downgraded', 'severity': 'minor', 'case_against': CASE,
                    'sentences': [6]}
        result = analyse.analyse(MEASURE, Scripted(plain=[], verdict=lower),
                                 index_version='v1', skeptic_seed=2)
        shown = result['findings'][0]
        self.assertEqual(shown['severity'], 'minor')
        self.assertEqual(shown['severity_as_found'], 'significant')
        self.assertTrue(shown['downgraded_by_skeptic'])

    def test_a_label_that_names_no_finding_is_recorded_and_ignored(self):
        findings = [finding('P04/sec2/a/1')]
        context = {'measure': MEASURE, 'sections': {'sec2/a': SECTION_A}}
        pipeline.carry_forward(context, [{'step': 'P04', 'results': [
            {'unit': 'sec2/a', 'status': 'complete',
             'output': {'findings': [pipeline_finding()]}}]}])
        report = [{'step': 'P07', 'results': [{'unit': '', 'status': 'complete', 'output': {
            'verdicts': [{'id': 'F99', 'verdict': 'dropped', 'case_against': CASE,
                          'sentences': [6]}]}}]}]
        review = pipeline.skeptic_review(findings, report, context)
        self.assertEqual(review['unknown_ids'], ['F99'])
        self.assertIsNone(review['by_finding']['P04/sec2/a/1']['verdict'])


class TheOrderChangesFromRunToRun(unittest.TestCase):
    """6.7.4, the order."""

    findings = [finding('P04/sec%d/1' % i) for i in range(1, 11)]

    def test_the_same_seed_gives_the_same_order_and_sample(self):
        one = pipeline.skeptic_plan(self.findings, 41)
        two = pipeline.skeptic_plan(list(reversed(self.findings)), 41)
        self.assertEqual(one, two)

    def test_different_seeds_give_different_orders(self):
        orders = set(tuple(pipeline.skeptic_plan(self.findings, seed)['order'])
                     for seed in range(1, 8))
        self.assertGreater(len(orders), 1)

    def test_labels_are_stable_unique_and_hide_the_source(self):
        # D137: a label is drawn from the seed and the id, so it does not change
        # when another lens's findings arrive, and it names no step.
        plan = pipeline.skeptic_plan(self.findings, 41)
        labels = [plan['labels'][f] for f in plan['order']]
        self.assertEqual(len(set(labels)), len(labels))
        for label in labels:
            self.assertRegex(label, r'^F[0-9a-f]{6}$')
        later = pipeline.skeptic_plan(self.findings + [finding('P06/measure/1')], 41)
        for fid in plan['order']:
            self.assertEqual(later['labels'][fid], plan['labels'][fid])

    def test_the_prompt_sends_them_in_the_plans_order(self):
        the_model = Scripted(sections=many_sections(5), plain=[])
        context = context_for(5, seed=9)
        pipeline.run(context, the_model)
        first = next(r for r in the_model.calls('P07') if pipeline.pass_of(r.unit) == '')
        sent = [i['substance'] for i in carried(first.prompt)]
        plan = context['skeptic_plan']
        expected = ['Finding number %s.' % fid.split('/')[1][3:] for fid in plan['order']]
        self.assertEqual(sent, expected)

    def test_a_run_with_no_seed_draws_one_and_records_it(self):
        context = {'measure': MEASURE, 'sections': {'sec2/a': SECTION_A}}
        pipeline.run(context, Scripted())
        self.assertTrue(context['skeptic_seed'])

    def test_the_seed_and_order_are_recorded_in_the_result(self):
        result = analyse.analyse(MEASURE, Scripted(verdict=None), index_version='v1',
                                 skeptic_seed=1234)
        self.assertEqual(result['skeptic']['seed'], 1234)
        self.assertEqual(sorted(result['skeptic']['order']),
                         ['P04/sec2/a/1', 'PR/measure/1'])

    def test_analysis_draws_a_seed_when_none_is_given(self):
        result = analyse.analyse(MEASURE, Scripted(), index_version='v1')
        self.assertIsInstance(result['skeptic']['seed'], int)
        self.assertGreater(result['skeptic']['seed'], 0)


class ASampleIsSentTwice(unittest.TestCase):
    """6.7.4, the repeat."""

    def test_a_fifth_rounded_up_and_never_none(self):
        for n, size in ((1, 1), (4, 1), (5, 1), (6, 2), (10, 2), (11, 3)):
            plan = pipeline.skeptic_plan([finding('P04/s%d/1' % i) for i in range(n)], 3)
            self.assertEqual(len(plan['repeat']), size, n)

    def test_the_repeat_goes_in_an_order_of_its_own(self):
        many = [finding('P04/s%02d/1' % i) for i in range(20)]
        for seed in range(1, 30):
            plan = pipeline.skeptic_plan(many, seed)
            as_first = [f for f in plan['order'] if f in set(plan['repeat'])]
            self.assertNotEqual(plan['repeat'], as_first, seed)

    def test_the_skeptic_runs_twice_and_cannot_tell_the_second_is_a_repeat(self):
        the_model = Scripted(sections=many_sections(6), plain=[])
        context = context_for(6)
        pipeline.run(context, the_model)
        calls = dict((pipeline.pass_of(r.unit), r) for r in the_model.calls('P07'))
        self.assertEqual(sorted(r.unit for r in the_model.calls('P07')),
                         ['pass-P04-01', 'repeat-P04-01'])
        first = dict((i['id'], i) for i in carried(calls[''].prompt))
        second = carried(calls['repeat'].prompt)
        self.assertEqual(len(second), 2)
        for item in second:
            self.assertEqual(item, first[item['id']])
        # Everything around the findings is word for word the first pass's.
        head = lambda r: r.prompt.split('FINDINGS:\n')[0]
        tail = lambda r: r.prompt.split('\n\nMEASURE')[1]
        self.assertEqual(head(calls['repeat']), head(calls['']))
        self.assertEqual(tail(calls['repeat']), tail(calls['']))

    def test_with_nothing_found_the_skeptic_still_refuses_to_run_on_nothing(self):
        the_model = Scripted(sections={}, plain=[])
        report = pipeline.run(context_for(1), the_model)
        entry = next(e for e in report if e['step'] == 'P07')
        self.assertEqual([r['status'] for r in entry['results']], ['no_context'])

    def test_agreement_is_recorded(self):
        def steady(item, unit):
            return {'verdict': 'confirmed', 'case_against': CASE, 'sentences': [4]}
        result = analyse.analyse(MEASURE, Scripted(verdict=steady), index_version='v1',
                                 skeptic_seed=8)
        agreement = result['skeptic']['agreement']
        # One sampled from each lens's findings since D137: section review's and
        # the plain review's.
        self.assertEqual(agreement['sampled'], 2)
        self.assertEqual(agreement['compared'], 2)
        self.assertEqual(agreement['agreed'], 2)
        self.assertEqual(agreement['rate'], 1.0)

    def test_a_verdict_not_repeated_counts_as_no_verdict(self):
        def fickle(item, unit):
            if pipeline.pass_of(unit) == 'repeat':
                return {'verdict': 'confirmed', 'case_against': CASE, 'sentences': [4]}
            return {'verdict': 'dropped', 'case_against': CASE, 'sentences': [6]}
        result = analyse.analyse(MEASURE, Scripted(verdict=fickle), index_version='v1',
                                 skeptic_seed=8)
        sampled = result['skeptic']['repeat'][0]
        agreement = result['skeptic']['agreement']
        # Every sampled finding disagreed, one from each lens since D137.
        self.assertEqual(sorted(agreement['disagreed']), sorted(result['skeptic']['repeat']))
        self.assertIn(sampled, agreement['disagreed'])
        self.assertEqual(agreement['rate'], 0.0)
        self.assertNotIn(sampled, result['dropped_by_skeptic'])
        self.assertIn('not repeated', result['skeptic']['not_accepted'][sampled])
        everything = dict((e['claim_id'], e) for source in result['by_source'].values()
                          for e in source)
        self.assertEqual(everything[sampled]['skeptic']['agreement'], 'disagreed')
        self.assertNotEqual(everything[sampled]['outcome'], 'dropped_by_skeptic')

    def test_a_silent_repeat_leaves_the_first_verdict_standing(self):
        def first_only(item, unit):
            if pipeline.pass_of(unit) == 'repeat':
                return None
            return {'verdict': 'dropped', 'case_against': CASE, 'sentences': [6]}
        result = analyse.analyse(MEASURE, Scripted(plain=[], verdict=first_only),
                                 index_version='v1', skeptic_seed=8)
        self.assertEqual(result['dropped_by_skeptic'], ['P04/sec2/a/1'])
        self.assertEqual(result['skeptic']['agreement']['unpaired'], ['P04/sec2/a/1'])
        self.assertIsNone(result['skeptic']['agreement']['rate'])

    def test_the_repeat_does_not_rescue_a_refused_first_verdict(self):
        def second_only(item, unit):
            if pipeline.pass_of(unit) == 'repeat':
                return {'verdict': 'dropped', 'case_against': CASE, 'sentences': [6]}
            return {'verdict': 'dropped'}
        result = analyse.analyse(MEASURE, Scripted(plain=[], verdict=second_only),
                                 index_version='v1', skeptic_seed=8)
        self.assertEqual(result['dropped_by_skeptic'], [])

    def test_the_quote_counts_both_skeptic_calls(self):
        context = {'measure': MEASURE, 'sections': {'sec2/a': SECTION_A}}
        row = next(r for r in analyse.plan_for(context) if r['step'] == 'P07')
        # At least a first-pass batch and a repeat batch; more once batched.
        self.assertGreaterEqual(row['units'], 2)


class TheSkepticIsSentFindingsInBatches(unittest.TestCase):
    """No skeptic call is sent more than SKEPTIC_BATCH findings (November 19, 2026).

    The first real run sent 93 findings in one call; the reply spent its whole
    budget thinking, returned no verdict, and nothing was challenged.
    """

    def test_many_findings_are_split_across_calls_and_every_one_is_sent(self):
        n = pipeline.SKEPTIC_BATCH * 2 + 5
        findings = [{'id': 'P04/sec%d/1' % i} for i in range(n)]
        plan = pipeline.skeptic_plan(findings, 7)
        units = pipeline.skeptic_units(plan)
        first = [ids for unit, ids in units if pipeline.pass_of(unit) == '']
        again = [ids for unit, ids in units if pipeline.pass_of(unit) == 'repeat']
        self.assertEqual(len(first), 3)
        self.assertTrue(all(len(ids) <= pipeline.SKEPTIC_BATCH for ids in first + again))
        self.assertEqual(sorted(i for ids in first for i in ids), sorted(f['id'] for f in findings))
        self.assertEqual(sorted(i for ids in again for i in ids), sorted(plan['repeat']))

    def test_the_quote_counts_a_call_per_batch(self):
        sections = dict(('sec%d' % i, SECTION_A) for i in range(40))
        row = next(r for r in analyse.plan_for({'measure': MEASURE, 'sections': sections})
                   if r['step'] == 'P07')
        self.assertGreater(row['units'], 2)


if __name__ == '__main__':
    unittest.main()
