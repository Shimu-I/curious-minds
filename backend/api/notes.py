from typing import Annotated, Literal

from fastapi import APIRouter, Response
from pydantic import BaseModel, Field

from backend.api.deps import Conn
from backend.documents import notes_repo, repository
from backend.documents.errors import PaperError

router = APIRouter(tags=["notes"])


class NoteCreate(BaseModel):
    kind: Literal["highlight", "note"] = "note"
    chunk_id: int | None = Field(default=None, description="The passage this belongs to")
    page: int | None = Field(default=None, ge=1, description="Needed when there is no passage")
    quote: str | None = Field(default=None, max_length=2000, description="Needed when no passage")
    note: Annotated[str, Field(max_length=5000)] = ""


class NoteUpdate(BaseModel):
    note: Annotated[str, Field(max_length=5000)]


def _require_paper(conn, paper_id: str) -> None:
    if repository.get(conn, paper_id) is None:
        raise PaperError("not_found", "There is no paper with that id.", 404)


@router.get("/papers/{paper_id}/notes", summary="Highlights and notes on a paper")
def list_notes(paper_id: str, conn: Conn):
    _require_paper(conn, paper_id)
    items = notes_repo.list_for_paper(conn, paper_id)
    return {"items": items, "total": len(items)}


@router.post("/papers/{paper_id}/notes", status_code=201, summary="Add a highlight or note")
def add_note(paper_id: str, payload: NoteCreate, conn: Conn, response: Response):
    """Attach to a passage with chunk_id, or give page and quote for any other text.
    Highlighting a passage twice returns the existing highlight."""
    _require_paper(conn, paper_id)
    page, quote = payload.page, (payload.quote or "").strip()
    if payload.chunk_id is not None:
        chunk = notes_repo.chunk_of_paper(conn, paper_id, payload.chunk_id)
        if chunk is None:
            raise PaperError("passage_not_found", "That passage is not in this paper.", 404)
        page, quote = chunk["page"], chunk["content"][:2000]
        if payload.kind == "highlight":
            found = notes_repo.existing_highlight(conn, payload.chunk_id)
            if found:
                response.status_code = 200
                return found
    if page is None or not quote:
        raise PaperError(
            "missing_quote", "Give a passage, or both the page and the quoted text.", 422
        )
    if payload.kind == "note" and not payload.note.strip():
        raise PaperError("empty_note", "Write something in the note first.", 422)
    note = payload.note.strip() if payload.kind == "note" else ""
    return notes_repo.create(conn, paper_id, payload.chunk_id, payload.kind, page, quote, note)


@router.patch("/notes/{note_id}", summary="Edit the text of a note")
def edit_note(note_id: int, payload: NoteUpdate, conn: Conn):
    existing = notes_repo.get(conn, note_id)
    if existing is None:
        raise PaperError("note_not_found", "There is no note with that id.", 404)
    if existing["kind"] != "note":
        raise PaperError("not_a_note", "A highlight has no text to edit.", 422)
    if not payload.note.strip():
        raise PaperError("empty_note", "Write something in the note first.", 422)
    return notes_repo.update_text(conn, note_id, payload.note.strip())


@router.delete("/notes/{note_id}", status_code=204, summary="Remove a highlight or note")
def remove_note(note_id: int, conn: Conn):
    if not notes_repo.delete(conn, note_id):
        raise PaperError("note_not_found", "There is no note with that id.", 404)
    return Response(status_code=204)
