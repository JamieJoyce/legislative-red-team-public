"""Pass 3 of the merge: the clusterer agent, its answer key and its checker.

This pass ends with a list the project lead approves, so two things matter more here than in the
earlier passes. Nothing may be invented, because they cannot check an element that traces to no
record. And the summary has to be readable by someone who has not seen the records, which is what
working principle 7.1 asks of everything the tool writes.

The lessons carried forward from passes 1 and 2 and held here: the worked examples come from
records outside the pool, so no agent writes out an answer key it was handed; the example input is
generated from a manifest rather than committed, because it would otherwise embed source text; and
the brief cites no repository path, because a helper agent is given its own folder and nothing
else.
"""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'knowledge-index', 'tools'))
import check_candidates  # noqa: E402
import pass3_task  # noqa: E402

AGENT = os.path.join(ROOT, 'knowledge-index', 'agents', 'clusterer')


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding='utf-8') as handle:
        return handle.read()


def key():
    return json.loads(read('knowledge-index', 'agents', 'clusterer', 'examples', 'expected',
                           'candidate-patterns.json'))


def example_task():
    with tempfile.TemporaryDirectory() as d:
        return pass3_task.build_examples(d)


class TheFolderIsComplete(unittest.TestCase):
    def test_the_parts_exist(self):
        for name in ('BRIEF.md', 'input.schema.json', 'output.schema.json',
                     os.path.join('examples', 'pool.json'),
                     os.path.join('examples', 'expected', 'candidate-patterns.json'),
                     os.path.join('examples', 'expected', 'summary.md')):
            self.assertTrue(os.path.exists(os.path.join(AGENT, name)), name)

    def test_the_brief_stands_alone(self):
        brief = read('knowledge-index', 'agents', 'clusterer', 'BRIEF.md')
        self.assertNotIn('docs/', brief)
        self.assertNotIn('knowledge-index/', brief)

    def test_the_brief_forbids_inventing_and_says_how(self):
        brief = read('knowledge-index', 'agents', 'clusterer', 'BRIEF.md')
        self.assertIn('Never invent', brief)
        self.assertIn('you have\n    invented it', brief)
        self.assertIn('Leave it empty where no record gives one', brief)

    def test_the_brief_allows_a_one_record_pattern(self):
        """Otherwise a real mechanism with one source behind it gets forced into a pattern it does
        not match, which loses it."""
        brief = read('knowledge-index', 'agents', 'clusterer', 'BRIEF.md')
        self.assertIn('A group may hold one record', brief)

    def test_the_brief_asks_for_plain_language_in_the_summary(self):
        brief = read('knowledge-index', 'agents', 'clusterer', 'BRIEF.md')
        self.assertIn('7th grade', brief)
        self.assertIn('no internal jargon', brief)

    def test_the_brief_defers_to_its_examples(self):
        brief = read('knowledge-index', 'agents', 'clusterer', 'BRIEF.md')
        self.assertIn('they carry more weight than', brief)


class TheExamplePoolIsOutsideTheWork(unittest.TestCase):
    """The fault pass 1's own agents reported about their setup, and pass 2 fixed. Here the
    examples come from different sources entirely, so they stay outside every wave's pool."""

    PILOT_SOURCES = {'Freund_Standards_of_American_Legislation_1917',
                     'Seidman_Assessing_Legislation_Manual_for_Legislators',
                     'US_House_Legislative_Counsel_Manual_on_Drafting_Style_2022'}

    def test_no_example_record_comes_from_a_pilot_source(self):
        for item in example_task()['records']:
            self.assertNotIn(item['record']['source_id'], self.PILOT_SOURCES, item['record_id'])

    def test_no_example_record_is_in_the_pilot_pool(self):
        pool = pass3_task.pool(pass3_task.PILOT_TAGS, pass3_task.PILOT_VERDICTS)
        for item in example_task()['records']:
            self.assertNotIn(item['record_id'], pool, item['record_id'])

    def test_the_pool_is_a_manifest_and_the_input_is_generated(self):
        self.assertFalse(os.path.exists(os.path.join(AGENT, 'examples', 'task.json')))
        with open(os.path.join(AGENT, 'examples', 'pool.json'), encoding='utf-8') as handle:
            man = json.load(handle)
        self.assertIn('never edited', man['why'])
        task = example_task()
        self.assertEqual(len(task['records']), len(man['records']))
        for item in task['records']:
            self.assertTrue(item['record'].get('source', {}).get('statement'))

    def test_the_task_carries_the_whole_library_to_check_against(self):
        task = example_task()
        self.assertEqual(len(task['existing_patterns']), 331)
        self.assertEqual(len(task['existing_groups']), 19)


