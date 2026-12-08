#!/usr/bin/env python3
"""NBA Wave 2 Trap, Gravity, Survival, Shrinkage & Distribution-Shift Firewalls.

Pure 7-bit ASCII. Vectorized NumPy/SciPy only.
Implements:
  - audit_nba_prop_candidate_traps: blocks <18m bench OVER, >=28m <13.5% USG
    cardio spacer PTS OVER, hot 6th-man UNDER, and >=1.5pt adverse steam.
  - TAN IDS (BK-557..561): Time-Adaptive Network Influence/Drift Score,
    monotone log-odds recalibration, second-opinion gate, novelty tail, PSI drift.
  - YARA-AST (BK-589): Yield-Adjusted Role-Aware Assist/Usage firewall.
  - SportRxiv 1059 (BK-606): B2B spread neutrality + bench minute surge.
  - SportRxiv 1062 (BK-605): Magnet Star leave-one-out gravity + TS% tax.
  - Kalkhoven 4Q RMST (BK-610): Restricted Mean Survival Time for 4Q fatigue/foul risk.
  - Split-LRT bimodal returner decoy veto (BK-502).
  - Efron-Tweedie empirical Bayes shrinkage (BK-03).
  - 15-day embargoed CPCV (BK-122) and D_KS <= 0.08 distribution-shift gate.
"""
from __future__ import annotations

from datetime import date, datetime
from itertools import combinations
import math
from typing import Any, Mapping, Sequence

import numpy as np
from scipy import stats

from intelligence.kernels.cmsac_cmu_statthink_nlp_conformal_v58 import (
    compute_wasserman_ramdas_universal_split_lrt,
)
from intelligence.kernels.sovereign_v62_tan_ids_second_opinion_and_drift_firewall import (
    bk557_fit_tan_cmi_bayesian_network,
    bk557_score_tan_posteriors_and_trap_logodds,
    bk558_apply_monotone_logodds_recalibrator,
    bk558_fit_monotone_logodds_recalibrator,
    bk559_evaluate_asymmetric_second_opinion_gate,
    bk560_fit_and_score_coarse_benign_surprise_novelty,
    bk561_compute_psi_and_spherical_stadium_glare_drift,
)
from intelligence.kernels.sovereign_v69_sportrxiv17_gravity_rotation_conformal_decoy_engine import (
    bk606_short_rest_rotation_and_sequential_kickoff_gate,
)


# ---------------------------------------------------------------------------
# 1. NBA Prop Candidate Trap Firewall
# ---------------------------------------------------------------------------


def _normalize_pct(val: Any) -> float | None:
    if val is None:
        return None
    f = float(val)
    if not math.isfinite(f):
        return None
    return f * 100.0 if 0.0 <= f <= 1.0 else f


