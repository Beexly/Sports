import importlib.util
import math
import pathlib
import sys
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

# --- fail-closed hardening (2026-11-23) ---------------------------------------------------------


def _load_fallback_bridge():
    """Load a private copy of the bridge with galaxy_math_core blocked (fallback mirror path)."""
    path = pathlib.Path(__file__).resolve().parents[2] / "intelligence" / "math_core_bridge.py"
    missing = object()
    saved = sys.modules.get("galaxy_math_core", missing)
    sys.modules["galaxy_math_core"] = None  # type: ignore[assignment]
    try:
        spec = importlib.util.spec_from_file_location("math_core_bridge_fallback_under_test", path)
        assert spec is not None and spec.loader is not None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    finally:
        if saved is missing:
            sys.modules.pop("galaxy_math_core", None)
        else:
            sys.modules["galaxy_math_core"] = saved


_INVALID_KEYS = {
    "status", "decision", "publishAllowed", "order_index", "c_hat",
    "max_c_hat", "n", "ess", "alpha", "reason",
}


def test_crc_ess_gate_fails_closed_on_invalid_numeric_inputs():
    for kwargs in (
        {"n": 0, "alpha": 0.10, "ess": 5.0},
        {"n": -3, "alpha": 0.10, "ess": 5.0},
        {"n": 100, "alpha": 0.10, "ess": 0.0},
        {"n": 100, "alpha": 0.10, "ess": -2.0},
        {"n": 100, "alpha": 0.0, "ess": 80.0},
        {"n": 100, "alpha": 1.0, "ess": 80.0},
        {"n": 100, "alpha": 1.5, "ess": 80.0},
        {"n": 100, "alpha": float("nan"), "ess": 80.0},
        {"n": 100, "alpha": "abc", "ess": 80.0},
        {"n": "abc", "alpha": 0.10, "ess": 80.0},
        {"n": None, "alpha": 0.10, "ess": 80.0},
    ):
        res = evaluate_crc_ess_gate(**kwargs)
        assert res["status"] == "INVALID_INPUT", kwargs
        assert res["decision"] == "PASS_CRC_INVALID_INPUT", kwargs
        assert res["publishAllowed"] is False, kwargs
        assert res["order_index"] is None, kwargs
        assert set(res) == _INVALID_KEYS, kwargs
        assert isinstance(res["reason"], str) and res["reason"]


def test_gate_fails_closed_when_calib_n_provided_without_ess():
    cand = {
        "id": "CIN_ML_NO_ESS",
        "matchup": "CIN@WAS",
        "market_family": "side",
        "period": "full_ml",
        "calibrated_prob": 0.64,
        "market_fair_prob": 0.52,
        "wilson_lower_90": 0.60,
        "edge_vs_market": 0.12,
        "publishAllowed": True,
        "calib_n": 100,
    }
    bundle = build_sniper_and_research_cards([cand], [], {}, {"CIN@WAS": {"verdict": "COVERED"}})
    assert bundle["sniper_card"] == [] and bundle["standard_card"] == []
    logged = bundle["research_lean_log"][0]
    assert logged["decision"] == "PASS_CRC_INVALID_INPUT"
    assert logged["publishAllowed"] is False

    only_ess = dict(cand, id="CIN_ML_NO_N")
    only_ess.pop("calib_n")
    only_ess["ess"] = 80.0
    bundle2 = build_sniper_and_research_cards([only_ess], [], {}, {"CIN@WAS": {"verdict": "COVERED"}})
    assert bundle2["research_lean_log"][0]["decision"] == "PASS_CRC_INVALID_INPUT"


def test_gate_fails_closed_on_non_positive_or_non_numeric_n_ess_alpha():
    base = {
        "matchup": "CIN@WAS",
        "market_family": "side",
        "period": "full_ml",
        "calibrated_prob": 0.64,
        "market_fair_prob": 0.52,
        "wilson_lower_90": 0.60,
        "edge_vs_market": 0.12,
        "publishAllowed": True,
    }
    bad_inputs = [
        {"calib_n": 0, "ess": 80.0},
        {"calib_n": -5, "ess": 80.0},
        {"calib_n": 100, "ess": 0.0},
        {"calib_n": 100, "ess": -1.0},
        {"calib_n": "many", "ess": 80.0},
        {"calib_n": 100, "ess": "high"},
        {"calib_n": 100, "ess": 80.0, "conformal_alpha": 1.5},
        {"calib_n": 100, "ess": 80.0, "conformal_alpha": 0.0},
        {"calib_n": 100, "ess": 80.0, "conformal_alpha": "x"},
    ]
    for i, extra in enumerate(bad_inputs):
        cand = dict(base, id=f"BAD_{i}", **extra)
        bundle = build_sniper_and_research_cards(
            [cand], [], {}, {"CIN@WAS": {"verdict": "COVERED"}}
        )
        assert bundle["sniper_card"] == [] and bundle["standard_card"] == [], extra
        logged = bundle["research_lean_log"][0]
        assert logged["decision"] == "PASS_CRC_INVALID_INPUT", extra
        assert logged["publishAllowed"] is False, extra


def test_fallback_haugh_penalty_rejects_mismatched_or_empty_inputs():
    bridge = _load_fallback_bridge()
    for alpha, weights in (([0.5, 0.5], [1.0]), ([], []), ([1.0], [1.0, 2.0])):
        try:
            bridge.haugh_singal_penalty(alpha, weights)
        except ValueError as exc:
            assert "ErrInvalidArg: alpha and weights mismatch" in str(exc)
        else:
            raise AssertionError(f"expected ValueError for {alpha!r}/{weights!r}")
    assert abs(bridge.haugh_singal_penalty([1.0, 3.0], [0.4, 0.8]) - (0.4 * 0.25 + 0.8 * 0.75)) < 1e-12


def test_sinkhorn_zero_inactive_reallocate_all_zero_marginals_do_not_raise():
    cost = [[0.1, 0.2], [0.2, 0.1]]
    for src, tgt in (([0.0, 0.0], [0.5, 0.5]), ([0.5, 0.5], [0.0, 0.0]), ([0.0, 0.0], [0.0, 0.0])):
        res = sinkhorn_zero_inactive_reallocate(src, tgt, cost)
        assert res["status"] == "NO_ACTIVE_MASS"
        assert res["total_mass"] == 0.0
        assert res["reallocated_weights"] == [0.0, 0.0]
        assert res["pi"] == [[0.0, 0.0], [0.0, 0.0]]
        assert res["inactive_slots"] == [0, 1]
