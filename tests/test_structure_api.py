"""Processing status, outline, sections and chunks through the API."""
import json

from fastapi.testclient import TestClient

from backend.config import get_settings
from backend.db import connect
from backend.documents import processing, service
from backend.main import create_app


def upload_ready(upload, paper_pdf, tag="alpha") -> str:
    response = upload(paper_pdf(tag), f"{tag}.pdf")
    assert response.status_code == 201, response.text
    return response.json()["id"]


def db_rows(sql, params=()):
    conn = connect(get_settings().db_path)
    try:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]
    finally:
        conn.close()


def test_upload_starts_processing_and_it_finishes(client, upload, paper_pdf):
    response = upload(paper_pdf(), "paper.pdf")
    assert response.json()["processing_status"] == "pending"
    paper_id = response.json()["id"]
    state = client.get(f"/papers/{paper_id}/processing").json()
    assert state["status"] == "done"
    assert state["section_count"] == 6
    assert state["chunk_count"] > 6
    assert state["detected_title"] == "A Study of Curious Readers alpha"
    assert state["parser_version"].startswith("pymupdf-layout")
    assert state["error"] is None and state["warnings"] == []


def test_outline_lists_sections_in_reading_order(client, upload, paper_pdf):
    paper_id = upload_ready(upload, paper_pdf)
    outline = client.get(f"/papers/{paper_id}/outline").json()
    assert outline["status"] == "done"
    assert [s["title"] for s in outline["sections"]] == [
        "Abstract",
        "1 Introduction",
        "1.1 Motivation",
        "2 Method",
        "3 Conclusion",
        "References",
    ]
    assert [s["ordinal"] for s in outline["sections"]] == list(range(6))
    assert all(s["chunk_count"] >= 1 for s in outline["sections"])
    assert outline["sections"][3]["page_start"] == 2


def test_section_returns_its_passages_with_sources(client, upload, paper_pdf):
    paper_id = upload_ready(upload, paper_pdf)
    outline = client.get(f"/papers/{paper_id}/outline").json()["sections"]
    method = next(s for s in outline if s["title"] == "2 Method")
    section = client.get(f"/papers/{paper_id}/sections/{method['id']}").json()
    assert section["title"] == "2 Method"
    assert len(section["chunks"]) == method["chunk_count"]
    first = section["chunks"][0]
    assert first["page"] == 2 and len(first["bbox"]) == 4
    assert "Method alpha." in first["content"]
    assert section["chunks"][-1]["kind"] == "caption"


def test_chunks_can_be_filtered_and_paged(client, upload, paper_pdf):
    paper_id = upload_ready(upload, paper_pdf)
    base = f"/papers/{paper_id}/chunks"
    everything = client.get(base).json()
    assert everything["total"] == len(everything["items"]) > 0
    ordinals = [c["ordinal"] for c in everything["items"]]
    assert ordinals == sorted(ordinals)

    page_two = client.get(base, params={"page": 2}).json()
    assert page_two["total"] > 0
    assert all(c["page"] <= 2 <= c["page_end"] for c in page_two["items"])

    captions = client.get(base, params={"kind": "caption"}).json()
    assert captions["total"] == 1 and captions["items"][0]["content"].startswith("Figure 1")

    refs = client.get(base, params={"kind": "reference"}).json()
    assert refs["total"] == 2

    found = client.get(base, params={"q": "Conclusion alpha"}).json()
    assert found["total"] >= 1
    assert all("Conclusion alpha" in c["content"] for c in found["items"])
    assert client.get(base, params={"q": "100%_nothing"}).json()["total"] == 0

    paged = client.get(base, params={"limit": 2, "offset": 1}).json()
    assert [c["id"] for c in paged["items"]] == [c["id"] for c in everything["items"][1:3]]

    section_id = client.get(f"/papers/{paper_id}/outline").json()["sections"][1]["id"]
    in_section = client.get(base, params={"section_id": section_id}).json()
    assert in_section["total"] > 0
    assert {c["section_id"] for c in in_section["items"]} == {section_id}

    assert client.get(base, params={"kind": "poem"}).status_code == 422
    assert client.get(base, params={"page": 0}).status_code == 422


def test_unknown_ids_give_clear_404s(client, upload, paper_pdf):
    paper_id = upload_ready(upload, paper_pdf)
    other_id = upload_ready(upload, paper_pdf, "beta")
    for path in ("processing", "outline", "chunks"):
        response = client.get(f"/papers/nope/{path}")
        assert response.status_code == 404 and response.json()["detail"]["code"] == "not_found"
    assert client.post("/papers/nope/process").status_code == 404
    section_id = client.get(f"/papers/{other_id}/outline").json()["sections"][0]["id"]
    wrong_paper = client.get(f"/papers/{paper_id}/sections/{section_id}")
    assert wrong_paper.status_code == 404
    assert wrong_paper.json()["detail"]["code"] == "section_not_found"
    assert client.get(f"/papers/{paper_id}/sections/999999").status_code == 404


def test_processing_again_replaces_the_sections(client, upload, paper_pdf):
    paper_id = upload_ready(upload, paper_pdf)
    before = client.get(f"/papers/{paper_id}/outline").json()["sections"]
    response = client.post(f"/papers/{paper_id}/process")
    assert response.status_code == 202
    state = client.get(f"/papers/{paper_id}/processing").json()
    assert state["status"] == "done"
    after = client.get(f"/papers/{paper_id}/outline").json()["sections"]
    assert [s["title"] for s in after] == [s["title"] for s in before]
    assert {s["id"] for s in after}.isdisjoint({s["id"] for s in before})
    assert len(db_rows("SELECT id FROM paper_sections")) == len(after)  # nothing left over


