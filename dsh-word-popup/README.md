# dsh-word-popup

Hover any English word in DeepSeek Harness → a Russian translation, an IPA
transcription, a definition and an example, right under the pointer.

It is a **bundle**, so it appears on the harness *Plugins* page as **Word popup** with its
own on/off switch.

Two lookup paths, in this order:

| Path | Answer comes from | Needs |
|---|---|---|
| local dictionary | SQLite EN→RU database built from Wiktionary + curated rows | the optional `dict/` setup |
| online fallback | MyMemory and dictionaryapi.dev | the internet |

The online fallback is built in, so the plugin answers on the first hover after install.
The local dictionary is the fast, offline, zero-token path — see the
[dictionary folder](https://github.com/bersen3v/dsh-word-popup/tree/main/dict).

## Install

From the repository root, one command:

```sh
./install.sh              # every profile in ~/.dsh/profiles
./install.sh desktop      # or one profile only
```

The script copies this package out of the clone into the harness data directory
(`~/Library/Application Support/dsh-wordpopup/plugin` on macOS) and installs it with
`dsh plugin --profile <name> add <dir>`. Keeping the live copy outside the clone means a
`git pull` never leaves a profile pointing at a half-updated package.

Doing it by hand, with the CLI that ships inside the app (`dsh` is usually **not** on your
`PATH`, so set it once):

```sh
DSH="/Applications/DeepSeek Harness.app/Contents/Resources/runtime/cli/bin/dsh"
"$DSH" plugin --profile desktop remove dsh-word-popup
"$DSH" plugin --profile desktop add "$HOME/Library/Application Support/dsh-wordpopup/plugin"
```

Remove first, add second: `plugin add` over an already installed plain dependency keeps the
old dependency and does **not** select the bundle, so the Plugins page stays empty.

Restart the harness afterwards — the desktop profile applies patches only at startup.

## What it registers

- the hover engine (caret API + CSS Custom Highlight, the page is never rewritten);
- a `plugins.detail.section` card on this bundle's page in *Plugins*, showing which lookup
  path is live. The registration waits for the slot through `ctx.slots.inject`: the Plugins
  page declares its slots only while it is open, so a direct registration at startup throws.
