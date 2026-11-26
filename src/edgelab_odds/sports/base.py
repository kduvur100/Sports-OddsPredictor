"""
edgelab_odds.sports.base
========================
Core data structures and registry for multi-sport support.

Each sport is a ``SportConfig`` dataclass registered via ``register()``.
The rest of the codebase looks up sport metadata through ``get_sport(name)``.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

# ── Registry store ────────────────────────────────────────────────────────────

_REGISTRY: dict[str, "SportConfig"] = {}


# ── Sport descriptor ──────────────────────────────────────────────────────────

@dataclass
class SportConfig:
    """Metadata and defaults for one supported sport.

    Attributes
    ----------
    name : str
        Short identifier used in CLI flags, DB table prefixes, etc. (e.g. "ufc").
    display_name : str
        Human-readable label (e.g. "UFC / MMA").
    db_prefix : str
        Prefix for sport-specific tables if multiple sports share one DB
        (e.g. "ufc_fights", "nfl_fights"). Use empty string to stay unprefixed.
    target_col : str
        Name of the binary label column in the features table (1 = "home" wins).
    feature_cols : list[str]
        Canonical ordered list of feature column names the model reads.
        Must match what the sport's FeatureBuilder produces.
    csv_url : str
        URL to the canonical historical dataset (optional; used by ingest helpers).
    odds_sport_key : str
        Sport key for the-odds-api.com (e.g. "mma_mixed_martial_arts").
    extra : dict
        Open-ended metadata for sport-specific extensions.
    """

    name:           str
    display_name:   str
    db_prefix:      str           = ""
    target_col:     str           = "label"
    feature_cols:   list[str]     = field(default_factory=list)
    csv_url:        str           = ""
    odds_sport_key: str           = ""
    extra:          dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.name.isidentifier():
            raise ValueError(
                f"SportConfig.name must be a valid Python identifier, got: {self.name!r}"
            )


# ── Registry API ──────────────────────────────────────────────────────────────

def register(config: SportConfig) -> SportConfig:
    """Register a sport and return the config (lets you use it as a decorator-like call)."""
    _REGISTRY[config.name] = config
    return config


def get_sport(name: str) -> SportConfig:
    """Retrieve a registered sport by name, raising KeyError if unknown."""
    if name not in _REGISTRY:
        available = ", ".join(sorted(_REGISTRY)) or "(none yet)"
        raise KeyError(
            f"Sport {name!r} is not registered. Available sports: {available}. "
            f"Import the sport module to register it, e.g.:\n"
            f"    import edgelab_odds.sports.{name}"
        )
    return _REGISTRY[name]


def list_sports() -> list[str]:
    """Return names of all registered sports, alphabetically sorted."""
    return sorted(_REGISTRY)
