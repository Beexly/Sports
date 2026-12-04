#!/usr/bin/env python3
"""
NBA Duma (2026) Conditioned Empirical-Bayes 3-Referee Crew Estimator
and van Bommel & Bornn (arXiv:1602.08754v2) Causal Arena Scorekeeper Bias (w2-s02).

Core doctrines and trap-blockers:
1. Strict causality (< game_date): All historical team_box, player_box, PBP foul,
   and referee history rows are filtered strictly `< cutoff game_date`.
2. Duma (2026) 3-Referee Crew Empirical Bayes + Severini (3e) Conditioning:
   - Computes lake-conditioned foul, FTA, pace, and clutch foul-leverage baselines
     from historical team_box + PBP strictly `< game_date`.
   - Shrinks individual official and 3-referee crew residuals toward 0 via
     James-Stein / Empirical-Bayes posterior weighting with honest crew_eb_var.
   - Emits explicit `"honest_empty": "referee: unassigned at build time"` when
     officials are not yet posted (pre-9 AM ET or missing matchup assignment).
   - Trap-Blocker #12: Crew priors may ONLY wire to
     `allowed_targets = ("totals", "foul_hazard", "fta_scorer_props")`.
     Any "ref hates team" or side-bet multiplier (spread/ML/side) is banned.
3. van Bommel & Bornn (arXiv:1602.08754v2) Causal Arena Scorekeeper Bias:
   - Estimates causal arena generosity (`beta_G`) and home-only bias (`beta_B`)
     across AST, BLK, and STL using paired home-vs-away games strictly `< game_date`.
   - Trap-Blocker #3 (Two-Sided Scorekeeper Bias):
     * `strip_scorekeeper_bias_upstream(...)`: de-biases raw player AST/BLK/STL
       stats before learning true player creation and rim/disruption rates.
     * `reapply_scorekeeper_bias_downstream(...)`: re-applies the actual game
       venue scorekeeper multiplier (plus position-heterogeneous AST inflation
       guardrails for PG vs C) when projecting box-score outcomes in that arena.

Pure 7-bit ASCII only. Relative Path(__file__) roots only.
"""

from __future__ import annotations

import argparse
from datetime import date, datetime, timezone
import json
import math
from pathlib import Path
import re
from typing import Any, Dict, FrozenSet, List, Mapping, Optional, Sequence, Tuple

import duckdb
import numpy as np
import pandas as pd

from intelligence.nba.nba_live_feeds import (
    CANONICAL_NBA_TEAMS,
    fetch_official_referee_assignments,
    normalize_nba_team,
    to_ascii,
)


REPO_ROOT = Path(__file__).resolve().parents[3]
DATA_NBA_DIR = REPO_ROOT / "data" / "nba"
LAKE_DIR = DATA_NBA_DIR / "lake"
TEAM_BOX_PATH = LAKE_DIR / "team_box.parquet"
PLAYER_BOX_PATH = LAKE_DIR / "player_box.parquet"
SCHEDULE_PATH = LAKE_DIR / "schedule.parquet"
PBP_DIR = LAKE_DIR / "pbp"
DEFAULT_OUT_JSON = DATA_NBA_DIR / "nba_referee_and_scorekeeper_eb.json"

ALLOWED_CREW_TARGETS: Tuple[str, ...] = (
    "totals",
    "foul_hazard",
    "fta_scorer_props",
)
BANNED_SIDE_BET_TARGETS: FrozenSet[str] = frozenset(
    {
        "spread",
        "moneyline",
        "side",
        "side_bet",
        "team_spread",
        "team_ml",
        "h2h",
        "ref_hates_team",
        "home_away_whistle_side",
        "team_win_margin",
    }
)
HONEST_EMPTY_UNASSIGNED_CREW = "referee: unassigned at build time"
SCOREKEEPER_STATS: Tuple[str, ...] = ("AST", "BLK", "STL")
BUBBLE_VENUE_NAME = "ESPN Wide World of Sports Complex"

# van Bommel & Bornn (2016, arXiv:1602.08754v2) relative PG (+3.76%) vs C (-4.01%)
# position sensitivity anchors for AST scorekeeper heterogeneity.
VAN_BOMMEL_BORNN_POS_ANCHORS: Dict[str, float] = {
    "PG": 1.24,
    "G": 1.12,
    "SG": 1.05,
    "SF": 0.96,
    "F": 0.92,
    "PF": 0.88,
    "C": 0.76,
}

# Prior referee-level standard deviations (per-48 game level) grounded in Duma (2026)
# and NBA officiating variance literature when individual referee history is sparse.
DEFAULT_PRIOR_REF_TAU_PF_48 = 1.65
DEFAULT_PRIOR_REF_TAU_FTA_48 = 2.40
DEFAULT_PRIOR_REF_TAU_PACE_48 = 1.10
DEFAULT_ROLE_WEIGHTS: Tuple[float, float, float] = (0.40, 0.30, 0.30)


class RefereeSideBetBiasError(ValueError):
    """Raised under Trap-Blocker #12 when crew priors are wired to side bets."""


class CausalityLeakageError(ValueError):
    """Raised when future rows (>= game_date) violate strict causal isolation."""


# ---------------------------------------------------------------------------
# Causal Date & Name Helpers
# ---------------------------------------------------------------------------


def _normalize_cutoff_date(game_date: str | date | datetime) -> str:
    """Normalize a cutoff game_date to YYYY-MM-DD."""
    if isinstance(game_date, datetime):
        return game_date.strftime("%Y-%m-%d")
    if isinstance(game_date, date):
        return game_date.strftime("%Y-%m-%d")
    text = to_ascii(game_date).strip()
    if len(text) >= 10 and re.match(r"^\d{4}-\d{2}-\d{2}", text):
        return text[:10]
    raise ValueError(f"Invalid game_date format (expected YYYY-MM-DD): {game_date!r}")


def _current_utc_date_str() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def normalize_referee_name(raw_name: Optional[str]) -> str:
    """Normalize an official display name (e.g., 'Scott Foster (#48)') -> 'scott foster'."""
    if not raw_name:
        return ""
    ascii_name = to_ascii(raw_name).strip()
    # Strip trailing badge numbers like '(#48)' or '#48'.
    ascii_name = re.sub(r"\(#?\d+\)", "", ascii_name)
    ascii_name = re.sub(r"#\d+\b", "", ascii_name)
    ascii_name = re.sub(r"[.'`]", "", ascii_name.lower())
    return re.sub(r"\s+", " ", ascii_name).strip()


def _normalize_position(position: Optional[str]) -> str:
    if not position:
        return ""
    pos = to_ascii(position).upper().strip()
    if pos in VAN_BOMMEL_BORNN_POS_ANCHORS:
        return pos
    if "PG" in pos or "POINT" in pos:
        return "PG"
    if "SG" in pos or "SHOOT" in pos:
        return "SG"
    if "SF" in pos or "SMALL" in pos:
        return "SF"
    if "PF" in pos or "POWER" in pos:
        return "PF"
    if pos.startswith("G"):
        return "G"
    if pos.startswith("F"):
        return "F"
    if pos.startswith("C"):
        return "C"
    return ""


def _clip(val: float, lo: float, hi: float) -> float:
    return float(max(lo, min(hi, float(val))))


# ---------------------------------------------------------------------------
# Part 1: Duma (2026) Conditioned Empirical-Bayes 3-Referee Crew Estimator
# ---------------------------------------------------------------------------


