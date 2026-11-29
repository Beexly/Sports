"""Delivery 23 Grouped & WIRING-ORDER-V2 Amendment Regression Suite."""
from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_walsh_joshi_80pct_bin_occupancy_anti_gaming_and_ks():
    from intelligence.reasoning.book_methods_97files_suite import walsh_joshi_classwise_ece_gate

    y = np.asarray([0, 1, 0, 1, 1, 0, 1, 0, 1, 0] * 10, dtype=float)
    # Constant base-rate parroting occupying only 1/20 = 5% of bins MUST be pinned to ECE=1.0 & blocked
    p_constant = np.full(len(y), 0.50, dtype=float)
    blocked = walsh_joshi_classwise_ece_gate(y, p_constant, n_bins=20, min_occupancy_ratio=0.80)
    assert blocked["occupied_bins"] == 1
    assert blocked["bin_occupancy_ratio"] == 0.05
    assert blocked["anti_gaming_triggered"] is True
    assert blocked["classwise_ece"] == 1.0
    assert blocked["promotion_allowed"] is False

    # Uniformly spread predictions across all 20 bins MUST clear 80% occupancy and not clamp to 1.0
    p_spread = np.linspace(0.02, 0.98, len(y))
    x_tr = np.random.default_rng(1).normal(0.0, 1.0, size=(200, 3))
    x_te = np.random.default_rng(2).normal(2.5, 1.0, size=(200, 3))  # deliberate covariate shift
    passed = walsh_joshi_classwise_ece_gate(
        y, p_spread, n_bins=20, min_occupancy_ratio=0.80, train_features=x_tr, test_features=x_te
    )
    assert passed["bin_occupancy_ratio"] == 1.0
    assert passed["anti_gaming_triggered"] is False
    assert passed["promotion_allowed"] is True
    assert passed["classwise_ece"] < 1.0
    assert passed["ks_1pct_covariate_shift"]["covariate_shift_flag"] is True
    assert passed["ks_1pct_covariate_shift"]["n_shifted_1pct"] == 3


def test_nelsen_2e_kendall_tau_inversion_band_and_multileg_limits():
    from intelligence.props.nelsen_sgp_copula import (
        check_multileg_copula_compatibility,
        kendall_tau_invert_archimedean,
        nelsen_tau_rho_compatibility,
        price_qb_wr_sgp_copula,
    )

    inv = kendall_tau_invert_archimedean(0.5)
    assert abs(inv["theta_clayton"] - 2.0) < 1e-6
    assert abs(inv["theta_gumbel"] - 2.0) < 1e-6
    assert abs(inv["clayton_tau_roundtrip"] - 0.5) < 1e-6
    assert abs(inv["gumbel_tau_roundtrip"] - 0.5) < 1e-6

    ok_band = nelsen_tau_rho_compatibility(tau=0.35, rho_spearman=0.50)
    bad_band = nelsen_tau_rho_compatibility(tau=0.80, rho_spearman=-0.20)
    assert ok_band["consistent"] is True
    assert bad_band["consistent"] is False

    # Ch. 2.10: no W^n for n > 2; Ex. 4.24/4.27 negative theta invalid for n >= 3
    w3 = check_multileg_copula_compatibility(3, "frechet_w")
    c_neg3 = check_multileg_copula_compatibility(3, "clayton", theta=-0.4)
    g3_ok = check_multileg_copula_compatibility(3, "gumbel", theta=1.8, tau=0.44)
    assert w3["compatible"] is False
    assert c_neg3["compatible"] is False
    assert g3_ok["compatible"] is True

    sgp = price_qb_wr_sgp_copula(0.55, 0.52)
    assert sgp["tau_rho_consistency"]["consistent"] is True
    assert sgp["multileg_compatibility_checks"]["three_leg_countermonotonic_W_guard"]["compatible"] is False


def test_rizzo_ch6_variance_reduction_and_10k_verified_artifact():
    sim_path = REPO_ROOT / "data" / "engine" / "sim_wave5_verified_2026_09_JAX_BAL.json"
    assert sim_path.is_file()
    sim = json.loads(sim_path.read_text(encoding="utf-8"))
    assert isinstance(sim["pre_sim_reasoning_consumed"], dict)
    assert sim["pre_sim_reasoning_consumed"]["packet_game_id"] == "2026_09_JAX_BAL"

    rz = sim["rizzo_variance_reduction_10k"]
    assert rz["n_worlds"] == 10000
    ana_s = rz["analytical_smooth_monotone_payoff"]
    assert ana_s["antithetic_se2"] < ana_s["crude_se2"]
    assert ana_s["pct_variance_reduction_antithetic"] > 50.0

    pbp = rz["pbp_10k_trajectories"]
    assert pbp["status"] == "VERIFIED_10K_PBP"
    assert pbp["n_worlds_evaluated"] == 10000
    assert pbp["pilot_c_star_source"] == "independent_pilot_pbp_seed"
    assert pbp["cv_estimator_se2"] < pbp["crude_estimator_se2"]
    assert pbp["antithetic_plus_cv_estimator_se2"] < pbp["crude_estimator_se2"]
    assert pbp["pct_variance_reduction_cv"] > 10.0


