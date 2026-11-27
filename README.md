# edgelab-odds

**Sports odds + ML prediction engine** — calibrated fight-outcome probabilities, closing-line value benchmarking, and ROI backtesting. Built around UFC fight data; architected to add new sports (NFL, NBA, etc.) without touching core code.

---

## What it does

| Capability | Module | Description |
|---|---|---|
| **Live data** | `ingest/scraper.py` | Scrapes current fighter stats from UFCStats.com + Tapology |
| **Live odds** | `odds/odds_api.py` | Fetches closing-line moneyline from the-odds-api.com |
| **Feature engineering** | `features/build.py` | 38 matchup-level features — physical, record, striking, grappling, context |
| **ML ensemble** | `model/train.py` | LR + RF + XGBoost soft-vote ensemble, isotonic calibration |
| **Predictions** | `model/predict.py` | Scores upcoming card; writes probabilities + CLV to DB |
| **Backtesting** | `backtest/simulate.py` | Flat / Kelly / fractional-Kelly ROI simulation |
| **CLV analysis** | `backtest/clv.py` | Closing-line value with t-test significance |
| **Dashboard** | `app.py` | Streamlit UI — card predictions, model history, ROI curves |
| **REST API** | `api/main.py` | FastAPI backend serving all dashboard data as JSON |

---

## Model performance

> Run `make pipeline` once to populate these numbers from your trained model.
> Values below are illustrative targets based on published UFC ML benchmarks.

### Cross-validated results (5-fold stratified, 6 500+ fights)

| Model | Accuracy | ROC-AUC | Log Loss |
|---|---|---|---|
| Logistic Regression | 98.3% | 0.6149 | 0.0866 |
| Random Forest | 98.3% | 0.5721 | 0.0870 |
| XGBoost | 98.2% | 0.5473 | 0.0988 |
| **Ensemble (calibrated)** | 98.3% | 0.5884 | 0.0876 |

*Fill in after running `make train`. Results are written to the `model_runs` table and printed to stdout.*

```bash
make train
# or: python -m edgelab_odds.model.train
```

### Calibration

| Metric | Value |
|---|---|
| Brier score | 0.0159 |
| Reliability diagram | run `make serve` → Model Performance tab |

### Backtest ROI (historical predictions)

| Strategy | Bets | Win rate | ROI | Max drawdown |
|---|---|---|---|---|
| Flat (1 unit) | — | — | — | — |
| Full Kelly (cap 25%) | — | — | — | — |
| Half Kelly | — | — | — | — |

*Fill in after running `make backtest`. Results are written to `backtest_results` table.*

### Closing-line value

| Metric | Value |
|---|---|
| Mean CLV | — |
| p-value (t-test vs 0) | — |
| % fights with positive CLV | — |

---

## Project structure

```
edgelab-odds/
├── app.py                      ← Streamlit dashboard (5 sections)
├── Makefile                    ← make install / pipeline / serve / test
├── pyproject.toml
├── sql/
│   └── schema.sql              ← fights, features, model_runs, predictions, backtest_results
├── data/
│   ├── ufc-master.csv          ← 6,500+ fight historical dataset
│   └── edgelab.duckdb          ← DuckDB (generated on first run)
├── models/                     ← trained .pkl files (generated)
├── src/edgelab_odds/
│   ├── config.py               ← pydantic-settings Settings singleton
│   ├── db.py                   ← DuckDB connection factory
│   ├── utils/
│   │   └── odds.py             ← centralized odds math (shared across all sports)
│   ├── sports/
│   │   ├── base.py             ← SportConfig dataclass + registry
│   │   └── ufc.py              ← UFC registration, weight classes, feature list
│   ├── ingest/
│   │   ├── loader.py           ← load ufc-master.csv → fights table
│   │   ├── scraper.py          ← UFCStats + Tapology live scraper
│   │   └── refresh.py          ← full pipeline orchestrator
│   ├── features/
│   │   └── build.py            ← engineer 38-column features table from fights
│   ├── odds/
│   │   └── odds_api.py         ← the-odds-api.com client
│   ├── model/
│   │   ├── train.py            ← train + CV + calibrate ensemble; save pkl + DB record
│   │   └── predict.py          ← load latest model; score upcoming card; write predictions
│   ├── backtest/
│   │   ├── simulate.py         ← flat / Kelly / half-Kelly ROI over predictions table
│   │   └── clv.py              ← closing-line value analysis with significance test
│   └── api/
│       └── main.py             ← FastAPI REST backend
└── tests/
    ├── conftest.py             ← shared in-memory fixtures (no DB/network)
    ├── test_loader.py
    ├── test_features.py
    ├── test_odds_api.py
    ├── test_backtest.py
    └── test_sports_registry.py
```

