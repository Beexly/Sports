"""
Unified 5-Layer Dynamic Stack Orchestrator for GSE.

Connects all 5 layers so baseline book math, 639-kernel / situational context,
Coach-Mind PBP trajectories, Permanent Lessons Rules 77-86, and the Stage-5
Conjunction Gate operate hand-in-hand on every decision:

  Layer 1 — Book Baseline & Microstructure (`build_layer1_book_baseline`):
      Exact Shin (1992) two-way de-vig, intra-book ML-vs-spread implied-handicap
      skew (`sigma = max(6.0, 13.4 + (total - 37.0) * 0.155)`), optional floored
      `SteamAlert`, and optional `CountingPropContext` NB2/Poisson prior.
  Layer 2 — Situational & Cognitive Reasoning Overlay (`compute_layer2_situational_overlay`):
      Anchors strictly on Layer-1 `logit(p_market_fair)` and applies the bounded
      Stage-2 shrinkage delta-logit cap (`|delta_logit| <= 0.35`).
  Layer 3 — Coach-Mind PBP Trajectory Coherence & Uncertainty (`fuse_coach_mind_and_situational`):
      Fuses Layer-2 posterior with Coach-Mind simulation outputs and expands the
      uncertainty buffer automatically when Layer-2, Coach-Mind, or sharp ML/steam
      origin signals conflict (`cross_layer_ci_penalty`).
  Layer 4 — Executable Permanent Lessons Firewall (`evaluate_permanent_lessons_firewall`):
      Enforces Rules 77, 78, 79, 80, 81, 84, 87, 88, 89, and 90 programmatically (never advisory).
  Layer 5 — Stage-5 Sniper Conjunction Gate & Kelly Sizing (`evaluate_unified_stack_play`):
      Evaluates through `scripts.ops.gse_sniper_card.evaluate_sniper_candidate`,
      applies fractional Kelly (0.25x, max 5%, 0.0 on PASS), formats `XX/100`
      confidence, and emits a complete audit receipt.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

from intelligence.calibration.oof_logit_temp_calibration import LogitTempCalibrator
from intelligence.markets.market_fusion_v2 import offset_logit_fuse
from intelligence.markets.nb2_prop_pricing_and_steam_detector import (
    CountingPropContext,
    CountingPropPricer,
    SteamAlert,
    american_to_decimal,
    fractional_kelly,
    shin_devig,
)
from intelligence.markets.prop_calibration_v2 import (
    KalshiBinaryCalibrator,
    SportsbookTwoWayPropCalibrator,
)
from intelligence.markets.score_dist_v2 import murphy_brier_decomposition
from scripts.ops.gse_sniper_card import SniperCandidate, evaluate_sniper_candidate


def _logit(p: float) -> float:
    c = min(0.999, max(0.001, float(p)))
    return math.log(c / (1.0 - c))


def _sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


def _sigma_for_total(total: float) -> float:
    return max(6.0, 13.4 + (float(total) - 37.0) * 0.155)


def _erfinv(y: float) -> float:
    if y <= -1.0:
        return -6.0
    if y >= 1.0:
        return 6.0
    a = 0.147
    ln = math.log(1.0 - y * y)
    t = 2.0 / (math.pi * a) + ln / 2.0
    x = math.copysign(math.sqrt(max(0.0, math.sqrt(max(0.0, t * t - ln / a)) - t)), y)
    for _ in range(2):
        x = x - (math.erf(x) - y) * math.sqrt(math.pi) / 2.0 * math.exp(x * x)
    return x


def spread_implied_by_win_prob(p_home_win: float, market_total: float) -> float:
    """Convert Shin de-vigged home ML probability into implied home handicap (- = home favored)."""
    s = _sigma_for_total(market_total)
    p_c = min(0.99, max(0.01, float(p_home_win)))
    # margin ~ N(-home_spread, s) -> P(margin > 0) = p_home => home_spread = -s * Phi^-1(p_home)
    z_home = math.sqrt(2.0) * _erfinv(2.0 * p_c - 1.0)
    return round(-s * z_home * 2.0) / 2.0


def build_layer1_book_baseline(
    *,
    side_american: float = -110.0,
    opp_american: float = -110.0,
    posted_home_spread: Optional[float] = None,
    market_total: float = 44.0,
    ml_home_american: Optional[float] = None,
    ml_away_american: Optional[float] = None,
    candidate_side: Optional[str] = None,  # "HOME" | "AWAY" | "OVER" | "UNDER"
    steam_alert: Optional[SteamAlert] = None,
    counting_ctx: Optional[CountingPropContext] = None,
    prop_line: Optional[float] = None,
    action_network_split: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Build Layer-1 baseline: Shin fair probability, ML-vs-spread gap, steam & NB2 prior."""
    dec_a = american_to_decimal(side_american)
    dec_b = american_to_decimal(opp_american)
    shin = shin_devig(dec_a, dec_b)

    ml_gap_pts = 0.0
    ml_implied_home_spread: Optional[float] = None
    ml_spread_skew_flag = False
    ml_origin_against_candidate = False
    p_ml_home_fair: Optional[float] = None

    if ml_home_american is not None and ml_away_american is not None:
        ml_shin = shin_devig(american_to_decimal(ml_home_american), american_to_decimal(ml_away_american))
        p_ml_home_fair = float(ml_shin["p_a"])
        ml_implied_home_spread = spread_implied_by_win_prob(p_ml_home_fair, market_total)
        if posted_home_spread is not None:
            # gap = ml_implied_home_spread - posted_home_spread (< 0 means ML thinks HOME is stronger than spread)
            ml_gap_pts = round(ml_implied_home_spread - float(posted_home_spread), 2)
            ml_spread_skew_flag = abs(ml_gap_pts) >= 2.5
            if ml_spread_skew_flag and candidate_side in ("HOME", "AWAY"):
                if candidate_side == "AWAY" and ml_gap_pts <= -2.5:
                    ml_origin_against_candidate = True
                elif candidate_side == "HOME" and ml_gap_pts >= 2.5:
                    ml_origin_against_candidate = True

    steam_against_candidate = False
    steam_meta: Optional[Dict[str, Any]] = None
    if steam_alert is not None:
        steam_meta = {
            "market": steam_alert.market,
            "side": steam_alert.side,
            "z_score": steam_alert.z_score,
            "vel_bps_per_s": steam_alert.vel_bps_per_s,
            "severity": steam_alert.severity,
        }
        if candidate_side in ("HOME", "AWAY", "OVER", "UNDER"):
            if steam_alert.side.upper() == candidate_side and steam_alert.z_score < 0:
                steam_against_candidate = True
            elif steam_alert.side.upper() != candidate_side and steam_alert.z_score > 0:
                steam_against_candidate = True

    nb2_prior: Optional[Dict[str, Any]] = None
    if counting_ctx is not None and prop_line is not None:
        pricer = CountingPropPricer()
        nb2_prior = pricer.price(
            counting_ctx,
            line=prop_line,
            over_american=side_american if candidate_side == "OVER" else opp_american,
            under_american=opp_american if candidate_side == "OVER" else side_american,
        )

    return {
        "shin_p_fair": round(float(shin["p_a"]), 4),
        "shin_p_opp_fair": round(float(shin["p_b"]), 4),
        "shin_z": round(float(shin["z"]), 5),
        "overround": round(float(shin["overround"]), 4),
        "posted_home_spread": posted_home_spread,
        "market_total": float(market_total),
        "ml_home_fair_prob": round(p_ml_home_fair, 4) if p_ml_home_fair is not None else None,
        "ml_implied_home_spread": ml_implied_home_spread,
        "ml_vs_spread_gap_pts": ml_gap_pts,
        "ml_spread_skew_flag": ml_spread_skew_flag,
        "ml_origin_against_candidate": ml_origin_against_candidate,
        "steam_alert": steam_meta,
        "steam_against_candidate": steam_against_candidate,
        "nb2_counting_prior": nb2_prior,
        "action_network_split": action_network_split,
    }


