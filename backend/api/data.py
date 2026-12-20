import os

from fastapi import APIRouter, BackgroundTasks
from fastapi.responses import FileResponse

from backend import safety
from backend.api.deps import Conn
from backend.config import get_settings
from backend.export import build_export

router = APIRouter(tags=["your data"])


@router.get("/backups", summary="Database backups, newest first")
def backups():
    items = safety.list_backups(get_settings().backups_dir)
    return {"items": items, "total": len(items)}


@router.post("/backups", status_code=201, summary="Back up the database now")
def make_backup():
    settings = get_settings()
    path = safety.create_backup(settings.db_path, settings.backups_dir, "manual")
    return {"name": path.name, "size": path.stat().st_size}


@router.get("/export", summary="Download everything as one zip")
def export_everything(conn: Conn, background: BackgroundTasks):
    """PDFs, library details, highlights and notes as plain files."""
    path = build_export(conn)
    background.add_task(os.unlink, path)
    return FileResponse(path, media_type="application/zip", filename="twcm-export.zip")