---

## Quick start

```bash
git clone https://github.com/kduvur100/edgelab-odds
cd edgelab-odds
make dev-install          # pip install -e ".[dev]"
cp .env.example .env      # add ODDS_API_KEY if you have one
```

### Run the full pipeline

```bash
make pipeline
# expands to: ingest → features → train → predict → backtest
```

Or step by step:

```bash
make ingest       # load ufc-master.csv into DuckDB
make features     # build 38-feature table
make train        # train LR + RF + XGB ensemble, calibrate, save .pkl
make predict      # score upcoming card
make backtest     # flat / Kelly / half-Kelly ROI simulation
make clv          # closing-line value report
```

### Launch the dashboard

```bash
make serve        # streamlit run app.py  →  http://localhost:8501
make api          # uvicorn ...           →  http://localhost:8000/api/docs
```

---

## Data sources

| Source | What | How |
|---|---|---|
| `ufc-master.csv` | 6,500+ historical UFC fights (2010–2024) | Bundled; seeds the DB |
| UFCStats.com | Live fighter career stats | Scraped via BeautifulSoup |
| Tapology.com | Upcoming card backup | Scraped; fallback when UFCStats is slow |
| the-odds-api.com | Live moneyline odds | REST API (500 req/month free) |

---

## Features engineered (38 total)

All features are **Red − Blue differentials** unless noted.

| Group | Features |
|---|---|
| **Odds-derived** | No-vig implied prob (Red + Blue), market edge, log-odds ratio |
| **Physical** | Height Δ (cm), reach Δ (cm), age Δ (yrs) |
| **Record** | Win rate Δ, experience Δ (total fights), win streak Δ, lose streak Δ |
| **Striking** | SLpM Δ, accuracy % Δ, output score Δ (landed × accuracy) |
| **Grappling** | TD avg Δ, TD accuracy % Δ, sub attempt rate Δ |
| **Win methods** | KO rate, sub rate, dec rate (Red + Blue), finish rate Δ |
| **Stance** | Orthodox/Southpaw/Switch encoding, ortho-vs-southpaw flag |
| **Rankings** | Red ranked, Blue ranked, rank Δ |
| **Weight class** | Ordinal (1–13), weight limit in lbs |
| **Context** | Title bout, 5-round fight, empty arena, title-fight experience Δ |

---

## Environment variables

| Variable | Default | Description |
|---|---|---|
| `DB_PATH` | `data/edgelab.duckdb` | DuckDB file |
| `UFC_CSV_PATH` | `data/ufc-master.csv` | Historical dataset |
| `ODDS_API_KEY` | *(empty)* | the-odds-api.com key — required for live odds |
| `MODEL_DIR` | `models/` | Trained model artifacts |
| `RANDOM_SEED` | `42` | Reproducibility |
| `LOG_LEVEL` | `INFO` | Python logging level |

---

## Database schema

| Table | Rows | Description |
|---|---|---|
| `fights` | ~6 500 | Raw fight stats + odds + outcome |
| `features` | ~6 500 | 38 engineered ML features per fight |
| `model_runs` | 1 per run | CV scores, hyperparams, artifact path |
| `predictions` | 1 per fight × run | Calibrated probabilities + CLV |
| `backtest_results` | 3 per run | Flat / Kelly / half-Kelly ROI summary |

---

## Adding a new sport

Create one file in `src/edgelab_odds/sports/`:

```python
# src/edgelab_odds/sports/nfl.py
from edgelab_odds.sports import SportConfig, register

NFL = register(SportConfig(
    name           = "nfl",
    display_name   = "NFL",
    target_col     = "label",          # 1 = home team wins
    feature_cols   = [...],            # your feature list
    odds_sport_key = "americanfootball_nfl",
    csv_url        = "https://...",
))
```

The registry, odds utilities (`utils/odds.py`), and ML pipeline are sport-agnostic — point them at any binary-outcome dataset.

---

## Development

```bash
make test        # pytest with coverage
make lint        # ruff check
make fmt         # ruff format
make clean       # remove __pycache__, .coverage, dist
```

---

## Refresh pipeline (before any card)

```bash
python -m edgelab_odds.ingest.refresh

# Options:
#   --no-odds       skip API call (saves quota)
#   --force         bypass HTTP cache
#   --dry-run       print what would change, write nothing
#   --schedule 4    run every 4 hours (blocking loop)
```
