"""The Knowledge base page's material (api/knowledge_page.py; D180, D185, D186, D187, D188)."""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))

import knowledge_page  # noqa: E402


class ThePageReadsTheToolsMaterial(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.got = knowledge_page.content(fresh=True)

    def test_every_pattern_in_the_library_is_listed(self):
        with open(os.path.join(ROOT, 'knowledge-index', 'pattern-library.json'), encoding='utf-8') as h:
            library = json.load(h)['patterns']
        self.assertEqual([p['id'] for p in self.got['patterns']], [p['id'] for p in library])

    def test_no_pattern_carries_a_vetting_label(self):
        # D185: "List the patterns as 533"; the page does not separate the unreviewed ones.
        for p in self.got['patterns']:
            self.assertNotIn('vetting', p)

    def test_every_index_source_is_listed(self):
        with open(os.path.join(ROOT, 'knowledge-index', 'sources.json'), encoding='utf-8') as h:
            self.assertEqual(len(self.got['sources']), len(json.load(h)))

    def test_the_conflicts_guide_is_the_one_the_conflicts_step_reads(self):
        with open(os.path.join(ROOT, 'api', 'prompts', 'PC.txt'), encoding='utf-8') as h:
            prompt = h.read()
        coi = self.got['coi']
        for line in coi['jobs'] + coi['ties']:
            self.assertIn(line, prompt)
        for t in coi['types']:
            self.assertIn(t['name'], prompt)

    def test_the_unsourced_tie_sentence_stands_beside_the_demos(self):
        # D187: a tie with no source is still reported, and the page says so.
        prior = [t for t in self.got['coi']['types'] if t['id'] == 'prior-tie'][0]
        self.assertIn('Report a tie only with a source.', prior['check'])
        self.assertTrue(prior['check'].endswith(knowledge_page.UNSOURCED_NOTE))

    def test_the_demo_files_are_not_changed(self):
        with open(os.path.join(ROOT, 'demo', 'coi.json'), encoding='utf-8') as h:
            self.assertNotIn(knowledge_page.UNSOURCED_NOTE, h.read())


if __name__ == '__main__':
    unittest.main()


class TheMethodIsTheToolsOwn(unittest.TestCase):
    def test_every_step_the_tool_runs_is_described_once(self):
        import pipeline
        self.assertEqual(sorted(knowledge_page.STEP_ORDER), sorted(pipeline.STEP_NAMES))
        self.assertEqual(sorted(knowledge_page.STEP_WORDS), sorted(pipeline.STEP_NAMES))
        names = [s['name'] for s in knowledge_page.steps()]
        self.assertEqual(sorted(names), sorted(pipeline.STEP_NAMES.values()))

    def test_the_order_respects_what_each_step_waits_for(self):
        import pipeline
        seen = set()
        for step in knowledge_page.STEP_ORDER:
            for need in pipeline.DEPENDS_ON.get(step, ()):
                self.assertIn(need, seen, step + ' is listed before ' + need)
            seen.add(step)

    def test_the_nine_checks_come_from_the_roadmap(self):
        got = knowledge_page.checks()
        self.assertEqual(len(got), 9)
        self.assertTrue(got[0].startswith('Every quoted passage appears'))
        for c in got:
            self.assertNotRegex(c, r'\(D\d+')
