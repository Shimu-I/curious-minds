"""Step 1: read lines from each page, drop running headers and footers,
and put the blocks into reading order (two-column aware)."""
import math
import re
from collections import Counter

from backend.parsing.model import Block, Line

LIGATURES = {"ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl", "ﬅ": "st", "ﬆ": "st"}
_LIG_RE = re.compile("|".join(LIGATURES))
_PAGE_NUMBER = re.compile(r"^(page\s+)?\d{1,4}(\s*(of|/)\s*\d{1,4})?$", re.IGNORECASE)

MARGIN = 0.12  # top and bottom share of the page searched for headers and footers
FULL_WIDTH = 0.6  # a block this wide (share of the page) spans both columns


# Older TeX fonts store ligatures as control characters (OT1: 0B-0F, T1: 1B-1F)
CONTROL_LIGATURES = {
    "\x0b": "ff", "\x0c": "fi", "\x0d": "fl", "\x0e": "ffi", "\x0f": "ffl",
    "\x1b": "ff", "\x1c": "fi", "\x1d": "fl", "\x1e": "ffi", "\x1f": "ffl",
}  # fmt: skip
_CTRL_LIG_RE = re.compile(r"(?<=[A-Za-z])[\x0b-\x0f\x1b-\x1f]|[\x0b-\x0f\x1b-\x1f](?=[A-Za-z])")


def clean_text(text: str) -> str:
    text = _CTRL_LIG_RE.sub(lambda m: CONTROL_LIGATURES[m.group(0)], text)
    text = _LIG_RE.sub(lambda m: LIGATURES[m.group(0)], text)
    text = text.replace("\u00ad", "").replace("\u00a0", " ")
    return re.sub(r"\s+", " ", text).strip()


def page_lines(page, page_no: int) -> list[Line]:
    """Lines of one page with their font size, boldness and position."""
    lines: list[Line] = []
    data = page.get_text("dict")
    for block in data["blocks"]:
        if block.get("type") != 0:
            continue
        raw: list[Line] = []
        for line in block["lines"]:
            if abs(line["dir"][0]) < 0.9:  # skip rotated text such as side watermarks
                continue
            parts: list[str] = []
            prev_end = None
            weights: Counter = Counter()
            bold_chars = 0
            total_chars = 0
            for span in line["spans"]:
                text = span["text"]
                if not text.strip():
                    continue
                if prev_end is not None and parts:
                    gap = span["bbox"][0] - prev_end
                    if gap > 0.12 * span["size"] and not parts[-1].endswith(" ") and not (
                        text.startswith(" ")
                    ):
                        parts.append(" ")
                parts.append(text)
                prev_end = span["bbox"][2]
                chars = len(text.strip())
                weights[round(span["size"] * 2) / 2] += chars
                total_chars += chars
                if span["flags"] & 16 or "bold" in span["font"].lower():
                    bold_chars += chars
            text = clean_text("".join(parts))
            if not text or not total_chars:
                continue
            raw.append(
                Line(
                    text=text,
                    page=page_no,
                    bbox=tuple(line["bbox"]),
                    size=weights.most_common(1)[0][0],
                    bold=bold_chars * 2 > total_chars,
                    block=block["number"],
                )
            )
        for index, part in enumerate(split_at_gutters(raw)):
            for line in part:
                line.block = block["number"] * 100 + index
            lines.extend(merge_fragments(part))
    return lines


def merge_fragments(lines: list[Line]) -> list[Line]:
    """Join pieces of one printed line that the PDF stored as separate lines.

    Justified text and number-plus-title headings are often stored in pieces. Two lines of the
    same block are one printed line when they share the same height band and the second starts
    where the first ends or later.
    """
    merged: list[Line] = []
    for line in lines:
        prev = merged[-1] if merged else None
        if prev is not None and prev.block == line.block and prev.page == line.page:
            top = max(prev.bbox[1], line.bbox[1])
            bottom = min(prev.bbox[3], line.bbox[3])
            height = min(prev.bbox[3] - prev.bbox[1], line.bbox[3] - line.bbox[1]) or 1.0
            gap = line.bbox[0] - prev.bbox[2]
            if (bottom - top) > 0.5 * height and -1 <= gap <= 2.5 * line.size:
                joiner = " " if gap > 0.1 * line.size else ""
                longer = prev if len(prev.text) >= len(line.text) else line
                bold_chars = (len(prev.text) if prev.bold else 0) + (
                    len(line.text) if line.bold else 0
                )
                merged[-1] = Line(
                    text=prev.text + joiner + line.text,
                    page=prev.page,
                    bbox=(
                        min(prev.bbox[0], line.bbox[0]),
                        min(prev.bbox[1], line.bbox[1]),
                        max(prev.bbox[2], line.bbox[2]),
                        max(prev.bbox[3], line.bbox[3]),
                    ),
                    size=longer.size,
                    bold=bold_chars * 2 > len(prev.text) + len(line.text),
                    block=prev.block,
                )
                continue
        merged.append(line)
    return merged


