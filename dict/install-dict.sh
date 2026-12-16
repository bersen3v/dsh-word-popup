#!/bin/sh
# Install the optional local dictionary server (macOS).
#
#   ./install-dict.sh          copy the server + tools, start it at login
#   ./install-dict.sh --no-launchd   copy the files only
#
# The server holds no dictionary of its own: build dict.sqlite3 first with
# ./build-dict.sh (a few minutes, ~1.5 GB of temporary disk). Without that file
# the server exits with "dictionary not found" and nothing listens — the plugin
# then keeps using the online translation path, so nothing breaks.
set -e

SRC="$(cd "$(dirname "$0")" && pwd)"
DST="$HOME/Library/Application Support/dsh-wordpopup"
PLIST="$HOME/Library/LaunchAgents/tech.bersenev.dsh-dict.plist"

mkdir -p "$DST"
cp "$SRC/dict-server.py" "$SRC/build-dict.py" "$SRC/dict_quality.py" \
   "$SRC/dict-maintenance.py" "$SRC/gloss-fill.py" "$DST/"
echo "server and tools copied to: $DST"

if [ ! -f "$DST/dict.sqlite3" ]; then
  echo "note: $DST/dict.sqlite3 is missing — build it with ./build-dict.sh,"
  echo "      or the plugin keeps using the online translation fallback."
fi

if [ "$1" = "--no-launchd" ]; then
  echo "launch agent skipped (--no-launchd); start the server by hand:"
  echo "  /usr/bin/python3 \"$DST/dict-server.py\" --port 8791"
  exit 0
fi

mkdir -p "$HOME/Library/LaunchAgents"
sed "s|__DST__|$DST|g" "$SRC/launchd/tech.bersenev.dsh-dict.plist.in" > "$PLIST"
launchctl unload "$PLIST" 2>/dev/null || true
launchctl load "$PLIST"
echo "launch agent installed: $PLIST"
launchctl kickstart -k "gui/$(id -u)/tech.bersenev.dsh-dict" >/dev/null 2>&1 \
  && echo "dictionary server restarted" \
  || echo "dictionary server: start it by hand with /usr/bin/python3 \"$DST/dict-server.py\" --port 8791"
echo "check it: curl -s http://127.0.0.1:8791/health"
