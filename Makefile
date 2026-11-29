# Adal Kodeks — Makefile
# Требуется GNU make. На Windows запускать из Git Bash / WSL.

SHELL := /bin/bash
IMAGE := adal-kodeks
DATA  := $(CURDIR)/data

ifeq ($(OS),Windows_NT)
  VENV_BIN := backend/.venv/Scripts
  PY_BOOT  := py -3.12
else
  VENV_BIN := backend/.venv/bin
  PY_BOOT  := python3.12
endif
PY := $(VENV_BIN)/python

.PHONY: help setup setup-backend setup-frontend test predict docker-build dev-backend dev-frontend validate data-synthetic predict-local

help:
	@echo "make setup        - установить зависимости бэка и фронта"
	@echo "make test         - запустить тесты бэка"
	@echo "make validate     - проверить данные в data/ (схемы, цитаты, реестр)"
	@echo "make data-synthetic - пересоздать синтетические объявления и разметку"
	@echo "make predict      - запустить CLI в Docker на data/"
	@echo "make dev-backend  - запустить API бэка (uvicorn)"
	@echo "make dev-frontend - запустить фронт"

setup: setup-backend setup-frontend

setup-backend:
	@if [ ! -d backend/.venv ]; then \
	  $(PY_BOOT) -m venv backend/.venv 2>/dev/null || python3 -m venv backend/.venv || python -m venv backend/.venv; \
	fi
	$(PY) -m pip install --upgrade pip
	$(PY) -m pip install -r backend/requirements.txt -e backend

setup-frontend:
	@if [ -f frontend/package.json ]; then \
	  cd frontend && npm install; \
	else \
	  echo "[setup-frontend] frontend/package.json ещё нет — фронт не инициализирован, пропускаю."; \
	fi

test:
	@if [ ! -x "$(PY)" ] && [ ! -f "$(PY).exe" ]; then echo "[test] нет backend/.venv — сначала make setup"; exit 0; fi
	cd backend && ../$(PY) -m pytest -q

docker-build:
	docker build --load -t $(IMAGE) backend

predict:
	@if ! command -v docker >/dev/null 2>&1; then echo "[predict] docker не установлен — установите Docker Desktop."; exit 0; fi
	@if [ ! -f data/listings_val.jsonl ] || [ ! -f data/registry.csv ] || [ ! -f data/market_prices.csv ]; then \
	  echo "[predict] в data/ нет входных файлов (listings_val.jsonl, registry.csv, market_prices.csv) — пропускаю."; exit 0; \
	fi
	$(MAKE) docker-build
	docker run --rm -v "$(DATA):/data" $(IMAGE) check \
	  --listings /data/listings_val.jsonl \
	  --registry /data/registry.csv /data/registry_synthetic.csv \
	  --prices /data/market_prices.csv /data/market_prices_synthetic.csv \
	  --out /data/predictions_val.jsonl
	docker run --rm -v "$(DATA):/data" $(IMAGE) validate \
	  --listings /data/listings_val.jsonl --predictions /data/predictions_val.jsonl

predict-local:
	$(PY) -m adal.cli check --listings data/listings_val.jsonl \
	  --registry data/registry.csv data/registry_synthetic.csv \
	  --prices data/market_prices.csv data/market_prices_synthetic.csv \
	  --out data/predictions_val.jsonl
	$(PY) -m adal.cli validate --listings data/listings_val.jsonl --predictions data/predictions_val.jsonl

dev-backend:
	@if [ ! -x "$(PY)" ] && [ ! -f "$(PY).exe" ]; then echo "[dev-backend] нет backend/.venv — сначала make setup"; exit 0; fi
	cd backend && ../$(PY) -m uvicorn api.main:app --reload --port 8000

dev-frontend:
	@if [ ! -f frontend/package.json ]; then echo "[dev-frontend] фронт ещё не инициализирован (нет frontend/package.json) — пропускаю."; exit 0; fi
	cd frontend && npm run dev

validate:
	$(PY_BOOT) data/scripts/validate_data.py

data-synthetic:
	$(PY_BOOT) data/scripts/generate_synthetic.py
	$(PY_BOOT) data/scripts/validate_data.py
