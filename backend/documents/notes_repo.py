"""Highlights and notes. Each keeps the quoted text and page, so it survives a re-split."""
import sqlite3
from datetime import datetime, timezone


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def get(conn: sqlite3.Connection, note_id: int) -> dict | None:
    row = conn.execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
    return dict(row) if row else None


def list_for_paper(conn: sqlite3.Connection, paper_id: str) -> list[dict]:
    rows = conn.execute(
        "SELECT * FROM notes WHERE paper_id = ? ORDER BY page, id", (paper_id,)
    ).fetchall()
    return [dict(r) for r in rows]


def chunk_of_paper(conn: sqlite3.Connection, paper_id: str, chunk_id: int) -> dict | None:
    row = conn.execute(
        "SELECT id, page, content FROM document_chunks WHERE id = ? AND paper_id = ?",
        (chunk_id, paper_id),
    ).fetchone()
    return dict(row) if row else None


def existing_highlight(conn: sqlite3.Connection, chunk_id: int) -> dict | None:
    row = conn.execute(
        "SELECT * FROM notes WHERE chunk_id = ? AND kind = 'highlight'", (chunk_id,)
    ).fetchone()
    return dict(row) if row else None


def create(
    conn: sqlite3.Connection,
    paper_id: str,
    chunk_id: int | None,
    kind: str,
    page: int,
    quote: str,
    note: str,
) -> dict:
    now = _now()
    cur = conn.execute(
        """
        INSERT INTO notes (paper_id, chunk_id, kind, page, quote, note, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (paper_id, chunk_id, kind, page, quote, note, now, now),
    )
    conn.commit()
    return get(conn, cur.lastrowid)  # type: ignore[return-value]


def update_text(conn: sqlite3.Connection, note_id: int, note: str) -> dict | None:
    conn.execute("UPDATE notes SET note = ?, updated_at = ? WHERE id = ?", (note, _now(), note_id))
    conn.commit()
    return get(conn, note_id)


def delete(conn: sqlite3.Connection, note_id: int) -> bool:
    cur = conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))
    conn.commit()
    return cur.rowcount > 0
