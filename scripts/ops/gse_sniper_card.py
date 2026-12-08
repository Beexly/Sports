"""
Sniper 5 Hard Conjunction Gate, Weekly Regress Kill-Switch & Portfolio Card Builder.

Strict rules:
- Max 3-8 official NFL plays per week, max 1 play per game.
- Zero blanket market bans: every market (sides, totals, 1Q, Passing Yards, FG Made, etc.) is judged
  strictly on calibrated probability, de-vigged fair edge, fresh live roster/inactives, posterior
  lower-90 CI buffer, divergence-spike check, and weekly regress kill-switch.
- Quarantines suspicious >12% claimed Pinnacle/sharp edge spikes (stale-prior / missing-injury traps).
- Enforces DropConnect 90% posterior lower bound `p_low_90 > market_implied_prob + min_ev_buffer`.
- Weekly Regress Kill-Switch: if rolling Sniper units <= -5.0u OR 30-day CLV < 0,
  bottom-up Sniper flips to PASS_KILL_SWITCH_ACTIVE while Engine A (/ev) stays live.
- Never emits an unlocked card unless walk-forward proof is verified positive.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime, timezone
import json
from pathlib import Path
import re
from typing import Any, Dict, List, Optional, Tuple


REPO_ROOT = Path(__file__).resolve().parents[2]
ACTIVE_CARD_PATH = REPO_ROOT / "data" / "published" / "active_sniper_card.json"

BANNED_MARKET_PATTERNS: List[re.Pattern[str]] = []


def american_odds_to_breakeven(american_odds: float) -> float:
    if american_odds == 0:
        return 0.5
    if american_odds < 0:
        return (-american_odds) / (-american_odds + 100.0)
    return 100.0 / (american_odds + 100.0)


def evaluate_weekly_regress_kill_switch(
    rolling_units: float,
    clv_30d: float,
    unit_floor: float = -5.0,
) -> Dict[str, Any]:
    """
    Operational Guardrail #3:
    If rolling Sniper 5 units <= -5.0u or 30-day realized CLV < 0,
    flip bottom-up Sniper 5 to PASS-only while keeping Engine A (/ev) live.
    """
    breaches: List[str] = []
    if rolling_units <= unit_floor:
        breaches.append(f"ROLLING_UNITS_BREACH:{rolling_units:.2f}<={unit_floor:.2f}")
    if clv_30d < 0.0:
        breaches.append(f"NEGATIVE_30D_CLV:{clv_30d:.4f}<0")
    return {
        "triggered": len(breaches) > 0,
        "breaches": breaches,
        "rolling_units": round(float(rolling_units), 4),
        "clv_30d": round(float(clv_30d), 4),
        "unit_floor": unit_floor,
    }


@dataclass
class SniperCandidate:
    game_id: str
    matchup: str
    market: str
    selection: str
    american_odds: float
    p_mean: float
    p_low_90: float
    p_high_90: float
    market_fair_prob: float
    catalyzed_under: bool = False
    roster_fresh_verified: bool = True
    environment: str = "outdoor"
    lesson_vetoes: Tuple[str, ...] = ()
    cross_layer_ci_penalty: float = 0.0
    sharp_market_source: str = "generic"
    independent_confirmed_signals: int = 1
    rush_scheme_stress_tested: bool = True
    opposite_american_odds: Optional[float] = None
    pit_ledger_adapted: bool = True
    model_family_probs: Optional[Tuple[float, ...]] = None
    fair_gamble_cert_passed: bool = True
    credal_relative_likelihood_low: Optional[float] = None
    jev_readout_confidence: Optional[float] = None
    jev_escalation_threshold: float = 0.85
    jev_overreasoning_tokens: Optional[int] = None
    jev_evidence_grounded: bool = True
    arbitrage_violation_max: float = 0.0
    logical_consistency_events: Optional[Dict[str, float]] = None
    evidence_noul_p_insufficient: Optional[float] = None


def evaluate_sniper_candidate(
    cand: SniperCandidate,
    max_claimed_edge: float = 0.12,
    min_low_ci_edge: float = 0.015,
    pinnacle_max_claimed_edge: float = 0.04,
) -> Dict[str, Any]:
    reasons: List[str] = []

    if not cand.roster_fresh_verified:
        reasons.append("QUARANTINE_STALE_ROSTER")

    if not cand.pit_ledger_adapted:
        reasons.append("QUARANTINE_NON_ADAPTED_CALIBRATION")

    if not cand.fair_gamble_cert_passed:
        reasons.append("QUARANTINE_FAIR_GAMBLE_REGRET")

    if float(cand.arbitrage_violation_max or 0.0) > 0.02:
        reasons.append(
            f"QUARANTINE_FORECASTER_ARBITRAGE:{float(cand.arbitrage_violation_max):.4f}>0.0200"
        )

    jev_escalation_gate: Optional[Dict[str, Any]] = None
    if cand.jev_readout_confidence is not None:
        from intelligence.jev.jev_typed_decision_and_escalation_gate import (
            evaluate_jev_accept_or_escalate,
        )

        conf = min(1.0, max(0.0, float(cand.jev_readout_confidence)))
        jev_escalation_gate = evaluate_jev_accept_or_escalate(
            probs_fwd=[conf, 1.0 - conf],
            threshold=float(cand.jev_escalation_threshold),
        )
        if jev_escalation_gate["action"] == "ESCALATE_FRONTIER":
            reasons.append(
                f"ESCALATE_JEV_LOW_CONFIDENCE:{conf:.4f}<{float(cand.jev_escalation_threshold):.4f}"
            )

    if cand.opposite_american_odds is not None:
        from intelligence.calibration.pit_decision_ledger_and_devig_brier import (
            american_to_raw_implied,
            devig_odds_to_simplex,
        )

        raw_side = float(american_to_raw_implied(cand.american_odds))
        raw_opp = float(american_to_raw_implied(cand.opposite_american_odds))
        q_fair_2way = float(devig_odds_to_simplex([raw_side, raw_opp], method="power")[0])
        if abs(float(cand.market_fair_prob) - q_fair_2way) > 0.015:
            reasons.append(
                f"QUARANTINE_UNDEVIGGED_MARKET_PROB:{float(cand.market_fair_prob):.4f}!=devig({q_fair_2way:.4f})"
            )

    for veto in cand.lesson_vetoes or ():
        v_clean = str(veto).strip()
        if v_clean:
            reasons.append(f"VETO_LESSON_FIREWALL:{v_clean}")

    claimed_edge = cand.p_mean - cand.market_fair_prob
    if claimed_edge > max_claimed_edge:
        reasons.append(f"QUARANTINE_EXTREME_DIVERGENCE:{claimed_edge:.4f}>{max_claimed_edge:.4f}")

    if (
        str(cand.sharp_market_source).strip().lower() == "pinnacle"
        and claimed_edge > pinnacle_max_claimed_edge
        and not (
            int(cand.independent_confirmed_signals) >= 2
            and bool(cand.rush_scheme_stress_tested)
        )
    ):
        reasons.append(
            f"QUARANTINE_PINNACLE_DRIFT:{claimed_edge:.4f}>{pinnacle_max_claimed_edge:.4f}"
        )

    breakeven = american_odds_to_breakeven(cand.american_odds)
    credal_gate: Optional[Dict[str, Any]] = None
    if cand.model_family_probs is not None and len(cand.model_family_probs) >= 2:
        from intelligence.calibration.fair_gamble_kelly_credal_evaluator import (
            evaluate_credal_ambiguity_and_compendium_gate,
        )

        credal_gate = evaluate_credal_ambiguity_and_compendium_gate(
            family_probs=cand.model_family_probs,
            breakeven_prob=breakeven,
        )
        if not credal_gate["approved_by_credal_gate"]:
            reasons.append(
                f"QUARANTINE_CREDAL_AMBIGUITY:{credal_gate['credal_lower']:.4f}<{breakeven:.4f}"
            )

    overreasoning_haircut = 0.0
    if cand.jev_overreasoning_tokens is not None and not bool(cand.jev_evidence_grounded):
        from intelligence.jev.jev_typed_decision_and_escalation_gate import (
            compute_overreasoning_calibration_penalty,
        )

        over_res = compute_overreasoning_calibration_penalty(
            raw_prob=float(cand.p_mean),
            reasoning_tokens=int(cand.jev_overreasoning_tokens),
            evidence_grounded=False,
        )
        overreasoning_haircut = float(over_res["confidence_haircut"])

    ci_penalty = max(0.0, float(cand.cross_layer_ci_penalty or 0.0)) + overreasoning_haircut
    effective_p_low_90 = max(0.0, cand.p_low_90 - ci_penalty)
    conservative_edge_vs_vig = effective_p_low_90 - breakeven
    if conservative_edge_vs_vig < min_low_ci_edge:
        reasons.append(f"FAIL_DROPCONNECT_CI_GATE:{effective_p_low_90:.4f}<{breakeven + min_low_ci_edge:.4f}")

    if cand.credal_relative_likelihood_low is not None:
        credal_eff_low = max(0.0, float(cand.credal_relative_likelihood_low) - ci_penalty)
        if credal_eff_low - breakeven < min_low_ci_edge:
            reasons.append(
                f"FAIL_LOHR_CREDAL_RL_GATE:{credal_eff_low:.4f}<{breakeven + min_low_ci_edge:.4f}"
            )

    if cand.logical_consistency_events or cand.evidence_noul_p_insufficient is not None:
        from intelligence.calibration.jev_policy_and_consistency_kernels import (
            audit_logical_consistency_arbitrage,
            evaluate_snap_loop_and_evidence_gate,
        )

        if cand.logical_consistency_events:
            arb = audit_logical_consistency_arbitrage(cand.logical_consistency_events)
            if not arb["arbitrage_pass"]:
                reasons.append(f"QUARANTINE_LOGICAL_ARBITRAGE:{arb['violations'][0]}")
        if cand.evidence_noul_p_insufficient is not None:
            ev_gate = evaluate_snap_loop_and_evidence_gate(
                action_history=(),
                current_state_hash=cand.game_id,
                evidence_noul_p_insufficient=cand.evidence_noul_p_insufficient,
            )
            if not ev_gate["allow_continue"]:
                reasons.append(f"QUARANTINE_{ev_gate['reasons'][0]}")

    return {
        "approved": len(reasons) == 0,
        "reasons": reasons,
        "claimed_edge": round(claimed_edge, 4),
        "breakeven_prob": round(breakeven, 4),
        "effective_p_low_90": round(effective_p_low_90, 4),
        "cross_layer_ci_penalty": round(ci_penalty, 4),
        "overreasoning_haircut": round(overreasoning_haircut, 4),
        "conservative_edge_vs_vig": round(conservative_edge_vs_vig, 4),
        "credal_gate": credal_gate,
        "jev_escalation_gate": jev_escalation_gate,
    }


def build_sniper_card(
    candidates: List[SniperCandidate],
    walkforward_verified: bool,
    walkforward_summary: Dict[str, Any],
    max_weekly_plays: int = 8,
    min_weekly_plays: int = 3,
    rolling_units: float = 0.0,
    clv_30d: float = 0.0,
    output_path: Path = ACTIVE_CARD_PATH,
    beuoy_ensemble_seq: Optional[Any] = None,
    fair_gamble_history: Optional[Tuple[Any, Any]] = None,
) -> Dict[str, Any]:
    now_iso = datetime.now(timezone.utc).isoformat()
    kill_switch = evaluate_weekly_regress_kill_switch(rolling_units=rolling_units, clv_30d=clv_30d)
    scored: List[Dict[str, Any]] = []
    quarantined: List[Dict[str, Any]] = []

    for c in candidates:
        verdict = evaluate_sniper_candidate(c)
        row = {
            **asdict(c),
            **verdict,
        }
        if verdict["approved"]:
            scored.append(row)
        else:
            quarantined.append(row)

    scored.sort(key=lambda r: r["conservative_edge_vs_vig"], reverse=True)
    selected: List[Dict[str, Any]] = []
    seen_games = set()
    for row in scored:
        if row["game_id"] in seen_games:
            continue
        selected.append(row)
        seen_games.add(row["game_id"])
        if len(selected) >= max_weekly_plays:
            break

    unlocked = bool((not kill_switch["triggered"]) and walkforward_verified and len(selected) >= 1)
    if kill_switch["triggered"]:
        status = "PASS_KILL_SWITCH_ACTIVE"
    elif unlocked:
        status = "ACTIVE"
    elif walkforward_verified and len(selected) == 0:
        status = "PASS_NO_QUALIFYING_EDGE"
    else:
        status = "PASS_WALKFORWARD_PENDING"

    beuoy_consensus = None
    fair_gamble_audit = None
    if beuoy_ensemble_seq is not None:
        from intelligence.calibration.fair_gamble_kelly_credal_evaluator import (
            evaluate_beuoy_bayesian_kelly_consensus,
        )

        beuoy_consensus = evaluate_beuoy_bayesian_kelly_consensus(beuoy_ensemble_seq)
    if fair_gamble_history is not None:
        from intelligence.calibration.fair_gamble_kelly_credal_evaluator import (
            evaluate_fair_gamble_regret_and_calibration,
        )

        fg_probs, fg_outcomes = fair_gamble_history
        fair_gamble_audit = evaluate_fair_gamble_regret_and_calibration(fg_probs, fg_outcomes)

    payload = {
        "schema": "gse.sniper5_card.v1",
        "generated_utc": now_iso,
        "status": status,
        "unlocked": unlocked,
        "max_weekly_plays": max_weekly_plays,
        "target_range": f"{min_weekly_plays}-{max_weekly_plays}",
        "kill_switch": kill_switch,
        "walkforward_summary": walkforward_summary,
        "beuoy_consensus": beuoy_consensus,
        "fair_gamble_audit": fair_gamble_audit,
        "plays": selected if unlocked else [],
        "quarantined_count": len(quarantined),
        "quarantined_reasons_sample": [q["reasons"] for q in quarantined[:8]],
        "public_message": (
            "Sniper 5 card active (walk-forward verified)."
            if unlocked
            else (
                "Bottom-up NFL Sniper 5 paused automatically by weekly drawdown/CLV kill-switch while /ev Scanner continues live."
                if kill_switch["triggered"]
                else "Bottom-up NFL Sniper 5 is currently in PASS / walk-forward discipline mode until out-of-sample ROI clears -110 vig. Live Pro coverage uses real-time Positive-EV soft-book & pick'em lines on /ev."
            )
        ),
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload
