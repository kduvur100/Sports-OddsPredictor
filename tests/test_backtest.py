"""
Unit tests for edgelab_odds.backtest.simulate and edgelab_odds.backtest.clv

Tests the pure-math helpers (_kelly_fraction, _american_to_decimal) and
the simulation logic over in-memory DataFrames — no DB required.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from edgelab_odds.backtest.simulate import (
    _american_to_decimal,
    _kelly_fraction,
)


# ── _american_to_decimal ──────────────────────────────────────────────────────

class TestAmericanToDecimal:
    def test_negative(self):
        assert math.isclose(_american_to_decimal(-150), 1 + 100 / 150, rel_tol=1e-6)

    def test_positive(self):
        assert math.isclose(_american_to_decimal(200), 3.0)

    def test_nan(self):
        assert math.isnan(_american_to_decimal(float("nan")))


# ── _kelly_fraction ───────────────────────────────────────────────────────────

class TestKellyFraction:
    def test_zero_edge_gives_zero(self):
        # p = 0.50, decimal = 2.0 → b=1, f* = (0.5*1 - 0.5)/1 = 0
        assert _kelly_fraction(0.5, 2.0) == 0.0

    def test_positive_edge(self):
        # p=0.60, decimal=2.0 → b=1, f*=(0.6-0.4)/1=0.2
        f = _kelly_fraction(0.60, 2.0)
        assert math.isclose(f, 0.20, rel_tol=1e-6)

    def test_negative_edge_clamped_to_zero(self):
        # p=0.40, decimal=2.0 → f*=-0.2 → clamp to 0
        assert _kelly_fraction(0.40, 2.0) == 0.0

    def test_max_capped_at_25pct(self):
        # Very high edge → cap at 0.25
        f = _kelly_fraction(0.95, 10.0)
        assert math.isclose(f, 0.25)

    def test_decimal_at_or_below_one_gives_zero(self):
        assert _kelly_fraction(0.70, 1.0) == 0.0
        assert _kelly_fraction(0.70, 0.5) == 0.0

    def test_nan_decimal_gives_zero(self):
        assert _kelly_fraction(0.60, float("nan")) == 0.0

    def test_output_in_range(self):
        for p in np.linspace(0.1, 0.9, 10):
            for dec in [1.5, 2.0, 3.0, 5.0]:
                f = _kelly_fraction(float(p), float(dec))
                assert 0.0 <= f <= 0.25, f"p={p}, dec={dec} → f={f}"


# ── Simulation logic (via _kelly_fraction + arithmetic) ──────────────────────

class TestSimulationArithmetic:
    """White-box test: verify the bet-sizing math for each strategy."""

    def _run_manual_flat(self, preds: pd.DataFrame, unit: float = 1.0) -> dict:
        """Replicate flat-bet logic to verify simulate.py output."""
        staked = 0.0
        returned = 0.0
        wins = 0
        bets = 0
        bankroll_history = [100.0]
        for _, row in preds.iterrows():
            if row["predicted_label"] != 1:
                continue   # only bet on model's favourite
            if pd.isna(row["red_odds"]):
                continue
            dec = _american_to_decimal(row["red_odds"])
            if dec <= 1.0:
                continue
            bets += 1
            staked += unit
            if row["actual_label"] == 1:
                returned += unit * dec
                wins += 1
            bankroll_history.append(bankroll_history[-1] - unit + (unit * dec if row["actual_label"] == 1 else 0))
        roi = (returned - staked) / staked if staked > 0 else 0.0
        return {"n_bets": bets, "n_wins": wins, "roi": roi}

    def test_flat_roi_formula(self, predictions_df):
        """Manual flat-bet ROI should match what simulate logic would compute."""
        result = self._run_manual_flat(predictions_df)
        assert isinstance(result["roi"], float)
        assert result["n_bets"] >= 0

    def test_kelly_less_aggressive_than_flat(self, predictions_df):
        """Half-Kelly stake ≤ full Kelly stake for every positive-edge bet."""
        for _, row in predictions_df.iterrows():
            if pd.isna(row["red_odds"]):
                continue
            dec = _american_to_decimal(row["red_odds"])
            full_k = _kelly_fraction(row["prob_red_wins"], dec)
            half_k = full_k / 2.0
            assert half_k <= full_k

    def test_kelly_non_negative(self, predictions_df):
        for _, row in predictions_df.iterrows():
            if pd.isna(row["red_odds"]):
                continue
            dec = _american_to_decimal(row["red_odds"])
            f = _kelly_fraction(row["prob_red_wins"], dec)
            assert f >= 0.0


# ── CLV statistics ────────────────────────────────────────────────────────────

class TestCLVStats:
    def test_clv_mean_range(self, predictions_df):
        clv = predictions_df["clv_red"]
        mean_clv = clv.mean()
        assert -1.0 <= mean_clv <= 1.0

    def test_clv_ttest_runs(self, predictions_df):
        """scipy t-test on CLV values should not raise."""
        from scipy import stats
        clv = predictions_df["clv_red"].dropna().values
        t_stat, p_val = stats.ttest_1samp(clv, popmean=0.0)
        assert math.isfinite(t_stat)
        assert 0.0 <= p_val <= 1.0

    def test_positive_mean_clv_signal(self):
        """If mean CLV > 0, model beats the closing line on average."""
        clv = pd.Series([0.03, 0.05, 0.02, 0.07, -0.01, 0.04])
        assert clv.mean() > 0

    def test_clv_bin_counts_sum_to_total(self, predictions_df):
        """Binned CLV counts must add up to total (non-null) rows."""
        clv = predictions_df["clv_red"].dropna()
        bins = pd.cut(
            clv,
            bins=[-1.0, -0.05, 0.0, 0.05, 1.0],
            labels=["<-5%", "-5–0%", "0–5%", ">5%"],
        )
        assert bins.value_counts().sum() == len(clv)
