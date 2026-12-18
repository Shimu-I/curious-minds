import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "twcm_log.py"


def run(root, *args):
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--root", str(root), *args],
        capture_output=True,
        text=True,
    )


def load(root):
    return json.loads((root / "docs" / "progress.json").read_text(encoding="utf-8"))


def test_delivered_then_tested_updates_counts(tmp_path):
    assert run(tmp_path, "delivered", "001", "Foundation").returncode == 0
    assert run(tmp_path, "delivered", "002", "Library").returncode == 0
    assert run(tmp_path, "tested", "001", "pass", "worked first time").returncode == 0
    data = load(tmp_path)
    assert [u["id"] for u in data["updates"]] == ["001", "002"]
    assert data["updates"][0]["result"] == "pass"
    md = (tmp_path / "docs" / "PROGRESS_LOG.md").read_text(encoding="utf-8")
    assert "Updates delivered: **2**" in md
    assert "Updates tested: **1**" in md
    assert "Awaiting your test: #002" in md


def test_delivering_twice_does_not_duplicate(tmp_path):
    run(tmp_path, "delivered", "001", "Foundation")
    run(tmp_path, "delivered", "001", "Foundation")
    assert len(load(tmp_path)["updates"]) == 1


def test_decisions_are_idempotent_by_id(tmp_path):
    run(tmp_path, "decision", "D-001", "Name", "TWCM")
    run(tmp_path, "decision", "D-001", "Name", "TWCM, reworded")
    decisions = load(tmp_path)["decisions"]
    assert len(decisions) == 1 and decisions[0]["detail"] == "TWCM, reworded"


def test_unknown_update_is_rejected(tmp_path):
    result = run(tmp_path, "tested", "999", "pass")
    assert result.returncode == 1
    assert "No update 999" in result.stderr
