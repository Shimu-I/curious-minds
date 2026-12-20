import json
import subprocess
import sys
from pathlib import Path

from scripts.updates_status import load_applied, render

CATALOG = [
    {"id": "001", "title": "One", "what": "first"},
    {"id": "002", "title": "Two", "what": "second"},
    {"id": "003", "title": "Three", "what": "third"},
]


def test_render_separates_applied_from_not_applied():
    text = render(CATALOG, {"001", "002"})
    assert "**2 applied, 1 not applied.**" in text
    assert "Next to apply: **003 Three**." in text
    assert "| 001 One | Applied | first |" in text
    assert "| 003 Three | Not applied | third |" in text


def test_render_when_everything_is_applied():
    text = render(CATALOG, {"001", "002", "003"})
    assert "0 not applied" in text and "Next to apply" not in text


def test_load_applied_reads_the_script_log(tmp_path):
    log = tmp_path / "applied.txt"
    log.write_text("001 2026-12-17T10:00:00+00:00 Foundation\n\n002 2026-12-18 Library\n")
    assert load_applied(log) == {"001", "002"}
    assert load_applied(tmp_path / "missing.txt") == set()


def test_script_writes_updates_md(tmp_path):
    (tmp_path / "docs").mkdir()
    (tmp_path / ".twcm").mkdir()
    (tmp_path / "docs" / "updates.json").write_text(json.dumps(CATALOG))
    (tmp_path / ".twcm" / "applied.txt").write_text("001 now One\n")
    script = Path(__file__).resolve().parent.parent / "scripts" / "updates_status.py"
    subprocess.run([sys.executable, str(script), "--root", str(tmp_path)], check=True)
    out = (tmp_path / "UPDATES.md").read_text()
    assert "1 applied, 2 not applied" in out


def test_real_catalog_is_complete_and_ordered():
    path = Path(__file__).resolve().parent.parent / "docs" / "updates.json"
    ids = [u["id"] for u in json.loads(path.read_text())]
    assert ids == sorted(ids) and len(set(ids)) == len(ids)