def _normalize_margin(text: str) -> str:
    return re.sub(r"\d+", "#", text.lower()).strip()


def remove_running_text(pages: list[tuple[list[Line], float]]) -> list[list[Line]]:
    """Drop page numbers and text repeated in the top or bottom margin of many pages."""
    n_pages = len(pages)
    seen: Counter = Counter()
    for lines, height in pages:
        keys = {
            _normalize_margin(line.text) for line in lines if _in_margin(line, height)
        }
        seen.update(keys)
    threshold = max(2, math.ceil(0.4 * n_pages))
    cleaned = []
    for lines, height in pages:
        kept = []
        for line in lines:
            if _in_margin(line, height) and (
                _PAGE_NUMBER.match(line.text) or seen[_normalize_margin(line.text)] >= threshold
            ):
                continue
            kept.append(line)
        cleaned.append(kept)
    return cleaned


def _in_margin(line: Line, height: float) -> bool:
    return line.bbox[1] < MARGIN * height or line.bbox[3] > (1 - MARGIN) * height


def split_at_gutters(
    lines: list[Line], min_gap: float = 12.0, min_lines: int = 3
) -> list[list[Line]]:
    """Split a block whose lines sit in side-by-side columns (some PDFs interleave them).

    Only a gutter that runs past several lines counts; one wide gap in a single line, such as a
    section number followed by its title, does not.
    """
    spans = sorted((line.bbox[0], line.bbox[2]) for line in lines)
    groups: list[list[float]] = []
    for x0, x1 in spans:
        if groups and x0 - groups[-1][1] < min_gap:
            groups[-1][1] = max(groups[-1][1], x1)
        else:
            groups.append([x0, x1])
    if len(groups) < 2:
        return [lines]
    parts: list[list[Line]] = [[] for _ in groups]
    for line in lines:
        for index, (_, right) in enumerate(groups):
            if line.bbox[0] <= right:
                parts[index].append(line)
                break
    if any(len(part) < min_lines for part in parts):
        return [lines]
    return parts


def order_blocks(lines: list[Line], page_width: float) -> list[Block]:
    """Group lines into blocks and sort them the way a person reads the page."""
    if not lines:
        return []
    grouped: dict[int, list[Line]] = {}
    for line in lines:
        grouped.setdefault(line.block, []).append(line)
    blocks = [Block(lines=ls, page=ls[0].page) for ls in grouped.values()]

    mid = page_width / 2
    def spans_both(b: Block) -> bool:  # a centred line that sits across the middle of the page
        return b.bbox[0] < mid - 0.05 * page_width and b.bbox[2] > mid + 0.05 * page_width

    narrow = [
        b
        for b in blocks
        if (b.bbox[2] - b.bbox[0]) < FULL_WIDTH * page_width and not spans_both(b)
    ]
    left = [b for b in narrow if (b.bbox[0] + b.bbox[2]) / 2 < mid]
    right = [b for b in narrow if (b.bbox[0] + b.bbox[2]) / 2 >= mid]
    two_columns = any(
        a.bbox[1] < b.bbox[3] and b.bbox[1] < a.bbox[3] for a in left for b in right
    )

    ordered: list[Block] = []
    pending: list[Block] = []

    def flush() -> None:
        if not pending:
            return
        if two_columns:
            lefts = sorted((b for b in pending if b in left), key=lambda b: b.bbox[1])
            rights = sorted((b for b in pending if b not in left), key=lambda b: b.bbox[1])
            for b in lefts:
                b.column = 1
            for b in rights:
                b.column = 2
            ordered.extend(lefts + rights)
        else:
            ordered.extend(sorted(pending, key=lambda b: (round(b.bbox[1]), b.bbox[0])))
        pending.clear()

    for block in sorted(blocks, key=lambda b: (b.bbox[1], b.bbox[0])):
        if block in narrow:
            pending.append(block)
        else:
            flush()
            ordered.append(block)
    flush()
    return ordered


def body_size(blocks: list[Block]) -> float:
    """The most common font size, counted by characters."""
    counts: Counter = Counter()
    for block in blocks:
        for line in block.lines:
            counts[line.size] += len(line.text)
    return counts.most_common(1)[0][0] if counts else 10.0
