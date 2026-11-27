#!/usr/bin/env python3
"""
Convert UFC_full_data_silver_v2.csv → data/ufc-master.csv

The uploaded dataset uses f_1_*/f_2_* column names and stores winner as a
fighter name. This script remaps everything to the PascalCase schema that
loader.py's _RENAME dict expects.

Missing in the silver dataset (will be NaN in output):
  - Odds (f_1_odds / f_2_odds are empty → RedOdds / BlueOdds NaN)
  - Win-by-method breakdown (KO / Sub / Dec split)
  - Current win/lose streak
  - Total title bouts
  - Longest win streak
  - Empty-arena flag (set to False for all)

The model still trains on the 34+ features that are populated.

Usage:
    cd ~/Desktop/EdgeLab-Odds
    python scripts/convert_silver_csv.py [path/to/UFC_full_data_silver_v2.csv]
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SRC = ROOT / "data" / "UFC_full_data_silver_v2.csv"
DEFAULT_DST = ROOT / "data" / "ufc-master.csv"


def _age_at(dob_series: pd.Series, event_date_series: pd.Series) -> pd.Series:
    """Return age in decimal years at fight date."""
    dob    = pd.to_datetime(dob_series,    errors="coerce")
    evdate = pd.to_datetime(event_date_series, errors="coerce")
    return (evdate - dob).dt.days / 365.25


def convert(src: Path, dst: Path) -> pd.DataFrame:
    print(f"Reading  {src}")
    raw = pd.read_csv(src, low_memory=False)
    print(f"  {len(raw):,} rows, {len(raw.columns)} columns")

    df = pd.DataFrame()

    # ── Identity & metadata ───────────────────────────────────────────────────
    df["Date"]           = raw["event_date"]
    df["Location"]       = raw.get("event_city", pd.NA)
    df["Country"]        = raw.get("event_country", pd.NA)
    df["WeightClass"]    = raw["weight_class"]
    df["Gender"]         = raw["gender"]
    df["NumberOfRounds"] = pd.to_numeric(raw["num_rounds"], errors="coerce").fillna(3).astype(int)
    df["TitleBout"]      = raw["title_fight"].astype(str).str.lower().isin(["true", "1", "yes"])

    # ── Fighters ──────────────────────────────────────────────────────────────
    df["RedFighter"]  = raw["f_1_name"]
    df["BlueFighter"] = raw["f_2_name"]

    # Winner: silver stores the fighter's name; convert to "Red" / "Blue"
    # f_1 = Red corner, f_2 = Blue corner
    winner_is_f1 = (
        raw["winner"].str.strip().str.lower() == raw["f_1_name"].str.strip().str.lower()
    )
    df["Winner"] = np.where(winner_is_f1, "Red", "Blue")

    # ── Odds (empty in silver dataset — loader will produce NaN features) ─────
    df["RedOdds"]  = raw.get("f_1_odds",    np.nan)
    df["BlueOdds"] = raw.get("f_2_odds",    np.nan)
    df["RedDecOdds"]  = raw.get("f_1_ko_odds",  np.nan)   # closest proxy
    df["BlueDecOdds"] = raw.get("f_2_ko_odds",  np.nan)
    df["RSubOdds"] = raw.get("f_1_sub_odds", np.nan)
    df["BSubOdds"] = raw.get("f_2_sub_odds", np.nan)
    df["RKOOdds"]  = raw.get("f_1_ko_odds",  np.nan)
    df["BKOOdds"]  = raw.get("f_2_ko_odds",  np.nan)

    # ── Finish details ────────────────────────────────────────────────────────
    df["Finish"]         = raw.get("result",         np.nan)
    df["FinishDetails"]  = raw.get("result_details",  np.nan)
    df["FinishRound"]    = raw.get("finish_round",    np.nan)
    df["FinishRoundTime"]= raw.get("finish_time",     np.nan)
    df["EmptyArena"]     = False   # not in silver dataset; default False

    # ── Red-corner career stats ───────────────────────────────────────────────
    df["RedWins"]   = pd.to_numeric(raw["f_1_fighter_w"], errors="coerce")
    df["RedLosses"] = pd.to_numeric(raw["f_1_fighter_l"], errors="coerce")
    df["RedDraws"]  = pd.to_numeric(raw.get("f_1_fighter_d", np.nan), errors="coerce")

    # Career averages (SLpM ≈ sig strikes landed per min; loader uses them as
    # avg per fight — same scale difference exists in the Rajeev dataset)
    df["RedAvgSigStrLanded"] = pd.to_numeric(raw["f_1_fighter_SlpM"],    errors="coerce")
    df["RedAvgSigStrPct"]    = pd.to_numeric(raw["f_1_fighter_Str_Acc"], errors="coerce")
    df["RedAvgTDLanded"]     = pd.to_numeric(raw["f_1_fighter_TD_Avg"],  errors="coerce")
    df["RedAvgTDPct"]        = pd.to_numeric(raw["f_1_fighter_TD_Acc"],  errors="coerce")
    df["RedAvgSubAtt"]       = pd.to_numeric(raw["f_1_fighter_Sub_Avg"], errors="coerce")

    df["RedStance"]    = raw["f_1_fighter_stance"]
    df["RedHeightCms"] = pd.to_numeric(raw["f_1_fighter_height_cm"], errors="coerce")
    df["RedReachCms"]  = pd.to_numeric(raw["f_1_fighter_reach_cm"],  errors="coerce")
    df["RedWeightLbs"] = pd.to_numeric(raw["f_1_fighter_weight_lbs"],errors="coerce")
    df["RedAge"]       = _age_at(raw["f_1_fighter_dob"], raw["event_date"])

    # Win-by-method breakdown: NOT in silver → NaN
    # (These become NaN features; imputed by StandardScaler / median during training)
    for col in [
        "RedWinsByKO", "RedWinsBySubmission",
        "RedWinsByDecisionUnanimous", "RedWinsByDecisionSplit",
        "RedWinsByDecisionMajority", "RedWinsByTKODoctorStoppage",
        "RedCurrentWinStreak", "RedCurrentLoseStreak",
        "RedLongestWinStreak", "RedTotalRoundsFought", "RedTotalTitleBouts",
    ]:
        df[col] = np.nan

    # Rankings
    df["RMatchWCRank"] = pd.to_numeric(raw.get("f_1_ranking", np.nan), errors="coerce")

    # ── Blue-corner career stats ──────────────────────────────────────────────
    df["BlueWins"]   = pd.to_numeric(raw["f_2_fighter_w"], errors="coerce")
    df["BlueLosses"] = pd.to_numeric(raw["f_2_fighter_l"], errors="coerce")
    df["BlueDraws"]  = pd.to_numeric(raw.get("f_2_fighter_d", np.nan), errors="coerce")

    df["BlueAvgSigStrLanded"] = pd.to_numeric(raw["f_2_fighter_SlpM"],    errors="coerce")
    df["BlueAvgSigStrPct"]    = pd.to_numeric(raw["f_2_fighter_Str_Acc"], errors="coerce")
    df["BlueAvgTDLanded"]     = pd.to_numeric(raw["f_2_fighter_TD_Avg"],  errors="coerce")
    df["BlueAvgTDPct"]        = pd.to_numeric(raw["f_2_fighter_TD_Acc"],  errors="coerce")
    df["BlueAvgSubAtt"]       = pd.to_numeric(raw["f_2_fighter_Sub_Avg"], errors="coerce")

    df["BlueStance"]    = raw["f_2_fighter_stance"]
    df["BlueHeightCms"] = pd.to_numeric(raw["f_2_fighter_height_cm"], errors="coerce")
    df["BlueReachCms"]  = pd.to_numeric(raw["f_2_fighter_reach_cm"],  errors="coerce")
    df["BlueWeightLbs"] = pd.to_numeric(raw["f_2_fighter_weight_lbs"],errors="coerce")
    df["BlueAge"]       = _age_at(raw["f_2_fighter_dob"], raw["event_date"])

    for col in [
        "BlueWinsByKO", "BlueWinsBySubmission",
        "BlueWinsByDecisionUnanimous", "BlueWinsByDecisionSplit",
        "BlueWinsByDecisionMajority", "BlueWinsByTKODoctorStoppage",
        "BlueCurrentWinStreak", "BlueCurrentLoseStreak",
        "BlueLongestWinStreak", "BlueTotalRoundsFought", "BlueTotalTitleBouts",
    ]:
        df[col] = np.nan

    df["BMatchWCRank"] = pd.to_numeric(raw.get("f_2_ranking", np.nan), errors="coerce")

    # ── Pre-computed differentials (not in silver — set NaN; loader skips them) ─
    for col in [
        "LoseStreakDif", "WinStreakDif", "LongestWinStreakDif",
        "WinDif", "LossDif", "TotalRoundDif", "TotalTitleBoutDif",
        "KODif", "SubDif", "HeightDif", "ReachDif", "AgeDif",
        "SigStrDif", "AvgSubAttDif", "AvgTDDif",
        "BetterRank",
        "RedExpectedValue", "BlueExpectedValue",
    ]:
        df[col] = np.nan

    # ── Save ──────────────────────────────────────────────────────────────────
    dst.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(dst, index=False)
    print(f"\nWrote {len(df):,} rows → {dst}")
    print(f"Odds coverage : {df['RedOdds'].notna().sum()} / {len(df)} fights have odds")
    print(f"Height coverage: {df['RedHeightCms'].notna().sum()} / {len(df)}")
    print(f"Age coverage  : {df['RedAge'].notna().sum()} / {len(df)}")
    print(f"Wins coverage : {df['RedWins'].notna().sum()} / {len(df)}")
    return df


def main() -> None:
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_SRC
    dst = DEFAULT_DST

    if not src.exists():
        # Also check uploads folder
        alt = Path("/sessions/blissful-optimistic-edison/mnt/uploads/UFC_full_data_silver_v2.csv")
        if alt.exists():
            src = alt
        else:
            print(f"ERROR: {src} not found.")
            sys.exit(1)

    convert(src, dst)
    print("\nNext: python scripts/fill_metrics.py")


if __name__ == "__main__":
    main()
