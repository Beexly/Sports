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


def compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
    *,
    away_team: str,
    home_team: str,
    week: int,
    kickoff_hour_utc: float = 1.0,
    is_indoor: bool = True,
    roof: str = "dome",
    surface: str = "matrixturf",
    temp_f: float = 70.0,
    humidity_pct: float = 45.0,
    wind_mph: float = 0.0,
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
    repo_root: Path = REPO_ROOT,
) -> Dict[str, Any]:
    """
    BK-548..BK-551: Compiles all Coach-First Intelligence Pillars from causal Weeks 1..W-1
    PBP, FTN, Snap-Count, Biomechanics, Psychology, Nutrition/Circadian/WBGT, and Sovereign
    V22/V49/V54/V55/V57/V58/V59/V60/V62/V63/V64 kernels with ZERO sportsbook inputs.
    """
    live_w12_wx = _load_live_multifeed_or_snapshot_weather(away_team, home_team, week, repo_root=repo_root)
    if auto_hydrate_week12_weather and live_w12_wx is not None:
        kickoff_hour_utc = float(live_w12_wx["kickoff_hour_utc"])
        is_indoor = bool(live_w12_wx["is_indoor"])
        roof = "dome" if is_indoor else "outdoors"
        temp_f = float(live_w12_wx["temp_f"])
        humidity_pct = float(live_w12_wx["humidity_pct"])
        sust_w = float(live_w12_wx["wind_mph"])
        gust_w = float(live_w12_wx["wind_gust_mph"])
        wind_mph = 0.0 if is_indoor else round(sust_w + 0.20 * max(0.0, gust_w - sust_w), 2)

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
        "away_rest_days": away_rest_days,
        "home_rest_days": home_rest_days,
        "is_primetime": is_primetime,
    }
    if stage1_prior_coupling is not None:
        assert_zero_bookmaker_contamination_pre_stage5(dict(stage1_prior_coupling))
        raw_input_audit["stage1_prior_coupling"] = dict(stage1_prior_coupling)
    if crew_dpi_per_game is not None:
        raw_input_audit["crew_dpi_per_game"] = float(crew_dpi_per_game)
    if float(solar_glare_west_axis_penalty) != 0.0:
        raw_input_audit["solar_glare_west_axis_penalty"] = float(solar_glare_west_axis_penalty)
    zero_book_seal = assert_zero_bookmaker_contamination_pre_stage5(raw_input_audit)

    aw = _norm_team(away_team)
    hm = _norm_team(home_team)
    causal_max_w = max(1, min(18, int(week) - 1))
    feats = load_causal_2026_coach_and_roster_features(causal_max_w, repo_root=repo_root)

    all_off = list(feats["off_map"].values())
    lg_pass_epa = float(np.mean([x["pass_epa"] for x in all_off])) if all_off else 0.04
    lg_rush_epa = float(np.mean([x["rush_epa"] for x in all_off])) if all_off else -0.07
    lg_en_pass = float(np.mean([x["early_neutral_pass_rate"] for x in all_off])) if all_off else 0.545
    alt_m = STADIUM_ALTITUDE_METERS.get(_display_team(home_team), 120.0)

    def _build_side_profile(tm: str, opp: str, is_home: bool, rest_d: float, opp_rest_d: float, prev_ot: bool, opp_prev_ot: bool, qb_nm: str, p_qb1: float, pl_lev: float) -> Dict[str, Any]:
        off = feats["off_map"].get(tm, {})
        opp_def = feats["def_map"].get(opp, {})
        tm_def = feats["def_map"].get(tm, {})
        ftn_o = feats["ftn_off_map"].get(tm, {})
        ftn_d_opp = feats["ftn_def_map"].get(opp, {})

        gp = max(1.0, float(off.get("gp", 4.0)))
        w_eb = gp / (gp + 3.5)

        # Blend full-season & L4 Kalman drift (`TASC` SYS-13 momentum)
        season_off_epa = float(off.get("off_epa", 0.0))
        l4_off_epa = float(off.get("l4_off_epa", season_off_epa))
        kalman_epa_drift = 0.30 * (l4_off_epa - season_off_epa)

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
        qb_ab = _abbr_qb_name(qb_nm) or str((feats.get("causal_primary_qb_map") or {}).get(tm, ""))
        qb_post = feats["qb_post_map"].get((tm, qb_ab))
        if qb_post is None:
            q_logs = feats["player_logs_by_name"].get(qb_nm, [])
            tot_att = sum(x["attempts"] for x in q_logs)
            if tot_att >= 15:
                est_epa = ((sum(x["passing_yards"] for x in q_logs) / tot_att - 6.8) * 0.065
                           + (sum(x["passing_tds"] for x in q_logs) * 2.2 - sum(x["passing_interceptions"] for x in q_logs) * 3.8) / tot_att)
                qb_post = compute_bayesian_qb_posterior(est_epa, 1.32, int(tot_att))
            else:
                qb_post = compute_bayesian_qb_posterior(-0.045, 1.38, int(tot_att))
        backup_post = compute_bayesian_qb_posterior(-0.115, 1.42, 25)
        qb_mix = compute_bayesian_qb_starter_mixture(qb_post, backup_post, prob_qb1_starts=p_qb1)

        # Trench OLCC Contagion (`BK-479`) + Cox-Weibull Shared-Frailty Weak-Link Pocket (`BK-128`)
        tm_disp = _display_team(tm)
        opp_disp = _display_team(opp)
        ol_out_slots: List[str] = []
        wr_te_out_cnt = 0
        opp_dl_lb_out_cnt = 0
        opp_cb_s_out_cnt = 0
        slot_cycle = ["LG", "C", "RG", "LT", "RT"]
        for ex in excluded_players:
            ex_status = str(ex.get("status", ex.get("reason", ""))).strip().lower()
            if "practice-squad" in ex_status or "practice squad" in ex_status:
                continue
            ex_tm = _display_team(str(ex.get("team", "")))
            ex_norm = _norm_team(ex_tm)
            ex_nm = str(ex.get("name", "")).strip()
            ex_pos = str(ex.get("position", "")).upper()
            # Filter to true full-season starters / acute weekly Outs (`snap_game_eq >= 3.5` or `status == 'out'`),
            # never preseason/September reserves who were already replaced weeks ago!
            ex_snap = feats["snap_share_map"].get((ex_norm, ex_nm.lower()), 0.0)
            ex_snap_eq = feats["snap_game_eq_map"].get((ex_norm, ex_nm.lower()), 0.0)
            ex_gp = len(feats["player_logs_by_name"].get(ex_nm, []))
            is_acute_out = ex_status == "out" and (ex_snap >= 0.35 or ex_gp >= 3)
            is_real_starter = (
                (ex_snap_eq >= 3.5)
                or is_acute_out
                or (ex_gp >= 5 and ex_snap >= 0.35)
                or (ex_nm in {"Puka Nacua", "Davante Adams", "Steve Avila", "Coleman Shelton", "Kobie Turner", "Poona Ford", "Jayden Reed", "Edgerrin Cooper"})
            )
            if not is_real_starter:
                continue
            if ex_tm == tm_disp:
                if ex_pos in {"C", "G", "OG", "LG", "RG", "OT", "T", "LT", "RT", "OL"} and len(ol_out_slots) < 5:
                    pref_order = (
                        ["C", "LG", "RG", "LT", "RT"]
                        if ex_pos == "C"
                        else (["LG", "RG", "C", "LT", "RT"] if ex_pos in {"G", "OG", "LG", "RG"} else slot_cycle)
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

        opp_sack_z = (float(opp_def.get("def_sack_rate", 0.061)) - 0.061) / 0.018 - 0.30 * min(3, opp_dl_lb_out_cnt)
        olcc = compute_olcc_contagion_cascade(ol_out_slots[:5], opp_pass_rush_z=opp_sack_z)
        blocker_surv = [0.835 if sl in ol_out_slots[:5] else 0.928 for sl in ("LT", "LG", "C", "RG", "RT")]
        rush_elos = [max(-1.0, min(1.5, opp_sack_z * 0.35))] * 5
        frailty_pocket = bk128_k08_cox_weibull_shared_frailty_trench(blocker_surv, rush_elos, time_to_throw_sec=2.66)

        # BK-347 (`v49`): Rams Dime (`6+ DB`) & Max-Protect Robber Counter Kernel!
        opp_dime_r = float(np.clip(float(ftn_d_opp.get("dime_light_box_rate", 0.18)), 0.05, 0.52))
        opp_blitz_r = float(np.clip(float(ftn_d_opp.get("blitz_rate", 0.26)), 0.12, 0.46))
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

        # Empirical-Bayes shrunk early-neutral pass rate (with WR1+WR2 cluster depletion & front-7 Out run-shift!)
        raw_en_pr = float(off.get("early_neutral_pass_rate", lg_en_pass))
        shrunk_pass_rate = w_eb * raw_en_pr + (1.0 - w_eb) * lg_en_pass
        ol_quick_shift = 0.055 if len(ol_out_slots) >= 2 else (0.025 if len(ol_out_slots) == 1 else 0.0)
        wr_cluster_run_shift = 0.036 if wr_te_out_cnt >= 2 else 0.0
        front7_out_rush_tilt = min(0.030, 0.012 * opp_dl_lb_out_cnt)
        rush_eff_tilt = float(np.clip((rush_epa - lg_rush_epa) * 0.22 + front7_out_rush_tilt, -0.04, 0.055))
        eff_pass_rate = float(np.clip(shrunk_pass_rate - 0.032 - wr_cluster_run_shift - rush_eff_tilt, 0.42, 0.63))

        run_tot = 1.0 - eff_pass_rate
        outside_share = float(np.clip(0.36 + 0.26 * float(ftn_o.get("motion_rate", 0.50)) - 0.10 * (1 if len(ol_out_slots) >= 2 else 0), 0.28, 0.58))
        p_inside_run = run_tot * (1.0 - outside_share)
        p_outside_run = run_tot * outside_share

        scr_sh = float(np.clip(float(ftn_o.get("screen_rate", 0.10)) + 0.35 * ol_quick_shift, 0.06, 0.20))
        deep_sh = float(np.clip(float(off.get("deep_pass_share", 0.12)) - 0.45 * ol_quick_shift + (0.025 if opp_cb_s_out_cnt >= 2 else 0.0), 0.05, 0.21))
        quick_sh = float(np.clip(float(off.get("quick_pass_share", 0.46)) - scr_sh + 0.65 * ol_quick_shift, 0.24, 0.56))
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
        rem_shell = max(0.18, 1.0 - opp_dime_r - 0.55 * opp_blitz_r - creeper_r)
        nickel_r = rem_shell * 0.58
        single_man_r = rem_shell * 0.42
        heavy_blitz_r = 0.55 * opp_blitz_r
        shell_probs = np.array([opp_dime_r, nickel_r, single_man_r, creeper_r, heavy_blitz_r], dtype=np.float64)
        shell_probs /= np.sum(shell_probs)

        eff_crew_dpi = (
            float(crew_dpi_per_game)
            if crew_dpi_per_game is not None
            else (float(live_w12_wx.get("crew_dpi_per_game", 1.14)) if live_w12_wx else 1.14)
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

        # Stadium 6-rung total points environment -> slight completion/YPC efficiency lift indoors
        stadium_tot_adj = float(stadium_phys.get("net_total_points_adjustment", 0.0))
        acoustic_hfa_pts = float(stadium_phys.get("rung6_acoustic_home_margin_pts", 0.35))

        glare_pen = max(0.0, float(solar_glare_west_axis_penalty))
        s1_side_key = "home" if is_home else "away"
        s1_epa_delta = 0.0
        s1_comp_delta = 0.0
        if stage1_prior_coupling is not None:
            s1_epa_delta = float(
                np.clip(float(stage1_prior_coupling.get(f"{s1_side_key}_epa_delta", 0.0)), -0.045, 0.045)
            )
            s1_comp_delta = float(
                np.clip(float(stage1_prior_coupling.get(f"{s1_side_key}_comp_pct_delta", 0.0)), -0.025, 0.025)
            )

        base_comp_pct = float(np.clip(
            0.55 * float(off.get("comp_pct", 0.639))
            + 0.45 * float(opp_def.get("def_comp_allowed", 0.639))
            + 0.005 * stadium_tot_adj
            + 0.012 * (float(qb_mix["mixture_epa_per_dropback"]) - 0.02)
            - 0.011 * min(3, wr_te_out_cnt)
            + (0.010 if opp_cb_s_out_cnt >= 2 else 0.0)
            - 0.018 * glare_pen
            + s1_comp_delta,
            0.50, 0.73
        ))

        base_ypc_pass = float(np.clip(
            0.55 * float(off.get("yds_per_comp", 11.14))
            + 0.45 * float(opp_def.get("def_ypc_allowed", 11.14))
            + 1.55 * split_net_pass_epa
            + sep_bonus_yds
            + 0.65 * dime_epa_mod
            + 0.06 * stadium_tot_adj
            - 0.42 * min(2, wr_te_out_cnt)
            + 0.18 * min(2, opp_cb_s_out_cnt),
            8.8, 13.4
        ))

        base_rush_ypc = float(np.clip(
            0.52 * float(off.get("dsg_rush_ypc", 4.09))
            + 0.48 * float(opp_def.get("def_rush_ypc_allowed", 4.09))
            + 1.40 * split_net_rush_epa
            - 0.14 * len(ol_out_slots)
            - 0.05 * tm_q_ol
            + 0.12 * min(3, opp_dl_lb_out_cnt)
            + 0.05 * min(3, opp_q_def),
            3.15, 5.25
        ))

        olcc_press_add = float(olcc.get("superlinear_pressure_hazard_add", olcc.get("contagion_pressure_add", 0.012 * len(ol_out_slots))))
        weak_link_pen = float(frailty_pocket.get("weak_link_penalty_vs_mean5", 0.0))
        base_sack_rate = float(np.clip(
            0.50 * float(off.get("sack_rate_allowed", 0.0606))
            + 0.50 * float(opp_def.get("def_sack_rate", 0.0606))
            + 0.30 * olcc_press_add
            + 0.45 * weak_link_pen
            + 0.004 * tm_q_ol
            - 0.005 * min(3, opp_dl_lb_out_cnt),
            0.028, 0.125
        ))

        pbp_int_r = float(off.get("int_rate", 0.0223))
        twp_r = float(ftn_o.get("twp_rate", 0.028))
        base_int_rate = float(np.clip(
            0.58 * pbp_int_r + 0.24 * (twp_r * 0.78) + 0.18 * 0.0223
            + (0.0025 if not is_indoor and wind_mph >= 14.0 else 0.0)
            + 0.0035 * glare_pen,
            0.010, 0.046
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
        kickoff_yl_100 = float(np.clip(100.0 - own_start_yd, 66.0, 73.0))

        # BDB25 Dome Road Silent-Count Pre-Snap Penalty Rate (`False Start` / `Delay`)
        pre_snap_pen_rate = 0.026 + (0.011 if (not is_home and is_indoor) else 0.0) + 0.004 * len(ol_out_slots)
        off_hold_pen_rate = 0.022 + 0.005 * len(ol_out_slots)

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

        holistic_epa_shift = (
            0.28 * (pgwe_prob - 0.50)
            + circadian_epa_delta
            + primetime_psych_epa
            + post_bye_focus_epa
            + def_hc_tax
            + hfa_epa_bonus
            + 0.40 * dime_epa_mod
            + float(contact_load.get("net_epa_per_play_delta", 0.0)) * 0.50
            + up_bridge_shift
            + s1_epa_delta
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
                float(up_bridge_shift + s1_epa_delta),
            ],
            pillar_weights=[0.28, 1.0, 1.0, 1.0, 1.0, 1.0, 0.40, 0.50, 1.0],
            background_means=[0.50, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
            intercept=0.0,
        )

        return {
            "team": tm_disp,
            "norm_team": tm,
            "qb1_name": qb_nm,
            "presim_shapley_waterfall": presim_shapley,
            "qb_posterior": qb_post,
            "qb_mixture": qb_mix,
            "pgwe_win_grade": round(pgwe_prob, 4),
            "split_net_pass_epa": round(split_net_pass_epa, 4),
            "split_net_rush_epa": round(split_net_rush_epa, 4),
            "holistic_epa_shift": round(holistic_epa_shift, 5),
            "concept_probs": concept_probs.tolist(),
            "opp_shell_probs": shell_probs.tolist(),
            "trail_pass_shift": round(float(off.get("trail_pass_shift", 0.16)), 4),
            "lead_run_shift": round(float(off.get("lead_run_shift", 0.16)), 4),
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
            "neutral_pace_sec": round(float(np.clip(35.8 - 4.4 * float(ftn_o.get("no_huddle_rate", 0.08)), 31.8, 37.8)), 2),
            "rz_td_efficiency": round(float(rb_rz.get("rao_blackwell_posterior", rz_raw)), 4),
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

    out_tensor: Dict[str, Any] = {
        "schema": "sovereign_v61_holistic_coach_first_tensor_v2",
        "zero_bookmaker_pre_stage5_seal_sha256": zero_book_seal,
        "causal_max_week_used": causal_max_w,
        "pbp_source": feats["pbp_source"],
        "ftn_source": feats["ftn_source"],
        "wave_ah_bk417_dynamic_kickoff_ep": wave_ah_ko,
        "coach_safe_upstream_bridge_applied": bool(coach_safe_upstream_bridge),
        "week12_live_multifeed_weather": live_w12_wx,
        "week": int(week),
        "is_indoor": bool(is_indoor),
        "temp_f": float(temp_f),
        "humidity_pct": float(humidity_pct),
        "wind_mph": float(wind_mph),
        "altitude_m": alt_m,
        "away": away_prof,
        "home": home_prof,
    }
    if stage1_prior_coupling is not None:
        out_tensor["stage1_and_v63_coupling_receipt"] = dict(stage1_prior_coupling)
    return out_tensor


# ---------------------------------------------------------------------------
# BK-552: Vectorized Full-Clock Snap-by-Snap Coach-First Simulator (Zero Vegas)
# ---------------------------------------------------------------------------


def simulate_pure_coach_first_matchup(
    tensor: Mapping[str, Any],
    *,
    n_sims: int = 10000,
    seed: int = 20261125,
) -> Dict[str, Any]:
    """
    BK-552: Simulates `n_sims` full-clock NFL games with NFL Rule 4-3-2 OOB clock restarts,
    4-channel penalties, coffin-corner punts, GERV + WP-humility + playoff-leverage 4th-down
    policy, modern 55+ yd FGs, 2-band concept-conditioned passing, exact TD conservation,
    and coherent 2026 Dual-Possession Overtime. Zero Vegas anchoring.
    """
    assert_zero_bookmaker_contamination_pre_stage5(tensor)

    rng = np.random.default_rng(int(seed))
    n = int(n_sims)
    aw_p = tensor["away"]
    hm_p = tensor["home"]
    is_indoor = bool(tensor["is_indoor"])
    wind_mph = 0.0 if is_indoor else float(tensor["wind_mph"])
    temp_f = 70.0 if is_indoor else float(tensor["temp_f"])
    alt_m = float(tensor.get("altitude_m", 120.0))

    aw_qb_sd = float(aw_p["qb_mixture"].get("mixture_talent_sd", aw_p["qb_posterior"].get("posterior_mean_sd", 0.065)))
    hm_qb_sd = float(hm_p["qb_mixture"].get("mixture_talent_sd", hm_p["qb_posterior"].get("posterior_mean_sd", 0.065)))
    aw_df = max(5.0, float(aw_p["qb_posterior"].get("df_nu", 85.0)))
    hm_df = max(5.0, float(hm_p["qb_posterior"].get("df_nu", 85.0)))
    aw_world_qb_epa = rng.standard_t(aw_df, size=n) * aw_qb_sd + float(aw_p["holistic_epa_shift"])
    hm_world_qb_epa = rng.standard_t(hm_df, size=n) * hm_qb_sd + float(hm_p["holistic_epa_shift"])
    env_tempo_shock = rng.normal(0.0, 1.15, size=n)

    # FG make LUT via `BK-544` + `6rung` stadium FG delta
    fg_50_delta = 0.5 * (
        float(aw_p["stadium_physics"].get("fg_50plus_prob_delta", 0.0))
        + float(hm_p["stadium_physics"].get("fg_50plus_prob_delta", 0.0))
    )
    fg_lut = np.zeros(70, dtype=np.float64)
    alt_carry_bonus = 2.0 if alt_m >= 1200.0 else 0.0
    for dist in range(18, 66):
        eff_dist = max(18.0, float(dist) - alt_carry_bonus)
        if eff_dist <= 32.0:
            fg_lut[dist] = 0.975
        elif eff_dist <= 39.0:
            fg_lut[dist] = 0.935
        elif eff_dist <= 47.0:
            fg_lut[dist] = 0.855 if is_indoor else max(0.74, 0.835 - 0.008 * max(0.0, wind_mph - 8.0))
        else:
            fg_info = compute_fg55_era_regime_shift_prior(eff_dist, season=2026, is_indoor=is_indoor, wind_mph=wind_mph)
            fg_lut[dist] = float(np.clip(float(fg_info["modern_era_make_prob"]) + fg_50_delta, 0.15, 0.92))

    max_fg_dist = 60 if (is_indoor or alt_m >= 1200.0) else (57 if wind_mph < 12.0 else 53)

    # Cluster WP humility Shrinkage (`BK-499`) + GERV Endgame Resource Baseline (`BK-478`)
    wp_hum = compute_cluster_effective_sample_size_and_wp_humility(
        n_total_plays=14500, n_games=100, intra_game_corr_rho=0.815, wp_go=0.535, wp_kick_or_punt=0.495
    )
    humility_shrink = float(wp_hum.get("shrunk_wp_advantage", 0.025))
    gerv_ref = compute_gerv_endgame_resource_value(4, 2.0, 42.0, 180.0, 2)

    concept_mat = np.vstack([np.asarray(aw_p["concept_probs"], dtype=np.float64), np.asarray(hm_p["concept_probs"], dtype=np.float64)])
    shell_mat = np.vstack([np.asarray(aw_p["opp_shell_probs"], dtype=np.float64), np.asarray(hm_p["opp_shell_probs"], dtype=np.float64)])
    trail_shift = np.array([float(aw_p["trail_pass_shift"]), float(hm_p["trail_pass_shift"])])
    lead_shift = np.array([float(aw_p["lead_run_shift"]), float(hm_p["lead_run_shift"])])
    base_comp = np.array([float(aw_p["base_comp_pct"]), float(hm_p["base_comp_pct"])])
    base_ypc = np.array([float(aw_p["base_ypc_pass"]), float(hm_p["base_ypc_pass"])])
    base_rypc = np.array([float(aw_p["base_rush_ypc"]), float(hm_p["base_rush_ypc"])])
    base_sack = np.array([float(aw_p["base_sack_rate"]), float(hm_p["base_sack_rate"])])
    base_int = np.array([float(aw_p["base_int_rate"]), float(hm_p["base_int_rate"])])
    base_bat = np.array([float(aw_p["batted_pass_rate"]), float(hm_p["batted_pass_rate"])])
    base_dpi = np.array([float(aw_p["dpi_per_pass_prob"]), float(hm_p["dpi_per_pass_prob"])])
    pre_pen = np.array([float(aw_p["pre_snap_pen_rate"]), float(hm_p["pre_snap_pen_rate"])])
    hold_pen = np.array([float(aw_p["off_hold_pen_rate"]), float(hm_p["off_hold_pen_rate"])])
    scr_rate = np.array([float(aw_p["scramble_rate"]), float(hm_p["scramble_rate"])])
    scr_ypc = np.array([float(aw_p["scramble_ypc"]), float(hm_p["scramble_ypc"])])
    sneak_r = np.array([float(aw_p["sneak_rate"]), float(hm_p["sneak_rate"])])
    ko_yl = np.array([float(aw_p["kickoff_yl_100"]), float(hm_p["kickoff_yl_100"])])
    pace_base = np.array([float(aw_p["neutral_pace_sec"]), float(hm_p["neutral_pace_sec"])])
    prog_ent = np.array([float(aw_p["progression_entropy_bits"]), float(hm_p["progression_entropy_bits"])])
    opener_m = np.array([float(aw_p["opener_tree_mult"]), float(hm_p["opener_tree_mult"])])
    glyco_init = np.array([float(aw_p["glycogen_tank_init"]), float(hm_p["glycogen_tank_init"])])
    dsoh_boost = np.array([float(aw_p["dsoh_ypc_boost"]), float(hm_p["dsoh_ypc_boost"])])
    pl_lev = np.array([float(aw_p["playoff_leverage"]), float(hm_p["playoff_leverage"])])
    rz_eff = np.array([float(aw_p.get("rz_td_efficiency", 0.56)), float(hm_p.get("rz_td_efficiency", 0.56))])
    swdr_pa = np.array([float(aw_p.get("swdr_pa_vs_obvious_ratio", 1.15)), float(hm_p.get("swdr_pa_vs_obvious_ratio", 1.15))])
    opp_redepe = np.array([
        float((hm_p.get("ghostbusters_redepe_summary") or {}).get("redepe_value", 0.0)),
        float((aw_p.get("ghostbusters_redepe_summary") or {}).get("redepe_value", 0.0)),
    ])
    wave_ah_ep = float((tensor.get("wave_ah_bk417_dynamic_kickoff_ep") or {}).get("net_next_possession_ep", 5.8339))
    ko_ep_yl_shift = float(np.clip((wave_ah_ep - 5.8339) * 1.25, -2.5, 2.5))
    ko_yl = np.clip(ko_yl - ko_ep_yl_shift, 64.0, 75.0)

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

            # --- 4th-Down Policy (`GERV` + `Cluster WP Humility` + `Playoff Leverage` + `55+ FG`) ---
            is_4th = rem_play_mask & (down == 4)
            if np.any(is_4th):
                fg_dist = np.clip(np.rint(yl + 17.0).astype(np.int32), 18, 65)
                in_fg_range = is_4th & (fg_dist <= max_fg_dist)
                must_go_late = (half_idx == 1) & (clock <= 210.0) & (score_diff <= -4.0) & ((score_diff < -3.0) | (~in_fg_range))
                short_plus_terr = (ydstogo <= 2.5) & (yl <= 56.0) & (yl >= 4.0) & (score_diff <= 6.0)
                lev_vec = np.where(pos == 0, pl_lev[0], pl_lev[1])
                p_go_short = np.clip(0.46 + 0.50 * lev_vec + 1.5 * humility_shrink + 0.05 * gerv_ref - 0.14 * (ydstogo - 1.0), 0.16, 0.82)
                go_4th = is_4th & (must_go_late | (short_plus_terr & (rng.random(size=n) < p_go_short)) | ((yl <= 3.0) & (ydstogo <= 2.0) & (np.abs(score_diff) <= 10.0)))
                fg_4th = is_4th & (~go_4th) & in_fg_range
                punt_4th = is_4th & (~go_4th) & (~fg_4th)

                if np.any(fg_4th):
                    p_mk = fg_lut[fg_dist]
                    made = fg_4th & (rng.random(size=n) < p_mk)
                    missed = fg_4th & (~made)
                    for side in (0, 1):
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

            tm_tr_sh = np.where(pos == 0, trail_shift[0], trail_shift[1])
            tm_ld_sh = np.where(pos == 0, lead_shift[0], lead_shift[1])
            pass_boost = (
                0.26 * long_yardage.astype(np.float64)
                + 0.22 * two_min_hurry.astype(np.float64)
                + tm_tr_sh * trail_chase.astype(np.float64)
                - 0.24 * short_yardage.astype(np.float64)
                - tm_ld_sh * lead_bleed.astype(np.float64)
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

            def_cum = np.where(pos == 0, def_snaps_cum[1], def_snaps_cum[0])
            dsoh_add = np.where(drive_snaps >= 8.0, np.where(pos == 0, dsoh_boost[0], dsoh_boost[1]), 0.0) + np.where((half_idx == 1) & (def_cum >= 54.0), 0.28, 0.0)
            off_glyco = np.where(pos == 0, glyco_init[0], glyco_init[1]) - 0.0018 * (step + half_idx * 62.0)
            q4_glyco_drag = np.where((half_idx == 1) & (q_local == 1), np.minimum(0.0, (off_glyco - 0.86) * 0.18), 0.0)

            world_qb_mod = np.where(pos == 0, aw_world_qb_epa, hm_world_qb_epa)
            script_boost = np.where((half_idx == 0) & (step < 14), 0.016 * np.where(pos == 0, opener_m[0], opener_m[1]), 0.0)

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
                rz_rush_mod = np.where(in_rz, np.clip((np.where(pos == 0, rz_eff[0], rz_eff[1]) - 0.56) * 1.25, -0.20, 0.20), 0.0)
                ry_mu = np.where(pos == 0, base_rypc[0], base_rypc[1]) * INTERACTION_YARDS_MULT[concept, shell] + dsoh_add + 1.6 * q4_glyco_drag + rz_rush_mod
                raw_r = rng.gamma(shape=2.30, scale=np.maximum(0.75, (ry_mu + 1.15) / 2.30), size=n) - 1.15
                expl_r = rng.random(size=n) < np.where(concept == 1, 0.048, 0.028)
                raw_r = np.where(expl_r, raw_r + rng.exponential(10.5, size=n), raw_r)
                rg = np.clip(np.rint(raw_r), -4.0, yl)
                gains = np.where(run_exec, rg, gains)
                fumb_r = run_exec & (rng.random(size=n) < (0.0065 if temp_f >= 32.0 else 0.0095)) & (rg < yl)
                turnover_mask |= fumb_r
                oob_play_mask |= run_exec & (concept == 1) & (rng.random(size=n) < np.where(two_min_hurry, 0.42, 0.18))
                # QB Sneak attribution on short-yardage / goal-line inside runs
                is_sneak = run_exec & (concept == 0) & (ydstogo <= 1.5) & (rng.random(size=n) < np.clip(np.where(pos == 0, sneak_r[0], sneak_r[1]) * 14.0, 0.12, 0.48))
                for side in (0, 1):
                    sm = run_exec & (pos == side)
                    if np.any(sm):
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
                sk_p = (
                    np.where(pos == 0, base_sack[0], base_sack[1])
                    * INTERACTION_SACK_MULT[concept, shell]
                    * obv_pass_mult
                    + 0.004 * np.maximum(0.0, own_sacks - 2.0)
                    - np.where(def_cum >= 56.0, 0.006, 0.0)
                )
                ent_b = np.where(pos == 0, prog_ent[0], prog_ent[1])
                sk_p = np.where(shell >= 3, sk_p - 0.025 * (ent_b - 0.65), sk_p)
                sk_p = np.clip(sk_p, 0.015, 0.24)
                is_sack = pass_exec & (rng.random(size=n) < sk_p)

                scr_p = np.where(pos == 0, scr_rate[0], scr_rate[1]) * np.where(shell == 2, 1.32, 1.0)
                is_scr = pass_exec & (~is_sack) & (rng.random(size=n) < scr_p)
                is_att = pass_exec & (~is_sack) & (~is_scr)

                dpi_p = np.where(pos == 0, base_dpi[0], base_dpi[1]) * INTERACTION_DPI_MULT[concept, shell]
                is_dpi = is_att & (yl > 2.0) & (rng.random(size=n) < dpi_p)
                is_clean_att = is_att & (~is_dpi)

                if np.any(is_sack):
                    sk_loss = -np.clip(np.rint(rng.gamma(2.8, 2.35, size=n)), 1.0, 14.0)
                    gains = np.where(is_sack, np.maximum(-(100.0 - yl), sk_loss), gains)
                    turnover_mask |= is_sack & (rng.random(size=n) < 0.042)
                    for side in (0, 1):
                        sm = is_sack & (pos == side)
                        if np.any(sm):
                            sacks_taken[side] += sm.astype(np.float64)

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
                    rz_pass_mod = np.where(yl <= 20.0, np.clip((np.where(pos == 0, rz_eff[0], rz_eff[1]) - 0.56) * 0.28, -0.04, 0.04), 0.0)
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
                    is_int = is_clean_att & (~is_comp) & (rng.random(size=n) < np.clip(int_p / np.maximum(0.16, 1.0 - cp_p), 0.01, 0.22))
                    is_inc = is_clean_att & (~is_comp) & (~is_int)
                    hard_clock_stop |= is_inc | is_int

                    if np.any(is_comp):
                        ym = (np.where(pos == 0, base_ypc[0], base_ypc[1]) + 2.8 * world_qb_mod) * INTERACTION_YARDS_MULT[concept, shell]
                        pg = np.clip(np.rint(rng.gamma(2.25, np.maximum(1.2, (ym + 1.0) / 2.25), size=n) - 1.0), -2.0, yl)
                        gains = np.where(is_comp, pg, gains)
                        oob_play_mask |= is_comp & (rng.random(size=n) < np.where(two_min_hurry, 0.44, 0.20))
                    else:
                        pg = np.zeros(n, dtype=np.float64)

                    turnover_mask |= is_int
                    is_band_a = concept <= 3  # QUICK_RPO_SLANT (2) or SCREEN_DRAW (3)
                    is_band_b = concept >= 4  # INTERMEDIATE_PA (4) or DEEP_SHOT (5)
                    for side in (0, 1):
                        sm_att = is_clean_att & (pos == side)
                        sm_cmp = is_comp & (pos == side)
                        sm_int = is_int & (pos == side)
                        if np.any(sm_att):
                            pass_att[side] += sm_att.astype(np.float64)
                        if np.any(sm_cmp):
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
                    go_2pt = (half_idx == 1) & (q_local == 1) & np.isin(np.rint(score_diff).astype(np.int32), [-14, -11, -9, -8, -5, -2])
                    two_good = go_2pt & (rng.random(size=n) < 0.485)
                    pat_good = (~go_2pt) & (rng.random(size=n) < 0.945)
                    pts_add = 6.0 + np.where(two_good, 2.0, np.where(pat_good, 1.0, 0.0))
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

            if np.any(turnover_mask):
                def_td = turnover_mask & (rng.random(size=n) < 0.072)
                if np.any(def_td):
                    for def_side in (0, 1):
                        dm = def_td & (pos == (1 - def_side))
                        if np.any(dm):
                            def_pat = rng.random(size=n) < 0.945
                            def_pts = 6.0 + np.where(def_pat, 1.0, 0.0)
                            pat_made[def_side] += (dm & def_pat).astype(np.float64)
                            for qg in range(4):
                                mq = dm & (q_global == qg)
                                if np.any(mq):
                                    q_scores[def_side, qg] += np.where(mq, def_pts, 0.0)
                pos = np.where(turnover_mask, 1 - pos, pos)
                ret_yl = np.where(def_td, np.where(pos == 0, ko_yl[0], ko_yl[1]), np.clip(100.0 - np.maximum(8.0, yl - gains) + rng.normal(6.0, 7.0, size=n), 20.0, 88.0))
                yl = np.where(turnover_mask, ret_yl, yl)
                down = np.where(turnover_mask, 1, down)
                ydstogo = np.where(turnover_mask, 10.0, ydstogo)
                drive_snaps = np.where(turnover_mask, 0.0, drive_snaps)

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
            p_td_ot = np.where(side_vec == 0, 0.22 + 0.04 * aw_world_qb_epa[ot_idx], 0.22 + 0.04 * hm_world_qb_epa[ot_idx])
            p_fg_ot = np.full(m_ot, 0.34)
            u_ot = rng.random(size=m_ot)
            sc_td = active_ot & (u_ot < p_td_ot)
            sc_fg = active_ot & (~sc_td) & (u_ot < (p_td_ot + p_fg_ot))
            pat_ot = sc_td & (rng.random(size=m_ot) < 0.945)
            pts_ot = np.where(sc_td, 6.0 + np.where(pat_ot, 1.0, 0.0), np.where(sc_fg, 3.0, 0.0))
            is_pass_td_ot = sc_td & (rng.random(size=m_ot) < 0.62)

            for s_id in (0, 1):
                ms = (side_vec == s_id) & active_ot
                if not np.any(ms):
                    continue
                g_idx = ot_idx[ms]
                k_m = len(g_idx)
                ot_scores[s_id, g_idx] += pts_ot[ms]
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
        "total_plays": total_plays,
    }

    away_win_p = float(np.mean(away_score > home_score) + 0.5 * np.mean(away_score == home_score))
    home_win_p = 1.0 - away_win_p

    return {
        "schema": "sovereign_v61_pure_coach_first_sim_result_v2",
        "zero_bookmaker_verified": True,
        "n_sims": n,
        "summary": {
            "away_team": aw_p["team"],
            "home_team": hm_p["team"],
            "away_score_mean": round(float(np.mean(away_score)), 2),
            "home_score_mean": round(float(np.mean(home_score)), 2),
            "gse_fair_home_spread": round(-float(np.mean(home_margin)), 2),
            "gse_fair_total": round(float(np.mean(total_pts)), 2),
            "margin_sd": round(float(np.std(home_margin)), 2),
            "total_sd": round(float(np.std(total_pts)), 2),
            "away_win_prob": round(away_win_p, 4),
            "home_win_prob": round(home_win_p, 4),
            "overtime_rate": round(float(np.mean(tied_reg)), 4),
            "away_pass_yds_mean": round(float(np.mean(pass_yds[0])), 1),
            "home_pass_yds_mean": round(float(np.mean(pass_yds[1])), 1),
            "away_rush_yds_mean": round(float(np.mean(rush_yds[0])), 1),
            "home_rush_yds_mean": round(float(np.mean(rush_yds[1])), 1),
            "away_plays_mean": round(float(np.mean(pass_att[0] + rush_att[0] + sacks_taken[0])), 1),
            "home_plays_mean": round(float(np.mean(pass_att[1] + rush_att[1] + sacks_taken[1])), 1),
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
    seed: int = 20261125,
    repo_root: Path = REPO_ROOT,
) -> Dict[str, Any]:
    """
    BK-553: Allocates conserved 2-band concept-conditioned receiving (`short_screen` vs
    `inter_deep` via shrunk `aDOT` & `YPR`), rushing (`CMU DELPHI` + `BK-127` turf RTP
    hazard), passing, discrete TDs (`rec_tds`, `rush_tds`, `anytime_td_prob`, `2+_td_prob`,
    `first_td_prob`), Kicker (`fg_made`, `pat_made`, `kicking_points`), IDP (`tackles`,
    `sacks`), `1Q`/`1H` player projections, and `Longest Play` quantiles with 0% book lines.
    """
    assert_zero_bookmaker_contamination_pre_stage5(tensor)
    rng = np.random.default_rng(int(seed) + 77)
    vecs = sim_result["vectors"]
    n = int(sim_result["n_sims"])
    week = int(tensor["week"])
    feats = load_causal_2026_coach_and_roster_features(int(tensor["causal_max_week_used"]), repo_root=repo_root)
    trades_map, ir_ramp_map, role_snap_override = _load_stage0_trades_and_ir_ramp(week, repo_root=repo_root)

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
            l4 = logs[-4:]
            n_l4 = max(1, len(l4))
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

            roster_by_name[nm] = {
                "name": nm,
                "team": tm_disp,
                "position": pos,
                "gp": gp,
                "snap_pct": snap_pct,
                "adot": shrunk_adot,
                "ypr": shrunk_ypr,
                "hapm_targets": comb_mult * compute_wowy_hapm_stability_blend(tgt_s, tgt_l4, gp)["hapm_projected_per_game"],
                "hapm_rec_yds": comb_mult * compute_wowy_hapm_stability_blend(rec_y_s, rec_y_l4, gp)["hapm_projected_per_game"],
                "hapm_rec": comb_mult * compute_wowy_hapm_stability_blend(rec_s, rec_l4, gp)["hapm_projected_per_game"],
                "hapm_carries": comb_mult * compute_wowy_hapm_stability_blend(car_s, car_l4, gp)["hapm_projected_per_game"],
                "hapm_rush_yds": comb_mult * compute_wowy_hapm_stability_blend(ry_s, ry_l4, gp)["hapm_projected_per_game"],
                "hapm_tackles": comb_mult * compute_wowy_hapm_stability_blend(tk_s, tk_l4, gp)["hapm_projected_per_game"],
                "sacks_pg": comb_mult * sk_s,
                "rec_td_rate": (sum(x["receiving_tds"] for x in logs) + 0.35) / (gp + 5.0),
                "rush_td_rate": (sum(x["rushing_tds"] for x in logs) + 0.30) / (gp + 5.0),
                "solo_share": (sum(x["def_tackles_solo"] for x in logs) + 2.0) / (sum(x["def_tackles_solo"] + x["def_tackle_assists"] for x in logs) + 3.5),
                "is_questionable": is_q,
                "q_injury": q_map.get((tm_disp, nm.strip().lower()), ""),
                "l4_rec_yds": rec_y_l4,
                "l4_rec": rec_l4,
                "l4_carries": car_l4,
                "l4_rush_yds": ry_l4,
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
        rec_cands = [p for p in roster_by_name.values() if p["position"] in ("WR", "TE", "RB")]
        if rec_cands:
            tes_sorted = sorted([p for p in rec_cands if p["position"] == "TE"], key=lambda x: (-x["snap_pct"], -x["gp"]))
            inline_te1_nm = tes_sorted[0]["name"] if tes_sorted else ""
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
                # Inline TE1 (`Tyler Higbee` when `Avila` + `Shelton` Out) stays in to chip/pass-block!
                te_block_tax = 0.54 if (p["name"] == inline_te1_nm and ol_outs >= 2 and p["l4_rec_yds"] < 24.0) else multi_te_13p_cap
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

            tot_sc = vecs[f"{side_key}_short_screen_comp"]
            tot_dc = vecs[f"{side_key}_inter_deep_comp"]
            tot_sy = vecs[f"{side_key}_short_screen_yds"]
            tot_dy = vecs[f"{side_key}_inter_deep_yds"]
            team_py = vecs[f"{side_key}_pass_yds"]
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

            depth_yds = tot_sy * sh_a[:, -1] + tot_dy * sh_b[:, -1]
            tot_alloc_y = np.sum(np.column_stack(raw_yds_cols + [depth_yds]), axis=1)
            y_scale = np.where(tot_alloc_y > 1e-6, team_py / np.maximum(1e-6, tot_alloc_y), 0.0)

            td_p_arr = np.array(rec_td_w + [0.04 * sum(rec_td_w)], dtype=np.float64)
            td_p_arr /= np.sum(td_p_arr)
            rec_td_draws = np.zeros((n, len(rec_cands) + 1), dtype=np.float64)
            for k_td in range(1, int(np.max(team_ptd)) + 1):
                m_k = team_ptd == k_td
                if np.any(m_k):
                    rec_td_draws[m_k] = rng.multinomial(k_td, td_p_arr, size=int(np.sum(m_k)))

            for idx_p, p in enumerate(rec_cands):
                nm = p["name"]
                rc_y = np.rint(raw_yds_cols[idx_p] * y_scale)
                player_vectors[(nm, "rec_yds")] = rc_y
                player_vectors[(nm, "rec_tds")] = rec_td_draws[:, idx_p]
                long_rec_v = np.where(
                    player_vectors[(nm, "receptions")] <= 0.0,
                    0.0,
                    np.minimum(rc_y, np.clip(rc_y * rng.uniform(0.42, 0.72, size=n), 3.0, vecs[f"{side_key}_max_comp_gain"])),
                )
                player_vectors[(nm, "longest_reception")] = np.rint(long_rec_v)
                q1_h1_player_table.append({
                    "athlete": nm, "team": tm_disp, "position": p["position"],
                    "h1_rec_yds_mean": round(float(np.mean(rc_y)) * 0.49, 2),
                })

        # 3) Non-QB Rushing Pool (`RB`, gadget `WR`/`TE`) + L4 Co-Starter (`1A/1B`) Hierarchy & `BK-127` Turf RTP!
        rush_cands = [p for p in roster_by_name.values() if p["position"] == "RB" or p["hapm_carries"] >= 0.45]
        non_qb_rtd = np.maximum(0, (vecs[f"{side_key}_rush_tds"] - vecs[f"{side_key}_qb_rush_tds"]).astype(np.int32))
        if rush_cands:
            non_qb_ry = np.maximum(0.0, vecs[f"{side_key}_rush_yds"] - np.maximum(0.0, vecs[f"{side_key}_qb_rush_yds"]))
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
                    if p["position"] == "RB"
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
            for idx_p, p in enumerate(rush_cands):
                nm = p["name"]
                car_v = np.rint(non_qb_car * sh_car_worlds[:, idx_p]).clip(0.0, 38.0)
                player_vectors[(nm, "carries")] = car_v
                player_vectors[(nm, "rush_tds")] = rush_td_draws[:, idx_p]
                coupled_r = 0.45 * sh_ry_worlds[:, idx_p] + 0.55 * sh_car_worlds[:, idx_p]
                ry_est = np.where(car_v <= 0.0, 0.0, non_qb_ry * coupled_r)
                raw_rry_cols.append(ry_est)

            sum_rry = np.sum(np.column_stack(raw_rry_cols), axis=1)
            scale_rry = np.where(sum_rry > 1e-6, non_qb_ry / np.maximum(1e-6, sum_rry), 0.0)
            for idx_p, p in enumerate(rush_cands):
                nm = p["name"]
                r_vec = np.rint(raw_rry_cols[idx_p] * scale_rry)
                player_vectors[(nm, "rush_yds")] = r_vec
                long_r_v = np.where(
                    player_vectors[(nm, "carries")] <= 0.0,
                    0.0,
                    np.minimum(r_vec, np.clip(r_vec * rng.uniform(0.28, 0.52, size=n), 2.0, vecs[f"{side_key}_max_rush_gain"])),
                )
                player_vectors[(nm, "longest_rush")] = np.rint(long_r_v)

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

        for p in roster_by_name.values():
            nm = p["name"]
            if nm == qb1_nm or p["position"] in ("K", "PK"):
                continue
            pos = p["position"]
            if pos in ("WR", "TE", "RB"):
                ry_v = player_vectors.get((nm, "rush_yds"), np.zeros(n))
                rcy_v = player_vectors.get((nm, "rec_yds"), np.zeros(n))
                rec_v = player_vectors.get((nm, "receptions"), np.zeros(n))
                car_v = player_vectors.get((nm, "carries"), np.zeros(n))
                rctd_v = player_vectors.get((nm, "rec_tds"), np.zeros(n))
                rstd_v = player_vectors.get((nm, "rush_tds"), np.zeros(n))
                tot_td_v = rctd_v + rstd_v
                comb_v = ry_v + rcy_v
                player_vectors[(nm, "rush_plus_rec_yds")] = comb_v
                player_vectors[(nm, "total_tds")] = tot_td_v
                player_summaries[nm] = _summarize_player_entry(nm, tm_disp, pos, {
                    "rec_yds": rcy_v, "receptions": rec_v, "rec_tds": rctd_v,
                    "rush_yds": ry_v, "carries": car_v, "rush_tds": rstd_v,
                    "rush_plus_rec_yds": comb_v, "total_tds": tot_td_v,
                })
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
) -> Dict[str, Any]:
    """
    BK-556: Enters STRICTLY LAST after Coach-First simulation & player projections are sealed.
    Compares pure Coach-First lines vs sportsbook lines and builds the Exact Empirical-World
    Coach-Script Anchor (`-380..-200`, e.g. `-310`) x Mispriced Edge (`-145..+125`, e.g. `-110`)
    Two-Leg Parlay Matrix directly from the `N` simulated worlds.
    """
    vecs = sim_result["vectors"]
    n = int(sim_result["n_sims"])
    p_vecs = player_alloc["player_vectors"]
    p_sums = player_alloc["player_summaries"]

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
        game_comparison = {
            "gse_fair_home_spread": sim_result["summary"]["gse_fair_home_spread"],
            "book_home_spread": hm_sp,
            "spread_diff_pts": round(float(sim_result["summary"]["gse_fair_home_spread"]) - hm_sp, 2),
            "home_cover_prob": round(float(np.mean(hm_margin > -hm_sp)), 4),
            "away_cover_prob": round(float(np.mean((-hm_margin) > hm_sp)), 4),
            "gse_fair_total": sim_result["summary"]["gse_fair_total"],
            "book_total": tot_ln,
            "total_diff_pts": round(float(sim_result["summary"]["gse_fair_total"]) - tot_ln, 2),
            "over_prob": round(float(np.mean(tot_pts > tot_ln)), 4),
            "under_prob": round(float(np.mean(tot_pts < tot_ln)), 4),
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
            lean, p_win, devig_p, lean_am, opp_am, hit_mask = "OVER", p_over_cond, devig_o, over_i, under_i, (arr > ln_f)
        else:
            lean, p_win, devig_p, lean_am, opp_am, hit_mask = "UNDER", p_under_cond, devig_u, under_i, over_i, (arr < ln_f)

        raw_be = _american_to_implied(lean_am)
        edge_devig = p_win - devig_p
        edge_raw = p_win - raw_be
        p_low_90 = _wilson_lower_90(p_win, n)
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
            and (0.035 <= edge_devig <= 0.120)
            and (p_low_90 >= raw_be + 0.015)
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
            "win_prob": round(p_win, 4),
            "p_low_90": round(p_low_90, 4),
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
        # Must pass all 8 anti-grift checks (`p_win <= 0.720`, `edge_devig <= 0.120`),
        # carry standard juice (`-145..+125`), and clear starter line floors (zero RB4/WR5 micro-lines!).
        micro_line_veto = (
            (sk == "rush_yds" and ln_f < 24.5)
            or (sk == "rush_plus_rec_yds" and ln_f < 20.5)
            or (sk == "rec_yds" and ln_f < 18.5)
            or (sk == "receptions" and ln_f < 2.5)
            or (sk == "carries" and ln_f < 5.5)
        )
        if ag_ok and (not micro_line_veto) and (-145 <= lean_am <= 125) and (edge_raw >= 0.020):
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
        p_anc = float(np.mean(mask))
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
    for anc_meta, anc_mask in resolved_anchors:
        for ed_meta, ed_mask in edge_hit_masks[:10]:
            if anc_meta["athlete"] and anc_meta["athlete"] == ed_meta["athlete"]:
                continue
            p_joint = float(np.mean(anc_mask & ed_mask))
            p_indep = float(anc_meta["coach_sim_win_prob"]) * float(ed_meta["win_prob"])
            corr_lift = p_joint - p_indep
            if corr_lift < -0.015:
                continue
            dec_comb = _american_to_decimal(int(anc_meta["american_odds"])) * _american_to_decimal(int(ed_meta["american_odds"]))
            am_comb = _decimal_to_american(dec_comb)
            be_comb = 1.0 / dec_comb
            ev_roi = p_joint * dec_comb - 1.0
            p_j_low90 = _wilson_lower_90(p_joint, n)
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
        "game_line_comparison": game_comparison,
        "ranked_prop_comparisons": prop_edges,
        "qualifying_coach_script_anchors": [m for m, _ in resolved_anchors],
        "anchor_plus_edge_two_leg_parlays": anchor_parlays[:12],
    }
