"""Pass 4 of the merge: the merger agent, its answer key and its checker.

This is the pass that produces what the tool reads. A finding shown to a user will cite a quote
written here and a fix chosen here, so two things matter more than anything else, and both are
enforced rather than asked for: every quote appears word for word in its record, and no field of
the pattern itself is rewritten.

The lessons carried forward: the worked examples come from different families than the work, so no
agent writes out an answer key it was handed; the example input is generated from a manifest of
pattern ids rather than committed, because it would otherwise embed the sources' own words; the
brief cites no repository path; and the mechanical fields are filled by the build script rather
than asked of an agent, because an agent asked for a mechanical field spends judgment where none
is needed.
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
import check_merge  # noqa: E402
import pass4_tasks  # noqa: E402

AGENT = os.path.join(ROOT, 'knowledge-index', 'agents', 'merger')
DASHES = (chr(0x2014), chr(0x2013))


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding='utf-8') as handle:
        return handle.read()


def key():
    return [json.loads(l) for l in
            read('knowledge-index', 'agents', 'merger', 'examples',
                 'expected.jsonl').split('\n') if l.strip()]


def example_task():
    with tempfile.TemporaryDirectory() as d:
        pass4_tasks.build_examples(d)
        with open(os.path.join(d, 'all.json'), encoding='utf-8') as handle:
            return json.load(handle)


def example_task_index():
    with tempfile.TemporaryDirectory() as d:
        return pass4_tasks.build_examples(d)


class TheFolderIsComplete(unittest.TestCase):
    def test_the_parts_exist(self):
        for name in ('BRIEF.md', 'input.schema.json', 'output.schema.json',
                     os.path.join('examples', 'patterns.json'),
                     os.path.join('examples', 'expected.jsonl')):
            self.assertTrue(os.path.exists(os.path.join(AGENT, name)), name)

    def test_the_brief_stands_alone(self):
        brief = read('knowledge-index', 'agents', 'merger', 'BRIEF.md')
        self.assertNotIn('docs/', brief)
        self.assertNotIn('knowledge-index/', brief)

    def test_the_brief_puts_the_quote_rule_first_among_the_rules(self):
        """It is the rule most likely to be broken by an agent trying to be helpful."""
        brief = read('knowledge-index', 'agents', 'merger', 'BRIEF.md')
        self.assertIn('Every quote is exact', brief)
        self.assertIn('most likely to be broken by being helpful', brief)
        self.assertIn('never change any of these', brief.lower())

    def test_the_brief_forbids_judging_currency(self):
        """A later pass checks each statement of law against a modern authority. Anything the
        merger wrote about currency would be a claim nobody had verified."""
        brief = read('knowledge-index', 'agents', 'merger', 'BRIEF.md')
        # The brief wraps this sentence, so match a fragment that cannot straddle the break.
        self.assertIn('Do not say whether', brief)
        self.assertIn('nobody has verified', brief)

    def test_the_brief_defers_to_its_examples(self):
        brief = read('knowledge-index', 'agents', 'merger', 'BRIEF.md')
        self.assertIn('they carry more weight than', brief)


class TheMechanicalFieldsAreNotAskedOfAnAgent(unittest.TestCase):
    """origin, scope, provenance and eval are each derivable from the records, so the build script
    fills them. An agent asked for a mechanical field can get it wrong for no gain."""

    FILLED = ('origin', 'scope', 'provenance', 'eval')

    def test_the_task_carries_them_filled(self):
        for task in example_task()['tasks']:
            for item in task['patterns']:
                for field in self.FILLED:
                    self.assertIn(field, item['filled'], field)

    def test_the_output_shape_does_not_contain_them(self):
        schema = json.loads(read('knowledge-index', 'agents', 'merger', 'output.schema.json'))
        for field in self.FILLED:
            self.assertNotIn(field, schema['properties'], field)

    def test_the_checker_refuses_an_entry_that_rewrites_a_pattern_field(self):
        task = example_task()
        entries = key()
        entries[0]['plain'] = 'a rewritten description'
        out = check_merge.check(task, [json.dumps(e) for e in entries])
        # The key check fires first and says the keys differ; the field check is the backstop
        # for an entry that is otherwise well formed. Either refusal is the right outcome.
        self.assertTrue(any('plain' in e for e in out), out)


class TheWorkedExamplesAgainstTheLiveWork(unittest.TestCase):
    """The examples are not outside the work, and this class says so with a number.

    The examples are built from the pilot's links, so no agent is ever shown a record it has to
    judge. But each example entry names a pattern id and states that pattern's `level`, and five
    of the six ids are patterns wave 1's own pass 4 merged from its own different links. For
    those five, both the kept run and the blind run were shown `text` before they decided, and
    they both answered `text`, so their agreement measures nothing. The five patterns where the
    two runs actually differ are a different set, none of them shared.

    A `Merge symbolic` agent reported this unprompted on November 16, 2026, after noticing that
    its task gave `title-or-heading-at-odds-with-the-text` 23 links and no standard link while
    the example entry for that same id was built from one link and one standard link.

    These tests hold the truth rather than the wish. The guard for the next wave is that
    pass4_tasks reports the overlap when it builds a task, which is tested below and which no
    one can now build a wave without seeing.
    """

    EXAMPLE_FAMILIES = {'actors', 'symbolic', 'conflict', 'delegation'}
    WAVE1_SHARED = ['coi-personal-money', 'coi-revolving-door', 'duty-with-no-named-actor',
                    'title-or-heading-at-odds-with-the-text', 'vagueness-and-delegation']

    def test_five_of_the_six_example_patterns_are_live_in_wave_1(self):
        merged = set()
        folder = os.path.join(ROOT, 'knowledge-index', 'merge', 'wave1', 'pass4', 'merged')
        for name in sorted(os.listdir(folder)):
            if name.endswith('.jsonl'):
                with open(os.path.join(folder, name), encoding='utf-8') as handle:
                    for line in handle:
                        if line.strip():
                            merged.add(json.loads(line)['pattern_id'])
        self.assertEqual(sorted(pass4_tasks.example_patterns() & merged), self.WAVE1_SHARED)

    def test_both_runs_were_shown_text_for_each_shared_pattern(self):
        """What the contamination actually handed them, so the figure cannot be read as agreement."""
        example = {}
        with open(os.path.join(AGENT, 'examples', 'expected.jsonl'), encoding='utf-8') as handle:
            for line in handle:
                if line.strip():
                    entry = json.loads(line)
                    example[entry['pattern_id']] = entry['level']
        for pid in self.WAVE1_SHARED:
            self.assertEqual(example[pid], 'text', pid)
            for folder in ('merged', 'blind'):
                self.assertEqual(self.level(folder, pid), 'text', (folder, pid))

    def level(self, folder, pid):
        base = os.path.join(ROOT, 'knowledge-index', 'merge', 'wave1', 'pass4', folder)
        for name in sorted(os.listdir(base)):
            if not name.endswith('.jsonl'):
                continue
            with open(os.path.join(base, name), encoding='utf-8') as handle:
                for line in handle:
                    if line.strip():
                        entry = json.loads(line)
                        if entry['pattern_id'] == pid:
                            return entry['level']
        return None

    def test_the_task_builder_reports_the_overlap(self):
        """The guard for wave 2: a task cannot be built without the overlap being named."""
        self.assertEqual(pass4_tasks.shared_with_examples(self.WAVE1_SHARED), self.WAVE1_SHARED)
        index = example_task_index()
        self.assertIn('shared_with_examples', index)

    def test_it_reports_nothing_where_there_is_no_overlap(self):
        """A warning that always fires is not a warning."""
        self.assertEqual(pass4_tasks.shared_with_examples(['no-such-pattern']), [])
        self.assertEqual(pass4_tasks.shared_with_examples([]), [])

    def test_the_manifest_names_its_families_and_patterns(self):
        with open(os.path.join(AGENT, 'examples', 'patterns.json'), encoding='utf-8') as handle:
            man = json.load(handle)
        self.assertIn('never edited', man['why'])
        self.assertEqual(set(man['families']), self.EXAMPLE_FAMILIES)
        self.assertEqual(len(man['pattern_ids']), len(key()))

    def test_no_generated_copy_is_committed(self):
        self.assertFalse(os.path.exists(os.path.join(AGENT, 'examples', 'tasks.json')))

    def test_the_manifest_rebuilds_the_input_with_whole_records(self):
        for task in example_task()['tasks']:
            for item in task['patterns']:
                for link in item['links']:
                    self.assertTrue(link['record'].get('source', {}).get('statement'))


class TheKeyTeachesTheHardParts(unittest.TestCase):
    def setUp(self):
        self.key = key()
        self.by_id = {e['pattern_id']: e for e in self.key}

    def test_it_holds_a_pattern_whose_only_content_is_a_drafting_note(self):
        """Decision D39: a drafting rule with no consequence is shown to the professional reader
        and is never a finding. Six patterns in the real work are of this shape."""
        only_notes = [e for e in self.key
                      if e['drafting_notes'] and not e['sources'] and not e['cases']]
        self.assertTrue(only_notes, 'the key should show a pattern that gains only a note')

    def test_it_holds_a_surfacing_cue_with_its_question(self):
        surfacing = [c for e in self.key for c in e['added_cues'] if c['surfaces']]
        self.assertTrue(surfacing)
        for c in surfacing:
            self.assertTrue(c['question'].strip(), c['record_id'])

    def test_it_holds_a_case_whose_year_is_left_empty(self):
        """The records were scanned from print and citations are damaged. The brief says give the
        case name, leave out numerals that cannot be read, and never repair a citation."""
        undated = [c for e in self.key for c in e['cases'] if not c['year']]
        self.assertTrue(undated, 'the key should show a case whose year is unreadable')
        for c in undated:
            self.assertTrue(c['may_be_out_of_date'])

    def test_it_holds_a_law_statement_and_a_finding(self):
        """All three pass 4 runs reported these two fields as the least calibrated part of the
        pass, because the first key had neither. The law entry also has to show that currency is
        not judged here."""
        laws = [x for e in self.key for x in e['law']]
        finds = [x for e in self.key for x in e['findings']]
        self.assertTrue(laws, 'the key must show a law statement')
        self.assertTrue(finds, 'the key must show a finding')
        for e in self.key:
            if e['law']:
                self.assertIn('pass 5', e['note'],
                              'the law example must say who decides whether it is still law')

    def test_it_holds_a_tradeoff(self):
        """Usually empty, so the key has to show one or an agent will never write one."""
        self.assertTrue([t for e in self.key for t in e['tradeoffs']])

    def test_it_shows_a_pair_considered_and_rejected_as_duplicates(self):
        """Two records from one list on one page are not duplicates. Saying so in a note is what
        stops the next agent from merging them."""
        self.assertTrue(any('not duplicates' in e['note'] for e in self.key))

    def test_every_quote_is_verbatim_and_the_key_passes_its_checker(self):
        with tempfile.TemporaryDirectory() as d:
            pass4_tasks.build_examples(d)
            r = subprocess.run(
                [sys.executable, os.path.join(ROOT, 'knowledge-index', 'tools', 'check_merge.py'),
                 os.path.join(d, 'all.json'),
                 os.path.join(AGENT, 'examples', 'expected.jsonl')],
                capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_no_note_in_the_key_carries_a_dash(self):
        for e in self.key:
            for dash in DASHES:
                self.assertNotIn(dash, e['note'], e['pattern_id'])


class TheSecondVersionOfTheBrief(unittest.TestCase):
    """The eleven defects pass 4's three runs carried forward. Each is held by what it fixed."""

    def setUp(self):
        self.brief = read('knowledge-index', 'agents', 'merger', 'BRIEF.md')
        self.key = key()

    def test_a_drafting_note_keeps_the_records_cues_fix_and_law(self):
        """It held only the rule, the authority and the locator, so a standard record's own cues,
        fixes and law statements were dropped, against the rule that no detail is cut."""
        schema = json.loads(read('knowledge-index', 'agents', 'merger', 'output.schema.json'))
        props = schema['properties']['drafting_notes']['items']['properties']
        for field in ('cues', 'fix', 'law', 'may_be_out_of_date'):
            self.assertIn(field, props, field)
        notes = [d for e in self.key for d in e['drafting_notes']]
        self.assertTrue(any(d['cues'] for d in notes), 'the key must show a note carrying a cue')
        self.assertTrue(any(d['fix'] for d in notes), 'the key must show a note carrying a fix')

    def test_the_bigger_picture_test_no_longer_catches_every_absence_pattern(self):
        """The old wording made every absence pattern bigger_picture, which D17 cannot have
        meant. Two independent runs arrived at the replacement."""
        self.assertIn('failure of the bill', self.brief)
        self.assertIn('take-up', self.brief)
        self.assertNotIn('would remain even if the bill worked exactly as written, because of what',
                         self.brief)

    def test_level_is_decided_for_a_pattern_with_no_records(self):
        self.assertIn("A pattern with no records at all", self.brief)

    def test_state_only_is_decided_by_one_named_field(self):
        self.assertIn('federal_applicability.level', self.brief)
        self.assertIn('prose elsewhere', self.brief)

    def test_the_field_rules_beat_pass_1s_adds(self):
        self.assertIn('the field rules govern', self.brief)

    def test_the_note_cap_yields_to_what_the_brief_requires(self):
        self.assertIn('as many sentences as the things below need', self.brief)
        self.assertNotIn('at most three sentences', self.brief)

    def test_one_source_line_per_record_is_stated(self):
        self.assertIn('one item per linked record, not per quote', self.brief)

    def test_the_case_and_finding_line_is_drawn(self):
        self.assertIn('line between a case and a finding', self.brief)

    def test_a_tradeoff_is_not_an_exception_restating_the_rule(self):
        self.assertIn('only restates how', self.brief)

    def test_an_absence_cue_does_not_surface(self):
        self.assertIn('absence of something does not surface', self.brief)

    def test_the_checked_fields_list_mentions_the_note_fields(self):
        """The defect this held was that the checked list omitted the drafting note's own fields.

        It was held by asserting the sentence "every cue and every `rule_as_stated` inside a
        drafting note". Eleven of wave 1's eighteen pass 4 agents then reported that same
        sentence as ambiguous: every cue anywhere, or only a drafting note's? The sentence is
        replaced by a table that names every checked field and the places each may be taken from,
        so the original defect stays fixed and the ambiguity goes with it.
        """
        for field in ('`sources.quote`', '`added_cues.cue`', '`law.rule_as_stated`',
                      '`drafting_notes.rule`', '`drafting_notes.fix`',
                      'each `drafting_notes.cues` entry',
                      'each `rule_as_stated` inside a drafting note'):
            self.assertIn(field, self.brief, field)
        self.assertIn('"Every cue" means every cue, including `added_cues`', self.brief)
        self.assertNotIn('The script\nalso checks every cue and every', self.brief)


