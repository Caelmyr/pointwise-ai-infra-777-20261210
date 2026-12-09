from contextlib import contextmanager
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS batches (
    key TEXT PRIMARY KEY, shift TEXT NOT NULL, clock INTEGER NOT NULL, data TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS batch_clock ON batches(shift,clock,key);
CREATE TABLE IF NOT EXISTS scoresheets (
    version TEXT PRIMARY KEY, digest TEXT NOT NULL, data TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS handoffs (
    seq INTEGER PRIMARY KEY, previous TEXT REFERENCES scoresheets(version),
    version TEXT NOT NULL REFERENCES scoresheets(version)
);
"""


def setup(path):
    db = sqlite3.connect(path, timeout=4)
    try:
        db.execute("PRAGMA journal_mode=WAL")
        db.executescript(SCHEMA)
    finally:
        db.close()


@contextmanager
def connection(path, write=False):
    db = sqlite3.connect(path, isolation_level=None, timeout=4)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    try:
        db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        yield db
        db.commit()
    except BaseException:
        db.rollback()
        raise
    finally:
        db.close()


def current(db):
    state = db.execute(
        "SELECT version FROM handoffs ORDER BY seq DESC LIMIT 1"
    ).fetchone()
    return state["version"] if state else None


def fetch(db, name):
    return db.execute(
        "SELECT digest,data FROM scoresheets WHERE version=?", (name,)
    ).fetchone()