def test_cannot_start_processing_twice_at_once(client, upload, paper_pdf):
    paper_id = upload_ready(upload, paper_pdf)
    for status in ("pending", "processing"):
        conn = connect(get_settings().db_path)
        conn.execute(
            "UPDATE paper_processing SET status = ? WHERE paper_id = ?", (status, paper_id)
        )
        conn.commit()
        conn.close()
        response = client.post(f"/papers/{paper_id}/process")
        assert response.status_code == 409
        assert response.json()["detail"]["code"] == "already_processing"


def test_a_failure_is_recorded_and_can_be_retried(client, upload, paper_pdf, monkeypatch):
    def broken(path):
        raise RuntimeError("boom")

    real_parse = processing.parse_pdf
    monkeypatch.setattr(processing, "parse_pdf", broken)
    paper_id = upload_ready(upload, paper_pdf)
    state = client.get(f"/papers/{paper_id}/processing").json()
    assert state["status"] == "failed"
    assert "could not be read" in state["error"] and "boom" not in state["error"]
    assert client.get(f"/papers/{paper_id}/outline").json()["sections"] == []

    monkeypatch.setattr(processing, "parse_pdf", real_parse)
    assert client.post(f"/papers/{paper_id}/process").status_code == 202
    state = client.get(f"/papers/{paper_id}/processing").json()
    assert state["status"] == "done" and state["error"] is None


def test_scanned_paper_finishes_with_a_warning(client, upload, builder):
    import pymupdf

    b = builder().new_page()
    pixmap = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 100, 100), False)
    pixmap.set_rect(pixmap.irect, (250, 250, 250))
    b.page.insert_image(b.page.rect, pixmap=pixmap)
    paper_id = upload(b.to_bytes(), "scan.pdf").json()["id"]
    state = client.get(f"/papers/{paper_id}/processing").json()
    assert state["status"] == "done" and state["section_count"] == 0
    assert state["warnings"][0]["code"] == "no_text_layer"


def test_papers_from_before_this_feature_are_picked_up_by_process_all(
    client, upload, paper_pdf
):
    first = upload_ready(upload, paper_pdf, "alpha")
    second = upload_ready(upload, paper_pdf, "beta")
    conn = connect(get_settings().db_path)
    conn.execute("DELETE FROM paper_processing WHERE paper_id = ?", (first,))
    conn.commit()
    conn.close()
    assert client.get(f"/papers/{first}/processing").json()["status"] == "not_started"

    result = client.post("/papers/process-all")
    assert result.status_code == 202
    assert result.json() == {"queued": [first], "count": 1}
    assert client.get(f"/papers/{first}/processing").json()["status"] == "done"
    assert client.get(f"/papers/{second}/processing").json()["status"] == "done"
    assert client.post("/papers/process-all").json()["count"] == 0


def test_deleting_a_paper_removes_its_sections_and_chunks(client, upload, paper_pdf):
    paper_id = upload_ready(upload, paper_pdf)
    assert db_rows("SELECT COUNT(*) AS n FROM document_chunks")[0]["n"] > 0
    assert client.delete(f"/papers/{paper_id}").status_code == 204
    for table in ("paper_processing", "paper_sections", "document_chunks"):
        assert db_rows(f"SELECT COUNT(*) AS n FROM {table}")[0]["n"] == 0


def test_deleting_while_processing_leaves_nothing_behind(
    client, upload, paper_pdf, monkeypatch
):
    real_parse = processing.parse_pdf

    def parse_then_delete(path):
        result = real_parse(path)
        conn = connect(get_settings().db_path)
        service.remove(conn, path.stem)  # the reader deletes the paper mid-processing
        conn.close()
        return result

    monkeypatch.setattr(processing, "parse_pdf", parse_then_delete)
    upload_ready(upload, paper_pdf)
    for table in ("papers", "paper_processing", "paper_sections", "document_chunks"):
        assert db_rows(f"SELECT COUNT(*) AS n FROM {table}")[0]["n"] == 0


def test_a_run_interrupted_by_a_restart_is_marked_failed(client, upload, paper_pdf):
    paper_id = upload_ready(upload, paper_pdf)
    conn = connect(get_settings().db_path)
    conn.execute(
        "UPDATE paper_processing SET status = 'processing' WHERE paper_id = ?", (paper_id,)
    )
    conn.commit()
    conn.close()
    with TestClient(create_app()) as restarted:
        state = restarted.get(f"/papers/{paper_id}/processing").json()
        assert state["status"] == "failed"
        assert "interrupted" in state["error"]
        assert restarted.post(f"/papers/{paper_id}/process").status_code == 202
        assert restarted.get(f"/papers/{paper_id}/processing").json()["status"] == "done"


def test_bbox_is_stored_as_four_numbers(client, upload, paper_pdf):
    upload_ready(upload, paper_pdf)
    row = db_rows("SELECT bbox FROM document_chunks LIMIT 1")[0]
    box = json.loads(row["bbox"])
    assert len(box) == 4 and box[0] < box[2] and box[1] < box[3]


def test_process_all_with_force_redoes_finished_papers(client, upload, paper_pdf):
    first = upload_ready(upload, paper_pdf, "alpha")
    second = upload_ready(upload, paper_pdf, "beta")
    assert client.post("/papers/process-all").json()["count"] == 0
    result = client.post("/papers/process-all", params={"force": True}).json()
    assert sorted(result["queued"]) == sorted([first, second])
    for paper_id in (first, second):
        assert client.get(f"/papers/{paper_id}/processing").json()["status"] == "done"
