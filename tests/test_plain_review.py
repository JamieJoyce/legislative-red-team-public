"""The plain single-prompt review runs beside the pipeline (roadmap M1 step 5).

For every measure, one call to a strong model with a short fixed prompt and no
knowledge index. Its findings are claims marked `from_plain_review`, they go
through the same skeptic and the same gates as the pipeline's, and the ones that
pass are merged with the pipeline's: a plain review finding whose quoted words
overlap a shown pipeline finding's is combined into it, and one only the plain
review made is kept and marked. The result keeps both reviews apart, so the
evaluation project (D106) can score each on its own.

Every test uses a stub model. Nothing here calls a real one.
"""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import json
import os
import sys
import threading
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))
import analyse  # noqa: E402
import gates  # noqa: E402
import live  # noqa: E402
import model as model_mod  # noqa: E402
import pipeline  # noqa: E402

PR = pipeline.PLAIN_REVIEW

# Numbered as a whole measure: [1] SEC. [2] 2. [3] GUIDANCE. [4] (a) The
# Administrator shall ... [5] The guidance takes effect ... [6] (b) The
# Administrator may waive the deadline. Section sec2/a holds 4 and 5 as its
# own sentences 1 and 2, and sec2/b holds 6 as its sentence 1.
MEASURE = ('SEC. 2. GUIDANCE.\n'
           '(a) The Administrator shall issue guidance within 30 days. '
           'The guidance takes effect on publication.\n'
           '(b) The Administrator may waive the deadline.')
SECTION_A = ('The Administrator shall issue guidance within 30 days. '
             'The guidance takes effect on publication.')
SECTION_B = 'The Administrator may waive the deadline.'

PIPELINE_TITLE = 'The bill sets no consequence for missing the thirty day deadline'
PLAIN_TITLE = 'Nothing happens to the agency if the guidance is late'


def pipeline_finding(**over):
    item = {'title': PIPELINE_TITLE,
            'substance': 'The bill gives a deadline and attaches no penalty to missing it.',
            'kind': 'defect', 'severity': 'significant', 'confidence': 'high',
            'level': 'text', 'sentences': [1], 'records': ['r1']}
    item.update(over)
    return item


def plain_finding(**over):
    item = {'title': PLAIN_TITLE,
            'substance': 'The thirty day deadline has no penalty attached.',
            'kind': 'defect', 'severity': 'significant', 'level': 'text',
            'sentences': [4]}
    item.update(over)
    return item


def carried(prompt):
    """The findings block of a skeptic prompt, as the skeptic received it."""
    return json.loads(prompt.split('FINDINGS:\n')[1].split('\n\nMEASURE')[0])


class Scripted(model_mod.Model):
    """Answers each step from a table; the skeptic answers through `verdict`.

    `verdict(item, unit)` is given one finding as the skeptic sees it and the
    skeptic unit ('' or 'repeat'), and returns a verdict dict or None.
    """

    name = 'scripted'

    def __init__(self, sections=None, plain=None, verdict=None, delay_for=None):
        self.sections = sections if sections is not None else {'sec2/a': [pipeline_finding()]}
        self.plain = plain if plain is not None else [plain_finding()]
        self.verdict = verdict
        self.delay_for = dict(delay_for or {})
        self.requests = []
        self.lock = threading.Lock()

    def complete(self, request):
        with self.lock:
            self.requests.append(request)
        if request.step in self.delay_for:
            time.sleep(self.delay_for[request.step])
        step = request.step
        if step == 'P04':
            return json.dumps({'findings': self.sections.get(request.unit, [])})
        if step == PR:
            return json.dumps({'findings': self.plain})
        if step == 'P07':
            verdicts = []
            for item in carried(request.prompt):
                got = self.verdict(item, request.unit) if self.verdict else None
                if got:
                    verdicts.append(dict(got, id=item['id']))
            return json.dumps({'verdicts': verdicts})
        if step == 'P11':
            return json.dumps({'written': [], 'held': []})
        return json.dumps({'findings': []})

    def calls(self, step):
        return [r for r in self.requests if r.step == step]

    def spent(self):
        return 0.0


