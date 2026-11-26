"""
Unit tests for edgelab_odds.sports (registry + UFC config).
"""
from __future__ import annotations

import pytest

import edgelab_odds.sports.ufc  # triggers registration
from edgelab_odds.sports import get_sport, list_sports, SportConfig
from edgelab_odds.sports.ufc import WEIGHT_CLASSES, WEIGHT_CLASS_ORD, UFC_FEATURE_COLS


class TestRegistry:
    def test_ufc_registered(self):
        cfg = get_sport("ufc")
        assert cfg.name == "ufc"

    def test_unknown_sport_raises(self):
        with pytest.raises(KeyError, match="nfl"):
            get_sport("nfl")

    def test_list_sports_contains_ufc(self):
        assert "ufc" in list_sports()

    def test_sport_config_fields(self):
        cfg = get_sport("ufc")
        assert cfg.display_name == "UFC / MMA"
        assert cfg.target_col == "label"
        assert cfg.odds_sport_key == "mma_mixed_martial_arts"
        assert len(cfg.feature_cols) > 0

    def test_invalid_name_raises(self):
        with pytest.raises(ValueError):
            SportConfig(name="has space", display_name="Bad", feature_cols=[])


class TestUFCWeightClasses:
    def test_lightweight_lbs(self):
        assert WEIGHT_CLASSES["Lightweight"] == 155

    def test_heavyweight_lbs(self):
        assert WEIGHT_CLASSES["Heavyweight"] == 265

    def test_womens_strawweight_lbs(self):
        assert WEIGHT_CLASSES["Women's Strawweight"] == 115

    def test_ordinal_monotonic(self):
        """Heavier divisions must have higher ordinals than lighter ones."""
        assert WEIGHT_CLASS_ORD["Heavyweight"] > WEIGHT_CLASS_ORD["Lightweight"]
        assert WEIGHT_CLASS_ORD["Lightweight"] > WEIGHT_CLASS_ORD["Featherweight"]

    def test_all_classes_have_ordinal(self):
        for cls in WEIGHT_CLASSES:
            assert cls in WEIGHT_CLASS_ORD, f"{cls!r} missing from WEIGHT_CLASS_ORD"


class TestUFCFeatureCols:
    def test_no_duplicates(self):
        assert len(UFC_FEATURE_COLS) == len(set(UFC_FEATURE_COLS))

    def test_key_features_present(self):
        required = {
            "red_imp_prob_novigml", "log_odds_ratio",
            "win_rate_dif", "sig_str_output_score_dif",
            "finish_rate_dif", "weight_class_ord", "title_fight_exp_dif",
        }
        missing = required - set(UFC_FEATURE_COLS)
        assert not missing, f"Missing from UFC_FEATURE_COLS: {missing}"
