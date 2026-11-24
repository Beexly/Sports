"""
Unit & Integration Tests for Phases 19-22:
  - Phase 19: BK-25 UnravelSports spatial separation/box-adjusted field control,
              BK-26 ff_opportunity regression-to-mean alpha, BK-27 sportsdataverse adapter
  - Phase 20: LanceDB + Haiku.RAG hybrid BM25/dense RRF lakehouse, pyalex OpenAlex papers,
              and OmniDocBench/ViDoRe tiered multimodal OCR/formula router
  - Phase 21: DuckDB 11-season Lakehouse v2 (snap_counts + ff_opportunity + spatial, zero leakage)
  - Phase 22: Prop Alpha v5 artifact & head-to-head ablation integrity
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from intelligence.corpus.lancedb_haikurag_pyalex_engine import route_document_ocr_tier
from intelligence.kernels.spatial_opportunity_alpha_kernels_v5 import (
    bk25_unravelsports_spatial_separation_control,
    bk26_ff_opportunity_regression_alpha,
    bk27_sportsdataverse_multisport_context_adapter,
)
from intelligence.warehouse.duckdb_snap_opportunity_lakehouse_v2 import (
    build_target_week_v2_inference_features,
    build_v2_snap_opportunity_lakehouse,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_bk25_unravelsports_spatial_separation_and_box_ryoe():
    open_wr = bk25_unravelsports_spatial_separation_control(
        avg_separation_yds=3.9, avg_cushion_yds=7.2, avg_adot_yds=8.0, avg_yac_above_exp=2.5
    )
    tight_wr = bk25_unravelsports_spatial_separation_control(
        avg_separation_yds=1.8, avg_cushion_yds=4.5, avg_adot_yds=14.0, avg_yac_above_exp=-1.0
    )
    assert open_wr["spatial_rec_control_prob"] > tight_wr["spatial_rec_control_prob"]
    assert open_wr["yac_burst_z"] > 0.5

    # Stacked 8-man box boosts true RB box-adjusted RYOE vs light box with identical raw RYOE
    stacked_rb = bk25_unravelsports_spatial_separation_control(2.8, 6.0, 9.0, 0.0, rush_ryoe_per_att=0.5, pct_eight_man_box=35.0)
    light_rb = bk25_unravelsports_spatial_separation_control(2.8, 6.0, 9.0, 0.0, rush_ryoe_per_att=0.5, pct_eight_man_box=10.0)
    assert stacked_rb["spatial_rb_box_adj_ryoe"] > light_rb["spatial_rb_box_adj_ryoe"]


def test_bk26_ff_opportunity_regression_to_mean_direction():
    # Player ran COLD (actual 42 yds vs expected 68 yds -> BUY_LOW_OVER)
    buy_low = bk26_ff_opportunity_regression_alpha(actual_avg=42.0, expected_avg=68.0, sigma_scale=18.0)
    assert buy_low["signal_direction"] == "BUY_LOW_OVER"
    assert buy_low["regressed_mu"] > 42.0
    assert buy_low["luck_residual"] < 0.0

    # Player ran HOT (actual 1.35 TDs/gm vs expected 0.55 TDs/gm -> SELL_HIGH_UNDER)
    sell_high = bk26_ff_opportunity_regression_alpha(actual_avg=1.35, expected_avg=0.55, sigma_scale=0.5)
    assert sell_high["signal_direction"] == "SELL_HIGH_UNDER"
    assert sell_high["regressed_mu"] < 1.35
    assert sell_high["luck_residual"] > 0.0


def test_phase20_ocr_multimodal_tier_router():
    assert route_document_ocr_tier(2500, 0.002, False)["selected_tier"] == "tier0_native_fast"
    assert route_document_ocr_tier(1800, 0.05, True)["selected_tier"] == "tier2_formula_latex_recovery"
    assert route_document_ocr_tier(400, 0.004, True)["selected_tier"] == "tier4_visual_page_retrieval"
    assert route_document_ocr_tier(40, 0.0, True)["selected_tier"] == "tier3_vlm_frontier_ocr"


def test_phase21_lakehouse_v2_snaps_ff_opp_zero_leakage():
    con, panel_v2, _ = build_v2_snap_opportunity_lakehouse(min_season=2016, max_season=2026, max_week_2026=10)
    assert len(panel_v2) >= 60000
    assert len(panel_v2.columns) >= 160
    assert int(panel_v2[panel_v2["season"] == 2026]["week"].max()) <= 10
    assert float(panel_v2["snap_pct_l8"].notna().mean()) > 0.95
    assert float(panel_v2["total_fp_exp_l6"].notna().mean()) > 0.70
    skill = panel_v2[panel_v2["pos_grp"].isin(["QB", "RB", "WR", "TE"])]
    assert float(skill["total_fp_exp_l6"].notna().mean()) > 0.85

    snap11 = build_target_week_v2_inference_features(con, 2026, 11)
    assert "snap_pct_trend" in snap11.columns
    assert "rec_yds_diff_l6" in snap11.columns
    assert "spatial_rec_control_prob" in snap11.columns


def test_phase20_22_persisted_artifacts_integrity():
    lp = REPO_ROOT / "data" / "engine" / "lancedb_haikurag_ocr_router_report_2026_11_23.json"
    if lp.exists():
        ld = json.loads(lp.read_text(encoding="utf-8"))
        assert ld["summary"]["total_indexed_records"] >= 1400
        assert ld["summary"]["avg_hybrid_rrf_query_ms"] < 2000.0

    v5p = REPO_ROOT / "data" / "engine" / "prop_alpha_v5_snap_opportunity_validation_2026_11_23.json"
    if v5p.exists():
        v5 = json.loads(v5p.read_text(encoding="utf-8"))
        assert v5["lakehouse_v2_stats"]["total_cols"] >= 160
        assert v5["stage_c_2026_w11_pinnacle_real_props"]["brier_delta_vs_c17"] < 0.0
