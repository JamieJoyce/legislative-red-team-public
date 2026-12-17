"""D143: the project lead's second batch of methods rulings."""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))

import analyse  # noqa: E402
import current_law  # noqa: E402
import gates  # noqa: E402
import pipeline  # noqa: E402


def prompt(name):
    with open(os.path.join(ROOT, 'api', 'prompts', name), encoding='utf-8') as handle:
        return pipeline.strip_comments(handle.read())


class C2OneLevelAtATime(unittest.TestCase):
    def test_critical_to_minor_becomes_significant(self):
        measure = 'The Attorney General may withhold records. The Attorney General shall report.'
        judged = pipeline.judge({'verdict': 'downgraded', 'severity': 'minor', 'sentences': [1],
                                 'case_against': 'x', 'why': 'y'},
                                {'severity': 'critical'}, measure)
        self.assertTrue(judged['accepted'], judged)
        self.assertEqual(judged['severity'], 'significant')


class B12AndC8Wording(unittest.TestCase):
    def test_report_what_there_is(self):
        for name in ('P03.txt', 'P04.txt'):
            self.assertIn('Report what there is.', prompt(name))
            self.assertNotIn('filling a quota', prompt(name))

    def test_the_demo_kinds(self):
        rules = pipeline.rating_rules()
        for words in ('"defect" (an error on any reading)', '"risk" (a gap between purpose and effect)',
                      '"tradeoff" (a policy choice with a cost)'):
            self.assertIn(words, rules)


class C6AndB14FindingFields(unittest.TestCase):
    def test_every_finding_step_asks_for_audience_weigh_and_where(self):
        for name in ('P03.txt', 'P04.txt', 'P05.txt', 'P06.txt', 'PW.txt'):
            text = prompt(name)
            for field in ('"audience"', '"weigh"', '"where"'):
                self.assertIn(field, text, (name, field))

    def test_weigh_only_on_a_tradeoff(self):
        report = [{'step': 'P06', 'results': [{'status': 'complete', 'unit': 'measure', 'output': {
            'findings': [{'title': 'a', 'kind': 'tradeoff', 'severity': 'significant',
                          'weigh': True, 'audience': 'pro', 'sentences': [1]},
                         {'title': 'b', 'kind': 'risk', 'severity': 'critical',
                          'weigh': True, 'sentences': [1]}]}}]}]
        claims = analyse.claims_from(report)
        by_title = dict((c['title'], c) for c in claims)
        self.assertTrue(by_title['a']['weigh'])
        self.assertEqual(by_title['a']['audience'], 'professional')
        self.assertFalse(by_title['b']['weigh'])
        self.assertEqual(by_title['b']['audience'], 'everyone')


class B7AMissingProvisionMayGiveWhere(unittest.TestCase):
    def claim(self, **over):
        claim = {'claim_id': 'f1', 'claim_kind': 'finding', 'level': 'text', 'quotes': [],
                 'records': [], 'strings': []}
        claim.update(over)
        return claim

    def test_without_where_it_is_withheld(self):
        verdict = gates.run_gates({'claims': [self.claim(absence_scope='in_this_measure')]})
        self.assertIn(1, verdict['withheld'].get('f1', []))

    def test_with_where_gate_1_passes(self):
        verdict = gates.run_gates({'claims': [self.claim(absence_scope='in_this_measure',
                                                         where='After the list of withholdings.')]})
        self.assertNotIn(1, verdict['withheld'].get('f1', []))


class B4ContextRowsAreNotSearched(unittest.TestCase):
    def report(self, about_law):
        row = {'part': 'Epstein records held by other agencies', 'reach': 'untouched',
               'note': 'Treasury and Homeland Security may hold records.'}
        if about_law:
            row['about_law'] = True
        return [{'step': 'P09', 'results': [{'status': 'complete', 'unit': 'measure',
                                              'output': {'bigger': {'map': [row]}}}]}]

    def test_a_context_row_is_not_sent_to_the_search(self):
        self.assertEqual(current_law.other_absence_claims(self.report(False)), {})

    def test_a_row_about_current_law_is(self):
        self.assertEqual(len(current_law.other_absence_claims(self.report(True))), 1)

    def test_a_searched_unsettled_row_is_shown_with_a_bounded_note(self):
        row = {'claim_id': 'P09/bigger/1', 'part': 'p', 'note': 'n', 'reach': 'untouched',
               'coverage_id': 'c1'}
        shown, held = analyse.shown_bigger_picture({'map': []}, [row], [], {'P09/bigger/1': [9]},
                                                   {'c1': {}}, [row])
        self.assertEqual(held, [])
        self.assertTrue(shown['map'][0]['unsettled'])
        self.assertIn('found nothing either way', shown['map'][0]['checked'])

    def test_a_never_searched_row_is_still_held(self):
        row = {'claim_id': 'P09/bigger/1', 'part': 'p', 'note': 'n', 'reach': 'untouched'}
        shown, held = analyse.shown_bigger_picture({'map': []}, [row], [], {'P09/bigger/1': [9]},
                                                   {}, [row])
        self.assertEqual(shown['map'], [])
        self.assertEqual(len(held), 1)


class B11AnUnsourcedPositionIsASuggestion(unittest.TestCase):
    def test_a_gate_3_failure_is_shown_without_its_source(self):
        claims = [{'claim_id': 'P09/stake/s#said1', 'stakeholder': 's', 'who': 'A survivor',
                   'said': 'She said X.', 'date': '', 'sources': []}]
        out, held = analyse.shown_stakeholders([{'id': 's', 'role': 'Survivors'}], claims,
                                               {'P09/stake/s#said1': [3]})
        self.assertEqual(out[0]['unconfirmed'], [{'who': 'A survivor', 'said': 'She said X.'}])
        self.assertEqual(out[0]['stated'], [])
        self.assertEqual(len(held), 1)

    def test_another_failure_is_not_shown(self):
        claims = [{'claim_id': 'P09/stake/s#said1', 'stakeholder': 's', 'who': 'A',
                   'said': 'X.', 'date': '', 'sources': []}]
        out, _ = analyse.shown_stakeholders([{'id': 's', 'role': 'R'}], claims,
                                            {'P09/stake/s#said1': [3, 7]})
        self.assertEqual(out[0]['unconfirmed'], [])


class B6VariantWordingIsAdded(unittest.TestCase):
    def test_the_variants_reach_section_review(self):
        with open(os.path.join(ROOT, 'knowledge-index', 'pattern-cues.json'), encoding='utf-8') as h:
            triggers = json.load(h)['triggers']
        self.assertIn('is authorized to', triggers['shall-may-ambiguity'])
        self.assertIn('will be', triggers['duty-with-no-named-actor'])
        pattern = [p for p in pipeline.patterns_for('P04') if p['id'] == 'shall-may-ambiguity'][0]
        self.assertTrue(pipeline.can_fire_on(pattern, 'The Attorney General is authorized to withhold.'))


if __name__ == '__main__':
    unittest.main()
