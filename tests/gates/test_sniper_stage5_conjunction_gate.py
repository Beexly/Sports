import math
import numpy as np
from intelligence.gates.sniper_stage5_conjunction_gate import (
    build_sniper_and_research_cards,
    calibrate_stage5_probability,
    detect_unexplained_market_divergence,
    evaluate_crc_ess_gate,
    sinkhorn_zero_inactive_reallocate,
)


def test_unexplained_divergence_quarantines_stale_rb_under():
    res = detect_unexplained_market_divergence(
        sim_mean=55.9,
        market_line=71.5,
        empirical_sd=8.0,
        has_verified_catalyst=False,
    )
    assert res["publishAllowed"] is False
    assert res["decision"] == "PASS_UNEXPLAINED_DIVERGENCE"

    # Verified injury/catalyst allows legitimate directional edges to clear
    cat_ok = detect_unexplained_market_divergence(
        sim_mean=55.9,
        market_line=71.5,
        empirical_sd=8.0,
        has_verified_catalyst=True,
    )
    assert cat_ok["publishAllowed"] is True


def test_single_game_period_stack_capped_at_one_side():
    rng = np.random.default_rng(3)
    lv_win = (rng.random(2000) < 0.35).astype(float)
    periods = [
        {
            "id": f"LV_{p}",
            "matchup": "LV@DEN",
            "market_family": "side",
            "period": p,
            "calibrated_prob": 0.66,
            "market_fair_prob": 0.50,
            "wilson_lower_90": 0.62,
            "edge_vs_market": 0.16,
            "publishAllowed": True,
        }
        for p in ("full_spread", "full_ml", "1h_spread", "1h_ml", "1q_spread")
    ]
    hvs = {c["id"]: lv_win for c in periods}
    bundle = build_sniper_and_research_cards(
        periods, [], hvs, {"LV@DEN": {"verdict": "COVERED"}}
    )
    lv_pub = [
        x
        for x in bundle["sniper_card"] + bundle["standard_card"]
        if x["matchup"] == "LV@DEN" and x["publishAllowed"]
    ]
    assert len(lv_pub) == 1


def test_oof_calibration_shrinks_overconfident_raw_prob():
    cal_p, conf_int = calibrate_stage5_probability(
        raw_prob=0.84,
        market_kind="prop_receptions",
        healthy_gp=5,
        oof_calibrator={"a": -0.18, "b": 0.72},
    )
    assert 0.55 <= cal_p <= 0.76
    assert 55 <= conf_int <= 76


def test_crc_ess_gate_abstains_on_collapsed_ess():
    ess_fail = evaluate_crc_ess_gate(n=100, alpha=0.10, ess=5.0)
    assert ess_fail["status"] == "ESS_ABSTAIN"
    assert ess_fail["publishAllowed"] is False
    assert ess_fail["order_index"] is None
    assert ess_fail["c_hat"] > 12.42

    small_fail = evaluate_crc_ess_gate(n=5, alpha=0.10, ess=5.0)
    assert small_fail["status"] == "ABSTAIN"
    assert small_fail["publishAllowed"] is False

    ok = evaluate_crc_ess_gate(n=100, alpha=0.10, ess=80.0)
    assert ok["status"] == "OK"
    assert ok["publishAllowed"] is True
    assert ok["order_index"] == 91

    cand = {
        "id": "CIN_ML_ESS_TEST",
        "matchup": "CIN@WAS",
        "market_family": "side",
        "period": "full_ml",
        "calibrated_prob": 0.64,
        "market_fair_prob": 0.52,
        "wilson_lower_90": 0.60,
        "edge_vs_market": 0.12,
        "publishAllowed": True,
    }
    bundle = build_sniper_and_research_cards(
        [cand],
        [],
        {},
        {"CIN@WAS": {"verdict": "COVERED", "n": 100, "alpha": 0.10, "ess": 5.0}},
    )
    assert len(bundle["sniper_card"]) == 0
    assert len(bundle["standard_card"]) == 0
    assert bundle["research_lean_log"][0]["decision"] == "PASS_CRC_ESS_ABSTAIN"
    assert bundle["research_lean_log"][0]["publishAllowed"] is False


def test_sinkhorn_zero_inactive_reallocate_exact_conservation():
    src = [0.35, 0.40, 0.25]
    tgt = [0.0, 0.60, 0.40]
    cost = [
        [0.10, 0.20, 0.25],
        [0.25, 0.10, 0.20],
        [0.30, 0.20, 0.10],
    ]
    res = sinkhorn_zero_inactive_reallocate(src, tgt, cost, eps=0.05, iters=200)
    assert res["reallocated_weights"][0] == 0.0
    assert res["pi"][0][0] == 0.0 and res["pi"][1][0] == 0.0 and res["pi"][2][0] == 0.0
    for val in res["reallocated_weights"]:
        assert math.isfinite(val)
    assert abs(sum(res["reallocated_weights"]) - 1.0) < 1e-9
    assert abs(res["reallocated_weights"][1] - 0.60) < 1e-9
    assert abs(res["reallocated_weights"][2] - 0.40) < 1e-9
