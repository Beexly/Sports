"""Tests for per-candidate calibration across TOTAL/SPREAD/MONEYLINE & Amendment V, W, X, AC, AD live wiring."""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(REPO_ROOT / "intelligence") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "intelligence"))

from intelligence.causal.amendment_v_survival_scoring import harrell_c_index_comparable_pairs
from intelligence.dfs.amendment_ac_ad_forest_pricing import validate_player_ingest_record
from intelligence.ops.amendment_wx_streaming_entity import ExponentialHistogramCMS
from intelligence.reasoning.signals import MarketPrior
from intelligence.reasoning.wave5_information_and_monitoring import conformal_prediction_band, fit_split_conformal_calibrator
from intelligence.reasoning_engine.run_game import reason_game


def test_per_market_conformal_calibration_and_symmetry():
    ml_st = fit_split_conformal_calibrator(market="MONEYLINE")
    sp_st = fit_split_conformal_calibrator(market="SPREAD")
    tot_st = fit_split_conformal_calibrator(market="TOTAL")
    assert ml_st["status"] == "CALIBRATED_SPLIT_CONFORMAL"
    assert sp_st["status"] == "CALIBRATED_SPLIT_CONFORMAL"
    assert tot_st["status"] == "CALIBRATED_SPLIT_CONFORMAL"
    # Spread & Total -110/-110 vig markets must not fit inverted negative noise slopes
    assert sp_st["slope"] > 0.5
    assert tot_st["slope"] > 0.5

    b_home = conformal_prediction_band(0.55, market="MONEYLINE", complement_symmetry=False)
    b_away = conformal_prediction_band(0.45, market="MONEYLINE", complement_symmetry=True)
    assert abs((b_home["calibrated_prob"] + b_away["calibrated_prob"]) - 1.0) < 1e-3

    doc = reason_game(
        home="KC", away="BAL", week=4, season=2026,
        market_priors=[
            MarketPrior("BAL@KC home win", 0.57, "test", ""),
            MarketPrior("BAL@KC away win", 0.43, "test", ""),
            MarketPrior("BAL@KC spread cover", 0.51, "test", ""),
            MarketPrior("BAL@KC total over", 0.53, "test", ""),
        ],
    )
    cands = {c["play"]: c for c in doc["ranked_board"]["candidates"]}
    for play in ("TOTAL", "SPREAD", "MONEYLINE"):
        c = cands[play]
        assert c["calibrated_prob"] is not None
        assert c["probability_before_calibration"] is not None
        assert c["calibration_slope"] is not None
        assert c["calibration_intercept"] is not None
        assert c["conformal_band"]["calibration_market"] == play
        assert c["calibration_status"] == "CALIBRATED_SPLIT_CONFORMAL"


def test_harrell_c_index_and_ingest_and_eh_math():
    import numpy as np
    # Verify non-comparable (earlier censored) pairs are strictly excluded
    res = harrell_c_index_comparable_pairs(
        np.asarray([1.0, 2.0, 3.0, 4.0]),
        np.asarray([0, 1, 0, 1]),
        np.asarray([0.1, 0.9, 0.2, 0.3]),
    )
    assert res["comparable_pairs"] < 6
    assert res["excluded_non_comparable_pairs"] > 0
    assert abs(res["c_index"] - 1.0) < 1e-6

    ok_bad_pr, _ = validate_player_ingest_record({"attempts": 200, "passer_rating": 648.4, "ypa": 7.0})
    ok_bad_ypa, _ = validate_player_ingest_record({"attempts": 200, "passer_rating": 95.0, "ypa": 26.0})
    assert not ok_bad_pr and not ok_bad_ypa

    eh = ExponentialHistogramCMS(window_size=100, k_buckets=20, cms_eps=0.02)
    assert abs(eh.total_error_bound - (1.0 / 20.0 + 0.02)) < 1e-6


def test_shipped_board_and_packets_vwxad_live_fields():
    v = json.loads((REPO_ROOT / "data/calibration/amendment_v_survival_2026_11_29.json").read_text(encoding="utf-8"))
    wx = json.loads((REPO_ROOT / "data/ops/amendment_wx_streaming_entity_2026_11_29.json").read_text(encoding="utf-8"))
    acad = json.loads((REPO_ROOT / "data/calibration/amendment_ac_ad_audit_2026_11_29.json").read_text(encoding="utf-8"))

    assert 0.50 < v["c_index_comparable_pairs"]["oos_2026"]["c_index"] < 1.0
    assert wx["item_w_streaming_integrity"]["query_checklist_coverage"]["covered_live_count"] == 7
    assert wx["item_x_entity_resolution_text"]["stores_raw_strings_in_dedupe"] is False
    assert acad["item_ad_subscriber_pricing_gate"]["voi_stage_gain"]["uses_closing_line_in_tier2"] is False
    assert acad["item_ad_subscriber_pricing_gate"]["metric_criteria_pass"] is True

    board = json.loads((REPO_ROOT / "intelligence/reasoning_engine/traces/slate-board-w13-final.json").read_text(encoding="utf-8"))
    assert len(board["games"]) >= 10
    for g in board["games"]:
        for c in g["ranked_board"]["candidates"]:
            assert c.get("calibrated_prob") is not None
            assert c.get("conformal_band") is not None
            assert c.get("calibration_slope") is not None
    vwxad_b = board["book_methods_97files_artifact"]["wiring_v2_amendment_vwxad"]
    assert vwxad_b is not None
    assert vwxad_b["ad_metric_criteria_pass"] is True

    pkt = json.loads((REPO_ROOT / "data/context_packets/2026_09_JAX_BAL.json").read_text(encoding="utf-8"))
    assert pkt["layers"]["L09_injuries_and_availability"]["signals"]["survival_c_index_and_hazard_curve"] is not None
    assert pkt["layers"]["L20_usage_snap_route_shares"]["signals"]["millington_powers_forest_standards"] is not None
    l26_bm = pkt["layers"]["L26_market_price_check_last"]["signals"]["book_methods_97files_audit"]
    assert l26_bm["wiring_v2_amendment_vwxad"] is not None
