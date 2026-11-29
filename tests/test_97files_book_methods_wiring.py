"""Tests for Phase B (garrett-97files-methods-wiring-20261129):
- Complete 97-file verification (0 missing, pure ASCII dossier, dynamic archive (1).zip wired status)
- Strict Polymarket compliance hold (0 *price-gaps* files inside data/, archive (3).zip held)
- 8 extracted mathematical book methods (Krippendorff alpha, O'Donoghue ICC/TEM/SWC, Kvam-Sokol LRMC rematch fit,
  Stark-Woods MMSE autocorrelation, Rizzo BCa + disjoint 2026 vs <=2025 energy distance, Field/Montgomery VIF,
  Walsh-Joshi 2024 Brier/ECE vs accuracy, Kaunitz 2017 post-vig 21-book outlier + AN dispersion, Bergman 2021 bivariate max)
- Live pre-simulation & slate wiring across layer_registry L09/L11/L20/L26, emit_slate_board, wave7_dfs_suite, and sim.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from intelligence.reasoning.book_methods_97files_suite import (
    bergman_exact_expected_max_two_lineups,
    build_and_save_97files_methods_audit,
    krippendorff_alpha_reliability,
    load_97files_methods_audit,
    rizzo_energy_distance_permutation_test,
)


def test_krippendorff_and_bergman_algebraic_invariants():
    # Exact agreement across coders -> alpha == 1.0
    exact = [[1, -1, 0, 1, -1], [1, -1, 0, 1, -1], [1, None, 0, 1, -1]]
    res_exact = krippendorff_alpha_reliability(exact, level="nominal")
    assert res_exact["alpha"] == 1.0

    # Orthogonal/opposite voting -> alpha <= 0.15
    opposed = [[1, 1, -1, -1, 1, -1], [-1, -1, 1, 1, -1, 1]]
    res_opp = krippendorff_alpha_reliability(opposed, level="nominal")
    assert res_opp["alpha"] < 0.15

    # Bergman closed-form E[max(X1, X2)] vs 50,000 correlated Gaussian MC draws
    mu1, sd1, mu2, sd2, rho = 138.0, 22.0, 134.0, 20.0, 0.35
    exact_max = bergman_exact_expected_max_two_lineups(mu1, sd1, mu2, sd2, rho)
    rng = np.random.default_rng(20261129)
    cov = [[sd1 ** 2, rho * sd1 * sd2], [rho * sd1 * sd2, sd2 ** 2]]
    draws = rng.multivariate_normal([mu1, mu2], cov, size=50000)
    mc_max = float(np.mean(np.maximum(draws[:, 0], draws[:, 1])))
    assert abs(exact_max - mc_max) < 0.25

    div_max = bergman_exact_expected_max_two_lineups(mu1, sd1, mu2, sd2, 0.10)
    hi_max = bergman_exact_expected_max_two_lineups(mu1, sd1, mu2, sd2, 0.70)
    assert div_max > hi_max

    # Rizzo energy distance detects synthetic shift cleanly (p < 0.05)
    base = rng.normal(0.0, 1.0, size=120)
    shifted = rng.normal(2.0, 1.0, size=120)
    ed_shift = rizzo_energy_distance_permutation_test(base, shifted, n_perm=99, seed=7)
    assert ed_shift["perm_p_value"] < 0.05


def test_97files_deep_methods_empirical_bounds():
    doc = load_97files_methods_audit()
    assert doc["refit_cadence"] == "weekly_tuesday_post_mnf_settlement"
    m = doc["methods"]

    # O'Donoghue odd vs even week NFL 2026 EPA reliability
    od = m["odonoghue_epa_reliability"]
    assert od["n"] == 32
    assert 0.0 < od["swc"] < od["tem"]

    # Kvam-Sokol LRMC: interior learned beta from rematches, normalized pi
    lrmc = m["kvam_sokol_lrmc_2026"]
    assert lrmc["n_teams"] == 32
    assert lrmc["n_rematch_pairs_fit"] >= 1000
    assert 0.01 < lrmc["logistic_margin_beta"] < 0.25
    assert abs(lrmc["pi_sum"] - 1.0) < 1e-8
    assert lrmc["stationary_residual_max_abs"] < 1e-10

    # Stark-Woods MMSE autocorrelation
    sw = m["stark_woods_mmse_2026"]
    assert sw["n_lag1_team_week_pairs"] > 100
    assert 0.0 <= sw["wiener_mmse_optimal_recency_weight_rho1"] <= 1.0

    # Rizzo BCa & disjoint 2026 vs <=2025 energy distance
    bca = m["rizzo_bca_home_margin_2026"]
    assert bca["ci_lower_95"] < bca["theta_hat"] < bca["ci_upper_95"]
    ed = m["rizzo_energy_distance_2026_vs_historical"]
    assert ed["disjoint_seasons_verified"] is True

    # Field / Montgomery-Runger VIF < 5.0 (CLEAN_LT_5)
    assert m["field_montgomery_vif_ml"]["severity"] == "CLEAN_LT_5"
    assert m["field_montgomery_vif_totals"]["severity"] == "CLEAN_LT_5"
    assert all(v >= 1.0 for v in m["field_montgomery_vif_ml"]["vifs"].values())

    # Walsh-Joshi 2024: includes Brier + ECE + logloss + accuracy
    wj = m["walsh_joshi_2024_model_selection"]
    assert "oos_ece" in wj["selected_by_calibration"]
    assert wj["selected_by_calibration"]["oos_brier"] <= wj["selected_by_accuracy"]["oos_brier"]

    # Kaunitz 2017 post-vig 20-21 bookmakers: subset of 161 games & close sharper than open
    kau = m["kaunitz_2017_multibook_2026"]
    assert 0 < kau["outlier_count"] < kau["n_games_2026"]
    assert kau["close_brier"] < kau["open_brier"]


def test_live_wired_packets_slate_dfs_sim_and_97file_audit():
    # Contrasting packets carry ESPN 2026 rosters (L09/L20) and deep book methods (L11/L26)
    pkt_bal = json.loads((ROOT / "data" / "context_packets" / "2026_09_JAX_BAL.json").read_text(encoding="utf-8"))
    pkt_den = json.loads((ROOT / "data" / "context_packets" / "2026_09_BUF_DEN.json").read_text(encoding="utf-8"))
    for pkt in (pkt_bal, pkt_den):
        l09 = pkt["layers"]["L09_injuries_and_availability"]["signals"]
        l11 = pkt["layers"]["L11_coaching_minds_and_playcallers"]["signals"]
        l20 = pkt["layers"]["L20_usage_snap_route_shares"]["signals"]
        l26 = pkt["layers"]["L26_market_price_check_last"]["signals"]
        assert l09["espn_roster_depth_2026"]["home"]["total_players"] > 50
        assert l20["espn_roster_depth_2026"]["away"]["total_players"] > 50
        assert l11["kvam_sokol_lrmc_2026"]["home_rank"] is not None
        assert l11["odonoghue_epa_reliability"]["n"] == 32
        assert l11["stark_woods_mmse_rho1"] >= 0.0
        assert l26["book_methods_97files_audit"]["field_vif_max"] < 5.0
        assert l26["market_weight_cap"] == 0.08

    # Slate board consumes book methods + LRMC + ESPN roster injury delta
    board = json.loads((ROOT / "intelligence" / "reasoning_engine" / "traces" / "slate-board-w13-final.json").read_text(encoding="utf-8"))
    bm_art = board["book_methods_97files_artifact"]
    assert bm_art["refit_cadence"] == "weekly_tuesday_post_mnf_settlement"
    assert bm_art["espn_rosters_2026_teams_loaded"] == 32
    rb0 = board["games"][0]["ranked_board"]
    assert 0.0 < rb0["lrmc_markov_prob_home"] < 1.0
    assert isinstance(rb0["espn_roster_injured_delta"], int)

    # DFS Wave 7 audit carries Bergman 2021 bivariate max evaluation on live built lineups
    dfs = json.loads((ROOT / "data" / "dfs" / "wave7_dfs_audit_2026_11_28.json").read_text(encoding="utf-8"))
    berg = dfs["bergman_2021_exact_expected_max_audit"]
    assert berg["diversified_rho_0_10_expected_max"] > berg["high_overlap_rho_0_70_expected_max"]

    # Complete 97-file audit & Polymarket hold
    g97 = json.loads((ROOT / "data" / "mind" / "garrett_97files_complete_audit_2026_11_29.json").read_text(encoding="utf-8"))
    assert g97["total_listed_files"] == 97
    assert g97["found_on_disk"] == 97
    assert g97["missing_count"] == 0
    assert g97["in_manifests_count"] == 97
    zips = {z["filename"]: z["status"] for z in g97["zip_datasets_summary"]}
    assert zips["archive (1).zip"] == "EXTRACTED_WIRED_ESPN_ROSTERS_2026"
    assert zips["archive (3).zip"] == "COMPLIANCE_HOLD_POLYMARKET_NOT_WIRED_TO_LIVE_ENGINE"
    assert g97["polymarket_compliance_hold"]["hold_enforced"] is True
    assert len(list((ROOT / "data").rglob("*price-gaps*"))) == 0