def audit_nba_prop_candidate_traps(
    candidate: Mapping[str, Any],
    recent_logs: Sequence[Mapping[str, Any]] = (),
    latest_minutes: float | None = None,
) -> dict[str, Any]:
    """Audit an NBA prop candidate against minutes, usage, 6th-man, and steam traps.

    Rules enforced:
      1. Block <18m bench OVER (TRAP_NBA_LOW_MINUTE_BENCH_OVER).
      2. Block >=28m & <13.5% USG cardio spacer PTS OVER (TRAP_NBA_CARDIO_SPACER_PTS_OVER).
      3. Block hot 6th-man UNDER (TRAP_NBA_HOT_SIXTH_MAN_UNDER).
      4. Block >=1.5pt adverse steam (TRAP_NBA_ADVERSE_STEAM_1_5PT).
      5. Block raw unshrunk confidence > 78/100 (TRAP_NBA_UNSHRUNK_RAW_CONFIDENCE).
    """
    traps: list[str] = []
    badges: list[str] = []

    lean = str(candidate.get("lean") or candidate.get("side") or candidate.get("model_lean") or "").strip().upper()
    market = str(candidate.get("stat_key") or candidate.get("market") or "").strip().lower()
    role = str(candidate.get("role") or "").strip().lower()
    is_bench = bool(candidate.get("is_bench", False)) or role in ("bench", "reserve", "deep_bench")
    is_sixth_man = bool(candidate.get("is_sixth_man", False)) or role in ("sixth_man", "6th_man", "sixth-man")

    line = float(candidate.get("line") or 0.0)
    open_line = candidate.get("open_line")

    # Resolve minutes
    mins: float | None = None
    if latest_minutes is not None and math.isfinite(float(latest_minutes)):
        mins = float(latest_minutes)
    elif candidate.get("projected_minutes") is not None:
        mins = float(candidate["projected_minutes"])
    elif candidate.get("avg_minutes") is not None:
        mins = float(candidate["avg_minutes"])
    elif recent_logs:
        log_mins = [float(r.get("minutes") or r.get("min") or 0.0) for r in recent_logs]
        if log_mins:
            mins = float(sum(log_mins[-3:]) / min(3, len(log_mins)))

    # Resolve usage% in [0, 100]
    usg_pct = _normalize_pct(candidate.get("usage_pct") if candidate.get("usage_pct") is not None else candidate.get("usg_pct"))
    if usg_pct is None and recent_logs:
        log_usg = [_normalize_pct(r.get("usage_pct") or r.get("usg_pct")) for r in recent_logs]
        valid_usg = [u for u in log_usg if u is not None]
        if valid_usg:
            usg_pct = float(sum(valid_usg[-3:]) / min(3, len(valid_usg)))

    # Rule 1: <18m bench OVER
    if lean == "OVER" and is_bench and mins is not None and mins < 18.0:
        traps.append("TRAP_NBA_LOW_MINUTE_BENCH_OVER")
        badges.append("Low-Minute Bench Ceiling Risk")

    # Rule 2: >=28m <13.5% USG cardio spacer PTS OVER
    is_pts_market = market in ("pts", "points", "player_points", "total_points") or (
        "point" in market and "rebound" not in market and "assist" not in market
    )
    if lean == "OVER" and is_pts_market and mins is not None and mins >= 28.0 and usg_pct is not None and usg_pct < 13.5:
        traps.append("TRAP_NBA_CARDIO_SPACER_PTS_OVER")
        badges.append("Low-Usage Spacer Scoring Trap")

    # Rule 3: Hot 6th-man UNDER
    stat_field_map = {
        "pts": "pts",
        "points": "pts",
        "player_points": "pts",
        "reb": "reb",
        "rebounds": "reb",
        "ast": "ast",
        "assists": "ast",
        "pra": "pra",
    }
    stat_col = stat_field_map.get(market, market)
    recent_vals: list[float] = []
    for r in recent_logs:
        if stat_col in r and r[stat_col] is not None:
            recent_vals.append(float(r[stat_col]))
        elif "value" in r and r["value"] is not None:
            recent_vals.append(float(r["value"]))
        elif stat_col == "pra" and all(k in r for k in ("pts", "reb", "ast")):
            recent_vals.append(float(r["pts"]) + float(r["reb"]) + float(r["ast"]))

    l4_hits = sum(1 for v in recent_vals[-4:] if v > line) if len(recent_vals) >= 4 else int(candidate.get("l4_over_hits") or 0)
    has_l4_data = len(recent_vals) >= 4 or candidate.get("l4_over_hits") is not None
    if lean == "UNDER" and (is_sixth_man or (is_bench and mins is not None and mins >= 20.0)) and has_l4_data and l4_hits >= 3:
        traps.append("TRAP_NBA_HOT_SIXTH_MAN_UNDER")
        badges.append("Hot Sixth-Man Form Warning")

    # Rule 4: >=1.5pt adverse steam
    adverse_steam = 0.0
    if open_line is not None:
        move = line - float(open_line)
        if lean == "OVER" and move >= 1.5:
            adverse_steam = move
        elif lean == "UNDER" and move <= -1.5:
            adverse_steam = abs(move)
    elif candidate.get("adverse_steam_pts") is not None:
        adverse_steam = float(candidate["adverse_steam_pts"])

    if adverse_steam >= 1.5:
        traps.append("TRAP_NBA_ADVERSE_STEAM_1_5PT")
        badges.append("Adverse Line Steam Alert")

    # Rule 5: Unshrunk raw confidence > 78/100
    conf_raw = candidate.get("confidence_score") or candidate.get("confidence")
    conf_int: int | None = None
    if isinstance(conf_raw, (int, float)):
        conf_int = int(round(float(conf_raw)))
    elif isinstance(conf_raw, str) and "/" in conf_raw:
        try:
            conf_int = int(conf_raw.split("/", 1)[0].strip())
        except ValueError:
            conf_int = None
    if conf_int is not None and conf_int > 78:
        traps.append("TRAP_NBA_UNSHRUNK_RAW_CONFIDENCE")
        badges.append("Over-Confident Projection Cap")

    # Rule 6: van Bommel & Bornn (arXiv:1602.08754v2) Causal Arena Scorekeeper Firewall (AST / BLK)
    sk_mult: float | None = None
    if market in ("assists", "ast", "player_assists", "blocks", "blk", "player_blocks"):
        explicit_mult = candidate.get("scorekeeper_multiplier")
        if explicit_mult is not None and math.isfinite(float(explicit_mult)):
            sk_mult = float(explicit_mult)
        elif isinstance(candidate.get("scorekeeper_artifacts"), dict) and candidate.get("home_team"):
            from intelligence.nba.referees.nba_referee_and_scorekeeper_eb import (
                get_effective_scorekeeper_multiplier,
            )

            stat_code = "AST" if market in ("assists", "ast", "player_assists") else "BLK"
            home_team = str(candidate["home_team"]).strip().upper()
            if candidate.get("is_home") is not None:
                is_home_flag = bool(candidate.get("is_home"))
            elif candidate.get("team"):
                is_home_flag = str(candidate["team"]).strip().upper() == home_team
            else:
                is_home_flag = True
            sk_val = get_effective_scorekeeper_multiplier(
                candidate["scorekeeper_artifacts"],
                arena=home_team,
                is_home=is_home_flag,
                stat=stat_code,
                position=candidate.get("position"),
            )
            if math.isfinite(float(sk_val)):
                sk_mult = float(sk_val)

        if sk_mult is not None:
            if lean == "OVER" and sk_mult <= 0.96:
                traps.append("TRAP_NBA_STINGY_SCOREKEEPER_OVER")
                badges.append("Stingy Home Scorekeeper Headwind")
            elif lean == "UNDER" and sk_mult >= 1.04:
                traps.append("TRAP_NBA_GENEROUS_SCOREKEEPER_UNDER")
                badges.append("Generous Home Scorekeeper Tailwind")

    return {
        "passed": len(traps) == 0,
        "traps": traps,
        "trap_count": len(traps),
        "badges": badges,
        "resolved_minutes": None if mins is None else round(mins, 2),
        "resolved_usage_pct": None if usg_pct is None else round(usg_pct, 2),
        "adverse_steam_pts": round(adverse_steam, 2),
        "l4_over_hits": int(l4_hits),
        "resolved_scorekeeper_multiplier": None if sk_mult is None else round(sk_mult, 4),
    }


# ---------------------------------------------------------------------------
# 2. TAN IDS (BK-557..561): Time-Adaptive Network Influence & Drift Score
# ---------------------------------------------------------------------------


