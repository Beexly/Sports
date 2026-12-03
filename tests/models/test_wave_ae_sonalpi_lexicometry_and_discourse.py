"""Wave AE Tests: Clean-Room Qualitative Lexicometry (Lafon 1980), SVD Correspondence
Analysis (AFC), Coach Interview Spontaneity/Bide, Syntagmatic Word-Tree Entropy,
Bijective Pseudonymization, GPL-3.0 Quarantine, Equation Matrix Hash & LanceDB Sync.
"""
from __future__ import annotations

import pytest
import hashlib
import json
import math
from pathlib import Path
import re

import numpy as np

from intelligence.corpus.lancedb_hybrid_mind_rag import query_mind_hybrid
from intelligence.eval.wave_y_freshqa_are_sxs_and_beat_engine import (
    evaluate_coach_press_conference_and_beat_discourse,
)
from intelligence.features.wave_ae_qualitative_lexicometry_and_coach_discourse_engine import (
    SONALPI_GPL_QUARANTINE_MANIFEST,
    compute_correspondence_analysis_afc,
    compute_lafon_hypergeometric_specificity,
    compute_lexical_richness_laws,
    compute_pivot_word_tree_branching_entropy,
    compute_speaker_turn_diarization_stats,
    evaluate_interview_lexical_spontaneity,
    parse_timestamped_transcript_turns,
    verify_and_apply_alias_safe_pseudonymization,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_sonalpi_gpl3_quarantine_and_lafon_extreme_tail() -> None:
    assert SONALPI_GPL_QUARANTINE_MANIFEST["license"] == "GPL-3.0"
    assert SONALPI_GPL_QUARANTINE_MANIFEST["gpl_quarantined"] is True
    assert SONALPI_GPL_QUARANTINE_MANIFEST["direct_code_reuse_allowed"] is False

    # Standard range matches positive/negative polarity vs expectation
    pos = compute_lafon_hypergeometric_specificity(total_tokens_gt=1000, subcorpus_tokens_pt=100, term_global_freq_f=50, term_subcorpus_freq_k=20)
    neg = compute_lafon_hypergeometric_specificity(total_tokens_gt=1000, subcorpus_tokens_pt=100, term_global_freq_f=50, term_subcorpus_freq_k=0)
    assert pos["polarity"] == "POS" and pos["signed_specificity"] > 3.0
    assert neg["polarity"] == "NEG" and neg["signed_specificity"] < -1.0

    # Extreme corpus size N=1,000,000 must NEVER underflow to 0/NaN
    ext = compute_lafon_hypergeometric_specificity(total_tokens_gt=1_000_000, subcorpus_tokens_pt=50_000, term_global_freq_f=1_000, term_subcorpus_freq_k=400)
    assert math.isfinite(ext["signed_specificity"]) and ext["signed_specificity"] > 100.0

    rich = compute_lexical_richness_laws(["blitz", "pressure", "blitz", "zone", "cover", "stunt"])
    assert rich["tokens_n"] == 6 and rich["vocab_v"] == 5 and rich["hapax_v1"] == 4
    assert rich["guiraud_root_ttr"] > 1.5 and 0.0 < rich["herdan_c"] < 1.0


def test_correspondence_analysis_afc_svd_and_supplementary_projection() -> None:
    mat = np.array(
        [
            [42, 8, 5, 12, 2, 1],
            [6, 38, 10, 4, 15, 3],
            [9, 5, 35, 11, 20, 4],
            [25, 18, 6, 30, 8, 22],
            [40, 9, 6, 13, 3, 2],  # supplementary row close to row 0
        ],
        dtype=np.float64,
    )
    rows = ["r0", "r1", "r2", "r3", "r_sup"]
    cols = ["c0", "c1", "c2", "c3", "c4", "c5"]
    # Retain full non-trivial rank = min(4 - 1, 6 - 1) = 3 for exact invariant checks
    afc = compute_correspondence_analysis_afc(
        mat, row_labels=rows, col_labels=cols, active_row_mask=[True, True, True, True, False], n_components=3
    )

    # Exact identity: total_inertia == chi2 / N
    assert abs(afc["total_inertia"] - (afc["chi2_stat"] / afc["grand_total_n"])) < 1e-6
    assert abs(sum(afc["eigenvalues"]) - afc["total_inertia"]) < 1e-6
    # Full rank cos2 sums to 1.0 along every active row and column
    assert np.allclose(np.sum(afc["row_cos2"], axis=1), np.ones(4), atol=1e-6)
    assert np.allclose(np.sum(afc["col_cos2"], axis=1), np.ones(6), atol=1e-6)
    # Column contributions along each axis sum to 1.0
    assert np.allclose(np.sum(afc["col_contributions"], axis=0), np.ones(3), atol=1e-6)
    # Supplementary row r_sup has similar profile to r0 -> closer to r0 than r1 in 3D factor space
    sup = np.array(afc["supplementary_row_coordinates"]["r_sup"])
    d0 = float(np.linalg.norm(sup - afc["row_coordinates"][0]))
    d1 = float(np.linalg.norm(sup - afc["row_coordinates"][1]))
    assert d0 < d1


def test_coach_spontaneity_bide_cliche_tree_and_pseudonymization() -> None:
    vtt = "WEBVTT\n\n00:00.000 --> 00:06.000\nCoach: Heavy protection scheme changes first.\n\n00:07.000 --> 00:11.000\nReporter?: Any hamstring setback?\n\n00:11.500 --> 00:17.000\nCoach: Taking it day to day.\n"
    srt = "1\n00:00:00,000 --> 00:00:05,000\nReporter?: Any protection worries?\n\n2\n00:00:05,500 --> 00:00:12,000\nCoach: Protection holds firm, day to day recovery.\n"
    turns1 = parse_timestamped_transcript_turns(vtt)
    turns2 = parse_timestamped_transcript_turns(srt)
    assert len(turns1) == 3 and turns1[1]["is_question"] is True
    diar = compute_speaker_turn_diarization_stats(turns1)
    assert diar["speaker_count"] == 2 and diar["total_duration_sec"] > 10.0

    # Wired live through Wave Y
    wired = evaluate_coach_press_conference_and_beat_discourse(
        [turns1, turns2], target_terms=["protection", "hamstring"], cliche_pivots=["day", "recovery"]
    )
    sp = wired["spontaneity_audit"]["terms"]
    assert sp["protection"]["spontaneous_interview_count"] == 1
    assert sp["protection"]["prompted_only_interview_count"] == 1
    assert sp["hamstring"]["bide_dodge_interview_count"] == 1

    # Cliche boilerplate ("day to day" repeated) has higher rigidity / lower branching entropy than diverse continuation
    tr_rigid = compute_pivot_word_tree_branching_entropy(["we take it day to day", "still day to day now", "day to day approach"], "day")
    tr_div = compute_pivot_word_tree_branching_entropy(["blitz outside right gap", "blitz zero cover middle", "blitz heavy slot safety"], "blitz")
    assert tr_rigid["cliche_rigidity_score"] > tr_div["cliche_rigidity_score"]
    assert tr_div["right_branching_entropy_bits"] > tr_rigid["right_branching_entropy_bits"]

    # Pseudonymization blocks colliding aliases & leaves 0 leaks on valid rules
    bad = verify_and_apply_alias_safe_pseudonymization(
        ["Smith took snaps"],
        [{"entity": "Player A", "aliases": ["Smith"], "pseudonym": "[P1]"}, {"entity": "Player B", "aliases": ["Smith"], "pseudonym": "[P2]"}],
    )
    assert bad["integrity_ok"] is False and bad["alias_collisions"] == ["smith"]
    good = verify_and_apply_alias_safe_pseudonymization(
        ["Jahmyr Gibbs and Gibbs split carries"],
        [{"entity": "Jahmyr Gibbs", "aliases": ["Gibbs"], "pseudonym": "[RB_01]"}],
    )
    assert good["integrity_ok"] is True and good["residual_entity_leaks"] == 0 and good["replacements_applied"] == 2


# Motif Group A (2026-12-03): queries local host LanceDB mind hybrid index
@pytest.mark.host_only
def test_wave_ae_artifacts_matrix_hash_and_lancedb_sync() -> None:
    cat_p = REPO_ROOT / "data" / "engine" / "wave_ae_sonalpi_lexicometry_and_discourse_catalog_2026_11_24.json"
    ev_p = REPO_ROOT / "data" / "eval" / "wave_ae_sonalpi_lexicometry_and_discourse_benchmark_2026_11_24.json"
    ev_ad_p = REPO_ROOT / "data" / "eval" / "wave_ad_alphaxiv_mcp_and_private_library_benchmark_2026_11_24.json"
    sh_p = REPO_ROOT / "data" / "mind_staging" / "mind_2026_11_24_wave_ae_sonalpi_lexicometry_and_discourse.jsonl"
    doc_p = REPO_ROOT / "docs" / "engine" / "research" / "2026-11-24" / "wave_ae_sonalpi_lexicometry_and_discourse_synthesis_2026_11_24.md"

    token_prefix = "axv" + "2_"
    for p in (cat_p, ev_p, sh_p, doc_p):
        assert p.is_file(), f"Missing {p}"
        txt = p.read_text(encoding="utf-8")
        assert all(ord(c) < 128 for c in txt), f"Non-ASCII in {p}"
        assert not re.search(r"C:[\\/]+Users", txt, re.I), f"User path leak in {p}"
        assert token_prefix not in txt, f"Secret substring in {p}"

    cat = json.loads(cat_p.read_text(encoding="utf-8"))
    assert cat["source_quarantine_manifest"]["license"] == "GPL-3.0"
    assert cat["source_quarantine_manifest"]["direct_code_reuse_allowed"] is False

    ev = json.loads(ev_p.read_text(encoding="utf-8"))
    ev_ad = json.loads(ev_ad_p.read_text(encoding="utf-8"))
    assert ev["lancedb_index_summary"]["doc_count"] == ev_ad["lancedb_index_summary"]["doc_count"]
    assert ev["lancedb_index_summary"]["doc_count"] >= 20366
    assert ev["benchmark_1_priority_corpus_lafon"]["chunks_evaluated"] == 2015
    assert ev["benchmark_2_docs_buckets_afc"]["chi2_stat"] > 0.0

    mat = json.loads((REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json").read_text(encoding="utf-8"))
    chk = hashlib.sha256(
        json.dumps({k: v for k, v in mat.items() if k != "matrix_sha256"}, sort_keys=True, ensure_ascii=True).encode("utf-8")
    ).hexdigest()
    assert mat["matrix_sha256"] == chk
    eq_ids = {e.get("id") for e in mat.get("equations", [])}
    assert {f"EQ-WAE-{i:03d}" for i in range(1, 6)}.issubset(eq_ids)

    hits = query_mind_hybrid("Lafon hypergeometric specificity correspondence analysis coach spontaneity", top_k=3)
    assert len(hits) == 3
