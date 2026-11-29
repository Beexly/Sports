from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.calibration.multi_sport_readiness_and_quarantine_gate import (
    evaluate_extra_sport_candidate_ticket,
    evaluate_sport_market_readiness,
)
from intelligence.calibration.proper_scoring_corpus import (
    empirical_crps,
    manokhin_csp_adaptive_quantile,
    merkle_flores_paired_score_ci,
    ranked_probability_score,
    shuffled_time_placebo_test,
    siegert_brier_decomposition,
    spiegelhalter_z_test,
)


def test_spiegelhalter_and_siegert_unbiasedness() -> None:
    rng = np.random.default_rng(7)
    p = rng.uniform(0.15, 0.85, size=500)
    y = rng.binomial(1, p).astype(np.float64)

    sp = spiegelhalter_z_test(p, y)
    assert sp["n"] == 500
    assert sp["calibrated_05"] is True

    # Degenerate constant p == 0.5 with all y == 1 must fail calibration
    sp_bad = spiegelhalter_z_test(np.full(50, 0.5), np.ones(50))
    assert sp_bad["degenerate_p_near_half"] is True
    assert sp_bad["calibrated_05"] is False

    # Monte Carlo Siegert unbiased reliability mean over calibrated forecasts should be near zero
    rels_raw = []
    rels_unb = []
    for _ in range(250):
        pm = rng.uniform(0.05, 0.95, size=200)
        ym = rng.binomial(1, pm).astype(np.float64)
        sg = siegert_brier_decomposition(pm, ym, n_bins=10)
        rels_raw.append(sg["reliability"])
        rels_unb.append(sg["reliability_unbiased"])
    assert float(np.mean(rels_unb)) < 0.0025
    assert float(np.mean(rels_unb)) < float(np.mean(rels_raw)) * 0.4


def test_merkle_flores_clustered_student_t_and_stratified_placebo() -> None:
    rng = np.random.default_rng(11)
    true_p = rng.uniform(0.25, 0.75, size=400)
    y = rng.binomial(1, true_p).astype(np.float64)
    p_base = np.full(400, 0.5)

    mf = merkle_flores_paired_score_ci(true_p, p_base, y)
    assert mf["statistically_better_brier"] is True
    assert mf["delta_brier_improvement"]["ci_low"] > 0.0

    # Duplicated clusters must inflate SE back to cluster SE (never shrink by sqrt(2))
    clusters = list(range(200)) + list(range(200))
    dup_pm = np.concatenate([true_p[:200], true_p[:200]])
    dup_pb = np.concatenate([p_base[:200], p_base[:200]])
    dup_y = np.concatenate([y[:200], y[:200]])
    mf_iid = merkle_flores_paired_score_ci(dup_pm, dup_pb, dup_y)
    mf_cls = merkle_flores_paired_score_ci(dup_pm, dup_pb, dup_y, cluster_ids=clusters)
    assert mf_cls["n_clusters"] == 200
    assert mf_cls["delta_brier_improvement"]["se"] > mf_iid["delta_brier_improvement"]["se"] * 1.2

    # Stratified placebo catches real independent signal when baseline varies
    pb_var = rng.uniform(0.20, 0.80, size=400)
    true_p2 = np.clip(pb_var + rng.normal(0.0, 0.14, size=400), 0.05, 0.95)
    y2 = rng.binomial(1, true_p2).astype(np.float64)
    pl_real = shuffled_time_placebo_test(true_p2, pb_var, y2, n_perm=100, seed=42)
    assert pl_real["beats_placebo_05"] is True

    # Pure 1D monotonic recalibration of pb_var must NOT manufacture fake placebo p<=0.05 drops
    p_1d = 1.0 / (1.0 + np.exp(-0.75 * np.log(pb_var / (1.0 - pb_var))))
    y_1d = rng.binomial(1, pb_var).astype(np.float64)
    pl_1d = shuffled_time_placebo_test(p_1d, pb_var, y_1d, n_perm=100, seed=42)
    assert abs(pl_1d["placebo_mean_gain"] - pl_1d["observed_brier_gain"]) < 0.002


def test_crps_rps_validation_and_barber_conformal_tails() -> None:
    # Scalar obs on single event works cleanly
    crps_single = empirical_crps([4.0, 4.0, 4.0], 2.0)
    assert abs(crps_single["crps_mean"] - 2.0) < 1e-6

    with pytest.raises(ValueError):
        ranked_probability_score([[-0.5, 0.5, 1.0]], [0])
    with pytest.raises(ValueError):
        ranked_probability_score([[0.2, 0.3, 0.5]], [99])

    rps = ranked_probability_score(np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]]), np.array([0, 1]))
    assert rps["rps_mean"] == 0.0

    # Barber finite-sample conformal on range(1, 21) at alpha=0.10 MUST return >= 19.0 (ceil(0.9 * 21))
    csp_exact = manokhin_csp_adaptive_quantile(list(range(1, 21)), alpha=0.10, decay=1.0)
    assert csp_exact["infinite_prediction_set"] is False
    assert csp_exact["quantile"] >= 19.0

    # Tiny decay / N_eff ~ 1.1 with alpha=0.10 must emit infinite prediction set rather than 0.5!
    csp_small = manokhin_csp_adaptive_quantile([10.0] * 9 + [0.5], alpha=0.10, decay=0.05)
    assert csp_small["infinite_prediction_set"] is True
    assert csp_small["quantile"] is None


