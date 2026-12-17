#!/usr/bin/env python3
"""Land a finished change on main and publish the site: the last step of the Ship button.

The codecast line profile (.codecast/line.toml) names this file as the ship command. The
repository's own change flow (.codecast/flows/change.cast) runs it after the full check, an
independent review and a rebase onto main. It prints one line on standard output saying what
is true now, and says why on standard error when it stops.

  exit 0: the change is on main, continuous integration passed on it, and the public site
          serves the build in public-site/
  exit 3: main moved since the rebase, so the flow rebases again
  exit 1: refused, or the push, continuous integration or the publish failed

The steps, in order:
1. Refuse version 2 work. M3 and M4 are never merged into main until the project lead has
   reviewed them (decision D28).
2. Push HEAD to main, with no pull request (D18).
3. Wait for continuous integration's run on main for that commit. A run on a working branch
   with the same commit does not count: nothing is published from a red main.
4. Publish public-site/ to the public repository JamieJoyce/legislative-red-team-demo, which
   GitHub Pages serves at https://demo.legislation.societylibrary.org/ (D19, D151, D205). Only index.html
   and CNAME go there. When both already match what is published, nothing is pushed. The demo
   is frozen (D113), so they differ only after the project lead asked for a change to it and
   the frozen hashes moved. After a push, wait until the live address serves the new file.
5. Deploy the tool to its host, Fly.io (D191), from the commit continuous integration passed:
   its files are exported with `git archive`, so nothing uncommitted in this checkout is sent.
   `fly deploy` builds the Dockerfile on Fly's builder; Fly is never given access to GitHub.
   Then wait until the hosted site's health check answers with that commit. Skipped, and said
   so, when the fly command is missing or not signed in on this machine; LRT_DEPLOY=0 skips it
   on purpose.

Usage:
  python3 tools/ship.py            all five steps (what the flow runs)
  python3 tools/ship.py --publish  step 4 only, to publish the site by hand
  python3 tools/ship.py --guard    step 1 only; the check command runs it when the flow runs the check
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = 'JamieJoyce/legislative-red-team'
DEMO_REMOTE = os.environ.get('LRT_DEMO_REMOTE', 'https://github.com/JamieJoyce/legislative-red-team-demo.git')
LIVE_URL = 'https://demo.legislation.societylibrary.org/'  # D205: the demo's address since launch
SITE = os.path.join(ROOT, 'public-site')
SITE_FILES = ('index.html', 'CNAME')
CI_WORKFLOW = 'ci.yml'
CI_APPEAR_SECONDS = 300
CI_FINISH_SECONDS = 1800
LIVE_SECONDS = 900
FLY_APP = 'legislative-red-team'
HOSTED_URL = 'https://legislative-red-team.fly.dev/'
DEPLOY_SECONDS = 1200
POLL_SECONDS = 15


def git(args, cwd=ROOT):
    return subprocess.run(['git'] + args, cwd=cwd, capture_output=True, text=True)


def say(line):
    print(line, file=sys.stderr, flush=True)


def version2_commits(cwd=ROOT, head='HEAD', base='origin/main', v2='origin/version-2'):
    """Commits head would bring onto main that belong to the version-2 branch and not to main.

    A commit counts when head holds it as it is (a merge, or a change branched from version 2
    before any rebase), or holds a copy with the same patch (a rebase onto main gives every
    commit a new id but keeps its patch unless main edited lines near it). refuse_version2 also
    checks the checkout the change came from, which still holds the original ids.
    """
    if git(['rev-parse', '--verify', '--quiet', v2], cwd).returncode:
        return []
    ours = set(git(['rev-list', head, '^' + base], cwd).stdout.split())
    theirs = git(['rev-list', v2, '^' + base], cwd).stdout.split()
    marked = git(['rev-list', '--cherry-mark', '--left-only', '%s...%s' % (head, v2), '^' + base], cwd).stdout.split()
    return [c for c in theirs if c in ours] + [m[1:] for m in marked if m.startswith('=')]


def refuse_version2(source=None, cwd=ROOT):
    """1, with the reason on standard error, when this change is version 2 work (D28); else 0.

    source is the checkout the flow was started from ($project_path). Codecast commits a
    session's edits on that checkout's HEAD and replays them onto main before the check runs,
    so a change made on the version-2 branch reaches this worktree with new ids; the source
    checkout still says where it came from.
    """
    branch = os.environ.get('branch', '')
    if branch.startswith('version-2'):
        say('refused: %s is version 2 work, which waits for the project lead\'s review and is never merged into main (D28)' % branch)
        return 1
    git(['fetch', '--quiet', 'origin'], cwd)
    found = version2_commits(cwd)
    if not found and source and os.path.isdir(source):
        here = git(['rev-parse', '--abbrev-ref', 'HEAD'], source).stdout.strip()
        if here.startswith('version-2'):
            say('refused: this change was made in %s, which is on %s, version 2 work that is never merged into main before the project lead reviews it (D28)' % (source, here))
            return 1
        git(['fetch', '--quiet', 'origin'], source)
        found = version2_commits(source)
    if found:
        say('refused: this change carries %d commit(s) of the version-2 branch, which never reach main before the project lead reviews them (D28)' % len(found))
        return 1
    return 0


def push_main(cwd=ROOT):
    """0 when pushed, 3 when main moved, 1 on any other failure."""
    r = git(['push', 'origin', 'HEAD:main'], cwd)
    if r.returncode == 0:
        return 0
    say(r.stdout + r.stderr)
    out = r.stdout + r.stderr
    if 'non-fast-forward' in out or 'fetch first' in out:
        return 3
    return 1


def gh_json(args):
    r = subprocess.run(['gh'] + args, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr.strip() or 'gh failed')
    return json.loads(r.stdout or 'null')


def wait_ci(sha):
    """(True, url) when continuous integration's run on main passed on sha, (False, why) otherwise.

    Only main's run counts. A working branch pushed earlier with the same commit has its own
    run, which once let this return in seconds, before main's run had started.
    """
    started = time.time()
    while True:
        runs = gh_json(['run', 'list', '--repo', REPO, '--workflow', CI_WORKFLOW, '--commit', sha,
                        '--branch', 'main', '--event', 'push', '--json', 'status,conclusion,url'])
        if runs:
            run = runs[0]
            if run['status'] == 'completed':
                if run['conclusion'] == 'success':
                    return True, run['url']
                return False, 'continuous integration ended %s: %s' % (run['conclusion'], run['url'])
            if time.time() - started > CI_FINISH_SECONDS:
                return False, 'continuous integration still running after %d minutes: %s' % (CI_FINISH_SECONDS // 60, run['url'])
        elif time.time() - started > CI_APPEAR_SECONDS:
            return False, 'no continuous integration run appeared for %s' % sha[:7]
        time.sleep(POLL_SECONDS)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    with open(path, 'rb') as handle:
        return handle.read()


def wait_live(expected, url=LIVE_URL, token=''):
    """True once url serves bytes whose hash is expected. A query string skips the CDN cache."""
    started = time.time()
    while time.time() - started < LIVE_SECONDS:
        try:
            with urllib.request.urlopen('%s?ship=%s%d' % (url, token, int(time.time())), timeout=30) as response:
                if sha256(response.read()) == expected:
                    return True
        except OSError as error:
            say('fetching %s: %s' % (url, error))
        time.sleep(POLL_SECONDS)
    return False


def publish(site=SITE, remote=DEMO_REMOTE, live_url=LIVE_URL):
    """Publish site's files to remote. Returns (exit code, the line saying what is true now)."""
    work = tempfile.mkdtemp(prefix='lrt-publish-')
    try:
        clone = os.path.join(work, 'demo')
        r = git(['clone', '--quiet', '--depth', '1', remote, clone], work)
        if r.returncode:
            return 1, 'could not clone %s: %s' % (remote, r.stderr.strip())
        changed = [f for f in SITE_FILES
                   if not os.path.exists(os.path.join(clone, f)) or read(os.path.join(clone, f)) != read(os.path.join(site, f))]
        if not changed:
            return 0, 'the public site already serves this build'
        for name in changed:
            shutil.copyfile(os.path.join(site, name), os.path.join(clone, name))
        subject = git(['log', '-1', '--format=%s', '--', 'public-site']).stdout.strip() or 'Publish the site'
        for args in (['add', '--'] + changed, ['commit', '--quiet', '-m', subject], ['push', '--quiet', 'origin', 'HEAD']):
            r = git(args, clone)
            if r.returncode:
                return 1, 'publishing failed at git %s: %s' % (args[0], (r.stdout + r.stderr).strip())
        pushed = git(['rev-parse', '--short', 'HEAD'], clone).stdout.strip()
        if live_url and not wait_live(sha256(read(os.path.join(site, 'index.html'))), live_url, pushed):
            return 1, 'pushed %s to the public repository, but %s did not serve it within %d minutes' % (pushed, live_url, LIVE_SECONDS // 60)
        return 0, 'published %s (%s)' % (', '.join(changed), pushed)
    finally:
        shutil.rmtree(work, ignore_errors=True)


def fly_command():
    """The fly command line tool, or None when it is not installed."""
    return shutil.which('fly') or shutil.which('flyctl')


def deploy(sha, cwd=ROOT, run=subprocess.run, fly=None, health=None):
    """Step 5 (D191): send commit sha to Fly.io. Returns (code, line); code 0 when the
    hosted site serves it or the deploy was skipped for a reason the line names."""
    if os.environ.get('LRT_DEPLOY') == '0':
        return 0, 'the hosted site was not deployed (LRT_DEPLOY=0)'
    fly = fly_command() if fly is None else fly
    if not fly:
        return 0, 'the hosted site was not deployed: the fly command is not installed here'
    signed_in = run([fly, 'auth', 'whoami'], cwd=cwd, capture_output=True, text=True)
    if signed_in.returncode != 0:
        return 0, 'the hosted site was not deployed: fly is not signed in on this machine'
    work = tempfile.mkdtemp(prefix='lrt-deploy-')
    try:
        # Exactly the commit's files: an uncommitted or untracked file here is never sent.
        archive = os.path.join(work, 'commit.tar')
        exported = run(['git', 'archive', '--format=tar', '-o', archive, sha], cwd=cwd,
                       capture_output=True, text=True)
        tree = os.path.join(work, 'tree')
        os.mkdir(tree)
        unpacked = exported.returncode or run(['tar', '-xf', archive, '-C', tree],
                                              capture_output=True, text=True).returncode
        if unpacked:
            return 1, 'the deploy to the hosted site failed: could not export commit %s' % sha[:7]
        try:
            done = run([fly, 'deploy', '--app', FLY_APP, '--ha=false', '--yes',
                        '--env', 'LRT_COMMIT=%s' % sha], cwd=tree,
                       capture_output=True, text=True, timeout=DEPLOY_SECONDS)
        except subprocess.TimeoutExpired:
            return 1, 'the deploy to the hosted site did not finish in %d minutes' % (DEPLOY_SECONDS // 60)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    if done.returncode != 0:
        tail = (done.stdout + done.stderr).strip().splitlines()[-3:]
        return 1, 'the deploy to the hosted site failed: %s' % ' | '.join(tail)
    if not (health or hosted_health)(sha):
        return 1, 'the hosted site was deployed but its health check does not report %s' % sha[:7]
    return 0, 'the hosted site %s serves it' % HOSTED_URL


def hosted_health(sha, url=HOSTED_URL + 'api/health', seconds=180):
    """True once the hosted site answers its health check from commit sha."""
    end = time.time() + seconds
    while time.time() < end:
        try:
            with urllib.request.urlopen(url, timeout=20) as reply:
                body = json.loads(reply.read().decode('utf-8'))
                if reply.status == 200 and body.get('ok') and body.get('commit') == sha:
                    return True
        except Exception:  # noqa: BLE001 - not up yet; try again
            pass
        time.sleep(5)
    return False


def main(argv):
    if '--guard' in argv:
        return refuse_version2(os.environ.get('project_path'))
    if '--publish' in argv:
        code, line = publish()
        (print if code == 0 else say)(line)
        return code
    if refuse_version2(os.environ.get('project_path')):
        return 1
    code = push_main()
    if code:
        return code
    sha = git(['rev-parse', 'HEAD']).stdout.strip()
    say('pushed %s to main; waiting for continuous integration' % sha[:7])
    try:
        ok, detail = wait_ci(sha)
    except RuntimeError as error:
        ok, detail = False, 'could not read continuous integration: %s' % error
    if not ok:
        say('%s is on main but not published: %s. Fix main first.' % (sha[:7], detail))
        return 1
    code, line = publish()
    if code:
        say('%s is on main and continuous integration passed, but %s' % (sha[:7], line))
        return 1
    code, hosted = deploy(sha)
    if code:
        say('%s is on main, continuous integration passed and %s, but %s' % (sha[:7], line, hosted))
        return 1
    print('live: %s is on main, continuous integration passed, %s, and %s' % (sha[:7], line, hosted))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
