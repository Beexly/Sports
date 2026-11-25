"""
Phase 62 (Generation V26, BK-153..BK-158):
Motif Sweep Two-Sided Pressure & QB Sensitivity Interaction, Blitz-Substitution
Defensive Intervention Detector, Nickel/Two-High/MOF Matchups, Deserve-to-Win (DTW)
Net Lucky Wins x Schedule Turn, Drive-Start Subsidy & Late-Down Chains.
"""
from __future__ import annotations

import json
import math
import warnings
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd
from catboost import CatBoostClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import HuberRegressor, LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler

from intelligence.models.gse_omega_v2_engine import check_boole_frechet_coherence
from intelligence.models.gse_omega_v3_foundry_engine import (
    acme_kl_grpo_loo_weights,
    bk98_fail_closed_market_contamination_guard,
    bk99_rd_agent_gram_schmidt_orthogonalize,
    bk100_probast_cox_calibration_and_dm_audit,
    browseconf_epistemic_score_pmf,
    logit,
)
from intelligence.models.phase46_gse_omega_v2_causal_integration_v17 import (
    _fit_guo_temperature,
)
from intelligence.models.phase48_autoresearch_bk89_bk99_discovery_v19 import norm_team
from intelligence.models.phase54_gse_omega_v4_dynamic_switching_engine_v21 import (
    _murphy_brier_decomposition,
    bk124_exact_45tree_depth2_gbdt_serializer,
)
from intelligence.models.phase55_physics_biomech_spatial_retraining_v22 import (
    build_v22_physics_biomech_panel,
)

warnings.filterwarnings("ignore")

REPO_ROOT = Path(__file__).resolve().parents[2]
PHASE62_JSON = REPO_ROOT / "data/engine/phase62_pressure_nickel_mof_luck_v26_2026_11_24.json"
PHASE62_OOS_PQ = REPO_ROOT / "data/engine/phase62_v26_oos_games.parquet"


def bk153_completion_air_yac_and_down_portability(
    completions: float,
    passing_epa: float,
    passing_air_yards: float,
    passing_yac: float,
    early_down_pass_epa: float,
    third_down_success_rate: float,
    neutral_proe: float = 0.0,
) -> Dict[str, float]:
    """
    BK-153 (@PattonAnalytics Completion Air-vs-YAC EPA Split + @ghatz_28 Early-vs-3rd Down
    Portability + from-sweeps.md #4 neutral script PROE).
    """
    comp = max(float(completions), 1.0)
    epa_per_comp = float(passing_epa) / comp
    tot_yds = max(float(passing_air_yards) + float(passing_yac), 1.0)
    air_share = float(np.clip(float(passing_air_yards) / tot_yds, 0.10, 0.90))
    air_epa_per_comp = epa_per_comp * air_share
    yac_epa_per_comp = epa_per_comp * (1.0 - air_share)

    # Third-down success & air-yards creation travel with the QB; early-down YAC travels with scheme
    third_edge = float(third_down_success_rate) - 0.395
    early_edge = float(early_down_pass_epa) - 0.04
    portability = (
        1.85 * third_edge
        + 0.45 * air_epa_per_comp
        + 0.15 * yac_epa_per_comp
        + 0.25 * float(neutral_proe)
        + 0.20 * early_edge
    )
    return {
        "epa_per_completion": round(epa_per_comp, 6),
        "air_epa_per_completion": round(air_epa_per_comp, 6),
        "yac_epa_per_completion": round(yac_epa_per_comp, 6),
        "air_value_share": round(air_share, 6),
        "qb_portability_index": round(float(portability), 6),
    }


def bk154_two_sided_pressure_and_qb_sensitivity_interaction(
    qb_clean_epa: float,
    qb_pressured_epa: float,
    off_pressure_allowed_rate: float,
    opp_def_pressure_gen_rate: float,
    opp_four_man_pressure_rate: float = 0.32,
    opp_avg_time_to_pressure: float = 2.65,
    opp_qb_fault_sack_share: float = 0.18,
    league_pressure_baseline: float = 0.382,
) -> Dict[str, float]:
    """
    BK-154 (@SumerSports Watermark Two-Sided Pressure 38.2% League Line + W3 QB Pressure
    Sensitivity + @PattonAnalytics W1 Time-to-Pressure / Clean-vs-Cleanup Sack Quality).
    """
    # Discount slow (>2.75s) wide-9 / coverage cleanup pressures and QB-fault sacks
    ttp_quality = float(np.clip(1.0 - 0.45 * max(0.0, float(opp_avg_time_to_pressure) - 2.60), 0.55, 1.15))
    clean_win_share = float(np.clip(1.0 - 0.50 * float(opp_qb_fault_sack_share), 0.55, 1.0))
    four_man_sustainability = 0.65 * float(opp_def_pressure_gen_rate) + 0.35 * float(opp_four_man_pressure_rate)
    effective_def_pressure = four_man_sustainability * ttp_quality * clean_win_share

    # Log-odds additive matchup exposure around SumerSports 38.2% league baseline
    expected_exposure = float(
        np.clip(
            0.52 * float(off_pressure_allowed_rate)
            + 0.58 * effective_def_pressure
            - 0.10 * float(league_pressure_baseline),
            0.15,
            0.62,
        )
    )
    sensitivity_delta = max(0.02, float(qb_clean_epa) - float(qb_pressured_epa))
    # League-average QB sensitivity delta ~0.48 EPA/play at 38.2% exposure -> ~0.183 baseline drag
    raw_drag = expected_exposure * sensitivity_delta
    net_epa_delta = float(qb_clean_epa) * (1.0 - expected_exposure) + float(qb_pressured_epa) * expected_exposure - 0.03
    return {
        "effective_def_pressure_rate": round(effective_def_pressure, 6),
        "expected_pressure_exposure": round(expected_exposure, 6),
        "qb_pressure_sensitivity_delta": round(sensitivity_delta, 6),
        "interaction_pressure_drag": round(raw_drag, 6),
        "net_pressure_matchup_epa_delta": round(net_epa_delta, 6),
    }


