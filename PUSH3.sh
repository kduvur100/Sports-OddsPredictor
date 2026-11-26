#!/usr/bin/env bash
# PUSH3.sh — Commits and pushes the utils/, sports/, UFC feature improvements
# Run from ~/Desktop/EdgeLab-Odds:  bash PUSH3.sh

set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"

git config user.email "duvur.kaushik@gmail.com"
git config user.name "Kaushik Duvur"

# ── Commit 1: utils/odds.py ───────────────────────────────────────────────────
echo "── Commit 1: utils/odds.py (centralized odds math) ─────────"
git add src/edgelab_odds/utils/
if ! git diff --cached --quiet; then
  git commit -m "$(cat <<'EOF'
refactor(utils): centralize all American-odds math in utils/odds.py

Previously american_to_prob / american_to_decimal / remove_vig /
kelly_fraction were copy-pasted across ingest/loader.py, odds/odds_api.py,
and backtest/simulate.py.

New module: src/edgelab_odds/utils/odds.py
  - american_to_decimal / american_to_implied (= american_to_prob)
  - remove_vig / no_vig_probs (alias)
  - kelly_fraction(prob, decimal, cap=0.25)
  - half_kelly(prob, decimal)
  - overround(probs) / implied_vig_pct(probs)

Each consuming module now imports from utils.odds and keeps a backward-
compatible shim so callers don't need to change their import paths.

Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
EOF
)"
  echo "✓ Commit 1 done"
else
  echo "  (already committed)"
fi

# ── Commit 2: sports registry ─────────────────────────────────────────────────
echo ""
echo "── Commit 2: sports/ registry (base + ufc) ──────────────────"
git add src/edgelab_odds/sports/
if ! git diff --cached --quiet; then
  git commit -m "$(cat <<'EOF'
feat(sports): add multi-sport registry for future expansion

src/edgelab_odds/sports/base.py
  - SportConfig dataclass: name, display_name, feature_cols, target_col,
    odds_sport_key, csv_url, db_prefix, extra
  - register() / get_sport() / list_sports() registry API

src/edgelab_odds/sports/ufc.py
  - Registers UFC as the first sport
  - WEIGHT_CLASSES dict: all active UFC divisions → weight limit in lbs
  - WEIGHT_CLASS_ORD dict: ordinal encoding (1=Women's SW … 13=HW)
  - UFC_FEATURE_COLS: canonical ordered list of all 38 feature columns

Adding a new sport later (e.g. NFL):
  # sports/nfl.py
  from edgelab_odds.sports import SportConfig, register
  NFL = register(SportConfig(name="nfl", ...))

Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
EOF
)"
  echo "✓ Commit 2 done"
else
  echo "  (already committed)"
fi

# ── Commit 3: UFC feature improvements ───────────────────────────────────────
echo ""
echo "── Commit 3: UFC feature improvements ───────────────────────"
git add src/edgelab_odds/features/build.py sql/schema.sql \
        tests/test_features.py tests/conftest.py \
        tests/test_sports_registry.py \
        src/edgelab_odds/ingest/loader.py \
        src/edgelab_odds/odds/odds_api.py \
        src/edgelab_odds/backtest/simulate.py
if ! git diff --cached --quiet; then
  git commit -m "$(cat <<'EOF'
feat(features): add weight-class, finish-rate, and title-exp features

Three new UFC-specific feature columns (schema.sql updated):

  finish_rate_dif     — (red KO+sub)/red_wins − (blue KO+sub)/blue_wins
                        Positive = Red more likely to finish; nan if 0 wins.

  weight_class_ord    — Ordinal encoding of weight class (1–13),
  weight_limit_lbs    — Weight-class limit in lbs (115–265),
                        both sourced from sports/ufc.WEIGHT_CLASSES.

  title_fight_exp_dif — red_total_title_bouts − blue_total_title_bouts;
                        fighters with big-fight experience tend to perform
                        better under championship-round pressure.

Also: features/build.py now imports odds helpers from utils.odds (no
duplicate math); consuming modules updated with backward-compat shims.

Tests updated: conftest fixtures include weight_class + title_bout fields;
test_features.py covers all new columns; test_sports_registry.py added.

Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
EOF
)"
  echo "✓ Commit 3 done"
else
  echo "  (already committed)"
fi

# ── Push ──────────────────────────────────────────────────────────────────────
echo ""
echo "── Pushing to origin/main ───────────────────────────────────"
git push origin main

echo ""
echo "════════════════════════════════════════════════════════"
echo " Done! https://github.com/kduvur100/edgelab-odds"
echo "════════════════════════════════════════════════════════"