def confirm(item, unit):
    return {'verdict': 'confirmed', 'case_against': 'The deadline may be enforced elsewhere.',
            'sentences': [4], 'why': 'Sentence four sets the deadline.'}


def run_analysis(the_model, **kw):
    return analyse.analyse(MEASURE, the_model, index_version='v1', skeptic_seed=11, **kw)


class ItRunsForEveryMeasureWithNoIndex(unittest.TestCase):

    def test_it_is_scheduled_beside_the_eleven_steps(self):
        self.assertNotIn(PR, pipeline.STEP_IDS)
        self.assertIn(PR, pipeline.RUN_STEPS)
        self.assertIn(PR, pipeline.order())

    def test_it_reads_no_index_and_depends_on_nothing(self):
        self.assertEqual(pipeline.READS[PR], ())
        self.assertEqual(pipeline.records_for(PR), [])
        self.assertEqual(pipeline.patterns_for(PR), [])
        self.assertEqual(pipeline.DEPENDS_ON[PR], ())

    def test_it_uses_the_strong_model(self):
        self.assertEqual(pipeline.MODEL_FOR[PR], model_mod.STRONG)

    def test_one_call_per_measure(self):
        the_model = Scripted()
        pipeline.run({'measure': MEASURE, 'sections': {'sec2/a': SECTION_A},
                      'skeptic_seed': 3}, the_model)
        self.assertEqual(len(the_model.calls(PR)), 1)

    def test_it_runs_with_one_worker_too(self):
        the_model = Scripted()
        report = pipeline.run({'measure': MEASURE, 'sections': {'sec2/a': SECTION_A},
                               'skeptic_seed': 3}, the_model, workers=1)
        self.assertEqual(len(the_model.calls(PR)), 1)
        entry = next(e for e in report if e['step'] == PR)
        self.assertEqual(entry['results'][0]['status'], 'complete')

    def test_it_is_quoted_for(self):
        context = {'measure': MEASURE, 'sections': {'sec2/a': SECTION_A}}
        steps = [row['step'] for row in analyse.plan_for(context)]
        self.assertIn(PR, steps)


class ThePromptIsShortFixedAndBare(unittest.TestCase):

    def prompt(self):
        return pipeline.prompt_for(PR, {'measure': MEASURE, 'sections': {}})

    def test_it_asks_the_demos_plain_question_word_for_word(self):
        with open(os.path.join(ROOT, 'evaluation-set', 'runner', 'prompts', 'plain.txt'),
                  encoding='utf-8') as handle:
            question = handle.read().strip()
        self.assertIn(question, self.prompt())

    def test_it_carries_no_house_rules_no_style_guide_and_no_checks(self):
        prompt = self.prompt()
        self.assertNotIn('WRITING STYLE GUIDE', prompt)
        self.assertNotIn('CHECKS FROM THE PATTERN LIBRARY', prompt)
        self.assertNotIn('FURTHER CHECKS', prompt)

    def test_it_is_shown_the_measure_numbered_so_it_can_point(self):
        prompt = self.prompt()
        self.assertIn('MEASURE, one numbered sentence per line', prompt)
        self.assertIn('[4] (a) The Administrator shall issue guidance within 30 days.', prompt)
        self.assertIn('"sentences"', prompt)
        self.assertNotIn('"quote"', prompt)

    def test_its_prefix_is_the_same_for_every_measure(self):
        one = pipeline.prompt_for(PR, {'measure': MEASURE})
        two = pipeline.prompt_for(PR, {'measure': SECTION_B})
        prefix = pipeline.stable_prefix(PR)
        self.assertTrue(one.startswith(prefix))
        self.assertTrue(two.startswith(prefix))


