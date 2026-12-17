"""The eleven pipeline steps, the model seam, and the two stage lists.

The first class here guards a bug rather than a feature. The repository has two
sets of eleven identifiers, both numbered P01 to P11, which do not correspond:
the pipeline's steps and the knowledge index's stages. Code that reads
`routing['S04_operative']` for pipeline step P04 looks correct and feeds a step
the wrong half of the index, with no error anywhere. These tests make that
collision explicit so it cannot be rediscovered the hard way.
"""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import json
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))
import analysis_schema as schema  # noqa: E402
import model as model_mod  # noqa: E402
import pipeline  # noqa: E402

MEASURE = """SECTION 1. SHORT TITLE.
This Act may be cited as the Example Act.

SEC. 2. GUIDANCE.
(a) In General.--The Administrator shall issue guidance.
(b) Effect.--Guidance takes effect on publication.
"""


def context(**over):
    ctx = {'measure': MEASURE,
           'sections': {'sec1': 'SECTION 1. SHORT TITLE.',
                        'sec2': 'SEC. 2. GUIDANCE.',
                        'sec2/a': '(a) In General.--The Administrator shall issue guidance.'},
           'critical_findings': ['f1', 'f2'],
           'absence_claims': ['c1'],
           'carry': {'findings': [{'id': 'f1', 'title': 'A finding to review.'}],
                     'critical_findings': {'f1': {'id': 'f1'}, 'f2': {'id': 'f2'}},
                     'absence_claims': {'c1': {'id': 'c1'}},
                     'written_input': [{'id': 'f1'}]}}
    ctx.update(over)
    return ctx


class TheTwoStageListsAreDifferentLists(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(ROOT, 'knowledge-index', 'workflow.json'), encoding='utf-8') as h:
            self.knowledge = [s['stage_id'] for s in json.load(h)['stages']]

    def test_both_have_eleven_and_they_no_longer_share_a_numbering(self):
        """They did, and that is what made them confusable.

        Until November 17, 2026 both lists ran S01 to S11 and did not
        correspond, so `routing['S04_operative']` read for pipeline step S04
        looked right and fed a step the wrong half of the index with no error
        anywhere. The pipeline's steps are now P01 to P11 (D96). The ids cannot
        be swapped by eye or by accident, and this test holds that rather than
        documenting the trap.
        """
        self.assertEqual(len(self.knowledge), 11)
        self.assertEqual(len(pipeline.STEP_IDS), 11)
        self.assertEqual(sorted(pipeline.STEP_IDS), ['P%02d' % n for n in range(1, 12)])
        for stage in self.knowledge:
            self.assertTrue(stage.startswith('S'), stage)

    def test_no_id_belongs_to_both_lists(self):
        """Not merely different lists: disjoint, so a mix-up cannot type-check."""
        self.assertEqual(set(self.knowledge) & set(pipeline.STEP_IDS), set())

    def test_a_step_id_and_a_stage_id_cannot_be_confused_by_their_prefix(self):
        step_letters = set(i[0] for i in pipeline.STEP_IDS)
        stage_letters = set(i[0] for i in self.knowledge)
        self.assertEqual(step_letters, {'P'})
        self.assertEqual(stage_letters, {'S'})
        self.assertEqual(step_letters & stage_letters, set())

    def test_the_number_does_not_carry_the_meaning(self):
        """P04 is Section review in one list and Operative provisions in the other."""
        self.assertEqual(pipeline.STEP_NAMES['P04'], 'Section review')
        self.assertIn('S04_operative', self.knowledge)

    def test_reads_names_only_real_knowledge_stages(self):
        for step, stages in pipeline.READS.items():
            for stage in stages:
                self.assertIn(stage, self.knowledge, '%s reads %s' % (step, stage))

    def test_no_step_reads_a_pipeline_step_id_by_mistake(self):
        """The failure mode: READS['P04'] = ('P04',), which would silently read nothing."""
        for step, stages in pipeline.READS.items():
            for stage in stages:
                self.assertNotIn(stage, pipeline.STEP_IDS, '%s reads its own kind of id' % step)

    def test_the_remedy_stage_is_read_by_no_pipeline_step(self):
        """Amendments are not written during the analysis (roadmap M1 step 7)."""
        for stages in pipeline.READS.values():
            self.assertNotIn('S11_remedy', stages)
        self.assertIn('S11_remedy', pipeline.READ_BY_AMENDMENT_DRAFTING)


