"""Local data resolves to the main checkout's var/, never a worktree's (D123).

On November 18, 2026 the current-law corpus and the fetcher's stored bill files
were built inside git worktrees, and removing the worktrees after merging deleted
them. These hold that every default for git-ignored data points at the main
checkout, whichever working folder runs the code.
"""
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'api'))
from infra import paths  # noqa: E402


class TheMainCheckoutIsFound(unittest.TestCase):

    def test_a_main_checkout_is_its_own_answer(self):
        with tempfile.TemporaryDirectory() as main:
            os.mkdir(os.path.join(main, '.git'))
            self.assertEqual(paths.main_checkout(main), main)

    def test_a_worktree_resolves_to_the_main_checkout(self):
        with tempfile.TemporaryDirectory() as top:
            main = os.path.join(top, 'repo')
            tree = os.path.join(top, 'repo-feature')
            os.makedirs(os.path.join(main, '.git', 'worktrees', 'repo-feature'))
            os.makedirs(tree)
            with open(os.path.join(tree, '.git'), 'w') as handle:
                handle.write('gitdir: %s\n' % os.path.join(main, '.git', 'worktrees', 'repo-feature'))
            self.assertEqual(paths.main_checkout(tree), main)
            self.assertEqual(paths.shared_var('corpus', root=tree),
                             os.path.join(main, 'var', 'corpus'))

    def test_anything_unexpected_falls_back_to_the_folder_itself(self):
        with tempfile.TemporaryDirectory() as odd:
            with open(os.path.join(odd, '.git'), 'w') as handle:
                handle.write('not a gitdir line')
            self.assertEqual(paths.main_checkout(odd), odd)
        with tempfile.TemporaryDirectory() as none:
            self.assertEqual(paths.main_checkout(none), none)


class EveryDefaultUsesTheSharedVar(unittest.TestCase):

    def test_the_corpus_the_object_store_and_the_fetch_records(self):
        import current_law
        import fetch_text
        from infra.object_store import ObjectStore
        shared = paths.shared_var()
        self.assertTrue(current_law.DEFAULT_PATH.startswith(shared))
        for name in ('LRT_OBJECT_DIR', 'LRT_SOURCE_DIR'):
            self.assertNotIn(name, os.environ)
        self.assertTrue(ObjectStore().folder.startswith(shared))
        self.assertTrue(fetch_text.SourceIndex().folder.startswith(shared))


if __name__ == '__main__':
    unittest.main()
