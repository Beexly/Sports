"""Wave Z tests: GSE-Omega v3.0 kernels, non-greedy Agent-R splicing, BrowseConf, GRPO-LOO,
PROBAST/DCA, Meta ARE IRLS Huber RFID, online ACI, RSPL/SEPL lineage, 5-repo quarantine,
live wiring into SuperLearner v2 & Prop Engine v2, matrix hash sync, and ASCII/path hygiene.
"""
from __future__ import annotations

import pytest
import hashlib
import json
import math
from pathlib import Path
import re
import numpy as np
import pandas as pd

from intelligence.corpus.lancedb_hybrid_mind_rag import query_mind_hybrid
from intelligence.eval.wave_z_foundry_governance_rspl_ara import (
    NON_PREDICTIVE_QUARANTINED_REPOS,
    RsplSeplLineageManager,
    compute_ara_rigor_seal_and_rcb_score,
)
from intelligence.models.continuous_margin_superlearner_v2 import (
    compute_probast_cox_calibration as wired_probast_fn,
    compute_vickers_elkin_dca as wired_dca_fn,
)
from intelligence.models.prop_quantile_matchup_engine import (
    compute_receiver_spatial_leverage as wired_spatial_lev_fn,
    evaluate_ngs_rfid_nonstationary_huber_aci,
)
from intelligence.models.wave_z_gse_omega_v3_autoresearch_engine import (
    browseconf_5node_gh_score_pmf_win_prob,
    compute_grpo_loo_kl_ensemble_weights,
    compute_paired_diebold_mariano,
    compute_probast_cox_calibration,
    compute_receiver_spatial_leverage,
    compute_sample_adaptive_l2,
    compute_vickers_elkin_dca,
    detect_first_error_and_splice_branch,
    fit_predict_weighted_irls_huber,
    orthogonalize_feature_gram_schmidt,
    run_adaptive_conformal_intervals,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_wave_z_mathematical_kernels() -> None:
    assert abs(compute_sample_adaptive_l2(130.0, 1200, 1200) - 130.0) < 1e-9
    assert compute_sample_adaptive_l2(130.0, 2400, 1200) < 130.0

    rng = np.random.default_rng(20261124)
    X_tr = rng.standard_normal((120, 4))
    z_tr = 0.8 * X_tr[:, 0] - 0.5 * X_tr[:, 1] + 0.3 * rng.standard_normal(120)
    X_te = rng.standard_normal((40, 4))
    z_te = 0.8 * X_te[:, 0] - 0.5 * X_te[:, 1] + 0.3 * rng.standard_normal(40)
    z_o_tr, z_o_te, beta = orthogonalize_feature_gram_schmidt(X_tr, z_tr, X_te, z_te)
    assert beta.shape == (5,)
    assert abs(float(np.corrcoef(X_tr[:, 0], z_o_tr)[0, 1])) < 1e-4
    assert z_o_te.shape == (40,)

    sp = detect_first_error_and_splice_branch(
        rollout_steps=[
            {"name": "gs_synergy", "loss": 0.216443},
            {"name": "bad_div_damping", "loss": 0.216767},
        ],
        baseline_loss=0.216460,
        sibling_mutations=[
            {"name": "coupled_l2_125", "loss": 0.216439},
            {"name": "coupled_l2_140", "loss": 0.216455},
        ],
    )
    assert sp["first_error_step"] == 1
    assert sp["valid_prefix_names"] == ["gs_synergy"]
    assert sp["spliced_branch_name"] == "coupled_l2_125"
    assert sp["beats_greedy"] is True

    p_zero = browseconf_5node_gh_score_pmf_win_prob(0.0)
    assert abs(float(p_zero) - 0.5) < 1e-6
    p_vec = browseconf_5node_gh_score_pmf_win_prob([-7.0, 0.0, 7.0])
    assert p_vec.shape == (3,) and p_vec[0] < p_vec[1] < p_vec[2]

    kl = compute_grpo_loo_kl_ensemble_weights([-0.217, -0.218, -0.220], tau_kl=0.0018, neg_damping=0.5)
    assert abs(sum(kl["weights"]) - 1.0) < 1e-8
    assert kl["weights"][0] > kl["weights"][1] > kl["weights"][2]
    assert kl["kl_from_prior"] >= 0.0

    base_l = np.full(150, 0.24)
    cand_l = np.full(150, 0.21) + rng.normal(0.0, 0.02, size=150)
    dm = compute_paired_diebold_mariano(cand_l, base_l, max_lag=6)
    assert dm["dm_z"] < -5.0 and dm["p_value_one_sided"] < 1e-4

    logits_syn = rng.normal(0.0, 1.0, size=3000)
    p_syn = 1.0 / (1.0 + np.exp(-logits_syn))
    y_syn = (rng.random(3000) < p_syn).astype(np.float64)
    probast = compute_probast_cox_calibration(y_syn, p_syn)
    assert 0.85 < probast["cox_slope"] < 1.15 and probast["ece"] < 0.04
    from sklearn.linear_model import LogisticRegression
    lr_ref = LogisticRegression(C=1e6, max_iter=500).fit(logits_syn[:, None], y_syn)
    assert abs(probast["cox_slope"] - float(lr_ref.coef_[0][0])) < 0.01

    dca = compute_vickers_elkin_dca(y_syn, p_syn, thresholds=(0.55, 0.65, 0.75))
    assert dca["all_positive_vs_abstain"] is True
    assert dca["all_beat_pick_all_home"] is True

    X_reg = rng.standard_normal((120, 3))
    y_reg = 4.0 * X_reg[:, 0] + rng.normal(0.0, 0.5, size=120)
    y_reg[0] = 250.0  # extreme outlier
    pred_h = fit_predict_weighted_irls_huber(X_reg, y_reg, np.array([[1.0, 0.0, 0.0]]), l2_alpha=1.0)
    assert 2.0 < float(pred_h[0]) < 6.0

    y_aci = rng.normal(50.0, 12.0, size=600)
    p_aci = np.full(600, 50.0)
    aci90 = run_adaptive_conformal_intervals(y_aci, p_aci, target_coverage=0.90, gamma=0.03, window=150)
    assert 0.84 <= aci90["realized_coverage"] <= 0.96

    assert abs(compute_receiver_spatial_leverage(3.0, 6.0, 0.8) - 0.4) < 1e-9


def test_wave_z_governance_and_live_module_wiring() -> None:
    expected_q = {
        "alibaba/alpha",
        "google-deepmind/lab",
        "liangdabiao/amazon-sorftime-research-MCP-skill",
        "stepfun-ai/gelab-zero",
        "darkzOGx/youtube-automation-agent",
    }
    assert set(NON_PREDICTIVE_QUARANTINED_REPOS.keys()) == expected_q
    for rname, spec in NON_PREDICTIVE_QUARANTINED_REPOS.items():
        assert spec["prediction_weight"] == 0.0
        assert spec["non_predictive_quarantined"] is True
        if rname == "google-deepmind/lab":
            assert spec["gpl_quarantined"] is True

    mgr = RsplSeplLineageManager("abc123")
    mgr.commit_mutation("c1", {"k": 1}, 0.220, "abc123", "keep")
    mgr.commit_mutation("c2", {"k": 2}, 0.225, "abc123", "discard")
    mgr.rollback_to("c1")
    summ = mgr.summary()
    assert summ["active_commit_id"] == "c1" and summ["rolled_back_count"] == 1
    assert mgr.verify_rspl_integrity("abc123") is True and mgr.verify_rspl_integrity("tampered") is False

    ara = compute_ara_rigor_seal_and_rcb_score(
        {
            "line_free_and_causal_verified": True,
            "rspl_integrity_verified": True,
            "non_predictive_quarantine_enforced": True,
            "dm_z_game_brier": -2.5,
            "dm_z_rfid_mae": -5.0,
            "cox_slope": 0.99,
            "ece": 0.02,
            "brier_improvement_bps": 6.0,
            "rfid_mae_improvement_yds": 0.35,
            "aci_90_coverage_error": 0.002,
            "feature_reduction_ratio": 0.20,
        }
    )
    assert ara["ara_mean_score"] >= 85.0
    assert ara["research_claw_bench"]["composite_score"] >= 70.0
    assert ara["research_claw_bench"]["discovery_tier"] == "New-Discovery"

    assert wired_probast_fn is compute_probast_cox_calibration
    assert wired_dca_fn is compute_vickers_elkin_dca
    assert wired_spatial_lev_fn is compute_receiver_spatial_leverage
    assert callable(evaluate_ngs_rfid_nonstationary_huber_aci)


# Motif Group A (2026-12-03): queries local host LanceDB mind hybrid index
@pytest.mark.host_only
def test_wave_z_artifacts_matrix_lancedb_and_hygiene() -> None:
    cat_p = REPO_ROOT / "data" / "engine" / "wave_z_gse_omega_v3_foundry_catalog_2026_11_24.json"
    ev_p = REPO_ROOT / "data" / "eval" / "wave_z_gse_omega_v3_autoresearch_benchmark_2026_11_24.json"
    sh_p = REPO_ROOT / "data" / "mind_staging" / "mind_2026_11_24_wave_z_gse_omega_v3_autoresearch.jsonl"
    doc_p = REPO_ROOT / "docs" / "engine" / "research" / "2026-11-24" / "wave_z_gse_omega_v3_autoresearch_and_rfid_benchmark_2026_11_24.md"

    for p in (cat_p, ev_p, sh_p, doc_p):
        assert p.is_file(), f"Missing {p}"
        txt = p.read_text(encoding="utf-8")
        assert all(ord(c) < 128 for c in txt), f"Non-ASCII in {p}"
        assert not re.search(r"C:[\\/]+Users", txt, re.I), f"User path leak in {p}"

    ev = json.loads(ev_p.read_text(encoding="utf-8"))
    assert ev["lancedb_index_summary"]["doc_count"] > 20241
    omega = ev["omega_v3_line_free_zero_peek_benchmark"]
    assert omega["line_free_verified"] is True
    assert math.isfinite(omega["unseen_holdout_2022_2025"]["v3_master_grpo_kl"]["brier"])
    assert omega["unseen_holdout_2022_2025"]["n"] >= 900

    rfid = ev["ngs_rfid_nonstationary_huber_aci_benchmark"]
    assert rfid["n_oos_player_weeks"] >= 8000
    assert rfid["v3_rfid_mae"] < rfid["naive_mae"]
    assert 0.87 <= rfid["aci_90"]["realized_coverage"] <= 0.93

    mat = json.loads((REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json").read_text(encoding="utf-8"))
    chk = hashlib.sha256(
        json.dumps({k: v for k, v in mat.items() if k != "matrix_sha256"}, sort_keys=True, ensure_ascii=True).encode("utf-8")
    ).hexdigest()
    assert mat["matrix_sha256"] == chk
    eq_ids = {e.get("id") for e in mat.get("equations", [])}
    assert {f"EQ-WZ-00{i}" for i in range(1, 9)}.issubset(eq_ids)

    hits = query_mind_hybrid("BrowseConf 5-node Gauss-Hermite GRPO-LOO", top_k=3)
    assert len(hits) == 3
