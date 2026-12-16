#!/usr/bin/env python3
"""Local EN→RU dictionary server for the word-popup plugin.

Zero tokens, zero network, ~1–10 ms per lookup. The plugin asks this server first
and only falls back to a public API for words it does not know.

    GET /lookup?w=word        -> {"word": {"ru": "...", "pos": "...", "ipa": "...", "lemma": "...",
                                           "def": "...", "ex": "...", "ru_def": "..."}}
    GET /batch?ws=a,b,c       -> {"a": {...}, "b": {...}}
    GET /gloss?w=word         -> {"word": {"ru_def": "...", "ru_def_src": "gloss|mt|hint"}}
    GET /health               -> {"ok": true, "entries": N, "explained": N, "hints": N}

Run:  python3 dict-server.py [--port 8791] [--db path/to/dict.sqlite3]
"""

import argparse
import json
import os
import sqlite3
import subprocess
import threading
import time
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

HOME = os.path.expanduser("~")
DEFAULT_DB = os.path.join(HOME, "Library/Application Support/dsh-wordpopup/dict.sqlite3")
QUOTA_FILE = os.path.join(HOME, "Library/Application Support/dsh-wordpopup/mt-quota-until")
# free endpoints, in order of preference: Google, then MyMemory
GTX = "https://translate.googleapis.com/translate_a/single?client=gtx&sl=en&tl=ru&dt=t"
MYMEMORY = "https://api.mymemory.translated.net/get?q={}&langpair=en|ru"

DB_PATH = DEFAULT_DB


def load_quota():
    try:
        with open(QUOTA_FILE, "r", encoding="utf-8") as fh:
            return float(fh.read().strip() or 0)
    except (OSError, ValueError):
        return 0.0


def save_quota(until):
    try:
        with open(QUOTA_FILE, "w", encoding="utf-8") as fh:
            fh.write("%.0f" % until)
    except OSError:
        pass


# a refusal survives a restart: if every hover fired a new request after each
# `launchctl kickstart`, the free service would answer 429 forever
QUOTA_UNTIL = load_quota()
LOCK = threading.Lock()
CONN = None
CACHE = {}


def connect():
    global CONN
    if CONN is None:
        CONN = sqlite3.connect(DB_PATH, check_same_thread=False, timeout=10)
        CONN.row_factory = sqlite3.Row
    return CONN


def stems(word):
    out = [word]
    if word.endswith("ies"):
        out.append(word[:-3] + "y")
    if word.endswith("es"):
        out.append(word[:-2])
    if word.endswith("s") and not word.endswith("ss"):
        out.append(word[:-1])
    if word.endswith("ed"):
        out += [word[:-2], word[:-1]]
    if word.endswith("ing"):
        out += [word[:-3], word[:-3] + "e"]
    if word.endswith("ly"):
        out.append(word[:-2])
    seen, res = set(), []
    for s in out:
        if len(s) > 1 and s not in seen:
            seen.add(s)
            res.append(s)
    return res


SINGLE = "SELECT word, ru, pos, ipa, lemma, def, ex, ru_def, ru_def_src FROM dict WHERE word = ?"


def lookup(word):
    word = (word or "").strip().lower().strip("'’-")
    if not word or len(word) > 64 or not word.isascii():
        return {}
    cached = CACHE.get(word)
    # an explanation may have been written to the db after this word was cached
    # (gloss-fill.py runs in the background), so a cached row without one is re-read
    if cached is not None and (cached.get("ru_def") or not cached.get("def", "")):
        return cached

    db = connect()
    with LOCK:
        row = None
        for candidate in stems(word):
            row = db.execute(SINGLE + " AND ru != ''", (candidate,)).fetchone()
            if row:
                break
        if row is None:
            row = db.execute(
                "SELECT word, ru, pos, ipa, lemma, def, ex, ru_def, ru_def_src FROM dict WHERE lemma = ? AND ru != '' LIMIT 1",
                (word,),
            ).fetchone()

        res = {}
        if row:
            res = {
                "ru": row["ru"],
                "pos": row["pos"] or "",
                "ipa": row["ipa"] or "",
                "lemma": row["word"] if row["word"] != word else "",
                "def": row["def"] or "",
                "ex": row["ex"] or "",
                "ru_def": row["ru_def"] or "",
                "ru_def_src": row["ru_def_src"] or "",
            }
            # inflected forms often carry only the translation: borrow the
            # explanation from the lemma row
            base = None
            if (not res["def"] or not res["ex"] or not res["ipa"] or not res["ru_def"]) and row["lemma"]:
                base = db.execute(SINGLE, (row["lemma"],)).fetchone()
                if base:
                    res["def"] = res["def"] or (base["def"] or "")
                    res["ex"] = res["ex"] or (base["ex"] or "")
                    res["ipa"] = res["ipa"] or (base["ipa"] or "")
                    res["ru_def"] = res["ru_def"] or (base["ru_def"] or "")
                    res["ru_def_src"] = res["ru_def_src"] or (base["ru_def_src"] or "")
            if not res["ru_def"]:
                # "checked" has no lemma column, but "check" explains it
                for candidate in stems(word):
                    if candidate == word:
                        continue
                    other = db.execute(SINGLE, (candidate,)).fetchone()
                    if other and other["ru_def"]:
                        res["ru_def"] = other["ru_def"]
                        res["ru_def_src"] = other["ru_def_src"] or ""
                        break

    CACHE[word] = res
    if len(CACHE) > 200000:
        CACHE.clear()
    return res


