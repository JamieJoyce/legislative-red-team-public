"""Pass 2 of the merge: the resolver agent, its answer key and its checker.

Pass 1's pilot taught three things that this folder was built to respect:

  1. A judgment that resists statement is taught by worked examples (working principle 9.9), so
     the brief leans on examples/ and says so.
  2. The worked examples must not be drawn from the same records as the work, or an agent is
     writing out an answer key it was handed rather than deciding anything.
  3. A gating check that only compares one model against itself can pass while something large
     sits underneath it, so a blind second opinion runs beside this pass as a diagnostic.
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
import check_verdicts  # noqa: E402
import pass2_tasks  # noqa: E402

AGENT = os.path.join(ROOT, 'knowledge-index', 'agents', 'resolver')


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding='utf-8') as handle:
        return handle.read()


def expected():
    return [json.loads(l) for l in
            read('knowledge-index', 'agents', 'resolver', 'examples',
                 'expected.jsonl').split('\n') if l.strip()]


class TheFolderIsComplete(unittest.TestCase):
    """Section 6, item 7 of the merge plan: every agent folder holds a brief, both schemas and
    worked examples."""

    def test_the_four_parts_exist(self):
        for name in ('BRIEF.md', 'input.schema.json', 'output.schema.json',
                     os.path.join('examples', 'links.json'),
                     os.path.join('examples', 'expected.jsonl')):
            self.assertTrue(os.path.exists(os.path.join(AGENT, name)), name)

    def test_there_are_at_least_ten_worked_links(self):
        self.assertGreaterEqual(len(expected()), 10)

    def test_the_brief_stands_alone(self):
        """A helper agent is given its own folder and nothing else. Pass 1's brief cited a
        repository path and an agent reported that it could not follow it."""
        brief = read('knowledge-index', 'agents', 'resolver', 'BRIEF.md')
        self.assertNotIn('docs/', brief)
        self.assertNotIn('knowledge-index/', brief)

    def test_the_brief_asks_both_questions(self):
        brief = read('knowledge-index', 'agents', 'resolver', 'BRIEF.md')
        self.assertIn('does this record describe the same mechanism', brief)
        self.assertIn('would this cue sharpen', brief)
        self.assertIn('never on topic', brief)

    def test_the_brief_says_a_rejection_keeps_the_record(self):
        brief = read('knowledge-index', 'agents', 'resolver', 'BRIEF.md')
        self.assertIn('A rejection is not a failure', brief)
        self.assertIn('novel pool', brief)

    def test_the_brief_defers_to_its_examples(self):
        """Working principle 9.9, learned the hard way in pass 1."""
        brief = read('knowledge-index', 'agents', 'resolver', 'BRIEF.md')
        self.assertIn('they carry more weight than', brief)


class TheExamplesAreGenerated(unittest.TestCase):
    """A committed tasks.json would hold the sources' own words, and source files are never
    edited (repository rule 6). The manifest holds ids and the input is built from it, so the
    examples cannot drift from records.jsonl either."""

    def test_no_generated_copy_is_committed(self):
        self.assertFalse(os.path.exists(os.path.join(AGENT, 'examples', 'tasks.json')))

    def test_the_manifest_rebuilds_the_input(self):
        with tempfile.TemporaryDirectory() as d:
            built = pass2_tasks.build_examples(d)
            self.assertTrue(os.path.exists(os.path.join(d, 'tasks.json')))
        links = [l for t in built['tasks'] for p in t['patterns'] for l in p['links']]
        self.assertEqual(len(links), len(expected()))
        for link in links:
            self.assertIn('record', link)
            self.assertTrue(link['record'].get('source', {}).get('statement'))

    def test_the_manifest_says_why_it_is_a_manifest(self):
        with open(os.path.join(AGENT, 'examples', 'links.json'), encoding='utf-8') as handle:
            man = json.load(handle)
        self.assertIn('never edited', man['why'])

    def test_the_key_is_valid_against_the_rebuilt_input(self):
        with tempfile.TemporaryDirectory() as d:
            pass2_tasks.build_examples(d)
            r = subprocess.run(
                [sys.executable, os.path.join(ROOT, 'knowledge-index', 'tools',
                                              'check_verdicts.py'),
                 os.path.join(d, 'tasks.json'),
                 os.path.join(AGENT, 'examples', 'expected.jsonl')],
                capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_the_key_and_the_input_are_in_the_same_order(self):
        with tempfile.TemporaryDirectory() as d:
            built = pass2_tasks.build_examples(d)
        want = [(l['record_id'], p['pattern']['id'])
                for t in built['tasks'] for p in t['patterns'] for l in p['links']]
        got = [(v['record_id'], v['pattern_id']) for v in expected()]
        self.assertEqual(got, want)


class TheKeyTeachesBothVerdicts(unittest.TestCase):
    def setUp(self):
        self.key = expected()

    def test_it_holds_confirmations_and_rejections(self):
        verdicts = [v['verdict'] for v in self.key]
        self.assertGreaterEqual(verdicts.count('confirmed'), 2)
        self.assertGreaterEqual(verdicts.count('rejected'), 2)

    def test_every_rejection_carries_what_it_needs(self):
        for v in self.key:
            if v['verdict'] == 'rejected':
                self.assertTrue(v['mechanism'].strip() or v['cue_instead'].strip(),
                                v['record_id'])

    def test_a_rejection_says_what_the_record_has_instead(self):
        """The two rejections in the key are both same-topic, different-mechanism, which is the
        distinction the pass turns on, so each one explains itself."""
        for v in self.key:
            if v['verdict'] == 'rejected':
                self.assertGreater(len(v['note']), 80, v['record_id'])

    def test_it_holds_a_cue_link(self):
        """A cue link asks a different question, so the key has to show one."""
        with tempfile.TemporaryDirectory() as d:
            built = pass2_tasks.build_examples(d)
        kinds = {(l['record_id'], p['pattern']['id']): l['kind']
                 for t in built['tasks'] for p in t['patterns'] for l in p['links']}
        self.assertIn('cue', kinds.values())


class WhatTheCheckerRefuses(unittest.TestCase):
    def setUp(self):
        with tempfile.TemporaryDirectory() as d:
            self.tasks = pass2_tasks.build_examples(d)
        self.key = expected()

    def lines(self, **over):
        out = []
        for v in self.key:
            v = dict(v)
            if (v['record_id'], v['pattern_id']) == over.get('at'):
                v.update(over['set'])
            out.append(json.dumps(v, ensure_ascii=False))
        return out

    def first(self, kind):
        for t in self.tasks['tasks']:
            for p in t['patterns']:
                for l in p['links']:
                    if l['kind'] == kind:
                        return (l['record_id'], p['pattern']['id'])
        raise AssertionError('no %s link in the examples' % kind)

    def run_with(self, at, set_):
        return check_verdicts.check(self.tasks, self.lines(at=at, set=set_))

    def test_the_key_passes(self):
        self.assertEqual(check_verdicts.check(self.tasks, self.lines()), [])

    def test_a_missing_verdict_is_refused(self):
        out = check_verdicts.check(self.tasks, self.lines()[:-1])
        self.assertTrue(any('every link gets exactly one' in e for e in out), out)

    def test_a_rejected_evidence_link_without_a_mechanism_is_refused(self):
        out = self.run_with(self.first('evidence'),
                            {'verdict': 'rejected', 'mechanism': ''})
        self.assertTrue(any('needs a mechanism phrase' in e for e in out), out)

    def test_a_confirmed_link_may_carry_the_records_other_half(self):
        """Two pass 2 agents reported that the first shape dropped a confirmed record's second,
        uncovered failure in silence. It is allowed now, and it has to be declared."""
        at = self.first('evidence')
        out = self.run_with(at, {'verdict': 'confirmed', 'mechanism': 'a second failure',
                                 'note': ''})
        self.assertTrue(any('needs a note' in e for e in out), out)
        self.assertEqual(self.run_with(at, {'verdict': 'confirmed',
                                            'mechanism': 'a second failure',
                                            'note': 'Confirmed; the phrase is the other half.'}),
                         [])

    def test_no_example_cites_a_decision_the_agent_cannot_read(self):
        """Pass 1's brief cited a repository path an agent could not follow, and an agent said
        so. An example note citing a decision number is the same fault."""
        for v in expected():
            self.assertNotRegex(v['note'], r'\bD[0-9]+\b', v['record_id'])
            self.assertNotRegex(v['why'], r'\bD[0-9]+\b', v['record_id'])

    def test_the_briefs_sample_phrases_are_not_records_in_a_task(self):
        """A sample phrase for a rejection that matches a record in the task set reads as a hint
        to reject it. An agent reported exactly that."""
        brief = read('knowledge-index', 'agents', 'resolver', 'BRIEF.md')
        self.assertNotIn('regulated class defined by corporate form only', brief)

    def test_a_standard_link_never_reaches_a_task(self):
        """The builder tested for adds == ['standard'] and let five mixed links through. Both
        pass 2 agents found them."""
        tags = []
        for p in pass2_tasks.PILOT:
            with open(os.path.join(ROOT, p), encoding='utf-8') as handle:
                for line in handle:
                    if line.strip():
                        tags.append(json.loads(line))
        mixed = [(t['record_id'], x['id']) for t in tags for x in t['patterns']
                 if 'standard' in x['adds']]
        self.assertTrue(mixed, 'no standard link in the pilot to check against')
        with tempfile.TemporaryDirectory() as d:
            built = pass2_tasks.build(pass2_tasks.PILOT, d)
        self.assertGreaterEqual(built['standard_links_set_aside'], len(mixed))

    def test_a_cue_link_with_a_mechanism_is_refused(self):
        out = self.run_with(self.first('cue'), {'mechanism': 'a mechanism'})
        self.assertTrue(any('describes no mechanism' in e for e in out), out)

    def test_a_rejected_cue_link_must_say_where_the_cue_goes(self):
        out = self.run_with(self.first('cue'), {'verdict': 'rejected', 'cue_instead': ''})
        self.assertTrue(any('where the cue belongs' in e for e in out), out)

    def test_a_cue_sent_to_an_unknown_pattern_is_refused(self):
        out = self.run_with(self.first('cue'),
                            {'verdict': 'rejected', 'cue_instead': 'no-such-pattern'})
        self.assertTrue(any('not a pattern in this task' in e for e in out), out)

    def test_whole_bill_is_an_allowed_destination(self):
        """Decision D29 and the open point in pass 1: a cue no pattern's check is sharpened by."""
        self.assertEqual(self.run_with(self.first('cue'),
                                       {'verdict': 'rejected', 'cue_instead': 'whole-bill'}), [])

    def test_an_also_naming_a_pattern_outside_the_task_is_refused(self):
        out = self.run_with(self.first('evidence'),
                            {'also': [{'id': 'shall-may-ambiguity', 'why': 'it fits'}]})
        self.assertTrue(any('not a pattern in this task' in e for e in out), out)

    def test_an_also_repeating_the_judged_pattern_is_refused(self):
        at = self.first('evidence')
        out = self.run_with(at, {'also': [{'id': at[1], 'why': 'again'}]})
        self.assertTrue(any('repeats the pattern' in e for e in out), out)

    def test_a_dash_is_refused(self):
        out = self.run_with(self.first('evidence'), {'why': 'a reason with an %s in it'
                                                            % chr(0x2014)})
        self.assertTrue(any('dash' in e for e in out), out)

    def test_a_verdict_out_of_order_is_refused(self):
        lines = self.lines()
        lines[0], lines[1] = lines[1], lines[0]
        out = check_verdicts.check(self.tasks, lines)
        self.assertTrue(any('out of order' in e for e in out), out)

    def test_a_long_or_capitalized_mechanism_is_refused(self):
        at = self.first('evidence')
        long_ = ' '.join(['word'] * 13)
        self.assertTrue(any('longer than 12 words' in e for e in
                            self.run_with(at, {'verdict': 'rejected', 'mechanism': long_})))
        self.assertTrue(any('lower case' in e for e in
                            self.run_with(at, {'verdict': 'rejected',
                                               'mechanism': 'Capitalized phrase'})))


