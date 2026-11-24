"""
Phase 19: Spatial Tracking, Opportunity Regression-to-Mean & Multi-Sport Kernels (BK-25..BK-27).

Inspired directly by:
  - UnravelSports (`https://github.com/UnravelSports/unravelsports`):
      Spearman (2018) pitch/field-control arrival-time physics & graph separation features.
  - nflverse `ff_opportunity` (`https://github.com/nflverse/nflreadpy`):
      Expected yards/receptions/TDs vs realized production regression-to-mean alpha.
  - SportsDataverse (`https://github.com/sportsdataverse/sportsdataverse-py`):
      Unified multi-sport context adapter across GSE Engine A leagues (NFL, NBA, NHL, CFB).
"""

from __future__ import annotations

import math
from typing import Any, Dict, Optional

import numpy as np


def bk25_unravelsports_spatial_separation_control(
    avg_separation_yds: float,
    avg_cushion_yds: float,
    avg_adot_yds: float,
    avg_yac_above_exp: float = 0.0,
    rush_ryoe_per_att: float = 0.0,
    pct_eight_man_box: float = 20.0,
) -> Dict[str, float]:
    """
    BK-25: UnravelSports / Spearman (2018) Spatial Field-Control & Box-Adjusted Lane Physics.

    Models receiver catch-space control using Spearman's logistic time-to-intercept equation:
      - `t_ball = max(0.35, avg_adot_yds / 18.0)` (ball flight time in seconds at ~18 yds/s)
      - Receiver spatial advantage combines separation at target + cushion decay over ball flight:
        `space_margin = (avg_separation_yds - 2.65) + 0.18 * (avg_cushion_yds - 6.0) - 0.04 * (avg_adot_yds - 9.0)`
      - `spatial_control_prob = sigmoid(space_margin / (0.65 + 0.15 * t_ball))`
      - YAC burst adds post-catch open-field control (`yac_burst_z = avg_yac_above_exp / 2.2`).

    For rushers, adjusts Rushing Yards Over Expected (`RYOE`) for box density (`8+ defenders in box`),
    since generating positive RYOE against stacked 8-man boxes indicates elite spatial lane creation.
    """
    sep = float(avg_separation_yds) if np.isfinite(avg_separation_yds) else 2.85
    cush = float(avg_cushion_yds) if np.isfinite(avg_cushion_yds) else 6.0
    adot = float(avg_adot_yds) if np.isfinite(avg_adot_yds) else 9.0
    yacoe = float(avg_yac_above_exp) if np.isfinite(avg_yac_above_exp) else 0.0
    ryoe = float(rush_ryoe_per_att) if np.isfinite(rush_ryoe_per_att) else 0.0
    box8 = float(pct_eight_man_box) if np.isfinite(pct_eight_man_box) else 20.0

    t_ball = max(0.35, adot / 18.0)
    space_margin = (sep - 2.65) + 0.18 * (cush - 6.0) - 0.04 * (adot - 9.0)
    denom = 0.65 + 0.15 * t_ball
    spatial_rec_control = float(1.0 / (1.0 + math.exp(-np.clip(space_margin / denom, -8.0, 8.0))))
    yac_burst_z = float(np.clip(yacoe / 2.2, -3.5, 3.5))

    # Box-adjusted spatial rushing efficiency (+0.032 yds/att credit per 1% above 20% 8-man box rate)
    box_adj_ryoe = float(np.clip(ryoe + 0.032 * (box8 - 20.0), -4.0, 4.5))

    return {
        "spatial_rec_control_prob": round(spatial_rec_control, 4),
        "spatial_space_margin_yds": round(space_margin, 4),
        "yac_burst_z": round(yac_burst_z, 4),
        "spatial_rb_box_adj_ryoe": round(box_adj_ryoe, 4),
    }


def bk26_ff_opportunity_regression_alpha(
    actual_avg: float,
    expected_avg: float,
    sigma_scale: float,
    expected_trust_weight: float = 0.58,
) -> Dict[str, float]:
    """
    BK-26: nflverse `ff_opportunity` Expected-vs-Actual Regression-to-Mean Alpha.

    Sportsbook prop lines anchor heavily on recent *realized* boxscore averages (`actual_avg`),
    overreacting to short-term TD / YAC / fumble luck. Empirical NFL play-by-play research
    proves future production regresses strongly toward *expected opportunity* (`expected_avg`
    from air yards, red-zone carries, down/distance, and target depth):
      - `luck_residual = actual_avg - expected_avg`
      - Positive `luck_residual` -> player ran HOT (sell high / UNDER regression pull)
      - Negative `luck_residual` -> player ran COLD (buy low / OVER regression boost)
    """
    act = float(actual_avg) if np.isfinite(actual_avg) else 0.0
    exp = float(expected_avg) if np.isfinite(expected_avg) else act
    sig = max(1e-4, float(sigma_scale))
    w = float(np.clip(expected_trust_weight, 0.0, 1.0))

    luck_residual = act - exp
    luck_z = float(np.clip(luck_residual / sig, -4.0, 4.0))
    regressed_mu = float(max(0.0, w * exp + (1.0 - w) * act))
    regression_delta = regressed_mu - act

    return {
        "regressed_mu": round(regressed_mu, 4),
        "luck_residual": round(luck_residual, 4),
        "luck_z": round(luck_z, 4),
        "regression_delta": round(regression_delta, 4),
        "signal_direction": "BUY_LOW_OVER" if luck_z <= -0.5 else ("SELL_HIGH_UNDER" if luck_z >= 0.5 else "NEUTRAL"),
    }


def bk27_sportsdataverse_multisport_context_adapter(
    league: str = "nfl",
    season: int = 2026,
    max_rows: int = 10,
) -> Dict[str, Any]:
    """
    BK-27: Unified SportsDataverse (`sportsdataverse-py`) Multi-Sport Context Adapter.
    Supports GSE Engine A leagues (`nfl`, `nba`, `nhl`, `cfb`) with graceful offline fallback.
    """
    lg = str(league).strip().lower()
    try:
        import sportsdataverse as sdv

        if lg == "nfl" and hasattr(sdv, "nfl"):
            df = sdv.nfl.espn_nfl_schedule(dates=season, return_as_pandas=True)
            return {"status": "sdv_live_ok", "league": lg, "season": season, "rows": int(len(df))}
        if lg == "nba" and hasattr(sdv, "nba"):
            df = sdv.nba.espn_nba_scoreboard(return_as_pandas=True)
            return {"status": "sdv_live_ok", "league": lg, "season": season, "rows": int(len(df))}
        if lg == "nhl" and hasattr(sdv, "nhl"):
            df = sdv.nhl.espn_nhl_scoreboard(return_as_pandas=True)
            return {"status": "sdv_live_ok", "league": lg, "season": season, "rows": int(len(df))}
        if lg == "cfb" and hasattr(sdv, "cfb"):
            df = sdv.cfb.espn_cfb_scoreboard(return_as_pandas=True)
            return {"status": "sdv_live_ok", "league": lg, "season": season, "rows": int(len(df))}
        return {"status": "unsupported_league", "league": lg, "rows": 0}
    except Exception as exc:
        return {"status": "fallback_local_context", "league": lg, "error": str(exc)[:140], "rows": 0}
