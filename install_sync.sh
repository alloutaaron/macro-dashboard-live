#!/bin/zsh
# Install (or reinstall) the hourly job that copies the master Excel file from
# GitHub into ~/Documents/Claude - Co Work/Macro Data/. Safe to run twice.
#
#   ./install_sync.sh
HERE="${0:A:h}"
J=com.aaron.macro-data.sync
PY=/Library/Frameworks/Python.framework/Versions/3.12/bin/python3
"$PY" -c 'import certifi' 2>/dev/null || { echo "need $PY with certifi" >&2; exit 1; }
CERT="$("$PY" -c 'import certifi;print(certifi.where())')"
mkdir -p "$HERE/data" ~/Library/LaunchAgents
DST=~/Library/LaunchAgents/$J.plist
sed -e "s|__PROJECT__|$HERE|g" -e "s|__PYTHON__|$PY|g" -e "s|__CERTIFI__|$CERT|g" \
  "$HERE/launchd/$J.plist" > "$DST"
launchctl bootout "gui/$UID/$J" 2>/dev/null || true
launchctl bootstrap "gui/$UID" "$DST"
echo "installed $J"