def _load_causal_game_foul_frame(
    cutoff_date: str,
    *,
    team_box_path: Path = TEAM_BOX_PATH,
    schedule_path: Path = SCHEDULE_PATH,
    pbp_dir: Path = PBP_DIR,
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Load strictly causal (< cutoff_date) game-level foul, FTA, pace, and PBP
    foul-leverage statistics using DuckDB.
    """
    con = duckdb.connect()
    try:
        tb_posix = team_box_path.as_posix()
        sched_posix = schedule_path.as_posix()

        tb_df = con.execute(
            f"""
            SELECT
                CAST(tb.game_id AS BIGINT) AS game_id,
                CAST(tb.game_date AS VARCHAR) AS game_date,
                CAST(tb.season AS INTEGER) AS season,
                CAST(tb.season_type AS INTEGER) AS season_type,
                tb.team_abbreviation,
                tb.opponent_team_abbreviation,
                tb.team_home_away,
                CAST(tb.assists AS DOUBLE) AS assists,
                CAST(tb.blocks AS DOUBLE) AS blocks,
                CAST(tb.steals AS DOUBLE) AS steals,
                CAST(tb.fouls AS DOUBLE) AS fouls,
                CAST(tb.free_throws_attempted AS DOUBLE) AS fta,
                CAST(tb.field_goals_made AS DOUBLE) AS fgm,
                CAST(tb.field_goals_attempted AS DOUBLE) AS fga,
                CAST(tb.three_point_field_goals_made AS DOUBLE) AS fg3m,
                CAST(tb.three_point_field_goals_attempted AS DOUBLE) AS fg3a,
                CAST(tb.offensive_rebounds AS DOUBLE) AS oreb,
                CAST(tb.turnovers AS DOUBLE) AS tov,
                CAST(tb.team_score AS DOUBLE) AS team_score,
                COALESCE(s.neutral_site, FALSE) AS neutral_site,
                COALESCE(s.venue_full_name, '') AS venue_full_name
            FROM read_parquet('{tb_posix}') tb
            LEFT JOIN read_parquet('{sched_posix}') s
                ON CAST(tb.game_id AS BIGINT) = CAST(s.game_id AS BIGINT)
            WHERE CAST(tb.game_date AS VARCHAR) < ?
              AND tb.season_type IN (2, 3)
            """,
            [cutoff_date],
        ).df()

        if tb_df.empty:
            return pd.DataFrame(), {
                "pbp_total_fouls": 0,
                "pbp_shooting_fouls": 0,
                "pbp_clutch_fouls": 0,
                "pbp_games": 0,
            }

        tb_df["game_date"] = tb_df["game_date"].astype(str).str.slice(0, 10)
        if (tb_df["game_date"] >= cutoff_date).any():
            raise CausalityLeakageError(
                f"Team box query returned row >= slate_date {cutoff_date}"
            )

        tb_df["team"] = tb_df["team_abbreviation"].map(normalize_nba_team)
        tb_df["opp"] = tb_df["opponent_team_abbreviation"].map(normalize_nba_team)
        tb_df = tb_df[
            tb_df["team"].isin(CANONICAL_NBA_TEAMS)
            & tb_df["opp"].isin(CANONICAL_NBA_TEAMS)
        ].copy()

        # Load game-level PBP foul counts and OT period counts strictly < slate_date.
        pbp_files = sorted(pbp_dir.glob("pbp_*.parquet"))
        pbp_summary = {
            "pbp_total_fouls": 0,
            "pbp_shooting_fouls": 0,
            "pbp_clutch_fouls": 0,
            "pbp_games": 0,
        }
        pbp_game_df = pd.DataFrame(
            columns=[
                "game_id",
                "max_period",
                "pbp_fouls",
                "pbp_shooting_fouls",
                "pbp_clutch_fouls",
            ]
        )
        if pbp_files:
            pbp_glob = (pbp_dir / "pbp_*.parquet").as_posix()
            pbp_game_df = con.execute(
                f"""
                SELECT
                    CAST(game_id AS BIGINT) AS game_id,
                    MAX(CAST(game_date AS VARCHAR)) AS max_game_date,
                    MAX(CAST(period AS INTEGER)) AS max_period,
                    SUM(CASE WHEN lower(type_text) LIKE '%foul%' THEN 1 ELSE 0 END) AS pbp_fouls,
                    SUM(CASE WHEN lower(type_text) LIKE '%shooting foul%' THEN 1 ELSE 0 END) AS pbp_shooting_fouls,
                    SUM(
                        CASE
                            WHEN lower(type_text) LIKE '%foul%'
                             AND CAST(period AS INTEGER) >= 4
                             AND CAST(start_game_seconds_remaining AS DOUBLE) <= 120.0
                             AND ABS(CAST(home_score AS DOUBLE) - CAST(away_score AS DOUBLE)) <= 5.0
                            THEN 1 ELSE 0
                        END
                    ) AS pbp_clutch_fouls
                FROM read_parquet('{pbp_glob}', union_by_name=true)
                WHERE CAST(game_date AS VARCHAR) < ?
                GROUP BY 1
                """,
                [cutoff_date],
            ).df()
            if not pbp_game_df.empty:
                if (pbp_game_df["max_game_date"].astype(str).str.slice(0, 10) >= cutoff_date).any():
                    raise CausalityLeakageError(
                        f"PBP query returned row >= slate_date {cutoff_date}"
                    )
                pbp_game_df = pbp_game_df.drop(columns=["max_game_date"])
                pbp_summary = {
                    "pbp_total_fouls": int(pbp_game_df["pbp_fouls"].sum()),
                    "pbp_shooting_fouls": int(pbp_game_df["pbp_shooting_fouls"].sum()),
                    "pbp_clutch_fouls": int(pbp_game_df["pbp_clutch_fouls"].sum()),
                    "pbp_games": int(len(pbp_game_df)),
                }
    finally:
        con.close()

    tb_df["poss_est"] = (
        tb_df["fga"] + 0.44 * tb_df["fta"] - tb_df["oreb"] + tb_df["tov"]
    ).clip(lower=60.0)

    home_df = tb_df[tb_df["team_home_away"] == "home"].copy()
    away_df = tb_df[tb_df["team_home_away"] == "away"].copy()
    paired = home_df.merge(
        away_df,
        on="game_id",
        suffixes=("_home", "_away"),
        how="inner",
    )
    if paired.empty:
        return pd.DataFrame(), pbp_summary

    if not pbp_game_df.empty:
        paired = paired.merge(pbp_game_df, on="game_id", how="left")
    else:
        paired["max_period"] = 4
        paired["pbp_fouls"] = paired["fouls_home"] + paired["fouls_away"]
        paired["pbp_shooting_fouls"] = 0.0
        paired["pbp_clutch_fouls"] = 0.0

    paired["max_period"] = paired["max_period"].fillna(4).astype(int).clip(lower=4)
    paired["game_minutes"] = 48.0 + 5.0 * (paired["max_period"] - 4).clip(lower=0)
    scale_48 = 48.0 / paired["game_minutes"]

    paired["game_date"] = paired["game_date_home"]
    paired["season"] = paired["season_home"].astype(int)
    paired["is_playoff"] = (paired["season_type_home"] == 3).astype(float)
    paired["home_team"] = paired["team_home"]
    paired["away_team"] = paired["team_away"]
    paired["total_pf"] = paired["fouls_home"] + paired["fouls_away"]
    paired["total_fta"] = paired["fta_home"] + paired["fta_away"]
    paired["total_pts"] = paired["team_score_home"] + paired["team_score_away"]
    paired["game_poss"] = 0.5 * (paired["poss_est_home"] + paired["poss_est_away"])
    paired["pf_per_48"] = paired["total_pf"] * scale_48
    paired["fta_per_48"] = paired["total_fta"] * scale_48
    paired["pace_poss_per_48"] = paired["game_poss"] * scale_48
    paired["signed_foul_disparity_home"] = paired["fouls_away"] - paired["fouls_home"]
    paired["combined_fg_pct"] = (
        (paired["fgm_home"] + paired["fgm_away"])
        / (paired["fga_home"] + paired["fga_away"]).clip(lower=1.0)
    )
    paired["combined_fg3_pct"] = (
        (paired["fg3m_home"] + paired["fg3m_away"])
        / (paired["fg3a_home"] + paired["fg3a_away"]).clip(lower=1.0)
    )
    return paired, pbp_summary


def _fit_severini_conditioned_residuals(
    games_df: pd.DataFrame,
    ridge_lambda: float = 20.0,
) -> Tuple[pd.DataFrame, Dict[str, float]]:
    """
    Severini (Analytic Methods in Sports 3e, pp. 410-411) + Duma (2026)
    fixed-effects conditioning:
      y_g = b0 + b1*fg_pct + b2*fg3_pct + b3*is_playoff + tau_home + omega_away + lambda_season + eps_g
    Returns conditioned residuals per game_id and residual variances.
    """
    if games_df.empty:
        return games_df, {
            "sigma2_pf_per_48": 36.0,
            "sigma2_fta_per_48": 64.0,
            "sigma2_pace_per_48": 18.0,
        }

    teams = sorted(set(games_df["home_team"]).union(set(games_df["away_team"])))
    seasons = sorted(games_df["season"].unique().tolist())
    t_idx = {t: i for i, t in enumerate(teams)}
    s_idx = {s: i for i, s in enumerate(seasons)}
    n = len(games_df)
    k_t = len(teams)
    k_s = len(seasons)

    # Columns: intercept + fg_pct + fg3_pct + is_playoff + home_FE + away_FE + season_FE
    p_cols = 4 + 2 * k_t + k_s
    X = np.zeros((n, p_cols), dtype=np.float64)
    X[:, 0] = 1.0
    X[:, 1] = games_df["combined_fg_pct"].to_numpy(dtype=np.float64) - 0.46
    X[:, 2] = games_df["combined_fg3_pct"].to_numpy(dtype=np.float64) - 0.36
    X[:, 3] = games_df["is_playoff"].to_numpy(dtype=np.float64)

    rows = np.arange(n)
    hi = games_df["home_team"].map(t_idx).to_numpy()
    ai = games_df["away_team"].map(t_idx).to_numpy()
    si = games_df["season"].map(s_idx).to_numpy()
    X[rows, 4 + hi] = 1.0
    X[rows, 4 + k_t + ai] = 1.0
    X[rows, 4 + 2 * k_t + si] = 1.0

    P = np.eye(p_cols, dtype=np.float64) * float(ridge_lambda)
    P[0, 0] = 0.0
    P[1, 1] = 1.0
    P[2, 2] = 1.0
    P[3, 3] = 1.0

    XtX_inv = np.linalg.pinv(X.T @ X + P)
    df_out = games_df.copy()
    variances: Dict[str, float] = {}

    for col, res_col, var_key, floor_var in (
        ("pf_per_48", "resid_pf_per_48", "sigma2_pf_per_48", 9.0),
        ("fta_per_48", "resid_fta_per_48", "sigma2_fta_per_48", 16.0),
        ("pace_poss_per_48", "resid_pace_per_48", "sigma2_pace_per_48", 6.0),
    ):
        y = games_df[col].to_numpy(dtype=np.float64)
        w = XtX_inv @ (X.T @ y)
        resid = y - X @ w
        df_out[res_col] = resid
        dof = max(1, n - min(p_cols, max(1, n // 4)))
        s2 = float(np.sum(resid * resid) / dof) if n > 5 else float(np.var(y) if n > 1 else floor_var)
        variances[var_key] = float(max(floor_var, s2))

    return df_out, variances


def fit_duma_lake_foul_baseline(
    game_date: str | date | datetime,
    *,
    slate_date: Optional[str | date | datetime] = None,
    team_box_path: Path = TEAM_BOX_PATH,
    schedule_path: Path = SCHEDULE_PATH,
    pbp_dir: Path = PBP_DIR,
) -> Dict[str, Any]:
    """
    Compute strictly causal (< slate_date) NBA baseline foul, FTA, pace, and PBP
    foul-leverage distributions from the historical lake.
    """
    cutoff = _normalize_cutoff_date(slate_date if slate_date is not None else game_date)
    paired, pbp_summary = _load_causal_game_foul_frame(
        cutoff,
        team_box_path=team_box_path,
        schedule_path=schedule_path,
        pbp_dir=pbp_dir,
    )
    if paired.empty:
        return {
            "cutoff_game_date": cutoff,
            "causality_rule": "strict_lt_game_date",
            "n_games": 0,
            "max_game_date": None,
            "pf_per_48_mean": 39.5,
            "fta_per_48_mean": 44.5,
            "pace_poss_per_48_mean": 98.5,
            "total_pts_mean": 224.0,
            "pbp_total_fouls": 0,
            "pbp_shooting_foul_share": 0.45,
            "pbp_clutch_foul_share": 0.025,
            "sigma2_pf_per_48": 36.0,
            "sigma2_fta_per_48": 64.0,
            "sigma2_pace_per_48": 18.0,
            "game_residuals_by_id": {},
        }

    conditioned, variances = _fit_severini_conditioned_residuals(paired)
    total_pbp_fouls = max(1, pbp_summary["pbp_total_fouls"])
    game_residuals_by_id: Dict[int, Dict[str, float]] = {}
    for row in conditioned.itertuples(index=False):
        game_residuals_by_id[int(row.game_id)] = {
            "resid_pf_per_48": float(row.resid_pf_per_48),
            "resid_fta_per_48": float(row.resid_fta_per_48),
            "resid_pace_per_48": float(row.resid_pace_per_48),
            "pf_per_48": float(row.pf_per_48),
            "fta_per_48": float(row.fta_per_48),
            "pace_poss_per_48": float(row.pace_poss_per_48),
            "signed_foul_disparity_home": float(row.signed_foul_disparity_home),
        }

    return {
        "cutoff_game_date": cutoff,
        "causality_rule": "strict_lt_game_date",
        "n_games": int(len(conditioned)),
        "max_game_date": str(conditioned["game_date"].max()),
        "pf_per_48_mean": round(float(conditioned["pf_per_48"].mean()), 4),
        "fta_per_48_mean": round(float(conditioned["fta_per_48"].mean()), 4),
        "pace_poss_per_48_mean": round(float(conditioned["pace_poss_per_48"].mean()), 4),
        "total_pts_mean": round(float(conditioned["total_pts"].mean()), 4),
        "pbp_total_fouls": int(pbp_summary["pbp_total_fouls"]),
        "pbp_shooting_foul_share": round(
            float(pbp_summary["pbp_shooting_fouls"]) / float(total_pbp_fouls), 4
        ),
        "pbp_clutch_foul_share": round(
            float(pbp_summary["pbp_clutch_fouls"]) / float(total_pbp_fouls), 4
        ),
        "sigma2_pf_per_48": round(variances["sigma2_pf_per_48"], 4),
        "sigma2_fta_per_48": round(variances["sigma2_fta_per_48"], 4),
        "sigma2_pace_per_48": round(variances["sigma2_pace_per_48"], 4),
        "game_residuals_by_id": game_residuals_by_id,
    }


def _extract_officials_list(row: Mapping[str, Any]) -> Tuple[str, str, str, List[str]]:
    cc = to_ascii(row.get("crew_chief") or "").strip()
    ref = to_ascii(row.get("referee") or "").strip()
    ump = to_ascii(row.get("umpire") or "").strip()
    if cc and ref and ump:
        return cc, ref, ump, [cc, ref, ump]
    offs = row.get("officials")
    if isinstance(offs, (list, tuple)) and len(offs) >= 3:
        cleaned = [to_ascii(x).strip() for x in offs[:3]]
        return cleaned[0], cleaned[1], cleaned[2], cleaned
    return cc, ref, ump, [x for x in (cc, ref, ump) if x]


def build_unassigned_crew_stub(
    *,
    away_team: str = "",
    home_team: str = "",
    game_date: Optional[str | date | datetime] = None,
    lake_baseline: Optional[Mapping[str, Any]] = None,
    prior_tau2_pf: float = DEFAULT_PRIOR_REF_TAU_PF_48 ** 2,
    role_weights: Tuple[float, float, float] = DEFAULT_ROLE_WEIGHTS,
) -> Dict[str, Any]:
    """
    Build an honest-empty unassigned crew record (pre-9 AM ET or unposted matchup).
    """
    w = np.asarray(role_weights, dtype=np.float64)
    w = w / np.sum(w)
    prior_crew_var = float(np.sum(w * w) * prior_tau2_pf)
    away_norm = normalize_nba_team(away_team) if away_team else ""
    home_norm = normalize_nba_team(home_team) if home_team else ""
    cutoff = _normalize_cutoff_date(game_date) if game_date is not None else _current_utc_date_str()
    return {
        "game": f"{away_norm or away_team} @ {home_norm or home_team}".strip(" @"),
        "away_team": away_norm,
        "home_team": home_norm,
        "cutoff_game_date": cutoff,
        "status": "HONEST_EMPTY_UNASSIGNED_CREW",
        "honest_empty": HONEST_EMPTY_UNASSIGNED_CREW,
        "crew_chief": "",
        "referee": "",
        "umpire": "",
        "officials": [],
        "fta_per_48_mult": 1.0,
        "pf_per_48_mult": 1.0,
        "pace_drag": 0.0,
        "pace_delta_poss_per_48": 0.0,
        "whistle_z": 0.0,
        "crew_eb_var": round(prior_crew_var, 4),
        "n_ref_history_games_total": 0,
        "baseline_pf_per_48": round(
            float((lake_baseline or {}).get("pf_per_48_mean", 39.5)), 4
        ),
        "baseline_fta_per_48": round(
            float((lake_baseline or {}).get("fta_per_48_mean", 44.5)), 4
        ),
        "allowed_targets": list(ALLOWED_CREW_TARGETS),
        "ref_bias_side_bet_banned": True,
        "trap_blocker_12_enforced": True,
    }


def _collect_causal_referee_residuals(
    referee_game_history: Any,
    cutoff_date: str,
    lake_baseline: Mapping[str, Any],
) -> Tuple[Dict[str, List[Dict[str, float]]], int, int]:
    """
    Filter referee_game_history strictly `< cutoff_date` and align each game's
    conditioned residuals (from lake_baseline or supplied game residuals).
    Returns: (ref_name_norm -> list of residual dicts, kept_games, dropped_future_rows)
    """
    if referee_game_history is None:
        return {}, 0, 0

    if isinstance(referee_game_history, pd.DataFrame):
        records = referee_game_history.to_dict(orient="records")
    else:
        records = list(referee_game_history)

    game_resid_map: Mapping[int, Mapping[str, float]] = (
        lake_baseline.get("game_residuals_by_id") or {}
    )
    base_pf = float(lake_baseline.get("pf_per_48_mean", 39.5))
    base_fta = float(lake_baseline.get("fta_per_48_mean", 44.5))
    base_pace = float(lake_baseline.get("pace_poss_per_48_mean", 98.5))

    per_ref: Dict[str, List[Dict[str, float]]] = {}
    kept_games = 0
    dropped_future = 0

    for row in records:
        if not isinstance(row, Mapping):
            continue
        gd_raw = row.get("game_date")
        if not gd_raw:
            continue
        gd = _normalize_cutoff_date(gd_raw)
        if gd >= cutoff_date:
            dropped_future += 1
            continue

        gid_raw = row.get("game_id")
        gid: Optional[int] = int(gid_raw) if gid_raw is not None else None
        resid_entry = game_resid_map.get(gid) if gid is not None else None

        if resid_entry is not None:
            r_pf = float(resid_entry["resid_pf_per_48"])
            r_fta = float(resid_entry["resid_fta_per_48"])
            r_pace = float(resid_entry["resid_pace_per_48"])
        else:
            if "resid_pf_per_48" in row:
                r_pf = float(row["resid_pf_per_48"])
            elif "pf_per_48" in row:
                r_pf = float(row["pf_per_48"]) - base_pf
            else:
                continue
            if "resid_fta_per_48" in row:
                r_fta = float(row["resid_fta_per_48"])
            elif "fta_per_48" in row:
                r_fta = float(row["fta_per_48"]) - base_fta
            else:
                r_fta = 0.0
            if "resid_pace_per_48" in row:
                r_pace = float(row["resid_pace_per_48"])
            elif "pace_poss_per_48" in row:
                r_pace = float(row["pace_poss_per_48"]) - base_pace
            else:
                r_pace = 0.0

        _, _, _, offs = _extract_officials_list(row)
        if not offs:
            continue
        kept_games += 1
        for off in offs:
            norm_off = normalize_referee_name(off)
            if not norm_off:
                continue
            per_ref.setdefault(norm_off, []).append(
                {
                    "resid_pf": r_pf,
                    "resid_fta": r_fta,
                    "resid_pace": r_pace,
                }
            )

    return per_ref, kept_games, dropped_future


def estimate_duma_referee_crew_eb(
    game_date: str | date | datetime,
    *,
    slate_date: Optional[str | date | datetime] = None,
    assignments: Optional[Sequence[Mapping[str, Any]]] = None,
    referee_game_history: Optional[Any] = None,
    lake_baseline: Optional[Mapping[str, Any]] = None,
    prior_tau2_pf: float = DEFAULT_PRIOR_REF_TAU_PF_48 ** 2,
    prior_tau2_fta: float = DEFAULT_PRIOR_REF_TAU_FTA_48 ** 2,
    prior_tau2_pace: float = DEFAULT_PRIOR_REF_TAU_PACE_48 ** 2,
    role_weights: Tuple[float, float, float] = DEFAULT_ROLE_WEIGHTS,
    use_live_cache: bool = True,
) -> Dict[str, Any]:
    """
    Duma (2026) Conditioned Empirical-Bayes 3-Referee Crew Estimator.

    Parameters estimated strictly `< slate_date`:
      - fta_per_48_mult
      - pf_per_48_mult
      - pace_drag (possessions/48 slowed down; positive = slower pace)
      - whistle_z (standardized EB whistle tendency)
      - crew_eb_var (posterior Bayesian variance of 3-ref crew pf_per_48 estimate)
      - honest_empty ("referee: unassigned at build time" when crew unposted)
      - allowed_targets = ("totals", "foul_hazard", "fta_scorer_props")
      - ref_bias_side_bet_banned = True (Trap-Blocker #12)
    """
    cutoff = _normalize_cutoff_date(slate_date if slate_date is not None else game_date)
    baseline = (
        dict(lake_baseline)
        if lake_baseline is not None
        else fit_duma_lake_foul_baseline(cutoff, slate_date=cutoff)
    )
    if _normalize_cutoff_date(baseline.get("cutoff_game_date", cutoff)) != cutoff:
        raise CausalityLeakageError(
            "Provided lake_baseline cutoff_game_date does not match estimator game_date"
        )

    if assignments is None:
        assignments_list = list(fetch_official_referee_assignments(use_cache=use_live_cache))
    else:
        assignments_list = list(assignments)

    per_ref_obs, hist_games_used, dropped_future = _collect_causal_referee_residuals(
        referee_game_history, cutoff, baseline
    )

    sigma2_pf = float(baseline.get("sigma2_pf_per_48", 36.0))
    sigma2_fta = float(baseline.get("sigma2_fta_per_48", 64.0))
    sigma2_pace = float(baseline.get("sigma2_pace_per_48", 18.0))
    base_pf = float(baseline.get("pf_per_48_mean", 39.5))
    base_fta = float(baseline.get("fta_per_48_mean", 44.5))

    w_arr = np.asarray(role_weights, dtype=np.float64)
    w_arr = w_arr / np.sum(w_arr)

    def _shrink_official(
        raw_name: str,
    ) -> Dict[str, Any]:
        norm = normalize_referee_name(raw_name)
        obs = per_ref_obs.get(norm, [])
        n_obs = len(obs)
        if n_obs == 0:
            return {
                "name": to_ascii(raw_name).strip(),
                "norm_name": norm,
                "n_games_lt_date": 0,
                "shrinkage_b_pf": 0.0,
                "theta_pf_48": 0.0,
                "theta_fta_48": 0.0,
                "theta_pace_48": 0.0,
                "post_var_pf": float(prior_tau2_pf),
                "post_var_fta": float(prior_tau2_fta),
                "post_var_pace": float(prior_tau2_pace),
            }

        mean_pf = float(np.mean([x["resid_pf"] for x in obs]))
        mean_fta = float(np.mean([x["resid_fta"] for x in obs]))
        mean_pace = float(np.mean([x["resid_pace"] for x in obs]))

        prec_data_pf = float(n_obs) / sigma2_pf
        prec_prior_pf = 1.0 / max(1e-9, float(prior_tau2_pf))
        b_pf = prec_data_pf / (prec_data_pf + prec_prior_pf)
        post_var_pf = 1.0 / (prec_data_pf + prec_prior_pf)

        prec_data_fta = float(n_obs) / sigma2_fta
        prec_prior_fta = 1.0 / max(1e-9, float(prior_tau2_fta))
        b_fta = prec_data_fta / (prec_data_fta + prec_prior_fta)
        post_var_fta = 1.0 / (prec_data_fta + prec_prior_fta)

        prec_data_pace = float(n_obs) / sigma2_pace
        prec_prior_pace = 1.0 / max(1e-9, float(prior_tau2_pace))
        b_pace = prec_data_pace / (prec_data_pace + prec_prior_pace)
        post_var_pace = 1.0 / (prec_data_pace + prec_prior_pace)

        return {
            "name": to_ascii(raw_name).strip(),
            "norm_name": norm,
            "n_games_lt_date": int(n_obs),
            "shrinkage_b_pf": round(float(b_pf), 4),
            "theta_pf_48": round(float(b_pf * mean_pf), 4),
            "theta_fta_48": round(float(b_fta * mean_fta), 4),
            "theta_pace_48": round(float(b_pace * mean_pace), 4),
            "post_var_pf": round(float(post_var_pf), 4),
            "post_var_fta": round(float(post_var_fta), 4),
            "post_var_pace": round(float(post_var_pace), 4),
        }

    games_out: List[Dict[str, Any]] = []
    replay_center: List[str] = []

    if not assignments_list:
        unassigned_stub = build_unassigned_crew_stub(
            game_date=cutoff,
            lake_baseline=baseline,
            prior_tau2_pf=prior_tau2_pf,
            role_weights=role_weights,
        )
        return {
            "paper_ref": "Duma et al. (2026) - Quantifying Officiating Impact in the NBA (RIM) + Severini 3e",
            "cutoff_game_date": cutoff,
            "causality_rule": "strict_lt_game_date",
            "status": "HONEST_EMPTY_UNASSIGNED_CREW",
            "honest_empty": HONEST_EMPTY_UNASSIGNED_CREW,
            "allowed_targets": list(ALLOWED_CREW_TARGETS),
            "ref_bias_side_bet_banned": True,
            "trap_blocker_12_enforced": True,
            "ref_history_games_used": int(hist_games_used),
            "ref_history_future_rows_dropped": int(dropped_future),
            "ref_history_source": (
                "empirical_ref_history"
                if hist_games_used > 0
                else "conditioned_lake_baseline_no_historical_ref_labels"
            ),
            "live_assignments_count": 0,
            "replay_center": [],
            "lake_baseline": {
                k: v for k, v in baseline.items() if k != "game_residuals_by_id"
            },
            "games": [unassigned_stub],
        }

    for row in assignments_list:
        if not isinstance(row, Mapping):
            continue
        away_team = normalize_nba_team(row.get("away_team") or "")
        home_team = normalize_nba_team(row.get("home_team") or "")
        if not away_team or not home_team:
            game_txt = to_ascii(row.get("game") or "")
            if "@" in game_txt:
                a_raw, h_raw = [p.strip() for p in game_txt.split("@", 1)]
                away_team = away_team or normalize_nba_team(a_raw)
                home_team = home_team or normalize_nba_team(h_raw)

        cc, ref, ump, offs = _extract_officials_list(row)
        if not replay_center and isinstance(row.get("replay_center"), list):
            replay_center = [to_ascii(x).strip() for x in row["replay_center"] if x]

        if not (cc and ref and ump):
            games_out.append(
                build_unassigned_crew_stub(
                    away_team=away_team,
                    home_team=home_team,
                    game_date=cutoff,
                    lake_baseline=baseline,
                    prior_tau2_pf=prior_tau2_pf,
                    role_weights=role_weights,
                )
            )
            continue

        official_details = [_shrink_official(cc), _shrink_official(ref), _shrink_official(ump)]
        delta_pf = float(
            sum(w_arr[i] * official_details[i]["theta_pf_48"] for i in range(3))
        )
        delta_fta = float(
            sum(w_arr[i] * official_details[i]["theta_fta_48"] for i in range(3))
        )
        delta_pace = float(
            sum(w_arr[i] * official_details[i]["theta_pace_48"] for i in range(3))
        )
        crew_eb_var = float(
            sum((w_arr[i] ** 2) * official_details[i]["post_var_pf"] for i in range(3))
        )

        pf_mult = _clip(1.0 + delta_pf / max(1.0, base_pf), 0.85, 1.15)
        fta_mult = _clip(1.0 + delta_fta / max(1.0, base_fta), 0.85, 1.15)
        pace_drag = 0.0 if abs(delta_pace) < 1e-9 else round(-delta_pace, 4)
        whistle_z = 0.0 if abs(delta_pf) < 1e-9 else round(delta_pf / math.sqrt(max(1e-9, crew_eb_var)), 4)
        total_ref_games = sum(int(d["n_games_lt_date"]) for d in official_details)

        games_out.append(
            {
                "game": to_ascii(row.get("game") or f"{away_team} @ {home_team}"),
                "away_team": away_team,
                "home_team": home_team,
                "cutoff_game_date": cutoff,
                "status": (
                    "ASSIGNED_CREW_EB_EMPIRICAL"
                    if total_ref_games > 0
                    else "ASSIGNED_CREW_PRIOR_SHRINK_BASELINE"
                ),
                "honest_empty": None,
                "crew_chief": cc,
                "referee": ref,
                "umpire": ump,
                "officials": offs,
                "fta_per_48_mult": round(fta_mult, 4),
                "pf_per_48_mult": round(pf_mult, 4),
                "pace_drag": pace_drag,
                "pace_delta_poss_per_48": round(delta_pace, 4),
                "whistle_z": whistle_z,
                "crew_eb_var": round(crew_eb_var, 4),
                "n_ref_history_games_total": int(total_ref_games),
                "official_eb_breakdown": official_details,
                "allowed_targets": list(ALLOWED_CREW_TARGETS),
                "ref_bias_side_bet_banned": True,
                "trap_blocker_12_enforced": True,
            }
        )

    any_assigned = any(g.get("honest_empty") is None for g in games_out)
    return {
        "paper_ref": "Duma et al. (2026) - Quantifying Officiating Impact in the NBA (RIM) + Severini 3e",
        "cutoff_game_date": cutoff,
        "causality_rule": "strict_lt_game_date",
        "status": "ASSIGNED" if any_assigned else "HONEST_EMPTY_UNASSIGNED_CREW",
        "honest_empty": None if any_assigned else HONEST_EMPTY_UNASSIGNED_CREW,
        "allowed_targets": list(ALLOWED_CREW_TARGETS),
        "ref_bias_side_bet_banned": True,
        "trap_blocker_12_enforced": True,
        "ref_history_games_used": int(hist_games_used),
        "ref_history_future_rows_dropped": int(dropped_future),
        "ref_history_source": (
            "empirical_ref_history"
            if hist_games_used > 0
            else "conditioned_lake_baseline_no_historical_ref_labels"
        ),
        "live_assignments_count": int(len(games_out)),
        "replay_center": replay_center,
        "lake_baseline": {
            k: v for k, v in baseline.items() if k != "game_residuals_by_id"
        },
        "games": games_out,
    }


def apply_crew_prior_to_market(
    crew_estimate: Mapping[str, Any],
    target_market: str,
    *,
    base_value: float = 1.0,
    raise_on_banned: bool = True,
) -> Dict[str, Any]:
    """
    Enforce Trap-Blocker #12 when applying a 3-referee crew prior to a downstream market.

    Allowed targets ONLY: ("totals", "foul_hazard", "fta_scorer_props").
    Banned: any spread, moneyline, side, or "ref hates team" side-bet multiplier.
    """
    market_key = to_ascii(target_market).strip().lower()
    is_banned = (
        market_key in BANNED_SIDE_BET_TARGETS
        or market_key not in ALLOWED_CREW_TARGETS
        or any(
            tok in market_key
            for tok in ("spread", "moneyline", "side", "h2h", "ref_hates", "win_margin")
        )
    )
    if is_banned:
        if raise_on_banned:
            raise RefereeSideBetBiasError(
                f"Trap-Blocker #12: referee crew prior banned for side-bet/disallowed "
                f"target {target_market!r}; allowed_targets={ALLOWED_CREW_TARGETS}"
            )
        return {
            "applied": False,
            "target_market": market_key,
            "ref_bias_side_bet_banned": True,
            "trap_blocker_12_enforced": True,
            "multiplier": 1.0,
            "adjusted_value": round(float(base_value), 4),
            "reason": "trap_blocker_12_ref_bias_side_bet_banned",
        }

    fta_mult = float(crew_estimate.get("fta_per_48_mult", 1.0))
    pf_mult = float(crew_estimate.get("pf_per_48_mult", 1.0))
    pace_drag = float(crew_estimate.get("pace_drag", 0.0))

    if market_key == "foul_hazard":
        mult = pf_mult
    elif market_key == "fta_scorer_props":
        mult = fta_mult
    else:
        # "totals": combine FTA lift (~18% of total points come from FTs) and pace drag (~2.25 pts per poss).
        fta_pts_effect = 0.18 * (fta_mult - 1.0)
        pace_pts_effect = -pace_drag / 98.5
        mult = _clip(1.0 + fta_pts_effect + pace_pts_effect, 0.92, 1.08)

    return {
        "applied": True,
        "target_market": market_key,
        "ref_bias_side_bet_banned": True,
        "trap_blocker_12_enforced": True,
        "honest_empty": crew_estimate.get("honest_empty"),
        "multiplier": round(float(mult), 4),
        "adjusted_value": round(float(base_value) * float(mult), 4),
        "crew_eb_var": float(crew_estimate.get("crew_eb_var", 0.0)),
    }


# ---------------------------------------------------------------------------
# Part 2: van Bommel & Bornn (arXiv:1602.08754v2) Causal Scorekeeper Bias
# ---------------------------------------------------------------------------


def _load_causal_scorekeeper_frames(
    cutoff_date: str,
    *,
    team_box_df: Optional[pd.DataFrame] = None,
    player_box_df: Optional[pd.DataFrame] = None,
    schedule_df: Optional[pd.DataFrame] = None,
    team_box_path: Path = TEAM_BOX_PATH,
    player_box_path: Path = PLAYER_BOX_PATH,
    schedule_path: Path = SCHEDULE_PATH,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Load strictly causal (< cutoff_date), non-neutral team_box and player_box frames."""
    con = duckdb.connect()
    try:
        if team_box_df is None:
            tb_posix = team_box_path.as_posix()
            sched_posix = schedule_path.as_posix()
            tb = con.execute(
                f"""
                SELECT
                    CAST(tb.game_id AS BIGINT) AS game_id,
                    CAST(tb.season AS INTEGER) AS season,
                    CAST(tb.season_type AS INTEGER) AS season_type,
                    CAST(tb.game_date AS VARCHAR) AS game_date,
                    tb.team_abbreviation,
                    tb.opponent_team_abbreviation,
                    tb.team_home_away,
                    CAST(tb.assists AS DOUBLE) AS assists,
                    CAST(tb.blocks AS DOUBLE) AS blocks,
                    CAST(tb.steals AS DOUBLE) AS steals,
                    CAST(tb.field_goals_made AS DOUBLE) AS fgm,
                    CAST(tb.field_goals_attempted AS DOUBLE) AS fga,
                    CAST(tb.three_point_field_goals_attempted AS DOUBLE) AS fg3a,
                    CAST(tb.free_throws_attempted AS DOUBLE) AS fta,
                    CAST(tb.offensive_rebounds AS DOUBLE) AS oreb,
                    CAST(tb.turnovers AS DOUBLE) AS tov,
                    COALESCE(s.neutral_site, FALSE) AS neutral_site,
                    COALESCE(s.venue_full_name, '') AS venue_full_name
                FROM read_parquet('{tb_posix}') tb
                LEFT JOIN read_parquet('{sched_posix}') s
                    ON CAST(tb.game_id AS BIGINT) = CAST(s.game_id AS BIGINT)
                WHERE CAST(tb.game_date AS VARCHAR) < ?
                  AND tb.season_type IN (2, 3)
                """,
                [cutoff_date],
            ).df()
        else:
            tb = team_box_df.copy()
            if schedule_df is not None and "neutral_site" not in tb.columns:
                sched_cols = [
                    c
                    for c in ("game_id", "neutral_site", "venue_full_name")
                    if c in schedule_df.columns
                ]
                if "game_id" in sched_cols:
                    tb = tb.merge(schedule_df[sched_cols], on="game_id", how="left")
            tb["game_date"] = tb["game_date"].astype(str).str.slice(0, 10)
            tb = tb[tb["game_date"] < cutoff_date].copy()
            if "season_type" in tb.columns:
                tb = tb[tb["season_type"].isin([2, 3])].copy()
            if "field_goals_made" in tb.columns and "fgm" not in tb.columns:
                tb["fgm"] = tb["field_goals_made"]
            if "field_goals_attempted" in tb.columns and "fga" not in tb.columns:
                tb["fga"] = tb["field_goals_attempted"]
            if "three_point_field_goals_attempted" in tb.columns and "fg3a" not in tb.columns:
                tb["fg3a"] = tb["three_point_field_goals_attempted"]
            if "free_throws_attempted" in tb.columns and "fta" not in tb.columns:
                tb["fta"] = tb["free_throws_attempted"]
            if "offensive_rebounds" in tb.columns and "oreb" not in tb.columns:
                tb["oreb"] = tb["offensive_rebounds"]
            if "turnovers" in tb.columns and "tov" not in tb.columns:
                tb["tov"] = tb["turnovers"]

        if not tb.empty:
            tb["game_date"] = tb["game_date"].astype(str).str.slice(0, 10)
            if (tb["game_date"] >= cutoff_date).any():
                raise CausalityLeakageError(
                    f"team_box leaked row >= slate_date {cutoff_date}"
                )
            if "neutral_site" in tb.columns:
                tb = tb[~tb["neutral_site"].fillna(False)].copy()
            if "venue_full_name" in tb.columns:
                tb = tb[tb["venue_full_name"].fillna("") != BUBBLE_VENUE_NAME].copy()
            tb["team"] = tb["team_abbreviation"].map(normalize_nba_team)
            tb["opp"] = tb["opponent_team_abbreviation"].map(normalize_nba_team)
            tb = tb[
                tb["team"].isin(CANONICAL_NBA_TEAMS)
                & tb["opp"].isin(CANONICAL_NBA_TEAMS)
            ].copy()

        if player_box_df is None:
            pb_posix = player_box_path.as_posix()
            pb = con.execute(
                f"""
                SELECT
                    CAST(game_id AS BIGINT) AS game_id,
                    CAST(season AS INTEGER) AS season,
                    CAST(game_date AS VARCHAR) AS game_date,
                    CAST(athlete_id AS VARCHAR) AS athlete_id,
                    athlete_display_name,
                    athlete_position_abbreviation AS pos,
                    team_abbreviation,
                    opponent_team_abbreviation,
                    home_away,
                    CAST(minutes AS DOUBLE) AS minutes,
                    CAST(assists AS DOUBLE) AS assists,
                    CAST(blocks AS DOUBLE) AS blocks,
                    CAST(steals AS DOUBLE) AS steals
                FROM read_parquet('{pb_posix}')
                WHERE CAST(game_date AS VARCHAR) < ?
                  AND season_type IN (2, 3)
                  AND COALESCE(did_not_play, FALSE) = FALSE
                  AND CAST(minutes AS DOUBLE) >= 12.0
                """,
                [cutoff_date],
            ).df()
        else:
            pb = player_box_df.copy()
            if not pb.empty:
                pb["game_date"] = pb["game_date"].astype(str).str.slice(0, 10)
                pb = pb[pb["game_date"] < cutoff_date].copy()
                if "season_type" in pb.columns:
                    pb = pb[pb["season_type"].isin([2, 3])].copy()
                if "did_not_play" in pb.columns:
                    pb = pb[~pb["did_not_play"].fillna(False)].copy()
                if "minutes" in pb.columns:
                    pb = pb[pb["minutes"].astype(float) >= 12.0].copy()
                if "athlete_position_abbreviation" in pb.columns and "pos" not in pb.columns:
                    pb["pos"] = pb["athlete_position_abbreviation"]

        if not pb.empty:
            pb["game_date"] = pb["game_date"].astype(str).str.slice(0, 10)
            if (pb["game_date"] >= cutoff_date).any():
                raise CausalityLeakageError(
                    f"player_box leaked row >= slate_date {cutoff_date}"
                )
            pb["team"] = pb["team_abbreviation"].map(normalize_nba_team)
            pb["opp"] = pb["opponent_team_abbreviation"].map(normalize_nba_team)
            pb = pb[
                pb["team"].isin(CANONICAL_NBA_TEAMS)
                & pb["opp"].isin(CANONICAL_NBA_TEAMS)
            ].copy()
    finally:
        con.close()

    return tb, pb


def _compute_position_ast_guardrails(pb: pd.DataFrame) -> Dict[str, Any]:
    """
    Compute causal within-player home-vs-away AST/36 position heterogeneity
    from player_box (< cutoff_date), blended with van Bommel & Bornn (2016)
    PG vs C sensitivity guardrails.
    """
    sensitivities = dict(VAN_BOMMEL_BORNN_POS_ANCHORS)
    empirical_pos: Dict[str, Dict[str, Any]] = {}

    if pb.empty:
        return {
            "paper_anchor": "van Bommel & Bornn (2016) PG +3.76% vs C -4.01%",
            "player_box_pairs_used": 0,
            "empirical_by_position": {},
            "position_sensitivity": sensitivities,
            "pg_gt_c_guardrail_verified": sensitivities["PG"] > sensitivities["C"],
        }

    work = pb.copy()
    work["pos_norm"] = work["pos"].map(_normalize_position)
    work = work[work["pos_norm"] != ""].copy()
    work["ast_36"] = work["assists"].astype(float) * 36.0 / work["minutes"].astype(float).clip(lower=12.0)

    grp = work.groupby(["athlete_id", "pos_norm", "home_away"], as_index=False).agg(
        n_games=("game_id", "count"),
        ast_36=("ast_36", "mean"),
    )
    piv = grp.pivot(
        index=["athlete_id", "pos_norm"],
        columns="home_away",
        values=["n_games", "ast_36"],
    )
    if ("n_games", "home") not in piv.columns or ("n_games", "away") not in piv.columns:
        return {
            "paper_anchor": "van Bommel & Bornn (2016) PG +3.76% vs C -4.01%",
            "player_box_pairs_used": 0,
            "empirical_by_position": {},
            "position_sensitivity": sensitivities,
            "pg_gt_c_guardrail_verified": sensitivities["PG"] > sensitivities["C"],
        }

    piv.columns = [f"{a}_{b}" for a, b in piv.columns]
    piv = piv.dropna().reset_index()
    piv = piv[(piv["n_games_home"] >= 5) & (piv["n_games_away"] >= 5)].copy()

    if not piv.empty:
        piv["ast36_diff"] = piv["ast_36_home"] - piv["ast_36_away"]
        piv["ast36_pct_diff"] = piv["ast36_diff"] / piv["ast_36_away"].clip(lower=0.25)
        pos_summary = piv.groupby("pos_norm", as_index=False).agg(
            n_players=("athlete_id", "count"),
            mean_ast36_home=("ast_36_home", "mean"),
            mean_ast36_away=("ast_36_away", "mean"),
            mean_ast36_diff=("ast36_diff", "mean"),
            mean_ast36_pct_diff=("ast36_pct_diff", "mean"),
        )
        all_mean_diff = float(piv["ast36_diff"].mean())
        for row in pos_summary.itertuples(index=False):
            p = str(row.pos_norm)
            empirical_pos[p] = {
                "n_players": int(row.n_players),
                "mean_ast36_home": round(float(row.mean_ast36_home), 4),
                "mean_ast36_away": round(float(row.mean_ast36_away), 4),
                "home_minus_away_ast36": round(float(row.mean_ast36_diff), 4),
                "home_minus_away_pct": round(float(row.mean_ast36_pct_diff), 4),
            }
            # Shrink empirical relative sensitivity toward van Bommel & Bornn anchor.
            anchor = VAN_BOMMEL_BORNN_POS_ANCHORS.get(p, 1.0)
            if abs(all_mean_diff) > 1e-6 and int(row.n_players) >= 15:
                emp_rel = _clip(float(row.mean_ast36_diff) / max(0.05, abs(all_mean_diff)), 0.55, 1.45)
                w_emp = min(0.5, float(row.n_players) / 160.0)
                sensitivities[p] = round((1.0 - w_emp) * anchor + w_emp * emp_rel, 4)

    return {
        "paper_anchor": "van Bommel & Bornn (2016) PG +3.76% vs C -4.01%",
        "player_box_pairs_used": int(len(piv)),
        "empirical_by_position": empirical_pos,
        "position_sensitivity": sensitivities,
        "pg_gt_c_guardrail_verified": sensitivities["PG"] > sensitivities["C"],
    }


def fit_causal_arena_scorekeeper_bias(
    game_date: str | date | datetime,
    *,
    slate_date: Optional[str | date | datetime] = None,
    team_box_df: Optional[pd.DataFrame] = None,
    player_box_df: Optional[pd.DataFrame] = None,
    schedule_df: Optional[pd.DataFrame] = None,
    team_box_path: Path = TEAM_BOX_PATH,
    player_box_path: Path = PLAYER_BOX_PATH,
    schedule_path: Path = SCHEDULE_PATH,
    ridge_lambda: float = 20.0,
    recency_half_life_seasons: float = 2.5,
) -> Dict[str, Any]:
    """
    Fit van Bommel & Bornn (arXiv:1602.08754v2) causal home-vs-away arena
    scorekeeper bias (`beta_G`, `beta_B` across AST, BLK, STL) strictly `< slate_date`.

    Model (team-game equation):
      y_{g,s} = b0 + bH*H_{g,s} + tau[team] + omega[opp]
                + beta_G[arena] + beta_B[arena]*H_{g,s} + eps_{g,s}
    where:
      - beta_G[arena]: general arena scorekeeper generosity (applies to visitors & home)
      - beta_B[arena]: home-specific scorekeeper bias (extra lift for home team only)
      - total_home_bias = beta_G + beta_B
      - total_away_bias = beta_G
    """
    cutoff = _normalize_cutoff_date(slate_date if slate_date is not None else game_date)
    tb, pb = _load_causal_scorekeeper_frames(
        cutoff,
        team_box_df=team_box_df,
        player_box_df=player_box_df,
        schedule_df=schedule_df,
        team_box_path=team_box_path,
        player_box_path=player_box_path,
        schedule_path=schedule_path,
    )
    pos_guardrails = _compute_position_ast_guardrails(pb)

    if tb.empty:
        return {
            "paper_ref": "van Bommel & Bornn (2016, arXiv:1602.08754v2)",
            "cutoff_game_date": cutoff,
            "causality_rule": "strict_lt_game_date",
            "n_games": 0,
            "n_team_game_rows": 0,
            "max_game_date": None,
            "league_means": {"AST": 25.0, "BLK": 4.8, "STL": 7.6},
            "league_hfa": {"AST": 0.0, "BLK": 0.0, "STL": 0.0},
            "spreads": {},
            "position_ast_guardrails": pos_guardrails,
            "arenas": {},
        }

    # Build paired home-and-away lookup to obtain opponent denominators and verify complete pairs.
    opp_cols = tb[
        ["game_id", "team", "fga", "fg3a", "fta", "oreb", "tov"]
    ].rename(
        columns={
            "team": "opp",
            "fga": "opp_fga",
            "fg3a": "opp_fg3a",
            "fta": "opp_fta",
            "oreb": "opp_oreb",
            "tov": "opp_tov",
        }
    )
    paired_rows = tb.merge(opp_cols, on=["game_id", "opp"], how="inner")
    # Keep only games where both sides are present (2 rows per game_id).
    counts = paired_rows.groupby("game_id")["team"].transform("count")
    paired_rows = paired_rows[counts == 2].copy()

    if paired_rows.empty:
        return {
            "paper_ref": "van Bommel & Bornn (2016, arXiv:1602.08754v2)",
            "cutoff_game_date": cutoff,
            "causality_rule": "strict_lt_game_date",
            "n_games": 0,
            "n_team_game_rows": 0,
            "max_game_date": None,
            "league_means": {"AST": 25.0, "BLK": 4.8, "STL": 7.6},
            "league_hfa": {"AST": 0.0, "BLK": 0.0, "STL": 0.0},
            "spreads": {},
            "position_ast_guardrails": pos_guardrails,
            "arenas": {},
        }

    paired_rows["arena"] = np.where(
        paired_rows["team_home_away"] == "home",
        paired_rows["team"],
        paired_rows["opp"],
    )
    paired_rows["is_home"] = (paired_rows["team_home_away"] == "home").astype(float)
    paired_rows["opp_2pa"] = (paired_rows["opp_fga"] - paired_rows["opp_fg3a"]).clip(lower=10.0)
    paired_rows["opp_poss"] = (
        paired_rows["opp_fga"]
        + 0.44 * paired_rows["opp_fta"]
        - paired_rows["opp_oreb"]
        + paired_rows["opp_tov"]
    ).clip(lower=60.0)

    paired_rows["AST"] = paired_rows["assists"].astype(float)
    paired_rows["BLK"] = paired_rows["blocks"].astype(float)
    paired_rows["STL"] = paired_rows["steals"].astype(float)
    paired_rows["AST_rate"] = paired_rows["AST"] / paired_rows["fgm"].astype(float).clip(lower=10.0)
    paired_rows["BLK_rate"] = paired_rows["BLK"] / paired_rows["opp_2pa"]
    paired_rows["STL_rate"] = paired_rows["STL"] / paired_rows["opp_poss"]

    max_season = int(paired_rows["season"].max())
    season_age = (max_season - paired_rows["season"].astype(float)).clip(lower=0.0)
    weights = np.power(0.5, season_age / max(0.5, float(recency_half_life_seasons)))

    teams = sorted(paired_rows["team"].unique().tolist())
    t_idx = {t: i for i, t in enumerate(teams)}
    k = len(teams)
    n = len(paired_rows)

    # Design matrix: [intercept, is_home, team_FE(k), opp_FE(k), arena_beta_G(k), arena_beta_B(k)]
    p_cols = 2 + 4 * k
    X = np.zeros((n, p_cols), dtype=np.float64)
    X[:, 0] = 1.0
    X[:, 1] = paired_rows["is_home"].to_numpy(dtype=np.float64)
    rows = np.arange(n)
    ti = paired_rows["team"].map(t_idx).to_numpy()
    oi = paired_rows["opp"].map(t_idx).to_numpy()
    ai = paired_rows["arena"].map(t_idx).to_numpy()
    X[rows, 2 + ti] = 1.0
    X[rows, 2 + k + oi] = 1.0
    X[rows, 2 + 2 * k + ai] = 1.0
    X[rows, 2 + 3 * k + ai] = X[:, 1]

    sqrt_w = np.sqrt(weights.to_numpy(dtype=np.float64))
    Xw = X * sqrt_w[:, None]

    P = np.eye(p_cols, dtype=np.float64) * float(ridge_lambda)
    P[0, 0] = 0.0
    P[1, 1] = 1e-6

    XtWX_inv = np.linalg.pinv(Xw.T @ Xw + P)

    # Raw paired home-vs-away stat differentials per team/arena (using same team at home vs away).
    home_means = (
        paired_rows[paired_rows["is_home"] == 1.0]
        .groupby("team")[["AST", "BLK", "STL"]]
        .agg(["count", "mean"])
    )
    away_means = (
        paired_rows[paired_rows["is_home"] == 0.0]
        .groupby("team")[["AST", "BLK", "STL"]]
        .agg(["count", "mean"])
    )

    arenas_out: Dict[str, Dict[str, Any]] = {t: {} for t in teams}
    league_means: Dict[str, float] = {}
    league_hfa: Dict[str, float] = {}
    spreads: Dict[str, float] = {}

    for stat in SCOREKEEPER_STATS:
        y = paired_rows[stat].to_numpy(dtype=np.float64)
        yw = y * sqrt_w
        coef = XtWX_inv @ (Xw.T @ yw)
        bH = float(coef[1])
        bG_raw = coef[2 + 2 * k : 2 + 3 * k]
        bB_raw = coef[2 + 3 * k : 2 + 4 * k]
        bG = bG_raw - float(np.mean(bG_raw))
        bB = bB_raw - float(np.mean(bB_raw))

        y_rate = paired_rows[f"{stat}_rate"].to_numpy(dtype=np.float64)
        coef_r = XtWX_inv @ (Xw.T @ (y_rate * sqrt_w))
        bG_r_raw = coef_r[2 + 2 * k : 2 + 3 * k]
        bB_r_raw = coef_r[2 + 3 * k : 2 + 4 * k]
        bG_r = bG_r_raw - float(np.mean(bG_r_raw))
        bB_r = bB_r_raw - float(np.mean(bB_r_raw))

        mu_stat = float(np.average(y, weights=weights))
        league_means[stat] = round(mu_stat, 4)
        league_hfa[stat] = round(bH, 4)

        tot_home_vals: List[float] = []
        raw_diffs: List[float] = []
        for idx_t, team in enumerate(teams):
            g_val = float(bG[idx_t])
            b_val = float(bB[idx_t])
            tot_home = g_val + b_val
            tot_away = g_val
            home_mult = _clip(1.0 + tot_home / max(0.5, mu_stat), 0.75, 1.25)
            away_mult = _clip(1.0 + tot_away / max(0.5, mu_stat), 0.75, 1.25)

            n_h = int(home_means.loc[team, (stat, "count")]) if team in home_means.index else 0
            n_a = int(away_means.loc[team, (stat, "count")]) if team in away_means.index else 0
            m_h = float(home_means.loc[team, (stat, "mean")]) if n_h > 0 else mu_stat
            m_a = float(away_means.loc[team, (stat, "mean")]) if n_a > 0 else mu_stat
            raw_diff = m_h - m_a

            tot_home_vals.append(tot_home)
            raw_diffs.append(raw_diff)
            arenas_out[team][stat] = {
                "beta_G": round(g_val, 4),
                "beta_B": round(b_val, 4),
                "total_home_bias": round(tot_home, 4),
                "total_away_bias": round(tot_away, 4),
                "home_multiplier": round(home_mult, 6),
                "away_multiplier": round(away_mult, 6),
                "beta_G_rate": round(float(bG_r[idx_t]), 6),
                "beta_B_rate": round(float(bB_r[idx_t]), 6),
                "raw_paired_home_minus_away": round(raw_diff, 4),
                "n_home_games": n_h,
                "n_away_games": n_a,
            }

        spreads[f"{stat}_beta_G_spread"] = round(float(np.max(bG) - np.min(bG)), 4)
        spreads[f"{stat}_beta_B_spread"] = round(float(np.max(bB) - np.min(bB)), 4)
        spreads[f"{stat}_total_home_bias_spread"] = round(
            float(max(tot_home_vals) - min(tot_home_vals)), 4
        )
        spreads[f"{stat}_raw_paired_diff_spread"] = round(
            float(max(raw_diffs) - min(raw_diffs)), 4
        )

    return {
        "paper_ref": "van Bommel & Bornn (2016, arXiv:1602.08754v2)",
        "cutoff_game_date": cutoff,
        "causality_rule": "strict_lt_game_date",
        "n_games": int(paired_rows["game_id"].nunique()),
        "n_team_game_rows": int(len(paired_rows)),
        "max_game_date": str(paired_rows["game_date"].max()),
        "recency_half_life_seasons": float(recency_half_life_seasons),
        "ridge_lambda": float(ridge_lambda),
        "league_means": league_means,
        "league_hfa": league_hfa,
        "spreads": spreads,
        "position_ast_guardrails": pos_guardrails,
        "arenas": arenas_out,
    }


def get_effective_scorekeeper_multiplier(
    scorekeeper_model: Mapping[str, Any],
    *,
    arena: str,
    is_home: bool,
    stat: str,
    position: Optional[str] = None,
) -> float:
    """
    Compute the exact arena scorekeeper multiplier for `(arena, is_home, stat, position)`.
    Used symmetrically by both `strip_scorekeeper_bias_upstream` and
    `reapply_scorekeeper_bias_downstream` so two-sided de-bias/re-apply is algebraically consistent.
    """
    stat_key = to_ascii(stat).upper().strip()
    if stat_key not in SCOREKEEPER_STATS:
        raise ValueError(f"Unsupported scorekeeper stat {stat!r}; expected {SCOREKEEPER_STATS}")

    arena_norm = normalize_nba_team(arena)
    arenas = scorekeeper_model.get("arenas") or {}
    arena_entry = (arenas.get(arena_norm) or {}).get(stat_key)
    if not arena_entry:
        return 1.0

    base_mult = float(
        arena_entry["home_multiplier"] if is_home else arena_entry["away_multiplier"]
    )

    if stat_key == "AST" and position:
        pos_norm = _normalize_position(position)
        guard = scorekeeper_model.get("position_ast_guardrails") or {}
        sens_map = guard.get("position_sensitivity") or VAN_BOMMEL_BORNN_POS_ANCHORS
        w_pos = float(sens_map.get(pos_norm, 1.0)) if pos_norm else 1.0
        eff_mult = _clip(1.0 + w_pos * (base_mult - 1.0), 0.75, 1.25)
        return float(eff_mult)

    return float(_clip(base_mult, 0.75, 1.25))


def strip_scorekeeper_bias_upstream(
    raw_value: float,
    *,
    arena: str,
    is_home: bool,
    stat: str,
    scorekeeper_model: Mapping[str, Any],
    position: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Trap-Blocker #3 (Upstream De-Bias):
    Strip historical arena scorekeeper bias from raw player AST/BLK/STL counts
    BEFORE learning true player creation, rim protection, and disruption rates,
    so players on generous-scorer home teams are not overrated on the road.
    """
    eff_mult = get_effective_scorekeeper_multiplier(
        scorekeeper_model,
        arena=arena,
        is_home=is_home,
        stat=stat,
        position=position,
    )
    debiased = float(raw_value) / eff_mult
    return {
        "trap_blocker_3_stage": "upstream_strip",
        "arena": normalize_nba_team(arena) or to_ascii(arena),
        "is_home": bool(is_home),
        "stat": to_ascii(stat).upper().strip(),
        "position": _normalize_position(position) if position else None,
        "raw_value": float(raw_value),
        "applied_multiplier": round(eff_mult, 6),
        "debiased_value": debiased,
    }


def strip_player_box_history_upstream(
    player_games: Sequence[Mapping[str, Any]] | pd.DataFrame,
    *,
    scorekeeper_model: Mapping[str, Any],
    stat: str = "AST",
    position: Optional[str] = None,
) -> Dict[str, Any]:
    """
    De-bias a player's sequence of historical games (each with `value` or stat column,
    `arena`, `is_home`) upstream to estimate their arena-neutral true per-game rate.
    """
    stat_key = to_ascii(stat).upper().strip()
    stat_col_aliases = {
        "AST": ("AST", "assists", "value"),
        "BLK": ("BLK", "blocks", "value"),
        "STL": ("STL", "steals", "value"),
    }[stat_key]

    rows = (
        player_games.to_dict(orient="records")
        if isinstance(player_games, pd.DataFrame)
        else list(player_games)
    )
    if not rows:
        return {
            "n_games": 0,
            "raw_mean": 0.0,
            "debiased_true_mean": 0.0,
            "mean_multiplier": 1.0,
        }

    raw_vals: List[float] = []
    debiased_vals: List[float] = []
    mults: List[float] = []
    for row in rows:
        val = None
        for col in stat_col_aliases:
            if col in row and row[col] is not None:
                val = float(row[col])
                break
        if val is None:
            continue
        arena = str(row.get("arena") or "")
        is_home = bool(row.get("is_home", False))
        if not arena:
            team = normalize_nba_team(row.get("team") or row.get("team_abbreviation") or "")
            opp = normalize_nba_team(
                row.get("opp") or row.get("opponent_team_abbreviation") or ""
            )
            arena = team if is_home else opp
        pos = position or row.get("position") or row.get("pos")
        res = strip_scorekeeper_bias_upstream(
            val,
            arena=arena,
            is_home=is_home,
            stat=stat_key,
            scorekeeper_model=scorekeeper_model,
            position=str(pos) if pos else None,
        )
        raw_vals.append(val)
        debiased_vals.append(float(res["debiased_value"]))
        mults.append(float(res["applied_multiplier"]))

    if not raw_vals:
        return {
            "n_games": 0,
            "raw_mean": 0.0,
            "debiased_true_mean": 0.0,
            "mean_multiplier": 1.0,
        }

    return {
        "n_games": len(raw_vals),
        "raw_mean": float(np.mean(raw_vals)),
        "debiased_true_mean": float(np.mean(debiased_vals)),
        "mean_multiplier": float(np.mean(mults)),
    }


def reapply_scorekeeper_bias_downstream(
    debiased_value: float,
    *,
    venue_arena: str,
    is_home: bool,
    stat: str,
    scorekeeper_model: Mapping[str, Any],
    position: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Trap-Blocker #3 (Downstream Re-Apply):
    Re-apply the game's actual venue scorekeeper multiplier (plus position-heterogeneous
    AST inflation guardrails for PG vs C) to an arena-neutral true player projection.
    """
    venue_mult = get_effective_scorekeeper_multiplier(
        scorekeeper_model,
        arena=venue_arena,
        is_home=is_home,
        stat=stat,
        position=position,
    )
    projected = float(debiased_value) * venue_mult
    stat_key = to_ascii(stat).upper().strip()
    return {
        "trap_blocker_3_stage": "downstream_reapply",
        "venue_arena": normalize_nba_team(venue_arena) or to_ascii(venue_arena),
        "is_home": bool(is_home),
        "stat": stat_key,
        "position": _normalize_position(position) if position else None,
        "position_guardrail_applied": bool(stat_key == "AST" and position),
        "debiased_true_value": float(debiased_value),
        "venue_multiplier": round(venue_mult, 6),
        "projected_value": projected,
    }


# ---------------------------------------------------------------------------
# Part 3: Full Artifact Builder & CLI
# ---------------------------------------------------------------------------


def build_and_write_nba_referee_and_scorekeeper_eb(
    game_date: Optional[str | date | datetime] = None,
    *,
    out_json: Path = DEFAULT_OUT_JSON,
    use_live_cache: bool = True,
    assignments: Optional[Sequence[Mapping[str, Any]]] = None,
    referee_game_history: Optional[Any] = None,
) -> Dict[str, Any]:
    """
    Build the full causal Duma (2026) referee crew EB + van Bommel & Bornn (2016)
    arena scorekeeper bias artifact from the real NBA lake + today's live
    official.nba.com 3-referee assignments, and write pure 7-bit ASCII JSON.
    """
    cutoff = _normalize_cutoff_date(game_date) if game_date is not None else _current_utc_date_str()
    referee_crew_estimator = estimate_duma_referee_crew_eb(
        cutoff,
        assignments=assignments,
        referee_game_history=referee_game_history,
        use_live_cache=use_live_cache,
    )
    scorekeeper_bias_model = fit_causal_arena_scorekeeper_bias(cutoff)

    today_slate_summary: List[Dict[str, Any]] = []
    for g in referee_crew_estimator.get("games", []):
        home = g.get("home_team") or ""
        away = g.get("away_team") or ""
        if not home or not away:
            continue
        today_slate_summary.append(
            {
                "game": g.get("game"),
                "away_team": away,
                "home_team": home,
                "venue_arena": home,
                "crew_status": g.get("status"),
                "honest_empty": g.get("honest_empty"),
                "crew_chief": g.get("crew_chief"),
                "referee": g.get("referee"),
                "umpire": g.get("umpire"),
                "crew_fta_per_48_mult": g.get("fta_per_48_mult"),
                "crew_pf_per_48_mult": g.get("pf_per_48_mult"),
                "crew_pace_drag": g.get("pace_drag"),
                "crew_whistle_z": g.get("whistle_z"),
                "crew_eb_var": g.get("crew_eb_var"),
                "ref_bias_side_bet_banned": True,
                "venue_ast_home_mult": round(
                    get_effective_scorekeeper_multiplier(
                        scorekeeper_bias_model, arena=home, is_home=True, stat="AST"
                    ),
                    6,
                ),
                "venue_ast_away_mult": round(
                    get_effective_scorekeeper_multiplier(
                        scorekeeper_bias_model, arena=home, is_home=False, stat="AST"
                    ),
                    6,
                ),
                "venue_blk_home_mult": round(
                    get_effective_scorekeeper_multiplier(
                        scorekeeper_bias_model, arena=home, is_home=True, stat="BLK"
                    ),
                    6,
                ),
                "venue_blk_away_mult": round(
                    get_effective_scorekeeper_multiplier(
                        scorekeeper_bias_model, arena=home, is_home=False, stat="BLK"
                    ),
                    6,
                ),
                "venue_stl_home_mult": round(
                    get_effective_scorekeeper_multiplier(
                        scorekeeper_bias_model, arena=home, is_home=True, stat="STL"
                    ),
                    6,
                ),
                "venue_stl_away_mult": round(
                    get_effective_scorekeeper_multiplier(
                        scorekeeper_bias_model, arena=home, is_home=False, stat="STL"
                    ),
                    6,
                ),
            }
        )

    payload: Dict[str, Any] = {
        "schema_version": "nba_referee_and_scorekeeper_eb_v1",
        "generated_at_utc": _utc_now_iso(),
        "cutoff_game_date": cutoff,
        "causality_rule": "strict_lt_game_date",
        "trap_blockers_enforced": [
            "TRAP-BLOCKER-3-TWO-SIDED-SCOREKEEPER-BIAS",
            "TRAP-BLOCKER-12-REF-SIDE-BET-BAN",
        ],
        "referee_crew_estimator": referee_crew_estimator,
        "scorekeeper_bias_model": scorekeeper_bias_model,
        "today_slate_summary": today_slate_summary,
    }

    out_json.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(payload, indent=2, ensure_ascii=True) + "\n"
    out_json.write_text(serialized, encoding="ascii")
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build causal NBA 3-referee crew EB and arena scorekeeper bias artifact."
    )
    parser.add_argument(
        "--game-date",
        default=None,
        help="Strict causal cutoff YYYY-MM-DD (defaults to current UTC date).",
    )
    parser.add_argument(
        "--out-json",
        default=str(DEFAULT_OUT_JSON),
        help="Output JSON path (default: data/nba/nba_referee_and_scorekeeper_eb.json).",
    )
    parser.add_argument(
        "--no-cache",
        action="store_true",
        help="Bypass disk cache when fetching live official.nba.com referee assignments.",
    )
    args = parser.parse_args()

    payload = build_and_write_nba_referee_and_scorekeeper_eb(
        game_date=args.game_date,
        out_json=Path(args.out_json),
        use_live_cache=not args.no_cache,
    )
    ref_est = payload["referee_crew_estimator"]
    sk_est = payload["scorekeeper_bias_model"]
    print(
        f"Built {args.out_json}: cutoff={payload['cutoff_game_date']}, "
        f"live_crews={ref_est['live_assignments_count']}, "
        f"lake_games={sk_est['n_games']}, "
        f"ast_spread={sk_est['spreads'].get('AST_total_home_bias_spread')}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