def bk155_defensive_blitz_substitution_intervention(
    pre_blitz_rate: float,
    post_blitz_rate: float,
    pre_non_blitz_pressure: float,
    post_non_blitz_pressure: float,
    pre_rush_sr_allowed: float,
    post_rush_sr_allowed: float,
    has_verified_dl_acquisition: bool = False,
    post_sample_games: int = 0,
) -> Dict[str, Any]:
    """
    BK-155 (@SumerSports Jeffery Simmons Chicago Week 8 Blitz-Substitution Intervention):
    Detects when a defense drops blitz rate significantly while maintaining/improving
    4-man pressure and lowering rushing success rate allowed.
    """
    if post_sample_games <= 0:
        return {
            "blitz_substitution_detected": False,
            "kalman_gain_boost": 1.0,
            "def_rating_upgrade_pts": 0.0,
        }
    blitz_drop = float(pre_blitz_rate) - float(post_blitz_rate)
    non_blitz_lift = float(post_non_blitz_pressure) - float(pre_non_blitz_pressure)
    rush_sr_drop = float(pre_rush_sr_allowed) - float(post_rush_sr_allowed)

    detected = bool(blitz_drop >= 0.06 and non_blitz_lift >= -0.01 and rush_sr_drop >= 0.02)
    sample_w = float(post_sample_games) / (float(post_sample_games) + 3.5)
    acq_mult = 1.30 if has_verified_dl_acquisition else 1.0
    raw_pts = (3.8 * max(0.0, blitz_drop) + 6.5 * max(0.0, non_blitz_lift) + 5.5 * max(0.0, rush_sr_drop)) * sample_w * acq_mult
    upgrade_pts = float(np.clip(raw_pts if detected else 0.25 * raw_pts, 0.0, 2.40))
    gain_boost = float(1.0 + (0.45 * acq_mult * sample_w if detected else 0.0))
    return {
        "blitz_substitution_detected": detected,
        "blitz_rate_drop": round(blitz_drop, 6),
        "non_blitz_pressure_lift": round(non_blitz_lift, 6),
        "rush_sr_allowed_drop": round(rush_sr_drop, 6),
        "kalman_gain_boost": round(gain_boost, 6),
        "def_rating_upgrade_pts": round(upgrade_pts, 6),
    }


def bk156_nickel_stoutness_and_two_high_mof_matchup(
    def_nickel_rate: float,
    def_ybc_allowed: float,
    def_rush_sr_allowed: float,
    def_rush_explosive_allowed: float,
    def_two_high_shell_rate: float,
    opp_qb_mof_attempt_rate: float,
    opp_qb_mof_epa: float,
) -> Dict[str, Any]:
    """
    BK-156 (@tejfbanalytics WAS Nickel Run-Fit & Cover-4/6 Shell Report +
    @SumerSports Seattle Two-Way Run Defense & MOF Access x Efficiency).
    """
    no_soft_quadrant = bool(float(def_rush_sr_allowed) <= 0.375 and float(def_rush_explosive_allowed) <= 0.095)
    nickel_run_stoutness = (
        float(def_nickel_rate) * max(0.0, 1.65 - float(def_ybc_allowed)) * 0.75
        + (0.55 if no_soft_quadrant else 0.0)
    )
    # Two-high shells (Cover 4/6) invite MOF throws; high-MOF-EPA QBs with rationed access get unlocked
    rationed_mof_headroom = max(0.0, 0.28 - float(opp_qb_mof_attempt_rate))
    mof_skill_above_avg = max(-0.20, float(opp_qb_mof_epa) - 0.16)
    untapped_mof_edge = float(def_two_high_shell_rate) * mof_skill_above_avg * (1.0 + 1.8 * rationed_mof_headroom)
    net_def_pts = float(np.clip(nickel_run_stoutness - 1.6 * untapped_mof_edge, -2.0, 2.0))
    return {
        "no_soft_quadrant_run_def": no_soft_quadrant,
        "nickel_run_stoutness_pts": round(float(nickel_run_stoutness), 6),
        "untapped_mof_edge": round(float(untapped_mof_edge), 6),
        "net_def_scheme_pts": round(net_def_pts, 6),
    }


def bk157_dtw_net_lucky_wins_and_schedule_turn(
    actual_wins_prior: float,
    sum_dtw_probs_prior: float,
    sos_faced_prior: float,
    sos_ahead_rem: float,
    win_pct_vs_winning_teams: float = 0.50,
    games_played: int = 0,
) -> Dict[str, Any]:
    """
    BK-157 (@nfl_simulator Net Lucky Wins via nflverse + @ToddFuhrman Faced-vs-Ahead
    Schedule Turn + @sfdata9ers Contender Quadrant).
    """
    if games_played <= 0:
        return {
            "net_lucky_wins": 0.0,
            "schedule_turn_delta": 0.0,
            "Double_Overpriced_Fade": False,
            "regression_margin_adj_pts": 0.0,
        }
    net_lucky = float(actual_wins_prior) - float(sum_dtw_probs_prior)
    sched_turn = float(sos_ahead_rem) - float(sos_faced_prior)
    double_fade = bool(net_lucky >= 1.25 and sched_turn >= 1.50 and float(win_pct_vs_winning_teams) <= 0.40)

    w_gp = float(games_played) / (float(games_played) + 6.0)
    # Lucky teams regress downward; teams stepping into much harder SOS without contender wins get discounted
    adj = w_gp * (
        -0.28 * net_lucky
        - 0.08 * sched_turn
        + 0.45 * (float(win_pct_vs_winning_teams) - 0.45)
        - (0.22 if double_fade else 0.0)
    )
    return {
        "net_lucky_wins": round(net_lucky, 6),
        "schedule_turn_delta": round(sched_turn, 6),
        "Double_Overpriced_Fade": double_fade,
        "regression_margin_adj_pts": round(float(np.clip(adj, -1.85, 1.85)), 6),
    }


