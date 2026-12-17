"""Close matches: why the brief teaches them by example and not by a written rule.

The round 5 spot-check of the merge pilot disagreed on the pattern match for 4 of 20 records,
20 percent against a limit of 15. Every one turned on the same question, which close-match rule 1
never answered: what is an element of a pattern's plain description? The answer written as a rule
(rule 8, which named three kinds of clause and said which two had to appear in the record) made
things worse, not better. The four records written as worked examples made them better.

The evidence is a controlled comparison on the same twenty records, kept in the repository:

  round6/   the brief with rule 8 and the four examples: the pair disagreed on 7 of 20
  round7/   the same brief with rule 8 removed and the examples kept: 2 of 20

So rule 8 was removed and the examples were kept. These tests hold that result, the four answers,
and the guard against an example citing a rule the brief does not have, which is how the round 7
agents found the dangling reference.
"""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import json
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'knowledge-index', 'tools'))
import check_tags  # noqa: E402

PILOT = os.path.join(ROOT, 'knowledge-index', 'merge', 'pilot')


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding='utf-8') as handle:
        return handle.read()


def tags(path):
    out = {}
    with open(path, encoding='utf-8') as handle:
        for line in handle:
            if line.strip():
                t = json.loads(line)
                out[t['record_id']] = t
    return out


def expected():
    return tags(os.path.join(ROOT, 'knowledge-index', 'agents', 'tagger',
                             'examples', 'expected.jsonl'))


def patterns_of(tag):
    return {p['id'] for p in tag['patterns'] if p['adds'] != ['standard']}


def agree(a, b):
    """The comparison tool's test: both empty, or at least one pattern in common."""
    return (not patterns_of(a) and not patterns_of(b)) or bool(patterns_of(a) & patterns_of(b))


def disagreements(first, second, skip):
    shared = [i for i in second if i in first and i not in skip]
    return [i for i in shared if not agree(first[i], second[i])], shared


class TheBriefHasNoWrittenElementRule(unittest.TestCase):
    def setUp(self):
        self.brief = read('knowledge-index', 'agents', 'tagger', 'BRIEF.md')

    def test_there_are_seven_close_match_rules(self):
        self.assertIn('**Close matches.** Seven rules settle', self.brief)
        self.assertEqual(re.findall(r'(?m)^  (\d+)\. ', self.brief),
                         ['1', '2', '3', '4', '5', '6', '7'])

    def test_rule_eight_is_gone(self):
        """It raised the pattern disagreement from 2 of 20 to 7 of 20 on the same records."""
        self.assertNotIn('What counts as an element, for rule 1', self.brief)
        self.assertNotIn('Rule 8', self.brief)

    def test_rule_1_still_states_the_test(self):
        self.assertIn('every element of the pattern', self.brief)


class NoExampleCitesARuleThatIsNotThere(unittest.TestCase):
    """Both round 7 agents reported that four worked answers reasoned from a "Rule 8" the brief
    did not contain, and each spent effort reconstructing it. A dangling reference in an answer
    key is worse than no reference, because the brief is all a helper agent has."""

    def test_every_rule_an_example_cites_exists(self):
        brief = read('knowledge-index', 'agents', 'tagger', 'BRIEF.md')
        highest = max(int(n) for n in re.findall(r'(?m)^  (\d+)\. ', brief))
        for rid, tag in expected().items():
            for cited in re.findall(r'[Rr]ule (\d+)', tag['note']):
                self.assertLessEqual(int(cited), highest,
                                     '%s cites rule %s and the brief has %d'
                                     % (rid, cited, highest))

    def test_the_four_answers_carry_their_own_reasoning(self):
        """With no rule to point at, each note has to say why on its own."""
        for rid in TheFourWorkedExamples.ALL:
            note = expected()[rid]['note']
            self.assertGreater(len(note), 120, rid)
            self.assertNotIn('Rule 8', note, rid)


