"""Every entry in docs/decisions.md has its own number.

Parallel sessions append to the log, and two once took the same number (D170)
at the same time on December 11, 2026. A duplicate makes "D170" mean two
rulings, so it fails here, before it reaches main.

Four numbers were already used twice before this check existed: D86, D87 and
D88 (the demo's addresses and front page, and the citation and fix rulings) and
D148 (the DNC pledge example, and promises stated as gaps). Entries stay as
written (CLAUDE.md, "The record"), so they are not renumbered; they are named
here, and a reference to one of them has to say which.
"""
import collections
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


KNOWN_BEFORE_THIS_CHECK = {86, 87, 88, 148}


class DecisionNumbers(unittest.TestCase):

    def test_no_two_entries_share_a_number(self):
        with open(os.path.join(ROOT, 'docs', 'decisions.md'), encoding='utf-8') as handle:
            numbers = re.findall(r'^### D(\d+)\.', handle.read(), re.M)
        self.assertTrue(numbers)
        twice = sorted(int(n) for n, count in collections.Counter(numbers).items() if count > 1)
        twice = [n for n in twice if n not in KNOWN_BEFORE_THIS_CHECK]
        self.assertEqual(twice, [], 'decision numbers used more than once: %s' % twice)


if __name__ == '__main__':
    unittest.main()