def bk158_drive_start_subsidy_and_late_down_chains(
    avg_drive_start_own_yl: float,
    st_turnover_short_field_share: float = 0.50,
    early_down_chain_move_share: float = 0.68,
    opp_late_down_conv_allowed: float = 0.39,
    opp_short_yd_conv_allowed: float = 0.60,
) -> Dict[str, float]:
    """
    BK-158 (@GridironInfo_ W6 Drive-Start Field-Position Subsidy & Early-Down Chains +
    @SumerSports Late-Down / Short-Yardage Conversion Allowed).
    """
    # League average drive start ~Own 29.0; each yard above 29 is ~0.065 EP/drive * ~11 drives = ~0.715 pts/gm
    excess_yl = float(avg_drive_start_own_yl) - 29.0
    noisy_share = float(np.clip(st_turnover_short_field_share, 0.20, 0.85))
    unsustainable_subsidy = excess_yl * 0.115 * noisy_share
    chain_stability_edge = (float(early_down_chain_move_share) - 0.68) * 3.2
    late_down_matchup_edge = (float(opp_late_down_conv_allowed) - 0.39) * 3.8 + (
        float(opp_short_yd_conv_allowed) - 0.60
    ) * 1.4
    net_drive_sustainability_pts = float(
        np.clip(chain_stability_edge + late_down_matchup_edge - unsustainable_subsidy, -2.0, 2.0)
    )
    return {
        "unsustainable_field_pos_subsidy_pts": round(float(unsustainable_subsidy), 6),
        "chain_stability_edge_pts": round(float(chain_stability_edge), 6),
        "late_down_matchup_edge_pts": round(float(late_down_matchup_edge), 6),
        "net_drive_sustainability_pts": round(net_drive_sustainability_pts, 6),
    }


