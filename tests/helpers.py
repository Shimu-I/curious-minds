"""Helpers for building test PDFs with known layouts."""
import textwrap

import pymupdf


class PdfBuilder:
    """Lay out text on pages at exact positions, so parser tests know what to expect."""

    def __init__(self, width=595, height=842):
        self.doc = pymupdf.open()
        self.width, self.height = width, height
        self.page = None
        self.y = 0.0
        self.x = 72.0
        self.wrap = 80

    def new_page(self):
        self.page = self.doc.new_page(width=self.width, height=self.height)
        self.y, self.x, self.wrap = 90.0, 72.0, 80
        return self

    def text(self, x, y, text, size=10, bold=False):
        font = "hebo" if bold else "helv"
        self.page.insert_text((x, y), text, fontsize=size, fontname=font)
        return self

    def title(self, text):
        self.text(72, self.y + 14, text, size=22, bold=True)
        self.y += 50
        return self

    def heading(self, text, size=14):
        self.y += 8
        self.text(self.x, self.y + size, text, size=size, bold=True)
        self.y += size + 12
        return self

    def para(self, text, indent=False):
        lines = textwrap.wrap(text, self.wrap)
        for index, line in enumerate(lines):
            offset = 12 if indent and index == 0 else 0
            self.text(self.x + offset, self.y + 10, line)
            self.y += 12
        self.y += 8
        return self

    def lines(self, lines, gap=12):
        """Exact lines, one per row, with no paragraph gap between them."""
        for line in lines:
            self.text(self.x, self.y + 10, line)
            self.y += gap
        self.y += 8
        return self

    def to_bytes(self) -> bytes:
        return self.doc.tobytes()


SENTENCES = (
    "Readers move between a summary and the original text of a paper. "
    "Source links make that move cheap. "
    "Cheap moves are repeated often. "
)


def filler(words_seed: str, sentences: int = 6) -> str:
    return " ".join(f"{words_seed} {SENTENCES}" for _ in range(sentences)).strip()
