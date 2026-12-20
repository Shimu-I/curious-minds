#!/usr/bin/env python3
"""Write UPDATES.md: every update that was handed out and whether it is applied here.

Reads docs/updates.json (the list of updates) and .twcm/applied.txt (written by each update
script when it finishes). Run by every update script, or by hand: make updates
"""
import argparse
import json
from pathlib import Path


def load_applied(path: Path) -> set[str]:
    if not path.is_file():
        return set()
    ids = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if parts:
            ids.add(parts[0])
    return ids


def render(catalog: list[dict], applied: set[str]) -> str:
    done = [u for u in catalog if u["id"] in applied]
    todo = [u for u in catalog if u["id"] not in applied]
    lines = [
        "# TWCM updates",
        "",
        "Every update that was handed out, and whether it is applied in this folder.",
        "This file is rewritten by each update script. Do not edit it by hand.",
        "",
        f"**{len(done)} applied, {len(todo)} not applied.**",
    ]
    if todo:
        lines.append(f"Next to apply: **{todo[0]['id']} {todo[0]['title']}**.")
    lines += ["", "| Update | Status | What it does |", "| --- | --- | --- |"]
    for u in catalog:
        status = "Applied" if u["id"] in applied else "Not applied"
        lines.append(f"| {u['id']} {u['title']} | {status} | {u['what']} |")
    lines += [
        "",
        "An update counts as applied when its script finished here. Merging on GitHub is separate:",
        "check `git log` or the pull request list for that.",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="project folder")
    args = parser.parse_args()
    root = Path(args.root)
    catalog = json.loads((root / "docs" / "updates.json").read_text(encoding="utf-8"))
    text = render(catalog, load_applied(root / ".twcm" / "applied.txt"))
    (root / "UPDATES.md").write_text(text, encoding="utf-8")
    print("UPDATES.md written")


if __name__ == "__main__":
    main()