def _build_bitemporal_team_motif_states(panel: pd.DataFrame) -> pd.DataFrame:
    """
    Computes strictly causal (< week within season, < season across seasons) V26 Motif
    team features across all 2,913 historical games + 16 live 2026 Week 12 games.
    """
    deep = REPO_ROOT / "data/nflverse/cache_v6_full_deep"
    off = pd.read_parquet(deep / "pbp_team_off_week_2016_2026.parquet")
    dfn = pd.read_parquet(deep / "pbp_team_def_week_2016_2026.parquet")
    off["team"] = off["team"].map(norm_team)
    dfn["team"] = dfn["team"].map(norm_team)

    tw = off.merge(dfn, on=["season", "week", "team"], how="outer").fillna(0.0)
    if (deep / "agg_ftn_team_week_2022_2026.parquet").exists():
        ftn = pd.read_parquet(deep / "agg_ftn_team_week_2022_2026.parquet")
        ftn["team"] = ftn["team"].map(norm_team)
        tw = tw.merge(
            ftn[["season", "week", "team", "ftn_def_blitz", "ftn_off_screen", "ftn_off_drop"]],
            on=["season", "week", "team"],
            how="left",
        )
    else:
        tw["ftn_def_blitz"] = np.nan
        tw["ftn_off_screen"] = np.nan
        tw["ftn_off_drop"] = np.nan

    if (deep / "agg_participation_def_cov_2016_2025.parquet").exists():
        part = pd.read_parquet(deep / "agg_participation_def_cov_2016_2025.parquet").rename(
            columns={"def_team": "team"}
        )
        part["team"] = part["team"].map(norm_team)
        tw = tw.merge(part, on=["season", "week", "team"], how="left")
    else:
        tw["part_pressure_rate"] = np.nan
        tw["part_man_cov_rate"] = np.nan

    tw["def_pressure_proxy"] = tw["part_pressure_rate"].fillna(
        (2.4 * tw["def_sack_rate"] + 1.45 * tw["def_qb_hit_rate"]).clip(0.20, 0.55)
    )
    tw["def_blitz_proxy"] = tw["ftn_def_blitz"].fillna(0.27)
    tw["off_pressure_allowed_proxy"] = (2.6 * tw["off_sack_rate_allowed"] + 0.20).clip(0.20, 0.55)

    tw = tw.sort_values(["team", "season", "week"]).reset_index(drop=True)
    tw_lookup: Dict[Tuple[str, int, int], Dict[str, float]] = {}
    for row in tw.itertuples(index=False):
        tw_lookup[(str(row.team), int(row.season), int(row.week))] = {
            "off_ed_pass_epa": float(row.off_ed_pass_epa),
            "off_3rd_sr": float(row.off_3rd_success_rate),
            "off_proe": float(row.off_neutral_proe),
            "off_press_allowed": float(row.off_pressure_allowed_proxy),
            "def_press_gen": float(row.def_pressure_proxy),
            "def_blitz": float(row.def_blitz_proxy),
            "def_rush_sr": float(row.def_ed_success_allowed),
            "def_explosive": float(row.def_explosive_allowed),
            "def_ed_pass_epa": float(row.def_ed_pass_epa_allowed),
        }

    # Sequential strictly causal game-by-game state tracker (chronological by season, week)
    p = panel.sort_values(["season", "week", "game_id"]).copy()
    state: Dict[str, Dict[str, Any]] = {}

    def _get_team(tm: str, szn: int) -> Dict[str, Any]:
        st = state.get(tm)
        if st is None:
            st = {
                "season": szn,
                "ed_pass_epa": 0.02,
                "third_sr": 0.39,
                "proe": 0.0,
                "off_press_allowed": 0.34,
                "def_press_gen": 0.35,
                "def_blitz_hist": [],
                "def_press_hist": [],
                "def_rush_sr_hist": [],
                "def_explosive": 0.10,
                "wins_szn": 0.0,
                "gp_szn": 0,
                "dtw_sum_szn": 0.0,
                "opp_elo_szn": [],
                "vs_winning_w": 0.0,
                "vs_winning_g": 0,
                "elo_proxy": 0.0,
            }
            state[tm] = st
        elif st["season"] != szn:
            # Offseason decay (strictly causal reset of single-season standings/luck counters)
            st["season"] = szn
            st["ed_pass_epa"] *= 0.55
            st["third_sr"] = 0.39 + 0.50 * (st["third_sr"] - 0.39)
            st["proe"] *= 0.55
            st["off_press_allowed"] = 0.34 + 0.55 * (st["off_press_allowed"] - 0.34)
            st["def_press_gen"] = 0.35 + 0.55 * (st["def_press_gen"] - 0.35)
            st["def_blitz_hist"] = st["def_blitz_hist"][-4:]
            st["def_press_hist"] = st["def_press_hist"][-4:]
            st["def_rush_sr_hist"] = st["def_rush_sr_hist"][-4:]
            st["wins_szn"] = 0.0
            st["gp_szn"] = 0
            st["dtw_sum_szn"] = 0.0
            st["opp_elo_szn"] = []
            st["vs_winning_w"] = 0.0
            st["vs_winning_g"] = 0
            st["elo_proxy"] *= 0.65
        return st

    cols_out: Dict[str, List[float]] = {
        "v26_portability_diff": [],
        "v26_pressure_sens_matchup_diff": [],
        "v26_blitz_sub_intervention_diff": [],
        "v26_nickel_mof_matchup_diff": [],
        "v26_dtw_luck_fade_diff": [],
        "v26_drive_subsidy_late_down_diff": [],
    }

    # Group by (season, week) so NO game in the same week leaks into another game that week!
    idx_order: List[int] = []
    for (szn, wk), grp in p.groupby(["season", "week"], sort=False):
        post_updates: List[Tuple[str, str, float, Dict[str, float], Dict[str, float]]] = []
        for idx, row in grp.iterrows():
            idx_order.append(idx)
            h = norm_team(str(row["home_team"]))
            a = norm_team(str(row["away_team"]))
            sh = _get_team(h, int(szn))
            sa = _get_team(a, int(szn))

            # 1. BK-153 Portability differential
            ph = 1.85 * (sh["third_sr"] - 0.39) + 0.45 * sh["ed_pass_epa"] + 0.20 * sh["proe"]
            pa = 1.85 * (sa["third_sr"] - 0.39) + 0.45 * sa["ed_pass_epa"] + 0.20 * sa["proe"]
            cols_out["v26_portability_diff"].append(float(ph - pa))

            # 2. BK-154 Two-sided pressure x QB sensitivity interaction
            h_qbr_sack = float(row.get("qbr_sack_diff", 0.0))
            h_press = bk154_two_sided_pressure_and_qb_sensitivity_interaction(
                qb_clean_epa=0.18 + 0.5 * sh["ed_pass_epa"],
                qb_pressured_epa=-0.28 + 0.4 * h_qbr_sack,
                off_pressure_allowed_rate=sh["off_press_allowed"],
                opp_def_pressure_gen_rate=sa["def_press_gen"],
            )
            a_press = bk154_two_sided_pressure_and_qb_sensitivity_interaction(
                qb_clean_epa=0.18 + 0.5 * sa["ed_pass_epa"],
                qb_pressured_epa=-0.28 - 0.4 * h_qbr_sack,
                off_pressure_allowed_rate=sa["off_press_allowed"],
                opp_def_pressure_gen_rate=sh["def_press_gen"],
            )
            cols_out["v26_pressure_sens_matchup_diff"].append(
                float(h_press["net_pressure_matchup_epa_delta"] - a_press["net_pressure_matchup_epa_delta"])
            )

            # 3. BK-155 Defensive blitz-substitution structural break
            def _interv(st_d: Dict[str, Any]) -> float:
                bh, prh, rsh = st_d["def_blitz_hist"], st_d["def_press_hist"], st_d["def_rush_sr_hist"]
                if len(bh) < 6:
                    return 0.0
                res = bk155_defensive_blitz_substitution_intervention(
                    pre_blitz_rate=float(np.mean(bh[:-3])),
                    post_blitz_rate=float(np.mean(bh[-3:])),
                    pre_non_blitz_pressure=float(np.mean(prh[:-3])),
                    post_non_blitz_pressure=float(np.mean(prh[-3:])),
                    pre_rush_sr_allowed=float(np.mean(rsh[:-3])),
                    post_rush_sr_allowed=float(np.mean(rsh[-3:])),
                    has_verified_dl_acquisition=False,
                    post_sample_games=3,
                )
                return float(res["def_rating_upgrade_pts"])

            cols_out["v26_blitz_sub_intervention_diff"].append(float(_interv(sh) - _interv(sa)))

            # 4. BK-156 Nickel/Two-Way Run Defense + MOF edge
            h_def_stout = bk156_nickel_stoutness_and_two_high_mof_matchup(
                def_nickel_rate=0.62,
                def_ybc_allowed=1.35 + 1.5 * (float(np.mean(sh["def_rush_sr_hist"][-4:])) - 0.40 if sh["def_rush_sr_hist"] else 0.0),
                def_rush_sr_allowed=float(np.mean(sh["def_rush_sr_hist"][-4:])) if sh["def_rush_sr_hist"] else 0.40,
                def_rush_explosive_allowed=sh["def_explosive"],
                def_two_high_shell_rate=0.42,
                opp_qb_mof_attempt_rate=0.22,
                opp_qb_mof_epa=0.16 + 0.6 * sa["ed_pass_epa"],
            )
            a_def_stout = bk156_nickel_stoutness_and_two_high_mof_matchup(
                def_nickel_rate=0.62,
                def_ybc_allowed=1.35 + 1.5 * (float(np.mean(sa["def_rush_sr_hist"][-4:])) - 0.40 if sa["def_rush_sr_hist"] else 0.0),
                def_rush_sr_allowed=float(np.mean(sa["def_rush_sr_hist"][-4:])) if sa["def_rush_sr_hist"] else 0.40,
                def_rush_explosive_allowed=sa["def_explosive"],
                def_two_high_shell_rate=0.42,
                opp_qb_mof_attempt_rate=0.22,
                opp_qb_mof_epa=0.16 + 0.6 * sh["ed_pass_epa"],
            )
            cols_out["v26_nickel_mof_matchup_diff"].append(
                float(h_def_stout["net_def_scheme_pts"] - a_def_stout["net_def_scheme_pts"])
            )

            # 5. BK-157 Deserve-to-Win Net Lucky Wins x Faced SOS
            h_luck = bk157_dtw_net_lucky_wins_and_schedule_turn(
                actual_wins_prior=sh["wins_szn"],
                sum_dtw_probs_prior=sh["dtw_sum_szn"],
                sos_faced_prior=float(np.mean(sh["opp_elo_szn"])) if sh["opp_elo_szn"] else 0.0,
                sos_ahead_rem=sa["elo_proxy"],
                win_pct_vs_winning_teams=(sh["vs_winning_w"] / sh["vs_winning_g"]) if sh["vs_winning_g"] > 0 else 0.50,
                games_played=sh["gp_szn"],
            )
            a_luck = bk157_dtw_net_lucky_wins_and_schedule_turn(
                actual_wins_prior=sa["wins_szn"],
                sum_dtw_probs_prior=sa["dtw_sum_szn"],
                sos_faced_prior=float(np.mean(sa["opp_elo_szn"])) if sa["opp_elo_szn"] else 0.0,
                sos_ahead_rem=sh["elo_proxy"],
                win_pct_vs_winning_teams=(sa["vs_winning_w"] / sa["vs_winning_g"]) if sa["vs_winning_g"] > 0 else 0.50,
                games_played=sa["gp_szn"],
            )
            cols_out["v26_dtw_luck_fade_diff"].append(
                float(h_luck["regression_margin_adj_pts"] - a_luck["regression_margin_adj_pts"])
            )

            # 6. BK-158 Drive-start turnover subsidy & late-down chain sustainability
            to_fade = float(row.get("to_luck_fade_diff", 0.0))
            chain_diff = 2.5 * (sh["third_sr"] - sa["third_sr"]) + 0.35 * to_fade
            cols_out["v26_drive_subsidy_late_down_diff"].append(float(chain_diff))

            rm = row.get("realized_home_margin", np.nan)
            if pd.notna(rm):
                post_updates.append(
                    (
                        h,
                        a,
                        float(rm),
                        tw_lookup.get((h, int(szn), int(wk)), {}),
                        tw_lookup.get((a, int(szn), int(wk)), {}),
                    )
                )

        # Apply post-week updates strictly AFTER all games in `(season, week)` are scored
        for h, a, rm, mh, ma in post_updates:
            sh = _get_team(h, int(szn))
            sa = _get_team(a, int(szn))
            h_win = 1.0 if rm > 0 else (0.0 if rm < 0 else 0.5)
            a_win = 1.0 - h_win

            # Deserve-to-win probability from underlying play-level EPA + damped margin (strips 1-score coinflip luck)
            h_ed = mh.get("off_ed_pass_epa", sh["ed_pass_epa"]) - ma.get("off_ed_pass_epa", sa["ed_pass_epa"])
            dtw_logit = 0.085 * np.clip(rm, -21.0, 21.0) + 2.4 * h_ed
            p_dtw_h = float(1.0 / (1.0 + math.exp(-np.clip(dtw_logit, -8.0, 8.0))))

            h_opp_winning = sa["gp_szn"] >= 3 and (sa["wins_szn"] / max(sa["gp_szn"], 1)) > 0.50
            a_opp_winning = sh["gp_szn"] >= 3 and (sh["wins_szn"] / max(sh["gp_szn"], 1)) > 0.50
            prev_h_elo, prev_a_elo = sh["elo_proxy"], sa["elo_proxy"]

            sh["wins_szn"] += h_win
            sh["gp_szn"] += 1
            sh["dtw_sum_szn"] += p_dtw_h
            sh["opp_elo_szn"].append(prev_a_elo)
            if h_opp_winning:
                sh["vs_winning_g"] += 1
                sh["vs_winning_w"] += h_win

            sa["wins_szn"] += a_win
            sa["gp_szn"] += 1
            sa["dtw_sum_szn"] += 1.0 - p_dtw_h
            sa["opp_elo_szn"].append(prev_h_elo)
            if a_opp_winning:
                sa["vs_winning_g"] += 1
                sa["vs_winning_w"] += a_win

            sh["elo_proxy"] = 0.86 * sh["elo_proxy"] + 0.14 * np.clip(rm, -24.0, 24.0)
            sa["elo_proxy"] = 0.86 * sa["elo_proxy"] - 0.14 * np.clip(rm, -24.0, 24.0)

            for st_tm, m_tm in ((sh, mh), (sa, ma)):
                if m_tm:
                    st_tm["ed_pass_epa"] = 0.78 * st_tm["ed_pass_epa"] + 0.22 * m_tm["off_ed_pass_epa"]
                    st_tm["third_sr"] = 0.78 * st_tm["third_sr"] + 0.22 * m_tm["off_3rd_sr"]
                    st_tm["proe"] = 0.78 * st_tm["proe"] + 0.22 * m_tm["off_proe"]
                    st_tm["off_press_allowed"] = 0.78 * st_tm["off_press_allowed"] + 0.22 * m_tm["off_press_allowed"]
                    st_tm["def_press_gen"] = 0.78 * st_tm["def_press_gen"] + 0.22 * m_tm["def_press_gen"]
                    st_tm["def_explosive"] = 0.78 * st_tm["def_explosive"] + 0.22 * m_tm["def_explosive"]
                    st_tm["def_blitz_hist"].append(m_tm["def_blitz"])
                    non_blitz_p = m_tm["def_press_gen"] - 0.22 * max(0.0, m_tm["def_blitz"] - 0.25)
                    st_tm["def_press_hist"].append(non_blitz_p)
                    st_tm["def_rush_sr_hist"].append(m_tm["def_rush_sr"])

    feat_df = pd.DataFrame(cols_out, index=idx_order)
    for c in cols_out:
        panel[c] = feat_df[c]
    return panel


