"""Wave V tests: OSF 9szk6 ('Goal-line Algorithms'), Google Drive vetted books,
additive LanceDB hybrid recall, commercial book quarantine, and 8 mathematical kernels.
"""
from __future__ import annotations

import pytest
import json
import re
from pathlib import Path

from intelligence.corpus.lancedb_hybrid_mind_rag import query_mind_hybrid
from intelligence.features.wave_v_drive_books_and_osf_kernels import (
    compute_2026_dynamic_kickoff_ep_delta,
    compute_low_score_state_flip_volatility,
    compute_narrative_overreaction_shrinkage,
    compute_sgp_correlation_multiplier,
    compute_synthetic_hold,
    compute_ten_second_runoff_clock_impact,
    log_domain_sinkhorn_ot,
    solve_2x2_playcalling_nash_equilibrium,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_wave_v_eight_clean_room_kernels() -> None:
    hold = compute_synthetic_hold([2.05, 1.95], [2.05, 1.95])
    assert hold["synthetic_overround"] < 1.0
    assert hold["is_synthetic_arb"] == 1.0

    sgp = compute_sgp_correlation_multiplier(
        [0.52, 0.52],
        [[1.0, 0.55], [0.55, 1.0]],
        n_draws=5000,
    )
    assert sgp["correlation_multiplier"] > 1.10

    ko_tb = compute_2026_dynamic_kickoff_ep_delta("endzone_touchback")
    ko_short = compute_2026_dynamic_kickoff_ep_delta("short_of_landing_zone")
    assert ko_tb["expected_start_own_yd"] == 35.0
    assert ko_short["ep_vs_legacy_25_baseline"] > ko_tb["ep_vs_legacy_25_baseline"] > 0.0

    runoff = compute_ten_second_runoff_clock_impact(9.0, 0, 1, True, True)
    assert runoff["ends_half_immediately"] == 1.0
    assert runoff["post_runoff_seconds"] == 0.0

    nash = solve_2x2_playcalling_nash_equilibrium([[-0.08, 0.14], [0.22, -0.05]])
    assert 0.0 < nash["off_run_prob"] < 1.0
    assert 0.0 < nash["def_box_prob"] < 1.0

    ot = log_domain_sinkhorn_ot(
        [[0.0, 1.0], [1.0, 0.0]],
        [0.6, 0.4],
        [0.4, 0.6],
        reg=0.05,
        n_iters=120,
    )
    assert ot["marginal_l1_error"] < 1e-4

    flip_low = compute_low_score_state_flip_volatility(1.2, 1.1)
    flip_high = compute_low_score_state_flip_volatility(4.5, 4.2)
    assert flip_low["state_flip_volatility"] > flip_high["state_flip_volatility"]

    shrink = compute_narrative_overreaction_shrinkage(0.78, 0.52, recency_sample_games=2, hype_dispersion_z=2.0)
    assert 0.52 < shrink["shrunk_prob"] < 0.62


# Motif Group A (2026-12-03): queries local host LanceDB mind hybrid index
@pytest.mark.host_only
def test_wave_v_catalog_quarantine_lancedb_and_hygiene() -> None:
    cat_p = REPO_ROOT / "data" / "engine" / "wave_v_osf_and_drive_books_catalog_2026_11_23.json"
    eval_p = REPO_ROOT / "data" / "eval" / "wave_v_osf_and_drive_books_audit_2026_11_23.json"
    shard_p = REPO_ROOT / "data" / "mind_staging" / "mind_2026_11_23_wave_v_osf_9szk6_and_drive_books.jsonl"
    doc_p = REPO_ROOT / "docs" / "engine" / "research" / "2026-11-23" / "wave_v_osf_9szk6_and_drive_books_audit_2026_11_23.md"
    mod_p = REPO_ROOT / "intelligence" / "features" / "wave_v_drive_books_and_osf_kernels.py"

    for p in (cat_p, eval_p, shard_p, doc_p, mod_p):
        assert p.is_file(), f"Missing {p}"
        txt = p.read_text(encoding="utf-8")
        assert all(ord(c) < 128 for c in txt), f"Non-ASCII in {p}"
        assert not re.search(r"C:\\Users|C:/Users", txt, re.I), f"User path leak in {p}"
        assert not re.search(r"(tax|medical|ssn|password|divorce|mortgage|baxley|charcuterie)", txt, re.I)

    cat = json.loads(cat_p.read_text(encoding="utf-8"))
    assert cat["privacy_filter_enforced"] is True
    assert cat["commercial_book_quarantine_enforced"] is True
    assert cat["osf_9szk6"].get("registration_id") == "9szk6" or cat["osf_9szk6"]["url"] == "https://osf.io/9szk6"
    assert cat["books_synced_and_extracted"] >= 18
    by_id = {b["id"]: b for b in cat["books"]}
    assert by_id["book_ed_miller_logic"]["production_allowed"] is False
    assert by_id["book_ed_miller_logic"]["learn_and_reason_only"] is True
    assert by_id["book_2026_nfl_rulebook"]["production_allowed"] is True

    ev = json.loads(eval_p.read_text(encoding="utf-8"))
    assert ev["lancedb_index_summary"]["doc_count"] >= 13200
    hits = query_mind_hybrid("Ed Miller synthetic hold", top_k=5)
    assert len(hits) == 5

    mat = json.loads((REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json").read_text(encoding="utf-8"))
    eq_ids = {e.get("id") for e in mat.get("equations", [])}
    assert {"EQ-WV-001", "EQ-WV-002", "EQ-WV-003", "EQ-WV-004", "EQ-WV-005", "EQ-WV-006"}.issubset(eq_ids)
