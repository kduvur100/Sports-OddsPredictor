"""
edgelab_odds.sports.ufc
========================
UFC / MMA sport registration.

Import this module to make the UFC sport available in the registry::

    import edgelab_odds.sports.ufc          # registers on import
    from edgelab_odds.sports import get_sport
    cfg = get_sport("ufc")

The ``feature_cols`` list is the canonical set of columns the model reads
from the ``features`` table.  Any new feature added to ``features/build.py``
must also be appended here so the registry stays the source of truth.
"""
from __future__ import annotations

from edgelab_odds.sports.base import SportConfig, register

# ── Weight class metadata (useful for future per-class models) ────────────────

#: UFC weight class display name → weight limit in lbs.
#: Covers all currently active UFC divisions (men's + women's).
WEIGHT_CLASSES: dict[str, int] = {
    # Women's
    "Women's Strawweight":   115,
    "Women's Flyweight":     125,
    "Women's Bantamweight":  135,
    "Women's Featherweight": 145,
    # Men's
    "Strawweight":           115,
    "Flyweight":             125,
    "Bantamweight":          135,
    "Featherweight":         145,
    "Lightweight":           155,
    "Welterweight":          170,
    "Middleweight":          185,
    "Light Heavyweight":     205,
    "Heavyweight":           265,
    # Catch weight (median across common catch weights)
    "Catch Weight":          170,
    "Open Weight":           265,
}

#: Ordinal rank (smaller = lighter), used as a numeric feature.
WEIGHT_CLASS_ORD: dict[str, int] = {
    "Women's Strawweight":   1,
    "Women's Flyweight":     2,
    "Women's Bantamweight":  3,
    "Women's Featherweight": 4,
    "Strawweight":           5,
    "Flyweight":             6,
    "Bantamweight":          7,
    "Featherweight":         8,
    "Lightweight":           9,
    "Welterweight":          10,
    "Middleweight":          11,
    "Light Heavyweight":     12,
    "Heavyweight":           13,
    "Catch Weight":          10,
    "Open Weight":           13,
}

# ── Feature column registry ───────────────────────────────────────────────────

#: Every feature column produced by ``features/build.py`` in canonical order.
UFC_FEATURE_COLS: list[str] = [
    # Odds-derived
    "red_imp_prob_novigml", "blue_imp_prob_novigml",
    "odds_edge", "log_odds_ratio",
    # Physical
    "height_dif_cm", "reach_dif_cm", "age_dif_yrs",
    # Record
    "win_rate_dif", "experience_dif", "win_streak_dif", "lose_streak_dif",
    # Striking
    "sig_str_landed_dif", "sig_str_pct_dif", "sig_str_output_score_dif",
    # Grappling
    "td_landed_dif", "td_pct_dif", "sub_att_dif",
    # Win-method rates
    "red_ko_rate", "red_sub_rate", "red_dec_rate",
    "blue_ko_rate", "blue_sub_rate", "blue_dec_rate",
    # Finish rate differential (new)
    "finish_rate_dif",
    # Stance
    "red_stance_enc", "blue_stance_enc", "ortho_vs_southpaw",
    # Rankings
    "red_ranked", "blue_ranked", "rank_dif",
    # Context
    "title_bout", "is_5_round", "empty_arena",
    "weight_class_ord", "weight_limit_lbs",
    # Experience
    "title_fight_exp_dif",
]

# ── Registration ──────────────────────────────────────────────────────────────

UFC = register(SportConfig(
    name           = "ufc",
    display_name   = "UFC / MMA",
    db_prefix      = "",           # tables are unprefixed (fights, features, …)
    target_col     = "label",      # 1 = Red corner wins
    feature_cols   = UFC_FEATURE_COLS,
    csv_url        = (
        "https://raw.githubusercontent.com/martj42/ufc-fights/main/data/ufc-master.csv"
    ),
    odds_sport_key = "mma_mixed_martial_arts",
    extra          = {
        "corners":        ["red", "blue"],
        "winner_values":  {"Red": 1, "Blue": 0, "No Contest": -1},
        "weight_classes": WEIGHT_CLASSES,
    },
))
