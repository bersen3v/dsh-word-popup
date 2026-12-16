#!/usr/bin/env python3
"""Build the local EN→RU dictionary for the hover popup.

Input : a kaikki.org "English" JSONL dump (all English words + translations).
Output: dict.sqlite3 with one row per English word form.

Run once; re-run only when you want a fresher dictionary:

    python3 build-dict.py /path/to/kaikki.org-dictionary-English.jsonl.gz
"""

import gzip
import json
import os
import sqlite3
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dict_quality import CURATED, STRESS, clean_def, clean_example, curated_gloss  # noqa: E402

HOME = os.path.expanduser("~")
OUT = os.path.join(HOME, "Library/Application Support/dsh-wordpopup/dict.sqlite3")

# Wiktionary marks stress with a combining acute accent: "сло́во" -> "слово"
STRESS = re.compile("[̀-ͯ]")


def clean(values):
    seen, out = set(), []
    for v in values:
        v = STRESS.sub("", (v or "").strip())
        if not v or v in seen:
            continue
        seen.add(v)
        out.append(v)
    return out


def russian_translations(entry):
    """Wiktionary keeps translations both at the top level and per sense."""
    found = []

    def take(items):
        for t in items or []:
            if t.get("code") == "ru" or t.get("lang") == "Russian":
                found.append(t.get("word"))

    take(entry.get("translations"))
    for sense in entry.get("senses") or []:
        take(sense.get("translations"))
    return found


def main(src):
    if os.path.exists(OUT):
        os.remove(OUT)
    db = sqlite3.connect(OUT)
    db.execute("PRAGMA journal_mode=OFF")
    db.execute("PRAGMA synchronous=OFF")
    db.execute(
        "CREATE TABLE dict (word TEXT PRIMARY KEY, ru TEXT, pos TEXT, ipa TEXT, lemma TEXT, "
        "def TEXT, ex TEXT, n INTEGER DEFAULT 0, ru_def TEXT DEFAULT '', ru_def_src TEXT DEFAULT '')"
    )

    start = time.time()
    rows = 0
    words = 0

    UPSERT = (
        "INSERT INTO dict (word, ru, pos, ipa, lemma, def, ex, n) VALUES (?,?,?,?,?,?,?,?) "
        "ON CONFLICT(word) DO UPDATE SET ru=excluded.ru, pos=excluded.pos, ipa=excluded.ipa, "
        "lemma=excluded.lemma, def=excluded.def, ex=excluded.ex, n=excluded.n "
        "WHERE excluded.n > dict.n"
    )

    def flush(batch):
        nonlocal rows
        db.executemany(UPSERT, batch)
        rows += len(batch)
        batch.clear()

    batch = []
    with gzip.open(src, "rt", encoding="utf-8") as fh:
        for line in fh:
            words += 1
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            word = (d.get("word") or "").strip().lower()
            if not word or " " in word and len(word) > 40:
                continue

            ru = clean(russian_translations(d))
            if not ru:
                # still keep inflected forms so "checked" can point at "check"
                lemma = None
                for s in d.get("senses") or []:
                    for f in s.get("form_of") or []:
                        lemma = (f.get("word") or "").strip().lower()
                        break
                    if lemma:
                        break
                if lemma:
                    batch.append((word, "", d.get("pos") or "", "", lemma, "", "", 0))
                if len(batch) >= 20000:
                    flush(batch)
                continue

            ipa = ""
            for s in d.get("sounds") or []:
                if s.get("ipa"):
                    ipa = s["ipa"]
                    break

            gloss = ""
            example = ""
            for sense in d.get("senses") or []:
                if not gloss and sense.get("glosses"):
                    gloss = (sense["glosses"][0] or "").strip()
                if not example and sense.get("examples"):
                    example = (sense["examples"][0].get("text") or "").strip()
                if gloss and example:
                    break

            batch.append(
                (word, "; ".join(ru[:4]), d.get("pos") or "", ipa, None,
                 clean_def(gloss), clean_example(example), len(ru))
            )
            if len(batch) >= 20000:
                flush(batch)

            if words % 500000 == 0:
                print(f"  {words:,} lines, {rows:,} rows, {time.time()-start:.0f}s", flush=True)

    if batch:
        flush(batch)

    # resolve lemmas for inflected forms: give them the lemma's translation
    db.execute(
        """
        UPDATE dict SET ru = (SELECT d2.ru FROM dict d2 WHERE d2.word = dict.lemma AND d2.ru != ''),
                        pos = COALESCE(NULLIF(pos, ''), (SELECT d2.pos FROM dict d2 WHERE d2.word = dict.lemma))
        WHERE ru = '' AND lemma IS NOT NULL
          AND EXISTS (SELECT 1 FROM dict d2 WHERE d2.word = dict.lemma AND d2.ru != '')
        """
    )
    # curated function words and tech vocabulary beat Wiktionary noise
    db.executemany(
        "INSERT INTO dict (word, ru, pos, ipa, lemma, def, ex, n, ru_def, ru_def_src) VALUES (?,?,?,?,?,?,?,?,?,?) "
        "ON CONFLICT(word) DO UPDATE SET ru=excluded.ru, pos=excluded.pos, n=excluded.n, "
        "ru_def=excluded.ru_def, ru_def_src=excluded.ru_def_src",
        [(w, ru, pos, "", "", "", "", 9999, curated_gloss(w, ru, pos), "hint")
         for w, (ru, pos) in CURATED.items()],
    )
    db.execute("CREATE INDEX idx_lemma ON dict(lemma)")
    db.commit()
    n = db.execute("SELECT COUNT(*) FROM dict WHERE ru != ''").fetchone()[0]
    db.close()
    print(f"done: {words:,} lines -> {rows:,} rows, {n:,} with Russian, {time.time()-start:.0f}s")
    print("file:", OUT, os.path.getsize(OUT) // 1024 // 1024, "MB")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "/tmp/kaikki-en.jsonl.gz")
