#!/bin/bash
# Start the tool on this computer for trying it: the database, the analysis server and the app.
#
#   bash tools/dev.sh
#
# Then open http://127.0.0.1:5173/analyze. Ctrl-C stops the server and the app; the
# database keeps running, with everything in it kept.
#
# Why one script. Started by hand, the two servers were once on "localhost" and
# "127.0.0.1", which a browser treats as two sites, so the sign-in cookie did not
# reach the server (December 11, 2026). Here both are on 127.0.0.1, analyses and
# drafts go to the database rather than memory, and any schema file the database
# lacks is applied first, after a backup (tools/migrate.py).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
# The git folder's path is given relative to ROOT, so resolve it from there,
# whatever folder this is run from.
MAIN="$(cd "$ROOT" && cd "$(git rev-parse --git-common-dir)/.." && pwd)"
PY="${LRT_PYTHON:-$MAIN/var/venv/bin/python}"
HOST=127.0.0.1
API_PORT="${LRT_API_PORT:-8787}"
APP_PORT="${LRT_APP_PORT:-5173}"
export PATH="/usr/local/bin:/opt/homebrew/bin:/Applications/Docker.app/Contents/Resources/bin:$PATH"

for port in "$API_PORT" "$APP_PORT"; do
  if lsof -iTCP:"$port" -sTCP:LISTEN >/dev/null 2>&1; then
    echo "Port $port is already in use. Stop what is using it (lsof -iTCP:$port) and run this again."
    exit 1
  fi
done

# The main checkout's compose file, always: from a worktree, its own copy has a
# different path, and Docker would recreate the database container for it.
(cd "$MAIN/infra" && docker compose up -d --wait >/dev/null)
# A schema file that fails stops here: the servers never start on a database
# that does not match what they expect.
if ! MIGRATED="$("$PY" "$ROOT/tools/migrate.py" --apply 2>&1)"; then
  printf '%s\n' "$MIGRATED"
  echo "The database could not be brought up to date (above). Nothing was started."
  exit 1
fi
printf '%s\n' "$MIGRATED" | grep -v '^applied ' || true

cd "$ROOT/api"
LRT_STORE=postgres LRT_APP_URL="http://$HOST:$APP_PORT" LRT_APP_ORIGINS="http://$HOST:$APP_PORT" \
  "$PY" -m uvicorn web:app --host "$HOST" --port "$API_PORT" &
API=$!
cd "$ROOT/app"
VITE_API_BASE="http://$HOST:$API_PORT" ./node_modules/.bin/vite --host "$HOST" --port "$APP_PORT" --strictPort &
APP=$!
trap 'kill $API $APP 2>/dev/null' EXIT INT TERM
echo "Open http://$HOST:$APP_PORT/analyze  (Ctrl-C stops it)"
wait