class TheMappingMatchesTheRoadmap(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(ROOT, 'docs', 'roadmap.md'), encoding='utf-8') as handle:
            self.roadmap = handle.read()

    def test_section_review_reads_what_substep_6_4_says_it_reads(self):
        """The one mapping the roadmap states outright, so it is held to the words."""
        m = re.search(r'\*\*Section review:\*\*(.+?)\n', self.roadmap)
        self.assertIsNotNone(m)
        sentence = m.group(1)
        self.assertIn('structure, definitions, operative provisions, money, and delegation '
                      'and enforcement', sentence)
        self.assertEqual(pipeline.READS['P04'],
                         ('S02_structure', 'S03_definitions', 'S04_operative', 'S05_money',
                          'S06_delegation_enforcement'))

    def test_every_step_appears_in_every_table(self):
        for step in pipeline.STEP_IDS:
            for table, name in ((pipeline.READS, 'READS'),
                                (pipeline.DEPENDS_ON, 'DEPENDS_ON'),
                                (pipeline.MODEL_FOR, 'MODEL_FOR')):
                self.assertIn(step, table, '%s is missing from %s' % (step, name))

    def test_the_steps_are_the_analysis_schemas_steps(self):
        self.assertEqual(pipeline.STEP_IDS, schema.STAGE_IDS)

    def test_every_model_choice_is_a_real_model(self):
        for step, which in pipeline.MODEL_FOR.items():
            self.assertIn(which, model_mod.MODELS, step)

    def test_classification_and_writing_use_the_smaller_model(self):
        """Roadmap M1 step 6: smaller models run classification, extraction and style."""
        self.assertEqual(pipeline.MODEL_FOR['P01'], model_mod.SMALL)
        self.assertEqual(pipeline.MODEL_FOR['P11'], model_mod.SMALL)

    def test_findings_and_review_use_the_strong_model(self):
        for step in ('P04', 'P06', 'P07', 'P08'):
            self.assertEqual(pipeline.MODEL_FOR[step], model_mod.STRONG, step)


class TheGraphIsTheOneInTheDesignNote(unittest.TestCase):
    def test_classify_is_first_and_depends_on_nothing(self):
        self.assertEqual(pipeline.DEPENDS_ON['P01'], ())
        self.assertEqual(pipeline.order()[0], 'P01')

    def test_the_branches_wait_on_classify_and_since_d147_on_purpose(self):
        self.assertEqual(pipeline.DEPENDS_ON['P02'], ('P01',))
        for step in ('P03', 'P04', 'P05', 'P06', pipeline.WHOLE_BILL):
            self.assertEqual(pipeline.DEPENDS_ON[step], ('P01', 'P02'), step)

    def test_d3_adversarial_and_whole_bill_wait_for_questions_only_when_professional(self):
        for step in ('P06', pipeline.WHOLE_BILL):
            self.assertNotIn('P03', pipeline.depends_on(step, {'register': 'plain'}))
            self.assertIn('P03', pipeline.depends_on(step, {'register': 'professional'}))

    def test_the_skeptic_is_a_barrier_across_all_five_and_the_plain_review(self):
        self.assertEqual(sorted(pipeline.DEPENDS_ON['P07']),
                         sorted(['P02', 'P03', 'P04', 'P05', 'P06', pipeline.PLAIN_REVIEW,
                                 pipeline.WHOLE_BILL, pipeline.CONFLICTS]))

    def test_research_waits_on_the_skeptic(self):
        self.assertIn('P07', pipeline.DEPENDS_ON['P08'])

    def test_stakeholders_wait_only_on_classify_and_the_absence_check_waits_for_them(self):
        # D131: P09 reads the measure and no finding, so it starts after
        # classification; P10 still waits for its bigger-picture rows.
        self.assertEqual(pipeline.DEPENDS_ON['P09'], ('P01',))
        self.assertIn('P09', pipeline.DEPENDS_ON['P10'])

    def test_writing_is_last(self):
        self.assertEqual(pipeline.order()[-1], 'P11')

    def test_the_order_respects_every_dependency(self):
        seen = []
        for step in pipeline.order():
            for need in pipeline.DEPENDS_ON[step]:
                self.assertIn(need, seen, '%s ran before %s' % (step, need))
            seen.append(step)

    def test_the_order_is_the_same_every_time(self):
        self.assertEqual(pipeline.order(), pipeline.order())

    def test_a_cycle_is_an_error_rather_than_a_hang(self):
        saved = dict(pipeline.DEPENDS_ON)
        try:
            pipeline.DEPENDS_ON['P01'] = ('P11',)
            self.assertRaises(ValueError, pipeline.order)
        finally:
            pipeline.DEPENDS_ON.clear()
            pipeline.DEPENDS_ON.update(saved)


class WhatEachStepReads(unittest.TestCase):
    def test_section_review_reads_a_large_part_of_the_index(self):
        self.assertGreater(len(pipeline.records_for('P04')), 1000)

    def test_a_step_that_reads_no_stage_reads_no_records(self):
        """The skeptic argues from the findings, not from material they never rested on."""
        self.assertEqual(pipeline.records_for('P07'), [])

    def test_the_record_list_is_sorted(self):
        got = pipeline.records_for('P06')
        self.assertEqual(got, sorted(got))

    def test_it_is_the_same_list_every_time(self):
        self.assertEqual(pipeline.records_for('P06'), pipeline.records_for('P06'))

    def test_a_record_in_two_of_a_steps_stages_appears_once(self):
        got = pipeline.records_for('P04')
        self.assertEqual(len(got), len(set(got)))


