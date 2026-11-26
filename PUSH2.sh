#!/usr/bin/env bash
# PUSH2.sh — Commits and pushes the test suite, Makefile, and models/ dir.
# Run from ~/Desktop/EdgeLab-Odds:  bash PUSH2.sh

set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"

git config user.email "duvur.kaushik@gmail.com"
git config user.name "Kaushik Duvur"

echo "── Commit 1: test suite ─────────────────────────────────────"
git add tests/
if ! git diff --cached --quiet; then
  git commit -m "$(cat <<'EOF'
test: add full pytest suite (loader, features, odds_api, backtest)

tests/conftest.py     — shared in-memory fixtures, no DB/network required
tests/test_loader.py  — american_to_prob, remove_vig, _make_fight_id
tests/test_features.py — _engineer() covering all 28 feature columns,
                         schema completeness, no-±inf guarantee
tests/test_odds_api.py — odds math + null-price outcome filter regression
tests/test_backtest.py — Kelly fraction bounds, CLV binning, t-test

Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
EOF
)"
  echo "✓ Test commit done"
else
  echo "  (already committed)"
fi

echo ""
echo "── Commit 2: Makefile + models/.gitkeep ─────────────────────"
git add Makefile models/.gitkeep
if ! git diff --cached --quiet; then
  git commit -m "$(cat <<'EOF'
chore: add Makefile and models/.gitkeep

Makefile covers the full pipeline in one place:
  make install / dev-install
  make pipeline  (ingest → features → train → predict → backtest)
  make serve     (Streamlit dashboard)
  make api       (FastAPI backend)
  make test / lint / fmt / clean

models/.gitkeep ensures the models/ directory is tracked by git so
trained .pkl artifacts have a home after the first training run.

Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
EOF
)"
  echo "✓ Makefile commit done"
else
  echo "  (already committed)"
fi

echo ""
echo "── Pushing to origin/main ───────────────────────────────────"
git push origin main

echo ""
echo "════════════════════════════════════════════════════════"
echo " Done! https://github.com/kduvur100/edgelab-odds"
echo "════════════════════════════════════════════════════════"
