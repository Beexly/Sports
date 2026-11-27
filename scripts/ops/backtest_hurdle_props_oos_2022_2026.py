#!/usr/bin/env python3
"""
Multi-Season (2023-2026) Causal Walk-Forward Backtest: Two-Stage Hurdle-Gamma vs Gaussian Yardage Props.

Closes the "1-week crc32 split vs multi-season 2023-2026 OOS" holdout gap using
100% real local NFLverse weekly box-score datasets:
  - data/nflverse/player_stats_weekly_archive.parquet (1999-2024; uses 2021-2024 history)
  - data/nflverse/stats_player_week_2025.parquet
  - data/nflverse/stats_player_week_2026_w1_w10.parquet

Zero lookahead: for every (player_id, season, week) in eval_seasons=(2023, 2024, 2025, 2026),
only strictly prior regular-season appearances (last <=12 active games) enter zero-hurdle
rate estimation, conditional positive mean/CV estimation, and Gaussian mean/SD estimation.
"""
from __future__ import annotations

import argparse
from collections import defaultdict, deque
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import sys
from typing import Any, Deque, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.markets.hurdle_yardage_and_sgp_copula import (  # noqa: E402
    HurdleYardageSpec,
    price_hurdle_yardage_prop,
)

DEFAULT_OUT_PATH = REPO_ROOT / "data" / "calibration" / "hurdle_props_oos_backtest_2022_2026.json"
MARKET_PRIOR_CV = {"rush_yds": 0.62, "rec_yds": 0.68, "pass_yds": 0.34}
MARKET_YPT = {"rush_yds": 4.4, "rec_yds": 11.5, "pass_yds": 7.2}


def _norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _compute_ece_4bin(probs: np.ndarray, outcomes: np.ndarray) -> float:
    if len(probs) == 0:
        return 0.0
    bins = np.linspace(0.0, 1.0, 5)
    ece = 0.0
    n = len(probs)
    for idx in range(4):
        lo, hi = bins[idx], bins[idx + 1]
        if idx == 3:
            mask = (probs >= lo) & (probs <= hi)
        else:
            mask = (probs >= lo) & (probs < hi)
        cnt = int(np.sum(mask))
        if cnt == 0:
            continue
        ece += (cnt / n) * abs(float(np.mean(probs[mask])) - float(np.mean(outcomes[mask])))
    return round(float(ece), 6)


def _compute_metrics(records: List[Tuple[float, float, int]]) -> Dict[str, Any]:
    """Compute exact Brier, LogLoss, and 4-bin ECE over (p_gauss, p_hurdle, y_over)."""
    n = len(records)
    if n == 0:
        return {
            "n_legs": 0,
            "empirical_over_rate": None,
            "brier_gaussian": None,
            "brier_hurdle": None,
            "brier_delta": None,
            "logloss_gaussian": None,
            "logloss_hurdle": None,
            "logloss_delta": None,
            "ece_4bin_gaussian": None,
            "ece_4bin_hurdle": None,
        }
    pg = np.clip(np.array([r[0] for r in records], dtype=np.float64), 1e-4, 1.0 - 1e-4)
    ph = np.clip(np.array([r[1] for r in records], dtype=np.float64), 1e-4, 1.0 - 1e-4)
    ys = np.array([r[2] for r in records], dtype=np.float64)

    bg = float(np.mean((pg - ys) ** 2))
    bh = float(np.mean((ph - ys) ** 2))
    llg = float(-np.mean(ys * np.log(pg) + (1.0 - ys) * np.log(1.0 - pg)))
    llh = float(-np.mean(ys * np.log(ph) + (1.0 - ys) * np.log(1.0 - ph)))

    return {
        "n_legs": n,
        "empirical_over_rate": round(float(np.mean(ys)), 6),
        "brier_gaussian": round(bg, 6),
        "brier_hurdle": round(bh, 6),
        "brier_delta": round(bh - bg, 6),
        "logloss_gaussian": round(llg, 6),
        "logloss_hurdle": round(llh, 6),
        "logloss_delta": round(llh - llg, 6),
        "ece_4bin_gaussian": _compute_ece_4bin(pg, ys),
        "ece_4bin_hurdle": _compute_ece_4bin(ph, ys),
    }


