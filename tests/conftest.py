import sys
from pathlib import Path

import pymupdf
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.main import create_app  # noqa: E402
from tests.helpers import PdfBuilder, filler  # noqa: E402


@pytest.fixture()
def data_dir(tmp_path, monkeypatch):
    """Point TWCM at a throwaway data folder so tests never touch real data."""
    monkeypatch.setenv("TWCM_DATA_DIR", str(tmp_path))
    return tmp_path


@pytest.fixture()
def client(data_dir):
    with TestClient(create_app()) as test_client:
        yield test_client


@pytest.fixture()
def make_pdf():
    """Build a small PDF in memory. Each distinct `body` gives a distinct file."""

    def build(
        title="A Small Study of Curious Readers",
        body="Plain body text for testing.",
        pages=2,
        metadata_title=None,
        author="",
        password=None,
    ) -> bytes:
        doc = pymupdf.open()
        for index in range(pages):
            page = doc.new_page()
            if index == 0:
                page.insert_text((72, 90), title, fontsize=22)
            page.insert_text((72, 160), f"{body} (page {index + 1})", fontsize=10)
        doc.set_metadata({"title": metadata_title or "", "author": author})
        if password:
            return doc.tobytes(
                encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw=password, owner_pw=password + "x"
            )
        return doc.tobytes()

    return build


@pytest.fixture()
def upload(client):
    def send(content: bytes, name: str = "paper.pdf"):
        return client.post("/papers", files={"file": (name, content, "application/pdf")})

    return send


@pytest.fixture()
def builder():
    return PdfBuilder


@pytest.fixture()
def paper_pdf(builder):
    """A three page paper with a title, numbered sections, a caption and references."""

    def build(tag="alpha") -> bytes:
        b = builder().new_page()
        b.title(f"A Study of Curious Readers {tag}")
        b.heading("Abstract")
        b.para(filler(f"Abstract {tag}.", 3))
        b.heading("1 Introduction")
        b.para(filler(f"Intro {tag}.", 6))
        b.heading("1.1 Motivation", size=12)
        b.para(filler(f"Motivation {tag}.", 4))
        b.new_page()
        b.heading("2 Method")
        b.para(filler(f"Method {tag}.", 8))
        b.para("Figure 1: The reading flow from summary to source.")
        b.new_page()
        b.heading("3 Conclusion")
        b.para(filler(f"Conclusion {tag}.", 4))
        b.heading("References")
        b.lines(
            [
                "[1] A. Author. A paper about papers. Journal of Reading, 2020.",
                "[2] B. Writer. Another study of readers. Proc. Reading, 2021.",
            ],
            gap=20,
        )
        return b.to_bytes()

    return build
