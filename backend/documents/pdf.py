"""Read a PDF: validate it and pull out basic metadata.

Title, authors and DOI are best-effort. They are shown to the user and can be
corrected, so the code prefers returning less over returning something wrong.
"""
import re
from dataclasses import dataclass
from pathlib import Path
from statistics import median

import pymupdf

from backend.documents.errors import PaperError

DOI_PATTERN = re.compile(r"\b(10\.\d{4,9}/[^\s\"<>]+)", re.IGNORECASE)
_DOI_PREFIXES = ("https://doi.org/", "http://doi.org/", "https://dx.doi.org/", "doi:")
_GENERIC_TITLES = {"untitled", "title", "document", "paper"}
_BAD_TITLE_SUFFIXES = (".pdf", ".doc", ".docx", ".tex", ".dvi")


@dataclass
class PdfInfo:
    page_count: int
    title: str
    authors: str
    doi: str | None


def has_pdf_header(path: Path) -> bool:
    """A PDF starts with %PDF-, allowing a little junk before it (per the PDF spec)."""
    with open(path, "rb") as handle:
        return b"%PDF-" in handle.read(1024)


def normalize_doi(value: str | None) -> str | None:
    """Return a bare, lower-case DOI such as 10.1234/abc, or None for empty input."""
    if value is None:
        return None
    text = value.strip()
    for prefix in _DOI_PREFIXES:
        if text.lower().startswith(prefix):
            text = text[len(prefix):]
    text = text.strip().rstrip(".,;:)]}>")
    return text.lower() or None


def find_doi(text: str) -> str | None:
    match = DOI_PATTERN.search(text)
    return normalize_doi(match.group(1)) if match else None


def _sane_metadata_title(title: str) -> bool:
    cleaned = title.strip()
    lowered = cleaned.lower()
    if len(cleaned) < 4 or lowered in _GENERIC_TITLES:
        return False
    if lowered.endswith(_BAD_TITLE_SUFFIXES) or lowered.startswith("microsoft word"):
        return False
    return True


def _title_from_layout(page) -> str:
    """Use the largest text at the top of page one, when it clearly stands out."""
    lines = []
    for block in page.get_text("dict").get("blocks", []):
        if block.get("type") != 0:
            continue
        for line in block.get("lines", []):
            spans = [s for s in line.get("spans", []) if s.get("text", "").strip()]
            if not spans:
                continue
            size = max(s["size"] for s in spans)
            text = " ".join(s["text"].strip() for s in spans)
            lines.append((line["bbox"][1], size, text))
    if not lines:
        return ""
    lines.sort(key=lambda item: item[0])
    top = max(size for _, size, _ in lines)
    typical = median(size for _, size, _ in lines)
    if top - typical < 1.0:
        return ""  # no line stands out, so there is no clear title
    chosen = []
    for _, size, text in lines:
        if top - size <= 1.0:
            chosen.append(text)
        elif chosen:
            break
    return " ".join(chosen)[:300].strip()


def _fallback_title(file_name: str) -> str:
    stem = Path(file_name).stem.replace("_", " ").replace("-", " ").strip()
    return stem or "Untitled paper"


def inspect_pdf(path: Path, file_name: str) -> PdfInfo:
    """Open the PDF, reject unusable files, and extract metadata."""
    try:
        doc = pymupdf.open(path)
    except Exception as exc:
        raise PaperError(
            "invalid_pdf",
            "This file could not be read as a PDF. It may be damaged. Try exporting it again.",
            422,
        ) from exc
    try:
        if doc.needs_pass:
            raise PaperError(
                "encrypted_pdf",
                "This PDF is password protected. Remove the password and upload it again.",
                422,
            )
        if doc.page_count == 0:
            raise PaperError("empty_pdf", "This PDF has no pages.", 422)

        meta = doc.metadata or {}
        first_pages = [doc[i] for i in range(min(2, doc.page_count))]

        title = (meta.get("title") or "").strip()
        if not _sane_metadata_title(title):
            title = _title_from_layout(first_pages[0]) or _fallback_title(file_name)

        search_text = " ".join(
            [page.get_text() for page in first_pages]
            + [meta.get("subject") or "", meta.get("keywords") or ""]
        )
        return PdfInfo(
            page_count=doc.page_count,
            title=title[:500],
            authors=(meta.get("author") or "").strip()[:1000],
            doi=find_doi(search_text),
        )
    finally:
        doc.close()
