#!/usr/bin/env bash
# Create the project virtual environment (.venv) and install dependencies.
# Safe to run again: it reuses .venv and only installs what changed.
set -euo pipefail
cd "$(dirname "$0")/.."

PY="${PYTHON:-python3}"

if ! command -v "$PY" >/dev/null 2>&1; then
  echo "python3 was not found. Install it with:"
  echo "  sudo apt update && sudo apt install -y python3 python3-venv python3-pip"
  exit 1
fi

if ! "$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)'; then
  echo "TWCM needs Python 3.10 or newer. Found: $("$PY" --version 2>&1)"
  echo "On Ubuntu 20.04 install a newer one, for example: sudo apt install -y python3.11 python3.11-venv"
  echo "then run: PYTHON=python3.11 bash scripts/setup_env.sh"
  exit 1
fi

if ! "$PY" -c 'import venv, ensurepip' >/dev/null 2>&1; then
  echo "The venv module is missing. Install it with:"
  echo "  sudo apt update && sudo apt install -y python3-venv python3-pip"
  exit 1
fi

if [ ! -d .venv ]; then
  echo "Creating .venv with $("$PY" --version 2>&1)"
  "$PY" -m venv .venv
fi

.venv/bin/python -m pip install --upgrade pip
.venv/bin/pip install -r requirements-dev.txt

echo
echo "Environment ready. Activate it with:  source .venv/bin/activate"
echo "Run the tests with:                   make test"
echo "Start the API with:                   make run"