class WhatTheCheckerRefuses(unittest.TestCase):
    def setUp(self):
        self.task = example_task()
        self.entries = key()

    def run_with(self, fn):
        entries = json.loads(json.dumps(self.entries))
        fn(entries)
        return check_merge.check(self.task, [json.dumps(e) for e in entries])

    def test_the_key_passes(self):
        self.assertEqual(check_merge.check(
            self.task, [json.dumps(e) for e in self.entries]), [])

    def test_a_quote_that_is_not_verbatim_is_refused(self):
        """Changing one character is enough, which is the point."""
        def tweak(entries):
            for e in entries:
                if e['sources']:
                    e['sources'][0]['quote'] = e['sources'][0]['quote'].replace(' ', '  ', 1)
                    return
        self.assertTrue(any('not in the record word for word' in e for e in self.run_with(tweak)))

    def test_a_tidied_quote_is_refused(self):
        def tidy(entries):
            for e in entries:
                if e['sources']:
                    e['sources'][0]['quote'] = e['sources'][0]['quote'].capitalize() + '.'
                    return
        self.assertTrue(any('not in the record word for word' in e for e in self.run_with(tidy)))

    def test_a_missing_source_line_is_refused(self):
        def drop(entries):
            for e in entries:
                if e['sources']:
                    e['sources'].pop()
                    return
        self.assertTrue(any('every linked record once, in order' in e for e in self.run_with(drop)))

    def test_an_item_naming_an_unlinked_record_is_refused(self):
        def alien(entries):
            entries[0]['added_checks'].append({'record_id': 'NOSUCH1', 'check': 'a question?'})
        self.assertTrue(any('not linked to this pattern' in e for e in self.run_with(alien)))

    def test_a_cue_that_surfaces_without_a_cue_link_is_refused(self):
        def wrong(entries):
            for e in entries:
                for c in e['added_cues']:
                    if not c['surfaces']:
                        c['surfaces'] = True
                        c['question'] = 'a question?'
                        return
        self.assertTrue(any('only when pass 1 made it a cue link' in e
                            for e in self.run_with(wrong)))

    def test_a_surfacing_cue_without_a_question_is_refused(self):
        def wrong(entries):
            for e in entries:
                for c in e['added_cues']:
                    if c['surfaces']:
                        c['question'] = ''
                        return
        self.assertTrue(any('needs the question' in e for e in self.run_with(wrong)))

    def test_a_readers_fix_before_the_sources_fix_is_refused(self):
        def swap(entries):
            for e in entries:
                if e['fixes']:
                    e['fixes'].insert(0, {'record_id': e['fixes'][0]['record_id'],
                                          'fix': 'something a reader proposed',
                                          'whose': 'reader'})
                    e['fixes'][1]['whose'] = 'source'
                    return
        self.assertTrue(any('comes before a fix a reader proposed' in e
                            for e in self.run_with(swap)))

    def test_a_drafting_note_without_a_standard_link_is_refused(self):
        def wrong(entries):
            entries[0]['drafting_notes'] = []
        self.assertTrue(any('every standard link' in e for e in self.run_with(wrong)))

    def test_a_record_that_is_its_own_duplicate_is_refused(self):
        def wrong(entries):
            for e in entries:
                if e['sources']:
                    rid = e['sources'][0]['record_id']
                    e['duplicate_of'] = [{'record_id': rid, 'of': rid}]
                    return
        self.assertTrue(any('duplicate of itself' in e for e in self.run_with(wrong)))

    def test_a_dash_in_the_note_is_refused_and_a_dash_in_a_quote_is_not(self):
        """Statutory style uses em dashes freely, so refusing one in a quote would force the
        quote to be altered. Source texts are never edited, and that governs a quote of one."""
        def in_note(entries):
            entries[0]['note'] = 'a reason with an %s in it' % DASHES[0]
        self.assertTrue(any('note contains a dash' in e for e in self.run_with(in_note)))
        clean = check_merge.check(self.task, [json.dumps(e) for e in self.entries])
        self.assertEqual(clean, [])

    def test_a_bad_level_is_refused(self):
        def wrong(entries):
            entries[0]['level'] = 'somewhere else'
        self.assertTrue(any('bad level' in e for e in self.run_with(wrong)))

    def test_an_entry_out_of_order_is_refused(self):
        entries = json.loads(json.dumps(self.entries))
        entries[0], entries[1] = entries[1], entries[0]
        out = check_merge.check(self.task, [json.dumps(e) for e in entries])
        self.assertTrue(any('out of order' in e for e in out), out)


