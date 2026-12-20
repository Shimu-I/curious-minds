"""Keeping the database safe for years: integrity check, backups, restore.

Backups use SQLite's own online backup, so they are consistent even while the app is running.
Only the database is copied here (small and fast). The PDFs never change once stored, and the
full export (backend/export.py) includes them.
"""
import shutil
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

KEEP = 14  # newest backups kept
DAILY = timedelta(hours=24)


class DatabaseDamaged(RuntimeError):
    pass


def _stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")


def check_integrity(db_path: Path) -> tuple[bool, str]:
    """Return (ok, detail). A missing file is fine: it is created on first start."""
    if not db_path.exists():
        return True, "new"
    try:
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        try:
            row = conn.execute("PRAGMA integrity_check").fetchone()
        finally:
            conn.close()
    except sqlite3.DatabaseError as exc:
        return False, str(exc)
    detail = row[0] if row else "no answer"
    return detail == "ok", detail


def require_healthy(db_path: Path) -> None:
    ok, detail = check_integrity(db_path)
    if not ok:
        raise DatabaseDamaged(
            f"The database file looks damaged ({detail}). Nothing was changed. "
            "Restore the newest backup with: make restore"
        )


def backups_dir_for(db_path: Path) -> Path:
    return db_path.parent.parent / "backups"


def _newest_first(backups_dir: Path) -> list[Path]:
    files = backups_dir.glob("twcm-*.db")
    return sorted(files, key=lambda f: (f.stat().st_mtime_ns, f.name), reverse=True)


def list_backups(backups_dir: Path) -> list[dict]:
    if not backups_dir.is_dir():
        return []
    files = _newest_first(backups_dir)
    return [
        {
            "name": f.name,
            "size": f.stat().st_size,
            "created": datetime.fromtimestamp(f.stat().st_mtime, timezone.utc).isoformat(
                timespec="seconds"
            ),
        }
        for f in files
    ]


def create_backup(db_path: Path, backups_dir: Path, reason: str = "manual") -> Path:
    backups_dir.mkdir(parents=True, exist_ok=True)
    dest = backups_dir / f"twcm-{_stamp()}-{reason}.db"
    n = 1
    while dest.exists():  # two backups in the same second
        dest = backups_dir / f"twcm-{_stamp()}-{reason}-{n}.db"
        n += 1
    temp = dest.with_suffix(".part")
    source = sqlite3.connect(db_path)
    target = sqlite3.connect(temp)
    try:
        source.backup(target)
    finally:
        target.close()
        source.close()
    temp.rename(dest)
    prune(backups_dir)
    return dest


def prune(backups_dir: Path, keep: int = KEEP) -> None:
    for old in _newest_first(backups_dir)[keep:]:
        old.unlink(missing_ok=True)


def has_data(db_path: Path) -> bool:
    if not db_path.exists():
        return False
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        row = conn.execute("SELECT COUNT(*) FROM papers").fetchone()
        return bool(row and row[0])
    except sqlite3.DatabaseError:
        return False  # no papers table yet
    finally:
        conn.close()


def latest_backup_time(backups_dir: Path) -> datetime | None:
    found = list_backups(backups_dir)
    return datetime.fromisoformat(found[0]["created"]) if found else None


def maybe_daily_backup(db_path: Path, backups_dir: Path) -> Path | None:
    """Back up when there is something worth saving and the last backup is over a day old."""
    if not has_data(db_path):
        return None
    last = latest_backup_time(backups_dir)
    if last is not None and datetime.now(timezone.utc) - last < DAILY:
        return None
    return create_backup(db_path, backups_dir, "auto")


def restore(db_path: Path, backups_dir: Path, name: str | None = None) -> Path:
    """Put a backup in place of the live database. Stop the app first.
    The database being replaced is kept as a backup too, so a restore can be undone."""
    found = list_backups(backups_dir)
    if not found:
        raise FileNotFoundError("There are no backups to restore.")
    chosen = backups_dir / (name or found[0]["name"])
    if not chosen.is_file():
        raise FileNotFoundError(f"There is no backup called {chosen.name}.")
    ok, detail = check_integrity(chosen)
    if not ok:
        raise DatabaseDamaged(f"That backup is damaged too ({detail}). Try an older one.")
    if db_path.exists():
        shutil.copy2(db_path, backups_dir / f"twcm-{_stamp()}-before-restore.db")
        prune(backups_dir, keep=KEEP + 5)
    for extra in ("-wal", "-shm"):
        Path(str(db_path) + extra).unlink(missing_ok=True)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(chosen, db_path)
    return chosen
