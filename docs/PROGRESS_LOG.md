# TWCM (The World of Curious Minds): progress log

Generated from `docs/progress.json`. Change it with `python3 scripts/twcm_log.py`, not by hand.

## Summary

- Updates delivered: **2**
- Updates tested: **2** (pass 1, partial 1, fail 0)
- Updates with feedback: **2**
- Awaiting your test: none

## References

- **Requirements document:** https://claude.ai/artifact/Nc3pE2jXZrf8FGwJUkJXiv
- **Home page prototype (private until shared):** https://claude.ai/artifact/36o9XGefdmB1vYgqo5X6mJ

## Update ledger

| # | Title | Delivered | Tested | Result | Feedback items |
| --- | --- | --- | --- | --- | --- |
| 001 | Project foundation | 2026-12-18T20:14+06:00 | 2026-12-18T20:26+06:00 | pass | 1 |
| 002 | Paper library | 2026-12-18T20:14+06:00 | 2026-12-18T20:26+06:00 | partial | 1 |

## Decisions

- **D-001 Project name** (2026-12-18). The project is called TWCM, The World of Curious Minds.
- **D-002 Local first, no frontier APIs** (2026-12-18). Document processing, AI inference, indexing and personal data stay on the user's machine. The community layer is optional, online and comes later.
- **D-003 Requirements document is the reference** (2026-12-18). All building follows the TWCM requirements document. Any scope change is recorded here as a decision.
- **D-004 Stack** (2026-12-18). Python and FastAPI backend, SQLite with ordered migrations, modular monolith. React and TypeScript frontend arrives in a later update.
- **D-005 Delivery workflow** (2026-12-18). One numbered update script at a time, applied in order. Each update is tested by the user and feedback is recorded before the next update starts.
- **D-006 CI/CD** (2026-12-18). GitHub Actions. CI runs lint and tests on every push and pull request. A v* tag runs a release that publishes a tested source bundle. No server deployment, because the app runs locally.
- **D-007 Prototype role** (2026-12-18). The published home page prototype is a visual reference. The real frontend follows the backend library features, starting in a later update.
- **D-008 Duplicate handling** (2026-12-18). An exact duplicate (same SHA-256 of the file) is rejected with a link to the existing paper. A different file with the same DOI is accepted with a warning, because it may be a newer version.
- **D-009 Original files are kept untouched** (2026-12-18). Each upload is stored as data/papers/ID.pdf, named by id and never by the uploaded name, so a hostile file name cannot escape the folder. The database holds details only. The original PDF can always be opened again.
- **D-010 Metadata is best effort and editable** (2026-12-18). Title comes from clean PDF metadata, else the largest text on page one, else the file name. DOI is found on the first two pages. Authors come from PDF metadata only. Year is never guessed. Everything can be corrected with PATCH.
- **D-011 Upload limits** (2026-12-18). 50 MB by default, changed with TWCM_MAX_UPLOAD_MB. Password protected PDFs are rejected for now with a clear message. Scanned PDFs are accepted but not read by OCR until a later update.

## Feedback

- Update 001 (2026-12-18T20:26+06:00): Setup, 39 tests, API start, /health and /docs fine on Ubuntu, Python 3.12
- Update 002 (2026-12-18T20:26+06:00): Setup, 39 tests, schema 2, /docs fine. Upload, search, delete not tried by hand

## Activity log

- 2026-12-18T20:14+06:00  Decision D-001: Project name
- 2026-12-18T20:14+06:00  Decision D-002: Local first, no frontier APIs
- 2026-12-18T20:14+06:00  Decision D-003: Requirements document is the reference
- 2026-12-18T20:14+06:00  Decision D-004: Stack
- 2026-12-18T20:14+06:00  Decision D-005: Delivery workflow
- 2026-12-18T20:14+06:00  Decision D-006: CI/CD
- 2026-12-18T20:14+06:00  Decision D-007: Prototype role
- 2026-12-18T20:14+06:00  Update 001 delivered: Project foundation
- 2026-12-18T20:14+06:00  Decision D-008: Duplicate handling
- 2026-12-18T20:14+06:00  Decision D-009: Original files are kept untouched
- 2026-12-18T20:14+06:00  Decision D-010: Metadata is best effort and editable
- 2026-12-18T20:14+06:00  Decision D-011: Upload limits
- 2026-12-18T20:14+06:00  Update 002 delivered: Paper library
- 2026-12-18T20:26+06:00  Update 001 tested: pass (Setup, 39 tests, API start, /health and /docs fine on Ubuntu, Python 3.12)
- 2026-12-18T20:26+06:00  Update 002 tested: partial (Setup, 39 tests, schema 2, /docs fine. Upload, search, delete not tried by hand)
