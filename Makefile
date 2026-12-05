PYTHON ?= python3.12
VENV := .venv
PIP := $(VENV)/bin/python -m pip
PY := $(VENV)/bin/python
PNPM ?= pnpm

.PHONY: setup lock migrate dev-api dev-web worker test test-python test-web test-e2e lint build compose-up compose-down download-sample import-match evaluate backup

setup:
	$(PYTHON) -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -e '.[dev]'
	cd apps/web && $(PNPM) install --frozen-lockfile

lock:
	$(PIP) freeze --exclude-editable | LC_ALL=C sort > requirements.lock

migrate:
	$(VENV)/bin/alembic upgrade head

dev-api:
	OMNIPITCH_ENV=development $(VENV)/bin/uvicorn app.main:app --reload --port 8000

dev-web:
	cd apps/web && $(PNPM) dev

worker:
	$(PY) -m omnipitch_worker.main

test: test-python test-web

test-python:
	$(VENV)/bin/pytest

test-web:
	cd apps/web && $(PNPM) run typecheck && $(PNPM) test && $(PNPM) run build

test-e2e:
	cd apps/web && PLAYWRIGHT_BROWSERS_PATH=$$PWD/.playwright $(PNPM) run test:e2e

lint:
	$(VENV)/bin/ruff check packages services scripts tests

build:
	cd apps/web && $(PNPM) run build
	$(PY) -m build

compose-up:
	docker compose up --build -d

compose-down:
	docker compose down

download-sample:
	$(PY) scripts/download_samples.py --match-id $${MATCH_ID:?set MATCH_ID} --accept-attribution

import-match:
	$(PY) scripts/import_match.py $${DESCRIPTOR:?set DESCRIPTOR}

evaluate:
	$(PY) scripts/evaluate.py

backup:
	$(PY) scripts/backup_restore.py backup --database-url "$${OMNIPITCH_DATABASE_URL:?set OMNIPITCH_DATABASE_URL}" --output-dir backups