import tempfile

PHASE62_PANEL_PQ = Path(tempfile.gettempdir()) / "gse_phase62_v26_enriched_panel.parquet"


def run_phase62_v26_retraining(force_retrain: bool = False, rebuild_panel: bool = False) -> Dict[str, Any]:
    if not force_retrain and PHASE62_JSON.exists() and PHASE62_OOS_PQ.exists():
        return json.loads(PHASE62_JSON.read_text(encoding="utf-8"))

    if not rebuild_panel and PHASE62_PANEL_PQ.exists():
        panel = pd.read_parquet(PHASE62_PANEL_PQ)
    else:
        panel = build_v22_physics_biomech_panel()
        panel = _build_bitemporal_team_motif_states(panel)
        panel.to_parquet(PHASE62_PANEL_PQ, index=False)

    base_cols = [
        "dyn_hfa", "elo_diff", "ts_diff", "pyth_diff", "kalman_margin", "mom_diff",
        "lap_diff", "r_eff", "mackay_mod_ts",
        "net_epa_diff", "pass_epa_matchup_diff", "rush_epa_matchup_diff",
        "pts_off_def_diff", "to_luck_fade_diff",
        "qb_id_epa_diff", "qb_id_pass_diff", "qb_id_sack_diff", "qb_backup_shock_v4",
        "qbr_epa_diff", "qbr_pass_diff", "qbr_rush_diff", "qbr_sack_diff", "qbr_z_diff",
        "ngs_cpoe_diff", "ngs_ryoe_diff", "coach_diff", "rest_diff",
        "ftn_pa_deconv_diff", "ftn_motion_deconv_diff",
        "rk4_range_delta", "circadian_home_adv", "cox_trench_surv_diff", "shell_disguise_ent_diff",
    ]
    orth_cols = [
        "orth_roster_qb_synergy",
        "orth_epa_x_qb",
        "orth_kalman_snr",
        "turf_torque_flag",
        "v26_portability_diff",
        "v26_pressure_sens_matchup_diff",
        "v26_blitz_sub_intervention_diff",
        "v26_nickel_mof_matchup_diff",
        "v26_dtw_luck_fade_diff",
        "v26_drive_subsidy_late_down_diff",
    ]
    bk98_fail_closed_market_contamination_guard({c: 0.0 for c in base_cols + orth_cols})

    valid = panel.dropna(subset=["y_ml_bin", "realized_home_margin"]).copy()
    valid = valid[valid["y_ml_bin"] != 0.5].copy()
    valid["y_int"] = (valid["y_ml_bin"] > 0.5).astype(int)

    recs_v26: List[Dict[str, Any]] = []
    w12_cards: List[Dict[str, Any]] = []
    cum_losses: List[List[float]] = []

    for vs in range(2016, 2027):
        tr = valid[valid["season"] <= vs - 2]
        cal = valid[valid["season"] == vs - 1]
        tr_full = valid[valid["season"] < vs]
        te = valid[valid["season"] == vs]
        if len(tr) < 400 or len(cal) < 100 or len(te) == 0:
            continue

        def _prep(df_a: pd.DataFrame, df_b: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
            ia, sa = SimpleImputer(strategy="median"), StandardScaler()
            Xa = sa.fit_transform(ia.fit_transform(df_a[base_cols].astype(float).values))
            Xb = sa.transform(ia.transform(df_b[base_cols].astype(float).values))
            oa, ob = [], []
            for oc in orth_cols:
                va = df_a[oc].fillna(0.0).astype(float).values
                vb = df_b[oc].fillna(0.0).astype(float).values
                n_supp = int(np.count_nonzero(np.abs(va) > 1e-6))
                if oc.startswith("v26_") and n_supp < 400:
                    oa.append(np.zeros_like(va))
                    ob.append(np.zeros_like(vb))
                    continue
                r1, r2 = bk99_rd_agent_gram_schmidt_orthogonalize(Xa, va, Xb, vb)
                if oc.startswith("v26_"):
                    eb_w = float(n_supp) / (float(n_supp) + 1200.0)
                    r1 = np.clip(r1, -3.5, 3.5) * eb_w
                    r2 = np.clip(r2, -3.5, 3.5) * eb_w
                oa.append(r1)
                ob.append(r2)
            return np.column_stack([Xa] + oa), np.column_stack([Xb] + ob)

        X_tr, X_cal = _prep(tr, cal)
        y_tr, y_tr_m = tr["y_int"].values, tr["realized_home_margin"].astype(float).values
        y_cal, y_cal_m = cal["y_int"].values, cal["realized_home_margin"].astype(float).values
        l2_c = 285.0 * math.sqrt(1200.0 / len(tr))
        c_c = 1.0 / max(1.0, l2_c)

        f1 = LogisticRegression(C=c_c, max_iter=400).fit(X_tr, y_tr)
        f2 = LogisticRegression(
            penalty="elasticnet", solver="saga", l1_ratio=0.25, C=c_c * 1.15, max_iter=400, random_state=42
        ).fit(X_tr, y_tr)
        f3 = HuberRegressor(alpha=l2_c * 1.25, max_iter=400).fit(X_tr, y_tr_m)
        gb_c = bk124_exact_45tree_depth2_gbdt_serializer(X_tr, y_tr, X_cal)
        f5 = CatBoostClassifier(
            iterations=200, learning_rate=0.025, depth=3, l2_leaf_reg=18.0, random_seed=42, verbose=0
        ).fit(X_tr, y_tr)
        f6 = MLPClassifier(
            hidden_layer_sizes=(24, 12), alpha=4.5, max_iter=160, early_stopping=True, random_state=42
        ).fit(X_tr, y_tr)

        mu_cal = f3.predict(X_cal)
        sig_cal = float(np.clip(np.std(y_cal_m - mu_cal, ddof=1), 10.5, 16.0))
        pc1, pc2, pc4, pc5, pc6 = (
            f1.predict_proba(X_cal)[:, 1],
            f2.predict_proba(X_cal)[:, 1],
            gb_c["json_probs"],
            f5.predict_proba(X_cal)[:, 1],
            f6.predict_proba(X_cal)[:, 1],
        )
        rc_eff = cal["r_eff"].astype(float).values
        pc3 = np.array([
            browseconf_epistemic_score_pmf(
                float(mu_cal[j]),
                sigma_alea=sig_cal,
                epistemic_sd=float(
                    np.std([pc1[j], pc2[j], pc4[j], pc5[j], pc6[j]]) * 26.0 + max(0.0, rc_eff[j] - 0.13) * 12.0
                ),
            )[0]
            for j in range(len(cal))
        ])
        cum_losses.append([float(np.mean((arr - y_cal) ** 2)) for arr in (pc1, pc2, pc3, pc4, pc5, pc6)])
        w_kl = acme_kl_grpo_loo_weights(
            np.mean(np.asarray(cum_losses, dtype=float), axis=0).tolist(),
            prior_pi=(0.33, 0.29, 0.14, 0.08, 0.10, 0.06),
            tau_kl=0.0020,
        )
        pl_cal = np.array([
            sum(float(w_kl[k]) * logit(float(arr[j])) for k, arr in enumerate((pc1, pc2, pc3, pc4, pc5, pc6)))
            for j in range(len(cal))
        ])
        guo_t, guo_b = _fit_guo_temperature(pl_cal, y_cal)

        X_tf, X_te = _prep(tr_full, te)
        y_tf, y_tf_m = tr_full["y_int"].values, tr_full["realized_home_margin"].astype(float).values
        l2_f = 285.0 * math.sqrt(1200.0 / len(tr_full))
        c_f = 1.0 / max(1.0, l2_f)

        m1 = LogisticRegression(C=c_f, max_iter=400).fit(X_tf, y_tf)
        m2 = LogisticRegression(
            penalty="elasticnet", solver="saga", l1_ratio=0.25, C=c_f * 1.15, max_iter=400, random_state=42
        ).fit(X_tf, y_tf)
        m3 = HuberRegressor(alpha=l2_f * 1.25, max_iter=400).fit(X_tf, y_tf_m)
        gb_f = bk124_exact_45tree_depth2_gbdt_serializer(X_tf, y_tf, X_te)
        m5 = CatBoostClassifier(
            iterations=200, learning_rate=0.025, depth=3, l2_leaf_reg=18.0, random_seed=42, verbose=0
        ).fit(X_tf, y_tf)
        m6 = MLPClassifier(
            hidden_layer_sizes=(24, 12), alpha=4.5, max_iter=160, early_stopping=True, random_state=42
        ).fit(X_tf, y_tf)

        mu_te = m3.predict(X_te)
        pt1, pt2, pt4, pt5, pt6 = (
            m1.predict_proba(X_te)[:, 1],
            m2.predict_proba(X_te)[:, 1],
            gb_f["json_probs"],
            m5.predict_proba(X_te)[:, 1],
            m6.predict_proba(X_te)[:, 1],
        )
        re_te = te["r_eff"].astype(float).values
        for j, (_, row) in enumerate(te.iterrows()):
            pt3_j, _ = browseconf_epistemic_score_pmf(
                float(mu_te[j]),
                sigma_alea=sig_cal,
                epistemic_sd=float(
                    np.std([pt1[j], pt2[j], pt4[j], pt5[j], pt6[j]]) * 26.0 + max(0.0, re_te[j] - 0.13) * 12.0
                ),
            )
            arrs = (pt1[j], pt2[j], pt3_j, pt4[j], pt5[j], pt6[j])
            pl_j = sum(float(w_kl[k]) * logit(float(arrs[k])) for k in range(6))
            p_raw = float(1.0 / (1.0 + math.exp(-np.clip(pl_j / guo_t + guo_b, -20.0, 20.0))))
            p_v26, bf_ok = check_boole_frechet_coherence(p_raw, float(mu_te[j]), float(pt3_j))
            recs_v26.append({
                "game_id": str(row["game_id"]),
                "season": int(row["season"]),
                "week": int(row["week"]),
                "away_team": str(row["away_team"]),
                "home_team": str(row["home_team"]),
                "is_dome": int(row["is_dome"]),
                "p_v26": float(p_v26),
                "margin_pred": float(mu_te[j]),
                "realized_margin": float(row["realized_home_margin"]),
                "y": int(row["y_int"]),
                "bf_ok": bool(bf_ok),
            })

        if vs == 2026:
            w12_df = panel[(panel["season"] == 2026) & (panel["week"] == 12)].copy()
            if len(w12_df) > 0:
                _, X_w12 = _prep(tr_full, w12_df)
                mu_w12 = m3.predict(X_w12)
                gb_w12 = bk124_exact_45tree_depth2_gbdt_serializer(X_tf, y_tf, X_w12)["json_probs"]
                pw1, pw2, pw4, pw5, pw6 = (
                    m1.predict_proba(X_w12)[:, 1],
                    m2.predict_proba(X_w12)[:, 1],
                    gb_w12,
                    m5.predict_proba(X_w12)[:, 1],
                    m6.predict_proba(X_w12)[:, 1],
                )
                re_w12 = w12_df["r_eff"].astype(float).values
                for j, (_, row) in enumerate(w12_df.iterrows()):
                    pw3_j, _ = browseconf_epistemic_score_pmf(
                        float(mu_w12[j]),
                        sigma_alea=sig_cal,
                        epistemic_sd=float(
                            np.std([pw1[j], pw2[j], pw4[j], pw5[j], pw6[j]]) * 26.0
                            + max(0.0, re_w12[j] - 0.13) * 12.0
                        ),
                    )
                    arrs = (pw1[j], pw2[j], pw3_j, pw4[j], pw5[j], pw6[j])
                    pl_j = sum(float(w_kl[k]) * logit(float(arrs[k])) for k in range(6))
                    p_raw = float(1.0 / (1.0 + math.exp(-np.clip(pl_j / guo_t + guo_b, -20.0, 20.0))))
                    p_v26, _ = check_boole_frechet_coherence(p_raw, float(mu_w12[j]), float(pw3_j))
                    w12_cards.append({
                        "game_id": str(row["game_id"]),
                        "away_team": str(row["away_team"]),
                        "home_team": str(row["home_team"]),
                        "p_home_v26": round(float(p_v26), 6),
                        "margin_v26": round(float(mu_w12[j]), 3),
                        "dtw_luck_fade_diff": round(float(row["v26_dtw_luck_fade_diff"]), 4),
                        "pressure_sens_matchup_diff": round(float(row["v26_pressure_sens_matchup_diff"]), 4),
                    })

    oos_df = pd.DataFrame(recs_v26)
    PHASE62_OOS_PQ.parent.mkdir(parents=True, exist_ok=True)
    oos_df.drop(columns=["bf_ok"]).to_parquet(PHASE62_OOS_PQ, index=False)

    y_arr = oos_df["y"].to_numpy(dtype=float)
    p_arr = oos_df["p_v26"].to_numpy(dtype=float)
    brier = float(np.mean((p_arr - y_arr) ** 2))
    acc = float(np.mean((p_arr >= 0.5) == (y_arr >= 0.5)))
    cal_audit = bk100_probast_cox_calibration_and_dm_audit(y_arr, p_arr)
    murphy = _murphy_brier_decomposition(p_arr, y_arr, n_bins=10)

    summary = {
        "generation": "V26",
        "phase": 62,
        "kernels": ["BK-153", "BK-154", "BK-155", "BK-156", "BK-157", "BK-158"],
        "n_oos_games": int(len(oos_df)),
        "oos_brier_v26": round(brier, 6),
        "oos_win_acc_v26": round(acc, 6),
        "probast_cal_slope": round(float(cal_audit["probast_cal_slope"]), 6),
        "ece_10bin": round(float(cal_audit["ece"]), 6),
        "murphy_reliability": round(float(murphy["reliability"]), 6),
        "boole_frechet_pass_rate": round(float(oos_df["bf_ok"].mean()), 6),
        "week12_2026_v26": w12_cards,
    }
    PHASE62_JSON.write_text(json.dumps(summary, indent=2) + "\n", encoding="ascii")
    return summary


if __name__ == "__main__":
    res = run_phase62_v26_retraining(force_retrain=True)
    print(json.dumps({k: v for k, v in res.items() if k != "week12_2026_v26"}, indent=2))
