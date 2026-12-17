"""The Ship button's last step, tools/ship.py: what it refuses and what it publishes.

Version 2 work never reaches main before the project lead reviews it (D28), and the site is
published to the public repository only when its files differ from what is there (D151).
These run against throwaway git repositories, with no network.
"""
import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import ship  # noqa: E402

# Every GIT_ variable is dropped first. A git hook runs with GIT_DIR and
# GIT_INDEX_FILE pointing at the real repository, and the pre-commit hook runs
# this suite, so a test that kept them ran its "throwaway" commands on the real
# repository: on November 27, 2026 `git init --bare` here set core.bare=true in
# the project's own .git/config, which broke every checkout of it, and its adds
# landed in the committing worktree's index.
ENV = dict(dict((k, v) for k, v in os.environ.items() if not k.startswith('GIT_')),
           GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@example.com',
           GIT_COMMITTER_NAME='t', GIT_COMMITTER_EMAIL='t@example.com')


_SAVED_GIT = {}


def setUpModule():
    """`tools/ship.py` runs git with this process's environment, so clear the
    hook's GIT_ variables here too while these tests run, for the same reason."""
    for key in [k for k in os.environ if k.startswith('GIT_')]:
        _SAVED_GIT[key] = os.environ.pop(key)


def tearDownModule():
    os.environ.update(_SAVED_GIT)
    _SAVED_GIT.clear()


def git(cwd, *args):
    return subprocess.run(['git'] + list(args), cwd=cwd, env=ENV, check=True,
                          capture_output=True, text=True).stdout.strip()


def commit(cwd, name, text):
    with open(os.path.join(cwd, name), 'w') as handle:
        handle.write(text)
    git(cwd, 'add', name)
    git(cwd, 'commit', '-q', '-m', name)
    return git(cwd, 'rev-parse', 'HEAD')