class ThePlanDescribesIt(unittest.TestCase):
    def setUp(self):
        self.plan = read('docs', 'm0-merge-plan.md')
        self.section = self.plan[self.plan.index('### Pass 4.'):self.plan.index('### Pass 5.')]

    def test_it_names_its_tools_and_its_agent(self):
        for part in ('pass4_tasks.py', 'check_merge.py', 'agents/merger/'):
            self.assertIn(part, self.section, part)

    def test_it_says_the_unit_is_one_pattern_and_why(self):
        self.assertIn('unit is one pattern', self.section)

    def test_it_says_the_mechanical_fields_are_filled_by_the_script(self):
        self.assertIn('filled by the build script', self.section)

    def test_it_says_drafting_notes_come_from_the_standard_links(self):
        self.assertIn('drafting note', self.section)


if __name__ == '__main__':
    unittest.main()


class AStandardLinkTheMergerJudgesWrong(unittest.TestCase):
    """Pass 2 does not judge standard links, so pass 4 is the first and only reader to see the
    drafting rule and the pattern together.

    Until November 16, 2026 the check demanded a drafting note for every standard link without
    exception, so a merger that judged one wrong had nowhere to put that judgment. That cost
    nothing while D15 kept these links unreferenced; D39 made them visible to a professional
    reader, which is what made the gap real. The merger may now reject one with a reason, and
    these tests hold the new route to the same standard as the note it replaces, because an
    escape hatch needs holding more than the rule it relaxes.
    """

    def setUp(self):
        self.task = example_task()
        self.entries = key()

    def run_with(self, fn):
        entries = json.loads(json.dumps(self.entries))
        fn(entries)
        return check_merge.check(self.task, [json.dumps(e) for e in entries])

    def with_a_standard_link(self):
        """The first worked entry whose pattern actually carries a standard link."""
        for e in self.entries:
            if e['drafting_notes']:
                return e['pattern_id'], e['drafting_notes'][0]['record_id']
        self.skipTest('no worked entry carries a drafting note')

    def test_rejecting_one_with_a_reason_and_dropping_its_note_is_accepted(self):
        pid, rid = self.with_a_standard_link()

        def reject(entries):
            for e in entries:
                if e['pattern_id'] == pid:
                    e['drafting_notes'] = [d for d in e['drafting_notes']
                                           if d['record_id'] != rid]
                    e['rejected_standard_links'] = [
                        {'record_id': rid,
                         'why': 'The rule it states is not one this pattern is a breach of.'}]
        self.assertEqual(self.run_with(reject), [])

    def test_a_rejection_with_no_reason_is_refused(self):
        pid, rid = self.with_a_standard_link()

        def reject(entries):
            for e in entries:
                if e['pattern_id'] == pid:
                    e['drafting_notes'] = [d for d in e['drafting_notes']
                                           if d['record_id'] != rid]
                    e['rejected_standard_links'] = [{'record_id': rid, 'why': '   '}]
        self.assertTrue(any('needs a reason' in m for m in self.run_with(reject)))

    def test_rejecting_a_record_that_is_not_a_standard_link_is_refused(self):
        pid, _ = self.with_a_standard_link()

        def reject(entries):
            for e in entries:
                if e['pattern_id'] == pid:
                    e['rejected_standard_links'] = [
                        {'record_id': 'NOT-A-STANDARD-LINK-001', 'why': 'because'}]
        self.assertTrue(any('not one of this pattern' in m for m in self.run_with(reject)))

    def test_dropping_a_note_without_rejecting_it_is_still_refused(self):
        """The old rule's whole purpose, which the new route must not weaken."""
        pid, rid = self.with_a_standard_link()

        def drop(entries):
            for e in entries:
                if e['pattern_id'] == pid:
                    e['drafting_notes'] = [d for d in e['drafting_notes']
                                           if d['record_id'] != rid]
        self.assertTrue(any('did not reject' in m for m in self.run_with(drop)))

    def test_rejecting_one_and_also_writing_its_note_is_refused(self):
        pid, rid = self.with_a_standard_link()

        def both(entries):
            for e in entries:
                if e['pattern_id'] == pid:
                    e['rejected_standard_links'] = [{'record_id': rid, 'why': 'because'}]
        self.assertTrue(any('did not reject' in m for m in self.run_with(both)))


