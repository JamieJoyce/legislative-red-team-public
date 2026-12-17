#!/bin/sh
# Run the job queue and the stored results against a real PostgreSQL.
#
#   sh api/schema/verify_store.sh
#
# Why this is not part of tools/check.py: like verify_schema.sh, it needs the
# database container, and it also needs psycopg from api/requirements.txt. It
# makes a scratch database, lrt_store_verify, applies every schema file to it,
# runs tests/store_db_check.py against it with the Python in var/venv, and drops
# it. Nothing it does touches the real lrt database. Run it after any change to
# api/store.py, api/durable.py, api/jobs.py or a file in this folder.
#
# The password is read from infra/.env, which infra/setup-local.sh writes. In a
# git worktree that file is not there; point LRT_ENV_FILE at the main
# checkout's infra/.env. The password is never printed.
set -e

DB=lrt_store_verify
CONTAINER=${LRT_DB_CONTAINER:-lrt-db-1}
HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=$(cd "$HERE/../.." && pwd)
PY=${LRT_PYTHON:-$ROOT/var/venv/bin/python}

if ! docker exec "$CONTAINER" true 2>/dev/null; then
  echo "FAIL: the database container $CONTAINER is not running. Start it with infra/setup-local.sh."
  exit 1
fi
if ! "$PY" -c 'import psycopg' 2>/dev/null; then
  echo "FAIL: $PY cannot import psycopg. Run: $PY -m pip install -r api/requirements.txt"
  exit 1
fi

echo "Creating the scratch database $DB"
docker exec -i "$CONTAINER" psql -U lrt -d postgres -q \
  -c "drop database if exists $DB;" -c "create database $DB;" >/dev/null
for f in "$HERE"/0*.sql; do
  echo "Applying $(basename "$f")"
  docker exec -i "$CONTAINER" psql -U lrt -d "$DB" -q -v ON_ERROR_STOP=1 < "$f"
done

status=0
cd "$ROOT"
LRT_STORE_TEST_DB=$DB "$PY" -m unittest tests/store_db_check.py || status=$?

docker exec -i "$CONTAINER" psql -U lrt -d postgres -q -c "drop database if exists $DB;" >/dev/null

if [ "$status" -eq 0 ]; then
  echo "ALL STORE CHECKS PASSED"
  exit 0
fi
echo "STORE CHECKS FAILED"
exit 1
