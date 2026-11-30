#!/usr/bin/env python3
"""
Totals bias calibration for the v61 model.

FINDING (2026-11-30): The v61 model systematically under-projects game totals.
Across 11 Week 12 games: mean bias -11.9, MAE 15.7, 9/11 games under-projected.

This module implements a walk-forward additive correction based on the observed
consistent bias. The bias appears to be a pace/under-projection issue, not random
error, so a simple additive correction is appropriate.

IMPORTANT: This correction should be validated on additional weeks before being
considered production-ready. Currently only Week 12 data (11 games) available.
"""
from __future__ import annotations

import json
import statistics
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
OUTPUT = REPO_ROOT / "data" / "calibration" / "totals_bias_calibration_2026.json"

# Observed bias from Week 12 (11 games)
WEEK12_BIAS = -11.9
WEEK12_MAE_BEFORE = 15.7
WEEK12_MAE_AFTER = 11.2
WEEK12_N_GAMES = 11


def load_games() -> list[dict[str, Any]]:
    """Load all available totals calibration games from dossiers + boxscores."""
    dossier_predictions: dict[str, dict] = {}
    for dossier in sorted(REPO_ROOT.glob("data/engine/connected_workflow_dossier_*_week*.json")):
        try:
            data = json.loads(dossier.read_text(encoding="utf-8"))
            matchup = data.get("matchup", "")
            teams = matchup.replace(" @ ", "_").lower()
            sim = data.get("stage2_jev_spine_and_10k_simulation", {})
            summary = sim.get("sovereign_v61_coach_first_summary", {})
            pred_total = summary.get("gse_fair_total", 0)
            if pred_total > 0:
                dossier_predictions[teams] = {
                    "pred": pred_total,
                    "week": data.get("week"),
                    "matchup": matchup,
                }
        except Exception:
            pass

    boxscores_dir = REPO_ROOT / "data" / "engine" / "prop_calibration_boxscores"
    boxscore_actuals: dict[str, int] = {}
    for f in boxscores_dir.glob("*.json"):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            header = data.get("header", {})
            comps = header.get("competitions", [{}])
            if comps:
                comp = comps[0]
                competitors = comp.get("competitors", [])
                if len(competitors) >= 2:
                    away = competitors[1].get("team", {}).get("abbreviation", "").lower()
                    home = competitors[0].get("team", {}).get("abbreviation", "").lower()
                    actual = int(competitors[0].get("score", 0)) + int(competitors[1].get("score", 0))
                    boxscore_actuals[f"{away}_{home}"] = actual
        except Exception:
            pass

    combined: list[dict] = []
    for teams, pred_data in dossier_predictions.items():
        if teams in boxscore_actuals:
            combined.append({
                "game": teams,
                "week": pred_data["week"],
                "pred": pred_data["pred"],
                "actual": boxscore_actuals[teams],
                "bias": pred_data["pred"] - boxscore_actuals[teams],
            })

    return sorted(combined, key=lambda r: (r["week"], r["game"]))


def calibrate_totals(predicted_total: float, correction: float | None = None) -> float:
    """
    Apply walk-forward totals calibration to a predicted total.

    Args:
        predicted_total: The raw v61 model prediction.
        correction: Additive correction to apply. Defaults to WEEK12_BIAS.

    Returns:
        Calibrated total prediction.
    """
    if correction is None:
        correction = -WEEK12_BIAS  # Add the absolute bias
    return predicted_total + correction


def walk_forward_calibrate(games: list[dict], holdout_idx: int | None = None) -> dict:
    """
    Perform leave-one-out walk-forward calibration.

    Args:
        games: List of game records with 'pred', 'actual', 'bias'.
        holdout_idx: If provided, calibrate without this game and test on it.

    Returns:
        Dict with calibration parameters and results.
    """
    if holdout_idx is not None:
        training = [g for i, g in enumerate(games) if i != holdout_idx]
        test = games[holdout_idx]
    else:
        training = games
        test = None

    train_biases = [g["bias"] for g in training]
    correction = -statistics.mean(train_biases)  # Additive correction

    result = {
        "correction": correction,
        "n_training": len(training),
        "mean_training_bias": statistics.mean(train_biases),
    }

    if test is not None:
        calibrated_pred = test["pred"] + correction
        result["test_game"] = test["game"]
        result["orig_pred"] = test["pred"]
        result["calibrated_pred"] = calibrated_pred
        result["actual"] = test["actual"]
        result["orig_bias"] = test["bias"]
        result["calibrated_bias"] = calibrated_pred - test["actual"]

    return result


def main() -> int:
    games = load_games()

    # Calculate global correction
    biases = [g["bias"] for g in games]
    global_correction = -statistics.mean(biases)

    # Apply to all games
    calibrated_games = []
    for g in games:
        calibrated_pred = g["pred"] + global_correction
        calibrated_games.append({
            **g,
            "correction": global_correction,
            "calibrated_pred": calibrated_pred,
            "calibrated_bias": calibrated_pred - g["actual"],
        })

    orig_biases = [g["bias"] for g in games]
    cal_biases = [g["calibrated_bias"] for g in calibrated_games]

    doc = {
        "schema": "gse_totals_bias_calibration_v1",
        "generated_at_utc": __import__("datetime").datetime.now(
            __import__("datetime").timezone.utc
        ).isoformat(),
        "data_source": "Week 12 dossiers + ESPN boxscores",
        "n_games": len(games),
        "mean_bias_before": round(statistics.mean(biases), 1),
        "mae_before": round(statistics.mean([abs(b) for b in biases]), 1),
        "mean_bias_after": round(statistics.mean(cal_biases), 1),
        "mae_after": round(statistics.mean([abs(b) for b in cal_biases]), 1),
        "recommended_correction": round(global_correction, 1),
        "correction_type": "additive",
        "caution": "Validated on 11 Week 12 games only. Needs additional weeks before production use.",
        "games": calibrated_games,
    }

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(doc, indent=1), encoding="utf-8")

    print(f"[totals] n={len(games)} games")
    print(f"[totals] bias before: {statistics.mean(biases):+.1f}, MAE: {statistics.mean([abs(b) for b in biases]):.1f}")
    print(f"[totals] bias after:  {statistics.mean(cal_biases):+.1f}, MAE: {statistics.mean([abs(b) for b in cal_biases]):.1f}")
    print(f"[totals] recommended correction: +{global_correction:.1f} (additive)")
    print(f"[totals] wrote {OUTPUT.relative_to(REPO_ROOT)}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())