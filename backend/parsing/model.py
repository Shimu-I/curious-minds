"""Plain data objects shared by the parsing steps. No database, no PDF library."""
from dataclasses import dataclass, field

PARSER_VERSION = "pymupdf-layout-2"


@dataclass
class Line:
    text: str
    page: int  # 1-based
    bbox: tuple[float, float, float, float]
    size: float
    bold: bool
    block: int  # block number within the page


@dataclass
class Block:
    """A run of lines that sit together on one page, in reading order."""

    lines: list[Line]
    page: int
    column: int = 0

    @property
    def text(self) -> str:
        return " ".join(line.text for line in self.lines)

    @property
    def bbox(self) -> tuple[float, float, float, float]:
        xs0, ys0, xs1, ys1 = zip(*(line.bbox for line in self.lines), strict=True)
        return (min(xs0), min(ys0), max(xs1), max(ys1))

    @property
    def size(self) -> float:
        total = sum(len(line.text) for line in self.lines) or 1
        return sum(line.size * len(line.text) for line in self.lines) / total

    @property
    def bold(self) -> bool:
        return all(line.bold for line in self.lines)


@dataclass
class Chunk:
    kind: str  # paragraph | caption | reference
    page: int
    page_end: int
    bbox: tuple[float, float, float, float]
    content: str


@dataclass
class Section:
    level: int
    title: str
    page_start: int
    page_end: int
    chunks: list[Chunk] = field(default_factory=list)


@dataclass
class ParseResult:
    page_count: int
    title: str | None
    sections: list[Section]
    warnings: list[dict]
    parser_version: str = PARSER_VERSION
