"""The front page's figures (D177 to D182) are counted from the data, never typed in.

Built from the approved mockup, whose figure "510,719 sections of current U.S. federal law" was
found on December 12, 2026 to count 15,870 repealed, omitted, reserved, renumbered and
transferred sections the law check never searches. The page now states the count of sections
with no status, the ones `current_law.Corpus` searches, and these tests hold it to that.
"""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import json
import os
import re
import sqlite3
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))

import figures  # noqa: E402
import pipeline  # noqa: E402


class FakeCorpus(object):
    def __init__(self, statuses):
        self.db = sqlite3.connect(':memory:')
        self.db.execute('CREATE TABLE sections (id INTEGER PRIMARY KEY, status TEXT NOT NULL)')
        self.db.executemany('INSERT INTO sections (status) VALUES (?)', [(s,) for s in statuses])

    def _db(self):
        return self.db


class Counted(unittest.TestCase):

    def test_only_current_sections_are_counted(self):
        corpus = FakeCorpus(['', '', 'repealed', 'omitted', 'reserved', 'renumbered', 'transferred', ''])
        self.assertEqual(figures.count_sections(corpus), 3)

    def test_no_corpus_is_no_figure_not_zero(self):
        self.assertIsNone(figures.count_sections(None))

    def test_records_and_patterns_are_counted_from_their_files(self):
        with tempfile.TemporaryDirectory() as d:
            records, library = os.path.join(d, 'r.jsonl'), os.path.join(d, 'p.json')
            with open(records, 'w') as h:
                h.write('{"id": 1}\n{"id": 2}\n\n')
            with open(library, 'w') as h:
                json.dump({'patterns': [{}, {}, {}]}, h)
            self.assertEqual(figures.count_records(records), 2)
            self.assertEqual(figures.count_patterns(library), 3)

    def test_the_real_files_are_read(self):
        got = figures.figures(corpus=FakeCorpus(['']), fresh=True)
        self.assertGreater(got['index_records'], 0)
        self.assertGreater(got['patterns'], 0)
        self.assertEqual(got['law_sections'], 1)
        figures._cached.clear()


class TheStepCount(unittest.TestCase):
    """The front page says how many steps read a bill. It must be the pipeline's own count."""

    WORDS = {13: 'Thirteen', 14: 'Fourteen', 15: 'Fifteen', 16: 'Sixteen', 17: 'Seventeen',
             18: 'Eighteen', 19: 'Nineteen', 20: 'Twenty'}

    def test_the_front_page_names_the_pipelines_step_count(self):
        with open(os.path.join(ROOT, 'app', 'src', 'front', 'FrontPage.tsx'), encoding='utf-8') as h:
            page = h.read()
        said = re.search(r'([A-Z][a-z]+) steps read it', page)
        self.assertIsNotNone(said, 'the front page no longer says how many steps read a bill')
        self.assertEqual(said.group(1), self.WORDS.get(len(pipeline.STEP_NAMES)),
                         'the pipeline has %d steps; the front page says %s'
                         % (len(pipeline.STEP_NAMES), said.group(1)))


if __name__ == '__main__':
    unittest.main()
