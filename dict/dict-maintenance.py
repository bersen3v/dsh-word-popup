#!/usr/bin/env python3
"""Repair an existing dict.sqlite3 in place — no rebuild, no download.

    python3 dict-maintenance.py [--db path] [--curated-only] [--seed N]

What it does:
  1. adds the `ru_def` / `ru_def_src` columns (Russian explanation + its source)
  2. cleans the `ex` column: junk glosses, archaic long s, over-long quotes
  3. gives inflected forms the lemma's def/ex/ipa (72k rows were empty before)
  4. upserts the curated function-word and tech vocabulary table

`--curated-only` refreshes just the hand-written rows (a second, not a minute).
`--seed N` hands the bulk explanations to `gloss-fill.py` — the server cannot do
it any more, its machine translation is rate-limited.
"""

import argparse
import os
import re
import sqlite3
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dict_quality import CURATED, clean_def, clean_example, curated_gloss  # noqa: E402

HOME = os.path.expanduser("~")
DEFAULT_DB = os.path.join(HOME, "Library/Application Support/dsh-wordpopup/dict.sqlite3")
CURATED_N = 9999


def upsert_curated(db):
    """Hand-written rows: they beat Wiktionary and never carry an empty hint."""
    db.executemany(
        "INSERT INTO dict (word, ru, pos, ipa, lemma, def, ex, n, ru_def, ru_def_src) VALUES (?,?,?,?,?,?,?,?,?,?) "
        "ON CONFLICT(word) DO UPDATE SET ru=excluded.ru, pos=excluded.pos, n=excluded.n, "
        "ru_def=excluded.ru_def, ru_def_src=excluded.ru_def_src",
        [(w, ru, pos, "", "", "", "", CURATED_N, curated_gloss(w, ru, pos), "hint")
         for w, (ru, pos) in CURATED.items()],
    )
    print(f"curated rows: {len(CURATED)}, with a hint: "
          f"{sum(1 for w, (ru, pos) in CURATED.items() if curated_gloss(w, ru, pos))}")


def seed_glosses(limit):
    """Pre-compute `limit` Russian explanations through the bulk filler.

    `gloss-fill.py` is the only tool that writes explanations in bulk: it
    translates the English definitions offline, in batches. Going through the
    server instead was a dead end — the server's own machine translation is
    rate-limited and returns nothing while the quota is closed.
    """
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gloss-fill.py")
    if not os.path.exists(script):
        raise SystemExit("gloss-fill.py not found next to dict-maintenance.py")
    cmd = [sys.executable, script, "--limit", str(limit)]
    print("seeding through:", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=DEFAULT_DB)
    ap.add_argument("--seed", type=int, default=0, help="pre-compute N Russian explanations for frequent words")
    ap.add_argument("--curated-only", action="store_true", help="only refresh the hand-written curated rows")
    args = ap.parse_args()
    path = os.path.expanduser(args.db)
    if not os.path.exists(path):
        raise SystemExit("dictionary not found: " + path)

    db = sqlite3.connect(path)
    db.execute("PRAGMA journal_mode=WAL")

    cols = [r[1] for r in db.execute("PRAGMA table_info(dict)")]
    if "ru_def" not in cols:
        db.execute("ALTER TABLE dict ADD COLUMN ru_def TEXT DEFAULT ''")
        print("added column ru_def")
    if "ru_def_src" not in cols:
        db.execute("ALTER TABLE dict ADD COLUMN ru_def_src TEXT DEFAULT ''")
        print("added column ru_def_src")

    if args.curated_only:
        upsert_curated(db)
        db.commit()
        db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        db.close()
        return

    # 2. examples
    fixed = dropped = 0
    rows = db.execute("SELECT word, ex FROM dict WHERE ex IS NOT NULL AND ex != ''").fetchall()
    for word, ex in rows:
        new = clean_example(ex)
        if new == ex:
            continue
        if new:
            db.execute("UPDATE dict SET ex = ? WHERE word = ?", (new, word))
            fixed += 1
        else:
            db.execute("UPDATE dict SET ex = '' WHERE word = ?", (word,))
            dropped += 1
    print(f"examples: {fixed} cleaned, {dropped} dropped")

    defs = 0
    for word, d in db.execute("SELECT word, def FROM dict WHERE def IS NOT NULL AND def != ''").fetchall():
        new = clean_def(d)
        if new != d:
            db.execute("UPDATE dict SET def = ? WHERE word = ?", (new, word))
            defs += 1
    print(f"definitions: {defs} cleaned")

    # 3. inflected forms inherit the lemma's explanation
    db.execute(
        """
        UPDATE dict SET
            def = COALESCE(NULLIF(def, ''), (SELECT d2.def FROM dict d2 WHERE d2.word = dict.lemma)),
            ex  = COALESCE(NULLIF(ex, ''),  (SELECT d2.ex  FROM dict d2 WHERE d2.word = dict.lemma)),
            ipa = COALESCE(NULLIF(ipa, ''), (SELECT d2.ipa FROM dict d2 WHERE d2.word = dict.lemma))
        WHERE lemma IS NOT NULL AND lemma != ''
          AND (def = '' OR ex = '' OR ipa = '')
          AND EXISTS (SELECT 1 FROM dict d2 WHERE d2.word = dict.lemma AND d2.def != '')
        """
    )
    print("lemma back-fill done")

    # 4. curated words win over Wiktionary noise
    upsert_curated(db)

    # glosses written before the ru_def_src column came from machine translation
    db.execute(
        "UPDATE dict SET ru_def_src = 'mt' "
        "WHERE ru_def != '' AND (ru_def_src IS NULL OR ru_def_src = '') AND n != ?",
        (CURATED_N,),
    )

    if args.seed:
        seed_glosses(args.seed)

    db.commit()
    print("rows with Russian:", db.execute("SELECT COUNT(*) FROM dict WHERE ru != ''").fetchone()[0])
    print("rows with def:", db.execute("SELECT COUNT(*) FROM dict WHERE def != ''").fetchone()[0])
    print("size MB:", os.path.getsize(path) // 1024 // 1024)
    db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    db.close()


if __name__ == "__main__":
    main()
