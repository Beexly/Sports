"""Full WIRING-ORDER-V2 Amendment M through AF & Live Wave 7 Integration Regression Suite."""
from __future__ import annotations

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_amendment_m_accuracy_and_bca_eigenvalues():
    p = REPO_ROOT / "data" / "calibration" / "amendment_m_accuracy_2026_11_29.json"
    assert p.is_file()
    d = json.loads(p.read_text(encoding="utf-8"))
    assert d["ij_se"] > 0.0
    assert d["se_relative_error"] > 0.30
    assert d["infinitesimal_jackknife_detail"]["unstable_se_flag"] is True
    assert len(d["influence_top3_games"]) == 3
    band = d["bca_eigenvalue_band"]
    eig_hat = d["sgp_correlation_eigenvalue_bca_8000"]["max_eigenvalue_hat"]
    assert len(band) == 2 and band[0] < eig_hat < band[1]
    assert d["sgp_correlation_eigenvalue_bca_8000"]["n_bootstrap"] == 8000
    assert d["sgp_correlation_eigenvalue_bca_8000"]["fisher_z_casi_ch3_anchor"]["ci95"] == [0.0933, 0.7591] or (
        0.09 <= d["sgp_correlation_eigenvalue_bca_8000"]["fisher_z_casi_ch3_anchor"]["ci95"][0] <= 0.10
        and 0.74 <= d["sgp_correlation_eigenvalue_bca_8000"]["fisher_z_casi_ch3_anchor"]["ci95"][1] <= 0.77
    )


def test_amendment_npq_support_bogey_colley_massey_burke():
    p = REPO_ROOT / "data" / "calibration" / "amendment_npq_ratings_gates_2026_11_29.json"
    assert p.is_file()
    d = json.loads(p.read_text(encoding="utf-8"))
    n_blk = d["item_n_minimum_support"]
    assert n_blk["support_floor_pass"] is True
    assert n_blk["imputed_event_share"] == 0.0
    assert n_blk["casi_table61_robbins_vs_gamma_check"]["gamma_smoothed_x5"] < 2.0

    o_blk = d["item_o_bogey_gate"]
    assert o_blk["bogey_gate_pass"] is True
    assert o_blk["rejection_counts_raw_holm_bh"]["raw"] >= o_blk["rejection_counts_raw_holm_bh"]["holm"] >= 1

    p_blk = d["item_p_colley_massey_ratings"]
    assert p_blk["n_teams"] == 32
    assert 0.15 < p_blk["schedule_connectivity"] < 0.50
    assert len(p_blk["colley_top5"]) == 5 and len(p_blk["massey_top5"]) == 5

    q_blk = d["item_q_qb_perturbation_full_grid"]
    assert set(q_blk["int_perturbation_grid_1_to_5"].keys()) == {"INT+1", "INT+2", "INT+3", "INT+4", "INT+5"}
    assert set(q_blk["standalone_yards_grid"].keys()) == {"YDS-500", "YDS-250", "YDS-100", "YDS+100", "YDS+250", "YDS+500"}
    assert q_blk["burke_romo_int3_regression_fixture"]["falls_when_int_increases"] is True
    assert q_blk["yardstick_arms_passed"] is True


def test_amendment_rstu_aa_ab_ae_af_invariants():
    p = REPO_ROOT / "data" / "calibration" / "amendment_rstu_models_audit_2026_11_29.json"
    assert p.is_file()
    d = json.loads(p.read_text(encoding="utf-8"))
    assert d["item_r_feature_registration"]["block_f_statistic"] > 50.0
    assert d["item_s_count_models"]["dispersion_by_market"]["wr_te_targets"]["negbin_beats_poisson_aic"] is True
    t_blk = d["item_t_gam_splines"]
    assert t_blk["effective_df"] <= 8.0
    assert t_blk["dual_model_divergence"] < 0.05
    u_blk = d["item_u_classifier_regimes"]
    assert u_blk["threshold_cost_ratio"] == 0.5238
    assert isinstance(u_blk["oob_test_gap"], float)
    assert d["item_aa_cold_start"]["winsor_se_reduction_pct"] > 10.0
    ab = d["item_ab_live_state_sim_audit"]
    assert ab["handbook_compact_binary_runner_state_example"]["decimal_code"] == 6
    assert 1.0 < ab["peak_deficit"]["mean_winner_peak_deficit_2026"] < 10.0
    assert 50.0 < ab["possession_share_audit"]["mean_scrimmage_plays_per_game_team"] < 75.0
    assert d["item_ae_af_hygiene_and_assets"]["citation_audit_pass"] is True


def test_wave7_and_amendment_m_to_af_live_wired_across_board_packets_and_sim():
    sb = json.loads((REPO_ROOT / "intelligence" / "reasoning_engine" / "traces" / "slate-board-w13-final.json").read_text(encoding="utf-8"))
    bm = sb["book_methods_97files_artifact"]
    assert bm["wave7_forecasting_and_ops_live"]["van_der_aalst_fitness"] == 1.0
    assert len(bm["wave7_forecasting_and_ops_live"]["bates_granger_weights"]) == 2
    am_sb = bm["wiring_v2_amendment_m_to_af"]
    assert am_sb["q_burke_falls_on_int"] is True
    assert am_sb["ae_af_citation_audit_pass"] is True

    for gm in ("2026_09_JAX_BAL", "2026_09_BUF_DEN"):
        pkt = json.loads((REPO_ROOT / "data" / "context_packets" / f"{gm}.json").read_text(encoding="utf-8"))
        l11 = pkt["layers"]["L11_coaching_minds_and_playcallers"]["signals"]
        l20 = pkt["layers"]["L20_usage_snap_route_shares"]["signals"]
        l26 = pkt["layers"]["L26_market_price_check_last"]["signals"]["book_methods_97files_audit"]
        assert l11["amendment_q_qb_perturbation"]["burke_falls_when_int_increases"] is True
        assert l20["amendment_s_count_models_dispersion"]["wr_te_negbin_beats_poisson"] is True
        assert l26["wave7_forecasting_and_ops_live"]["pcrk_capability"] > 1.0
        assert l26["wiring_v2_amendment_m_to_af"]["r_block_f_statistic"] > 50.0

    sim = json.loads((REPO_ROOT / "data" / "engine" / "sim_wave5_verified_2026_09_JAX_BAL.json").read_text(encoding="utf-8"))
    assert "amendment_ab_live_state_audit" in sim
    assert sim["amendment_ab_live_state_audit"]["handbook_compact_binary_runner_state_example"]["decimal_code"] == 6
    assert list((REPO_ROOT / "data").rglob("*price-gaps*")) == []