def load_unified_player_weeks(repo_root: Path = REPO_ROOT) -> pd.DataFrame:
    """Load and normalize 2021-2026 regular-season weekly player stats cleanly."""
    keep_cols = [
        "player_id",
        "player_display_name",
        "position",
        "team",
        "season",
        "week",
        "attempts",
        "passing_yards",
        "carries",
        "rushing_yards",
        "targets",
        "receiving_yards",
    ]
    sources = [
        repo_root / "data" / "nflverse" / "player_stats_weekly_archive.parquet",
        repo_root / "data" / "nflverse" / "stats_player_week_2025.parquet",
        repo_root / "data" / "nflverse" / "stats_player_week_2026_w1_w10.parquet",
    ]
    frames: List[pd.DataFrame] = []
    for src in sources:
        if not src.is_file():
            continue
        df = pd.read_parquet(src)
        if "season_type" in df.columns:
            df = df[df["season_type"].astype(str).str.upper() == "REG"]
        df = df[df["season"].astype(int) >= 2021].copy()
        if "team" not in df.columns and "recent_team" in df.columns:
            df["team"] = df["recent_team"]
        for c in keep_cols:
            if c not in df.columns:
                df[c] = np.nan
        frames.append(df[keep_cols])

    if not frames:
        raise FileNotFoundError("No NFLverse weekly player parquet files found under data/nflverse/")

    merged = pd.concat(frames, ignore_index=True)
    merged["season"] = merged["season"].astype(int)
    merged["week"] = merged["week"].astype(int)
    for num_c in ("attempts", "passing_yards", "carries", "rushing_yards", "targets", "receiving_yards"):
        merged[num_c] = pd.to_numeric(merged[num_c], errors="coerce").fillna(0.0)
    merged["position"] = merged["position"].fillna("").astype(str).str.upper().str.strip()
    merged["player_display_name"] = merged["player_display_name"].fillna(merged["player_id"]).astype(str)
    merged["team"] = merged["team"].fillna("UNK").astype(str).str.upper()

    merged = merged.drop_duplicates(subset=["player_id", "season", "week"], keep="last")
    merged = merged.sort_values(["season", "week", "player_id"], kind="mergesort").reset_index(drop=True)
    return merged


