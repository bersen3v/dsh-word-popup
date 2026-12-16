#!/bin/sh
# Build the dictionary from scratch:
#   Wiktionary extract (kaikki.org) -> SQLite -> curated Russian rows -> LaunchAgent.
# Takes a few minutes and ~1.5 GB of disk for the intermediate file.
set -e

HERE="$(cd "$(dirname "$0")" && pwd)"
SRC="${1:-/tmp/kaikki-en.jsonl.gz}"
URL="https://kaikki.org/dictionary/English/kaikki.org-dictionary-English.jsonl.gz"

if [ ! -f "$SRC" ]; then
  echo "downloading $URL"
  curl -L --fail -o "$SRC" "$URL"
fi

python3 "$HERE/build-dict.py" "$SRC"
python3 "$HERE/dict-maintenance.py"                 # ru_def column, examples, lemmas, curated rows
python3 "$HERE/dict-maintenance.py" --curated-only  # keep the hand-written rows in sync

echo "done. Start the server with ./install.sh (or launchctl kickstart)."
