import pytest


@pytest.fixture()
def paper(upload, make_pdf):
    return upload(make_pdf(body="Notes test body")).json()


def first_chunk(client, paper_id):
    return client.get(f"/papers/{paper_id}/chunks").json()["items"][0]


def test_note_on_a_passage_keeps_quote_and_page(client, paper):
    chunk = first_chunk(client, paper["id"])
    res = client.post(
        f"/papers/{paper['id']}/notes",
        json={"kind": "note", "chunk_id": chunk["id"], "note": "  Check this claim  "},
    )
    assert res.status_code == 201
    note = res.json()
    assert note["note"] == "Check this claim"
    assert note["quote"] == chunk["content"][:2000]
    assert note["page"] == chunk["page"]
    listed = client.get(f"/papers/{paper['id']}/notes").json()
    assert listed["total"] == 1 and listed["items"][0]["id"] == note["id"]


def test_highlighting_twice_returns_the_same_highlight(client, paper):
    chunk = first_chunk(client, paper["id"])
    body = {"kind": "highlight", "chunk_id": chunk["id"]}
    one = client.post(f"/papers/{paper['id']}/notes", json=body)
    two = client.post(f"/papers/{paper['id']}/notes", json=body)
    assert one.status_code == 201 and two.status_code == 200
    assert one.json()["id"] == two.json()["id"]
    assert client.get(f"/papers/{paper['id']}/notes").json()["total"] == 1


def test_edit_and_delete(client, paper):
    chunk = first_chunk(client, paper["id"])
    note = client.post(
        f"/papers/{paper['id']}/notes", json={"chunk_id": chunk["id"], "note": "first"}
    ).json()
    edited = client.patch(f"/notes/{note['id']}", json={"note": "second"})
    assert edited.status_code == 200 and edited.json()["note"] == "second"
    assert client.delete(f"/notes/{note['id']}").status_code == 204
    assert client.delete(f"/notes/{note['id']}").status_code == 404
    assert client.get(f"/papers/{paper['id']}/notes").json()["total"] == 0


def test_highlights_have_no_text_to_edit(client, paper):
    chunk = first_chunk(client, paper["id"])
    hl = client.post(
        f"/papers/{paper['id']}/notes", json={"kind": "highlight", "chunk_id": chunk["id"]}
    ).json()
    res = client.patch(f"/notes/{hl['id']}", json={"note": "x"})
    assert res.status_code == 422 and res.json()["detail"]["code"] == "not_a_note"


def test_rejects_empty_and_unknown_things(client, paper):
    pid = paper["id"]
    chunk = first_chunk(client, pid)
    empty = client.post(f"/papers/{pid}/notes", json={"chunk_id": chunk["id"], "note": "   "})
    assert empty.status_code == 422
    assert client.post(f"/papers/{pid}/notes", json={"note": "x"}).status_code == 422
    other = client.post(f"/papers/{pid}/notes", json={"chunk_id": 99999, "note": "x"})
    assert other.status_code == 404
    assert client.get("/papers/nope/notes").status_code == 404
    assert client.patch("/notes/999", json={"note": "x"}).status_code == 404


def test_free_text_note_needs_page_and_quote(client, paper):
    res = client.post(
        f"/papers/{paper['id']}/notes",
        json={"page": 2, "quote": "a sentence I selected", "note": "why?"},
    )
    assert res.status_code == 201 and res.json()["chunk_id"] is None


def test_notes_survive_a_resplit_and_go_with_the_paper(client, paper):
    pid = paper["id"]
    chunk = first_chunk(client, pid)
    body = {"chunk_id": chunk["id"], "note": "keep"}
    note = client.post(f"/papers/{pid}/notes", json=body).json()
    assert client.post(f"/papers/{pid}/process").status_code == 202
    after = client.get(f"/papers/{pid}/notes").json()["items"]
    assert after[0]["id"] == note["id"] and after[0]["quote"] == note["quote"]
    assert after[0]["chunk_id"] is None  # the passage was rebuilt; the quote stays
    assert client.get("/summary").json()["notes"] == 1
    client.delete(f"/papers/{pid}")
    assert client.get("/summary").json()["notes"] == 0