class TheFourWorkedExamples(unittest.TestCase):
    """Two where the pattern is listed and two where it is not. The pair is the lesson, and it
    is the whole of what the brief now says about these calls."""

    LISTED = {'FREUSTANAL17p3-003': 'constructive-ambiguity',
              'FREUSTANAL17p3-040': 'negative-pregnant'}
    NOT_LISTED = {'FREUSTANAL17p3-026': 'definition-that-sweeps-in-bystanders',
                  'FREUSTANAL17p6-064': 'uncovered-close-substitute'}
    ALL = sorted(list(LISTED) + list(NOT_LISTED))

    def setUp(self):
        self.tags = expected()
        self.inputs = {r['record_id']: r for r in
                       json.loads(read('knowledge-index', 'agents', 'tagger',
                                       'examples', 'input.json'))}

    def test_all_four_are_examples(self):
        for rid in self.ALL:
            self.assertIn(rid, self.tags, rid)
            self.assertIn(rid, self.inputs, rid)

    def test_the_two_that_fit_name_the_pattern(self):
        for rid, pid in self.LISTED.items():
            self.assertIn(pid, patterns_of(self.tags[rid]), rid)

    def test_the_two_that_do_not_fit_leave_it_out(self):
        for rid, pid in self.NOT_LISTED.items():
            self.assertNotIn(pid, patterns_of(self.tags[rid]), rid)

    def test_a_record_that_leaves_a_near_fit_out_carries_the_mechanism(self):
        """Close-match rule 2. Otherwise leaving the pattern out would lose the record."""
        for rid in self.NOT_LISTED:
            t = self.tags[rid]
            self.assertIn('pattern_evidence', t['roles'], rid)
            self.assertTrue(t['novel_mechanism'].strip(), rid)
            self.assertIn('Nearest pattern', t['note'], rid)

    def test_all_four_are_pattern_evidence(self):
        """If the listed ones were evidence and the others were not, the four would teach the
        role test rather than the pattern match."""
        for rid in self.ALL:
            self.assertIn('pattern_evidence', self.tags[rid]['roles'], rid)

    def test_no_answer_contradicts_an_older_example(self):
        """A round 7 agent found that an earlier draft of the FREUSTANAL17p3-040 note said
        `omitted-case` needs a court to treat a silence as deliberate, while the older example
        FREUSTANAL17p2-007 lists `omitted-case` with no court doing so."""
        older = self.tags['FREUSTANAL17p2-007']
        self.assertIn('omitted-case', patterns_of(older))
        self.assertNotIn('omitted-case', self.tags['FREUSTANAL17p3-040']['note'].split('.')[0])
        self.assertNotIn('needs a silence', self.tags['FREUSTANAL17p3-040']['note'])

    def test_the_answers_are_valid(self):
        batch = [self.inputs[r] for r in self.ALL]
        lines = [json.dumps(self.tags[r], ensure_ascii=False) for r in self.ALL]
        self.assertEqual(check_tags.check(batch, lines, check_tags.pattern_ids()), [])