class ItFinishesInTheFirstWaveWithoutHoldingTheSecond(unittest.TestCase):

    def test_it_starts_beside_classification(self):
        events = []
        pipeline.run({'measure': MEASURE, 'sections': {'sec2/a': SECTION_A},
                      'skeptic_seed': 3}, Scripted(),
                     on_event=lambda k, d: events.append((k, d)), workers=4)
        started = [d['step'] for k, d in events if k == 'step_started']
        self.assertLess(started.index(PR), started.index('P02'))

    def test_the_branches_do_not_wait_for_it_but_the_skeptic_does(self):
        spans = {}
        lock = threading.Lock()

        class Timed(Scripted):
            def complete(self, request):
                began = time.time()
                reply = Scripted.complete(self, request)
                with lock:
                    spans.setdefault(request.step, []).append(
                        (began, time.time(), request.unit))
                return reply

        pipeline.run({'measure': MEASURE, 'sections': {'sec2/a': SECTION_A},
                      'skeptic_seed': 3}, Timed(delay_for={PR: 0.4}), workers=4)
        plain_ended = spans[PR][0][1]
        self.assertLess(spans['P02'][0][0], plain_ended,
                        'the five branches waited for the plain review')
        # Since D137 the skeptic streams: it may start on other lenses' findings
        # while the plain review runs, but never on the plain review's before it
        # ends, and it does not finish until it has them.
        own = [s for s in spans['P07'] if '-PR-' in s[2]]
        self.assertTrue(own, 'the plain review\'s findings were never reviewed')
        for began, _, _ in own:
            self.assertGreaterEqual(began, plain_ended,
                                    'the skeptic reviewed the plain review before it ended')


class ItSaysWhatItIsDoing(unittest.TestCase):

    def test_unit_and_lead_events_like_any_other_step(self):
        events = []
        pipeline.run({'measure': MEASURE, 'sections': {'sec2/a': SECTION_A},
                      'skeptic_seed': 3}, Scripted(),
                     on_event=lambda k, d: events.append((k, d)))
        kinds = [(k, d.get('step')) for k, d in events]
        for kind in ('step_started', 'unit_started', 'unit_finished', 'step_finished'):
            self.assertIn((kind, PR), kinds, kind)
        leads = [d for k, d in events if k == 'leads' and d['step'] == PR]
        # A lead carries the finding's own words since D137, shown as being checked.
        self.assertEqual(leads[0]['leads'][0]['id'], 'PR/measure/1')
        self.assertEqual(leads[0]['leads'][0]['path'], 'measure')
        self.assertEqual(leads[0]['leads'][0]['title'], PLAIN_TITLE)