def test_dfs_bergman_newell_mode_aware_objective_pair():
    from intelligence.dfs.wave7_dfs_suite import newell_expected_tiered_payout, select_dfs_portfolio_by_contest_mode

    # Mirror Newell Ch. 5: MMIP (lower mean, higher std) beats EFPIP (higher mean, lower std) in tiered GPPs
    efpip = newell_expected_tiered_payout(173.12, 27.24, doubleup_threshold=148.0)
    mmip = newell_expected_tiered_payout(166.51, 33.30, doubleup_threshold=148.0)
    assert efpip["n_probability_intervals"] > 100
    assert mmip["expected_tiered_gpp_payout"] > efpip["expected_tiered_gpp_payout"]
    assert efpip["expected_doubleup_payout"] > mmip["expected_doubleup_payout"]

    r_gpp = select_dfs_portfolio_by_contest_mode("tiered_gpp", [185.0, 180.0], [24.0, 24.5])
    r_sd = select_dfs_portfolio_by_contest_mode("showdown_2entry", [185.0, 180.0], [24.0, 24.5], rho_pair=0.10)
    r_cash = select_dfs_portfolio_by_contest_mode("double_up", [185.0, 180.0], [24.0, 24.5])
    assert r_gpp["routed_objective"] == "newell_mmip_tiered_expected_payout"
    assert r_sd["routed_objective"] == "bergman_exact_expected_max"
    assert r_cash["routed_objective"] == "efpip_win_probability"

    dfs_audit = json.loads((REPO_ROOT / "data" / "dfs" / "wave7_dfs_audit_2026_11_28.json").read_text(encoding="utf-8"))
    router = dfs_audit["objective_router_newell_bergman_pair"]
    assert router["tiered_gpp"]["selected_winner"] == "NEWELL_MMIP_PAYOUT"
    assert router["double_up"]["selected_winner"] == "EFPIP_MAX_POINTS"


def test_vakyr_cycle_calibration_report_and_errata_and_atlas_wiring():
    vjson_p = REPO_ROOT / "data" / "calibration" / "wiring_v2_cycle_calibration_report_2026_11_29.json"
    vcsv_p = REPO_ROOT / "data" / "calibration" / "wiring_v2_cycle_calibration_report_2026_11_29.csv"
    assert vjson_p.is_file() and vcsv_p.is_file()
    vdoc = json.loads(vjson_p.read_text(encoding="utf-8"))
    assert vdoc["frozen_pre_event_protocol"] is True
    assert len(vdoc["known_weaknesses"]) >= 3
    wf = vdoc["markets"]["nfl_ml_walkforward_oos_2020_2025"]
    assert wf["brier_model"] < wf["brier_constant_base_rate"]
    for req_k in ("protocol_tag", "baseline_majority", "degenerate_flag", "l1_l2_gap", "loss_function", "c_index_comparable_pairs"):
        assert req_k in wf
    with vcsv_p.open("r", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 30  # 3 markets x 10 ten-point bins

    # Literature errata checks across manifests, feed & 97-file audit
    audit97 = json.loads((REPO_ROOT / "data" / "mind" / "garrett_97files_complete_audit_2026_11_29.json").read_text(encoding="utf-8"))
    assert audit97["polymarket_compliance_hold"]["hold_enforced"] is True
    assert audit97["polymarket_compliance_hold"]["price_gaps_files_inside_data"] == []
    by_name = {r["filename_ascii"]: r for r in audit97["files"]}
    pinn = next(r for k, r in by_name.items() if k.endswith(".ipynb"))
    assert pinn["status"] == "SEO_JUNK_EXCLUDED_NO_METHOD"
    assert by_name["Sharp Sports Betting PDF.pdf"]["errata_disposition"] == "NOT_ACQUIRED_SUMMARY_ONLY"
    assert by_name["MathleticsHowGamblersManagersandFansUseMathematicsinSports2nded.pdf"]["errata_disposition"] == "NOT_ACQUIRED_SUMMARY_ONLY"

    m1 = json.loads((REPO_ROOT / "data" / "mind" / "needed_books_acquisition_manifest_2026_11_29.json").read_text(encoding="utf-8"))
    rkeys = {r["key"]: r for r in m1["remote_results"]}
    assert "peng_ding_causal_inference" in rkeys and rkeys["peng_ding_causal_inference"]["author"] == "Peng Ding"
    assert any(b["author"] == "Babette A. Brumback" and "NOT_ACQUIRED" in b["status"] for b in m1["borrow_and_unlocated"])

    # Archive (2) scheme-teams & market-games + VAKYR + Walsh-Joshi live on L17/L26/slate board
    for gm in ("2026_09_JAX_BAL", "2026_09_BUF_DEN"):
        pkt = json.loads((REPO_ROOT / "data" / "context_packets" / f"{gm}.json").read_text(encoding="utf-8"))
        l17 = pkt["layers"]["L17_player_vs_scheme"]["signals"]
        l26 = pkt["layers"]["L26_market_price_check_last"]["signals"]
        assert l17["scheme_teams_2026_atlas"]["teams_loaded"] == 32
        assert l26["book_methods_97files_audit"]["archive2_market_games_home"]["games"] >= 8
        assert l26["book_methods_97files_audit"]["vakyr_cycle_calibration_report"]["known_weaknesses_count"] >= 3
        assert l26["book_methods_97files_audit"]["krippendorff_thresholds"]["standard"] == 0.8

    sb = json.loads((REPO_ROOT / "intelligence" / "reasoning_engine" / "traces" / "slate-board-w13-final.json").read_text(encoding="utf-8"))
    bm = sb["book_methods_97files_artifact"]
    assert bm["archive2_scheme_teams_loaded"] == 32
    assert bm["archive2_market_games_teams_loaded"] == 32
    assert bm["walsh_joshi_bin_occupancy_20"] >= 0.80
    assert bm["vakyr_cycle_calibration_report"]["brier_model"] < bm["vakyr_cycle_calibration_report"]["brier_constant_base_rate"]

    # Strict ASCII invariant on PROVENANCE.md
    prov = (REPO_ROOT / "intelligence" / "PROVENANCE.md").read_text(encoding="utf-8")
    assert all(ord(ch) < 128 for ch in prov)
