import pytest
from fastapi.testclient import TestClient

import backend.main as main


@pytest.fixture()
def built_site(tmp_path, monkeypatch, data_dir):
    """A tiny stand-in for frontend/dist, so the test does not need Node."""
    site = tmp_path / "dist"
    (site / "assets").mkdir(parents=True)
    (site / "index.html").write_text("<!doctype html><title>TWCM home</title>")
    (site / "assets" / "app.js").write_text("console.log(1)")
    monkeypatch.setattr(main, "FRONTEND_DIR", site)
    with TestClient(main.create_app()) as c:
        yield c


def test_home_page_is_served_at_root(built_site):
    res = built_site.get("/")
    assert res.status_code == 200
    assert "TWCM home" in res.text
    assert built_site.get("/assets/app.js").status_code == 200


def test_api_routes_still_win_over_the_site(built_site):
    assert built_site.get("/health").json()["status"] == "ok"
    assert built_site.get("/papers").json()["total"] == 0
    assert built_site.get("/docs").status_code == 200
    assert built_site.get("/summary").status_code == 200


def test_missing_page_is_a_plain_404(built_site):
    assert built_site.get("/nothing-here").status_code == 404


def test_friendly_note_when_site_not_built(tmp_path, monkeypatch, data_dir):
    monkeypatch.setattr(main, "FRONTEND_DIR", tmp_path / "missing")
    with TestClient(main.create_app()) as c:
        res = c.get("/")
        assert res.status_code == 200
        assert "make web" in res.text
        assert c.get("/health").status_code == 200


def test_summary_counts_real_data(client, upload, make_pdf):
    empty = client.get("/summary").json()
    assert empty == {
        "papers": 0,
        "sections": 0,
        "passages": 0,
        "notes": 0,
        "reading": {"unread": 0, "reading": 0, "understood": 0, "revisit": 0},
    }
    paper = upload(make_pdf(body="Summary test")).json()
    client.patch(f"/papers/{paper['id']}", json={"reading_status": "understood"})
    after = client.get("/summary").json()
    assert after["papers"] == 1
    assert after["reading"]["understood"] == 1
    assert after["sections"] >= 1
    assert after["passages"] >= 1
