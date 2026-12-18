import pytest

from backend.documents.errors import PaperError
from backend.documents.pdf import find_doi, inspect_pdf, normalize_doi


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("10.1234/ABC.def", "10.1234/abc.def"),
        ("https://doi.org/10.5555/xyz", "10.5555/xyz"),
        ("doi:10.5555/xyz.", "10.5555/xyz"),
        ("  ", None),
        (None, None),
    ],
)
def test_normalize_doi(raw, expected):
    assert normalize_doi(raw) == expected


def test_find_doi_in_running_text():
    text = "See the study (doi: 10.1038/s41586-020-2649-2), which shows this."
    assert find_doi(text) == "10.1038/s41586-020-2649-2"
    assert find_doi("no identifier here") is None


def test_title_comes_from_the_largest_text(tmp_path, make_pdf):
    path = tmp_path / "x.pdf"
    path.write_bytes(make_pdf(title="Attention Matters More Than You Think"))
    info = inspect_pdf(path, "x.pdf")
    assert info.title == "Attention Matters More Than You Think"
    assert info.page_count == 2


def test_clean_metadata_title_wins(tmp_path, make_pdf):
    path = tmp_path / "x.pdf"
    path.write_bytes(make_pdf(metadata_title="The Declared Title", author="Ada Lovelace"))
    info = inspect_pdf(path, "x.pdf")
    assert info.title == "The Declared Title"
    assert info.authors == "Ada Lovelace"


def test_junk_metadata_title_is_ignored(tmp_path, make_pdf):
    path = tmp_path / "x.pdf"
    path.write_bytes(make_pdf(metadata_title="Microsoft Word - draft.docx"))
    assert inspect_pdf(path, "x.pdf").title == "A Small Study of Curious Readers"


def test_falls_back_to_file_name_when_nothing_stands_out(tmp_path):
    import pymupdf

    doc = pymupdf.open()
    page = doc.new_page()
    for i in range(4):
        page.insert_text((72, 100 + i * 20), f"same size line {i}", fontsize=11)
    path = tmp_path / "x.pdf"
    path.write_bytes(doc.tobytes())
    assert inspect_pdf(path, "my_great-paper.pdf").title == "my great paper"


def test_damaged_pdf_is_rejected(tmp_path):
    path = tmp_path / "x.pdf"
    path.write_bytes(b"%PDF-1.7\nthis is not really a pdf at all")
    with pytest.raises(PaperError) as caught:
        inspect_pdf(path, "x.pdf")
    assert caught.value.code == "invalid_pdf"
