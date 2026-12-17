"""Check 12 holds the method to the project lead's decisions (D140).

The project lead, November 21, 2026: "the methodology and the methods decisions
should be mine." These hold that the guard sees a change, that an approval needs
a decision recording the lead's words, and that the baseline cannot be used
twice to approve a change with no decision.
"""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import check_methods  # noqa: E402


class TheGuard(unittest.TestCase):

    def test_the_committed_method_matches_its_approvals(self):
        changed, new, gone = check_methods.differences()
        self.assertEqual((changed, new, gone), ([], [], []))

    def test_every_prompt_is_guarded(self):
        now = check_methods.fingerprints()
        prompts = sorted(n for n in os.listdir(check_methods.PROMPTS) if n.endswith('.txt'))
        for name in prompts:
            self.assertIn('prompt api/prompts/' + name, now)

    def test_the_rules_this_week_turned_on_are_guarded(self):
        now = check_methods.fingerprints()
        for key in ('constant api/pipeline.py DEFAULT_RESEARCH',
                    'constant api/pipeline.py SKEPTIC_VERDICTS',
                    'constant api/pipeline.py READS',
                    'function api/pipeline.py judge',
                    'function api/analyse.py settle_held',
                    'function api/gates.py gate_2',
                    'prompt api/prompts/P07.txt',
                    'prompt api/prompts/_rating.txt'):
            self.assertIn(key, now)

    def test_a_changed_prompt_is_caught(self):
        now = check_methods.fingerprints()
        manifest = {'approved': dict((k, {'sha256': v, 'by': 'baseline'}) for k, v in now.items())}
        edited = dict(now, **{'prompt api/prompts/P07.txt': '0' * 64})
        changed, new, gone = check_methods.differences(manifest, edited)
        self.assertEqual(changed, ['prompt api/prompts/P07.txt'])

    def test_a_new_method_item_with_no_approval_is_caught(self):
        now = check_methods.fingerprints()
        manifest = {'approved': dict((k, {'sha256': v, 'by': 'baseline'}) for k, v in now.items()
                                     if k != 'prompt api/prompts/P03.txt')}
        self.assertEqual(check_methods.differences(manifest, now)[1],
                         ['prompt api/prompts/P03.txt'])


class AnApprovalNeedsTheLeadsWords(unittest.TestCase):

    def test_a_decision_without_the_leads_words_is_refused(self):
        # D139 records the lead's words in its prose but not under the line the
        # guard asks for, so it cannot approve anything.
        self.assertFalse(check_methods.decision_has_lead_words('D139'))
        self.assertFalse(check_methods.decision_has_lead_words('D99999'))

    def test_the_decision_that_built_the_guard_has_them(self):
        self.assertTrue(check_methods.decision_has_lead_words('D140'))

    def test_an_approval_refuses_a_decision_without_them(self):
        with self.assertRaises(SystemExit):
            check_methods.approve('D139')

    def test_the_baseline_cannot_be_recorded_twice(self):
        saved = check_methods.MANIFEST
        with tempfile.TemporaryDirectory() as tmp:
            check_methods.MANIFEST = os.path.join(tmp, 'm.json')
            try:
                with open(check_methods.MANIFEST, 'w') as handle:
                    json.dump({'approved': {'x': {'sha256': 'y', 'by': 'baseline'}}}, handle)
                with self.assertRaises(SystemExit):
                    check_methods.approve(None, baseline=True)
            finally:
                check_methods.MANIFEST = saved


if __name__ == '__main__':
    unittest.main()