class TheThirdLevelValue(unittest.TestCase):
    """The project lead added `around_the_text` on November 16, 2026 (D49, named in D50), because
    a fifth of wave 1's records carry a failure neither of the first two values describes. Pass 4
    is where `level` is assigned, so the merger has to be able to write it."""

    def setUp(self):
        self.task = example_task()
        self.entries = key()

    def test_the_checker_accepts_it(self):
        entries = json.loads(json.dumps(self.entries))
        entries[0]['level'] = 'around_the_text'
        self.assertEqual(check_merge.check(self.task, [json.dumps(e) for e in entries]), [])

    def test_the_checker_still_refuses_an_invented_value(self):
        entries = json.loads(json.dumps(self.entries))
        entries[0]['level'] = 'process'
        self.assertTrue(any('bad level' in m for m in
                            check_merge.check(self.task, [json.dumps(e) for e in entries])))

    def test_the_brief_names_all_three_and_says_where_each_reaches_a_reader(self):
        brief = read('knowledge-index', 'agents', 'merger', 'BRIEF.md')
        for value in ('`text`', '`bigger_picture`', '`around_the_text`'):
            self.assertIn(value, brief, value)
        self.assertIn('no claim that the measure', brief)


class WhereACheckedStringMayComeFrom(unittest.TestCase):
    """The verbatim check divides the source's words from the reader's, and it had the line in
    the wrong place.

    The merger's brief defines a drafting note's `fix` as "the repair the source itself states",
    which lives in the record's `source.fix`. `haystack` did not look there, so the check refused
    exactly what the brief asked for. Four of wave 1's eighteen pass 4 outputs failed on it, from
    four agents working blind of each other, and every one of the six refused strings was its
    record's `source.fix` character for character. The pilot never hit it because its drafting
    notes carried no fix.

    These tests hold the corrected line in both directions, because widening a verbatim check is
    exactly the kind of fix that can quietly become a hole.
    """

    def record(self, **source):
        return {'record_id': 'R', 'source': dict({'statement': 'A statement.',
                                                  'failure_mode': '', 'quotes': [],
                                                  'fix': 'Say it expressly.'}, **source),
                'reader': {'fix': 'The reader would say something else.',
                           'note': 'A reader note.'}}

    def test_the_sources_own_fix_is_accepted(self):
        self.assertTrue(any('Say it expressly.' in place
                            for place in check_merge.haystack(self.record())))

    def test_the_statement_quotes_and_failure_mode_are_still_accepted(self):
        r = self.record(statement='S.', failure_mode='F.', quotes=['Q.'])
        places = check_merge.haystack(r)
        for text in ('S.', 'F.', 'Q.'):
            self.assertTrue(any(text in p for p in places), text)

    def test_the_readers_fields_are_still_refused(self):
        """The whole purpose of the rule: a reader's words must never be presented as the
        source's. Widening the haystack must not have reached them."""
        places = check_merge.haystack(self.record())
        for text in ('The reader would say something else.', 'A reader note.'):
            self.assertFalse(any(text in p for p in places), text)

    def test_the_sources_own_cue_words_are_accepted(self):
        """The brief defines a drafting note's cues as the source's own words, which live in
        `source.cues`. The index keeps that field apart from `reader.cues` for exactly this
        reason, so the line between them is already drawn in the data."""
        r = self.record()
        r['source']['cues'] = ['provided (1) he']
        self.assertTrue(any('provided (1) he' in p for p in check_merge.haystack(r)))

    def test_the_readers_cues_are_still_refused(self):
        r = self.record()
        r['reader'] = dict(r['reader'], cues=['a phrase the reader thought of'])
        self.assertFalse(any('the reader thought of' in p for p in check_merge.haystack(r)))

    def test_the_index_readers_own_commentary_fields_are_refused(self):
        """`source.rationale` sits under `source` but holds the index reader's summary of what
        the source did, in the third person, on 5,045 of the 13,670 records. A pass 4 agent took
        a statement of law from one and the check refused it, correctly."""
        r = self.record()
        r['source']['rationale'] = 'The majority treated present tense wording as not reaching past conduct.'
        self.assertFalse(any('The majority treated' in p for p in check_merge.haystack(r)))

    def test_the_brief_still_says_where_a_drafting_note_fix_comes_from(self):
        brief = read('knowledge-index', 'agents', 'merger', 'BRIEF.md')
        self.assertIn('the repair the\n  source itself states', brief)


