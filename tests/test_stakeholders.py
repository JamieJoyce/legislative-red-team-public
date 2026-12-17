"""Who may care, and who has said so (D128, D129).

Project lead, November 19, 2026: "this tool should suggest who *may* care - and if
people 'definitely' care and there are sources for this - then they should be
named. This should be a general rule for the tool." These hold:

  the rule       is in the house rules every step is sent, so it reaches every
                 step and the writer, not only stakeholders
  inferred       what a role would likely want stays a suggestion, and the live
                 screen, which is sent stakeholders before the gates run, never
                 carries anything a role is said to have said
  stated         a position P09 says a named group took is a claim about the
                 world: shown, as theirs and with its source, only when gate 3
                 finds its passage on a page P09 fetched in that call; otherwise
                 left out and recorded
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
import model as model_mod  # noqa: E402
import pipeline  # noqa: E402
from test_research import NEWS, ONLY_SEARCHED, search_blocks, usage  # noqa: E402

MEASURE = ('SEC. 2. RECORDS.\n'
           '(a) The agency shall publish the records of the small operator exemption.\n')

SAID = {'who': 'The Small Operators Council',
        'said': 'The Small Operators Council said 412 firms qualify for the exemption.',
        'date': '2026-03-03',
        'sources': [{'url': NEWS, 'title': 'Exempt firms', 'published': '2026-03-03',
                     'passage': '412 firms qualify for the small operator exemption.'}]}


def stakeholders(stated):
    return {'stakeholders': [
        {'id': 'ops', 'role': 'Small operators', 'g': 'Subject',
         'want': 'Small operators would likely want the exemption kept wide.',
         'stated': list(stated)},
        {'id': 'agency', 'role': 'The agency', 'g': 'Subject',
         'want': 'The agency may want room to decide who counts as small.'}],
        'bigger': {}, 'cues': []}


class Scripted(model_mod.Model):
    name = 'scripted'

    def __init__(self, stated=(SAID,)):
        self.stated = list(stated)
        self.requests = []
        self.events = []

    def complete(self, request):
        self.requests.append(request)
        if request.step == 'P09':
            return model_mod.Reply(json.dumps(stakeholders(self.stated)),
                                   am.research_from(search_blocks(),
                                                    usage(searches=1, fetches=4)))
        return '{}'

    def spent(self):
        return 0.0


def run(model):
    return analyse.analyse(MEASURE, model, index_version='test-index',
                           on_event=lambda kind, data: model.events.append((kind, data)))


class TheRuleReachesEveryStep(unittest.TestCase):

    def test_it_is_in_the_house_rules(self):
        rules = pipeline.house_rules()
        self.assertIn('How people react is a suggestion unless a source shows it.', rules)
        self.assertIn('never "they want" or "they will"', rules)
        self.assertIn('name them, state it as theirs', rules)

    def test_every_step_but_the_plain_review_is_sent_it(self):
        for step in pipeline.RUN_STEPS:
            if step in pipeline.WITHOUT_HOUSE_RULES:
                continue
            try:
                prefix = pipeline.stable_prefix(step)
            except pipeline.PromptMissing:
                continue
            self.assertIn('How people react is a suggestion', prefix, step)

    def test_stakeholders_may_search(self):
        self.assertIn('P09', pipeline.RESEARCH_TOOLS)


class AStatedPositionThatHoldsIsShownAsTheirs(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.model = Scripted()
        cls.result = run(cls.model)
        cls.stake = dict((s['id'], s) for s in cls.result['parts']['stakeholders'])

    def test_it_is_shown_with_its_source(self):
        stated = self.stake['ops']['stated']
        self.assertEqual([s['said'] for s in stated], [SAID['said']])
        self.assertEqual(stated[0]['sources'][0]['url'], NEWS)
        self.assertTrue(stated[0]['sources'][0]['retrieved_at'])

    def test_the_suggested_want_is_kept_beside_it(self):
        self.assertEqual(self.stake['ops']['want'],
                         'Small operators would likely want the exemption kept wide.')
        self.assertEqual(self.stake['agency']['stated'], [])

    def test_the_live_screen_never_gets_a_position_before_the_gates(self):
        parts = [d['data'] for k, d in self.model.events
                 if k == 'part' and d['part'] == 'stakeholders']
        self.assertEqual(len(parts), 1)
        self.assertTrue(all('stated' not in s for s in parts[0]))

    def test_nothing_is_recorded_as_withheld(self):
        self.assertEqual(self.result['stakeholder_positions_withheld'], [])


class AStatedPositionThatDoesNotHoldIsLeftOut(unittest.TestCase):

    def check(self, said):
        result = run(Scripted(stated=[said]))
        stake = dict((s['id'], s) for s in result['parts']['stakeholders'])
        self.assertEqual(stake['ops']['stated'], [])
        self.assertEqual(stake['ops']['want'],
                         'Small operators would likely want the exemption kept wide.')
        held = result['stakeholder_positions_withheld']
        self.assertEqual(len(held), 1)
        self.assertIn(3, held[0]['gates'])

    def test_a_page_only_searched(self):
        bad = json.loads(json.dumps(SAID))
        bad['sources'][0]['url'] = ONLY_SEARCHED
        self.check(bad)

    def test_a_passage_not_on_the_page(self):
        bad = json.loads(json.dumps(SAID))
        bad['sources'][0]['passage'] = 'The council opposes the bill.'
        self.check(bad)

    def test_no_source_at_all(self):
        self.check(dict(SAID, sources=[]))


if __name__ == '__main__':
    unittest.main()
