from fastapi import APIRouter

from backend.api.deps import Conn

router = APIRouter(tags=["summary"])


@router.get("/summary", summary="Counts for the home page")
def get_summary(conn: Conn):
    """Plain local numbers: how many papers, sections and passages you have, and how you are
    getting on. Nothing leaves this computer."""
    papers = conn.execute("SELECT COUNT(*) FROM papers").fetchone()[0]
    sections = conn.execute("SELECT COUNT(*) FROM paper_sections").fetchone()[0]
    passages = conn.execute("SELECT COUNT(*) FROM document_chunks").fetchone()[0]
    notes = conn.execute("SELECT COUNT(*) FROM notes").fetchone()[0]
    rows = conn.execute("SELECT reading_status, COUNT(*) FROM papers GROUP BY 1").fetchall()
    status = {"unread": 0, "reading": 0, "understood": 0, "revisit": 0}
    status.update({r[0]: r[1] for r in rows})
    return {
        "papers": papers,
        "sections": sections,
        "passages": passages,
        "notes": notes,
        "reading": status,
    }
