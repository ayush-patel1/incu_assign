import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

from fastapi import HTTPException


@contextmanager
def database(path, write=False):
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA foreign_keys=ON")
        with db:
            if write:
                db.execute("BEGIN IMMEDIATE")
            yield db
    finally:
        db.close()


def now():
    return datetime.now(timezone.utc).isoformat()


def event_by_id(db, eid):
    row = db.execute("SELECT * FROM events WHERE id=? AND deleted=0", (eid,)).fetchone()
    if not row:
        raise HTTPException(404, "Event not found")
    return dict(row)


def public_event(row):
    return {k: v for k, v in dict(row).items() if k not in ("deleted", "cents")} | {
        "price": row["cents"] / 100
    }
