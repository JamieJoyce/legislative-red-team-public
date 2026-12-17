"""The sign-in link opens the app on the same host the app calls the server on.

A browser treats localhost and 127.0.0.1 as two sites, so a sign-in cookie set
by a server on one is not sent from an app on the other. Sign-in failed this way
on December 11, 2026, when the link opened localhost and the app called
127.0.0.1. Read from the files, so it needs nothing installed.
"""
import os
import re
import unittest
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(*path):
    with open(os.path.join(ROOT, *path), encoding='utf-8') as handle:
        return handle.read()


class SameHost(unittest.TestCase):

    def test_the_link_and_the_app_server_share_a_host(self):
        link = re.search(r"APP_URL = os\.environ\.get\('LRT_APP_URL', '([^']+)'\)",
                         read('api', 'web.py')).group(1)
        server = re.search(r"DEFAULT_API_BASE = '([^']+)'",
                           read('app', 'src', 'api', 'client.ts')).group(1)
        self.assertEqual(urlparse(link).hostname, urlparse(server).hostname)

    def test_the_dev_script_runs_both_on_one_host(self):
        script = read('tools', 'dev.sh')
        self.assertIn('HOST=127.0.0.1', script)
        self.assertIn('--host "$HOST"', script)
        self.assertIn('LRT_STORE=postgres', script)


if __name__ == '__main__':
    unittest.main()
