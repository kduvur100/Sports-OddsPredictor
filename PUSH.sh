#!/usr/bin/env bash
# PUSH.sh — Sets up this directory as the edgelab-odds git repo and pushes new features.
#
# Run from ~/Desktop/EdgeLab-Odds:
#   bash PUSH.sh
#
# What it does:
#   1. Clones the existing GitHub repo to get the git history
#   2. Merges that history with the files already in this directory
#   3. Commits each new feature separately
#   4. Pushes to GitHub

set -euo pipefail

REPO_URL="https://github.com/kduvur100/edgelab-odds.git"
DIR="$(cd "$(dirname "$0")" && pwd)"

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  edgelab-odds push script"
echo "  Dir: $DIR"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

cd "$DIR"

# Step 1: Set up git if not already done
if [ ! -d ".git" ]; then
  echo ""
  echo "── Fetching git history from GitHub…"
  TMPDIR=$(mktemp -d)
  git clone "$REPO_URL" "$TMPDIR/base" --depth=1
  cp -r "$TMPDIR/base/.git" "$DIR/.git"
  rm -rf "$TMPDIR"
  echo "✓ Git history fetched"
else
  echo "✓ Git already initialised"
fi

git config user.email "duvur.kaushik@gmail.com"
git config user.name "Kaushik Duvur"
git remote set-url origin "$REPO_URL" 2>/dev/null || true

echo ""
echo "── Current git status:"
git status --short
echo ""

# Step 2: Commit 1 — model/train.py
echo "── Commit 1: model/train.py ─────────────────────────────"
git add src/edgelab_odds/model/__init__.py src/edgelab_odds/model/train.py
if ! git diff --cached --quiet; then
  git commit -m "$(cat <<'EOF'
feat(model): add ML ensemble training with CV + calibration

- Logistic Regression, Random Forest, XGBoost trained on features table
- 5-fold stratified CV with accuracy, AUC, log-loss scoring
- CalibratedClassifierCV (isotonic) wrapping the soft-voting ensemble
- Individual + ensemble pkl artifacts saved to models/
- Training run metadata written to model_runs table

Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
EOF
)"
  echo "✓ Commit 1 done"
else
  echo "  (model/train.py already committed — skipping)"
fi

# Step 3: Commit 2 — model/predict.py
echo ""
echo "── Commit 2: model/predict.py ───────────────────────────"
git add src/edgelab_odds/model/predict.py
if ! git diff --cached --quiet; then
  git commit -m "$(cat <<'EOF'
feat(model): add prediction module for scoring upcoming card

- Loads latest calibrated pkl from models/
- predict_card() scores upcoming fights; predict_fights() scores all
- Computes CLV (model prob - market no-vig prob) per fight
- Writes calibrated probabilities + CLV to predictions table
- CLI: python -m edgelab_odds.model.predict [--all] [--model PATH]

Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
EOF
)"
  echo "✓ Commit 2 done"
else
  echo "  (model/predict.py already committed — skipping)"
fi

# Step 4: Commit 3 — backtest/simulate.py
echo ""
echo "── Commit 3: backtest/simulate.py ──────────────────────"
git add src/edgelab_odds/backtest/__init__.py src/edgelab_odds/backtest/simulate.py
if ! git diff --cached --quiet; then
  git commit -m "$(cat <<'EOF'
feat(backtest): add flat / Kelly / fractional-Kelly ROI simulation

- Three strategies: flat unit, full Kelly, half-Kelly
- Kelly fraction capped at 25% bankroll to limit blow-up risk
- Computes ROI, win rate, max drawdown over predictions table
- Results written to backtest_results table
- CLI: python -m edgelab_odds.backtest.simulate [--run-id UUID]

Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
EOF
)"
  echo "✓ Commit 3 done"
else
  echo "  (backtest/simulate.py already committed — skipping)"
fi

# Step 5: Commit 4 — backtest/clv.py
echo ""
echo "── Commit 4: backtest/clv.py ────────────────────────────"
git add src/edgelab_odds/backtest/clv.py
if ! git diff --cached --quiet; then
  git commit -m "$(cat <<'EOF'
feat(backtest): add closing-line value analysis

- CLV per fight: model_prob_red - closing_no_vig_prob_red
- Overall mean CLV with t-test significance test
- Breakdown by weight class and title vs non-title bouts
- Accuracy bucketed by CLV quartile
- CLI: python -m edgelab_odds.backtest.clv [--run-id UUID]

Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
EOF
)"
  echo "✓ Commit 4 done"
else
  echo "  (backtest/clv.py already committed — skipping)"
fi

# Step 6: Commit 5 — app.py
echo ""
echo "── Commit 5: app.py (Streamlit dashboard) ───────────────"
git add app.py
if ! git diff --cached --quiet; then
  git commit -m "$(cat <<'EOF'
feat(app): add Streamlit dashboard (5 sections)

app.py — run with: streamlit run app.py

Sections:
1. Upcoming Card  — per-fight prob bars, model pick, market comparison, CLV
2. Model Performance — CV scores, monthly accuracy trend, calibration curve
3. Backtest ROI  — flat / Kelly / fractional-Kelly metrics, all runs table
4. CLV Analysis  — distribution, cumulative curve, accuracy-by-CLV-bucket
5. Fight History — searchable/filterable fight log

Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
EOF
)"
  echo "✓ Commit 5 done"
else
  echo "  (app.py already committed — skipping)"
fi

# Step 7: Commit 6 — bug fixes + pyproject.toml deps
echo ""
echo "── Commit 6: bug fixes + deps ───────────────────────────"
git add src/edgelab_odds/features/build.py \
        src/edgelab_odds/ingest/loader.py \
        src/edgelab_odds/ingest/refresh.py \
        src/edgelab_odds/odds/odds_api.py \
        sql/schema.sql \
        pyproject.toml 2>/dev/null || true
if ! git diff --cached --quiet; then
  git commit -m "$(cat <<'EOF'
fix: apply all bug fixes and add streamlit+scipy deps

Bug fixes:
- features/build.py: fix streak diffs (use raw corner columns)
- features/build.py: replace redundant sig_str_absorbed_est with
  sig_str_output_score_dif (volume × accuracy differential)
- features/build.py: use np.where for win-method rates (not clip)
- features/build.py: clamp log_odds_ratio ±inf to NaN
- ingest/loader.py: use DuckDB-compatible INSERT syntax
- ingest/refresh.py: fix INSERT OR IGNORE → ON CONFLICT DO NOTHING
- odds/odds_api.py: filter null-price outcomes before index access
- sql/schema.sql: rename sig_str_absorbed_est → sig_str_output_score_dif

Deps:
- pyproject.toml: add streamlit>=1.32.0 and scipy>=1.12.0

Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
EOF
)"
  echo "✓ Commit 6 done"
else
  echo "  (all files already committed — skipping)"
fi

# Step 8: Push
echo ""
echo "── Pushing to origin/main ──────────────────────────────"
git push origin main
echo ""
echo "════════════════════════════════════════════════════════"
echo " Done! Check: https://github.com/kduvur100/edgelab-odds"
echo "════════════════════════════════════════════════════════"
