from backend.db import MIGRATIONS, connect, init_db


def test_init_db_is_idempotent(tmp_path):
    db = tmp_path / "database" / "twcm.db"
    first = init_db(db)
    second = init_db(db)
    assert first == second == MIGRATIONS[-1][0]


def test_each_migration_recorded_once(tmp_path):
    db = tmp_path / "twcm.db"
    init_db(db)
    init_db(db)
    conn = connect(db)
    try:
        rows = conn.execute("SELECT version FROM schema_migrations ORDER BY version").fetchall()
        found = conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = {r["name"] for r in found}
    finally:
        conn.close()
    assert [r["version"] for r in rows] == [m[0] for m in MIGRATIONS]
    assert {
        "schema_migrations",
        "app_meta",
        "papers",
        "paper_processing",
        "paper_sections",
        "document_chunks",
        "notes",
    } <= tables


def test_migration_versions_are_strictly_increasing():
    versions = [m[0] for m in MIGRATIONS]
    assert versions == sorted(set(versions))


def test_upgrade_from_schema_2_keeps_existing_papers(tmp_path, monkeypatch):
    import backend.db as db

    path = tmp_path / "twcm.db"
    monkeypatch.setattr(db, "MIGRATIONS", MIGRATIONS[:2])
    assert db.init_db(path) == 2
    conn = connect(path)
    conn.execute(
        "INSERT INTO papers (id, title, file_name, file_hash, file_size, page_count, "
        "created_at, updated_at) VALUES ('p1', 'Old paper', 'a.pdf', 'h', 1, 1, 't', 't')"
    )
    conn.commit()
    conn.close()
    monkeypatch.setattr(db, "MIGRATIONS", MIGRATIONS)
    assert db.init_db(path) == MIGRATIONS[-1][0]
    conn = connect(path)
    try:
        assert conn.execute("SELECT title FROM papers").fetchone()["title"] == "Old paper"
        assert conn.execute("SELECT COUNT(*) AS n FROM paper_processing").fetchone()["n"] == 0
    finally:
        conn.close()
