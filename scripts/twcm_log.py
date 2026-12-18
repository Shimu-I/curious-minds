#!/usr/bin/env python3
"""TWCM progress log.

Single source of truth: docs/progress.json
Human-readable view:    docs/PROGRESS_LOG.md (regenerated on every change)

Commands
  delivered ID "Title"            record that an update was delivered
  tested ID pass|fail|partial ["note"]   record your test result
  feedback ID "text"              record feedback on an update
  decision ID "Title" "Detail"    record a decision (idempotent by ID)
  reference KEY "Value"           record a reference link or fact
  note "text"                     add a free activity-log line
  show                            print the summary
  render                          regenerate PROGRESS_LOG.md only

Use --root PATH to point at another project folder (default: this repo).
"""
import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

RESULTS = ("pass", "fail", "partial")


def now():
    return datetime.now().astimezone().isoformat(timespec="minutes")


def load(path):
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {
        "project": "TWCM (The World of Curious Minds)",
        "references": {},
        "decisions": [],
        "updates": [],
        "activity": [],
    }


def save(data, root):
    docs = root / "docs"
    docs.mkdir(parents=True, exist_ok=True)
    (docs / "progress.json").write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (docs / "PROGRESS_LOG.md").write_text(render(data), encoding="utf-8")


def find_update(data, uid):
    for u in data["updates"]:
        if u["id"] == uid:
            return u
    return None


def log(data, text):
    data["activity"].append({"at": now(), "text": text})


def stats(data):
    ups = data["updates"]
    tested = [u for u in ups if u.get("result")]
    return {
        "delivered": len(ups),
        "tested": len(tested),
        "passed": sum(1 for u in tested if u["result"] == "pass"),
        "failed": sum(1 for u in tested if u["result"] == "fail"),
        "partial": sum(1 for u in tested if u["result"] == "partial"),
        "with_feedback": sum(1 for u in ups if u.get("feedback")),
        "awaiting": [u["id"] for u in ups if not u.get("result")],
    }


def cell(text):
    return str(text).replace("|", "\\|").replace("\n", " ")


def render(data):
    s = stats(data)
    out = [f"# {data['project']}: progress log", ""]
    out.append(
        "Generated from `docs/progress.json`. "
        "Change it with `python3 scripts/twcm_log.py`, not by hand."
    )
    out.append("")
    out.append("## Summary")
    out.append("")
    out.append(f"- Updates delivered: **{s['delivered']}**")
    out.append(
        f"- Updates tested: **{s['tested']}** "
        f"(pass {s['passed']}, partial {s['partial']}, fail {s['failed']})"
    )
    out.append(f"- Updates with feedback: **{s['with_feedback']}**")
    out.append(
        "- Awaiting your test: "
        + (", ".join(f"#{i}" for i in s["awaiting"]) if s["awaiting"] else "none")
    )
    out.append("")
    if data["references"]:
        out.append("## References")
        out.append("")
        for k, v in data["references"].items():
            out.append(f"- **{k}:** {v}")
        out.append("")
    out.append("## Update ledger")
    out.append("")
    out.append("| # | Title | Delivered | Tested | Result | Feedback items |")
    out.append("| --- | --- | --- | --- | --- | --- |")
    for u in data["updates"]:
        out.append(
            "| {id} | {title} | {d} | {t} | {r} | {f} |".format(
                id=u["id"],
                title=cell(u["title"]),
                d=u["delivered"],
                t=u.get("tested_on") or "not yet",
                r=u.get("result") or "-",
                f=len(u.get("feedback", [])),
            )
        )
    out.append("")
    out.append("## Decisions")
    out.append("")
    for d in data["decisions"]:
        out.append(f"- **{d['id']} {d['title']}** ({d['date']}). {d['detail']}")
    out.append("")
    fb = [(u, f) for u in data["updates"] for f in u.get("feedback", [])]
    if fb:
        out.append("## Feedback")
        out.append("")
        for u, f in fb:
            out.append(f"- Update {u['id']} ({f['at']}): {f['text']}")
        out.append("")
    out.append("## Activity log")
    out.append("")
    for a in data["activity"]:
        out.append(f"- {a['at']}  {a['text']}")
    out.append("")
    return "\n".join(out)


def build_parser():
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument("--root", default=str(Path(__file__).resolve().parent.parent))
    sub = p.add_subparsers(dest="cmd", required=True)
    commands = {
        "delivered": [("id", {}), ("title", {})],
        "tested": [
            ("id", {}),
            ("result", {"choices": RESULTS}),
            ("note", {"nargs": "?", "default": ""}),
        ],
        "feedback": [("id", {}), ("text", {})],
        "decision": [("id", {}), ("title", {}), ("detail", {})],
        "reference": [("key", {}), ("value", {})],
        "note": [("text", {})],
        "show": [],
        "render": [],
    }
    for name, arguments in commands.items():
        parser = sub.add_parser(name)
        for arg_name, options in arguments:
            parser.add_argument(arg_name, **options)
    return p


def main(argv=None):
    p = build_parser()
    args = p.parse_args(argv)

    root = Path(args.root)
    path = root / "docs" / "progress.json"
    data = load(path)

    if args.cmd == "show":
        print(render(data))
        return 0
    if args.cmd == "render":
        save(data, root)
        print("Regenerated docs/PROGRESS_LOG.md")
        return 0

    if args.cmd == "delivered":
        u = find_update(data, args.id)
        if u is None:
            data["updates"].append({
                "id": args.id, "title": args.title,
                "delivered": now(), "tested_on": None, "result": None, "feedback": [],
            })
            log(data, f"Update {args.id} delivered: {args.title}")
        else:
            u["title"] = args.title
    elif args.cmd == "tested":
        u = find_update(data, args.id)
        if u is None:
            print(f"No update {args.id} in the ledger.", file=sys.stderr)
            return 1
        u["result"] = args.result
        u["tested_on"] = now()
        if args.note:
            u.setdefault("feedback", []).append({"at": now(), "text": args.note})
        suffix = f" ({args.note})" if args.note else ""
        log(data, f"Update {args.id} tested: {args.result}{suffix}")
    elif args.cmd == "feedback":
        u = find_update(data, args.id)
        if u is None:
            print(f"No update {args.id} in the ledger.", file=sys.stderr)
            return 1
        u.setdefault("feedback", []).append({"at": now(), "text": args.text})
        log(data, f"Feedback on update {args.id}: {args.text}")
    elif args.cmd == "decision":
        existing = next((d for d in data["decisions"] if d["id"] == args.id), None)
        if existing:
            existing.update({"title": args.title, "detail": args.detail})
        else:
            data["decisions"].append(
                {"id": args.id, "title": args.title, "detail": args.detail, "date": now()[:10]}
            )
            log(data, f"Decision {args.id}: {args.title}")
    elif args.cmd == "reference":
        data["references"][args.key] = args.value
    elif args.cmd == "note":
        log(data, args.text)

    save(data, root)
    print("Logged. See docs/PROGRESS_LOG.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
