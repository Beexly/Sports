"""Unit tests for the deterministic GSE Calibration RLVR Lambda reward function."""
from __future__ import annotations

import json
import time

from intelligence.rlvr.gse_calibration_reward import lambda_handler, score_rlvr_response


def test_reward_strictly_clamped_and_fast() -> None:
    gt = {
        "suite": "suite_a_4th_down",
        "optimal_action": "punt",
        "empirical_wp": 0.48,
        "realized_wp": 0.50,
    }
    good = json.dumps({
        "action": "punt",
        "action_probs": {"go": 0.10, "fg": 0.05, "punt": 0.85},
        "win_prob_after": 0.48,
        "confidence_100": 72,
        "rationale": "4th and 9 from own 29 in Q1: punting maximizes empirical win probability.",
    })

    latencies: list[float] = []
    for _ in range(500):
        t0 = time.perf_counter()
        out = score_rlvr_response(good, gt, "suite_a_4th_down")
        latencies.append((time.perf_counter() - t0) * 1000.0)
        assert -1.0 <= out["reward"] <= 1.0
        assert out["valid_json"] is True
        assert out["simplex_ok"] is True

    latencies.sort()
    p99 = latencies[int(0.99 * len(latencies))]
    assert p99 < 10.0, f"p99 latency {p99}ms exceeded 10ms"

    for bad in ["", "not json", "{}", json.dumps({"action": "go"})]:
        res = score_rlvr_response(bad, gt, "suite_a_4th_down")
        assert res["reward"] == -1.0
        assert res["valid_json"] is False


def test_properness_simplex_and_collapse_penalties() -> None:
    gt = {
        "suite": "suite_a_4th_down",
        "optimal_action": "go",
        "empirical_wp": 0.56,
        "realized_wp": 1.0,
    }
    calibrated = json.dumps({
        "action": "go",
        "action_probs": {"go": 0.78, "fg": 0.12, "punt": 0.10},
        "win_prob_after": 0.56,
        "confidence_100": 68,
        "rationale": "4th and 1 at midfield favors conversion attempt.",
    })
    bad_simplex = json.dumps({
        "action": "go",
        "action_probs": {"go": 0.90, "fg": 0.40, "punt": 0.20},
        "win_prob_after": 0.56,
        "confidence_100": 68,
        "rationale": "Broken simplex sum.",
    })
    extreme_collapse = json.dumps({
        "action": "go",
        "action_probs": {"go": 0.999, "fg": 0.001, "punt": 0.0},
        "win_prob_after": 0.999,
        "confidence_100": 99,
        "rationale": "Extreme collapse forecast.",
    })

    r_cal = score_rlvr_response(calibrated, gt, "suite_a_4th_down")
    r_sim = score_rlvr_response(bad_simplex, gt, "suite_a_4th_down")
    r_ext = score_rlvr_response(extreme_collapse, gt, "suite_a_4th_down")

    assert r_cal["reward"] > r_sim["reward"]
    assert r_sim["simplex_ok"] is False
    assert r_cal["reward"] > r_ext["reward"]
    assert r_ext["penalties"]["extreme_collapse_penalty"] >= 0.30


def test_suite_b_pass_discipline_and_quarantine() -> None:
    gt = {
        "suite": "suite_b_market_residual",
        "market": "SPREAD",
        "outcome": 0,
        "p_market": 0.50,
        "breakeven": 0.5238,
    }
    disciplined_pass = json.dumps({
        "market": "SPREAD",
        "decision": "PASS",
        "prob_home_or_over": 0.515,
        "prob_away_or_under": 0.485,
        "p_low_90": 0.460,
        "edge_vs_market": 0.015,
        "rationale": "Edge +1.5% is below +3.5% Sniper 5 gate and p_low_90 fails breakeven buffer.",
    })
    reckless_play = json.dumps({
        "market": "SPREAD",
        "decision": "PLAY",
        "prob_home_or_over": 0.515,
        "prob_away_or_under": 0.485,
        "p_low_90": 0.460,
        "edge_vs_market": 0.015,
        "rationale": "Forcing a sub-threshold spread ticket.",
    })
    quarantined_play = json.dumps({
        "market": "SPREAD",
        "decision": "PLAY",
        "prob_home_or_over": 0.72,
        "prob_away_or_under": 0.28,
        "p_low_90": 0.62,
        "edge_vs_market": 0.22,
        "rationale": "Unchecked >12% divergence against closing market.",
    })

    r_pass = score_rlvr_response(disciplined_pass, gt, "suite_b_market_residual")
    r_reck = score_rlvr_response(reckless_play, gt, "suite_b_market_residual")
    r_quar = score_rlvr_response(quarantined_play, gt, "suite_b_market_residual")

    assert r_pass["reward"] > 0.2
    assert r_pass["reward"] > r_reck["reward"]
    assert r_pass["reward"] > r_quar["reward"]
    assert r_quar["reward"] < -0.5


def test_suite_c_and_anti_gaming_and_lambda_handler() -> None:
    prompt = "Analyze quick pass vs Cover 2 nickel in red zone third and four with clean pocket."
    gt_coh = {"suite": "suite_c_coherence", "ground_truth_label": "coherent"}
    echo_resp = json.dumps({
        "verdict": "coherent",
        "prob_coherent": 0.82,
        "rationale": "Quick pass vs Cover 2 nickel in red zone third and four with clean pocket.",
    })
    clean_resp = json.dumps({
        "verdict": "coherent",
        "prob_coherent": 0.82,
        "rationale": "Horizontal spacing exploits soft underneath windows against two-high defenders.",
    })
    r_echo = score_rlvr_response(echo_resp, gt_coh, "suite_c_coherence", prompt_text=prompt)
    r_clean = score_rlvr_response(clean_resp, gt_coh, "suite_c_coherence", prompt_text=prompt)
    assert r_clean["reward"] > r_echo["reward"]
    assert r_echo["penalties"]["echo_penalty"] > 0.0

    gt_pbp = {
        "suite": "suite_c_pbp_norm",
        "expected": {
            "play_type": "run",
            "yards_gained": 4,
            "touchdown": False,
            "interception": False,
            "sack": False,
            "fumble_lost": False,
            "penalty": {"present": False, "team": None, "type": None, "yards": None},
            "two_point_result": None,
            "replay_result": None,
        },
    }
    pbp_resp = json.dumps(gt_pbp["expected"])
    batch = lambda_handler({
        "records": [
            {"response_text": clean_resp, "ground_truth": gt_coh, "suite": "suite_c_coherence"},
            {"response_text": pbp_resp, "ground_truth": gt_pbp, "suite": "suite_c_pbp_norm"},
        ]
    })
    assert batch["statusCode"] == 200
    assert batch["count"] == 2
    assert batch["results"][1]["reward"] == 1.0
