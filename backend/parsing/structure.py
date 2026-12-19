"""Step 2: from ordered blocks to title, sections and source-linked chunks."""
import re
from dataclasses import dataclass, field

from backend.parsing.model import Block, Chunk, Line, Section

MAX_CHUNK_CHARS = 1200
HEADING_MAX_CHARS = 120

CAPTION = re.compile(r"^(Figure|Fig\.|Table|Algorithm)\s*\d+\s*[.:\u2013\u2014|-]", re.IGNORECASE)
NUMBERED = re.compile(r"^(\d+(?:\.\d+){0,3})\.?\s+\S")
ROMAN = re.compile(r"^[IVX]+\.\s+\S")
LETTERED = re.compile(r"^[A-Z]\.\s+\S")
APPENDIX = re.compile(r"^Appendix\b", re.IGNORECASE)
KEYWORD = re.compile(
    r"^(?:\d+(?:\.\d+)*\.?\s+)?(abstract|introduction|background|related work|methods?|methodology"
    r"|approach|experiments?|results|discussion|conclusions?|acknowledge?ments?|references"
    r"|bibliography|appendix|limitations|evaluation|analysis|overview|preliminaries)\b",
    re.IGNORECASE,
)
REFERENCES_TITLE = re.compile(
    r"^(?:\d+\.?\s*)?(references|bibliography|works cited)$", re.IGNORECASE
)
TOP_LEVEL = re.compile(
    r"^(abstract|references|bibliography|acknowledge?ments?|appendix)\b", re.IGNORECASE
)
BULLET = re.compile(r"^[\u2022\u2023\u25aa\u25cf\u25e6\u00b7*\-\u2013\u2014]\s")
REFERENCE_START = re.compile(r"^(\[\d+\]|\d{1,3}\.\s)")
SENTENCE_END = (".", "!", "?", ":", ";", '"', "\u201d", ")", "]")


@dataclass
class Para:
    lines: list[Line]


@dataclass
class _Heading:
    text: str
    page: int
    size: float
    number_level: int | None
    lines: list[Line]
    level: int = 1


@dataclass
class _Draft:
    heading: _Heading | None
    paras: list[Para] = field(default_factory=list)


def join_lines(lines: list[Line]) -> str:
    """Join lines into one text, mending words that were hyphenated at a line end."""
    text = lines[0].text
    for line in lines[1:]:
        nxt = line.text
        if len(text) >= 2 and text.endswith("-") and text[-2].isalpha() and nxt[:1].islower():
            text = text[:-1] + nxt
        else:
            text = f"{text} {nxt}"
    return text


def _number_level(text: str) -> int | None:
    match = NUMBERED.match(text)
    if match:
        return min(match.group(1).count(".") + 1, 3)
    if ROMAN.match(text) or APPENDIX.match(text):
        return 1
    if LETTERED.match(text):
        return 2
    return None


def _is_structural(text: str) -> bool:
    return _number_level(text) is not None or bool(KEYWORD.match(text))


def _is_heading_line(line: Line, block: Block, body: float) -> bool:
    text = line.text
    if len(text) > HEADING_MAX_CHARS or CAPTION.match(text) or BULLET.match(text):
        return False
    if text.endswith((",", ";")) or sum(c.isalpha() for c in text) < 2:
        return False
    if line.size >= 1.12 * body:
        return True
    if line.bold and line.size >= 0.95 * body:
        if _number_level(text) is not None or KEYWORD.match(text):
            return True
        return len(block.lines) <= 2 and len(text) <= 80 and not text.endswith(".")
    return False


def _split_units(block: Block, body: float):
    """Split a block into runs of heading lines and runs of body lines."""
    units: list[tuple[str, list[Line]]] = []
    for line in block.lines:
        kind = "heading" if _is_heading_line(line, block, body) else "body"
        if units and units[-1][0] == kind:
            last = units[-1][1]
            if kind == "body":
                last.append(line)
                continue
            same_size = abs(last[-1].size - line.size) <= 0.5
            if same_size and _number_level(line.text) is None and not KEYWORD.match(line.text):
                last.append(line)
                continue
        units.append((kind, [line]))
    return units


def _split_paragraphs(lines: list[Line], body: float, references: bool) -> list[Para]:
    paras: list[list[Line]] = []
    left = min(line.bbox[0] for line in lines)
    for line in lines:
        if not paras:
            paras.append([line])
            continue
        prev = paras[-1][-1]
        gap = line.bbox[1] - prev.bbox[3]
        new = gap > 0.4 * body and prev.page == line.page
        if not new and references and REFERENCE_START.match(line.text):
            new = True
        if (
            not new
            and not references
            and line.bbox[0] > left + 0.7 * body
            and prev.text.endswith(SENTENCE_END)
            and prev.page == line.page
        ):
            new = True
        if new:
            paras.append([line])
        else:
            paras[-1].append(line)
    return [Para(lines=p) for p in paras]


def _union(lines: list[Line]) -> tuple[float, float, float, float]:
    first_page = [line for line in lines if line.page == lines[0].page]
    xs0, ys0, xs1, ys1 = zip(*(line.bbox for line in first_page), strict=True)
    return (min(xs0), min(ys0), max(xs1), max(ys1))


