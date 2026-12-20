"""Everything you own in one zip: PDFs, details, highlights and notes, as plain files."""
import json
import re
import sqlite3
import tempfile
import zipfile
from pathlib import Path

from backend.documents import service


def _safe(text: str) -> str:
    return re.sub(r"[^\w\- ]+", "", text).strip()[:60] or "paper"


def _notes_markdown(papers: list[dict], notes: list[dict]) -> str:
    lines = ["# My highlights and notes", ""]
    for paper in papers:
        mine = [n for n in notes if n["paper_id"] == paper["id"]]
        if not mine:
            continue
        lines += [f"## {paper['title']}", ""]
        for n in mine:
            kind = "Highlight" if n["kind"] == "highlight" else "Note"
            lines.append(f"> {n['quote']}")
            if n["note"]:
                lines += ["", n["note"]]
            lines += ["", f"{kind}, page {n['page']}", ""]
    return "\n".join(lines)


def build_export(conn: sqlite3.Connection) -> Path:
    """Write the zip to a temporary file and return its path. The caller removes it."""
    papers = [dict(r) for r in conn.execute("SELECT * FROM papers ORDER BY created_at")]
    notes = [dict(r) for r in conn.execute("SELECT * FROM notes ORDER BY paper_id, page, id")]
    handle = tempfile.NamedTemporaryFile(prefix="twcm-export-", suffix=".zip", delete=False)
    handle.close()
    with zipfile.ZipFile(handle.name, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("library.json", json.dumps(papers, indent=2, ensure_ascii=False))
        z.writestr("notes.json", json.dumps(notes, indent=2, ensure_ascii=False))
        z.writestr("notes.md", _notes_markdown(papers, notes))
        for paper in papers:
            pdf = service.paper_path(paper["id"])
            if pdf.is_file():
                z.write(pdf, f"papers/{_safe(paper['title'])}-{paper['id'][:8]}.pdf")
    return Path(handle.name)
