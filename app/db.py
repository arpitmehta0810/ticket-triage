import os
import sqlite3
from contextlib import contextmanager

DB_PATH = os.getenv("DB_PATH", "triage.db")

SCHEMA = """CREATE TABLE IF NOT EXISTS tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT, ref TEXT, text TEXT, category TEXT, priority TEXT, sentiment TEXT,
    team TEXT, reply TEXT, confidence REAL, source TEXT, needs_review INTEGER, review_reasons TEXT,
    pii_masked TEXT, injection INTEGER, truncated INTEGER, created_at TEXT, due_at TEXT)"""


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init():
    with get_conn() as c:
        c.execute(SCHEMA)


def save(r, ref=None):
    with get_conn() as c:
        cur = c.execute(
            "INSERT INTO tickets (ref,text,category,priority,sentiment,team,reply,confidence,source,needs_review,"
            "review_reasons,pii_masked,injection,truncated,created_at,due_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (ref, r["text"], r["category"], r["priority"], r["sentiment"], r["team"], r["reply"], r["confidence"],
             r["source"], int(r["needs_review"]), r["review_reasons"], r["pii_masked"], int(r["injection"]),
             int(r["truncated"]), r["created_at"], r["due_at"]),
        )
        return cur.lastrowid


def list_tickets(category=None, priority=None, team=None, limit=500):
    where, params = [], []
    for col, val in (("category", category), ("priority", priority), ("team", team)):
        if val:
            where.append(f"{col} = ?")
            params.append(val)
    sql = "SELECT * FROM tickets" + (" WHERE " + " AND ".join(where) if where else "") + " ORDER BY id DESC LIMIT ?"
    with get_conn() as c:
        rows = [dict(r) for r in c.execute(sql, params + [limit])]
    for r in rows:
        r["needs_review"] = bool(r["needs_review"])
        r["injection"] = bool(r["injection"])
    return rows


def _group(c, col):
    return {row[0]: row[1] for row in c.execute(f"SELECT {col}, COUNT(*) FROM tickets GROUP BY {col}")}


def stats():
    with get_conn() as c:
        total = c.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]
        review = c.execute("SELECT COUNT(*) FROM tickets WHERE needs_review = 1").fetchone()[0]
        fallback = c.execute("SELECT COUNT(*) FROM tickets WHERE source = 'fallback'").fetchone()[0]
        return {
            "total": total, "needs_review": review, "fallback": fallback,
            "by_category": _group(c, "category"), "by_priority": _group(c, "priority"),
            "by_team": _group(c, "team"), "by_sentiment": _group(c, "sentiment"),
        }


def clear():
    with get_conn() as c:
        c.execute("DELETE FROM tickets")
