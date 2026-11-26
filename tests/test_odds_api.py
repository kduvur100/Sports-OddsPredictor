"""
Unit tests for edgelab_odds.odds.odds_api

Tests the pure-math helpers (american_to_decimal, american_to_implied,
no_vig_probs, normalise_odds) and the null-price outcome filter — no network
calls required.
"""
from __future__ import annotations

import math

import numpy as np
import pytest

from edgelab_odds.odds.odds_api import (
    american_to_decimal,
    american_to_implied,
    no_vig_probs,
    normalise_odds,
)


# ── american_to_decimal ───────────────────────────────────────────────────────

class TestAmericanToDecimal:
    def test_negative_odds(self):
        # -150 → (100/150) + 1 = 1.6667
        assert math.isclose(american_to_decimal(-150), 1 + 100 / 150, rel_tol=1e-6)

    def test_positive_odds(self):
        # +200 → (200/100) + 1 = 3.0
        assert math.isclose(american_to_decimal(200), 3.0)

    def test_even_money(self):
        assert math.isclose(american_to_decimal(100), 2.0)

    def test_nan_passthrough(self):
        assert math.isnan(american_to_decimal(float("nan")))

    def test_always_above_one(self):
        for odds in [-100, -200, -400, 100, 200, 400]:
            assert american_to_decimal(odds) > 1.0


# ── american_to_implied ───────────────────────────────────────────────────────

class TestAmericanToImplied:
    def test_favourite(self):
        # -150 → 150/250 = 0.60
        assert math.isclose(american_to_implied(-150), 150 / 250, rel_tol=1e-6)

    def test_underdog(self):
        # +200 → 100/300 ≈ 0.3333
        assert math.isclose(american_to_implied(200), 100 / 300, rel_tol=1e-6)

    def test_nan_passthrough(self):
        assert math.isnan(american_to_implied(float("nan")))


# ── no_vig_probs ──────────────────────────────────────────────────────────────

class TestNoVigProbs:
    def test_sums_to_one(self):
        a, b = no_vig_probs(0.60, 0.45)
        assert math.isclose(a + b, 1.0, rel_tol=1e-9)

    def test_zero_total(self):
        a, b = no_vig_probs(0.0, 0.0)
        assert math.isnan(a) and math.isnan(b)

    def test_nan_total(self):
        a, b = no_vig_probs(float("nan"), 0.5)
        assert math.isnan(a)

    def test_direction_preserved(self):
        a, b = no_vig_probs(0.60, 0.45)
        assert a > b


# ── normalise_odds ────────────────────────────────────────────────────────────

def _make_event(odds_a: int, odds_b: int, name_a: str = "Fighter A",
                name_b: str = "Fighter B", null_price: bool = False) -> dict:
    """Build a minimal raw event dict as returned by the-odds-api."""
    outcomes = [
        {"name": name_a, "price": odds_a},
        {"name": name_b, "price": None if null_price else odds_b},
    ]
    return {
        "id": "evt001",
        "sport_key": "mma_mixed_martial_arts",
        "commence_time": "2024-04-13T22:00:00Z",
        "bookmakers": [{
            "key": "draftkings",
            "markets": [{"key": "h2h", "outcomes": outcomes}],
        }],
    }


class TestNormaliseOdds:
    def test_basic_row(self):
        raw = [_make_event(-150, 130)]
        df = normalise_odds(raw)
        assert len(df) == 1
        row = df.iloc[0]
        assert math.isclose(row["no_vig_a"] + row["no_vig_b"], 1.0, rel_tol=1e-6)

    def test_null_price_outcome_skipped(self):
        """Event with one null-price outcome should be dropped entirely."""
        raw = [_make_event(-150, 130, null_price=True)]
        df = normalise_odds(raw)
        # Only one outcome has a price → fewer than 2 valid → row dropped
        assert df.empty

    def test_no_bookmakers_skipped(self):
        raw = [{"id": "x", "bookmakers": [], "commence_time": "2024-04-13T00:00:00Z"}]
        df = normalise_odds(raw)
        assert df.empty

    def test_multiple_events(self):
        raw = [
            _make_event(-200, 170, "Jon Jones", "Stipe Miocic"),
            _make_event(120, -140, "Sean O'Malley", "Merab Dvalishvili"),
        ]
        df = normalise_odds(raw)
        assert len(df) == 2

    def test_no_vig_sums_to_one_all_rows(self):
        raw = [
            _make_event(-150, 130),
            _make_event(-300, 240),
            _make_event(105, -125),
        ]
        df = normalise_odds(raw)
        totals = df["no_vig_a"] + df["no_vig_b"]
        assert all(abs(totals - 1.0) < 1e-6)

    def test_favourite_has_higher_no_vig(self):
        raw = [_make_event(-200, 170)]
        df = normalise_odds(raw)
        # -200 is the favourite → no_vig_a > no_vig_b after sorting
        assert df["no_vig_a"].iloc[0] > df["no_vig_b"].iloc[0]
