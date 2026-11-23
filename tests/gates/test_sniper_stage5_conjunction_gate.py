import numpy as np
from intelligence.gates.sniper_stage5_conjunction_gate import (
    build_sniper_and_research_cards,
    calibrate_stage5_probability,
    detect_unexplained_market_divergence,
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