class AQuoteIsTheSourceSpeaking(unittest.TestCase):
    """A quote reaches a user as the source's own words, and the brief let one be taken from a
    record's `statement`, which is sometimes the index reader reporting what the source said.

    A pass 4 agent found it: 444 of the index's 13,670 records open their statement that way, and
    nothing refused it. No merger in wave 1 quoted one, so the shape is refused now, before one
    does, which costs nothing and cannot be undone by a later run.
    """

    def setUp(self):
        self.task = example_task()
        self.entries = key()

    def run_with(self, fn):
        entries = json.loads(json.dumps(self.entries))
        fn(entries)
        return check_merge.check(self.task, [json.dumps(e) for e in entries])

    def test_the_worked_key_has_no_such_quote(self):
        self.assertEqual(check_merge.check(
            self.task, [json.dumps(e) for e in self.entries]), [])

    def test_a_quote_that_reports_what_the_source_said_is_refused(self):
        def tweak(entries):
            for e in entries:
                if e['sources']:
                    e['sources'][0]['quote'] = 'The source says the rule is strict.'
                    return
        self.assertTrue(any('the index reader and not the source' in m
                            for m in self.run_with(tweak)))

    def test_the_other_reporting_openings_are_refused_too(self):
        for opening in ('Quoting the D.C. Circuit, the rule is strict.',
                        'The author calls it a provision with no teeth.',
                        'According to the source, the rule is strict.'):
            def tweak(entries, opening=opening):
                for e in entries:
                    if e['sources']:
                        e['sources'][0]['quote'] = opening
                        return
            self.assertTrue(any('not the source' in m for m in self.run_with(tweak)), opening)

    def test_an_ordinary_quote_starting_with_the_is_still_accepted(self):
        """The rule keys on reporting the source, not on the word 'the'."""
        def tweak(entries):
            for e in entries:
                if e['sources']:
                    rec = e['sources'][0]['record_id']
                    for t in self.task['tasks']:
                        for p in t['patterns']:
                            for link in p['links']:
                                if link['record_id'] == rec:
                                    e['sources'][0]['quote'] = link['record']['source'][
                                        'statement'][:40]
                                    return
        self.assertEqual([m for m in self.run_with(tweak) if 'not the source' in m], [])


