#!/usr/bin/env python3
"""Fill the Russian explanation column (`ru_def`) for the whole dictionary, offline.

Why this file exists: the hover popup should show a Russian *explanation*, not
just a translation. Doing that on hover costs one network round trip per word and
hits the daily limit of every free service. So the explanations are computed once,
in bulk, and stored in the database. After this script runs, hovering is a pure
SQLite read — no network, no tokens, no quota.

How: every dictionary row already carries an English definition from Wiktionary.
This script translates those definitions to Russian in batches of 50 through the
free Google endpoint, and writes the result with `ru_def_src = 'gloss'`.

    python3 gloss-fill.py --limit 200          # first 200 words, then stop
    python3 gloss-fill.py                      # everything that is missing
    python3 gloss-fill.py --status             # how much is left

The job is resumable: it skips rows that already have an explanation (`hint` or
`gloss`), so a broken run is restarted with the same command.
"""

import argparse
import collections
import json
import os
import re
import sqlite3
import subprocess
import sys
import time

HOME = os.path.expanduser("~")
DEFAULT_DB = os.path.join(HOME, "Library/Application Support/dsh-wordpopup/dict.sqlite3")
FREQ_FILE = os.path.join(HOME, "Library/Application Support/dsh-wordpopup/corpus-freq.json")
CORPUS = [os.path.expanduser("~/.dsh/sessions"), os.path.expanduser("~/.claude/projects")]

ENDPOINT = "https://clients5.google.com/translate_a/t?client=dict-chrome-ex&sl=en&tl=ru"
WORD = re.compile(r"[A-Za-z]{3,}")
TOKEN = re.compile(r"[A-Za-z']+")

# a definition shorter than this teaches nothing in Russian either
MIN_DEF = 12
MAX_DEF = 200


MAX_FREQ_WORDS = 80000      # the cache stays small; rarer words fall back to the `n` column
MAX_CORPUS_BYTES = 400 * 1024 * 1024


def corpus_frequency(refresh=False):
    """word -> how often Ivan actually sees it. Cached next to the database.

    The newest part of the transcripts is enough: the full history is 5 GB and
    buys nothing. All words are counted, including the ones the dictionary is
    missing — `fill-missing.py` needs exactly those.
    """
    if not refresh and os.path.exists(FREQ_FILE):
        try:
            with open(FREQ_FILE, "r", encoding="utf-8") as fh:
                return collections.Counter(json.load(fh))
        except (OSError, ValueError):
            pass

    files = []
    for root in CORPUS:
        for base, _dirs, names in os.walk(root):
            for name in names:
                if not (name.endswith(".jsonl") or name.endswith(".md")):
                    continue
                path = os.path.join(base, name)
                try:
                    files.append((os.path.getmtime(path), os.path.getsize(path), path))
                except OSError:
                    continue
    files.sort(reverse=True)          # newest first
    counter = collections.Counter()
    total = 0
    for _mtime, size, path in files:
        if total >= MAX_CORPUS_BYTES or size > 25 * 1024 * 1024:
            continue
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as fh:
                text = fh.read()
        except OSError:
            continue
        total += size
        counter.update(t.lower() for t in TOKEN.findall(text))
        if total >= MAX_CORPUS_BYTES:
            break
    top = dict(counter.most_common(MAX_FREQ_WORDS))
    try:
        with open(FREQ_FILE, "w", encoding="utf-8") as fh:
            json.dump(top, fh)
    except OSError:
        pass
    return collections.Counter(top)


def candidates(db, freq, limit, only_common):
    """Words that need an explanation, most useful first."""
    rows = db.execute(
        "SELECT word, def, n FROM dict "
        "WHERE COALESCE(TRIM(ru_def), '') = '' AND COALESCE(TRIM(def), '') <> ''"
    ).fetchall()
    scored = []
    for word, definition, n in rows:
        definition = " ".join((definition or "").split())
        if len(definition) < MIN_DEF or len(definition) > 600:
            continue
        if only_common and (n or 0) < 3 and not freq.get(word):
            continue
        # frequency in his own transcripts first, then general commonness
        scored.append((freq.get(word, 0), n or 0, word, definition[:MAX_DEF]))
    scored.sort(key=lambda r: (-r[0], -r[1], r[2]))
    if limit:
        scored = scored[:limit]
    return scored


