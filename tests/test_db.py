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
    assert {"schema_migrations", "app_meta", "papers"} <= tables


def test_migration_versions_are_strictly_increasing():
    versions = [m[0] for m in MIGRATIONS]
    assert versions == sorted(set(versions))
