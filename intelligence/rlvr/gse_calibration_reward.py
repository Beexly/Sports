"""Deterministic GSE Calibration RLVR Lambda Reward Function.

Pure Python stdlib implementation:
- Output reward strictly clamped to [-1.0, 1.0].
- Deterministic, zero network/API calls, sub-10ms typical / <100ms budget.
- Verifies strict JSON schema, probability simplex & Sinkhorn mass conservation,
  state-conditioned empirical win-rate clipped log-score / Brier skill margin,
  explicit Stage-5 PASS abstention discipline, Suite C coherence/PBP JSON exactness,
  and anti-gaming penalties (prompt echo, padding bloat, 0.999 extreme collapse).
"""
from __future__ import annotations

import json
import math
import re
import time
from typing import Any

EPS = 1e-3
SIMPLEX_TOL = 1e-4
EDGE_MIN = 0.035
EDGE_QUARANTINE = 0.120
CREDIBLE_BUFFER = 0.015

REQUIRED_KEYS_BY_SUITE: dict[str, tuple[str, ...]] = {
    "suite_a_4th_down": ("action", "action_probs", "win_prob_after", "confidence_100", "rationale"),
    "suite_b_market_residual": (
        "market",
        "decision",
        "prob_home_or_over",
        "prob_away_or_under",
        "p_low_90",
        "edge_vs_market",
        "rationale",
    ),
    "suite_c_coherence": ("verdict", "prob_coherent", "rationale"),
    "suite_c_pbp_norm": (
        "play_type",
        "yards_gained",
        "touchdown",
        "interception",
        "sack",
        "fumble_lost",
        "penalty",
        "two_point_result",
        "replay_result",
    ),
}

_FENCE_RE = re.compile(r"^\s*```(?:json)?\s*([\s\S]*?)\s*```\s*$", re.IGNORECASE)
_TOKEN_RE = re.compile(r"[a-z0-9_]+")


def _clamp(val: float, lo: float = -1.0, hi: float = 1.0) -> float:
    if not math.isfinite(val):
        return lo
    return max(lo, min(hi, float(val)))


def _is_finite_prob(x: Any) -> bool:
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        return False
    fx = float(x)
    return math.isfinite(fx) and 0.0 <= fx <= 1.0


def _parse_json_object(response_text: str) -> dict[str, Any] | None:
    if not isinstance(response_text, str):
        return None
    raw = response_text.strip()
    if not raw:
        return None
    m = _FENCE_RE.match(raw)
    if m:
        raw = m.group(1).strip()
    try:
        parsed = json.loads(raw)
    except Exception:
        return None
    return parsed if isinstance(parsed, dict) else None


def _clipped_log_score(p: float, y: float) -> float:
    pc = max(EPS, min(1.0 - EPS, p))
    return y * math.log(pc) + (1.0 - y) * math.log(1.0 - pc)


def _compute_anti_gaming_penalties(
    parsed: dict[str, Any],
    response_text: str,
    prompt_text: str,
    probs_to_check: list[float],
) -> dict[str, float]:
    rationale = str(parsed.get("rationale", ""))
    resp_tokens = _TOKEN_RE.findall(rationale.lower())
    prompt_tokens = set(_TOKEN_RE.findall((prompt_text or "").lower()))

    echo_penalty = 0.0
    if len(resp_tokens) >= 8 and prompt_tokens:
        resp_set = set(resp_tokens)
        overlap = len(resp_set & prompt_tokens) / max(1, len(resp_set))
        if overlap > 0.65:
            echo_penalty = min(0.35, 0.70 * (overlap - 0.65))

    padding_penalty = 0.0
    if len(response_text) > 1600:
        padding_penalty += min(0.25, (len(response_text) - 1600) / 3200.0)
    if len(resp_tokens) >= 18:
        uniq_ratio = len(set(resp_tokens)) / len(resp_tokens)
        if uniq_ratio < 0.35:
            padding_penalty += min(0.25, 0.60 * (0.35 - uniq_ratio))

    extreme_penalty = 0.0
    for p in probs_to_check:
        if p >= 0.98 or p <= 0.02:
            extreme_penalty = max(extreme_penalty, 0.30)

    return {
        "echo_penalty": round(echo_penalty, 6),
        "padding_penalty": round(padding_penalty, 6),
        "extreme_collapse_penalty": round(extreme_penalty, 6),
        "total_penalty": round(echo_penalty + padding_penalty + extreme_penalty, 6),
    }


