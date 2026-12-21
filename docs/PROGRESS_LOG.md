# TWCM (The World of Curious Minds): progress log

Generated from `docs/progress.json`. Change it with `python3 scripts/twcm_log.py`, not by hand.

## Summary

- Updates delivered: **16**
- Updates tested: **4** (pass 1, partial 3, fail 0)
- Updates with feedback: **5**
- Awaiting your test: #005, #006, #007, #008, #009, #010, #011, #012, #013, #014, #015, #016

## References

- **Requirements document:** https://claude.ai/artifact/Nc3pE2jXZrf8FGwJUkJXiv
- **Home page prototype (private until shared):** https://claude.ai/artifact/36o9XGefdmB1vYgqo5X6mJ
- **repository:** https://github.com/Shimu-I/curious-minds

## Update ledger

| # | Title | Delivered | Tested | Result | Feedback items |
| --- | --- | --- | --- | --- | --- |
| 001 | Project foundation | 2026-12-18T20:14+06:00 | 2026-12-18T20:26+06:00 | pass | 1 |
| 002 | Paper library | 2026-12-18T20:14+06:00 | 2026-12-18T20:26+06:00 | partial | 1 |
| 003 | Dissection foundation | 2026-12-19T01:31+06:00 | 2026-12-20T04:50+06:00 | partial | 2 |
| 004 | Parser tuning | 2026-12-20T04:45+06:00 | 2026-12-20T04:50+06:00 | partial | 1 |
| 005 | Readable README | 2026-12-20T04:55+06:00 | not yet | - | 0 |
| 006 | Home page in React and TypeScript, served at / | 2026-12-20T13:22+06:00 | not yet | - | 0 |
| 007 | Home page scales with the screen and uses the full background image | 2026-12-20T13:29+06:00 | not yet | - | 0 |
| 008 | Hero cards float and change colour on hover | 2026-12-20T13:46+06:00 | not yet | - | 0 |
| 009 | Highlights and notes on passages, saved on this computer | 2026-12-20T13:51+06:00 | not yet | - | 0 |
| 010 | Fix: hero cards keep their tilt while floating | 2026-12-20T20:22+06:00 | not yet | - | 0 |
| 011 | Updates tracker: UPDATES.md lists applied and not applied updates | 2026-12-20T20:25+06:00 | not yet | - | 0 |
| 012 | Data safety: database check at start, daily backups, restore, full export | 2026-12-20T20:36+06:00 | not yet | - | 0 |
| 013 | Password sign-in: optional password, sign-in screen, wrong-guess lockout | 2026-12-21T13:21+06:00 | not yet | - | 0 |
| 014 | Fix: header buttons no longer wrap and have no grey fill | 2026-12-21T13:35+06:00 | not yet | - | 0 |
| 015 | Notebook on its own page at #/read, back button, remembered reading position | 2026-12-21T13:56+06:00 | not yet | - | 1 |
| 016 | Fix: readable notebook page, larger text and stronger contrast | 2026-12-21T14:06+06:00 | not yet | - | 0 |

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
- **D-012 Git history belongs to the owner only** (2026-12-19). Commits use the owner's own git name and email with no co-author or tool lines. One commit per update named Update NNN: Title. Delivery scripts and extra virtual environments stay out of git.
- **D-013 The project doc is the home of decisions, features and plans** (2026-12-19). Every decision, feature and plan is also written into the requirements doc, sections 19 to 21, in the same update that introduces it.
- **D-014 Layout rules instead of GROBID for now** (2026-12-19). Sections come from layout rules on PyMuPDF output (font size, boldness, numbering, columns), behind one function, parse_pdf, that can be swapped for a better parser later. GROBID is deferred because it needs an extra service.
- **D-015 Passage text is cleaned, the source stays reachable** (2026-12-19). Hyphenated line ends are joined and lines are merged into paragraphs. Every passage keeps its page and its position (bbox), so the original is always one step away. Known limit: a real hyphen at a line end, as in self-attention, can be removed.
- **D-016 Processing again replaces sections and chunks** (2026-12-19). Sections and passages get new ids when a paper is processed again. Notes and highlights built later must anchor to page and position, never to passage ids, so parser improvements cannot break saved notes.
- **D-017 Processing runs in the background** (2026-12-19). Upload returns at once and processing_status shows pending. A run interrupted by a restart is marked failed and is re-run on request. Papers from before this update are picked up with POST /papers/process-all.
- **D-018 Heading level comes from print size** (2026-12-20). A heading's level is its rank by print size (biggest is level 1, capped at 3). Numbering can only push a heading deeper, never higher, so a small numbered list item such as 1. Chunking stays below the larger heading above it. Abstract, References, Bibliography, Acknowledgements and Appendix are always level 1. Lines that start with a bullet are never headings.
- **D-019 Speed and smoothness are requirements** (2026-12-20). Every feature must be fast and smooth; targets are in section 22 of the project doc and each update reports measured numbers.
- **D-020 Frontend is React and TypeScript** (2026-12-20). The web app is a Vite, React 18 and TypeScript project in frontend/. The built files are served by the backend at / so there is one program to run. Fonts and images are bundled, so the page makes no outside requests.
- **D-021 Home page shows only real numbers** (2026-12-20). Stats on the home page come from the local database. Community posts are labelled Preview and Key Ideas, Notes and the assistant are disabled until they exist.
- **D-022 Home page scales like the design** (2026-12-20). Sizes use rem and the root size follows the window width, so the page keeps the mockup's proportions on any screen. The full background image runs down the whole page instead of a fixed crop.
- **D-023 Notes keep their quote and page** (2026-12-20). Each highlight or note stores the quoted text and page as well as the passage id, so it survives a re-split of the paper. One highlight per passage; notes can be edited and removed.
- **D-024 SQLite stays, with backups and a check** (2026-12-20). One local SQLite file is right for one reader over many years. It is checked at every start, backed up daily and before any upgrade, and everything can be exported as plain files.
- **D-025 One password, stored as a hash** (2026-12-21). The app has one optional password. Only a salted scrypt hash is kept, in data/auth.json. Sign-in uses a signed cookie that lasts 30 days. Five wrong guesses lock sign-in for a minute. Changing the password signs everyone out. Required before the app is reachable from a phone.
- **D-028 Notebook is its own page, position kept in the browser** (2026-12-21). The notebook has its own address (#/read/paper/tab/section) so back, forward, bookmarks and reloads work. The last place is remembered in this browser; with user accounts (D-027) it moves to the server per user.

## Feedback

- Update 001 (2026-12-18T20:26+06:00): Setup, 39 tests, API start, /health and /docs fine on Ubuntu, Python 3.12
- Update 002 (2026-12-18T20:26+06:00): Setup, 39 tests, schema 2, /docs fine. Upload, search, delete not tried by hand
- Update 003 (2026-12-20T04:45+06:00): Real test on a 42-page roadmap PDF: sections and pages were right, but numbered list items came out as level 1 and bullet lines were treated as headings. Fixed in 004.
- Update 003 (2026-12-20T04:50+06:00): 74 tests pass. Real guide PDF: levels and bullets wrong, fixed in 004
- Update 004 (2026-12-20T04:50+06:00): 74 tests pass on my machine. Outline on the guide PDF not rechecked yet
- Update 015 (2026-12-21T14:06+06:00): Notebook page was hard to read: pink paper, grey text, everything scaled too large. Fixed in 016 with a fixed comfortable size and a high-contrast panel that follows the theme.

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
- 2026-12-19T01:31+06:00  Decision D-012: Git history belongs to the owner only
- 2026-12-19T01:31+06:00  Decision D-013: The project doc is the home of decisions, features and plans
- 2026-12-19T01:31+06:00  Decision D-014: Layout rules instead of GROBID for now
- 2026-12-19T01:31+06:00  Decision D-015: Passage text is cleaned, the source stays reachable
- 2026-12-19T01:31+06:00  Decision D-016: Processing again replaces sections and chunks
- 2026-12-19T01:31+06:00  Decision D-017: Processing runs in the background
- 2026-12-19T01:31+06:00  Update 003 delivered: Dissection foundation
- 2026-12-20T04:45+06:00  Decision D-018: Heading level comes from print size
- 2026-12-20T04:45+06:00  Feedback on update 003: Real test on a 42-page roadmap PDF: sections and pages were right, but numbered list items came out as level 1 and bullet lines were treated as headings. Fixed in 004.
- 2026-12-20T04:45+06:00  Update 004 delivered: Parser tuning
- 2026-12-20T04:50+06:00  Update 003 tested: partial (74 tests pass. Real guide PDF: levels and bullets wrong, fixed in 004)
- 2026-12-20T04:50+06:00  Update 004 tested: partial (74 tests pass on my machine. Outline on the guide PDF not rechecked yet)
- 2026-12-20T04:55+06:00  Update 005 delivered: Readable README
- 2026-12-20T13:18+06:00  Decision D-019: Speed and smoothness are requirements
- 2026-12-20T13:22+06:00  Update 006 delivered: Home page in React and TypeScript, served at /
- 2026-12-20T13:22+06:00  Decision D-020: Frontend is React and TypeScript
- 2026-12-20T13:22+06:00  Decision D-021: Home page shows only real numbers
- 2026-12-20T13:29+06:00  Update 007 delivered: Home page scales with the screen and uses the full background image
- 2026-12-20T13:29+06:00  Decision D-022: Home page scales like the design
- 2026-12-20T13:46+06:00  Update 008 delivered: Hero cards float and change colour on hover
- 2026-12-20T13:51+06:00  Update 009 delivered: Highlights and notes on passages, saved on this computer
- 2026-12-20T13:51+06:00  Decision D-023: Notes keep their quote and page
- 2026-12-20T20:22+06:00  Update 010 delivered: Fix: hero cards keep their tilt while floating
- 2026-12-20T20:25+06:00  Update 011 delivered: Updates tracker: UPDATES.md lists applied and not applied updates
- 2026-12-20T20:36+06:00  Update 012 delivered: Data safety: database check at start, daily backups, restore, full export
- 2026-12-20T20:36+06:00  Decision D-024: SQLite stays, with backups and a check
- 2026-12-21T13:21+06:00  Update 013 delivered: Password sign-in: optional password, sign-in screen, wrong-guess lockout
- 2026-12-21T13:21+06:00  Decision D-025: One password, stored as a hash
- 2026-12-21T13:35+06:00  Update 014 delivered: Fix: header buttons no longer wrap and have no grey fill
- 2026-12-21T13:56+06:00  Update 015 delivered: Notebook on its own page at #/read, back button, remembered reading position
- 2026-12-21T13:56+06:00  Decision D-028: Notebook is its own page, position kept in the browser
- 2026-12-21T14:06+06:00  Update 016 delivered: Fix: readable notebook page, larger text and stronger contrast
- 2026-12-21T14:06+06:00  Feedback on update 015: Notebook page was hard to read: pink paper, grey text, everything scaled too large. Fixed in 016 with a fixed comfortable size and a high-contrast panel that follows the theme.
