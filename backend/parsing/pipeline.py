"""Step 3: the one function the rest of the app calls."""
from pathlib import Path

import pymupdf

from backend.parsing.extract import body_size, order_blocks, page_lines, remove_running_text
from backend.parsing.model import ParseResult
from backend.parsing.structure import build_sections

MIN_PAGES_FOR_OUTLINE_WARNING = 4


def parse_pdf(path: Path) -> ParseResult:
    warnings: list[dict] = []
    with pymupdf.open(path) as doc:
        page_count = doc.page_count
        raw = [(page_lines(page, i + 1), page.rect.height) for i, page in enumerate(doc)]
        widths = [page.rect.width for page in doc]
    cleaned = remove_running_text(raw)

    empty_pages = [i + 1 for i, lines in enumerate(cleaned) if not lines]
    if len(empty_pages) == page_count:
        warnings.append(
            {
                "code": "no_text_layer",
                "message": "No readable text was found. This looks like a scanned PDF; "
                "reading scans needs OCR, which TWCM does not do yet.",
            }
        )
        return ParseResult(page_count=page_count, title=None, sections=[], warnings=warnings)
    if empty_pages:
        shown = ", ".join(str(p) for p in empty_pages[:10])
        warnings.append(
            {
                "code": "pages_without_text",
                "message": f"No text found on page(s) {shown}. They may be images or scans.",
            }
        )

    blocks = []
    for lines, width in zip(cleaned, widths, strict=True):
        blocks.extend(order_blocks(lines, width))
    body = body_size(blocks)
    title, sections = build_sections(blocks, body)

    if page_count >= MIN_PAGES_FOR_OUTLINE_WARNING and (
        len(sections) == 1 and sections[0].title == "Full text"
    ):
        warnings.append(
            {
                "code": "no_sections_found",
                "message": (
                    "No section headings were recognised, so the paper is one block of text."
                ),
            }
        )
    return ParseResult(page_count=page_count, title=title, sections=sections, warnings=warnings)
