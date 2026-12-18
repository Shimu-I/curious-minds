# TWCM (The World of Curious Minds): progress log

Generated from `docs/progress.json`. Change it with `python3 scripts/twcm_log.py`, not by hand.

## Summary

- Updates delivered: **1**
- Updates tested: **0** (pass 0, partial 0, fail 0)
- Updates with feedback: **0**
- Awaiting your test: #001

## References

- **Requirements document:** https://claude.ai/artifact/Nc3pE2jXZrf8FGwJUkJXiv
- **Home page prototype (private until shared):** https://claude.ai/artifact/36o9XGefdmB1vYgqo5X6mJ

## Update ledger

| # | Title | Delivered | Tested | Result | Feedback items |
| --- | --- | --- | --- | --- | --- |
| 001 | Project foundation | 2026-12-18T20:25+06:00 | not yet | - | 0 |

## Decisions

- **D-001 Project name** (2026-12-18). The project is called TWCM, The World of Curious Minds.
- **D-002 Local first, no frontier APIs** (2026-12-18). Document processing, AI inference, indexing and personal data stay on the user's machine. The community layer is optional, online and comes later.
- **D-003 Requirements document is the reference** (2026-12-18). All building follows the TWCM requirements document. Any scope change is recorded here as a decision.
- **D-004 Stack** (2026-12-18). Python and FastAPI backend, SQLite with ordered migrations, modular monolith. React and TypeScript frontend arrives in a later update.
- **D-005 Delivery workflow** (2026-12-18). One numbered update script at a time, applied in order. Each update is tested by the user and feedback is recorded before the next update starts.
- **D-006 CI/CD** (2026-12-18). GitHub Actions. CI runs lint and tests on every push and pull request. A v* tag runs a release that publishes a tested source bundle. No server deployment, because the app runs locally.
- **D-007 Prototype role** (2026-12-18). The published home page prototype is a visual reference. The real frontend follows the backend library features, starting in a later update.

## Activity log

- 2026-12-18T20:25+06:00  Decision D-001: Project name
- 2026-12-18T20:25+06:00  Decision D-002: Local first, no frontier APIs
- 2026-12-18T20:25+06:00  Decision D-003: Requirements document is the reference
- 2026-12-18T20:25+06:00  Decision D-004: Stack
- 2026-12-18T20:25+06:00  Decision D-005: Delivery workflow
- 2026-12-18T20:25+06:00  Decision D-006: CI/CD
- 2026-12-18T20:25+06:00  Decision D-007: Prototype role
- 2026-12-18T20:25+06:00  Update 001 delivered: Project foundation
