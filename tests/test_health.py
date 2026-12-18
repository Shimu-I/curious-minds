from fastapi.testclient import TestClient

from backend import __version__
from backend.db import MIGRATIONS
from backend.main import create_app


def test_health_reports_ok_and_creates_database(data_dir):
    with TestClient(create_app()) as client:
        body = client.get("/health").json()
    assert body["app"] == "TWCM"
    assert body["version"] == __version__
    assert body["status"] == "ok"
    assert body["database"] == {"ok": True, "schema_version": MIGRATIONS[-1][0]}
    assert (data_dir / "database" / "twcm.db").exists()


def test_openapi_docs_are_served(data_dir):
    with TestClient(create_app()) as client:
        assert client.get("/docs").status_code == 200
