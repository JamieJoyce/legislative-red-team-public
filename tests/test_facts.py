"""Facts a finding needs: researched with sources, then written into the finding (D127).

On the first real run a section review finding said Epstein "may have been held
more than once" and stopped, because section review reads the bill and nothing
else and may not state a fact without a source. These hold that a finding which
names the facts it needs gets them, from a page research read, and only then:

  the batches    findings that named facts are researched together, a few to a
                 call, by specific inquiry with its tools; findings that named
                 none cost nothing
  the writer     is given each fact that already passes gate 3, and no other,
                 with the finding it belongs to
  the finding    carries the same facts as claims about the world, so gate 3
                 checks them again on the finished result, and shows each one
                 with its source; a fact that fails is listed as open, not used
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
import facts  # noqa: E402
import library  # noqa: E402
import model as model_mod  # noqa: E402
import pipeline  # noqa: E402
from test_research import NEWS, ONLY_SEARCHED, search_blocks, usage  # noqa: E402

MEASURE = ('SEC. 2. RECORDS.\n'
           '(a) The agency shall publish the records of the small operator exemption.\n')

QUESTION = 'How many firms qualify for the small operator exemption?'
FINDING = {'title': 'The exemption may reach a large number of firms',
           'substance': 'The section exempts small operators. Some number of firms qualify.',
           'kind': 'notice', 'severity': 'minor', 'confidence': 'medium', 'level': 'text',
           'sentences': [1], 'records': ['r1'], 'facts_needed': [QUESTION]}

GOOD = {'finding': 'P04/sec2/a/1', 'question': QUESTION, 'heading': '412 firms qualify',
        'answer': '412 firms qualify for the small operator exemption.',
        'date': '2026-03-03',
        'sources': [{'url': NEWS, 'title': 'Exempt firms', 'published': '2026-03-03',
                     'passage': '412 firms qualify for the small operator exemption.'}]}


class Scripted(model_mod.Model):
    """Section review names a fact it needs; research finds it; the writer echoes."""

    name = 'scripted'

    def __init__(self, found=(GOOD,), finding=FINDING):
        self.found = list(found)
        self.finding = finding
        self.requests = []

    def complete(self, request):
        self.requests.append(request)
        if request.step == 'P04':
            return json.dumps({'findings': [dict(self.finding)]})
        if request.step == 'P08' and facts.is_fact_unit(request.unit):
            return model_mod.Reply(json.dumps({'facts': self.found, 'open': []}),
                                   am.research_from(search_blocks(),
                                                    usage(searches=1, fetches=4)))
        if request.step == 'P11':
            return json.dumps({'written': [{'id': i['id'], 'text': i['substance']}
                                           for i in self.written()], 'held': []})
        return '{}'

    def written(self):
        p11 = [r for r in self.requests if r.step == 'P11']
        return json.loads(p11[-1].prompt.split('WRITTEN INPUT:\n')[1]
                          .split('\n\nWRITE IN THIS REGISTER')[0]) if p11 else []

    def spent(self):
        return 0.0


def run(model):
    return analyse.analyse(MEASURE, model, index_version='test-index')


def ours(result):
    return [f for f in result['findings'] if f['step'] == 'P04']


class FindingsAreResearchedInBatches(unittest.TestCase):

    def test_only_findings_that_named_facts_are_batched(self):
        named = [{'id': 'F%d' % n, 'facts_needed': ['When?']} for n in range(9)]
        quiet = [{'id': 'Q1'}, {'id': 'Q2', 'facts_needed': []}]
        got = facts.batches(named + quiet)
        self.assertEqual(sorted(got), ['facts-01', 'facts-02', 'facts-03'])
        self.assertEqual(sum(len(v) for v in got.values()), 9)
        self.assertTrue(all(len(v) <= facts.FACT_BATCH for v in got.values()))

    def test_a_finding_that_named_none_costs_no_research(self):
        model = Scripted(finding=dict(FINDING, facts_needed=[]))
        run(model)
        self.assertEqual([r for r in model.requests if r.step == 'P08'], [])


class AFactThatHoldsIsWrittenIn(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.model = Scripted()
        cls.result = run(cls.model)
        cls.finding = ours(cls.result)[0]

    def test_research_ran_once_with_its_tools_and_the_question(self):
        p08 = [r for r in self.model.requests if r.step == 'P08']
        self.assertEqual([r.unit for r in p08], ['facts-01'])
        self.assertEqual(p08[0].tools, pipeline.RESEARCH_TOOLS['P08'])
        self.assertIn(QUESTION, p08[0].prompt)
        self.assertIn('findings about a congressional measure depend on', p08[0].prompt)

    def test_the_writer_is_given_the_fact_with_its_finding(self):
        item = next(i for i in self.model.written() if i['id'] == 'P04/sec2/a/1')
        self.assertEqual(item['facts'], [{'fact': GOOD['answer'], 'as_of': '2026-03-03',
                                          'source': 'Exempt firms'}])

    def test_the_finding_carries_it_for_gate_3_and_passes(self):
        self.assertEqual(self.finding['world_claims'][0]['url'], NEWS)
        self.assertEqual(self.finding['research_call'], 'P08/facts-01')
        self.assertEqual([f for f in self.result['gate_failures'] if f['gate'] == 3], [])

    def test_the_reader_sees_the_fact_with_its_source(self):
        items = self.finding['inquiry']['items']
        self.assertEqual([i['heading'] for i in items], ['412 firms qualify'])
        self.assertEqual(items[0]['sources'][0]['url'], NEWS)

    def test_the_searches_are_counted(self):
        self.assertEqual(self.result['research']['searches'], 1)

    def test_the_second_register_is_written_from_the_same_facts(self):
        item = library.writing_input(self.result)[0]
        self.assertEqual(item['facts'][0]['fact'], GOOD['answer'])


class AFactThatDoesNotHoldIsNotUsed(unittest.TestCase):

    def check(self, fact):
        model = Scripted(found=[fact])
        result = run(model)
        item = next(i for i in model.written() if i['id'] == 'P04/sec2/a/1')
        self.assertNotIn('facts', item)
        finding = ours(result)[0]
        self.assertEqual(finding.get('world_claims') or [], [])
        self.assertEqual(finding['inquiry']['items'], [])
        self.assertTrue(any('not shown' in line for line in finding['inquiry']['open']))

    def test_a_page_only_searched_is_not_a_source(self):
        bad = json.loads(json.dumps(GOOD))
        bad['sources'][0]['url'] = ONLY_SEARCHED
        self.check(bad)

    def test_a_passage_not_on_the_page_is_refused(self):
        bad = json.loads(json.dumps(GOOD))
        bad['sources'][0]['passage'] = '900 firms qualify.'
        self.check(bad)

    def test_an_unverified_fact_is_not_used(self):
        self.check(dict(GOOD, sources=[], unverified=True))


class TheQuoteCoversTheBatches(unittest.TestCase):

    def test_research_is_quoted_for_the_fact_batches_too(self):
        context = {'measure': MEASURE, 'sections': {'sec2/a': MEASURE}}
        row = next(r for r in analyse.plan_for(context) if r['step'] == 'P08')
        self.assertGreaterEqual(row['units'], 2)


if __name__ == '__main__':
    unittest.main()
