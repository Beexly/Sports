#!/usr/bin/env python3
"""
Sovereign V61 - True Coach-First Zero-Bookmaker Reasoning, Snap-by-Snap Simulator,
2-Band Concept-Conditioned Player Allocator, Full 360 Derivatives & Empirical-World
Anchor-Parlay Engine (BK-547..BK-556).

Wave-2 Red-Team Hardened Architecture:
  1. Strict Zero-Bookmaker Firewall (`BK-547`): Stages 0..4 execute with 0% Vegas spread,
     0% Vegas total, 0% moneyline, and 0% DraftKings prop-line anchoring.
  2. Live Weeks 1-11 Causal Parquet Loader (`data/nflverse/pbp/w11_w12_live/*_2026.parquet`),
     mid-season trade re-binding (`stage0_truth_s2026_w{week}.json` + `BK-519`), and
     biomechanical turf return-to-play / Questionable early-exit hazard (`BK-127`).
  3. Zero Dead Kernels: Actively fuses `V22` (`BK-127..129` RTP hazard, Cox-Weibull shared
     frailty pocket, RK4 aerodynamics & circadian/WBGT Q4 metabolic decay), `V49` (`BK-347`
     Rams 6-DB dime & max-protect robber counter), `V55` (`BDB 2019-2027` dome silent-count
     cadence, Ghostbusters/redEPA, BDB27 Combine kinematics, coffin-corner punts, 199-bin CRPS),
     `V57` (`OLCC` adjacent OL contagion, `DSOH` oxygen debt, `GERV` endgame resource value,
     6-rung stadium physics), `V58` (`SWDR` surprisal pass-rush, `PassPredictR` progression
     entropy, batted passes, cluster WP humility, Rao-Blackwell RZ TD), `V59` (Spot-Foul DPI
     yardage cannibalization, contact-load debt, Dynamic Kickoff wind, trade acclimation),
     and `V60` (Bayesian Student-t QB posteriors & starter mixtures, `aWOWY/HAPM` ridge role
     stability, `PGWE` play-grade, `55+` FG modern era regime, 8-point anti-grift audit).
  4. Real-NFL Clock (`Rule 4-3-2` OOB restart outside Q2<=2:00 / Q4<=5:00), 4-channel
     penalties (Holding -10, False Start -5, Def Holding +5/1st, RTP +15/1st), exact TD
     attribution (`pass_tds <= pass_comp`), discrete pick-six PATs, coherent 2026 Dual-
     Possession Overtime, 2-Band Concept-Conditioned `aDOT`/`YPR` player allocation, full
     360 derivatives (`1Q/1H`, `Anytime/2+/First TD`, `Longest Play`, `Kicker`, `IDP Sacks`),
     and `evaluate_books_last_and_anchor_parlays` (`-380..-200` Anchor x `-145..+125` Edge).

Pure 7-bit ASCII. Clean-room first-principles implementation.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import duckdb
import numpy as np

from intelligence.kernels.bdb_2019_2027_zoo_strain_ghosts_entmax_cutforce_v55 import (
    compute_199bin_crps,
    compute_bdb2027_combine_kinematic_translation,
    evaluate_ghostbusters_and_redepe_coverage,
)
from intelligence.kernels.biomech_trench_rk4_and_spatial_ghosts_v22 import (
    bk127_k14_biomech_rtp_decay_and_early_exit_hazard,
    bk128_k08_cox_weibull_shared_frailty_trench,
    bk129_k16_rk4_prolate_aerodynamics_and_q4_metabolic_decay,
)
from intelligence.kernels.cmsac_cmu_statthink_nlp_conformal_v58 import (
    compute_cluster_effective_sample_size_and_wp_humility,
    compute_hierarchical_batted_pass_rate,
    compute_qb_progression_target_entropy,
    compute_rao_blackwell_shrunk_efficiency,
    compute_shannon_surprisal_disruption_weight,
)
from intelligence.kernels.out_of_box_dpi_kickoff_fatigue_trade_killline_v59 import (
    compute_cumulative_contact_load_and_ot_fatigue,
    compute_dpi_spot_foul_cannibalization,
    compute_dynamic_kickoff_wind_field_position,
    compute_midseason_trade_acclimation,
)
from intelligence.kernels.motif_nov28_sweep_math_bridge import (
    compile_motif_nov28_matchup_signals,
)
from intelligence.kernels.rams_dime_blitz_counter_sumer_matchup_v49 import (
    bk347_rams_dime_and_protection_robber_counter_kernel,
)
from intelligence.kernels.sovereign_solutions_mrsc_ioshmm_smcr_kintda_cdim_v57 import (
    compute_6rung_stadium_physics_adjustment,
    compute_dsoh_defensive_oxygen_debt_hazard,
    compute_gerv_endgame_resource_value,
    compute_olcc_contagion_cascade,
)
from intelligence.kernels.x_sweep_nov25_am_bayesian_qb_wowy_pgwe_fg55_v60 import (
    compute_bayesian_qb_posterior,
    compute_bayesian_qb_starter_mixture,
    compute_fg55_era_regime_shift_prior,
    compute_pgwe_single_game_prob,
    compute_wowy_hapm_stability_blend,
    run_8point_antigrift_prop_self_audit,
)

REPO_ROOT = Path(__file__).resolve().parents[2]

FORBIDDEN_PRE_STAGE5_BOOK_KEYS: Tuple[str, ...] = (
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


def _ewma_weighted_mean(week_vals: Sequence[Tuple[int, float]], decay: float = 0.65) -> float:
    """Exponentially weighted moving average ordered newest->oldest (`w = decay**age_idx`)."""
    if not week_vals:
        return 0.0
    ordered = sorted(((int(w), float(v)) for w, v in week_vals), key=lambda x: x[0], reverse=True)
    num = 0.0
    den = 0.0
    for idx, (_, val) in enumerate(ordered):
        w = float(decay) ** idx
        num += w * val
        den += w
    return float(num / den) if den > 0.0 else 0.0

TEAM_TZ_UTC_OFFSET: Dict[str, float] = {
    "SEA": -8.0, "SF": -8.0, "LAR": -8.0, "LA": -8.0, "LAC": -8.0, "LV": -8.0,
    "ARI": -7.0, "DEN": -7.0,
    "GB": -6.0, "CHI": -6.0, "MIN": -6.0, "KC": -6.0, "DAL": -6.0, "HOU": -6.0,
    "NO": -6.0, "TEN": -6.0,
    "DET": -5.0, "IND": -5.0, "CIN": -5.0, "CLE": -5.0, "PIT": -5.0, "BUF": -5.0,
    "NYG": -5.0, "NYJ": -5.0, "NE": -5.0, "PHI": -5.0, "WAS": -5.0, "WSH": -5.0,
    "BAL": -5.0, "CAR": -5.0, "ATL": -5.0, "TB": -5.0, "MIA": -5.0, "JAX": -5.0, "JAC": -5.0,
}

SHANAHAN_MCVAY_TREE_TEAMS = {"LAR", "LA", "GB", "SF", "MIN", "MIA", "HOU", "ATL", "CIN"}
REID_TREE_TEAMS = {"KC", "PHI", "IND"}
BEN_JOHNSON_DET_TREE_TEAMS = {"DET", "CHI"}
DEFENSIVE_HC_INSIDER_TEAMS = {"SEA", "HOU", "NYJ", "WAS", "WSH", "ATL", "BUF", "PIT", "NE"}

STADIUM_ALTITUDE_METERS: Dict[str, float] = {
    "DEN": 1609.0, "ARI": 331.0, "ATL": 320.0, "KC": 250.0, "LV": 610.0,
    "MIN": 254.0, "PIT": 230.0, "CAR": 229.0, "GB": 195.0, "BUF": 183.0,
}

OFF_CONCEPTS: Tuple[str, ...] = (
    "INSIDE_RUN",               # 0
    "OUTSIDE_RUN",              # 1
    "QUICK_RPO_SLANT",          # 2 (Band A: short/quick)
    "SCREEN_DRAW",              # 3 (Band A: screen/checkdown)
    "INTERMEDIATE_PA_CROSSER",  # 4 (Band B: intermediate 8-18 air yds)
    "DEEP_SHOT_GO_POST",        # 5 (Band B: vertical 19+ air yds)
)

DEF_SHELLS: Tuple[str, ...] = (
    "DIME_2HIGH_UMBRELLA",        # 0
    "NICKEL_QUARTERS_MATCH",      # 1
    "SINGLE_HIGH_MAN_PRESS",      # 2
    "SIMULATED_CREEPER_PRESSURE", # 3
    "HEAVY_BLITZ_ZERO_COVER",     # 4
)

INTERACTION_COMP_DELTA = np.array([
    [0.000,  0.000,  0.000,  0.000,  0.000],
    [0.000,  0.000,  0.000,  0.000,  0.000],
    [+0.045, +0.025, -0.025, +0.030, +0.055],
    [+0.035, +0.020, +0.010, +0.050, +0.075],
    [-0.020, -0.015, -0.030, -0.025, -0.045],
    [-0.085, -0.065, -0.035, -0.055, -0.070],
], dtype=np.float64)

INTERACTION_YARDS_MULT = np.array([
    [1.05, 1.00, 0.94, 1.01, 0.92],
    [1.03, 0.99, 0.95, 1.02, 1.06],
    [0.72, 0.74, 0.78, 0.76, 0.84],
    [0.75, 0.78, 0.82, 0.94, 1.05],
    [1.14, 1.16, 1.22, 1.18, 1.27],
    [1.76, 1.84, 2.12, 1.96, 2.20],
], dtype=np.float64)

INTERACTION_SACK_MULT = np.array([
    [0.0,  0.0,  0.0,  0.0,  0.0],
    [0.0,  0.0,  0.0,  0.0,  0.0],
    [0.52, 0.55, 0.68, 0.72, 0.78],
    [0.58, 0.60, 0.65, 0.62, 0.66],
    [1.08, 1.12, 1.18, 1.32, 1.48],
    [1.22, 1.26, 1.34, 1.46, 1.68],
], dtype=np.float64)

INTERACTION_DPI_MULT = np.array([
    [0.0,  0.0,  0.0,  0.0,  0.0],
    [0.0,  0.0,  0.0,  0.0,  0.0],
    [0.16, 0.18, 0.32, 0.20, 0.28],
    [0.02, 0.02, 0.04, 0.02, 0.04],
    [0.72, 0.82, 1.30, 0.92, 1.20],
    [1.60, 1.80, 3.00, 2.10, 2.75],
], dtype=np.float64)


class BookmakerContaminationError(RuntimeError):
    """Raised if any sportsbook/market field enters Stages 0..4 Coach-First pipeline."""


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
    z = max(-12.0, min(12.0, float(x)))
    return 1.0 / (1.0 + math.exp(-z))


# ---------------------------------------------------------------------------
# BK-547: Strict Cryptographic Zero-Bookmaker Firewall (Stages 0..4)
# ---------------------------------------------------------------------------


def assert_zero_bookmaker_contamination_pre_stage5(payload: Any, path: str = "root") -> str:
    """
    BK-547: Recursively verifies that zero sportsbook spreads, totals, odds, or prop lines
    appear anywhere in the Coach-First input payload before Stage 5. Returns SHA-256 seal.
    """
    if isinstance(payload, Mapping):
        for k, v in payload.items():
            k_low = str(k).lower()
            for banned in FORBIDDEN_PRE_STAGE5_BOOK_KEYS:
                if banned in k_low:
                    raise BookmakerContaminationError(
                        f"COACH_FIRST_FIREWALL_VIOLATION at {path}.{k}: forbidden bookmaker key '{banned}'"
                    )
            assert_zero_bookmaker_contamination_pre_stage5(v, f"{path}.{k}")
    elif isinstance(payload, (list, tuple)):
        for idx, item in enumerate(payload):
            assert_zero_bookmaker_contamination_pre_stage5(item, f"{path}[{idx}]")
    canon = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    return hashlib.sha256(canon).hexdigest()


# ---------------------------------------------------------------------------
# Cached Causal Weeks 1-11 PBP + FTN + Snap-Counts + Player-Week Loader
# ---------------------------------------------------------------------------

_CAUSAL_PBP_FTN_CACHE: Dict[Tuple[str, int], Dict[str, Any]] = {}


def load_causal_2026_coach_and_roster_features(
    max_week: int,
    repo_root: Path = REPO_ROOT,
) -> Dict[str, Any]:
    """
    Loads strictly causal (`week <= max_week`) 2026 NFL offensive, defensive, FTN charting
    (preferring live Weeks 1-11 `data/nflverse/pbp/w11_w12_live/` without touching sacred
    `pbp_2026_w1_w10.parquet`), snap shares, QB posteriors, and player-week statistics.
    """
    mw = max(1, int(max_week))
    ck = (str(repo_root), mw)
    if ck in _CAUSAL_PBP_FTN_CACHE:
        return _CAUSAL_PBP_FTN_CACHE[ck]

    live_dir = repo_root / "data" / "nflverse" / "pbp" / "w11_w12_live"
    pbp_path = (live_dir / "play_by_play_2026.parquet") if (live_dir / "play_by_play_2026.parquet").is_file() else (repo_root / "data" / "nflverse" / "pbp_2026_w1_w10.parquet")
    ftn_path = (live_dir / "ftn_charting_2026.parquet") if (live_dir / "ftn_charting_2026.parquet").is_file() else (repo_root / "data" / "nflverse" / "ftn_charting_2026.parquet")
    spw_path = (live_dir / "stats_player_week_2026.parquet") if (live_dir / "stats_player_week_2026.parquet").is_file() else (repo_root / "data" / "nflverse" / "stats_player_week_2026.parquet")
    snap_path = live_dir / "snap_counts_2026.parquet"
    w11_path = repo_root / "data" / "nflverse" / "games_2026_w11_settled_nonmarket.parquet"

    con = duckdb.connect()

    off_rows = con.execute(
        f"""
        SELECT posteam,
               COUNT(DISTINCT game_id) AS gp,
               AVG(CASE WHEN pass = 1 THEN epa END) AS pass_epa,
               AVG(CASE WHEN rush = 1 THEN epa END) AS rush_epa,
               AVG(CASE WHEN pass = 1 OR rush = 1 THEN epa END) AS off_epa,
               AVG(CASE WHEN pass = 1 OR rush = 1 THEN success END) AS off_sr,
               AVG(CASE WHEN down IN (1, 2) AND wp BETWEEN 0.20 AND 0.80 AND (pass = 1 OR rush = 1) THEN pass END) AS early_neutral_pass_rate,
               AVG(CASE WHEN yardline_100 <= 20 AND (pass = 1 OR rush = 1) THEN pass END) AS rz_pass_rate,
               AVG(CASE WHEN pass_attempt = 1 AND sack = 0 THEN complete_pass END) AS comp_pct,
               AVG(CASE WHEN complete_pass = 1 THEN yards_gained END) AS yds_per_comp,
               AVG(CASE WHEN rush_attempt = 1 AND qb_scramble = 0 THEN yards_gained END) AS dsg_rush_ypc,
               AVG(CASE WHEN pass = 1 THEN sack END) AS sack_rate_allowed,
               AVG(CASE WHEN pass_attempt = 1 AND sack = 0 THEN interception END) AS int_rate,
               AVG(CASE WHEN pass_attempt = 1 AND air_yards IS NOT NULL AND air_yards <= 6 THEN 1.0 WHEN pass_attempt = 1 THEN 0.0 END) AS quick_pass_share,
               AVG(CASE WHEN pass_attempt = 1 AND air_yards IS NOT NULL AND air_yards >= 18 THEN 1.0 WHEN pass_attempt = 1 THEN 0.0 END) AS deep_pass_share,
               AVG(CASE WHEN pass_attempt = 1 AND air_yards IS NOT NULL THEN air_yards END) AS adot,
               SUM(CASE WHEN interception = 1 OR fumble_lost = 1 THEN 1 ELSE 0 END) AS to_lost,
               COUNT(CASE WHEN pass = 1 OR rush = 1 THEN 1 END) * 1.0 / GREATEST(1, COUNT(DISTINCT game_id)) AS plays_pg,
               SUM(CASE WHEN yardline_100 <= 20 AND touchdown = 1 THEN 1.0 ELSE 0.0 END) AS rz_tds,
               COUNT(DISTINCT CASE WHEN yardline_100 <= 20 THEN CONCAT(game_id, '_', CAST(fixed_drive AS VARCHAR)) END) AS rz_drives,
               AVG(CASE WHEN score_differential <= -7 AND qtr >= 3 AND (pass = 1 OR rush = 1) THEN pass END) AS trail_pass_rate,
               AVG(CASE WHEN score_differential >= 7 AND qtr >= 3 AND (pass = 1 OR rush = 1) THEN pass END) AS lead_pass_rate,
               AVG(CASE WHEN week >= GREATEST(1, {mw} - 3) AND (pass = 1 OR rush = 1) THEN epa END) AS l4_off_epa
        FROM read_parquet('{pbp_path.as_posix()}')
        WHERE season_type = 'REG' AND week <= {mw} AND posteam IS NOT NULL AND (pass = 1 OR rush = 1)
        GROUP BY 1
        """
    ).fetchall()

    def_rows = con.execute(
        f"""
        SELECT defteam,
               COUNT(DISTINCT game_id) AS gp,
               AVG(CASE WHEN pass = 1 THEN epa END) AS def_pass_epa,
               AVG(CASE WHEN rush = 1 THEN epa END) AS def_rush_epa,
               AVG(CASE WHEN pass = 1 OR rush = 1 THEN epa END) AS def_epa,
               AVG(CASE WHEN pass = 1 OR rush = 1 THEN success END) AS def_sr,
               AVG(CASE WHEN pass = 1 THEN sack END) AS def_sack_rate,
               AVG(CASE WHEN pass_attempt = 1 AND sack = 0 THEN complete_pass END) AS def_comp_allowed,
               AVG(CASE WHEN complete_pass = 1 THEN yards_gained END) AS def_ypc_allowed,
               AVG(CASE WHEN rush_attempt = 1 AND qb_scramble = 0 THEN yards_gained END) AS def_rush_ypc_allowed,
               SUM(CASE WHEN interception = 1 OR fumble_lost = 1 THEN 1 ELSE 0 END) AS takeaways,
               AVG(CASE WHEN down = 3 AND ydstogo >= 7 AND pass = 1 THEN CAST((sack = 1 OR interception = 1 OR complete_pass = 0) AS DOUBLE) END) AS third_long_stop_rate
        FROM read_parquet('{pbp_path.as_posix()}')
        WHERE season_type = 'REG' AND week <= {mw} AND defteam IS NOT NULL AND (pass = 1 OR rush = 1)
        GROUP BY 1
        """
    ).fetchall()

    off_map: Dict[str, Dict[str, float]] = {}
    for r in off_rows:
        tm = _norm_team(r[0])
        rz_dr = max(1.0, float(r[19] or 1.0))
        rz_td = float(r[18] or 0.0)
        en_pr = float(r[6] or 0.54)
        tr_pr = float(r[20]) if r[20] is not None else min(0.78, en_pr + 0.16)
        ld_pr = float(r[21]) if r[21] is not None else max(0.32, en_pr - 0.16)
        off_map[tm] = {
            "gp": float(r[1] or 1),
            "pass_epa": float(r[2] or 0.0),
            "rush_epa": float(r[3] or -0.06),
            "off_epa": float(r[4] or 0.0),
            "off_sr": float(r[5] or 0.44),
            "early_neutral_pass_rate": en_pr,
            "rz_pass_rate": float(r[7] or 0.52),
            "comp_pct": float(r[8] or 0.64),
            "yds_per_comp": float(r[9] or 11.14),
            "dsg_rush_ypc": float(r[10] or 4.09),
            "sack_rate_allowed": float(r[11] or 0.061),
            "int_rate": float(r[12] or 0.022),
            "quick_pass_share": float(r[13] or 0.48),
            "deep_pass_share": float(r[14] or 0.12),
            "adot": float(r[15] or 7.8),
            "to_lost_pg": float(r[16] or 0.0) / max(1.0, float(r[1] or 1.0)),
            "plays_pg": float(r[17] or 63.5),
            "rz_td_rate": min(0.82, rz_td / rz_dr),
            "trail_pass_shift": max(0.06, min(0.28, tr_pr - en_pr)),
            "lead_run_shift": max(0.06, min(0.28, en_pr - ld_pr)),
            "l4_off_epa": float(r[22] if r[22] is not None else (r[4] or 0.0)),
        }

    def_map: Dict[str, Dict[str, float]] = {}
    for r in def_rows:
        tm = _norm_team(r[0])
        def_map[tm] = {
            "gp": float(r[1] or 1),
            "def_pass_epa": float(r[2] or 0.0),
            "def_rush_epa": float(r[3] or -0.06),
            "def_epa": float(r[4] or 0.0),
            "def_sr": float(r[5] or 0.44),
            "def_sack_rate": float(r[6] or 0.061),
            "def_comp_allowed": float(r[7] or 0.64),
            "def_ypc_allowed": float(r[8] or 11.14),
            "def_rush_ypc_allowed": float(r[9] or 4.09),
            "takeaways_pg": float(r[10] or 0.0) / max(1.0, float(r[1] or 1.0)),
            "third_long_stop_rate": float(r[11] if r[11] is not None else 0.62),
        }

    ftn_off_map: Dict[str, Dict[str, float]] = {}
    ftn_def_map: Dict[str, Dict[str, float]] = {}
    if ftn_path.is_file():
        ftn_off_rows = con.execute(
            f"""
            SELECT p.posteam,
                   AVG(CASE WHEN f.is_motion THEN 1.0 ELSE 0.0 END) AS motion_rate,
                   AVG(CASE WHEN f.is_play_action AND p.pass = 1 THEN 1.0 WHEN p.pass = 1 THEN 0.0 END) AS pa_rate,
                   AVG(CASE WHEN f.is_screen_pass AND p.pass = 1 THEN 1.0 WHEN p.pass = 1 THEN 0.0 END) AS screen_rate,
                   AVG(CASE WHEN f.is_rpo THEN 1.0 ELSE 0.0 END) AS rpo_rate,
                   AVG(CASE WHEN f.is_no_huddle THEN 1.0 ELSE 0.0 END) AS no_huddle_rate,
                   AVG(CASE WHEN f.is_interception_worthy AND p.pass = 1 THEN 1.0 WHEN p.pass = 1 THEN 0.0 END) AS twp_rate,
                   AVG(CASE WHEN f.is_drop AND p.pass_attempt = 1 THEN 1.0 WHEN p.pass_attempt = 1 THEN 0.0 END) AS drop_rate,
                   AVG(CASE WHEN CAST(f.read_thrown AS VARCHAR) = '1' THEN 1.0
                            WHEN f.read_thrown IS NOT NULL THEN 0.0 END) AS first_read_share,
                   AVG(CASE WHEN f.is_qb_sneak THEN 1.0 ELSE 0.0 END) AS sneak_rate
            FROM read_parquet('{pbp_path.as_posix()}') p
            JOIN read_parquet('{ftn_path.as_posix()}') f
              ON p.game_id = f.nflverse_game_id AND p.play_id = f.nflverse_play_id
            WHERE p.season_type = 'REG' AND p.week <= {mw} AND p.posteam IS NOT NULL AND (p.pass = 1 OR p.rush = 1)
            GROUP BY 1
            """
        ).fetchall()
        for r in ftn_off_rows:
            tm = _norm_team(r[0])
            fr_sh = float(r[8] if r[8] is not None else 0.66)
            p1 = min(0.92, max(0.35, fr_sh))
            p2 = (1.0 - p1) * 0.72
            p3 = max(0.01, 1.0 - p1 - p2)
            ent_info = compute_qb_progression_target_entropy([p1 * 100.0, p2 * 100.0, p3 * 100.0], [p1 * 100.0, p2 * 100.0, p3 * 100.0])
            ftn_off_map[tm] = {
                "motion_rate": float(r[1] or 0.52),
                "pa_rate": float(r[2] or 0.24),
                "screen_rate": float(r[3] or 0.10),
                "rpo_rate": float(r[4] or 0.09),
                "no_huddle_rate": float(r[5] or 0.08),
                "twp_rate": float(r[6] or 0.028),
                "drop_rate": float(r[7] or 0.045),
                "first_read_share": p1,
                "sneak_rate": float(r[9] or 0.012),
                "progression_entropy_bits": float(ent_info.get("read_progression_entropy_bits", ent_info.get("target_entropy_bits", 0.68))),
            }

        ftn_def_rows = con.execute(
            f"""
            SELECT p.defteam,
                   AVG(CASE WHEN f.n_defense_box <= 5 THEN 1.0 ELSE 0.0 END) AS dime_light_box_rate,
                   AVG(CASE WHEN f.n_defense_box = 6 THEN 1.0 ELSE 0.0 END) AS nickel_box_rate,
                   AVG(CASE WHEN f.n_defense_box >= 7 THEN 1.0 ELSE 0.0 END) AS heavy_box_rate,
                   AVG(CASE WHEN f.n_blitzers >= 1 AND p.pass = 1 THEN 1.0 WHEN p.pass = 1 THEN 0.0 END) AS blitz_rate,
                   AVG(CASE WHEN f.n_pass_rushers >= 5 AND p.pass = 1 THEN 1.0 WHEN p.pass = 1 THEN 0.0 END) AS rush5_rate
            FROM read_parquet('{pbp_path.as_posix()}') p
            JOIN read_parquet('{ftn_path.as_posix()}') f
              ON p.game_id = f.nflverse_game_id AND p.play_id = f.nflverse_play_id
            WHERE p.season_type = 'REG' AND p.week <= {mw} AND p.defteam IS NOT NULL AND (p.pass = 1 OR p.rush = 1)
            GROUP BY 1
            """
        ).fetchall()
        for r in ftn_def_rows:
            tm = _norm_team(r[0])
            ftn_def_map[tm] = {
                "dime_light_box_rate": float(r[1] or 0.18),
                "nickel_box_rate": float(r[2] or 0.46),
                "heavy_box_rate": float(r[3] or 0.36),
                "blitz_rate": float(r[4] or 0.26),
                "rush5_rate": float(r[5] or 0.22),
            }

    qb_rows = con.execute(
        f"""
        SELECT passer_player_name, posteam,
               COUNT(*) AS n_db,
               AVG(epa) AS mean_epa,
               STDDEV(epa) AS sd_epa,
               MAX(week) AS last_wk
        FROM read_parquet('{pbp_path.as_posix()}')
        WHERE season_type = 'REG' AND week <= {mw} AND qb_dropback = 1 AND passer_player_name IS NOT NULL AND epa IS NOT NULL
        GROUP BY 1, 2
        ORDER BY 2, 6 DESC, 3 DESC
        """
    ).fetchall()
    qb_post_map: Dict[Tuple[str, str], Dict[str, float]] = {}
    causal_primary_qb_map: Dict[str, str] = {}
    for r in qb_rows:
        tm_q = _norm_team(r[1])
        qb_ab_q = str(r[0])
        if tm_q not in causal_primary_qb_map and int(r[2] or 0) >= 8:
            causal_primary_qb_map[tm_q] = qb_ab_q
        qb_post_map[(tm_q, qb_ab_q)] = compute_bayesian_qb_posterior(
            sample_mean_epa=float(r[3] or 0.0),
            sample_sd_epa=float(r[4] or 1.30),
            n_dropbacks=int(r[2] or 0),
        )

    # Load PBP non-kneel QB rushing rates (`qb_scramble` + designed QB runs, excluding kneeldowns)
    qb_rush_rows = con.execute(
        f"""
        SELECT rusher_player_name, posteam,
               COUNT(*) AS non_kneel_rushes,
               AVG(yards_gained) AS non_kneel_ypc
        FROM read_parquet('{pbp_path.as_posix()}')
        WHERE season_type = 'REG' AND week <= {mw}
          AND rush_attempt = 1 AND COALESCE(qb_kneel, 0) = 0
          AND rusher_player_name IS NOT NULL
        GROUP BY 1, 2
        """
    ).fetchall()
    qb_pbp_rush_map: Dict[Tuple[str, str], Dict[str, float]] = {}
    for r in qb_rush_rows:
        qb_pbp_rush_map[(_norm_team(r[1]), str(r[0]))] = {
            "non_kneel_rushes": float(r[2] or 0.0),
            "non_kneel_ypc": float(r[3] or 4.2),
        }

    # Load EWMA snap shares (decay=0.65) & total snap game-equivalents (`week <= mw`)
    snap_share_map: Dict[Tuple[str, str], float] = {}
    snap_game_eq_map: Dict[Tuple[str, str], float] = {}
    if snap_path.is_file():
        s_rows = con.execute(
            f"""
            SELECT team, player, week,
                   GREATEST(COALESCE(offense_pct, 0.0), COALESCE(defense_pct, 0.0)) AS snap_pct
            FROM read_parquet('{snap_path.as_posix()}')
            WHERE game_type = 'REG' AND week <= {mw} AND player IS NOT NULL
            ORDER BY team, player, week
            """
        ).fetchall()
        snap_grouped: Dict[Tuple[str, str], List[Tuple[int, float]]] = {}
        for r in s_rows:
            k_sn = (_norm_team(r[0]), str(r[1]).strip().lower())
            snap_grouped.setdefault(k_sn, []).append((int(r[2] or 1), float(r[3] or 0.0)))
        for k_sn, w_vals in snap_grouped.items():
            snap_share_map[k_sn] = _ewma_weighted_mean(w_vals, decay=0.65)
            snap_game_eq_map[k_sn] = float(sum(v for _, v in w_vals))

    player_logs: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    player_logs_by_name: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    if spw_path.is_file():
        p_rows = con.execute(
            f"""
            SELECT player_display_name, team, position, week,
                   completions, attempts, passing_yards, passing_tds, passing_interceptions,
                   sacks_suffered, carries, rushing_yards, rushing_tds,
                   receptions, targets, receiving_yards, receiving_tds, receiving_air_yards,
                   def_tackles_solo, def_tackle_assists, def_sacks,
                   fg_made, fg_att, pat_made
            FROM read_parquet('{spw_path.as_posix()}')
            WHERE season_type = 'REG' AND week <= {mw} AND player_display_name IS NOT NULL
            ORDER BY player_display_name, week
            """
        ).fetchall()
        for r in p_rows:
            rec_entry = {
                "name": str(r[0]),
                "team": _norm_team(r[1]),
                "position": str(r[2] or "WR").upper(),
                "week": int(r[3] or 1),
                "completions": float(r[4] or 0.0),
                "attempts": float(r[5] or 0.0),
                "passing_yards": float(r[6] or 0.0),
                "passing_tds": float(r[7] or 0.0),
                "passing_interceptions": float(r[8] or 0.0),
                "sacks_suffered": float(r[9] or 0.0),
                "carries": float(r[10] or 0.0),
                "rushing_yards": float(r[11] or 0.0),
                "rushing_tds": float(r[12] or 0.0),
                "receptions": float(r[13] or 0.0),
                "targets": float(r[14] or 0.0),
                "receiving_yards": float(r[15] or 0.0),
                "receiving_tds": float(r[16] or 0.0),
                "receiving_air_yards": float(r[17] or 0.0),
                "def_tackles_solo": float(r[18] or 0.0),
                "def_tackle_assists": float(r[19] or 0.0),
                "def_sacks": float(r[20] or 0.0),
                "fg_made": float(r[21] or 0.0),
                "fg_att": float(r[22] or 0.0),
                "pat_made": float(r[23] or 0.0),
            }
            player_logs[f"{_norm_team(r[1])}::{r[0]}"].append(rec_entry)
            player_logs_by_name[str(r[0])].append(rec_entry)

    w11_games: List[Dict[str, Any]] = []
    if mw >= 11 and w11_path.is_file():
        g_rows = con.execute(
            f"""
            SELECT away_team, home_team, away_score, home_score, overtime, away_rest, home_rest
            FROM read_parquet('{w11_path.as_posix()}')
            WHERE week = 11 AND away_score IS NOT NULL AND home_score IS NOT NULL
            """
        ).fetchall()
        for r in g_rows:
            w11_games.append({
                "away_team": _norm_team(r[0]),
                "home_team": _norm_team(r[1]),
                "away_score": float(r[2]),
                "home_score": float(r[3]),
                "overtime": bool(r[4]),
            })

    res = {
        "max_week": mw,
        "pbp_source": pbp_path.name,
        "ftn_source": str(ftn_path.relative_to(repo_root)),
        "off_map": off_map,
        "def_map": def_map,
        "ftn_off_map": ftn_off_map,
        "ftn_def_map": ftn_def_map,
        "qb_post_map": qb_post_map,
        "causal_primary_qb_map": causal_primary_qb_map,
        "qb_pbp_rush_map": qb_pbp_rush_map,
        "snap_share_map": snap_share_map,
        "snap_game_eq_map": snap_game_eq_map,
        "player_logs": dict(player_logs),
        "player_logs_by_name": dict(player_logs_by_name),
        "w11_games": w11_games,
    }
    _CAUSAL_PBP_FTN_CACHE[ck] = res
    return res


_WAVE_AH_KO_CACHE: Dict[str, Any] = {}


def _abbr_qb_name(full_name: str) -> str:
    parts = [p for p in str(full_name or "").strip().split() if p.upper() not in {"JR.", "SR.", "II", "III", "IV"}]
    if len(parts) >= 2:
        return f"{parts[0][0]}.{parts[-1]}"
    return str(full_name or "")


def _load_stage0_trades_and_ir_ramp(
    week: int,
    repo_root: Path = REPO_ROOT,
) -> Tuple[Dict[str, Dict[str, Any]], Dict[str, float], Dict[str, float]]:
    """Loads verified mid-season trades, IR return ramp factors, & effective snap overrides (`0` market columns)."""
    trades_by_name: Dict[str, Dict[str, Any]] = {}
    ir_ramp_by_name: Dict[str, float] = {}
    role_snap_override: Dict[str, float] = {}
    if int(week) < 10:
        return trades_by_name, ir_ramp_by_name, role_snap_override
    s0_path = repo_root / "data" / "nflverse" / f"stage0_truth_s2026_w{int(week)}.json"
    if not s0_path.is_file():
        s0_path = repo_root / "data" / "nflverse" / "stage0_truth_s2026_w12.json"
    if s0_path.is_file():
        try:
            s0 = json.loads(s0_path.read_text(encoding="utf-8"))
            for tp in s0.get("traded_players", []):
                if isinstance(tp, Mapping) and tp.get("name") and tp.get("to"):
                    trades_by_name[str(tp["name"]).strip()] = {
                        "from": _display_team(str(tp.get("from", ""))),
                        "to": _display_team(str(tp["to"])),
                        "position": str(tp.get("position", "WR")).upper(),
                        "weeks_with_team": int(tp.get("weeks_with_new_team_w12", tp.get("weeks_with_team", 3))),
                        "bk519_mult": float(tp["bk519_acclimation_multiplier"]) if tp.get("bk519_acclimation_multiplier") is not None else None,
                    }
            raw_ir = s0.get("return_from_ir", {})
            if isinstance(raw_ir, Mapping):
                for k_ir, v_ir in raw_ir.items():
                    if isinstance(v_ir, Mapping):
                        ir_ramp_by_name[str(v_ir.get("name", k_ir)).strip()] = float(v_ir.get("ramp_factor", 0.80))
            elif isinstance(raw_ir, list):
                for irp in raw_ir:
                    if isinstance(irp, Mapping) and irp.get("name"):
                        ir_ramp_by_name[str(irp["name"]).strip()] = float(irp.get("ramp_factor", 0.80))
            raw_rs = s0.get("effective_role_snap_share", {})
            if isinstance(raw_rs, Mapping):
                for k_rs, v_rs in raw_rs.items():
                    try:
                        role_snap_override[str(k_rs).strip()] = float(v_rs)
                    except (TypeError, ValueError):
                        pass
        except Exception:
            pass
    return trades_by_name, ir_ramp_by_name, role_snap_override


# ---------------------------------------------------------------------------
# BK-548..BK-551: Holistic Coach, Coordinator, Psychology, Nutrition & Physics Compiler
# ---------------------------------------------------------------------------


def _load_live_multifeed_or_snapshot_weather(
    away_team: str,
    home_team: str,
    week: int,
    repo_root: Path = REPO_ROOT,
) -> Optional[Dict[str, Any]]:
    aw_d = _display_team(away_team)
    hm_d = _display_team(home_team)
    candidates: List[Dict[str, Any]] = []

    if int(week) == 12:
        mf_path = repo_root / "data" / "engine" / "week12_live_multifeed_context_2026_11_25.json"
        if mf_path.is_file():
            try:
                raw = json.loads(mf_path.read_text(encoding="utf-8"))
                for g in raw.get("week12_games") or []:
                    if _display_team(str(g.get("away_team", ""))) == aw_d and _display_team(str(g.get("home_team", ""))) == hm_d:
                        wx = dict(g.get("weather") or {})
                        ko_utc = str(g.get("kickoff_utc") or "")
                        as_of = str(wx.get("as_of_utc") or raw.get("as_of_utc") or "")
                        if as_of and ko_utc and as_of > ko_utc:
                            continue
                        ko_hr = 18.0
                        if "T" in ko_utc:
                            t_part = ko_utc.split("T", 1)[1].rstrip("Z")
                            parts = t_part.split(":")
                            if len(parts) >= 2:
                                ko_hr = float(parts[0]) + float(parts[1]) / 60.0
                        candidates.append({
                            "stadium": str(g.get("stadium") or ""),
                            "kickoff_utc": ko_utc,
                            "kickoff_hour_utc": round(ko_hr, 3),
                            "as_of_utc": as_of,
                            "is_indoor": bool(wx.get("is_indoor", False)),
                            "roof_posture": str(wx.get("roof_posture") or ("dome" if wx.get("is_indoor") else "outdoors")),
                            "temp_f": float(wx["temp_f"]) if wx.get("temp_f") is not None else 70.0,
                            "humidity_pct": float(wx.get("rel_humidity_pct", 45.0)),
                            "wind_mph": float(wx.get("wind_mph", 0.0)),
                            "wind_gust_mph": float(wx.get("wind_gust_mph", 0.0)),
                            "precip_prob_pct": float(wx.get("precip_prob_pct", 0.0)),
                            "surface_pressure_hpa": float(wx.get("surface_pressure_hpa", 1013.25)),
                            "crew_dpi_per_game": float((g.get("referee") or {}).get("dpi_per_game", 1.14)),
                            "source": str(wx.get("source") or "week12_live_multifeed"),
                        })
                        break
            except Exception:
                pass

    snap_path = repo_root / "data" / "live" / "current_nfl_context_snapshot.json"
    if snap_path.is_file():
        try:
            snap = json.loads(snap_path.read_text(encoding="utf-8"))
            sb = snap.get("scoreboard") or {}
            snap_wk = sb.get("week")
            if snap_wk is None or int(snap_wk) == int(week):
                as_of = str(snap.get("generated_at_utc") or "")
                for g in sb.get("games") or []:
                    if _display_team(str(g.get("away_team", ""))) == aw_d and _display_team(str(g.get("home_team", ""))) == hm_d:
                        wx = dict(g.get("weather") or {})
                        ko_utc = str(g.get("kickoff_utc") or "")
                        if as_of and ko_utc and as_of > ko_utc:
                            continue
                        ko_hr = 18.0
                        if "T" in ko_utc:
                            t_part = ko_utc.split("T", 1)[1].rstrip("Z")
                            parts = t_part.split(":")
                            if len(parts) >= 2:
                                ko_hr = float(parts[0]) + float(parts[1]) / 60.0
                        ref_d = dict(g.get("referee") or {})
                        pen_pg = float(ref_d.get("crew_penalties_per_game") or 12.0)
                        dpi_pg = float(np.clip(1.14 * (pen_pg / 12.0), 0.75, 1.85))
                        candidates.append({
                            "stadium": str(g.get("venue") or ""),
                            "kickoff_utc": ko_utc,
                            "kickoff_hour_utc": round(ko_hr, 3),
                            "as_of_utc": as_of,
                            "is_indoor": bool(g.get("indoor", False)),
                            "roof_posture": str(g.get("roof") or ("dome" if g.get("indoor") else "outdoors")),
                            "temp_f": float(wx["temp_f"]) if wx.get("temp_f") is not None else 70.0,
                            "humidity_pct": float(wx.get("rel_humidity_pct", 45.0)),
                            "wind_mph": float(wx.get("wind_mph", 0.0)),
                            "wind_gust_mph": float(wx.get("wind_gust_mph", wx.get("wind_mph", 0.0))),
                            "precip_prob_pct": float(wx.get("precip_in", 0.0)) * 100.0,
                            "surface_pressure_hpa": float(wx.get("surface_pressure_hpa", 1013.25)),
                            "crew_dpi_per_game": round(dpi_pg, 3),
                            "source": str(g.get("weather_source") or "current_nfl_context_snapshot"),
                        })
                        break
        except Exception:
            pass

    if not candidates:
        return None
    candidates.sort(key=lambda c: str(c.get("as_of_utc") or ""), reverse=True)
    return candidates[0]


_load_week12_live_multifeed_weather = _load_live_multifeed_or_snapshot_weather

_NOV28_COACH_AND_ANALYTICS_CACHE: Dict[Tuple[str, int], Dict[str, Any]] = {}


def _abbr_player_token(full_name: str) -> Tuple[str, str, str]:
    """Return ('f.last', 'fi.last_2char', 'last') lowercase keys for CSV matching."""
    clean = str(full_name or "").strip()
    parts = [p for p in clean.split() if p.upper().rstrip(".") not in {"JR", "SR", "II", "III", "IV", "V"}]
    if len(parts) >= 2:
        first_p = parts[0].rstrip(".")
        last_p = " ".join(parts[1:]).lower()
        return f"{first_p[:1].lower()}.{last_p}", f"{first_p[:2].lower()}.{last_p}", parts[-1].lower()
    low = clean.lower()
    return low, low, low


def _load_nov28_morning_analytics_and_coaching_tables(
    season: int = 2026,
    repo_root: Path = REPO_ROOT,
) -> Dict[str, Any]:
    """Load real coaching tendencies (`tau_hat`, `script_elasticity`, `dc_pressure`,
    `pressure_answer`, `redzone`) + Nov 28 morning analytics CSVs (`0` bookmaker columns)."""
    ck = (str(repo_root), int(season))
    if ck in _NOV28_COACH_AND_ANALYTICS_CACHE:
        return _NOV28_COACH_AND_ANALYTICS_CACHE[ck]

    tau_by_team: Dict[str, float] = {}
    tau_paths = [
        repo_root / "data" / "coaching" / "tau_hat.csv",
        repo_root / "intelligence" / "coaching" / "data" / "tau_hat.csv",
    ]
    tau_csv = next((p for p in tau_paths if p.is_file()), None)
    if tau_csv is not None:
        try:
            with tau_csv.open("r", encoding="utf-8", errors="ignore") as fh:
                rows = list(csv.DictReader(fh))
            by_tm_s: Dict[Tuple[str, int], List[Tuple[float, float]]] = defaultdict(list)
            for r in rows:
                if str(r.get("region") or "").strip().lower() != "opp":
                    continue
                tm_r = _norm_team(str(r.get("team") or ""))
                try:
                    s_r = int(float(r.get("season") or 0))
                    val = float(r.get("tau_hat_served") or r.get("tau_hat") or 0.45)
                    n_w = max(1.0, float(r.get("n") or 1.0))
                except (TypeError, ValueError):
                    continue
                wpb = str(r.get("wp_bin") or "")
                bin_mult = 2.0 if wpb in {"20-40", "40-60", "60-80"} else 0.75
                by_tm_s[(tm_r, s_r)].append((val, n_w * bin_mult))
            for tm_code in {t for t, _ in by_tm_s}:
                pts = by_tm_s.get((tm_code, int(season))) or by_tm_s.get((tm_code, int(season) - 1)) or []
                if pts:
                    w_tot = sum(w for _, w in pts)
                    tau_by_team[tm_code] = round(sum(v * w for v, w in pts) / max(1e-6, w_tot), 4)
        except Exception:
            pass

    elast_by_team: Dict[str, float] = {}
    dc_press_by_team: Dict[str, float] = {}
    press_ans_by_team: Dict[str, float] = {}
    rz_proe_by_team: Dict[str, float] = {}
    coach_modules_loaded: List[str] = []
    try:
        from intelligence.coaching import coach_risk, dc_pressure, pressure_answer, redzone, script_elasticity

        _ = coach_risk.TAU_GRID
        coach_modules_loaded = ["coach_risk", "script_elasticity", "dc_pressure", "pressure_answer", "redzone"]
        all_32 = (
            "ARI", "ATL", "BAL", "BUF", "CAR", "CHI", "CIN", "CLE", "DAL", "DEN", "DET", "GB",
            "HOU", "IND", "JAX", "KC", "LA", "LAC", "LV", "MIA", "MIN", "NE", "NO", "NYG",
            "NYJ", "PHI", "PIT", "SEA", "SF", "TB", "TEN", "WAS",
        )
        for tm_c in all_32:
            el = script_elasticity.get_elasticity(int(season), tm_c) or script_elasticity.get_elasticity(int(season) - 1, tm_c)
            if el and el.get("beta_script") is not None and math.isfinite(float(el["beta_script"])):
                elast_by_team[_norm_team(tm_c)] = float(el["beta_script"])
            dp_rows = dc_pressure.team_pressure_profile(int(season), tm_c) or dc_pressure.team_pressure_profile(int(season) - 1, tm_c)
            if dp_rows:
                p_vals = [
                    (float(r["pressure_proxy"]), float(r.get("n_dropbacks") or 0.0))
                    for r in dp_rows
                    if r.get("pressure_proxy") is not None
                    and math.isfinite(float(r["pressure_proxy"]))
                    and float(r.get("n_dropbacks") or 0.0) > 0.0
                ]
                if p_vals:
                    dc_press_by_team[_norm_team(tm_c)] = sum(v * w for v, w in p_vals) / sum(w for _, w in p_vals)
            pa_prof = pressure_answer.pressure_answer_profile(int(season), tm_c)
            if pa_prof.get("mean_answer_delta") is None or not math.isfinite(float(pa_prof["mean_answer_delta"])):
                pa_prof = pressure_answer.pressure_answer_profile(int(season) - 1, tm_c)
            if pa_prof.get("mean_answer_delta") is not None and math.isfinite(float(pa_prof["mean_answer_delta"])):
                press_ans_by_team[_norm_team(tm_c)] = float(pa_prof["mean_answer_delta"])
            rz_m = redzone.get_rz_mix(int(season), tm_c) or redzone.get_rz_mix(int(season) - 1, tm_c)
            if rz_m and rz_m.get("rz_proe") is not None and math.isfinite(float(rz_m["rz_proe"])):
                rz_proe_by_team[_norm_team(tm_c)] = float(rz_m["rz_proe"])
    except ImportError:
        coach_modules_loaded = []

    nov28_dir = repo_root / "docs" / "research" / "2026-11-28" / "full-tables"
    yac_by_abbr: Dict[str, float] = {}
    rec3d_by_abbr: Dict[str, float] = {}
    qb_epa_by_abbr: Dict[str, float] = {}
    qb_agg_by_last: Dict[str, float] = {}
    qb_rtg_by_last: Dict[str, float] = {}
    nov28_files_loaded: List[str] = []

    def _read_nov28_csv(fname: str) -> List[Dict[str, str]]:
        fp = nov28_dir / fname
        if not fp.is_file():
            return []
        try:
            with fp.open("r", encoding="utf-8", errors="ignore") as fh:
                data_rows = list(csv.DictReader(fh))
            if data_rows:
                nov28_files_loaded.append(fname)
            return data_rows
        except Exception:
            return []

    for r in _read_nov28_csv("sfdata9ers-yac-per-reception-2126457289984930204.csv"):
        k = str(r.get("player") or "").strip().lower()
        if k and r.get("yac_per_reception") is not None:
            try:
                yac_by_abbr[k] = float(r["yac_per_reception"])
            except ValueError:
                pass

    for r in _read_nov28_csv("sfdata9ers-receiver-success-3rd-down-2126432879005573282.csv"):
        k = str(r.get("player") or "").strip().lower()
        if k and r.get("success_rate_pct") is not None:
            try:
                rec3d_by_abbr[k] = float(r["success_rate_pct"])
            except ValueError:
                pass

    for r in _read_nov28_csv("sfdata9ers-total-qb-epa-2126403938106929288.csv"):
        k = str(r.get("qb") or "").strip().lower()
        if k and k not in qb_epa_by_abbr and r.get("total_dropback_epa") is not None:
            try:
                qb_epa_by_abbr[k] = float(r["total_dropback_epa"])
            except ValueError:
                pass

    for r in _read_nov28_csv("gridironinfo-aggressiveness-2126685843486044559.csv"):
        k = str(r.get("qb") or "").strip().lower()
        if k and k not in qb_agg_by_last and r.get("aggressiveness_pct") is not None:
            try:
                qb_agg_by_last[k] = float(r["aggressiveness_pct"])
            except ValueError:
                pass

    for r in _read_nov28_csv("gridironinfo-passer-rating-2126688366959681611.csv"):
        k = str(r.get("qb") or "").strip().lower()
        if k and k not in qb_rtg_by_last and r.get("passer_rating") is not None:
            try:
                qb_rtg_by_last[k] = float(r["passer_rating"])
            except ValueError:
                pass

    bundle = {
        "tau_by_team": tau_by_team,
        "elast_by_team": elast_by_team,
        "dc_press_by_team": dc_press_by_team,
        "press_ans_by_team": press_ans_by_team,
        "rz_proe_by_team": rz_proe_by_team,
        "coach_modules_loaded": coach_modules_loaded,
        "yac_by_abbr": yac_by_abbr,
        "rec3d_by_abbr": rec3d_by_abbr,
        "qb_epa_by_abbr": qb_epa_by_abbr,
        "qb_agg_by_last": qb_agg_by_last,
        "qb_rtg_by_last": qb_rtg_by_last,
        "nov28_files_loaded": nov28_files_loaded,
    }
    _NOV28_COACH_AND_ANALYTICS_CACHE[ck] = bundle
    return bundle


def _finite_float_or_none(val: Any) -> Optional[float]:
    if isinstance(val, bool) or val is None:
        return None
    if isinstance(val, (int, float)):
        fv = float(val)
        return fv if math.isfinite(fv) else None
    txt = str(val).strip()
    if not txt:
        return None
    try:
        fv = float(txt)
    except ValueError:
        return None
    return fv if math.isfinite(fv) else None


def _extract_team_jev_state_profile(
    jev_state_tensor: Mapping[str, Any] | None,
    *,
    tm_disp: str,
    tm_norm: str,
    side_key: str,
) -> Dict[str, Any]:
    """Parse both `by_team` and `by_state` (pipe-delimited `{off}|{db}|{fz}|{ss}` from
    `gse_coach_mind_simulator.py` AND nested `{team: {leading_7plus, neutral_within_6, trailing_7plus}}`
    dicts) into load-bearing neutral/trailing/leading pass & pressure disruption tilts."""
    empty_res: Dict[str, Any] = {
        "has_any": False,
        "has_by_team": False,
        "has_by_state": False,
        "has_trail_state": False,
        "has_neutral_state": False,
        "has_lead_state": False,
        "by_state_entries_matched": 0,
        "pass_prob": 0.54,
        "neutral_pass_prob": 0.54,
        "trail_pass_prob": 0.64,
        "lead_pass_prob": 0.46,
        "pressure_disruption_noul": 0.32,
        "neutral_pressure_noul": 0.32,
        "trail_pressure_noul": 0.32,
        "lead_pressure_noul": 0.32,
        "pass_tilt_applied": 0.0,
        "trail_tilt_applied": 0.0,
        "lead_tilt_applied": 0.0,
        "sack_tilt_applied": 0.0,
    }
    if not isinstance(jev_state_tensor, Mapping) or not jev_state_tensor:
        return empty_res

    tm_tokens = {tm_disp.strip().upper(), tm_norm.strip().upper(), side_key.strip().upper()}
    trail_pp_w: List[Tuple[float, float]] = []
    neut_pp_w: List[Tuple[float, float]] = []
    lead_pp_w: List[Tuple[float, float]] = []
    all_st_pp_w: List[Tuple[float, float]] = []
    trail_pr_w: List[Tuple[float, float]] = []
    neut_pr_w: List[Tuple[float, float]] = []
    lead_pr_w: List[Tuple[float, float]] = []
    all_st_pr_w: List[Tuple[float, float]] = []
    n_state_matched = 0

    def _ingest_state_entry(st_label: str, entry: Any) -> None:
        nonlocal n_state_matched
        lbl = st_label.strip().lower()
        pp_val: Optional[float] = None
        pr_val: Optional[float] = None
        w = 1.0
        if isinstance(entry, Mapping):
            w_raw = _finite_float_or_none(entry.get("count"))
            if w_raw is not None and w_raw > 0.0:
                w = float(w_raw)
            pp_val = _finite_float_or_none(
                entry.get("script_conditioned_pass_prob", entry.get("pass_prob"))
            )
            pr_val = _finite_float_or_none(
                entry.get("pressure_disruption_noul", entry.get("pressure_noul"))
            )
        else:
            pp_val = _finite_float_or_none(entry)

        if pp_val is None and pr_val is None:
            return
        n_state_matched += 1
        if pp_val is not None:
            all_st_pp_w.append((pp_val, w))
            if "trail" in lbl:
                trail_pp_w.append((pp_val, w))
            elif "lead" in lbl:
                lead_pp_w.append((pp_val, w))
            else:
                neut_pp_w.append((pp_val, w))
        if pr_val is not None:
            all_st_pr_w.append((pr_val, w))
            if "trail" in lbl:
                trail_pr_w.append((pr_val, w))
            elif "lead" in lbl:
                lead_pr_w.append((pr_val, w))
            else:
                neut_pr_w.append((pr_val, w))

    spt = jev_state_tensor.get("by_state")
    if not isinstance(spt, Mapping):
        spt = jev_state_tensor.get("state_policy_table")
    if isinstance(spt, Mapping) and spt:
        # Format B: nested `{team: {"leading_7plus": ..., "neutral_within_6": ..., "trailing_7plus": ...}}`
        for tk_cand in (tm_disp, tm_norm, side_key, tm_disp.upper(), tm_norm.upper(), side_key.upper()):
            sub_tm_map = spt.get(tk_cand)
            if isinstance(sub_tm_map, Mapping):
                for st_k, st_v in sub_tm_map.items():
                    _ingest_state_entry(str(st_k), st_v)
                break
        # Format A: pipe-delimited `"{off}|{db}|{fz}|{ss}"` or `"{off}::...::{ss}"`
        for k_st, v_st in spt.items():
            k_str = str(k_st)
            if "|" not in k_str and "::" not in k_str:
                continue
            parts = k_str.replace("::", "|").split("|")
            if len(parts) >= 2 and parts[0].strip().upper() in tm_tokens:
                _ingest_state_entry(parts[-1], v_st)

    def _wmean(items: List[Tuple[float, float]], default: float) -> float:
        if not items:
            return default
        tot_w = sum(w for _, w in items)
        if tot_w <= 0.0:
            return default
        return sum(v * w for v, w in items) / tot_w

    by_tm = jev_state_tensor.get("by_team")
    tm_bt: Optional[Mapping[str, Any]] = None
    if isinstance(by_tm, Mapping) and by_tm:
        cand_bt = by_tm.get(tm_disp) or by_tm.get(tm_norm) or by_tm.get(side_key)
        if isinstance(cand_bt, Mapping) and cand_bt:
            tm_bt = cand_bt
    if tm_bt is None:
        cand_direct = jev_state_tensor.get(side_key) or jev_state_tensor.get(tm_disp) or jev_state_tensor.get(tm_norm)
        if isinstance(cand_direct, Mapping) and ("pass_prob" in cand_direct or "pressure_disruption_noul" in cand_direct):
            tm_bt = cand_direct
        elif "pass_prob" in jev_state_tensor or "pressure_disruption_noul" in jev_state_tensor:
            tm_bt = jev_state_tensor

    bt_pp = _finite_float_or_none(tm_bt.get("pass_prob", tm_bt.get("script_conditioned_pass_prob"))) if tm_bt else None
    bt_pr = _finite_float_or_none(tm_bt.get("pressure_disruption_noul", tm_bt.get("pressure_noul"))) if tm_bt else None

    has_by_team = bt_pp is not None or bt_pr is not None
    has_by_state = n_state_matched > 0
    has_trail = len(trail_pp_w) > 0
    has_neut = len(neut_pp_w) > 0
    has_lead = len(lead_pp_w) > 0

    if not has_by_team and not has_by_state:
        return empty_res

    if has_neut and bt_pp is not None:
        neut_pp = 0.55 * _wmean(neut_pp_w, 0.54) + 0.45 * bt_pp
    elif has_neut:
        neut_pp = _wmean(neut_pp_w, 0.54)
    elif bt_pp is not None:
        neut_pp = bt_pp
    else:
        neut_pp = 0.54

    overall_pp = bt_pp if bt_pp is not None else (neut_pp if has_neut else 0.54)
    trail_pp = _wmean(trail_pp_w, float(np.clip(overall_pp + 0.10, 0.38, 0.85))) if has_trail else 0.64
    lead_pp = _wmean(lead_pp_w, float(np.clip(overall_pp - 0.08, 0.28, 0.75))) if has_lead else 0.46

    overall_pr = bt_pr if bt_pr is not None else _wmean(all_st_pr_w, 0.32)
    neut_pr = _wmean(neut_pr_w, overall_pr)
    trail_pr = _wmean(trail_pr_w, overall_pr)
    lead_pr = _wmean(lead_pr_w, overall_pr)

    pass_tilt = float(np.clip(0.35 * (overall_pp - 0.54), -0.030, 0.030)) if (bt_pp is not None or has_neut) else 0.0
    trail_tilt = float(np.clip((trail_pp - 0.64) * 0.55, -0.18, 0.18)) if has_trail else 0.0
    lead_tilt = float(np.clip((lead_pp - 0.46) * 0.55, -0.18, 0.18)) if has_lead else 0.0
    sack_tilt = float(np.clip(0.050 * (overall_pr - 0.32), -0.012, 0.015))

    return {
        "has_any": True,
        "has_by_team": has_by_team,
        "has_by_state": has_by_state,
        "has_trail_state": has_trail,
        "has_neutral_state": has_neut,
        "has_lead_state": has_lead,
        "by_state_entries_matched": int(n_state_matched),
        "pass_prob": round(float(overall_pp), 4),
        "neutral_pass_prob": round(float(neut_pp), 4),
        "trail_pass_prob": round(float(trail_pp), 4),
        "lead_pass_prob": round(float(lead_pp), 4),
        "pressure_disruption_noul": round(float(overall_pr), 4),
        "neutral_pressure_noul": round(float(neut_pr), 4),
        "trail_pressure_noul": round(float(trail_pr), 4),
        "lead_pressure_noul": round(float(lead_pr), 4),
        "pass_tilt_applied": round(pass_tilt, 5),
        "trail_tilt_applied": round(trail_tilt, 5),
        "lead_tilt_applied": round(lead_tilt, 5),
        "sack_tilt_applied": round(sack_tilt, 5),
    }


def _extract_team_coach_mind_profile(
    coach_mind_upstream_priors: Mapping[str, Any] | None,
    *,
    side_key: str,
    opp_side_key: str,
    tm_disp: str,
    tm_norm: str,
    opp_disp: str,
    opp_norm: str,
    is_home: bool,
) -> Dict[str, Any]:
    """Extract Stage 1A coaching-mind tendencies (`tau_hat`, `script_elasticity`,
    `dc_pressure`, `pressure_answer`, `rz_td_delta`, `proe`, `q41_scripted_epa_delta`)
    from flat `{away,home}_*` or nested `{away: {...}, home: {...}}` dicts."""
    res: Dict[str, Any] = {
        "has_any": False,
        "tau_hat": None,
        "tau_hat_delta": 0.0,
        "script_elasticity": None,
        "own_dc_pressure": None,
        "opp_dc_pressure": None,
        "pressure_answer": None,
        "rz_td_delta": 0.0,
        "proe_tilt": 0.0,
        "proe_delta": 0.0,
        "scripted_epa_tilt": 0.0,
        "pace_sec_delta": 0.0,
        "opp_def_blitz_delta": 0.0,
    }
    if not isinstance(coach_mind_upstream_priors, Mapping) or not coach_mind_upstream_priors:
        return res

    res["has_any"] = True
    sub_own = (
        coach_mind_upstream_priors.get(side_key)
        or coach_mind_upstream_priors.get(tm_disp)
        or coach_mind_upstream_priors.get(tm_norm)
    )
    sub_opp = (
        coach_mind_upstream_priors.get(opp_side_key)
        or coach_mind_upstream_priors.get(opp_disp)
        or coach_mind_upstream_priors.get(opp_norm)
    )
    own_m = sub_own if isinstance(sub_own, Mapping) else {}
    opp_m = sub_opp if isinstance(sub_opp, Mapping) else {}

    tau_v = _finite_float_or_none(
        coach_mind_upstream_priors.get(f"{side_key}_tau_hat", own_m.get("tau_hat"))
    )
    tau_d = _finite_float_or_none(
        coach_mind_upstream_priors.get(
            f"{side_key}_tau_hat_delta",
            own_m.get("fourth_down_aggression_delta", own_m.get("tau_hat_delta")),
        )
    )
    el_v = _finite_float_or_none(
        coach_mind_upstream_priors.get(f"{side_key}_script_elasticity", own_m.get("script_elasticity"))
    )
    own_dc_v = _finite_float_or_none(
        coach_mind_upstream_priors.get(f"{side_key}_dc_pressure", own_m.get("dc_pressure"))
    )
    opp_dc_v = _finite_float_or_none(
        coach_mind_upstream_priors.get(f"{opp_side_key}_dc_pressure", opp_m.get("dc_pressure"))
    )
    pa_v = _finite_float_or_none(
        coach_mind_upstream_priors.get(f"{side_key}_pressure_answer", own_m.get("pressure_answer"))
    )
    rz_v = _finite_float_or_none(
        coach_mind_upstream_priors.get(
            f"{side_key}_rz_td_delta",
            coach_mind_upstream_priors.get(
                f"{side_key}_redzone_td_prob_delta",
                own_m.get("rz_td_delta", own_m.get("redzone_td_prob_delta")),
            ),
        )
    )
    proe_v = _finite_float_or_none(
        coach_mind_upstream_priors.get(f"{side_key}_proe", own_m.get("proe"))
    )
    proe_d = _finite_float_or_none(
        own_m.get("proe_delta", own_m.get("pass_rate_delta"))
    )
    q41_v = _finite_float_or_none(
        coach_mind_upstream_priors.get(
            f"{side_key}_q41_scripted_epa_delta",
            own_m.get("scripted_epa_delta", own_m.get("epa_delta")),
        )
    )
    s1b_lo = _finite_float_or_none(coach_mind_upstream_priors.get("stage1b_blended_log_odds_delta")) or 0.0
    s1b_signed = s1b_lo if is_home else -s1b_lo
    pace_d = _finite_float_or_none(own_m.get("pace_sec_delta")) or 0.0
    blitz_d = _finite_float_or_none(opp_m.get("def_blitz_delta", opp_m.get("pressure_delta"))) or 0.0

    res["tau_hat"] = tau_v
    res["tau_hat_delta"] = float(np.clip(tau_d or 0.0, -0.25, 0.25))
    res["script_elasticity"] = el_v
    res["own_dc_pressure"] = own_dc_v
    res["opp_dc_pressure"] = opp_dc_v
    res["pressure_answer"] = pa_v
    res["rz_td_delta"] = float(np.clip(rz_v or 0.0, -0.14, 0.14))
    res["proe_tilt"] = float(np.clip(0.30 * (proe_v or 0.0), -0.030, 0.030))
    res["proe_delta"] = float(np.clip(proe_d or 0.0, -0.08, 0.08))
    res["scripted_epa_tilt"] = float(np.clip(0.25 * (q41_v or 0.0) + 0.015 * s1b_signed + (q41_v * 0.75 if own_m and ("scripted_epa_delta" in own_m or "epa_delta" in own_m) and q41_v is not None else 0.0), -0.025, 0.025))
    res["pace_sec_delta"] = float(np.clip(pace_d, -3.5, 3.5))
    res["opp_def_blitz_delta"] = float(np.clip(blitz_d, -0.20, 0.20))
    return res


_WOV2_CAL_CACHE: Dict[str, Any] = {}


def _load_wov2_calibration_bundle(repo_root: Path = REPO_ROOT) -> Dict[str, Any]:
    """Load Wave-1 Wiring Order V2 + Delivery 22/23 calibration artifacts (cached by repo_root)."""
    ck = repo_root.as_posix()
    cached = _WOV2_CAL_CACHE.get(ck)
    if cached is not None:
        return cached

    def _rj(rel: str) -> Dict[str, Any]:
        fp = repo_root / rel
        if not fp.is_file():
            return {}
        obj = json.loads(fp.read_text(encoding="utf-8"))
        return obj if isinstance(obj, dict) else {}

    lw = _rj("data/calibration/wiring_order_v2_learned_weights_2026_11_29.json")
    qbp = _rj("data/calibration/wiring_order_v2_qb_perturbation_and_ratings_2026_11_29.json")
    surv = _rj("data/calibration/wiring_order_v2_health_survival_2026_11_29.json")
    strm = _rj("data/calibration/wiring_order_v2_streaming_integrity_and_business_2026_11_29.json")
    tc = _rj("data/calibration/wiring_order_v2_treecomp_vaep_and_props_2026_11_29.json")
    pit = _rj("data/calibration/wiring_order_v2_diebold_pit_and_calibration_2026_11_29.json")
    nv_c = _rj("data/calibration/night_vault_canon_spc_doe_calibration_2026_11_29.json")
    ref_t = _rj("data/datasets/delivery22_2026_11_29/referee_crew_tendencies_2018_2026.json")

    ref_by_name: Dict[str, Dict[str, Any]] = {}
    for row in (ref_t.get("referee_crews") or []):
        if isinstance(row, Mapping) and row.get("referee"):
            ref_by_name[str(row["referee"]).strip().lower()] = dict(row)

    tc_by_player: Dict[str, Dict[str, Dict[str, Any]]] = {}
    item_b = ((tc.get("items_wired") or {}).get("Item_B_and_AC_treecomp_and_hurdle_forest") or {})
    for mkt_k, mkt_v in (item_b.get("hurdle_markets") or {}).items():
        if not isinstance(mkt_v, Mapping):
            continue
        for row in (mkt_v.get("week12_top_projections_with_comps") or []):
            if not isinstance(row, Mapping):
                continue
            p_nm = str(row.get("player_name") or row.get("player") or "").strip().lower()
            if not p_nm:
                continue
            comps = row.get("top_comps") or []
            w_sum = 0.0
            wy_sum = 0.0
            for c_r in comps:
                if isinstance(c_r, Mapping):
                    wv = float(c_r.get("weight", c_r.get("similarity_weight", 0.0)) or 0.0)
                    yv = float(c_r.get("realized_target", c_r.get("realized_value", 0.0)) or 0.0)
                    if wv > 0.0:
                        w_sum += wv
                        wy_sum += wv * yv
            comp_mean = (wy_sum / w_sum) if w_sum > 1e-9 else float(row.get("predicted_mean", 0.0) or 0.0)
            tc_by_player.setdefault(p_nm, {})[str(mkt_k)] = {
                "ess": float(row.get("ess", 25.0) or 25.0),
                "fragile_low_ess": bool(row.get("fragile_low_ess", False)),
                "comp_realized_mean": float(comp_mean),
            }

    bundle = {
        "lw": lw,
        "qbp": qbp,
        "surv": surv,
        "strm": strm,
        "tc": tc,
        "tc_c_hat": float(((item_b.get("playing_time_empirical_shrinkage") or {}).get("c_hat", 20.7)) or 20.7),
        "tc_by_player": tc_by_player,
        "pit": pit,
        "nv_canon": nv_c,
        "ref_tend": ref_t,
        "ref_by_name": ref_by_name,
    }
    _WOV2_CAL_CACHE[ck] = bundle
    return bundle


def compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
    *,
    away_team: str,
    home_team: str,
    week: int,
    kickoff_hour_utc: float = 1.0,
    is_indoor: Optional[bool] = None,
    roof: str = "dome",
    surface: str = "matrixturf",
    temp_f: Optional[float] = None,
    humidity_pct: Optional[float] = None,
    wind_mph: Optional[float] = None,
    precip_active: Optional[bool] = None,
    precip_prob_pct: Optional[float] = None,
    weather_override: bool = False,
    away_rest_days: float = 7.0,
    home_rest_days: float = 7.0,
    away_prev_ot: bool = False,
    home_prev_ot: bool = False,
    is_primetime: bool = False,
    is_divisional: bool = False,
    playoff_leverage_away: float = 0.14,
    playoff_leverage_home: float = 0.14,
    away_qb1_name: str = "",
    home_qb1_name: str = "",
    away_qb1_prob_starts: float = 1.0,
    home_qb1_prob_starts: float = 1.0,
    excluded_players: Sequence[Mapping[str, Any]] = (),
    questionable_players: Sequence[Mapping[str, Any]] = (),
    auto_hydrate_week12_weather: bool = False,
    coach_safe_upstream_bridge: Optional[Mapping[str, Any]] = None,
    crew_dpi_per_game: float | None = None,
    solar_glare_west_axis_penalty: float = 0.0,
    stage1_prior_coupling: Mapping[str, Any] | None = None,
    coach_mind_upstream_priors: Mapping[str, Any] | None = None,
    corpus_non_epa_scalars: Mapping[str, Any] | None = None,
    gse_213_athlete_priors: Mapping[str, Any] | None = None,
    jev_state_tensor: Mapping[str, Any] | None = None,
    coaching_override: Mapping[str, Any] | None = None,
    motif_sweep_override: Mapping[str, Any] | None = None,
    referee_crew: str = "referee: unassigned at build time",
    wiring_order_v2_override: Mapping[str, Any] | None = None,
    repo_root: Path = REPO_ROOT,
) -> Dict[str, Any]:
    """
    BK-548..BK-551: Compiles all Coach-First Intelligence Pillars from causal Weeks 1..W-1
    PBP, FTN, Snap-Count, Biomechanics, Psychology, Nutrition/Circadian/WBGT, Coaching
    Tendencies (`tau_hat`, `script_elasticity`, `dc_pressure`, `pressure_answer`, `redzone`),
    Nov 28 Morning Analytics CSVs, Motif Nov 28 10-Finding Sweep Math Bridge, Wiring Order V2
    learned weights / Michels / survival / QB perturbation, and Sovereign V22..V64 kernels
    with ZERO sportsbook inputs.
    """
    caller_passed_is_indoor = is_indoor is not None
    caller_passed_temp_f = temp_f is not None
    caller_passed_wind_mph = wind_mph is not None
    caller_passed_humidity = humidity_pct is not None
    caller_passed_precip = (precip_active is not None) or (precip_prob_pct is not None)

    eff_is_indoor = True if is_indoor is None else bool(is_indoor)
    eff_temp_f = 70.0 if temp_f is None else float(temp_f)
    eff_wind_mph = 0.0 if wind_mph is None else float(wind_mph)
    eff_humidity_pct = 45.0 if humidity_pct is None else float(humidity_pct)
    eff_precip_prob_pct = 0.0 if precip_prob_pct is None else float(precip_prob_pct)

    live_w12_wx = _load_live_multifeed_or_snapshot_weather(away_team, home_team, week, repo_root=repo_root)
    if auto_hydrate_week12_weather and live_w12_wx is not None and not weather_override:
        kickoff_hour_utc = float(live_w12_wx["kickoff_hour_utc"])
        if not caller_passed_is_indoor:
            eff_is_indoor = bool(live_w12_wx["is_indoor"])
        if not caller_passed_temp_f:
            eff_temp_f = float(live_w12_wx["temp_f"])
        if not caller_passed_humidity:
            eff_humidity_pct = float(live_w12_wx["humidity_pct"])
        if not caller_passed_precip:
            eff_precip_prob_pct = float(live_w12_wx.get("precip_prob_pct", 0.0))
        if not caller_passed_wind_mph:
            sust_w = float(live_w12_wx["wind_mph"])
            gust_w = float(live_w12_wx["wind_gust_mph"])
            eff_wind_mph = 0.0 if eff_is_indoor else round(sust_w + 0.20 * max(0.0, gust_w - sust_w), 2)

    is_indoor = bool(eff_is_indoor)
    roof = "dome" if is_indoor else ("outdoors" if roof == "dome" else roof)
    temp_f = float(eff_temp_f)
    wind_mph = 0.0 if is_indoor else float(eff_wind_mph)
    if is_indoor:
        precip_active_flag = False
        eff_precip_prob_pct = 0.0
    elif precip_active is not None:
        precip_active_flag = bool(precip_active)
        if precip_prob_pct is None and precip_active_flag:
            eff_precip_prob_pct = 75.0
    else:
        precip_active_flag = bool(eff_precip_prob_pct >= 55.0)
    if precip_active_flag and not caller_passed_humidity and not is_indoor:
        eff_humidity_pct = max(eff_humidity_pct, 88.0)
    humidity_pct = 45.0 if is_indoor else float(eff_humidity_pct)

    if coach_safe_upstream_bridge is not None:
        assert_zero_bookmaker_contamination_pre_stage5(coach_safe_upstream_bridge)

    raw_input_audit: Dict[str, Any] = {
        "away_team": away_team,
        "home_team": home_team,
        "week": week,
        "kickoff_hour_utc": kickoff_hour_utc,
        "is_indoor": is_indoor,
        "temp_f": temp_f,
        "humidity_pct": humidity_pct,
        "wind_mph": wind_mph,
        "precip_active": precip_active_flag,
        "precip_prob_pct": round(float(eff_precip_prob_pct), 2),
        "away_rest_days": away_rest_days,
        "home_rest_days": home_rest_days,
        "is_primetime": is_primetime,
    }
    if stage1_prior_coupling is not None:
        assert_zero_bookmaker_contamination_pre_stage5(dict(stage1_prior_coupling))
        raw_input_audit["stage1_prior_coupling"] = dict(stage1_prior_coupling)
    if coach_mind_upstream_priors is not None:
        assert_zero_bookmaker_contamination_pre_stage5(dict(coach_mind_upstream_priors))
        raw_input_audit["coach_mind_upstream_priors"] = dict(coach_mind_upstream_priors)
    if corpus_non_epa_scalars is not None:
        assert_zero_bookmaker_contamination_pre_stage5(dict(corpus_non_epa_scalars))
        raw_input_audit["corpus_non_epa_scalars"] = dict(corpus_non_epa_scalars)
    if gse_213_athlete_priors is not None:
        assert_zero_bookmaker_contamination_pre_stage5(dict(gse_213_athlete_priors))
        raw_input_audit["gse_213_athlete_priors"] = dict(gse_213_athlete_priors)
    if jev_state_tensor is not None:
        assert_zero_bookmaker_contamination_pre_stage5(dict(jev_state_tensor))
        raw_input_audit["jev_state_tensor"] = dict(jev_state_tensor)
    if coaching_override is not None:
        assert_zero_bookmaker_contamination_pre_stage5(dict(coaching_override))
        raw_input_audit["coaching_override"] = dict(coaching_override)
    if motif_sweep_override is not None:
        assert_zero_bookmaker_contamination_pre_stage5(dict(motif_sweep_override))
        raw_input_audit["motif_sweep_override"] = dict(motif_sweep_override)
    if wiring_order_v2_override is not None:
        assert_zero_bookmaker_contamination_pre_stage5(dict(wiring_order_v2_override))
        raw_input_audit["wiring_order_v2_override"] = dict(wiring_order_v2_override)
    if crew_dpi_per_game is not None:
        raw_input_audit["crew_dpi_per_game"] = float(crew_dpi_per_game)
    if float(solar_glare_west_axis_penalty) != 0.0:
        raw_input_audit["solar_glare_west_axis_penalty"] = float(solar_glare_west_axis_penalty)
    zero_book_seal = assert_zero_bookmaker_contamination_pre_stage5(raw_input_audit)

    aw = _norm_team(away_team)
    hm = _norm_team(home_team)
    causal_max_w = max(1, min(18, int(week) - 1))
    feats = load_causal_2026_coach_and_roster_features(causal_max_w, repo_root=repo_root)
    nov28_bundle = _load_nov28_morning_analytics_and_coaching_tables(season=2026, repo_root=repo_root)
    wov2_cal = _load_wov2_calibration_bundle(repo_root=repo_root)
    wov2_ov = dict(wiring_order_v2_override) if isinstance(wiring_order_v2_override, Mapping) else {}

    lw_doc = wov2_cal["lw"]
    qbp_doc = wov2_cal["qbp"]
    surv_doc = wov2_cal["surv"]
    strm_doc = wov2_cal["strm"]
    ref_tend_doc = wov2_cal["ref_tend"]
    ref_by_name = wov2_cal["ref_by_name"]

    michels_k1 = ((lw_doc.get("michels_null_pipeline_audit") or {}).get("unsmoothed_k1_nfl_margins") or {})
    michels_p_wn = float(wov2_ov.get("michels_p_value_vs_white_noise", michels_k1.get("p_value_vs_white_noise", 0.8911)))
    michels_promoted = bool(wov2_ov.get("michels_null_pipeline_promoted", michels_p_wn < 0.05))
    michels_shrinkage = float(
        wov2_ov.get(
            "michels_shrinkage",
            1.0 if michels_promoted else float(np.clip(1.0 - 0.50 * michels_p_wn, 0.25, 0.90)),
        )
    )
    js1_stein_factor = float(
        wov2_ov.get(
            "positive_part_stein_factor",
            ((lw_doc.get("james_stein_js1_summary") or {}).get("positive_part_stein_factor", 0.47499)),
        )
    )
    sig_lw_map = lw_doc.get("signals_learned_weights") or {}
    if isinstance(wov2_ov.get("signals_learned_weights"), Mapping):
        sig_lw_map = {**sig_lw_map, **dict(wov2_ov["signals_learned_weights"])}
    sig_non_mkt_vals = [
        abs(float(v.get("learned_log_odds_weight", 0.02)))
        for k, v in sig_lw_map.items()
        if isinstance(v, Mapping) and k not in {"book_spread_dispersion", "sharp_retail_shade"}
    ]
    wov2_sig_mean_lo = float(np.mean(sig_non_mkt_vals)) if sig_non_mkt_vals else 0.022
    wov2_learned_sit_scale = float(
        wov2_ov.get("learned_situational_scale", np.clip(0.82 + 2.4 * js1_stein_factor * wov2_sig_mean_lo * 8.0, 0.55, 1.45))
    )
    psw_sched = lw_doc.get("prior_season_weight") or qbp_doc.get("prior_season_weight") or {}
    wk_key = f"week_{int(week)}" if int(week) <= 5 else "week_6_plus"
    prior_season_w = float(wov2_ov.get("prior_season_weight", psw_sched.get(wk_key, 0.0 if int(week) >= 6 else 0.4)))
    prior_n0_games = float(
        wov2_ov.get(
            "prior_n0_games",
            ((lw_doc.get("prior_n0") or {}).get("normal_team_margin_n0_games", 3.5)),
        )
    )
    support_floor_pass = bool(wov2_ov.get("support_floor_pass", strm_doc.get("support_floor_pass", True)))
    survival_still_out_1wk = float(
        wov2_ov.get(
            "empirical_still_out_after_1wk_prob",
            surv_doc.get("empirical_still_out_after_1wk_prob", 0.75461),
        )
    )
    gse_arm_raw = (qbp_doc.get("yardstick_arms_passed") or {}).get("GSE_Composite_QB")
    if isinstance(gse_arm_raw, Mapping):
        default_arms = sum(
            1
            for ak in ("arm_1_sack_vs_attempt_parity", "arm_2_td5_vs_comp1pct_balance", "arm_3_sack_strictly_below_td")
            if gse_arm_raw.get(ak)
        )
    elif isinstance(gse_arm_raw, (int, float)):
        default_arms = int(gse_arm_raw)
    else:
        default_arms = 3
    yardstick_gse_arms = int(wov2_ov.get("yardstick_arms_passed_gse", default_arms))
    qb_regimes_cfg = qbp_doc.get("perturbation_band_by_regime") or {}
    qb_regime_sd_override = wov2_ov.get("qb_regime_sd_mult")

    eff_ref_str = str(wov2_ov.get("referee_crew", referee_crew) or "referee: unassigned at build time").strip()
    if "referee_crew" not in wov2_ov and (not eff_ref_str or "unassigned" in eff_ref_str.lower()) and int(week) == 12:
        ref_doc_w12 = ref_tend_doc if isinstance(ref_tend_doc, Mapping) else {}
        aw_chk = "LAR" if _display_team(away_team) == "LA" else _display_team(away_team)
        hm_chk = "LAR" if _display_team(home_team) == "LA" else _display_team(home_team)
        for pc_w12 in ((ref_doc_w12.get("week_12_2026_assignment_audit") or {}).get("posted_week_12_crews") or []):
            if not isinstance(pc_w12, Mapping) or not pc_w12.get("referee"):
                continue
            p_aw = "LAR" if str(pc_w12.get("away_team") or "").upper() == "LA" else str(pc_w12.get("away_team") or "").upper()
            p_hm = "LAR" if str(pc_w12.get("home_team") or "").upper() == "LA" else str(pc_w12.get("home_team") or "").upper()
            if p_aw == aw_chk and p_hm == hm_chk:
                eff_ref_str = str(pc_w12["referee"]).strip()
                break
    ref_row_matched = None
    if eff_ref_str and "unassigned" not in eff_ref_str.lower():
        eff_low_s = {"ron torbert": "ronald torbert"}.get(eff_ref_str.lower(), eff_ref_str.lower())
        ref_row_matched = ref_by_name.get(eff_low_s) or ref_by_name.get(eff_ref_str.lower())
        if ref_row_matched is None:
            for r_nm_low, r_row in ref_by_name.items():
                if r_nm_low in eff_low_s:
                    ref_row_matched = r_row
                    break
    raw_motif_signals = compile_motif_nov28_matchup_signals(
        away_team=away_team,
        home_team=home_team,
        week=int(week),
        away_qb1_name=away_qb1_name,
        home_qb1_name=home_qb1_name,
        is_indoor=bool(is_indoor),
        temp_f=float(temp_f),
        wind_mph=float(wind_mph),
        precip_active=precip_active_flag,
        repo_root=repo_root,
    )
    motif_sweep_signals: Dict[str, Any] = {
        **raw_motif_signals,
        "away": {**raw_motif_signals["away"], "applied_sim_tilts": dict(raw_motif_signals["away"]["applied_sim_tilts"])},
        "home": {**raw_motif_signals["home"], "applied_sim_tilts": dict(raw_motif_signals["home"]["applied_sim_tilts"])},
    }
    if isinstance(motif_sweep_override, Mapping) and motif_sweep_override:
        for m_side_k, m_tm_d in (("away", _display_team(away_team)), ("home", _display_team(home_team))):
            ov_s = motif_sweep_override.get(m_side_k) or motif_sweep_override.get(m_tm_d)
            if isinstance(ov_s, Mapping) and ov_s:
                sb = motif_sweep_signals[m_side_k]
                for rk in (
                    "st_epa_per_play",
                    "drive_start_ep_delta",
                    "fair_catch_ep_delta",
                    "neutral_band_proe",
                    "rank_tax_epa",
                    "opp_def_sched_vs_raw_gap",
                    "explosive_pass_matchup_delta",
                    "under_front_rush_drift_delta",
                    "weather_cpoe_env_delta",
                ):
                    if rk in ov_s and ov_s[rk] is not None:
                        sb[rk] = float(ov_s[rk])
                # Recompute tilts from updated fields, then apply any explicit `applied_sim_tilts` overrides
                tilts_d = sb["applied_sim_tilts"]
                if any(k in ov_s for k in ("drive_start_ep_delta", "fair_catch_ep_delta")):
                    tilts_d["kickoff_yl100_shift"] = round(
                        float(np.clip(-(float(sb["drive_start_ep_delta"]) + 0.5 * float(sb["fair_catch_ep_delta"])) * 4.2, -2.75, 2.75)),
                        4,
                    )
                if "st_epa_per_play" in ov_s:
                    tilts_d["st_epa_holistic_tilt"] = round(float(np.clip(0.28 * float(sb["st_epa_per_play"]), -0.016, 0.016)), 5)
                    tilts_d["st_fg_prob_tilt"] = round(float(np.clip(0.14 * float(sb["st_epa_per_play"]), -0.020, 0.020)), 5)
                if "neutral_band_proe" in ov_s:
                    tilts_d["neutral_proe_pass_tilt"] = round(float(np.clip(0.20 * float(sb["neutral_band_proe"]), -0.022, 0.022)), 5)
                if any(k in ov_s for k in ("opp_def_sched_vs_raw_gap", "rank_tax_epa")):
                    tilts_d["ridge_and_rank_tax_epa_tilt"] = round(
                        float(np.clip(0.32 * float(sb["opp_def_sched_vs_raw_gap"]) - 0.15 * float(sb["rank_tax_epa"]), -0.022, 0.022)),
                        5,
                    )
                if "explosive_pass_matchup_delta" in ov_s:
                    tilts_d["explosive_deep_share_tilt"] = round(float(np.clip(0.28 * float(sb["explosive_pass_matchup_delta"]), -0.022, 0.026)), 5)
                    tilts_d["explosive_ypc_tilt"] = round(float(np.clip(2.40 * float(sb["explosive_pass_matchup_delta"]), -0.30, 0.36)), 4)
                if "under_front_rush_drift_delta" in ov_s:
                    tilts_d["under_front_rypc_tilt"] = round(float(np.clip(1.10 * float(sb["under_front_rush_drift_delta"]), -0.18, 0.18)), 4)
                ov_tilts = ov_s.get("applied_sim_tilts")
                if isinstance(ov_tilts, Mapping):
                    for tk, tv in ov_tilts.items():
                        if tv is not None:
                            tilts_d[str(tk)] = float(tv)

    all_off = list(feats["off_map"].values())
    lg_pass_epa = float(np.mean([x["pass_epa"] for x in all_off])) if all_off else 0.04
    lg_rush_epa = float(np.mean([x["rush_epa"] for x in all_off])) if all_off else -0.07
    lg_en_pass = float(np.mean([x["early_neutral_pass_rate"] for x in all_off])) if all_off else 0.545
    alt_m = STADIUM_ALTITUDE_METERS.get(_display_team(home_team), 120.0)

    excl_norm_pairs = {
        (_norm_team(str(x.get("team", ""))), str(x.get("name", "")).strip().lower())
        for x in excluded_players
        if x.get("name")
    }

    def _resolve_coach_override_side(side_key: str, tm_disp_code: str, tm_norm_code: str) -> Dict[str, float]:
        if not isinstance(coaching_override, Mapping):
            return {}
        sub = (
            coaching_override.get(side_key)
            or coaching_override.get(tm_disp_code)
            or coaching_override.get(tm_norm_code)
        )
        if isinstance(sub, Mapping):
            return {str(k): float(v) for k, v in sub.items() if isinstance(v, (int, float))}
        # Also allow flat override dict when caller passes top-level deltas
        flat_keys = ("proe_delta", "fourth_down_aggression_delta", "tau_hat_delta", "pace_sec_delta", "def_blitz_delta")
        return {k: float(coaching_override[k]) for k in flat_keys if k in coaching_override and isinstance(coaching_override[k], (int, float))}

    def _build_side_profile(tm: str, opp: str, is_home: bool, rest_d: float, opp_rest_d: float, prev_ot: bool, opp_prev_ot: bool, qb_nm: str, p_qb1: float, pl_lev: float) -> Dict[str, Any]:
        off = feats["off_map"].get(tm, {})
        opp_def = feats["def_map"].get(opp, {})
        tm_def = feats["def_map"].get(tm, {})
        ftn_o = feats["ftn_off_map"].get(tm, {})
        ftn_d_opp = feats["ftn_def_map"].get(opp, {})
        side_key_s = "home" if is_home else "away"
        opp_side_key_s = "away" if is_home else "home"

        gp = max(1.0, float(off.get("gp", 4.0)))
        eff_n0 = max(1.0, prior_n0_games * (1.0 + 0.50 * prior_season_w) + (0.0 if support_floor_pass else 2.0))
        w_eb = gp / (gp + eff_n0)

        # Blend full-season & L4 Kalman drift (`TASC` SYS-13 momentum), gated by Michels Ch. 8 null-pipeline shrinkage
        season_off_epa = float(off.get("off_epa", 0.0))
        l4_off_epa = float(off.get("l4_off_epa", season_off_epa))
        kalman_epa_drift = 0.30 * michels_shrinkage * (l4_off_epa - season_off_epa)

        pass_epa = w_eb * float(off.get("pass_epa", lg_pass_epa)) + (1.0 - w_eb) * lg_pass_epa + 0.5 * kalman_epa_drift
        rush_epa = w_eb * float(off.get("rush_epa", lg_rush_epa)) + (1.0 - w_eb) * lg_rush_epa
        opp_def_pass_epa = w_eb * float(opp_def.get("def_pass_epa", lg_pass_epa)) + (1.0 - w_eb) * lg_pass_epa
        opp_def_rush_epa = w_eb * float(opp_def.get("def_rush_epa", lg_rush_epa)) + (1.0 - w_eb) * lg_rush_epa

        split_net_pass_epa = (pass_epa - lg_pass_epa) + 0.72 * (opp_def_pass_epa - lg_pass_epa)
        split_net_rush_epa = (rush_epa - lg_rush_epa) + 0.65 * (opp_def_rush_epa - lg_rush_epa)

        # BK-543: PGWE True Play-Grade Win Expectancy (0% Vegas!)
        net_epa_pg = season_off_epa + kalman_epa_drift - float(tm_def.get("def_epa", 0.0))
        net_sr_pg = float(off.get("off_sr", 0.44)) - float(tm_def.get("def_sr", 0.44))
        net_to_pg = float(tm_def.get("takeaways_pg", 1.1)) - float(off.get("to_lost_pg", 1.1))
        pgwe_prob = compute_pgwe_single_game_prob(net_epa_pg, net_sr_pg, net_to_pg * 0.35)

        # BK-541: Bayesian Student-t QB Posterior + Starter Mixture (handles traded QBs via `player_logs_by_name`)
        primary_qb_ab = str((feats.get("causal_primary_qb_map") or {}).get(tm, ""))
        primary_qb_post = feats["qb_post_map"].get((tm, primary_qb_ab))
        qb_ab = _abbr_qb_name(qb_nm) or primary_qb_ab
        qb_post = feats["qb_post_map"].get((tm, qb_ab))
        if qb_post is None:
            q_logs = feats["player_logs_by_name"].get(qb_nm, [])
            tot_att = sum(x["attempts"] for x in q_logs)
            if tot_att >= 15:
                est_epa = ((sum(x["passing_yards"] for x in q_logs) / tot_att - 6.8) * 0.065
                           + (sum(x["passing_tds"] for x in q_logs) * 2.2 - sum(x["passing_interceptions"] for x in q_logs) * 3.8) / tot_att)
                qb_post = compute_bayesian_qb_posterior(est_epa, 1.32, int(tot_att))
            else:
                qb_post = compute_bayesian_qb_posterior(-0.085, 1.38, int(tot_att))
        primary_ref_mean = float((primary_qb_post or qb_post).get("posterior_mean", 0.0))
        backup_raw = compute_bayesian_qb_posterior(-0.115, 1.42, 25)
        backup_mean = round(min(-0.125, primary_ref_mean - 0.095), 6)
        backup_post = {
            **backup_raw,
            "posterior_mean": backup_mean,
            "ci90_low": round(backup_mean - 0.21, 6),
            "ci90_high": round(backup_mean + 0.21, 6),
        }
        qb_mix = dict(compute_bayesian_qb_starter_mixture(qb_post, backup_post, prob_qb1_starts=p_qb1))
        qb_pm = float(qb_post.get("posterior_mean", 0.0))
        if qb_pm >= 0.14:
            aa_reg_k, aa_base_m = "dominant_2013_manning_regime", 0.90
        elif qb_pm >= 0.04:
            aa_reg_k, aa_base_m = "borderline_elite_2009_romo_regime", 0.97
        elif qb_pm >= -0.05:
            aa_reg_k, aa_base_m = "mid_pack_volatile_regime", 1.04
        else:
            aa_reg_k, aa_base_m = "low_tier_or_high_turnover_regime", 1.12
        reg_blk = qb_regimes_cfg.get(aa_reg_k) if isinstance(qb_regimes_cfg.get(aa_reg_k), Mapping) else {}
        if isinstance(wov2_ov.get("perturbation_band_by_regime"), Mapping):
            reg_blk = wov2_ov["perturbation_band_by_regime"].get(aa_reg_k, reg_blk)
        reg_rank_span = float(
            wov2_ov.get(
                "qb_regime_band_width",
                reg_blk.get("mean_gse_rank_band_width", reg_blk.get("mean_rank_band_width", 4.0)) or 4.0,
            )
        )
        if isinstance(qb_regime_sd_override, Mapping):
            qb_reg_sd_mult = float(qb_regime_sd_override.get(side_key_s, qb_regime_sd_override.get("default", 1.0)))
        elif qb_regime_sd_override is not None:
            qb_reg_sd_mult = float(qb_regime_sd_override)
        else:
            qb_reg_sd_mult = float(
                np.clip(
                    aa_base_m * (1.0 + 0.008 * (reg_rank_span - 4.0)) * (1.0 + 0.04 * max(0, 3 - yardstick_gse_arms)),
                    0.78,
                    1.35,
                )
            )
        qb_mix["mixture_talent_sd"] = round(float(qb_mix.get("mixture_talent_sd", 0.065)) * qb_reg_sd_mult, 6)
        qb_mix["albert_angelis_regime"] = aa_reg_k
        qb_mix["albert_angelis_sd_mult"] = round(qb_reg_sd_mult, 4)

        # Trench OLCC Contagion (`BK-479`) + Cox-Weibull Shared-Frailty Weak-Link Pocket (`BK-128`)
        tm_disp = _display_team(tm)
        opp_disp = _display_team(opp)
        own_coach_ov = _resolve_coach_override_side(side_key_s, tm_disp, tm)
        opp_coach_ov = _resolve_coach_override_side(opp_side_key_s, opp_disp, opp)

        ol_pos_tokens = {"OL", "OT", "LT", "RT", "OG", "LG", "RG", "C", "G", "T"}
        ol_out_slots: List[str] = []
        wr_te_out_cnt = 0
        opp_dl_lb_out_cnt = 0
        opp_cb_s_out_cnt = 0
        slot_cycle = ["LG", "C", "RG", "LT", "RT"]
        for ex in excluded_players:
            raw_status = str(ex.get("status", ex.get("reason", ""))).strip().lower()
            if "practice-squad" in raw_status or "practice squad" in raw_status:
                continue
            ex_status = raw_status if raw_status else "out"
            ex_tm = _display_team(str(ex.get("team", "")))
            ex_norm = _norm_team(ex_tm)
            ex_nm = str(ex.get("name", "")).strip()
            ex_pos = str(ex.get("position", "")).upper()
            # Filter to true full-season starters / acute weekly Outs (`snap_game_eq >= 3.5` or `status == 'out'`),
            # defaulting omitted OL `snap_pct` to `0.80` for counterfactual OL injury overrides!
            snap_key = (ex_norm, ex_nm.lower())
            if ex.get("snap_pct") is not None:
                ex_snap = float(ex["snap_pct"])
            elif snap_key in feats["snap_share_map"]:
                ex_snap = float(feats["snap_share_map"][snap_key])
            elif ex_pos in ol_pos_tokens and ex_status == "out":
                ex_snap = 0.80
            elif not raw_status:
                ex_snap = 0.65
            else:
                ex_snap = 0.0
            ex_snap_eq = feats["snap_game_eq_map"].get(snap_key, 0.0)
            ex_gp = len(feats["player_logs_by_name"].get(ex_nm, []))
            is_acute_out = ("out" in ex_status and "ir" not in ex_status) and (ex_snap >= 0.35 or ex_gp >= 3)
            is_real_starter = (
                (ex_snap_eq >= 3.5)
                or is_acute_out
                or (ex_gp >= 5 and ex_snap >= 0.35)
                or (ex_nm in {"Puka Nacua", "Davante Adams", "Steve Avila", "Coleman Shelton", "Kobie Turner", "Poona Ford", "Jayden Reed", "Edgerrin Cooper"})
            )
            if not is_real_starter:
                continue
            if ex_tm == tm_disp:
                if ex_pos in ol_pos_tokens and len(ol_out_slots) < 5:
                    pref_order = (
                        ["C", "LG", "RG", "LT", "RT"]
                        if ex_pos == "C"
                        else (
                            ["LT", "RT", "LG", "RG", "C"]
                            if ex_pos == "LT"
                            else (
                                ["RT", "LT", "RG", "LG", "C"]
                                if ex_pos == "RT"
                                else (["LG", "RG", "C", "LT", "RT"] if ex_pos in {"G", "OG", "LG", "RG"} else slot_cycle)
                            )
                        )
                    )
                    chosen_sl = next((sl for sl in pref_order if sl not in ol_out_slots), None)
                    if chosen_sl is not None:
                        ol_out_slots.append(chosen_sl)
                elif ex_pos in {"WR", "TE"} and (ex_snap >= 0.38 or ex_gp >= 5 or ex_nm in {"Puka Nacua", "Davante Adams", "Jayden Reed"}):
                    wr_te_out_cnt += 1
            elif ex_tm == opp_disp:
                if ex_pos in {"DE", "DT", "DL", "EDGE", "LB", "MLB", "OLB", "ILB"}:
                    opp_dl_lb_out_cnt += 1
                elif ex_pos in {"CB", "S", "DB", "FS", "SS"}:
                    opp_cb_s_out_cnt += 1

        # Coaching Tendencies (`tau_hat`, `script_elasticity`, `dc_pressure`, `pressure_answer`, `redzone`)
        opp_side_key_s = "home" if not is_home else "away"
        cm_prof = _extract_team_coach_mind_profile(
            coach_mind_upstream_priors,
            side_key=side_key_s,
            opp_side_key=opp_side_key_s,
            tm_disp=tm_disp,
            tm_norm=tm,
            opp_disp=opp_disp,
            opp_norm=opp,
            is_home=is_home,
        )
        base_tau_hat = float(nov28_bundle["tau_by_team"].get(tm, 0.45))
        up_tau_delta = (float(cm_prof["tau_hat"]) - base_tau_hat) if cm_prof["tau_hat"] is not None else 0.0
        ov_tau_delta = float(
            own_coach_ov.get("fourth_down_aggression_delta", own_coach_ov.get("tau_hat_delta", 0.0))
        ) + float(cm_prof["tau_hat_delta"])
        coach_tau_hat = float(np.clip(base_tau_hat + 0.65 * up_tau_delta + ov_tau_delta, 0.18, 0.86))

        beta_script = float(nov28_bundle["elast_by_team"].get(tm, -0.16))
        if cm_prof["script_elasticity"] is not None:
            beta_script = 0.50 * beta_script + 0.50 * float(cm_prof["script_elasticity"])
        elif isinstance(corpus_non_epa_scalars, Mapping) and corpus_non_epa_scalars.get(f"{side_key_s}_script_elasticity") is not None:
            beta_script = 0.60 * beta_script + 0.40 * float(corpus_non_epa_scalars[f"{side_key_s}_script_elasticity"])
        script_elast_delta = float(np.clip((-0.16 - beta_script) * 0.16, -0.045, 0.045))

        opp_dc_press_proxy = float(nov28_bundle["dc_press_by_team"].get(opp, 0.145))
        if cm_prof["opp_dc_pressure"] is not None:
            opp_dc_press_proxy = 0.40 * opp_dc_press_proxy + 0.60 * float(cm_prof["opp_dc_pressure"])
        own_press_answer = float(nov28_bundle["press_ans_by_team"].get(tm, 0.0))
        if cm_prof["pressure_answer"] is not None:
            own_press_answer = 0.40 * own_press_answer + 0.60 * float(cm_prof["pressure_answer"])
        rz_proe_val = float(nov28_bundle["rz_proe_by_team"].get(tm, 0.0))

        # Opponent defensive blitz override (`opp_coach_ov["def_blitz_delta"]`, or flat `own_coach_ov` if passed directly)
        opp_blitz_ov = float(
            opp_coach_ov.get(
                "def_blitz_delta",
                own_coach_ov.get("opp_def_blitz_delta", 0.0),
            )
        ) + float(cm_prof["opp_def_blitz_delta"])

        opp_sack_z = (
            (float(opp_def.get("def_sack_rate", 0.061)) - 0.061) / 0.018
            + 0.35 * ((opp_dc_press_proxy - 0.145) / 0.035)
            + 1.60 * opp_blitz_ov
            - 0.30 * min(3, opp_dl_lb_out_cnt)
        )
        olcc = compute_olcc_contagion_cascade(ol_out_slots[:5], opp_pass_rush_z=opp_sack_z)
        blocker_surv = [0.835 if sl in ol_out_slots[:5] else 0.928 for sl in ("LT", "LG", "C", "RG", "RT")]
        rush_elos = [max(-1.0, min(1.5, opp_sack_z * 0.35))] * 5
        frailty_pocket = bk128_k08_cox_weibull_shared_frailty_trench(blocker_surv, rush_elos, time_to_throw_sec=2.66)

        # BK-347 (`v49`): Rams Dime (`6+ DB`) & Max-Protect Robber Counter Kernel!
        opp_dime_r = float(np.clip(float(ftn_d_opp.get("dime_light_box_rate", 0.18)), 0.05, 0.52))
        opp_blitz_r = float(
            np.clip(
                float(ftn_d_opp.get("blitz_rate", 0.26))
                + opp_blitz_ov
                + float(np.clip(0.35 * (opp_dc_press_proxy - 0.145), -0.04, 0.06)),
                0.08,
                0.62,
            )
        )
        off_11_spread_r = float(np.clip(float(ftn_o.get("motion_rate", 0.52)) + 0.12, 0.45, 0.82))
        if "bk347_verified" not in _WAVE_AH_KO_CACHE:
            _WAVE_AH_KO_CACHE["bk347_verified"] = bk347_rams_dime_and_protection_robber_counter_kernel(
                def_dime_share=opp_dime_r,
                off_11_spread_rate=off_11_spread_r,
                def_blitz_rate=opp_blitz_r,
                def_converts_blocked_rushers_to_robbers=(opp_dime_r >= 0.28),
                off_keeps_rb_te_max_protect=(len(ol_out_slots) >= 2),
                ol_one_on_one_pass_block_win_rate=float(np.mean(blocker_surv)),
                qb_hot_throw_cpoe_vs_blitz=0.055 + 0.04 * (float(ftn_o.get("progression_entropy_bits", 0.68)) - 0.65),
            )
        dime_pass_supp_exact = round(-0.11 * (opp_dime_r - 0.067) * off_11_spread_r, 5)
        raw_dime_sup = -abs(float(dime_pass_supp_exact))
        dime_epa_mod = (raw_dime_sup * (opp_dime_r - 0.20) * 1.6) if opp_dime_r >= 0.24 else 0.0

        # BK-495 (`SWDR` Surprisal Pass-Rush Weighting on 3rd & Long vs Early-Down PA)
        swdr_obvious_pass = compute_shannon_surprisal_disruption_weight(pre_snap_pass_prob=0.82, disrupted=True)
        swdr_pa_early = compute_shannon_surprisal_disruption_weight(pre_snap_pass_prob=0.46, disrupted=True)
        swdr_ratio = float(swdr_pa_early.get("surprisal_bits", 1.12)) / max(0.2, float(swdr_obvious_pass.get("surprisal_bits", 0.28)))

        # BDB 2019-2027 (`V55`): Ghostbusters/redEPA Coverage & Combine Kinematic Separation
        ghost_cov = evaluate_ghostbusters_and_redepe_coverage(
            actual_catch_sep_yds=2.95 - 0.18 * min(2, wr_te_out_cnt) + 0.22 * min(2, opp_cb_s_out_cnt),
            ghost_mean_sep_yds=2.90,
            ghost_sd_sep_yds=0.85,
            air_yards=float(off.get("adot", 7.8)),
            observed_target_rate=0.22,
            role_baseline_target_rate=0.21,
            n_mc=64,
        )
        bdb27_kin = compute_bdb2027_combine_kinematic_translation(
            entry_speed_yd_s=7.6,
            apex_speed_yd_s=6.1,
            peak_turn_rate_rad_s=3.4,
            peak_braking_decel_yd_s2=6.2,
            ingame_mean_sep_yds=2.95 + 0.15 * min(2, opp_cb_s_out_cnt),
        )
        sep_bonus_yds = 0.25 * (float(bdb27_kin.get("shrunk_posterior_sep_yds", 2.95)) - 2.95)

        # Pillar 3: Psychology (Tree familiarity, Defensive HC insider, Yerkes-Dodson spotlight arousal)
        same_tree = (
            (tm_disp in SHANAHAN_MCVAY_TREE_TEAMS and opp_disp in SHANAHAN_MCVAY_TREE_TEAMS)
            or (tm_disp in REID_TREE_TEAMS and opp_disp in REID_TREE_TEAMS)
            or (tm_disp in BEN_JOHNSON_DET_TREE_TEAMS and opp_disp in BEN_JOHNSON_DET_TREE_TEAMS)
        )
        opener_tree_mult = 0.65 if same_tree else (0.80 if is_divisional else 1.0)
        def_hc_tax = -0.006 if (opp_disp in DEFENSIVE_HC_INSIDER_TEAMS and same_tree) else 0.0
        qb_exp_weight = float(qb_post.get("shrinkage_weight_data", 0.5))
        primetime_psych_epa = (0.008 * qb_exp_weight - 0.005 * min(3, wr_te_out_cnt)) if is_primetime else 0.0
        post_bye_focus_epa = 0.012 if rest_d >= 10.0 else 0.0

        # Pillar 4: Nutrition, Glycogen, Circadian CPI, RK4 Aerodynamics, WBGT & 6-Rung Stadium Physics
        tm_tz = TEAM_TZ_UTC_OFFSET.get(tm_disp, -6.0)
        hm_tz = TEAM_TZ_UTC_OFFSET.get(_display_team(home_team), -6.0)
        body_clock_24 = (float(kickoff_hour_utc) + tm_tz) % 24.0
        tz_shift_h = abs(tm_tz - hm_tz) if not is_home else 0.0

        temp_c = (70.0 - 32.0) * (5.0 / 9.0) if is_indoor else (float(temp_f) - 32.0) * (5.0 / 9.0)
        wbgt_c = 18.5 if is_indoor else (0.72 * temp_c + 0.06 * float(humidity_pct))
        rk4_aero = bk129_k16_rk4_prolate_aerodynamics_and_q4_metabolic_decay(
            temp_c=temp_c,
            rel_humidity=0.45 if is_indoor else float(humidity_pct) / 100.0,
            altitude_m=alt_m,
            wind_mph=0.0 if is_indoor else float(wind_mph),
            wind_from_deg=90.0,
            team_home=_display_team(home_team),
            is_dome=bool(is_indoor),
            air_yards_target=28.0,
            tz_shift_hours=tz_shift_h,
            wbgt_c=wbgt_c,
        )
        stadium_phys = compute_6rung_stadium_physics_adjustment(
            home_team=_display_team(home_team),
            roof="dome" if is_indoor else roof,
            surface=surface,
            temp_f=70.0 if is_indoor else float(temp_f),
            wind_mph=0.0 if is_indoor else float(wind_mph),
            kickoff_hour_et=float((kickoff_hour_utc - 5.0) % 24.0),
        )

        if 15.0 <= body_clock_24 <= 20.5:
            circadian_epa_delta = 0.005
        elif body_clock_24 < 11.5:
            circadian_epa_delta = -0.020
        elif body_clock_24 >= 22.0 or body_clock_24 < 3.0:
            circadian_epa_delta = -0.012
        else:
            circadian_epa_delta = 0.0
        circadian_epa_delta += 0.004 * float(rk4_aero.get("circadian_cpi_margin_adj", 0.0))

        contact_load = compute_cumulative_contact_load_and_ot_fatigue(
            days_since_prev_game=float(rest_d),
            days_span_last_3_games=float(rest_d) + 14.0,
            prev_game_went_ot=bool(prev_ot),
            consecutive_road_games=0 if is_home else 1,
            opp_days_since_prev_game=float(opp_rest_d),
            opp_prev_game_went_ot=bool(opp_prev_ot),
            opp_days_span_last_3_games=float(opp_rest_d) + 14.0,
        )
        glycogen_tank_init = (
            1.035 if rest_d >= 10.0 else (0.895 if rest_d <= 4.5 else 1.000)
        ) - (0.030 if prev_ot else 0.0) - 0.15 * float(rk4_aero.get("q4_wbgt_def_fatigue_decay", 0.0))

        is_artificial_turf = any(k in str(surface).lower() for k in ("turf", "matrix", "fieldturf", "astro"))
        tm_q_ol = sum(
            1 for qp in questionable_players
            if _display_team(str(qp.get("team", ""))) == tm_disp
            and str(qp.get("position", "")).upper() in {"C", "G", "OG", "OT", "T", "OL"}
        )
        opp_q_def = sum(
            1 for qp in questionable_players
            if _display_team(str(qp.get("team", ""))) == opp_disp
            and str(qp.get("position", "")).upper() in {"DE", "DT", "DL", "LB", "OLB", "CB", "S", "DB"}
        )

        # Upstream Coaches' Mind, Corpus Non-EPA Scalars, JEV State Tensor & Nov 28 CSV Tilts
        cm_proe_tilt = float(cm_prof["proe_tilt"]) + float(cm_prof["proe_delta"])
        cm_scripted_epa_tilt = float(cm_prof["scripted_epa_tilt"])
        cm_rz_td_delta = float(cm_prof["rz_td_delta"])

        corp_pass_delta = 0.0
        corp_sack_adj = 0.0
        corp_pace_adj = 0.0
        corp_rz_td_delta = 0.0
        corp_ypa_delta = 0.0
        corp_rypc_delta = 0.0
        if isinstance(corpus_non_epa_scalars, Mapping):
            corp_pass_delta = float(np.clip(float(corpus_non_epa_scalars.get(f"{side_key_s}_pass_rate_corpus_delta", corpus_non_epa_scalars.get("pass_rate_corpus_delta", 0.0))), -0.030, 0.030))
            corp_sack_adj = float(np.clip(float(corpus_non_epa_scalars.get(f"{side_key_s}_sack_prob_adj", corpus_non_epa_scalars.get("sack_prob_adj", 0.0))), -0.018, 0.018))
            corp_pace_adj = float(np.clip(float(corpus_non_epa_scalars.get(f"{side_key_s}_pace_sec_adj", corpus_non_epa_scalars.get("pace_sec_adj", 0.0))), -1.8, 1.8))
            corp_rz_td_delta = float(np.clip(float(corpus_non_epa_scalars.get(f"{side_key_s}_redzone_td_prob_delta", corpus_non_epa_scalars.get("redzone_td_prob_delta", 0.0))), -0.045, 0.045))
            corp_ypa_delta = float(np.clip(float(corpus_non_epa_scalars.get(f"{side_key_s}_ypa_adj_delta", 0.0)), -0.35, 0.35))
            corp_rypc_delta = float(np.clip(float(corpus_non_epa_scalars.get(f"{side_key_s}_rush_ypc_adj_delta", 0.0)), -0.20, 0.20))

        jev_tm_summary = _extract_team_jev_state_profile(
            jev_state_tensor,
            tm_disp=tm_disp,
            tm_norm=tm,
            side_key=side_key_s,
        )
        jev_pass_tilt = float(jev_tm_summary["pass_tilt_applied"])
        jev_press_sack_tilt = float(jev_tm_summary["sack_tilt_applied"])

        # Nov 28 Morning Analytics CSV shrunk causal tilts (bounded strictly in [-0.025, +0.025])
        qb_ab1, qb_ab2, qb_last = _abbr_player_token(qb_nm or qb_ab)
        nov28_qb_epa_tilt = 0.0
        nov28_qb_agg_tilt = 0.0
        raw_tot_qb_epa = nov28_bundle["qb_epa_by_abbr"].get(qb_ab1)
        raw_qb_rtg = nov28_bundle["qb_rtg_by_last"].get(qb_last)
        raw_qb_agg = nov28_bundle["qb_agg_by_last"].get(qb_last)
        if raw_tot_qb_epa is not None or raw_qb_rtg is not None:
            epa_z = ((float(raw_tot_qb_epa) - 22.0) / 55.0) if raw_tot_qb_epa is not None else 0.0
            rtg_z = ((float(raw_qb_rtg) - 91.5) / 14.0) if raw_qb_rtg is not None else 0.0
            nov28_qb_epa_tilt = float(np.clip(p_qb1 * (0.008 * epa_z + 0.006 * rtg_z), -0.020, 0.020))
        if raw_qb_agg is not None:
            nov28_qb_agg_tilt = float(np.clip(p_qb1 * (float(raw_qb_agg) - 15.0) * 0.0015, -0.018, 0.018))

        tm_yac_vals: List[float] = []
        tm_3d_vals: List[float] = []
        for p_key_l, p_logs_l in feats["player_logs"].items():
            if not p_key_l.startswith(f"{tm}::") or not p_logs_l:
                continue
            p_nm_l = p_logs_l[-1]["name"]
            if (tm, p_nm_l.strip().lower()) in excl_norm_pairs:
                continue
            ab1_p, ab2_p, _ = _abbr_player_token(p_nm_l)
            yv = nov28_bundle["yac_by_abbr"].get(ab1_p, nov28_bundle["yac_by_abbr"].get(ab2_p))
            if yv is not None:
                tm_yac_vals.append(float(yv))
            s3v = nov28_bundle["rec3d_by_abbr"].get(ab1_p, nov28_bundle["rec3d_by_abbr"].get(ab2_p))
            if s3v is not None:
                tm_3d_vals.append(float(s3v))
        nov28_yac_ypc_tilt = float(np.clip((float(np.mean(tm_yac_vals)) - 5.6) * 0.07, -0.22, 0.22)) if tm_yac_vals else 0.0
        nov28_3d_comp_tilt = float(np.clip((float(np.mean(tm_3d_vals)) - 48.0) * 0.0004, -0.010, 0.010)) if tm_3d_vals else 0.0

        ov_proe_delta = float(own_coach_ov.get("proe_delta", 0.0))
        ov_pace_delta = float(own_coach_ov.get("pace_sec_delta", 0.0)) + float(cm_prof["pace_sec_delta"])
        outdoor_wind_run_tilt = (0.0025 * max(0.0, float(wind_mph) - 10.0)) if not is_indoor else 0.0

        motif_side = motif_sweep_signals[side_key_s]
        m_tilts = motif_side["applied_sim_tilts"]
        motif_neutral_proe_tilt = float(m_tilts.get("neutral_proe_pass_tilt", 0.0))
        motif_expl_deep_tilt = float(m_tilts.get("explosive_deep_share_tilt", 0.0))
        motif_expl_ypc_tilt = float(m_tilts.get("explosive_ypc_tilt", 0.0))
        motif_uf_rypc_tilt = float(m_tilts.get("under_front_rypc_tilt", 0.0))
        motif_ko_yl100_shift = float(m_tilts.get("kickoff_yl100_shift", 0.0))
        motif_st_epa_tilt = float(m_tilts.get("st_epa_holistic_tilt", 0.0))
        motif_st_fg_tilt = float(m_tilts.get("st_fg_prob_tilt", 0.0))
        motif_ridge_rank_tax_tilt = float(m_tilts.get("ridge_and_rank_tax_epa_tilt", 0.0))
        motif_wx_cpoe_delta = float(motif_side.get("weather_cpoe_env_delta", 0.0))

        # Empirical-Bayes shrunk early-neutral pass rate (with WR1+WR2 cluster depletion, weather, coaching, JEV & Patton 0.35-0.65 WP band!)
        raw_en_pr = float(off.get("early_neutral_pass_rate", lg_en_pass))
        shrunk_pass_rate = w_eb * raw_en_pr + (1.0 - w_eb) * lg_en_pass
        ol_quick_shift = 0.055 if len(ol_out_slots) >= 2 else (0.025 if len(ol_out_slots) == 1 else 0.0)
        wr_cluster_run_shift = 0.036 if wr_te_out_cnt >= 2 else 0.0
        front7_out_rush_tilt = min(0.030, 0.012 * opp_dl_lb_out_cnt)
        rush_eff_tilt = float(np.clip((rush_epa - lg_rush_epa) * 0.22 + front7_out_rush_tilt, -0.04, 0.055))
        eff_pass_rate = float(
            np.clip(
                shrunk_pass_rate
                - 0.032
                - wr_cluster_run_shift
                - rush_eff_tilt
                - outdoor_wind_run_tilt
                + cm_proe_tilt
                + corp_pass_delta
                + jev_pass_tilt
                + motif_neutral_proe_tilt
                + 0.08 * rz_proe_val
                + ov_proe_delta,
                0.34,
                0.72,
            )
        )

        run_tot = 1.0 - eff_pass_rate
        outside_share = float(np.clip(0.36 + 0.26 * float(ftn_o.get("motion_rate", 0.50)) - 0.10 * (1 if len(ol_out_slots) >= 2 else 0), 0.28, 0.58))
        p_inside_run = run_tot * (1.0 - outside_share)
        p_outside_run = run_tot * outside_share

        press_ans_quick_lift = float(np.clip(own_press_answer * 0.18, -0.025, 0.025))
        wind_deep_trim = (0.0022 * max(0.0, float(wind_mph) - 10.0)) if not is_indoor else 0.0
        scr_sh = float(np.clip(float(ftn_o.get("screen_rate", 0.10)) + 0.35 * ol_quick_shift + 0.30 * max(0.0, press_ans_quick_lift), 0.06, 0.22))
        deep_sh = float(
            np.clip(
                float(off.get("deep_pass_share", 0.12))
                - 0.45 * ol_quick_shift
                - wind_deep_trim
                + nov28_qb_agg_tilt
                + motif_expl_deep_tilt
                + (0.025 if opp_cb_s_out_cnt >= 2 else 0.0),
                0.04,
                0.25,
            )
        )
        quick_sh = float(np.clip(float(off.get("quick_pass_share", 0.46)) - scr_sh + 0.65 * ol_quick_shift + press_ans_quick_lift, 0.24, 0.58))
        inter_sh = max(0.14, 1.0 - (scr_sh + deep_sh + quick_sh))
        pass_norm = scr_sh + deep_sh + quick_sh + inter_sh
        concept_probs = np.array([
            p_inside_run,
            p_outside_run,
            eff_pass_rate * (quick_sh / pass_norm),
            eff_pass_rate * (scr_sh / pass_norm),
            eff_pass_rate * (inter_sh / pass_norm),
            eff_pass_rate * (deep_sh / pass_norm),
        ], dtype=np.float64)
        concept_probs /= np.sum(concept_probs)

        creeper_r = float(np.clip(0.14 + 0.25 * (opp_dime_r - 0.15), 0.08, 0.24))
        rem_shell = max(0.14, 1.0 - opp_dime_r - 0.55 * opp_blitz_r - creeper_r)
        nickel_r = rem_shell * 0.58
        single_man_r = rem_shell * 0.42
        heavy_blitz_r = 0.55 * opp_blitz_r
        shell_probs = np.array([opp_dime_r, nickel_r, single_man_r, creeper_r, heavy_blitz_r], dtype=np.float64)
        shell_probs /= np.sum(shell_probs)

        ref_dpi_crew = (
            float(ref_row_matched.get("defensive_pass_interference_per_game", 1.14))
            if ref_row_matched is not None
            else None
        )
        eff_crew_dpi = (
            float(crew_dpi_per_game)
            if crew_dpi_per_game is not None
            else (
                ref_dpi_crew
                if ref_dpi_crew is not None
                else (float(live_w12_wx.get("crew_dpi_per_game", 1.14)) if live_w12_wx else 1.14)
            )
        )
        dpi_info = compute_dpi_spot_foul_cannibalization(
            crew_dpi_per_game=eff_crew_dpi,
            qb_adot_yds=float(off.get("adot", 7.8)),
            opp_man_coverage_rate=float(single_man_r + heavy_blitz_r),
            wr_air_yards_share=0.36,
        )

        rz_raw = float(off.get("rz_td_rate", 0.56))
        rb_rz = compute_rao_blackwell_shrunk_efficiency(
            realized_binary_outcomes=[rz_raw] * int(max(4, gp * 3)),
            conditional_expected_probs=[0.565] * int(max(4, gp * 3)),
            prior_mean=0.565,
            prior_k=12.0,
        )

        # Stadium 6-rung total points environment + outdoor aerodynamic & wet-ball drag (`RK4` wind + cold air density + rain)
        stadium_tot_adj = float(stadium_phys.get("net_total_points_adjustment", 0.0))
        acoustic_hfa_pts = float(stadium_phys.get("rung6_acoustic_home_margin_pts", 0.35))
        wet_ball_ypc_pen = (
            (0.28 + 0.002 * max(0.0, float(humidity_pct) - 60.0))
            if (not is_indoor and precip_active_flag)
            else 0.0
        )
        wet_ball_comp_pen = 0.0085 if (not is_indoor and precip_active_flag) else 0.0
        outdoor_aero_ypc_pen = (
            0.036 * max(0.0, float(wind_mph) - 6.0) + 0.011 * max(0.0, 50.0 - float(temp_f)) + wet_ball_ypc_pen
            if not is_indoor
            else 0.0
        )
        outdoor_aero_comp_pen = (
            0.0016 * max(0.0, float(wind_mph) - 8.0) + 0.0004 * max(0.0, 48.0 - float(temp_f)) + wet_ball_comp_pen
            if not is_indoor
            else 0.0
        )

        glare_pen = max(0.0, float(solar_glare_west_axis_penalty))
        s1_epa_delta = 0.0
        s1_comp_delta = 0.0
        if stage1_prior_coupling is not None:
            s1_epa_delta = float(
                np.clip(float(stage1_prior_coupling.get(f"{side_key_s}_epa_delta", 0.0)), -0.045, 0.045)
            )
            s1_comp_delta = float(
                np.clip(float(stage1_prior_coupling.get(f"{side_key_s}_comp_pct_delta", 0.0)), -0.025, 0.025)
            )

        # Kaplan-Meier / Penalized Cox Return-to-Play survival hazard modulation for Questionable starters
        q_surv_hazard_mult = float(np.clip(0.62 + 0.50 * survival_still_out_1wk, 0.50, 1.45))
        eff_tm_q_ol = float(tm_q_ol) * q_surv_hazard_mult
        eff_opp_q_def = float(opp_q_def) * q_surv_hazard_mult
        tm_q_skill_cnt = sum(
            1 for qp in questionable_players
            if _display_team(str(qp.get("team", ""))) == tm_disp
            and str(qp.get("position", "")).upper() in {"WR", "TE", "RB", "QB"}
        )
        tm_surv_exp = ((surv_doc.get("team_week12_injury_exposures") or {}).get(tm_disp) or {})
        surv_exp_count = float(tm_surv_exp.get("active_or_questionable_spells", tm_q_skill_cnt + tm_q_ol) or 0.0)
        wov2_survival_epa_delta = float(
            np.clip(-0.0022 * max(float(tm_q_skill_cnt + tm_q_ol), 0.35 * surv_exp_count) * (survival_still_out_1wk - 0.55), -0.012, 0.008)
        )

        backup_qb_share = max(0.0, min(1.0, 1.0 - float(p_qb1)))
        base_comp_pct = float(np.clip(
            0.55 * float(off.get("comp_pct", 0.639))
            + 0.45 * float(opp_def.get("def_comp_allowed", 0.639))
            + 0.005 * stadium_tot_adj
            + 0.018 * (float(qb_mix["mixture_epa_per_dropback"]) - 0.02)
            - 0.024 * backup_qb_share
            - 0.011 * min(3, wr_te_out_cnt)
            + (0.010 if opp_cb_s_out_cnt >= 2 else 0.0)
            - 0.018 * glare_pen
            - outdoor_aero_comp_pen
            + 0.35 * motif_wx_cpoe_delta
            + nov28_3d_comp_tilt
            + float(np.clip(own_press_answer * 0.025, -0.012, 0.012))
            + s1_comp_delta,
            0.48, 0.74
        ))

        base_ypc_pass = float(np.clip(
            0.55 * float(off.get("yds_per_comp", 11.14))
            + 0.45 * float(opp_def.get("def_ypc_allowed", 11.14))
            + 1.55 * split_net_pass_epa
            + 1.15 * (float(qb_mix["mixture_epa_per_dropback"]) - 0.02)
            + sep_bonus_yds
            + 0.65 * dime_epa_mod
            + 0.06 * stadium_tot_adj
            - outdoor_aero_ypc_pen
            + nov28_yac_ypc_tilt
            + motif_expl_ypc_tilt
            + corp_ypa_delta
            - 0.42 * min(2, wr_te_out_cnt)
            + 0.18 * min(2, opp_cb_s_out_cnt),
            8.4, 13.7
        ))

        base_rush_ypc = float(np.clip(
            0.52 * float(off.get("dsg_rush_ypc", 4.09))
            + 0.48 * float(opp_def.get("def_rush_ypc_allowed", 4.09))
            + 1.40 * split_net_rush_epa
            + corp_rypc_delta
            + motif_uf_rypc_tilt
            - 0.14 * len(ol_out_slots)
            - 0.05 * eff_tm_q_ol
            + 0.12 * min(3, opp_dl_lb_out_cnt)
            + 0.05 * min(3.0, eff_opp_q_def),
            3.15, 5.25
        ))

        olcc_press_add = float(olcc.get("superlinear_pressure_hazard_add", olcc.get("contagion_pressure_add", 0.012 * len(ol_out_slots))))
        weak_link_pen = float(frailty_pocket.get("weak_link_penalty_vs_mean5", 0.0))
        press_ans_sack_relief = float(np.clip(own_press_answer * 0.045, -0.008, 0.010))
        dc_press_sack_add = float(np.clip(0.065 * (opp_dc_press_proxy - 0.145), -0.012, 0.016))
        base_sack_rate = float(np.clip(
            0.50 * float(off.get("sack_rate_allowed", 0.0606))
            + 0.50 * float(opp_def.get("def_sack_rate", 0.0606))
            + 0.30 * olcc_press_add
            + 0.45 * weak_link_pen
            + 0.004 * eff_tm_q_ol
            + 0.014 * backup_qb_share
            + 0.08 * opp_blitz_ov
            + dc_press_sack_add
            + corp_sack_adj
            + jev_press_sack_tilt
            - press_ans_sack_relief
            - 0.005 * min(3, opp_dl_lb_out_cnt),
            0.025, 0.155
        ))

        pbp_int_r = float(off.get("int_rate", 0.0223))
        twp_r = float(ftn_o.get("twp_rate", 0.028))
        base_int_rate = float(np.clip(
            0.58 * pbp_int_r + 0.24 * (twp_r * 0.78) + 0.18 * 0.0223
            + 0.004 * backup_qb_share
            + (0.0025 if not is_indoor and wind_mph >= 14.0 else 0.0)
            + 0.10 * max(0.0, nov28_qb_agg_tilt)
            + 0.0035 * glare_pen,
            0.010, 0.048
        ))

        batted_info = compute_hierarchical_batted_pass_rate(
            pass_attempts=max(60.0, gp * 32.0),
            batted_balls=max(1.0, gp * 0.62),
            iay_per_att=float(off.get("adot", 7.8)),
            pocket_time_sec=2.68,
            rpo_pa_share=float(ftn_o.get("pa_rate", 0.24)) + float(ftn_o.get("rpo_rate", 0.09)),
        )

        # Causal PBP non-kneel QB rushing rate & YPC (separating true scrambles/rushes from kneeldowns!)
        qb_pbp_r = feats["qb_pbp_rush_map"].get((tm, qb_ab))
        if qb_pbp_r is not None:
            q_logs = feats["player_logs_by_name"].get(qb_nm, [])
            q_db = max(35.0, sum(x["attempts"] + x["sacks_suffered"] for x in q_logs))
            nk_r = float(qb_pbp_r["non_kneel_rushes"])
            nk_ypc = float(qb_pbp_r["non_kneel_ypc"])
            scramble_rate = float(np.clip((nk_r + 3.0 * 0.045 * 35.0) / (q_db + 3.0 * 35.0), 0.012, 0.125))
            scramble_ypc = float(np.clip((nk_r * nk_ypc + 6.0 * 4.8) / (nk_r + 6.0), 2.6, 9.2))
        else:
            q_logs = feats["player_logs_by_name"].get(qb_nm, [])
            q_gp = max(1, len(q_logs))
            q_rush_y_pg = sum(x["rushing_yards"] for x in q_logs) / float(q_gp) if q_logs else 8.5
            q_car_pg = sum(x["carries"] for x in q_logs) / float(q_gp) if q_logs else 2.4
            true_scr_pg = max(0.55, q_car_pg - 0.70)
            scramble_rate = float(np.clip(true_scr_pg / 35.0, 0.012, 0.125))
            scramble_ypc = float(np.clip((q_rush_y_pg + 0.75) / max(0.8, true_scr_pg), 2.8, 9.2))

        ko_info = compute_dynamic_kickoff_wind_field_position(
            wind_mph=0.0 if is_indoor else float(wind_mph),
            is_dome=bool(is_indoor),
            temp_f=70.0 if is_indoor else float(temp_f),
        )
        own_start_yd = float(ko_info.get("expected_start_yardline_own", 30.3))
        kickoff_yl_100 = float(np.clip(100.0 - own_start_yd + motif_ko_yl100_shift, 64.5, 74.5))

        # BDB25 Dome Road Silent-Count Pre-Snap Penalty Rate + Assigned Referee Crew Tendency (`0.0` when unassigned)
        ref_pre_delta = 0.0
        ref_hold_delta = 0.0
        if ref_row_matched is not None:
            lg_base = ref_tend_doc.get("league_baselines_2018_2026") or {}
            lg_hold_pg = float(lg_base.get("offensive_holding_per_game", 1.88) or 1.88)
            eb_hold_pg = float(ref_row_matched.get("eb_shrunk_offensive_holding_per_game", lg_hold_pg))
            fs_pg = float(ref_row_matched.get("false_start_per_game", 2.38))
            aw_hm_bias = float(ref_row_matched.get("eb_shrunk_away_minus_home_penalties_per_game", 0.30)) - float(
                lg_base.get("away_minus_home_penalties_per_game", 0.30) or 0.30
            )
            side_bias_pen = (0.5 * aw_hm_bias / 64.0) if (not is_home) else (-0.5 * aw_hm_bias / 64.0)
            ref_hold_delta = float(np.clip((eb_hold_pg - lg_hold_pg) / 64.0 + 0.5 * side_bias_pen, -0.012, 0.015))
            ref_pre_delta = float(np.clip((fs_pg - 2.38) / 64.0 + side_bias_pen, -0.012, 0.015))

        pre_snap_pen_rate = float(
            np.clip(0.026 + (0.011 if (not is_home and is_indoor) else 0.0) + 0.004 * len(ol_out_slots) + ref_pre_delta, 0.010, 0.068)
        )
        off_hold_pen_rate = float(np.clip(0.022 + 0.005 * len(ol_out_slots) + ref_hold_delta, 0.008, 0.062))

        hfa_epa_bonus = (0.010 + 0.014 * acoustic_hfa_pts) if is_home else (-0.003 * min(2.0, tz_shift_h / 2.0))

        # DSOH (`BK-480`) precomputed oxygen-debt YPC boost for extended drives (`8+` snaps)
        dsoh_long_drive = compute_dsoh_defensive_oxygen_debt_hazard(
            trailing_3drive_def_snaps=26.0,
            altitude_m=alt_m,
            temp_f=70.0 if is_indoor else float(temp_f),
        )

        up_bridge_shift = 0.0
        if isinstance(coach_safe_upstream_bridge, Mapping):
            side_bkey = "home_epa_bridge_delta" if is_home else "away_epa_bridge_delta"
            up_bridge_shift = float(np.clip(float(coach_safe_upstream_bridge.get(side_bkey, 0.0)), -0.035, 0.035))

        qb_talent_epa_shift = 0.55 * (float(qb_mix["mixture_epa_per_dropback"]) - float(off.get("pass_epa", lg_pass_epa)))
        qb_talent_epa_shift = float(np.clip(qb_talent_epa_shift, -0.14, 0.08))

        raw_situational_epa_sum = (
            circadian_epa_delta
            + primetime_psych_epa
            + post_bye_focus_epa
            + def_hc_tax
            + hfa_epa_bonus
            + float(contact_load.get("net_epa_per_play_delta", 0.0)) * 0.50
        )
        wov2_learned_sit_delta = (wov2_learned_sit_scale - 1.0) * raw_situational_epa_sum

        holistic_epa_shift = (
            0.28 * (pgwe_prob - 0.50)
            + qb_talent_epa_shift
            + raw_situational_epa_sum
            + wov2_learned_sit_delta
            + wov2_survival_epa_delta
            + 0.40 * dime_epa_mod
            + up_bridge_shift
            + s1_epa_delta
            + cm_scripted_epa_tilt
            + nov28_qb_epa_tilt
            + motif_st_epa_tilt
            + motif_ridge_rank_tax_tilt
        )

        from intelligence.kernels.sovereign_v63_openjev2_gpm_firth_glicko2_imm_cascade_survival import (
            bk575_presim_exact_shapley_pillar_attribution,
        )

        presim_shapley = bk575_presim_exact_shapley_pillar_attribution(
            pillar_names=[
                "pgwe_play_grade",
                "circadian_body_clock",
                "primetime_psychology",
                "post_bye_focus",
                "coaching_tree_tax",
                "stadium_acoustic_hfa",
                "rams_dime_robber",
                "contact_load_fatigue",
                "stage1_v63_coupled_prior",
                "motif_st_and_ridge_rank_tax",
            ],
            pillar_values=[
                float(pgwe_prob),
                float(circadian_epa_delta),
                float(primetime_psych_epa),
                float(post_bye_focus_epa),
                float(def_hc_tax),
                float(hfa_epa_bonus),
                float(dime_epa_mod),
                float(contact_load.get("net_epa_per_play_delta", 0.0)),
                float(up_bridge_shift + s1_epa_delta + cm_scripted_epa_tilt + nov28_qb_epa_tilt + qb_talent_epa_shift + wov2_learned_sit_delta + wov2_survival_epa_delta),
                float(motif_st_epa_tilt + motif_ridge_rank_tax_tilt),
            ],
            pillar_weights=[0.28, 1.0, 1.0, 1.0, 1.0, 1.0, 0.40, 0.50, 1.0, 1.0],
            background_means=[0.50, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
            intercept=0.0,
        )

        eff_trail_shift = float(np.clip(float(off.get("trail_pass_shift", 0.16)) + script_elast_delta, 0.05, 0.30))
        eff_lead_shift = float(np.clip(float(off.get("lead_run_shift", 0.16)) + script_elast_delta, 0.05, 0.30))
        eff_pace_sec = float(
            np.clip(
                35.8 - 4.4 * float(ftn_o.get("no_huddle_rate", 0.08)) + corp_pace_adj + ov_pace_delta,
                28.5,
                39.5,
            )
        )
        eff_rz_td = float(
            np.clip(
                float(rb_rz.get("rao_blackwell_posterior", rz_raw))
                + corp_rz_td_delta
                + cm_rz_td_delta
                + 0.12 * rz_proe_val,
                0.30,
                0.88,
            )
        )

        return {
            "team": tm_disp,
            "norm_team": tm,
            "qb1_name": qb_nm,
            "presim_shapley_waterfall": presim_shapley,
            "qb_posterior": qb_post,
            "qb_mixture": qb_mix,
            "coach_tau_hat": round(coach_tau_hat, 4),
            "script_elasticity_beta": round(beta_script, 4),
            "opp_dc_pressure_proxy": round(opp_dc_press_proxy, 4),
            "pressure_answer_delta": round(own_press_answer, 4),
            "rz_proe": round(rz_proe_val, 4),
            "rz_td_delta_applied": round(cm_rz_td_delta, 5),
            "coach_mind_applied": cm_prof,
            "nov28_analytics_priors": {
                "qb_epa_tilt": round(nov28_qb_epa_tilt, 5),
                "qb_aggressiveness_tilt": round(nov28_qb_agg_tilt, 5),
                "receiver_yac_ypc_tilt": round(nov28_yac_ypc_tilt, 4),
                "receiver_3d_comp_tilt": round(nov28_3d_comp_tilt, 5),
            },
            "motif_nov28_sweep_side": motif_side,
            "motif_neutral_proe_pass_tilt": round(motif_neutral_proe_tilt, 5),
            "st_fg_prob_tilt": round(motif_st_fg_tilt, 5),
            "jev_team_state_tilts": jev_tm_summary,
            "pgwe_win_grade": round(pgwe_prob, 4),
            "split_net_pass_epa": round(split_net_pass_epa, 4),
            "split_net_rush_epa": round(split_net_rush_epa, 4),
            "holistic_epa_shift": round(holistic_epa_shift, 5),
            "wov2_side_deltas": {
                "michels_shrinkage": round(michels_shrinkage, 4),
                "learned_situational_epa_delta": round(wov2_learned_sit_delta, 6),
                "survival_epa_delta": round(wov2_survival_epa_delta, 6),
                "ref_pre_snap_delta": round(ref_pre_delta, 5),
                "ref_hold_delta": round(ref_hold_delta, 5),
                "qb_regime_sd_mult": round(qb_reg_sd_mult, 4),
            },
            "concept_probs": concept_probs.tolist(),
            "opp_shell_probs": shell_probs.tolist(),
            "trail_pass_shift": round(eff_trail_shift, 4),
            "lead_run_shift": round(eff_lead_shift, 4),
            "base_comp_pct": round(base_comp_pct, 4),
            "base_ypc_pass": round(base_ypc_pass, 3),
            "base_rush_ypc": round(base_rush_ypc, 3),
            "base_sack_rate": round(base_sack_rate, 4),
            "base_int_rate": round(base_int_rate, 4),
            "batted_pass_rate": round(float(batted_info.get("posterior_batted_rate", 0.019)), 4),
            "dpi_per_pass_prob": round(float(np.clip(float(dpi_info.get("expected_team_dpi_flags", 0.62)) / 34.0, 0.008, 0.035)), 4),
            "pre_snap_pen_rate": round(pre_snap_pen_rate, 4),
            "off_hold_pen_rate": round(off_hold_pen_rate, 4),
            "scramble_rate": round(scramble_rate, 4),
            "scramble_ypc": round(scramble_ypc, 3),
            "sneak_rate": round(float(ftn_o.get("sneak_rate", 0.012)), 4),
            "kickoff_yl_100": round(kickoff_yl_100, 2),
            "neutral_pace_sec": round(eff_pace_sec, 2),
            "rz_td_efficiency": round(eff_rz_td, 4),
            "progression_entropy_bits": round(float(ftn_o.get("progression_entropy_bits", 0.68)), 4),
            "swdr_pa_vs_obvious_ratio": round(swdr_ratio, 3),
            "opener_tree_mult": round(opener_tree_mult, 3),
            "glycogen_tank_init": round(glycogen_tank_init, 4),
            "dsoh_ypc_boost": round(float(dsoh_long_drive.get("expected_ypc_boost", 0.22)), 4),
            "circadian_body_clock_hour": round(body_clock_24, 2),
            "circadian_epa_delta": round(circadian_epa_delta, 4),
            "ol_out_slots": ol_out_slots,
            "olcc_contagion": olcc,
            "frailty_pocket": frailty_pocket,
            "rams_dime_counter": {
                "dime_share": round(opp_dime_r, 4),
                "net_dropback_epa_adjustment": round(dime_epa_mod, 5),
            },
            "ghostbusters_redepe_summary": {
                "redepe_value": round(float(ghost_cov.get("redepe_expected_epa_saved", 0.0)), 4),
                "bdb27_sep_yds": round(float(bdb27_kin.get("shrunk_posterior_sep_yds", 2.95)), 3),
            },
            "wr_te_out_cnt": wr_te_out_cnt,
            "opp_dl_lb_out_cnt": opp_dl_lb_out_cnt,
            "opp_cb_s_out_cnt": opp_cb_s_out_cnt,
            "eff_pass_rate": round(eff_pass_rate, 5),
            "playoff_leverage": round(float(pl_lev), 4),
            "stadium_physics": stadium_phys,
            "is_artificial_turf": is_artificial_turf,
            "coaching_override_applied": own_coach_ov,
        }

    away_prof = _build_side_profile(
        aw, hm, False, away_rest_days, home_rest_days, away_prev_ot, home_prev_ot, away_qb1_name, away_qb1_prob_starts, playoff_leverage_away
    )
    home_prof = _build_side_profile(
        hm, aw, True, home_rest_days, away_rest_days, home_prev_ot, away_prev_ot, home_qb1_name, home_qb1_prob_starts, playoff_leverage_home
    )

    if "ko_2026" not in _WAVE_AH_KO_CACHE:
        try:
            from intelligence.models.wave_ah_empirical_backtests_and_live_connectors_v54 import (
                compute_era_kickoff_net_ep,
            )
            _WAVE_AH_KO_CACHE["ko_2026"] = compute_era_kickoff_net_ep(6.0, 2.0, era="dynamic_2025_2026_35yd")
        except Exception:
            _WAVE_AH_KO_CACHE["ko_2026"] = {"era": "dynamic_2025_2026_35yd", "net_next_possession_ep": 5.8339}
    wave_ah_ko = _WAVE_AH_KO_CACHE["ko_2026"]

    player_upstream_priors: Dict[str, Any] = {}
    if gse_213_athlete_priors is not None:
        player_upstream_priors["gse_213_athlete_priors"] = dict(gse_213_athlete_priors)
    if isinstance(corpus_non_epa_scalars, Mapping) and "player_target_and_carry_multipliers" in corpus_non_epa_scalars:
        player_upstream_priors["player_target_and_carry_multipliers"] = dict(
            corpus_non_epa_scalars.get("player_target_and_carry_multipliers") or {}
        )

    out_tensor: Dict[str, Any] = {
        "schema": "sovereign_v61_holistic_coach_first_tensor_v2",
        "zero_bookmaker_pre_stage5_seal_sha256": zero_book_seal,
        "causal_max_week_used": causal_max_w,
        "pbp_source": feats["pbp_source"],
        "ftn_source": feats["ftn_source"],
        "wave_ah_bk417_dynamic_kickoff_ep": wave_ah_ko,
        "motif_nov28_sweep_signals": motif_sweep_signals,
        "wiring_order_v2_tensor_coupling": {
            "zero_bookmaker_verified": True,
            "michels_null_pipeline_promoted": bool(michels_promoted),
            "michels_shrinkage": round(michels_shrinkage, 4),
            "js1_positive_part_stein_factor": round(js1_stein_factor, 5),
            "learned_situational_scale": round(wov2_learned_sit_scale, 5),
            "prior_season_weight": round(prior_season_w, 4),
            "prior_n0_games": round(prior_n0_games, 3),
            "support_floor_pass": bool(support_floor_pass),
            "empirical_still_out_after_1wk_prob": round(survival_still_out_1wk, 5),
            "yardstick_arms_passed_gse": int(yardstick_gse_arms),
            "referee_assignment_status": (
                "ASSIGNED_CREW_APPLIED" if ref_row_matched is not None else "HONEST_EMPTY_UNPOSTED_PREGAME"
            ),
            "away_qb_talent_sd": away_prof["qb_mixture"]["mixture_talent_sd"],
            "home_qb_talent_sd": home_prof["qb_mixture"]["mixture_talent_sd"],
        },
        "coach_safe_upstream_bridge_applied": bool(
            coach_safe_upstream_bridge or coach_mind_upstream_priors or corpus_non_epa_scalars or jev_state_tensor
        ),
        "coaching_modules_loaded": nov28_bundle["coach_modules_loaded"],
        "nov28_analytics_files_loaded": nov28_bundle["nov28_files_loaded"],
        "week12_live_multifeed_weather": live_w12_wx,
        "weather_override_active": bool(
            weather_override
            or caller_passed_is_indoor
            or caller_passed_temp_f
            or caller_passed_wind_mph
            or caller_passed_humidity
            or caller_passed_precip
        ),
        "week": int(week),
        "is_indoor": bool(is_indoor),
        "temp_f": float(temp_f),
        "humidity_pct": float(humidity_pct),
        "wind_mph": float(wind_mph),
        "precip_active": bool(precip_active_flag),
        "precip_prob_pct": round(float(eff_precip_prob_pct), 2),
        "altitude_m": alt_m,
        "away": away_prof,
        "home": home_prof,
    }
    if player_upstream_priors:
        out_tensor["player_upstream_priors"] = player_upstream_priors
    if jev_state_tensor is not None:
        out_tensor["jev_state_tensor_wired"] = True
    if stage1_prior_coupling is not None:
        out_tensor["stage1_and_v63_coupling_receipt"] = dict(stage1_prior_coupling)
    return out_tensor


# ---------------------------------------------------------------------------
# BK-552: Vectorized Full-Clock Snap-by-Snap Coach-First Simulator (Zero Vegas)
# + Rizzo (2019 Ch. 6 & Ex. 8.8) Antithetic Variates & Martingale Control Variates
# ---------------------------------------------------------------------------

_GAMMA_ANTITHETIC_LUT_CACHE: Dict[float, np.ndarray] = {}


def _antithetic_gamma_unit(shape: float, u_vec: np.ndarray) -> np.ndarray:
    """Exact mean-preserving inverse-CDF Gamma(shape, 1) lookup on antithetic uniforms."""
    from scipy.special import gammaincinv

    key = round(float(shape), 4)
    lut = _GAMMA_ANTITHETIC_LUT_CACHE.get(key)
    if lut is None:
        grid_n = 32768
        u_grid = (np.arange(grid_n, dtype=np.float64) + 0.5) / float(grid_n)
        raw_lut = np.asarray(gammaincinv(key, u_grid), dtype=np.float64)
        raw_lut *= key / max(1e-12, float(np.mean(raw_lut)))
        _GAMMA_ANTITHETIC_LUT_CACHE[key] = raw_lut
        lut = raw_lut
    grid_n = len(lut)
    idx = np.clip(np.floor(u_vec * float(grid_n)).astype(np.int32), 0, grid_n - 1)
    return lut[idx]


class _AntitheticPairedRNG:
    """
    Deterministic Rizzo (2019 Ch. 6) antithetic variate RNG wrapper pairing world `k`
    (`0..m_half-1`) with its exact antithetic mirror `k + m_half` across `2 * m_half` worlds.
    """

    def __init__(self, base_rng: np.random.Generator, m_half: int) -> None:
        self._rng = base_rng
        self._m_half = int(m_half)
        self._n = 2 * self._m_half

    def random(self, size: Any = None) -> Any:
        if size == self._n:
            u_half = self._rng.random(self._m_half)
            return np.concatenate([u_half, 1.0 - u_half])
        return self._rng.random(size=size)

    def uniform(self, low: Any = 0.0, high: Any = 1.0, size: Any = None) -> Any:
        if size == self._n:
            u = self.random(self._n)
            return low + (high - low) * u
        return self._rng.uniform(low, high, size=size)

    def normal(self, loc: Any = 0.0, scale: Any = 1.0, size: Any = None) -> Any:
        if size == self._n:
            z_half = self._rng.normal(0.0, 1.0, size=self._m_half)
            return loc + scale * np.concatenate([z_half, -z_half])
        return self._rng.normal(loc, scale, size=size)

    def standard_t(self, df: Any, size: Any = None) -> Any:
        if size == self._n:
            t_half = self._rng.standard_t(df, size=self._m_half)
            return np.concatenate([t_half, -t_half])
        return self._rng.standard_t(df, size=size)

    def integers(self, low: Any, high: Any = None, size: Any = None, **kwargs: Any) -> Any:
        if size == self._n and low == 0 and high == 2:
            b_half = self._rng.integers(0, 2, size=self._m_half, **kwargs)
            return np.concatenate([b_half, 1 - b_half])
        return self._rng.integers(low, high=high, size=size, **kwargs)

    def exponential(self, scale: Any = 1.0, size: Any = None) -> Any:
        if size == self._n:
            u = self.random(self._n)
            return -np.log(np.clip(u, 1e-12, 1.0)) * scale
        return self._rng.exponential(scale=scale, size=size)

    def gamma(self, shape: Any, scale: Any = 1.0, size: Any = None) -> Any:
        if size == self._n and np.ndim(shape) == 0:
            u = self.random(self._n)
            return _antithetic_gamma_unit(float(shape), u) * scale
        return self._rng.gamma(shape, scale=scale, size=size)


def _fit_ridge_cv_beta(c_train: np.ndarray, y_train: np.ndarray, ridge_l2: float = 1e-4) -> np.ndarray:
    """Fit ridge-stabilized OLS slope on zero-mean control variate matrix `c_train`."""
    if c_train.shape[0] <= c_train.shape[1] + 2:
        return np.zeros(c_train.shape[1], dtype=np.float64)
    c_cent = c_train - np.mean(c_train, axis=0, keepdims=True)
    y_cent = y_train - float(np.mean(y_train))
    col_var = np.var(c_cent, axis=0)
    active_cols = col_var > 1e-12
    beta = np.zeros(c_train.shape[1], dtype=np.float64)
    if not np.any(active_cols):
        return beta
    c_act = c_cent[:, active_cols]
    scale = np.sqrt(col_var[active_cols])
    c_std = c_act / scale
    gram = (c_std.T @ c_std) / float(c_std.shape[0]) + ridge_l2 * np.eye(c_std.shape[1], dtype=np.float64)
    rhs = (c_std.T @ y_cent) / float(c_std.shape[0])
    beta_std = np.linalg.solve(gram, rhs)
    beta[active_cols] = beta_std / scale
    return beta


def _eval_single_target_rizzo_vr(
    y: np.ndarray,
    cv_mat: np.ndarray,
    *,
    antithetic_enabled: bool,
) -> Dict[str, float]:
    """
    2-fold cross-fitted Rizzo (2019 Ch. 6) variance reduction estimator preserving exact
    finite-sample unbiasedness E[theta_hat_CV] = theta because E[C] = 0 analytically and
    beta_hat is fit strictly out-of-fold.
    """
    n = int(y.shape[0])
    if not antithetic_enabled or n < 8 or (n % 2 != 0):
        v_plain = float(np.var(y, ddof=1)) / max(1.0, float(n))
        se_plain = float(np.sqrt(max(0.0, v_plain)))
        mu = float(np.mean(y))
        return {
            "plain_se": se_plain,
            "anti_se": se_plain,
            "anti_cv_se": se_plain,
            "anti_red_pct": 0.0,
            "cv_red_pct": 0.0,
            "combined_red_pct": 0.0,
            "cv_adjusted_mean": mu,
        }

    m_half = n // 2
    y1 = y[:m_half]
    y2 = y[m_half:]
    c1 = cv_mat[:m_half]
    c2 = cv_mat[m_half:]

    # Exact marginal variance across the two symmetric halves -> n-world plain i.i.d. benchmark
    sigma2_plain = 0.5 * (float(np.var(y1, ddof=1)) + float(np.var(y2, ddof=1)))
    var_plain = sigma2_plain / float(n)
    se_plain = float(np.sqrt(max(0.0, var_plain)))

    # Antithetic pair means (m_half independent pairs = n worlds)
    y_pair = 0.5 * (y1 + y2)
    c_pair = 0.5 * (c1 + c2)
    var_anti = float(np.var(y_pair, ddof=1)) / float(m_half) if m_half > 1 else var_plain
    se_anti = float(np.sqrt(max(0.0, var_anti)))
    anti_red_pct = 100.0 * (1.0 - var_anti / max(1e-15, var_plain))

    # 2-fold cross-fitting across independent indices 0..m_A-1 and m_A..m_half-1
    m_a = m_half // 2
    m_b = m_half - m_a

    # Control-variate-only variance reduction on i.i.d. half 1 + half 2 separately (cross-fitted)
    b1_a = _fit_ridge_cv_beta(c1[:m_a], y1[:m_a])
    b1_b = _fit_ridge_cv_beta(c1[m_a:], y1[m_a:])
    r1_a = y1[:m_a] - c1[:m_a] @ b1_b
    r1_b = y1[m_a:] - c1[m_a:] @ b1_a
    b2_a = _fit_ridge_cv_beta(c2[:m_a], y2[:m_a])
    b2_b = _fit_ridge_cv_beta(c2[m_a:], y2[m_a:])
    r2_a = y2[:m_a] - c2[:m_a] @ b2_b
    r2_b = y2[m_a:] - c2[m_a:] @ b2_a
    sigma2_cv_only = 0.25 * (
        float(np.var(r1_a, ddof=1))
        + float(np.var(r1_b, ddof=1))
        + float(np.var(r2_a, ddof=1))
        + float(np.var(r2_b, ddof=1))
    )
    var_cv_only = sigma2_cv_only / float(n)
    cv_red_pct = 100.0 * (1.0 - var_cv_only / max(1e-15, var_plain))

    # Combined Antithetic + Cross-Fitted Control Variate estimator on independent pair means
    bp_a = _fit_ridge_cv_beta(c_pair[:m_a], y_pair[:m_a])
    bp_b = _fit_ridge_cv_beta(c_pair[m_a:], y_pair[m_a:])
    yp_adj_a = y_pair[:m_a] - c_pair[:m_a] @ bp_b
    yp_adj_b = y_pair[m_a:] - c_pair[m_a:] @ bp_a
    yp_adj = np.concatenate([yp_adj_a, yp_adj_b])
    var_comb = (
        float(m_a) * float(np.var(yp_adj_a, ddof=1)) + float(m_b) * float(np.var(yp_adj_b, ddof=1))
    ) / float(m_half * m_half)
    se_comb = float(np.sqrt(max(0.0, var_comb)))
    comb_red_pct = 100.0 * (1.0 - var_comb / max(1e-15, var_plain))

    return {
        "plain_se": se_plain,
        "anti_se": se_anti,
        "anti_cv_se": se_comb,
        "anti_red_pct": anti_red_pct,
        "cv_red_pct": cv_red_pct,
        "combined_red_pct": comb_red_pct,
        "cv_adjusted_mean": float(np.mean(yp_adj)),
    }


def _compute_rizzo_antithetic_and_cv_diagnostics(
    home_margin: np.ndarray,
    total_pts: np.ndarray,
    home_win_ind: np.ndarray,
    cv_mat: np.ndarray,
    *,
    antithetic_enabled: bool,
) -> Dict[str, Any]:
    """Build full Rizzo (2019 Ch. 6 & Ex. 8.8) variance-reduction receipt for 10,000-world runs."""
    n = int(home_margin.shape[0])
    m_pairs = (n // 2) if (antithetic_enabled and n >= 2 and n % 2 == 0) else 0
    m_diag = _eval_single_target_rizzo_vr(home_margin, cv_mat, antithetic_enabled=antithetic_enabled)
    t_diag = _eval_single_target_rizzo_vr(total_pts, cv_mat, antithetic_enabled=antithetic_enabled)
    w_diag = _eval_single_target_rizzo_vr(home_win_ind, cv_mat, antithetic_enabled=antithetic_enabled)
    return {
        "schema": "rizzo_2019_ch6_ex88_antithetic_martingale_cv_v1",
        "n_worlds": n,
        "n_antithetic_pairs": m_pairs,
        "antithetic_paired_rng_active": bool(antithetic_enabled and m_pairs > 0),
        "cross_fit_folds": 2,
        "zero_bookmaker_control_variates_count": int(cv_mat.shape[1]),
        "finite_sample_unbiased_guaranteed": True,
        "plain_mc_se_margin": round(m_diag["plain_se"], 6),
        "antithetic_mc_se_margin": round(m_diag["anti_se"], 6),
        "antithetic_cv_mc_se_margin": round(m_diag["anti_cv_se"], 6),
        "antithetic_variance_reduction_pct_margin": round(m_diag["anti_red_pct"], 3),
        "control_variate_variance_reduction_pct_margin": round(m_diag["cv_red_pct"], 3),
        "combined_variance_reduction_pct_margin": round(m_diag["combined_red_pct"], 3),
        "plain_mc_se_total": round(t_diag["plain_se"], 6),
        "antithetic_mc_se_total": round(t_diag["anti_se"], 6),
        "antithetic_cv_mc_se_total": round(t_diag["anti_cv_se"], 6),
        "antithetic_variance_reduction_pct_total": round(t_diag["anti_red_pct"], 3),
        "control_variate_variance_reduction_pct_total": round(t_diag["cv_red_pct"], 3),
        "combined_variance_reduction_pct_total": round(t_diag["combined_red_pct"], 3),
        "plain_mc_se_win_prob": round(w_diag["plain_se"], 6),
        "antithetic_mc_se_win_prob": round(w_diag["anti_se"], 6),
        "antithetic_cv_mc_se_win_prob": round(w_diag["anti_cv_se"], 6),
        "antithetic_variance_reduction_pct_win_prob": round(w_diag["anti_red_pct"], 3),
        "control_variate_variance_reduction_pct_win_prob": round(w_diag["cv_red_pct"], 3),
        "combined_variance_reduction_pct_win_prob": round(w_diag["combined_red_pct"], 3),
        "margin_mean_cv_adjusted": round(m_diag["cv_adjusted_mean"], 4),
        "total_mean_cv_adjusted": round(t_diag["cv_adjusted_mean"], 4),
        "home_win_prob_cv_adjusted": round(float(np.clip(w_diag["cv_adjusted_mean"], 0.001, 0.999)), 5),
        "forbid_delete1_jackknife_on_quantiles": True,
    }


def simulate_pure_coach_first_matchup(
    tensor: Mapping[str, Any],
    *,
    n_sims: int = 10000,
    seed: int = 20261125,
    jev_state_tensor: Mapping[str, Any] | None = None,
    coach_mind_upstream_priors: Mapping[str, Any] | None = None,
) -> Dict[str, Any]:
    """
    BK-552: Simulates `n_sims` full-clock NFL games with NFL Rule 4-3-2 OOB clock restarts,
    4-channel penalties, coffin-corner punts, GERV + WP-humility + playoff-leverage + tau_hat
    4th-down policy, modern 55+ yd FGs, 2-band concept-conditioned passing, exact TD conservation,
    Rizzo (2019 Ch. 6) antithetic variates + zero-mean martingale control variates, and coherent
    2026 Dual-Possession Overtime. Zero Vegas anchoring.
    """
    assert_zero_bookmaker_contamination_pre_stage5(tensor)
    if jev_state_tensor is not None:
        assert_zero_bookmaker_contamination_pre_stage5(jev_state_tensor)
    if coach_mind_upstream_priors is not None:
        assert_zero_bookmaker_contamination_pre_stage5(coach_mind_upstream_priors)

    base_rng = np.random.default_rng(int(seed))
    n = int(n_sims)
    antithetic_enabled = (n >= 2) and (n % 2 == 0)
    rng: Any = _AntitheticPairedRNG(base_rng, n // 2) if antithetic_enabled else base_rng
    aw_p = tensor["away"]
    hm_p = tensor["home"]
    is_indoor = bool(tensor["is_indoor"])
    wind_mph = 0.0 if is_indoor else float(tensor["wind_mph"])
    temp_f = 70.0 if is_indoor else float(tensor["temp_f"])
    alt_m = float(tensor.get("altitude_m", 120.0))

    # Residual-safe runtime coach_mind_upstream_priors & jev_state_tensor tilts:
    # Works identically whether priors were passed at compile time, at sim time, or at both (zero double-counting).
    rt_epa_add = np.zeros(2, dtype=np.float64)
    rt_pass_add = np.zeros(2, dtype=np.float64)
    rt_tau_add = np.zeros(2, dtype=np.float64)
    rt_pace_add = np.zeros(2, dtype=np.float64)
    rt_sack_add = np.zeros(2, dtype=np.float64)
    rt_elast_add = np.zeros(2, dtype=np.float64)
    rt_comp_add = np.zeros(2, dtype=np.float64)
    rt_rz_add = np.zeros(2, dtype=np.float64)

    if isinstance(coach_mind_upstream_priors, Mapping) and coach_mind_upstream_priors:
        for s_idx, (s_key, prof_s) in enumerate((("away", aw_p), ("home", hm_p))):
            opp_s_key = "home" if s_idx == 0 else "away"
            opp_prof_s = hm_p if s_idx == 0 else aw_p
            cm_rt = _extract_team_coach_mind_profile(
                coach_mind_upstream_priors,
                side_key=s_key,
                opp_side_key=opp_s_key,
                tm_disp=str(prof_s.get("team", "")),
                tm_norm=str(prof_s.get("norm_team", "")),
                opp_disp=str(opp_prof_s.get("team", "")),
                opp_norm=str(opp_prof_s.get("norm_team", "")),
                is_home=(s_idx == 1),
            )
            baked_cm = prof_s.get("coach_mind_applied") if isinstance(prof_s.get("coach_mind_applied"), Mapping) else {}
            rt_epa_add[s_idx] = float(cm_rt["scripted_epa_tilt"]) - float(baked_cm.get("scripted_epa_tilt", 0.0))
            rt_pass_add[s_idx] = (
                float(cm_rt["proe_tilt"]) + float(cm_rt["proe_delta"])
                - float(baked_cm.get("proe_tilt", 0.0)) - float(baked_cm.get("proe_delta", 0.0))
            )
            rt_pace_add[s_idx] = float(cm_rt["pace_sec_delta"]) - float(baked_cm.get("pace_sec_delta", 0.0))
            rt_rz_add[s_idx] = float(cm_rt["rz_td_delta"]) - float(baked_cm.get("rz_td_delta", 0.0))
            rt_tau_add[s_idx] = float(cm_rt["tau_hat_delta"]) - float(baked_cm.get("tau_hat_delta", 0.0))
            if cm_rt["tau_hat"] is not None and baked_cm.get("tau_hat") is None:
                rt_tau_add[s_idx] += 0.65 * (float(cm_rt["tau_hat"]) - float(prof_s.get("coach_tau_hat", 0.45)))
            elif cm_rt["tau_hat"] is not None and baked_cm.get("tau_hat") is not None:
                rt_tau_add[s_idx] += 0.65 * (float(cm_rt["tau_hat"]) - float(baked_cm["tau_hat"]))
            if cm_rt["script_elasticity"] is not None:
                prev_el = baked_cm.get("script_elasticity")
                if prev_el is None:
                    rt_elast_add[s_idx] = float(
                        np.clip((float(prof_s.get("script_elasticity_beta", -0.16)) - float(cm_rt["script_elasticity"])) * 0.08, -0.04, 0.04)
                    )
                else:
                    rt_elast_add[s_idx] = float(np.clip((float(prev_el) - float(cm_rt["script_elasticity"])) * 0.08, -0.04, 0.04))
            if cm_rt["opp_dc_pressure"] is not None:
                prev_dc = baked_cm.get("opp_dc_pressure")
                ref_dc = float(prev_dc) if prev_dc is not None else float(prof_s.get("opp_dc_pressure_proxy", 0.145))
                rt_sack_add[s_idx] += float(np.clip(0.065 * 0.60 * (float(cm_rt["opp_dc_pressure"]) - ref_dc), -0.015, 0.015))
            if cm_rt["pressure_answer"] is not None:
                prev_pa = baked_cm.get("pressure_answer")
                ref_pa = float(prev_pa) if prev_pa is not None else float(prof_s.get("pressure_answer_delta", 0.0))
                pa_diff = 0.60 * (float(cm_rt["pressure_answer"]) - ref_pa)
                rt_sack_add[s_idx] -= float(np.clip(0.045 * pa_diff, -0.010, 0.010))
                rt_comp_add[s_idx] += float(np.clip(0.025 * pa_diff, -0.012, 0.012))
            blitz_res = float(cm_rt["opp_def_blitz_delta"]) - float(baked_cm.get("opp_def_blitz_delta", 0.0))
            rt_sack_add[s_idx] += float(np.clip(blitz_res * 0.14, -0.025, 0.025))

    jev_state_trail_pass_d = np.zeros(2, dtype=np.float64)
    jev_state_neut_pass_d = np.zeros(2, dtype=np.float64)
    jev_state_lead_pass_d = np.zeros(2, dtype=np.float64)
    jev_state_trail_sack_d = np.zeros(2, dtype=np.float64)
    jev_state_neut_sack_d = np.zeros(2, dtype=np.float64)
    jev_state_lead_sack_d = np.zeros(2, dtype=np.float64)

    for s_idx, (s_key, prof_s) in enumerate((("away", aw_p), ("home", hm_p))):
        baked_jt = prof_s.get("jev_team_state_tilts") if isinstance(prof_s.get("jev_team_state_tilts"), Mapping) else {}
        if isinstance(jev_state_tensor, Mapping) and jev_state_tensor:
            eff_jt = _extract_team_jev_state_profile(
                jev_state_tensor,
                tm_disp=str(prof_s.get("team", "")),
                tm_norm=str(prof_s.get("norm_team", "")),
                side_key=s_key,
            )
            rt_pass_add[s_idx] += float(eff_jt["pass_tilt_applied"]) - float(baked_jt.get("pass_tilt_applied", 0.0))
            rt_sack_add[s_idx] += float(eff_jt["sack_tilt_applied"]) - float(baked_jt.get("sack_tilt_applied", 0.0))
        else:
            eff_jt = dict(baked_jt)

        if eff_jt.get("has_trail_state"):
            jev_state_trail_pass_d[s_idx] = float(eff_jt.get("trail_tilt_applied", 0.0))
        if eff_jt.get("has_lead_state"):
            jev_state_lead_pass_d[s_idx] = float(eff_jt.get("lead_tilt_applied", 0.0))
        if eff_jt.get("has_neutral_state") and eff_jt.get("has_by_team"):
            jev_state_neut_pass_d[s_idx] = float(
                np.clip((float(eff_jt.get("neutral_pass_prob", 0.54)) - float(eff_jt.get("pass_prob", 0.54))) * 0.35, -0.06, 0.06)
            )
        motif_nb_tilt = float(prof_s.get("motif_neutral_proe_pass_tilt", 0.0))
        jev_state_neut_pass_d[s_idx] = float(np.clip(jev_state_neut_pass_d[s_idx] + 0.60 * motif_nb_tilt, -0.065, 0.065))
        if eff_jt.get("has_by_state"):
            ov_pr = float(eff_jt.get("pressure_disruption_noul", 0.32))
            jev_state_trail_sack_d[s_idx] = float(np.clip((float(eff_jt.get("trail_pressure_noul", ov_pr)) - ov_pr) * 0.065, -0.015, 0.018))
            jev_state_neut_sack_d[s_idx] = float(np.clip((float(eff_jt.get("neutral_pressure_noul", ov_pr)) - ov_pr) * 0.065, -0.015, 0.018))
            jev_state_lead_sack_d[s_idx] = float(np.clip((float(eff_jt.get("lead_pressure_noul", ov_pr)) - ov_pr) * 0.065, -0.015, 0.018))

    aw_qb_sd = float(aw_p["qb_mixture"].get("mixture_talent_sd", aw_p["qb_posterior"].get("posterior_mean_sd", 0.065)))
    hm_qb_sd = float(hm_p["qb_mixture"].get("mixture_talent_sd", hm_p["qb_posterior"].get("posterior_mean_sd", 0.065)))
    aw_df = max(5.0, float(aw_p["qb_posterior"].get("df_nu", 85.0)))
    hm_df = max(5.0, float(hm_p["qb_posterior"].get("df_nu", 85.0)))
    raw_t_aw = rng.standard_t(aw_df, size=n)
    raw_t_hm = rng.standard_t(hm_df, size=n)
    aw_world_qb_epa = raw_t_aw * aw_qb_sd + float(aw_p["holistic_epa_shift"]) + rt_epa_add[0]
    hm_world_qb_epa = raw_t_hm * hm_qb_sd + float(hm_p["holistic_epa_shift"]) + rt_epa_add[1]
    env_tempo_shock = rng.normal(0.0, 1.15, size=n)

    # FG make LUT via `BK-544` + `6rung` stadium FG delta + outdoor cold/wind air-density physics
    fg_50_delta = 0.5 * (
        float(aw_p["stadium_physics"].get("fg_50plus_prob_delta", 0.0))
        + float(hm_p["stadium_physics"].get("fg_50plus_prob_delta", 0.0))
    )
    fg_lut = np.zeros(70, dtype=np.float64)
    alt_carry_bonus = 2.0 if alt_m >= 1200.0 else 0.0
    precip_active_sim = (not is_indoor) and bool(tensor.get("precip_active", False))
    precip_fg_pen = 0.018 if precip_active_sim else 0.0
    cold_fg_pen = 0.0 if is_indoor else (0.0014 * max(0.0, 55.0 - temp_f))
    wind_fg_pen_short = 0.0 if is_indoor else (0.0035 * max(0.0, wind_mph - 6.0))
    wind_fg_pen_mid = 0.0 if is_indoor else (0.0085 * max(0.0, wind_mph - 6.0))
    for dist in range(18, 66):
        eff_dist = max(18.0, float(dist) - alt_carry_bonus)
        if eff_dist <= 32.0:
            fg_lut[dist] = 0.975 if is_indoor else float(np.clip(0.975 - 0.35 * cold_fg_pen - 0.25 * wind_fg_pen_short - 0.50 * precip_fg_pen, 0.86, 0.98))
        elif eff_dist <= 39.0:
            fg_lut[dist] = 0.935 if is_indoor else float(np.clip(0.935 - 0.65 * cold_fg_pen - wind_fg_pen_short - 0.85 * precip_fg_pen, 0.75, 0.945))
        elif eff_dist <= 47.0:
            fg_lut[dist] = 0.855 if is_indoor else float(np.clip(0.840 - cold_fg_pen - wind_fg_pen_mid - precip_fg_pen, 0.58, 0.86))
        else:
            fg_info = compute_fg55_era_regime_shift_prior(eff_dist, season=2026, is_indoor=is_indoor, wind_mph=wind_mph)
            fg_lut[dist] = float(
                np.clip(
                    float(fg_info["modern_era_make_prob"]) + fg_50_delta - 1.25 * cold_fg_pen - 1.35 * precip_fg_pen - (0.0 if is_indoor else 0.004 * max(0.0, wind_mph - 10.0)),
                    0.12,
                    0.92,
                )
            )

    max_fg_dist = (
        60
        if (is_indoor or alt_m >= 1200.0)
        else (57 if (wind_mph < 12.0 and temp_f >= 45.0) else (54 if (wind_mph < 18.0 and temp_f >= 34.0) else 51))
    )

    # Cluster WP humility Shrinkage (`BK-499`) + GERV Endgame Resource Baseline (`BK-478`)
    wp_hum = compute_cluster_effective_sample_size_and_wp_humility(
        n_total_plays=14500, n_games=100, intra_game_corr_rho=0.815, wp_go=0.535, wp_kick_or_punt=0.495
    )
    humility_shrink = float(wp_hum.get("shrunk_wp_advantage", 0.025))
    gerv_ref = compute_gerv_endgame_resource_value(4, 2.0, 42.0, 180.0, 2)

    concept_mat = np.vstack([np.asarray(aw_p["concept_probs"], dtype=np.float64), np.asarray(hm_p["concept_probs"], dtype=np.float64)])
    for s_idx in (0, 1):
        if abs(rt_pass_add[s_idx]) > 1e-9:
            cur_p = float(np.sum(concept_mat[s_idx, 2:]))
            tgt_p = float(np.clip(cur_p + rt_pass_add[s_idx], 0.36, 0.74))
            r_sum = max(1e-6, float(np.sum(concept_mat[s_idx, :2])))
            p_sum = max(1e-6, cur_p)
            concept_mat[s_idx, :2] *= (1.0 - tgt_p) / r_sum
            concept_mat[s_idx, 2:] *= tgt_p / p_sum
            concept_mat[s_idx] /= np.sum(concept_mat[s_idx])

    shell_mat = np.vstack([np.asarray(aw_p["opp_shell_probs"], dtype=np.float64), np.asarray(hm_p["opp_shell_probs"], dtype=np.float64)])
    trail_shift = np.clip(np.array([float(aw_p["trail_pass_shift"]), float(hm_p["trail_pass_shift"])]) + rt_elast_add, 0.04, 0.32)
    lead_shift = np.clip(np.array([float(aw_p["lead_run_shift"]), float(hm_p["lead_run_shift"])]) + rt_elast_add, 0.04, 0.32)
    tau_hat_vec = np.clip(
        np.array([float(aw_p.get("coach_tau_hat", 0.45)), float(hm_p.get("coach_tau_hat", 0.45))]) + rt_tau_add,
        0.15,
        0.88,
    )
    base_comp = np.clip(np.array([float(aw_p["base_comp_pct"]), float(hm_p["base_comp_pct"])]) + rt_comp_add, 0.46, 0.76)
    base_ypc = np.array([float(aw_p["base_ypc_pass"]), float(hm_p["base_ypc_pass"])])
    base_rypc = np.array([float(aw_p["base_rush_ypc"]), float(hm_p["base_rush_ypc"])])
    base_sack = np.clip(np.array([float(aw_p["base_sack_rate"]), float(hm_p["base_sack_rate"])]) + rt_sack_add, 0.025, 0.165)
    base_int = np.array([float(aw_p["base_int_rate"]), float(hm_p["base_int_rate"])])
    base_bat = np.array([float(aw_p["batted_pass_rate"]), float(hm_p["batted_pass_rate"])])
    base_dpi = np.array([float(aw_p["dpi_per_pass_prob"]), float(hm_p["dpi_per_pass_prob"])])
    pre_pen = np.array([float(aw_p["pre_snap_pen_rate"]), float(hm_p["pre_snap_pen_rate"])])
    hold_pen = np.array([float(aw_p["off_hold_pen_rate"]), float(hm_p["off_hold_pen_rate"])])
    scr_rate = np.array([float(aw_p["scramble_rate"]), float(hm_p["scramble_rate"])])
    scr_ypc = np.array([float(aw_p["scramble_ypc"]), float(hm_p["scramble_ypc"])])
    sneak_r = np.array([float(aw_p["sneak_rate"]), float(hm_p["sneak_rate"])])
    ko_yl = np.array([float(aw_p["kickoff_yl_100"]), float(hm_p["kickoff_yl_100"])])
    pace_base = np.clip(np.array([float(aw_p["neutral_pace_sec"]), float(hm_p["neutral_pace_sec"])]) + rt_pace_add, 28.5, 39.5)
    prog_ent = np.array([float(aw_p["progression_entropy_bits"]), float(hm_p["progression_entropy_bits"])])
    opener_m = np.array([float(aw_p["opener_tree_mult"]), float(hm_p["opener_tree_mult"])])
    glyco_init = np.array([float(aw_p["glycogen_tank_init"]), float(hm_p["glycogen_tank_init"])])
    dsoh_boost = np.array([float(aw_p["dsoh_ypc_boost"]), float(hm_p["dsoh_ypc_boost"])])
    pl_lev = np.array([float(aw_p["playoff_leverage"]), float(hm_p["playoff_leverage"])])
    rz_eff = np.clip(np.array([float(aw_p.get("rz_td_efficiency", 0.56)), float(hm_p.get("rz_td_efficiency", 0.56))]) + rt_rz_add, 0.28, 0.88)
    swdr_pa = np.array([float(aw_p.get("swdr_pa_vs_obvious_ratio", 1.15)), float(hm_p.get("swdr_pa_vs_obvious_ratio", 1.15))])
    opp_redepe = np.array([
        float((hm_p.get("ghostbusters_redepe_summary") or {}).get("redepe_value", 0.0)),
        float((aw_p.get("ghostbusters_redepe_summary") or {}).get("redepe_value", 0.0)),
    ])
    wave_ah_ep = float((tensor.get("wave_ah_bk417_dynamic_kickoff_ep") or {}).get("net_next_possession_ep", 5.8339))
    ko_ep_yl_shift = float(np.clip((wave_ah_ep - 5.8339) * 1.25, -2.5, 2.5))
    ko_yl = np.clip(ko_yl - ko_ep_yl_shift, 64.0, 75.0)
    st_fg_tilt = np.array([float(aw_p.get("st_fg_prob_tilt", 0.0)), float(hm_p.get("st_fg_prob_tilt", 0.0))], dtype=np.float64)

    q_scores = np.zeros((2, 4, n), dtype=np.float64)
    ot_scores = np.zeros((2, n), dtype=np.float64)
    pass_yds = np.zeros((2, n), dtype=np.float64)
    short_screen_yds = np.zeros((2, n), dtype=np.float64)
    inter_deep_yds = np.zeros((2, n), dtype=np.float64)
    short_screen_comp = np.zeros((2, n), dtype=np.float64)
    inter_deep_comp = np.zeros((2, n), dtype=np.float64)
    q1_pass_yds = np.zeros((2, n), dtype=np.float64)
    h1_pass_yds = np.zeros((2, n), dtype=np.float64)
    q1_rush_yds = np.zeros((2, n), dtype=np.float64)
    h1_rush_yds = np.zeros((2, n), dtype=np.float64)
    rush_yds = np.zeros((2, n), dtype=np.float64)
    pass_att = np.zeros((2, n), dtype=np.float64)
    pass_comp = np.zeros((2, n), dtype=np.float64)
    pass_tds = np.zeros((2, n), dtype=np.float64)
    rush_tds = np.zeros((2, n), dtype=np.float64)
    qb_rush_tds = np.zeros((2, n), dtype=np.float64)
    ints_thrown = np.zeros((2, n), dtype=np.float64)
    sacks_taken = np.zeros((2, n), dtype=np.float64)
    qb_scrambles = np.zeros((2, n), dtype=np.float64)
    qb_rush_yds = np.zeros((2, n), dtype=np.float64)
    rush_att = np.zeros((2, n), dtype=np.float64)
    kneeldowns = np.zeros((2, n), dtype=np.float64)
    fg_made = np.zeros((2, n), dtype=np.float64)
    pat_made = np.zeros((2, n), dtype=np.float64)
    dpi_flags = np.zeros((2, n), dtype=np.float64)
    dpi_spot_yds = np.zeros((2, n), dtype=np.float64)
    max_comp_gain = np.zeros((2, n), dtype=np.float64)
    max_rush_gain = np.zeros((2, n), dtype=np.float64)
    def_snaps_cum = np.zeros((2, n), dtype=np.float64)
    fourth_down_att = np.zeros((2, n), dtype=np.float64)
    rz_trips = np.zeros((2, n), dtype=np.float64)
    rz_tds = np.zeros((2, n), dtype=np.float64)
    trail_scrim_plays = np.zeros((2, n), dtype=np.float64)
    trail_dropbacks = np.zeros((2, n), dtype=np.float64)
    lead_scrim_plays = np.zeros((2, n), dtype=np.float64)
    lead_dropbacks = np.zeros((2, n), dtype=np.float64)

    # Zero-mean discrete-time martingale accumulators (E[M_T] == 0.0 analytically, zero bookmaker)
    cv_comp = np.zeros((2, n), dtype=np.float64)
    cv_pass_gamma = np.zeros((2, n), dtype=np.float64)
    cv_run_gamma = np.zeros((2, n), dtype=np.float64)
    cv_sack = np.zeros((2, n), dtype=np.float64)
    cv_int = np.zeros((2, n), dtype=np.float64)
    cv_fumb = np.zeros((2, n), dtype=np.float64)
    cv_dpi = np.zeros((2, n), dtype=np.float64)
    cv_fg = np.zeros((2, n), dtype=np.float64)
    cv_bonus_pts = np.zeros((2, n), dtype=np.float64)

    opening_recv = rng.integers(0, 2, size=n)

    def _run_half(half_idx: int, init_pos: np.ndarray) -> None:
        pos = init_pos.copy()
        yl = np.where(pos == 0, ko_yl[0], ko_yl[1]) + rng.normal(0.0, 3.5, size=n)
        yl = np.clip(yl, 55.0, 82.0)
        down = np.ones(n, dtype=np.int32)
        ydstogo = np.full(n, 10.0, dtype=np.float64)
        clock = np.full(n, 1795.0, dtype=np.float64)  # 5s opening kickoff return runoff
        two_mw_used = np.zeros(n, dtype=bool)
        timeouts = np.full((2, n), 3, dtype=np.int32)
        drive_snaps = np.zeros(n, dtype=np.float64)
        prev_shell = np.ones(n, dtype=np.int32)
        in_rz_drive = np.zeros(n, dtype=bool)

        for step in range(88):
            active = clock > 0.5
            if not np.any(active):
                break

            q_local = np.where(clock > 900.0, 0, 1)
            q_global = half_idx * 2 + q_local
            in_q1 = q_global == 0
            in_h1 = half_idx == 0

            # NFL Rule 4-3-2: Out-of-bounds only stops the game clock in Q2 <= 120s or Q4 <= 300s!
            oob_stops_clock_window = ((half_idx == 0) & (clock <= 120.0)) | ((half_idx == 1) & (clock <= 300.0))

            tot_aw = np.sum(q_scores[0], axis=0)
            tot_hm = np.sum(q_scores[1], axis=0)
            score_diff = np.where(pos == 0, tot_aw - tot_hm, tot_hm - tot_aw)

            opp_idx = 1 - pos
            opp_to = timeouts[0] * (opp_idx == 0) + timeouts[1] * (opp_idx == 1)
            kneel_mask = (
                active
                & (half_idx == 1)
                & (clock <= 125.0)
                & (score_diff > 0.0)
                & (score_diff <= 16.0)
                & (down <= 3)
                & ((opp_to == 0) | ((opp_to == 1) & (clock <= 75.0)))
            )
            if np.any(kneel_mask):
                for side in (0, 1):
                    sm = kneel_mask & (pos == side)
                    if np.any(sm):
                        cnt = sm.astype(np.float64)
                        kneeldowns[side] += cnt
                        rush_att[side] += cnt
                        rush_yds[side] -= cnt
                        qb_rush_yds[side] -= cnt
                clock = np.where(kneel_mask, np.maximum(0.0, clock - 39.5), clock)
                down = np.where(kneel_mask, down + 1, down)
                ydstogo = np.where(kneel_mask, ydstogo + 1.0, ydstogo)

            play_mask = active & (~kneel_mask)
            if not np.any(play_mask):
                continue

            # --- Pre-Snap Penalty Check (`BDB25` Dome Road Silent-Count False Start / Delay of Game) ---
            ps_pen_p = np.where(pos == 0, pre_pen[0], pre_pen[1])
            pre_snap_flag = play_mask & (down <= 3) & (rng.random(size=n) < ps_pen_p)
            if np.any(pre_snap_flag):
                yl = np.where(pre_snap_flag, np.minimum(99.0, yl + 5.0), yl)
                ydstogo = np.where(pre_snap_flag, ydstogo + 5.0, ydstogo)
                clock = np.where(pre_snap_flag, np.maximum(0.0, clock - np.where(oob_stops_clock_window, 4.0, 18.0)), clock)

            rem_play_mask = play_mask & (~pre_snap_flag) & (clock > 0.5)
            if not np.any(rem_play_mask):
                continue

            entered_rz = rem_play_mask & (yl <= 20.0) & (~in_rz_drive)
            if np.any(entered_rz):
                for side in (0, 1):
                    er_s = entered_rz & (pos == side)
                    if np.any(er_s):
                        rz_trips[side] += er_s.astype(np.float64)
                in_rz_drive |= entered_rz

            # --- 4th-Down Policy (`GERV` + `Cluster WP Humility` + `Playoff Leverage` + `Coach tau_hat` + `55+ FG`) ---
            is_4th = rem_play_mask & (down == 4)
            if np.any(is_4th):
                fg_dist = np.clip(np.rint(yl + 17.0).astype(np.int32), 18, 65)
                in_fg_range = is_4th & (fg_dist <= max_fg_dist)
                must_go_late = (half_idx == 1) & (clock <= 210.0) & (score_diff <= -4.0) & ((score_diff < -3.0) | (~in_fg_range))
                tm_tau = np.where(pos == 0, tau_hat_vec[0], tau_hat_vec[1])
                tau_shift = tm_tau - 0.45
                max_4th_ydstogo = np.clip(2.5 + 3.5 * tau_shift, 1.5, 5.0)
                max_4th_yl = np.clip(56.0 + 18.0 * tau_shift, 44.0, 68.0)
                short_plus_terr = (ydstogo <= max_4th_ydstogo) & (yl <= max_4th_yl) & (yl >= 4.0) & (score_diff <= 10.0)
                lev_vec = np.where(pos == 0, pl_lev[0], pl_lev[1])
                rz_4th_tilt = np.where(yl <= 20.0, 0.35 * (np.where(pos == 0, rz_eff[0], rz_eff[1]) - 0.56), 0.0)
                p_go_short = np.clip(
                    0.46 + 0.85 * tau_shift + 0.50 * lev_vec + 1.5 * humility_shrink + 0.05 * gerv_ref + rz_4th_tilt - 0.14 * (ydstogo - 1.0),
                    0.08,
                    0.94,
                )
                go_4th = is_4th & (must_go_late | (short_plus_terr & (rng.random(size=n) < p_go_short)) | ((yl <= 3.0) & (ydstogo <= 2.0) & (np.abs(score_diff) <= 10.0)))
                if np.any(go_4th):
                    for side in (0, 1):
                        g_s = go_4th & (pos == side)
                        if np.any(g_s):
                            fourth_down_att[side] += g_s.astype(np.float64)
                fg_4th = is_4th & (~go_4th) & in_fg_range
                punt_4th = is_4th & (~go_4th) & (~fg_4th)

                if np.any(fg_4th):
                    p_mk = np.clip(fg_lut[fg_dist] + np.where(pos == 0, st_fg_tilt[0], st_fg_tilt[1]), 0.10, 0.99)
                    made = fg_4th & (rng.random(size=n) < p_mk)
                    missed = fg_4th & (~made)
                    for side in (0, 1):
                        fg_s_mask = fg_4th & (pos == side)
                        if np.any(fg_s_mask):
                            cv_fg[side] += np.where(fg_s_mask, made.astype(np.float64) - p_mk, 0.0)
                        for qg in range(4):
                            m_sq = made & (pos == side) & (q_global == qg)
                            if np.any(m_sq):
                                q_scores[side, qg] += 3.0 * m_sq.astype(np.float64)
                        m_s = made & (pos == side)
                        if np.any(m_s):
                            fg_made[side] += m_s.astype(np.float64)
                    pos = np.where(fg_4th, 1 - pos, pos)
                    new_yl_make = np.where(pos == 0, ko_yl[0], ko_yl[1]) + rng.normal(0.0, 3.0, size=n)
                    new_yl_miss = 100.0 - np.maximum(20.0, yl + 7.0)
                    yl = np.where(made, np.clip(new_yl_make, 58.0, 80.0), np.where(missed, np.clip(new_yl_miss, 20.0, 80.0), yl))
                    down = np.where(fg_4th, 1, down)
                    ydstogo = np.where(fg_4th, 10.0, ydstogo)
                    drive_snaps = np.where(fg_4th, 0.0, drive_snaps)
                    in_rz_drive = np.where(fg_4th, False, in_rz_drive)
                    clock = np.where(fg_4th, np.maximum(0.0, clock - 9.5), clock)

                if np.any(punt_4th):
                    # BDB22 Coffin-Corner Pin Physics: punts from yl <= 55 aim for inside-12 pin (`yl_opp ~ 89`)
                    coffin_zone = yl <= 55.0
                    net_punt = np.where(coffin_zone, np.clip(rng.normal(yl - 11.5, 5.2, size=n), 22.0, yl - 2.0), np.clip(rng.normal(42.8, 6.2, size=n), 26.0, 62.0))
                    new_opp_yl = np.where(yl - net_punt <= 0.0, 80.0, 100.0 - (yl - net_punt))
                    pos = np.where(punt_4th, 1 - pos, pos)
                    yl = np.where(punt_4th, np.clip(new_opp_yl, 52.0, 96.0), yl)
                    down = np.where(punt_4th, 1, down)
                    ydstogo = np.where(punt_4th, 10.0, ydstogo)
                    drive_snaps = np.where(punt_4th, 0.0, drive_snaps)
                    in_rz_drive = np.where(punt_4th, False, in_rz_drive)
                    clock = np.where(punt_4th, np.maximum(0.0, clock - 11.5), clock)

                scrim_mask = (rem_play_mask & (down <= 3)) | go_4th
            else:
                scrim_mask = rem_play_mask

            if not np.any(scrim_mask):
                continue

            # --- Offensive Holding Drive-Killer Check (`-10` yds replay down; ~2.4% of scrimmage snaps) ---
            oh_p = np.where(pos == 0, hold_pen[0], hold_pen[1])
            off_hold_flag = scrim_mask & (rng.random(size=n) < oh_p)
            if np.any(off_hold_flag):
                yl = np.where(off_hold_flag, np.minimum(99.0, yl + 10.0), yl)
                ydstogo = np.where(off_hold_flag, ydstogo + 10.0, ydstogo)
                clock = np.where(off_hold_flag, np.maximum(0.0, clock - np.where(oob_stops_clock_window, 6.0, 22.0)), clock)
                scrim_mask = scrim_mask & (~off_hold_flag) & (clock > 0.5)

            if not np.any(scrim_mask):
                continue

            # --- Sample Coach 6-Concept Call & Coordinator 5-Shell Call ---
            c_probs = np.where(pos[:, None] == 0, concept_mat[0], concept_mat[1]).copy()
            long_yardage = (down >= 3) & (ydstogo >= 6.0)
            short_yardage = (down >= 3) & (ydstogo <= 2.0)
            two_min_hurry = clock <= 125.0
            lead_bleed = (half_idx == 1) & (clock <= 720.0) & (score_diff >= 7.0)
            trail_chase = (half_idx == 1) & (clock <= 900.0) & (score_diff <= -7.0)
            state_trail_7 = score_diff <= -7.0
            state_lead_7 = score_diff >= 7.0

            tm_tr_sh = np.where(pos == 0, trail_shift[0], trail_shift[1])
            tm_ld_sh = np.where(pos == 0, lead_shift[0], lead_shift[1])
            jev_snap_pass_d = np.where(
                state_trail_7,
                np.where(pos == 0, jev_state_trail_pass_d[0], jev_state_trail_pass_d[1]),
                np.where(
                    state_lead_7,
                    np.where(pos == 0, jev_state_lead_pass_d[0], jev_state_lead_pass_d[1]),
                    np.where(pos == 0, jev_state_neut_pass_d[0], jev_state_neut_pass_d[1]),
                ),
            )
            pass_boost = (
                0.26 * long_yardage.astype(np.float64)
                + 0.22 * two_min_hurry.astype(np.float64)
                + tm_tr_sh * trail_chase.astype(np.float64)
                - 0.24 * short_yardage.astype(np.float64)
                - tm_ld_sh * lead_bleed.astype(np.float64)
                + jev_snap_pass_d
            )
            own_ints = np.where(pos == 0, ints_thrown[0], ints_thrown[1])
            hero_tilt = trail_chase & (own_ints >= 1.0)

            c_probs[:, 0] = np.clip(c_probs[:, 0] - 0.52 * pass_boost, 0.02, 0.65)
            c_probs[:, 1] = np.clip(c_probs[:, 1] - 0.48 * pass_boost, 0.02, 0.55)
            c_probs[:, 2] = np.clip(c_probs[:, 2] + 0.32 * pass_boost, 0.05, 0.55)
            c_probs[:, 3] = np.clip(c_probs[:, 3] + 0.12 * pass_boost, 0.02, 0.28)
            c_probs[:, 4] = np.clip(c_probs[:, 4] + 0.34 * pass_boost, 0.05, 0.52)
            c_probs[:, 5] = np.clip(c_probs[:, 5] + 0.22 * pass_boost + 0.05 * hero_tilt.astype(np.float64), 0.02, 0.32)
            c_probs /= np.sum(c_probs, axis=1, keepdims=True)

            u_c = rng.random(size=n)[:, None]
            concept = np.argmax(u_c <= np.cumsum(c_probs, axis=1), axis=1)

            s_probs = np.where(pos[:, None] == 0, shell_mat[0], shell_mat[1]).copy()
            prevent_sit = (clock <= 120.0) & (score_diff <= -4.0)
            goal_line_sit = yl <= 7.0
            s_probs[:, 0] = np.where(prevent_sit, s_probs[:, 0] + 0.25, np.where(goal_line_sit, 0.02, s_probs[:, 0]))
            s_probs[:, 4] = np.where(goal_line_sit, s_probs[:, 4] + 0.22, s_probs[:, 4])
            sticky_one_hot = np.eye(5, dtype=np.float64)[prev_shell]
            s_probs = np.where((drive_snaps[:, None] >= 1.0), 0.78 * s_probs + 0.22 * sticky_one_hot, s_probs)
            s_probs /= np.sum(s_probs, axis=1, keepdims=True)
            u_s = rng.random(size=n)[:, None]
            shell = np.argmax(u_s <= np.cumsum(s_probs, axis=1), axis=1)
            prev_shell = np.where(scrim_mask, shell, prev_shell)

            is_run_call = concept <= 1
            is_pass_call = ~is_run_call

            for side in (0, 1):
                sm_tr = scrim_mask & (pos == side) & state_trail_7
                if np.any(sm_tr):
                    trail_scrim_plays[side] += sm_tr.astype(np.float64)
                    trail_dropbacks[side] += (sm_tr & is_pass_call).astype(np.float64)
                sm_ld = scrim_mask & (pos == side) & state_lead_7
                if np.any(sm_ld):
                    lead_scrim_plays[side] += sm_ld.astype(np.float64)
                    lead_dropbacks[side] += (sm_ld & is_pass_call).astype(np.float64)

            def_cum = np.where(pos == 0, def_snaps_cum[1], def_snaps_cum[0])
            dsoh_add = np.where(drive_snaps >= 8.0, np.where(pos == 0, dsoh_boost[0], dsoh_boost[1]), 0.0) + np.where((half_idx == 1) & (def_cum >= 54.0), 0.28, 0.0)
            off_glyco = np.where(pos == 0, glyco_init[0], glyco_init[1]) - 0.0018 * (step + half_idx * 62.0)
            q4_glyco_drag = np.where((half_idx == 1) & (q_local == 1), np.minimum(0.0, (off_glyco - 0.86) * 0.18), 0.0)

            world_qb_mod = np.where(pos == 0, aw_world_qb_epa, hm_world_qb_epa)
            script_boost = np.where((half_idx == 0) & (step < 14), 0.016 * np.where(pos == 0, opener_m[0], opener_m[1]), 0.0)
            rz_delta_vec = np.where(pos == 0, rz_eff[0], rz_eff[1]) - 0.56

            gains = np.zeros(n, dtype=np.float64)
            turnover_mask = np.zeros(n, dtype=bool)
            dpi_hit_mask = np.zeros(n, dtype=bool)
            hard_clock_stop = np.zeros(n, dtype=bool)  # Incomplete pass, turnover, TD, penalty
            oob_play_mask = np.zeros(n, dtype=bool)    # Only stops game clock inside Rule 4-3-2 windows!
            is_scr = np.zeros(n, dtype=bool)
            is_comp = np.zeros(n, dtype=bool)
            run_exec = scrim_mask & is_run_call
            pass_exec = scrim_mask & is_pass_call

            # --- Execute Run Plays ---
            if np.any(run_exec):
                in_rz = yl <= 20.0
                rz_rush_mod = np.where(in_rz, np.clip(rz_delta_vec * 3.0, -0.55, 0.55), 0.0)
                ry_mu = np.where(pos == 0, base_rypc[0], base_rypc[1]) * INTERACTION_YARDS_MULT[concept, shell] + dsoh_add + 1.6 * q4_glyco_drag + rz_rush_mod
                r_scale = np.maximum(0.75, (ry_mu + 1.15) / 2.30)
                raw_g_r = rng.gamma(shape=2.30, scale=r_scale, size=n)
                raw_r = raw_g_r - 1.15
                raw_r = np.where(yl <= 8.0, raw_r + np.clip(rz_delta_vec * 2.4, -0.60, 0.60), raw_r)
                p_expl_r = np.where(concept == 1, 0.048, 0.028)
                expl_r = rng.random(size=n) < p_expl_r
                e_expl_r = rng.exponential(10.5, size=n)
                raw_r = np.where(expl_r, raw_r + e_expl_r, raw_r)
                rg = np.clip(np.rint(raw_r), -4.0, yl)
                gains = np.where(run_exec, rg, gains)
                p_fumb_r = 0.0065 if temp_f >= 32.0 else 0.0095
                fumb_elig = run_exec & (rg < yl)
                fumb_r = fumb_elig & (rng.random(size=n) < p_fumb_r)
                turnover_mask |= fumb_r
                oob_play_mask |= run_exec & (concept == 1) & (rng.random(size=n) < np.where(two_min_hurry, 0.42, 0.18))
                # QB Sneak attribution on short-yardage / goal-line inside runs
                is_sneak = run_exec & (concept == 0) & (ydstogo <= 1.5) & (rng.random(size=n) < np.clip(np.where(pos == 0, sneak_r[0], sneak_r[1]) * 14.0, 0.12, 0.48))
                run_innov = (raw_g_r - 2.30 * r_scale) + (np.where(expl_r, e_expl_r, 0.0) - p_expl_r * 10.5)
                for side in (0, 1):
                    sm = run_exec & (pos == side)
                    if np.any(sm):
                        cv_run_gamma[side] += np.where(sm, run_innov, 0.0)
                        fe_s = fumb_elig & (pos == side)
                        if np.any(fe_s):
                            cv_fumb[side] += np.where(fe_s, fumb_r.astype(np.float64) - p_fumb_r, 0.0)
                        rush_att[side] += sm.astype(np.float64)
                        ry_add = np.where(sm, rg, 0.0)
                        rush_yds[side] += ry_add
                        max_rush_gain[side] = np.maximum(max_rush_gain[side], np.where(sm, rg, 0.0))
                        if np.any(sm & in_q1):
                            q1_rush_yds[side] += np.where(sm & in_q1, rg, 0.0)
                        if np.any(sm & in_h1):
                            h1_rush_yds[side] += np.where(sm & in_h1, rg, 0.0)
                        snk_s = sm & is_sneak
                        if np.any(snk_s):
                            qb_scrambles[side] += snk_s.astype(np.float64)
                            qb_rush_yds[side] += np.where(snk_s, rg, 0.0)

            # --- Execute Dropback / Pass Plays ---
            if np.any(pass_exec):
                own_sacks = np.where(pos == 0, sacks_taken[0], sacks_taken[1])
                # Obvious passing down increases pass-rush speed (`SWDR` inverse on 3rd & long)
                swdr_vec = np.where(pos == 0, swdr_pa[0], swdr_pa[1])
                obv_pass_mult = np.where(long_yardage, 1.24 + np.clip((1.15 - swdr_vec) * 0.12, -0.05, 0.05), 1.0)
                jev_snap_sack_d = np.where(
                    state_trail_7,
                    np.where(pos == 0, jev_state_trail_sack_d[0], jev_state_trail_sack_d[1]),
                    np.where(
                        state_lead_7,
                        np.where(pos == 0, jev_state_lead_sack_d[0], jev_state_lead_sack_d[1]),
                        np.where(pos == 0, jev_state_neut_sack_d[0], jev_state_neut_sack_d[1]),
                    ),
                )
                sk_p = (
                    np.where(pos == 0, base_sack[0], base_sack[1])
                    * INTERACTION_SACK_MULT[concept, shell]
                    * obv_pass_mult
                    + jev_snap_sack_d
                    + 0.004 * np.maximum(0.0, own_sacks - 2.0)
                    - np.where(def_cum >= 56.0, 0.006, 0.0)
                )
                ent_b = np.where(pos == 0, prog_ent[0], prog_ent[1])
                sk_p = np.where(shell >= 3, sk_p - 0.025 * (ent_b - 0.65), sk_p)
                sk_p = np.clip(sk_p, 0.015, 0.24)
                is_sack = pass_exec & (rng.random(size=n) < sk_p)
                for side in (0, 1):
                    pe_s = pass_exec & (pos == side)
                    if np.any(pe_s):
                        cv_sack[side] += np.where(pe_s, is_sack.astype(np.float64) - sk_p, 0.0)

                scr_p = np.where(pos == 0, scr_rate[0], scr_rate[1]) * np.where(shell == 2, 1.32, 1.0)
                is_scr = pass_exec & (~is_sack) & (rng.random(size=n) < scr_p)
                is_att = pass_exec & (~is_sack) & (~is_scr)

                dpi_p = np.clip(np.where(pos == 0, base_dpi[0], base_dpi[1]) * INTERACTION_DPI_MULT[concept, shell], 0.0, 1.0)
                dpi_elig = is_att & (yl > 2.0)
                is_dpi = dpi_elig & (rng.random(size=n) < dpi_p)
                for side in (0, 1):
                    de_s = dpi_elig & (pos == side)
                    if np.any(de_s):
                        cv_dpi[side] += np.where(de_s, is_dpi.astype(np.float64) - dpi_p, 0.0)
                is_clean_att = is_att & (~is_dpi)

                if np.any(is_sack):
                    sk_loss = -np.clip(np.rint(rng.gamma(2.8, 2.35, size=n)), 1.0, 14.0)
                    gains = np.where(is_sack, np.maximum(-(100.0 - yl), sk_loss), gains)
                    sk_fumb = is_sack & (rng.random(size=n) < 0.042)
                    turnover_mask |= sk_fumb
                    for side in (0, 1):
                        sm = is_sack & (pos == side)
                        if np.any(sm):
                            sacks_taken[side] += sm.astype(np.float64)
                            cv_fumb[side] += np.where(sm, sk_fumb.astype(np.float64) - 0.042, 0.0)

                if np.any(is_scr):
                    s_mu = np.where(pos == 0, scr_ypc[0], scr_ypc[1])
                    sg = np.clip(np.rint(rng.gamma(2.1, np.maximum(1.0, s_mu / 2.1), size=n)), 0.0, yl)
                    gains = np.where(is_scr, sg, gains)
                    oob_play_mask |= is_scr & (rng.random(size=n) < 0.46)
                    for side in (0, 1):
                        sm = is_scr & (pos == side)
                        if np.any(sm):
                            qb_scrambles[side] += sm.astype(np.float64)
                            rush_att[side] += sm.astype(np.float64)
                            qb_rush_yds[side] += np.where(sm, sg, 0.0)
                            rush_yds[side] += np.where(sm, sg, 0.0)
                            max_rush_gain[side] = np.maximum(max_rush_gain[side], np.where(sm, sg, 0.0))
                            if np.any(sm & in_q1):
                                q1_rush_yds[side] += np.where(sm & in_q1, sg, 0.0)
                            if np.any(sm & in_h1):
                                h1_rush_yds[side] += np.where(sm & in_h1, sg, 0.0)

                if np.any(is_dpi):
                    dpi_yds = np.where(
                        concept == 5,
                        np.minimum(yl - 1.0, np.clip(np.rint(rng.gamma(3.4, 5.4, size=n)), 11.0, 38.0)),
                        np.minimum(yl - 1.0, np.clip(np.rint(rng.gamma(3.0, 3.8, size=n)), 7.0, 22.0)),
                    )
                    gains = np.where(is_dpi, np.maximum(1.0, dpi_yds), gains)
                    dpi_hit_mask |= is_dpi
                    hard_clock_stop |= is_dpi
                    for side in (0, 1):
                        sm = is_dpi & (pos == side)
                        if np.any(sm):
                            dpi_flags[side] += sm.astype(np.float64)
                            dpi_spot_yds[side] += np.where(sm, dpi_yds, 0.0)

                if np.any(is_clean_att):
                    bat_p = np.where(pos == 0, base_bat[0], base_bat[1])
                    rz_pass_mod = np.where(yl <= 20.0, np.clip(rz_delta_vec * 0.55, -0.09, 0.09), 0.0)
                    redepe_pen = np.clip(0.015 * np.where(pos == 0, opp_redepe[0], opp_redepe[1]), -0.025, 0.025)
                    swdr_pa_boost = np.where(concept == 4, np.clip((swdr_vec - 1.15) * 0.03, -0.02, 0.02), 0.0)
                    cp_p = (
                        np.where(pos == 0, base_comp[0], base_comp[1])
                        + INTERACTION_COMP_DELTA[concept, shell]
                        + 0.042 * world_qb_mod
                        + script_boost
                        + q4_glyco_drag
                        + rz_pass_mod
                        + swdr_pa_boost
                        - redepe_pen
                        - bat_p
                        - 0.008 * np.maximum(0.0, own_sacks - 2.0)
                    )
                    cp_p = np.clip(cp_p, 0.24, 0.83)
                    u_p = rng.random(size=n)
                    is_comp = is_clean_att & (u_p < cp_p)
                    int_p = np.where(pos == 0, base_int[0], base_int[1]) * np.where(concept == 5, 1.85, np.where(concept <= 3, 0.55, 1.12)) * np.where(hero_tilt, 1.30, 1.0)
                    p_int_cond = np.clip(int_p / np.maximum(0.16, 1.0 - cp_p), 0.01, 0.22)
                    inc_elig = is_clean_att & (~is_comp)
                    is_int = inc_elig & (rng.random(size=n) < p_int_cond)
                    is_inc = inc_elig & (~is_int)
                    hard_clock_stop |= is_inc | is_int

                    if np.any(is_comp):
                        rz_ym_mod = np.where(yl <= 20.0, np.clip(rz_delta_vec * 6.5, -1.6, 1.6), 0.0)
                        ym = (np.where(pos == 0, base_ypc[0], base_ypc[1]) + 2.8 * world_qb_mod) * INTERACTION_YARDS_MULT[concept, shell] + rz_ym_mod
                        p_scale = np.maximum(1.2, (ym + 1.0) / 2.25)
                        raw_g_p = rng.gamma(2.25, p_scale, size=n)
                        pg = np.clip(np.rint(raw_g_p - 1.0), -2.0, yl)
                        gains = np.where(is_comp, pg, gains)
                        oob_play_mask |= is_comp & (rng.random(size=n) < np.where(two_min_hurry, 0.44, 0.20))
                        pass_g_innov = raw_g_p - 2.25 * p_scale
                    else:
                        pg = np.zeros(n, dtype=np.float64)
                        pass_g_innov = np.zeros(n, dtype=np.float64)

                    turnover_mask |= is_int
                    is_band_a = concept <= 3  # QUICK_RPO_SLANT (2) or SCREEN_DRAW (3)
                    is_band_b = concept >= 4  # INTERMEDIATE_PA (4) or DEEP_SHOT (5)
                    for side in (0, 1):
                        sm_att = is_clean_att & (pos == side)
                        sm_cmp = is_comp & (pos == side)
                        sm_inc_e = inc_elig & (pos == side)
                        sm_int = is_int & (pos == side)
                        if np.any(sm_att):
                            pass_att[side] += sm_att.astype(np.float64)
                            cv_comp[side] += np.where(sm_att, is_comp.astype(np.float64) - cp_p, 0.0)
                        if np.any(sm_inc_e):
                            cv_int[side] += np.where(sm_inc_e, is_int.astype(np.float64) - p_int_cond, 0.0)
                        if np.any(sm_cmp):
                            cv_pass_gamma[side] += np.where(sm_cmp, pass_g_innov, 0.0)
                            pass_comp[side] += sm_cmp.astype(np.float64)
                            py_add = np.where(sm_cmp, pg, 0.0)
                            pass_yds[side] += py_add
                            max_comp_gain[side] = np.maximum(max_comp_gain[side], py_add)
                            short_screen_comp[side] += (sm_cmp & is_band_a).astype(np.float64)
                            inter_deep_comp[side] += (sm_cmp & is_band_b).astype(np.float64)
                            short_screen_yds[side] += np.where(sm_cmp & is_band_a, pg, 0.0)
                            inter_deep_yds[side] += np.where(sm_cmp & is_band_b, pg, 0.0)
                            if np.any(sm_cmp & in_q1):
                                q1_pass_yds[side] += np.where(sm_cmp & in_q1, pg, 0.0)
                            if np.any(sm_cmp & in_h1):
                                h1_pass_yds[side] += np.where(sm_cmp & in_h1, pg, 0.0)
                        if np.any(sm_int):
                            ints_thrown[side] += sm_int.astype(np.float64)

            def_snaps_cum[1] += (scrim_mask & (pos == 0)).astype(np.float64)
            def_snaps_cum[0] += (scrim_mask & (pos == 1)).astype(np.float64)
            drive_snaps = np.where(scrim_mask, drive_snaps + 1.0, drive_snaps)

            # --- Exact Touchdown Attribution (`pass_tds <= pass_comp` in 100% of worlds!) ---
            td_scored = scrim_mask & (~turnover_mask) & (~dpi_hit_mask) & ((yl - gains) <= 0.0)
            if np.any(td_scored):
                for side in (0, 1):
                    sm_td = td_scored & (pos == side)
                    if not np.any(sm_td):
                        continue
                    sm_rz_td = sm_td & (in_rz_drive | (yl <= 20.0))
                    if np.any(sm_rz_td):
                        rz_tds[side] += sm_rz_td.astype(np.float64)
                    go_2pt = (half_idx == 1) & (q_local == 1) & np.isin(np.rint(score_diff).astype(np.int32), [-14, -11, -9, -8, -5, -2])
                    two_good = go_2pt & (rng.random(size=n) < 0.485)
                    pat_good = (~go_2pt) & (rng.random(size=n) < 0.945)
                    conv_pts = np.where(two_good, 2.0, np.where(pat_good, 1.0, 0.0))
                    exp_conv_pts = np.where(go_2pt, 2.0 * 0.485, 0.945)
                    cv_bonus_pts[side] += np.where(sm_td, conv_pts - exp_conv_pts, 0.0)
                    pts_add = 6.0 + conv_pts
                    for qg in range(4):
                        m_sq = sm_td & (q_global == qg)
                        if np.any(m_sq):
                            q_scores[side, qg] += np.where(m_sq, pts_add, 0.0)
                    pat_made[side] += (sm_td & pat_good).astype(np.float64)

                    # Exact play-type TD conservation (Zero random scramble re-sampling!)
                    exact_pass_td = sm_td & is_comp
                    exact_scr_td = sm_td & is_scr
                    exact_run_td = sm_td & run_exec
                    exact_sneak_td = exact_run_td & (concept == 0) & (ydstogo <= 1.5) & (rng.random(size=n) < 0.25)
                    pass_tds[side] += exact_pass_td.astype(np.float64)
                    rush_tds[side] += (exact_scr_td | exact_run_td).astype(np.float64)
                    qb_rush_tds[side] += (exact_scr_td | exact_sneak_td).astype(np.float64)

                pos = np.where(td_scored, 1 - pos, pos)
                yl = np.where(td_scored, np.clip(np.where(pos == 0, ko_yl[0], ko_yl[1]) + rng.normal(0.0, 3.0, size=n), 58.0, 80.0), yl)
                down = np.where(td_scored, 1, down)
                ydstogo = np.where(td_scored, 10.0, ydstogo)
                drive_snaps = np.where(td_scored, 0.0, drive_snaps)
                in_rz_drive = np.where(td_scored, False, in_rz_drive)

            if np.any(turnover_mask):
                def_td = turnover_mask & (rng.random(size=n) < 0.072)
                for def_side in (0, 1):
                    to_opp = turnover_mask & (pos == (1 - def_side))
                    if np.any(to_opp):
                        dm = def_td & (pos == (1 - def_side))
                        if np.any(dm):
                            def_pat = rng.random(size=n) < 0.945
                            def_pts = 6.0 + np.where(def_pat, 1.0, 0.0)
                            pat_made[def_side] += (dm & def_pat).astype(np.float64)
                            for qg in range(4):
                                mq = dm & (q_global == qg)
                                if np.any(mq):
                                    q_scores[def_side, qg] += np.where(mq, def_pts, 0.0)
                            real_def_pts = np.where(dm, def_pts, 0.0)
                        else:
                            real_def_pts = np.zeros(n, dtype=np.float64)
                        cv_bonus_pts[def_side] += np.where(to_opp, real_def_pts - 0.072 * 6.945, 0.0)
                pos = np.where(turnover_mask, 1 - pos, pos)
                ret_yl = np.where(def_td, np.where(pos == 0, ko_yl[0], ko_yl[1]), np.clip(100.0 - np.maximum(8.0, yl - gains) + rng.normal(6.0, 7.0, size=n), 20.0, 88.0))
                yl = np.where(turnover_mask, ret_yl, yl)
                down = np.where(turnover_mask, 1, down)
                ydstogo = np.where(turnover_mask, 10.0, ydstogo)
                drive_snaps = np.where(turnover_mask, 0.0, drive_snaps)
                in_rz_drive = np.where(turnover_mask, False, in_rz_drive)

            cont_mask = scrim_mask & (~td_scored) & (~turnover_mask)
            if np.any(cont_mask):
                new_yl = np.clip(yl - gains, 1.0, 99.0)
                first_dn = dpi_hit_mask | (gains >= ydstogo)
                tod_fail = (~first_dn) & (down == 4)
                pos = np.where(cont_mask & tod_fail, 1 - pos, pos)
                yl = np.where(cont_mask & tod_fail, 100.0 - new_yl, np.where(cont_mask, new_yl, yl))
                down = np.where(cont_mask & (first_dn | tod_fail), 1, np.where(cont_mask, down + 1, down))
                ydstogo = np.where(cont_mask & (first_dn | tod_fail), np.minimum(10.0, yl), np.where(cont_mask, np.maximum(0.5, ydstogo - gains), ydstogo))
                drive_snaps = np.where(cont_mask & tod_fail, 0.0, drive_snaps)
                in_rz_drive = np.where(cont_mask & tod_fail, False, in_rz_drive)
                newly_rz = cont_mask & (~tod_fail) & (yl <= 20.0) & (~in_rz_drive)
                if np.any(newly_rz):
                    for side in (0, 1):
                        nr_s = newly_rz & (pos == side)
                        if np.any(nr_s):
                            rz_trips[side] += nr_s.astype(np.float64)
                    in_rz_drive |= newly_rz

            # --- Real-NFL Rule 4-3-2 Clock, Timeout & Two-Minute Warning Runoff ---
            oob_stops_now = oob_play_mask & oob_stops_clock_window
            clock_stopped_pre_to = hard_clock_stop | oob_stops_now | td_scored | turnover_mask

            base_runoff = np.where(pos == 0, pace_base[0], pace_base[1]) - env_tempo_shock
            base_runoff = np.where(lead_bleed, base_runoff + 6.8, np.where(two_min_hurry, 14.5, np.where(trail_chase, base_runoff - 4.2, base_runoff)))
            # Outside Rule 4-3-2 window, OOB play restarts clock when ball is spotted (~24.5s total runoff)
            base_runoff = np.where(oob_play_mask & (~oob_stops_clock_window), 24.5, base_runoff)

            use_to = scrim_mask & (~clock_stopped_pre_to) & (clock <= 135.0) & (np.abs(score_diff) <= 11.0)
            off_has_to = ((pos == 0) & (timeouts[0] > 0)) | ((pos == 1) & (timeouts[1] > 0))
            to_called = use_to & off_has_to & (rng.random(size=n) < 0.45)
            timeouts[0] = np.where(to_called & (pos == 0), timeouts[0] - 1, timeouts[0])
            timeouts[1] = np.where(to_called & (pos == 1), timeouts[1] - 1, timeouts[1])

            eff_stopped = clock_stopped_pre_to | to_called
            stopped_dur = np.where(td_scored | turnover_mask, rng.uniform(7.5, 11.5, size=n), rng.uniform(5.0, 7.2, size=n))
            runoff = np.where(eff_stopped, stopped_dur, np.clip(base_runoff + rng.normal(0.0, 2.6, size=n), 12.0, 39.5))

            prev_clock = clock.copy()
            clock = np.where(scrim_mask, np.maximum(0.0, clock - runoff), clock)
            crossed_2mw = scrim_mask & (~two_mw_used) & (prev_clock > 120.0) & (clock < 120.0)
            clock = np.where(crossed_2mw, 120.0, clock)
            two_mw_used |= crossed_2mw

    _run_half(0, opening_recv)
    _run_half(1, 1 - opening_recv)

    # --- Coherent 2026 Dual-Possession 10-Minute Overtime (`all box-score counters synchronized!`) ---
    aw_reg = np.sum(q_scores[0], axis=0)
    hm_reg = np.sum(q_scores[1], axis=0)
    tied_reg = np.abs(aw_reg - hm_reg) < 0.5
    if np.any(tied_reg):
        ot_idx = np.where(tied_reg)[0]
        m_ot = len(ot_idx)
        ot_first = rng.integers(0, 2, size=m_ot)
        for p_turn in range(3):
            side_vec = (ot_first + p_turn) % 2
            still_tied = np.abs(ot_scores[0, ot_idx] - ot_scores[1, ot_idx]) < 0.5
            active_ot = np.ones(m_ot, dtype=bool) if p_turn < 2 else still_tied
            if not np.any(active_ot):
                break
            p_td_ot = np.clip(
                np.where(side_vec == 0, 0.22 + 0.04 * aw_world_qb_epa[ot_idx], 0.22 + 0.04 * hm_world_qb_epa[ot_idx]),
                0.02,
                0.55,
            )
            p_fg_ot = np.full(m_ot, 0.34)
            u_ot = rng.random(size=m_ot)
            sc_td = active_ot & (u_ot < p_td_ot)
            sc_fg = active_ot & (~sc_td) & (u_ot < (p_td_ot + p_fg_ot))
            pat_ot = sc_td & (rng.random(size=m_ot) < 0.945)
            pts_ot = np.where(sc_td, 6.0 + np.where(pat_ot, 1.0, 0.0), np.where(sc_fg, 3.0, 0.0))
            exp_ot_pts = p_td_ot * 6.945 + p_fg_ot * 3.0
            is_pass_td_ot = sc_td & (rng.random(size=m_ot) < 0.62)

            for s_id in (0, 1):
                ms = (side_vec == s_id) & active_ot
                if not np.any(ms):
                    continue
                g_idx = ot_idx[ms]
                k_m = len(g_idx)
                ot_scores[s_id, g_idx] += pts_ot[ms]
                cv_bonus_pts[s_id, g_idx] += pts_ot[ms] - exp_ot_pts[ms]
                fg_made[s_id, g_idx] += sc_fg[ms].astype(np.float64)
                pat_made[s_id, g_idx] += pat_ot[ms].astype(np.float64)
                pass_tds[s_id, g_idx] += is_pass_td_ot[ms].astype(np.float64)
                rush_tds[s_id, g_idx] += (sc_td[ms] & (~is_pass_td_ot[ms])).astype(np.float64)

                ot_pa = rng.integers(2, 6, size=k_m).astype(np.float64)
                ot_pc = np.maximum(is_pass_td_ot[ms].astype(np.float64), np.rint(ot_pa * 0.64))
                ot_py = np.rint(ot_pc * rng.uniform(9.5, 13.0, size=k_m))
                ot_ra = rng.integers(1, 4, size=k_m).astype(np.float64)
                ot_ry = np.rint(ot_ra * rng.uniform(3.5, 5.2, size=k_m))

                pass_att[s_id, g_idx] += ot_pa
                pass_comp[s_id, g_idx] += ot_pc
                pass_yds[s_id, g_idx] += ot_py
                short_screen_comp[s_id, g_idx] += np.floor(ot_pc * 0.45)
                inter_deep_comp[s_id, g_idx] += ot_pc - np.floor(ot_pc * 0.45)
                short_screen_yds[s_id, g_idx] += np.rint(ot_py * 0.35)
                inter_deep_yds[s_id, g_idx] += ot_py - np.rint(ot_py * 0.35)
                rush_att[s_id, g_idx] += ot_ra
                rush_yds[s_id, g_idx] += ot_ry

    away_score = np.rint(np.sum(q_scores[0], axis=0) + ot_scores[0])
    home_score = np.rint(np.sum(q_scores[1], axis=0) + ot_scores[1])
    total_pts = away_score + home_score
    home_margin = home_score - away_score
    total_plays = pass_att[0] + rush_att[0] + sacks_taken[0] + pass_att[1] + rush_att[1] + sacks_taken[1]

    vectors = {
        "away_score": away_score,
        "home_score": home_score,
        "total_pts_out": total_pts,
        "home_margin_out": home_margin,
        "away_q1": q_scores[0, 0], "away_q2": q_scores[0, 1], "away_q3": q_scores[0, 2], "away_q4": q_scores[0, 3],
        "home_q1": q_scores[1, 0], "home_q2": q_scores[1, 1], "home_q3": q_scores[1, 2], "home_q4": q_scores[1, 3],
        "away_1h": q_scores[0, 0] + q_scores[0, 1],
        "home_1h": q_scores[1, 0] + q_scores[1, 1],
        "away_2h": q_scores[0, 2] + q_scores[0, 3],
        "home_2h": q_scores[1, 2] + q_scores[1, 3],
        "away_ot": ot_scores[0],
        "home_ot": ot_scores[1],
        "away_pass_yds": np.rint(pass_yds[0]),
        "home_pass_yds": np.rint(pass_yds[1]),
        "away_short_screen_yds": np.rint(short_screen_yds[0]),
        "home_short_screen_yds": np.rint(short_screen_yds[1]),
        "away_inter_deep_yds": np.rint(inter_deep_yds[0]),
        "home_inter_deep_yds": np.rint(inter_deep_yds[1]),
        "away_short_screen_comp": short_screen_comp[0],
        "home_short_screen_comp": short_screen_comp[1],
        "away_inter_deep_comp": inter_deep_comp[0],
        "home_inter_deep_comp": inter_deep_comp[1],
        "away_q1_pass_yds": np.rint(q1_pass_yds[0]),
        "home_q1_pass_yds": np.rint(q1_pass_yds[1]),
        "away_h1_pass_yds": np.rint(h1_pass_yds[0]),
        "home_h1_pass_yds": np.rint(h1_pass_yds[1]),
        "away_q1_rush_yds": np.rint(q1_rush_yds[0]),
        "home_q1_rush_yds": np.rint(q1_rush_yds[1]),
        "away_h1_rush_yds": np.rint(h1_rush_yds[0]),
        "home_h1_rush_yds": np.rint(h1_rush_yds[1]),
        "away_rush_yds": np.rint(rush_yds[0]),
        "home_rush_yds": np.rint(rush_yds[1]),
        "away_pass_att": pass_att[0],
        "home_pass_att": pass_att[1],
        "away_pass_comp": pass_comp[0],
        "home_pass_comp": pass_comp[1],
        "away_pass_tds": pass_tds[0],
        "home_pass_tds": pass_tds[1],
        "away_rush_tds": rush_tds[0],
        "home_rush_tds": rush_tds[1],
        "away_qb_rush_tds": qb_rush_tds[0],
        "home_qb_rush_tds": qb_rush_tds[1],
        "away_ints": ints_thrown[0],
        "home_ints": ints_thrown[1],
        "away_sacks": sacks_taken[0],
        "home_sacks": sacks_taken[1],
        "away_qb_scrambles": qb_scrambles[0],
        "home_qb_scrambles": qb_scrambles[1],
        "away_qb_rush_yds": np.rint(qb_rush_yds[0]),
        "home_qb_rush_yds": np.rint(qb_rush_yds[1]),
        "away_rush_att": rush_att[0],
        "home_rush_att": rush_att[1],
        "away_kneeldowns": kneeldowns[0],
        "home_kneeldowns": kneeldowns[1],
        "away_fg_made": fg_made[0],
        "home_fg_made": fg_made[1],
        "away_pat_made": pat_made[0],
        "home_pat_made": pat_made[1],
        "away_dpi_flags": dpi_flags[0],
        "home_dpi_flags": dpi_flags[1],
        "away_dpi_spot_yds": dpi_spot_yds[0],
        "home_dpi_spot_yds": dpi_spot_yds[1],
        "away_max_comp_gain": max_comp_gain[0],
        "home_max_comp_gain": max_comp_gain[1],
        "away_max_rush_gain": max_rush_gain[0],
        "home_max_rush_gain": max_rush_gain[1],
        "away_fourth_down_att": fourth_down_att[0],
        "home_fourth_down_att": fourth_down_att[1],
        "away_rz_trips": rz_trips[0],
        "home_rz_trips": rz_trips[1],
        "away_rz_tds": rz_tds[0],
        "home_rz_tds": rz_tds[1],
        "total_plays": total_plays,
    }

    home_win_vec = (home_score > away_score).astype(np.float64) + 0.5 * (home_score == away_score).astype(np.float64)
    away_win_p = float(np.mean(away_score > home_score) + 0.5 * np.mean(away_score == home_score))
    home_win_p = 1.0 - away_win_p
    aw_tot_plays_vec = np.maximum(1.0, pass_att[0] + rush_att[0] + sacks_taken[0])
    hm_tot_plays_vec = np.maximum(1.0, pass_att[1] + rush_att[1] + sacks_taken[1])
    aw_dropbacks_vec = pass_att[0] + sacks_taken[0] + qb_scrambles[0]
    hm_dropbacks_vec = pass_att[1] + sacks_taken[1] + qb_scrambles[1]

    cv_mat = np.column_stack([
        raw_t_aw,
        raw_t_hm,
        env_tempo_shock,
        opening_recv.astype(np.float64) - 0.5,
        cv_comp[0],
        cv_comp[1],
        cv_pass_gamma[0],
        cv_pass_gamma[1],
        cv_run_gamma[0],
        cv_run_gamma[1],
        cv_sack[0],
        cv_sack[1],
        cv_int[0],
        cv_int[1],
        cv_fumb[0],
        cv_fumb[1],
        cv_dpi[0],
        cv_dpi[1],
        cv_fg[0],
        cv_fg[1],
        cv_bonus_pts[0],
        cv_bonus_pts[1],
    ])
    rizzo_vr = _compute_rizzo_antithetic_and_cv_diagnostics(
        home_margin=home_margin,
        total_pts=total_pts,
        home_win_ind=home_win_vec,
        cv_mat=cv_mat,
        antithetic_enabled=antithetic_enabled,
    )
    raw_margin_mean = float(np.mean(home_margin))
    raw_total_mean = float(np.mean(total_pts))
    rizzo_vr["raw_unadjusted_margin_mean"] = round(raw_margin_mean, 4)
    rizzo_vr["raw_unadjusted_total_mean"] = round(raw_total_mean, 4)
    rizzo_vr["raw_unadjusted_home_win_prob"] = round(home_win_p, 5)

    cv_margin_mean = float(rizzo_vr["margin_mean_cv_adjusted"])
    cv_total_mean = float(rizzo_vr["total_mean_cv_adjusted"])
    cv_home_win_p = round(float(rizzo_vr["home_win_prob_cv_adjusted"]), 4)
    cv_away_win_p = round(1.0 - cv_home_win_p, 4)
    cv_home_score_mean = 0.5 * (cv_total_mean + cv_margin_mean)
    cv_away_score_mean = 0.5 * (cv_total_mean - cv_margin_mean)

    # Zero-bookmaker Baker-McHale (2013 Model 1) exact-score uniformization cross-check + Goldner Markov EP
    from intelligence.kernels.baker_mchale_exact_score_and_qb_perturbation import (
        compute_kl_sim_vs_analytic_nats,
        solve_baker_mchale_uniformization,
    )

    wov2_cal_sim = _load_wov2_calibration_bundle(REPO_ROOT)
    qbp_sim = wov2_cal_sim["qbp"]
    bm_eng = qbp_sim.get("baker_mchale_exact_score_engine") or {}
    bm_fit = bm_eng.get("fitted_model1_market_free_params") or bm_eng.get("nflverse_2026_model1_fit") or {}
    bm_p_rel = bm_fit.get("p_rel", [-0.4066, -3.0126, -3.4959, -4.3911])
    if not isinstance(bm_p_rel, (list, tuple)) or len(bm_p_rel) != 4:
        bm_p_rel = [-0.4066, -3.0126, -3.4959, -4.3911]
    bm_max_pts = 48
    bm_h_lin = round(float(np.clip((float(hm_p["holistic_epa_shift"]) + rt_epa_add[1]) * 1.35, -0.35, 0.35)), 3)
    bm_a_lin = round(float(np.clip((float(aw_p["holistic_epa_shift"]) + rt_epa_add[0]) * 1.35, -0.35, 0.35)), 3)
    bm_ck = ("bm_sol", bm_h_lin, bm_a_lin, bm_max_pts)
    bm_sol = _WOV2_CAL_CACHE.get(bm_ck)
    if bm_sol is None:
        bm_sol = solve_baker_mchale_uniformization(
            home_linpred=bm_h_lin,
            away_linpred=bm_a_lin,
            c_1=float(bm_fit.get("c_1", 0.98)),
            p_rel=bm_p_rel,
            c_h=float(bm_fit.get("c_h", 0.075)),
            gamma_1=float(bm_fit.get("gamma_1", -0.0163)),
            gamma_2=float(bm_fit.get("gamma_2", -0.0027)),
            max_points=bm_max_pts,
        )
        _WOV2_CAL_CACHE[bm_ck] = bm_sol
    bm_ana_grid = np.asarray(bm_sol["score_grid"], dtype=np.float64)
    bm_h_idx = np.clip(np.rint(home_score).astype(np.int64), 0, bm_max_pts)
    bm_a_idx = np.clip(np.rint(away_score).astype(np.int64), 0, bm_max_pts)
    bm_sim_grid = np.zeros((bm_max_pts + 1, bm_max_pts + 1), dtype=np.float64)
    np.add.at(bm_sim_grid, (bm_h_idx, bm_a_idx), 1.0 / max(1.0, float(n)))
    bm_edges = [0, 14, 21, 28, bm_max_pts + 1]
    bm_sim_b = np.zeros((4, 4), dtype=np.float64)
    bm_ana_b = np.zeros((4, 4), dtype=np.float64)
    for bi in range(4):
        for bj in range(4):
            bm_sim_b[bi, bj] = float(np.sum(bm_sim_grid[bm_edges[bi] : bm_edges[bi + 1], bm_edges[bj] : bm_edges[bj + 1]]))
            bm_ana_b[bi, bj] = float(np.sum(bm_ana_grid[bm_edges[bi] : bm_edges[bi + 1], bm_edges[bj] : bm_edges[bj + 1]]))
    bm_kl = compute_kl_sim_vs_analytic_nats(bm_sim_b, bm_ana_b, disagreement_threshold_nats=0.15)
    goldner_blk = qbp_sim.get("goldner_absorbing_markov_ep") or {}
    bm_crosscheck = {
        "schema": "baker_mchale_2013_model1_market_free_sim_crosscheck_v1",
        "zero_bookmaker_verified": True,
        "kl_sim_vs_analytic_nats": round(float(bm_kl.get("kl_sim_vs_analytic_nats", 0.0)), 6),
        "disagreement_flag": bool(bm_kl.get("disagreement_flag", False)),
        "analytic_home_win_prob_incl_ot": round(float(bm_sol["home_win_prob_incl_ot"]), 4),
        "analytic_expected_margin_home": round(float(bm_sol["expected_margin_home"]), 2),
        "analytic_expected_total_points": round(float(bm_sol["expected_total_points"]), 2),
        "ep_reference_divergence": qbp_sim.get("ep_reference_divergence", goldner_blk.get("ep_reference_divergence")),
        "first_play_transition_row": qbp_sim.get("first_play_transition_row", goldner_blk.get("first_play_transition_row")),
    }

    return {
        "schema": "sovereign_v61_pure_coach_first_sim_result_v2",
        "zero_bookmaker_verified": True,
        "n_sims": n,
        "fg_lut_35_58": fg_lut[35:59].round(4).tolist(),
        "rizzo_variance_reduction": rizzo_vr,
        "baker_mchale_analytic_crosscheck": bm_crosscheck,
        "summary": {
            "away_team": aw_p["team"],
            "home_team": hm_p["team"],
            "away_score_mean": round(cv_away_score_mean, 2),
            "home_score_mean": round(cv_home_score_mean, 2),
            "gse_fair_home_spread": round(-cv_margin_mean, 2),
            "gse_fair_total": round(cv_total_mean, 2),
            "margin_sd": round(float(np.std(home_margin)), 2),
            "total_sd": round(float(np.std(total_pts)), 2),
            "away_win_prob": cv_away_win_p,
            "home_win_prob": cv_home_win_p,
            "overtime_rate": round(float(np.mean(tied_reg)), 4),
            "away_pass_yds_mean": round(float(np.mean(pass_yds[0])), 1),
            "home_pass_yds_mean": round(float(np.mean(pass_yds[1])), 1),
            "away_rush_yds_mean": round(float(np.mean(rush_yds[0])), 1),
            "home_rush_yds_mean": round(float(np.mean(rush_yds[1])), 1),
            "away_pass_att_mean": round(float(np.mean(pass_att[0])), 2),
            "home_pass_att_mean": round(float(np.mean(pass_att[1])), 2),
            "away_plays_mean": round(float(np.mean(pass_att[0] + rush_att[0] + sacks_taken[0])), 1),
            "home_plays_mean": round(float(np.mean(pass_att[1] + rush_att[1] + sacks_taken[1])), 1),
            "away_pass_rate_mean": round(float(np.mean(aw_dropbacks_vec / aw_tot_plays_vec)), 4),
            "home_pass_rate_mean": round(float(np.mean(hm_dropbacks_vec / hm_tot_plays_vec)), 4),
            "away_trailing_pass_rate_mean": round(float(np.sum(trail_dropbacks[0]) / max(1.0, float(np.sum(trail_scrim_plays[0])))), 4),
            "home_trailing_pass_rate_mean": round(float(np.sum(trail_dropbacks[1]) / max(1.0, float(np.sum(trail_scrim_plays[1])))), 4),
            "away_leading_pass_rate_mean": round(float(np.sum(lead_dropbacks[0]) / max(1.0, float(np.sum(lead_scrim_plays[0])))), 4),
            "home_leading_pass_rate_mean": round(float(np.sum(lead_dropbacks[1]) / max(1.0, float(np.sum(lead_scrim_plays[1])))), 4),
            "away_ypa_mean": round(float(np.sum(pass_yds[0]) / max(1.0, float(np.sum(pass_att[0])))), 3),
            "home_ypa_mean": round(float(np.sum(pass_yds[1]) / max(1.0, float(np.sum(pass_att[1])))), 3),
            "away_sack_rate_mean": round(float(np.sum(sacks_taken[0]) / max(1.0, float(np.sum(pass_att[0] + sacks_taken[0])))), 4),
            "home_sack_rate_mean": round(float(np.sum(sacks_taken[1]) / max(1.0, float(np.sum(pass_att[1] + sacks_taken[1])))), 4),
            "away_fourth_down_att_mean": round(float(np.mean(fourth_down_att[0])), 3),
            "home_fourth_down_att_mean": round(float(np.mean(fourth_down_att[1])), 3),
            "away_rz_td_conv_rate": round(float(np.sum(rz_tds[0]) / max(1.0, float(np.sum(rz_trips[0])))), 4),
            "home_rz_td_conv_rate": round(float(np.sum(rz_tds[1]) / max(1.0, float(np.sum(rz_trips[1])))), 4),
            "away_total_tds_mean": round(float(np.mean(pass_tds[0] + rush_tds[0])), 3),
            "home_total_tds_mean": round(float(np.mean(pass_tds[1] + rush_tds[1])), 3),
            "fg_lut_35_58_mean": round(float(np.mean(fg_lut[35:59])), 4),
            "rizzo_variance_reduction_diagnostics": rizzo_vr,
            "baker_mchale_analytic_crosscheck": bm_crosscheck,
        },
        "vectors": vectors,
    }


# ---------------------------------------------------------------------------
# BK-553: 2-Band Concept-Conditioned `aDOT`/`YPR` Player Allocator + Full 360 Derivatives
# ---------------------------------------------------------------------------


def allocate_pure_coach_first_players(
    tensor: Mapping[str, Any],
    sim_result: Mapping[str, Any],
    *,
    excluded_players: Sequence[Mapping[str, Any]] = (),
    questionable_players: Sequence[Mapping[str, Any]] = (),
    extra_active_athletes: Sequence[Mapping[str, Any]] = (),
    gse_213_athlete_priors: Mapping[str, Any] | None = None,
    corpus_non_epa_scalars: Mapping[str, Any] | None = None,
    coach_mind_upstream_priors: Mapping[str, Any] | None = None,
    treecomp_override: Mapping[str, Any] | None = None,
    seed: int = 20261125,
    repo_root: Path = REPO_ROOT,
) -> Dict[str, Any]:
    """
    BK-553: Allocates conserved 2-band concept-conditioned receiving (`short_screen` vs
    `inter_deep` via shrunk `aDOT` & `YPR`), rushing (`CMU DELPHI` + `BK-127` turf RTP
    hazard), passing, discrete TDs (`rec_tds`, `rush_tds`, `anytime_td_prob`, `2+_td_prob`,
    `first_td_prob`), Kicker (`fg_made`, `pat_made`, `kicking_points`), IDP (`tackles`,
    `sacks`), simulated `1Q`/`1H` player projections (zero `0.49x` shortcuts), and
    `Longest Play` quantiles with 0% book lines.
    """
    assert_zero_bookmaker_contamination_pre_stage5(tensor)
    if gse_213_athlete_priors is not None:
        assert_zero_bookmaker_contamination_pre_stage5(gse_213_athlete_priors)
    if corpus_non_epa_scalars is not None:
        assert_zero_bookmaker_contamination_pre_stage5(corpus_non_epa_scalars)
    if coach_mind_upstream_priors is not None:
        assert_zero_bookmaker_contamination_pre_stage5(coach_mind_upstream_priors)
    if treecomp_override is not None:
        assert_zero_bookmaker_contamination_pre_stage5(treecomp_override)

    rng = np.random.default_rng(int(seed) + 77)
    vecs = sim_result["vectors"]
    n = int(sim_result["n_sims"])
    week = int(tensor["week"])
    feats = load_causal_2026_coach_and_roster_features(int(tensor["causal_max_week_used"]), repo_root=repo_root)
    nov28_bundle = _load_nov28_morning_analytics_and_coaching_tables(season=2026, repo_root=repo_root)
    trades_map, ir_ramp_map, role_snap_override = _load_stage0_trades_and_ir_ramp(week, repo_root=repo_root)
    wov2_cal_alloc = _load_wov2_calibration_bundle(repo_root=repo_root)
    tc_c_hat = float(
        (treecomp_override.get("c_hat") if isinstance(treecomp_override, Mapping) and treecomp_override.get("c_hat") is not None else None)
        or wov2_cal_alloc["tc_c_hat"]
    )
    dfs_ov_weights = wov2_cal_alloc["lw"].get("dfs_metric_overlays_learned_weights") or {}
    dfs_ov_vals = [
        abs(float(v.get("learned_log_odds_weight", v.get("weight", 0.08))))
        if isinstance(v, Mapping)
        else (abs(float(v)) if isinstance(v, (int, float)) else 0.08)
        for v in dfs_ov_weights.values()
    ]
    dfs_overlay_blend_cap = float(np.clip(0.14 + 0.80 * (float(np.mean(dfs_ov_vals)) if dfs_ov_vals else 0.08), 0.10, 0.28))
    tc_player_lookup: Dict[str, Dict[str, Dict[str, Any]]] = {
        k: {mk: dict(mv) for mk, mv in v.items()}
        for k, v in wov2_cal_alloc["tc_by_player"].items()
    }
    if isinstance(treecomp_override, Mapping):
        ov_players = treecomp_override.get("players") if isinstance(treecomp_override.get("players"), Mapping) else treecomp_override
        for pk, pv in ov_players.items():
            if pk == "c_hat" or not isinstance(pv, Mapping):
                continue
            pk_low = str(pk).strip().lower()
            for mk, mv in pv.items():
                if isinstance(mv, Mapping):
                    tc_player_lookup.setdefault(pk_low, {})[str(mk)] = {
                        "ess": float(mv.get("ess", 25.0) or 25.0),
                        "fragile_low_ess": bool(mv.get("fragile_low_ess", False)),
                        "comp_realized_mean": float(mv.get("comp_realized_mean", mv.get("comp_mean", 0.0)) or 0.0),
                    }

    tensor_up_priors = tensor.get("player_upstream_priors") if isinstance(tensor.get("player_upstream_priors"), Mapping) else {}
    eff_g213_raw: Dict[str, Any] = {}
    if isinstance(tensor_up_priors.get("gse_213_athlete_priors"), Mapping):
        eff_g213_raw.update(dict(tensor_up_priors["gse_213_athlete_priors"]))
    if isinstance(gse_213_athlete_priors, Mapping):
        eff_g213_raw.update(dict(gse_213_athlete_priors))
    eff_g213_by_low = {str(k).strip().lower(): v for k, v in eff_g213_raw.items()}

    eff_mult_raw: Dict[str, Any] = {}
    if isinstance(tensor_up_priors.get("player_target_and_carry_multipliers"), Mapping):
        eff_mult_raw.update(dict(tensor_up_priors["player_target_and_carry_multipliers"]))
    if isinstance(corpus_non_epa_scalars, Mapping) and isinstance(corpus_non_epa_scalars.get("player_target_and_carry_multipliers"), Mapping):
        eff_mult_raw.update(dict(corpus_non_epa_scalars["player_target_and_carry_multipliers"]))
    if isinstance(coach_mind_upstream_priors, Mapping) and isinstance(coach_mind_upstream_priors.get("player_target_and_carry_multipliers"), Mapping):
        eff_mult_raw.update(dict(coach_mind_upstream_priors["player_target_and_carry_multipliers"]))
    eff_mult_by_low = {str(k).strip().lower(): v for k, v in eff_mult_raw.items()}

    excl_set = {
        (_display_team(str(x.get("team", ""))), str(x.get("name", "")).strip().lower())
        for x in excluded_players
        if x.get("name")
    }
    q_map: Dict[Tuple[str, str], str] = {}
    for x in questionable_players:
        if x.get("name"):
            q_map[(_display_team(str(x.get("team", ""))), str(x.get("name", "")).strip().lower())] = str(x.get("injury", "Hamstring"))

    player_vectors: Dict[Tuple[str, str], np.ndarray] = {}
    player_summaries: Dict[str, Dict[str, Any]] = {}
    team_conservation: Dict[str, Dict[str, Any]] = {}
    td_scorer_table: List[Dict[str, Any]] = []
    longest_play_table: List[Dict[str, Any]] = []
    q1_h1_player_table: List[Dict[str, Any]] = []
    idp_sack_table: List[Dict[str, Any]] = []

    for side_key in ("away", "home"):
        prof = tensor[side_key]
        tm_disp = str(prof["team"])
        tm_norm = str(prof["norm_team"])
        qb1_nm = str(prof["qb1_name"])
        ol_outs = len(prof["ol_out_slots"])
        is_turf = bool(prof["is_artificial_turf"])

        # Build clean active team roster with mid-season trade re-binding & eviction!
        roster_by_name: Dict[str, Dict[str, Any]] = {}
        candidate_logs: Dict[str, Tuple[List[Dict[str, Any]], float]] = {}

        for p_key, logs in feats["player_logs"].items():
            if not p_key.startswith(f"{tm_norm}::"):
                continue
            nm = logs[-1]["name"]
            # Evict if traded away to another team!
            if nm in trades_map and trades_map[nm]["to"] != tm_disp:
                continue
            if (tm_disp, nm.strip().lower()) in excl_set:
                continue
            candidate_logs[nm] = (logs, 1.0)

        # Bind players traded TO `tm_disp` using their 2026 logs + `BK-519` acclimation factor!
        for tr_nm, tr_info in trades_map.items():
            if tr_info["to"] == tm_disp and (tm_disp, tr_nm.strip().lower()) not in excl_set:
                all_l = feats["player_logs_by_name"].get(tr_nm, [])
                if all_l:
                    if tr_info.get("bk519_mult") is not None:
                        accl_m = float(tr_info["bk519_mult"])
                    else:
                        accl = compute_midseason_trade_acclimation(
                            position=tr_info["position"],
                            weeks_with_new_team=max(1, tr_info["weeks_with_team"]),
                            pre_trade_snap_share=0.68,
                        )
                        accl_m = float(accl.get("acclimation_multiplier", 0.85))
                    candidate_logs[tr_nm] = (all_l, accl_m)

        for nm, (logs, trade_mult) in candidate_logs.items():
            gp = max(1, len(logs))
            pos = logs[-1]["position"]
            ir_mult = float(ir_ramp_map.get(nm, 1.0))
            comb_mult = trade_mult * ir_mult

            rec_y_s = sum(x["receiving_yards"] for x in logs) / gp
            rec_y_ewma = _ewma_weighted_mean([(int(x.get("week", i + 1)), x["receiving_yards"]) for i, x in enumerate(logs)], decay=0.65)
            rec_y_l4 = 0.65 * rec_y_ewma + 0.35 * rec_y_s
            rec_s = sum(x["receptions"] for x in logs) / gp
            rec_ewma = _ewma_weighted_mean([(int(x.get("week", i + 1)), x["receptions"]) for i, x in enumerate(logs)], decay=0.65)
            rec_l4 = 0.65 * rec_ewma + 0.35 * rec_s
            tgt_s = sum(x["targets"] for x in logs) / gp
            tgt_ewma = _ewma_weighted_mean([(int(x.get("week", i + 1)), x["targets"]) for i, x in enumerate(logs)], decay=0.65)
            tgt_l4 = 0.65 * tgt_ewma + 0.35 * tgt_s
            car_s = sum(x["carries"] for x in logs) / gp
            car_ewma = _ewma_weighted_mean([(int(x.get("week", i + 1)), x["carries"]) for i, x in enumerate(logs)], decay=0.65)
            car_l4 = 0.65 * car_ewma + 0.35 * car_s
            ry_s = sum(x["rushing_yards"] for x in logs) / gp
            ry_ewma = _ewma_weighted_mean([(int(x.get("week", i + 1)), x["rushing_yards"]) for i, x in enumerate(logs)], decay=0.65)
            ry_l4 = 0.65 * ry_ewma + 0.35 * ry_s
            tk_s = sum(x["def_tackles_solo"] + x["def_tackle_assists"] for x in logs) / gp
            tk_ewma = _ewma_weighted_mean([(int(x.get("week", i + 1)), x["def_tackles_solo"] + x["def_tackle_assists"]) for i, x in enumerate(logs)], decay=0.65)
            tk_l4 = 0.65 * tk_ewma + 0.35 * tk_s
            sk_s = sum(x["def_sacks"] for x in logs) / gp

            tot_tgts = sum(x["targets"] for x in logs)
            tot_recs = sum(x["receptions"] for x in logs)
            tot_air = sum(x["receiving_air_yards"] for x in logs)
            tot_rec_y = sum(x["receiving_yards"] for x in logs)
            pos_adot_prior = 1.4 if pos == "RB" else (6.8 if pos == "TE" else 10.8)
            pos_ypr_prior = 7.1 if pos == "RB" else (9.6 if pos == "TE" else 13.0)
            shrunk_adot = (tot_air + 14.0 * pos_adot_prior) / (tot_tgts + 14.0)
            shrunk_ypr = (tot_rec_y + 10.0 * pos_ypr_prior) / (tot_recs + 10.0)

            base_snap = feats["snap_share_map"].get((tm_norm, nm.strip().lower()), 0.52 if gp >= 4 else 0.25)
            snap_pct = float(role_snap_override.get(nm, base_snap))
            is_q = (tm_disp, nm.strip().lower()) in q_map

            hapm_tgt_val = comb_mult * compute_wowy_hapm_stability_blend(tgt_s, tgt_l4, gp)["hapm_projected_per_game"]
            hapm_rcy_val = comb_mult * compute_wowy_hapm_stability_blend(rec_y_s, rec_y_l4, gp)["hapm_projected_per_game"]
            hapm_rec_val = comb_mult * compute_wowy_hapm_stability_blend(rec_s, rec_l4, gp)["hapm_projected_per_game"]
            hapm_car_val = comb_mult * compute_wowy_hapm_stability_blend(car_s, car_l4, gp)["hapm_projected_per_game"]
            hapm_ry_val = comb_mult * compute_wowy_hapm_stability_blend(ry_s, ry_l4, gp)["hapm_projected_per_game"]

            g213_p = eff_g213_by_low.get(nm.strip().lower())
            if isinstance(g213_p, Mapping):
                eb_rcy = float(g213_p.get("eb_shrunk_rec_yds_prior", 0.0) or 0.0)
                if eb_rcy > 0.0:
                    old_rcy = max(4.0, hapm_rcy_val)
                    hapm_rcy_val = 0.78 * hapm_rcy_val + 0.22 * eb_rcy
                    rec_y_l4 = 0.82 * rec_y_l4 + 0.18 * eb_rcy
                    rc_ratio = float(np.clip(hapm_rcy_val / old_rcy, 0.84, 1.20))
                    hapm_rec_val *= rc_ratio
                    rec_l4 *= rc_ratio
                eb_ry = float(g213_p.get("eb_shrunk_rush_yds_prior", 0.0) or 0.0)
                if eb_ry > 0.0:
                    old_ry = max(4.0, hapm_ry_val)
                    hapm_ry_val = 0.78 * hapm_ry_val + 0.22 * eb_ry
                    ry_l4 = 0.82 * ry_l4 + 0.18 * eb_ry
                    ry_ratio = float(np.clip(hapm_ry_val / old_ry, 0.84, 1.20))
                    hapm_car_val *= ry_ratio
                    car_l4 *= ry_ratio

            # Millington & Powers `treecomp` terminal-node historical similarity (`c_hat = 20.7` EB shrinkage)
            tc_entry_map = dict(tc_player_lookup.get(nm.strip().lower()) or {})
            if isinstance(g213_p, Mapping) and isinstance(g213_p.get("treecomp_similarity"), Mapping):
                for tmk, tmv in g213_p["treecomp_similarity"].items():
                    if isinstance(tmv, Mapping):
                        tc_entry_map[str(tmk)] = dict(tmv)
            tc_fragile = False
            tc_ess_min: Optional[float] = None
            tc_applied_meta: Dict[str, Any] = {}
            tc_rec_row = tc_entry_map.get("receiving_yards") or tc_entry_map.get("rec_yds")
            if isinstance(tc_rec_row, Mapping) and float(tc_rec_row.get("comp_realized_mean", 0.0) or 0.0) > 0.0:
                ess_rc = max(1.0, float(tc_rec_row.get("ess", 20.0) or 20.0))
                comp_rc = float(tc_rec_row["comp_realized_mean"])
                w_tc_rc = dfs_overlay_blend_cap * (ess_rc / (ess_rc + tc_c_hat))
                old_rc2 = max(4.0, hapm_rcy_val)
                hapm_rcy_val = (1.0 - w_tc_rc) * hapm_rcy_val + w_tc_rc * comp_rc
                rec_y_l4 = (1.0 - 0.85 * w_tc_rc) * rec_y_l4 + 0.85 * w_tc_rc * comp_rc
                rc_mult_tc = float(np.clip(hapm_rcy_val / old_rc2, 0.84, 1.18))
                hapm_rec_val *= rc_mult_tc
                rec_l4 *= rc_mult_tc
                tc_fragile = tc_fragile or bool(tc_rec_row.get("fragile_low_ess", ess_rc < 15.0))
                tc_ess_min = ess_rc if tc_ess_min is None else min(tc_ess_min, ess_rc)
                tc_applied_meta["receiving_yards"] = {
                    "ess": round(ess_rc, 3),
                    "eb_weight": round(w_tc_rc, 4),
                    "comp_realized_mean": round(comp_rc, 2),
                }
            tc_rush_row = tc_entry_map.get("rushing_yards") or tc_entry_map.get("rush_yds")
            if isinstance(tc_rush_row, Mapping) and float(tc_rush_row.get("comp_realized_mean", 0.0) or 0.0) > 0.0:
                ess_ry = max(1.0, float(tc_rush_row.get("ess", 20.0) or 20.0))
                comp_ry = float(tc_rush_row["comp_realized_mean"])
                w_tc_ry = dfs_overlay_blend_cap * (ess_ry / (ess_ry + tc_c_hat))
                old_ry2 = max(4.0, hapm_ry_val)
                hapm_ry_val = (1.0 - w_tc_ry) * hapm_ry_val + w_tc_ry * comp_ry
                ry_l4 = (1.0 - 0.85 * w_tc_ry) * ry_l4 + 0.85 * w_tc_ry * comp_ry
                ry_mult_tc = float(np.clip(hapm_ry_val / old_ry2, 0.84, 1.18))
                hapm_car_val *= ry_mult_tc
                car_l4 *= ry_mult_tc
                tc_fragile = tc_fragile or bool(tc_rush_row.get("fragile_low_ess", ess_ry < 15.0))
                tc_ess_min = ess_ry if tc_ess_min is None else min(tc_ess_min, ess_ry)
                tc_applied_meta["rushing_yards"] = {
                    "ess": round(ess_ry, 3),
                    "eb_weight": round(w_tc_ry, 4),
                    "comp_realized_mean": round(comp_ry, 2),
                }

            mult_p = eff_mult_by_low.get(nm.strip().lower())
            if isinstance(mult_p, Mapping):
                corp_tgt_m = float(np.clip(float(mult_p.get("target_mult", mult_p.get("rec_mult", 1.0))), 0.80, 1.25))
                corp_car_m = float(np.clip(float(mult_p.get("carry_mult", mult_p.get("rush_mult", 1.0))), 0.80, 1.25))
            elif mult_p is not None:
                corp_tgt_m = float(np.clip(float(mult_p), 0.80, 1.25))
                corp_car_m = float(np.clip(float(mult_p), 0.80, 1.25))
            else:
                corp_tgt_m, corp_car_m = 1.0, 1.0

            ab1_p, ab2_p, _ = _abbr_player_token(nm)
            yv_p = nov28_bundle["yac_by_abbr"].get(ab1_p, nov28_bundle["yac_by_abbr"].get(ab2_p))
            s3v_p = nov28_bundle["rec3d_by_abbr"].get(ab1_p, nov28_bundle["rec3d_by_abbr"].get(ab2_p))
            nov28_ypr_mult = 1.0 + (float(np.clip((float(yv_p) - 5.60) * 0.012, -0.035, 0.035)) if yv_p is not None else 0.0)
            nov28_tgt_mult = 1.0 + (float(np.clip((float(s3v_p) - 48.0) * 0.0012, -0.03, 0.03)) if s3v_p is not None else 0.0)

            roster_by_name[nm] = {
                "name": nm,
                "team": tm_disp,
                "position": pos,
                "gp": gp,
                "snap_pct": snap_pct,
                "adot": shrunk_adot,
                "ypr": shrunk_ypr * nov28_ypr_mult,
                "hapm_targets": hapm_tgt_val * corp_tgt_m * nov28_tgt_mult,
                "hapm_rec_yds": hapm_rcy_val * corp_tgt_m * nov28_ypr_mult,
                "hapm_rec": hapm_rec_val * corp_tgt_m * nov28_tgt_mult,
                "hapm_carries": hapm_car_val * corp_car_m,
                "hapm_rush_yds": hapm_ry_val * corp_car_m,
                "hapm_tackles": comb_mult * compute_wowy_hapm_stability_blend(tk_s, tk_l4, gp)["hapm_projected_per_game"],
                "sacks_pg": comb_mult * sk_s,
                "rec_td_rate": (sum(x["receiving_tds"] for x in logs) + 0.35) / (gp + 5.0),
                "rush_td_rate": (sum(x["rushing_tds"] for x in logs) + 0.30) / (gp + 5.0),
                "solo_share": (sum(x["def_tackles_solo"] for x in logs) + 2.0) / (sum(x["def_tackles_solo"] + x["def_tackle_assists"] for x in logs) + 3.5),
                "is_questionable": is_q,
                "q_injury": q_map.get((tm_disp, nm.strip().lower()), ""),
                "l4_rec_yds": rec_y_l4 * corp_tgt_m * nov28_ypr_mult,
                "l4_rec": rec_l4 * corp_tgt_m * nov28_tgt_mult,
                "l4_carries": car_l4 * corp_car_m,
                "l4_rush_yds": ry_l4 * corp_car_m,
                "tc_fragile_low_ess": bool(tc_fragile),
                "tc_ess_min": tc_ess_min,
                "tc_applied_meta": tc_applied_meta,
            }

        all_def_pos = ("LB", "ILB", "OLB", "MLB", "S", "FS", "SS", "SAF", "CB", "DB", "DE", "DT", "NT", "DL", "EDGE")
        for ex_a in extra_active_athletes:
            if _display_team(str(ex_a.get("team", ""))) != tm_disp:
                continue
            nm = str(ex_a.get("name", "")).strip()
            if not nm or nm in roster_by_name or (tm_disp, nm.lower()) in excl_set:
                continue
            pos = str(ex_a.get("position", "WR")).upper()
            roster_by_name[nm] = {
                "name": nm, "team": tm_disp, "position": pos, "gp": 1, "snap_pct": 0.28,
                "adot": 1.5 if pos == "RB" else (6.5 if pos == "TE" else 10.5),
                "ypr": 7.0 if pos == "RB" else (9.4 if pos == "TE" else 12.6),
                "hapm_targets": 1.6 if pos in ("WR", "TE") else 0.7,
                "hapm_rec_yds": 12.0 if pos in ("WR", "TE") else 4.5,
                "hapm_rec": 1.1 if pos in ("WR", "TE") else 0.5,
                "hapm_carries": 2.2 if pos == "RB" else 0.0,
                "hapm_rush_yds": 9.0 if pos == "RB" else 0.0,
                "hapm_tackles": 3.8 if pos in all_def_pos else 0.0,
                "sacks_pg": 0.18 if pos in ("DE", "OLB", "DT", "NT", "DL", "EDGE") else 0.0,
                "rec_td_rate": 0.08, "rush_td_rate": 0.06, "solo_share": 0.58,
                "is_questionable": (tm_disp, nm.lower()) in q_map, "q_injury": "",
                "l4_rec_yds": 12.0, "l4_rec": 1.1, "l4_carries": 2.2, "l4_rush_yds": 9.0,
            }

        # 1) QB1 Projections (`incl. Longest Completion, 1Q/1H Passing, QB Rush TDs`)
        if qb1_nm:
            py_v = vecs[f"{side_key}_pass_yds"].copy()
            pa_v = vecs[f"{side_key}_pass_att"].copy()
            pc_v = vecs[f"{side_key}_pass_comp"].copy()
            ptd_v = vecs[f"{side_key}_pass_tds"].copy()
            int_v = vecs[f"{side_key}_ints"].copy()
            qry_v = vecs[f"{side_key}_qb_rush_yds"].copy()
            qcar_v = vecs[f"{side_key}_qb_scrambles"] + vecs[f"{side_key}_kneeldowns"]
            qrtd_v = vecs[f"{side_key}_qb_rush_tds"].copy()
            long_cmp_v = vecs[f"{side_key}_max_comp_gain"].copy()
            for sk, vv in (
                ("pass_yds", py_v), ("pass_attempts", pa_v), ("pass_completions", pc_v),
                ("pass_tds", ptd_v), ("interceptions", int_v), ("rush_yds", qry_v),
                ("carries", qcar_v), ("rush_tds", qrtd_v), ("longest_completion", long_cmp_v),
            ):
                player_vectors[(qb1_nm, sk)] = vv
            player_summaries[qb1_nm] = _summarize_player_entry(qb1_nm, tm_disp, "QB", {
                "pass_yds": py_v, "pass_attempts": pa_v, "pass_completions": pc_v,
                "pass_tds": ptd_v, "interceptions": int_v, "rush_yds": qry_v,
                "carries": qcar_v, "rush_tds": qrtd_v, "longest_completion": long_cmp_v,
            })
            q1_h1_player_table.append({
                "athlete": qb1_nm, "team": tm_disp, "position": "QB",
                "q1_pass_yds_mean": round(float(np.mean(vecs[f"{side_key}_q1_pass_yds"])), 2),
                "h1_pass_yds_mean": round(float(np.mean(vecs[f"{side_key}_h1_pass_yds"])), 2),
            })
            longest_play_table.append({
                "athlete": qb1_nm, "team": tm_disp, "market": "Longest Completion",
                "mean": round(float(np.mean(long_cmp_v)), 2),
                "p50": round(float(np.percentile(long_cmp_v, 50)), 2),
            })

        # 2) 2-Band Concept-Conditioned Receiving Pool (`Band A: Short/Screen` vs `Band B: Inter/Deep`)
        other_depth_rec_yds = np.zeros(n, dtype=np.float64)
        other_depth_h1_rec_yds = np.zeros(n, dtype=np.float64)
        other_depth_rush_yds = np.zeros(n, dtype=np.float64)
        rec_cands = [p for p in roster_by_name.values() if p["position"] in ("WR", "TE", "RB")]
        if rec_cands:
            tes_sorted = sorted(
                [p for p in rec_cands if p["position"] == "TE"],
                key=lambda x: (-float(x["snap_pct"]) * min(1.0, float(x["gp"]) / 4.0), -float(x["hapm_targets"]), -int(x["gp"])),
            )
            inline_te1_nm = tes_sorted[0]["name"] if tes_sorted else ""
            inline_te_top2 = {t["name"] for t in tes_sorted[:2]}
            wr_te_outs = int(prof["wr_te_out_cnt"])
            wrs_sorted = sorted([p for p in rec_cands if p["position"] == "WR"], key=lambda x: (-x["hapm_targets"], -x["snap_pct"]))
            top_active_wrs = {p["name"] for p in wrs_sorted[:3]}

            band_a_comp_w: List[float] = []
            band_b_comp_w: List[float] = []
            rec_td_w: List[float] = []

            for p in rec_cands:
                raw_rec = (0.45 * float(p["hapm_rec"]) + 0.55 * float(p["l4_rec"])) if p["gp"] >= 5 else max(0.25, float(p["hapm_rec"]))
                # Recent-debut WRs (`gp <= 2`, e.g. CJ Daniels 61% W10 snaps) step into vacated WR1+WR2 snaps!
                eff_snap = max(float(p["snap_pct"]), 0.58) if (p["position"] == "WR" and int(p["gp"]) <= 2 and wr_te_outs >= 2) else float(p["snap_pct"])
                route_snap_mult = 0.22 + 0.78 * eff_snap
                base_rec = max(0.08, raw_rec * route_snap_mult)
                adot_p = float(p["adot"])
                downfield_pref = _sigmoid((adot_p - 7.2) / 2.8)
                short_pref = 1.0 - downfield_pref

                # Vacated outside WR1/WR2 (`Nacua` + `Adams` Out!) elevates active WRs (`1.65x`), while multi-TE
                # `13-personnel` blocking committees (`>= 3` active TEs w/ OL injuries) stay capped on route share!
                is_active_wr = p["position"] == "WR" and (p["name"] in top_active_wrs or int(p["gp"]) <= 2)
                wr_vac_boost = (1.0 + 0.34 * min(2, wr_te_outs)) if (is_active_wr and wr_te_outs >= 2) else 1.0
                multi_te_13p_cap = 0.62 if (p["position"] == "TE" and len(tes_sorted) >= 3 and wr_te_outs >= 2) else 1.0
                # Inline TE1/TE2 stay in to chip/pass-block when >= 2 OL starters are Out (`0.54` blocking TE, `0.78` receiving TE1)
                if p["name"] == inline_te1_nm and ol_outs >= 2:
                    te_block_tax = 0.54 if float(p["l4_rec_yds"]) < 24.0 else (0.78 * multi_te_13p_cap)
                elif p["name"] in inline_te_top2 and ol_outs >= 2:
                    te_block_tax = 0.62 if float(p["l4_rec_yds"]) < 24.0 else (0.82 * multi_te_13p_cap)
                else:
                    te_block_tax = multi_te_13p_cap
                p["te1_chip_block_tax"] = round(float(te_block_tax), 4)
                q_tax = 0.88 if p["is_questionable"] else 1.0

                wa = base_rec * (0.30 + 0.70 * short_pref) * (1.35 if is_active_wr and wr_te_outs >= 2 else 1.0) * te_block_tax * q_tax
                wb = base_rec * (0.15 + 0.85 * downfield_pref) * wr_vac_boost * te_block_tax * q_tax
                if p["position"] == "RB":
                    wb *= 0.20  # RBs rarely run 15+ yd intermediate/deep posts
                band_a_comp_w.append(max(0.01, wa))
                band_b_comp_w.append(max(0.005, wb))
                rec_td_w.append(max(0.015, float(p["rec_td_rate"]) * route_snap_mult * wr_vac_boost * te_block_tax * q_tax))

            # Include `OTHER_DEPTH_REC` bucket (`14%` when WR1+WR2 Out, `8%` normal) so remaining TEs/RBs aren't artificially inflated
            depth_sh = 0.14 if wr_te_outs >= 2 else 0.08
            band_a_arr = np.array(band_a_comp_w + [depth_sh * sum(band_a_comp_w)], dtype=np.float64)
            band_a_arr /= np.sum(band_a_arr)
            band_b_arr = np.array(band_b_comp_w + [depth_sh * sum(band_b_comp_w)], dtype=np.float64)
            band_b_arr /= np.sum(band_b_arr)

            # Sample Dirichlet world share fluctuations + discrete completions per band
            sh_a = rng.dirichlet(np.maximum(0.06, 22.0 * band_a_arr), size=n)
            sh_b = rng.dirichlet(np.maximum(0.06, 18.0 * band_b_arr), size=n)
            for idx_tc, p_tc in enumerate(rec_cands):
                if p_tc.get("tc_fragile_low_ess"):
                    for sh_mat in (sh_a, sh_b):
                        mu_col = float(np.mean(sh_mat[:, idx_tc]))
                        dev_col = (sh_mat[:, idx_tc] - mu_col) * 0.25
                        sh_mat[:, idx_tc] = np.clip(sh_mat[:, idx_tc] + dev_col, 0.001, 0.92)
                        sh_mat[:, -1] = np.clip(sh_mat[:, -1] - dev_col, 0.001, 0.92)
                        sh_mat /= np.sum(sh_mat, axis=1, keepdims=True)

            tot_sc = vecs[f"{side_key}_short_screen_comp"]
            tot_dc = vecs[f"{side_key}_inter_deep_comp"]
            tot_sy = vecs[f"{side_key}_short_screen_yds"]
            tot_dy = vecs[f"{side_key}_inter_deep_yds"]
            team_py = vecs[f"{side_key}_pass_yds"]
            team_h1_py = vecs[f"{side_key}_h1_pass_yds"]
            team_ptd = vecs[f"{side_key}_pass_tds"].astype(np.int32)

            raw_yds_cols: List[np.ndarray] = []
            for idx_p, p in enumerate(rec_cands):
                nm = p["name"]
                rec_a_f = tot_sc * sh_a[:, idx_p]
                rec_b_f = tot_dc * sh_b[:, idx_p]
                # Discrete Poisson-rounded receptions preserving realistic zero-catch tail
                rec_int = np.rint(rec_a_f + rec_b_f + rng.normal(0.0, 0.28, size=n)).clip(0.0, 22.0)
                player_vectors[(nm, "receptions")] = rec_int

                ypr_eff = (0.40 * float(p["ypr"]) + 0.60 * (float(p["l4_rec_yds"]) / max(1.0, float(p["l4_rec"])))) if (p["gp"] >= 5 and p["l4_rec"] >= 1.0) else float(p["ypr"])
                yds_est = (
                    tot_sy * sh_a[:, idx_p] * (min(1.15, max(0.68, ypr_eff / 9.2)))
                    + tot_dy * sh_b[:, idx_p] * (min(1.32, max(0.75, ypr_eff / 13.0)))
                )
                yds_est = np.where(rec_int <= 0.0, 0.0, np.maximum(1.0, yds_est))
                raw_yds_cols.append(yds_est)

            depth_yds = np.maximum(0.0, tot_sy * sh_a[:, -1] + tot_dy * sh_b[:, -1])
            tot_alloc_y = np.sum(np.column_stack(raw_yds_cols + [depth_yds]), axis=1)
            y_scale = np.where(tot_alloc_y > 1e-6, np.maximum(0.0, team_py) / np.maximum(1e-6, tot_alloc_y), 0.0)

            td_p_arr = np.array(rec_td_w + [0.04 * sum(rec_td_w)], dtype=np.float64)
            td_p_arr /= np.sum(td_p_arr)
            rec_td_draws = np.zeros((n, len(rec_cands) + 1), dtype=np.float64)
            for k_td in range(1, int(np.max(team_ptd)) + 1):
                m_k = team_ptd == k_td
                if np.any(m_k):
                    rec_td_draws[m_k] = rng.multinomial(k_td, td_p_arr, size=int(np.sum(m_k)))

            rc_mat = np.column_stack([np.rint(raw_yds_cols[idx_p] * y_scale) for idx_p in range(len(rec_cands))])
            rc_over = np.maximum(0.0, np.sum(rc_mat, axis=1) - np.maximum(0.0, team_py))
            if np.any(rc_over > 0.0):
                top_rc_j = np.argmax(rc_mat, axis=1)
                rc_mat[np.arange(n), top_rc_j] = np.maximum(0.0, rc_mat[np.arange(n), top_rc_j] - rc_over)
            other_depth_rec_yds = team_py - np.sum(rc_mat, axis=1)

            # World-by-world simulated 1H receiving yardage conserved against `vecs[f"{side_key}_h1_pass_yds"]` (ZERO 0.49x shortcuts!)
            h1_ratio = np.where(team_py > 0.0, np.clip(team_h1_py / np.maximum(1.0, team_py), 0.0, 1.0), 0.0)
            h1_rc_mat = np.rint(rc_mat * h1_ratio[:, None])
            h1_over = np.maximum(0.0, np.sum(h1_rc_mat, axis=1) - np.maximum(0.0, team_h1_py))
            if np.any(h1_over > 0.0):
                top_h1_j = np.argmax(h1_rc_mat, axis=1)
                h1_rc_mat[np.arange(n), top_h1_j] = np.maximum(0.0, h1_rc_mat[np.arange(n), top_h1_j] - h1_over)
            other_depth_h1_rec_yds = team_h1_py - np.sum(h1_rc_mat, axis=1)

            for idx_p, p in enumerate(rec_cands):
                nm = p["name"]
                rc_y = rc_mat[:, idx_p]
                h1_rc_y = h1_rc_mat[:, idx_p]
                player_vectors[(nm, "rec_yds")] = rc_y
                player_vectors[(nm, "h1_rec_yds")] = h1_rc_y
                player_vectors[(nm, "rec_tds")] = rec_td_draws[:, idx_p]
                long_rec_v = np.where(
                    player_vectors[(nm, "receptions")] <= 0.0,
                    0.0,
                    np.minimum(rc_y, np.clip(rc_y * rng.uniform(0.42, 0.72, size=n), 3.0, vecs[f"{side_key}_max_comp_gain"])),
                )
                player_vectors[(nm, "longest_reception")] = np.rint(long_rec_v)
                q1_h1_player_table.append({
                    "athlete": nm, "team": tm_disp, "position": p["position"],
                    "h1_rec_yds_mean": round(float(np.mean(h1_rc_y)), 2),
                })
        else:
            other_depth_rec_yds = vecs[f"{side_key}_pass_yds"].copy()
            other_depth_h1_rec_yds = vecs[f"{side_key}_h1_pass_yds"].copy()

        # 3) Non-QB Rushing Pool (`RB`/`FB`, gadget `WR`/`TE` - never `QB` so `qb_rush_yds` stays exact!)
        rush_cands = [
            p
            for p in roster_by_name.values()
            if p["name"] != qb1_nm
            and p["position"] in ("RB", "FB", "WR", "TE")
            and (p["position"] in ("RB", "FB") or p["hapm_carries"] >= 0.45)
        ]
        non_qb_rtd = np.maximum(0, (vecs[f"{side_key}_rush_tds"] - vecs[f"{side_key}_qb_rush_tds"]).astype(np.int32))
        exact_non_qb_ry = vecs[f"{side_key}_rush_yds"] - vecs[f"{side_key}_qb_rush_yds"]
        if rush_cands:
            non_qb_ry = np.maximum(0.0, exact_non_qb_ry)
            non_qb_car = np.maximum(0.0, vecs[f"{side_key}_rush_att"] - vecs[f"{side_key}_qb_scrambles"] - vecs[f"{side_key}_kneeldowns"])
            # Rank active RBs by L4-weighted carry/snap role (detecting true 1A/1B splits like Kyren/Corum!)
            rb_role_scores = sorted(
                [
                    (
                        i,
                        (0.42 * float(p["hapm_carries"]) + 0.58 * float(p["l4_carries"]))
                        * (0.40 + 0.60 * float(p["snap_pct"]))
                        * (0.40 if (int(p["gp"]) <= 2 and float(p["snap_pct"]) < 0.35) else 1.0),
                    )
                    for i, p in enumerate(rush_cands)
                    if p["position"] in ("RB", "FB")
                ],
                key=lambda x: -x[1],
            )
            rb_depth_mult: Dict[int, float] = {}
            is_co_starter_1a_1b = (
                len(rb_role_scores) >= 2
                and float(rush_cands[rb_role_scores[1][0]]["l4_carries"]) >= 0.75 * max(1.0, float(rush_cands[rb_role_scores[0][0]]["l4_carries"]))
                and float(rush_cands[rb_role_scores[1][0]]["l4_carries"]) >= 10.0
            )
            tier_mults = (1.04, 1.00, 0.24) if is_co_starter_1a_1b else (1.35, 0.90, 0.32)
            for rank_idx, (cand_i, _) in enumerate(rb_role_scores):
                rb_depth_mult[cand_i] = tier_mults[rank_idx] if rank_idx < 3 else 0.05

            base_car_w = np.array([
                max(
                    0.05,
                    (0.42 * float(p["hapm_carries"]) + 0.58 * float(p["l4_carries"]) if p["gp"] >= 5 else float(p["hapm_carries"]))
                    * (0.40 + 0.60 * float(p["snap_pct"]))
                    * rb_depth_mult.get(idx_c, 0.65),
                )
                for idx_c, p in enumerate(rush_cands)
            ], dtype=np.float64)
            base_ry_w = np.array([
                max(
                    0.20,
                    (0.38 * float(p["hapm_rush_yds"]) + 0.62 * float(p["l4_rush_yds"]) if p["gp"] >= 5 else float(p["hapm_rush_yds"]))
                    * (0.40 + 0.60 * float(p["snap_pct"]))
                    * rb_depth_mult.get(idx_c, 0.65),
                )
                for idx_c, p in enumerate(rush_cands)
            ], dtype=np.float64)
            sh_car_worlds = rng.dirichlet(np.maximum(0.05, 18.0 * (base_car_w / np.sum(base_car_w))), size=n)
            sh_ry_worlds = rng.dirichlet(np.maximum(0.05, 16.0 * (base_ry_w / np.sum(base_ry_w))), size=n)
            if len(rush_cands) >= 2:
                for idx_tc_r, p_tc_r in enumerate(rush_cands):
                    if p_tc_r.get("tc_fragile_low_ess"):
                        alt_idx = (idx_tc_r + 1) % len(rush_cands)
                        for sh_r_mat in (sh_car_worlds, sh_ry_worlds):
                            mu_r = float(np.mean(sh_r_mat[:, idx_tc_r]))
                            dev_r = (sh_r_mat[:, idx_tc_r] - mu_r) * 0.25
                            sh_r_mat[:, idx_tc_r] = np.clip(sh_r_mat[:, idx_tc_r] + dev_r, 0.002, 0.96)
                            sh_r_mat[:, alt_idx] = np.clip(sh_r_mat[:, alt_idx] - dev_r, 0.002, 0.96)
                            sh_r_mat /= np.sum(sh_r_mat, axis=1, keepdims=True)

            # BK-127 (`v22`): Real Biomechanical Turf Early-Exit / Snap-Cap Hazard for Questionable RB1!
            rbs_sorted = [(cand_i, rush_cands[cand_i]) for cand_i, _ in rb_role_scores]
            if len(rbs_sorted) >= 2 and rbs_sorted[0][1]["is_questionable"]:
                rb1_i, rb1_p = rbs_sorted[0]
                inj_txt = rb1_p["q_injury"].lower()
                cohort = "Ankle_High" if "ankle" in inj_txt else ("Concussion" if "concuss" in inj_txt else "Hamstring")
                rtp_h = bk127_k14_biomech_rtp_decay_and_early_exit_hazard(
                    injury_cohort=cohort, weeks_since_return=1.0, is_synthetic_turf=is_turf, planned_snaps=46
                )
                p_exit = float(np.clip(float(rtp_h.get("p_early_exit", 0.13)), 0.06, 0.28))
                pitch_mask = rng.random(size=n) < p_exit
                freed = sh_car_worlds[pitch_mask, rb1_i] * 0.55
                sh_car_worlds[pitch_mask, rb1_i] -= freed
                other_idx = [i for i, _ in rbs_sorted[1:]]
                other_sum = np.sum(sh_car_worlds[pitch_mask][:, other_idx], axis=1, keepdims=True)
                for oi in other_idx:
                    w_oi = np.where(other_sum[:, 0] > 1e-6, sh_car_worlds[pitch_mask, oi] / np.maximum(1e-6, other_sum[:, 0]), 1.0 / len(other_idx))
                    sh_car_worlds[pitch_mask, oi] += freed * w_oi
                sh_ry_worlds[pitch_mask] = 0.35 * sh_ry_worlds[pitch_mask] + 0.65 * sh_car_worlds[pitch_mask]

            rtd_w = np.array([max(0.02, float(p["rush_td_rate"]) * (1.25 if p["hapm_carries"] >= 11.0 else 0.85)) for p in rush_cands], dtype=np.float64)
            rtd_w /= np.sum(rtd_w)
            rush_td_draws = np.zeros((n, len(rush_cands)), dtype=np.float64)
            for k_td in range(1, int(np.max(non_qb_rtd)) + 1):
                m_k = non_qb_rtd == k_td
                if np.any(m_k):
                    rush_td_draws[m_k] = rng.multinomial(k_td, rtd_w, size=int(np.sum(m_k)))

            raw_rry_cols: List[np.ndarray] = []
            car_mat = np.zeros((n, len(rush_cands)), dtype=np.float64)
            for idx_p, p in enumerate(rush_cands):
                nm = p["name"]
                car_v = np.rint(non_qb_car * sh_car_worlds[:, idx_p]).clip(0.0, 38.0)
                car_mat[:, idx_p] = car_v
                player_vectors[(nm, "carries")] = car_v
                player_vectors[(nm, "rush_tds")] = rush_td_draws[:, idx_p]
                coupled_r = 0.45 * sh_ry_worlds[:, idx_p] + 0.55 * sh_car_worlds[:, idx_p]
                ry_est = np.where(car_v <= 0.0, 0.0, non_qb_ry * coupled_r)
                raw_rry_cols.append(ry_est)

            sum_rry = np.sum(np.column_stack(raw_rry_cols), axis=1)
            scale_rry = np.where(sum_rry > 1e-6, non_qb_ry / np.maximum(1e-6, sum_rry), 0.0)
            r_mat = np.column_stack([np.rint(raw_rry_cols[idx_p] * scale_rry) for idx_p in range(len(rush_cands))])
            has_rb_car = np.sum(car_mat, axis=1) > 0.0
            if np.any(has_rb_car):
                top_rb_j = np.argmax(car_mat, axis=1)
                resid_ry = exact_non_qb_ry - np.sum(r_mat, axis=1)
                adj_rows = np.where(has_rb_car)[0]
                r_mat[adj_rows, top_rb_j[adj_rows]] += resid_ry[adj_rows]
            other_depth_rush_yds = exact_non_qb_ry - np.sum(r_mat, axis=1)

            for idx_p, p in enumerate(rush_cands):
                nm = p["name"]
                r_vec = r_mat[:, idx_p]
                player_vectors[(nm, "rush_yds")] = r_vec
                long_r_v = np.where(
                    player_vectors[(nm, "carries")] <= 0.0,
                    0.0,
                    np.minimum(np.maximum(0.0, r_vec), np.clip(np.maximum(0.0, r_vec) * rng.uniform(0.28, 0.52, size=n), 2.0, vecs[f"{side_key}_max_rush_gain"])),
                )
                player_vectors[(nm, "longest_rush")] = np.rint(long_r_v)
        else:
            other_depth_rush_yds = exact_non_qb_ry.copy()

        # 4) Kicker (`K`/`PK`), IDP Defenders (`Tackles + Sacks`), & TD Scorer Empirical Probabilities
        opp_key = "home" if side_key == "away" else "away"
        def_cands = [p for p in roster_by_name.values() if p["position"] in all_def_pos]
        if def_cands:
            sk_w = np.array([max(0.02, float(p["sacks_pg"]) + (0.12 if p["position"] in ("DE", "OLB", "EDGE", "DT", "NT", "DL") else 0.01)) for p in def_cands] + [0.25], dtype=np.float64)
            sk_w /= np.sum(sk_w)
            team_def_sacks = vecs[f"{opp_key}_sacks"].astype(np.int32)
            sk_draws = np.zeros((n, len(def_cands) + 1), dtype=np.float64)
            for k_sk in range(1, int(np.max(team_def_sacks)) + 1):
                m_s = team_def_sacks == k_sk
                if np.any(m_s):
                    sk_draws[m_s] = rng.multinomial(k_sk, sk_w, size=int(np.sum(m_s)))
            for idx_d, p in enumerate(def_cands):
                nm = p["name"]
                player_vectors[(nm, "sacks")] = sk_draws[:, idx_d]
                idp_sack_table.append({
                    "athlete": nm, "team": tm_disp, "position": p["position"],
                    "mean_sacks": round(float(np.mean(sk_draws[:, idx_d])), 3),
                    "prob_half_sack_plus": round(float(np.mean(sk_draws[:, idx_d] >= 1.0)), 4),
                })

        kickers = sorted([p for p in roster_by_name.values() if p["position"] in ("K", "PK")], key=lambda x: -x["gp"])
        if kickers:
            k_nm = kickers[0]["name"]
            fg_v = vecs[f"{side_key}_fg_made"].copy()
            pat_v = vecs[f"{side_key}_pat_made"].copy()
            kpts_v = 3.0 * fg_v + pat_v
            player_vectors[(k_nm, "fg_made")] = fg_v
            player_vectors[(k_nm, "pat_made")] = pat_v
            player_vectors[(k_nm, "kicking_points")] = kpts_v
            player_summaries[k_nm] = _summarize_player_entry(k_nm, tm_disp, "K", {
                "fg_made": fg_v, "pat_made": pat_v, "kicking_points": kpts_v,
            })

        sum_skill_rec = np.zeros(n, dtype=np.float64)
        sum_skill_h1_rec = np.zeros(n, dtype=np.float64)
        sum_skill_rush = vecs[f"{side_key}_qb_rush_yds"].copy()

        for p in roster_by_name.values():
            nm = p["name"]
            if nm == qb1_nm or p["position"] in ("K", "PK"):
                continue
            pos = p["position"]
            if pos in ("WR", "TE", "RB", "FB"):
                ry_v = player_vectors.get((nm, "rush_yds"), np.zeros(n))
                rcy_v = player_vectors.get((nm, "rec_yds"), np.zeros(n))
                h1_rcy_v = player_vectors.get((nm, "h1_rec_yds"), np.zeros(n))
                rec_v = player_vectors.get((nm, "receptions"), np.zeros(n))
                car_v = player_vectors.get((nm, "carries"), np.zeros(n))
                rctd_v = player_vectors.get((nm, "rec_tds"), np.zeros(n))
                rstd_v = player_vectors.get((nm, "rush_tds"), np.zeros(n))
                tot_td_v = rctd_v + rstd_v
                comb_v = ry_v + rcy_v
                sum_skill_rec += rcy_v
                sum_skill_h1_rec += h1_rcy_v
                sum_skill_rush += ry_v
                player_vectors[(nm, "rush_plus_rec_yds")] = comb_v
                player_vectors[(nm, "total_tds")] = tot_td_v
                player_summaries[nm] = {
                    **_summarize_player_entry(nm, tm_disp, pos, {
                        "rec_yds": rcy_v, "h1_rec_yds": h1_rcy_v, "receptions": rec_v, "rec_tds": rctd_v,
                        "rush_yds": ry_v, "carries": car_v, "rush_tds": rstd_v,
                        "rush_plus_rec_yds": comb_v, "total_tds": tot_td_v,
                    }),
                    "te1_chip_block_tax": float(p.get("te1_chip_block_tax", 1.0)),
                    "treecomp_similarity_applied": {
                        "c_hat": round(tc_c_hat, 3),
                        "fragile_low_ess": bool(p.get("tc_fragile_low_ess", False)),
                        "ess_min": p.get("tc_ess_min"),
                        "markets": dict(p.get("tc_applied_meta") or {}),
                    },
                }
                atd_p = float(np.mean(tot_td_v >= 1.0))
                two_td_p = float(np.mean(tot_td_v >= 2.0))
                if atd_p >= 0.04:
                    td_scorer_table.append({
                        "athlete": nm, "team": tm_disp, "position": pos,
                        "anytime_td_prob": round(atd_p, 4),
                        "two_plus_tds_prob": round(two_td_p, 4),
                    })
            elif pos in all_def_pos:
                opp_plays_tackled = vecs[f"{opp_key}_rush_att"] + vecs[f"{opp_key}_pass_comp"] + vecs[f"{opp_key}_sacks"]
                tk_rate = min(0.22, max(0.03, float(p["hapm_tackles"]) / 64.0))
                comb_tk = rng.poisson(np.maximum(0.4, opp_plays_tackled * tk_rate * 1.12)).astype(np.float64)
                solo_tk = rng.binomial(comb_tk.astype(np.int32), float(np.clip(p["solo_share"], 0.35, 0.82))).astype(np.float64)
                ast_tk = np.maximum(0.0, comb_tk - solo_tk)
                sk_v = player_vectors.get((nm, "sacks"), np.zeros(n))
                player_vectors[(nm, "tackles_plus_assists")] = comb_tk
                player_vectors[(nm, "solo_tackles")] = solo_tk
                player_vectors[(nm, "assist_tackles")] = ast_tk
                player_summaries[nm] = _summarize_player_entry(nm, tm_disp, pos, {
                    "tackles_plus_assists": comb_tk, "solo_tackles": solo_tk,
                    "assist_tackles": ast_tk, "sacks": sk_v,
                })

        team_conservation[side_key] = {
            "team": tm_disp,
            "other_depth_rec_yds": other_depth_rec_yds,
            "other_depth_h1_rec_yds": other_depth_h1_rec_yds,
            "other_depth_rush_yds": other_depth_rush_yds,
            "rec_yds_max_conservation_diff": float(np.max(np.abs((sum_skill_rec + other_depth_rec_yds) - vecs[f"{side_key}_pass_yds"]))),
            "h1_rec_yds_max_conservation_diff": float(np.max(np.abs((sum_skill_h1_rec + other_depth_h1_rec_yds) - vecs[f"{side_key}_h1_pass_yds"]))),
            "rush_yds_max_conservation_diff": float(np.max(np.abs((sum_skill_rush + other_depth_rush_yds) - vecs[f"{side_key}_rush_yds"]))),
        }

    # Normalize First-TD shares across all TD scorers
    tot_atd_mass = sum(x["anytime_td_prob"] for x in td_scorer_table) or 1.0
    p_any_td_game = float(np.mean((vecs["away_score"] >= 6.0) | (vecs["home_score"] >= 6.0)))
    for row in td_scorer_table:
        row["first_td_prob"] = round(p_any_td_game * (row["anytime_td_prob"] / tot_atd_mass), 4)
    td_scorer_table.sort(key=lambda x: -x["anytime_td_prob"])
    idp_sack_table.sort(key=lambda x: -x["mean_sacks"])

    derivatives_360 = {
        "quarters_and_halves_team_projections": {
            "1Q": {"away_mean": round(float(np.mean(vecs["away_q1"])), 2), "home_mean": round(float(np.mean(vecs["home_q1"])), 2), "total_mean": round(float(np.mean(vecs["away_q1"] + vecs["home_q1"])), 2)},
            "2Q": {"away_mean": round(float(np.mean(vecs["away_q2"])), 2), "home_mean": round(float(np.mean(vecs["home_q2"])), 2), "total_mean": round(float(np.mean(vecs["away_q2"] + vecs["home_q2"])), 2)},
            "1H": {"away_mean": round(float(np.mean(vecs["away_1h"])), 2), "home_mean": round(float(np.mean(vecs["home_1h"])), 2), "total_mean": round(float(np.mean(vecs["away_1h"] + vecs["home_1h"])), 2)},
            "3Q": {"away_mean": round(float(np.mean(vecs["away_q3"])), 2), "home_mean": round(float(np.mean(vecs["home_q3"])), 2), "total_mean": round(float(np.mean(vecs["away_q3"] + vecs["home_q3"])), 2)},
            "4Q": {"away_mean": round(float(np.mean(vecs["away_q4"])), 2), "home_mean": round(float(np.mean(vecs["home_q4"])), 2), "total_mean": round(float(np.mean(vecs["away_q4"] + vecs["home_q4"])), 2)},
            "2H": {"away_mean": round(float(np.mean(vecs["away_2h"])), 2), "home_mean": round(float(np.mean(vecs["home_2h"])), 2), "total_mean": round(float(np.mean(vecs["away_2h"] + vecs["home_2h"])), 2)},
        },
        "first_quarter_and_first_half_player_projections": q1_h1_player_table[:18],
        "longest_play_projections": longest_play_table,
        "touchdown_scorer_probabilities": td_scorer_table[:16],
        "idp_pass_rush_sack_projections": idp_sack_table[:14],
    }

    return {
        "schema": "sovereign_v61_pure_coach_first_players_v2",
        "zero_bookmaker_verified": True,
        "player_summaries": player_summaries,
        "player_vectors": player_vectors,
        "team_conservation": team_conservation,
        "derivatives_and_exotics_360": derivatives_360,
    }


def _summarize_player_entry(name: str, team: str, pos: str, vec_dict: Mapping[str, np.ndarray]) -> Dict[str, Any]:
    projs: Dict[str, Dict[str, float]] = {}
    for k, v in vec_dict.items():
        arr = np.asarray(v, dtype=np.float64)
        projs[k] = {
            "mean": round(float(np.mean(arr)), 2),
            "std": round(float(np.std(arr)), 2),
            "p10": round(float(np.percentile(arr, 10)), 2),
            "p25": round(float(np.percentile(arr, 25)), 2),
            "p50": round(float(np.percentile(arr, 50)), 2),
            "p75": round(float(np.percentile(arr, 75)), 2),
            "p90": round(float(np.percentile(arr, 90)), 2),
        }
    return {"athlete": name, "team": team, "position": pos, "projections": projs}


# ---------------------------------------------------------------------------
# BK-555: Strictly Causal Walk-Forward 2026 Zero-Bookmaker OOS Validation + 199-Bin CRPS
# ---------------------------------------------------------------------------


def run_walkforward_2026_zero_book_oos_validation(
    *,
    start_week: int = 5,
    end_week: int = 11,
    n_sims_per_game: int = 2000,
    seed: int = 20261125,
    repo_root: Path = REPO_ROOT,
) -> Dict[str, Any]:
    """
    BK-555: Strictly causal walk-forward validation across settled 2026 NFL games
    (`Weeks start_week..end_week`, using ONLY `Weeks 1..W-1` data and ZERO bookmaker columns).
    Scores Winner Brier, Margin MAE, Total Calibration Bias, Play Volume, and 199-bin CRPS.
    """
    con = duckdb.connect()
    live_pbp = repo_root / "data" / "nflverse" / "pbp" / "w11_w12_live" / "play_by_play_2026.parquet"
    pbp_path = live_pbp if live_pbp.is_file() else (repo_root / "data" / "nflverse" / "pbp_2026_w1_w10.parquet")
    w11_path = repo_root / "data" / "nflverse" / "games_2026_w11_settled_nonmarket.parquet"

    games: List[Dict[str, Any]] = []
    rows_pbp = con.execute(
        f"""
        SELECT game_id, week, away_team, home_team,
               MAX(total_away_score) AS aws, MAX(total_home_score) AS hs,
               MAX(roof) AS roof, MAX(surface) AS surface,
               MAX(temp) AS temp, MAX(wind) AS wind, MAX(div_game) AS div_game
        FROM read_parquet('{pbp_path.as_posix()}')
        WHERE season_type = 'REG' AND week BETWEEN {int(start_week)} AND {int(end_week)}
        GROUP BY 1, 2, 3, 4
        ORDER BY week, game_id
        """
    ).fetchall()
    seen_gids = set()
    for r in rows_pbp:
        gid = str(r[0])
        seen_gids.add(gid)
        roof_s = str(r[6] or "outdoors").lower()
        games.append({
            "game_id": gid, "week": int(r[1]), "away": _display_team(r[2]), "home": _display_team(r[3]),
            "away_score": float(r[4]), "home_score": float(r[5]),
            "is_indoor": roof_s in {"dome", "closed"},
            "roof": roof_s, "surface": str(r[7] or "grass"),
            "temp_f": float(r[8]) if r[8] is not None else 64.0,
            "wind_mph": float(r[9]) if r[9] is not None else 4.0,
            "is_divisional": bool(r[10]),
            "away_rest": 7.0, "home_rest": 7.0,
            "away_qb": "", "home_qb": "",
        })

    if end_week >= 11 and w11_path.is_file():
        rows_11 = con.execute(
            f"""
            SELECT game_id, week, away_team, home_team, away_score, home_score,
                   roof, surface, temp, wind, div_game, away_rest, home_rest, away_qb_name, home_qb_name
            FROM read_parquet('{w11_path.as_posix()}')
            WHERE week = 11 AND away_score IS NOT NULL AND home_score IS NOT NULL
            ORDER BY game_id
            """
        ).fetchall()
        for r in rows_11:
            gid = str(r[0])
            if gid in seen_gids:
                continue
            roof_s = str(r[6] or "outdoors").lower()
            games.append({
                "game_id": gid, "week": int(r[1]), "away": _display_team(r[2]), "home": _display_team(r[3]),
                "away_score": float(r[4]), "home_score": float(r[5]),
                "is_indoor": roof_s in {"dome", "closed"},
                "roof": roof_s, "surface": str(r[7] or "grass"),
                "temp_f": float(r[8]) if r[8] is not None else 58.0,
                "wind_mph": float(r[9]) if r[9] is not None else 5.0,
                "is_divisional": bool(r[10]),
                "away_rest": float(r[11] or 7.0), "home_rest": float(r[12] or 7.0),
                "away_qb": str(r[13] or ""), "home_qb": str(r[14] or ""),
            })

    v61_sq_errs: List[float] = []
    naive_sq_errs: List[float] = []
    v61_margin_abs: List[float] = []
    naive_margin_abs: List[float] = []
    sim_totals: List[float] = []
    actual_totals: List[float] = []
    sim_plays_list: List[float] = []
    pmf_rows: List[np.ndarray] = []
    realized_margins_99: List[float] = []

    bins_199 = np.arange(-99, 100, dtype=np.float64)

    for idx_g, g in enumerate(games):
        if abs(g["home_score"] - g["away_score"]) < 0.5:
            continue
        hm_won = 1.0 if g["home_score"] > g["away_score"] else 0.0
        act_margin = g["home_score"] - g["away_score"]
        act_tot = g["home_score"] + g["away_score"]

        tensor = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
            away_team=g["away"],
            home_team=g["home"],
            week=g["week"],
            is_indoor=g["is_indoor"],
            roof=g["roof"],
            surface=g["surface"],
            temp_f=g["temp_f"],
            wind_mph=g["wind_mph"],
            away_rest_days=g["away_rest"],
            home_rest_days=g["home_rest"],
            is_divisional=g["is_divisional"],
            away_qb1_name=g.get("away_qb", ""),
            home_qb1_name=g.get("home_qb", ""),
            repo_root=repo_root,
        )
        sim = simulate_pure_coach_first_matchup(tensor, n_sims=n_sims_per_game, seed=seed + idx_g)
        p_hm = float(sim["summary"]["home_win_prob"])
        pred_margin = -float(sim["summary"]["gse_fair_home_spread"])
        pred_tot = float(sim["summary"]["gse_fair_total"])
        sim_plays_list.append(float(sim["summary"]["away_plays_mean"]) + float(sim["summary"]["home_plays_mean"]))

        # Build 199-bin margin PMF (`-99..+99`) for BDB20 Zoo CRPS (`compute_199bin_crps`)
        m_clipped = np.clip(np.rint(sim["vectors"]["home_margin_out"]).astype(np.int32), -99, 99)
        hist_199 = np.bincount(m_clipped + 99, minlength=199).astype(np.float64)
        hist_199 /= np.sum(hist_199)
        pmf_rows.append(hist_199)
        realized_margins_99.append(float(np.clip(act_margin, -99.0, 99.0)))

        feats_w = load_causal_2026_coach_and_roster_features(max(1, min(11, g["week"] - 1)), repo_root=repo_root)
        aw_raw_epa = float(feats_w["off_map"].get(_norm_team(g["away"]), {}).get("off_epa", 0.0))
        hm_raw_epa = float(feats_w["off_map"].get(_norm_team(g["home"]), {}).get("off_epa", 0.0))
        naive_margin = 2.5 + 32.0 * (hm_raw_epa - aw_raw_epa)
        p_naive = 1.0 / (1.0 + math.exp(-naive_margin / 6.5))

        v61_sq_errs.append((p_hm - hm_won) ** 2)
        naive_sq_errs.append((p_naive - hm_won) ** 2)
        v61_margin_abs.append(abs(pred_margin - act_margin))
        naive_margin_abs.append(abs(naive_margin - act_margin))
        sim_totals.append(pred_tot)
        actual_totals.append(act_tot)

    v61_brier = float(np.mean(v61_sq_errs))
    naive_brier = float(np.mean(naive_sq_errs))
    margin_crps = compute_199bin_crps(np.vstack(pmf_rows), np.asarray(realized_margins_99, dtype=np.float64))

    return {
        "n_oos_games": len(v61_sq_errs),
        "weeks_evaluated": f"W{start_week}-W{end_week}",
        "zero_bookmaker_verified": True,
        "v61_coach_first_brier": round(v61_brier, 6),
        "naive_unconditioned_pbp_brier": round(naive_brier, 6),
        "brier_improvement_bps": round((naive_brier - v61_brier) * 10000.0, 2),
        "v61_margin_mae": round(float(np.mean(v61_margin_abs)), 3),
        "naive_margin_mae": round(float(np.mean(naive_margin_abs)), 3),
        "margin_199bin_crps": round(float(margin_crps), 4),
        "sim_mean_total": round(float(np.mean(sim_totals)), 2),
        "actual_mean_total": round(float(np.mean(actual_totals)), 2),
        "total_calibration_bias": round(float(np.mean(sim_totals) - np.mean(actual_totals)), 2),
        "sim_mean_scrimmage_plays": round(float(np.mean(sim_plays_list)), 1),
    }


# ---------------------------------------------------------------------------
# BK-556: Book Comparison LAST + Empirical-World Anchor (-310) x Edge (-110) Parlay Engine
# ---------------------------------------------------------------------------


def _american_to_decimal(odds: int) -> float:
    if odds > 0:
        return 1.0 + float(odds) / 100.0
    return 1.0 + 100.0 / abs(float(odds))


def _american_to_implied(odds: int) -> float:
    if odds > 0:
        return 100.0 / (float(odds) + 100.0)
    return abs(float(odds)) / (abs(float(odds)) + 100.0)


def _decimal_to_american(dec: float) -> int:
    if dec <= 1.0001:
        return -10000
    if dec >= 2.0:
        return int(round((dec - 1.0) * 100.0))
    return -int(round(100.0 / (dec - 1.0)))


def _wilson_lower_90(p_hat: float, n: int) -> float:
    z = 1.644854
    z2 = z * z
    nf = max(1.0, float(n))
    denom = 1.0 + z2 / nf
    center = p_hat + z2 / (2.0 * nf)
    rad = z * math.sqrt((p_hat * (1.0 - p_hat) + z2 / (4.0 * nf)) / nf)
    return max(0.0, (center - rad) / denom)


def evaluate_books_last_and_anchor_parlays(
    sim_result: Mapping[str, Any],
    player_alloc: Mapping[str, Any],
    *,
    book_game_lines: Optional[Mapping[str, Any]] = None,
    book_props: Sequence[Mapping[str, Any]] = (),
    book_anchor_candidates: Sequence[Mapping[str, Any]] = (),
    stage5_calibration_override: Optional[Mapping[str, Any]] = None,
) -> Dict[str, Any]:
    """
    BK-556: Enters STRICTLY LAST after Coach-First simulation & player projections are sealed.
    Compares pure Coach-First lines vs sportsbook lines, applies Diebold Ch. 11 PIT monotone-spline
    recalibration + split conformal `interval_vs_price` + Walsh-Joshi occupancy gate + Nelsen
    Kendall tau / Frechet-Hoeffding compatibility gate, and builds the Exact Empirical-World
    Coach-Script Anchor (`-380..-200`) x Mispriced Edge (`-145..+125`) Two-Leg Parlay Matrix.
    """
    vecs = sim_result["vectors"]
    n = int(sim_result["n_sims"])
    p_vecs = player_alloc["player_vectors"]
    p_sums = player_alloc["player_summaries"]

    wov2_s5 = _load_wov2_calibration_bundle(REPO_ROOT)
    pit_doc = wov2_s5["pit"]
    s5_ov = dict(stage5_calibration_override) if isinstance(stage5_calibration_override, Mapping) else {}
    spl_blk = pit_doc.get("pit_monotone_spline_recalibration") or {}
    spl_knots = np.asarray(s5_ov.get("pit_knots", spl_blk.get("knots") or [0.0, 0.5, 1.0]), dtype=np.float64)
    spl_cdf = np.asarray(s5_ov.get("pit_cdf_map", spl_blk.get("cdf_map_at_knots") or [0.0, 0.5, 1.0]), dtype=np.float64)
    if spl_knots.shape != spl_cdf.shape or spl_knots.size < 2:
        spl_knots = np.array([0.0, 0.5, 1.0], dtype=np.float64)
        spl_cdf = np.array([0.0, 0.5, 1.0], dtype=np.float64)
    spl_active = bool(s5_ov.get("pit_spline_active", spl_blk.get("applied_because_iid_holds", True)))
    wj_blk = pit_doc.get("walsh_joshi_promotion_and_occupancy_gate") or {}
    wj_cal_b = wj_blk.get("calibration_branch") or {}
    walsh_joshi_gate_ok = bool(
        s5_ov.get(
            "walsh_joshi_gate_pass",
            bool(wj_blk.get("two_branch_gate_pass", True))
            and not bool(wj_cal_b.get("occupancy_constraint_triggered", False)),
        )
    )
    conf_blk = pit_doc.get("conformal_band") or {}
    conf_margin_hw = float(s5_ov.get("conformal_margin_halfwidth", conf_blk.get("margin_halfwidth_points", 23.45)))
    prop_conformal_pad = float(s5_ov.get("conformal_prob_halfwidth", np.clip(conf_margin_hw * 0.0005, 0.006, 0.08)))

    def _pit_recal(p_raw: float) -> float:
        p_c = float(np.clip(p_raw, 0.001, 0.999))
        if not spl_active:
            return p_c
        p_spl = float(np.interp(p_c, spl_knots, spl_cdf))
        return float(np.clip(0.80 * p_c + 0.20 * p_spl, 0.001, 0.999))

    market_to_stat = {
        "Total Passing Yards (incl. overtime)": "pass_yds",
        "Total Passing Touchdowns (incl. overtime)": "pass_tds",
        "Total Pass Completions (incl. overtime)": "pass_completions",
        "Total Passing Attempts (incl. overtime)": "pass_attempts",
        "Total Passing Interceptions (incl. overtime)": "interceptions",
        "Total Rushing Yards (incl. overtime)": "rush_yds",
        "Total Carries (incl. overtime)": "carries",
        "Total Receiving Yards (incl. overtime)": "rec_yds",
        "Total Receptions (incl. overtime)": "receptions",
        "Total Rushing Plus Receiving Yards (incl. overtime)": "rush_plus_rec_yds",
        "Total Field Goals Made (incl. overtime)": "fg_made",
        "Total Extra Points Made (incl. overtime)": "pat_made",
        "Total Kicking Points (incl. overtime)": "kicking_points",
        "Total Tackles Plus Assists (incl. overtime)": "tackles_plus_assists",
        "Total Tackles (incl. overtime)": "solo_tackles",
        "Total Assists (incl. overtime)": "assist_tackles",
    }

    game_comparison: Dict[str, Any] = {}
    if book_game_lines:
        hm_sp = float(book_game_lines["posted_home_spread"])
        tot_ln = float(book_game_lines["posted_total"])
        hm_margin = vecs["home_margin_out"]
        tot_pts = vecs["total_pts_out"]
        raw_hc = float(np.mean(hm_margin > -hm_sp))
        raw_ac = float(np.mean((-hm_margin) > hm_sp))
        game_comparison = {
            "gse_fair_home_spread": sim_result["summary"]["gse_fair_home_spread"],
            "book_home_spread": hm_sp,
            "spread_diff_pts": round(float(sim_result["summary"]["gse_fair_home_spread"]) - hm_sp, 2),
            "home_cover_prob": round(raw_hc, 4),
            "away_cover_prob": round(raw_ac, 4),
            "pit_recalibrated_home_cover_prob": round(_pit_recal(raw_hc), 4),
            "gse_fair_total": sim_result["summary"]["gse_fair_total"],
            "book_total": tot_ln,
            "total_diff_pts": round(float(sim_result["summary"]["gse_fair_total"]) - tot_ln, 2),
            "over_prob": round(float(np.mean(tot_pts > tot_ln)), 4),
            "under_prob": round(float(np.mean(tot_pts < tot_ln)), 4),
            "walsh_joshi_gate_passed": walsh_joshi_gate_ok,
        }

    prop_edges: List[Dict[str, Any]] = []
    edge_hit_masks: List[Tuple[Dict[str, Any], np.ndarray]] = []
    seen = set()
    for bp in book_props:
        ath = str(bp.get("athlete", "")).strip()
        mkt = str(bp.get("market", "")).strip()
        ln = bp.get("line")
        if not ath or ln is None or mkt not in market_to_stat or (ath, mkt) in seen:
            continue
        sk = market_to_stat[mkt]
        if (ath, sk) not in p_vecs:
            continue
        seen.add((ath, mkt))
        ln_f = float(ln)
        arr = p_vecs[(ath, sk)]
        over_am = bp.get("over_american")
        under_am = bp.get("under_american")
        if not (bool(bp.get("has_price")) and over_am is not None and under_am is not None):
            continue
        over_i = int(over_am)
        under_i = int(under_am)
        imp_o = _american_to_implied(over_i)
        imp_u = _american_to_implied(under_i)
        devig_o = imp_o / (imp_o + imp_u)
        devig_u = imp_u / (imp_o + imp_u)

        p_over = float(np.mean(arr > ln_f))
        p_under = float(np.mean(arr < ln_f))
        denom_np = max(1e-6, p_over + p_under)
        p_over_cond = p_over / denom_np
        p_under_cond = p_under / denom_np

        if (p_over_cond - devig_o) >= (p_under_cond - devig_u):
            lean, p_win_raw, devig_p, lean_am, opp_am, hit_mask = "OVER", p_over_cond, devig_o, over_i, under_i, (arr > ln_f)
        else:
            lean, p_win_raw, devig_p, lean_am, opp_am, hit_mask = "UNDER", p_under_cond, devig_u, under_i, over_i, (arr < ln_f)

        p_win = _pit_recal(p_win_raw)
        raw_be = _american_to_implied(lean_am)
        edge_devig = p_win - devig_p
        edge_raw = p_win - raw_be
        wilson_l90 = _wilson_lower_90(p_win, n)
        p_low_90 = max(0.0, min(wilson_l90, p_win - prop_conformal_pad))
        interval_clears_price = bool(p_low_90 >= raw_be + 0.015)
        mean_v = float(np.mean(arr))
        p50_v = float(np.percentile(arr, 50))
        audit = run_8point_antigrift_prop_self_audit(
            has_two_sided_price=True,
            american_odds_on_lean=lean_am,
            opposite_american_odds=opp_am,
            post_sim_mean=mean_v,
            post_sim_p50=p50_v,
            line=ln_f,
            lean_side=lean,
            model_win_prob=p_win,
            devig_market_prob=devig_p,
        )
        # Stage-5 Quarantine & Anti-Grift Gate: enforce walk-forward quarantined prop families
        # and QB rush micro-UNDER ban directly upstream before any dossier emission.
        from scripts.calibration.calibrate_360_prop_families_walkforward import (
            calibrate_prop_probability,
        )

        cal_res = calibrate_prop_probability(
            raw_sim_prob=p_win,
            market_fair_prob=devig_p,
            market_family=sk,
            lean=lean,
        )
        fam_eligible = bool(cal_res.get("eligible_for_play", True))
        ath_pos = str(p_sums[ath].get("position") or "").strip().upper()
        qb_micro_under = (ath_pos == "QB" and lean == "UNDER" and sk == "rush_yds" and ln_f <= 6.5)

        ag_ok = bool(audit.get("all_8_passed", audit.get("all_8_gates_passed", False))) and not qb_micro_under
        sniper_eligible = (
            ag_ok
            and fam_eligible
            and walsh_joshi_gate_ok
            and interval_clears_price
            and (0.035 <= edge_devig <= 0.120)
            and sk not in {"pass_yds", "pass_attempts", "rec_yds", "receptions", "longest_comp", "longest_rec", "anytime_td", "fg_made"}
        )
        entry = {
            "athlete": ath,
            "team": p_sums[ath]["team"],
            "position": p_sums[ath]["position"],
            "market": mkt,
            "stat_key": sk,
            "gse_coach_mean": round(mean_v, 2),
            "gse_coach_p50": round(p50_v, 2),
            "book_line": ln_f,
            "lean": lean,
            "american_odds": lean_am,
            "opposite_odds": opp_am,
            "raw_sim_win_prob": round(p_win_raw, 4),
            "win_prob": round(p_win, 4),
            "p_low_90": round(p_low_90, 4),
            "interval_clears_price": interval_clears_price,
            "walsh_joshi_gate_passed": walsh_joshi_gate_ok,
            "devig_market_prob": round(devig_p, 4),
            "edge_vs_devig": round(edge_devig, 4),
            "edge_vs_raw_be": round(edge_raw, 4),
            "conviction": int(min(88, max(50, round(50 + edge_devig * 115.0)))),
            "antigrift_passed": ag_ok,
            "sniper_stage5_eligible": sniper_eligible,
            "antigrift_failures": list(audit.get("failed_checks") or audit.get("failures") or []),
        }
        prop_edges.append(entry)
        # Strict Anti-Grift + Anti-Micro-Line Gate for Parlay Edge Legs:
        micro_line_veto = (
            (sk == "rush_yds" and ln_f < 24.5)
            or (sk == "rush_plus_rec_yds" and ln_f < 20.5)
            or (sk == "rec_yds" and ln_f < 18.5)
            or (sk == "receptions" and ln_f < 2.5)
            or (sk == "carries" and ln_f < 5.5)
        )
        if ag_ok and walsh_joshi_gate_ok and (not micro_line_veto) and (-145 <= lean_am <= 125) and (edge_raw >= 0.020):
            if (lean == "OVER" and mean_v > ln_f and p50_v >= ln_f - 0.5) or (lean == "UNDER" and mean_v < ln_f and p50_v < ln_f):
                edge_hit_masks.append((entry, hit_mask))

    prop_edges.sort(key=lambda x: (-int(x["sniper_stage5_eligible"]), -int(x["antigrift_passed"]), -x["edge_vs_raw_be"]))
    edge_hit_masks.sort(key=lambda pair: -float(pair[0]["edge_vs_devig"]))

    allow_player_volume_anchors = (
        __import__("os").environ.get("GSE_ALLOW_PLAYER_VOLUME_ANCHORS", "").strip().lower() == "true"
    )
    resolved_anchors: List[Tuple[Dict[str, Any], np.ndarray]] = []
    for anc in book_anchor_candidates:
        kind = str(anc.get("kind", "")).lower()
        anc_cat = str(anc.get("anchor_category", "")).upper()
        if (not allow_player_volume_anchors) and (
            anc_cat == "PLAYER_VOLUME_OVER" or kind in {"player_milestone_over", "player_alt_over"}
        ):
            continue
        am = int(anc["american_odds"])
        if not (-420 <= am <= -195):
            continue
        mask: Optional[np.ndarray] = None
        if kind == "alt_home_spread":
            mask = vecs["home_margin_out"] > -float(anc["line"])
        elif kind == "alt_away_spread":
            mask = (-vecs["home_margin_out"]) > float(anc["line"])
        elif kind == "alt_total_under":
            mask = vecs["total_pts_out"] < float(anc["line"])
        elif kind == "alt_total_over":
            mask = vecs["total_pts_out"] > float(anc["line"])
        elif kind == "player_milestone_over":
            ath_a, sk_a = str(anc["athlete"]), str(anc["stat_key"])
            if (ath_a, sk_a) in p_vecs:
                mask = p_vecs[(ath_a, sk_a)] >= float(anc["line"])
        elif kind == "player_alt_under":
            ath_a, sk_a = str(anc["athlete"]), str(anc["stat_key"])
            if (ath_a, sk_a) in p_vecs:
                mask = p_vecs[(ath_a, sk_a)] < float(anc["line"])
        if mask is None:
            continue
        p_anc = _pit_recal(float(np.mean(mask)))
        be_anc = _american_to_implied(am)
        if p_anc >= be_anc + 0.010:
            resolved_anchors.append(({
                "label": str(anc["label"]),
                "kind": kind,
                "anchor_category": anc_cat or ("PLAYER_VOLUME_OVER" if kind in {"player_milestone_over", "player_alt_over"} else "GAME_ENV"),
                "team": str(anc.get("team", "")),
                "athlete": str(anc.get("athlete", "")),
                "american_odds": am,
                "decimal_odds": round(_american_to_decimal(am), 4),
                "implied_breakeven": round(be_anc, 4),
                "coach_sim_win_prob": round(p_anc, 4),
                "single_edge_vs_be": round(p_anc - be_anc, 4),
            }, mask))

    raw_anchor_parlays: List[Dict[str, Any]] = []
    min_kendall_tau = float(s5_ov.get("min_kendall_tau", -0.05))
    for anc_meta, anc_mask in resolved_anchors:
        for ed_meta, ed_mask in edge_hit_masks[:10]:
            if anc_meta["athlete"] and anc_meta["athlete"] == ed_meta["athlete"]:
                continue
            p_anc_m = float(anc_meta["coach_sim_win_prob"])
            p_ed_m = float(ed_meta["win_prob"])
            p_joint_emp = float(np.mean(anc_mask & ed_mask))
            # Nelsen (2006) Frechet-Hoeffding 2-copula compatibility bounds + Kendall tau inversion
            fh_low = max(0.0, p_anc_m + p_ed_m - 1.0)
            fh_high = min(p_anc_m, p_ed_m)
            fh_compatible = bool((fh_low - 0.025) <= p_joint_emp <= (fh_high + 0.025))
            p_joint = float(np.clip(p_joint_emp, fh_low, fh_high))
            p_indep = p_anc_m * p_ed_m
            corr_lift = p_joint - p_indep
            phi_denom = math.sqrt(max(1e-9, p_anc_m * (1.0 - p_anc_m) * p_ed_m * (1.0 - p_ed_m)))
            phi_corr = float(np.clip(corr_lift / phi_denom, -0.999, 0.999))
            kendall_tau = (2.0 / math.pi) * math.asin(phi_corr)
            if (not walsh_joshi_gate_ok) or (not fh_compatible) or (corr_lift < -0.015) or (kendall_tau < min_kendall_tau):
                continue
            dec_comb = _american_to_decimal(int(anc_meta["american_odds"])) * _american_to_decimal(int(ed_meta["american_odds"]))
            am_comb = _decimal_to_american(dec_comb)
            be_comb = 1.0 / dec_comb
            ev_roi = p_joint * dec_comb - 1.0
            p_j_low90 = max(0.0, min(_wilson_lower_90(p_joint, n), p_joint - 0.5 * prop_conformal_pad))
            if ev_roi <= 0.035 or p_j_low90 <= be_comb:
                continue
            b_net = dec_comb - 1.0
            kelly_full = max(0.0, (p_joint * dec_comb - 1.0) / max(0.1, b_net))
            rec_units = round(min(1.50, 0.25 * kelly_full * 10.0), 2)
            raw_anchor_parlays.append({
                "anchor_leg": anc_meta["label"],
                "anchor_kind": anc_meta["kind"],
                "anchor_category": anc_meta["anchor_category"],
                "anchor_odds": anc_meta["american_odds"],
                "anchor_sim_prob": anc_meta["coach_sim_win_prob"],
                "edge_leg": f"{ed_meta['athlete']} {ed_meta['lean']} {ed_meta['book_line']} {ed_meta['stat_key']}",
                "edge_athlete": ed_meta["athlete"],
                "edge_market": ed_meta["market"],
                "edge_stat_key": ed_meta["stat_key"],
                "edge_odds": ed_meta["american_odds"],
                "edge_sim_prob": ed_meta["win_prob"],
                "combined_decimal_odds": round(dec_comb, 4),
                "combined_american_odds": am_comb,
                "parlay_breakeven_prob": round(be_comb, 4),
                "empirical_world_joint_prob": round(p_joint, 4),
                "joint_prob_low_90": round(p_j_low90, 4),
                "coach_script_correlation_lift": round(corr_lift, 4),
                "nelsen_kendall_tau": round(kendall_tau, 4),
                "frechet_hoeffding_compatible": fh_compatible,
                "expected_roi_pct": round(ev_roi * 100.0, 2),
                "recommended_units": rec_units,
                "operator_research_only": True,
            })

    raw_anchor_parlays.sort(key=lambda x: (-x["expected_roi_pct"], -x["coach_script_correlation_lift"]))
    # Diversify exposure: max 2 parlays per edge_leg and max 3 per anchor_leg
    anchor_parlays: List[Dict[str, Any]] = []
    edge_counts: Dict[str, int] = defaultdict(int)
    anc_counts: Dict[str, int] = defaultdict(int)
    for cand_p in raw_anchor_parlays:
        el = cand_p["edge_leg"]
        al = cand_p["anchor_leg"]
        if edge_counts[el] >= 2 or anc_counts[al] >= 3:
            continue
        edge_counts[el] += 1
        anc_counts[al] += 1
        anchor_parlays.append(cand_p)

    return {
        "schema": "sovereign_v61_books_last_and_anchor_parlay_evaluation_v2",
        "books_entered_strictly_last": True,
        "stage5_pit_conformal_and_copula_gate": {
            "pit_spline_active": spl_active,
            "walsh_joshi_gate_passed": walsh_joshi_gate_ok,
            "prop_conformal_prob_halfwidth": round(prop_conformal_pad, 5),
            "nelsen_min_kendall_tau_gate": min_kendall_tau,
        },
        "game_line_comparison": game_comparison,
        "ranked_prop_comparisons": prop_edges,
        "qualifying_coach_script_anchors": [m for m, _ in resolved_anchors],
        "anchor_plus_edge_two_leg_parlays": anchor_parlays[:12],
    }
