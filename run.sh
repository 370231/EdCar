#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -d .venv ]; then
  /opt/homebrew/bin/python3.12 -m venv .venv
  .venv/bin/pip install -r requirements.txt
fi

if [ ! -f data/cars.db ]; then
  .venv/bin/python scripts/seed.py
fi

exec .venv/bin/uvicorn app.main:app --reload --port 8000
