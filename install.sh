#!/bin/sh
# Install / update the Word popup bundle in every DeepSeek Harness profile,
# or only in the profiles given as arguments.
#
#   ./install.sh                 install in all profiles under ~/.dsh/profiles
#   ./install.sh desktop         install in one profile
#   DSH=/path/to/dsh ./install.sh desktop   use a specific CLI binary
set -e

SRC="$(cd "$(dirname "$0")" && pwd)"

# The live copy must sit outside the clone: macOS keeps login items and
# launchers away from ~/Documents, and a `git pull` in the clone must not
# leave the profile pointing at a half-updated package.
if [ "$(uname -s)" = "Darwin" ]; then
  DST="$HOME/Library/Application Support/dsh-wordpopup"
else
  DST="${XDG_DATA_HOME:-$HOME/.local/share}/dsh-wordpopup"
fi

# Locate the dsh CLI: $DSH, then PATH, then the macOS app bundle.
if [ -z "$DSH" ]; then
  if command -v dsh >/dev/null 2>&1; then
    DSH="$(command -v dsh)"
  elif [ -x "/Applications/DeepSeek Harness.app/Contents/Resources/runtime/cli/bin/dsh" ]; then
    DSH="/Applications/DeepSeek Harness.app/Contents/Resources/runtime/cli/bin/dsh"
  fi
fi

rm -rf "$DST/plugin"
mkdir -p "$DST"
cp -R "$SRC/dsh-word-popup" "$DST/plugin"
echo "bundle copied to: $DST/plugin"

if [ -z "$DSH" ] || [ ! -x "$DSH" ]; then
  echo "dsh CLI not found. It ships inside the app — use the full path or put it on PATH:"
  echo "  DSH=\"/Applications/DeepSeek Harness.app/Contents/Resources/runtime/cli/bin/dsh\""
  echo "  \"\$DSH\" plugin --profile <name> remove dsh-word-popup"
  echo "  \"\$DSH\" plugin --profile <name> add \"$DST/plugin\""
  exit 0
fi

if [ "$#" -gt 0 ]; then
  PROFILES="$*"
else
  PROFILES="$(ls "$HOME/.dsh/profiles" 2>/dev/null || true)"
  [ -n "$PROFILES" ] || PROFILES="desktop"
fi

for profile in $PROFILES; do
  if [ ! -d "$HOME/.dsh/profiles/$profile" ]; then
    echo "profile $profile: not found under ~/.dsh/profiles, skipped"
    continue
  fi
  # `plugin add` only selects a bundle when the package is not installed yet:
  # an existing plain dependency keeps its place and the Plugins page stays
  # empty. Removing first makes the add select the bundle again.
  "$DSH" plugin --profile "$profile" remove dsh-word-popup >/dev/null 2>&1 || true
  if "$DSH" plugin --profile "$profile" add "$DST/plugin" >/dev/null 2>&1; then
    if python3 - "$HOME/.dsh/profiles/$profile/package.json" <<'PY'
import json, sys
bundles = json.load(open(sys.argv[1])).get("dsh", {}).get("profile", {}).get("bundles", [])
sys.exit(0 if "dsh-word-popup" in bundles else 1)
PY
    then
      echo "profile $profile: installed as a bundle (switch is on the Plugins page)"
    else
      echo "profile $profile: package installed but NOT selected as a bundle — check dsh.profile.bundles"
    fi
  else
    echo "profile $profile: install failed"
  fi
done

echo "done. Restart DeepSeek Harness to load the client bundle."
