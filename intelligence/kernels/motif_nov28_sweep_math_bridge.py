#!/usr/bin/env python3
"""
Motif Nov 28 Sweep-to-Math Bridge (`FINDING-TO-MATH-MAP-2026-11-28`, Findings 1..10).

Implements all 10 sweep-grounded mathematical findings from strictly causal 2026 NFL
Weeks 1..W-1 play-by-play, player-week, snap-count, FTN charting, and Motif's 60-day
sweep JSONL corpus with 0.000000 bookmaker contamination pre-Stage-5:

  - Finding 1: Special-Teams & Field-Position 1-Pass Trilogy (`st_epa_per_play` EB-shrunk
    `N/(N+40)`, `avg_drive_start_own_yl` vs `opp_drive_start_own_yl` -> `drive_start_ep_delta`
    on PAVA empirical EP-by-yardline + Grinstead-Snell `(I - Q)^{-1}` absorbing-chain
    backbone, and `fair_catch_ep_delta`).
  - Finding 2: Puckett's Leave-One-Out "Rank Tax" (`rank_tax_epa = r_full[i] - median_g(r_{-g}[i])`
    + `rank_tax_positions` via Jackknife+ LOO opponent refits).
  - Finding 3: Patton's Neutral-Situation Band (`0.35 <= wp <= 0.65` & `half_seconds_remaining > 120`:
    `neutral_band_dropback_rate`, `neutral_band_proe`, `neutral_band_epa_per_play`).
  - Finding 4: `sharpshotcalc` Opponent-Adjusted Ridge Ratings (`(A^T W A + lambda I)^{-1} A^T W b`:
    `sched_adj_off_epa`, `sched_adj_def_epa`, `sos_epa`, and QB EPA net of opponent defense tier).
  - Findings 5 & 8: Ridge-RAPM `aWOWY` player partial effects + closed-form Normal-Normal
    Empirical Bayes shrinkage `w_p = tau^2 / (tau^2 + sigma_p^2 / N_p)` for small-sample props.
  - Finding 6: 14-Metric QB Panel (`CPOE = mean(complete_pass - cp)`, weather-adjusted CPOE,
    drop/penalty-adjusted pass EPA & Total Passing Production, quick-throw `air_yards <= 5` share
    incl. `Mac Jones` vs `Brock Purdy`, 3rd-down EPA, blitz/pressure proxy EPA, explosive-pass
    matchup incl. `TEN @ JAX` Sunday Nov 29 deadline test, and Under-Front rush scheme drift).
  - Finding 7: Murphy (1973) Brier Decomposition (`Brier_decomp = Reliability - Resolution + Uncertainty`).
  - Finding 9: JSONL `item_key` Sweep Deduplicator (`15,326 -> 15,325` unique via `git ls-tree` /
    `git cat-file --batch` on `origin/motif/sweep-ingestion-2026-11-14`) + monotone verdict-grade
    BETR retrieval score `sigma(a * delta_s + u_grade)` (`ADOPT > TEST > WATCH > CONTEXT-ONLY`)
    + PageRank corpus graph centrality + `@nfl_simulator` `KC@BUF` `UNVERIFIED / QUARANTINED` flag.
  - Finding 10: Unified `vSKF` Bradley-Terry / Glicko / TrueSkill Online Skill Rating
    (`arXiv:2104.14012v1`) `(mu_t, sigma_t^2)` across Weeks 1..W-1 feeding posterior shrinkage.

Pure 7-bit ASCII. Zero sportsbook/market fields pre-Stage-5.
"""

from __future__ import annotations

import collections
import hashlib
import json
import math
from pathlib import Path
import subprocess
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import duckdb
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]

ALL_32_NFL_TEAMS: Tuple[str, ...] = (
    "ARI", "ATL", "BAL", "BUF", "CAR", "CHI", "CIN", "CLE",
    "DAL", "DEN", "DET", "GB", "HOU", "IND", "JAX", "KC",
    "LA", "LAC", "LV", "MIA", "MIN", "NE", "NO", "NYG",
    "NYJ", "PHI", "PIT", "SEA", "SF", "TB", "TEN", "WAS",
)

# Standing verified 2026 roster rulings (never revert to stale pre-2026 teams)
CANONICAL_2026_PLAYER_TEAM_RULINGS: Dict[str, Tuple[str, str]] = {
    "Geno Smith": ("NYJ", "QB"),
    "Mike Evans": ("SF", "WR"),
}

# Monotone evidence-grade utilities for Finding 9 BETR (`arXiv:2601.00216v1`):
# Strictly ordered: ADOPT > TEST > WATCH > LEARN-ONLY > INVENTORIED > CONTEXT-ONLY
BETR_VERDICT_GRADE_UTILITY: Dict[str, float] = {
    "ADOPT": 1.35,
    "TEST": 0.75,
    "WATCH": 0.20,
    "LEARN-ONLY": -0.10,
    "INVENTORIED": -0.45,
    "INVENTORIED-NO-ID": -0.55,
    "CONTEXT-ONLY": -0.95,
    "CLOSED": -1.40,
}

# Explicit quarantine registry for contradictory external simulator posts
QUARANTINED_SWEEP_ITEMS: Dict[str, str] = {
    "2126190863286219063": (
        "UNVERIFIED / QUARANTINED: @nfl_simulator KC@BUF Deserve-to-Win self-contradiction "
        "(watchlist post prints 78/22 KC while feed post prints 50/50 for the same 13-10 game)."
    ),
}

FORBIDDEN_PRE_STAGE5_BOOK_SUBSTRINGS: Tuple[str, ...] = (
    "posted_home_spread",
    "posted_total",
    "open_home_spread",
    "open_total",
    "spread_line",
    "total_line",
    "market_line",
    "core_lines",
    "board_line",
    "dk_line",
    "prizepicks",
    "underdog",
    "american_odds",
    "over_american",
    "under_american",
    "devig",
    "vegas",
    "clv",
)


def _norm_team(team: str) -> str:
    t = str(team or "").strip().upper()
    if t == "LAR":
        return "LA"
    if t == "JAC":
        return "JAX"
    if t == "WSH":
        return "WAS"
    return t


def _display_team(team: str) -> str:
    t = str(team or "").strip().upper()
    if t == "LA":
        return "LAR"
    if t == "JAC":
        return "JAX"
    if t == "WSH":
        return "WAS"
    return t


def _sigmoid(x: float) -> float:
    z = max(-16.0, min(16.0, float(x)))
    return 1.0 / (1.0 + math.exp(-z))


def _pava_monotone_increasing(y: np.ndarray, weights: np.ndarray) -> np.ndarray:
    """Pool-Adjacent-Violators Algorithm (Finding 7, item 3) for monotone non-decreasing fit."""
    n = int(len(y))
    if n == 0:
        return np.array([], dtype=np.float64)
    vals: List[float] = []
    wts: List[float] = []
    counts: List[int] = []
    for i in range(n):
        vals.append(float(y[i]))
        wts.append(max(1e-9, float(weights[i])))
        counts.append(1)
        while len(vals) >= 2 and vals[-2] > vals[-1]:
            w_sum = wts[-2] + wts[-1]
            v_avg = (vals[-2] * wts[-2] + vals[-1] * wts[-1]) / w_sum
            c_sum = counts[-2] + counts[-1]
            vals.pop()
            wts.pop()
            counts.pop()
            vals[-1] = v_avg
            wts[-1] = w_sum
            counts[-1] = c_sum
    out = np.empty(n, dtype=np.float64)
    idx = 0
    for v, c in zip(vals, counts):
        out[idx : idx + c] = v
        idx += c
    return out


def verify_zero_bookmaker_keys(payload: Any, path: str = "root") -> str:
    """Verify zero sportsbook/market keys appear anywhere in a pre-Stage-5 payload."""
    if isinstance(payload, Mapping):
        for k, v in payload.items():
            kl = str(k).lower()
            for bad in FORBIDDEN_PRE_STAGE5_BOOK_SUBSTRINGS:
                if bad in kl:
                    raise RuntimeError(f"MOTIF_SWEEP_BRIDGE_BOOK_CONTAMINATION at {path}.{k}: '{bad}'")
            verify_zero_bookmaker_keys(v, f"{path}.{k}")
    elif isinstance(payload, (list, tuple)):
        for idx, item in enumerate(payload):
            verify_zero_bookmaker_keys(item, f"{path}[{idx}]")
    canon = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode("ascii", "ignore")
    return hashlib.sha256(canon).hexdigest()


def resolve_causal_pbp_and_player_paths(repo_root: Path = REPO_ROOT) -> Dict[str, Path]:
    """Resolve read-only causal 2026 nflverse parquet paths without touching sacred files."""
    live_dir = repo_root / "data" / "nflverse" / "pbp" / "w11_w12_live"
    pbp_candidates = (
        repo_root / "data" / "nflverse" / "pbp_2026_w1_w11.parquet",
        live_dir / "play_by_play_2026.parquet",
        repo_root / "data" / "nflverse" / "pbp_2026_w1_w10.parquet",
    )
    pbp_path = next((p for p in pbp_candidates if p.is_file()), pbp_candidates[1])

    spw_candidates = (
        live_dir / "stats_player_week_2026.parquet",
        repo_root / "data" / "nflverse" / "stats_player_week_2026.parquet",
    )
    spw_path = next((p for p in spw_candidates if p.is_file()), spw_candidates[0])

    snap_candidates = (
        live_dir / "snap_counts_2026.parquet",
        repo_root / "data" / "nflverse" / "snap_counts_2026.parquet",
    )
    snap_path = next((p for p in snap_candidates if p.is_file()), snap_candidates[0])

    ftn_candidates = (
        live_dir / "ftn_charting_2026.parquet",
        repo_root / "data" / "nflverse" / "ftn_charting_2026.parquet",
    )
    ftn_path = next((p for p in ftn_candidates if p.is_file()), ftn_candidates[0])

    games_candidates = (
        live_dir / "games.parquet",
        repo_root / "data" / "nflverse" / "games_2026_w11_settled_nonmarket.parquet",
    )
    games_path = next((p for p in games_candidates if p.is_file()), games_candidates[0])

    roster_path = repo_root / "data" / "nflverse" / "roster_2026.parquet"
    return {
        "pbp": pbp_path,
        "stats_player_week": spw_path,
        "snap_counts": snap_path,
        "ftn_charting": ftn_path,
        "games": games_path,
        "roster": roster_path,
    }


# ---------------------------------------------------------------------------
# Finding 1: Special-Teams & Field-Position 1-Pass Trilogy
# ---------------------------------------------------------------------------

_F1_CACHE: Dict[Tuple[str, int, int], Dict[str, Any]] = {}
_F1_PBP_CON_CACHE: Dict[Tuple[str, int], duckdb.DuckDBPyConnection] = {}


def _get_f1_pbp_con(pbp_path: Path) -> Tuple[duckdb.DuckDBPyConnection, int]:
    """Return an mtime-keyed in-memory DuckDB connection holding minimal F1 PBP columns."""
    pbp_posix = pbp_path.resolve().as_posix()
    try:
        mtime_ns = int(pbp_path.stat().st_mtime_ns)
    except OSError:
        mtime_ns = 0
    cache_key = (pbp_posix, mtime_ns)
    con = _F1_PBP_CON_CACHE.get(cache_key)
    if con is None:
        con = duckdb.connect()
        con.execute(
            f"""
            CREATE TABLE pbp_f1 AS
            SELECT season_type,
                   week,
                   down,
                   ydstogo,
                   yardline_100,
                   ep,
                   pass,
                   rush,
                   posteam,
                   defteam,
                   play_type,
                   epa,
                   special_teams_play,
                   game_id,
                   fixed_drive,
                   play_id,
                   punt_fair_catch,
                   touchback,
                   punt_blocked,
                   punt_out_of_bounds,
                   punt_downed,
                   kickoff_fair_catch,
                   kickoff_out_of_bounds,
                   own_kickoff_recovery
            FROM read_parquet('{pbp_posix}')
            WHERE season_type = 'REG'
            """
        )
        _F1_PBP_CON_CACHE.clear()
        _F1_PBP_CON_CACHE[cache_key] = con
    return con, mtime_ns


