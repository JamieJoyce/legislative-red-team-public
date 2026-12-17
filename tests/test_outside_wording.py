"""A failure outside a bill's wording is pattern evidence. Decision D48, and the brief edits
the wave 1 spot-check forced.

Pass 1 of wave 1 failed two of its five limits. Two thirds of the failure was one question, which
the project lead answered on November 16, 2026: a failure a source describes outside a bill's
wording counts as pattern evidence, because the pattern list already holds 44 patterns for
exactly those failures. The other third was two classes Claude resolved, and three flat
contradictions in the brief that the wave's own agents found.

These tests hold the five things that make the re-tagged brief answerable, so none of them can
quietly stop being true:

  1. The brief carries the project lead's answer, with the evidence that decided it, because a
     helper agent cannot read a decisions log.
  2. It says what the answer does not widen, because an agent that thinks the tool will accuse a
     bill of a filibuster failure will hedge the role.
  3. It keeps a boundary: a remark with no mechanism is still not evidence.
  4. The three contradictions are gone, and what the brief now says is what the checker enforces.
  5. Every class the spot-check split on is taught by a worked example, which is how a judgment
     that resists a written rule is carried (working principle 9.9, decision D33).
"""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'knowledge-index', 'tools'))
import check_tags  # noqa: E402

TAGGER = os.path.join(ROOT, 'knowledge-index', 'agents', 'tagger')


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding='utf-8') as handle:
        return handle.read()


BRIEF = read('knowledge-index', 'agents', 'tagger', 'BRIEF.md')


def examples():
    batch = json.loads(read('knowledge-index', 'agents', 'tagger', 'examples', 'input.json'))
    tags = [json.loads(l) for l in read('knowledge-index', 'agents', 'tagger', 'examples',
                                        'expected.jsonl').split('\n') if l.strip()]
    return {r['record_id']: r for r in batch}, {t['record_id']: t for t in tags}


def patterns_of(tag):
    return {p['id'] for p in tag['patterns']}


# The thirteen records the wave 1 spot-check disagreed on, by the class each one settles.
OUTSIDE_WORDING = ['LUCELEGIPR22p5-062', 'GARDAVOICp1-052', 'OMBCIRCARA23p2-069',
                   'YANDFESTBABMp2-003', 'LUCELEGIPR22p12-018', 'BRESGLUCSIFT14p1-048']
NOT_EVIDENCE = 'KAPLRULEVSp4-048'
OPACITY = ['GEORGUIDTRIA-043', 'SEIDASSELMFLp6-005', 'USCOUREFDCLR24p1-064']
THROUGH_A_CRITIQUE = ['WEISLINEDDAEp1-037', 'WEISLINEDDAEp1-049', 'SUTHSTATSC04p6-047']
ALL_NEW = OUTSIDE_WORDING + [NOT_EVIDENCE] + OPACITY + THROUGH_A_CRITIQUE


class TheBriefCarriesTheAnswer(unittest.TestCase):
    """A helper agent's folder holds the brief and nothing else, so a decision that bears on its
    judgment has to be inside the brief, with the evidence that decided it."""

    def test_the_widened_test_is_stated(self):
        self.assertIn("A failure the source describes outside a bill's wording counts as well",
                      BRIEF)

    def test_it_cites_the_decision_and_its_date(self):
        self.assertIn('decision D48', BRIEF)
        self.assertIn('November 16, 2026, decision D48', BRIEF)

    def test_it_carries_the_evidence_that_decided_it(self):
        """44 patterns, verified against the library before the question was put."""
        self.assertIn('44 patterns', BRIEF)
        for group in ('`process`', '`evidence`', '`market`'):
            self.assertIn(group, BRIEF)

    def test_the_counted_families_are_the_real_ones(self):
        lib = json.loads(read('knowledge-index', 'existing_patterns.json'))['patterns']
        counts = {}
        for p in lib:
            counts[p['family']] = counts.get(p['family'], 0) + 1
        self.assertEqual(counts['process'], 22)
        self.assertEqual(counts['evidence'], 13)
        self.assertEqual(counts['market'], 9)
        self.assertEqual(counts['process'] + counts['evidence'] + counts['market'], 44)
        self.assertEqual(len(lib), 331)

    def test_all_four_kinds_are_named(self):
        for kind in ('how a bill is made or handled',
                     'how a court reads a statute',
                     'how an analysis a bill prescribes misleads',
                     'how people, firms or governments respond'):
            self.assertIn(kind, BRIEF, kind)

    def test_it_says_what_the_answer_does_not_widen(self):
        """Decision D39: such a pattern reaches a reader as a cue and never as a claim that the
        bill fails. Without this an agent hedges the role to avoid an accusation it is not making."""
        self.assertIn('This does not mean the tool will accuse a bill of such a failure', BRIEF)
        self.assertIn('decision D39', BRIEF)
        self.assertIn('no claim that the bill fails', BRIEF)