def evaluate_nba_tan_ids_drift_firewall(
    X_train: np.ndarray,
    y_train_trap: np.ndarray,
    X_eval: np.ndarray,
    *,
    second_opinion_trap_probs: Sequence[float] | None = None,
    psi_reference: Sequence[float] | None = None,
    psi_current: Sequence[float] | None = None,
    trap_veto_threshold: float = 0.55,
    psi_quarantine_threshold: float = 0.25,
) -> dict[str, Any]:
    """BK-557..BK-561: NBA Time-Adaptive Network Intrusion/Trap & Drift Firewall.

    Executes:
      - BK-557: Chow-Liu CMI Tree-Augmented Naive Bayes trap detector.
      - BK-558: Monotone log-odds recalibrator on TAN posteriors.
      - BK-559: Asymmetric second-opinion confirmation gate.
      - BK-560: Coarse 4-bin benign-surprise novelty tail monitor.
      - BK-561: Per-source PSI distribution drift monitor.
    """
    X_tr = np.asarray(X_train, dtype=np.float64)
    y_tr = np.asarray(y_train_trap, dtype=np.int64).ravel()
    X_ev = np.asarray(X_eval, dtype=np.float64)
    if X_ev.ndim == 1:
        X_ev = X_ev.reshape(1, -1)

    tan_model = bk557_fit_tan_cmi_bayesian_network(X_tr, y_tr, n_bins=4)
    train_scores = bk557_score_tan_posteriors_and_trap_logodds(tan_model, X_tr)
    eval_scores = bk557_score_tan_posteriors_and_trap_logodds(tan_model, X_ev)

    # BK-558: Monotone log-odds recalibrator fit on train, applied to eval
    recal_fit = bk558_fit_monotone_logodds_recalibrator(train_scores["trap_logodds"], y_tr)
    recal_eval = bk558_apply_monotone_logodds_recalibrator(
        eval_scores["trap_logodds"],
        a=float(recal_fit["a"]),
        b=float(recal_fit["b"]),
    )
    raw_eval_p = np.asarray(eval_scores["posteriors"][:, 1], dtype=np.float64)
    recal_probs = np.asarray(recal_eval["trap_prob"], dtype=np.float64).ravel()

    # BK-560: Benign-surprise novelty tail (fit on benign training rows)
    benign_mask = y_tr == 0
    X_benign = X_tr[benign_mask] if np.sum(benign_mask) >= 8 else X_tr
    novelty_res = bk560_fit_and_score_coarse_benign_surprise_novelty(X_benign, X_ev)
    is_novel_arr = np.asarray(novelty_res["is_novel_anomaly"], dtype=bool).ravel()

    # BK-559: Asymmetric second-opinion confirmation gate
    if second_opinion_trap_probs is not None:
        sec_probs = np.asarray(second_opinion_trap_probs, dtype=np.float64).ravel()
        if sec_probs.shape[0] != X_ev.shape[0]:
            raise ValueError("second_opinion_trap_probs length must match X_eval rows")
    else:
        sec_probs = recal_probs

    second_opinion_decisions: list[dict[str, Any]] = []
    for i in range(X_ev.shape[0]):
        dec = bk559_evaluate_asymmetric_second_opinion_gate(
            primary_trap_prob=float(recal_probs[i]),
            forest_second_opinion_prob=float(sec_probs[i]),
            primary_threshold=float(trap_veto_threshold),
            forest_confirmation_threshold=float(trap_veto_threshold),
            novelty_exceeds_995=bool(is_novel_arr[i]),
        )
        second_opinion_decisions.append(dec)

    # BK-561: PSI drift monitor over histogram bin counts
    ref_arr = np.asarray(psi_reference, dtype=np.float64) if psi_reference is not None else X_tr[:, 0]
    cur_arr = np.asarray(psi_current, dtype=np.float64) if psi_current is not None else X_ev[:, 0]
    n_psi_bins = 5 if min(ref_arr.size, cur_arr.size) < 100 else 10
    edges = np.quantile(ref_arr, np.linspace(0.0, 1.0, n_psi_bins + 1))
    edges[0] = -np.inf
    edges[-1] = np.inf
    edges = np.unique(edges)
    if edges.size < 3:
        lo_v = float(min(np.min(ref_arr), np.min(cur_arr))) - 1.0
        hi_v = float(max(np.max(ref_arr), np.max(cur_arr))) + 1.0
        edges = np.linspace(lo_v, hi_v, n_psi_bins + 1)
    exp_counts, _ = np.histogram(ref_arr, bins=edges)
    obs_counts, _ = np.histogram(cur_arr, bins=edges)

    psi_res = bk561_compute_psi_and_spherical_stadium_glare_drift(
        exp_counts.astype(np.float64),
        obs_counts.astype(np.float64),
    )

    psi_val = float(psi_res["psi"])
    drift_quarantined = bool(psi_val >= float(psi_quarantine_threshold) or psi_res.get("status") == "DRIFT_QUARANTINE")
    vetoed_indices = [
        i for i, dec in enumerate(second_opinion_decisions) if bool(dec.get("confirmed_trap", False))
    ]

    return {
        "kernel_ids": ["BK-557", "BK-558", "BK-559", "BK-560", "BK-561"],
        "n_eval": int(X_ev.shape[0]),
        "tan_parents": [int(p) for p in tan_model.parents],
        "raw_trap_posteriors": [round(float(x), 6) for x in raw_eval_p],
        "recalibrated_trap_posteriors": [round(float(x), 6) for x in recal_probs],
        "second_opinion_decisions": second_opinion_decisions,
        "vetoed_indices": vetoed_indices,
        "novelty_tail_scores": [round(float(x), 6) for x in np.asarray(novelty_res["eval_surprise"]).ravel()],
        "psi_score": round(psi_val, 6),
        "psi_status": str(psi_res.get("status", "STABLE")),
        "drift_quarantined": drift_quarantined,
        "passed": (len(vetoed_indices) == 0) and (not drift_quarantined),
    }


# ---------------------------------------------------------------------------
# 3. YARA-AST (BK-589): Yield-Adjusted Role-Aware Assist/Usage Firewall
# ---------------------------------------------------------------------------