class ADashInTheMergersOwnProse(unittest.TestCase):
    """The checker banned a dash in `note` and nowhere else, and the brief said that was the
    only field the merger writes. A `Merge process blind` agent reported that this is untrue: a
    check, a tradeoff, a case, a finding and a cue's question are all the merger's own sentences.
    The two fields no agent reported as ever holding copied text are now checked too.

    A case and a finding are deliberately still allowed a dash. Agents copy reporter citations
    into them, one of them "657 F.2d 298, 397-98" with an en dash, and repository rule 6 forbids
    altering a source's words. A ban there would force exactly that alteration, so the looser
    rule is the correct one and these tests hold it in place.
    """

    def setUp(self):
        self.task = example_task()
        self.key = key()

    def run_with(self, change):
        entries = key()
        change(entries)
        with tempfile.TemporaryDirectory() as d:
            pass4_tasks.build_examples(d)
            with open(os.path.join(d, 'all.json'), encoding='utf-8') as handle:
                task = json.load(handle)
        return check_merge.check(task, [json.dumps(e) for e in entries])

    def first_with(self, entries, key_name):
        for e in entries:
            if e.get(key_name):
                return e
        return None

    def test_a_dash_in_a_check_is_refused(self):
        def tweak(entries):
            e = self.first_with(entries, 'added_checks')
            e['added_checks'][0]['check'] = 'Does the bill name the actor ' + chr(0x2014) + ' or not?'
        out = self.run_with(tweak)
        self.assertTrue(any('added_checks' in m and 'dash' in m for m in out), out)

    def test_a_dash_in_a_tradeoff_is_refused(self):
        def tweak(entries):
            e = self.first_with(entries, 'tradeoffs')
            if e is None:
                self.skipTest('no tradeoff in the worked key')
            e['tradeoffs'][0]['tradeoff'] = 'Speed ' + chr(0x2013) + ' at the cost of clarity.'
        out = self.run_with(tweak)
        self.assertTrue(any('tradeoffs' in m and 'dash' in m for m in out), out)

    def test_a_dash_in_a_note_is_still_refused(self):
        def tweak(entries):
            entries[0]['note'] = 'Two records ' + chr(0x2014) + ' both state law.'
        out = self.run_with(tweak)
        self.assertTrue(any('note contains a dash' in m for m in out), out)

    def test_a_copied_citation_in_a_case_keeps_its_dash(self):
        """What the looser rule protects. Repository rule 6 governs a quote of a source."""
        def tweak(entries):
            e = self.first_with(entries, 'cases')
            if e is None:
                self.skipTest('no case in the worked key')
            e['cases'][0]['case'] = 'Sierra Club v. Costle, 657 F.2d 298, 397' + chr(0x2013) + '98'
        out = self.run_with(tweak)
        self.assertEqual([m for m in out if 'dash' in m], [], out)

    def test_the_committed_wave_1_output_carries_no_dash_in_either_field(self):
        folder = os.path.join(ROOT, 'knowledge-index', 'merge', 'wave1', 'pass4', 'merged')
        seen = 0
        for name in sorted(os.listdir(folder)):
            if not name.endswith('.jsonl'):
                continue
            with open(os.path.join(folder, name), encoding='utf-8') as handle:
                for line in handle:
                    if not line.strip():
                        continue
                    entry = json.loads(line)
                    seen += 1
                    for field_key, field in (('added_checks', 'check'),
                                             ('tradeoffs', 'tradeoff')):
                        for item in entry.get(field_key) or []:
                            for dash in DASHES:
                                self.assertNotIn(dash, item.get(field) or '',
                                                 (name, entry['pattern_id'], field_key))
        self.assertEqual(seen, 135)

    def test_the_text_lint_reads_no_jsonl_file_at_all(self):
        """Why the collision two agents predicted cannot happen, and why this check is needed.

        Both of them expected tools/lint_text.py to trip on a copied reporter citation and warned
        that the repair would be to alter a quote. It cannot: `.jsonl` is not in that script's
        EXT list, so it reads no merge output, no tag file and no verdict file. Neither agent had
        any way to see that, since neither can read the repository.

        The consequence runs the other way from their worry. Nothing outside check_merge.py has
        ever guarded a dash in a field the merger composes, which is why the two fields above are
        now checked here.
        """
        sys.path.insert(0, os.path.join(ROOT, 'tools'))
        import lint_text
        self.assertNotIn('.jsonl', lint_text.EXT)
        self.assertEqual([f for f in lint_text.files() if f.endswith('.jsonl')], [])

    def test_every_dash_in_the_wave_1_output_sits_in_a_copied_field(self):
        """The ones that are there, and the fields they are in: none is the merger's own prose."""
        folder = os.path.join(ROOT, 'knowledge-index', 'merge', 'wave1', 'pass4', 'merged')
        copied = {'sources.quote', 'cases.case', 'drafting_notes.rule', 'fixes.fix',
                  'law.rule_as_stated', 'added_cues.cue', 'drafting_notes.fix',
                  'drafting_notes.cues'}
        found = {}

        def walk(node, path):
            if isinstance(node, str):
                if any(d in node for d in DASHES):
                    found[path] = found.get(path, 0) + 1
            elif isinstance(node, dict):
                for k, val in node.items():
                    walk(val, (path + '.' + k) if path else k)
            elif isinstance(node, list):
                for val in node:
                    walk(val, path)

        for name in sorted(os.listdir(folder)):
            if name.endswith('.jsonl'):
                with open(os.path.join(folder, name), encoding='utf-8') as handle:
                    for line in handle:
                        if line.strip():
                            walk(json.loads(line), '')
        self.assertTrue(found)
        self.assertEqual(sorted(set(found) - copied), [])