class TheControlledComparison(unittest.TestCase):
    """Rounds 6 and 7 tagged the same twenty records, the first with rule 8 and the second
    without. The numbers in the docstring and in the decision log are recomputed here, so a
    later edit cannot quietly leave them describing something else."""

    def setUp(self):
        self.skip = set(expected())
        self.r6 = (tags(os.path.join(PILOT, 'round6', 'pilot-loophole-001.jsonl')),
                   tags(os.path.join(PILOT, 'round6', 'pilot-check-006.jsonl')))
        self.r7 = (tags(os.path.join(PILOT, 'round7', 'run-a.jsonl')),
                   tags(os.path.join(PILOT, 'round7', 'run-b.jsonl')))

    def test_both_rounds_are_kept(self):
        for part in (('round6', 'pilot-loophole-001.jsonl'), ('round6', 'pilot-check-006.jsonl'),
                     ('round6', 'pilot-check-006.sample.json'), ('round7', 'run-a.jsonl'),
                     ('round7', 'run-b.jsonl'), ('round7', 'batch-20.json')):
            self.assertTrue(os.path.exists(os.path.join(PILOT, *part)), part)

    def test_the_two_rounds_cover_the_same_records(self):
        """Without this the comparison would be two different samples and would show nothing."""
        with open(os.path.join(PILOT, 'round7', 'batch-20.json'), encoding='utf-8') as handle:
            seven = {r['record_id'] for r in json.load(handle)}
        self.assertEqual(seven, set(self.r6[1]))
        self.assertEqual(seven, set(self.r7[0]))
        self.assertEqual(seven, set(self.r7[1]))

    def test_with_rule_8_the_pair_disagreed_on_seven_of_twenty(self):
        bad, shared = disagreements(*self.r6, skip=self.skip)
        self.assertEqual(len(shared), 20)
        self.assertEqual(len(bad), 7, sorted(bad))

    def test_without_rule_8_the_pair_disagreed_on_two_of_twenty(self):
        bad, shared = disagreements(*self.r7, skip=self.skip)
        self.assertEqual(len(shared), 20)
        self.assertEqual(len(bad), 2, sorted(bad))

    def test_the_result_clears_the_limit_the_rule_failed(self):
        bad6, _ = disagreements(*self.r6, skip=self.skip)
        bad7, _ = disagreements(*self.r7, skip=self.skip)
        self.assertGreater(100 * len(bad6) / 20.0, 15)
        self.assertLessEqual(100 * len(bad7) / 20.0, 15)

    def test_what_is_left_is_one_run_finding_a_pattern_the_other_did_not(self):
        """Not two readings of one pattern. That difference is recall over a 331 item list, and
        pass 2 of the merge plan is where it is resolved."""
        bad, _ = disagreements(*self.r7, skip=self.skip)
        for rid in bad:
            a = patterns_of(self.r7[0][rid])
            b = patterns_of(self.r7[1][rid])
            self.assertTrue(bool(a) != bool(b), '%s: %s against %s' % (rid, a, b))


class TheConfirmingRound(unittest.TestCase):
    """Round 8: the brief as it stands, an 80 record tagging against a blind 20. Two measures sit
    exactly on their limit, so the numbers are recomputed rather than quoted."""

    def setUp(self):
        self.skip = set(expected())
        self.tagger = tags(os.path.join(PILOT, 'round8', 'pilot-loophole-001.jsonl'))
        self.checker = tags(os.path.join(PILOT, 'round8', 'pilot-check-008.jsonl'))

    def test_the_run_is_kept(self):
        for name in ('pilot-loophole-001.jsonl', 'pilot-check-008.jsonl',
                     'pilot-check-008.sample.json'):
            self.assertTrue(os.path.exists(os.path.join(PILOT, 'round8', name)), name)

    def test_the_whole_batch_was_tagged(self):
        self.assertEqual(len(self.tagger), 80)
        self.assertEqual(len(self.checker), 20)

    def test_the_pattern_match_is_inside_the_limit(self):
        bad, shared = disagreements(self.tagger, self.checker, skip=self.skip)
        self.assertEqual(len(shared), 20)
        self.assertLessEqual(100 * len(bad) / float(len(shared)), 15)

    def test_the_roles_are_inside_their_limits(self):
        shared = [i for i in self.checker if i in self.tagger and i not in self.skip]
        for role in ('pattern_evidence', 'cue', 'statement_of_law', 'technique'):
            n = sum(1 for i in shared
                    if (role in self.tagger[i]['roles']) != (role in self.checker[i]['roles']))
            self.assertLessEqual(100 * n / float(len(shared)), 10, role)

    def test_what_is_left_is_still_one_sided(self):
        bad, _ = disagreements(self.tagger, self.checker, skip=self.skip)
        for rid in bad:
            a = patterns_of(self.tagger[rid])
            b = patterns_of(self.checker[rid])
            self.assertTrue(bool(a) != bool(b), '%s: %s against %s' % (rid, a, b))

    def test_both_rounds_after_rule_8_together_are_inside_the_limit(self):
        """The honest estimate: 20 records is a 5 point step, so the two runs are pooled."""
        seven = (tags(os.path.join(PILOT, 'round7', 'run-a.jsonl')),
                 tags(os.path.join(PILOT, 'round7', 'run-b.jsonl')))
        b7, s7 = disagreements(*seven, skip=self.skip)
        b8, s8 = disagreements(self.tagger, self.checker, skip=self.skip)
        self.assertEqual(len(s7) + len(s8), 40)
        self.assertLessEqual(100 * (len(b7) + len(b8)) / 40.0, 15)


