from typing import Annotated, Literal

from fastapi import APIRouter, BackgroundTasks, Query

from backend.api.deps import Conn
from backend.documents import processing, repository, structure_repo
from backend.documents.errors import PaperError

router = APIRouter(prefix="/papers", tags=["structure"])

ChunkKind = Literal["paragraph", "caption", "reference"]


def _require_paper(conn, paper_id: str) -> None:
    if repository.get(conn, paper_id) is None:
        raise PaperError("not_found", "There is no paper with that id.", 404)


@router.post("/process-all", status_code=202, summary="Process every paper that has not been")
def process_all(
    conn: Conn,
    background: BackgroundTasks,
    force: Annotated[
        bool, Query(description="Also redo finished papers, for example after a parser upgrade")
    ] = False,
):
    """Queue papers that were never processed (for example uploaded before this feature
    existed) and papers whose last run failed. They run one after another."""
    ids = structure_repo.ids_needing_processing(conn, include_done=force)
    for paper_id in ids:
        processing.queue(conn, paper_id)
    if ids:
        background.add_task(processing.process_many, ids)
    return {"queued": ids, "count": len(ids)}


@router.get("/{paper_id}/processing", summary="Is the paper split into sections yet?")
def get_processing(paper_id: str, conn: Conn):
    _require_paper(conn, paper_id)
    return structure_repo.get_processing(conn, paper_id)


@router.post("/{paper_id}/process", status_code=202, summary="Split the paper into sections")
def process(paper_id: str, conn: Conn, background: BackgroundTasks):
    """Run again at any time, for example after a parser improvement. The new sections replace
    the old ones."""
    _require_paper(conn, paper_id)
    current = structure_repo.get_processing(conn, paper_id)
    if current["status"] in structure_repo.ACTIVE:
        raise PaperError(
            "already_processing", "This paper is already being processed.", 409
        )
    processing.queue(conn, paper_id)
    background.add_task(processing.process_paper, paper_id)
    return structure_repo.get_processing(conn, paper_id)


@router.get("/{paper_id}/outline", summary="Sections of the paper, in reading order")
def get_outline(paper_id: str, conn: Conn):
    _require_paper(conn, paper_id)
    state = structure_repo.get_processing(conn, paper_id)
    return {
        "paper_id": paper_id,
        "status": state["status"],
        "warnings": state["warnings"],
        "sections": structure_repo.outline(conn, paper_id),
    }


@router.get("/{paper_id}/sections/{section_id}", summary="One section with its passages")
def get_section(paper_id: str, section_id: int, conn: Conn):
    _require_paper(conn, paper_id)
    section = structure_repo.get_section(conn, paper_id, section_id)
    if section is None:
        raise PaperError("section_not_found", "There is no section with that id.", 404)
    return section


@router.get("/{paper_id}/chunks", summary="Passages, each linked to its page and position")
def list_chunks(
    paper_id: str,
    conn: Conn,
    page: Annotated[int | None, Query(ge=1, description="Passages that touch this page")] = None,
    kind: ChunkKind | None = None,
    section_id: int | None = None,
    q: Annotated[str | None, Query(description="Words to find in the passage text")] = None,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    _require_paper(conn, paper_id)
    items, total = structure_repo.list_chunks(
        conn, paper_id, page, kind, section_id, q, limit, offset
    )
    return {"items": items, "total": total, "limit": limit, "offset": offset}
