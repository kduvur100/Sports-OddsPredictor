"""
Shared pytest fixtures for edgelab-odds tests.

All fixtures build DataFrames in memory — no database or internet required.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest


# ── Minimal fights DataFrame ──────────────────────────────────────────────────

def _fights_row(
    fight_id: str = "abc123",
    red_odds: float = -150,
    blue_odds: float = 130,
    label: int = 1,
    red_wins: int = 10,
    blue_wins: int = 8,
    red_losses: int = 2,
    blue_losses: int = 3,
    **kwargs,
) -> dict:
    defaults = dict(
        fight_id=fight_id,
        label=label,
        red_odds=red_odds,
        blue_odds=blue_odds,
        red_wins=red_wins,
        blue_wins=blue_wins,
        red_losses=red_losses,
        blue_losses=blue_losses,
        red_avg_sig_str_landed=5.2,
        blue_avg_sig_str_landed=4.1,
        red_avg_sig_str_pct=0.52,
        blue_avg_sig_str_pct=0.48,
        red_avg_sub_att=1.1,
        blue_avg_sub_att=0.9,
        red_avg_td_landed=2.3,
        blue_avg_td_landed=1.5,
        red_avg_td_pct=0.44,
        blue_avg_td_pct=0.38,
        red_wins_ko=4,
        blue_wins_ko=3,
        red_wins_sub=2,
        blue_wins_sub=1,
        red_wins_dec_unanimous=3,
        blue_wins_dec_unanimous=4,
        red_wins_dec_split=1,
        blue_wins_dec_split=0,
        red_wins_dec_majority=0,
        blue_wins_dec_majority=0,
        red_wins_tko_doc=0,
        blue_wins_tko_doc=0,
        red_height_cms=183.0,
        blue_height_cms=180.0,
        red_reach_cms=193.0,
        blue_reach_cms=185.0,
        red_age=28.5,
        blue_age=30.1,
        red_current_win_streak=3,
        blue_current_win_streak=1,
        red_current_lose_streak=0,
        blue_current_lose_streak=1,
        red_stance="Orthodox",
        blue_stance="Southpaw",
        title_bout=False,
        number_of_rounds=3,
        empty_arena=False,
        r_match_wc_rank=5.0,
        b_match_wc_rank=np.nan,
        weight_class="Lightweight",
        red_total_title_bouts=1,
        blue_total_title_bouts=0,
    )
    defaults.update(kwargs)
    return defaults


@pytest.fixture
def one_fight_df() -> pd.DataFrame:
    """Single fight row for unit tests."""
    return pd.DataFrame([_fights_row()])


@pytest.fixture
def multi_fight_df() -> pd.DataFrame:
    """Five-fight DataFrame covering various edge cases."""
    rows = [
        _fights_row("f001", red_odds=-200, blue_odds=170, label=1),
        _fights_row("f002", red_odds=120,  blue_odds=-140, label=0),
        # Fighter with 0 wins (nan win-method rates)
        _fights_row("f003", red_wins=0, blue_wins=0, red_losses=0, blue_losses=0, label=1),
        # Southpaw vs Orthodox
        _fights_row("f004", red_odds=-110, blue_odds=-110, label=1,
                    red_stance="Southpaw", blue_stance="Orthodox"),
        # Heavy favourite
        _fights_row("f005", red_odds=-400, blue_odds=320, label=1),
    ]
    return pd.DataFrame(rows)


@pytest.fixture
def predictions_df() -> pd.DataFrame:
    """Mock predictions table rows for backtest tests."""
    rng = np.random.default_rng(42)
    n = 20
    prob_red = rng.uniform(0.3, 0.8, size=n)
    actual = (rng.random(n) < prob_red).astype(int)
    return pd.DataFrame({
        "pred_id":        [f"pred_{i:03d}" for i in range(n)],
        "fight_id":       [f"fight_{i:03d}" for i in range(n)],
        "prob_red_wins":  prob_red,
        "prob_blue_wins": 1 - prob_red,
        "predicted_label": (prob_red > 0.5).astype(int),
        "actual_label":    actual,
        "correct":         ((prob_red > 0.5).astype(int) == actual),
        "red_odds":        rng.choice([-150, -200, 120, 200], size=n).astype(float),
        "clv_red":         rng.uniform(-0.1, 0.15, size=n),
        "run_id":          ["run_abc"] * n,
    })
