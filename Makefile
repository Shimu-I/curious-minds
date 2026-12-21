.PHONY: setup run test lint fmt log web web-dev web-test updates backup backups restore export password password-off

setup:
	bash scripts/setup_env.sh

run:
	.venv/bin/uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000

test:
	.venv/bin/pytest

lint:
	.venv/bin/ruff check .

fmt:
	.venv/bin/ruff check --fix .

log:
	python3 scripts/twcm_log.py show

web:
	cd frontend && npm ci && npm run build

web-dev:
	cd frontend && npm run dev

web-test:
	cd frontend && npm run typecheck && npm test

updates:
	python3 scripts/updates_status.py

backup:
	.venv/bin/python scripts/data_tools.py backup

backups:
	.venv/bin/python scripts/data_tools.py list

restore:
	.venv/bin/python scripts/data_tools.py restore $(FILE)

export:
	.venv/bin/python scripts/data_tools.py export

password:
	.venv/bin/python scripts/data_tools.py password

password-off:
	.venv/bin/python scripts/data_tools.py password-off
