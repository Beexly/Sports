"""Unit & integration tests for Sovereign V70 12-Repo Clean-Room & V54 Gap-Closure Engine (BK-613..BK-624)."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from intelligence.engine.canonical_unified_engine import get_canonical_unified_spine_status
from intelligence.engine.master_module_accountability_registry import (
    build_master_module_accountability_ledger,
)
from intelligence.kernels import (
    GH12_LICENSE_CLASSIFICATION,
    SOVEREIGN_V70_KERNEL_IDS,
    bk613_minimind_rope_swiglu_distiller,
    bk614_openvino_asymmetric_int8_drift_gate,
    bk615_nginx_leaky_bucket_swr_sleep_gate,
    bk616_cleanroom_adaptive_range_work_stealing,
    bk617_autoclip_submodular_wpa_summarizer,
    bk618_plannotator_plan_diff_approval_gate,
    bk619_nod_ocr_dag_idempotency_and_blast_radius,
    bk620_lean_formal_simplex_and_kelly_witness,
    bk621_stitch_cwv_contrast_and_speculation_budget,
    bk622_cleanroom_thermal_duty_cycle_controller,
    bk623_five_rung_scholarly_doi_surname_cascade,
    bk624_mtpro2_pua_decoder_and_halmos_sigma_ring_verifier,
    damerau_levenshtein_distance,
    evaluate_sovereign_v70_suite,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_bk613_minimind_rope_norm_preservation_and_bounded_logit() -> None:
    res = bk613_minimind_rope_swiglu_distiller(
        [[1.2, -0.8, 0.5, 2.1], [-0.4, 1.5, -1.1, 0.3], [0.9, 0.2, 1.7, -0.6]],
        teacher_logits=[0.8, -0.2, 0.1, -0.5],
        max_abs_logit_delta=0.35,
    )
    assert res["kernel_id"] == "BK-613"
    assert res["rope_norm_preservation_error"] < 1e-12
    assert -0.35 <= res["bounded_logit_delta"] <= 0.35
    assert res["distillation_kl_loss"] >= 0.0


def test_bk614_openvino_int8_quantization_drift_gate() -> None:
    rng = np.random.default_rng(70)
    W = rng.normal(0.0, 0.35, size=(6, 8))
    X = rng.normal(0.0, 1.0, size=(64, 8))
    y = (np.mean(X @ W.T, axis=1) > 0.0).astype(int)
    res = bk614_openvino_asymmetric_int8_drift_gate(W, X, y, max_brier_drift=0.002, max_ece_drift=0.02)
    assert res["kernel_id"] == "BK-614"
    assert res["abs_brier_drift"] <= 0.002
    assert res["gate_passed"] is True


def test_bk615_nginx_leaky_bucket_swr_and_dst_chicago_sleep_shield() -> None:
    # Burst of 5 at t=0 when burst_capacity=3 -> 3 accepted, 2 rejected (429)
    awake = bk615_nginx_leaky_bucket_swr_sleep_gate(
        [0.0, 0.0, 0.0, 0.0, 0.0],
        now_utc_iso="2026-11-28T16:00:00Z",  # 10:00 CST (awake)
        cache_age_sec=500.0,
        fresh_ttl_sec=60.0,
        swr_ttl_sec=300.0,
        burst_capacity=3,
    )
    assert awake["accepted_requests"] == 3
    assert awake["rejected_429_requests"] == 2
    assert awake["neon_sleep_active"] is False
    assert awake["http_status"] == 200

    # Expired miss inside 02:30-06:30 America/Chicago (CST 09:00 UTC = 03:00 CST; CDT 08:00 UTC = 03:00 CDT) -> 503 shield
    cst_sleep = bk615_nginx_leaky_bucket_swr_sleep_gate(
        [0.0],
        now_utc_iso="2026-11-28T09:00:00Z",
        cache_age_sec=500.0,
    )
    cdt_sleep = bk615_nginx_leaky_bucket_swr_sleep_gate(
        [0.0],
        now_utc_iso="2026-07-15T08:00:00Z",
        cache_age_sec=500.0,
    )
    assert cst_sleep["neon_sleep_active"] is True
    assert cst_sleep["origin_wakeup_permitted"] is False
    assert cst_sleep["http_status"] == 503
    assert cdt_sleep["neon_sleep_active"] is True
    assert cdt_sleep["http_status"] == 503


def test_bk616_and_bk622_copyleft_quarantined_clean_room_specs() -> None:
    r616 = bk616_cleanroom_adaptive_range_work_stealing(50_000_000, [200.0, 100.0, 50.0])
    assert r616["copyleft_quarantined_clean_room_spec_only"] is True
    assert r616["spdx_license"] == "GPL-3.0"
    assert r616["exact_byte_partition_verified"] is True
    assert r616["work_steal_executed"] is True

    r622 = bk622_cleanroom_thermal_duty_cycle_controller(workload_steps=40, target_temp_c=72.0, thermal_limit_c=82.0)
    assert r622["copyleft_quarantined_clean_room_spec_only"] is True
    assert r622["spdx_license"] == "LGPL-3.0"
    assert r622["stayed_below_thermal_limit"] is True


def test_bk617_bk618_bk619_bk620_bk621_invariants() -> None:
    r617 = bk617_autoclip_submodular_wpa_summarizer(
        [0.35, 0.02, -0.42, 0.28],
        [15.0, 15.0, 15.0, 15.0],
        [[1.0, 0.0], [0.99, 0.01], [0.0, 1.0], [-0.7, 0.7]],
        budget_sec=32.0,
    )
    assert r617["used_duration_sec"] <= 32.0
    assert 2 in r617["selected_play_indices"]  # highest |WPA| = 0.42 selected

    untampered = bk618_plannotator_plan_diff_approval_gate(["a"], ["a", "b"], ["a", "b"])
    tampered = bk618_plannotator_plan_diff_approval_gate(["a"], ["a", "b"], ["a", "b_mutated"])
    assert untampered["execution_permitted"] is True
    assert tampered["post_approval_tamper_detected"] is True
    assert tampered["execution_permitted"] is False

    dag = bk619_nod_ocr_dag_idempotency_and_blast_radius(
        [("n1", "n2"), ("n2", "n3"), ("n2", "n4")],
        ["n1"],
    )
    assert dag["is_acyclic"] is True
    assert dag["transitive_blast_radius_count"] == 3
    assert dag["risk_tier"] == "MEDIUM"

    lean = bk620_lean_formal_simplex_and_kelly_witness(
        [0.5238, 0.5238],
        [0.50, 0.50],
        [0.25, 0.25, 0.75, 0.75],
        [0, 0, 1, 1],
    )
    assert lean["all_theorems_proved"] is True
    assert lean["murphy_identity_abs_error"] < 1e-12

    cwv = bk621_stitch_cwv_contrast_and_speculation_budget(
        "#FFFFFF",
        "#0B0F17",
        lcp_ms=1800.0,
        inp_ms=110.0,
        cls_score=0.03,
        candidate_prefetch_paths=["/ev", "/record", "/admin", "/api/proof/epochs", "/checkout"],
    )
    assert cwv["wcag_aaa_normal_pass"] is True
    assert cwv["cwv_p75_all_good"] is True
    assert cwv["approved_prefetch_urls"] == ["/ev", "/record"]


def test_bk623_five_rung_cascade_and_bk624_mtpro2_halmos_sigma_ring() -> None:
    # Adjacent transposition "Brier" <-> "Breir" has Damerau-Levenshtein distance 1 (not 2!)
    assert damerau_levenshtein_distance("Brier", "Breir") == 1
    catalog = [
        {"id": "p1", "doi": "10.1214/aos/1176342360", "arxiv_id": "2601.19944", "openalex_id": "W2058404065", "title": "Proper Scoring Rules", "first_author_surname": "Gneiting", "year": 2007},
    ]
    assert bk623_five_rung_scholarly_doi_surname_cascade({"doi": "https://doi.org/10.1214/AOS/1176342360"}, catalog)["rung"] == 1
    assert bk623_five_rung_scholarly_doi_surname_cascade({"arxiv_id": "arXiv:2601.19944v2"}, catalog)["rung"] == 2
    assert bk623_five_rung_scholarly_doi_surname_cascade({"openalex_id": "W2058404065"}, catalog)["rung"] == 3
    assert bk623_five_rung_scholarly_doi_surname_cascade({"title": "proper scoring rules!", "year": 2007}, catalog)["rung"] == 4
    r5 = bk623_five_rung_scholarly_doi_surname_cascade({"first_author_surname": "Gnietnig", "year": 2007}, catalog, min_fuzzy_similarity=0.70)
    assert r5["rung"] == 5 and r5["resolved"] is True

    # Valid sigma-algebra vs non-closed collection
    valid_ring = bk624_mtpro2_pua_decoder_and_halmos_sigma_ring_verifier(
        "\ue009 x \ue007 \ue012: \ue002 p_i = 1",
        [1, 2],
        [[], [1], [2], [1, 2]],
        {1: 0.4, 2: 0.6},
    )
    assert valid_ring["pure_7bit_ascii_verified"] is True
    assert "forall" in valid_ring["decoded_ascii_formula"]
    assert valid_ring["is_halmos_sigma_ring"] is True
    assert valid_ring["is_sigma_algebra_on_universe"] is True
    assert valid_ring["caratheodory_premeasure_valid"] is True

    broken_ring = bk624_mtpro2_pua_decoder_and_halmos_sigma_ring_verifier(
        "P(A)",
        [1, 2],
        [[], [1], [2]],  # missing [1, 2] union!
        {1: 0.4, 2: 0.6},
    )
    assert broken_ring["is_halmos_sigma_ring"] is False


def test_suite_spine_wiring_manifest_and_zero_unclassified_modules() -> None:
    suite = evaluate_sovereign_v70_suite()
    assert tuple(suite["kernel_ids"]) == SOVEREIGN_V70_KERNEL_IDS
    assert len(GH12_LICENSE_CLASSIFICATION) == 12
    assert suite["copyleft_quarantined_repos"] == [
        "XiaoYouChR/Ghost-Downloader-3",
        "vastsa/PI-Desktop",
    ]

    spine = get_canonical_unified_spine_status(REPO_ROOT)
    assert spine["sovereign_v70_kernel_ids"] == list(SOVEREIGN_V70_KERNEL_IDS)
    assert spine["sovereign_v70_gh12_accounted"] == 12

    manifest_path = (
        REPO_ROOT
        / "docs"
        / "data-sources"
        / "research"
        / "2026-11-28"
        / "gh12_and_32downloads_license_quarantine_manifest.json"
    )
    assert manifest_path.is_file()
    raw_bytes = manifest_path.read_bytes()
    assert all(b < 128 for b in raw_bytes)
    manifest = json.loads(raw_bytes.decode("ascii"))
    assert len(manifest["github_12_repositories"]) == 12
    assert len(manifest["out_of_scope_quarantined_uploads"]) == 3
    assert all(item["read_or_wired"] is False for item in manifest["out_of_scope_quarantined_uploads"])

    feed_path = (
        REPO_ROOT
        / "brain"
        / "feeds"
        / "2026-11-28"
        / "2026-11-28-sovereign-v70-gh12-and-real-calibration.jsonl"
    )
    assert feed_path.is_file()

    ledger = build_master_module_accountability_ledger(REPO_ROOT, write_path=None)
    assert ledger["unclassified_modules"] == 0
    assert ledger["syntax_errors_count"] == 0
    v70_rec = next(
        r
        for r in ledger["modules"]
        if r["path"].endswith("sovereign_v70_gh12_minimind_openvino_doi5rung_mtpro2_lean_engine.py")
    )
    assert v70_rec["lane"] == "LANE_1_LIVE_SPINE_ACTIVE"
    assert v70_rec["reachable_live_spine"] is True

    # Verify Step-3 engine, pre-sim, and DFS wiring targets
    from scripts.ops.gse_coach_mind_simulator import evaluate_sovereign_v70_pre_sim_distiller
    from scripts.ops.verify_and_wire_all_layers_before_sim import (
        verify_layer_9_sovereign_v70_gh12_and_v54_gap_closure,
    )
    from intelligence.dfs.institutional_dfs_v2_portfolio import (
        summarize_portfolio_highlights_and_plan_gate_v70,
    )

    coach_v70 = evaluate_sovereign_v70_pre_sim_distiller()
    assert coach_v70["kernel_id"] == "BK-613"
    assert coach_v70["rope_norm_preservation_error"] < 1e-6

    layer9 = verify_layer_9_sovereign_v70_gh12_and_v54_gap_closure()
    assert layer9["verified"] is True and layer9["simulations_executed"] == 0

    dfs_gate = summarize_portfolio_highlights_and_plan_gate_v70([])
    assert dfs_gate["execution_permitted"] is True

    summary_md = (
        REPO_ROOT
        / "docs"
        / "data-sources"
        / "research"
        / "2026-11-28"
        / "gh12_and_v54_gap_closure_summary.md"
    )
    assert summary_md.is_file()
    assert all(b < 128 for b in summary_md.read_bytes())

