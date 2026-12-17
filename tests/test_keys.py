"""Where each key lives, and that nothing here can leak one.

`infra/README.md` sets the rule for the model key and api/keys.py applies it to
all of them: given by the project lead, saved into its untracked key file (Claude
may save it, D120), and never committed to GitHub. These tests hold the two halves
of that: every key
file is ignored by git, and nothing that reports on keys can return or print a
value.
"""
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'api'))
import keys  # noqa: E402


class EveryKeyFileIsIgnored(unittest.TestCase):
    def test_git_ignores_each_one(self):
        for name in keys.KEYS:
            path = keys.KEYS[name]['file']
            out = subprocess.run(['git', 'check-ignore', path],
                                 cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(out.returncode, 0,
                             '%s is not ignored by git, so it could be committed' % path)

    def test_none_is_tracked_today(self):
        for name in keys.KEYS:
            out = subprocess.run(['git', 'ls-files', keys.KEYS[name]['file']],
                                 cwd=ROOT, capture_output=True, text=True).stdout
            self.assertEqual(out.strip(), '', '%s is committed' % keys.KEYS[name]['file'])

    def test_no_key_value_is_in_the_repository(self):
        """A key pasted into a file, a document or a commit message would show here."""
        out = subprocess.run(['git', 'grep', '-rIl', '-E',
                              r'sk-ant-[A-Za-z0-9_-]{20,}', 'HEAD'],
                             cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(out.stdout.strip(), '', 'something looks like a model key')


class NothingHereReturnsAKey(unittest.TestCase):
    def test_the_presence_check_returns_a_boolean(self):
        for name in keys.KEYS:
            self.assertIn(keys.is_present(name), (True, False), name)

    def test_the_report_names_no_value(self):
        """Safe to print in a log or a health endpoint."""
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'pretend')
            with open(path, 'w', encoding='utf-8') as handle:
                handle.write('SECRETVALUE12345')
            saved = keys.KEYS['anthropic']['file']
            try:
                keys.KEYS['anthropic']['file'] = os.path.relpath(path, keys.ROOT)
                text = '\n'.join(keys.report())
                self.assertNotIn('SECRETVALUE12345', text)
                self.assertIn('anthropic', text)
            finally:
                keys.KEYS['anthropic']['file'] = saved

    def test_missing_returns_names_only(self):
        for name in keys.missing():
            self.assertIn(name, keys.KEYS)

    def test_only_the_model_key_is_needed_for_the_demo(self):
        needed = [n for n, s in keys.KEYS.items() if s['needed_for_the_demo']]
        self.assertEqual(needed, ['anthropic'])

    def test_a_missing_key_raises_rather_than_returning_empty(self):
        """An empty string would be sent as authentication and fail obscurely."""
        saved = dict(os.environ)
        try:
            os.environ.pop(keys.KEYS['senate_lda']['env'], None)
            if not os.path.exists(keys.path_for('senate_lda')):
                self.assertRaises(KeyError, keys.read, 'senate_lda')
        finally:
            os.environ.clear()
            os.environ.update(saved)

    def test_the_error_says_where_to_put_it_and_where_to_get_it(self):
        saved = dict(os.environ)
        try:
            os.environ.pop(keys.KEYS['congress_gov']['env'], None)
            if os.path.exists(keys.path_for('congress_gov')):
                return
            try:
                keys.read('congress_gov')
            except KeyError as problem:
                said = str(problem)
                self.assertIn('CONGRESS_GOV_KEY', said)
                self.assertIn('api.congress.gov', said)
        finally:
            os.environ.clear()
            os.environ.update(saved)


class EveryKeySaysWhatItIsFor(unittest.TestCase):
    def test_each_one_names_what_it_unblocks_and_who_issues_it(self):
        for name, spec in keys.KEYS.items():
            for field in ('env', 'file', 'unblocks', 'issued_by'):
                self.assertTrue((spec.get(field) or '').strip(),
                                '%s has no %s' % (name, field))

    def test_the_four_services_the_plan_names_the_mail_password_and_stripe(self):
        # The mail password sends sign-in links (M2 step 7, D168). The two Stripe
        # keys take payment at checkout and confirm it (D83, api/payments.py).
        self.assertEqual(sorted(keys.KEYS),
                         ['anthropic', 'api_data_gov', 'congress_gov', 'mail', 'senate_lda',
                          'stripe', 'stripe_webhook'])

    def test_the_stripe_keys_are_the_project_leads(self):
        # D83: "the account and its keys are the project lead's".
        for name in ('stripe', 'stripe_webhook'):
            self.assertIn('Society Library Stripe account', keys.KEYS[name]['issued_by'])
            self.assertFalse(keys.KEYS[name]['needed_for_the_demo'])

    def test_opensecrets_is_not_among_them(self):
        """D62: M5 step 5 uses OpenFEC, which the api.data.gov key covers."""
        self.assertNotIn('opensecrets', keys.KEYS)

    def test_the_rule_about_never_committing_a_key_is_written_down(self):
        # D120 rewrote D81: Claude may save a key the lead gives; none is ever committed.
        with open(os.path.join(ROOT, 'api', 'keys.py'), encoding='utf-8') as handle:
            source = handle.read()
        self.assertIn('never committed to GitHub', source)

    def test_the_note_does_not_treat_every_key_as_equally_secret(self):
        """Corrected by the project lead: an api.data.gov key is a rate limit, not money.

        The reason every key stays out of git is permanence, not secrecy, since
        README.md intends this repository to become public.
        """
        with open(os.path.join(ROOT, 'api', 'keys.py'), encoding='utf-8') as handle:
            source = handle.read()
        self.assertIn('not every key here carries the same stakes', source.lower())
        self.assertIn('permanent and tedious to remove', source)


if __name__ == '__main__':
    unittest.main()