class StepsThatDivideIntoUnits(unittest.TestCase):
    def test_section_review_runs_once_per_section(self):
        self.assertEqual(pipeline.units_for('P04', context()),
                         ['sec1', 'sec2', 'sec2/a'])

    def test_inquiry_runs_once_per_critical_finding(self):
        self.assertEqual(pipeline.units_for('P08', context()), ['f1', 'f2'])

    def test_the_absence_check_runs_once_per_claim(self):
        self.assertEqual(pipeline.units_for('P10', context()), ['c1'])

    def test_a_single_piece_step_has_one_nameless_unit(self):
        self.assertEqual(pipeline.units_for('P07', context()), [''])

    def test_the_units_are_in_a_fixed_order(self):
        ctx = context(sections={'sec9': 'x', 'sec1': 'y', 'sec3': 'z'})
        self.assertEqual(pipeline.units_for('P04', ctx), ['sec1', 'sec3', 'sec9'])

    def test_a_measure_with_no_sections_makes_no_section_calls(self):
        self.assertEqual(pipeline.units_for('P04', context(sections={})), [])


class RunningTheThing(unittest.TestCase):
    def test_every_step_appears_in_the_report_in_order(self):
        report = pipeline.run(context(), model_mod.StubModel('{}'))
        self.assertEqual([e['step'] for e in report], pipeline.order())

    def test_section_review_makes_one_call_per_section(self):
        stub = model_mod.StubModel('{}')
        pipeline.run(context(), stub)
        self.assertEqual(len(stub.calls_for('P04')), 3)

    def test_each_call_carries_its_own_unit(self):
        stub = model_mod.StubModel('{}')
        pipeline.run(context(), stub)
        self.assertEqual(sorted(r.unit for r in stub.calls_for('P04')),
                         ['sec1', 'sec2', 'sec2/a'])

    def test_a_unit_already_checkpointed_is_not_run_again(self):
        stub = model_mod.StubModel('{}')
        pipeline.run(context(), stub, done=[('P04', 'sec1'), ('P04', 'sec2')])
        self.assertEqual([r.unit for r in stub.calls_for('P04')], ['sec2/a'])

    def test_a_resumed_run_says_which_units_it_skipped(self):
        report = pipeline.run(context(), model_mod.StubModel('{}'), done=[('P04', 'sec1')])
        s04 = next(e for e in report if e['step'] == 'P04')
        skipped = [r for r in s04['results'] if r['status'] == 'already_done']
        self.assertEqual([r['unit'] for r in skipped], ['sec1'])

    def test_two_runs_of_one_measure_send_identical_prompts(self):
        """If they differ, the evaluation suite measures the pipeline and not the prompt.

        Compared as a set rather than a sequence, because the steps of a wave
        run concurrently from November 17, 2026 (D93), so which call lands
        first is not fixed and is not meant to be. What must not vary is the
        set of prompts sent, and that each step's results come back in unit
        order, which the two tests below hold.
        """
        a, b = model_mod.StubModel('{}'), model_mod.StubModel('{}')
        pipeline.run(context(), a)
        pipeline.run(context(), b)
        self.assertEqual(sorted(r.key() for r in a.requests),
                         sorted(r.key() for r in b.requests))
        self.assertEqual(len(a.requests), len(b.requests))

    def test_a_steps_results_come_back_in_unit_order_however_they_ran(self):
        for workers in (1, 8):
            report = pipeline.run(context(), model_mod.StubModel('{}'), workers=workers)
            s04 = next(e for e in report if e['step'] == 'P04')
            self.assertEqual([r['unit'] for r in s04['results']],
                             ['sec1', 'sec2', 'sec2/a'], workers)

    def test_running_concurrently_sends_the_same_prompts_as_running_one_at_a_time(self):
        one, many = model_mod.StubModel('{}'), model_mod.StubModel('{}')
        pipeline.run(context(), one, workers=1)
        pipeline.run(context(), many, workers=8)
        self.assertEqual(sorted(r.key() for r in one.requests),
                         sorted(r.key() for r in many.requests))

    def test_a_section_prompt_carries_that_section_and_not_the_whole_measure(self):
        prompt = pipeline.prompt_for('P04', context(), 'sec2/a')
        self.assertIn('(a) In General.', prompt)
        self.assertNotIn('SECTION 1. SHORT TITLE.', prompt)

    def test_a_prompt_carries_the_checks_routed_to_its_step(self):
        prompt = pipeline.prompt_for('P06', context())
        self.assertIn('CHECKS FROM THE PATTERN LIBRARY ROUTED TO THIS STEP', prompt)


