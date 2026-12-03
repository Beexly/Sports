"""Wave W tests: 96 Google Drive links catalog & compliance/commercial quarantines,
7 clean-room mathematical kernels, additive LanceDB recall, and ASCII/privacy hygiene.
"""
from __future__ import annotations

import pytest
import json
import re
from pathlib import Path

from intelligence.corpus.lancedb_hybrid_mind_rag import query_mind_hybrid
from intelligence.features.wave_w_alt_ladder_forecast_bandit_kernels import (
    compute_4d_training_memory_budget,
    compute_armstrong_damped_forecast_combination,
    compute_bonus_hedge_and_freebet_ev,
    compute_hedge_and_ucb_ensemble_weights,
    compute_levitin_bayes_base_rate_audit,
    compute_slo_multiwindow_burn_rate,
    reverse_engineer_alt_ladder_pricing_kernel,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_wave_w_seven_clean_room_kernels() -> None:
    rungs = [
        (-7.5, +175, -210),
        (-6.5, +155, -185),
        (-5.5, +138, -162),
        (-4.5, +122, -142),
        (-3.5, +104, -122),
        (-2.5, -135, +115),
        (-1.5, -162, +138),
    ]
    lad = reverse_engineer_alt_ladder_pricing_kernel(rungs)
    assert lad["n_rungs"] == 7
    assert -4.5 < lad["mu_gauss"] < -2.0
    assert 6.0 < lad["sigma_gauss"] < 20.0
    assert lad["gauss_rmse"] < 0.03

    comb = compute_armstrong_damped_forecast_combination(
        [0.52, 0.55, 0.56, 0.54, 0.59],
        historical_mse=[0.24, 0.23, 0.235, 0.245, 0.25],
        trend_slope=0.01,
        horizon=2,
        damping_phi=0.8,
    )
    assert 0.54 < comb["combined_forecast"] < 0.60
    assert comb["diversity_ambiguity"] > 0.0

    bayes = compute_levitin_bayes_base_rate_audit(0.10, 0.85, 0.25)
    assert 0.25 < bayes["posterior_prob"] < 0.30
    assert bayes["base_rate_fallacy_gap"] > 0.50

    hw = compute_hedge_and_ucb_ensemble_weights([10.0, 14.0, 12.0], [20, 10, 15], eta=0.3, total_rounds=45)
    assert abs(sum(hw["hedge_weights"]) - 1.0) < 1e-9
    assert hw["best_expert_idx"] == 0
    assert hw["ucb_exploration_bonus"][1] > hw["ucb_exploration_bonus"][0]

    fb = compute_bonus_hedge_and_freebet_ev(back_decimal_odds=5.0, lay_decimal_odds=5.1, stake=100.0, stake_returned=False, lay_commission=0.0)
    assert 0.75 < fb["conversion_ratio"] < 0.82

    slo_ok = compute_slo_multiwindow_burn_rate(0.01, 0.002, slo_target=0.995)
    slo_page = compute_slo_multiwindow_burn_rate(0.08, 0.04, slo_target=0.995)
    assert slo_ok["page_alert"] is False
    assert slo_page["page_alert"] is True

    mem = compute_4d_training_memory_budget(8.0, 4096, 1, dp=4, zero_stage=3)
    assert mem["total_per_gpu_gb"] > 0.0
    mem_no_shard = compute_4d_training_memory_budget(8.0, 4096, 1, dp=1, zero_stage=0)
    assert mem["total_per_gpu_gb"] < mem_no_shard["total_per_gpu_gb"]


# Motif Group A (2026-12-03): queries local host LanceDB mind hybrid index
@pytest.mark.host_only
def test_wave_w_catalog_compliance_lancedb_and_hygiene() -> None:
    cat_p = REPO_ROOT / "data" / "engine" / "wave_w_96_drive_links_catalog_2026_11_23.json"
    eval_p = REPO_ROOT / "data" / "eval" / "wave_w_96_drive_links_and_kernels_audit_2026_11_23.json"
    shard_p = REPO_ROOT / "data" / "mind_staging" / "mind_2026_11_23_wave_w_96_drive_links_and_vaults.jsonl"
    doc_p = REPO_ROOT / "docs" / "engine" / "research" / "2026-11-23" / "wave_w_96_drive_links_and_vaults_audit_2026_11_23.md"
    mod_p = REPO_ROOT / "intelligence" / "features" / "wave_w_alt_ladder_forecast_bandit_kernels.py"

    for p in (cat_p, eval_p, shard_p, doc_p, mod_p):
        assert p.is_file(), f"Missing {p}"
        txt = p.read_text(encoding="utf-8")
        assert all(ord(c) < 128 for c in txt), f"Non-ASCII in {p}"
        assert not re.search(r"C:\\Users|C:/Users|C:\\\\Users", txt, re.I), f"User path leak in {p}"
        assert not re.search(r"(tax|medical|ssn|password|divorce|mortgage|baxley|charcuterie)", txt, re.I)

    cat = json.loads(cat_p.read_text(encoding="utf-8"))
    assert cat["privacy_filter_enforced"] is True
    assert cat["commercial_book_quarantine_enforced"] is True
    assert cat["polymarket_compliance_hold_enforced"] is True
    assert cat["submitted_drive_ids_total"] == 96
    assert cat["polymarket_quarantined_count"] == 6
    assert cat["vault_unique_safe_titles_count"] >= 180

    by_drive_id = {x["drive_id"]: x for x in cat["submitted_96_links"]}
    assert by_drive_id["1NXGVX9aMu_KMLfBKfiZOivFS63xUpCin"]["status"] == "COMPLIANCE_HOLD_RESEARCH_REF_ONLY"
    assert by_drive_id["1NXGVX9aMu_KMLfBKfiZOivFS63xUpCin"]["production_allowed"] is False
    assert by_drive_id["1S_FW-tooYlr5NS03GcfSm2bvHfJxjeD7"]["production_allowed"] is False
    assert by_drive_id["1S_FW-tooYlr5NS03GcfSm2bvHfJxjeD7"]["learn_and_reason_only"] is True
    assert by_drive_id["1Tz4940jRyTICuHnCSjQ02j63yS-uI3zV"]["production_allowed"] is True

    ev = json.loads(eval_p.read_text(encoding="utf-8"))
    assert ev["lancedb_index_summary"]["doc_count"] >= 20000
    hits = query_mind_hybrid("alternate ladder pricing kernel sigma", top_k=5)
    assert len(hits) == 5

    mat = json.loads((REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json").read_text(encoding="utf-8"))
    eq_ids = {e.get("id") for e in mat.get("equations", [])}
    assert {f"EQ-WW-00{i}" for i in range(1, 8)}.issubset(eq_ids)