def compute_layer2_situational_overlay(
    *,
    p_market_fair: float,
    p_situational_raw: float,
    max_delta_logit: float = 0.35,
) -> Dict[str, Any]:
    """Apply Stage-2 bounded situational adjustment anchored on Layer-1 market fair logit."""
    logit_mkt = _logit(p_market_fair)
    logit_sit = _logit(p_situational_raw)
    raw_delta = logit_sit - logit_mkt
    cap = abs(float(max_delta_logit))
    bounded_delta = max(-cap, min(cap, raw_delta))
    p_situational_bounded = _sigmoid(logit_mkt + bounded_delta)
    return {
        "logit_market_fair": round(logit_mkt, 5),
        "raw_delta_logit": round(raw_delta, 5),
        "bounded_delta_logit": round(bounded_delta, 5),
        "capped": abs(raw_delta) > cap + 1e-9,
        "p_situational_bounded": round(p_situational_bounded, 4),
    }


def fuse_coach_mind_and_situational(
    *,
    p_situational: float,
    p_sit_low_90: float,
    p_sit_high_90: float,
    p_coach_sim: Optional[float] = None,
    p_coach_low_90: Optional[float] = None,
    p_coach_high_90: Optional[float] = None,
    ml_origin_against_candidate: bool = False,
    steam_against_candidate: bool = False,
    sit_weight: float = 0.55,
) -> Dict[str, Any]:
    """Fuse Layer-2 situational prior + Layer-3 Coach-Mind PBP trajectory and quantify disagreement penalty."""
    if p_coach_sim is None:
        p_fused = float(p_situational)
        lo_fused = float(p_sit_low_90)
        hi_fused = float(p_sit_high_90)
        coherence = "SITUATIONAL_ONLY"
        ci_penalty = 0.0
    else:
        w = min(0.85, max(0.15, float(sit_weight)))
        p_fused = w * float(p_situational) + (1.0 - w) * float(p_coach_sim)
        lo_c = float(p_coach_low_90) if p_coach_low_90 is not None else max(0.05, float(p_coach_sim) - 0.035)
        hi_c = float(p_coach_high_90) if p_coach_high_90 is not None else min(0.95, float(p_coach_sim) + 0.035)
        lo_fused = w * float(p_sit_low_90) + (1.0 - w) * lo_c
        hi_fused = w * float(p_sit_high_90) + (1.0 - w) * hi_c
        sit_dir = float(p_situational) - 0.50
        sim_dir = float(p_coach_sim) - 0.50
        if (sit_dir * sim_dir) < -1e-6 or abs(float(p_situational) - float(p_coach_sim)) >= 0.08:
            coherence = "CONFLICT_WIDENED_CI"
            ci_penalty = 0.5 * abs(float(p_situational) - float(p_coach_sim))
        else:
            coherence = "ALIGNED"
            ci_penalty = 0.0

    origin_conflict = bool(ml_origin_against_candidate or steam_against_candidate)
    if origin_conflict:
        coherence = f"{coherence}+MARKET_ORIGIN_CONFLICT"
        ci_penalty += 0.015

    return {
        "coherence_status": coherence,
        "p_mean": round(float(p_fused), 4),
        "p_low_90": round(float(min(p_fused, lo_fused)), 4),
        "p_high_90": round(float(max(p_fused, hi_fused)), 4),
        "cross_layer_ci_penalty": round(float(ci_penalty), 4),
        "origin_conflict": origin_conflict,
    }


