"""Walk-forward OOF Stage-5 Sniper Conjunction Gate, Divergence Firewall & Joint De-Correlation.

Replaces naive linear confidence gating (`50 + 180 * edge`) with:
  1. Logit-Shift + Temperature OOF probability calibration + healthy GP Bayesian shrinkage.
  2. >1.75 SD Unexplained Market-Line Divergence Firewall (`PASS_UNEXPLAINED_DIVERGENCE`).
  3. Joint period + prop portfolio de-correlation (`|rho| <= 0.35`, max 1 side/ML period bet per matchup,
     max 1 prop per athlete) partitioned monotonically into Sniper (Tier A, <=15 plays), Standard
     (Tier B), and Research/Pass Log (Tier C).
"""
from __future__ import annotations

import math
from typing import Any, Mapping, Sequence

import numpy as np

from intelligence.calibration.oof_logit_temp_calibration import logit, sigmoid
from intelligence.math_core_bridge import (
    evaluate_crc_ess_gate,
    sinkhorn_zero_inactive_reallocate,
)
from intelligence.portfolio.correlated_card_optimizer import _pearson_corr


DEFAULT_MARKET_CALIBRATORS: dict[str, dict[str, float]] = {
    "period_spread": {"a": 0.0, "b": 0.90},
    "period_ml": {"a": 0.0, "b": 0.90},
    "period_total": {"a": 0.0, "b": 0.90},
    "prop_pass_yds": {"a": -0.04, "b": 0.78},
    "prop_rush_yds": {"a": -0.02, "b": 0.80},
    "prop_rec_yds": {"a": -0.05, "b": 0.76},
    "prop_receptions": {"a": -0.06, "b": 0.76},
    "prop_fg_made": {"a": -0.02, "b": 0.80},
    "default": {"a": -0.05, "b": 0.76},
}


def wilson_lower_bound(p_hat: float, n_eff: int = 400, z: float = 1.645) -> float:
    """90% Wilson lower confidence bound for finite simulation + OOF effective sample size."""
    p = float(np.clip(p_hat, 1e-4, 1.0 - 1e-4))
    n = max(10, int(n_eff))
    denom = 1.0 + (z * z) / n
    center = p + (z * z) / (2.0 * n)
    rad = z * math.sqrt((p * (1.0 - p) + (z * z) / (4.0 * n)) / n)
    return float(np.clip((center - rad) / denom, 0.0, 1.0))


def calibrate_stage5_probability(
    raw_prob: float,
    market_kind: str = "default",
    healthy_gp: int = 6,
    oof_calibrator: Mapping[str, Any] | None = None,
    market_fair_prob: float | None = None,
    market_blend_weight: float = 0.45,
) -> tuple[float, int]:
    """Map raw simulation frequency to OOF logit-temp + Layer-1 market anchored probability & XX/100."""
    p_raw = float(np.clip(raw_prob, 1e-4, 1.0 - 1e-4))
    params = oof_calibrator or DEFAULT_MARKET_CALIBRATORS.get(market_kind) or DEFAULT_MARKET_CALIBRATORS["default"]
    a_m = float(params.get("a", params.get("a_m", -0.05)))
    b_m = float(np.clip(float(params.get("b", params.get("b_m", 0.76))), 0.10, 1.00))
    p_cal = float(sigmoid(a_m + b_m * float(logit(p_raw))))

    # Sample-size Bayesian pull toward 0.50 when healthy_gp is thin (< 5 active starts)
    gp = max(0, int(healthy_gp))
    if gp < 5:
        w_gp = float(np.clip((gp + 1.0) / 6.0, 0.25, 1.0))
        p_cal = w_gp * p_cal + (1.0 - w_gp) * 0.50

    if market_fair_prob is not None:
        m_p = float(np.clip(market_fair_prob, 0.02, 0.98))
        w_m = float(np.clip(market_blend_weight, 0.05, 1.0))
        p_cal = m_p + w_m * (p_cal - m_p)

    p_cal = float(np.clip(p_cal, 0.02, 0.94))
    conf_int = int(np.clip(round(p_cal * 100.0), 30, 90))
    return round(p_cal, 4), conf_int


def detect_unexplained_market_divergence(
    sim_mean: float,
    market_line: float,
    empirical_sd: float,
    has_verified_catalyst: bool = False,
    sd_thresh: float = 1.75,
) -> dict[str, Any]:
    """Quarantine >1.75 SD sim-vs-market discrepancies that lack a verified injury/usage catalyst."""
    sd = max(1e-6, float(empirical_sd))
    z_div = abs(float(sim_mean) - float(market_line)) / sd
    if z_div > float(sd_thresh) and not has_verified_catalyst:
        return {
            "publishAllowed": False,
            "decision": "PASS_UNEXPLAINED_DIVERGENCE",
            "z_divergence": round(z_div, 3),
            "gate_reason": (
                f"PASS_UNEXPLAINED_DIVERGENCE: |sim {sim_mean:.1f} - line {market_line:.1f}| / SD {sd:.1f} = "
                f"{z_div:.2f} > {sd_thresh:.2f} with no verified catalyst."
            ),
        }
    return {
        "publishAllowed": True,
        "decision": "CLEAR",
        "z_divergence": round(z_div, 3),
        "gate_reason": "Divergence within empirical tolerance or catalyst-backed.",
    }


