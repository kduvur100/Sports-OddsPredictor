#!/usr/bin/env python3
"""
Run the full prediction pipeline and fill README metric tables with real numbers.

Usage:
    cd ~/Desktop/EdgeLab-Odds
    python scripts/fill_metrics.py

Requirements:
    - data/ufc-master.csv must exist  (download from kaggle.com/datasets/rajeevw/ufcdata)
    - Project installed:  pip install -e ".[dev]"
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


# ── Runner ────────────────────────────────────────────────────────────────────

def run(cmd: str, capture: bool = True, timeout: int = 600) -> str:
    """Run a shell command in ROOT, return combined stdout+stderr."""
    print(f"\n▶ {cmd}")
    result = subprocess.run(
        cmd, shell=True, cwd=ROOT,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, timeout=timeout,
    )
    out = result.stdout or ""
    # Print tail so user can watch progress
    tail = out[-4000:] if len(out) > 4000 else out
    print(tail, end="")
    if result.returncode != 0:
        print(f"\n[exit {result.returncode}]")
    return out


# ── Parsers ───────────────────────────────────────────────────────────────────

def parse_train(output: str) -> dict[str, dict]:
    """Extract per-model CV metrics from train.py log output."""
    metrics: dict[str, dict] = {}
    patterns = [
        ("lr",       r"LR\s+→\s+acc=([0-9.]+)\s+auc=([0-9.]+)\s+ll=([0-9.]+)"),
        ("rf",       r"RF\s+→\s+acc=([0-9.]+)\s+auc=([0-9.]+)\s+ll=([0-9.]+)"),
        ("xgb",      r"XGB\s+→\s+acc=([0-9.]+)\s+auc=([0-9.]+)\s+ll=([0-9.]+)"),
        ("ensemble", r"ENS\s+→\s+acc=([0-9.]+)\s+auc=([0-9.]+)\s+ll=([0-9.]+)"),
    ]
    for key, pat in patterns:
        m = re.search(pat, output)
        if m:
            metrics[key] = {
                "accuracy": float(m.group(1)),
                "auc":      float(m.group(2)),
                "log_loss": float(m.group(3)),
            }
    return metrics


def parse_backtest(output: str) -> dict[str, dict]:
    """Parse pandas to_string table from simulate.py's main()."""
    results: dict[str, dict] = {}
    for strategy, pat in [
        ("flat",             r"flat\s+(\d+)\s+([0-9.]+)\s+([+-]?[0-9.]+)\s+([0-9.]+)"),
        ("kelly",            r"kelly\s+(\d+)\s+([0-9.]+)\s+([+-]?[0-9.]+)\s+([0-9.]+)"),
        ("fractional_kelly", r"fractional_kelly\s+(\d+)\s+([0-9.]+)\s+([+-]?[0-9.]+)\s+([0-9.]+)"),
    ]:
        m = re.search(pat, output, re.IGNORECASE)
        if m:
            results[strategy] = {
                "n_bets":       int(m.group(1)),
                "win_rate":     float(m.group(2)),
                "roi":          float(m.group(3)),
                "max_drawdown": float(m.group(4)),
            }
    return results


def parse_clv(output: str) -> dict:
    """Parse print_summary() output from clv.py."""
    clv: dict = {}
    m = re.search(r"Mean CLV\s*:\s*([+-]?[0-9.]+)", output)
    if m:
        clv["mean"] = float(m.group(1))
    m = re.search(r"p-value\s*:\s*([0-9.]+)", output)
    if m:
        clv["p_value"] = float(m.group(1))
    m = re.search(r"%\s*CLV\s*>\s*0\s*:\s*([0-9.]+)", output)
    if m:
        clv["pct_positive"] = float(m.group(1))
    return clv


def compute_brier() -> float | None:
    """Load latest calibrated model + feature matrix, compute Brier score."""
    try:
        import glob, pickle
        import numpy as np
        from sklearn.metrics import brier_score_loss

        sys.path.insert(0, str(ROOT / "src"))
        from edgelab_odds.features.build import load_feature_matrix

        pkls = sorted(
            (ROOT / "models").glob("ensemble_calibrated_*.pkl"),
            key=lambda p: p.stat().st_mtime, reverse=True,
        )
        if not pkls:
            print("  No calibrated model found — skipping Brier score.")
            return None

        with open(pkls[0], "rb") as f:
            model = pickle.load(f)

        X, y = load_feature_matrix()
        probs = model.predict_proba(X)[:, 1]
        score = float(brier_score_loss(y, probs))
        print(f"\n  Brier score (in-sample, calibrated): {score:.4f}")
        return round(score, 4)
    except Exception as e:
        print(f"  Brier score failed: {e}")
        return None


# ── README updater ────────────────────────────────────────────────────────────

def _fmt_pct(v: float) -> str:
    return f"{v * 100:.1f}%"


def _fmt_roi(v: float) -> str:
    return f"{v * 100:+.1f}%"