class EveryStepHasAPrompt(unittest.TestCase):
    """All eleven, since November 17, 2026. Before that, three did."""

    def test_a_prompt_file_exists_for_every_step(self):
        for step in pipeline.STEP_IDS:
            self.assertTrue(os.path.exists(os.path.join(pipeline.PROMPTS_DIR, step + '.txt')),
                            '%s has no prompt file' % step)

    def test_the_whole_pipeline_runs_with_nothing_unfinished(self):
        report = pipeline.run(context(), model_mod.StubModel('{}'))
        self.assertEqual(pipeline.unfinished(report), [])

    def test_the_house_rules_are_prepended_to_every_step(self):
        marker = 'WRITING STYLE GUIDE'
        for step in pipeline.STEP_IDS:
            unit = pipeline.units_for(step, context())[0]
            self.assertIn(marker, pipeline.prompt_for(step, context(), unit), step)

    def test_the_style_guide_is_kept_in_one_place(self):
        """It sat word for word in four of the demo's prompts before it was extracted."""
        with open(os.path.join(pipeline.PROMPTS_DIR, '_rules.txt'), encoding='utf-8') as handle:
            self.assertIn('WRITING STYLE GUIDE', handle.read())
        for step in pipeline.STEP_IDS:
            with open(os.path.join(pipeline.PROMPTS_DIR, step + '.txt'), encoding='utf-8') as h:
                self.assertNotIn('WRITING STYLE GUIDE', h.read(), '%s has its own copy' % step)

    def test_no_comment_line_reaches_the_model(self):
        """The hash lines explain a prompt to whoever edits it, not to a model."""
        for step in pipeline.STEP_IDS:
            unit = pipeline.units_for(step, context())[0]
            for line in pipeline.prompt_for(step, context(), unit).splitlines():
                self.assertFalse(line.startswith('#'), '%s: %s' % (step, line))

    def test_no_placeholder_survives_into_a_sent_prompt(self):
        for step in pipeline.STEP_IDS:
            unit = pipeline.units_for(step, context())[0]
            prompt = pipeline.prompt_for(step, context(), unit)
            for token in (pipeline.MEASURE_TOKEN, pipeline.UNIT_TOKEN,
                          pipeline.KNOWLEDGE_TOKEN, pipeline.CONTEXT_TOKEN):
                self.assertNotIn(token, prompt, '%s left %s unfilled' % (step, token))

    def test_a_missing_prompt_file_raises_rather_than_returning_nothing(self):
        self.assertRaises(pipeline.PromptMissing, pipeline.load_prompt, 'S99')

    def test_the_plain_review_prompt_is_here_too(self):
        """M1 step 5 runs beside the pipeline and is not one of the eleven."""
        self.assertTrue(os.path.exists(
            os.path.join(pipeline.PROMPTS_DIR, pipeline.PLAIN_REVIEW_PROMPT)))

    def test_no_prompt_uses_a_dash(self):
        for name in sorted(os.listdir(pipeline.PROMPTS_DIR)):
            with open(os.path.join(pipeline.PROMPTS_DIR, name), encoding='utf-8') as handle:
                text = handle.read()
            self.assertNotIn(chr(0x2014), text, name)
            self.assertNotIn(chr(0x2013), text, name)


class ThePromptsSpeakTheSchemasVocabulary(unittest.TestCase):
    """A prompt that asks for a value the schema has no room for wastes the call."""

    def prompt(self, step):
        unit = pipeline.units_for(step, context())[0]
        return pipeline.prompt_for(step, context(), unit)

    def test_findings_ask_for_the_severities_the_schema_has(self):
        for step in ('P04', 'P06'):
            prompt = self.prompt(step)
            for value in schema.SEVERITIES:
                self.assertIn('"%s"' % value, prompt, '%s omits %s' % (step, value))

    def test_findings_ask_for_the_confidences_the_schema_has(self):
        for value in schema.CONFIDENCES:
            self.assertIn('"%s"' % value, self.prompt('P04'))

    def test_findings_ask_for_the_kinds_the_schema_has(self):
        for value in schema.FINDING_KINDS:
            self.assertIn('"%s"' % value, self.prompt('P04'))

    def test_findings_ask_for_the_three_levels(self):
        for value in schema.PATTERN_LEVELS:
            self.assertIn('"%s"' % value, self.prompt('P04'), value)

    def test_the_bigger_picture_asks_for_the_reaches_the_schema_has(self):
        for value in schema.REACHES:
            self.assertIn('"%s"' % value, self.prompt('P09'), value)

    def test_the_absence_check_asks_for_the_verdicts_the_schema_has(self):
        for value in schema.VERDICTS:
            self.assertIn('"%s"' % value, self.prompt('P10'), value)

    def test_the_absence_check_asks_for_the_three_parts_of_a_coverage_claim(self):
        prompt = self.prompt('P10')
        for field in ('claim_actor', 'claim_duty', 'claim_subject'):
            self.assertIn(field, prompt)

    def test_a_cue_is_asked_for_without_a_severity(self):
        """The key list only. The prose after it says a cue carries none, which is wanted."""
        prompt = self.prompt('P09')
        keys = prompt[prompt.index('"cues"'):]
        keys = keys[:keys.index('}]}') + 3]
        self.assertNotIn('severity', keys)
        self.assertNotIn('confidence', keys)

    def test_the_prompt_says_in_words_that_a_cue_carries_neither(self):
        self.assertIn('no severity and no confidence', self.prompt('P09'))