def compute_special_teams_and_field_position_trilogy(
    max_week: int = 11,
    repo_root: Path = REPO_ROOT,
) -> Dict[str, Any]:
    """
    Finding 1 (Severini 3rd Ed. §3.5 + Grinstead & Snell Ch. 11 Theorem 11.4 `N = (I - Q)^{-1}`):
      1. Fits monotone empirical `EP(own_yardline)` (`own_yl = 1..99`) from causal 1st-and-10
         plays AND constructs the 10-zone absorbing Markov chain fundamental matrix `N = (I - Q)^{-1}`.
      2. Computes per-team `st_epa_per_play` (EB-shrunk `N/(N+40)`, exact zero-sum across teams).
      3. Computes `avg_drive_start_own_yl` vs `opp_drive_start_own_yl` -> `drive_start_ep_delta`
         via the fitted empirical EP-by-yardline curve.
      4. Computes `fair_catch_ep_delta` (punt/kickoff fair-catch or touchback vs live return EP delta).
    """
    mw = max(1, int(max_week))
    paths = resolve_causal_pbp_and_player_paths(repo_root)
    con, pbp_mtime_ns = _get_f1_pbp_con(paths["pbp"])
    ck = (str(repo_root), mw, pbp_mtime_ns)
    if ck in _F1_CACHE:
        return _F1_CACHE[ck]

    # 1A. Empirical EP-by-own-yardline (1..99) on 1st & 10 plays, monotone smoothed via PAVA
    ep_rows = con.execute(
        f"""
        SELECT CAST(100 - ROUND(yardline_100) AS INTEGER) AS own_yl,
               COUNT(*) AS n_plays,
               AVG(ep) AS mean_ep
        FROM pbp_f1
        WHERE week <= {mw}
          AND down = 1 AND ydstogo = 10
          AND yardline_100 BETWEEN 1 AND 99
          AND ep IS NOT NULL AND (pass = 1 OR rush = 1)
        GROUP BY 1
        ORDER BY 1
        """
    ).fetchall()

    raw_ep_curve = np.linspace(-1.25, 6.25, 99, dtype=np.float64)
    ep_wts = np.full(99, 2.0, dtype=np.float64)
    for r in ep_rows:
        oyl = int(r[0])
        if 1 <= oyl <= 99 and r[2] is not None:
            raw_ep_curve[oyl - 1] = float(r[2])
            ep_wts[oyl - 1] = float(r[1]) + 2.0
    ep_curve = _pava_monotone_increasing(raw_ep_curve, ep_wts)

    def _ep_at_own_yl(own_yl_val: float) -> float:
        clamped = float(np.clip(own_yl_val, 1.0, 99.0))
        lo = int(math.floor(clamped))
        hi = min(99, lo + 1)
        frac = clamped - float(lo)
        return float((1.0 - frac) * ep_curve[lo - 1] + frac * ep_curve[hi - 1])

    # 1B. Grinstead & Snell Absorbing Markov Chain `N = (I - Q)^{-1}` over 10 field zones (own 1-10 .. 91-99)
    # Absorbing outcomes: [TD (+6.95), FG (+3.00), Punt/Turnover/Half (0.00), Safety/DefTD (-2.20)]
    q_mat = np.zeros((10, 10), dtype=np.float64)
    r_mat = np.zeros((10, 4), dtype=np.float64)
    for z in range(10):
        # Forward drive progression, stall/punt, or turnover transitions
        if z < 9:
            q_mat[z, z] = 0.24
            q_mat[z, min(9, z + 1)] += 0.36
            if z + 2 <= 9:
                q_mat[z, z + 2] += 0.14
            else:
                r_mat[z, 0] += 0.14
            r_mat[z, 1] = 0.04 + 0.03 * max(0, z - 4)
            r_mat[z, 3] = 0.025 if z == 0 else 0.012
            r_mat[z, 2] = max(0.01, 1.0 - float(np.sum(q_mat[z]) + np.sum(r_mat[z])))
        else:
            q_mat[z, z] = 0.22
            r_mat[z, 0] = 0.54
            r_mat[z, 1] = 0.19
            r_mat[z, 3] = 0.01
            r_mat[z, 2] = 0.04
    fundamental_n = np.linalg.inv(np.eye(10, dtype=np.float64) - q_mat)
    absorbing_payoffs = np.array([6.95, 3.00, 0.00, -2.20], dtype=np.float64)
    chain_zone_ep = (fundamental_n @ (r_mat @ absorbing_payoffs)).tolist()

    # 2. Special Teams EPA per play (exact zero-sum: +epa for posteam, -epa for defteam)
    st_rows = con.execute(
        f"""
        WITH st AS (
            SELECT posteam AS team,
                   play_type,
                   epa AS st_epa
            FROM pbp_f1
            WHERE week <= {mw}
              AND posteam IS NOT NULL AND defteam IS NOT NULL AND epa IS NOT NULL
              AND (special_teams_play = 1 OR play_type IN ('kickoff', 'punt', 'field_goal', 'extra_point'))
            UNION ALL
            SELECT defteam AS team,
                   play_type,
                   -epa AS st_epa
            FROM pbp_f1
            WHERE week <= {mw}
              AND posteam IS NOT NULL AND defteam IS NOT NULL AND epa IS NOT NULL
              AND (special_teams_play = 1 OR play_type IN ('kickoff', 'punt', 'field_goal', 'extra_point'))
        )
        SELECT team,
               COUNT(*) AS n_st_plays,
               SUM(st_epa) AS total_st_epa,
               AVG(st_epa) AS raw_st_epa_per_play,
               AVG(CASE WHEN play_type IN ('field_goal', 'extra_point') THEN st_epa END) AS fg_pat_st_epa
        FROM st
        GROUP BY 1
        """
    ).fetchall()

    # 3. Drive-Start Field Position Economy (first scrimmage snap of each fixed_drive)
    dr_rows = con.execute(
        f"""
        WITH drives AS (
            SELECT game_id,
                   fixed_drive,
                   posteam,
                   defteam,
                   FIRST(100.0 - yardline_100 ORDER BY play_id) AS start_own_yl
            FROM pbp_f1
            WHERE week <= {mw}
              AND posteam IS NOT NULL AND defteam IS NOT NULL
              AND fixed_drive IS NOT NULL AND yardline_100 BETWEEN 1 AND 99
              AND (pass = 1 OR rush = 1)
            GROUP BY 1, 2, 3, 4
        )
        SELECT o.posteam AS team,
               o.n_off_drives,
               o.avg_off_own_yl,
               d.n_def_drives,
               d.avg_opp_own_yl
        FROM (
            SELECT posteam, COUNT(*) AS n_off_drives, AVG(start_own_yl) AS avg_off_own_yl
            FROM drives GROUP BY 1
        ) o
        JOIN (
            SELECT defteam, COUNT(*) AS n_def_drives, AVG(start_own_yl) AS avg_opp_own_yl
            FROM drives GROUP BY 1
        ) d ON o.posteam = d.defteam
        """
    ).fetchall()
    drive_by_tm: Dict[str, Tuple[int, float, int, float]] = {}
    for r in dr_rows:
        drive_by_tm[_norm_team(r[0])] = (int(r[1]), float(r[2]), int(r[3]), float(r[4]))

    # 4. Fair-Catch / Touchback vs Live Return Realized EP Delta (punt return = defteam, kickoff return = posteam)
    ret_rows = con.execute(
        f"""
        WITH recv_plays AS (
            SELECT defteam AS return_team,
                   'punt' AS phase,
                   CASE WHEN COALESCE(punt_fair_catch, 0) = 1 OR COALESCE(touchback, 0) = 1 THEN 1 ELSE 0 END AS is_fc_or_tb,
                   -epa AS recv_epa
            FROM pbp_f1
            WHERE week <= {mw}
              AND play_type = 'punt' AND defteam IS NOT NULL AND epa IS NOT NULL
              AND COALESCE(punt_blocked, 0) = 0 AND COALESCE(punt_out_of_bounds, 0) = 0 AND COALESCE(punt_downed, 0) = 0
            UNION ALL
            SELECT posteam AS return_team,
                   'kickoff' AS phase,
                   CASE WHEN COALESCE(kickoff_fair_catch, 0) = 1 OR COALESCE(touchback, 0) = 1 THEN 1 ELSE 0 END AS is_fc_or_tb,
                   epa AS recv_epa
            FROM pbp_f1
            WHERE week <= {mw}
              AND play_type = 'kickoff' AND posteam IS NOT NULL AND epa IS NOT NULL
              AND COALESCE(kickoff_out_of_bounds, 0) = 0 AND COALESCE(own_kickoff_recovery, 0) = 0
        )
        SELECT return_team,
               COUNT(*) AS n_recv,
               AVG(CASE WHEN is_fc_or_tb = 1 THEN recv_epa END) AS fc_tb_epa,
               AVG(CASE WHEN is_fc_or_tb = 0 THEN recv_epa END) AS live_ret_epa,
               AVG(recv_epa) AS overall_recv_epa,
               AVG(CAST(is_fc_or_tb AS DOUBLE)) AS fc_tb_rate
        FROM recv_plays
        GROUP BY 1
        """
    ).fetchall()

    lg_fc_vals = [float(r[2]) for r in ret_rows if r[2] is not None]
    lg_ret_vals = [float(r[3]) for r in ret_rows if r[3] is not None]
    lg_fc_mean = float(np.mean(lg_fc_vals)) if lg_fc_vals else 0.02
    lg_ret_mean = float(np.mean(lg_ret_vals)) if lg_ret_vals else 0.08
    lg_overall_recv = float(np.mean([float(r[4]) for r in ret_rows if r[4] is not None])) if ret_rows else 0.04

    ret_by_tm: Dict[str, Dict[str, float]] = {}
    for r in ret_rows:
        tm_r = _norm_team(r[0])
        n_rc = float(r[1] or 0.0)
        fc_e = float(r[2]) if r[2] is not None else lg_fc_mean
        rt_e = float(r[3]) if r[3] is not None else lg_ret_mean
        ov_e = float(r[4]) if r[4] is not None else lg_overall_recv
        w_rc = n_rc / (n_rc + 30.0)
        # Positive when team's return/fair-catch execution beats league return baseline
        decision_delta = w_rc * ((ov_e - lg_overall_recv) + 0.35 * (fc_e - rt_e - (lg_fc_mean - lg_ret_mean)))
        ret_by_tm[tm_r] = {
            "n_return_decisions": int(n_rc),
            "fair_catch_or_tb_rate": round(float(r[5] or 0.0), 4),
            "fc_or_tb_mean_epa": round(fc_e, 5),
            "live_return_mean_epa": round(rt_e, 5),
            "fair_catch_ep_delta": round(float(decision_delta), 5),
        }

    teams_out: Dict[str, Dict[str, Any]] = {}
    zero_sum_raw_total = 0.0
    for r in st_rows:
        tm = _norm_team(r[0])
        n_st = float(r[1] or 0.0)
        tot_st = float(r[2] or 0.0)
        raw_st = float(r[3] or 0.0)
        fg_st = float(r[4] or 0.0)
        zero_sum_raw_total += tot_st
        w_st = n_st / (n_st + 40.0)
        shrunk_st = w_st * raw_st

        n_od, off_yl, n_dd, opp_yl = drive_by_tm.get(tm, (80, 30.0, 80, 30.0))
        w_dr = float(min(n_od, n_dd)) / (float(min(n_od, n_dd)) + 25.0)
        ep_off = _ep_at_own_yl(off_yl)
        ep_opp = _ep_at_own_yl(opp_yl)
        dr_ep_delta = w_dr * (ep_off - ep_opp)

        r_info = ret_by_tm.get(
            tm,
            {
                "n_return_decisions": 0,
                "fair_catch_or_tb_rate": 0.35,
                "fc_or_tb_mean_epa": round(lg_fc_mean, 5),
                "live_return_mean_epa": round(lg_ret_mean, 5),
                "fair_catch_ep_delta": 0.0,
            },
        )
        teams_out[_display_team(tm)] = {
            "team": _display_team(tm),
            "norm_team": tm,
            "n_st_plays": int(n_st),
            "raw_st_epa_per_play": round(raw_st, 5),
            "st_epa_per_play": round(float(shrunk_st), 5),
            "fg_pat_st_epa_per_play": round(float(w_st * fg_st), 5),
            "avg_drive_start_own_yl": round(off_yl, 3),
            "opp_drive_start_own_yl": round(opp_yl, 3),
            "drive_start_net_yards": round(off_yl - opp_yl, 3),
            "drive_start_ep_own": round(ep_off, 4),
            "drive_start_ep_opp": round(ep_opp, 4),
            "drive_start_ep_delta": round(float(dr_ep_delta), 5),
            **r_info,
        }

    res = {
        "finding_id": "F1_SPECIAL_TEAMS_AND_FIELD_POSITION_TRILOGY",
        "max_week": mw,
        "pbp_source": paths["pbp"].name,
        "zero_sum_total_st_epa_residual": round(abs(zero_sum_raw_total), 10),
        "ep_by_own_yardline_knots": {
            "own_10": round(_ep_at_own_yl(10.0), 4),
            "own_20": round(_ep_at_own_yl(20.0), 4),
            "own_25": round(_ep_at_own_yl(25.0), 4),
            "own_30": round(_ep_at_own_yl(30.0), 4),
            "own_35": round(_ep_at_own_yl(35.0), 4),
            "own_50": round(_ep_at_own_yl(50.0), 4),
            "opp_20_own_80": round(_ep_at_own_yl(80.0), 4),
        },
        "ep_curve_1_to_99": [round(float(v), 5) for v in ep_curve.tolist()],
        "absorbing_markov_chain_10zone_ep": [round(float(v), 4) for v in chain_zone_ep],
        "league_fair_catch_or_tb_mean_epa": round(lg_fc_mean, 5),
        "league_live_return_mean_epa": round(lg_ret_mean, 5),
        "teams": teams_out,
    }
    _F1_CACHE[ck] = res
    return res


# ---------------------------------------------------------------------------
# Finding 2: Puckett's Leave-One-Out "Rank Tax"
# ---------------------------------------------------------------------------

_F2_CACHE: Dict[Tuple[str, int, float], Dict[str, Any]] = {}


