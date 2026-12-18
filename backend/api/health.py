from fastapi import APIRouter

from backend import __version__
from backend.config import get_settings
from backend.db import connect, schema_version

router = APIRouter()


@router.get("/health")
def health() -> dict:
    """Report that the API is up and the local database is readable."""
    settings = get_settings()
    try:
        conn = connect(settings.db_path)
        try:
            version = schema_version(conn)
        finally:
            conn.close()
        database = {"ok": True, "schema_version": version}
    except Exception as exc:  # report, never crash the health check
        database = {"ok": False, "error": str(exc)}
    return {
        "app": "TWCM",
        "version": __version__,
        "status": "ok" if database["ok"] else "degraded",
        "database": database,
    }