def split_text(text: str, limit: int = MAX_CHUNK_CHARS) -> list[str]:
    """Cut long text at sentence ends so that every part fits the limit."""
    if len(text) <= limit:
        return [text]
    sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9(\[\u201c\"])", text)
    parts: list[str] = []
    current = ""
    for sentence in sentences:
        while len(sentence) > limit:  # one very long sentence: cut at a space
            cut = sentence.rfind(" ", 0, limit)
            cut = cut if cut > 0 else limit
            if current:
                parts.append(current)
                current = ""
            parts.append(sentence[:cut].strip())
            sentence = sentence[cut:].strip()
        if current and len(current) + 1 + len(sentence) > limit:
            parts.append(current)
            current = sentence
        else:
            current = f"{current} {sentence}".strip()
    if current:
        parts.append(current)
    return parts


def _to_chunks(paras: list[Para], references: bool) -> list[Chunk]:
    chunks: list[Chunk] = []
    for para in paras:
        text = join_lines(para.lines)
        if len(text) < 3:
            continue
        kind = "reference" if references else "paragraph"
        if CAPTION.match(text):
            kind = "caption"
        bbox = _union(para.lines)
        for part in split_text(text):
            chunks.append(
                Chunk(
                    kind=kind,
                    page=para.lines[0].page,
                    page_end=para.lines[-1].page,
                    bbox=bbox,
                    content=part,
                )
            )
    return chunks


def _assign_levels(headings: list[_Heading]) -> None:
    """Bigger print means a higher level. Numbering can only push a heading deeper, so a
    numbered list item printed small never outranks a larger heading above it."""
    sizes = sorted({h.size for h in headings}, reverse=True)
    for h in headings:
        rank = min(sizes.index(h.size) + 1, 3)
        if h.number_level is None and TOP_LEVEL.match(h.text):
            h.level = 1
        else:
            h.level = max(rank, h.number_level or 1)


def _continues(prev: Para, nxt: Para) -> bool:
    before = join_lines(prev.lines)
    after = join_lines(nxt.lines)
    return (
        bool(before)
        and not before.endswith(SENTENCE_END)
        and after[:1].islower()
        and not CAPTION.match(before)
    )


def _ref_continues(prev: Para, nxt: Para, body: float) -> bool:
    """A reference entry wraps with a hanging indent, often as separate blocks."""
    first = nxt.lines[0]
    return (
        not REFERENCE_START.match(first.text)
        and first.page == prev.lines[0].page
        and first.bbox[0] > prev.lines[0].bbox[0] + 0.5 * body
    )


def build_sections(blocks: list[Block], body: float) -> tuple[str | None, list[Section]]:
    # 1. walk the blocks, collecting headings and the body text between them
    drafts: list[_Draft] = [_Draft(heading=None)]
    headings: list[_Heading] = []
    for block in blocks:
        for kind, lines in _split_units(block, body):
            if kind == "heading":
                text = join_lines(lines)
                heading = _Heading(
                    text=text,
                    page=lines[0].page,
                    size=lines[0].size,
                    number_level=_number_level(text),
                    lines=lines,
                )
                headings.append(heading)
                drafts.append(_Draft(heading=heading))
                continue
            draft = drafts[-1]
            refs = bool(draft.heading and REFERENCES_TITLE.match(draft.heading.text))
            for para in _split_paragraphs(lines, body, refs):
                if draft.paras and (
                    _ref_continues(draft.paras[-1], para, body)
                    if refs
                    else _continues(draft.paras[-1], para)
                ):
                    draft.paras[-1].lines.extend(para.lines)
                else:
                    draft.paras.append(para)

    # 2. the title is the first heading when it is clearly the biggest text
    title = None
    if headings and headings[0].size >= 1.3 * body and headings[0].size >= max(
        h.size for h in headings
    ):
        first = headings[0]
        title_parts = [first.text]
        drafts_after = drafts[2:]
        # the title may span several heading blocks of the same size, with no text between
        while drafts_after and drafts[1].paras == [] and (
            drafts_after[0].heading and abs(drafts_after[0].heading.size - first.size) <= 0.5
        ):
            title_parts.append(drafts_after[0].heading.text)
            headings.remove(drafts_after[0].heading)
            drafts.remove(drafts_after[0])
            drafts_after = drafts[2:]
        title = " ".join(title_parts)
        headings.pop(0)
        title_draft = drafts.pop(1)
        drafts[0].paras.extend(title_draft.paras)  # text right under the title is front matter

    # lines between the title and the first real section heading (authors, affiliations)
    # are front matter, however large they are printed
    numbered_sizes = [h.size for h in headings if h.number_level is not None]
    if title is not None and numbered_sizes:
        section_size = max(numbered_sizes)  # authors are printed smaller than section headings
        for draft in list(drafts[1:]):
            heading = draft.heading
            too_big = heading.size >= section_size - 0.25
            if heading is None or _is_structural(heading.text) or too_big:
                break
            drafts[0].paras.append(Para(lines=heading.lines))
            drafts[0].paras.extend(draft.paras)
            headings.remove(heading)
            drafts.remove(draft)

    _assign_levels(headings)

    # 3. turn drafts into sections
    sections: list[Section] = []
    for draft in drafts:
        refs = bool(draft.heading and REFERENCES_TITLE.match(draft.heading.text))
        chunks = _to_chunks(draft.paras, refs)
        if draft.heading is None:
            if not chunks:
                continue
            level, name, start = 1, "Front matter", chunks[0].page
        else:
            level, name, start = draft.heading.level, draft.heading.text, draft.heading.page
        end = max([start] + [c.page_end for c in chunks])
        sections.append(
            Section(level=level, title=name, page_start=start, page_end=end, chunks=chunks)
        )
    if len(sections) == 1 and sections[0].title == "Front matter" and not headings:
        sections[0].title = "Full text"
    return title, sections