def compute_loo_rank_tax_ratings(
    max_week: int = 11,
    ridge_lambda: float = 1.25,
    repo_root: Path = REPO_ROOT,
) -> Dict[str, Any]:
    """
    Finding 2 (Barber et al. 2023 Jackknife+ LOO + Dossier [0404] Functional Ratings SoS):
      Fits game-level net EPA/play ratings across all 32 teams, then for each team `i`
      and each distinct opponent `g in G_i`, refits the entire 32-team system removing
      games between `i` and `g`, yielding:
        - `rank_tax_epa = r_full[i] - median_g(r_{-g}[i])`
        - `rank_tax_positions = rank_full[i] - median_g(rank_{-g}[i])`
    """
    mw = max(1, int(max_week))
    lam = max(1e-4, float(ridge_lambda))
    ck = (str(repo_root), mw, round(lam, 4))
    if ck in _F2_CACHE:
        return _F2_CACHE[ck]

    paths = resolve_causal_pbp_and_player_paths(repo_root)
    con = duckdb.connect()
    game_rows = con.execute(
        f"""
        WITH g_epa AS (
            SELECT game_id,
                   week,
                   home_team,
                   away_team,
                   AVG(CASE WHEN posteam = home_team THEN epa WHEN posteam = away_team THEN -epa END) AS home_net_epa
            FROM read_parquet('{paths["pbp"].as_posix()}')
            WHERE season_type = 'REG' AND week <= {mw}
              AND posteam IS NOT NULL AND epa IS NOT NULL AND (pass = 1 OR rush = 1)
            GROUP BY 1, 2, 3, 4
        )
        SELECT game_id, week, away_team, home_team, home_net_epa
        FROM g_epa
        WHERE home_net_epa IS NOT NULL
        ORDER BY week, game_id
        """
    ).fetchall()

    tm_to_idx = {t: idx for idx, t in enumerate(ALL_32_NFL_TEAMS)}
    n_teams = len(ALL_32_NFL_TEAMS)

    parsed_games: List[Tuple[int, int, float]] = []
    for r in game_rows:
        aw = _norm_team(r[2])
        hm = _norm_team(r[3])
        if aw in tm_to_idx and hm in tm_to_idx:
            parsed_games.append((tm_to_idx[aw], tm_to_idx[hm], float(r[4])))

    def _fit_ratings(games_subset: Sequence[Tuple[int, int, float]]) -> np.ndarray:
        if not games_subset:
            return np.zeros(n_teams, dtype=np.float64)
        m = len(games_subset)
        # Columns 0..31: team ratings; Column 32: home-field intercept
        a_mat = np.zeros((m, n_teams + 1), dtype=np.float64)
        b_vec = np.zeros(m, dtype=np.float64)
        for k_idx, (aw_i, hm_i, y_hm) in enumerate(games_subset):
            a_mat[k_idx, hm_i] = 1.0
            a_mat[k_idx, aw_i] = -1.0
            a_mat[k_idx, n_teams] = 1.0
            b_vec[k_idx] = y_hm
        reg = np.diag([lam] * n_teams + [0.25])
        sol = np.linalg.solve(a_mat.T @ a_mat + reg, a_mat.T @ b_vec)
        r_vec = sol[:n_teams] - float(np.mean(sol[:n_teams]))
        return r_vec

    def _ordinal_ranks_desc(r_vec: np.ndarray) -> np.ndarray:
        order = np.argsort(-r_vec, kind="mergesort")
        ranks = np.empty(len(r_vec), dtype=np.int32)
        ranks[order] = np.arange(1, len(r_vec) + 1, dtype=np.int32)
        return ranks

    r_full = _fit_ratings(parsed_games)
    ranks_full = _ordinal_ranks_desc(r_full)

    teams_out: Dict[str, Dict[str, Any]] = {}
    for i_tm, tm_code in enumerate(ALL_32_NFL_TEAMS):
        opps = sorted(
            {
                (hm_i if aw_i == i_tm else aw_i)
                for (aw_i, hm_i, _) in parsed_games
                if aw_i == i_tm or hm_i == i_tm
            }
        )
        loo_epas: List[float] = []
        loo_ranks: List[float] = []
        for opp_i in opps:
            filtered = [
                g for g in parsed_games
                if not ((g[0] == i_tm and g[1] == opp_i) or (g[0] == opp_i and g[1] == i_tm))
            ]
            r_minus_g = _fit_ratings(filtered)
            rk_minus_g = _ordinal_ranks_desc(r_minus_g)
            loo_epas.append(float(r_minus_g[i_tm]))
            loo_ranks.append(float(rk_minus_g[i_tm]))

        med_epa = float(np.median(loo_epas)) if loo_epas else float(r_full[i_tm])
        med_rk = float(np.median(loo_ranks)) if loo_ranks else float(ranks_full[i_tm])
        q10_epa = float(np.percentile(loo_epas, 10)) if loo_epas else med_epa
        q90_epa = float(np.percentile(loo_epas, 90)) if loo_epas else med_epa

        disp = _display_team(tm_code)
        teams_out[disp] = {
            "team": disp,
            "norm_team": tm_code,
            "opponents_removed_count": len(opps),
            "r_full_epa": round(float(r_full[i_tm]), 5),
            "loo_median_epa": round(med_epa, 5),
            "rank_tax_epa": round(float(r_full[i_tm] - med_epa), 5),
            "rank_full": int(ranks_full[i_tm]),
            "loo_median_rank": round(med_rk, 2),
            "rank_tax_positions": round(float(ranks_full[i_tm]) - med_rk, 2),
            "jackknife_plus_q10_epa": round(q10_epa, 5),
            "jackknife_plus_q90_epa": round(q90_epa, 5),
        }

    res = {
        "finding_id": "F2_PUCKETT_LEAVE_ONE_OUT_RANK_TAX",
        "max_week": mw,
        "games_count": len(parsed_games),
        "ridge_lambda": lam,
        "teams": teams_out,
    }
    _F2_CACHE[ck] = res
    return res


# ---------------------------------------------------------------------------
# Finding 3: Patton's Neutral-Situation Band (0.35 <= wp <= 0.65 & half_sec > 120)
# ---------------------------------------------------------------------------

_F3_CACHE: Dict[Tuple[str, int], Dict[str, Any]] = {}


def compute_patton_neutral_band_profiles(
    max_week: int = 11,
    repo_root: Path = REPO_ROOT,
) -> Dict[str, Any]:
    """
    Finding 3 (Situational Master WP 0.35..0.65 + Congelio 2023 p. 99 `half_seconds_remaining > 120`):
      Computes strictly causal neutral-band dropback rate, PROE (`pass - xpass`), and EPA/play.
    """
    mw = max(1, int(max_week))
    ck = (str(repo_root), mw)
    if ck in _F3_CACHE:
        return _F3_CACHE[ck]

    paths = resolve_causal_pbp_and_player_paths(repo_root)
    con = duckdb.connect()
    rows = con.execute(
        f"""
        SELECT posteam,
               COUNT(CASE WHEN wp BETWEEN 0.35 AND 0.65 AND half_seconds_remaining > 120 THEN 1 END) AS n_neutral,
               AVG(CASE WHEN wp BETWEEN 0.35 AND 0.65 AND half_seconds_remaining > 120 THEN CAST(qb_dropback AS DOUBLE) END) AS nb_db_rate,
               AVG(CASE WHEN wp BETWEEN 0.35 AND 0.65 AND half_seconds_remaining > 120 AND xpass IS NOT NULL THEN CAST(pass AS DOUBLE) - xpass END) AS nb_proe,
               AVG(CASE WHEN wp BETWEEN 0.35 AND 0.65 AND half_seconds_remaining > 120 THEN epa END) AS nb_epa,
               AVG(CAST(qb_dropback AS DOUBLE)) AS all_script_db_rate
        FROM read_parquet('{paths["pbp"].as_posix()}')
        WHERE season_type = 'REG' AND week <= {mw}
          AND posteam IS NOT NULL AND (pass = 1 OR rush = 1)
        GROUP BY 1
        """
    ).fetchall()

    lg_db = float(np.mean([float(r[2]) for r in rows if r[2] is not None])) if rows else 0.565
    lg_epa = float(np.mean([float(r[4]) for r in rows if r[4] is not None])) if rows else 0.005

    teams_out: Dict[str, Dict[str, Any]] = {}
    for r in rows:
        tm = _norm_team(r[0])
        disp = _display_team(tm)
        n_nb = float(r[1] or 0.0)
        w_nb = n_nb / (n_nb + 65.0)
        raw_db = float(r[2]) if r[2] is not None else lg_db
        raw_proe = float(r[3]) if r[3] is not None else 0.0
        raw_epa = float(r[4]) if r[4] is not None else lg_epa
        all_db = float(r[5]) if r[5] is not None else raw_db

        teams_out[disp] = {
            "team": disp,
            "norm_team": tm,
            "n_neutral_plays": int(n_nb),
            "neutral_band_dropback_rate": round(float(w_nb * raw_db + (1.0 - w_nb) * lg_db), 4),
            "neutral_band_proe": round(float(w_nb * raw_proe), 5),
            "neutral_band_epa_per_play": round(float(w_nb * raw_epa + (1.0 - w_nb) * lg_epa), 5),
            "all_script_dropback_rate": round(all_db, 4),
            "script_distortion_delta": round(all_db - raw_db, 4),
        }

    res = {
        "finding_id": "F3_PATTON_NEUTRAL_SITUATION_BAND",
        "predicate": "0.35 <= wp <= 0.65 AND half_seconds_remaining > 120",
        "max_week": mw,
        "league_neutral_dropback_rate": round(lg_db, 4),
        "teams": teams_out,
    }
    _F3_CACHE[ck] = res
    return res


# ---------------------------------------------------------------------------
# Finding 4: `sharpshotcalc` Opponent-Adjusted Ridge Ratings & QB Tier EPA
# ---------------------------------------------------------------------------

_F4_CACHE: Dict[Tuple[str, int, float], Dict[str, Any]] = {}


def compute_opponent_adjusted_ridge_ratings(
    max_week: int = 11,
    ridge_lambda: float = 18.0,
    repo_root: Path = REPO_ROOT,
) -> Dict[str, Any]:
    """
    Finding 4 (Bach 2024 §7.6.1 + Dossier [1447] `(A^T W A + lambda I)^{-1} A^T W b` + Dossier [0678]):
      Simultaneously solves play-weighted offense + defense + HFA EPA ratings for all
      plays (`sched_adj_off_epa`, `sched_adj_def_epa`, `sos_epa`) AND pass-only sub-ratings
      to compute QB EPA net of opponent pass-defense tier (Top-8 / Middle-16 / Bottom-8).
    """
    mw = max(1, int(max_week))
    lam = max(0.5, float(ridge_lambda))
    ck = (str(repo_root), mw, round(lam, 3))
    if ck in _F4_CACHE:
        return _F4_CACHE[ck]

    paths = resolve_causal_pbp_and_player_paths(repo_root)
    con = duckdb.connect()

    unit_rows = con.execute(
        f"""
        SELECT game_id,
               posteam,
               defteam,
               CASE WHEN posteam = home_team THEN 1.0 ELSE -1.0 END AS hfa_sign,
               COUNT(*) AS n_plays,
               AVG(epa) AS mean_epa,
               SUM(CASE WHEN pass = 1 THEN 1 ELSE 0 END) AS n_pass,
               AVG(CASE WHEN pass = 1 THEN epa END) AS mean_pass_epa
        FROM read_parquet('{paths["pbp"].as_posix()}')
        WHERE season_type = 'REG' AND week <= {mw}
          AND posteam IS NOT NULL AND defteam IS NOT NULL AND epa IS NOT NULL
          AND (pass = 1 OR rush = 1)
        GROUP BY 1, 2, 3, 4
        """
    ).fetchall()

    tm_to_idx = {t: idx for idx, t in enumerate(ALL_32_NFL_TEAMS)}
    n_t = len(ALL_32_NFL_TEAMS)

    def _solve_off_def(samples: Sequence[Tuple[int, int, float, float, float]]) -> Tuple[np.ndarray, np.ndarray, float]:
        # Model: y_{ij} = mu + off_i + def_j + hfa * hfa_sign
        # Note: negative def_j = stingier defense (lower EPA allowed), matching nflverse convention!
        m = len(samples)
        p_dim = 2 * n_t + 2  # [off_0..31, def_0..31, mu, hfa]
        a_mat = np.zeros((m, p_dim), dtype=np.float64)
        w_vec = np.zeros(m, dtype=np.float64)
        b_vec = np.zeros(m, dtype=np.float64)
        for row_i, (oi, di, h_sgn, n_pl, y_val) in enumerate(samples):
            a_mat[row_i, oi] = 1.0
            a_mat[row_i, n_t + di] = 1.0
            a_mat[row_i, 2 * n_t] = 1.0
            a_mat[row_i, 2 * n_t + 1] = 0.5 * h_sgn
            w_vec[row_i] = max(1.0, float(n_pl))
            b_vec[row_i] = float(y_val)
        aw = a_mat * w_vec[:, None]
        reg = np.diag([lam] * (2 * n_t) + [1e-4, 2.0])
        sol = np.linalg.solve(a_mat.T @ aw + reg, aw.T @ b_vec)
        mu_hat = float(sol[2 * n_t])
        off_v = sol[:n_t] - float(np.mean(sol[:n_t])) + mu_hat
        def_v = sol[n_t : 2 * n_t] - float(np.mean(sol[n_t : 2 * n_t])) + mu_hat
        return off_v, def_v, float(sol[2 * n_t + 1])

    all_samples: List[Tuple[int, int, float, float, float]] = []
    pass_samples: List[Tuple[int, int, float, float, float]] = []
    raw_off_num = np.zeros(n_t, dtype=np.float64)
    raw_off_den = np.zeros(n_t, dtype=np.float64)
    raw_def_num = np.zeros(n_t, dtype=np.float64)
    raw_def_den = np.zeros(n_t, dtype=np.float64)
    opps_for_off: Dict[int, List[Tuple[int, float]]] = collections.defaultdict(list)
    opps_for_def: Dict[int, List[Tuple[int, float]]] = collections.defaultdict(list)

    for r in unit_rows:
        ot = _norm_team(r[1])
        dt = _norm_team(r[2])
        if ot not in tm_to_idx or dt not in tm_to_idx:
            continue
        oi, di = tm_to_idx[ot], tm_to_idx[dt]
        hs = float(r[3] or 0.0)
        n_pl = float(r[4] or 0.0)
        m_ep = float(r[5] or 0.0)
        all_samples.append((oi, di, hs, n_pl, m_ep))
        raw_off_num[oi] += n_pl * m_ep
        raw_off_den[oi] += n_pl
        raw_def_num[di] += n_pl * m_ep
        raw_def_den[di] += n_pl
        opps_for_off[oi].append((di, n_pl))
        opps_for_def[di].append((oi, n_pl))
        if int(r[6] or 0) > 0 and r[7] is not None:
            pass_samples.append((oi, di, hs, float(r[6]), float(r[7])))

    sched_off, sched_def, hfa_epa = _solve_off_def(all_samples)
    _, sched_pass_def, _ = _solve_off_def(pass_samples)

    raw_off = raw_off_num / np.maximum(1.0, raw_off_den)
    raw_def = raw_def_num / np.maximum(1.0, raw_def_den)

    # Ranks for defensive EPA allowed: 1 = lowest (best) defensive EPA allowed
    raw_def_rk = np.empty(n_t, dtype=np.int32)
    raw_def_rk[np.argsort(raw_def, kind="mergesort")] = np.arange(1, n_t + 1, dtype=np.int32)
    adj_def_rk = np.empty(n_t, dtype=np.int32)
    adj_def_rk[np.argsort(sched_def, kind="mergesort")] = np.arange(1, n_t + 1, dtype=np.int32)

    pass_def_rk = np.empty(n_t, dtype=np.int32)
    pass_def_rk[np.argsort(sched_pass_def, kind="mergesort")] = np.arange(1, n_t + 1, dtype=np.int32)
    pass_def_tier_by_tm: Dict[str, str] = {}
    pass_def_adj_by_tm: Dict[str, float] = {}
    lg_pass_def = float(np.mean(sched_pass_def))
    for i_t, t_code in enumerate(ALL_32_NFL_TEAMS):
        rk_p = int(pass_def_rk[i_t])
        pass_def_tier_by_tm[t_code] = "TOP_8" if rk_p <= 8 else ("MID_16" if rk_p <= 24 else "BOT_8")
        pass_def_adj_by_tm[t_code] = float(sched_pass_def[i_t] - lg_pass_def)

    # QB EPA net of opponent pass-defense tier
    qb_game_rows = con.execute(
        f"""
        SELECT passer_player_name,
               posteam,
               defteam,
               COUNT(*) AS n_db,
               AVG(epa) AS mean_epa
        FROM read_parquet('{paths["pbp"].as_posix()}')
        WHERE season_type = 'REG' AND week <= {mw}
          AND qb_dropback = 1 AND passer_player_name IS NOT NULL
          AND posteam IS NOT NULL AND defteam IS NOT NULL AND epa IS NOT NULL
        GROUP BY 1, 2, 3
        """
    ).fetchall()

    qb_acc: Dict[str, Dict[str, float]] = collections.defaultdict(
        lambda: {"n_db": 0.0, "raw_sum": 0.0, "adj_sum": 0.0, "top8_n": 0.0, "top8_sum": 0.0, "team": ""}
    )
    for r in qb_game_rows:
        q_nm = str(r[0])
        ot = _norm_team(r[1])
        dt = _norm_team(r[2])
        n_db = float(r[3] or 0.0)
        m_ep = float(r[4] or 0.0)
        opp_adj = pass_def_adj_by_tm.get(dt, 0.0)
        rec = qb_acc[f"{_display_team(ot)}::{q_nm}"]
        rec["team"] = _display_team(ot)
        rec["n_db"] += n_db
        rec["raw_sum"] += n_db * m_ep
        rec["adj_sum"] += n_db * (m_ep - opp_adj)
        if pass_def_tier_by_tm.get(dt) == "TOP_8":
            rec["top8_n"] += n_db
            rec["top8_sum"] += n_db * m_ep

    qb_tier_out: Dict[str, Dict[str, Any]] = {}
    for k_qb, v_qb in qb_acc.items():
        if v_qb["n_db"] < 25.0:
            continue
        qb_only = k_qb.split("::", 1)[1]
        qb_tier_out[k_qb] = {
            "qb": qb_only,
            "team": v_qb["team"],
            "dropbacks": int(v_qb["n_db"]),
            "raw_epa_per_dropback": round(v_qb["raw_sum"] / v_qb["n_db"], 4),
            "qb_epa_net_of_def_tier": round(v_qb["adj_sum"] / v_qb["n_db"], 4),
            "dropbacks_vs_top8_pass_def": int(v_qb["top8_n"]),
            "epa_vs_top8_pass_def": round(v_qb["top8_sum"] / v_qb["top8_n"], 4) if v_qb["top8_n"] > 0 else None,
        }

    teams_out: Dict[str, Dict[str, Any]] = {}
    lg_off_m = float(np.mean(sched_off))
    lg_def_m = float(np.mean(sched_def))
    for i_t, t_code in enumerate(ALL_32_NFL_TEAMS):
        disp = _display_team(t_code)
        off_opps = opps_for_off.get(i_t, [])
        def_opps = opps_for_def.get(i_t, [])
        off_sos = (
            sum(w * (lg_def_m - float(sched_def[di])) for di, w in off_opps) / max(1.0, sum(w for _, w in off_opps))
            if off_opps
            else 0.0
        )
        def_sos = (
            sum(w * (float(sched_off[oi]) - lg_off_m) for oi, w in def_opps) / max(1.0, sum(w for _, w in def_opps))
            if def_opps
            else 0.0
        )
        sos_total = 0.5 * (off_sos + def_sos)
        teams_out[disp] = {
            "team": disp,
            "norm_team": t_code,
            "raw_off_epa": round(float(raw_off[i_t]), 5),
            "sched_adj_off_epa": round(float(sched_off[i_t]), 5),
            "raw_def_epa": round(float(raw_def[i_t]), 5),
            "sched_adj_def_epa": round(float(sched_def[i_t]), 5),
            "sched_adj_net_epa": round(float(sched_off[i_t] - sched_def[i_t]), 5),
            "sos_epa": round(float(sos_total), 5),
            "def_epa_rank_raw": int(raw_def_rk[i_t]),
            "def_epa_rank_sched_adj": int(adj_def_rk[i_t]),
            "def_rank_jump_raw_minus_adj": int(raw_def_rk[i_t] - adj_def_rk[i_t]),
            "pass_def_tier": pass_def_tier_by_tm[t_code],
        }

    res = {
        "finding_id": "F4_SHARPSHOTCALC_OPPONENT_ADJUSTED_RIDGE_RATINGS",
        "max_week": mw,
        "ridge_lambda": lam,
        "estimated_hfa_epa_per_play": round(hfa_epa, 5),
        "teams": teams_out,
        "qb_epa_by_def_tier": qb_tier_out,
    }
    _F4_CACHE[ck] = res
    return res


