"""The parser on small PDFs whose layout is known exactly."""
import pymupdf
import pytest

from backend.parsing.extract import split_at_gutters
from backend.parsing.model import Line
from backend.parsing.pipeline import parse_pdf
from backend.parsing.structure import MAX_CHUNK_CHARS, split_text
from tests.helpers import filler


def parse(tmp_path, pdf_bytes):
    path = tmp_path / "p.pdf"
    path.write_bytes(pdf_bytes)
    return parse_pdf(path)


def titles(result):
    return [(s.level, s.title) for s in result.sections]


def test_title_sections_and_levels(tmp_path, paper_pdf):
    result = parse(tmp_path, paper_pdf())
    assert result.title == "A Study of Curious Readers alpha"
    assert titles(result) == [
        (1, "Abstract"),
        (1, "1 Introduction"),
        (2, "1.1 Motivation"),
        (1, "2 Method"),
        (1, "3 Conclusion"),
        (1, "References"),
    ]
    assert result.warnings == []


def test_sections_and_chunks_know_their_pages(tmp_path, paper_pdf):
    result = parse(tmp_path, paper_pdf())
    by_title = {s.title: s for s in result.sections}
    assert by_title["1 Introduction"].page_start == 1
    assert by_title["2 Method"].page_start == 2
    assert by_title["3 Conclusion"].page_start == 3
    for section in result.sections:
        for chunk in section.chunks:
            assert section.page_start <= chunk.page <= chunk.page_end <= section.page_end
            x0, y0, x1, y1 = chunk.bbox
            assert 0 <= x0 < x1 <= 595 and 0 <= y0 < y1 <= 842


def test_captions_and_references_are_their_own_kinds(tmp_path, paper_pdf):
    result = parse(tmp_path, paper_pdf())
    method = next(s for s in result.sections if s.title == "2 Method")
    assert [c.kind for c in method.chunks if c.kind == "caption"] == ["caption"]
    assert method.chunks[-1].content.startswith("Figure 1:")
    refs = next(s for s in result.sections if s.title == "References")
    assert [c.kind for c in refs.chunks] == ["reference", "reference"]
    assert refs.chunks[0].content.startswith("[1] A. Author")
    assert refs.chunks[1].content.startswith("[2] B. Writer")


def test_hyphenated_line_ends_are_joined(tmp_path, builder):
    b = builder().new_page()
    b.heading("1 Introduction")
    b.lines(["Reading is a cu-", "rious activity that rewards patience."])
    result = parse(tmp_path, b.to_bytes())
    text = result.sections[0].chunks[0].content
    assert "curious activity" in text
    assert "cu-" not in text


def test_paragraph_continues_across_a_page_break(tmp_path, builder):
    b = builder().new_page()
    b.heading("1 Introduction")
    b.y = 790  # last line of page one, no full stop
    b.lines(["the sentence that starts here and keeps going"])
    b.new_page()
    b.lines(["on the next page and ends there."])
    result = parse(tmp_path, b.to_bytes())
    chunks = result.sections[0].chunks
    assert len(chunks) == 1
    assert (chunks[0].page, chunks[0].page_end) == (1, 2)
    assert chunks[0].content.endswith("ends there.")


def test_running_headers_and_page_numbers_are_dropped(tmp_path, builder):
    b = builder()
    for number in range(1, 4):
        b.new_page()
        b.text(200, 40, "Journal of Curious Reading 2026", size=9)
        b.text(300, 815, str(number), size=9)
        if number == 1:
            b.heading("1 Introduction")
        b.para(filler(f"Page {number}.", 4))
    result = parse(tmp_path, b.to_bytes())
    everything = " ".join(c.content for s in result.sections for c in s.chunks)
    assert "Journal of Curious" not in everything
    assert not any(c.content.strip().isdigit() for s in result.sections for c in s.chunks)
    assert "Page 3." in everything


def test_two_columns_are_read_left_then_right(tmp_path, builder):
    b = builder().new_page()
    b.heading("1 Introduction")
    top = b.y
    for index in range(6):
        b.text(72, top + 10 + 12 * index, f"left column line {index} of the text")
        b.text(320, top + 10 + 12 * index, f"right column line {index} of the text")
    result = parse(tmp_path, b.to_bytes())
    text = " ".join(c.content for c in result.sections[0].chunks)
    assert text.index("left column line 5") < text.index("right column line 0")


def test_text_before_the_first_heading_is_front_matter(tmp_path, builder):
    b = builder().new_page()
    b.title("A Short Title")
    b.para("Some words about where this was published and by whom, before any heading.")
    b.heading("1 Introduction")
    b.para(filler("Body.", 3))
    result = parse(tmp_path, b.to_bytes())
    assert result.sections[0].title == "Front matter"
    assert "published" in result.sections[0].chunks[0].content