def evaluate_permanent_lessons_firewall(
    *,
    market: str,
    lean: str,
    american_odds: float,
    environment: str = "outdoor",
    closing_total: float = 44.0,
    is_revenge_game: bool = False,
    snap_velocity: float = 0.0,
    calibrated_q50: Optional[float] = None,
    prop_line: Optional[float] = None,
    coach_first_p50: Optional[float] = None,
    stale_opp_dvp_tough_under: bool = False,
    is_alt_total_under_parlay_anchor: bool = False,
    is_static_normal_yardage_rd_only: bool = False,
    ml_spread_skew_flag: bool = False,
    low_floor_right_tail_under_trap: bool = False,
    sgp_script_or_tax_veto: bool = False,
    env_base_rate: Optional[float] = None,
    p_situational_raw: Optional[float] = None,
    min_matchup_feature_lift: float = 0.015,
    inactives_age_minutes: Optional[float] = None,
    enforce_t90_freshness: bool = False,
    steam_untradable_after_fees: bool = False,
    wind_mph: float = 0.0,
    precipitation_active: bool = False,
    home_rush_script_lean: bool = False,
    ml_origin_against_candidate: bool = False,
    ol_starters_out: int = 0,
    settlement_series_risk_veto: bool = False,
    misleading_stat_violation: bool = False,
    decoy_or_qb3_trap_veto: bool = False,
    referee_or_rule_divergence_flag: bool = False,
    prop_edge_inside_sharp_hold_veto: bool = False,
    raw_implied_or_blended_sport_violation: bool = False,
    dfs_portfolio_overlap_violation: bool = False,
    single_book_unshopped_nhl_nba_veto: bool = False,
) -> Dict[str, Any]:
    """Executable Permanent Lessons Firewall enforcing Rules 77-91 and Rule 103 programmatically."""
    vetoes: List[str] = []
    warnings: List[str] = []
    mkt_u = str(market or "").strip().upper()
    lean_u = str(lean or "").strip().upper()
    env_l = str(environment or "outdoor").strip().lower()

    # Rule 77: Former-team / former-coordinator revenge + positive snap velocity Under veto
    if (
        is_revenge_game
        and lean_u == "UNDER"
        and (
            float(snap_velocity) > 0.0
            or (calibrated_q50 is not None and prop_line is not None and float(calibrated_q50) > float(prop_line))
        )
    ):
        vetoes.append("RULE_077_REVENGE_POSITIVE_SNAP_OR_Q50_UNDER")

    # Rule 78: Binary 0.5 INT props Under priced worse than -150 banned
    if ("INT" in mkt_u or "INTERCEPTION" in mkt_u) and lean_u == "UNDER" and float(american_odds) < -150.0:
        vetoes.append("RULE_078_BINARY_INT_UNDER_HEAVY_JUICE")

    # Rule 79: Recency run-execution override over lagging season opp_dvp
    if (
        stale_opp_dvp_tough_under
        and coach_first_p50 is not None
        and calibrated_q50 is not None
        and float(calibrated_q50) > 0.0
        and float(coach_first_p50) > 1.40 * float(calibrated_q50)
    ):
        warnings.append("RULE_079_RECENCY_OVERRIDE_OVER_STALE_DVP")

    # Rule 80: Ban indoor dome Alt Total Under parlay anchors when closing total >= 50.5
    if (
        env_l in ("indoor_dome", "dome", "closed")
        and is_alt_total_under_parlay_anchor
        and float(closing_total) >= 50.5
    ):
        vetoes.append("RULE_080_DOME_ALT_TOTAL_UNDER_ANCHOR_50_5")

    # Rule 81: Block uncalibrated static normal yardage formulas lacking holdout/Coach-Mind validation
    if is_static_normal_yardage_rd_only:
        vetoes.append("RULE_081_STATIC_YARDAGE_RD_ONLY_NEEDS_HOLDOUT")

    # Rule 84: Intra-book ML-vs-spread split warning (>= 2.5 pts)
    if ml_spread_skew_flag:
        warnings.append("RULE_084_INTRA_BOOK_ML_VS_SPREAD_SPLIT_FLAG")

    # Rule 87: Two-stage Hurdle Gamma/Lognormal right-tail low-floor Under trap
    if low_floor_right_tail_under_trap:
        vetoes.append("RULE_087_LOW_FLOOR_RIGHT_TAIL_UNDER_TRAP")

    # Rule 88: SGP script contradiction or excessive (>18%) sportsbook correlation tax
    if sgp_script_or_tax_veto:
        vetoes.append("RULE_088_SGP_SCRIPT_CONTRADICTION_OR_TAX_OVER_18PCT")

    # Rule 89: Venue/dome intercept cannot carry a play without genuine matchup feature lift
    if (
        env_base_rate is not None
        and p_situational_raw is not None
        and float(p_situational_raw) > 0.50
        and (float(p_situational_raw) - float(env_base_rate)) < float(min_matchup_feature_lift)
    ):
        vetoes.append("RULE_089_VENUE_INTERCEPT_WITHOUT_MATCHUP_EDGE")

    # Rule 90: Require live T-90 official inactive verification (<= 30m old) when gate is active
    if enforce_t90_freshness and (inactives_age_minutes is None or float(inactives_age_minutes) > 30.0):
        vetoes.append("RULE_090_T90_STALE_OR_MISSING_INACTIVE_CHECK")

    # Rule 91: Exchange steam warning when displacement does not clear venue fees
    if steam_untradable_after_fees:
        warnings.append("RULE_091_STEAM_UNTRADABLE_AFTER_VENUE_FEES")

    # Rule 103 (DEN@PIT 27-5 post-game autopsy): Outdoor wind >= 15 mph or rain favoring a home rush
    # script contradicts playing Game Total OVER on the same matchup.
    if (
        env_l not in ("indoor_dome", "dome", "closed")
        and mkt_u in ("TOTAL", "GAME_TOTAL", "OVER_UNDER")
        and lean_u == "OVER"
        and (float(wind_mph) >= 15.0 or bool(precipitation_active))
        and bool(home_rush_script_lean)
    ):
        vetoes.append("RULE_103_WEATHER_RUSH_SCRIPT_OVER_CONTRADICTION")

    # Rule 106 (ML-origin vs spread alignment): Veto spread candidates fighting moneyline favorite/origin
    if bool(ml_origin_against_candidate) and mkt_u in ("SPREAD", "ATS", "POINT_SPREAD"):
        vetoes.append("RULE_106_ML_ORIGIN_CONFLICT_ON_SPREAD_VETO")

    # Rule 108: Veto exchange positions tied to dead, paywalled, or unresolved multi-source settlement sources
    if bool(settlement_series_risk_veto):
        vetoes.append("RULE_108_SETTLEMENT_SOURCE_DEAD_PAYWALLED_OR_MULTISOURCE_VETO")

    # Rule 109: Veto passing/deep overs when >= 2 OL starters are Out/Doubtful (Theme 6C OL attrition cluster)
    if int(ol_starters_out) >= 2 and mkt_u in ("PASS_YDS", "PASS_TD", "PASS_COMP", "LONGEST_COMP", "QB_PASS_YDS", "REC_YDS") and lean_u == "OVER":
        vetoes.append("RULE_109_OL_ATTRITION_CLUSTER_PASS_OVER_VETO")

    # Rule 110: Reject plays built on unadjusted raw sacks / garbage-time stats / stale full-season DVP
    if bool(misleading_stat_violation):
        vetoes.append("RULE_110_MISLEADING_RAW_STAT_WITHOUT_NEUTRAL_LEVERAGE_FILTER_VETO")

    # Rule 111: Veto injured decoy receivers or emergency QB3 white-flag script spots
    if bool(decoy_or_qb3_trap_veto):
        vetoes.append("RULE_111_DECOY_PITCH_COUNT_AND_EMERGENCY_QB3_TRAP_VETO")

    # Rule 112: Flag extreme referee crew pace/penalty tilt or cross-book house-rule push/void divergence
    if bool(referee_or_rule_divergence_flag):
        warnings.append("RULE_112_REFEREE_CREW_AND_HOUSE_RULE_DIVERGENCE_WARNING")

    # Rule 113: Veto player prop edges sitting inside Pinnacle's 4.09% sharp two-way hold floor
    if bool(prop_edge_inside_sharp_hold_veto):
        vetoes.append("RULE_113_PINNACLE_PROP_HOLD_409_AND_MAX_RISK_STAKE_VETO")

    # Rule 114: Reject model edges scored against vigged implied probability or cross-sport blended calibration
    if bool(raw_implied_or_blended_sport_violation):
        vetoes.append("RULE_114_DEVIGGED_FAIR_ATTRIBUTION_AND_PERSPORT_CALIBRATION_VETO")

    # Rule 115: Reject tournament DFS portfolios violating max-overlap diversification cap
    if bool(dfs_portfolio_overlap_violation):
        vetoes.append("RULE_115_DFS_PORTFOLIO_MAX_OVERLAP_EXCEEDED_VETO")

    # Rule 116: Reject unshopped single-book NBA/NHL automated moneyline bets
    if bool(single_book_unshopped_nhl_nba_veto):
        vetoes.append("RULE_116_SINGLE_BOOK_UNSHOPPED_NHL_NBA_VETO")

    return {
        "vetoes": tuple(vetoes),
        "warnings": tuple(warnings),
        "blocked": len(vetoes) > 0,
    }