def evaluate_nba_yara_ast_firewall(candidate: Mapping[str, Any]) -> dict[str, Any]:
    """BK-589: Yield-Adjusted Role-Aware Assist/Usage (YARA-AST) NBA Firewall.

    Evaluates deterministic multi-predicate trap rules for NBA assist and usage props:
      - NBA-YARA-AST-01: Returning primary ball-handler usage/assist cannibalization.
      - NBA-YARA-AST-02: Unsustainable assist-conversion yield (AST / Potential AST > 0.68).
      - NBA-YARA-AST-03: Heavy-juice negative-convexity bleed (<= -245 prop or < -175 ML).
      - NBA-YARA-AST-04: Garbage-time / blowout-inflated stat mirage.
      - NBA-YARA-AST-05: Questionable decoy / shootaround-limited minutes-cap risk.
      - NBA-YARA-AST-06: Sharp resistance / reverse line movement trap.
    """
    side = str(candidate.get("side") or candidate.get("lean") or "OVER").strip().upper()
    is_over = side == "OVER"
    is_ml = bool(candidate.get("is_moneyline", False))
    american_odds = int(candidate.get("american_odds", -110))

    ast_per_36 = float(candidate.get("ast_per_36", 5.0))
    potential_ast_per_36 = float(candidate.get("potential_ast_per_36", 9.5))
    yield_ratio = ast_per_36 / max(1e-6, potential_ast_per_36)

    base_usg_pct = _normalize_pct(candidate.get("usage_pct", 22.0)) or 22.0
    teammate_handler_returning = bool(candidate.get("teammate_primary_handler_returning", False))
    ast_usage_haircut_pct = float(candidate.get("ast_usage_haircut_pct", 0.0))

    is_questionable = bool(candidate.get("is_questionable", False))
    limited_shootaround = bool(candidate.get("limited_or_dnp_shootaround", False))
    full_shootaround_cleared = bool(candidate.get("full_shootaround_cleared", False))

    blowout_stat_share_l3 = float(candidate.get("blowout_garbage_time_share_l3", 0.0))
    neutral_net_pctile = float(candidate.get("neutral_net_rating_pctile", 0.50))

    public_ticket_pct = float(candidate.get("public_ticket_pct", 0.50))
    line_move_toward_side = float(candidate.get("line_move_toward_side", 0.0))
    confirmed_late_star_return = bool(candidate.get("confirmed_late_star_return", False))

    matched_rules: list[dict[str, Any]] = []

    # NBA-YARA-AST-01: Primary handler return cannibalization
    if is_over and teammate_handler_returning and ast_usage_haircut_pct >= 0.12:
        matched_rules.append(
            {
                "rule_id": "NBA-YARA-AST-01",
                "severity": "HARD_VETO",
                "customer_badge": "Ball-Handler Role Squeeze",
                "detail": "Returning primary creator reduces on-ball assist and usage share.",
            }
        )

    # NBA-YARA-AST-02: Unsustainable assist conversion yield on OVER
    if is_over and potential_ast_per_36 >= 4.0 and yield_ratio > 0.68:
        matched_rules.append(
            {
                "rule_id": "NBA-YARA-AST-02",
                "severity": "HARD_VETO",
                "customer_badge": "Hot Shooting Conversion Regression",
                "detail": "Recent assist conversion exceeds sustainable teammate shot-making rate.",
            }
        )

    # NBA-YARA-AST-03: Heavy-juice bleed
    if (is_ml and american_odds < -175) or (not is_ml and american_odds <= -245):
        matched_rules.append(
            {
                "rule_id": "NBA-YARA-AST-03",
                "severity": "HARD_VETO",
                "customer_badge": "Heavy-Juice Tax Warning",
                "detail": "Steep favorite pricing destroys long-run unit return.",
            }
        )

    # NBA-YARA-AST-04: Garbage-time stat mirage
    if is_over and blowout_stat_share_l3 >= 0.40 and neutral_net_pctile <= 0.35:
        matched_rules.append(
            {
                "rule_id": "NBA-YARA-AST-04",
                "severity": "HARD_VETO",
                "customer_badge": "Blowout-Script Inflated Stat",
                "detail": "Recent box-score production was padded during non-competitive minutes.",
            }
        )

    # NBA-YARA-AST-05: Questionable decoy / shootaround-limited
    if is_over and is_questionable and limited_shootaround and not full_shootaround_cleared:
        matched_rules.append(
            {
                "rule_id": "NBA-YARA-AST-05",
                "severity": "HARD_VETO",
                "customer_badge": "Minutes-Cap Decoy Risk",
                "detail": "Listed Questionable after limited shootaround; elevated rotation cap risk.",
            }
        )

    # NBA-YARA-AST-06: Sharp resistance
    if public_ticket_pct >= 0.70 and line_move_toward_side <= -0.5 and not confirmed_late_star_return:
        matched_rules.append(
            {
                "rule_id": "NBA-YARA-AST-06",
                "severity": "SOFT_QUARANTINE",
                "customer_badge": "Sharp Resistance Alert",
                "detail": "Heavy public ticket share while market number moves opposite.",
            }
        )

    # Yield-adjusted assist projection (league-average conversion ~0.52)
    shrink_yield = 0.50 * yield_ratio + 0.50 * 0.52
    yield_adjusted_ast_per_36 = potential_ast_per_36 * shrink_yield * (1.0 - max(0.0, ast_usage_haircut_pct))
    role_aware_usg_pct = base_usg_pct * (1.0 - 0.5 * max(0.0, ast_usage_haircut_pct))

    hard_vetoes = [r for r in matched_rules if r["severity"] == "HARD_VETO"]
    return {
        "kernel_id": "BK-589",
        "passed": len(hard_vetoes) == 0,
        "quarantined": len(matched_rules) > 0,
        "matched_rules": matched_rules,
        "customer_badges": [r["customer_badge"] for r in matched_rules],
        "assist_conversion_yield": round(yield_ratio, 4),
        "yield_adjusted_ast_per_36": round(yield_adjusted_ast_per_36, 3),
        "role_aware_usg_pct": round(role_aware_usg_pct, 2),
    }


