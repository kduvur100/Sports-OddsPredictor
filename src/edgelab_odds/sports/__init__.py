"""
edgelab_odds.sports
====================
Sport registry — a lightweight plugin system so each supported sport
(UFC, NFL, NBA, …) can register itself without touching any core code.

Usage
-----
Adding a new sport:
    # src/edgelab_odds/sports/nfl.py
    from edgelab_odds.sports import SportConfig, register

    NFL = register(SportConfig(
        name        = "nfl",
        display_name= "NFL",
        db_prefix   = "nfl",
        target_col  = "label",   # 1 = home team wins
        feature_cols= [...],
    ))

Querying the registry:
    from edgelab_odds.sports import get_sport, list_sports

    cfg = get_sport("ufc")
    print(cfg.display_name, cfg.feature_cols)
"""
from edgelab_odds.sports.base import SportConfig, register, get_sport, list_sports

__all__ = ["SportConfig", "register", "get_sport", "list_sports"]
