#!/bin/bash
# Start the tool on Fly.io (D191). Fly runs this in the container (Dockerfile) on every deploy.
#
# 1. Bring the database up to date: any schema file it lacks is applied, each in one
#    transaction (tools/migrate.py). No local backup is taken: Fly backs up the
#    database itself. A failure stops here, so the server never starts
#    on a database that does not match what it expects.
# 2. If the disk has no current-law corpus yet (the first deploy, or a new disk), build it
#    in the background from the official downloads (tools/build_corpus.py, about five
#    minutes). Analyses can start meanwhile; until it exists the law check says it has no
#    corpus, as it does on any machine without one.
# 3. Serve the pages and the analysis server on the host's port (api/serve.py).
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p var/corpus
# Fly sets DATABASE_URL when the database is attached; the tool reads LRT_DATABASE_URL.
export LRT_DATABASE_URL="${LRT_DATABASE_URL:-${DATABASE_URL:-}}"
python tools/migrate.py --apply --no-backup
if [ ! -f "${LRT_CORPUS:-var/corpus/current-law.sqlite}" ]; then
  echo "No current-law corpus on the disk: building it in the background."
  python tools/build_corpus.py > var/corpus/build.log 2>&1 &
fi
cd api
exec python -m uvicorn serve:app --host 0.0.0.0 --port "${PORT:-10000}"