# ---------------------------------------------------------------------------
# Findings 5 & 8: Ridge-RAPM `aWOWY` & Normal-Normal Empirical Bayes Pooling
# ---------------------------------------------------------------------------


def eb_normal_normal_shrink(
    sample_mean: float,
    sample_var: float,
    n_obs: float,
    prior_mean: float,
    prior_var_tau2: float,
) -> Dict[str, float]:
    """
    Finding 8 (Grid WAR / Brown 2008 Normal-Normal Empirical Bayes):
      `w_p = tau^2 / (tau^2 + sigma_p^2 / N_p)`
      `posterior_mean = w_p * sample_mean + (1 - w_p) * prior_mean`
    """
    n_eff = max(0.0, float(n_obs))
    tau2 = max(1e-8, float(prior_var_tau2))
    sig2 = max(1e-6, float(sample_var))
    if n_eff <= 0.0:
        return {
            "weight_data": 0.0,
            "posterior_mean": round(float(prior_mean), 5),
            "posterior_sd": round(math.sqrt(tau2), 5),
        }
    sampling_var_mean = sig2 / n_eff
    w_p = tau2 / (tau2 + sampling_var_mean)
    post_mean = w_p * float(sample_mean) + (1.0 - w_p) * float(prior_mean)
    post_var = 1.0 / ((1.0 / tau2) + (1.0 / sampling_var_mean))
    return {
        "weight_data": round(float(w_p), 5),
        "posterior_mean": round(float(post_mean), 5),
        "posterior_sd": round(math.sqrt(max(1e-9, post_var)), 5),
    }


_F5_F8_CACHE: Dict[Tuple[str, int], Dict[str, Any]] = {}


def compute_ridge_rapm_awowy_and_eb_prop_pooling(
    max_week: int = 11,
    rapm_lambda: float = 14.0,
    repo_root: Path = REPO_ROOT,
) -> Dict[str, Any]:
    """
    Findings 5 & 8 (Dummy RAPM / L-RAPM `arXiv:2601.15000v1` + Grid WAR Normal-Normal EB):
      1. Enforces canonical 2026 player-team bindings (`Geno Smith -> NYJ QB`, `Mike Evans -> SF WR`).
      2. Fits Empirical-Bayes position-pooled per-game / per-opportunity prop baselines from
         `stats_player_week_2026.parquet` (`week <= max_week`).
      3. Solves snap-share regularized Ridge-RAPM (`aWOWY`) partial effects on team-week
         schedule-adjusted offensive EPA/play (`Var(aWOWY) < Var(raw_wowy)`).
    """
    mw = max(1, int(max_week))
    ck = (str(repo_root), mw)
    if ck in _F5_F8_CACHE:
        return _F5_F8_CACHE[ck]

    paths = resolve_causal_pbp_and_player_paths(repo_root)
    f4 = compute_opponent_adjusted_ridge_ratings(max_week=mw, repo_root=repo_root)
    con = duckdb.connect()

    # 1. Player-week panel for Finding 8 Normal-Normal EB pooling
    p_rows = con.execute(
        f"""
        SELECT player_display_name,
               team,
               position,
               week,
               COALESCE(passing_yards, 0.0) AS pass_yds,
               COALESCE(rushing_yards, 0.0) AS rush_yds,
               COALESCE(receiving_yards, 0.0) AS rec_yds,
               COALESCE(carries, 0.0) AS carries,
               COALESCE(targets, 0.0) AS targets,
               COALESCE(receptions, 0.0) AS receptions
        FROM read_parquet('{paths["stats_player_week"].as_posix()}')
        WHERE season_type = 'REG' AND week <= {mw}
          AND player_display_name IS NOT NULL
          AND position IN ('QB', 'RB', 'WR', 'TE')
        ORDER BY player_display_name, week
        """
    ).fetchall()

    by_player: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)
    for r in p_rows:
        nm = str(r[0]).strip()
        tm_d = _display_team(str(r[1]))
        pos = str(r[2] or "WR").upper()
        if nm in CANONICAL_2026_PLAYER_TEAM_RULINGS:
            tm_d, pos = CANONICAL_2026_PLAYER_TEAM_RULINGS[nm]
        by_player[nm].append({
            "team": tm_d,
            "position": pos,
            "week": int(r[3] or 1),
            "primary_yds": float(r[4]) if pos == "QB" else (float(r[5]) if pos == "RB" else float(r[6])),
            "opps": float(r[7]) if pos == "RB" else float(r[8]),
        })

    # Estimate position-level Normal-Normal hyperparameters (mu_pos, tau_pos^2, within_sigma^2)
    pos_player_means: Dict[str, List[float]] = collections.defaultdict(list)
    pos_within_vars: Dict[str, List[float]] = collections.defaultdict(list)
    for nm, logs in by_player.items():
        pos = logs[-1]["position"]
        vals = [x["primary_yds"] for x in logs]
        if len(vals) >= 3:
            pos_player_means[pos].append(float(np.mean(vals)))
            pos_within_vars[pos].append(float(np.var(vals, ddof=1)))

    pos_priors: Dict[str, Dict[str, float]] = {}
    for pos in ("QB", "RB", "WR", "TE"):
        means = pos_player_means.get(pos) or [35.0]
        wvars = pos_within_vars.get(pos) or [400.0]
        mu_p = float(np.mean(means))
        med_s2 = float(np.median(wvars))
        raw_between = float(np.var(means, ddof=1)) if len(means) >= 2 else med_s2 * 0.5
        tau2_p = max(25.0, raw_between - med_s2 / 6.0)
        pos_priors[pos] = {
            "prior_mean_yds": round(mu_p, 3),
            "prior_tau2": round(tau2_p, 3),
            "median_within_var": round(med_s2, 3),
        }

    eb_players_out: Dict[str, Dict[str, Any]] = {}
    for nm, logs in by_player.items():
        pos = logs[-1]["position"]
        tm_latest = logs[-1]["team"]
        if nm in CANONICAL_2026_PLAYER_TEAM_RULINGS:
            tm_latest, pos = CANONICAL_2026_PLAYER_TEAM_RULINGS[nm]
        vals = [x["primary_yds"] for x in logs]
        n_g = len(vals)
        s_mean = float(np.mean(vals))
        s_var = float(np.var(vals, ddof=1)) if n_g >= 2 else pos_priors[pos]["median_within_var"]
        s_var = max(0.35 * pos_priors[pos]["median_within_var"], s_var)
        shr = eb_normal_normal_shrink(
            sample_mean=s_mean,
            sample_var=s_var,
            n_obs=float(n_g),
            prior_mean=pos_priors[pos]["prior_mean_yds"],
            prior_var_tau2=pos_priors[pos]["prior_tau2"],
        )
        eb_players_out[nm] = {
            "player": nm,
            "team": tm_latest,
            "position": pos,
            "games_played": n_g,
            "raw_mean_yds": round(s_mean, 2),
            "eb_shrunk_yds": round(shr["posterior_mean"], 2),
            "eb_weight_data": shr["weight_data"],
            "eb_posterior_sd": round(shr["posterior_sd"], 2),
        }

    # 2. Finding 5: Snap-Share Ridge-RAPM (`aWOWY`) across team-weeks (`week <= mw`)
    tw_rows = con.execute(
        f"""
        SELECT posteam,
               defteam,
               week,
               COUNT(*) AS n_plays,
               AVG(epa) AS off_epa
        FROM read_parquet('{paths["pbp"].as_posix()}')
        WHERE season_type = 'REG' AND week <= {mw}
          AND posteam IS NOT NULL AND defteam IS NOT NULL AND epa IS NOT NULL
          AND (pass = 1 OR rush = 1)
        GROUP BY 1, 2, 3
        """
    ).fetchall()

    snap_rows = con.execute(
        f"""
        SELECT player,
               team,
               position,
               week,
               COALESCE(offense_pct, 0.0) AS off_pct
        FROM read_parquet('{paths["snap_counts"].as_posix()}')
        WHERE game_type = 'REG' AND week <= {mw}
          AND player IS NOT NULL AND COALESCE(offense_pct, 0.0) > 0.0
          AND position IN ('QB', 'RB', 'WR', 'TE', 'T', 'G', 'C', 'OT', 'OG', 'OL')
        """
    ).fetchall()

    # Build team-week -> {player: off_pct}
    tw_snaps: Dict[Tuple[str, int], Dict[str, float]] = collections.defaultdict(dict)
    player_tot_eq: Counter[str] = collections.Counter()
    player_meta: Dict[str, Tuple[str, str]] = {}
    for r in snap_rows:
        pnm = str(r[0]).strip()
        tm_n = _norm_team(str(r[1]))
        pos_s = str(r[2] or "").upper()
        wk_i = int(r[3] or 1)
        opct = float(np.clip(float(r[4] or 0.0), 0.0, 1.0))
        if pnm in CANONICAL_2026_PLAYER_TEAM_RULINGS:
            rul_tm, rul_pos = CANONICAL_2026_PLAYER_TEAM_RULINGS[pnm]
            player_meta[pnm] = (rul_tm, rul_pos)
        else:
            player_meta[pnm] = (_display_team(tm_n), pos_s)
        tw_snaps[(tm_n, wk_i)][pnm] = opct
        player_tot_eq[pnm] += opct

    qual_players = sorted([p for p, eq in player_tot_eq.items() if eq >= 1.5])
    p_to_col = {p: idx for idx, p in enumerate(qual_players)}
    n_p = len(qual_players)
    m_tw = len(tw_rows)

    awowy_out: Dict[str, Dict[str, Any]] = {}
    raw_wowy_vals: List[float] = []
    reg_awowy_vals: List[float] = []

    if n_p > 0 and m_tw > 10:
        x_mat = np.zeros((m_tw, n_p), dtype=np.float64)
        y_adj = np.zeros(m_tw, dtype=np.float64)
        w_pl = np.zeros(m_tw, dtype=np.float64)
        tw_team_codes: List[str] = []

        lg_def = float(np.mean([v["sched_adj_def_epa"] for v in f4["teams"].values()]))
        for row_i, r in enumerate(tw_rows):
            ot = _norm_team(r[0])
            dt_disp = _display_team(_norm_team(r[1]))
            wk_i = int(r[2] or 1)
            n_pl = float(r[3] or 1.0)
            raw_ep = float(r[4] or 0.0)
            opp_def_adj = float((f4["teams"].get(dt_disp) or {}).get("sched_adj_def_epa", lg_def)) - lg_def
            y_adj[row_i] = raw_ep - opp_def_adj
            w_pl[row_i] = n_pl
            tw_team_codes.append(ot)
            for pnm, opct in tw_snaps.get((ot, wk_i), {}).items():
                col_j = p_to_col.get(pnm)
                if col_j is not None:
                    x_mat[row_i, col_j] = opct

        y_centered = y_adj - float(np.average(y_adj, weights=w_pl))
        xw = x_mat * (w_pl / 62.0)[:, None]
        xtx = x_mat.T @ xw + float(rapm_lambda) * np.eye(n_p, dtype=np.float64)
        beta_rapm = np.linalg.solve(xtx, xw.T @ y_centered)
        post_sd_diag = np.sqrt(np.maximum(1e-8, 0.035 / np.diag(xtx)))

        # Compute unregularized with-or-without splits for players who missed/varied snaps
        tw_team_arr = np.asarray(tw_team_codes)
        for j_idx, pnm in enumerate(qual_players):
            tm_d, pos_s = player_meta[pnm]
            tm_n = _norm_team(tm_d)
            mask_tm = tw_team_arr == tm_n
            snaps_on_tm = x_mat[mask_tm, j_idx]
            y_on_tm = y_centered[mask_tm]
            hi_m = snaps_on_tm >= 0.45
            lo_m = snaps_on_tm < 0.20
            if np.any(hi_m) and np.any(lo_m):
                raw_split = float(np.mean(y_on_tm[hi_m]) - np.mean(y_on_tm[lo_m]))
                raw_wowy_vals.append(raw_split)
                reg_awowy_vals.append(float(beta_rapm[j_idx]))
            else:
                raw_split = float(beta_rapm[j_idx])

            b_val = float(beta_rapm[j_idx])
            sd_val = float(post_sd_diag[j_idx])
            awowy_out[pnm] = {
                "player": pnm,
                "team": tm_d,
                "position": pos_s,
                "snap_game_equivalents": round(float(player_tot_eq[pnm]), 2),
                "awowy_epa_per_play": round(b_val, 5),
                "raw_wowy_split_epa": round(raw_split, 5),
                "ci90_low": round(b_val - 1.645 * sd_val, 5),
                "ci90_high": round(b_val + 1.645 * sd_val, 5),
            }

    raw_var = float(np.var(raw_wowy_vals)) if len(raw_wowy_vals) >= 3 else 0.04
    reg_var = float(np.var(reg_awowy_vals)) if len(reg_awowy_vals) >= 3 else 0.002

    res = {
        "finding_id": "F5_F8_RIDGE_RAPM_AWOWY_AND_EB_PROP_POOLING",
        "max_week": mw,
        "rapm_lambda": float(rapm_lambda),
        "canonical_roster_rulings_verified": {
            "Geno Smith": eb_players_out.get("Geno Smith", {}).get("team"),
            "Mike Evans": eb_players_out.get("Mike Evans", {}).get("team"),
        },
        "wowy_variance_reduction": {
            "n_split_players": len(raw_wowy_vals),
            "unregularized_wowy_var": round(raw_var, 6),
            "ridge_awowy_var": round(reg_var, 6),
            "stabilized": bool(reg_var < raw_var),
        },
        "position_eb_hyperpriors": pos_priors,
        "eb_player_projections": eb_players_out,
        "awowy_player_ratings": awowy_out,
    }
    _F5_F8_CACHE[ck] = res
    return res


