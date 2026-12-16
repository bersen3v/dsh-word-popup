#!/bin/sh
# Build the dictionary from scratch:
#   Wiktionary extract (kaikki.org) -> SQLite -> curated Russian rows -> LaunchAgent.
# Takes a few minutes and ~1.5 GB of disk for the intermediate file.
set -e

HERE="$(cd "$(dirname "$0")" && pwd)"
SRC="${1:-/tmp/kaikki-en.jsonl.gz}"
URL="https://kaikki.org/dictionary/English/kaikki.org-dictionary-English.jsonl.gz"

# The build writes into the harness data directory, which may not exist yet on a
# fresh machine — the order of build and install must not matter.
mkdir -p "$HOME/Library/Application Support/dsh-wordpopup"

if [ ! -f "$SRC" ]; then
  echo "downloading $URL"
  curl -L --fail -o "$SRC" "$URL"
fi

python3 "$HERE/build-dict.py" "$SRC"
python3 "$HERE/dict-maintenance.py"                 # ru_def column, examples, lemmas, curated rows
python3 "$HERE/dict-maintenance.py" --curated-only  # keep the hand-written rows in sync

if [ -f "$HERE/install-dict.sh" ]; then
  echo "done. Start the server with $HERE/install-dict.sh"
else
  echo "done. Start the server with $HERE/install.sh"
fi
echo "or restart it where it already runs: launchctl kickstart -k gui/$(id -u)/tech.bersenev.dsh-dict"
