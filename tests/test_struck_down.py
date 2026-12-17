"""A statute a court struck down is read for its mechanism, not its holding. Decision D31.

The question that produced this file was escalated to the project lead as an open decision and
turned out to have been answered on November 13 by D16. These tests hold the three things that
made it answerable, so none of them can quietly stop being true:

  1. The tagger brief names the class, so a reader of the brief alone draws the line.
  2. A pattern has nowhere to put a claim about today's law, which is why a pattern built from a
     voided act asserts nothing about today's law.
  3. A record marked as evidence always carries something a later pass can use.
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

TAGGER = os.path.join(ROOT, 'knowledge-index', 'agents', 'tagger')


def text(*parts):
    with open(os.path.join(ROOT, *parts), encoding='utf-8') as handle:
        return handle.read()


def examples():
    batch = json.loads(text('knowledge-index', 'agents', 'tagger', 'examples', 'input.json'))
    lines = [l for l in text('knowledge-index', 'agents', 'tagger',
                             'examples', 'expected.jsonl').split('\n') if l.strip()]
    return batch, [json.loads(l) for l in lines]


UNITS = ['', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine']
TENS = ['', 'ten', 'twenty', 'thirty', 'forty', 'fifty', 'sixty', 'seventy', 'eighty', 'ninety']


def words_to_number():
    """Every number name from one to ninety-nine, so that adding a worked example never means
    editing this table. It was a fixed list and went stale the first time the count passed it."""
    out = {}
    for n in range(1, 100):
        ten, unit = divmod(n, 10)
        if ten and unit:
            out['%s-%s' % (TENS[ten], UNITS[unit])] = n
        else:
            out[TENS[ten] if ten else UNITS[unit]] = n
    return out


WORDS = words_to_number()


class TheBriefNamesTheClass(unittest.TestCase):
    """Round 4 split 25 percent on this class because the brief was silent on it."""

    BRIEF = None

    def setUp(self):
        self.BRIEF = text('knowledge-index', 'agents', 'tagger', 'BRIEF.md')

    def test_close_match_rule_seven_exists(self):
        self.assertRegex(self.BRIEF, r'(?m)^  7\. A statute a court struck down')

    def test_the_stated_number_of_close_match_rules_is_the_real_one(self):
        """The count is written out in words and the rules are numbered. They drifted apart the
        first time a rule was added, so the test counts rather than matching a word."""
        m = re.search(r'\*\*Close matches\.\*\* ([A-Z][a-z]+) rules settle', self.BRIEF)
        self.assertIsNotNone(m, 'the brief no longer says how many close-match rules it has')
        self.assertIn(m.group(1).lower(), WORDS, m.group(1))
        numbered = re.findall(r'(?m)^  (\d+)\. ', self.BRIEF)
        self.assertEqual(WORDS[m.group(1).lower()], len(numbered), numbered)

    def test_the_rule_states_the_mechanism_test_and_both_sides_of_it(self):
        rule = self.BRIEF[self.BRIEF.index('  7. A statute a court struck down'):]
        rule = rule[:rule.index('\n- `level`')]
        self.assertIn('mechanism, not for its holding', rule)
        self.assertIn('`pattern_evidence`', rule)
        self.assertIn('`statement_of_law`', rule)
        self.assertIn('bare holding', rule)

    def test_the_rule_cites_the_decision_that_already_answered_it(self):
        """D31 applies D16. A later reader must be able to find that out from the brief."""
        rule = self.BRIEF[self.BRIEF.index('  7. A statute a court struck down'):]
        rule = rule[:rule.index('\n- `level`')]
        self.assertIn('D16', rule)
        self.assertIn('D31', rule)

    def test_a_moved_doctrine_is_not_a_reason_to_refuse_the_record(self):
        rule = self.BRIEF[self.BRIEF.index('  7. A statute a court struck down'):]
        rule = rule[:rule.index('\n- `level`')]
        self.assertIn('changed_since_source', rule)

    def test_the_stated_example_count_is_the_real_one(self):
        """This count went stale once already, and an agent found it rather than the tests."""
        batch, _ = examples()
        m = re.search(r'`examples/input\.json` holds ([a-z-]+) records', self.BRIEF)
        self.assertIsNotNone(m, 'the brief no longer states how many examples it has')
        self.assertIn(m.group(1), WORDS, m.group(1))
        self.assertEqual(WORDS[m.group(1)], len(batch))


class TheTwoWorkedExamples(unittest.TestCase):
    """One record on each side of rule 7, both from the batch that split."""

    WITH_MECHANISM = 'FREUSTANAL17p5-012'
    BARE_HOLDING = 'FREUSTANAL17p5-052'

    def setUp(self):
        self.batch, self.tags = examples()
        self.by_id = {t['record_id']: t for t in self.tags}
        self.inputs = {r['record_id']: r for r in self.batch}

    def test_both_records_are_examples(self):
        for rid in (self.WITH_MECHANISM, self.BARE_HOLDING):
            self.assertIn(rid, self.by_id, rid)
            self.assertIn(rid, self.inputs, rid)

    def test_the_record_with_a_mechanism_is_evidence(self):
        t = self.by_id[self.WITH_MECHANISM]
        self.assertIn('pattern_evidence', t['roles'])
        self.assertTrue(t['novel_mechanism'].strip(),
                        'the mechanism is what pass 3 reads, so it cannot be empty')

    def test_the_mechanism_describes_what_the_legislature_did(self):
        """Not what the court held. A holding in this field would make the pattern a legal claim."""
        m = self.by_id[self.WITH_MECHANISM]['novel_mechanism'].lower()
        for word in ('void', 'unconstitutional', 'held', 'struck'):
            self.assertNotIn(word, m, m)

    def test_the_bare_holding_is_not_evidence(self):
        t = self.by_id[self.BARE_HOLDING]
        self.assertNotIn('pattern_evidence', t['roles'])
        self.assertEqual(t['roles'], ['statement_of_law'])
        self.assertEqual(t['patterns'], [])
        self.assertEqual(t['novel_mechanism'], '')

    def test_the_two_records_differ_in_the_way_the_rule_turns_on(self):
        """The rule turns on whether the record states a mechanism. If both inputs looked the
        same, the pair would teach nothing."""
        a = self.inputs[self.WITH_MECHANISM]['failure_mode']
        b = self.inputs[self.BARE_HOLDING]['failure_mode']
        self.assertTrue(a.strip())
        self.assertIn('of the described kind', b,
                      'the bare-holding example no longer holds boilerplate in failure_mode')

    def test_both_notes_point_at_the_rule(self):
        for rid in (self.WITH_MECHANISM, self.BARE_HOLDING):
            self.assertIn('rule 7', self.by_id[rid]['note'], rid)

    def test_the_examples_are_valid_answers(self):
        lines = [json.dumps(t, ensure_ascii=False) for t in self.tags]
        self.assertEqual(check_tags.check(self.batch, lines, check_tags.pattern_ids()), [])


class APatternCannotCarryAClaimAboutLaw(unittest.TestCase):
    """The fact the whole decision rests on. If a field for one is ever added, the reasoning in
    D31 stops holding and this test is the place that says so."""

    CLAIMY = ('law', 'laws', 'legal', 'authority', 'authorities', 'holding', 'holdings',
              'unconstitutional', 'valid', 'invalid', 'status', 'rule_as_stated')

    def setUp(self):
        self.patterns = json.loads(text('knowledge-index', 'existing_patterns.json'))['patterns']

    def test_there_are_still_three_hundred_and_thirty_one(self):
        self.assertEqual(len(self.patterns), 331)

    def test_no_pattern_has_a_field_for_a_claim_about_law(self):
        for p in self.patterns:
            for key in p:
                self.assertNotIn(key.lower(), self.CLAIMY, '%s: %s' % (p['id'], key))

    EVERY = {'id', 'name', 'family', 'detect', 'origin', 'headings',
             'plain', 'cues', 'fix', 'check'}
    SOME = {'ex_ai', 'ex_other', 'cand', 'src', 'url', 'verified'}

    def test_every_pattern_has_the_ten_the_decision_names(self):
        for p in self.patterns:
            self.assertTrue(self.EVERY <= set(p), p['id'])

    def test_no_pattern_has_a_field_the_decision_did_not_account_for(self):
        """D31 reasons from what these entries can hold. A new field is a reason to re-read it."""
        for p in self.patterns:
            self.assertTrue(set(p) <= self.EVERY | self.SOME,
                            '%s: %s' % (p['id'], sorted(set(p) - self.EVERY - self.SOME)))

    def test_the_provenance_fields_name_where_a_pattern_was_found(self):
        """src and url cite court cases, which is why rules 3.18 and 8.6 exist. They say where
        the pattern came from, not what the law is, so the reasoning in D31 still holds."""
        cands = [p for p in self.patterns if p.get('cand')]
        self.assertGreater(len(cands), 100)
        self.assertTrue(any('Lockhart' in p.get('src', '') for p in cands),
                        'the case-citing candidate patterns went missing')


class EvidenceMustReachAPass(unittest.TestCase):
    """Tagging the class statement_of_law alone would not have reclassified it. It would have
    kept it out of the library, because pass 3 reads only the mechanism phrases. The checker now
    refuses the shape that goes nowhere."""

    def run_one(self, **over):
        batch, _ = examples()
        rec = batch[0]
        tag = {'record_id': rec['record_id'], 'roles': ['pattern_evidence'], 'patterns': [],
               'level': 'text', 'novel_mechanism': 'a mechanism', 'technique': '', 'law': None,
               'state_only': 'no', 'plantable': 'no', 'changed_since_source': 'no',
               'cleanup': '', 'note': ''}
        tag.update(over)
        return check_tags.check([rec], [json.dumps(tag)], check_tags.pattern_ids())

    def test_the_normal_shape_passes(self):
        self.assertEqual(self.run_one(), [])

    def test_evidence_with_nothing_usable_is_refused(self):
        out = self.run_one(novel_mechanism='')
        self.assertTrue(any('would reach no pass' in e for e in out), out)

    def test_a_pattern_link_is_enough_on_its_own(self):
        pid = sorted(check_tags.pattern_ids())[0]
        self.assertEqual(self.run_one(
            novel_mechanism='',
            patterns=[{'id': pid, 'adds': ['case'], 'why': 'the record reports a case of it'}]), [])

    def test_a_standard_link_is_not_enough(self):
        """A standard link is stored apart and the library build never reads it (D15)."""
        pid = sorted(check_tags.pattern_ids())[0]
        out = self.run_one(
            novel_mechanism='',
            patterns=[{'id': pid, 'adds': ['standard'], 'why': 'the rule this pattern breaches'}])
        self.assertTrue(any('would reach no pass' in e for e in out), out)

    def test_every_committed_tag_file_satisfies_it(self):
        """371 rows were written before this refusal existed. None of them break it."""
        import glob
        seen = 0
        for path in glob.glob(os.path.join(ROOT, 'knowledge-index', 'merge', 'pilot',
                                           'round*', '*.jsonl')):
            with open(path, encoding='utf-8') as handle:
                for line in handle:
                    if not line.strip():
                        continue
                    t = json.loads(line)
                    if 'pattern_evidence' not in t['roles']:
                        continue
                    seen += 1
                    usable = [x for x in t['patterns'] if x.get('adds') != ['standard']]
                    self.assertTrue(usable or t['novel_mechanism'].strip(),
                                    '%s in %s' % (t['record_id'], os.path.basename(path)))
        self.assertGreater(seen, 200, 'the pilot tag files went missing')


class ACaseIsDated(unittest.TestCase):
    """Working principles 3.18 and 8.6. A pattern asserts nothing about today's law, but a reader
    shown a 1917 holding will read one anyway unless the year is on it."""

    def setUp(self):
        self.wp = text('docs', 'working-principles.md')
        self.plan = text('docs', 'm0-merge-plan.md')

    def test_rule_3_18_exists_and_says_what_a_case_is(self):
        self.assertRegex(self.wp, r'(?m)^3\.18 A case the tool reports is a dated account')
        rule = self.wp[self.wp.index('3.18 A case the tool reports'):]
        rule = rule[:rule.index('\n')]
        self.assertIn('never a statement of what the law is now', rule)
        self.assertIn('3.9', rule, 'the law check is what a current claim has to go through')

    def test_rule_8_6_puts_the_year_where_the_case_is(self):
        self.assertRegex(self.wp, r'(?m)^8\.6 A case is labeled with its year')
        rule = self.wp[self.wp.index('8.6 A case is labeled'):]
        rule = rule[:rule.index('\n')]
        self.assertIn('not in a footnote', rule)
        self.assertIn('year is not recorded', rule,
                      'an unknown year must be said out loud, not left blank')

    def test_both_rules_leave_the_original_files_alone(self):
        """Repository rule 6: official texts and source files are never edited. A display rule
        that required editing existing_patterns.json would contradict it."""
        for marker in ('3.18 A case the tool reports', '8.6 A case is labeled'):
            rule = self.wp[self.wp.index(marker):]
            rule = rule[:rule.index('\n')]
            self.assertTrue('not the original source files' in rule
                            or 'original files are not edited' in rule, marker)

    def test_the_plan_carries_it_into_the_cases_field(self):
        cases = self.plan[self.plan.index('   - `cases`:'):]
        cases = cases[:cases.index('\n')]
        self.assertIn('year', cases)
        self.assertIn('3.18', cases)

    def test_the_plan_carries_it_into_the_merger_rules(self):
        """Pass 4 was rewritten in full when its agent was built, so this holds the substance of
        D31 rather than a sentence that moved: a case carries its year and its out-of-date flag."""
        section = self.plan[self.plan.index('### Pass 4.'):self.plan.index('### Pass 5.')]
        self.assertIn('with its year and with the out-of-date flag', section)
        self.assertIn('D31', section)

    def test_pass_one_tells_the_tagger_about_the_class(self):
        self.assertIn('2c. **A struck-down statute is read for its mechanism.**', self.plan)
        step = self.plan[self.plan.index('2c. **A struck-down statute'):]
        step = step[:step.index('\n')]
        self.assertIn('D16', step)


class TheDecisionIsRecorded(unittest.TestCase):
    def setUp(self):
        self.d = text('docs', 'decisions.md')

    def test_d31_is_there(self):
        self.assertIn('### D31. A statute struck down is read for its mechanism', self.d)

    def test_d31_says_d16_had_already_decided_it(self):
        entry = self.d[self.d.index('### D31.'):]
        entry = entry[:entry.index('## M0 progress')]
        self.assertIn('D16', entry)
        self.assertIn("project lead's words", entry.lower() + entry)

    def test_d16_still_says_what_d31_relies_on(self):
        entry = self.d[self.d.index('### D16.'):self.d.index('### D17.')]
        self.assertIn('wherever the source found it', entry)
        self.assertIn('could repeat the mechanism', entry)


if __name__ == '__main__':
    unittest.main()
