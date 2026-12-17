#!/bin/bash
# Installs the daily backup on macOS: launchd runs infra/backup-local.sh at 3:15 every morning.
# If the Mac is asleep at that time, launchd runs it when the Mac next wakes.
# Safe to run again. To remove it: launchctl bootout gui/$(id -u)/org.societylibrary.lrt.backup
set -euo pipefail
[ "$(uname)" = "Darwin" ] || { echo "Not macOS: the daily backup was not installed."; exit 0; }
cd "$(dirname "$0")"; INFRA="$(pwd)"; ROOT="$(cd .. && pwd)"
LABEL="org.societylibrary.lrt.backup"; PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
mkdir -p "$HOME/Library/LaunchAgents" "$ROOT/var/backups"
cat > "$PLIST" <<PL
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key><array><string>/bin/bash</string><string>$INFRA/backup-local.sh</string></array>
  <key>StartCalendarInterval</key><dict><key>Hour</key><integer>3</integer><key>Minute</key><integer>15</integer></dict>
  <key>StandardOutPath</key><string>$ROOT/var/backups/backup.log</string>
  <key>StandardErrorPath</key><string>$ROOT/var/backups/backup.log</string>
</dict></plist>
PL
launchctl bootout "gui/$(id -u)/$LABEL" >/dev/null 2>&1 || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"
echo "Daily backup installed: every day at 3:15 in the morning. Log: var/backups/backup.log"
