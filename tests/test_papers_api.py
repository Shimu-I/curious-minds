import hashlib


def part_files(data_dir):
    return list((data_dir / "papers").glob(".incoming-*"))


def error_code(response):
    return response.json()["detail"]["code"]


# ---- upload: success ----------------------------------------------------------------


def test_upload_stores_file_and_metadata(upload, make_pdf, data_dir):
    content = make_pdf(body="See 10.1234/twcm.test.1 for details.")
    response = upload(content, "my paper.pdf")
    assert response.status_code == 201
    paper = response.json()
    assert paper["title"] == "A Small Study of Curious Readers"
    assert paper["doi"] == "10.1234/twcm.test.1"
    assert paper["page_count"] == 2
    assert paper["file_name"] == "my paper.pdf"
    assert paper["file_size"] == len(content)
    assert paper["file_hash"] == hashlib.sha256(content).hexdigest()
    assert paper["reading_status"] == "unread"
    assert paper["warnings"] == []
    stored = data_dir / "papers" / f"{paper['id']}.pdf"
    assert stored.read_bytes() == content  # the original is kept byte for byte


def test_uploaded_name_cannot_escape_the_papers_folder(upload, make_pdf, data_dir):
    paper = upload(make_pdf(), "../../evil.pdf").json()
    assert paper["file_name"] == "evil.pdf"
    assert not (data_dir.parent / "evil.pdf").exists()
    assert (data_dir / "papers" / f"{paper['id']}.pdf").exists()


# ---- upload: rejections -------------------------------------------------------------


def test_text_file_renamed_to_pdf_is_rejected(upload, data_dir):
    response = upload(b"just some notes, not a pdf", "notes.pdf")
    assert response.status_code == 422
    assert error_code(response) == "not_a_pdf"
    assert part_files(data_dir) == []


def test_damaged_pdf_is_rejected(upload, data_dir):
    response = upload(b"%PDF-1.7\n garbage garbage garbage", "broken.pdf")
    assert response.status_code == 422
    assert error_code(response) == "invalid_pdf"
    assert part_files(data_dir) == []
    assert list((data_dir / "papers").glob("*.pdf")) == []


def test_password_protected_pdf_is_rejected(upload, make_pdf):
    response = upload(make_pdf(password="secret"), "locked.pdf")
    assert response.status_code == 422
    assert error_code(response) == "encrypted_pdf"


def test_empty_file_is_rejected(upload):
    response = upload(b"", "empty.pdf")
    assert response.status_code == 422
    assert error_code(response) == "empty_file"


def test_oversized_file_is_rejected_and_cleaned_up(upload, data_dir, monkeypatch):
    monkeypatch.setenv("TWCM_MAX_UPLOAD_MB", "1")
    response = upload(b"%PDF-1.7\n" + b"0" * (1024 * 1024 + 10), "big.pdf")
    assert response.status_code == 413
    assert error_code(response) == "file_too_large"
    assert part_files(data_dir) == []


def test_missing_file_field_is_a_validation_error(client):
    assert client.post("/papers").status_code == 422


# ---- duplicates ---------------------------------------------------------------------


def test_same_file_twice_is_a_duplicate(upload, make_pdf, data_dir):
    content = make_pdf()
    first = upload(content, "a.pdf").json()
    second = upload(content, "renamed-copy.pdf")
    assert second.status_code == 409
    assert error_code(second) == "duplicate_file"
    assert second.json()["detail"]["existing_paper_id"] == first["id"]
    assert len(list((data_dir / "papers").glob("*.pdf"))) == 1


def test_same_doi_in_a_different_file_is_allowed_with_a_warning(upload, make_pdf):
    first = upload(make_pdf(body="doi 10.9999/shared.1 version one"), "v1.pdf").json()
    second = upload(make_pdf(body="doi 10.9999/shared.1 version two"), "v2.pdf")
    assert second.status_code == 201
    warning = second.json()["warnings"][0]
    assert warning["code"] == "same_doi"
    assert warning["paper_id"] == first["id"]


def test_deleting_lets_the_same_file_be_uploaded_again(upload, make_pdf, client):
    content = make_pdf()
    paper_id = upload(content).json()["id"]
    assert client.delete(f"/papers/{paper_id}").status_code == 204
    assert upload(content).status_code == 201


# ---- library: list, search, read, edit, delete ---------------------------------------


