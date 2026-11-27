# edgelab-odds — developer convenience targets
# Usage: make <target>

.PHONY: help install dev-install ingest features train predict backtest clv serve api test lint fmt clean

PYTHON := python
SRC    := src/edgelab_odds

help:
	@echo ""
	@echo "  edgelab-odds Makefile"
	@echo "  ─────────────────────────────────────────────────────"
	@echo "  Setup"
	@echo "    install       Install package (runtime deps only)"
	@echo "    dev-install   Install package + dev deps (pytest, ruff, mypy)"
	@echo ""
	@echo "  Pipeline (run in order)"
	@echo "    ingest        Load ufc-master.csv into DuckDB"
	@echo "    features      Build feature table from fights"
	@echo "    train         Train calibrated ML ensemble"
	@echo "    predict       Score upcoming card"
	@echo "    backtest      Run flat / Kelly / fractional-Kelly simulation"
	@echo "    clv           Print closing-line value analysis"
	@echo ""
	@echo "  Servers"
	@echo "    serve         Launch Streamlit dashboard (port 8501)"
	@echo "    api           Launch FastAPI backend (port 8000, with reload)"
	@echo ""
	@echo "  Dev"
	@echo "    test          Run test suite with coverage"
	@echo "    lint          Ruff lint check"
	@echo "    fmt           Ruff auto-format"
	@echo "    clean         Remove __pycache__, .pyc, coverage artefacts"
	@echo ""

# ── Setup ──────────────────────────────────────────────────────────────────────

install:
	pip install -e .

dev-install:
	pip install -e ".[dev]"

# ── Pipeline ───────────────────────────────────────────────────────────────────

ingest:
	$(PYTHON) -m edgelab_odds.ingest.loader

ingest-replace:
	$(PYTHON) -m edgelab_odds.ingest.loader --replace

features:
	$(PYTHON) -m edgelab_odds.features.build

features-replace:
	$(PYTHON) -m edgelab_odds.features.build --replace

train:
	$(PYTHON) -m edgelab_odds.model.train

train-dry:
	$(PYTHON) -m edgelab_odds.model.train --dry-run

predict:
	$(PYTHON) -m edgelab_odds.model.predict

predict-all:
	$(PYTHON) -m edgelab_odds.model.predict --all

backtest:
	$(PYTHON) -m edgelab_odds.backtest.simulate

clv:
	$(PYTHON) -m edgelab_odds.backtest.clv

# Full pipeline in one shot (requires ufc-master.csv in data/)
pipeline: ingest features train predict-all backtest
	@echo "✓ Full pipeline complete"

# ── Servers ────────────────────────────────────────────────────────────────────

serve:
	streamlit run app.py

api:
	uvicorn edgelab_odds.api.main:app --reload --port 8000

# ── Live refresh (requires ODDS_API_KEY in .env) ───────────────────────────────

refresh:
	$(PYTHON) -m edgelab_odds.ingest.refresh

refresh-dry:
	$(PYTHON) -m edgelab_odds.ingest.refresh --dry-run

# ── Odds ───────────────────────────────────────────────────────────────────────

odds:
	$(PYTHON) -m edgelab_odds.odds.odds_api --fetch

# ── Dev tools ──────────────────────────────────────────────────────────────────

test:
	pytest tests/ -v --tb=short

test-cov:
	pytest tests/ --cov=edgelab_odds --cov-report=term-missing --cov-report=html

lint:
	ruff check $(SRC) tests/

fmt:
	ruff format $(SRC) tests/

typecheck:
	mypy $(SRC)

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null; true
	find . -name "*.pyc" -delete 2>/dev/null; true
	rm -rf .coverage htmlcov/ .mypy_cache/ .ruff_cache/ dist/ build/ *.egg-info/
	@echo "✓ Cleaned"