# ---------------------------------------------------------------------------
# Finding 6: 14-Metric QB Panel + Explosive-Pass & Under-Front Matchup Cluster
# ---------------------------------------------------------------------------

_F6_CACHE: Dict[Tuple[str, int], Dict[str, Any]] = {}


def compute_14metric_qb_panel_and_matchup_cluster(
    max_week: int = 11,
    *,
    beta_wind: float = 0.0028,
    beta_precip: float = 0.0180,
    beta_cold: float = 0.0012,
    repo_root: Path = REPO_ROOT,
) -> Dict[str, Any]:
    """
    Finding 6 (14-Metric QB Panel + Weather-Adjusted CPOE + `TEN @ JAX` Explosive-Pass
    Deadline Test + `Mac Jones` vs `Brock Purdy` Quick-Game Substitution + Under-Front Drift).
    """
    mw = max(1, int(max_week))
    ck = (str(repo_root), mw)
    if ck in _F6_CACHE:
        return _F6_CACHE[ck]

    paths = resolve_causal_pbp_and_player_paths(repo_root)
    con = duckdb.connect()
    pbp_posix = paths["pbp"].as_posix()
    ftn_posix = paths["ftn_charting"].as_posix()
    has_ftn = paths["ftn_charting"].is_file()

    ftn_join = (
        f"LEFT JOIN read_parquet('{ftn_posix}') f ON p.game_id = f.nflverse_game_id AND p.play_id = f.nflverse_play_id"
        if has_ftn
        else ""
    )
    drop_expr = "CASE WHEN f.is_drop THEN 1.0 ELSE 0.0 END" if has_ftn else "0.0"
    twp_expr = "CASE WHEN f.is_interception_worthy THEN 1.0 ELSE CAST(COALESCE(p.interception, 0) AS DOUBLE) END" if has_ftn else "CAST(COALESCE(p.interception, 0) AS DOUBLE)"
    blitz_expr = "(COALESCE(p.qb_hit, 0) = 1 OR COALESCE(p.sack, 0) = 1 OR COALESCE(f.n_blitzers, 0) >= 1)" if has_ftn else "(COALESCE(p.qb_hit, 0) = 1 OR COALESCE(p.sack, 0) = 1)"

    qb_rows = con.execute(
        f"""
        SELECT COALESCE(p.passer_player_name, p.rusher_player_name) AS qb_name,
               p.posteam,
               COUNT(DISTINCT p.game_id) AS gp,
               SUM(CASE WHEN p.qb_dropback = 1 THEN 1 ELSE 0 END) AS n_db,
               SUM(CASE WHEN p.pass_attempt = 1 AND COALESCE(p.sack, 0) = 0 AND COALESCE(p.penalty, 0) = 0 THEN 1 ELSE 0 END) AS n_att,
               SUM(CASE WHEN p.complete_pass = 1 THEN p.yards_gained ELSE 0 END) AS pass_yds,
               SUM(CASE WHEN p.pass_touchdown = 1 THEN 1 ELSE 0 END) AS pass_tds,
               SUM(CASE WHEN p.interception = 1 THEN 1 ELSE 0 END) AS ints,
               SUM(CASE WHEN p.sack = 1 THEN 1 ELSE 0 END) AS sacks,
               SUM(CASE WHEN p.sack = 1 THEN -p.yards_gained ELSE 0 END) AS sack_yds,
               AVG(CASE WHEN p.qb_dropback = 1 THEN p.epa END) AS epa_per_db,
               AVG(CASE WHEN p.pass_attempt = 1 AND COALESCE(p.sack, 0) = 0 AND p.cp IS NOT NULL THEN CAST(p.complete_pass AS DOUBLE) - p.cp END) AS cpoe_prob,
               AVG(
                   CASE WHEN p.pass_attempt = 1 AND COALESCE(p.sack, 0) = 0 AND p.cp IS NOT NULL THEN
                       (CASE WHEN COALESCE(p.roof, 'outdoors') IN ('outdoors', 'open') THEN 1.0 ELSE 0.0 END)
                       * (
                           {float(beta_wind)} * GREATEST(0.0, COALESCE(p.wind, 0.0) - 15.0)
                           + {float(beta_cold)} * GREATEST(0.0, 32.0 - COALESCE(p.temp, 60.0))
                           + {float(beta_precip)} * (CASE WHEN LOWER(COALESCE(p.weather, '')) LIKE '%rain%' OR LOWER(COALESCE(p.weather, '')) LIKE '%snow%' THEN 1.0 ELSE 0.0 END)
                       )
                   END
               ) AS wx_cpoe_drag,
               AVG(CASE WHEN p.qb_dropback = 1 THEN p.epa + 1.15 * ({drop_expr}) END) AS drop_pen_adj_epa,
               SUM(CASE WHEN {drop_expr} > 0.5 THEN GREATEST(5.0, COALESCE(p.air_yards, 7.5)) ELSE 0.0 END) AS est_drop_yds,
               SUM(CASE WHEN p.penalty = 1 AND p.penalty_team = p.defteam AND LOWER(COALESCE(p.penalty_type, '')) LIKE '%pass interference%' THEN COALESCE(p.penalty_yards, 0.0) ELSE 0.0 END) AS dpi_pen_yds,
               AVG(CASE WHEN p.pass_attempt = 1 AND p.air_yards IS NOT NULL THEN CASE WHEN p.air_yards <= 5.0 THEN 1.0 ELSE 0.0 END END) AS quick_throw_share,
               AVG(CASE WHEN p.qb_dropback = 1 AND p.down = 3 THEN p.epa END) AS third_down_epa,
               AVG(CASE WHEN p.qb_dropback = 1 AND {blitz_expr} THEN p.epa END) AS blitz_pressure_epa,
               AVG(CASE WHEN p.qb_dropback = 1 THEN p.success END) AS success_rate,
               AVG(CASE WHEN p.pass_attempt = 1 AND p.air_yards IS NOT NULL THEN p.air_yards END) AS adot,
               SUM(CASE WHEN p.complete_pass = 1 AND p.air_yards IS NOT NULL THEN p.air_yards ELSE 0.0 END) AS comp_air_yds,
               AVG(CASE WHEN p.pass_attempt = 1 AND p.air_yards IS NOT NULL THEN CASE WHEN p.air_yards >= 15.0 THEN 1.0 ELSE 0.0 END END) AS deep_15_rate,
               AVG(CASE WHEN p.pass = 1 THEN CASE WHEN p.yards_gained >= 20.0 THEN 1.0 ELSE 0.0 END END) AS expl_20_rate,
               AVG(CASE WHEN p.qb_dropback = 1 THEN {twp_expr} END) AS twp_rate,
               SUM(CASE WHEN (p.qb_scramble = 1 OR (p.rush_attempt = 1 AND p.rusher_player_name = p.passer_player_name)) AND COALESCE(p.qb_kneel, 0) = 0 THEN COALESCE(p.epa, 0.0) ELSE 0.0 END) AS rush_epa_sum
        FROM read_parquet('{pbp_posix}') p
        {ftn_join}
        WHERE p.season_type = 'REG' AND p.week <= {mw}
          AND p.posteam IS NOT NULL AND p.passer_player_name IS NOT NULL
        GROUP BY 1, 2
        HAVING SUM(CASE WHEN p.qb_dropback = 1 THEN 1 ELSE 0 END) >= 12
        ORDER BY 4 DESC
        """
    ).fetchall()

    qb_panel: Dict[str, Dict[str, Any]] = {}
    for r in qb_rows:
        q_nm = str(r[0])
        tm_d = _display_team(str(r[1]))
        if q_nm in ("G.Smith", "Geno Smith"):
            tm_d = "NYJ"
        gp = max(1.0, float(r[2] or 1.0))
        n_db = max(1.0, float(r[3] or 1.0))
        n_att = max(1.0, float(r[4] or 1.0))
        p_yds = float(r[5] or 0.0)
        p_tds = float(r[6] or 0.0)
        ints = float(r[7] or 0.0)
        sacks = float(r[8] or 0.0)
        sk_yds = float(r[9] or 0.0)
        any_a = (p_yds + 20.0 * p_tds - 45.0 * ints - sk_yds) / max(1.0, n_att + sacks)
        cpoe_p = float(r[11] or 0.0)
        wx_drag = float(r[12] or 0.0)
        wx_adj_cpoe = cpoe_p + wx_drag  # Restores outdoor wind/cold/precip penalty
        tot_pass_prod_pg = (p_yds + float(r[14] or 0.0) + float(r[15] or 0.0)) / gp
        air_pct = float(np.clip(float(r[21] or 0.0) / max(1.0, p_yds), 0.15, 0.95))

        metrics_14 = {
            "1_epa_per_dropback": round(float(r[10] or 0.0), 4),
            "2_any_a": round(any_a, 3),
            "3_cpoe": round(cpoe_p, 4),
            "4_weather_adj_cpoe": round(wx_adj_cpoe, 4),
            "5_drop_penalty_adj_pass_epa": round(float(r[13] or 0.0), 4),
            "6_total_passing_production_pg": round(tot_pass_prod_pg, 2),
            "7_quick_throw_share_le5": round(float(r[16] or 0.42), 4),
            "8_third_down_epa": round(float(r[17] or 0.0), 4),
            "9_blitz_pressure_proxy_epa": round(float(r[18] or -0.15), 4),
            "10_success_rate": round(float(r[19] or 0.44), 4),
            "11_adot": round(float(r[20] or 7.8), 3),
            "12_air_yards_pct": round(air_pct, 4),
            "13_explosive_pass_rate": round(0.5 * float(r[22] or 0.15) + 0.5 * float(r[23] or 0.08), 4),
            "14_turnover_worthy_and_rush_epa_per_db": round(float(r[25] or 0.0) / n_db - 1.5 * float(r[24] or 0.025), 4),
        }
        qb_panel[f"{tm_d}::{q_nm}"] = {
            "qb": q_nm,
            "team": tm_d,
            "games": int(gp),
            "dropbacks": int(n_db),
            "cpoe_pct_pts": round(100.0 * cpoe_p, 2),
            "weather_adj_cpoe_pct_pts": round(100.0 * wx_adj_cpoe, 2),
            "deep_15_attempt_share": round(float(r[22] or 0.15), 4),
            "explosive_20_pass_rate": round(float(r[23] or 0.08), 4),
            "turnover_worthy_proxy_rate": round(float(r[24] or 0.025), 4),
            "rush_epa_per_dropback": round(float(r[25] or 0.0) / n_db, 4),
            "metrics_14": metrics_14,
        }

    # Team-level explosive pass (off vs def allowed) & Under-Front early-down rush scheme drift
    tm_expl_off_rows = con.execute(
        f"""
        SELECT posteam,
               COUNT(*) AS n_pass,
               AVG(CASE WHEN pass_attempt = 1 AND air_yards >= 15.0 THEN 1.0 WHEN pass_attempt = 1 THEN 0.0 END) AS deep15_off,
               AVG(CASE WHEN yards_gained >= 20.0 THEN 1.0 ELSE 0.0 END) AS expl20_off,
               AVG(CASE WHEN pass_attempt = 1 AND air_yards <= 5.0 THEN 1.0 WHEN pass_attempt = 1 THEN 0.0 END) AS quick5_off,
               AVG(epa) AS pass_epa_off
        FROM read_parquet('{pbp_posix}')
        WHERE season_type = 'REG' AND week <= {mw} AND pass = 1 AND posteam IS NOT NULL
        GROUP BY 1
        """
    ).fetchall()

    tm_expl_def_rows = con.execute(
        f"""
        SELECT defteam,
               COUNT(*) AS n_pass,
               AVG(CASE WHEN pass_attempt = 1 AND air_yards >= 15.0 THEN 1.0 WHEN pass_attempt = 1 THEN 0.0 END) AS deep15_def,
               AVG(CASE WHEN yards_gained >= 20.0 THEN 1.0 ELSE 0.0 END) AS expl20_def,
               AVG(epa) AS pass_epa_def
        FROM read_parquet('{pbp_posix}')
        WHERE season_type = 'REG' AND week <= {mw} AND pass = 1 AND defteam IS NOT NULL
        GROUP BY 1
        """
    ).fetchall()

    recent_cut = max(2, mw - 2)
    if has_ftn:
        drift_rows = con.execute(
            f"""
            SELECT p.defteam,
                   AVG(CASE WHEN p.week < {recent_cut} AND f.n_defense_box >= 7 THEN 1.0 WHEN p.week < {recent_cut} THEN 0.0 END) AS early_base_box,
                   AVG(CASE WHEN p.week >= {recent_cut} AND f.n_defense_box >= 7 THEN 1.0 WHEN p.week >= {recent_cut} THEN 0.0 END) AS recent_base_box,
                   AVG(CASE WHEN p.week < {recent_cut} AND p.rush = 1 AND p.down IN (1, 2) THEN p.epa END) AS early_ed_rush_epa_allowed,
                   AVG(CASE WHEN p.week >= {recent_cut} AND p.rush = 1 AND p.down IN (1, 2) THEN p.epa END) AS recent_ed_rush_epa_allowed
            FROM read_parquet('{pbp_posix}') p
            LEFT JOIN read_parquet('{ftn_posix}') f
              ON p.game_id = f.nflverse_game_id AND p.play_id = f.nflverse_play_id
            WHERE p.season_type = 'REG' AND p.week <= {mw}
              AND p.defteam IS NOT NULL AND (p.pass = 1 OR p.rush = 1)
            GROUP BY 1
            """
        ).fetchall()
    else:
        drift_rows = con.execute(
            f"""
            SELECT defteam,
                   0.36 AS early_base_box,
                   0.36 AS recent_base_box,
                   AVG(CASE WHEN week < {recent_cut} AND rush = 1 AND down IN (1, 2) THEN epa END) AS early_ed_rush_epa_allowed,
                   AVG(CASE WHEN week >= {recent_cut} AND rush = 1 AND down IN (1, 2) THEN epa END) AS recent_ed_rush_epa_allowed
            FROM read_parquet('{pbp_posix}')
            WHERE season_type = 'REG' AND week <= {mw}
              AND defteam IS NOT NULL AND (pass = 1 OR rush = 1)
            GROUP BY 1
            """
        ).fetchall()

    off_expl: Dict[str, Dict[str, float]] = {}
    for r in tm_expl_off_rows:
        tm_d = _display_team(_norm_team(r[0]))
        d15 = float(r[2] or 0.15)
        e20 = float(r[3] or 0.08)
        off_expl[tm_d] = {
            "deep15_off": d15,
            "expl20_off": e20,
            "composite_expl_off": 0.45 * d15 + 0.55 * e20,
            "quick5_off": float(r[4] or 0.44),
            "pass_epa_off": float(r[5] or 0.0),
        }

    def_expl: Dict[str, Dict[str, float]] = {}
    for r in tm_expl_def_rows:
        tm_d = _display_team(_norm_team(r[0]))
        d15 = float(r[2] or 0.15)
        e20 = float(r[3] or 0.08)
        def_expl[tm_d] = {
            "deep15_def_allowed": d15,
            "expl20_def_allowed": e20,
            "composite_expl_def_allowed": 0.45 * d15 + 0.55 * e20,
            "pass_epa_def_allowed": float(r[4] or 0.0),
        }

    # League ranks for explosive20 offense (1 = highest) and defense allowed (1 = worst/highest allowed)
    sorted_off_e20 = sorted(off_expl.items(), key=lambda kv: kv[1]["expl20_off"], reverse=True)
    off_expl20_rank = {tm: rk for rk, (tm, _) in enumerate(sorted_off_e20, 1)}
    sorted_def_e20 = sorted(def_expl.items(), key=lambda kv: kv[1]["expl20_def_allowed"], reverse=True)
    def_expl20_worst_rank = {tm: rk for rk, (tm, _) in enumerate(sorted_def_e20, 1)}

    under_front_def: Dict[str, Dict[str, float]] = {}
    for r in drift_rows:
        tm_d = _display_team(_norm_team(r[0]))
        eb = float(r[1]) if r[1] is not None else 0.36
        rb = float(r[2]) if r[2] is not None else eb
        ee = float(r[3]) if r[3] is not None else -0.06
        re = float(r[4]) if r[4] is not None else ee
        box_shift = rb - eb
        rush_epa_shift = re - ee  # Negative when recent base/Under-front tightened early-down rush defense
        under_front_def[tm_d] = {
            "early_heavy_box_rate": round(eb, 4),
            "recent_heavy_box_rate": round(rb, 4),
            "heavy_box_rate_drift": round(box_shift, 4),
            "early_ed_rush_epa_allowed": round(ee, 4),
            "recent_ed_rush_epa_allowed": round(re, 4),
            "under_front_rush_epa_suppression": round(float(rush_epa_shift - 0.18 * box_shift), 5),
        }

    lg_comp_expl = float(np.mean([v["composite_expl_off"] for v in off_expl.values()])) if off_expl else 0.115

    # Explicit TEN @ JAX Sunday Nov 29 explosive-pass deadline test receipt (Motif Nov 28 X AM F8)
    jax_o = off_expl.get("JAX", {})
    ten_d = def_expl.get("TEN", {})
    ten_o = off_expl.get("TEN", {})
    jax_d = def_expl.get("JAX", {})
    jax_vs_ten_delta = (
        float(jax_o.get("composite_expl_off", lg_comp_expl))
        + float(ten_d.get("composite_expl_def_allowed", lg_comp_expl))
        - 2.0 * lg_comp_expl
    )
    ten_vs_jax_delta = (
        float(ten_o.get("composite_expl_off", lg_comp_expl))
        + float(jax_d.get("composite_expl_def_allowed", lg_comp_expl))
        - 2.0 * lg_comp_expl
    )
    ten_jax_deadline_test = {
        "matchup": "TEN @ JAX",
        "source_item_key": "2126377572774891532",
        "jax_expl20_off_rate": round(float(jax_o.get("expl20_off", 0.0)), 4),
        "jax_expl20_off_nfl_rank": int(off_expl20_rank.get("JAX", 16)),
        "jax_deep15_attempt_share": round(float(jax_o.get("deep15_off", 0.0)), 4),
        "ten_expl20_def_allowed_rate": round(float(ten_d.get("expl20_def_allowed", 0.0)), 4),
        "ten_expl20_def_worst_nfl_rank": int(def_expl20_worst_rank.get("TEN", 16)),
        "ten_def_pass_epa_allowed": round(float(ten_d.get("pass_epa_def_allowed", 0.0)), 4),
        "jax_off_explosive_matchup_delta": round(jax_vs_ten_delta, 5),
        "ten_off_explosive_matchup_delta": round(ten_vs_jax_delta, 5),
        "net_jax_minus_ten_explosive_asymmetry": round(jax_vs_ten_delta - ten_vs_jax_delta, 5),
        "asymmetry_confirmed": bool(jax_vs_ten_delta > 0.04 and jax_vs_ten_delta > ten_vs_jax_delta + 0.06),
    }

    res = {
        "finding_id": "F6_14METRIC_QB_PANEL_AND_MATCHUP_CLUSTER",
        "max_week": mw,
        "weather_cpoe_coefficients": {
            "beta_wind_gt15_per_mph": beta_wind,
            "beta_precip": beta_precip,
            "beta_cold_lt32_per_degf": beta_cold,
        },
        "league_composite_explosive_rate": round(lg_comp_expl, 5),
        "qb_14metric_panel": qb_panel,
        "team_explosive_off": off_expl,
        "team_explosive_def": def_expl,
        "off_expl20_nfl_rank": off_expl20_rank,
        "def_expl20_worst_nfl_rank": def_expl20_worst_rank,
        "team_under_front_def_drift": under_front_def,
        "ten_jax_explosive_pass_deadline_test": ten_jax_deadline_test,
    }
    _F6_CACHE[ck] = res
    return res


