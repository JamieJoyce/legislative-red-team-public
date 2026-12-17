#!/bin/bash
# Sets up the local environment on the project lead's Mac (decision D4, docs/decisions.md).
# Safe to run again at any time: it never deletes data and never changes an existing password.
#
# Usage, in Terminal:   bash "/path/to/repository/infra/setup-local.sh"
#
# What it does, in order:
#   1. Checks that Docker Desktop is installed and running.
#   2. Creates infra/.env with a random database password, if it does not exist yet.
#   3. Starts PostgreSQL 17 with pgvector and waits until it is ready.
#   4. Proves that vector search and full-text search work.
#   5. Creates the local folders var/objects (file storage) and var/backups.
#   6. Takes a first backup and installs the daily backup (3:15 every morning).
set -euo pipefail
cd "$(dirname "$0")"; INFRA="$(pwd)"; ROOT="$(cd .. && pwd)"
say(){ printf '\n== %s\n' "$1"; }
fail(){ printf '\nSTOPPED: %s\n' "$1"; exit 1; }

say "1 of 6: Docker"
command -v docker >/dev/null 2>&1 || fail "Docker is not installed, or Terminal was opened before it was installed. Open Docker Desktop, then open a new Terminal window and run this again."
docker info >/dev/null 2>&1 || fail "Docker is installed but not running. Open Docker Desktop, wait for it to say it is running, then run this again."
docker compose version >/dev/null 2>&1 || fail "This Docker has no 'docker compose' command. Update Docker Desktop."
echo "Docker is running."

say "2 of 6: database password"
if [ ! -f .env ]; then
  umask 077
  printf 'LRT_DB_PASSWORD=%s\nLRT_DB_PORT=5433\n' "$(openssl rand -hex 24)" > .env
  echo "Created infra/.env with a new random password. This file stays on this computer."
else
  echo "infra/.env already exists. Left unchanged."
fi

say "3 of 6: PostgreSQL"
docker compose up -d --wait
echo "PostgreSQL is running on this computer only (127.0.0.1, port $(grep '^LRT_DB_PORT=' .env | cut -d= -f2))."

say "4 of 6: search checks"
q(){ docker compose exec -T db psql -U lrt -d lrt -v ON_ERROR_STOP=1 -At -c "$1"; }
q "CREATE EXTENSION IF NOT EXISTS vector; CREATE EXTENSION IF NOT EXISTS pg_trgm; CREATE EXTENSION IF NOT EXISTS unaccent;" >/dev/null
echo "PostgreSQL version: $(q 'SHOW server_version;')"
echo "pgvector version:   $(q "SELECT extversion FROM pg_extension WHERE extname='vector';")"
[ "$(q "SELECT '[1,2,3]'::vector <-> '[1,2,4]'::vector;")" = "1" ] || fail "The vector search check gave the wrong answer."
echo "Vector search works."
[ "$(q "SELECT to_tsvector('english','The Secretary shall issue regulations') @@ to_tsquery('english','regulation');")" = "t" ] || fail "The full-text search check gave the wrong answer."
echo "Full-text search works."

say "5 of 6: local folders"
mkdir -p "$ROOT/var/objects" "$ROOT/var/backups"
echo "var/objects and var/backups exist. Neither is committed to git."

say "6 of 6: backups"
bash "$INFRA/backup-local.sh"
bash "$INFRA/install-daily-backup.sh"

printf '\nLOCAL ENVIRONMENT READY\n'