# ---------------------------------------------------------------------------
# 4. SportRxiv 1059 (BK-606): B2B Spread Neutrality + Bench Minute Surge
# ---------------------------------------------------------------------------


def evaluate_nba_b2b_spread_neutrality_and_bench_surge(
    *,
    rest_days: float = 0.0,
    opponent_rest_days: float = 2.0,
    claimed_b2b_spread_edge: float = 0.0,
    unpriced_injury_or_lineup_catalyst: bool = False,
    starter_baseline_minutes: float = 34.0,
    bench_baseline_minutes: float = 14.0,
    is_final_regular_season_week: bool = False,
    seeding_locked_or_eliminated: bool = False,
) -> dict[str, Any]:
    """BK-606 (SportRxiv 1059): NBA B2B Spread Neutrality & Bench Minute Surge.

    Markets already price headline back-to-back (B2B) rest disparities on game
    spreads/totals, so un-catalyzed B2B game-line edges are stripped to 0.0.
    Simultaneously, short rest (~0-1 days) nearly doubles rotation/bench usage
    (29.2% vs 15.3%), transferring conserved minutes from starters to the bench.
    """
    base_res = bk606_short_rest_rotation_and_sequential_kickoff_gate(
        rest_days=float(rest_days),
        opponent_rest_days=float(opponent_rest_days),
        sport="NBA",
        claimed_rest_only_game_edge=float(claimed_b2b_spread_edge),
        unpriced_injury_or_qb_catalyst=bool(unpriced_injury_or_lineup_catalyst),
        starter_baseline_snap_share=min(0.95, max(0.20, float(starter_baseline_minutes) / 48.0)),
        backup_baseline_snap_share=min(0.60, max(0.05, float(bench_baseline_minutes) / 48.0)),
        is_penultimate_or_final_week=bool(is_final_regular_season_week),
        sequential_rival_result_known=bool(seeding_locked_or_eliminated),
        rival_outcome_eliminated_or_clinched_team=bool(seeding_locked_or_eliminated),
    )

    starter_adj_min = float(base_res["starter_snap_share_adjusted"]) * 48.0
    bench_adj_min = float(base_res["backup_snap_share_adjusted"]) * 48.0
    transferred_min = float(base_res["conserved_snap_transfer"]) * 48.0
    bench_surge_pct = ((bench_adj_min - float(bench_baseline_minutes)) / max(1.0, float(bench_baseline_minutes))) * 100.0

    return {
        "kernel_id": "BK-606",
        "source_doi": "10.51224/sportrxiv.1059",
        "is_b2b_or_short_rest": bool(base_res["is_short_rest"]),
        "b2b_spread_neutrality_triggered": bool(base_res["headline_rest_firewall_triggered"]),
        "permitted_b2b_spread_edge": float(base_res["permitted_rest_game_edge"]),
        "mass_rotation_prob": float(base_res["mass_rotation_prob"]),
        "rotation_lift_multiple": float(base_res["rotation_lift_multiple"]),
        "starter_minutes_adjusted": round(starter_adj_min, 2),
        "bench_minutes_adjusted": round(bench_adj_min, 2),
        "conserved_minute_transfer": round(transferred_min, 2),
        "bench_minute_surge_pct": round(bench_surge_pct, 2),
    }


# ---------------------------------------------------------------------------
# 5. SportRxiv 1062 (BK-605): Magnet Star Gravity + TS% Tax
# ---------------------------------------------------------------------------