class ItsFindingsAreClaimsLikeAnyOther(unittest.TestCase):

    def report(self, **kw):
        return pipeline.run({'measure': MEASURE, 'sections': {'sec2/a': SECTION_A},
                             'skeptic_seed': 3}, Scripted(**kw))

    def test_they_carry_the_plain_review_mark_and_the_pipelines_do_not(self):
        claims = dict((c['claim_id'], c) for c in analyse.claims_from(self.report()))
        self.assertTrue(claims['PR/measure/1']['from_plain_review'])
        self.assertEqual(claims['PR/measure/1']['found_by'], ['plain_review'])
        self.assertFalse(claims['P04/sec2/a/1']['from_plain_review'])
        self.assertEqual(claims['P04/sec2/a/1']['found_by'], ['pipeline'])

    def test_they_go_to_the_skeptic_with_the_rest(self):
        the_model = Scripted()
        pipeline.run({'measure': MEASURE, 'sections': {'sec2/a': SECTION_A},
                      'skeptic_seed': 3}, the_model)
        # Each lens's findings go in their own batches since D137; across the
        # first pass the skeptic is sent both.
        sent = [i for r in the_model.calls('P07') if pipeline.pass_of(r.unit) == ''
                for i in carried(r.prompt)]
        self.assertEqual(len(sent), 2)

    def test_the_skeptic_cannot_tell_which_review_found_it(self):
        the_model = Scripted()
        pipeline.run({'measure': MEASURE, 'sections': {'sec2/a': SECTION_A},
                      'skeptic_seed': 3}, the_model)
        for request in the_model.calls('P07'):
            block = json.dumps(carried(request.prompt))
            self.assertNotIn(PR + '/', block)
            self.assertNotIn('plain', block.lower())
            self.assertNotIn('P04', block)

    def test_a_text_finding_that_points_at_nothing_is_withheld_by_gate_1(self):
        """Roadmap M1 step 5.1: the same gates. The plain review is no longer let off."""
        claim = {'claim_id': 'PR/measure/1', 'claim_kind': 'finding', 'unit': '',
                 'level': 'text', 'quotes': [], 'records': [],
                 'from_plain_review': True}
        failures = gates.gate_1({'text': MEASURE, 'sections': {'measure': MEASURE},
                                 'claims': [claim]})
        self.assertEqual([f['gate'] for f in failures], [1])

    def test_it_still_needs_no_index_record(self):
        claim = {'claim_id': 'PR/measure/1', 'claim_kind': 'finding', 'records': [],
                 'from_plain_review': True}
        self.assertEqual(gates.gate_2({'claims': [claim]}), [])


class TheTwoReviewsAreMerged(unittest.TestCase):

    def test_a_duplicate_is_combined_into_the_pipelines_finding(self):
        """The plain review points at measure sentence 4, which is section
        sec2/a's sentence 1, where the pipeline's finding points."""
        result = run_analysis(Scripted(verdict=confirm))
        ids = [f['claim_id'] for f in result['findings']]
        self.assertEqual(ids, ['P04/sec2/a/1'])
        shown = result['findings'][0]
        self.assertEqual(shown['found_by'], ['pipeline', 'plain_review'])
        self.assertEqual(shown['plain_review_ids'], ['PR/measure/1'])
        plain = result['by_source']['plain_review'][0]
        self.assertEqual(plain['outcome'], 'merged')
        self.assertEqual(plain['merged_into'], ['P04/sec2/a/1'])

    def test_a_finding_only_the_plain_review_made_is_kept_and_marked(self):
        the_model = Scripted(plain=[plain_finding(sentences=[6], title='The waiver has no limit.')],
                             verdict=confirm)
        result = run_analysis(the_model)
        by_id = dict((f['claim_id'], f) for f in result['findings'])
        self.assertEqual(sorted(by_id), ['P04/sec2/a/1', 'PR/measure/1'])
        self.assertEqual(by_id['PR/measure/1']['found_by'], ['plain_review'])
        self.assertTrue(by_id['PR/measure/1']['from_plain_review'])
        self.assertEqual(by_id['P04/sec2/a/1']['found_by'], ['pipeline'])
        self.assertNotIn('plain_review_ids', by_id['P04/sec2/a/1'])

    def test_a_different_sentence_of_the_same_section_is_not_a_duplicate(self):
        the_model = Scripted(plain=[plain_finding(sentences=[5])], verdict=confirm)
        result = run_analysis(the_model)
        self.assertEqual(sorted(f['claim_id'] for f in result['findings']),
                         ['P04/sec2/a/1', 'PR/measure/1'])

    def test_a_plain_review_finding_the_skeptic_drops_is_not_shown(self):
        def drop_plain(item, unit):
            if 'penalty attached' in item['substance']:
                # Since D139 a drop points at the measure's sentences.
                return {'verdict': 'dropped', 'case_against': 'It repeats another.',
                        'sentences': [6], 'why': 'Repeat.'}
            return confirm(item, unit)
        the_model = Scripted(plain=[plain_finding(sentences=[6])], verdict=drop_plain)
        result = run_analysis(the_model)
        self.assertEqual([f['claim_id'] for f in result['findings']], ['P04/sec2/a/1'])
        self.assertEqual(result['dropped_by_skeptic'], ['PR/measure/1'])
        self.assertEqual(result['by_source']['plain_review'][0]['outcome'],
                         'dropped_by_skeptic')

    def test_a_plain_review_finding_whose_twin_was_dropped_stands_alone(self):
        def drop_pipeline(item, unit):
            if 'penalty to missing' in item['substance']:
                return {'verdict': 'dropped', 'case_against': 'Section b allows waiver.',
                        'sentences': [6], 'why': 'Waiver.'}
            return confirm(item, unit)
        result = run_analysis(Scripted(verdict=drop_pipeline))
        self.assertEqual([f['claim_id'] for f in result['findings']], ['PR/measure/1'])
        self.assertEqual(result['findings'][0]['found_by'], ['plain_review'])

    def test_the_result_keeps_both_reviews_apart_for_scoring(self):
        result = run_analysis(Scripted(verdict=confirm))
        self.assertEqual(sorted(result['by_source']), ['pipeline', 'plain_review'])
        self.assertEqual([e['claim_id'] for e in result['by_source']['pipeline']],
                         ['P04/sec2/a/1'])
        self.assertEqual([e['claim_id'] for e in result['by_source']['plain_review']],
                         ['PR/measure/1'])
        entry = result['by_source']['pipeline'][0]
        self.assertEqual(entry['outcome'], 'shown')
        self.assertEqual(entry['skeptic']['verdict'], 'confirmed')
        self.assertTrue(entry['quotes'])

    def test_no_model_prose_is_recorded_by_source(self):
        result = run_analysis(Scripted(verdict=confirm))
        text = json.dumps(result['by_source'])
        self.assertNotIn(PLAIN_TITLE, text)
        self.assertNotIn('enforced elsewhere', text)

    def test_a_merged_plain_review_lead_is_cleared_on_the_live_screen(self):
        result = run_analysis(Scripted(verdict=confirm))
        cleared, set_aside = live.outcome(result)
        self.assertIn('PR/measure/1', cleared)
        self.assertNotIn('PR/measure/1', set_aside)