class ASettledCueLinkIsNotReJudged(unittest.TestCase):
    """The pilot's blind run rejected a cue link the project lead had settled in decision D29,
    and it had no way of knowing the decision existed. Pass 2 can no longer overturn one."""

    def tasks(self):
        """Build into a temporary folder.

        build/ is ignored by git, so a test that reads it passes where someone has run the tool
        and fails on a clean checkout. That is how this file first broke continuous integration.
        """
        with tempfile.TemporaryDirectory() as d:
            pass2_tasks.build(pass2_tasks.PILOT, d)
            with open(os.path.join(d, 'all.json'), encoding='utf-8') as handle:
                return json.load(handle)

    def test_the_builder_marks_them(self):
        marked = [(l['record_id'], p['pattern']['id'])
                  for t in self.tasks()['tasks'] for p in t['patterns'] for l in p['links']
                  if l.get('settled')]
        self.assertIn(('SEIDASSELMFLp6-054', 'tollgate-provision'), marked)
        self.assertGreaterEqual(len(marked), 5)

    def test_every_marked_link_is_a_cue_link(self):
        for t in self.tasks()['tasks']:
            for p in t['patterns']:
                for l in p['links']:
                    if l.get('settled'):
                        self.assertEqual(l['kind'], 'cue', l['record_id'])

    def test_the_marks_come_from_the_agreed_cues(self):
        """Not from a list in the tool. If the cue file changes, the marks change with it."""
        pairs = pass2_tasks.settled_cues()
        self.assertTrue(pairs)
        with open(os.path.join(ROOT, 'knowledge-index', 'merge', 'candidate-cues.json'),
                  encoding='utf-8') as handle:
            d = json.load(handle)
        cues = d['cues'] if isinstance(d, dict) and 'cues' in d else d
        want = sum(len(c['record_ids']) * len(c['targets']) for c in cues)
        self.assertEqual(len(pairs), want)

    def test_the_brief_tells_the_agent_what_settled_means(self):
        brief = read('knowledge-index', 'agents', 'resolver', 'BRIEF.md')
        self.assertIn('Do not re-judge it', brief)

    def test_the_checker_refuses_a_rejected_settled_link(self):
        tasks = {'tasks': [{'group': 'g', 'patterns': [{'pattern': {'id': 'tollgate-provision'},
                 'links': [{'record_id': 'R', 'kind': 'cue', 'adds': ['cue'], 'why': 'x',
                            'settled': 'the project lead settled it', 'record': {}}]}]}]}
        line = json.dumps({'record_id': 'R', 'pattern_id': 'tollgate-provision',
                           'verdict': 'rejected', 'why': 'no', 'mechanism': '',
                           'cue_instead': 'whole-bill', 'also': [], 'note': ''})
        out = check_verdicts.check(tasks, [line])
        self.assertTrue(any('settled' in e for e in out), out)
        ok = json.dumps({'record_id': 'R', 'pattern_id': 'tollgate-provision',
                         'verdict': 'confirmed', 'why': 'it sharpens the check', 'mechanism': '',
                         'cue_instead': '', 'also': [], 'note': ''})
        self.assertEqual(check_verdicts.check(tasks, [ok]), [])


class ThePlanDescribesIt(unittest.TestCase):
    def setUp(self):
        self.plan = read('docs', 'm0-merge-plan.md')

    def test_pass_2_names_its_tools_and_its_agent(self):
        section = self.plan[self.plan.index('### Pass 2.'):self.plan.index('### Pass 3.')]
        for part in ('pass2_tasks.py', 'check_verdicts.py', 'compare_verdicts.py',
                     'agents/resolver/'):
            self.assertIn(part, section, part)

    def test_pass_2_says_the_second_opinion_does_not_gate(self):
        section = self.plan[self.plan.index('### Pass 2.'):self.plan.index('### Pass 3.')]
        self.assertIn('does not gate', section)
        self.assertIn('No limit is set', section)

    def test_pass_2_says_why_examples_and_work_are_separate(self):
        section = self.plan[self.plan.index('### Pass 2.'):self.plan.index('### Pass 3.')]
        self.assertIn('different groups than the work', section)


if __name__ == '__main__':
    unittest.main()