class TheKeyTeachesAllThreeKinds(unittest.TestCase):
    def setUp(self):
        self.out = key()
        self.kinds = [p['kind'] for p in self.out['proposals']]

    def test_it_holds_each_kind(self):
        for kind in ('new_pattern', 'add_to_existing', 'no_pattern'):
            self.assertIn(kind, self.kinds, kind)

    def test_it_holds_a_one_record_pattern_and_a_multi_record_one(self):
        sizes = [len(p['record_ids']) for p in self.out['proposals'] if p['kind'] == 'new_pattern']
        self.assertIn(1, sizes)
        self.assertTrue(any(n > 1 for n in sizes))

    def test_the_multi_record_pattern_was_found_across_two_phrases(self):
        """Different phrases, one mechanism. That is what the pass is for, so the key shows it."""
        for p in self.out['proposals']:
            if p['kind'] == 'new_pattern' and len(p['record_ids']) > 1:
                self.assertGreater(len(set(p['mechanisms'])), 1, p['pattern']['id'])
                return
        self.fail('no multi record pattern in the key')

    def test_it_holds_a_pattern_with_no_fix_and_no_cues(self):
        """Both are allowed to be empty, because the sources often give neither, and a pattern is
        not allowed to invent them."""
        empty_fix = [p for p in self.out['proposals']
                     if p['kind'] == 'new_pattern' and not p['pattern']['fix']]
        empty_cues = [p for p in self.out['proposals']
                      if p['kind'] == 'new_pattern' and not p['pattern']['cues']]
        self.assertTrue(empty_fix, 'the key should show a pattern whose sources give no fix')
        self.assertTrue(empty_cues, 'the key should show a pattern whose sources give no cue')

    def test_every_element_traces_into_its_own_proposal(self):
        for p in self.out['proposals']:
            if p['kind'] != 'new_pattern':
                continue
            for element, ids in p['pattern']['traced'].items():
                for rid in ids:
                    self.assertIn(rid, p['record_ids'], '%s %s' % (p['pattern']['id'], element))

    def test_an_addition_explains_what_the_earlier_pass_missed(self):
        for p in self.out['proposals']:
            if p['kind'] == 'add_to_existing':
                self.assertGreater(len(p['why']), 80, p['pattern_id'])
                self.assertTrue(p['adds'].strip())

    def test_nothing_claims_a_case_it_does_not_have(self):
        for p in self.out['proposals']:
            if p['kind'] == 'new_pattern':
                self.assertIsInstance(p['pattern']['real_case'], str)

    def test_the_key_passes_its_own_checker(self):
        with tempfile.TemporaryDirectory() as d:
            pass3_task.build_examples(d)
            r = subprocess.run(
                [sys.executable, os.path.join(ROOT, 'knowledge-index', 'tools',
                                              'check_candidates.py'),
                 os.path.join(d, 'task.json'),
                 os.path.join(AGENT, 'examples', 'expected', 'candidate-patterns.json'),
                 os.path.join(AGENT, 'examples', 'expected', 'summary.md')],
                capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


class TheSummaryIsForSomeoneWhoHasNotReadTheRecords(unittest.TestCase):
    def setUp(self):
        self.summary = read('knowledge-index', 'agents', 'clusterer', 'examples', 'expected',
                            'summary.md')

    def test_it_names_every_proposed_pattern(self):
        for p in key()['proposals']:
            if p['kind'] == 'new_pattern':
                self.assertIn(p['pattern']['name'], self.summary, p['pattern']['id'])

    def test_it_says_how_many_records_support_each_pattern(self):
        self.assertIn('Supported by two records', self.summary)
        self.assertIn('Supported by one record', self.summary)

    def test_it_says_where_there_is_no_fix(self):
        self.assertIn('no fix', self.summary)

    def test_it_avoids_the_internal_word_for_a_pattern_group(self):
        """Working principle 7.4: the interface never shows the internal word. The summary the
        project lead reads is held to the same rule."""
        for line in self.summary.split('\n'):
            self.assertNotIn('pattern group', line.lower())

    def test_it_carries_no_record_ids(self):
        """A record id means nothing to someone who has not seen the records."""
        import re
        self.assertIsNone(re.search(r'\b[A-Z]{4,}[A-Za-z0-9]*p\d+-\d+\b', self.summary),
                          'the summary quotes a record id')


class WhatTheCheckerRefuses(unittest.TestCase):
    def setUp(self):
        self.task = example_task()
        self.out = key()

    def mutate(self, fn):
        out = json.loads(json.dumps(self.out))
        fn(out)
        # The summary has its own tests; these are about the proposals.
        return check_candidates.check(self.task, out, None)

    def test_the_key_passes(self):
        self.assertEqual(check_candidates.check(self.task, self.out, None), [])

    def test_a_record_in_no_proposal_is_refused(self):
        """The plan's own check for this pass, and the one that cannot be got wrong."""
        out = self.mutate(lambda o: o['proposals'].pop())
        self.assertTrue(any('no proposal' in e for e in out), out)

    def test_a_record_in_two_proposals_is_refused(self):
        def double(o):
            o['proposals'][1]['record_ids'].append(o['proposals'][0]['record_ids'][0])
        self.assertTrue(any('exactly one' in e for e in self.mutate(double)))

    def test_a_record_outside_the_pool_is_refused(self):
        def alien(o):
            o['proposals'][0]['record_ids'].append('NOSUCHRECORD1')
        self.assertTrue(any('not in the pool' in e for e in self.mutate(alien)))

    def test_a_cue_that_traces_to_no_record_is_refused(self):
        def untraced(o):
            for p in o['proposals']:
                if p['kind'] == 'new_pattern':
                    p['pattern']['cues'] = ['invented cue']
                    p['pattern']['traced']['cues'] = []
                    return
        self.assertTrue(any('traced to no record' in e for e in self.mutate(untraced)))

    def test_a_fix_that_traces_to_no_record_is_refused(self):
        def untraced(o):
            for p in o['proposals']:
                if p['kind'] == 'new_pattern':
                    p['pattern']['fix'] = 'something a drafter could do'
                    p['pattern']['traced']['fix'] = []
                    return
        self.assertTrue(any('traced to no record' in e for e in self.mutate(untraced)))

    def test_tracing_to_a_record_outside_the_proposal_is_refused(self):
        def wrong(o):
            for p in o['proposals']:
                if p['kind'] == 'new_pattern':
                    p['pattern']['traced']['plain'] = ['BLACCONSIL11p6-066']
                    return
        self.assertTrue(any('not in this proposal' in e for e in self.mutate(wrong)))

    def test_reproposing_an_existing_pattern_is_refused(self):
        def clash(o):
            for p in o['proposals']:
                if p['kind'] == 'new_pattern':
                    p['pattern']['id'] = 'shall-may-ambiguity'
                    return
        self.assertTrue(any('already exists' in e for e in self.mutate(clash)))

    def test_an_unknown_group_is_refused(self):
        def bad(o):
            for p in o['proposals']:
                if p['kind'] == 'new_pattern':
                    p['pattern']['group'] = 'not-a-group'
                    return
        self.assertTrue(any('not one of the library groups' in e for e in self.mutate(bad)))

    def test_a_proposed_group_is_accepted_for_a_proposed_pattern(self):
        def propose(o):
            for p in o['proposals']:
                if p['kind'] == 'new_pattern':
                    p['pattern']['group'] = 'borrowing'
                    o['new_groups'] = [{'id': 'borrowing', 'name': 'Borrowing',
                                        'why': 'nothing covers copied text',
                                        'pattern_ids': [p['pattern']['id']]}]
                    return
        self.assertEqual(self.mutate(propose), [])

    def test_a_group_naming_a_pattern_nobody_proposed_is_refused(self):
        def bad(o):
            o['new_groups'] = [{'id': 'borrowing', 'name': 'Borrowing', 'why': 'x',
                                'pattern_ids': ['no-such-proposal']}]
        self.assertTrue(any('not proposed here' in e for e in self.mutate(bad)))

    def test_a_bad_origin_is_refused(self):
        """A pattern resting only on a reader's inference has to say so, because the project lead
        treats that kind differently."""
        def bad(o):
            for p in o['proposals']:
                if p['kind'] == 'new_pattern':
                    p['pattern']['origin'] = 'sourced'
                    return
        self.assertTrue(any('bad origin' in e for e in self.mutate(bad)))

    def test_an_addition_to_an_unknown_pattern_is_refused(self):
        def bad(o):
            for p in o['proposals']:
                if p['kind'] == 'add_to_existing':
                    p['pattern_id'] = 'no-such-pattern'
                    return
        self.assertTrue(any('not in the library' in e for e in self.mutate(bad)))

    def test_a_dash_is_refused(self):
        def bad(o):
            o['proposals'][0]['why'] += ' and %s this' % chr(0x2014)
        self.assertTrue(any('dash' in e for e in self.mutate(bad)))

    def test_an_empty_summary_is_refused(self):
        self.assertTrue(any('summary' in e for e in
                            check_candidates.check(self.task, self.out, '   ')))


class SevenDefectsTheAgentsFound(unittest.TestCase):
    """Both pass 3 runs reported these, most of them independently."""

    def setUp(self):
        self.brief = read('knowledge-index', 'agents', 'clusterer', 'BRIEF.md')

    def test_the_example_patterns_reach_the_task_as_already_proposed(self):
        """A pool record falling under an example's proposal could only be proposed again as a
        near duplicate, because add_to_existing takes a library id."""
        ap = pass3_task.already_proposed()
        self.assertTrue(ap)
        ids = {p['id'] for p in ap}
        self.assertIn('duty-that-cannot-be-performed-as-written', ids)
        with tempfile.TemporaryDirectory() as d:
            task = pass3_task.build(
                pass3_task.pool(pass3_task.PILOT_TAGS, pass3_task.PILOT_VERDICTS), d)
        self.assertEqual({p['id'] for p in task['already_proposed']}, ids)
        self.assertIn('already_proposed', self.brief)

    def test_the_examples_themselves_carry_none(self):
        self.assertEqual(example_task()['already_proposed'], [])

    def test_an_addition_may_name_an_already_proposed_pattern(self):
        with tempfile.TemporaryDirectory() as d:
            task = pass3_task.build(
                pass3_task.pool(pass3_task.PILOT_TAGS, pass3_task.PILOT_VERDICTS), d)
        rid = task['records'][0]['record_id']
        out = {'proposals': [{'kind': 'add_to_existing', 'record_ids': [rid], 'mechanisms': [],
                              'why': 'it is this one', 'adds': 'a case',
                              'pattern_id': 'duty-that-cannot-be-performed-as-written'}],
               'new_groups': []}
        errors = [e for e in check_candidates.check(task, out) if 'no proposal' not in e]
        self.assertEqual(errors, [])

    def test_reproposing_an_already_proposed_pattern_is_refused(self):
        task = example_task()
        task['already_proposed'] = [{'id': 'duty-that-cannot-be-performed-as-written',
                                     'name': 'x', 'group': 'mechanics', 'plain': 'y'}]
        out = key()
        errors = check_candidates.check(task, out)
        self.assertTrue(any('already proposed' in e for e in errors), errors)

    def test_a_second_mechanism_can_be_recorded_without_doubling_the_record(self):
        task = example_task()
        out = key()
        first = out['proposals'][0]['record_ids'][0]
        out['proposals'][1]['also_supports'] = [first]
        self.assertEqual(check_candidates.check(task, out, None), [])
        self.assertIn('also_supports', self.brief)

    def test_also_supports_cannot_repeat_its_own_record(self):
        task = example_task()
        out = key()
        out['proposals'][0]['also_supports'] = [out['proposals'][0]['record_ids'][0]]
        self.assertTrue(any('already claims' in e for e in
                            check_candidates.check(task, out)))

    def test_the_brief_says_a_commentators_phrase_is_not_a_cue(self):
        self.assertIn('are not cues', self.brief)

    def test_the_brief_allows_a_fix_stated_anywhere_in_the_record(self):
        self.assertIn('taken from\n    anywhere in the record', self.brief)

    def test_the_brief_says_not_to_repair_a_damaged_citation(self):
        self.assertIn('never repair or reconstruct a citation', self.brief)

    def test_the_brief_resolves_detect_for_a_stated_purpose_mismatch(self):
        self.assertIn('what the bill says it is for', self.brief)

    def test_the_pool_carries_pass_2s_reason_and_not_only_its_verdict(self):
        pool = pass3_task.pool(pass3_task.PILOT_TAGS, pass3_task.PILOT_VERDICTS)
        froms = [src for v in pool.values() for src, _ in v if src.startswith('pass 2')]
        self.assertTrue(froms)
        self.assertTrue(any(len(f) > 40 for f in froms),
                        'a pass 2 phrase should carry the verdict, the pattern and the reason')


class ThePlanDescribesIt(unittest.TestCase):
    def setUp(self):
        self.plan = read('docs', 'm0-merge-plan.md')
        self.section = self.plan[self.plan.index('### Pass 3.'):self.plan.index('### Pass 4.')]

    def test_it_names_its_tools_and_its_agent(self):
        for part in ('pass3_task.py', 'check_candidates.py', 'agents/clusterer/'):
            self.assertIn(part, self.section, part)

    def test_it_records_that_five_example_records_were_in_wave_1s_own_pool(self):
        """This test used to assert the plan's claim that the examples come from outside the
        wave's pool. That claim was true when the pool was the pilot's 206 records and false by
        wave 1, so the test was enforcing a falsehood. It now requires the plan to say what is
        actually the case. The guard that stops it happening again is in
        tests/test_pass3_partition.py, which fails if a worked-example record falls in any
        wave's pool, and it runs before a wave rather than after."""
        self.assertIn('are inside wave 1', self.section)
        self.assertIn('a fault and not a', self.section)
        self.assertIn('is checked before it runs', self.section)

    def test_it_says_the_second_opinion_does_not_gate(self):
        self.assertIn('does not gate', self.section)

    def test_it_says_cues_and_fixes_may_be_empty(self):
        self.assertIn('left empty where the records give none', self.section)


if __name__ == '__main__':
    unittest.main()


class TheNovelRateMeasurement(unittest.TestCase):
    """The projection in D37 turns on what share of each record type enters the novel pool, and
    six of the index's nine types had no measured rate. This holds the sample that measures them.
    """

    D = os.path.join(ROOT, 'knowledge-index', 'merge', 'novel-rate')

    def tool(self):
        sys.path.insert(0, os.path.join(ROOT, 'knowledge-index', 'tools'))
        import novel_rate_sample
        return novel_rate_sample

    def test_the_sample_is_recorded(self):
        for name in ('sample.json', 'check.sample.json'):
            self.assertTrue(os.path.exists(os.path.join(self.D, name)), name)

    def test_it_covers_every_type_with_no_measured_rate(self):
        measured = {'loophole', 'red_flag', 'drafting_principle'}
        with open(os.path.join(ROOT, 'knowledge-index', 'records.jsonl'),
                  encoding='utf-8') as handle:
            types = {json.loads(l)['type'] for l in handle if l.strip()}
        drawn = {t for t, _ in self.tool().WANT}
        self.assertEqual(drawn, types - measured,
                         'the sample must cover exactly the types with no measured rate')

    def test_it_is_weighted_toward_the_largest_types(self):
        want = dict(self.tool().WANT)
        self.assertGreater(want['interpretive_rule'], want['conflict'])
        self.assertEqual(want['interpretive_rule'], want['empirical_finding'])

    def test_the_draw_is_reproducible_and_recorded(self):
        with open(os.path.join(self.D, 'sample.json'), encoding='utf-8') as handle:
            s = json.load(handle)
        self.assertEqual(s['seed'], self.tool().SEED)
        self.assertEqual(len(s['record_ids']), 80)
        self.assertEqual(sorted(s['by_type']), sorted(t for t, _ in self.tool().WANT))

    def test_no_sampled_record_is_a_tagger_example(self):
        """One was, and it was dropped. A record whose answer is in the examples would not be
        judged, so it would not measure anything."""
        with open(os.path.join(self.D, 'sample.json'), encoding='utf-8') as handle:
            s = json.load(handle)
        with open(os.path.join(ROOT, 'knowledge-index', 'agents', 'tagger', 'examples',
                               'input.json'), encoding='utf-8') as handle:
            ex = {r['record_id'] for r in json.load(handle)}
        self.assertEqual(set(s['record_ids']) & ex, set())
        self.assertTrue(s['dropped_as_a_worked_example'])


class TheUndocumentedPass2ConfirmedValue(unittest.TestCase):
    """The first thing pass 3's README said to fix before wave 2, and it is fixed here.

    The brief and the input schema said a mechanism phrase comes from pass 1 or from a pass 2
    rejection. Neither mentioned the third form the task builder actually writes. 41 of wave 1's
    523 pool records carried one, five of the eight bucket agents asked what it meant, four
    answered it four different ways, and two filed bug reports against a field that was behaving
    as designed: on a confirmed link `mechanism` deliberately holds the half of the record the
    matched pattern does not reach, not a restatement of the match.
    """

    def setUp(self):
        self.brief = read('knowledge-index', 'agents', 'clusterer', 'BRIEF.md')

    def test_the_brief_names_all_three_forms(self):
        for form in ('`pass 1`', '`pass 2 rejected (<pattern-id>): <reason>`',
                     '`pass 2 confirmed (<pattern-id>): <reason>`'):
            self.assertIn(form, self.brief, form)

    def test_the_brief_says_what_a_confirmed_phrase_is(self):
        self.assertIn('is already in the library under it', self.brief)
        self.assertIn('only the uncovered half is your business', self.brief)
        self.assertIn('41 of wave 1\'s 523 pool records', self.brief)

    def test_the_brief_warns_about_a_record_that_is_fully_covered(self):
        """pass3_task.fully_confirmed computes these and nothing told the agent they existed."""
        self.assertIn('may hold nothing novel at all', self.brief)
        self.assertIn('arithmetic rather than by holding anything new', self.brief)

    def test_the_input_schema_describes_the_field(self):
        schema = json.loads(read('knowledge-index', 'agents', 'clusterer',
                                 'input.schema.json'))

        def find(node):
            if isinstance(node, dict):
                props = node.get('properties') or {}
                if 'from' in props and 'phrase' in props:
                    return props['from'].get('description') or ''
                for value in node.values():
                    got = find(value)
                    if got:
                        return got
            elif isinstance(node, list):
                for value in node:
                    got = find(value)
                    if got:
                        return got
            return ''

        text = find(schema)
        self.assertIn('pass 2 confirmed', text)
        self.assertIn('already in the library', text)

    def test_the_builder_still_writes_the_form_the_brief_describes(self):
        """The brief is only true while the builder writes that string. This is the join."""
        import inspect
        src = inspect.getsource(pass3_task.pool)
        self.assertIn("'pass 2 %s (%s): %s'", src)

    def test_the_fully_confirmed_helper_still_reports_rather_than_filters(self):
        """It cannot be decided mechanically: two of wave 1's four held a third mechanism."""
        import inspect
        self.assertIn('reports rather than filters',
                      inspect.getdoc(pass3_task.fully_confirmed))
        found = {'A': [('pass 2 confirmed (x): y', 'p')],
                 'B': [('pass 2 confirmed (x): y', 'p'), ('pass 2 confirmed (z): w', 'q')],
                 'C': [('pass 1', 'p'), ('pass 2 confirmed (x): y', 'q')],
                 'D': [('pass 2 rejected (x): y', 'p'), ('pass 2 confirmed (z): w', 'q')]}
        self.assertEqual(pass3_task.fully_confirmed(found), ['B'])
