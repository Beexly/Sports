"""WS3 walk-forward conformal evaluation on local nflverse games (2019-2025).

Selection folds: 2019-2021
Disjoint evaluation: 2022-2025
Zero sportsbook/market columns in predictors or residual scaling.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import polars as pl

from offline_replay.pooled_gcaci import (
    LEGACY_STIFF_KAPPA,
    SARC_KAPPA_GRID,
    PooledNormalizedGCACI,
    SarcCpShrinkage,
    assert_disjoint,
    assign_weather_groups,
    e_process_recalibration_gate,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
PBP_DIR = Path(r"C:\workspace\gse-lab-20260919\data")
OUT_PATH = REPO_ROOT / "data" / "calibration" / "ws3_pooled_gcaci_eval_2022_2025.json"

SELECTION_SEASONS = [2019, 2020, 2021]
EVAL_SEASONS = [2022, 2023, 2024, 2025]
TARGET_COVERAGE = 0.90


@dataclass(frozen=True)
class GameReplayRow:
    """Football-only sequential game record (strictly zero market columns)."""

    game_id: str
    season: int
    week: int
    home_team: str
    away_team: str
    roof: str
    wind_mph: float
    actual_margin: float
    pred_margin: float
    scale_hat: float


def load_game_outcomes(seasons: list[int]) -> list[dict[str, Any]]:
    """Aggregate local PBP to ordered game-level football-only outcomes and weather."""
    cols = [
        "game_id",
        "season",
        "week",
        "game_date",
        "home_team",
        "away_team",
        "home_score",
        "away_score",
        "roof",
        "wind",
    ]
    frames: list[pl.DataFrame] = []
    for s in seasons:
        p = PBP_DIR / f"pbp_{s}.csv.gz"
        if not p.is_file():
            raise FileNotFoundError(f"Missing PBP file: {p}")
        df = pl.read_csv(
            p,
            columns=cols,
            null_values=["NA", ""],
            infer_schema_length=5000,
            ignore_errors=True,
        )
        g = (
            df.group_by("game_id")
            .agg(
                [
                    pl.col("season").first(),
                    pl.col("week").first(),
                    pl.col("game_date").first(),
                    pl.col("home_team").first(),
                    pl.col("away_team").first(),
                    pl.col("home_score").max().alias("home_score"),
                    pl.col("away_score").max().alias("away_score"),
                    pl.col("roof").first(),
                    pl.col("wind").cast(pl.Float64).first().alias("wind"),
                ]
            )
            .drop_nulls(["home_score", "away_score"])
        )
        frames.append(g)

    all_g = pl.concat(frames, how="vertical_relaxed").sort(["season", "week", "game_date", "game_id"])
    return all_g.to_dicts()


def build_causal_margin_series(raw_games: list[dict[str, Any]]) -> list[GameReplayRow]:
    """Generate sequential pre-game margin predictions strictly from prior game scores."""
    team_net_hist: dict[str, list[float]] = {}
    resid_hist: list[float] = []
    rows: list[GameReplayRow] = []

    for g in raw_games:
        home = str(g["home_team"])
        away = str(g["away_team"])
        hfa = 1.56
        h_prior = team_net_hist.get(home, [])[-8:]
        a_prior = team_net_hist.get(away, [])[-8:]
        h_strength = sum(h_prior) / len(h_prior) if h_prior else 0.0
        a_strength = sum(a_prior) / len(a_prior) if a_prior else 0.0

        # Pure football point-differential projection + minor wind compression (zero market inputs)
        roof = str(g.get("roof") or "outdoors").strip().lower()
        wind = 0.0 if roof in {"dome", "closed"} or g.get("wind") is None else float(g["wind"])
        pred_margin = 0.55 * (h_strength - a_strength) + hfa
        scale_hat = (
            float(np.std(resid_hist[-120:])) if len(resid_hist) >= 30 else 13.5
        )
        scale_hat = max(9.0, min(18.0, scale_hat))

        actual_margin = float(g["home_score"]) - float(g["away_score"])
        rows.append(
            GameReplayRow(
                game_id=str(g["game_id"]),
                season=int(g["season"]),
                week=int(g["week"]),
                home_team=home,
                away_team=away,
                roof=roof,
                wind_mph=wind,
                actual_margin=actual_margin,
                pred_margin=pred_margin,
                scale_hat=scale_hat,
            )
        )

        # Update causal history AFTER prediction
        resid_hist.append(actual_margin - pred_margin)
        team_net_hist.setdefault(home, []).append(actual_margin)
        team_net_hist.setdefault(away, []).append(-actual_margin)

    return rows


def _summarize_strata(records: list[dict[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    buckets = ("global", "outdoor", "wind_10_14", "wind_15+")
    for b in buckets:
        sub = [r for r in records if b in r["groups"]]
        if not sub:
            out[b] = {"n": 0, "coverage": None, "mean_half_width": None, "coverage_err": None}
            continue
        cov = sum(r["covered"] for r in sub) / float(len(sub))
        hw = sum(r["half_width"] for r in sub) / float(len(sub))
        out[b] = {
            "n": len(sub),
            "coverage": round(cov, 4),
            "mean_half_width": round(hw, 3),
            "coverage_err": round(abs(cov - TARGET_COVERAGE), 4),
        }
    return out


def run_sarc_cp(
    rows: list[GameReplayRow],
    *,
    kappa: float,
    eval_seasons: set[int],
) -> dict[str, Any]:
    """Run causal SARC-CP sequentially and summarize target eval seasons."""
    model = SarcCpShrinkage(alpha=0.10, kappa=kappa)
    eval_records: list[dict[str, Any]] = []
    for row in rows:
        q_t = model.predict_quantile(roof=row.roof, wind_mph=row.wind_mph)
        hw = q_t * row.scale_hat
        err = abs(row.actual_margin - row.pred_margin)
        norm_err = err / row.scale_hat
        covered = 1.0 if err <= hw else 0.0
        if row.season in eval_seasons:
            eval_records.append(
                {
                    "groups": assign_weather_groups(row.roof, row.wind_mph),
                    "covered": covered,
                    "half_width": hw,
                }
            )
        model.update(norm_err=norm_err, roof=row.roof, wind_mph=row.wind_mph)
    return _summarize_strata(eval_records)


def run_pooled_gcaci(
    rows: list[GameReplayRow],
    *,
    gamma: float,
    n_min: int,
    eval_seasons: set[int],
) -> dict[str, Any]:
    """Run causal Pooled Normalized-GCACI sequentially and summarize target eval seasons."""
    model = PooledNormalizedGCACI(alpha=0.10, gamma=gamma, n_min=n_min)
    eval_records: list[dict[str, Any]] = []
    pruned_count = 0
    for row in rows:
        band = model.predict_band(
            y_hat=row.pred_margin,
            scale_hat=row.scale_hat,
            roof=row.roof,
            wind_mph=row.wind_mph,
        )
        err = abs(row.actual_margin - row.pred_margin)
        covered = 1.0 if err <= band.half_width else 0.0
        if row.season in eval_seasons:
            if band.pruned_to_outdoor:
                pruned_count += 1
            eval_records.append(
                {
                    "groups": assign_weather_groups(row.roof, row.wind_mph),
                    "covered": covered,
                    "half_width": band.half_width,
                }
            )
        model.update(
            y_true=row.actual_margin,
            y_hat=row.pred_margin,
            scale_hat=row.scale_hat,
            roof=row.roof,
            wind_mph=row.wind_mph,
            band=band,
        )
    summary = _summarize_strata(eval_records)
    summary["pruned_windy_games_routed_to_outdoor"] = pruned_count
    return summary


def main() -> None:
    """Execute 2019-2021 parameter selection and disjoint 2022-2025 conformal evaluation."""
    raw = load_game_outcomes(SELECTION_SEASONS + EVAL_SEASONS)
    rows = build_causal_margin_series(raw)

    sel_set = set(SELECTION_SEASONS)
    eval_set = set(EVAL_SEASONS)
    sel_ids = [r.game_id for r in rows if r.season in sel_set]
    eval_ids = [r.game_id for r in rows if r.season in eval_set]
    assert_disjoint(sel_ids, eval_ids)

    # Selection fold (2019-2021 ONLY) tuning
    sarc_sel: dict[str, Any] = {}
    best_kappa = SARC_KAPPA_GRID[0]
    best_kappa_err = math.inf
    for k in SARC_KAPPA_GRID:
        res = run_sarc_cp(rows, kappa=float(k), eval_seasons=sel_set)
        sarc_sel[str(k)] = res
        wind_err = float(res["wind_15+"]["coverage_err"] or 1.0) + float(
            res["wind_10_14"]["coverage_err"] or 1.0
        )
        if wind_err < best_kappa_err:
            best_kappa_err = wind_err
            best_kappa = k

    gcaci_sel: dict[str, Any] = {}
    best_gamma = 0.05
    best_gamma_err = math.inf
    for gamma in (0.03, 0.05, 0.08):
        res = run_pooled_gcaci(rows, gamma=gamma, n_min=30, eval_seasons=sel_set)
        gcaci_sel[str(gamma)] = res
        wind_err = float(res["wind_15+"]["coverage_err"] or 1.0) + float(
            res["global"]["coverage_err"] or 1.0
        )
        if wind_err < best_gamma_err:
            best_gamma_err = wind_err
            best_gamma = gamma

    # Disjoint 2022-2025 out-of-sample evaluation
    legacy_eval = run_sarc_cp(rows, kappa=float(LEGACY_STIFF_KAPPA), eval_seasons=eval_set)
    sarc_tuned_eval = run_sarc_cp(rows, kappa=float(best_kappa), eval_seasons=eval_set)
    gcaci_eval = run_pooled_gcaci(rows, gamma=best_gamma, n_min=30, eval_seasons=eval_set)

    # Sanity verification of e-process gate utility
    gate_passes_example = e_process_recalibration_gate(0.23986, 0.23850, 24.0)
    gate_blocks_weak_example = e_process_recalibration_gate(0.23986, 0.23960, 24.0)

    payload: dict[str, Any] = {
        "schema_version": "dec2026_ws3_conformal_v1",
        "zero_market_inputs": True,
        "selection_seasons": SELECTION_SEASONS,
        "eval_seasons": EVAL_SEASONS,
        "selection_games": len(sel_ids),
        "eval_games": len(eval_ids),
        "selected_params": {
            "sarc_best_kappa": best_kappa,
            "gcaci_best_gamma": best_gamma,
            "hg_crc_n_min": 30,
        },
        "selection_2019_2021": {
            "sarc_grid": sarc_sel,
            "pooled_gcaci_grid": gcaci_sel,
        },
        "disjoint_eval_2022_2025": {
            "legacy_sarc_kappa_200": legacy_eval,
            "sarc_tuned": sarc_tuned_eval,
            "pooled_normalized_gcaci": gcaci_eval,
        },
        "e_process_gate_checks": {
            "pass_at_E24_dBrier_m00136": gate_passes_example,
            "reject_at_E24_dBrier_m00026": gate_blocks_weak_example,
        },
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUT_PATH} | best_kappa={best_kappa} | best_gamma={best_gamma}")
    print("Legacy kappa=200 (2022-2025):", json.dumps(legacy_eval))
    print("Pooled Normalized-GCACI (2022-2025):", json.dumps(gcaci_eval))
    print(f"SARC-CP kappa={best_kappa} (2022-2025):", json.dumps(sarc_tuned_eval))


if __name__ == "__main__":
    main()
