"""Database access for papers. Plain SQL, no ORM."""
import sqlite3
from datetime import datetime, timezone

READING_STATUSES = ("unread", "reading", "understood", "revisit")
EDITABLE_FIELDS = {"title", "authors", "doi", "year", "reading_status"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _escape_like(text: str) -> str:
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def insert(conn: sqlite3.Connection, paper: dict) -> None:
    now = _now()
    conn.execute(
        """
        INSERT INTO papers (id, title, authors, doi, year, file_name, file_hash,
                            file_size, page_count, reading_status, created_at, updated_at)
        VALUES (:id, :title, :authors, :doi, :year, :file_name, :file_hash,
                :file_size, :page_count, 'unread', :now, :now)
        """,
        {**paper, "year": paper.get("year"), "now": now},
    )
    conn.commit()


def get(conn: sqlite3.Connection, paper_id: str) -> dict | None:
    row = conn.execute("SELECT * FROM papers WHERE id = ?", (paper_id,)).fetchone()
    return dict(row) if row else None


def find_by_hash(conn: sqlite3.Connection, file_hash: str) -> dict | None:
    row = conn.execute("SELECT * FROM papers WHERE file_hash = ?", (file_hash,)).fetchone()
    return dict(row) if row else None


def find_by_doi(conn: sqlite3.Connection, doi: str, exclude_id: str | None = None) -> list[dict]:
    rows = conn.execute(
        "SELECT * FROM papers WHERE doi = ? AND id != ?", (doi, exclude_id or "")
    ).fetchall()
    return [dict(r) for r in rows]


def list_papers(
    conn: sqlite3.Connection,
    q: str | None = None,
    reading_status: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[dict], int]:
    where, params = [], []
    if q and q.strip():
        like = f"%{_escape_like(q.strip())}%"
        where.append(
            "(title LIKE ? ESCAPE '\\' OR authors LIKE ? ESCAPE '\\' OR doi LIKE ? ESCAPE '\\')"
        )
        params += [like, like, like]
    if reading_status:
        where.append("reading_status = ?")
        params.append(reading_status)
    clause = f"WHERE {' AND '.join(where)}" if where else ""
    total = conn.execute(f"SELECT COUNT(*) AS n FROM papers {clause}", params).fetchone()["n"]
    rows = conn.execute(
        f"SELECT * FROM papers {clause} ORDER BY created_at DESC, id LIMIT ? OFFSET ?",
        [*params, limit, offset],
    ).fetchall()
    return [dict(r) for r in rows], total


def update(conn: sqlite3.Connection, paper_id: str, changes: dict) -> dict | None:
    changes = {k: v for k, v in changes.items() if k in EDITABLE_FIELDS}
    if changes:
        assignments = ", ".join(f"{field} = :{field}" for field in changes)
        conn.execute(
            f"UPDATE papers SET {assignments}, updated_at = :now WHERE id = :id",
            {**changes, "now": _now(), "id": paper_id},
        )
        conn.commit()
    return get(conn, paper_id)


def delete(conn: sqlite3.Connection, paper_id: str) -> bool:
    cursor = conn.execute("DELETE FROM papers WHERE id = ?", (paper_id,))
    conn.commit()
    return cursor.rowcount > 0