def run_hurdle_oos_backtest(
    repo_root: Path = REPO_ROOT,
    *,
    eval_seasons: Tuple[int, ...] = (2023, 2024, 2025, 2026),
    min_prior_games: int = 4,
    rolling_window: int = 12,
    write_path: Optional[Path] = DEFAULT_OUT_PATH,
) -> Dict[str, Any]:
    """Run strictly causal walk-forward Hurdle-Gamma vs Gaussian OOS evaluation."""
    df = load_unified_player_weeks(repo_root)
    eval_set = set(int(s) for s in eval_seasons)

    # history[(player_id, market)] -> deque of (yards, opportunity_count)
    history: Dict[Tuple[str, str], Deque[Tuple[float, float]]] = defaultdict(lambda: deque(maxlen=rolling_window))

    all_records: List[Tuple[float, float, int]] = []
    by_market: Dict[str, List[Tuple[float, float, int]]] = defaultdict(list)
    by_season: Dict[str, List[Tuple[float, float, int]]] = defaultdict(list)
    low_floor_records: List[Tuple[float, float, int]] = []
    low_floor_under_traps: List[Tuple[float, float, int]] = []  # Gaussian calls Under (p<0.5) on <=16.5

    zero_events_total = 0
    zero_eval_n = 0
    seasons_seen: set[int] = set()

    for row in df.itertuples(index=False):
        pid = str(row.player_id)
        pname = str(row.player_display_name)
        pos = str(row.position)
        tm = str(row.team)
        season = int(row.season)

        candidates: List[Tuple[str, float, float]] = []
        if pos in ("RB", "WR", "TE"):
            if float(row.carries) > 0.0 or float(row.rushing_yards) != 0.0:
                candidates.append(("rush_yds", float(row.rushing_yards), float(row.carries)))
            elif pos == "RB":
                # RB active with targets/snap appearance but 0 carries still counts as 0-yard rush hurdle
                if float(row.targets) > 0.0 or float(row.receiving_yards) != 0.0:
                    candidates.append(("rush_yds", 0.0, 0.0))
            if float(row.targets) > 0.0 or float(row.receiving_yards) != 0.0:
                candidates.append(("rec_yds", float(row.receiving_yards), float(row.targets)))
            elif pos in ("WR", "TE") and float(row.carries) > 0.0:
                candidates.append(("rec_yds", 0.0, 0.0))
        elif pos == "QB":
            if float(row.attempts) >= 10.0:
                candidates.append(("pass_yds", float(row.passing_yards), float(row.attempts)))
            if float(row.carries) > 0.0 or float(row.rushing_yards) != 0.0:
                candidates.append(("rush_yds", float(row.rushing_yards), float(row.carries)))

        for market, actual_yds, opp_cnt in candidates:
            hist_q = history[(pid, market)]
            if season in eval_set and len(hist_q) >= min_prior_games:
                prior_yds = np.array([max(0.0, x[0]) for x in hist_q], dtype=np.float64)
                prior_opps = np.array([x[1] for x in hist_q], dtype=np.float64)
                n_h = len(prior_yds)
                pos_vals = prior_yds[prior_yds > 0.0]

                mu_all = float(np.mean(prior_yds))
                min_mu = 120.0 if market == "pass_yds" else 4.5
                min_opp = 15.0 if market == "pass_yds" else 1.2
                if mu_all >= min_mu and float(np.mean(prior_opps)) >= min_opp and len(pos_vals) >= 2:
                    seasons_seen.add(season)
                    # Line proxy: causal trailing median rounded to nearest .5 (never touches actual_yds)
                    med_raw = float(np.median(prior_yds))
                    line = max(0.5, math.floor(med_raw) + 0.5)
                    y_over = 1 if float(actual_yds) > line else 0

                    # Gaussian estimator on raw trailing stats
                    sd_all = max(5.0, float(np.std(prior_yds, ddof=1)))
                    p_gauss = 1.0 - _norm_cdf((line - mu_all) / sd_all)
                    p_gauss = min(0.995, max(0.005, p_gauss))

                    # Causal Hurdle-Gamma estimator
                    n_zeros = int(np.sum(prior_yds <= 0.0))
                    # Laplace-smoothed zero rate weighted cleanly toward active rate
                    p_zero_causal = (n_zeros + 0.35) / (n_h + 2.5)
                    p_active_pos = min(0.999, max(0.25, 1.0 - p_zero_causal))
                    cond_mean = float(np.mean(pos_vals))
                    raw_cv = (float(np.std(pos_vals, ddof=1)) / max(1.0, cond_mean)) if len(pos_vals) >= 3 else MARKET_PRIOR_CV[market]
                    # Empirical-Bayes shrinkage toward market prior CV
                    prior_cv = MARKET_PRIOR_CV[market]
                    w_emp = len(pos_vals) / (len(pos_vals) + 6.0)
                    cond_cv = min(1.50, max(0.18, w_emp * raw_cv + (1.0 - w_emp) * prior_cv))

                    spec = HurdleYardageSpec(
                        player=pname,
                        team=tm,
                        market=market,
                        p_active_positive=p_active_pos,
                        cond_mean=cond_mean,
                        cond_cv=cond_cv,
                        family="gamma",
                        avg_yards_per_touch=MARKET_YPT[market],
                    )
                    res = price_hurdle_yardage_prop(spec, line=line, lean="UNDER" if p_gauss < 0.5 else "OVER")
                    p_hurdle = min(0.995, max(0.005, float(res["p_over"])))

                    rec = (p_gauss, p_hurdle, y_over)
                    all_records.append(rec)
                    by_market[market].append(rec)
                    by_season[str(season)].append(rec)

                    zero_eval_n += 1
                    if actual_yds <= 0.0:
                        zero_events_total += 1

                    if market in ("rec_yds", "rush_yds") and line <= 16.5:
                        low_floor_records.append(rec)
                        if p_gauss < 0.50:
                            low_floor_under_traps.append(rec)

            # Update causal history AFTER recording OOS prediction
            hist_q.append((max(0.0, actual_yds), opp_cnt))

    overall = _compute_metrics(all_records)
    per_market = {m: _compute_metrics(recs) for m, recs in sorted(by_market.items())}
    per_season = {s: _compute_metrics(recs) for s, recs in sorted(by_season.items())}
    low_floor = _compute_metrics(low_floor_records)
    low_floor_traps = _compute_metrics(low_floor_under_traps)

    report: Dict[str, Any] = {
        "schema": "gse.hurdle_props_oos_backtest.v1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "eval_seasons": sorted(seasons_seen),
        "oos_legs_evaluated": int(overall["n_legs"] or 0),
        "empirical_zero_yard_rate": round(zero_events_total / max(1, zero_eval_n), 6),
        "overall": overall,
        "by_market": per_market,
        "by_season": per_season,
        "rule87_low_floor_le_16_5": {
            **low_floor,
            "gaussian_under_trap_n": low_floor_traps["n_legs"],
            "gaussian_under_trap_empirical_over_rate": low_floor_traps["empirical_over_rate"],
            "gaussian_under_trap_brier_delta": low_floor_traps["brier_delta"],
        },
        "hurdle_beats_gaussian_overall_brier": bool((overall["brier_delta"] or 0.0) < 0.0),
        "hurdle_beats_gaussian_overall_logloss": bool((overall["logloss_delta"] or 0.0) < 0.0),
        "benchmark_caveat": (
            "Lines are causal trailing-median .5 proxies built strictly from prior games (not historical "
            "sportsbook closing prop lines). This validates distributional shape calibration (Two-Stage "
            "Hurdle-Gamma vs Gaussian) across multi-season 2023-2026 NFL box scores, not closing-line arbitrage."
        ),
    }

    if write_path is not None:
        write_path.parent.mkdir(parents=True, exist_ok=True)
        write_path.write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="ascii")
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Multi-Season 2023-2026 Hurdle-Gamma vs Gaussian Prop Backtest")
    parser.add_argument("--out", default=str(DEFAULT_OUT_PATH))
    args = parser.parse_args()
    rep = run_hurdle_oos_backtest(REPO_ROOT, write_path=Path(args.out))
    print(json.dumps({
        "oos_legs_evaluated": rep["oos_legs_evaluated"],
        "eval_seasons": rep["eval_seasons"],
        "empirical_zero_yard_rate": rep["empirical_zero_yard_rate"],
        "overall": rep["overall"],
        "by_market": rep["by_market"],
        "rule87_low_floor_le_16_5": rep["rule87_low_floor_le_16_5"],
    }, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