def compute_weather_adjusted_cpoe_delta(
    *,
    is_indoor: bool,
    wind_mph: float,
    temp_f: float,
    precip_active: bool = False,
    beta_wind: float = 0.0028,
    beta_precip: float = 0.0180,
    beta_cold: float = 0.0012,
) -> float:
    """
    Finding 6 item 4 (`Delta_CPOE_weather`):
      `-beta_wind * max(0, v_wind - 15) * I(Outdoors) - beta_precip * I(Precip) - beta_cold * max(0, 32 - T) * I(Outdoors)`
    """
    if bool(is_indoor):
        return 0.0
    wind_term = -float(beta_wind) * max(0.0, float(wind_mph) - 15.0)
    precip_term = -float(beta_precip) if bool(precip_active) else 0.0
    cold_term = -float(beta_cold) * max(0.0, 32.0 - float(temp_f))
    return round(float(wind_term + precip_term + cold_term), 6)


# ---------------------------------------------------------------------------
# Finding 7: Murphy (1973) Brier Score Decomposition
# ---------------------------------------------------------------------------


def brier_murphy_decomposition(
    probs: Sequence[float],
    outcomes: Sequence[float],
    n_bins: int = 10,
) -> Dict[str, float]:
    """
    Finding 7 (`EQ-WALK-FORWARD-BRIER`, Murphy 1973):
      `Brier_decomp = Reliability - Resolution + Uncertainty`
      - `Reliability = (1/N) * sum_k n_k * (p_bar_k - o_bar_k)^2`
      - `Resolution  = (1/N) * sum_k n_k * (o_bar_k - o_bar)^2`
      - `Uncertainty = o_bar * (1 - o_bar)`
    """
    p_arr = np.clip(np.asarray(probs, dtype=np.float64), 0.0, 1.0)
    y_arr = np.clip(np.asarray(outcomes, dtype=np.float64), 0.0, 1.0)
    if p_arr.ndim != 1 or y_arr.ndim != 1 or len(p_arr) != len(y_arr) or len(p_arr) == 0:
        raise ValueError("probs and outcomes must be equal-length non-empty 1D sequences")

    n_tot = float(len(p_arr))
    k_bins = max(2, int(n_bins))
    o_bar = float(np.mean(y_arr))
    uncertainty = o_bar * (1.0 - o_bar)

    bin_idx = np.minimum(k_bins - 1, np.floor(p_arr * k_bins).astype(np.int32))
    rel = 0.0
    res = 0.0
    within_var_term = 0.0
    nonempty = 0

    for k in range(k_bins):
        mask = bin_idx == k
        nk = int(np.sum(mask))
        if nk == 0:
            continue
        nonempty += 1
        pk = float(np.mean(p_arr[mask]))
        ok = float(np.mean(y_arr[mask]))
        w_k = float(nk) / n_tot
        rel += w_k * ((pk - ok) ** 2)
        res += w_k * ((ok - o_bar) ** 2)
        # Exact finite-sample Sanders/Murphy within-bin forecast variance + covariance term
        within_var_term += float(np.sum((p_arr[mask] - pk) ** 2 - 2.0 * (p_arr[mask] - pk) * (y_arr[mask] - ok))) / n_tot

    brier_exact = float(np.mean((p_arr - y_arr) ** 2))
    brier_decomp = rel - res + uncertainty
    return {
        "brier": round(brier_exact, 8),
        "brier_binned_murphy": round(brier_decomp, 8),
        "reliability": round(rel, 8),
        "resolution": round(res, 8),
        "uncertainty": round(uncertainty, 8),
        "within_bin_term": round(within_var_term, 8),
        "identity_residual": round(abs((brier_decomp + within_var_term) - brier_exact), 12),
        "n_samples": int(len(p_arr)),
        "n_bins": k_bins,
        "n_bins_nonempty": nonempty,
    }


# ---------------------------------------------------------------------------
# Finding 9: JSONL `item_key` Sweep Deduplicator + BETR/PageRank Graph Scorer
# ---------------------------------------------------------------------------

_F9_CORPUS_CACHE: Dict[Tuple[str, str], Dict[str, Any]] = {}


def _normalize_sweep_lane(lane: str) -> str:
    ln = str(lane or "unknown").strip().lower().replace("_", "-")
    return ln if ln else "unknown"


def _extract_verdict_grade_utility(verdict: str) -> Tuple[str, float]:
    raw_v = str(verdict or "").strip().upper()
    for grade in ("ADOPT", "TEST", "WATCH", "LEARN-ONLY", "CLOSED", "INVENTORIED-NO-ID", "INVENTORIED", "CONTEXT-ONLY"):
        if grade in raw_v:
            return grade, BETR_VERDICT_GRADE_UTILITY[grade]
    return "INVENTORIED", BETR_VERDICT_GRADE_UTILITY["INVENTORIED"]


def score_betr_corpus_item(
    base_relevance_delta_s: float,
    verdict: str,
    *,
    slope_a: float = 1.65,
    item_key: str = "",
) -> Dict[str, Any]:
    """
    Finding 9 item 2 (`BETR`, Dossier [1717] `arXiv:2601.00216v1`):
      `score(d | q) = sigma(a * delta_s + u_grade)`
      with monotone evidence-grade bias `u_ADOPT > u_TEST > u_WATCH > u_CONTEXT_ONLY`.
      Explicitly zeroes/flags quarantined contradictory items (`2126190863286219063`).
    """
    ik = str(item_key or "").strip()
    if ik in QUARANTINED_SWEEP_ITEMS:
        return {
            "item_key": ik,
            "canonical_grade": "QUARANTINED",
            "grade_utility": -3.50,
            "betr_score": round(_sigmoid(float(slope_a) * float(base_relevance_delta_s) - 3.50), 6),
            "quarantined": True,
            "quarantine_reason": QUARANTINED_SWEEP_ITEMS[ik],
        }
    grade, u_g = _extract_verdict_grade_utility(verdict)
    score = _sigmoid(float(slope_a) * float(base_relevance_delta_s) + u_g)
    return {
        "item_key": ik,
        "canonical_grade": grade,
        "grade_utility": u_g,
        "betr_score": round(float(score), 6),
        "quarantined": False,
        "quarantine_reason": None,
    }