def evaluate_nba_magnet_star_gravity_and_ts_tax(
    defender_distances_ft: Sequence[Sequence[float]],
    base_usage_shares: Sequence[float] | None = None,
    base_ts_pcts: Sequence[float] | None = None,
    *,
    validation_tier: str = "convergent_verified",
    spillover_coupling: float = 0.085,
) -> dict[str, Any]:
    """BK-605 (SportRxiv 1062): NBA Magnet Star LOO Gravity, Usage Spillover & TS% Tax.

    Normalizes each offensive player's defender proximity by leave-one-out
    compactness C_{-i} over all other teammates, avoiding red-zone/paint
    compactness circularity. Applies a volume-conserving usage spillover and
    a True Shooting (TS%) tax on the heavily shadowed Magnet Star.
    """
    D = np.asarray(defender_distances_ft, dtype=np.float64)
    if D.ndim != 2 or D.shape[0] < 2 or D.shape[1] < 2:
        raise ValueError("defender_distances_ft must be 2D with shape (>=2, >=2)")
    if np.any(~np.isfinite(D)) or np.any(D < 0.0):
        raise ValueError("defender_distances_ft must contain finite non-negative distances")

    m_off, k_def = D.shape
    if base_usage_shares is None:
        w_base = np.full(m_off, 1.0 / m_off, dtype=np.float64)
    else:
        w_raw = np.asarray(base_usage_shares, dtype=np.float64)
        if w_raw.shape != (m_off,) or np.any(w_raw < 0.0):
            raise ValueError("base_usage_shares must be non-negative matching n_players")
        s_w = float(np.sum(w_raw))
        w_base = (w_raw / s_w) if s_w > 1e-12 else np.full(m_off, 1.0 / m_off, dtype=np.float64)

    if base_ts_pcts is None:
        ts_base = np.full(m_off, 0.575, dtype=np.float64)
    else:
        ts_arr = np.asarray(base_ts_pcts, dtype=np.float64)
        if ts_arr.shape != (m_off,):
            raise ValueError("base_ts_pcts must match n_players")
        ts_base = np.where(ts_arr > 1.0, ts_arr / 100.0, ts_arr)

    loo_compactness = np.zeros(m_off, dtype=np.float64)
    raw_gravity_loo = np.zeros(m_off, dtype=np.float64)
    for i in range(m_off):
        mask = np.ones(m_off, dtype=bool)
        mask[i] = False
        c_minus_i = max(2.0, float(np.mean(D[mask, :])))
        loo_compactness[i] = c_minus_i
        nearest_two = np.sort(D[i, :])[: min(2, k_def)]
        raw_gravity_loo[i] = float(np.sum(np.exp(-nearest_two / c_minus_i)))

    mu_g = float(np.mean(raw_gravity_loo))
    sd_g = float(np.std(raw_gravity_loo))
    gravity_z = (raw_gravity_loo - mu_g) / sd_g if sd_g > 1e-9 else np.zeros(m_off, dtype=np.float64)

    kappa_map = {
        "construct_only": 0.35,
        "convergent_verified": 0.65,
        "predictive_oos_calibrated": 1.00,
    }
    kappa = kappa_map.get(str(validation_tier or "convergent_verified").strip().lower(), 0.65)
    coup = max(0.0, min(0.25, float(spillover_coupling))) * kappa

    magnet_idx = int(np.argmax(raw_gravity_loo))
    magnet_excess = max(0.0, float(gravity_z[magnet_idx]) - 0.50)

    delta_shares = np.zeros(m_off, dtype=np.float64)
    ts_deltas = np.zeros(m_off, dtype=np.float64)
    if magnet_excess > 0.0 and m_off >= 2:
        ceded = min(0.25 * float(w_base[magnet_idx]), coup * magnet_excess * float(w_base[magnet_idx]))
        openness = np.maximum(1e-6, float(np.max(raw_gravity_loo)) - raw_gravity_loo + 0.05)
        openness[magnet_idx] = 0.0
        open_sum = float(np.sum(openness))
        if open_sum > 1e-12:
            delta_shares[magnet_idx] = -ceded
            # TS% tax on heavily shadowed magnet star (bounded up to -4.5% TS)
            ts_tax = min(0.045, 0.018 * magnet_excess * kappa)
            ts_deltas[magnet_idx] = -ts_tax
            for j in range(m_off):
                if j != magnet_idx:
                    weight_j = float(openness[j]) / open_sum
                    delta_shares[j] = ceded * weight_j
                    # Open teammates receive clean-look TS% spillover (+0.5 * tax distributed)
                    ts_deltas[j] = 0.5 * ts_tax * weight_j

    adjusted_shares = np.clip(w_base + delta_shares, 0.0, 1.0)
    adjusted_shares = adjusted_shares / max(1e-12, float(np.sum(adjusted_shares)))
    adjusted_ts = np.clip(ts_base + ts_deltas, 0.35, 0.80)

    return {
        "kernel_id": "BK-605",
        "source_doi": "10.51224/sportrxiv.1062",
        "magnet_player_index": magnet_idx,
        "magnet_gravity_z": round(float(gravity_z[magnet_idx]), 6),
        "loo_compactness_ft": [round(float(x), 4) for x in loo_compactness],
        "gravity_z_scores": [round(float(x), 6) for x in gravity_z],
        "base_usage_shares": [round(float(x), 6) for x in w_base],
        "adjusted_usage_shares": [round(float(x), 6) for x in adjusted_shares],
        "share_conservation_error": round(abs(float(np.sum(adjusted_shares)) - 1.0), 12),
        "base_ts_pcts": [round(float(x), 4) for x in ts_base],
        "adjusted_ts_pcts": [round(float(x), 4) for x in adjusted_ts],
        "magnet_ts_tax_bps": round(-10000.0 * float(ts_deltas[magnet_idx]), 2),
        "ts_tax_applied": bool(ts_deltas[magnet_idx] < -1e-6),
    }


# ---------------------------------------------------------------------------
# 6. Kalkhoven 4Q RMST (BK-610): 4Q Fatigue & Foul-Risk Survival Horizon
# ---------------------------------------------------------------------------


