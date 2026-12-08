"""SQLite storage and filtering for crawled notices."""

from __future__ import annotations

import sqlite3
from pathlib import Path


DATA_DIR = Path(__file__).parent / "data"
DB_PATH = DATA_DIR / "notices.sqlite3"


def _connect() -> sqlite3.Connection:
    DATA_DIR.mkdir(exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db() -> None:
    with _connect() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS notices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                url TEXT NOT NULL UNIQUE,
                published_at TEXT,
                category TEXT NOT NULL,
                first_seen_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )


def save_notices(notices: list[dict]) -> int:
    if not notices:
        return 0
    with _connect() as connection:
        before = connection.total_changes
        connection.executemany(
            """
            INSERT INTO notices (title, url, published_at, category)
            VALUES (:title, :url, :published_at, :category)
            ON CONFLICT(url) DO UPDATE SET
                title = excluded.title,
                published_at = COALESCE(excluded.published_at, notices.published_at),
                category = excluded.category
            """,
            notices,
        )
        return connection.total_changes - before


def stats() -> tuple[int, str | None, list[str]]:
    with _connect() as connection:
        total = connection.execute("SELECT COUNT(*) FROM notices").fetchone()[0]
        latest_date = connection.execute(
            "SELECT MAX(published_at) FROM notices"
        ).fetchone()[0]
        categories = [
            row[0]
            for row in connection.execute(
                "SELECT DISTINCT category FROM notices ORDER BY category"
            ).fetchall()
        ]
    return total, latest_date, categories


def list_notices(
    keyword: str = "", category: str | None = None, since: str | None = None
) -> list[dict]:
    clauses = []
    params: list[str] = []
    if keyword.strip():
        clauses.append("title LIKE ?")
        params.append(f"%{keyword.strip()}%")
    if category:
        clauses.append("category = ?")
        params.append(category)
    if since:
        clauses.append("(published_at >= ? OR published_at IS NULL)")
        params.append(since)
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    with _connect() as connection:
        rows = connection.execute(
            f"""
            SELECT title, url, published_at, category
            FROM notices {where_sql}
            ORDER BY published_at DESC, first_seen_at DESC
            LIMIT 300
            """,
            params,
        ).fetchall()
    return [dict(row) for row in rows]