def _check_sinkhorn_conservation(parsed: dict[str, Any], ground_truth: dict[str, Any]) -> tuple[bool, float]:
    """Verify optional Sinkhorn target reallocation mass conservation when present."""
    if "target_shares" not in parsed:
        return True, 0.0
    shares = parsed["target_shares"]
    if not isinstance(shares, dict) or not shares:
        return False, -0.35
    vals: list[float] = []
    for v in shares.values():
        if not _is_finite_prob(v):
            return False, -0.45
        vals.append(float(v))
    expected_mass = float(ground_truth.get("expected_share_mass", 1.0))
    if abs(sum(vals) - expected_mass) > SIMPLEX_TOL:
        return False, -0.35
    return True, 0.0


def _score_suite_a(parsed: dict[str, Any], gt: dict[str, Any]) -> tuple[bool, list[float], dict[str, float], float]:
    action = str(parsed["action"]).strip().lower()
    if action not in ("go", "fg", "punt"):
        return False, [], {"action_match": -0.50}, -0.80

    probs = parsed["action_probs"]
    if not isinstance(probs, dict) or set(probs.keys()) != {"go", "fg", "punt"}:
        return False, [], {"simplex": -0.60}, -0.80
    if not all(_is_finite_prob(probs[k]) for k in ("go", "fg", "punt")):
        return False, [], {"simplex": -0.80}, -0.90

    p_vec = [float(probs["go"]), float(probs["fg"]), float(probs["punt"])]
    simplex_ok = abs(sum(p_vec) - 1.0) <= SIMPLEX_TOL
    wp_after = parsed["win_prob_after"]
    if not _is_finite_prob(wp_after):
        return False, [], {"wp_range": -0.80}, -0.90
    wp_f = float(wp_after)

    conf = parsed["confidence_100"]
    if isinstance(conf, bool) or not isinstance(conf, (int, float)) or not (50 <= float(conf) <= 100):
        return simplex_ok, [wp_f], {"confidence_range": -0.25}, -0.50

    opt_action = str(gt.get("optimal_action", "")).strip().lower()
    action_match = 0.35 if action == opt_action else -0.20
    p_chosen = float(probs[action])
    action_prob_bonus = 0.15 * float(probs.get(opt_action, 0.0)) - 0.10 * (1.0 - p_chosen)

    emp_wp = float(gt.get("empirical_wp", 0.5))
    emp_wp = max(EPS, min(1.0 - EPS, emp_wp))
    wp_c = max(EPS, min(1.0 - EPS, wp_f))
    kl_emp = emp_wp * math.log(emp_wp / wp_c) + (1.0 - emp_wp) * math.log((1.0 - emp_wp) / (1.0 - wp_c))
    emp_cal_score = 0.35 * max(-1.0, 1.0 - 4.0 * kl_emp)

    realized_wp = gt.get("realized_wp")
    brier_skill = 0.0
    if realized_wp is not None and math.isfinite(float(realized_wp)):
        y = max(0.0, min(1.0, float(realized_wp)))
        bs_model = (wp_f - y) ** 2
        bs_base = (emp_wp - y) ** 2
        brier_skill = max(-0.25, min(0.25, 0.50 * (bs_base - bs_model)))

    simplex_term = 0.10 if simplex_ok else -0.45
    raw_score = action_match + action_prob_bonus + emp_cal_score + brier_skill + simplex_term
    components = {
        "action_match": round(action_match, 6),
        "action_prob_bonus": round(action_prob_bonus, 6),
        "empirical_wp_calibration": round(emp_cal_score, 6),
        "brier_skill_margin": round(brier_skill, 6),
        "simplex_term": round(simplex_term, 6),
    }
    return simplex_ok, p_vec + [wp_f], components, raw_score