class WhatAStepIsGivenToWorkFrom(unittest.TestCase):
    def test_a_step_that_reads_stages_is_given_their_patterns(self):
        prompt = pipeline.prompt_for('P06', context())
        self.assertIn('CHECKS FROM THE PATTERN LIBRARY', prompt)

    def test_the_checks_are_patterns_and_not_six_thousand_record_ids(self):
        """Section review is routed 6,834 records. That is provenance, not a prompt."""
        self.assertGreater(len(pipeline.records_for('P04')), 6000)
        self.assertLess(len(pipeline.patterns_for('P04')), 400)

    def test_a_step_that_reads_no_stage_is_given_no_checks(self):
        self.assertEqual(pipeline.patterns_for('P07'), [])
        self.assertNotIn('CHECKS FROM THE PATTERN LIBRARY',
                         pipeline.prompt_for('P07', context()))

    def test_a_merged_check_is_read_as_well_as_an_original(self):
        """An original check is a string and one the merge added is a dict."""
        block = pipeline.knowledge_block('P06')
        self.assertNotIn('{', block, 'a dict leaked into the prompt instead of its check')

    def test_a_step_needing_earlier_output_refuses_to_run_without_it(self):
        bare = context()
        bare['carry'] = {}
        report = pipeline.run(bare, model_mod.StubModel('{}'))
        reasons = dict((s, st) for s, _, st, _ in pipeline.unfinished(report))
        self.assertEqual(reasons.get('P07'), 'no_context')

    def test_running_the_skeptic_on_nothing_is_not_a_clean_review(self):
        bare = context()
        bare['carry'] = {}
        self.assertRaises(pipeline.ContextMissing, pipeline.prompt_for, 'P07', bare)

    def test_a_section_prompt_names_the_section_it_is_reviewing(self):
        self.assertIn('sec2/a', pipeline.prompt_for('P04', context(), 'sec2/a'))


class TheModelSeam(unittest.TestCase):
    def test_a_request_is_identified_by_its_content(self):
        a = model_mod.Request('P04', 'sec1', model_mod.STRONG, 'hello')
        b = model_mod.Request('P04', 'sec1', model_mod.STRONG, 'hello')
        self.assertEqual(a.key(), b.key())

    def test_one_character_of_prompt_changes_the_key(self):
        a = model_mod.Request('P04', 'sec1', model_mod.STRONG, 'hello')
        b = model_mod.Request('P04', 'sec1', model_mod.STRONG, 'hello ')
        self.assertNotEqual(a.key(), b.key())

    def test_the_unit_is_part_of_the_key(self):
        a = model_mod.Request('P04', 'sec1', model_mod.STRONG, 'x')
        b = model_mod.Request('P04', 'sec2', model_mod.STRONG, 'x')
        self.assertNotEqual(a.key(), b.key())

    def test_the_model_name_is_part_of_the_key(self):
        a = model_mod.Request('P04', '', model_mod.STRONG, 'x')
        b = model_mod.Request('P04', '', model_mod.SMALL, 'x')
        self.assertNotEqual(a.key(), b.key())

    def test_a_recorded_reply_replays_exactly(self):
        request = model_mod.Request('P04', 'sec1', model_mod.STRONG, 'hello')
        recorded = model_mod.RecordedModel({request.key(): '{"a": 1}'})
        self.assertEqual(recorded.complete(request), '{"a": 1}')

    def test_a_miss_raises_rather_than_returning_nothing(self):
        recorded = model_mod.RecordedModel({})
        request = model_mod.Request('P04', 'sec1', model_mod.STRONG, 'hello')
        self.assertRaises(model_mod.ModelUnavailable, recorded.complete, request)

    def test_a_miss_says_what_was_missing(self):
        recorded = model_mod.RecordedModel({})
        try:
            recorded.complete(model_mod.Request('P04', 'sec9', model_mod.STRONG, 'x'))
        except model_mod.ModelUnavailable as unavailable:
            self.assertIn('P04', str(unavailable))
            self.assertIn('sec9', str(unavailable))

    def test_nothing_here_makes_a_network_call(self):
        """No key exists (D32), and these classes are why that does not block M1 step 6."""
        with open(os.path.join(ROOT, 'api', 'model.py'), encoding='utf-8') as handle:
            source = handle.read()
        for forbidden in ('import requests', 'urllib.request', 'http.client', 'socket'):
            self.assertNotIn(forbidden, source)

if __name__ == '__main__':
    unittest.main()


