"""
Unit tests for edgelab_odds.ingest.loader

Tests the pure-math helpers (american_to_prob, remove_vig, _make_fight_id)
without touching the database.
"""
from __future__ import annotations

import math

import pytest

from edgelab_odds.ingest.loader import _make_fight_id, american_to_prob, remove_vig


# ── american_to_prob ──────────────────────────────────────────────────────────

class TestAmericanToProb:
    def test_negative_favourite(self):
        # -150 → 150/250 = 0.60
        assert math.isclose(american_to_prob(-150), 150 / 250, rel_tol=1e-6)

    def test_positive_underdog(self):
        # +130 → 100/230 ≈ 0.4348
        assert math.isclose(american_to_prob(130), 100 / 230, rel_tol=1e-6)

    def test_even_money(self):
        # +100 → 100/200 = 0.50
        assert math.isclose(american_to_prob(100), 0.50, rel_tol=1e-6)

    def test_heavy_favourite(self):
        # -400 → 400/500 = 0.80
        assert math.isclose(american_to_prob(-400), 0.80, rel_tol=1e-6)

    def test_nan_input(self):
        import math
        result = american_to_prob(float("nan"))
        assert math.isnan(result)

    def test_prob_in_zero_one(self):
        for odds in [-100, -200, -400, 100, 200, 400]:
            p = american_to_prob(odds)
            assert 0.0 < p < 1.0, f"odds={odds} → p={p} out of (0,1)"


# ── remove_vig ────────────────────────────────────────────────────────────────

class TestRemoveVig:
    def test_sums_to_one(self):
        p_r, p_b = remove_vig(0.60, 0.45)   # vig = 0.05
        assert math.isclose(p_r + p_b, 1.0, rel_tol=1e-9)

    def test_no_vig_passthrough(self):
        p_r, p_b = remove_vig(0.5, 0.5)
        assert math.isclose(p_r, 0.5, rel_tol=1e-9)
        assert math.isclose(p_b, 0.5, rel_tol=1e-9)

    def test_zero_total_returns_nan(self):
        import math
        p_r, p_b = remove_vig(0.0, 0.0)
        assert math.isnan(p_r) and math.isnan(p_b)

    def test_preserves_direction(self):
        """Favourite stays favourite after vig removal."""
        p_r, p_b = remove_vig(0.60, 0.45)
        assert p_r > p_b

    def test_roundtrip_moneyline(self):
        """Full pipeline: -150 / +130 → no-vig probabilities sum to 1."""
        raw_r = american_to_prob(-150)
        raw_b = american_to_prob(130)
        p_r, p_b = remove_vig(raw_r, raw_b)
        assert math.isclose(p_r + p_b, 1.0, rel_tol=1e-9)
        assert p_r > p_b   # -150 is the favourite


# ── _make_fight_id ────────────────────────────────────────────────────────────

class TestMakeFightId:
    def test_deterministic(self):
        a = _make_fight_id("2024-04-13", "Jon Jones", "Stipe Miocic")
        b = _make_fight_id("2024-04-13", "Jon Jones", "Stipe Miocic")
        assert a == b

    def test_case_insensitive(self):
        a = _make_fight_id("2024-04-13", "Jon Jones", "Stipe Miocic")
        b = _make_fight_id("2024-04-13", "JON JONES", "STIPE MIOCIC")
        assert a == b

    def test_different_fighters_different_id(self):
        a = _make_fight_id("2024-04-13", "Jon Jones", "Stipe Miocic")
        b = _make_fight_id("2024-04-13", "Jon Jones", "Francis Ngannou")
        assert a != b

    def test_different_dates_different_id(self):
        a = _make_fight_id("2024-04-13", "Jon Jones", "Stipe Miocic")
        b = _make_fight_id("2025-01-18", "Jon Jones", "Stipe Miocic")
        assert a != b

    def test_length(self):
        fid = _make_fight_id("2024-04-13", "Jon Jones", "Stipe Miocic")
        assert len(fid) == 12

    def test_whitespace_stripped(self):
        a = _make_fight_id("2024-04-13", "Jon Jones", "Stipe Miocic")
        b = _make_fight_id("2024-04-13", "  Jon Jones  ", "  Stipe Miocic  ")
        assert a == b
