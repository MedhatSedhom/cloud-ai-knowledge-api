"""SQLite persistence layer for documents and query logs."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager

SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    tags TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS query_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question TEXT NOT NULL,
    top_score REAL NOT NULL,
    latency_ms REAL NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


class Database:
    def __init__(self, path: str) -> None:
        self.path = path
        with self.connect() as conn:
            conn.executescript(SCHEMA)

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def add_document(self, title: str, content: str, tags: list[str]) -> int:
        with self.connect() as conn:
            cur = conn.execute(
                "INSERT INTO documents (title, content, tags) VALUES (?, ?, ?)",
                (title, content, ",".join(tags)),
            )
            return int(cur.lastrowid)

    def list_documents(self) -> list[dict]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT id, title, content, tags, created_at FROM documents ORDER BY id"
            ).fetchall()
        return [_row_to_doc(r) for r in rows]

    def get_document(self, doc_id: int) -> dict | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT id, title, content, tags, created_at FROM documents WHERE id = ?",
                (doc_id,),
            ).fetchone()
        return _row_to_doc(row) if row else None

    def delete_document(self, doc_id: int) -> bool:
        with self.connect() as conn:
            cur = conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
            return cur.rowcount > 0

    def count_documents(self) -> int:
        with self.connect() as conn:
            return conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]

    def log_query(self, question: str, top_score: float, latency_ms: float) -> None:
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO query_log (question, top_score, latency_ms) VALUES (?, ?, ?)",
                (question, top_score, latency_ms),
            )

    def query_stats(self) -> dict:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT COUNT(*) AS n, COALESCE(AVG(latency_ms), 0) AS avg_ms, "
                "COALESCE(AVG(top_score), 0) AS avg_score FROM query_log"
            ).fetchone()
        return {
            "queries_total": row["n"],
            "avg_latency_ms": round(row["avg_ms"], 2),
            "avg_top_score": round(row["avg_score"], 3),
        }


def _row_to_doc(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "title": row["title"],
        "content": row["content"],
        "tags": [t for t in row["tags"].split(",") if t],
        "created_at": row["created_at"],
    }