def test_quarantine_gate_blocks_negative_ev_and_missing_eligibility() -> None:
    gate_missing = evaluate_sport_market_readiness(
        "NCAAF",
        "GAME_LINE",
        {"n_oos": 500, "walkforward_brier": 0.21, "market_baseline_brier": 0.23, "walkforward_accuracy": 0.60, "strictly_causal": True},
        {"spine_healthy": True, "spine_age_hours": 0.5, "starter_or_lineup_confirmed": True},
    )
    assert gate_missing["publish_official_picks_allowed"] is False

    tier_a_gate = evaluate_sport_market_readiness(
        "NCAAF",
        "GAME_LINE",
        {"n_oos": 500, "walkforward_brier": 0.21, "market_baseline_brier": 0.23, "walkforward_accuracy": 0.60, "strictly_causal": True, "eligible_for_play": True},
        {"spine_healthy": True, "spine_age_hours": 0.5, "starter_or_lineup_confirmed": True},
    )
    assert tier_a_gate["publish_official_picks_allowed"] is True

    # Negative-EV bet at -180 (breakeven 0.6429) with cal=0.635 MUST be blocked!
    neg_ev = evaluate_extra_sport_candidate_ticket(
        {
            "sport": "NCAAF",
            "selection": "TEAM -3.5",
            "market": "SPREAD",
            "over_odds": -180,
            "under_odds": 140,
            "market_fair_prob": 0.58,
            "calibrated_prob": 0.635,
            "n_oos": 5000,
        },
        tier_a_gate,
    )
    assert neg_ev["publishAllowed"] is False

    # Round-2 regressions: 2D/float RPS rejected, CRPS length mismatch raises, 1-cluster fails closed
    with pytest.raises(ValueError):
        ranked_probability_score([[0.2, 0.8], [0.8, 0.2]], [[0], [1]])
    with pytest.raises(ValueError):
        ranked_probability_score([[0.2, 0.8], [0.8, 0.2]], [0.5, 1.5])
    with pytest.raises(ValueError):
        empirical_crps([[1.0, 2.0], [3.0, 4.0]], [1.5])
    cls_one = merkle_flores_paired_score_ci([0.6, 0.6], [0.5, 0.5], [1, 1], cluster_ids=["g1", "g1"])
    assert cls_one["status"] == "INSUFFICIENT_CLUSTERS"
    assert cls_one["statistically_better_brier"] is False

    # Round-3 P1/P2 regressions: NaN/Inf in readiness gate MUST fail closed; non-numeric/out-of-range ticket inputs return PASS_*
    nan_gate = evaluate_sport_market_readiness(
        "NCAAF",
        "GAME_LINE",
        {"n_oos": 500, "walkforward_brier": float("nan"), "market_baseline_brier": 0.23, "walkforward_accuracy": float("nan"), "strictly_causal": True, "eligible_for_play": True},
        {"spine_healthy": True, "spine_age_hours": 0.5, "starter_or_lineup_confirmed": True},
    )
    assert nan_gate["publish_official_picks_allowed"] is False

    bad_str = evaluate_extra_sport_candidate_ticket(
        {"sport": "NCAAF", "selection": "X", "market": "SPREAD", "over_odds": "abc", "under_odds": -110, "market_fair_prob": 0.50, "calibrated_prob": 0.58},
        tier_a_gate,
    )
    assert bad_str["publishAllowed"] is False and bad_str["decision"] == "PASS_INVALID_NUMERIC_INPUTS"

    bad_prob = evaluate_extra_sport_candidate_ticket(
        {"sport": "NCAAF", "selection": "X", "market": "SPREAD", "over_odds": -110, "under_odds": -110, "market_fair_prob": 0.50, "calibrated_prob": 1.05},
        tier_a_gate,
    )
    assert bad_prob["publishAllowed"] is False and bad_prob["decision"] == "PASS_INVALID_PROBABILITY_RANGE"

    # Round-4 regressions: infinite/inconsistent p_low_90 blocked, non-numeric readiness blocked
    bad_plow_inf = evaluate_extra_sport_candidate_ticket(
        {"sport": "NCAAF", "selection": "X", "market": "SPREAD", "over_odds": -110, "under_odds": -110, "market_fair_prob": 0.50, "calibrated_prob": 0.56, "p_low_90": float("inf")},
        tier_a_gate,
    )
    assert bad_plow_inf["publishAllowed"] is False and bad_plow_inf["decision"] == "PASS_INVALID_PREDICTIVE_LOWER_BOUND"

    bad_plow_gt = evaluate_extra_sport_candidate_ticket(
        {"sport": "NCAAF", "selection": "X", "market": "SPREAD", "over_odds": -110, "under_odds": -110, "market_fair_prob": 0.50, "calibrated_prob": 0.55, "p_low_90": 0.90},
        tier_a_gate,
    )
    assert bad_plow_gt["publishAllowed"] is False and bad_plow_gt["decision"] == "PASS_INVALID_PREDICTIVE_LOWER_BOUND"

    bad_str_readiness = evaluate_sport_market_readiness(
        "NCAAF",
        "GAME_LINE",
        {"n_oos": 500, "walkforward_brier": "abc", "market_baseline_brier": 0.23, "walkforward_accuracy": 0.60, "strictly_causal": True, "eligible_for_play": True},
        {"spine_healthy": True, "spine_age_hours": 0.5, "starter_or_lineup_confirmed": True},
    )
    assert bad_str_readiness["publish_official_picks_allowed"] is False



