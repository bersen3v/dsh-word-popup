# dsh-word-popup

Hover any English word in a **DeepSeek Harness** chat and read its Russian translation
right there — no copying into a translator, no API tokens. With the optional local
dictionary installed, hovering makes no network call at all; without it, lookups go to an
online translation API.

The plugin is a *bundle*, so it appears on the harness **Plugins** page as **Word popup**
with its own on/off switch.

```
Hover  →  (the|word under the pointer)  →  popup: перевод · IPA · definition · пример
```

## Install

Requires DeepSeek Harness 0.2.x. The `dsh` CLI ships inside the app; `install.sh` finds it,
and uses `PATH` if you have `dsh` there.

```sh
git clone https://github.com/bersen3v/dsh-word-popup.git
cd dsh-word-popup
./install.sh            # every profile in ~/.dsh/profiles
./install.sh desktop    # or one profile only
```

Then restart DeepSeek Harness and open **Plugins → Word popup**. If the row says
*running*, the hover works in any chat.

The script copies the bundle out of the clone into
`~/Library/Application Support/dsh-wordpopup/plugin` and installs it with
`dsh plugin --profile <name> add <dir>`. Keeping the live copy outside the clone means a
`git pull` never breaks a running app.

If you prefer doing it by hand — the CLI ships inside the app, so either put
`/Applications/DeepSeek Harness.app/Contents/Resources/runtime/cli/bin` on your `PATH` or
call it by the full path:

```sh
DSH="/Applications/DeepSeek Harness.app/Contents/Resources/runtime/cli/bin/dsh"
"$DSH" plugin --profile desktop remove dsh-word-popup
"$DSH" plugin --profile desktop add ~/Library/Application\ Support/dsh-wordpopup/plugin
```

Remove first, add second: `plugin add` over an already installed plain dependency keeps
the old dependency and does **not** select the bundle, so the Plugins page stays empty.

## Two lookup paths

| Path | Where the Russian comes from | Speed | Needs |
|---|---|---|---|
| **local dictionary** | SQLite EN→RU database built from Wiktionary + curated rows | instant, works offline | `dict/` (optional) |
| **online fallback** | MyMemory + dictionaryapi.dev | ~300 ms, needs the internet | nothing |

The online fallback is built in, so the plugin is useful right after install. The local
dictionary is the good version: it answers with a translation, an IPA transcription, a
dictionary definition and an example sentence, and it never leaves the machine.

Install it later whenever you want:

```sh
./dict/install-dict.sh    # copies the server, starts it at login
./dict/build-dict.sh      # builds dict.sqlite3 from the Wiktionary extract (~1.5 GB of temp disk, a few minutes)
```

The plugin picks the local dictionary up on the next hover — no restart. The status card
on **Plugins → Word popup** shows which path is live.

macOS only for the dictionary part (it uses a launchd agent and
`~/Library/Application Support`). The plugin itself is platform-neutral.

## What is in the box

```
dsh-word-popup/      the bundle: package.json, cordis.patch.yml, lib/, locale/, icon.svg
install.sh           installs the bundle into your harness profile(s)
dict/                optional local dictionary: server, build tools, launchd agent
```

## How the hover works

The client half finds the word under the pointer with the caret API and paints the
selection with a CSS Custom Highlight, so the chat DOM is never rewritten and React never
notices. Words are cached in `localStorage` forever, which is why a repeated word is
instant even on the online path.

The status card registers into `plugins.detail.section` through `ctx.slots.inject`: the
Plugins page declares its slots only while it is open, so a direct registration at startup
throws.

## Turn it off / remove it

Switch **Word popup** off on the Plugins page and restart the app — the hover stops, the
package stays installed. To remove it completely:

```sh
DSH="/Applications/DeepSeek Harness.app/Contents/Resources/runtime/cli/bin/dsh"
"$DSH" plugin --profile desktop remove dsh-word-popup
launchctl unload ~/Library/LaunchAgents/tech.bersenev.dsh-dict.plist   # only if dict/ is installed
```

## License

MIT.