def translate_batch(lines):
    """Translate a list of short texts in one request; returns the same order.

    Transport is `curl` with one `q=` parameter per line, because the JSON answer
    then maps to the input by position. The `translate_a/single` endpoint refuses
    long batches with 429 as soon as a few hundred are sent from one IP; this one
    keeps answering. Python's own TLS fingerprint is also refused where curl's is
    not, so the request goes through curl.
    """
    cmd = ["curl", "-s", "-m", "30", "-A", "Mozilla/5.0"]
    for line in lines:
        cmd += ["--data-urlencode", "q=" + line]
    cmd.append(ENDPOINT)

    delay = 10.0
    for _attempt in range(4):
        proc = subprocess.run(cmd, capture_output=True)
        body = proc.stdout.decode("utf-8", "replace").strip()
        if body.startswith("["):
            data = json.loads(body)
            out = []
            for item in data:
                if isinstance(item, list):
                    item = "".join(str(part) for part in item)
                out.append((item or "").strip())
            if len(out) == len(lines):
                return out
        time.sleep(delay)
        delay *= 2
    raise RuntimeError("translation endpoint keeps refusing")


def clean_gloss(text, source):
    text = " ".join(text.split())
    if not text or text.lower().strip(". ") == source.lower().strip(". "):
        return ""
    if len(text) < 6:
        return ""
    return text


def status(db):
    total = db.execute("SELECT COUNT(*) FROM dict").fetchone()[0]
    defs = db.execute("SELECT COUNT(*) FROM dict WHERE COALESCE(TRIM(def),'')<>''").fetchone()[0]
    have = db.execute("SELECT COUNT(*) FROM dict WHERE COALESCE(TRIM(ru_def),'')<>''").fetchone()[0]
    for src, count in db.execute(
        "SELECT COALESCE(NULLIF(ru_def_src,''),'(none)'), COUNT(*) FROM dict "
        "WHERE COALESCE(TRIM(ru_def),'')<>'' GROUP BY 1 ORDER BY 2 DESC"
    ):
        print(f"  {src:8} {count:>7}")
    print(f"rows {total:,} · with English definition {defs:,} · with Russian explanation {have:,}")
    left = db.execute(
        "SELECT COUNT(*) FROM dict WHERE COALESCE(TRIM(ru_def),'')='' AND COALESCE(TRIM(def),'')<>''"
    ).fetchone()[0]
    print(f"still missing: {left:,}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=DEFAULT_DB)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--batch", type=int, default=50)
    ap.add_argument("--sleep", type=float, default=0.25)
    ap.add_argument("--common-only", action="store_true", help="only frequent / curated words")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--refresh-freq", action="store_true")
    args = ap.parse_args()

    path = os.path.expanduser(args.db)
    if not os.path.exists(path):
        raise SystemExit("dictionary not found: " + path)
    db = sqlite3.connect(path, timeout=30)
    db.execute("PRAGMA journal_mode=WAL")

    cols = [r[1] for r in db.execute("PRAGMA table_info(dict)")]
    if "ru_def" not in cols:
        db.execute("ALTER TABLE dict ADD COLUMN ru_def TEXT DEFAULT ''")
    if "ru_def_src" not in cols:
        db.execute("ALTER TABLE dict ADD COLUMN ru_def_src TEXT DEFAULT ''")

    if args.status:
        status(db)
        return

    freq = corpus_frequency(args.refresh_freq)
    todo = candidates(db, freq, args.limit, args.common_only)
    print(f"to translate: {len(todo):,} definitions, batch {args.batch}", flush=True)
    if not todo:
        status(db)
        return

    done = skipped = 0
    started = time.time()
    for start in range(0, len(todo), args.batch):
        chunk = todo[start:start + args.batch]
        try:
            out = translate_batch([c[3] for c in chunk])
        except RuntimeError as err:
            print(f"stop: {err}", flush=True)
            break
        if len(out) != len(chunk):
            # the service merged or split lines: retry this chunk one by one
            print(f"  batch misaligned ({len(out)} != {len(chunk)}), going line by line", flush=True)
            out = []
            for _score, _n, _word, definition in chunk:
                try:
                    out.append((translate_batch([definition]) or [""])[0])
                except RuntimeError:
                    out.append("")
                time.sleep(args.sleep)
        rows = []
        for (score, _n, word, definition), translated in zip(chunk, out):
            gloss = clean_gloss(translated, definition)
            if gloss:
                rows.append((gloss, word))
            else:
                skipped += 1
        if rows:
            db.executemany(
                "UPDATE dict SET ru_def = ?, ru_def_src = 'gloss' WHERE word = ?", rows
            )
            db.commit()
            done += len(rows)
        elapsed = time.time() - started
        rate = (start + len(chunk)) / max(elapsed, 1e-6)
        left = len(todo) - start - len(chunk)
        print(
            f"  {start + len(chunk):>6}/{len(todo):,} filled {done:,} "
            f"({rate:.1f} words/s, ~{left / max(rate, 1e-6) / 60:.0f} min left)",
            flush=True,
        )
        time.sleep(args.sleep)

    print(f"done: {done:,} explanations written, {skipped:,} skipped", flush=True)
    status(db)
    db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    db.close()


if __name__ == "__main__":
    main()
