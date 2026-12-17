#!/bin/bash
# Backs up the local database and the local file storage. Run daily by launchd once
# infra/install-daily-backup.sh has run. Can also be run by hand at any time.
#
# Writes to var/backups in the repository, or to the folder named in LRT_BACKUP_DIR.
# Keeps the 14 newest database backups. Never deletes anything else.
#
# Limit to know about: by default the backup sits on the same disk as the database. It protects
# against a damaged database or a mistake, not against losing the computer. To cover that, set
# LRT_BACKUP_DIR to a folder that is synced or on another disk (see infra/README.md).
set -euo pipefail
export PATH="/usr/local/bin:/opt/homebrew/bin:/Applications/Docker.app/Contents/Resources/bin:$PATH"
cd "$(dirname "$0")"; ROOT="$(cd .. && pwd)"
DEST="${LRT_BACKUP_DIR:-$ROOT/var/backups}"; mkdir -p "$DEST"
STAMP="$(date +%Y-%m-%d_%H%M%S)"; OUT="$DEST/lrt-db-$STAMP.sql.gz"
docker compose exec -T db pg_dump -U lrt -d lrt --no-owner | gzip > "$OUT.part"
gzip -t "$OUT.part"
mv "$OUT.part" "$OUT"
if [ -d "$ROOT/var/objects" ] && [ "$DEST" != "$ROOT/var/backups" ]; then
  mkdir -p "$DEST/objects" && cp -Rn "$ROOT/var/objects/." "$DEST/objects/" 2>/dev/null || true
fi
# The index of official texts retrieved (api/fetch_text.py): empty files whose names say which
# retrieval record in var/objects belongs to which text version.
if [ -d "$ROOT/var/sources" ] && [ "$DEST" != "$ROOT/var/backups" ]; then
  mkdir -p "$DEST/sources" && cp -Rn "$ROOT/var/sources/." "$DEST/sources/" 2>/dev/null || true
fi
ls -1t "$DEST"/lrt-db-*.sql.gz 2>/dev/null | tail -n +15 | while read -r old; do rm -f "$old"; done
echo "$(date '+%Y-%m-%d %H:%M:%S') backup written: $OUT ($(wc -c < "$OUT" | tr -d ' ') bytes)"