def evaluate_nba_kalkhoven_4q_rmst(
    *,
    declared_active: bool = True,
    shootaround_codes: Sequence[str] = ("FP", "FP", "FP"),
    recent_minutes: Sequence[float] = (33.0, 34.0, 35.0, 36.0),
    is_b2b: bool = False,
    foul_rate_per_36: float = 2.6,
    within_person_fatigue_z: float = 0.0,
) -> dict[str, Any]:
    """BK-610 (SportRxiv 474 & 1060): Kalkhoven 4Q Restricted Mean Survival Time.

    Disentangles roster availability from latent capacity S_t in [0.15, 1.0]
    and computes a 4-quarter discrete survival curve accounting for NBA
    fatigue load, B2B strain, and 4Q foul-trouble hazard.
    """
    if not declared_active:
        return {
            "kernel_id": "BK-610",
            "source_dois": ["10.51224/srxiv.474", "10.51224/sportrxiv.1060"],
            "non_clinical_sports_scope_only": True,
            "declared_active": False,
            "latent_capacity": 0.0,
            "q_survival_curve": [0.0, 0.0, 0.0, 0.0],
            "q4_survival_prob": 0.0,
            "q4_hazard_prob": 1.0,
            "rmst_quarters": 0.0,
            "rmst_fraction": 0.0,
            "structural_decoy_prob": 1.0,
            "decoy_or_4q_exit_veto": True,
        }

    code_map = {"DNP": 0.0, "LP": 0.55, "FP": 1.0}
    p_vals = [code_map.get(str(c or "FP").strip().upper(), 0.75) for c in shootaround_codes] or [1.0]
    weights = np.linspace(1.0, 2.0, len(p_vals), dtype=np.float64)
    shootaround_score = float(np.sum(weights * np.asarray(p_vals)) / np.sum(weights))

    mins = np.asarray(recent_minutes, dtype=np.float64)
    if mins.size < 2 or np.any(~np.isfinite(mins)) or np.any(mins < 0.0):
        raise ValueError("recent_minutes must contain >= 2 finite non-negative numbers")

    mu_m = float(np.mean(mins))
    sd_m = max(2.0, float(np.std(mins)))
    monotony = min(4.0, mu_m / sd_m)
    acute_ratio = float(mins[-1]) / max(1.0, float(np.mean(mins[:-1])))

    foul_excess = max(0.0, float(foul_rate_per_36) - 3.0)
    b2b_penalty = 0.08 if is_b2b else 0.0

    penalty = (
        0.42 * (1.0 - shootaround_score)
        + 0.18 * max(0.0, acute_ratio - 1.10) * (1.0 + 0.1 * monotony)
        + 0.06 * max(0.0, float(within_person_fatigue_z) - 0.5)
        + 0.04 * foul_excess
        + b2b_penalty
    )
    latent_capacity = max(0.15, min(1.0, 1.0 - penalty))

    # 4-quarter hazard rises in Q4 due to foul-out & blowout/fatigue benching
    base_q_hazard = max(0.01, min(0.40, 0.015 + 0.34 * (1.0 - latent_capacity)))
    q4_extra_foul_fatigue = min(0.30, 0.05 * foul_excess + (0.06 if is_b2b else 0.0))
    hazards = [
        base_q_hazard,
        base_q_hazard,
        min(0.45, base_q_hazard * 1.10),
        min(0.65, base_q_hazard * 1.25 + q4_extra_foul_fatigue),
    ]

    q_survival: list[float] = []
    surv = 1.0
    for h in hazards:
        surv *= (1.0 - h)
        q_survival.append(surv)

    rmst_quarters = float(sum(q_survival))
    rmst_fraction = rmst_quarters / 4.0

    logit_decoy = 7.5 * (0.76 - latent_capacity)
    decoy_prob = 1.0 / (1.0 + math.exp(-max(-20.0, min(20.0, logit_decoy))))
    veto = (decoy_prob >= 0.55) or (rmst_fraction < 0.72)

    return {
        "kernel_id": "BK-610",
        "source_dois": ["10.51224/srxiv.474", "10.51224/sportrxiv.1060"],
        "non_clinical_sports_scope_only": True,
        "declared_active": True,
        "latent_capacity": round(latent_capacity, 6),
        "q_survival_curve": [round(s, 6) for s in q_survival],
        "q4_survival_prob": round(q_survival[-1], 6),
        "q4_hazard_prob": round(hazards[-1], 6),
        "rmst_quarters": round(rmst_quarters, 6),
        "rmst_fraction": round(rmst_fraction, 6),
        "structural_decoy_prob": round(decoy_prob, 6),
        "decoy_or_4q_exit_veto": bool(veto),
    }


# ---------------------------------------------------------------------------
# 7. Split-LRT Bimodal Returner Decoy Veto (BK-502)
# ---------------------------------------------------------------------------


def evaluate_nba_split_lrt_bimodal_returner_veto(
    minute_share_samples: Sequence[float],
    *,
    alpha: float = 0.05,
    lean: str = "OVER",
) -> dict[str, Any]:
    """BK-502: Wasserman-Ramdas Universal Split-LRT Bimodal Returner Decoy Veto.

    Tests whether a returning player's minute-share distribution (minutes / 48.0)
    is a 2-component bimodal Beta mixture (decoy/minute-cap + full-go) versus
    a log-concave unimodal Beta null (Theta_0: a >= 1, b >= 1).
    """
    res = compute_wasserman_ramdas_universal_split_lrt(minute_share_samples, alpha=float(alpha))
    reject_null = bool(res.get("reject_unimodal_null", False))
    lean_norm = str(lean or "OVER").strip().upper()
    veto = reject_null and (lean_norm == "OVER")
    return {
        "kernel_id": "BK-502",
        "n_total": int(res["n_total"]),
        "n_eval_d0": int(res["n_eval_d0"]),
        "log_u_stat": float(res["log_u_stat"]),
        "u_stat_capped": float(res["u_stat_capped"]),
        "anytime_valid_p_value": float(res["anytime_valid_p_value"]),
        "threshold_1_over_alpha": float(res["threshold_1_over_alpha"]),
        "reject_unimodal_null": reject_null,
        "bimodal_decoy_veto": bool(veto),
    }


# ---------------------------------------------------------------------------
# 8. Efron-Tweedie Empirical Bayes Shrinkage (BK-03)
# ---------------------------------------------------------------------------


def apply_nba_efron_tweedie_shrinkage(
    raw_projections: Sequence[float],
    *,
    proj_se: Sequence[float] | None = None,
    prior_means: Sequence[float] | None = None,
    tweedie_kde_weight: float = 0.25,
    min_projection_floor: float = 0.0,
) -> dict[str, Any]:
    """BK-03: James-Stein + Efron-Tweedie Empirical Bayes Projection Shrinkage."""
    mu_raw = np.asarray(raw_projections, dtype=np.float64)
    n = int(mu_raw.size)
    if n == 0:
        return {
            "kernel_id": "BK-03",
            "n_players": 0,
            "shrunk_projections": [],
            "mean_shrinkage_weight": 0.0,
            "shrinkage_applied": False,
        }
    if n == 1:
        val = float(max(min_projection_floor, mu_raw[0]))
        return {
            "kernel_id": "BK-03",
            "n_players": 1,
            "shrunk_projections": [round(val, 4)],
            "mean_shrinkage_weight": 0.0,
            "shrinkage_applied": False,
        }

    se = np.maximum(0.5, np.asarray(proj_se, dtype=np.float64)) if proj_se is not None else np.maximum(1.5, 0.16 * np.maximum(4.0, mu_raw))
    if prior_means is not None:
        mu_0 = np.asarray(prior_means, dtype=np.float64)
    else:
        mu_0 = np.full(n, float(np.mean(mu_raw)), dtype=np.float64)

    resid_var = float(np.var(mu_raw - mu_0))
    mean_se2 = float(np.mean(se ** 2))
    tau2 = max(1.0, resid_var - 0.5 * mean_se2)
    w_i = (se ** 2) / (se ** 2 + tau2)

    mu_js = (1.0 - w_i) * mu_raw + w_i * mu_0

    # Bounded Gaussian-KDE Tweedie score term: se^2 * (d/dx log f(x))
    bw = max(1.0, 1.06 * float(np.std(mu_raw)) * (n ** (-0.2)))
    diff = (mu_raw[:, None] - mu_raw[None, :]) / bw
    kern = np.exp(-0.5 * (diff ** 2))
    f_hat = np.maximum(1e-12, np.mean(kern, axis=1))
    f_prime = np.mean((-diff / bw) * kern, axis=1)
    tweedie_shift = np.clip((se ** 2) * (f_prime / f_hat), -0.20 * np.maximum(4.0, mu_raw), 0.20 * np.maximum(4.0, mu_raw))

    lam = max(0.0, min(1.0, float(tweedie_kde_weight)))
    mu_eb = np.maximum(float(min_projection_floor), (1.0 - lam) * mu_js + lam * (mu_raw + tweedie_shift))

    return {
        "kernel_id": "BK-03",
        "n_players": n,
        "shrinkage_applied": True,
        "raw_mean": round(float(np.mean(mu_raw)), 4),
        "shrunk_mean": round(float(np.mean(mu_eb)), 4),
        "raw_std": round(float(np.std(mu_raw)), 4),
        "shrunk_std": round(float(np.std(mu_eb)), 4),
        "mean_shrinkage_weight": round(float(np.mean(w_i)), 4),
        "shrunk_projections": [round(float(x), 4) for x in mu_eb],
    }


