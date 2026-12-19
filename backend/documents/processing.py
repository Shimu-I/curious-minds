"""Run the parser on a stored paper and save what it finds.

These functions run in the background after an upload, so each one opens its own database
connection and never raises: a failure is written to the paper's processing record instead.
"""
import logging

from backend.config import get_settings
from backend.db import connect
from backend.documents import service, structure_repo
from backend.parsing.pipeline import parse_pdf

log = logging.getLogger("twcm.processing")

FRIENDLY_ERROR = "The paper could not be read. Process it again, or upload a different copy."


def queue(conn, paper_id: str) -> None:
    structure_repo.set_pending(conn, paper_id)


def process_paper(paper_id: str) -> None:
    conn = connect(get_settings().db_path)
    try:
        if not structure_repo.set_processing(conn, paper_id):
            return  # the paper was removed before its turn
        try:
            result = parse_pdf(service.paper_path(paper_id))
        except Exception:
            log.exception("Parsing failed for paper %s", paper_id)
            structure_repo.set_failed(conn, paper_id, FRIENDLY_ERROR)
            return
        structure_repo.save_result(conn, paper_id, result)
    except Exception:
        log.exception("Saving the result failed for paper %s", paper_id)
        try:
            structure_repo.set_failed(conn, paper_id, FRIENDLY_ERROR)
        except Exception:
            log.exception("Could not record the failure for paper %s", paper_id)
    finally:
        conn.close()


def process_many(paper_ids: list[str]) -> None:
    for paper_id in paper_ids:  # one at a time keeps memory and CPU use modest
        process_paper(paper_id)


def recover_interrupted() -> int:
    conn = connect(get_settings().db_path)
    try:
        return structure_repo.recover_interrupted(conn)
    finally:
        conn.close()
