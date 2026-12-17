"""D139: the skeptic stops dropping what the measure leaves out, the questions come back, and research is quick or deep.

On the Epstein Files Act run of November 20, 2026, three lenses found that the
law reaches only records the Justice Department holds, so Epstein records held
by other agencies are never released. The skeptic dropped all three, as "the
stated scope of the law" and a limit "every release order aimed at one
department shares", and because the finding "rests on facts the text does not
supply". Research, which runs after the skeptic, never saw it. The project lead:
"even if the bill was very narrowly defined, this should at least have been
caught and put into bigger picture."

  scope       a finding the skeptic finds accurate but outside what the measure
              deliberately reaches is a bigger-picture row, searched like any
              other row, and recorded; it is no longer dropped
  held        a finding that turns on a fact the measure does not give is held,
              researched with that fact as its question, and shown only if
              research bears it out; a drop now rests on the measure's words
  questions   the demo's fifteen question types are back word for word, and the
              Questions step's answers become findings and bigger-picture rows
  research    quick or deep, chosen with the register: quick researches only
              what a finding cannot stand without, at the pre-D137 limits; deep
              also has the Questions step research the industry first, and
              researches every critical finding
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
import anthropic_model as am  # noqa: E402
import current_law  # noqa: E402
import durable  # noqa: E402
import facts  # noqa: E402
import model as model_mod  # noqa: E402
import pipeline  # noqa: E402
from test_research import NEWS, search_blocks, usage  # noqa: E402

# Numbered as a whole measure: [1] SEC. [2] 2. [3] RECORDS. [4] (a) The agency ...
MEASURE = ('SEC. 2. RECORDS.\n'
           '(a) The agency shall publish the records of the small operator exemption.\n')

QUESTION = 'Which other offices hold records of the small operator exemption?'

SCOPE = {'title': 'The duty reaches only the records this one agency holds',
         'substance': 'scope: records held by any other office are not reached.',
         'kind': 'risk', 'severity': 'significant', 'confidence': 'high', 'level': 'text',
         'sentences': [1], 'records': ['r1']}
HELD = {'title': 'Exemption records held by another office may never be published',
        'substance': 'held: another office may hold records of the exemption.',
        'kind': 'risk', 'severity': 'significant', 'confidence': 'high', 'level': 'text',
        'sentences': [1], 'records': ['r1']}

OUTSIDE = {'part': 'Exemption records held by a second regulator',
           'note': 'A second regulator keeps its own files on exempt firms, which this '
                   'measure does not reach.'}

PASSAGE = '412 firms qualify for the small operator exemption.'


def fact(supports):
    out = {'finding': 'P04/sec2/a/2', 'question': QUESTION, 'heading': '412 firms qualify',
           'answer': '412 firms qualify for the small operator exemption.',
           'date': '2026-03-03',
           'sources': [{'url': NEWS, 'title': 'Exempt firms', 'published': '2026-03-03',
                        'passage': PASSAGE}]}
    if supports is not None:
        out['supports'] = supports
    return out


def carried(prompt):
    return json.loads(prompt.split('FINDINGS:\n')[1].split('\n\nMEASURE')[0])


class Scripted(model_mod.Model):
    """Section review finds both; the skeptic scopes one and holds the other."""

    name = 'scripted'

    def __init__(self, supports=True, found=True, scope_verdict='outside_scope'):
        self.supports = supports
        self.found = found
        self.scope_verdict = scope_verdict
        self.requests = []

    def complete(self, request):
        self.requests.append(request)
        step = request.step
        if step == 'P04':
            return json.dumps({'findings': [dict(SCOPE), dict(HELD)]})
        if step == 'P03':
            return json.dumps({'questions': [{'ty': 'System and supply chain',
                                              'q': 'Who holds records of the exemption?',
                                              'a': 'The agency and a second regulator.',
                                              'unverified': True}],
                               'findings': [], 'outside': [dict(OUTSIDE)]})
        if step == 'P07':
            verdicts = []
            for item in carried(request.prompt):
                if item['substance'].startswith('scope'):
                    verdicts.append({'id': item['id'], 'verdict': self.scope_verdict,
                                     'case_against': 'The measure names one agency.',
                                     'sentences': [4], 'why': 'Its scope is one agency.'})
                elif item['substance'].startswith('held'):
                    verdicts.append({'id': item['id'], 'verdict': 'held',
                                     'case_against': 'Nothing says another office holds any.',
                                     'missing': QUESTION, 'why': 'It turns on a fact.'})
            return json.dumps({'verdicts': verdicts})
        if step == 'P08' and facts.is_fact_unit(request.unit):
            found = [fact(self.supports)] if self.found else []
            return model_mod.Reply(json.dumps({'facts': found, 'open': []}),
                                   am.research_from(search_blocks(),
                                                    usage(searches=1, fetches=4)))
        if step == 'P11':
            items = json.loads(request.prompt.split('WRITTEN INPUT:\n')[1]
                               .split('\n\nWRITE IN THIS REGISTER')[0])
            return json.dumps({'written': [{'id': i['id'], 'text': i['substance']}
                                           for i in items], 'held': []})
        return '{}'

    def steps(self, step):
        return [r for r in self.requests if r.step == step]

    def spent(self):
        return 0.0


def run(model, **kw):
    return analyse.analyse(MEASURE, model, index_version='test-index', skeptic_seed=7, **kw)


def ids(result):
    return [f['claim_id'] for f in result['findings']]


def rows_of(result):
    """Every bigger-picture row, shown or held back by the gates, by its label."""
    shown = [r['part'] for r in result['parts']['bigger_picture'].get('map') or []]
    return shown + [r['part'] for r in result.get('bigger_picture_withheld') or []]


class AScopeLimitGoesToTheBiggerPicture(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.model = Scripted()
        cls.result = run(cls.model)

    def test_it_is_not_shown_as_a_finding(self):
        self.assertNotIn('P04/sec2/a/1', ids(self.result))

    def test_it_is_a_row_of_the_bigger_picture(self):
        self.assertIn(SCOPE['title'], rows_of(self.result))

    def test_it_is_context_and_is_not_sent_to_the_search_since_d143(self):
        """D143 (audit item B4): a row about the measure's scope is context, not a
        statement about current law, so it does not wait on the search."""
        units = [r.unit.split('#')[0] for r in self.model.steps('P10')]
        self.assertNotIn(pipeline.SCOPE_PREFIX + '1', units)

    def test_it_is_recorded_with_the_skeptics_case(self):
        moved = self.result['moved_to_bigger_picture']
        self.assertEqual([m['claim_id'] for m in moved], ['P04/sec2/a/1'])
        self.assertEqual(moved[0]['skeptic']['why'], 'Its scope is one agency.')
        outcome = dict((e['claim_id'], e['outcome'])
                       for e in self.result['by_source']['pipeline'])
        self.assertEqual(outcome['P04/sec2/a/1'], 'moved_to_bigger_picture')
        self.assertNotIn('P04/sec2/a/1', self.result['dropped_by_skeptic'])

    def test_the_questions_outside_list_is_a_row_too(self):
        self.assertIn(OUTSIDE['part'], rows_of(self.result))

    def test_outside_the_scope_must_point_at_the_sentences_that_set_it(self):
        judged = pipeline.judge({'verdict': 'outside_scope', 'case_against': 'One agency.'},
                                {'severity': 'significant'}, MEASURE)
        self.assertFalse(judged['accepted'])


class AHeldFindingIsDecidedByResearch(unittest.TestCase):

    def test_the_fact_it_turns_on_is_researched(self):
        model = Scripted()
        run(model)
        p08 = model.steps('P08')
        self.assertEqual([r.unit for r in p08], ['facts-01'])
        self.assertIn(QUESTION, p08[0].prompt)
        self.assertIn('"held"', p08[0].prompt)

    def test_shown_when_research_bears_it_out(self):
        result = run(Scripted(supports=True))
        self.assertIn('P04/sec2/a/2', ids(result))
        record = result['held_for_research']
        self.assertEqual([(r['claim_id'], r['outcome']) for r in record],
                         [('P04/sec2/a/2', 'supported')])

    def test_not_shown_when_research_shows_it_wrong(self):
        result = run(Scripted(supports=False))
        self.assertNotIn('P04/sec2/a/2', ids(result))
        self.assertEqual(result['held_for_research'][0]['outcome'], 'contradicted')
        outcome = dict((e['claim_id'], e['outcome'])
                       for e in result['by_source']['pipeline'])
        self.assertEqual(outcome['P04/sec2/a/2'], 'not_borne_out')

    def test_shown_with_its_question_when_research_found_nothing(self):
        """D142 (audit item B2): unsettled is shown, rated, with its question."""
        result = run(Scripted(found=False))
        self.assertIn('P04/sec2/a/2', ids(result))
        self.assertEqual(result['held_for_research'][0]['outcome'], 'unsettled')
        finding = [f for f in result['findings'] if f['claim_id'] == 'P04/sec2/a/2'][0]
        self.assertEqual(finding['worth_considering'], QUESTION)
        self.assertTrue(finding.get('severity'))

    def test_a_finding_research_bore_out_carries_no_question(self):
        result = run(Scripted(supports=True))
        finding = [f for f in result['findings'] if f['claim_id'] == 'P04/sec2/a/2'][0]
        self.assertNotIn('worth_considering', finding)

    def test_consolidation_waits_for_research(self):
        self.assertIn('P08', pipeline.DEPENDS_ON[pipeline.CONSOLIDATE])


class TheSkepticNoLongerDropsWhatOtherLawsShare(unittest.TestCase):

    def prompt(self, name):
        with open(os.path.join(ROOT, 'api', 'prompts', name), encoding='utf-8') as handle:
            return pipeline.strip_comments(handle.read())

    def test_every_law_of_this_kind_is_not_a_reason_to_drop(self):
        self.assertNotIn('something every measure of this kind does', self.prompt('P07.txt'))
        self.assertNotIn('Do not report a limit that every law of this kind shares',
                         self.prompt('_rating.txt'))
        self.assertIn('never a reason to drop', self.prompt('P07.txt'))

    def test_the_skeptic_is_offered_both_new_verdicts(self):
        text = self.prompt('P07.txt')
        self.assertIn('"outside_scope"', text)
        self.assertIn('"held"', text)


class TheQuestionTypesAreBack(unittest.TestCase):

    def demo_types(self):
        with open(os.path.join(ROOT, 'evaluation-set', 'runner', 'prompts', 'p1.txt'),
                  encoding='utf-8') as handle:
            lines = handle.read().split('\n')
        start = lines.index('QUESTION TYPES to draw on (also ask anything else the text calls for):')
        out = []
        for line in lines[start + 1:]:
            if not line.strip():
                break
            out.append(line)
        return out

    def test_all_fifteen_word_for_word(self):
        types = self.demo_types()
        self.assertEqual(len(types), 15)
        prompt = pipeline.load_prompt('P03')
        for line in types:
            self.assertIn(line, prompt)

    def test_the_answers_become_findings_that_cite_records_and_point_at_sentences(self):
        self.assertIn('P03', pipeline.FINDING_SOURCES)
        self.assertIn('P03', pipeline.POINTS_AT_SENTENCES)
        self.assertEqual(pipeline.READS['P03'], pipeline.READS[pipeline.WHOLE_BILL])
        self.assertIn('"findings"', pipeline.load_prompt('P03'))
        self.assertIn('"outside"', pipeline.load_prompt('P03'))

    def test_the_skeptic_still_waits_for_the_questions(self):
        self.assertIn('P03', pipeline.DEPENDS_ON[pipeline.SKEPTIC_STEP])

    def test_the_prompt_names_no_real_case(self):
        self.assertNotIn('Epstein', pipeline.load_prompt('P03'))


class QuickOrDeepResearch(unittest.TestCase):

    def test_quick_sends_the_questions_no_tools_and_inquiry_the_old_limits(self):
        quick = {'research': 'quick'}
        self.assertIsNone(pipeline.tools_for('P03', quick))
        self.assertEqual(pipeline.tools_for('P08', quick)[model_mod.WEB_FETCH]['max_uses'],
                         pipeline.QUICK_FETCHES_PER_CALL)

    def test_deep_researches_the_industry_in_the_questions_step(self):
        deep = {'research': 'deep'}
        self.assertEqual(pipeline.tools_for('P03', deep)[model_mod.WEB_SEARCH]['max_uses'],
                         pipeline.QUESTIONS_SEARCHES_PER_CALL)
        self.assertEqual(pipeline.tools_for('P08', deep), pipeline.RESEARCH_TOOLS['P08'])
        self.assertIn('industry', pipeline.load_prompt('P03'))
        self.assertIn('RESEARCH: deep', pipeline.data_section('P03', dict(deep, measure=MEASURE)))

    def test_deep_is_the_default(self):
        self.assertEqual(pipeline.DEFAULT_RESEARCH, 'deep')
        self.assertEqual(pipeline.research_of({}), 'deep')

    def test_quick_makes_no_inquiry_on_critical_findings(self):
        context = {'critical_findings': ['P04/sec2/a/1'], 'fact_units': ['facts-01']}
        self.assertEqual(pipeline.units_for('P08', dict(context, research='quick')),
                         ['facts-01'])
        self.assertEqual(pipeline.units_for('P08', dict(context, research='deep')),
                         ['P04/sec2/a/1', 'facts-01'])

    def test_a_quick_run_sends_the_questions_step_no_tools(self):
        quick, deep = Scripted(), Scripted()
        got = run(quick, research='quick')
        run(deep, research='deep')
        self.assertIsNone(quick.steps('P03')[0].tools)
        self.assertTrue(deep.steps('P03')[0].tools)
        self.assertEqual(got['research_depth'], 'quick')

    def test_an_unknown_depth_is_refused(self):
        with self.assertRaises(ValueError):
            run(Scripted(), research='medium')

    def test_the_quote_counts_less_research_for_quick(self):
        context = {'measure': MEASURE, 'sections': {'sec2/a': MEASURE}}
        def p08(depth):
            row = next(r for r in analyse.plan_for(dict(context, research=depth))
                       if r['step'] == 'P08')
            return row['units']
        self.assertLess(p08('quick'), p08('deep'))

    def test_a_queued_job_carries_it(self):
        self.assertEqual(durable.payload('r', 't', 'plain', 'v', research='quick')['research'],
                         'quick')
        self.assertEqual(durable.payload('r', 't', 'plain', 'v')['research'], 'deep')

    def test_the_bigger_picture_reads_all_three_sources(self):
        report = [{'step': 'P03', 'results': [{'unit': '', 'status': 'complete',
                                               'output': {'outside': [OUTSIDE]}}]}]
        more = [(pipeline.SCOPE_PREFIX + '1', {'part': 'x', 'note': 'y', 'reach': 'untouched'})]
        units = [u for u, _ in current_law.bigger_rows(report, more)]
        self.assertEqual(units, [current_law.OUTSIDE_PREFIX + '1', pipeline.SCOPE_PREFIX + '1'])


if __name__ == '__main__':
    unittest.main()
