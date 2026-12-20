import json
import os
import sqlite3
import time
import zipfile

import pytest
from fastapi.testclient import TestClient

import backend.db as dbmod
from backend import safety
from backend.config import get_settings
from backend.db import connect, init_db
from backend.main import create_app


def put_paper(db_path, title="A paper"):
    conn = connect(db_path)
    conn.execute(
        "INSERT INTO papers (id, title, authors, file_name, file_hash, file_size, page_count,"
        " reading_status, created_at, updated_at) VALUES ('p1', ?, '', 'a.pdf', 'h', 1, 1,"
        " 'unread', 'now', 'now')",
        (title,),
    )
    conn.commit()
    conn.close()


def count_papers(db_path):
    conn = sqlite3.connect(db_path)
    try:
        return conn.execute("SELECT COUNT(*) FROM papers").fetchone()[0]
    finally:
        conn.close()


@pytest.fixture()
def db(tmp_path):
    path = tmp_path / "database" / "twcm.db"
    init_db(path)
    return path


def test_integrity_check_passes_and_catches_damage(db, tmp_path):
    assert safety.check_integrity(db)[0] is True
    assert safety.check_integrity(tmp_path / "none.db") == (True, "new")
    bad = tmp_path / "bad.db"
    bad.write_bytes(b"this is not a database" * 200)
    assert safety.check_integrity(bad)[0] is False


def test_integrity_check_catches_quiet_damage_inside_a_readable_file(tmp_path):
    """The file still opens, but a row no longer matches its index."""
    path = tmp_path / "quiet.db"
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, v TEXT)")
    conn.execute("CREATE INDEX i ON t (v)")
    conn.executemany("INSERT INTO t (v) VALUES (?)", [(f"x{n:05d}" * 5,) for n in range(2000)])
    conn.commit()
    conn.close()
    raw = bytearray(path.read_bytes())
    at = raw.find(b"x01000x01000")
    raw[at : at + 6] = b"zzzzzz"
    path.write_bytes(bytes(raw))
    ok, detail = safety.check_integrity(path)
    assert ok is False and "missing from index" in detail


def test_app_refuses_to_start_on_a_damaged_database(data_dir):
    path = get_settings().db_path
    path.parent.mkdir(parents=True)
    path.write_bytes(b"garbage" * 500)
    with pytest.raises(safety.DatabaseDamaged, match="make restore"):
        with TestClient(create_app()):
            pass
    assert path.read_bytes().startswith(b"garbage")  # nothing was touched


def test_backup_is_a_readable_copy_and_old_ones_are_pruned(db, tmp_path):
    put_paper(db)
    backups = tmp_path / "backups"
    first = safety.create_backup(db, backups, "manual")
    assert count_papers(first) == 1
    for _ in range(safety.KEEP + 3):
        safety.create_backup(db, backups, "auto")
    assert len(safety.list_backups(backups)) == safety.KEEP


def test_daily_backup_only_when_there_is_data_and_it_is_due(db, tmp_path):
    backups = tmp_path / "backups"
    assert safety.maybe_daily_backup(db, backups) is None  # nothing worth saving yet
    put_paper(db)
    made = safety.maybe_daily_backup(db, backups)
    assert made is not None and made.name.endswith("-auto.db")
    assert safety.maybe_daily_backup(db, backups) is None  # one a day is enough
    old = time.time() - 26 * 3600
    os.utime(made, (old, old))
    assert safety.maybe_daily_backup(db, backups) is not None


def test_upgrade_makes_a_backup_first_and_keeps_the_data(db, tmp_path, monkeypatch):
    put_paper(db)
    extra = (99, "extra", "CREATE TABLE extra_thing (id INTEGER PRIMARY KEY);")
    monkeypatch.setattr(dbmod, "MIGRATIONS", [*dbmod.MIGRATIONS, extra])
    assert init_db(db) == 99
    names = [b["name"] for b in safety.list_backups(tmp_path / "backups")]
    assert len(names) == 1 and names[0].endswith("-before-upgrade.db")
    assert count_papers(db) == 1


def test_restore_brings_data_back_and_keeps_what_it_replaced(db, tmp_path):
    put_paper(db, "Keep me")
    backups = tmp_path / "backups"
    safety.create_backup(db, backups, "manual")
    conn = connect(db)
    conn.execute("DELETE FROM papers")
    conn.commit()
    conn.close()
    assert count_papers(db) == 0
    safety.restore(db, backups)
    assert count_papers(db) == 1
    assert any(b["name"].endswith("before-restore.db") for b in safety.list_backups(backups))


def test_restore_explains_problems(db, tmp_path):
    backups = tmp_path / "backups"
    with pytest.raises(FileNotFoundError, match="no backups"):
        safety.restore(db, backups)
    safety.create_backup(db, backups, "manual")
    with pytest.raises(FileNotFoundError, match="nope.db"):
        safety.restore(db, backups, "nope.db")
    broken = backups / "twcm-29990101-000000-manual.db"
    broken.write_bytes(b"junk" * 300)
    with pytest.raises(safety.DatabaseDamaged, match="older one"):
        safety.restore(db, backups)


def test_backup_and_export_through_the_api(client, upload, make_pdf):
    paper = upload(make_pdf(body="Export me")).json()
    chunk = client.get(f"/papers/{paper['id']}/chunks").json()["items"][0]
    client.post(f"/papers/{paper['id']}/notes", json={"chunk_id": chunk["id"], "note": "Mine"})

    made = client.post("/backups")
    assert made.status_code == 201
    listed = client.get("/backups").json()
    assert listed["total"] == 1 and listed["items"][0]["name"] == made.json()["name"]
    health = client.get("/health").json()
    assert health["backups"]["count"] == 1 and health["backups"]["latest"]

    res = client.get("/export")
    assert res.status_code == 200 and res.headers["content-type"] == "application/zip"
    path = get_settings().data_dir / "out.zip"
    path.write_bytes(res.content)
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        assert "library.json" in names and "notes.json" in names and "notes.md" in names
        assert any(n.startswith("papers/") and n.endswith(".pdf") for n in names)
        assert json.loads(z.read("library.json"))[0]["id"] == paper["id"]
        assert "Mine" in z.read("notes.md").decode()