class OverlapIsMeasuredOnTheWholeMeasure(unittest.TestCase):

    def test_a_section_quote_and_a_measure_quote_are_compared_in_one_frame(self):
        import intake
        got = intake.intake(MEASURE)
        starts = analyse.section_starts(got['normalized'], got['units'])
        section = {'quotes': [{'section_id': 'sec2/b', 'char_start': 0,
                               'char_end': len(SECTION_B)}]}
        spans = analyse.measure_spans(section, starts)
        a, b = spans[0]
        self.assertEqual(got['normalized'][a:b], SECTION_B)


if __name__ == '__main__':
    unittest.main()


class APlainReviewFindingMergesIntoOneFindingOnly(unittest.TestCase):
    """Found on the first real run, November 19, 2026: 12 plain review findings
    marked 77 pipeline findings, because each was combined into every finding
    whose words it overlapped."""

    def test_it_marks_only_the_pipeline_finding_it_overlaps_most(self):
        starts = {'measure': 0}
        def claim(cid, spans, plain=False):
            return {'claim_id': cid, 'from_plain_review': plain, 'found_by': ['pipeline'],
                    'quotes': [{'section_id': 'measure', 'char_start': a, 'char_end': b}
                               for a, b in spans]}
        wide = claim('PR/measure/1', [(0, 100)], plain=True)
        wide['found_by'] = ['plain_review']
        small = claim('P04/a/1', [(10, 20)])
        big = claim('P04/a/2', [(30, 90)])
        shown, merged = analyse.merge_plain_review([small, big, wide], starts)
        self.assertEqual(merged, {'PR/measure/1': ['P04/a/2']})
        self.assertEqual(small['found_by'], ['pipeline'])
        self.assertIn('plain_review', big['found_by'])