class VersionTwoIsRefused(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = self.tmp.name
        git(self.repo, 'init', '-q', '-b', 'main')
        commit(self.repo, 'a', '1')
        git(self.repo, 'branch', 'base')
        git(self.repo, 'switch', '-q', '-c', 'v2')
        self.v2_commit = commit(self.repo, 'b', '2')
        git(self.repo, 'switch', '-q', 'main')

    def tearDown(self):
        self.tmp.cleanup()

    def test_a_change_built_on_main_is_not_version_2(self):
        commit(self.repo, 'c', '3')
        self.assertEqual(ship.version2_commits(self.repo, base='base', v2='v2'), [])

    def test_a_change_carrying_version_2_commits_is_caught(self):
        git(self.repo, 'merge', '-q', '--no-edit', 'v2')
        self.assertEqual(ship.version2_commits(self.repo, base='base', v2='v2'), [self.v2_commit])

    def test_a_change_branched_from_version_2_is_caught_before_the_rebase(self):
        git(self.repo, 'switch', '-q', '-c', 'change', 'v2')
        commit(self.repo, 'd', '4')
        self.assertEqual(ship.version2_commits(self.repo, base='base', v2='v2'), [self.v2_commit])

    def test_version_2_commits_rebased_onto_main_are_caught(self):
        commit(self.repo, 'c', '3')
        git(self.repo, 'branch', '-f', 'base', 'main')
        git(self.repo, 'switch', '-q', '-c', 'change', 'v2')
        commit(self.repo, 'd', '4')
        git(self.repo, 'rebase', '-q', 'base')
        rebased = git(self.repo, 'rev-parse', 'HEAD~1')
        self.assertNotEqual(rebased, self.v2_commit)
        self.assertEqual(ship.version2_commits(self.repo, base='base', v2='v2'), [rebased])

    def test_the_check_command_runs_the_guard_before_the_checks_only_in_the_flow(self):
        with open(os.path.join(ROOT, 'tools', 'line_check.sh')) as handle:
            script = handle.read()
        self.assertIn('if [ -n "$project_path" ]; then\n  python3 tools/ship.py --guard || exit 1\nfi', script)
        self.assertLess(script.index('--guard'), script.index('tools/check.py'))


    def test_no_version_2_branch_means_nothing_to_refuse(self):
        self.assertEqual(ship.version2_commits(self.repo, base='base', v2='no-such-branch'), [])

    def test_a_version_2_branch_is_refused_before_anything_is_pushed(self):
        os.environ['branch'] = 'version-2'
        try:
            self.assertEqual(ship.main([]), 1)
        finally:
            del os.environ['branch']


class ASessionOnVersionTwo(unittest.TestCase):
    """The Ship button on a session's own edits: codecast commits them on the session's
    checkout's HEAD and replays every commit not on main onto main before the check runs
    (cutChange in codecast's flowChange.ts). Here main edited a line near a version 2 edit,
    so the replay changes the patch and the flow's worktree no longer shows the version 2
    commit by id or by patch; the checkout the change came from still does."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = self.tmp.name
        remote = os.path.join(base, 'origin.git')
        git(base, 'init', '-q', '--bare', '-b', 'main', remote)
        self.source = os.path.join(base, 'source')
        git(base, 'clone', '-q', remote, self.source)
        lines = [str(n) for n in range(1, 21)]
        commit(self.source, 'f', '\n'.join(lines) + '\n')
        git(self.source, 'push', '-q', 'origin', 'HEAD:main')
        git(self.source, 'switch', '-q', '-c', 'version-2')
        commit(self.source, 'f', '\n'.join(lines[:9] + ['ten'] + lines[10:]) + '\n')
        git(self.source, 'push', '-q', 'origin', 'version-2')
        git(self.source, 'switch', '-q', 'main')
        commit(self.source, 'f', '\n'.join(lines[:7] + ['eight'] + lines[8:]) + '\n')
        git(self.source, 'push', '-q', 'origin', 'main')
        self.worktree = os.path.join(base, 'worktree')
        git(base, 'clone', '-q', remote, self.worktree)

    def tearDown(self):
        self.tmp.cleanup()

    def land(self, source_branch):
        """The session's edit on source_branch, replayed onto main in the flow's worktree."""
        git(self.source, 'switch', '-q', source_branch)
        commit(self.source, 'd', '4')
        git(self.worktree, 'fetch', '-q', self.source, 'HEAD')
        git(self.worktree, 'switch', '-q', '-c', 'codecast/change-x', 'FETCH_HEAD')
        git(self.worktree, 'rebase', '-q', 'origin/main')
        with open(os.path.join(self.worktree, 'f')) as handle:
            self.assertIn('ten', handle.read())
        self.assertEqual(ship.version2_commits(self.worktree), [])

    def test_a_change_made_on_the_version_2_branch_is_refused(self):
        self.land('version-2')
        self.assertEqual(ship.refuse_version2(self.source, cwd=self.worktree), 1)

    def test_a_change_made_on_a_branch_of_version_2_is_refused(self):
        git(self.source, 'branch', 'feature', 'origin/version-2')
        self.land('feature')
        self.assertEqual(ship.refuse_version2(self.source, cwd=self.worktree), 1)

    def test_a_change_made_on_main_is_not_refused(self):
        git(self.worktree, 'switch', '-q', '-c', 'codecast/change-x')
        commit(self.worktree, 'd', '4')
        self.assertEqual(ship.refuse_version2(self.source, cwd=self.worktree), 0)


class ThePush(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = self.tmp.name
        self.remote = os.path.join(base, 'origin.git')
        git(base, 'init', '-q', '--bare', '-b', 'main', self.remote)
        self.repo = os.path.join(base, 'work')
        git(base, 'clone', '-q', self.remote, self.repo)
        commit(self.repo, 'a', '1')
        git(self.repo, 'push', '-q', 'origin', 'HEAD:main')

    def tearDown(self):
        self.tmp.cleanup()

    def test_main_moved_means_rebase_again(self):
        other = os.path.join(self.tmp.name, 'other')
        git(self.tmp.name, 'clone', '-q', self.remote, other)
        commit(other, 'b', '2')
        git(other, 'push', '-q', 'origin', 'HEAD:main')
        commit(self.repo, 'c', '3')
        self.assertEqual(ship.push_main(self.repo), 3)

    def test_a_push_the_remote_declines_fails_without_a_rebase(self):
        hook = os.path.join(self.remote, 'hooks', 'pre-receive')
        with open(hook, 'w') as handle:
            handle.write('#!/bin/sh\necho protected >&2\nexit 1\n')
        os.chmod(hook, 0o755)
        commit(self.repo, 'c', '3')
        self.assertEqual(ship.push_main(self.repo), 1)


class FakeActions:
    """GitHub's run list for one commit, as `gh run list --commit` answers it: newest first,
    narrowed to one branch only when the query names one. Each poll advances main's run by one
    step of main_steps; the working branch's run finished before the push."""

    def __init__(self, main_steps, branch_conclusion='success'):
        self.main_steps = list(main_steps)
        self.branch_run = {'branch': 'claude-md-rulings', 'status': 'completed',
                           'conclusion': branch_conclusion, 'url': 'branch-run'}
        self.polls = 0

    def __call__(self, args):
        step = self.main_steps[min(self.polls, len(self.main_steps) - 1)]
        self.polls += 1
        runs = [self.branch_run]
        if step is not None:
            status, conclusion = step
            runs.insert(0, {'branch': 'main', 'status': status, 'conclusion': conclusion, 'url': 'main-run'})
        if '--branch' in args:
            runs = [r for r in runs if r['branch'] == args[args.index('--branch') + 1]]
        return [{k: r[k] for k in ('status', 'conclusion', 'url')} for r in runs]


class TheLanding(unittest.TestCase):
    """ship.main after the push: it waits for continuous integration's run on main and reports
    success only once that run passed. On Nov 26 (run of task ct-101733) it accepted the run the
    working branch had finished on the same commit and returned 8 seconds after the push."""

    def setUp(self):
        self.saved = {name: getattr(ship, name) for name in
                      ('refuse_version2', 'push_main', 'gh_json', 'publish', 'deploy', 'POLL_SECONDS',
                       'CI_APPEAR_SECONDS')}
        ship.refuse_version2 = lambda source=None: 0
        ship.push_main = lambda: 0
        ship.publish = lambda: (0, 'the public site already serves this build')
        # Never the real deploy: on a machine signed in to Fly it would send this checkout
        # to the live site every time the tests run.
        ship.deploy = lambda sha: (0, 'the hosted site serves it')
        ship.POLL_SECONDS = 0

    def tearDown(self):
        for name, value in self.saved.items():
            setattr(ship, name, value)

    def land(self, actions):
        ship.gh_json = actions
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = ship.main([])
        return code, out.getvalue()

    def test_it_waits_for_mains_run_and_succeeds_when_it_passes(self):
        actions = FakeActions([None, ('queued', ''), ('in_progress', ''), ('completed', 'success')])
        code, out = self.land(actions)
        self.assertEqual(code, 0)
        self.assertIn('is on main, continuous integration passed', out)
        self.assertEqual(actions.polls, 4)

    def test_a_branch_run_on_the_same_commit_does_not_count(self):
        actions = FakeActions([None, ('completed', 'failure')], branch_conclusion='success')
        code, out = self.land(actions)
        self.assertEqual(code, 1)
        self.assertEqual(out, '')
        self.assertEqual(actions.polls, 2)

    def test_red_ci_on_main_fails_and_publishes_nothing(self):
        published = []
        ship.publish = lambda: published.append(1) or (0, 'published')
        code, _ = self.land(FakeActions([('in_progress', ''), ('completed', 'failure')]))
        self.assertEqual(code, 1)
        self.assertEqual(published, [])

    def test_no_run_on_main_fails_once_the_wait_runs_out(self):
        ship.CI_APPEAR_SECONDS = 0
        code, _ = self.land(FakeActions([None]))
        self.assertEqual(code, 1)

    def test_an_unreadable_ci_fails(self):
        def broken(args):
            raise RuntimeError('gh: not logged in')
        code, _ = self.land(broken)
        self.assertEqual(code, 1)

    def test_a_push_that_fails_never_waits_or_reports_success(self):
        ship.push_main = lambda: 1
        actions = FakeActions([('completed', 'success')])
        code, out = self.land(actions)
        self.assertEqual((code, out, actions.polls), (1, '', 0))


class ThePublish(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = self.tmp.name
        self.remote = os.path.join(base, 'demo.git')
        git(base, 'init', '-q', '--bare', '-b', 'main', self.remote)
        seed = os.path.join(base, 'seed')
        git(base, 'clone', '-q', self.remote, seed)
        commit(seed, 'index.html', 'old')
        commit(seed, 'CNAME', 'example.org')
        git(seed, 'push', '-q', 'origin', 'HEAD:main')
        self.site = os.path.join(base, 'site')
        os.mkdir(self.site)
        for name, text in (('index.html', 'new'), ('CNAME', 'example.org')):
            with open(os.path.join(self.site, name), 'w') as handle:
                handle.write(text)
        self._env = dict(os.environ)
        os.environ.update(ENV)

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self._env)
        self.tmp.cleanup()

    def published(self, name):
        return git(self.remote, 'show', 'main:' + name)

    def test_a_changed_page_is_pushed_and_an_unchanged_one_is_not(self):
        code, line = ship.publish(self.site, self.remote, live_url=None)
        self.assertEqual(code, 0, line)
        self.assertIn('index.html', line)
        self.assertNotIn('CNAME', line)
        self.assertEqual(self.published('index.html'), 'new')
        before = git(self.remote, 'rev-parse', 'main')
        code, line = ship.publish(self.site, self.remote, live_url=None)
        self.assertEqual((code, line), (0, 'the public site already serves this build'))
        self.assertEqual(git(self.remote, 'rev-parse', 'main'), before)

    def test_only_the_two_site_files_are_published(self):
        with open(os.path.join(self.site, 'README.md'), 'w') as handle:
            handle.write('not published')
        ship.publish(self.site, self.remote, live_url=None)
        self.assertEqual(sorted(git(self.remote, 'ls-tree', '--name-only', 'main').split()), ['CNAME', 'index.html'])

    def test_an_unreachable_repository_fails_with_a_reason(self):
        code, line = ship.publish(self.site, os.path.join(self.tmp.name, 'missing.git'), live_url=None)
        self.assertEqual(code, 1)
        self.assertIn('could not clone', line)


class TheRealSite(unittest.TestCase):

    def test_it_publishes_the_built_site(self):
        self.assertEqual(ship.SITE, os.path.join(ROOT, 'public-site'))
        for name in ship.SITE_FILES:
            self.assertTrue(os.path.isfile(os.path.join(ship.SITE, name)), name)


class DeployToTheHost(unittest.TestCase):
    """Step 5 (D191): the ship sends the checked commit to Fly.io, and says when it cannot."""

    SHA = 'a' * 40

    def calls(self, results):
        made = []

        def run(cmd, **kwargs):
            made.append(cmd)
            code = results.get(cmd[1], 0)
            return subprocess.CompletedProcess(cmd, code, stdout='', stderr='boom' if code else '')
        return made, run

    def test_it_deploys_the_commit_and_waits_for_its_health_check(self):
        made, run = self.calls({})
        asked = []
        code, line = ship.deploy(self.SHA, run=run, fly='fly', health=lambda sha: asked.append(sha) or True)
        self.assertEqual(code, 0)
        self.assertIn(ship.HOSTED_URL, line)
        sent = [c for c in made if c[:2] == ['fly', 'deploy']][0]
        self.assertEqual(sent[:4], ['fly', 'deploy', '--app', ship.FLY_APP])
        self.assertIn('LRT_COMMIT=%s' % self.SHA, sent)
        self.assertEqual(asked, [self.SHA])

    def test_a_failed_deploy_or_a_site_on_another_commit_fails_the_ship(self):
        _, run = self.calls({'deploy': 1})
        self.assertEqual(ship.deploy(self.SHA, run=run, fly='fly', health=lambda sha: True)[0], 1)
        _, run = self.calls({})
        code, line = ship.deploy(self.SHA, run=run, fly='fly', health=lambda sha: False)
        self.assertEqual(code, 1)
        self.assertIn('health check', line)

    def test_without_fly_or_its_sign_in_it_says_so_and_does_not_fail(self):
        code, line = ship.deploy(self.SHA, run=None, fly='')
        self.assertEqual(code, 0)
        self.assertIn('not installed', line)
        made, run = self.calls({'auth': 1})
        code, line = ship.deploy(self.SHA, run=run, fly='fly')
        self.assertEqual((code, len(made)), (0, 1))
        self.assertIn('not signed in', line)

    def test_only_the_commits_files_are_sent(self):
        """An uncommitted change or an untracked file in the checkout never reaches the host."""
        repo = tempfile.mkdtemp(prefix='lrt-deploy-test-')
        try:
            def git(*args):
                return subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', *args],
                                      cwd=repo, capture_output=True, text=True, check=True).stdout
            git('init', '-q')
            with open(os.path.join(repo, 'kept.txt'), 'w') as f:
                f.write('committed\n')
            git('add', 'kept.txt')
            git('commit', '-q', '-m', 'one')
            sha = git('rev-parse', 'HEAD').strip()
            with open(os.path.join(repo, 'kept.txt'), 'w') as f:
                f.write('edited, not committed\n')
            with open(os.path.join(repo, 'stray.txt'), 'w') as f:
                f.write('never committed\n')
            seen = {}

            def run(cmd, cwd=None, **kwargs):
                if cmd[0] == 'fly' and cmd[1] == 'deploy':
                    seen['files'] = sorted(os.listdir(cwd))
                    with open(os.path.join(cwd, 'kept.txt')) as f:
                        seen['kept'] = f.read()
                    return subprocess.CompletedProcess(cmd, 0, stdout='', stderr='')
                if cmd[0] == 'fly':
                    return subprocess.CompletedProcess(cmd, 0, stdout='', stderr='')
                return subprocess.run(cmd, cwd=cwd, **kwargs)
            code, _ = ship.deploy(sha, cwd=repo, run=run, fly='fly', health=lambda s: s == sha)
            self.assertEqual(code, 0)
            self.assertEqual(seen, {'files': ['kept.txt'], 'kept': 'committed\n'})
        finally:
            shutil.rmtree(repo, ignore_errors=True)

if __name__ == '__main__':
    unittest.main()
