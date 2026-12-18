"""Ingest an uploaded PDF: store safely, validate, detect duplicates, record metadata."""
import hashlib
import os
import sqlite3
import uuid
from pathlib import Path
from typing import BinaryIO

from backend.config import get_settings
from backend.documents import pdf, repository
from backend.documents.errors import PaperError

CHUNK = 1024 * 1024


def paper_path(paper_id: str) -> Path:
    """Papers are stored under their id, never under the uploaded file name."""
    return get_settings().papers_dir / f"{paper_id}.pdf"


def _clean_name(raw: str | None) -> str:
    name = Path((raw or "").replace("\\", "/")).name.strip()
    return name[:255] or "paper.pdf"


def _stream_to_disk(source: BinaryIO, target: Path, limit: int) -> tuple[str, int]:
    digest = hashlib.sha256()
    size = 0
    with open(target, "wb") as out:
        while chunk := source.read(CHUNK):
            size += len(chunk)
            if size > limit:
                mb = limit // (1024 * 1024)
                raise PaperError(
                    "file_too_large",
                    f"This file is larger than the {mb} MB limit. "
                    "Raise it with the TWCM_MAX_UPLOAD_MB setting if you need to.",
                    413,
                )
            digest.update(chunk)
            out.write(chunk)
    return digest.hexdigest(), size


def ingest(conn: sqlite3.Connection, source: BinaryIO, file_name: str | None) -> dict:
    settings = get_settings()
    settings.papers_dir.mkdir(parents=True, exist_ok=True)
    display_name = _clean_name(file_name)
    temp = settings.papers_dir / f".incoming-{uuid.uuid4().hex}.part"
    final: Path | None = None
    try:
        file_hash, size = _stream_to_disk(source, temp, settings.max_upload_bytes)
        if size == 0:
            raise PaperError("empty_file", "The uploaded file is empty.", 422)
        if not pdf.has_pdf_header(temp):
            raise PaperError(
                "not_a_pdf", "This file is not a PDF. Upload a research paper saved as a PDF.", 422
            )

        existing = repository.find_by_hash(conn, file_hash)
        if existing:
            raise PaperError(
                "duplicate_file",
                f'This exact file is already in your library as "{existing["title"]}".',
                409,
                existing_paper_id=existing["id"],
            )

        info = pdf.inspect_pdf(temp, display_name)

        paper_id = uuid.uuid4().hex
        final = paper_path(paper_id)
        os.replace(temp, final)
        try:
            repository.insert(
                conn,
                {
                    "id": paper_id,
                    "title": info.title,
                    "authors": info.authors,
                    "doi": info.doi,
                    "file_name": display_name,
                    "file_hash": file_hash,
                    "file_size": size,
                    "page_count": info.page_count,
                },
            )
        except sqlite3.IntegrityError as exc:  # same file uploaded twice at once
            raise PaperError(
                "duplicate_file", "This file is already in your library.", 409
            ) from exc

        warnings = []
        if info.doi:
            for other in repository.find_by_doi(conn, info.doi, exclude_id=paper_id):
                warnings.append(
                    {
                        "code": "same_doi",
                        "message": (
                            "Another paper in your library has the same DOI: "
                            f'"{other["title"]}".'
                        ),
                        "paper_id": other["id"],
                    }
                )
        paper = repository.get(conn, paper_id)
        final = None  # stored successfully, keep the file
        return {**paper, "warnings": warnings}
    finally:
        temp.unlink(missing_ok=True)
        if final is not None:
            final.unlink(missing_ok=True)


def remove(conn: sqlite3.Connection, paper_id: str) -> bool:
    found = repository.delete(conn, paper_id)
    if found:
        paper_path(paper_id).unlink(missing_ok=True)
    return found
