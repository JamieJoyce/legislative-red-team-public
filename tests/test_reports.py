"""The email the project lead receives when a reader reports a finding (M2 step 10)."""

import os
import sys
import unittest
from email.message import EmailMessage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))
import reports  # noqa: E402


class AReportEmail(unittest.TestCase):
    def test_a_title_with_line_breaks_makes_a_one_line_subject(self):
        subject, _ = reports.email({'finding_id': 'P04/sec1/1', 'what': 'x'},
                                   'https://example.org/analysis/r1', 'Two\nlines\r\n here')
        self.assertEqual(subject, 'Report on a finding: Two lines here')
        EmailMessage()['Subject'] = subject


if __name__ == '__main__':
    unittest.main()
