# TWCM: The World of Curious Minds

A local-first reading companion that turns a research paper into an interactive, source-linked learning
experience. No frontier-model APIs: processing, indexing and your notes stay on your machine.

The product reference is the TWCM requirements document (see References in the log). Build progress, decisions
and test results live in [docs/PROGRESS_LOG.md](docs/PROGRESS_LOG.md).

## Quick start (Ubuntu)

```bash
sudo apt update && sudo apt install -y python3 python3-venv python3-pip git
bash scripts/setup_env.sh      # creates .venv and installs dependencies
make test                      # runs the automated tests
make run                       # API at http://127.0.0.1:8000  (docs at /docs, health at /health)
```

## How updates work

The project is built in numbered updates. Each update is one script, `twcm-update-NNN.sh`, that you run from
the project folder. It writes new files, backs up any file it replaces into `.twcm-backups/update-NNN/`, and
records itself in the progress log. Updates must be applied in order.

```bash
bash twcm-update-NNN.sh --dry-run   # show what would change, write nothing
bash twcm-update-NNN.sh             # apply it
```

After you test an update, record the result so the log stays accurate:

```bash
python3 scripts/twcm_log.py tested NNN pass "what you checked"
python3 scripts/twcm_log.py feedback NNN "anything you want changed"
python3 scripts/twcm_log.py show
```

## Layout

| Folder | Purpose |
| --- | --- |
| `backend/` | FastAPI app, configuration, SQLite and migrations |
| `data/` | Your papers, extracted text, indexes and database (ignored by git) |
| `tests/` | Automated tests |
| `scripts/` | Environment setup and the progress-log tool |
| `docs/` | Progress log and project documents |
| `.github/workflows/` | CI (tests on every push) and release (tag to publish a bundle) |