def test_no_headings_gives_one_section(tmp_path, builder):
    short = builder().new_page()
    short.para(filler("Plain.", 5))
    result = parse(tmp_path, short.to_bytes())
    assert titles(result) == [(1, "Full text")]
    assert result.warnings == []  # a short paper without headings is not suspicious

    long = builder()
    for _ in range(5):
        long.new_page()
        long.para(filler("Plain.", 5))
    result = parse(tmp_path, long.to_bytes())
    assert [w["code"] for w in result.warnings] == ["no_sections_found"]


def test_scanned_pdf_reports_no_text_layer(tmp_path, builder):
    b = builder().new_page()
    pixmap = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 200, 100), False)
    pixmap.set_rect(pixmap.irect, (255, 255, 255))
    b.page.insert_image(b.page.rect, pixmap=pixmap)
    result = parse(tmp_path, b.to_bytes())
    assert result.sections == []
    assert [w["code"] for w in result.warnings] == ["no_text_layer"]


def test_page_without_text_is_reported(tmp_path, builder):
    b = builder().new_page()
    b.heading("1 Introduction")
    b.para(filler("Text.", 3))
    b.new_page()  # blank
    result = parse(tmp_path, b.to_bytes())
    assert [w["code"] for w in result.warnings] == ["pages_without_text"]
    assert "2" in result.warnings[0]["message"]


def test_long_paragraphs_are_split_at_sentence_ends():
    text = " ".join(f"Sentence number {n} says something quite ordinary." for n in range(80))
    parts = split_text(text)
    assert len(parts) > 1
    assert all(len(p) <= MAX_CHUNK_CHARS for p in parts)
    assert " ".join(parts) == text
    assert all(p.endswith(".") for p in parts)


@pytest.mark.parametrize("size", [1300, 5000])
def test_one_endless_sentence_is_still_cut(size):
    parts = split_text("word " * (size // 5))
    assert all(len(p) <= MAX_CHUNK_CHARS for p in parts)


def _line(x0, x1, y):
    return Line(text="word", page=1, bbox=(x0, y, x1, y + 10), size=10, bold=False, block=0)


def test_a_gutter_must_run_past_several_lines_to_split_a_block():
    # one wide gap in one row (a section number, then its title) is not a column gutter
    heading_row = [_line(72, 80, 100), _line(100, 180, 100)]
    assert split_at_gutters(heading_row) == [heading_row]
    # the same gap repeated over several rows is two columns
    rows = [_line(72, 200, 100 + 12 * i) for i in range(4)]
    rows += [_line(320, 450, 100 + 12 * i) for i in range(4)]
    left, right = split_at_gutters(rows)
    assert len(left) == len(right) == 4 and max(x.bbox[2] for x in left) == 200


def test_levels_follow_print_size_and_numbered_list_items_stay_low(tmp_path, builder):
    b = builder().new_page()
    b.title("A Guide to Building")
    b.heading("Retrieval and Context", size=18)
    b.heading("Month 3: Retrieval Systems", size=14)
    b.heading("What you need to know", size=12)
    b.heading("1. Chunking", size=11)
    b.para(filler("Chunking.", 3))
    b.heading("2. Embeddings", size=11)
    b.para(filler("Embeddings.", 3))
    result = parse(tmp_path, b.to_bytes())
    assert titles(result) == [
        (1, "Retrieval and Context"),
        (2, "Month 3: Retrieval Systems"),
        (3, "What you need to know"),
        (3, "1. Chunking"),
        (3, "2. Embeddings"),
    ]


def test_numbering_deepens_headings_of_the_same_size(tmp_path, builder):
    b = builder().new_page()
    b.title("Same Size Headings")
    for text in ("1 Introduction", "1.1 Background", "1.1.1 Details", "2 Method"):
        b.heading(text, size=12)
        b.para(filler("Body.", 2))
    result = parse(tmp_path, b.to_bytes())
    assert [level for level, _ in titles(result)] == [1, 2, 3, 1]


def test_abstract_and_references_stay_top_level_even_when_small(tmp_path, builder):
    b = builder().new_page()
    b.title("A Paper")
    b.heading("Abstract", size=11)
    b.para(filler("Abstract.", 2))
    b.heading("1 Introduction", size=15)
    b.para(filler("Intro.", 2))
    b.heading("References", size=11)
    b.lines(["[1] A. Author. A paper about papers. Journal of Reading, 2020."])
    result = parse(tmp_path, b.to_bytes())
    assert titles(result) == [(1, "Abstract"), (1, "1 Introduction"), (1, "References")]


def test_bullet_lines_are_not_headings(tmp_path, builder):
    b = builder().new_page()
    b.title("A Guide")
    b.heading("Resources", size=16)
    b.text(72, b.y + 12, "\u2022 Month 0: Landscape", size=11, bold=True)
    b.y += 20
    b.para(filler("Links.", 3))
    result = parse(tmp_path, b.to_bytes())
    assert titles(result) == [(1, "Resources")]
    assert any("Month 0: Landscape" in c.content for c in result.sections[0].chunks)