class TheStandingInstructionsDoNotVary(unittest.TestCase):
    """The caching guarantee, which is silent when it breaks.

    A provider's prompt cache keys on a prefix. If anything that varies by unit
    or by measure creeps in front of CACHE_BOUNDARY, every call pays full price
    for the whole library again and the prompt still works perfectly, so nothing
    fails and nobody notices until the bill arrives.
    """

    def other_measure(self):
        return {'measure': 'SEC. 9. ANOTHER ACT.\nA wholly different text.',
                'sections': {'sec9': 'SEC. 9. ANOTHER ACT.'},
                'critical_findings': ['z1'], 'absence_claims': ['z2'],
                'carry': {'findings': [{'id': 'z1'}],
                          'critical_findings': {'z1': {'id': 'z1'}},
                          'absence_claims': {'z2': {'id': 'z2'}},
                          'written_input': [{'id': 'z1'}]}}

    def test_every_unit_of_a_step_shares_the_prefix(self):
        prefix = pipeline.stable_prefix('P04')
        for unit in pipeline.units_for('P04', context()):
            self.assertTrue(pipeline.prompt_for('P04', context(), unit).startswith(prefix), unit)

    def test_a_different_measure_shares_the_same_prefix(self):
        for step in pipeline.STEP_IDS:
            self.assertEqual(pipeline.stable_prefix(step), pipeline.stable_prefix(step), step)
        a = pipeline.prompt_for('P04', context(), 'sec2')
        b = pipeline.prompt_for('P04', self.other_measure(), 'sec9')
        shared = pipeline.stable_prefix('P04')
        self.assertTrue(a.startswith(shared))
        self.assertTrue(b.startswith(shared))

    def test_the_boundary_appears_once(self):
        for step in pipeline.STEP_IDS:
            unit = pipeline.units_for(step, context())[0]
            prompt = pipeline.prompt_for(step, context(), unit)
            self.assertEqual(prompt.count(pipeline.CACHE_BOUNDARY), 1, step)

    def test_no_measure_text_appears_before_the_boundary(self):
        marker = 'UNIQUEMARKERFORTHISTEST'
        ctx = context()
        ctx['measure'] = ctx['measure'] + '\n' + marker
        ctx['sections']['sec2/a'] = marker
        for step in pipeline.STEP_IDS:
            unit = pipeline.units_for(step, ctx)[0]
            prompt = pipeline.prompt_for(step, ctx, unit)
            before = prompt.split(pipeline.CACHE_BOUNDARY)[0]
            self.assertNotIn(marker, before, '%s leaks the measure into the prefix' % step)

    def test_the_prefix_is_the_bulk_and_the_tail_is_small(self):
        prefix = pipeline.stable_prefix('P04')
        whole = pipeline.prompt_for('P04', context(), 'sec2/a')
        self.assertGreater(len(prefix), 10 * (len(whole) - len(prefix)))


class NothingIsLeftOutOnAGuess(unittest.TestCase):
    def section(self):
        return '(a) In General.--The Administrator may issue guidance as appropriate.'

    def test_a_pattern_that_fires_on_absence_is_always_sent(self):
        always, _, left = pipeline.split_patterns('P04', self.section())
        ids = set(p['id'] for p in always)
        for pattern in pipeline.patterns_for('P04'):
            if pattern.get('detect') == 'absence':
                self.assertIn(pattern['id'], ids, pattern['id'])

    def test_a_pattern_that_fires_on_structure_is_always_sent(self):
        always, _, _ = pipeline.split_patterns('P04', self.section())
        ids = set(p['id'] for p in always)
        for pattern in pipeline.patterns_for('P04'):
            if pattern.get('detect') == 'structure':
                self.assertIn(pattern['id'], ids, pattern['id'])

    def test_a_word_pattern_that_names_no_trigger_is_always_sent(self):
        always, _, _ = pipeline.split_patterns('P04', self.section())
        ids = set(p['id'] for p in always)
        for pattern in pipeline.patterns_for('P04'):
            if pattern.get('detect') == 'word' and not pipeline.cues_of(pattern):
                self.assertIn(pattern['id'], ids, pattern['id'])

    def test_a_word_pattern_whose_trigger_is_present_is_sent(self):
        _, matched, _ = pipeline.split_patterns('P04', self.section())
        self.assertTrue(matched)
        for pattern in matched:
            self.assertTrue(pipeline.can_fire_on(pattern, self.section()), pattern['id'])

    def test_a_word_pattern_whose_trigger_is_absent_is_left_out(self):
        _, _, left_out = pipeline.split_patterns('P04', self.section())
        self.assertTrue(left_out)
        for pid, reason in left_out:
            self.assertIn('trigger words', reason)
            self.assertTrue(reason.strip())

    def test_every_omission_names_the_words_it_looked_for(self):
        for pid, reason in pipeline.omissions('P04', context(), 'sec2/a'):
            self.assertIn('"', reason, '%s gives no words: %s' % (pid, reason))

    def test_nothing_is_left_out_of_a_step_that_does_not_cue_match(self):
        for step in pipeline.STEP_IDS:
            if step in pipeline.CUE_MATCHED_STEPS:
                continue
            self.assertEqual(pipeline.omissions(step, context()), [], step)

    def test_every_pattern_is_either_sent_or_explained(self):
        always, matched, left_out = pipeline.split_patterns('P04', self.section())
        self.assertEqual(len(always) + len(matched) + len(left_out),
                         len(pipeline.patterns_for('P04')))

    def test_a_pattern_can_fire_when_its_text_is_empty(self):
        """An empty section must not silently exclude everything."""
        always, matched, left_out = pipeline.split_patterns('P04', '')
        self.assertTrue(always)


class DetectDecidesWhichStepGetsAPattern(unittest.TestCase):
    def test_a_pattern_needing_outside_facts_goes_to_the_research_step(self):
        ids = set(p['id'] for p in pipeline.patterns_for('P08'))
        self.assertTrue(ids)
        for pattern in pipeline.patterns_for('P08'):
            self.assertEqual(pattern.get('detect'), 'external', pattern['id'])

    def test_a_process_pattern_goes_to_the_stakeholders_step(self):
        for pattern in pipeline.patterns_for('P09'):
            if pattern.get('detect') == 'process':
                continue
            self.assertNotEqual(pattern.get('detect'), 'external', pattern['id'])
        detects = set(p.get('detect') for p in pipeline.patterns_for('P09'))
        self.assertIn('process', detects)

    def test_section_review_is_asked_nothing_it_cannot_answer(self):
        """External facts and procedure are not in a section's words."""
        for pattern in pipeline.patterns_for('P04'):
            self.assertNotIn(pattern.get('detect'), ('external', 'process'), pattern['id'])

    def test_each_rehomed_detect_goes_to_exactly_one_step(self):
        for detect, home in pipeline.DETECT_HOME.items():
            homes = [s for s in pipeline.STEP_IDS
                     if any(p.get('detect') == detect for p in pipeline.patterns_for(s))]
            self.assertEqual(homes, [home], detect)


