"""
Unit & Integration Tests for Phases 15-18:
  - Phase 15: DuckDB 11-Season Causal Lakehouse + Splink 5.0 Fellegi-Sunter Entity Linkage
  - Phase 16: Deep Alpha Kernels v4 (BK-21..BK-24) + PageIndex/LightRAG 30/30 Knowledge Graph
  - Phase 17: Prop Alpha v4 (11-Season DuckDB/Splink/Quantile LightGBM) OOS Artifacts
  - Phase 18: DSPy Situational Optimizer + Weekly GSE Intelligence DAG
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from intelligence.kernels.corpus_deep_alpha_kernels_v4 import (
    bk21_power_devig_favorite_longshot,
    bk22_heteroscedastic_quantile_over_prob,
    bk23_regularized_bradley_terry_ratings,
    bk24_referee_crew_empirical_bayes_bias,
)
from intelligence.warehouse.duckdb_splink_nfl_lakehouse import (
    build_11season_duckdb_causal_warehouse,
    build_target_week_inference_features,
    splink_resolve_sportsbook_players,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_bk21_power_devig_removes_favorite_longshot_bias():
    # Lopsided market: Favorite -300 (0.75) vs Underdog +220 (0.3125), overround = 1.0625
    res = bk21_power_devig_favorite_longshot(0.3125, 0.75)
    assert abs(res["p_over_fair_power"] + res["p_under_fair_power"] - 1.0) < 1e-6
    assert res["power_k"] > 1.0
    # Power method assigns LOWER true probability to longshot than naive multiplicative de-vig
    assert res["p_over_fair_power"] < res["p_over_fair_mult"]
    assert res["flb_shift"] < 0.0


def test_bk22_heteroscedastic_quantile_survival_exact_median_and_skew():
    # At x == q50, exact survival must be 0.50
    at_med = bk22_heteroscedastic_quantile_over_prob(line=55.0, q20=35.0, q50=55.0, q80=90.0)
    assert abs(at_med["p_over"] - 0.50) < 1e-6
    assert at_med["skew_ratio"] > 1.5

    # Right-skewed WR (wide q80) must have higher P(X > 75) than symmetric WR with same median
    skewed = bk22_heteroscedastic_quantile_over_prob(line=75.0, q20=35.0, q50=55.0, q80=95.0)
    symm = bk22_heteroscedastic_quantile_over_prob(line=75.0, q20=35.0, q50=55.0, q80=75.0)
    assert skewed["p_over"] > symm["p_over"]


def test_bk23_bradley_terry_ordering_and_zero_centering():
    matchups = [
        ("KC", "LV", 0.90, 1.0),
        ("KC", "DEN", 0.80, 1.0),
        ("BUF", "LV", 0.85, 1.0),
        ("DEN", "LV", 0.70, 1.0),
        ("KC", "BUF", 0.55, 1.0),
    ]
    ratings = bk23_regularized_bradley_terry_ratings(matchups, l2_reg=1.0)
    assert len(ratings) == 4
    assert abs(sum(ratings.values())) < 1e-5
    assert ratings["KC"] > ratings["DEN"] > ratings["LV"]


def test_bk24_referee_empirical_bayes_shrinkage_and_cap():
    empty = bk24_referee_crew_empirical_bayes_bias([])
    assert empty["shrunk_total_bias_pts"] == 0.0
    assert empty["eb_weight"] == 0.0

    small = bk24_referee_crew_empirical_bayes_bias([{"total_residual": 6.0, "home_ats_residual": 3.0}] * 5)
    large = bk24_referee_crew_empirical_bayes_bias([{"total_residual": 6.0, "home_ats_residual": 3.0}] * 80)
    assert 0.0 < small["shrunk_total_bias_pts"] < large["shrunk_total_bias_pts"] <= 1.5
    assert -1.2 <= large["shrunk_home_ats_bias_pts"] <= 1.2


def test_phase15_duckdb_causal_lakehouse_and_splink_linkage():
    con, panel, canon = build_11season_duckdb_causal_warehouse(min_season=2016, max_season=2026, max_week_2026=10)
    assert len(panel) >= 60000
    assert int(panel["season"].min()) == 2016
    assert int(panel["season"].max()) == 2026
    assert int(panel[panel["season"] == 2026]["week"].max()) <= 10
    # Strict causality check: in Week 1 of any season, szn_gp_prior MUST be 0!
    wk1 = panel[panel["week"] == 1]
    assert int(wk1["szn_gp_prior"].max()) == 0

    # Train-serve parity snapshot for Week 11
    snap11 = build_target_week_inference_features(con, target_season=2026, target_week=11)
    assert len(snap11) >= 1500
    assert "rec_yds_l8" in snap11.columns and "vacated_tgt_share" in snap11.columns

    # Splink 5.0 probabilistic resolution on noisy sportsbook strings
    q = pd.DataFrame([
        {"player": "A.J. Brown", "team": "PHI"},
        {"player": "Kenneth Walker III", "team": "SEA"},
        {"player": "Brian Thomas Jr.", "team": "JAC"},
        {"player": "Deebo Samuel Sr.", "team": "WAS"},
    ])
    res = splink_resolve_sportsbook_players(q, canon)
    assert len(res) >= 3


def test_phase16_18_persisted_artifacts_integrity():
    graph_p = REPO_ROOT / "data" / "engine" / "corpus_pageindex_lightrag_graph_2026_11_23.json"
    if graph_p.exists():
        g = json.loads(graph_p.read_text(encoding="utf-8"))
        assert g["summary"]["corpus_docs_indexed"] >= 1400
        assert g["summary"]["mechanisms_wired_verified"] == g["summary"]["canonical_mechanisms_tracked"]

    v4_p = REPO_ROOT / "data" / "engine" / "prop_alpha_v4_11season_validation_2026_11_23.json"
    if v4_p.exists():
        v4 = json.loads(v4_p.read_text(encoding="utf-8"))
        assert v4["lakehouse_stats"]["total_causal_player_weeks_2016_2026"] >= 60000
        assert v4["stage_c_2026_w11_pinnacle_real_props"]["brier_delta_vs_c17"] < 0.0

    dag_p = REPO_ROOT / "data" / "engine" / "gse_weekly_intelligence_dag_run_2026_11_23.json"
    if dag_p.exists():
        dag = json.loads(dag_p.read_text(encoding="utf-8"))
        assert dag["duckdb_lakehouse_rows"] >= 60000
        assert len(dag["bk23_bradley_terry_top8"]) == 8
