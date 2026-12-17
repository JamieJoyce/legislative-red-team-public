"""The library lists the demo's six finished examples (D183).

They are read from demo/ unchanged, listed in the demo's own order after the tool's own runs, say
that they are the demo's, and count their findings the way the plain-language view shows them, so
the row and the page agree.
"""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))

import demo_examples  # noqa: E402


class TheSix(unittest.TestCase):

    def test_all_six_in_the_demos_order(self):
        self.assertEqual([r['id'] for r in demo_examples.summaries()],
                         ['demo-efta', 'demo-saa', 'demo-gnd', 'demo-granite', 'demo-baaja',
                          'demo-dncpledge'])

    def test_each_is_marked_as_the_demos_and_has_no_invented_date(self):
        for row in demo_examples.summaries():
            self.assertEqual(row['source'], 'demo')
            self.assertIsNone(row['entered_at'])

    def test_the_count_is_what_the_plain_view_shows(self):
        efta = [r for r in demo_examples.summaries() if r['id'] == 'demo-efta'][0]
        self.assertEqual(efta['counts'], {'critical': 5, 'significant': 11, 'minor': 10})
        self.assertEqual(efta['findings'], 26)

    def test_an_example_carries_its_files_unchanged(self):
        got = demo_examples.read('demo-granite')
        with open(os.path.join(ROOT, 'demo', 'analysis', 'granite.json'), encoding='utf-8') as h:
            self.assertEqual(got['demo']['analysis'], json.load(h))
        for part in ('text', 'pro', 'plain'):
            self.assertTrue(got['demo'][part])
        self.assertTrue(all(p['cues'] for p in got['demo']['cues']))

    def test_an_id_that_names_no_example_is_none(self):
        for missing in ('demo-nothing', 'efta', '', 'demo-'):
            self.assertIsNone(demo_examples.read(missing))


if __name__ == '__main__':
    unittest.main()