class TheLevelOfASiblingRecord(unittest.TestCase):
    """The round 8 tagger found the answer key split one family of records across the field that
    decides where the tool reports a finding (decision D17)."""

    def test_the_two_siblings_agree(self):
        e = expected()
        self.assertEqual(e['FREUSTANAL17p6-064']['level'],
                         e['FREUSTANAL17p6-065']['level'])

    def test_a_response_to_a_working_law_is_bigger_picture(self):
        self.assertEqual(expected()['FREUSTANAL17p6-064']['level'], 'bigger_picture')

    def test_the_note_says_why(self):
        self.assertIn('FREUSTANAL17p6-065', expected()['FREUSTANAL17p6-064']['note'])


class TheBriefStandsAlone(unittest.TestCase):
    """A helper agent is given its own folder and nothing else, so a reference to a repository
    file is a reference it cannot follow. A round 8 agent reported one."""

    def test_no_reference_to_a_repository_file(self):
        brief = read('knowledge-index', 'agents', 'tagger', 'BRIEF.md')
        self.assertNotIn('docs/', brief)
        self.assertNotIn('.md`', brief)

    def test_support_stands_alone(self):
        brief = read('knowledge-index', 'agents', 'tagger', 'BRIEF.md')
        self.assertIn('never combine it with another', brief)

    def test_the_checker_refuses_a_combined_support_link(self):
        """The round 8 tagger reported the ambiguity and predicted the four links it had written
        this way. The brief now says support stands alone and the checker holds it."""
        batch = json.loads(read('knowledge-index', 'agents', 'tagger', 'examples', 'input.json'))
        pid = sorted(check_tags.pattern_ids())[0]
        tag = {'record_id': batch[0]['record_id'], 'roles': ['pattern_evidence'],
               'patterns': [{'id': pid, 'adds': ['cue', 'support'], 'why': 'both at once'}],
               'level': 'text', 'novel_mechanism': '', 'technique': '', 'law': None,
               'state_only': 'no', 'plantable': 'no', 'changed_since_source': 'no',
               'cleanup': '', 'note': ''}
        out = check_tags.check([batch[0]], [json.dumps(tag)], check_tags.pattern_ids())
        self.assertTrue(any('cannot be combined' in e for e in out), out)
        tag['patterns'][0]['adds'] = ['cue']
        self.assertEqual(check_tags.check([batch[0]], [json.dumps(tag)],
                                          check_tags.pattern_ids()), [])

    def test_the_result_in_use_does_not_combine_support(self):
        """Round 8 only. Earlier rounds were produced before the brief settled this and are kept
        as they were produced, the way round 3 was kept rather than hand corrected: a tag file
        edited to match a rule that did not exist when it ran would measure nothing."""
        import glob
        seen = 0
        for path in glob.glob(os.path.join(PILOT, 'round8', '*.jsonl')):
            with open(path, encoding='utf-8') as handle:
                for line in handle:
                    if not line.strip():
                        continue
                    t = json.loads(line)
                    for link in t['patterns']:
                        if 'support' in link['adds']:
                            seen += 1
                            self.assertEqual(link['adds'], ['support'],
                                             '%s in %s' % (t['record_id'],
                                                           os.path.basename(path)))
        self.assertGreater(seen, 0, 'no support link left to check')

    def test_no_example_combines_support_with_anything(self):
        for rid, tag in expected().items():
            for link in tag['patterns']:
                if 'support' in link['adds']:
                    self.assertEqual(link['adds'], ['support'], rid)


if __name__ == '__main__':
    unittest.main()
