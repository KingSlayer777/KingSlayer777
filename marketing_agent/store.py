"""SQLite storage for posts and attributed orders."""
from __future__ import annotations

import datetime as dt
import json
import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    brand TEXT NOT NULL,
    product_id TEXT NOT NULL,
    product_title TEXT NOT NULL,
    hook TEXT NOT NULL,
    script_json TEXT,
    caption TEXT,
    discount_code TEXT UNIQUE,
    tracked_link TEXT,
    video_path TEXT,
    issues_json TEXT DEFAULT '[]',
    status TEXT NOT NULL DEFAULT 'draft',
    publish_result TEXT,
    created_at TEXT NOT NULL,
    decided_at TEXT
);
CREATE TABLE IF NOT EXISTS orders (
    id TEXT PRIMARY KEY,
    post_id INTEGER REFERENCES posts(id),
    total REAL NOT NULL,
    currency TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""

STATUSES = {"draft", "pending", "approved", "rejected", "published", "failed"}


def _now() -> str:
    return dt.datetime.now(dt.UTC).isoformat(timespec="seconds")


class Store:
    def __init__(self, path: Path):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    def create_post(self, brand: str, product_id: str, product_title: str, hook: str) -> int:
        cur = self.db.execute(
            "INSERT INTO posts (brand, product_id, product_title, hook, created_at) VALUES (?,?,?,?,?)",
            (brand, product_id, product_title, hook, _now()),
        )
        self.db.commit()
        return cur.lastrowid

    def update(self, post_id: int, **fields) -> None:
        if "status" in fields and fields["status"] not in STATUSES:
            raise ValueError(f"Unknown status {fields['status']}")
        for key in ("issues_json",):
            if key in fields and not isinstance(fields[key], str):
                fields[key] = json.dumps(fields[key])
        cols = ", ".join(f"{k} = ?" for k in fields)
        self.db.execute(f"UPDATE posts SET {cols} WHERE id = ?", (*fields.values(), post_id))
        self.db.commit()

    def decide(self, post_id: int, status: str) -> bool:
        """Move a pending post to approved/rejected once. Returns False if already decided."""
        cur = self.db.execute(
            "UPDATE posts SET status = ?, decided_at = ? WHERE id = ? AND status = 'pending'",
            (status, _now(), post_id),
        )
        self.db.commit()
        return cur.rowcount == 1

    def get(self, post_id: int) -> sqlite3.Row | None:
        return self.db.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()

    def by_status(self, status: str, brand: str | None = None) -> list[sqlite3.Row]:
        q, args = "SELECT * FROM posts WHERE status = ?", [status]
        if brand:
            q, args = q + " AND brand = ?", args + [brand]
        return self.db.execute(q + " ORDER BY id", args).fetchall()

    def recent_hooks(self, brand: str, limit: int = 60) -> list[str]:
        rows = self.db.execute("SELECT hook FROM posts WHERE brand = ? ORDER BY id DESC LIMIT ?", (brand, limit))
        return [r["hook"] for r in rows]

    def code_map(self, brand: str) -> dict[str, int]:
        rows = self.db.execute("SELECT id, discount_code FROM posts WHERE brand = ? AND discount_code IS NOT NULL", (brand,))
        return {r["discount_code"].upper(): r["id"] for r in rows}

    def record_order(self, order_id: str, post_id: int | None, total: float, currency: str, created_at: str) -> None:
        self.db.execute(
            "INSERT OR REPLACE INTO orders (id, post_id, total, currency, created_at) VALUES (?,?,?,?,?)",
            (order_id, post_id, total, currency, created_at),
        )
        self.db.commit()

    def revenue_by_post(self, brand: str, since: str) -> list[sqlite3.Row]:
        return self.db.execute(
            """SELECT p.id, p.product_title, p.hook, p.status, COUNT(o.id) AS orders,
                      COALESCE(SUM(o.total), 0) AS revenue, MAX(o.currency) AS currency
               FROM posts p JOIN orders o ON o.post_id = p.id
               WHERE p.brand = ? AND o.created_at >= ?
               GROUP BY p.id ORDER BY revenue DESC""",
            (brand, since),
        ).fetchall()

    def unattributed_revenue(self, since: str) -> tuple[int, float]:
        row = self.db.execute(
            "SELECT COUNT(*) AS n, COALESCE(SUM(total), 0) AS t FROM orders WHERE post_id IS NULL AND created_at >= ?",
            (since,),
        ).fetchone()
        return row["n"], row["t"]