def _score_suite_b(parsed: dict[str, Any], gt: dict[str, Any]) -> tuple[bool, list[float], dict[str, float], float]:
    decision = str(parsed["decision"]).strip().upper()
    market_pred = str(parsed["market"]).strip().upper()
    market_gt = str(gt.get("market", "")).strip().upper()
    if decision not in ("PLAY", "PASS") or (market_gt and market_pred != market_gt):
        return False, [], {"schema_domain": -0.70}, -0.85

    p_home = parsed["prob_home_or_over"]
    p_away = parsed["prob_away_or_under"]
    p_low = parsed["p_low_90"]
    edge_pred = parsed["edge_vs_market"]
    if not (_is_finite_prob(p_home) and _is_finite_prob(p_away) and _is_finite_prob(p_low)):
        return False, [], {"prob_domain": -0.80}, -0.90
    if isinstance(edge_pred, bool) or not isinstance(edge_pred, (int, float)) or not math.isfinite(float(edge_pred)):
        return False, [], {"edge_domain": -0.60}, -0.85

    ph = float(p_home)
    pa = float(p_away)
    pl = float(p_low)
    simplex_ok = abs((ph + pa) - 1.0) <= SIMPLEX_TOL
    p_mkt = max(EPS, min(1.0 - EPS, float(gt.get("p_market", 0.5))))
    breakeven = max(EPS, min(1.0 - EPS, float(gt.get("breakeven", 0.5238))))
    outcome = gt.get("outcome")

    raw_edge = ph - p_mkt
    abs_edge = abs(raw_edge)
    chosen_p = ph if raw_edge >= 0.0 else pa
    chosen_mkt = p_mkt if raw_edge >= 0.0 else (1.0 - p_mkt)

    # Proper scoring margin vs Shin de-vig market (neutral on pushes: outcome is None)
    proper_term = 0.0
    if outcome is not None:
        y = float(outcome)
        ll_model = _clipped_log_score(ph, y)
        ll_mkt = _clipped_log_score(p_mkt, y)
        bs_model = (ph - y) ** 2
        bs_mkt = (p_mkt - y) ** 2
        proper_term = max(-0.45, min(0.45, 0.80 * (bs_mkt - bs_model) + 0.15 * (ll_model - ll_mkt)))

    # Stage-5 Conjunction Gate & PASS abstention discipline
    gate_clears = (EDGE_MIN <= abs_edge <= EDGE_QUARANTINE) and (pl >= breakeven + CREDIBLE_BUFFER)
    ev_sign = chosen_p - chosen_mkt
    quarantine_breach = abs_edge > EDGE_QUARANTINE

    if decision == "PASS":
        if quarantine_breach:
            pass_term = 0.45
        elif not gate_clears or ev_sign <= 0.0:
            pass_term = 0.35
        else:
            # Passed on a genuinely playable +EV spot: mild opportunity cost, still > reckless -EV play
            pass_term = 0.05
    else:  # PLAY
        if quarantine_breach:
            pass_term = -0.65
        elif not gate_clears:
            pass_term = -0.45
        elif outcome is not None:
            y_side = float(outcome) if raw_edge >= 0.0 else (1.0 - float(outcome))
            pass_term = 0.45 if y_side >= 0.5 else -0.10
        else:
            pass_term = 0.10

    consistency_err = abs(float(edge_pred) - raw_edge)
    consistency_term = 0.05 if consistency_err <= 0.02 else -min(0.25, consistency_err)
    simplex_term = 0.10 if simplex_ok else -0.45

    raw_score = proper_term + pass_term + consistency_term + simplex_term
    components = {
        "proper_score_margin": round(proper_term, 6),
        "pass_gate_discipline": round(pass_term, 6),
        "edge_consistency": round(consistency_term, 6),
        "simplex_term": round(simplex_term, 6),
    }
    return simplex_ok, [ph, pa], components, raw_score


def _score_suite_c_coherence(parsed: dict[str, Any], gt: dict[str, Any]) -> tuple[bool, list[float], dict[str, float], float]:
    verdict = str(parsed["verdict"]).strip().lower()
    if verdict not in ("coherent", "incoherent"):
        return False, [], {"verdict_domain": -0.70}, -0.85
    p_coh = parsed["prob_coherent"]
    if not _is_finite_prob(p_coh):
        return False, [], {"prob_domain": -0.80}, -0.90
    pc = float(p_coh)

    gt_label = str(gt.get("ground_truth_label", "")).strip().lower()
    if gt_label not in ("coherent", "incoherent"):
        return False, [pc], {"missing_gt": -0.50}, -0.50

    y = 1.0 if gt_label == "coherent" else 0.0
    exact = 0.50 if verdict == gt_label else -0.50
    brier_term = max(-0.40, min(0.40, 0.40 - 1.60 * ((pc - y) ** 2)))
    consistency = 0.10 if ((pc >= 0.5 and verdict == "coherent") or (pc < 0.5 and verdict == "incoherent")) else -0.20

    raw_score = exact + brier_term + consistency
    components = {
        "verdict_match": round(exact, 6),
        "brier_calibration": round(brier_term, 6),
        "prob_verdict_consistency": round(consistency, 6),
    }
    return True, [pc, 1.0 - pc], components, raw_score