class EveryWordPatternCanBeFilteredOrSaysWhyNot(unittest.TestCase):
    """knowledge-index/pattern-cues.json, written November 17, 2026.

    43 word-detect patterns recorded no trigger, so each was sent on every call.
    37 now carry triggers taken from their own check text. The other 6 say why
    they cannot be filtered: their trigger is a comma, or "shall", or the tense
    of a verb. Recording the second group matters as much as the first, because
    without it someone writes triggers for them, and triggers that match
    everything filter nothing while looking like they do.
    """

    # Words so common in legislation that a trigger made of them excludes
    # nothing. A trigger here is not a filter, it is a decoration.
    USELESS = ('the', 'a', 'an', 'and', 'or', 'not', 'no', 'shall', 'may', 'is', 'are',
               'be', 'if', 'if the', 'unless', 'of', 'to', 'in', 'this', 'section', 'any')

    def setUp(self):
        with open(os.path.join(ROOT, 'knowledge-index', 'pattern-cues.json'),
                  encoding='utf-8') as handle:
            self.cues = json.load(handle)
        with open(os.path.join(ROOT, 'knowledge-index', 'pattern-library.json'),
                  encoding='utf-8') as handle:
            self.library = json.load(handle)['patterns']

    def test_no_vetted_word_pattern_is_left_without_triggers_or_a_reason(self):
        """The 331 the project lead vetted. All 43 that needed triggers have them."""
        for pattern in self.library:
            if pattern.get('detect') != 'word':
                continue
            if pattern.get('vetting') != 'project_lead_vetted':
                continue
            has = bool(pipeline.cues_of(pattern))
            excused = bool((pattern.get('not_cue_filterable') or '').strip())
            self.assertTrue(has or excused,
                            '%s is word-detect with neither triggers nor a reason'
                            % pattern['id'])

    def test_the_proposed_word_patterns_owed_triggers_are_counted(self):
        """D64 added 202 proposed patterns and 28 of them are word-detect with no
        triggers, so they are sent on every call.

        That is safe, because a pattern with no trigger is always sent and
        nothing is lost. It is not free: each one sits in the cached prefix. The
        number is pinned here so the debt is visible rather than discovered later
        as a mysterious prompt size, and so finishing it makes a test fail and
        say so.
        """
        owed = [p['id'] for p in self.library
                if p.get('detect') == 'word'
                and p.get('vetting') == 'wave1_pass3_proposed'
                and not pipeline.cues_of(p)
                and not (p.get('not_cue_filterable') or '').strip()]
        self.assertEqual(len(owed), 28, sorted(owed)[:5])

    def test_no_pattern_is_in_both_lists(self):
        self.assertEqual(set(self.cues['triggers']) & set(self.cues['not_filterable']), set())

    def test_every_id_is_a_real_pattern(self):
        known = set(p['id'] for p in self.library)
        for group in ('triggers', 'not_filterable'):
            for pid in self.cues[group]:
                self.assertIn(pid, known, '%s names %s' % (group, pid))

    def test_every_id_is_a_word_pattern_that_had_no_cues_of_its_own(self):
        by_id = dict((p['id'], p) for p in self.library)
        for group in ('triggers', 'not_filterable'):
            for pid in self.cues[group]:
                pattern = by_id[pid]
                self.assertEqual(pattern.get('detect'), 'word', pid)
                # Since D143 (audit item B6, option b) a pattern with its own cues may
                # gain variant triggers too. They arrive beside the originals as
                # `cue_triggers`; the originals' own `cues` are never edited, which
                # tests/test_repository.py holds field by field.
                if group == 'not_filterable':
                    self.assertFalse(pattern.get('cues'),
                                     '%s has its own cues, so it is filterable' % pid)

    def test_no_trigger_is_a_word_that_matches_everything(self):
        for pid, triggers in self.cues['triggers'].items():
            for trigger in triggers:
                self.assertNotIn(trigger.lower(), self.USELESS,
                                 '%s uses %r, which excludes nothing' % (pid, trigger))

    def test_every_trigger_is_lower_case_and_not_blank(self):
        for pid, triggers in self.cues['triggers'].items():
            self.assertTrue(triggers, pid)
            for trigger in triggers:
                self.assertEqual(trigger, trigger.lower(), '%s: %r' % (pid, trigger))
                self.assertTrue(trigger.strip(), pid)

    def test_every_reason_says_something(self):
        for pid, reason in self.cues['not_filterable'].items():
            self.assertGreater(len(reason), 40, '%s gives no reason' % pid)

    def test_an_unfilterable_pattern_is_sent_on_every_call(self):
        by_id = dict((p['id'], p) for p in self.library)
        for pid in self.cues['not_filterable']:
            self.assertTrue(pipeline.can_fire_on(by_id[pid], 'anything at all'), pid)
            self.assertTrue(pipeline.can_fire_on(by_id[pid], ''), pid)

    def test_a_trigger_actually_fires_its_pattern(self):
        by_id = dict((p['id'], p) for p in self.library)
        self.assertTrue(pipeline.can_fire_on(by_id['proviso-of-uncertain-reach'],
                                             'The Secretary may act: Provided that funds remain.'))
        self.assertFalse(pipeline.can_fire_on(by_id['proviso-of-uncertain-reach'],
                                              'The Secretary shall publish the list.'))

    def test_the_triggers_shrink_the_standing_instructions(self):
        """Measured against what the prefix would be with no triggers at all.

        A fixed number would have to be rebased every time the library grows,
        which is how a test stops measuring the thing it was written for. This
        compares the prefix as it is with the prefix if every word pattern were
        always sent, which is what the triggers actually buy.
        """
        with_triggers = len(pipeline.stable_prefix('P04'))
        saved = pipeline.cues_of
        try:
            pipeline.cues_of = lambda pattern: []
            without = len(pipeline.stable_prefix('P04'))
        finally:
            pipeline.cues_of = saved
        self.assertLess(with_triggers, without,
                        'the triggers are buying nothing in the standing instructions')

    def test_most_checks_are_explained_away_on_a_real_subsection(self):
        section = '(a) In General.--The Administrator may issue guidance as appropriate.'
        always, matched, left_out = pipeline.split_patterns('P04', section)
        self.assertGreater(len(left_out), 50)
        self.assertEqual(len(always) + len(matched) + len(left_out),
                         len(pipeline.patterns_for('P04')))


