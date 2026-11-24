"""
Phase 45 Unit & Integration Tests:
  - 300,000+ Unique Page Word-by-Word & Equation-by-Equation ALL-Leverage Audit Ledger
  - All 16 New ALL-Leverage Mathematical Kernels (BK-73..BK-88)
  - Trained V16 Unified NFL Models (Prop V9 Super-Learner + FanDuel 6,224 + Game V7 + DFS V16)
  - 88 Verified Kernels, 24 MCP Tools, 24 Mem0 Rules, GSE_SOVEREIGN_MASTER_ENGINE_V16
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
from intelligence.kernels.all_leverage_300k_equations_v16 import (
    bk73_hawkes_steam_and_kyle_lambda,
    bk74_variance_reduced_mc_prop_sim,
    bk75_bdb_presnap_kinematics_separation,
    bk76_passing_graph_entropy_and_fiedler,
    bk77_behavioral_prospect_and_recency_debias,
    bk78_hurst_persistence_exponent,
    bk79_james_stein_empirical_bayes_shrinkage,
    bk80_circadian_travel_rest_weather_physics,
    bk81_pinball_quantile_cdf_and_huber,
    bk82_referee_and_4th_down_aggression,
    bk83_multibook_dispersion_and_sharp_divergence,
    bk84_temporal_attention_and_dropconnect,
    bk85_doubly_robust_aipw_effect,
    bk86_wasserstein_and_sinkhorn_mismatch,
    bk87_qre_dfs_opponent_ownership,
    bk88_super_learner_nonneg_weights,
)
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_drive_300k_word_equation_all_leverage_ledger_integrity():
    p = REPO_ROOT / "data" / "engine" / "drive_300k_word_equation_audit_ledger_2026_11_23.json"
    assert p.exists()
    d = json.loads(p.read_text(encoding="utf-8"))
    assert d["cumulative_unique_pages_scanned"] >= 300_000
    assert d["cumulative_words_scanned"] >= 50_000_000
    assert d["cumulative_equations_scanned"] >= 100_000
    assert d["cumulative_all_leverage_pages"] >= 100_000
    assert len(d["domain_page_totals"]) >= 20
    assert len(d["equation_family_totals"]) >= 12
    # Strict zero-duplicate SHA-256 proof
    hashes = [doc["sha256"] for doc in d["documents"]]
    assert len(hashes) == len(set(hashes))


def test_bk73_through_bk80_all_leverage_kernels():
    hk = bk73_hawkes_steam_and_kyle_lambda([1.0, 2.0, 2.5, 3.0], [0.5, 0.5, 0.5, 0.5], current_time_min=3.2)
    assert hk["steam_cascade_alert"] is True
    assert hk["hawkes_intensity"] > 1.0

    vr = bk74_variance_reduced_mc_prop_sim(mu=70.0, sigma=22.0, line=58.5, skew_lognormal=0.30, n_pairs=1024)
    assert vr["p_over_vr"] > 0.65
    assert vr["variance_reduction_factor"] > 1.5

    kin = bk75_bdb_presnap_kinematics_separation(9.2, 8.8, pursuit_angle_deg=25.0, ball_air_time_s=1.4, presnap_motion_flag=1, man_coverage_flag=1)
    assert kin["motion_leverage_yds"] > 0.70
    assert kin["expected_separation_yds"] > 5.0

    pg_funnel = bk76_passing_graph_entropy_and_fiedler([120, 45, 35, 25, 15])
    pg_spread = bk76_passing_graph_entropy_and_fiedler([55, 50, 48, 45, 42])
    assert pg_funnel["offense_distribution_regime"] == "WR1_FUNNEL"
    assert pg_spread["normalized_target_entropy"] > pg_funnel["normalized_target_entropy"]

    beh = bk77_behavioral_prospect_and_recency_debias(0.15, recent_box_score_l1=135.0, expected_opportunity_l8=62.0)
    assert beh["kt_public_perceived_prob"] > 0.15
    assert beh["behavioral_signal"] == "FADE_PUBLIC_RECENCY_SPIKE"

    hr_trend = bk78_hurst_persistence_exponent([10, 20, 32, 45, 58, 72, 85, 99, 112, 125, 138, 150])
    assert hr_trend["valid"] is True
    assert hr_trend["hurst_H"] > 0.55

    js = bk79_james_stein_empirical_bayes_shrinkage([0.10, 0.25, 0.30, 0.55, 0.22], [0.02] * 5)
    assert js["valid"] is True
    assert 0.0 <= js["shrinkage_multiplier"] <= 1.0

    wx = bk80_circadian_travel_rest_weather_physics(rest_days_diff=-3.0, timezones_crossed_east=3.0, wind_mph=24.0, temp_f=22.0, is_dome=0, precip_flag=1)
    assert wx["severe_weather_under_catalyst"] is True
    assert wx["total_points_weather_shift"] < -3.0


def test_bk81_through_bk88_all_leverage_kernels():
    qc = bk81_pinball_quantile_cdf_and_huber([0.25, 0.50, 0.75], [40.0, 62.0, 92.0], prop_line=51.0)
    assert qc["valid"] is True
    assert 0.55 < qc["p_over_quantile_cdf"] < 0.70
    assert qc["bowley_skewness"] > 0.0

    rf = bk82_referee_and_4th_down_aggression(ref_prior_games=64, ref_obs_total_residual=2.4, team_4th_go_rate=0.31)
    assert rf["ref_shrunk_total_bias_pts"] > 1.2
    assert rf["team_4th_down_go_oe"] > 0.05

    mb = bk83_multibook_dispersion_and_sharp_divergence(0.58, [0.54, 0.52, 0.55], open_line=52.5, current_line=55.5)
    assert mb["actionable_soft_dislocation"] is True
    assert mb["sharp_vs_best_soft_edge_pp"] >= 5.5

    K = np.array([[0.1, 1.0], [-0.2, 0.0], [0.2, 1.0], [-0.1, 0.0], [0.25, 1.0]])
    att = bk84_temporal_attention_and_dropconnect([88, 34, 95, 40, 102], K, [0.22, 1.0])
    assert att["valid"] is True
    assert att["temporal_attention_mean"] > att["naive_mean"]

    rng = np.random.default_rng(7)
    t = (rng.random(120) < 0.5).astype(int)
    y = 50.0 + 12.0 * t + rng.normal(0, 5.0, 120)
    dr = bk85_doubly_robust_aipw_effect(y, t, np.full(120, 0.5), np.full(120, 62.0), np.full(120, 50.0))
    assert dr["statistically_significant_05"] is True
    assert 8.0 < dr["aipw_ate"] < 16.0

    w1 = bk86_wasserstein_and_sinkhorn_mismatch(rng.normal(75, 20, 500), rng.normal(62, 18, 500))
    assert w1["wasserstein_1_distance"] > 10.0

    qre = bk87_qre_dfs_opponent_ownership([18.0, 14.0, 11.0, 16.0], [8200, 5400, 4200, 6800], [34.0, 22.0, 17.0, 33.0])
    assert qre["valid"] is True
    assert abs(sum(qre["qre_ownership_pct"]) - 100.0) < 0.1

    y_true = np.linspace(10.0, 100.0, 80)
    P = np.column_stack([y_true + rng.normal(0, 2.0, 80), y_true + rng.normal(0, 12.0, 80), y_true + rng.normal(0, 20.0, 80)])
    sl = bk88_super_learner_nonneg_weights(P, y_true, task="regression")
    assert sl["valid"] is True
    assert sl["weights"][0] > 0.70


def test_phase45_trained_v16_models_and_88_kernels_24_mcp_24_mem0():
    tr_json = REPO_ROOT / "data" / "engine" / "phase45_all_leverage_v16_unified_training_2026_11_23.json"
    reg_json = REPO_ROOT / "data" / "engine" / "trained_models_v16" / "v16_prop_super_learner_registry.json"
    assert tr_json.exists()
    assert reg_json.exists()

    tr_d = json.loads(tr_json.read_text(encoding="utf-8"))
    assert len(tr_d["prop_v16_all_leverage_super_learner"]) >= 5
    assert tr_d["extra_datasets_wired"]["officials_through_2026_w10_games"] >= 2500
    assert tr_d["extra_datasets_wired"]["hf_4th_downs_team_seasons"] >= 300
    assert tr_d["real_fanduel_6224_oos_backtest"]["valid"] is True
    assert tr_d["game_v16_all_leverage_walkforward_2020_2026"]["ML_PURE_FUNDAMENTAL"]["n_oos_games"] >= 1500

    eng = GSESovereignMasterEngine()
    snap = eng.system_readiness_snapshot()
    assert snap["engine"].startswith("GSE_SOVEREIGN_MASTER_ENGINE_V1")
    assert snap["verified_kernels_count"] >= 92
    assert snap["mem0_lessons_count"] >= 25
    assert snap["all_core_proofs_present"] is True

    srv = GSEIntelligenceMCPServer()
    names = {t["name"] for t in srv.list_tools()}
    assert len(names) >= 25
    assert "evaluate_bk73_bk80_all_leverage_microstructure_physics" in names
    assert "evaluate_bk81_bk88_quantile_qre_superlearner" in names
    assert "evaluate_bk89_bk92_rdagent_agentr_deepresearch" in names

    r1 = srv.call_tool("evaluate_bk73_bk80_all_leverage_microstructure_physics", {"mu": 68.0, "sigma": 22.0, "line": 56.5, "receiver_target_counts": [120, 45, 30, 20], "wind_mph": 22.0, "temp_f": 25.0})
    assert r1["isError"] is False
    p1 = json.loads(r1["content"][0]["text"])
    assert p1["bk74_vr_mc"]["p_over_vr"] > 0.60
    assert p1["bk76_passing_graph"]["offense_distribution_regime"] == "WR1_FUNNEL"

    r2 = srv.call_tool("evaluate_bk81_bk88_quantile_qre_superlearner", {"quantile_values": [40.0, 62.0, 90.0], "prop_line": 51.0, "player_proj_pts": [18, 14, 11], "player_salaries": [8000, 5200, 4000], "player_ceiling_q90": [34, 21, 16]})
    assert r2["isError"] is False
    p2 = json.loads(r2["content"][0]["text"])
    assert p2["bk81_quantile_cdf"]["p_over_quantile_cdf"] > 0.55
    assert p2["bk87_qre_dfs"]["valid"] is True

    r3 = srv.call_tool(
        "evaluate_bk89_bk92_rdagent_agentr_deepresearch",
        {
            "baseline_oos_loss": 19.85,
            "candidate_oos_losses": [["bk76_entropy", 19.20], ["noise_factor", 19.25], ["bk82_ref", 18.59]],
            "pick_residuals": [0.08, -0.45, 0.12],
            "pick_labels": ["p1", "p2", "p3"],
            "signal_timestamps_utc": [1000.0, 1050.0, 1090.0],
            "lock_timestamp_utc": 1100.0,
            "specialist_votes": {"ml": 0.72, "physics": 0.69, "injury": 0.74, "critic": 0.66},
        },
    )
    assert r3["isError"] is False
    p3 = json.loads(r3["content"][0]["text"])
    assert p3["bk89_factor_ratchet"]["n_promoted"] == 2
    assert p3["bk91_agentr_replay"]["first_reflection_trigger_step"] == 1
    assert p3["bk92_temporal_arena"]["action"] == "EXECUTE_OVER"

