"""SQLite access and migrations.

Migrations are an ordered list. Each one runs once and is recorded in
schema_migrations, so running init_db() repeatedly is safe. Later updates add
their tables by appending to MIGRATIONS, never by editing an earlier entry.
"""
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from backend import safety

MIGRATIONS = [
    (
        1,
        "baseline",
        """
        CREATE TABLE IF NOT EXISTS app_meta (
            key   TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        """,
    ),
    (
        2,
        "papers",
        """
        CREATE TABLE papers (
            id             TEXT PRIMARY KEY,
            title          TEXT NOT NULL,
            authors        TEXT NOT NULL DEFAULT '',
            doi            TEXT,
            year           INTEGER,
            file_name      TEXT NOT NULL,
            file_hash      TEXT NOT NULL UNIQUE,
            file_size      INTEGER NOT NULL,
            page_count     INTEGER NOT NULL,
            reading_status TEXT NOT NULL DEFAULT 'unread'
                CHECK (reading_status IN ('unread', 'reading', 'understood', 'revisit')),
            created_at     TEXT NOT NULL,
            updated_at     TEXT NOT NULL
        );
        CREATE INDEX idx_papers_doi ON papers (doi);
        CREATE INDEX idx_papers_created ON papers (created_at);
        """,
    ),
    (
        3,
        "dissection",
        """
        CREATE TABLE paper_processing (
            paper_id       TEXT PRIMARY KEY REFERENCES papers (id) ON DELETE CASCADE,
            status         TEXT NOT NULL
                CHECK (status IN ('pending', 'processing', 'done', 'failed')),
            error          TEXT,
            warnings       TEXT NOT NULL DEFAULT '[]',
            parser_version TEXT,
            detected_title TEXT,
            section_count  INTEGER NOT NULL DEFAULT 0,
            chunk_count    INTEGER NOT NULL DEFAULT 0,
            started_at     TEXT,
            finished_at    TEXT,
            updated_at     TEXT NOT NULL
        );
        CREATE TABLE paper_sections (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            paper_id   TEXT NOT NULL REFERENCES papers (id) ON DELETE CASCADE,
            ordinal    INTEGER NOT NULL,
            level      INTEGER NOT NULL,
            title      TEXT NOT NULL,
            page_start INTEGER NOT NULL,
            page_end   INTEGER NOT NULL,
            UNIQUE (paper_id, ordinal)
        );
        CREATE TABLE document_chunks (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            paper_id   TEXT NOT NULL REFERENCES papers (id) ON DELETE CASCADE,
            section_id INTEGER NOT NULL REFERENCES paper_sections (id) ON DELETE CASCADE,
            ordinal    INTEGER NOT NULL,
            kind       TEXT NOT NULL CHECK (kind IN ('paragraph', 'caption', 'reference')),
            page       INTEGER NOT NULL,
            page_end   INTEGER NOT NULL,
            bbox       TEXT NOT NULL,
            content    TEXT NOT NULL,
            char_count INTEGER NOT NULL,
            UNIQUE (paper_id, ordinal)
        );
        CREATE INDEX idx_chunks_section ON document_chunks (section_id);
        CREATE INDEX idx_chunks_page ON document_chunks (paper_id, page);
        """,
    ),
    (
        4,
        "notes",
        """
        CREATE TABLE notes (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            paper_id   TEXT NOT NULL REFERENCES papers (id) ON DELETE CASCADE,
            chunk_id   INTEGER REFERENCES document_chunks (id) ON DELETE SET NULL,
            kind       TEXT NOT NULL CHECK (kind IN ('highlight', 'note')),
            page       INTEGER NOT NULL,
            quote      TEXT NOT NULL,
            note       TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE INDEX idx_notes_paper ON notes (paper_id, page);
        CREATE UNIQUE INDEX idx_one_highlight_per_passage
            ON notes (chunk_id) WHERE kind = 'highlight' AND chunk_id IS NOT NULL;
        """,
    ),
]


def connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 5000")  # wait briefly instead of failing on a lock
    return conn


def init_db(db_path: Path) -> int:
    """Apply pending migrations and return the current schema version."""
    safety.require_healthy(db_path)
    conn = connect(db_path)
    try:
        conn.execute("PRAGMA journal_mode = WAL")  # readers keep working during background writes
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version    INTEGER PRIMARY KEY,
                name       TEXT NOT NULL,
                applied_at TEXT NOT NULL
            )
            """
        )
        done = {row["version"] for row in conn.execute("SELECT version FROM schema_migrations")}
        pending = [m for m in MIGRATIONS if m[0] not in done]
        if pending and done and safety.has_data(db_path):
            # keep a copy before changing the structure of a database that holds your reading
            safety.create_backup(db_path, safety.backups_dir_for(db_path), "before-upgrade")
        for version, name, sql in pending:
            conn.executescript(sql)
            conn.execute(
                "INSERT INTO schema_migrations (version, name, applied_at) VALUES (?, ?, ?)",
                (version, name, datetime.now(timezone.utc).isoformat(timespec="seconds")),
            )
            conn.commit()
        return schema_version(conn)
    finally:
        conn.close()


def schema_version(conn: sqlite3.Connection) -> int:
    row = conn.execute("SELECT MAX(version) AS v FROM schema_migrations").fetchone()
    return int(row["v"] or 0)