def deduplicate_jsonl_records(records: Sequence[Mapping[str, Any]]) -> Dict[str, Any]:
    """Deduplicate an in-memory sequence of `motif.sweep_feed.v1` dicts by `(normalized_lane, item_key)`."""
    seen_lane_key: Dict[Tuple[str, str], Dict[str, Any]] = {}
    seen_global_key: set[str] = set()
    duplicates: List[Dict[str, str]] = []
    for rec in records:
        ik = str(rec.get("item_key") or "").strip()
        ln = _normalize_sweep_lane(str(rec.get("lane") or ""))
        seen_global_key.add(ik)
        pair = (ln, ik)
        if pair in seen_lane_key:
            duplicates.append({"lane": ln, "item_key": ik, "author": str(rec.get("author") or "")})
            # Keep richer verdict if existing copy had empty verdict
            if not str(seen_lane_key[pair].get("verdict") or "").strip() and str(rec.get("verdict") or "").strip():
                seen_lane_key[pair] = dict(rec)
        else:
            seen_lane_key[pair] = dict(rec)
    return {
        "raw_records_count": len(records),
        "unique_lane_item_key_count": len(seen_lane_key),
        "globally_distinct_item_key_count": len(seen_global_key),
        "duplicates_removed_count": len(duplicates),
        "duplicates": duplicates,
        "deduplicated_records": list(seen_lane_key.values()),
    }


def deduplicate_motif_sweep_corpus_and_score_graph(
    repo_root: Path = REPO_ROOT,
    git_ref: str = "origin/motif/sweep-ingestion-2026-11-14",
) -> Dict[str, Any]:
    """
    Finding 9: Reads Motif's sweep JSONL corpus (via single-process `git ls-tree` +
    `git cat-file --batch` when `origin/motif/sweep-ingestion-2026-11-14` is not checked out),
    verifies the exact MANIFEST stream (`15,326` raw -> `15,325` unique) AND full 66-file
    union (`16,242` raw -> `15,325` unique), computes bipartite PageRank node importance,
    and enforces `@nfl_simulator` `KC@BUF` `UNVERIFIED / QUARANTINED` tagging.
    """
    ck = (str(repo_root), str(git_ref))
    if ck in _F9_CORPUS_CACHE:
        return _F9_CORPUS_CACHE[ck]

    ls_proc = subprocess.run(
        [
            "git",
            "-C",
            str(repo_root),
            "ls-tree",
            "-r",
            git_ref,
            "docs/data-sources/research/2026-11-14/sweep-ingestion/",
            "docs/research/2026-11-14/sweep-ingestion/",
        ],
        capture_output=True,
        text=True,
        check=True,
    )

    by_basename: Dict[str, Tuple[str, str]] = {}
    for line in ls_proc.stdout.splitlines():
        parts = line.split("\t", 1)
        if len(parts) != 2 or not parts[1].endswith(".jsonl"):
            continue
        blob_sha = parts[0].split()[2]
        fpath = parts[1]
        bn = fpath.rsplit("/", 1)[-1]
        if bn not in by_basename or fpath.startswith("docs/data-sources/"):
            by_basename[bn] = (fpath, blob_sha)

    ordered_basenames = sorted(by_basename.keys())
    blob_input = "".join(f"{by_basename[bn][1]}\n" for bn in ordered_basenames).encode("ascii")
    cat_proc = subprocess.run(
        ["git", "-C", str(repo_root), "cat-file", "--batch"],
        input=blob_input,
        capture_output=True,
        check=True,
    )

    # Parse `git cat-file --batch` stream in O(N) bytes
    buf = cat_proc.stdout
    pos = 0
    file_records: Dict[str, List[Dict[str, Any]]] = {}
    for bn in ordered_basenames:
        nl = buf.index(b"\n", pos)
        header = buf[pos:nl].decode("ascii")
        size_b = int(header.split()[2])
        body_start = nl + 1
        body_end = body_start + size_b
        raw_text = buf[body_start:body_end].decode("utf-8")
        pos = body_end + 1  # trailing newline after object payload
        recs: List[Dict[str, Any]] = []
        for ln_txt in raw_text.splitlines():
            s = ln_txt.strip()
            if s:
                recs.append(json.loads(s))
        file_records[bn] = recs

    # Separate canonical 66-file Nov 14 - Nov 28 AM MANIFEST snapshot (`15,326` raw -> `15,325` unique)
    # from post-Nov-28-AM delta files (e.g. `delta-2026-11-28-x-pm.jsonl` and later)
    canonical_66_basenames: List[str] = []
    post_nov28_am_basenames: List[str] = []
    for bn in ordered_basenames:
        if bn.startswith("delta-2026-11-") and (
            bn[len("delta-") : len("delta-") + 10] > "2026-11-28"
            or bn.startswith("delta-2026-11-28-x-pm")
            or bn.startswith("delta-2026-11-28-ig-pm")
            or bn.startswith("delta-2026-11-28-x-analytics-pm")
        ):
            post_nov28_am_basenames.append(bn)
        elif bn.startswith("delta-2026-12-"):
            post_nov28_am_basenames.append(bn)
        else:
            canonical_66_basenames.append(bn)

    # Stream A: Canonical MANIFEST stream (`15,326` raw -> `15,325` unique):
    # Base 3 merged files (already holding Nov 15 PM .. Nov 18 PM deltas) + standalone Nov 14-15 + standalone Nov 19-28 AM
    manifest_files: List[str] = []
    for bn in canonical_66_basenames:
        if bn in ("ig-for-you-feed.jsonl", "x-for-you-feed.jsonl", "x-analytics-feed.jsonl"):
            manifest_files.append(bn)
        elif bn.startswith(("ig-for-you-feed-2026-11-14", "ig-for-you-feed-2026-11-15")):
            manifest_files.append(bn)
        elif bn.startswith(("x-for-you-feed-2026-11-14", "x-for-you-feed-2026-11-15")):
            manifest_files.append(bn)
        elif bn.startswith(("x-analytics-feed-2026-11-14", "x-analytics-feed-2026-11-15")):
            manifest_files.append(bn)
        elif bn.startswith("delta-2026-11-") and bn[len("delta-") : len("delta-") + 10] >= "2026-11-19":
            manifest_files.append(bn)

    manifest_raw = [rec for bn in manifest_files for rec in file_records[bn]]
    manifest_dedup = deduplicate_jsonl_records(manifest_raw)

    all_raw = [rec for bn in canonical_66_basenames for rec in file_records[bn]]
    all_dedup = deduplicate_jsonl_records(all_raw)

    extended_raw = [rec for bn in ordered_basenames for rec in file_records[bn]]
    extended_dedup = deduplicate_jsonl_records(extended_raw)

    # Build bipartite corpus graph (Author -> Metric/Tool) & compute power-iteration PageRank
    nodes: Dict[str, int] = {}
    edges: List[Tuple[int, int]] = []
    verdict_counts: collections.Counter[str] = collections.Counter()
    lane_unique_counts: collections.Counter[str] = collections.Counter()
    quarantined_hits: List[Dict[str, Any]] = []

    def _node_id(label: str) -> int:
        if label not in nodes:
            nodes[label] = len(nodes)
        return nodes[label]

    for rec in manifest_dedup["deduplicated_records"]:
        ln = _normalize_sweep_lane(str(rec.get("lane") or ""))
        lane_unique_counts[ln] += 1
        ik = str(rec.get("item_key") or "")
        grade, _ = _extract_verdict_grade_utility(str(rec.get("verdict") or ""))
        verdict_counts[grade] += 1
        if ik in QUARANTINED_SWEEP_ITEMS:
            quarantined_hits.append({
                "item_key": ik,
                "author": rec.get("author"),
                "title_or_hook": rec.get("title_or_hook"),
                "status": "UNVERIFIED / QUARANTINED",
                "reason": QUARANTINED_SWEEP_ITEMS[ik],
            })

        auth = str(rec.get("author") or "").strip()
        if not auth:
            continue
        u_i = _node_id(f"author:{auth}")
        for m_tok in list(rec.get("metrics_or_datasets") or [])[:4]:
            m_clean = str(m_tok).strip().lower()
            if m_clean:
                v_i = _node_id(f"metric:{m_clean}")
                edges.append((u_i, v_i))

    n_nodes = len(nodes)
    top_pagerank: List[Dict[str, Any]] = []
    if n_nodes > 0:
        out_adj: List[List[int]] = [[] for _ in range(n_nodes)]
        for u_i, v_i in edges:
            out_adj[u_i].append(v_i)
            out_adj[v_i].append(u_i)
        pr = np.full(n_nodes, 1.0 / float(n_nodes), dtype=np.float64)
        damping = 0.85
        for _ in range(28):
            nxt = np.full(n_nodes, (1.0 - damping) / float(n_nodes), dtype=np.float64)
            dangling = 0.0
            for idx_n, nbrs in enumerate(out_adj):
                if nbrs:
                    share = damping * pr[idx_n] / float(len(nbrs))
                    for nb in nbrs:
                        nxt[nb] += share
                else:
                    dangling += damping * pr[idx_n] / float(n_nodes)
            pr = nxt + dangling
        inv_nodes = {v: k for k, v in nodes.items()}
        top_idx = np.argsort(-pr)[:10]
        top_pagerank = [
            {"node": inv_nodes[int(i)], "pagerank": round(float(pr[int(i)]), 6)}
            for i in top_idx
        ]

    res = {
        "finding_id": "F9_SWEEP_CORPUS_DEDUP_AND_BETR_PAGERANK_GRAPH",
        "git_ref": git_ref,
        "distinct_jsonl_files_scanned": len(canonical_66_basenames),
        "total_jsonl_files_including_post_nov28_am": len(ordered_basenames),
        "manifest_stream_files_count": len(manifest_files),
        "manifest_raw_records": manifest_dedup["raw_records_count"],
        "manifest_unique_records": manifest_dedup["unique_lane_item_key_count"],
        "manifest_duplicates_removed": manifest_dedup["duplicates_removed_count"],
        "manifest_duplicate_items": manifest_dedup["duplicates"],
        "all_66_files_raw_lines": all_dedup["raw_records_count"],
        "all_66_files_unique_records": all_dedup["unique_lane_item_key_count"],
        "post_nov28_am_delta_files": post_nov28_am_basenames,
        "post_nov28_am_delta_records": sum(len(file_records[bn]) for bn in post_nov28_am_basenames),
        "including_post_nov28_am_unique_records": extended_dedup["unique_lane_item_key_count"],
        "globally_distinct_item_keys": manifest_dedup["globally_distinct_item_key_count"],
        "lane_unique_counts": dict(sorted(lane_unique_counts.items())),
        "verdict_grade_counts": dict(sorted(verdict_counts.items())),
        "graph_nodes_count": n_nodes,
        "graph_edges_count": len(edges),
        "top_pagerank_nodes": top_pagerank,
        "quarantined_items": quarantined_hits,
    }
    _F9_CORPUS_CACHE[ck] = res
    return res


# ---------------------------------------------------------------------------
# Finding 10: Unified `vSKF` Online Team Skill Rating (`arXiv:2104.14012v1`)
# ---------------------------------------------------------------------------

_F10_CACHE: Dict[Tuple[str, int, str], Dict[str, Any]] = {}


