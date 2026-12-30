"""Local stage checkpoints. Never persist request headers, cookies or frame pixels."""
import hashlib
import json
import logging
from functools import wraps
import sqlite3
import time
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / ".runtime"


def digest(*items):
    return hashlib.sha256(json.dumps(items, sort_keys=True, default=str).encode()).hexdigest()


def connect():
    ROOT.mkdir(exist_ok=True, mode=0o700)
    db = sqlite3.connect(ROOT / "studio.sqlite", timeout=10)
    db.execute("CREATE TABLE IF NOT EXISTS stages (stage TEXT, id TEXT, data TEXT, updated INTEGER, PRIMARY KEY(stage,id))")
    return db


def optional_cache(fn):
    @wraps(fn)
    def safe(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except (OSError, sqlite3.Error, json.JSONDecodeError) as exc:
            logging.getLogger(__name__).warning("Cache unavailable: %s",type(exc).__name__)
            return None
    return safe


@optional_cache
def read(stage, key):
    with closing(connect()) as db:
        row = db.execute("SELECT data FROM stages WHERE stage=? AND id=? AND updated>?",
                         (stage, key, time.time()-7*86400)).fetchone()
        return json.loads(row[0]) if row else None


@optional_cache
def save(stage, key, value):
    with closing(connect()) as db, db:
        db.execute("DELETE FROM stages WHERE updated<?", (time.time()-7*86400,))
        db.execute("INSERT OR REPLACE INTO stages VALUES(?,?,?,?)",
                   (stage, key, json.dumps(value, ensure_ascii=False), int(time.time())))


def fingerprint(path):
    # Stable across a repeat upload with a new generated filename.
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(2**20):
            h.update(block)
    return h.hexdigest()
