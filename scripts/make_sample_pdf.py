#!/usr/bin/env python3
"""Create a small made-up sample paper so you can try the library without a real PDF.

  python3 scripts/make_sample_pdf.py                 -> samples/sample_paper.pdf
  python3 scripts/make_sample_pdf.py out.pdf "Title" -> your own path and title

The content is invented for testing. It is not a real publication.
Run it with the project environment: .venv/bin/python scripts/make_sample_pdf.py
"""
import sys
from pathlib import Path

import pymupdf

PAGES = [
    (
        "Abstract",
        "This invented sample paper exists to test TWCM. It studies how readers move between the "
        "abstract, the method and the results of a paper. Reference: 10.1234/twcm.2026.001",
    ),
    (
        "1 Method",
        "Readers were asked to explore a paper section by section while keeping the original "
        "text one click away. Every explanation links back to a page.",
    ),
    (
        "2 Results",
        "Readers who could check the source reported more trust in explanations. "
        "This is sample text and carries no real findings.",
    ),
]


def build(out: Path, title: str) -> None:
    doc = pymupdf.open()
    for index, (heading, body) in enumerate(PAGES):
        page = doc.new_page()
        if index == 0:
            page.insert_text((72, 90), title, fontsize=22)
            page.insert_text((72, 120), "A. Reader, B. Learner", fontsize=11)
        page.insert_text((72, 170), heading, fontsize=14)
        page.insert_textbox(pymupdf.Rect(72, 190, 520, 420), body, fontsize=11)
    doc.set_metadata({"title": title, "author": "A. Reader, B. Learner"})
    out.parent.mkdir(parents=True, exist_ok=True)
    doc.save(out)
    doc.close()


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("samples/sample_paper.pdf")
    name = sys.argv[2] if len(sys.argv) > 2 else "A Small Study of Curious Readers"
    build(target, name)
    print(f"Wrote {target}")
