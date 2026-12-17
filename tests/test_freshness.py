"""When an analysis was made, and whether the index changed since (roadmap M2 step 6)."""
import unittest as _unittest
raise _unittest.SkipTest("Needs the knowledge index or the current-law data, which are not in this public copy. It runs on every change in the project's private repository.")
import datetime
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))
import durable  # noqa: E402
import freshness  # noqa: E402


class Freshness(unittest.TestCase):

    def test_an_analysis_on_the_current_index_is_not_flagged(self):
        got = freshness.describe(durable.index_version(), 1765400000, 1765400100)
        self.assertFalse(got['recheck'])
        self.assertEqual(got['started_at'], '2025-12-10T20:53:20Z')
        self.assertEqual(got['finished_at'], '2025-12-10T20:55:00Z')
        self.assertEqual(got['current_index_version'], durable.index_version())
        self.assertGreater(got['records_now'], 0)

    def test_an_analysis_on_an_older_index_is_flagged_for_a_recheck(self):
        got = freshness.describe('an-older-index', 1765400000)
        self.assertTrue(got['recheck'])
        self.assertIsNone(got['finished_at'])

    def test_with_no_recorded_index_whether_it_changed_is_not_known(self):
        self.assertFalse(freshness.describe('', 1765400000)['recheck'])
        self.assertFalse(freshness.describe(None, None)['recheck'])

    def test_a_stored_time_reads_the_same(self):
        when = datetime.datetime(2026, 12, 11, 9, 30, tzinfo=datetime.timezone.utc)
        self.assertEqual(freshness.iso(when), '2026-12-11T09:30:00Z')


if __name__ == '__main__':
    unittest.main()