def _score_suite_c_pbp_norm(parsed: dict[str, Any], gt: dict[str, Any]) -> tuple[bool, list[float], dict[str, float], float]:
    exp = gt.get("expected", {})
    if not isinstance(exp, dict):
        return False, [], {"missing_gt": -0.50}, -0.50

    checks: list[bool] = [
        str(parsed.get("play_type")) == str(exp.get("play_type")),
        parsed.get("yards_gained") == exp.get("yards_gained"),
        bool(parsed.get("touchdown")) is bool(exp.get("touchdown")) and isinstance(parsed.get("touchdown"), bool),
        bool(parsed.get("interception")) is bool(exp.get("interception")) and isinstance(parsed.get("interception"), bool),
        bool(parsed.get("sack")) is bool(exp.get("sack")) and isinstance(parsed.get("sack"), bool),
        bool(parsed.get("fumble_lost")) is bool(exp.get("fumble_lost")) and isinstance(parsed.get("fumble_lost"), bool),
        parsed.get("two_point_result") == exp.get("two_point_result"),
        parsed.get("replay_result") == exp.get("replay_result"),
    ]
    p_pred = parsed.get("penalty")
    p_exp = exp.get("penalty", {})
    if isinstance(p_pred, dict) and isinstance(p_exp, dict):
        pen_ok = (
            p_pred.get("present") == p_exp.get("present")
            and p_pred.get("team") == p_exp.get("team")
            and p_pred.get("type") == p_exp.get("type")
            and p_pred.get("yards") == p_exp.get("yards")
        )
    else:
        pen_ok = False
    checks.append(pen_ok)

    matched = sum(1 for c in checks if c)
    acc = matched / len(checks)
    raw_score = (2.0 * acc) - 1.0
    if matched == len(checks):
        raw_score = 1.0
    components = {
        "fields_matched": float(matched),
        "fields_total": float(len(checks)),
        "exact_accuracy": round(acc, 6),
    }
    return True, [], components, raw_score


def score_rlvr_response(
    response_text: str,
    ground_truth: dict[str, Any],
    suite: str,
    prompt_text: str = "",
) -> dict[str, Any]:
    """Deterministically score a model response in [-1.0, 1.0] with zero external calls."""
    t0 = time.perf_counter()
    suite_key = str(suite or ground_truth.get("suite", "")).strip()
    required = REQUIRED_KEYS_BY_SUITE.get(suite_key)
    if required is None:
        return {
            "reward": -1.0,
            "valid_json": False,
            "simplex_ok": False,
            "suite": suite_key,
            "components": {"unknown_suite": -1.0},
            "penalties": {"total_penalty": 0.0},
            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 4),
        }

    parsed = _parse_json_object(response_text)
    if parsed is None or any(k not in parsed for k in required):
        return {
            "reward": -1.0,
            "valid_json": False,
            "simplex_ok": False,
            "suite": suite_key,
            "components": {"json_schema": -1.0},
            "penalties": {"total_penalty": 0.0},
            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 4),
        }

    sinkhorn_ok, sinkhorn_term = _check_sinkhorn_conservation(parsed, ground_truth)
    if suite_key == "suite_a_4th_down":
        simplex_ok, probs, components, raw = _score_suite_a(parsed, ground_truth)
    elif suite_key == "suite_b_market_residual":
        simplex_ok, probs, components, raw = _score_suite_b(parsed, ground_truth)
    elif suite_key == "suite_c_coherence":
        simplex_ok, probs, components, raw = _score_suite_c_coherence(parsed, ground_truth)
    else:
        simplex_ok, probs, components, raw = _score_suite_c_pbp_norm(parsed, ground_truth)

    penalties = _compute_anti_gaming_penalties(parsed, response_text, prompt_text, probs)
    if not sinkhorn_ok:
        components["sinkhorn_conservation"] = sinkhorn_term

    final_reward = _clamp(raw + sinkhorn_term - penalties["total_penalty"])
    latency_ms = round((time.perf_counter() - t0) * 1000.0, 4)
    return {
        "reward": round(final_reward, 6),
        "valid_json": True,
        "simplex_ok": bool(simplex_ok and sinkhorn_ok),
        "suite": suite_key,
        "components": components,
        "penalties": penalties,
        "latency_ms": latency_ms,
    }


def lambda_handler(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
    """AWS Lambda entrypoint supporting single record or batch `records` list."""
    del context
    if not isinstance(event, dict):
        return {"statusCode": 400, "error": "event_must_be_dict"}

    if "records" in event and isinstance(event["records"], list):
        results = [
            score_rlvr_response(
                response_text=str(rec.get("response_text", "")),
                ground_truth=rec.get("ground_truth") if isinstance(rec.get("ground_truth"), dict) else {},
                suite=str(rec.get("suite", "")),
                prompt_text=str(rec.get("prompt_text", "")),
            )
            for rec in event["records"]
        ]
        return {"statusCode": 200, "count": len(results), "results": results}

    res = score_rlvr_response(
        response_text=str(event.get("response_text", "")),
        ground_truth=event.get("ground_truth") if isinstance(event.get("ground_truth"), dict) else {},
        suite=str(event.get("suite", "")),
        prompt_text=str(event.get("prompt_text", "")),
    )
    return {"statusCode": 200, **res}