class TheThirdVersionOfTheBrief(unittest.TestCase):
    """The ten defects wave 1's eighteen pass 4 agents reported that the brief could answer.

    Each is held by the sentence that fixes it, so a later edit cannot quietly undo one. The
    counts in the docstrings are from knowledge-index/merge/wave1/pass4/REPORTS.md, which counts
    each defect by how many of the eighteen found it independently.

    Six items are deliberately absent, and the plan and REPORTS.md say why. Three are the project
    lead's (the per-record level question, the standard-link definition, and the field that
    destroys what it refuses). One needs worked examples that cannot be built from the pilot's
    links, because every pilot pattern is `text`. One is a defect in a library pattern's own fix
    rather than in the brief. One is the resolver's cue calibration, which belongs to pass 2.
    """

    def setUp(self):
        self.brief = read('knowledge-index', 'agents', 'merger', 'BRIEF.md')

    def test_one_case_per_distinct_episode(self):
        """15 of 18. The rule read as a tie breaker and every agent applied it as a cap."""
        self.assertIn('One case per distinct episode the record names, not one case per record',
                      self.brief)
        self.assertIn('not for throwing away', self.brief)
        self.assertIn('A quote is still **one per record**', self.brief)

    def test_may_be_out_of_date_has_a_test(self):
        """14 of 18, each of which invented its own rule and said so."""
        self.assertIn('true where the record carries any `currency_flag` at all', self.brief)
        self.assertIn('a flag for a later pass to check, not a\n  ruling', self.brief)

    def test_where_a_year_may_come_from(self):
        self.assertIn('A date in the `currency_flag` or in a cited authority counts as the record '
                      'giving a year', self.brief)

    def test_every_cue_means_every_cue(self):
        """11 of 18 named this sentence. The strict reading is now the rule and is enforced."""
        self.assertIn('"Every cue" means every cue, including `added_cues`', self.brief)
        self.assertIn('never by tidying the wording', self.brief)

    def test_the_checked_fields_name_where_each_may_come_from(self):
        """9 of 18. Five built a checker from the three named fields and refused correct output."""
        self.assertIn('| field | checked | taken from |', self.brief)
        self.assertIn('`source.rationale`', self.brief)
        self.assertIn('5,045 of the 13,670 records', self.brief)

    def test_a_quote_must_be_the_source_speaking(self):
        """2 of 18, one from each side, and the check they asked for caught a real case."""
        self.assertIn('the span you take must be the source\n  speaking', self.brief)
        self.assertIn('444 records', self.brief)
        self.assertIn('a rule forcing every quote into `quotes` would make the tool quote the '
                      'damage', self.brief)

    def test_detect_does_not_decide_level(self):
        """5 of 18, one of which found a pattern whose own fields point two ways."""
        self.assertIn("A pattern's `detect` value does not decide its `level`", self.brief)
        self.assertIn('Do not change the pattern\'s fields', self.brief)

    def test_a_check_is_rewritten_and_is_not_verbatim(self):
        """5 of 18. The brief required the rewriting without ever saying so."""
        self.assertIn('A check is your own sentence, not a copied one', self.brief)
        self.assertIn("only restates the pattern's own `check`", self.brief)

    def test_the_duplicate_rules_cover_editions_and_copies(self):
        """6 of 18 on editions, 5 of 18 on what the copy may carry."""
        self.assertIn('Two editions of one document are not duplicates', self.brief)
        self.assertIn('Something only the copy carries is recorded against the copy', self.brief)
        self.assertIn('the original is the fuller record, not the earlier one', self.brief)

    def test_a_fix_is_verbatim_and_a_harmful_fix_is_dropped(self):
        self.assertIn('A fix is a span of the record copied word for word', self.brief)
        self.assertIn('83 of wave 1\'s 86 fixes were verbatim', self.brief)
        self.assertIn('would produce the failure the pattern warns about', self.brief)

    def test_rule_8_names_the_fields_the_merger_writes(self):
        """2 of 18. The old sentence said `note` and nothing else, which was untrue."""
        self.assertIn('That is more than `note`', self.brief)
        self.assertNotIn('which means `note` and nothing else', self.brief)
        self.assertIn('It does not police `case` or `finding`', self.brief)

    def test_the_note_rule_no_longer_contradicts_itself(self):
        """3 of 18 reported the two sentences as contradictory."""
        self.assertIn('does not hold', self.brief)
        self.assertIn('Name the exclusions once per entry', self.brief)

    def test_the_reply_asks_where_the_records_failure_sits(self):
        self.assertIn("where the record's own failure sits somewhere other than the pattern's",
                      self.brief)

    def test_the_independent_checker_is_now_an_instruction(self):
        """What all eighteen did unprompted, which is why this pass needed few corrections."""
        self.assertIn('Write your own checker, separately from whatever builds the file',
                      self.brief)

    def test_what_is_left_to_the_project_lead_is_not_quietly_answered(self):
        """The brief must not decide a question D58 put to the project lead."""
        self.assertIn('a question with the project lead (decision\n  D58)', self.brief)
        self.assertIn('follow the pattern and record what the follow costs', self.brief)


class TheWave1OutputStillPassesTheCurrentChecker(unittest.TestCase):
    """The regression guard for every later change to check_merge.py.

    Wave 1's pass 4 task is reproducible from committed inputs: the fourteen `wave1-rest-*.jsonl`
    tag files and `pass2/verdicts.jsonl`, and nothing else. The other two files in that folder,
    `check.jsonl` and `diagnostic-sonnet.jsonl`, are second taggings of the same records for the
    spot-check and the cross-model diagnostic, so including either puts conflicting roles into
    the task and the outputs then fail on records that are correct.

    All 270 committed entries, nine kept and nine blind, pass the checker as it stands. A change
    that breaks one is either a real defect in the change or a deliberate tightening that has to
    be argued for, and this test is where that argument has to happen.
    """

    @classmethod
    def setUpClass(cls):
        import glob
        tags = sorted(glob.glob(os.path.join(
            ROOT, 'knowledge-index', 'merge', 'wave1', 'retag', 'pass1', 'wave1-rest-*.jsonl')))
        assert len(tags) == 14, len(tags)
        with tempfile.TemporaryDirectory() as d:
            pass4_tasks.build(pass4_tasks.links(
                tags, 'knowledge-index/merge/wave1/pass2/verdicts.jsonl'), d)
            with open(os.path.join(d, 'all.json'), encoding='utf-8') as handle:
                every = json.load(handle)
        cls.by_id = {}
        for task in every['tasks']:
            for item in task['patterns']:
                cls.by_id[item['pattern']['id']] = item

    def run_folder(self, folder):
        import glob
        base = os.path.join(ROOT, 'knowledge-index', 'merge', 'wave1', 'pass4', folder)
        seen = 0
        for path in sorted(glob.glob(os.path.join(base, '*.jsonl'))):
            with open(path, encoding='utf-8') as handle:
                lines = [l for l in handle if l.strip()]
            ids = [json.loads(l)['pattern_id'] for l in lines]
            task = {'tasks': [{'family': 'bundle',
                               'patterns': [self.by_id[i] for i in ids]}]}
            out = check_merge.check(task, lines)
            self.assertEqual(out, [], (os.path.basename(path), out[:4]))
            seen += len(lines)
        return seen

    def test_the_nine_kept_files_pass(self):
        self.assertEqual(self.run_folder('merged'), 135)

    def test_the_nine_blind_files_pass(self):
        self.assertEqual(self.run_folder('blind'), 135)

    def test_the_task_is_not_reproducible_from_the_whole_folder(self):
        """Why the tag list is spelled out rather than globbed, so nobody re-widens it."""
        import glob
        allfiles = sorted(glob.glob(os.path.join(
            ROOT, 'knowledge-index', 'merge', 'wave1', 'retag', 'pass1', '*.jsonl')))
        self.assertEqual(len(allfiles), 16)
        names = {os.path.basename(f) for f in allfiles}
        self.assertIn('check.jsonl', names)
        self.assertIn('diagnostic-sonnet.jsonl', names)


