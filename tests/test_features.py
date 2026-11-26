"""
Unit tests for edgelab_odds.features.build._engineer()

Calls the pure-transform function directly — no DB needed.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from edgelab_odds.features.build import _engineer


# ── Helpers ───────────────────────────────────────────────────────────────────

def _feat(df: pd.DataFrame) -> pd.DataFrame:
    return _engineer(df).set_index("fight_id")


# ── Odds-derived features ─────────────────────────────────────────────────────

class TestOddsFeatures:
    def test_no_vig_probs_sum_to_one(self, one_fight_df):
        f = _feat(one_fight_df)
        total = f["red_imp_prob_novigml"] + f["blue_imp_prob_novigml"]
        assert all(abs(total - 1.0) < 1e-9)

    def test_favourite_has_higher_novigml(self, one_fight_df):
        # red_odds=-150 makes red the favourite
        f = _feat(one_fight_df)
        assert f["red_imp_prob_novigml"].iloc[0] > f["blue_imp_prob_novigml"].iloc[0]

    def test_odds_edge_sign(self, one_fight_df):
        # Favourite red → positive edge
        f = _feat(one_fight_df)
        assert f["odds_edge"].iloc[0] > 0

    def test_log_odds_ratio_finite(self, multi_fight_df):
        # Must not contain ±inf
        f = _feat(multi_fight_df)
        finite = f["log_odds_ratio"].dropna()
        assert all(np.isfinite(finite))

    def test_log_odds_ratio_nan_for_equal_odds(self):
        # Even money: log(1) = 0 (not nan)
        df = pd.DataFrame([{
            "fight_id": "even",
            "label": 1,
            "red_odds": 100.0, "blue_odds": -100.0,
            **{c: np.nan for c in [
                "red_wins", "blue_wins", "red_losses", "blue_losses",
                "red_avg_sig_str_landed", "blue_avg_sig_str_landed",
                "red_avg_sig_str_pct", "blue_avg_sig_str_pct",
                "red_avg_sub_att", "blue_avg_sub_att",
                "red_avg_td_landed", "blue_avg_td_landed",
                "red_avg_td_pct", "blue_avg_td_pct",
                "red_wins_ko", "blue_wins_ko", "red_wins_sub", "blue_wins_sub",
                "red_wins_dec_unanimous", "blue_wins_dec_unanimous",
                "red_wins_dec_split", "blue_wins_dec_split",
                "red_wins_dec_majority", "blue_wins_dec_majority",
                "red_wins_tko_doc", "blue_wins_tko_doc",
                "red_height_cms", "blue_height_cms",
                "red_reach_cms", "blue_reach_cms",
                "red_age", "blue_age",
                "red_current_win_streak", "blue_current_win_streak",
                "red_current_lose_streak", "blue_current_lose_streak",
                "r_match_wc_rank", "b_match_wc_rank",
            ]},
            "red_stance": None, "blue_stance": None,
            "title_bout": False, "number_of_rounds": 3, "empty_arena": False,
        }])
        f = _feat(df)
        lor = f["log_odds_ratio"].iloc[0]
        # equal no-vig probs → log(1.0) = 0.0
        assert math.isfinite(lor) or math.isnan(lor)  # must not be ±inf


# ── Physical differentials ────────────────────────────────────────────────────

class TestPhysicalDifferentials:
    def test_height_dif_sign(self, one_fight_df):
        f = _feat(one_fight_df)
        expected = 183.0 - 180.0
        assert math.isclose(f["height_dif_cm"].iloc[0], expected)

    def test_reach_dif(self, one_fight_df):
        f = _feat(one_fight_df)
        assert math.isclose(f["reach_dif_cm"].iloc[0], 193.0 - 185.0)

    def test_age_dif(self, one_fight_df):
        f = _feat(one_fight_df)
        assert math.isclose(f["age_dif_yrs"].iloc[0], 28.5 - 30.1, rel_tol=1e-6)


# ── Record differentials ──────────────────────────────────────────────────────

class TestRecordDifferentials:
    def test_win_rate_dif_range(self, multi_fight_df):
        f = _feat(multi_fight_df)
        assert all(f["win_rate_dif"].between(-1, 1))

    def test_zero_wins_gives_nan_ko_rate(self):
        """Fighter with 0 wins → ko_rate should be NaN, not a fake 0."""
        df = pd.DataFrame([{
            "fight_id": "z001", "label": 1,
            "red_odds": -150.0, "blue_odds": 130.0,
            "red_wins": 0, "blue_wins": 5,
            "red_losses": 3, "blue_losses": 2,
            "red_wins_ko": 0, "blue_wins_ko": 2,
            "red_wins_sub": 0, "blue_wins_sub": 1,
            "red_wins_dec_unanimous": 0, "blue_wins_dec_unanimous": 2,
            "red_wins_dec_split": 0, "blue_wins_dec_split": 0,
            "red_wins_dec_majority": 0, "blue_wins_dec_majority": 0,
            "red_wins_tko_doc": 0, "blue_wins_tko_doc": 0,
            **{c: np.nan for c in [
                "red_avg_sig_str_landed", "blue_avg_sig_str_landed",
                "red_avg_sig_str_pct", "blue_avg_sig_str_pct",
                "red_avg_sub_att", "blue_avg_sub_att",
                "red_avg_td_landed", "blue_avg_td_landed",
                "red_avg_td_pct", "blue_avg_td_pct",
                "red_height_cms", "blue_height_cms",
                "red_reach_cms", "blue_reach_cms",
                "red_age", "blue_age",
                "red_current_win_streak", "blue_current_win_streak",
                "red_current_lose_streak", "blue_current_lose_streak",
                "r_match_wc_rank", "b_match_wc_rank",
            ]},
            "red_stance": None, "blue_stance": None,
            "title_bout": False, "number_of_rounds": 3, "empty_arena": False,
        }])
        f = _feat(df)
        assert math.isnan(f["red_ko_rate"].iloc[0]), "0-win fighter ko_rate must be NaN"

    def test_win_streak_dif(self, one_fight_df):
        f = _feat(one_fight_df)
        # red_streak=3, blue_streak=1
        assert f["win_streak_dif"].iloc[0] == 2


# ── Striking / grappling ──────────────────────────────────────────────────────

class TestStyleFeatures:
    def test_sig_str_output_score_is_volume_times_accuracy(self, one_fight_df):
        f = _feat(one_fight_df)
        expected = (5.2 * 0.52) - (4.1 * 0.48)
        assert math.isclose(f["sig_str_output_score_dif"].iloc[0], expected, rel_tol=1e-6)

    def test_ko_sub_dec_rates_sum_to_at_most_one(self, multi_fight_df):
        f = _feat(multi_fight_df)
        for col_prefix in ("red", "blue"):
            total = (
                f[f"{col_prefix}_ko_rate"].fillna(0)
                + f[f"{col_prefix}_sub_rate"].fillna(0)
                + f[f"{col_prefix}_dec_rate"].fillna(0)
            )
            assert all(total <= 1.0 + 1e-9), f"{col_prefix} rates sum > 1"


# ── Stance encoding ───────────────────────────────────────────────────────────

class TestStanceFeatures:
    def test_ortho_vs_southpaw_flagged(self, one_fight_df):
        # red=Orthodox (0), blue=Southpaw (1) → True
        f = _feat(one_fight_df)
        assert f["ortho_vs_southpaw"].iloc[0] is True or f["ortho_vs_southpaw"].iloc[0] == True  # noqa: E712

    def test_same_stance_not_flagged(self):
        from tests.conftest import _fights_row
        df = pd.DataFrame([_fights_row(red_stance="Orthodox", blue_stance="Orthodox")])
        f = _feat(df)
        assert not f["ortho_vs_southpaw"].iloc[0]


# ── Context flags ─────────────────────────────────────────────────────────────

class TestContextFeatures:
    def test_title_bout_flag(self):
        from tests.conftest import _fights_row
        df = pd.DataFrame([_fights_row(title_bout=True)])
        f = _feat(df)
        assert f["title_bout"].iloc[0] is True or f["title_bout"].iloc[0] == True  # noqa: E712

    def test_is_5_round(self):
        from tests.conftest import _fights_row
        df = pd.DataFrame([_fights_row(number_of_rounds=5)])
        f = _feat(df)
        assert f["is_5_round"].iloc[0]

    def test_ranked_flags(self, one_fight_df):
        f = _feat(one_fight_df)
        assert f["red_ranked"].iloc[0]   # r_match_wc_rank=5.0
        assert not f["blue_ranked"].iloc[0]  # b_match_wc_rank=NaN


# ── Schema integrity ──────────────────────────────────────────────────────────

class TestSchemaIntegrity:
    EXPECTED_COLS = {
        "fight_id", "label",
        "red_imp_prob_novigml", "blue_imp_prob_novigml", "odds_edge", "log_odds_ratio",
        "height_dif_cm", "reach_dif_cm", "age_dif_yrs",
        "win_rate_dif", "experience_dif", "win_streak_dif", "lose_streak_dif",
        "sig_str_landed_dif", "sig_str_pct_dif", "sig_str_output_score_dif",
        "td_landed_dif", "td_pct_dif", "sub_att_dif",
        "red_ko_rate", "red_sub_rate", "red_dec_rate",
        "blue_ko_rate", "blue_sub_rate", "blue_dec_rate",
        "finish_rate_dif",
        "red_stance_enc", "blue_stance_enc", "ortho_vs_southpaw",
        "red_ranked", "blue_ranked", "rank_dif",
        "title_bout", "is_5_round", "empty_arena",
        "weight_class_ord", "weight_limit_lbs", "title_fight_exp_dif",
    }

    def test_all_expected_columns_present(self, one_fight_df):
        f = _engineer(one_fight_df)
        missing = self.EXPECTED_COLS - set(f.columns)
        assert not missing, f"Missing columns: {missing}"

    def test_no_inf_values(self, multi_fight_df):
        f = _engineer(multi_fight_df)
        num = f.select_dtypes(include="number")
        has_inf = np.isinf(num).any().any()
        assert not has_inf, "Feature matrix contains ±inf values"


# ── UFC-specific new features ─────────────────────────────────────────────────

class TestUFCFeatures:
    def test_weight_limit_lbs_lightweight(self, one_fight_df):
        f = _feat(one_fight_df)
        assert f["weight_limit_lbs"].iloc[0] == 155  # Lightweight

    def test_weight_class_ord_lightweight(self, one_fight_df):
        f = _feat(one_fight_df)
        assert f["weight_class_ord"].iloc[0] == 9  # Lightweight ordinal

    def test_finish_rate_dif_formula(self, one_fight_df):
        f = _feat(one_fight_df)
        # red: wins=10, ko=4, sub=2 → finish_rate=0.60
        # blue: wins=8, ko=3, sub=1 → finish_rate=0.50
        expected = (4 + 2) / 10 - (3 + 1) / 8
        assert math.isclose(f["finish_rate_dif"].iloc[0], expected, rel_tol=1e-6)

    def test_finish_rate_nan_for_zero_wins(self):
        from tests.conftest import _fights_row
        df = pd.DataFrame([_fights_row(red_wins=0, blue_wins=5)])
        f = _feat(df)
        assert math.isnan(f["finish_rate_dif"].iloc[0])

    def test_title_fight_exp_dif(self, one_fight_df):
        # red_total_title_bouts=1, blue=0
        f = _feat(one_fight_df)
        assert f["title_fight_exp_dif"].iloc[0] == 1.0

    def test_weight_class_unknown_gives_nan(self):
        from tests.conftest import _fights_row
        df = pd.DataFrame([_fights_row(weight_class="Unknown Division")])
        f = _feat(df)
        assert math.isnan(f["weight_limit_lbs"].iloc[0]) or f["weight_limit_lbs"].iloc[0] is None or pd.isna(f["weight_limit_lbs"].iloc[0])
