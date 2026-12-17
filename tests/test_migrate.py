"""tools/migrate.py: which schema files a database still needs (logic only; no database)."""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import migrate  # noqa: E402


class Plan(unittest.TestCase):

    def test_the_real_files_are_numbered_once_each_and_in_order(self):
        got = migrate.files()
        numbers = [n for n, _, _, _ in got]
        self.assertEqual(numbers, sorted(numbers))
        self.assertEqual(numbers[0], 1)
        self.assertEqual(len(numbers), len(set(numbers)))

    def test_only_unrecorded_files_wait_in_number_order(self):
        got = migrate.files()
        applied = {name: sha for _, name, sha, _ in got[:3]}
        waiting, changed = migrate.plan(got, applied)
        self.assertEqual([f[1] for f in waiting], [f[1] for f in got[3:]])
        self.assertEqual(changed, [])

    def test_an_applied_file_that_was_edited_is_named(self):
        got = migrate.files()
        applied = {got[0][1]: 'not-its-hash'}
        self.assertEqual(migrate.plan(got, applied)[1], [got[0][1]])

    def test_two_files_with_one_number_stop_it(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in ('001_a.sql', '001_b.sql'):
                with open(os.path.join(folder, name), 'w') as handle:
                    handle.write('select 1;')
            with self.assertRaises(SystemExit):
                migrate.files(folder)

    def test_backups_go_to_the_main_checkout_even_from_a_worktree(self):
        main = migrate.main_checkout()
        self.assertTrue(os.path.isfile(os.path.join(main, 'infra', 'backup-local.sh')))
        self.assertNotIn(os.path.join('.codecast', 'worktrees'), main)

    def test_other_files_in_the_folder_are_not_schema_files(self):
        names = [name for _, name, _, _ in migrate.files()]
        self.assertNotIn('verify_schema.sh', names)


class StartCommand(unittest.TestCase):

    def test_it_finds_the_main_checkout_from_any_folder(self):
        # The git folder's path is relative to the checkout, not to where the
        # command is run (infra/README.md says to run it from infra/).
        with open(os.path.join(ROOT, 'tools', 'dev.sh'), encoding='utf-8') as handle:
            text = handle.read()
        self.assertIn('cd "$ROOT" && cd "$(git rev-parse --git-common-dir)/.."', text)

    def test_a_failed_update_stops_it_before_the_servers_start(self):
        with open(os.path.join(ROOT, 'tools', 'dev.sh'), encoding='utf-8') as handle:
            text = handle.read()
        self.assertNotIn('--apply | grep', text)
        self.assertLess(text.index('Nothing was started'), text.index('uvicorn'))


class HostedDatabase(unittest.TestCase):
    """A new hosted database may hold views of the host's own (Fly.io, December 12, 2026)."""

    def test_only_real_tables_count_as_an_existing_schema(self):
        sql = migrate.OTHER_TABLES_SQL
        self.assertIn("table_type = 'BASE TABLE'", sql)
        self.assertIn("table_name <> 'schema_file'", sql)

    def test_the_hosted_start_applies_schema_files_before_serving(self):
        with open(os.path.join(ROOT, 'tools', 'start_hosted.sh')) as f:
            text = f.read()
        self.assertIn('set -euo pipefail', text)
        self.assertLess(text.index('migrate.py --apply'), text.index('uvicorn'))


if __name__ == '__main__':
    unittest.main()