class TheLawEntriesPass5Inherits(unittest.TestCase):
    """What a `Merge symbolic blind` agent reported about `law`, held as numbers.

    `cases` and `drafting_notes` both carry `may_be_out_of_date`; `law` carries nothing, so what
    a record knows about its own age does not travel with the entry. The field cannot be added
    without changing the output schema and re-running pass 4 to populate it, which would make
    wave 1 unreproducible, so this test holds the measurement and the fact that the information
    is recoverable by a join instead.

    Pass 5 checks every one of these against a modern authority. The session building pass 5
    measured that the honest modern rule tends to be more hedged than the 1911 and 1912 treatises
    these statements came from, which is why the pre-1925 count is worth holding.
    """

    @classmethod
    def setUpClass(cls):
        import glob
        import re
        recs = pass4_tasks.records()
        cls.rows = []
        folder = os.path.join(ROOT, 'knowledge-index', 'merge', 'wave1', 'pass4', 'merged')
        for path in sorted(glob.glob(os.path.join(folder, '*.jsonl'))):
            with open(path, encoding='utf-8') as handle:
                for line in handle:
                    if not line.strip():
                        continue
                    entry = json.loads(line)
                    for item in entry.get('law') or []:
                        rec = recs.get(item.get('record_id')) or {}
                        years = re.findall(r'(1[89]\d\d|20\d\d)', rec.get('source_id', ''))
                        cls.rows.append({
                            'record_id': item.get('record_id'),
                            'year': int(years[-1]) if years else None,
                            'flag': (rec.get('currency_flag') or '').strip(),
                            'level': (rec.get('federal_applicability') or {}).get('level', ''),
                        })

    def test_the_counts_are_what_the_report_states(self):
        self.assertEqual(len(self.rows), 75)
        self.assertEqual(sum(1 for r in self.rows if r['year'] and r['year'] < 1925), 34)
        self.assertEqual(sum(1 for r in self.rows if r['flag']), 56)
        self.assertEqual(sum(1 for r in self.rows if not r['flag']), 19)

    def test_law_still_has_no_currency_field_of_its_own(self):
        """If this starts failing, the field was added and the report above needs rewriting."""
        import glob
        folder = os.path.join(ROOT, 'knowledge-index', 'merge', 'wave1', 'pass4', 'merged')
        for path in sorted(glob.glob(os.path.join(folder, '*.jsonl'))):
            with open(path, encoding='utf-8') as handle:
                for line in handle:
                    if not line.strip():
                        continue
                    for item in json.loads(line).get('law') or []:
                        self.assertNotIn('may_be_out_of_date', item)
                        self.assertEqual(sorted(item), ['question', 'record_id',
                                                        'rule_as_stated'])

    def test_every_entry_can_be_joined_back_to_its_record(self):
        """Why nothing is lost: this join is what pass 5 should do, and it has to keep working."""
        recs = pass4_tasks.records()
        for row in self.rows:
            self.assertIn(row['record_id'], recs, row['record_id'])
            self.assertIn(row['level'], ('direct', 'transferable', 'state_only', 'unclassified'),
                          (row['record_id'], row['level']))

    def test_the_report_tells_pass_5_to_do_that_join(self):
        text = read('knowledge-index', 'merge', 'wave1', 'pass4', 'REPORTS.md')
        self.assertIn('one join into', text)
        self.assertIn('75 statements of law', text)


class Rule5AgainstTheWholeIndex(unittest.TestCase):
    """Rule 5 was written listing values, and the list was wrong in both directions.

    Measured over all 13,670 records on November 18, 2026: no record reads `state_only`, so the
    rule's only exclusion branch has never fired; and 206 read `unclassified`, a value the rule
    never named, which a `Merge small families` agent reported after meeting one and having to
    decide for itself. The rule now says what is kept rather than listing values.

    These tests fail if the index gains a `state_only` record, which is the case that would make
    the exclusion branch live and is worth knowing about rather than discovering mid-wave.
    """

    @classmethod
    def setUpClass(cls):
        from collections import Counter
        cls.levels = Counter()
        with open(os.path.join(ROOT, 'knowledge-index', 'records.jsonl'),
                  encoding='utf-8') as handle:
            for line in handle:
                if line.strip():
                    rec = json.loads(line)
                    cls.levels[(rec.get('federal_applicability') or {}).get('level')] += 1

    def test_every_record_carries_the_field(self):
        """Applicability is per record, not per source, which is why the field is the thing."""
        self.assertEqual(sum(self.levels.values()), 13670)
        self.assertNotIn(None, self.levels)
        self.assertNotIn('', self.levels)

    def test_the_values_are_what_the_brief_now_states(self):
        self.assertEqual(self.levels['direct'], 5738)
        self.assertEqual(self.levels['transferable'], 7726)
        self.assertEqual(self.levels['unclassified'], 206)

    def test_no_record_is_state_only(self):
        self.assertEqual(self.levels['state_only'], 0)
        self.assertEqual(sorted(self.levels), ['direct', 'transferable', 'unclassified'])

    def test_the_brief_states_the_rule_by_what_is_kept(self):
        brief = read('knowledge-index', 'agents', 'merger', 'BRIEF.md')
        self.assertIn('kept for every value except `state_only`', brief)
        self.assertIn('No record reads `state_only`', brief)
        self.assertIn('`unclassified` is a real\n   value this rule did not name', brief)
        self.assertIn('per\n   record and not per source', brief)