class AReplyIsParsedTolerantlyButNotInvented(unittest.TestCase):
    """Observed on real EFTA runs: a reply that is valid JSON most of the time
    and occasionally arrives with something before the opening brace.

    The prompts ask for JSON and nothing else, so a wrapper is tolerated. A
    reply with no JSON in it still fails, because reading a sentence as a result
    is worse than losing the call.
    """

    def test_plain_json_parses(self):
        self.assertEqual(pipeline.parse_reply('{"findings": []}'), {'findings': []})

    def test_a_code_fence_is_stripped(self):
        self.assertEqual(pipeline.parse_reply('```json\n{"findings": []}\n```'),
                         {'findings': []})

    def test_a_bare_fence_is_stripped(self):
        self.assertEqual(pipeline.parse_reply('```\n{"a": 1}\n```'), {'a': 1})

    def test_a_sentence_before_the_object_is_survived(self):
        self.assertEqual(pipeline.parse_reply('Here is the result:\n{"a": 1}'), {'a': 1})

    def test_an_empty_reply_fails(self):
        self.assertRaises(ValueError, pipeline.parse_reply, '   ')

    def test_a_reply_with_no_json_fails(self):
        """A step that answered in prose is a failure, not a result."""
        self.assertRaises(ValueError, pipeline.parse_reply,
                          'I could not analyse this section.')

    def test_the_failure_says_what_was_wrong(self):
        try:
            pipeline.parse_reply('no json here at all')
            self.fail('it accepted prose')
        except ValueError as problem:
            self.assertIn('no JSON', str(problem))

    def test_the_run_records_the_real_reason(self):
        report = pipeline.run(context(), model_mod.StubModel('I am afraid I cannot'))
        reasons = [p for _, _, status, p in pipeline.unfinished(report)
                   if status == 'unparsed_reply']
        self.assertTrue(reasons)
        self.assertIn('no JSON', reasons[0])


class WhatAStakeholderWantsIsASuggestion(unittest.TestCase):
    """D128. A stakeholder's "want" is inferred from the measure, never something the
    role said, so P09 writes it as a suggestion. Project lead, November 19, 2026: it
    "should be more suggestive" than the first real run's matter of fact wording."""

    def test_the_prompt_asks_for_suggestive_wording_and_shows_how(self):
        prompt = pipeline.stable_prefix('P09')
        self.assertIn('write it as a suggestion and never as a fact', prompt)
        self.assertIn('would likely want', prompt)
        self.assertIn('do not put words in its mouth', prompt)


class SeverityHasAScale(unittest.TestCase):
    """D133. No prompt defined the three levels, so the model picked cautiously and
    nothing on the Epstein Files Act was rated serious, though the Attorney General
    "may" hide survivors' details and never must. Project lead, November 19, 2026:
    "wouldn't the 'may' vs. 'shall' be considered serious? It impacts survivors' lives"."""

    def test_every_rating_step_and_the_skeptic_are_given_the_scale(self):
        for step in ('P04', 'P05', 'P06', 'P07'):
            prefix = pipeline.stable_prefix(step)
            self.assertIn('How serious a problem is depends on what the wording could do '
                          'to real people', prefix, step)
            self.assertIn('A protection for victims or the public that an official "may" '
                          'give but is never required to give is critical', prefix, step)