def evaluate_unified_stack_play(
    *,
    game_id: str,
    matchup: str,
    market: str,
    selection: str,
    candidate_side: str,
    side_american: float = -110.0,
    opp_american: float = -110.0,
    p_situational_raw: float = 0.55,
    p_sit_low_90: Optional[float] = None,
    p_sit_high_90: Optional[float] = None,
    p_coach_sim: Optional[float] = None,
    p_coach_low_90: Optional[float] = None,
    p_coach_high_90: Optional[float] = None,
    posted_home_spread: Optional[float] = None,
    market_total: float = 44.0,
    ml_home_american: Optional[float] = None,
    ml_away_american: Optional[float] = None,
    environment: str = "outdoor",
    roster_fresh_verified: bool = True,
    steam_alert: Optional[SteamAlert] = None,
    counting_ctx: Optional[CountingPropContext] = None,
    prop_line: Optional[float] = None,
    hurdle_prop_result: Optional[Dict[str, Any]] = None,
    sgp_copula_result: Optional[Dict[str, Any]] = None,
    env_base_rate: Optional[float] = None,
    inactives_age_minutes: Optional[float] = None,
    enforce_t90_freshness: bool = False,
    action_network_split: Optional[Dict[str, Any]] = None,
    is_revenge_game: bool = False,
    snap_velocity: float = 0.0,
    calibrated_q50: Optional[float] = None,
    coach_first_p50: Optional[float] = None,
    stale_opp_dvp_tough_under: bool = False,
    is_alt_total_under_parlay_anchor: bool = False,
    is_static_normal_yardage_rd_only: bool = False,
    max_claimed_edge: float = 0.12,
    min_low_ci_edge: float = 0.015,
    wind_mph: float = 0.0,
    precipitation_active: bool = False,
    home_rush_script_lean: bool = False,
    ol_starters_out: int = 0,
    settlement_series_risk_veto: bool = False,
    misleading_stat_violation: bool = False,
    decoy_or_qb3_trap_veto: bool = False,
    referee_or_rule_divergence_flag: bool = False,
    prop_edge_inside_sharp_hold_veto: bool = False,
    raw_implied_or_blended_sport_violation: bool = False,
    dfs_portfolio_overlap_violation: bool = False,
    single_book_unshopped_nhl_nba_veto: bool = False,
    prop_limit_usd: Optional[float] = None,
) -> Dict[str, Any]:
    """Execute Layers 1 -> 5 end-to-end and emit the auditable Stage-5 receipt."""
    layer1 = build_layer1_book_baseline(
        side_american=side_american,
        opp_american=opp_american,
        posted_home_spread=posted_home_spread,
        market_total=market_total,
        ml_home_american=ml_home_american,
        ml_away_american=ml_away_american,
        candidate_side=candidate_side,
        steam_alert=steam_alert,
        counting_ctx=counting_ctx,
        prop_line=prop_line,
        action_network_split=action_network_split,
    )
    if hurdle_prop_result is not None:
        layer1["hurdle_yardage_prior"] = hurdle_prop_result
    if sgp_copula_result is not None:
        layer1["sgp_copula_audit"] = sgp_copula_result

    layer2 = compute_layer2_situational_overlay(
        p_market_fair=layer1["shin_p_fair"],
        p_situational_raw=p_situational_raw,
    )

    p_sit_b = float(layer2["p_situational_bounded"])
    lo_sit = float(p_sit_low_90) if p_sit_low_90 is not None else max(0.05, p_sit_b - 0.025)
    hi_sit = float(p_sit_high_90) if p_sit_high_90 is not None else min(0.95, p_sit_b + 0.025)

    layer3 = fuse_coach_mind_and_situational(
        p_situational=p_sit_b,
        p_sit_low_90=lo_sit,
        p_sit_high_90=hi_sit,
        p_coach_sim=p_coach_sim,
        p_coach_low_90=p_coach_low_90,
        p_coach_high_90=p_coach_high_90,
        ml_origin_against_candidate=bool(layer1["ml_origin_against_candidate"]),
        steam_against_candidate=bool(layer1["steam_against_candidate"]),
    )

    lean_dir = "UNDER" if "UNDER" in selection.upper() or candidate_side.upper() == "UNDER" else (
        "OVER" if "OVER" in selection.upper() or candidate_side.upper() == "OVER" else candidate_side.upper()
    )
    hurdle_trap = bool(
        hurdle_prop_result is not None
        and (
            hurdle_prop_result.get("low_floor_under_trap") is True
            or "RULE_087_LOW_FLOOR_RIGHT_TAIL_UNDER_TRAP" in (hurdle_prop_result.get("vetoes") or [])
        )
    )
    sgp_veto = bool(
        sgp_copula_result is not None
        and (
            sgp_copula_result.get("approved") is False
            or "RULE_088_SGP_SCRIPT_CONTRADICTION_OR_TAX_OVER_18PCT" in (sgp_copula_result.get("vetoes") or [])
        )
    )
    layer4 = evaluate_permanent_lessons_firewall(
        market=market,
        lean=lean_dir,
        american_odds=side_american,
        environment=environment,
        closing_total=market_total,
        is_revenge_game=is_revenge_game,
        snap_velocity=snap_velocity,
        calibrated_q50=calibrated_q50,
        prop_line=prop_line,
        coach_first_p50=coach_first_p50,
        stale_opp_dvp_tough_under=stale_opp_dvp_tough_under,
        is_alt_total_under_parlay_anchor=is_alt_total_under_parlay_anchor,
        is_static_normal_yardage_rd_only=is_static_normal_yardage_rd_only,
        ml_spread_skew_flag=bool(layer1["ml_spread_skew_flag"]),
        low_floor_right_tail_under_trap=hurdle_trap,
        sgp_script_or_tax_veto=sgp_veto,
        env_base_rate=env_base_rate,
        p_situational_raw=p_situational_raw,
        inactives_age_minutes=inactives_age_minutes,
        enforce_t90_freshness=enforce_t90_freshness,
        steam_untradable_after_fees=bool(
            steam_alert is not None and not getattr(steam_alert, "tradable_after_fees", True)
        ),
        wind_mph=wind_mph,
        precipitation_active=precipitation_active,
        home_rush_script_lean=home_rush_script_lean,
        ml_origin_against_candidate=bool(layer1["ml_origin_against_candidate"]),
        ol_starters_out=ol_starters_out,
        settlement_series_risk_veto=settlement_series_risk_veto,
        misleading_stat_violation=misleading_stat_violation,
        decoy_or_qb3_trap_veto=decoy_or_qb3_trap_veto,
        referee_or_rule_divergence_flag=referee_or_rule_divergence_flag,
        prop_edge_inside_sharp_hold_veto=prop_edge_inside_sharp_hold_veto,
        raw_implied_or_blended_sport_violation=raw_implied_or_blended_sport_violation,
        dfs_portfolio_overlap_violation=dfs_portfolio_overlap_violation,
        single_book_unshopped_nhl_nba_veto=single_book_unshopped_nhl_nba_veto,
    )

    cand = SniperCandidate(
        game_id=game_id,
        matchup=matchup,
        market=market,
        selection=selection,
        american_odds=float(side_american),
        p_mean=layer3["p_mean"],
        p_low_90=layer3["p_low_90"],
        p_high_90=layer3["p_high_90"],
        market_fair_prob=layer1["shin_p_fair"],
        roster_fresh_verified=roster_fresh_verified,
        environment=environment,
        lesson_vetoes=layer4["vetoes"],
        cross_layer_ci_penalty=layer3["cross_layer_ci_penalty"],
    )
    gate = evaluate_sniper_candidate(
        cand,
        max_claimed_edge=max_claimed_edge,
        min_low_ci_edge=min_low_ci_edge,
    )

    approved = bool(gate["approved"])
    dec_odds = american_to_decimal(side_american)
    max_stake_cap = 0.05
    if prop_limit_usd is not None:
        if float(prop_limit_usd) <= 0.0:
            max_stake_cap = 0.0
        else:
            max_stake_cap = round(0.05 * min(1.0, max(0.25, float(prop_limit_usd) / 1000.0)), 5)
    kelly_stake = (
        fractional_kelly(layer3["p_mean"], dec_odds, fraction=0.25, max_stake=max_stake_cap)
        if (approved and max_stake_cap > 0.0)
        else 0.0
    )
    conf_int = min(78, max(50, int(round(layer3["p_mean"] * 100.0))))

    return {
        "schema": "gse.unified_stack_receipt.v1",
        "game_id": game_id,
        "matchup": matchup,
        "market": market,
        "selection": selection,
        "candidate_side": candidate_side,
        "approved": approved,
        "decision": "APPROVED" if approved else "PASS",
        "confidence_100": f"{conf_int}/100",
        "kelly_fraction": round(kelly_stake, 4),
        "layer1_book_baseline": layer1,
        "layer2_situational_overlay": layer2,
        "layer3_coach_mind_fusion": layer3,
        "layer4_lessons_firewall": {
            "vetoes": list(layer4["vetoes"]),
            "warnings": list(layer4["warnings"]),
            "blocked": layer4["blocked"],
        },
        "layer5_stage5_gate": gate,
    }