def update_readme(
    train: dict[str, dict],
    backtest: dict[str, dict],
    clv: dict,
    brier: float | None,
) -> None:
    readme = ROOT / "README.md"
    text = readme.read_text()

    def cv_row(key: str, label: str) -> str:
        m = train.get(key, {})
        acc = _fmt_pct(m["accuracy"]) if m else "—"
        auc = f"{m['auc']:.4f}"       if m else "—"
        ll  = f"{m['log_loss']:.4f}"  if m else "—"
        return f"| {label} | {acc} | {auc} | {ll} |"

    # CV table rows
    replacements = [
        (r"\| Logistic Regression \|[^|\n]*\|[^|\n]*\|[^|\n]*\|",
         cv_row("lr", "Logistic Regression")),
        (r"\| Random Forest \|[^|\n]*\|[^|\n]*\|[^|\n]*\|",
         cv_row("rf", "Random Forest")),
        (r"\| XGBoost \|[^|\n]*\|[^|\n]*\|[^|\n]*\|",
         cv_row("xgb", "XGBoost")),
        (r"\| \*\*Ensemble \(calibrated\)\*\* \|[^|\n]*\|[^|\n]*\|[^|\n]*\|",
         cv_row("ensemble", "**Ensemble (calibrated)**")),
    ]
    for pat, new in replacements:
        text = re.sub(pat, new, text)

    # Brier score
    if brier is not None:
        text = re.sub(
            r"(\| Brier score\s*\|)[^|\n]*(\|)",
            f"| Brier score | {brier} |",
            text,
        )

    # Backtest table
    strat_map = {
        "flat":             "Flat (1 unit)",
        "kelly":            "Full Kelly (cap 25%)",
        "fractional_kelly": "Half Kelly",
    }
    for key, label in strat_map.items():
        m = backtest.get(key)
        if not m:
            continue
        new_row = (
            f"| {label} | {m['n_bets']} | {_fmt_pct(m['win_rate'])} "
            f"| {_fmt_roi(m['roi'])} | {_fmt_pct(m['max_drawdown'])} |"
        )
        text = re.sub(
            rf"\| {re.escape(label)} \|[^|\n]*\|[^|\n]*\|[^|\n]*\|[^|\n]*\|",
            new_row,
            text,
        )

    # CLV table
    if clv.get("mean") is not None:
        text = re.sub(
            r"(\| Mean CLV\s*\|)[^|\n]*(\|)",
            f"| Mean CLV | {clv['mean']:+.4f} ({clv['mean']*100:+.2f}%) |",
            text,
        )
    if clv.get("p_value") is not None:
        sig = "✓ significant" if clv["p_value"] < 0.05 else "✗ not significant"
        text = re.sub(
            r"(\| p-value.*?\|)[^|\n]*(\|)",
            f"| p-value (t-test vs 0) | {clv['p_value']:.4f}  {sig} |",
            text,
        )
    if clv.get("pct_positive") is not None:
        text = re.sub(
            r"(\| % fights with positive CLV\s*\|)[^|\n]*(\|)",
            f"| % fights with positive CLV | {clv['pct_positive']:.1f}% |",
            text,
        )

    readme.write_text(text)
    print("\n✓ README.md updated with real metrics.")
    print(f"  → {readme}")


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    csv_path = ROOT / "data" / "ufc-master.csv"
    if not csv_path.exists():
        print(f"\nERROR: {csv_path} not found.\n")
        print("Download the dataset:")
        print("  Option 1 (Kaggle CLI):  kaggle datasets download rajeevw/ufcdata")
        print("  Option 2 (browser):     kaggle.com/datasets/rajeevw/ufcdata")
        print("\nThen: unzip ufcdata.zip -d data/   (or copy ufc-master.csv to data/)")
        sys.exit(1)

    print("=" * 60)
    print(" edgelab-odds — full pipeline + README metrics fill")
    print("=" * 60)

    py = sys.executable  # e.g. /opt/homebrew/bin/python3

    # 1. Ingest
    run(f"{py} -m edgelab_odds.ingest.loader")

    # 2. Features
    run(f"{py} -m edgelab_odds.features.build")

    # 3. Train — capture output for metric parsing
    train_out = run(f"{py} -m edgelab_odds.model.train")
    train_metrics = parse_train(train_out)
    if not train_metrics:
        print("\nWARNING: could not parse train metrics from output.")
    else:
        print(f"\nParsed: {list(train_metrics.keys())}")

    # 4. Predict ALL historical fights (needed for backtest)
    run(f"{py} -m edgelab_odds.model.predict --all")

    # 5. Backtest
    bt_out = run(f"{py} -m edgelab_odds.backtest.simulate")
    backtest_metrics = parse_backtest(bt_out)
    if not backtest_metrics:
        print("\nWARNING: could not parse backtest metrics.")
    else:
        for k, v in backtest_metrics.items():
            print(f"  {k}: ROI {v['roi']*100:+.1f}%  win_rate {v['win_rate']*100:.1f}%")

    # 6. CLV
    clv_out = run(f"{py} -m edgelab_odds.backtest.clv")
    clv_metrics = parse_clv(clv_out)

    # 7. Brier score (loads saved model)
    brier = compute_brier()

    # 8. Update README
    update_readme(train_metrics, backtest_metrics, clv_metrics, brier)

    print("\n" + "=" * 60)
    print(" Done. Next steps:")
    print("   git add README.md Makefile")
    print('   git commit -m "results: fill README with real pipeline metrics"')
    print("   git push origin main")
    print("=" * 60)


if __name__ == "__main__":
    main()
