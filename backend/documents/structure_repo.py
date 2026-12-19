"""Database access for processing status, sections and chunks. Plain SQL."""
import json
import sqlite3
from datetime import datetime, timezone

from backend.parsing.model import ParseResult

ACTIVE = ("pending", "processing")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _escape_like(text: str) -> str:
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _processing_dict(paper_id: str, row: sqlite3.Row | None) -> dict:
    if row is None:
        return {
            "paper_id": paper_id,
            "status": "not_started",
            "error": None,
            "warnings": [],
            "parser_version": None,
            "detected_title": None,
            "section_count": 0,
            "chunk_count": 0,
            "started_at": None,
            "finished_at": None,
            "updated_at": None,
        }
    data = dict(row)
    data["warnings"] = json.loads(data["warnings"])
    return data


def get_processing(conn: sqlite3.Connection, paper_id: str) -> dict:
    row = conn.execute("SELECT * FROM paper_processing WHERE paper_id = ?", (paper_id,)).fetchone()
    return _processing_dict(paper_id, row)


def set_pending(conn: sqlite3.Connection, paper_id: str) -> None:
    """Create or reset the processing row. The old sections stay until the new ones replace them."""
    conn.execute(
        """
        INSERT INTO paper_processing (paper_id, status, updated_at) VALUES (?, 'pending', ?)
        ON CONFLICT (paper_id) DO UPDATE SET
            status = 'pending', error = NULL, warnings = '[]', finished_at = NULL, updated_at = ?
        """,
        (paper_id, _now(), _now()),
    )
    conn.commit()


def set_processing(conn: sqlite3.Connection, paper_id: str) -> bool:
    cur = conn.execute(
        "UPDATE paper_processing SET status = 'processing', started_at = ?, updated_at = ? "
        "WHERE paper_id = ?",
        (_now(), _now(), paper_id),
    )
    conn.commit()
    return cur.rowcount > 0


def set_failed(conn: sqlite3.Connection, paper_id: str, error: str) -> None:
    conn.execute(
        "UPDATE paper_processing SET status = 'failed', error = ?, finished_at = ?, "
        "updated_at = ? WHERE paper_id = ?",
        (error, _now(), _now(), paper_id),
    )
    conn.commit()


def save_result(conn: sqlite3.Connection, paper_id: str, result: ParseResult) -> None:
    """Replace the paper's sections and chunks with the new ones in one transaction."""
    try:
        conn.execute("DELETE FROM paper_sections WHERE paper_id = ?", (paper_id,))
        chunk_ordinal = 0
        chunk_total = 0
        for ordinal, section in enumerate(result.sections):
            cur = conn.execute(
                "INSERT INTO paper_sections (paper_id, ordinal, level, title, page_start, page_end)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                (paper_id, ordinal, section.level, section.title, section.page_start,
                 section.page_end),
            )  # fmt: skip
            for chunk in section.chunks:
                conn.execute(
                    "INSERT INTO document_chunks (paper_id, section_id, ordinal, kind, page, "
                    "page_end, bbox, content, char_count) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (paper_id, cur.lastrowid, chunk_ordinal, chunk.kind, chunk.page,
                     chunk.page_end, json.dumps([round(v, 1) for v in chunk.bbox]),
                     chunk.content, len(chunk.content)),
                )  # fmt: skip
                chunk_ordinal += 1
                chunk_total += 1
        updated = conn.execute(
            """
            UPDATE paper_processing SET status = 'done', error = NULL, warnings = ?,
                parser_version = ?, detected_title = ?, section_count = ?, chunk_count = ?,
                finished_at = ?, updated_at = ?
            WHERE paper_id = ?
            """,
            (json.dumps(result.warnings), result.parser_version, result.title,
             len(result.sections), chunk_total, _now(), _now(), paper_id),
        )  # fmt: skip
        if updated.rowcount == 0:  # the paper was deleted while it was being processed
            conn.rollback()
            return
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def recover_interrupted(conn: sqlite3.Connection) -> int:
    cur = conn.execute(
        "UPDATE paper_processing SET status = 'failed', error = ?, finished_at = ?, "
        "updated_at = ? WHERE status IN ('pending', 'processing')",
        ("Processing was interrupted. Process the paper again to retry.", _now(), _now()),
    )
    conn.commit()
    return cur.rowcount


def ids_needing_processing(conn: sqlite3.Connection, include_done: bool = False) -> list[str]:
    """Papers with no result or a failed one; with include_done, every paper not running now."""
    wanted = "pp.status IN ('done', 'failed')" if include_done else "pp.status = 'failed'"
    rows = conn.execute(
        f"""
        SELECT p.id FROM papers p LEFT JOIN paper_processing pp ON pp.paper_id = p.id
        WHERE pp.paper_id IS NULL OR {wanted}
        ORDER BY p.created_at, p.id
        """
    ).fetchall()
    return [r["id"] for r in rows]


def outline(conn: sqlite3.Connection, paper_id: str) -> list[dict]:
    rows = conn.execute(
        """
        SELECT s.id, s.ordinal, s.level, s.title, s.page_start, s.page_end,
               (SELECT COUNT(*) FROM document_chunks c WHERE c.section_id = s.id) AS chunk_count
        FROM paper_sections s WHERE s.paper_id = ? ORDER BY s.ordinal
        """,
        (paper_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def _chunk_dict(row: sqlite3.Row) -> dict:
    data = dict(row)
    data["bbox"] = json.loads(data["bbox"])
    return data


def get_section(conn: sqlite3.Connection, paper_id: str, section_id: int) -> dict | None:
    row = conn.execute(
        "SELECT id, ordinal, level, title, page_start, page_end FROM paper_sections "
        "WHERE id = ? AND paper_id = ?",
        (section_id, paper_id),
    ).fetchone()
    if row is None:
        return None
    chunks = conn.execute(
        "SELECT id, section_id, ordinal, kind, page, page_end, bbox, content FROM "
        "document_chunks WHERE section_id = ? ORDER BY ordinal",
        (section_id,),
    ).fetchall()
    return {**dict(row), "chunks": [_chunk_dict(c) for c in chunks]}


def list_chunks(
    conn: sqlite3.Connection,
    paper_id: str,
    page: int | None,
    kind: str | None,
    section_id: int | None,
    q: str | None,
    limit: int,
    offset: int,
) -> tuple[list[dict], int]:
    where, params = ["paper_id = ?"], [paper_id]
    if page is not None:
        where.append("page <= ? AND page_end >= ?")
        params += [page, page]
    if kind:
        where.append("kind = ?")
        params.append(kind)
    if section_id is not None:
        where.append("section_id = ?")
        params.append(section_id)
    if q and q.strip():
        where.append("content LIKE ? ESCAPE '\\'")
        params.append(f"%{_escape_like(q.strip())}%")
    clause = " AND ".join(where)
    total = conn.execute(f"SELECT COUNT(*) AS n FROM document_chunks WHERE {clause}", params)
    rows = conn.execute(
        "SELECT id, section_id, ordinal, kind, page, page_end, bbox, content "
        f"FROM document_chunks WHERE {clause} ORDER BY ordinal LIMIT ? OFFSET ?",
        [*params, limit, offset],
    ).fetchall()
    return [_chunk_dict(r) for r in rows], total.fetchone()["n"]