def evaluate_v6_calibrated_fusion_and_prop_guard(
    *,
    p_market_shin: float,
    p_dist_raw: float,
    fusion_weight: float = 0.20,
    starter_confirmed: bool = True,
    market_family: str = "GAME_LINE",
    settled_boxscore_n: int = 0,
    prop_hold: Optional[float] = None,
    include_raw_model_edge: bool = False,
    cal_a: float = 0.0,
    cal_b: float = 0.78,
    historical_probs: Optional[Sequence[float]] = None,
    historical_outcomes: Optional[Sequence[int]] = None,
) -> Dict[str, Any]:
    """Enforce Rules 117-119: OOF Logit-Temp calibration + Murphy check, injury-guarded
    offset log-odds fusion (w_eff <= 0.45), and Two-Calibrator prop anti-contamination.
    """
    vetoes: List[str] = []
    warnings: List[str] = []
    fam = str(market_family or "GAME_LINE").strip().upper()

    if fam == "KALSHI_BINARY":
        p_dist_cal = KalshiBinaryCalibrator().calibrate(p_dist_raw, market_family="KALSHI_BINARY")
        prop_cal_mode = "KALSHI_BINARY_PLATT"
    elif fam == "SPORTSBOOK_TWO_WAY":
        sb_cal = SportsbookTwoWayPropCalibrator(settled_boxscore_n=int(settled_boxscore_n))
        p_dist_cal = sb_cal.calibrate(p_dist_raw, market_family="SPORTSBOOK_TWO_WAY")
        prop_cal_mode = sb_cal.mode
        if prop_hold is not None and float(prop_hold) > 0.0 and (p_dist_cal - float(p_market_shin)) < 0.0409:
            warnings.append("RULE_113_PROP_EDGE_INSIDE_PINNACLE_409_HOLD")
            vetoes.append("RULE_113_PROP_EDGE_INSIDE_PINNACLE_409_HOLD")
        if include_raw_model_edge:
            warnings.append("RULE_119_ANTI_DOUBLE_COUNT_RAW_MODEL_PROP_WARNING")
    else:
        calibrator = LogitTempCalibrator(a_0=float(cal_a), b_0=float(cal_b))
        p_dist_cal = float(calibrator.predict_proba(float(p_dist_raw)))
        prop_cal_mode = "OOF_LOGIT_TEMP_PRIOR"

    murphy_stats: Optional[Dict[str, float]] = None
    if historical_probs is not None and historical_outcomes is not None and len(historical_probs) > 0:
        murphy_stats = murphy_brier_decomposition(historical_probs, historical_outcomes)
        if murphy_stats["reliability"] > 0.035:
            vetoes.append("RULE_117_UNCALIBRATED_RAW_DISTRIBUTION_RELIABILITY_EXCEEDED")

    fusion = offset_logit_fuse(
        p_market_shin=float(p_market_shin),
        p_dist_cal=float(p_dist_cal),
        weight=float(fusion_weight),
        starter_confirmed=bool(starter_confirmed),
    )
    if float(fusion_weight) > fusion["max_weight_cap"] + 1e-12:
        warnings.append("RULE_118_FUSION_WEIGHT_CAPPED_AT_045")
    if fusion["injury_shock_triggered"]:
        warnings.append("RULE_118_UNCONFIRMED_STARTER_INJURY_SHOCK_SHRINK_TO_MARKET")
        vetoes.append("RULE_118_UNCONFIRMED_STARTER_INJURY_SHOCK_SHRINK_TO_MARKET")

    return {
        "schema": "gse.v6_calibration_fusion_guard.v1",
        "rules_enforced": ["RULE_117", "RULE_118", "RULE_119"],
        "market_family": fam,
        "prop_calibration_mode": prop_cal_mode,
        "p_dist_raw": round(float(p_dist_raw), 6),
        "p_dist_cal": round(float(p_dist_cal), 6),
        "p_fused": round(float(fusion["p_fused"]), 6),
        "w_eff": float(fusion["w_eff"]),
        "injury_shock_triggered": bool(fusion["injury_shock_triggered"]),
        "guard_reason": fusion["guard_reason"],
        "murphy_stats": murphy_stats,
        "vetoes": tuple(vetoes),
        "warnings": tuple(warnings),
        "blocked": len(vetoes) > 0,
    }