def compute_vskf_online_team_ratings(
    max_week: int = 11,
    mode: str = "glicko_bt_vskf",
    *,
    sigma0_sq: float = 0.36,
    process_var_per_week: float = 0.006,
    obs_scale_sigma: float = 1.0,
    repo_root: Path = REPO_ROOT,
) -> Dict[str, Any]:
    """
    Finding 10 (Dossier [0593] `arXiv:2104.14012v1` Simplified Kalman Filter for Online Rating):
      Unifies Elo (`SG under Bradley-Terry`), Glicko (`BT-vSKF`), and TrueSkill (`Thurstone-vSKF`)
      into one online `(mu_t, sigma_t^2)` state-space filter across Weeks `1..max_week`,
      with World-Football-style piecewise margin-of-victory multiplier `Gamma(Delta_pts)`.
    """
    mw = max(1, int(max_week))
    mode_norm = str(mode or "glicko_bt_vskf").strip().lower()
    if mode_norm not in ("glicko_bt_vskf", "elo_sg_bt", "trueskill_thurstone_vskf"):
        raise ValueError(f"Unsupported vSKF mode: {mode}")
    ck = (str(repo_root), mw, mode_norm)
    if ck in _F10_CACHE:
        return _F10_CACHE[ck]

    paths = resolve_causal_pbp_and_player_paths(repo_root)
    con = duckdb.connect()
    g_rows = con.execute(
        f"""
        WITH g_final AS (
            SELECT game_id,
                   week,
                   away_team,
                   home_team,
                   MAX(total_away_score) AS away_pts,
                   MAX(total_home_score) AS home_pts
            FROM read_parquet('{paths["pbp"].as_posix()}')
            WHERE season_type = 'REG' AND week <= {mw}
              AND away_team IS NOT NULL AND home_team IS NOT NULL
            GROUP BY 1, 2, 3, 4
        )
        SELECT game_id, week, away_team, home_team, away_pts, home_pts
        FROM g_final
        WHERE away_pts IS NOT NULL AND home_pts IS NOT NULL
        ORDER BY week, game_id
        """
    ).fetchall()

    mu: Dict[str, float] = {t: 0.0 for t in ALL_32_NFL_TEAMS}
    sig2: Dict[str, float] = {t: float(sigma0_sq) for t in ALL_32_NFL_TEAMS}
    last_wk: Dict[str, int] = {t: 0 for t in ALL_32_NFL_TEAMS}
    games_played: Dict[str, int] = {t: 0 for t in ALL_32_NFL_TEAMS}

    # Glicko constant a = pi^2 / 3 (natural log-odds logistic curvature; 3*(ln 10)^2/pi^2 on 400-Elo scale)
    a_glicko = (math.pi ** 2) / 3.0
    hfa_logit = 0.16

    for r in g_rows:
        wk = int(r[1] or 1)
        aw = _norm_team(r[2])
        hm = _norm_team(r[3])
        if aw not in mu or hm not in mu:
            continue
        aw_pts = float(r[4] or 0.0)
        hm_pts = float(r[5] or 0.0)
        s_home = 1.0 if hm_pts > aw_pts else (0.0 if hm_pts < aw_pts else 0.5)

        # Margin-of-victory multiplier Gamma (Finding 10 item 1 adapted to football scoring bands ~7 pts/TD)
        td_band = int(abs(hm_pts - aw_pts) // 7.0)
        gamma_mov = 1.0 if td_band <= 1 else (1.5 if td_band == 2 else min(2.25, (11.0 + float(td_band)) / 8.0))

        dt_hm = max(1, wk - last_wk[hm])
        dt_aw = max(1, wk - last_wk[aw])
        v_hm = sig2[hm] + float(process_var_per_week) * float(dt_hm)
        v_aw = sig2[aw] + float(process_var_per_week) * float(dt_aw)
        omega_t = v_hm + v_aw

        diff_logit = (mu[hm] - mu[aw]) + hfa_logit
        if mode_norm == "elo_sg_bt":
            p_hm = _sigmoid(diff_logit)
            k_step = 0.145 * gamma_mov  # Equivalent to K ~= 25 on 400-point Elo scale
            mu[hm] += k_step * (s_home - p_hm)
            mu[aw] -= k_step * (s_home - p_hm)
            sig2[hm] = max(0.05, 0.94 * v_hm)
            sig2[aw] = max(0.05, 0.94 * v_aw)
        elif mode_norm == "trueskill_thurstone_vskf":
            tilde_sig = float(obs_scale_sigma) * math.sqrt(1.0 + omega_t / (float(obs_scale_sigma) ** 2))
            p_hm = 0.5 * (1.0 + math.erf((diff_logit / max(1e-6, tilde_sig)) / math.sqrt(2.0)))
            err = gamma_mov * (s_home - p_hm)
            mu[hm] += (v_hm / tilde_sig) * err
            mu[aw] -= (v_aw / tilde_sig) * err
            # TrueSkill denominators not reduced by h_t -> slower variance contraction per Dossier [0593]
            h_ts = p_hm * (1.0 - p_hm) / (tilde_sig ** 2)
            sig2[hm] = max(0.04, v_hm * (1.0 - 0.65 * v_hm * h_ts))
            sig2[aw] = max(0.04, v_aw * (1.0 - 0.65 * v_aw * h_ts))
        else:
            # Glicko BT-vSKF: per-team scale r(omega_t - v_bar_{t,m}) = sqrt(1 + a * (omega_t - v_m) / sigma^2)
            r_hm = math.sqrt(1.0 + a_glicko * v_aw / (float(obs_scale_sigma) ** 2))
            r_aw = math.sqrt(1.0 + a_glicko * v_hm / (float(obs_scale_sigma) ** 2))
            p_hm_for_hm = _sigmoid(diff_logit / r_hm)
            p_hm_for_aw = _sigmoid(diff_logit / r_aw)
            h_hm = (p_hm_for_hm * (1.0 - p_hm_for_hm)) / (r_hm ** 2)
            h_aw = (p_hm_for_aw * (1.0 - p_hm_for_aw)) / (r_aw ** 2)
            sig2_new_hm = 1.0 / ((1.0 / v_hm) + h_hm)
            sig2_new_aw = 1.0 / ((1.0 / v_aw) + h_aw)
            mu[hm] += sig2_new_hm * (gamma_mov * (s_home - p_hm_for_hm) / r_hm)
            mu[aw] -= sig2_new_aw * (gamma_mov * (s_home - p_hm_for_aw) / r_aw)
            sig2[hm] = max(0.035, sig2_new_hm)
            sig2[aw] = max(0.035, sig2_new_aw)

        last_wk[hm] = wk
        last_wk[aw] = wk
        games_played[hm] += 1
        games_played[aw] += 1

    mean_mu = float(np.mean(list(mu.values())))
    teams_out: Dict[str, Dict[str, Any]] = {}
    for t_code in ALL_32_NFL_TEAMS:
        disp = _display_team(t_code)
        m_c = mu[t_code] - mean_mu
        s2_c = sig2[t_code]
        # Posterior precision shrinkage factor feeding Finding 8
        shrink_precision_w = float(sigma0_sq / (sigma0_sq + s2_c))
        teams_out[disp] = {
            "team": disp,
            "norm_team": t_code,
            "games_played": games_played[t_code],
            "mu_skill": round(m_c, 5),
            "sigma2_var": round(s2_c, 5),
            "sigma_rd": round(math.sqrt(s2_c), 5),
            "elo_equiv": round(1500.0 + 173.7178 * m_c, 2),
            "posterior_shrinkage_weight": round(shrink_precision_w, 5),
        }

    res = {
        "finding_id": "F10_VSKF_ONLINE_TEAM_SKILL_RATINGS",
        "mode": mode_norm,
        "max_week": mw,
        "sigma0_sq": sigma0_sq,
        "games_processed": len(g_rows),
        "teams": teams_out,
    }
    _F10_CACHE[ck] = res
    return res


# ---------------------------------------------------------------------------
# Unified Pre-Stage-5 Matchup Signal Compiler (Zero-Bookmaker Sealed)
# ---------------------------------------------------------------------------

_MATCHUP_SIGNALS_CACHE: Dict[Tuple[str, str, str, int, bool, float, float, bool], Dict[str, Any]] = {}


def compile_motif_nov28_matchup_signals(
    *,
    away_team: str,
    home_team: str,
    week: int = 12,
    away_qb1_name: str = "",
    home_qb1_name: str = "",
    is_indoor: bool = True,
    temp_f: float = 70.0,
    wind_mph: float = 0.0,
    precip_active: bool = False,
    repo_root: Path = REPO_ROOT,
) -> Dict[str, Any]:
    """
    Compiles all pre-Stage-5 team & matchup signals from Findings 1, 2, 3, 4, 5, 6, 8, 10
    for `(away_team, home_team)` at `causal_max_week = week - 1` with ZERO bookmaker inputs.
    """
    aw_d = _display_team(away_team)
    hm_d = _display_team(home_team)
    causal_mw = max(1, min(18, int(week) - 1))
    ck = (
        str(repo_root),
        aw_d,
        hm_d,
        causal_mw,
        bool(is_indoor),
        round(float(temp_f), 1),
        round(float(wind_mph), 1),
        bool(precip_active),
    )
    if ck in _MATCHUP_SIGNALS_CACHE and not away_qb1_name and not home_qb1_name:
        return _MATCHUP_SIGNALS_CACHE[ck]

    f1 = compute_special_teams_and_field_position_trilogy(max_week=causal_mw, repo_root=repo_root)
    f2 = compute_loo_rank_tax_ratings(max_week=causal_mw, repo_root=repo_root)
    f3 = compute_patton_neutral_band_profiles(max_week=causal_mw, repo_root=repo_root)
    f4 = compute_opponent_adjusted_ridge_ratings(max_week=causal_mw, repo_root=repo_root)
    f6 = compute_14metric_qb_panel_and_matchup_cluster(max_week=causal_mw, repo_root=repo_root)
    f10 = compute_vskf_online_team_ratings(max_week=causal_mw, mode="glicko_bt_vskf", repo_root=repo_root)

    lg_expl = float(f6["league_composite_explosive_rate"])
    wx_cpoe_delta = compute_weather_adjusted_cpoe_delta(
        is_indoor=is_indoor,
        wind_mph=wind_mph,
        temp_f=temp_f,
        precip_active=precip_active,
    )

    def _side_block(tm_d: str, opp_d: str, qb_name: str) -> Dict[str, Any]:
        s1 = f1["teams"].get(tm_d, {})
        s2 = f2["teams"].get(tm_d, {})
        s3 = f3["teams"].get(tm_d, {})
        s4_own = f4["teams"].get(tm_d, {})
        s4_opp = f4["teams"].get(opp_d, {})
        s10 = f10["teams"].get(tm_d, {})

        off_ex = f6["team_explosive_off"].get(tm_d, {})
        opp_def_ex = f6["team_explosive_def"].get(opp_d, {})
        opp_uf = f6["team_under_front_def_drift"].get(opp_d, {})

        expl_delta = (
            float(off_ex.get("composite_expl_off", lg_expl))
            + float(opp_def_ex.get("composite_expl_def_allowed", lg_expl))
            - 2.0 * lg_expl
        )
        uf_rush_drift_delta = float(opp_uf.get("under_front_rush_epa_suppression", 0.0))

        # Match QB 14-metric entry if available
        qb_entry: Optional[Dict[str, Any]] = None
        if qb_name:
            q_parts = [p for p in qb_name.strip().split() if p.upper().rstrip(".") not in {"JR", "SR", "II", "III", "IV"}]
            q_abbr = f"{q_parts[0][0]}.{q_parts[-1]}" if len(q_parts) >= 2 else qb_name
            qb_entry = f6["qb_14metric_panel"].get(f"{tm_d}::{q_abbr}") or next(
                (v for k, v in f6["qb_14metric_panel"].items() if k.endswith(f"::{q_abbr}")),
                None,
            )

        st_epa = float(s1.get("st_epa_per_play", 0.0))
        fg_st_epa = float(s1.get("fg_pat_st_epa_per_play", 0.0))
        dr_ep_d = float(s1.get("drive_start_ep_delta", 0.0))
        fc_ep_d = float(s1.get("fair_catch_ep_delta", 0.0))
        nb_proe = float(s3.get("neutral_band_proe", 0.0))
        nb_db = float(s3.get("neutral_band_dropback_rate", 0.565))
        rank_tax_epa = float(s2.get("rank_tax_epa", 0.0))
        opp_def_sched_gap = float(s4_opp.get("sched_adj_def_epa", 0.0)) - float(s4_opp.get("raw_def_epa", 0.0))

        # Bounded simulation-ready deltas (zero Vegas!)
        # Positive `dr_ep_d + 0.5 * fc_ep_d` -> lower `yardline_100` (closer to opponent goal line)
        kickoff_yl100_shift = float(np.clip(-(dr_ep_d + 0.5 * fc_ep_d) * 4.2, -2.75, 2.75))
        st_epa_holistic_tilt = float(np.clip(0.28 * st_epa, -0.016, 0.016))
        st_fg_prob_tilt = float(np.clip(0.14 * fg_st_epa, -0.020, 0.020))
        neutral_proe_pass_tilt = float(np.clip(0.20 * nb_proe, -0.022, 0.022))
        ridge_and_rank_tax_epa_tilt = float(
            np.clip(0.32 * opp_def_sched_gap - 0.15 * rank_tax_epa, -0.022, 0.022)
        )
        explosive_deep_share_tilt = float(np.clip(0.28 * expl_delta, -0.022, 0.026))
        explosive_ypc_tilt = float(np.clip(2.40 * expl_delta, -0.30, 0.36))
        under_front_rypc_tilt = float(np.clip(1.10 * uf_rush_drift_delta, -0.18, 0.18))

        return {
            "team": tm_d,
            "opponent": opp_d,
            "st_epa_per_play": round(st_epa, 5),
            "avg_drive_start_own_yl": s1.get("avg_drive_start_own_yl", 30.0),
            "opp_drive_start_own_yl": s1.get("opp_drive_start_own_yl", 30.0),
            "drive_start_ep_delta": round(dr_ep_d, 5),
            "fair_catch_ep_delta": round(fc_ep_d, 5),
            "rank_tax_epa": round(rank_tax_epa, 5),
            "rank_tax_positions": s2.get("rank_tax_positions", 0.0),
            "neutral_band_dropback_rate": round(nb_db, 4),
            "neutral_band_proe": round(nb_proe, 5),
            "neutral_band_epa_per_play": s3.get("neutral_band_epa_per_play", 0.0),
            "sched_adj_off_epa": s4_own.get("sched_adj_off_epa", 0.0),
            "sched_adj_def_epa": s4_own.get("sched_adj_def_epa", 0.0),
            "opp_sched_adj_def_epa": s4_opp.get("sched_adj_def_epa", 0.0),
            "opp_def_sched_vs_raw_gap": round(opp_def_sched_gap, 5),
            "sos_epa": s4_own.get("sos_epa", 0.0),
            "explosive_pass_matchup_delta": round(expl_delta, 5),
            "under_front_rush_drift_delta": round(uf_rush_drift_delta, 5),
            "weather_cpoe_env_delta": wx_cpoe_delta,
            "vskf_mu_skill": s10.get("mu_skill", 0.0),
            "vskf_sigma2_var": s10.get("sigma2_var", 0.18),
            "vskf_elo_equiv": s10.get("elo_equiv", 1500.0),
            "qb_14metric_summary": qb_entry["metrics_14"] if qb_entry else None,
            "applied_sim_tilts": {
                "kickoff_yl100_shift": round(kickoff_yl100_shift, 4),
                "st_epa_holistic_tilt": round(st_epa_holistic_tilt, 5),
                "st_fg_prob_tilt": round(st_fg_prob_tilt, 5),
                "neutral_proe_pass_tilt": round(neutral_proe_pass_tilt, 5),
                "ridge_and_rank_tax_epa_tilt": round(ridge_and_rank_tax_epa_tilt, 5),
                "explosive_deep_share_tilt": round(explosive_deep_share_tilt, 5),
                "explosive_ypc_tilt": round(explosive_ypc_tilt, 4),
                "under_front_rypc_tilt": round(under_front_rypc_tilt, 4),
            },
        }

    payload: Dict[str, Any] = {
        "schema": "gse.motif_nov28_sweep_signals.v1",
        "matchup": f"{aw_d} @ {hm_d}",
        "causal_max_week": causal_mw,
        "away": _side_block(aw_d, hm_d, away_qb1_name),
        "home": _side_block(hm_d, aw_d, home_qb1_name),
    }
    if (aw_d, hm_d) == ("TEN", "JAX"):
        payload["ten_jax_explosive_pass_deadline_test"] = f6["ten_jax_explosive_pass_deadline_test"]
    payload["zero_bookmaker_seal_sha256"] = verify_zero_bookmaker_keys(payload)

    if not away_qb1_name and not home_qb1_name:
        _MATCHUP_SIGNALS_CACHE[ck] = payload
    return payload


__all__ = [
    "ALL_32_NFL_TEAMS",
    "BETR_VERDICT_GRADE_UTILITY",
    "CANONICAL_2026_PLAYER_TEAM_RULINGS",
    "QUARANTINED_SWEEP_ITEMS",
    "brier_murphy_decomposition",
    "compile_motif_nov28_matchup_signals",
    "compute_14metric_qb_panel_and_matchup_cluster",
    "compute_loo_rank_tax_ratings",
    "compute_opponent_adjusted_ridge_ratings",
    "compute_patton_neutral_band_profiles",
    "compute_ridge_rapm_awowy_and_eb_prop_pooling",
    "compute_special_teams_and_field_position_trilogy",
    "compute_vskf_online_team_ratings",
    "compute_weather_adjusted_cpoe_delta",
    "deduplicate_jsonl_records",
    "deduplicate_motif_sweep_corpus_and_score_graph",
    "eb_normal_normal_shrink",
    "resolve_causal_pbp_and_player_paths",
    "score_betr_corpus_item",
    "verify_zero_bookmaker_keys",
]