# ---------------------------------------------------------------------------
# 9. 15-Day Embargoed CPCV (BK-122) & D_KS <= 0.08 Distribution-Shift Gate
# ---------------------------------------------------------------------------


def _to_date(val: date | datetime | str) -> date:
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, date):
        return val
    return datetime.fromisoformat(str(val).strip()[:10]).date()


def generate_15day_embargoed_cpcv_splits(
    sample_dates: Sequence[date | datetime | str],
    *,
    n_groups: int = 6,
    k_test_groups: int = 2,
    embargo_days: int = 15,
) -> dict[str, Any]:
    """BK-122: Combinatorial Purged Cross-Validation with >= 15-day embargo.

    Partitions chronologically ordered NBA samples into `n_groups` contiguous
    time blocks and generates all C(n_groups, k_test_groups) test folds, purging
    every training sample within `embargo_days` (default 15) of any test sample.
    """
    if n_groups < 3 or k_test_groups < 1 or k_test_groups >= n_groups:
        raise ValueError("Require 3 <= n_groups and 1 <= k_test_groups < n_groups")
    if embargo_days < 15:
        raise ValueError("embargo_days must be >= 15 for NBA wave2 leak protection")

    dates_parsed = [_to_date(d) for d in sample_dates]
    n = len(dates_parsed)
    if n < n_groups:
        raise ValueError("sample_dates length must be >= n_groups")

    order = np.argsort(np.array([d.toordinal() for d in dates_parsed], dtype=np.int64), kind="mergesort")
    ordinals = np.array([dates_parsed[i].toordinal() for i in order], dtype=np.int64)
    group_chunks = np.array_split(np.arange(n), n_groups)

    splits: list[dict[str, Any]] = []
    min_gap_observed: int | None = None

    for test_g_tuple in combinations(range(n_groups), k_test_groups):
        test_pos = np.concatenate([group_chunks[g] for g in test_g_tuple])
        test_ords = ordinals[test_pos]

        # Purge/embargo: exclude any train index within `embargo_days` of any test date
        train_mask = np.ones(n, dtype=bool)
        train_mask[test_pos] = False
        for t_ord in np.unique(test_ords):
            train_mask &= np.abs(ordinals - t_ord) >= int(embargo_days)

        train_pos = np.where(train_mask)[0]
        train_idx = [int(order[p]) for p in train_pos]
        test_idx = [int(order[p]) for p in test_pos]

        if train_pos.size > 0 and test_pos.size > 0:
            gap = int(np.min(np.abs(ordinals[train_pos, None] - test_ords[None, :])))
            min_gap_observed = gap if min_gap_observed is None else min(min_gap_observed, gap)

        splits.append(
            {
                "test_groups": list(test_g_tuple),
                "train_indices": train_idx,
                "test_indices": test_idx,
                "n_train": len(train_idx),
                "n_test": len(test_idx),
            }
        )

    return {
        "kernel_id": "BK-122",
        "n_samples": n,
        "n_groups": int(n_groups),
        "k_test_groups": int(k_test_groups),
        "embargo_days": int(embargo_days),
        "n_splits": len(splits),
        "min_gap_days_observed": min_gap_observed,
        "embargo_verified": bool(min_gap_observed is None or min_gap_observed >= int(embargo_days)),
        "splits": splits,
    }


def evaluate_ks_distribution_shift_gate(
    reference_values: Sequence[float],
    current_values: Sequence[float],
    *,
    max_d_ks: float = 0.08,
) -> dict[str, Any]:
    """Two-sample Kolmogorov-Smirnov distribution-shift gate (D_KS <= 0.08)."""
    ref = np.asarray(reference_values, dtype=np.float64)
    cur = np.asarray(current_values, dtype=np.float64)
    if ref.size < 2 or cur.size < 2:
        raise ValueError("Both reference_values and current_values require >= 2 samples")
    if np.any(~np.isfinite(ref)) or np.any(~np.isfinite(cur)):
        raise ValueError("Inputs must be finite")

    ks_res = stats.ks_2samp(ref, cur, method="asymp")
    d_ks = float(ks_res.statistic)
    p_val = float(ks_res.pvalue)
    passed = d_ks <= float(max_d_ks)

    return {
        "d_ks": round(d_ks, 6),
        "p_value": round(p_val, 6),
        "max_d_ks_threshold": float(max_d_ks),
        "passed": bool(passed),
        "shift_quarantined": not bool(passed),
    }
