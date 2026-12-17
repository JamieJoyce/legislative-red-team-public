#!/bin/bash
# The check command of the codecast line profile (.codecast/line.toml), run in the
# change's worktree by the Ship button's flow. A fresh worktree has no app packages,
# so they are installed first; then every check runs, exactly as before a commit.
#   exit 0: every check passed
#   exit 1: a check failed, or the change is version 2 work, which is the change's to fix
#   exit 2: this machine cannot judge the change (Node missing, or the install failed)
cd "$(dirname "$0")/.." || exit 2
command -v npm >/dev/null || { echo "Node is not installed on this machine" >&2; exit 2; }
if [ ! -d app/node_modules ]; then
  (cd app && npm ci) >&2 || { echo "npm ci in app/ failed" >&2; exit 2; }
fi
# Version 2 work never reaches main before the project lead reviews it (D28). Only the
# Ship button's flow sets $project_path, the checkout it was started from; a plain verify
# of version 2 work on its own branch is not landing anything, so it skips the guard.
if [ -n "$project_path" ]; then
  python3 tools/ship.py --guard || exit 1
fi
exec python3 tools/check.py
