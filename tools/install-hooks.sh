#!/bin/bash
# Installs the git hooks in tools/hooks/ for this clone. Safe to run again at any time.
#
# Git does not track .git/hooks, so every clone installs them once. Run this after cloning:
#
#   bash tools/install-hooks.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
DIR="$(git rev-parse --git-path hooks)"
mkdir -p "$DIR"
for src in tools/hooks/*; do
  name="$(basename "$src")"
  cp "$src" "$DIR/$name"
  chmod +x "$DIR/$name"
  printf 'installed %s\n' "$name"
done
printf '\nDone. A commit now runs python3 tools/check.py --fast first.\n'
printf 'To commit without it, deliberately: git commit --no-verify\n'