class TheBoundaryIsKept(unittest.TestCase):
    """A widened test with no boundary makes every record evidence."""

    def test_a_remark_with_no_mechanism_is_still_excluded(self):
        self.assertIn('nothing is named that a legislature, a court or an analyst does to produce '
                      'it', BRIEF)

    def test_the_negative_example_is_not_evidence(self):
        _, tags = examples()
        t = tags[NOT_EVIDENCE]
        self.assertNotIn('pattern_evidence', t['roles'])
        self.assertEqual(t['patterns'], [])
        self.assertEqual(t['novel_mechanism'], '')
        self.assertEqual(t['level'], '')
        self.assertEqual(t['plantable'], 'no')

    def test_the_negative_example_says_it_is_the_boundary(self):
        _, tags = examples()
        self.assertIn('D48', tags[NOT_EVIDENCE]['note'])


class TheThreeContradictionsAreGone(unittest.TestCase):
    """Each was found by a wave 1 agent reading the brief alone, not by a test."""

    def test_a_standard_link_without_the_role_stands_alone(self):
        self.assertIn('each link carries `standard` alone, with nothing combined with it', BRIEF)

    def test_the_cue_exception_is_named_as_an_exception(self):
        """The old wording called standard links the only exception, which close-match rule 6
        contradicted."""
        self.assertIn('Two kinds of link do not need the role `pattern_evidence`', BRIEF)
        self.assertNotIn('A record whose only pattern links are `standard` links does not need the '
                         'role', BRIEF)

    def test_a_matched_pattern_does_not_empty_the_mechanism_of_a_second_one(self):
        self.assertIn('A pattern that fits a different mechanism in the same record does not make '
                      'this one covered', BRIEF)


class WhatTheBriefSaysIsWhatTheCheckerEnforces(unittest.TestCase):
    """The brief is the agent's only guide and the checker is what refuses its output. Where they
    disagree an agent writes a valid answer that is rejected, which is how both of this wave's two
    check failures happened."""

    def tag(self, **kw):
        base = {'record_id': 'R', 'roles': ['technique'], 'patterns': [], 'level': '',
                'novel_mechanism': '', 'technique': 'do a thing', 'law': None, 'state_only': 'no',
                'plantable': 'no', 'changed_since_source': 'no', 'cleanup': '', 'note': ''}
        base.update(kw)
        return base

    def errors(self, tag):
        batch = [{'record_id': 'R'}]
        return check_tags.check(batch, [json.dumps(tag)], {'p'})

    def test_a_standard_link_alone_passes_without_the_role(self):
        self.assertEqual(self.errors(self.tag(
            patterns=[{'id': 'p', 'adds': ['standard'], 'why': 'the rule it breaches'}])), [])

    def test_a_combined_standard_link_is_refused_without_the_role(self):
        self.assertTrue(self.errors(self.tag(
            patterns=[{'id': 'p', 'adds': ['standard', 'example'], 'why': 'both'}])))

    def test_a_combined_standard_link_passes_with_the_role(self):
        self.assertEqual(self.errors(self.tag(
            roles=['pattern_evidence'], technique='', level='text',
            patterns=[{'id': 'p', 'adds': ['standard', 'example'], 'why': 'both'}])), [])

    def test_a_cue_link_needs_the_role_cue(self):
        self.assertTrue(self.errors(self.tag(
            patterns=[{'id': 'p', 'adds': ['cue'], 'why': 'sharpens the check'}])))

    def test_a_cue_record_carries_no_other_kind_of_link(self):
        self.assertTrue(self.errors(self.tag(
            roles=['cue'], technique='',
            patterns=[{'id': 'p', 'adds': ['cue'], 'why': 'sharpens the check'},
                      {'id': 'p', 'adds': ['standard'], 'why': 'the rule it breaches'}])))


