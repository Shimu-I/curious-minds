from typing import Annotated, Literal

from fastapi import APIRouter, BackgroundTasks, File, Query, Response, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from backend.api.deps import Conn
from backend.documents import pdf, processing, repository, service
from backend.documents.errors import PaperError

router = APIRouter(prefix="/papers", tags=["papers"])

ReadingStatus = Literal["unread", "reading", "understood", "revisit"]


class PaperUpdate(BaseModel):
    """Fields a reader can correct. Send only what changes; send null to clear a DOI or year."""

    title: str | None = Field(default=None, min_length=1, max_length=500)
    authors: str | None = Field(default=None, max_length=1000)
    doi: str | None = None
    year: int | None = Field(default=None, ge=1000, le=2100)
    reading_status: ReadingStatus | None = None


def _get_or_404(conn, paper_id: str) -> dict:
    paper = repository.get(conn, paper_id)
    if paper is None:
        raise PaperError("not_found", "There is no paper with that id.", 404)
    return paper


@router.post("", status_code=201, summary="Upload a paper")
def upload_paper(
    file: Annotated[UploadFile, File(description="A research paper saved as a PDF")],
    conn: Conn,
    background: BackgroundTasks,
):
    """Store the PDF, check it, and record its details. The original file is never modified.
    The paper is then split into sections in the background; follow it with
    GET /papers/{id}/processing."""
    paper = service.ingest(conn, file.file, file.filename)
    processing.queue(conn, paper["id"])
    background.add_task(processing.process_paper, paper["id"])
    return {**paper, "processing_status": "pending"}


@router.get("", summary="List and search papers")
def list_papers(
    conn: Conn,
    q: Annotated[str | None, Query(description="Search title, authors and DOI")] = None,
    reading_status: ReadingStatus | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    items, total = repository.list_papers(conn, q, reading_status, limit, offset)
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.get("/{paper_id}", summary="Get one paper")
def get_paper(paper_id: str, conn: Conn):
    return _get_or_404(conn, paper_id)


@router.patch("/{paper_id}", summary="Correct details or set reading status")
def update_paper(paper_id: str, payload: PaperUpdate, conn: Conn):
    _get_or_404(conn, paper_id)
    changes = payload.model_dump(exclude_unset=True)
    for required in ("title", "authors", "reading_status"):
        if required in changes and changes[required] is None:
            raise PaperError("invalid_field", f"{required} cannot be cleared.", 422)
    if "doi" in changes:
        changes["doi"] = pdf.normalize_doi(changes["doi"])
    return repository.update(conn, paper_id, changes)


@router.delete("/{paper_id}", status_code=204, summary="Remove a paper and its file")
def delete_paper(paper_id: str, conn: Conn):
    if not service.remove(conn, paper_id):
        raise PaperError("not_found", "There is no paper with that id.", 404)
    return Response(status_code=204)


@router.get("/{paper_id}/file", summary="Open the original PDF")
def get_paper_file(paper_id: str, conn: Conn):
    paper = _get_or_404(conn, paper_id)
    path = service.paper_path(paper_id)
    if not path.exists():
        raise PaperError(
            "file_missing", "The PDF for this paper is missing from the data folder.", 404
        )
    return FileResponse(
        path,
        media_type="application/pdf",
        filename=paper["file_name"],
        content_disposition_type="inline",
    )
