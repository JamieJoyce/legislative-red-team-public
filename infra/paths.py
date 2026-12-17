"""Where local data lives: the main checkout's var/, shared by every working folder.

Data that git ignores on purpose (the current-law corpus, stored official texts and
their retrieval records, the object store) used to default to a folder inside
whichever checkout ran the code. Work done in a git worktree, a second working
folder of the same repository, therefore wrote that data into the worktree, and
removing the worktree after its branch was merged deleted it: on November 18, 2026
the 2.1 GB current-law corpus and the fetcher's stored bill files were lost that
way (D123). So every such default now resolves to the main checkout's var/,
which a worktree shares rather than copies.

How the main checkout is found, with no subprocess and no git call: in the main
checkout `.git` is a folder, and that checkout is the answer. In a worktree `.git`
is a file reading `gitdir: <main>/.git/worktrees/<name>`, and the main checkout is
the folder holding that `.git`. Anything unexpected falls back to this checkout.
An environment variable named by each caller still overrides its own default.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main_checkout(root=ROOT):
    """The main checkout of the repository `root` belongs to, or `root` itself."""
    dot_git = os.path.join(root, '.git')
    if not os.path.isfile(dot_git):
        return root
    try:
        with open(dot_git, encoding='utf-8') as handle:
            line = handle.read().strip()
    except OSError:
        return root
    if not line.startswith('gitdir:'):
        return root
    gitdir = line[len('gitdir:'):].strip()
    if not os.path.isabs(gitdir):
        gitdir = os.path.normpath(os.path.join(root, gitdir))
    marker = os.sep + '.git' + os.sep + 'worktrees' + os.sep
    at = gitdir.find(marker)
    if at < 0:
        return root
    return gitdir[:at]


def shared_var(*parts, root=ROOT):
    """A path under the main checkout's var/, shared by every worktree."""
    return os.path.join(main_checkout(root), 'var', *parts)