def test_list_search_filter_and_paging(upload, make_pdf, client):
    first = make_pdf(title="Transformers Explained", body="one", author="Vaswani")
    a = upload(first, "a.pdf").json()
    upload(make_pdf(title="Graph Networks", body="two", author="Scarselli"), "b.pdf")
    upload(make_pdf(title="Quantum 100% Pure_Text", body="three"), "c.pdf")

    everything = client.get("/papers").json()
    assert everything["total"] == 3 and len(everything["items"]) == 3

    by_title = client.get("/papers", params={"q": "transformers"}).json()
    assert [p["id"] for p in by_title["items"]] == [a["id"]]
    by_author = client.get("/papers", params={"q": "scarselli"}).json()
    assert by_author["total"] == 1

    # % and _ are searched literally, not as wildcards
    assert client.get("/papers", params={"q": "100%"}).json()["total"] == 1
    assert client.get("/papers", params={"q": "%"}).json()["total"] == 1
    assert client.get("/papers", params={"q": "Pure_Text"}).json()["total"] == 1

    client.patch(f"/papers/{a['id']}", json={"reading_status": "reading"})
    reading = client.get("/papers", params={"reading_status": "reading"}).json()
    assert [p["id"] for p in reading["items"]] == [a["id"]]

    page = client.get("/papers", params={"limit": 2, "offset": 2}).json()
    assert page["total"] == 3 and len(page["items"]) == 1


def test_get_one_and_missing(upload, make_pdf, client):
    paper = upload(make_pdf()).json()
    assert client.get(f"/papers/{paper['id']}").json()["title"] == paper["title"]
    missing = client.get("/papers/nope")
    assert missing.status_code == 404
    assert error_code(missing) == "not_found"


def test_patch_corrects_details_and_normalizes_doi(upload, make_pdf, client):
    paper = upload(make_pdf()).json()
    response = client.patch(
        f"/papers/{paper['id']}",
        json={
            "title": "Better Title",
            "authors": "A. Reader",
            "year": 2017,
            "doi": "https://doi.org/10.5555/ABC",
            "reading_status": "understood",
        },
    )
    body = response.json()
    assert response.status_code == 200
    assert body["title"] == "Better Title" and body["year"] == 2017
    assert body["doi"] == "10.5555/abc"
    assert body["reading_status"] == "understood"
    assert body["updated_at"] >= paper["updated_at"]


def test_patch_null_clears_doi_but_not_title(upload, make_pdf, client):
    paper = upload(make_pdf(body="ref 10.1111/clear.me")).json()
    assert paper["doi"] == "10.1111/clear.me"
    assert client.patch(f"/papers/{paper['id']}", json={"doi": None}).json()["doi"] is None
    refused = client.patch(f"/papers/{paper['id']}", json={"title": None})
    assert refused.status_code == 422


def test_patch_rejects_bad_values(upload, make_pdf, client):
    paper = upload(make_pdf()).json()
    url = f"/papers/{paper['id']}"
    assert client.patch(url, json={"reading_status": "finished"}).status_code == 422
    assert client.patch(url, json={"year": 12}).status_code == 422
    assert client.patch(url, json={"title": ""}).status_code == 422
    assert client.patch("/papers/nope", json={"title": "x"}).status_code == 404


def test_delete_removes_row_and_file(upload, make_pdf, client, data_dir):
    paper = upload(make_pdf()).json()
    stored = data_dir / "papers" / f"{paper['id']}.pdf"
    assert stored.exists()
    assert client.delete(f"/papers/{paper['id']}").status_code == 204
    assert not stored.exists()
    assert client.get(f"/papers/{paper['id']}").status_code == 404
    assert client.delete(f"/papers/{paper['id']}").status_code == 404


def test_original_pdf_can_be_opened(upload, make_pdf, client):
    content = make_pdf()
    paper = upload(content, "original name.pdf").json()
    response = client.get(f"/papers/{paper['id']}/file")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.headers["content-disposition"].startswith("inline")
    assert response.content == content


def test_missing_file_on_disk_is_reported(upload, make_pdf, client, data_dir):
    paper = upload(make_pdf()).json()
    (data_dir / "papers" / f"{paper['id']}.pdf").unlink()
    response = client.get(f"/papers/{paper['id']}/file")
    assert response.status_code == 404
    assert error_code(response) == "file_missing"
