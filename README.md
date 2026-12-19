# TWCM: The World of Curious Minds

Read a research paper the way you would explore a place, not the way you would audit a spreadsheet.

TWCM takes a PDF, splits it into sections and passages, and keeps every passage linked to its page and
position in the original. Nothing is rewritten behind your back and nothing leaves your computer: there
are no paid or cloud AI services, and your papers, notes and progress stay on your machine.

> **Status: early build.** The backend works and is tested. The reading screen comes next.

## What works today

| Feature | State |
| --- | --- |
| Upload a PDF, reject duplicates and damaged files, keep the original untouched | Working |
| Library: list, search, edit title, authors, DOI and reading status, delete | Working |
| Dissection: title, sections and passages, each with page and position | Working |
| Reader screen, notes, highlights and progress | Planned |
| Explanations and questions answered by a small local model, with sources | Planned |
| Connections between papers, share cards for social posts | Planned |

## Try it

You need Ubuntu (or any Linux or macOS with Python 3.10 or newer) and git.

```bash
git clone https://github.com/Shimu-I/curious-minds.git
cd curious-minds
bash scripts/setup_env.sh    # creates .venv and installs everything
make test                    # runs the automated tests
make run                     # starts the app at http://127.0.0.1:8000
```

Open http://127.0.0.1:8000/docs. Every endpoint can be tried there: choose **Try it out**, pick a PDF,
press **Execute**. Or use the command line:

```bash
curl -F "file=@some_paper.pdf" http://127.0.0.1:8000/papers      # note the "id" in the answer
curl http://127.0.0.1:8000/papers/ID/outline                      # the sections, in reading order
curl "http://127.0.0.1:8000/papers/ID/chunks?page=2"              # passages on page 2
```

No paper at hand? `.venv/bin/python scripts/make_sample_pdf.py` writes a small made-up one to `samples/`.

## What dissection gives you

After an upload the paper is processed in the background, usually in well under a second for a typical
paper. The outline looks like this (an example, with the indentation showing the level):

```text
Front matter
Abstract
1 Introduction
2 Related Work
  2.1 Reading tools
3 Method
4 Conclusion
References
```

Each section holds passages of three kinds: `paragraph`, `caption` and `reference`. A passage carries:

- `page` and `page_end`: where it is in the PDF
- `bbox`: its position on the page, as left, top, right, bottom in PDF points
- `content`: its text, with line breaks mended and words split by hyphens joined

Running headers, footers and page numbers are removed, and two-column pages are read left column first.
The PDF file itself is never changed.

## Endpoints

| Method and path | What it does |
| --- | --- |
| `POST /papers` | Upload a PDF. Processing starts in the background |
| `GET /papers` | List papers. Filters: `q` (title, authors, DOI), `reading_status`, `limit`, `offset` |
| `GET /papers/{id}` | One paper's details |
| `PATCH /papers/{id}` | Correct title, authors, DOI, year, or set reading status |
| `DELETE /papers/{id}` | Remove the paper, its sections and its stored file |
| `GET /papers/{id}/file` | Open the original PDF |
| `GET /papers/{id}/processing` | Status (`pending`, `processing`, `done`, `failed`), warnings and counts |
| `POST /papers/{id}/process` | Process again. The new sections replace the old ones |
| `POST /papers/process-all` | Process papers that have no result or a failed one. Add `?force=true` to redo all |
| `GET /papers/{id}/outline` | Sections with level, title, first and last page, number of passages |
| `GET /papers/{id}/sections/{section_id}` | One section with all its passages |
| `GET /papers/{id}/chunks` | Passages. Filters: `page`, `kind`, `section_id`, `q`, `limit`, `offset` |
| `GET /health` | Is the app running, and which database version |

The upload limit is 50 MB. Change it with the `TWCM_MAX_UPLOAD_MB` setting. Your data lives in `data/`
(or the folder named by `TWCM_DATA_DIR`) and is never committed to git.

## Known limits

- Scanned PDFs have no text to read. They are accepted and flagged with a `no_text_layer` warning; reading
  them needs OCR, which comes later.
- Formulas, tables and the contents of figures are not interpreted.
- A real hyphen at the end of a line, as in "self-attention", can be joined into "selfattention".
- The section finder uses layout rules, tuned on a few documents so far. If a paper's outline looks wrong,
  please open an issue and attach the outline.

## Project layout

| Folder | Purpose |
| --- | --- |
| `backend/` | The app: API, database, configuration |
| `backend/parsing/` | Reads a PDF and finds its title, sections and passages |
| `backend/documents/` | Storing papers and their sections |
| `tests/` | Automated tests |
| `scripts/` | Environment setup and the progress-log tool |
| `docs/` | [Progress log](docs/PROGRESS_LOG.md): every update, decision and test result |
| `data/` | Your papers and database (ignored by git) |
| `.github/workflows/` | Tests on every pull request; a tagged release publishes a source bundle |

## How the project is built

Work arrives in small numbered updates. Each one is a script, `twcm-update-NNN.sh`, that adds or replaces
files and records itself in the progress log. Every update is tested, reviewed in a pull request and
merged as one commit.

```bash
bash twcm-update-NNN.sh --dry-run    # show what would change, write nothing
bash twcm-update-NNN.sh              # apply it
python3 scripts/twcm_log.py show     # what has been delivered and tested
```

Speed and smoothness are part of the definition of done: slow work runs in the background, results are
stored instead of recomputed, and each update reports measured timings.

## What comes next

1. A reader screen: outline on the side, one section at a time, jump to the original page.
2. Notes, highlights and reading progress, saved as you go.
3. Explanations and questions answered by a small local model, always with the source passage.
4. Search across your library, connections between papers, share cards.
