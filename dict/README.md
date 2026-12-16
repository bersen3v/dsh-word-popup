# Local dictionary (optional)

The plugin works without this folder — it falls back to an online translation API. This
folder is the fast, offline, zero-token path: a SQLite database with English headwords,
IPA, definitions, examples and Russian translations, plus a tiny HTTP server on
`127.0.0.1:8791` that answers lookups in microseconds.

## Build and install

```sh
./build-dict.sh          # Wiktionary (kaikki.org) -> dict.sqlite3 + curated rows
./install-dict.sh        # copy the server, start it at login (macOS launchd)
curl -s http://127.0.0.1:8791/health
```

`build-dict.sh` downloads a ~1 GB Wiktionary extract into `/tmp/kaikki-en.jsonl.gz` unless
you pass a local path as the first argument. Total time: a few minutes.

Everything lives in `~/Library/Application Support/dsh-wordpopup/`:

| File | What it is |
|---|---|
| `dict.sqlite3` | the database (not in git — 100 MB, generated) |
| `dict-server.py` | the HTTP server: `/health`, `/lookup`, `/gloss` |
| `dict-maintenance.py` | fills `ru_def`, examples and lemmas, keeps curated rows in sync |
| `dict_quality.py`, `gloss-fill.py` | quality report and batch gloss filling |
| `mt-quota-until` | timestamp: online-translation budget exhausted, wait until then |

## Endpoints

```
GET /health              -> {"ok": true, "words": 131000, "db": "..."}
GET /lookup?w=word       -> {"word": {"ru": "...", "ipa": "...", "def": "...", ...}}
GET /gloss?w=word        -> {"word": {"ru_def": "...", "ru_def_src": "mt|curated"}}
```

`/gloss` explains the definition in Russian and caches the result in the database, so the
second request for the same word costs nothing.

## Why build a database instead of calling a translator

- **Instant.** A hover shows the answer before the pointer moves on.
- **Offline.** Flights, outages, no key needed.
- **Free.** No tokens, no quota, no rate limit — the online path is the fallback, not the
  main road.
- **Stable.** The same word always gets the same answer, and the curated rows can be
  corrected by hand.