class EveryDisputedClassIsTaughtByAnExample(unittest.TestCase):
    """Working principle 9.9 and decision D33: where a judgment resists being stated as a rule it
    is taught by worked examples. Round 6 of the pilot measured what the rule costs instead."""

    def setUp(self):
        self.inputs, self.tags = examples()

    def test_all_thirteen_are_examples_in_both_files(self):
        self.assertEqual(len(ALL_NEW), 13)
        for rid in ALL_NEW:
            self.assertIn(rid, self.inputs, rid)
            self.assertIn(rid, self.tags, rid)

    def test_the_example_input_is_the_record_view_an_agent_would_see(self):
        """An example whose input differs from a batch view teaches on a record that does not
        exist. The views come from the committed sample of the wave."""
        drawn = {r['record_id']: r
                 for r in json.loads(read('knowledge-index', 'merge', 'wave1', 'pass1',
                                          'check.sample.json'))}
        for rid in ALL_NEW:
            self.assertEqual(self.inputs[rid], drawn[rid], rid)

    def test_an_outside_wording_failure_is_evidence(self):
        for rid in OUTSIDE_WORDING:
            self.assertIn('pattern_evidence', self.tags[rid]['roles'], rid)

    def test_each_one_reaches_a_later_pass(self):
        """Evidence with no pattern link and no mechanism reaches no pass (decision D31)."""
        for rid in OUTSIDE_WORDING + OPACITY + THROUGH_A_CRITIQUE:
            t = self.tags[rid]
            self.assertTrue(t['novel_mechanism'].strip() or
                            [x for x in t['patterns'] if x['adds'] != ['standard']], rid)

    def test_the_two_without_a_pattern_carry_a_mechanism_a_bill_could_repeat(self):
        """Written as what a legislature does, never as a fact about 1922 or about one episode."""
        for rid in ('LUCELEGIPR22p5-062', 'YANDFESTBABMp2-003'):
            m = self.tags[rid]['novel_mechanism']
            self.assertTrue(m.strip(), rid)
            self.assertLess(len(m.split()), 12, rid)
            self.assertEqual(m, m.lower(), rid)

    def test_the_cue_or_evidence_record_is_settled_as_evidence(self):
        """compare_tags counts this kind of difference against two limits at once, because it
        decides whether the thing reaches a reader as a finding or as something to look at."""
        t = self.tags['LUCELEGIPR22p12-018']
        self.assertIn('pattern_evidence', t['roles'])
        self.assertNotIn('cue', t['roles'])
        self.assertIn('title-or-heading-at-odds-with-the-text', patterns_of(t))

    def test_the_opacity_records_are_evidence_and_the_rule_allows_it(self):
        self.assertIn('a reader who cannot tell what the rule requires or cannot see a condition '
                      'on which it turns', BRIEF)
        for rid in OPACITY:
            self.assertIn('pattern_evidence', self.tags[rid]['roles'], rid)

    def test_a_style_correction_with_no_consequence_is_still_only_a_standard(self):
        self.assertIn('A style correction that shows the faulty form and the fix but no '
                      'consequence at all stays a `standard` link', BRIEF)

    def test_the_two_surplus_word_examples_are_still_not_evidence(self):
        """The negative side of close-match rule 5, written before the fourth consequence was
        added. A needless word is redundant and does not make the rule unreadable, so these two
        must not drift across the line when opacity became a consequence."""
        for rid in ('HOLC22p1-097', 'HOLC22p1-092'):
            t = self.tags[rid]
            self.assertNotIn('pattern_evidence', t['roles'], rid)
            self.assertEqual([x['adds'] for x in t['patterns']], [['standard']], rid)

    def test_a_critique_is_read_through_to_its_mechanism(self):
        for rid in THROUGH_A_CRITIQUE:
            self.assertIn('pattern_evidence', self.tags[rid]['roles'], rid)

    def test_no_rule_was_written_for_the_critique_class(self):
        """The class is taught by its three examples. A rule written for a judgment like this one
        doubled the pilot's disagreement (decision D33)."""
        self.assertNotIn('a critique of a legal doctrine', BRIEF)
        self.assertIn('**Close matches.** Seven rules settle', BRIEF)

    def test_every_new_answer_explains_itself(self):
        """With the reasoning in the note, an agent can follow the answer without the decisions
        log it cannot read."""
        for rid in ALL_NEW:
            self.assertGreater(len(self.tags[rid]['note']), 120, rid)

    def test_the_answers_are_valid(self):
        batch = json.loads(read('knowledge-index', 'agents', 'tagger', 'examples', 'input.json'))
        lines = [l for l in read('knowledge-index', 'agents', 'tagger', 'examples',
                                 'expected.jsonl').split('\n') if l.strip()]
        self.assertEqual(check_tags.check(batch, lines, check_tags.pattern_ids()), [])


class TheLevelFieldKeepsItsMeaning(unittest.TestCase):
    """A failure outside a bill's wording often fits neither of the two level definitions. The
    brief says to choose the nearer one and record that neither fits, so the figure can be counted
    rather than guessed at later."""

    def test_the_brief_says_what_to_do_when_neither_fits(self):
        self.assertIn('Level: neither fits', BRIEF)

    def test_it_says_the_reporting_question_does_not_move_the_answer(self):
        self.assertIn('what a reader is eventually shown is decided by the pattern and not by this '
                      'field', BRIEF)

    def test_the_example_that_had_to_choose_says_so(self):
        _, tags = examples()
        self.assertIn('Level: neither fits', tags['LUCELEGIPR22p5-062']['note'])


if __name__ == '__main__':
    unittest.main()
