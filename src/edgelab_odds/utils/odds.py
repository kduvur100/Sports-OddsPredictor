"""
edgelab_odds.utils.odds
========================
Central home for all American-odds / implied-probability math.

Previously these helpers were copy-pasted across ingest/loader.py,
odds/odds_api.py, and backtest/simulate.py.  Every module now imports
from here so there is one place to fix or extend.

Usage
-----
    from edgelab_odds.utils.odds import (
        american_to_decimal,
        american_to_implied,
        remove_vig,
        kelly_fraction,
    )
"""
from __future__ import annotations

import numpy as np


# ── Conversion ────────────────────────────────────────────────────────────────

def american_to_decimal(odds: float) -> float:
    """American moneyline → decimal (European) odds.

    Examples
    --------
    >>> american_to_decimal(-150)   # 1.667
    >>> american_to_decimal(200)    # 3.0
    """
    if np.isnan(odds):
        return np.nan
    if odds > 0:
        return odds / 100.0 + 1.0
    return 100.0 / abs(odds) + 1.0


def american_to_implied(odds: float) -> float:
    """American moneyline → raw implied probability (includes vig).

    Examples
    --------
    >>> american_to_implied(-150)   # 0.60
    >>> american_to_implied(200)    # 0.333
    """
    if np.isnan(odds):
        return np.nan
    if odds > 0:
        return 100.0 / (odds + 100.0)
    return abs(odds) / (abs(odds) + 100.0)


# Keep the old name used by ingest/loader.py so it stays backward-compatible.
american_to_prob = american_to_implied


# ── Vig removal ───────────────────────────────────────────────────────────────

def remove_vig(prob_a: float, prob_b: float) -> tuple[float, float]:
    """Normalize two implied probabilities to remove bookmaker vig.

    Parameters
    ----------
    prob_a, prob_b : float
        Raw implied probabilities (each already converted from American odds).

    Returns
    -------
    (no_vig_a, no_vig_b) : tuple[float, float]
        Probabilities that sum to exactly 1.0, or (nan, nan) if input is invalid.
    """
    total = prob_a + prob_b
    if total <= 0 or np.isnan(total):
        return np.nan, np.nan
    return prob_a / total, prob_b / total


# Alias used by odds_api.py (keeps that module's public API unchanged).
no_vig_probs = remove_vig


# ── Kelly staking ─────────────────────────────────────────────────────────────

def kelly_fraction(prob_win: float, decimal_odds: float, cap: float = 0.25) -> float:
    """Full Kelly fraction f* = (p·b − q) / b, clamped to [0, cap].

    Parameters
    ----------
    prob_win     : model probability the bet wins
    decimal_odds : decimal odds offered by the book
    cap          : maximum fraction of bankroll to bet (default 25 %)

    Returns
    -------
    float in [0.0, cap]
    """
    if np.isnan(decimal_odds) or decimal_odds <= 1.0:
        return 0.0
    b = decimal_odds - 1.0
    q = 1.0 - prob_win
    f_star = (prob_win * b - q) / b
    return float(np.clip(f_star, 0.0, cap))


def half_kelly(prob_win: float, decimal_odds: float, cap: float = 0.25) -> float:
    """Fractional (half) Kelly — lower variance than full Kelly."""
    return kelly_fraction(prob_win, decimal_odds, cap=cap) / 2.0


# ── Vig / overround ───────────────────────────────────────────────────────────

def overround(probs: list[float]) -> float:
    """Return the total implied probability (1.0 = no vig, >1.0 = vig).

    >>> overround([0.60, 0.45])   # 1.05
    """
    valid = [p for p in probs if not np.isnan(p)]
    return sum(valid) if valid else np.nan


def implied_vig_pct(probs: list[float]) -> float:
    """Vig expressed as a percentage of the total implied probability.

    >>> implied_vig_pct([0.60, 0.45])   # ~4.76 %
    """
    total = overround(probs)
    if np.isnan(total) or total <= 0:
        return np.nan
    return (total - 1.0) / total * 100.0