def _cand_hit_vector(
    cand: Mapping[str, Any],
    hit_vectors: Mapping[str, np.ndarray],
) -> np.ndarray | None:
    cid = str(cand.get("id") or "")
    if cid and cid in hit_vectors:
        return hit_vectors[cid]
    alt1 = f"{cand.get('matchup', '')}|{cand.get('period', '')}|{cand.get('market_family', cand.get('market', ''))}"
    if alt1 in hit_vectors:
        return hit_vectors[alt1]
    alt2 = f"{cand.get('player', cand.get('athlete', ''))}|{cand.get('market', '')}"
    if alt2 in hit_vectors:
        return hit_vectors[alt2]
    return None


def _positive_finite(value: Any) -> float | None:
    """Coerce to a finite float > 0, else None (bools and non-numerics rejected)."""
    if value is None or isinstance(value, bool):
        return None
    try:
        out = float(value)
    except (ValueError, TypeError, OverflowError):
        return None
    return out if math.isfinite(out) and out > 0.0 else None


def _is_side_period_candidate(cand: Mapping[str, Any]) -> bool:
    fam = str(cand.get("market_family") or cand.get("market") or "").lower()
    return fam in {"side", "spread", "moneyline"}


def build_sniper_and_research_cards(
    period_cands: Sequence[Mapping[str, Any]],
    prop_cands: Sequence[Mapping[str, Any]],
    hit_vectors: Mapping[str, np.ndarray],
    conformal_advisories: Mapping[str, Mapping[str, Any]] | None = None,
    max_sniper: int = 15,
    max_abs_rho: float = 0.35,
) -> dict[str, Any]:
    """Partition period + prop plays via Barber conformal check & joint |rho|<=0.35 de-correlation."""
    advisories = conformal_advisories or {}
    all_raw = [dict(c) for c in period_cands] + [dict(c) for c in prop_cands]

    eligible: list[dict[str, Any]] = []
    research_log: list[dict[str, Any]] = []

    for c in all_raw:
        matchup = str(c.get("matchup") or "")
        adv = advisories.get(matchup) or {}
        adv_verdict = str(adv.get("verdict") or "COVERED").upper()

        cal_p = float(c.get("calibrated_prob", c.get("model_prob", 0.5)))
        mkt_p = c.get("market_fair_prob", c.get("fair_prob"))
        edge = float(c.get("edge_vs_market", (cal_p - float(mkt_p)) if mkt_p is not None else 0.0))
        w_lb = float(c.get("wilson_lower_90", wilson_lower_bound(cal_p)))

        c["calibrated_prob"] = round(cal_p, 4)
        c["edge_vs_market"] = round(edge, 4)
        c["wilson_lower_90"] = round(w_lb, 4)

        if not c.get("publishAllowed", False) or mkt_p is None:
            c["publishAllowed"] = False
            c.setdefault("decision", "PASS_BELOW_THRESHOLD")
            research_log.append(c)
            continue

        if adv_verdict in {"NO_BET", "ABSTAIN", "ESS_ABSTAIN"}:
            c["publishAllowed"] = False
            c["decision"] = "PASS_CRC_ESS_ABSTAIN" if adv_verdict == "ESS_ABSTAIN" else "PASS_CONFORMAL_NO_BET"
            c["gate_reason"] = f"{c['decision']}: conformal advisory verdict={adv_verdict} for {matchup}."
            research_log.append(c)
            continue

        crc_n = c.get("calib_n", adv.get("n"))
        crc_ess = c.get("ess", adv.get("ess"))
        if crc_n is not None or crc_ess is not None:
            n_val = _positive_finite(crc_n)
            ess_val = _positive_finite(crc_ess)
            alpha_val = _positive_finite(c.get("conformal_alpha", adv.get("alpha", 0.10)))
            if n_val is None or ess_val is None or alpha_val is None:
                c["publishAllowed"] = False
                c["decision"] = "PASS_CRC_INVALID_INPUT"
                c["gate_reason"] = (
                    "PASS_CRC_INVALID_INPUT: calib_n, ess and conformal alpha must all be "
                    f"present, numeric and > 0 (calib_n={crc_n!r}, ess={crc_ess!r})."
                )
                research_log.append(c)
                continue
            crc_check = evaluate_crc_ess_gate(int(n_val), alpha_val, ess_val)
            if not crc_check["publishAllowed"]:
                c["publishAllowed"] = False
                c["decision"] = str(crc_check["decision"])
                c_hat_val = crc_check.get("c_hat")
                if isinstance(c_hat_val, (int, float)):
                    c["gate_reason"] = (
                        f"{crc_check['decision']}: n={crc_n}, ess={crc_ess}, "
                        f"c_hat={c_hat_val:.2f} > {crc_check['max_c_hat']}."
                    )
                else:
                    c["gate_reason"] = (
                        f"{crc_check['decision']}: n={crc_n}, ess={crc_ess}, "
                        f"{crc_check.get('reason', 'invalid conformal inputs')}."
                    )
                research_log.append(c)
                continue

        if edge < 0.015 or w_lb < float(mkt_p) - 0.025:
            c["publishAllowed"] = False
            c["decision"] = "PASS_WILSON_OR_EDGE_FLOOR"
            c["gate_reason"] = f"PASS_WILSON_OR_EDGE_FLOOR: edge={edge:.3f}, w_lb={w_lb:.3f} vs fair={float(mkt_p):.3f}."
            research_log.append(c)
            continue

        eligible.append(c)

    # Sort best edge & calibrated probability first
    eligible.sort(
        key=lambda x: (
            float(x.get("edge_vs_market", 0.0)),
            float(x.get("calibrated_prob", 0.5)),
        ),
        reverse=True,
    )

    approved_vecs: list[np.ndarray] = []
    side_period_games: dict[str, int] = {}
    athlete_counts: dict[str, int] = {}
    game_counts: dict[str, int] = {}

    sniper_card: list[dict[str, Any]] = []
    standard_card: list[dict[str, Any]] = []

    for c in eligible:
        matchup = str(c.get("matchup") or "")
        ath = str(c.get("player") or c.get("athlete") or "").strip().lower()

        if _is_side_period_candidate(c):
            if side_period_games.get(matchup, 0) >= 1:
                c["publishAllowed"] = False
                c["decision"] = "PASS_SINGLE_SIDE_PERIOD_CAP"
                c["gate_reason"] = f"PASS_SINGLE_SIDE_PERIOD_CAP: {matchup} already has 1 side/ML period bet."
                research_log.append(c)
                continue

        if ath and athlete_counts.get(ath, 0) >= 1:
            c["publishAllowed"] = False
            c["decision"] = "PASS_ONE_PROP_PER_ATHLETE"
            research_log.append(c)
            continue

        if game_counts.get(matchup, 0) >= 4:
            c["publishAllowed"] = False
            c["decision"] = "PASS_MAX_PLAYS_PER_GAME"
            research_log.append(c)
            continue

        hv = _cand_hit_vector(c, hit_vectors)
        corr_fail = False
        if hv is not None:
            for prev_hv in approved_vecs:
                if abs(_pearson_corr(hv, prev_hv)) > float(max_abs_rho):
                    corr_fail = True
                    break
        if corr_fail:
            c["publishAllowed"] = False
            c["decision"] = "PASS_JOINT_CORRELATION_CAP"
            c["gate_reason"] = f"PASS_JOINT_CORRELATION_CAP: pairwise |rho| > {max_abs_rho:.2f}."
            research_log.append(c)
            continue

        if _is_side_period_candidate(c):
            side_period_games[matchup] = side_period_games.get(matchup, 0) + 1
        if ath:
            athlete_counts[ath] = athlete_counts.get(ath, 0) + 1
        game_counts[matchup] = game_counts.get(matchup, 0) + 1
        if hv is not None:
            approved_vecs.append(hv)

        cal_p = float(c["calibrated_prob"])
        edge = float(c["edge_vs_market"])
        w_lb = float(c["wilson_lower_90"])
        mkt_p = float(c.get("market_fair_prob", c.get("fair_prob", 0.5)))

        is_sniper = (
            len(sniper_card) < int(max_sniper)
            and cal_p >= 0.555
            and edge >= 0.022
            and w_lb >= mkt_p - 0.015
        )
        c["publishAllowed"] = True
        if is_sniper:
            c["tier"] = "SNIPER_TIER_A"
            c["units"] = "1.0u" if (cal_p >= 0.60 and edge >= 0.055) else "0.75u"
            sniper_card.append(c)
        else:
            c["tier"] = "STANDARD_TIER_B"
            c["units"] = "0.5u"
            standard_card.append(c)

    return {
        "sniper_card": sniper_card,
        "standard_card": standard_card,
        "research_lean_log": research_log,
        "summary": {
            "sniper_count": len(sniper_card),
            "standard_count": len(standard_card),
            "research_pass_count": len(research_log),
            "max_abs_rho_cap": float(max_abs_rho),
        },
    }