def mt_google(sentence):
    """One sentence through the free Google endpoint. curl, not urllib: Python's
    TLS fingerprint gets 429 where the same request through curl gets 200."""
    try:
        proc = subprocess.run(
            ["curl", "-s", "-m", "8", "-A", "Mozilla/5.0",
             "--data-urlencode", "q@-", GTX],
            input=sentence.encode("utf-8"), capture_output=True,
        )
        body = proc.stdout.decode("utf-8", "replace")
        if not body.startswith("["):
            return ""
        data = json.loads(body)
        return "".join((seg[0] or "") for seg in (data[0] or [])).strip()
    except (OSError, ValueError):
        return ""


def mt_mymemory(sentence):
    url = MYMEMORY.format(urllib.parse.quote(sentence[:300]))
    try:
        with urllib.request.urlopen(url, timeout=6) as resp:
            data = json.load(resp)
        text = ((data.get("responseData") or {}).get("translatedText") or "").strip()
    except Exception:  # noqa: BLE001
        return ""
    if text.upper().startswith("MYMEMORY WARNING"):
        return ""
    return text


def russian_gloss(word):
    """Short Russian explanation of the word, from a free machine translation.

    Cached in the db forever. The bulk tool `gloss-fill.py` pre-computes these
    for the whole dictionary, so this path only runs for a word it could not
    cover. The free services are rate-limited: after a refusal we stop asking
    for an hour, and the refusal is written to disk so a restart does not
    forget it.
    """
    global QUOTA_UNTIL
    word = (word or "").strip().lower()
    if not word or not word.isascii():
        return ""
    if time.time() < QUOTA_UNTIL:
        return ""
    db = connect()
    with LOCK:
        row = db.execute(SINGLE, (word,)).fetchone()
        if row is None:
            return ""
        if row["ru_def"]:
            return row["ru_def"]
        source = row["def"] or ""
        key = row["lemma"] or word
        if not source and row["lemma"]:
            base = db.execute(SINGLE, (row["lemma"],)).fetchone()
            if base:
                source = base["def"] or ""
                key = base["word"]
                if base["ru_def"]:
                    return base["ru_def"]
    if not source:
        return ""

    sentence = source.split(". ")[0].strip()
    if not sentence.endswith("."):
        sentence += "."
    sentence = sentence[:300]
    text = mt_google(sentence) or mt_mymemory(sentence)
    if not text or text.lower() == sentence.lower():
        QUOTA_UNTIL = time.time() + 3600
        save_quota(QUOTA_UNTIL)
        return ""
    with LOCK:
        try:
            db.execute("UPDATE dict SET ru_def = ?, ru_def_src = 'mt' WHERE word = ?", (text, key))
            db.commit()
        except sqlite3.Error:
            pass
    # the lookup cache must not keep serving the row we just enriched
    for name in {key, word}:
        if name in CACHE:
            CACHE[name]["ru_def"] = text
            CACHE[name]["ru_def_src"] = "mt"
    return text


def gloss_record(word):
    """The Russian line for a word plus where it came from, for /gloss."""
    text = russian_gloss(word)
    if not text:
        return {"ru_def": "", "ru_def_src": ""}
    db = connect()
    key = (word or "").strip().lower()
    src = ""
    with LOCK:
        for candidate in stems(key):
            row = db.execute(SINGLE, (candidate,)).fetchone()
            if row and row["ru_def"] == text:
                src = row["ru_def_src"] or ""
                break
        if not src:
            row = db.execute("SELECT word, ru_def_src FROM dict WHERE ru_def = ? LIMIT 1", (text,)).fetchone()
            src = (row["ru_def_src"] if row else "") or ""
    return {"ru_def": text, "ru_def_src": src or "mt"}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _send(self, payload, code=200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urlparse(self.path)
        query = parse_qs(url.query)

        if url.path == "/health":
            try:
                db = connect()
                with LOCK:
                    n = db.execute("SELECT COUNT(*) FROM dict WHERE ru != ''").fetchone()[0]
                    explained = db.execute(
                        "SELECT COUNT(*) FROM dict WHERE COALESCE(TRIM(ru_def),'')<>''"
                    ).fetchone()[0]
                    hints = db.execute(
                        "SELECT COUNT(*) FROM dict WHERE ru_def_src = 'hint'"
                    ).fetchone()[0]
                self._send({"ok": True, "entries": n, "explained": explained,
                            "hints": hints, "db": DB_PATH})
            except Exception as exc:  # noqa: BLE001
                self._send({"ok": False, "error": str(exc)}, 503)
            return

        if url.path == "/lookup":
            w = (query.get("w") or [""])[0]
            self._send({w: lookup(w)})
            return

        if url.path == "/batch":
            words = (query.get("ws") or [""])[0].split(",")
            self._send({w: lookup(w) for w in words if w})
            return

        if url.path == "/gloss":
            w = (query.get("w") or [""])[0]
            self._send({w: gloss_record(w)})
            return

        self._send({"error": "not found"}, 404)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, *args):
        pass


def main():
    global DB_PATH
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8791)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--db", default=DEFAULT_DB)
    args = ap.parse_args()

    DB_PATH = os.path.expanduser(args.db)
    if not os.path.exists(DB_PATH):
        raise SystemExit(f"dictionary not found: {DB_PATH} (run build-dict.py first)")

    connect()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"dict-server on http://{args.host}:{args.port} db={DB_PATH}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
