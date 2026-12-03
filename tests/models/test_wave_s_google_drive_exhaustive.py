"""Wave S tests: Google Drive exhaustive non-personal sweep, PFR quarantine, LanceDB recall & hygiene."""
from __future__ import annotations

import pytest
import json
from pathlib import Path
import re

from intelligence.corpus.lancedb_hybrid_mind_rag import query_mind_hybrid

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_wave_s_catalog_privacy_quarantine_and_hygiene() -> None:
    cat_p = REPO_ROOT / "data" / "engine" / "wave_s_google_drive_exhaustive_catalog_2026_11_23.json"
    eval_p = REPO_ROOT / "data" / "eval" / "wave_s_google_drive_lancedb_and_corpus_audit_2026_11_23.json"
    shard_p = REPO_ROOT / "data" / "mind_staging" / "mind_2026_11_23_wave_s_google_drive_exhaustive_corpus.jsonl"
    assert cat_p.is_file() and eval_p.is_file() and shard_p.is_file()

    for p in (cat_p, eval_p, shard_p):
        txt = p.read_text(encoding="utf-8")
        assert all(ord(c) < 128 for c in txt), f"Non-ASCII in {p}"
        assert not re.search(r"C:\\Users|C:/Users", txt, re.I), f"Local user path in {p}"
        # Strict privacy verification
        assert not re.search(r"(tax|medical|ssn|password|divorce|mortgage|baxley|charcuterie)", txt, re.I)

    cat = json.loads(cat_p.read_text(encoding="utf-8"))
    assert cat["privacy_filter_enforced"] is True
    assert cat["postgame_and_pfr_quarantined"]["production_allowed"] is False
    assert cat["postgame_and_pfr_quarantined"]["learn_and_reason_only"] is True
    assert cat["sports_research_papers"]["total_pdfs_indexed_in_folder"] >= 800

    mat = json.loads((REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json").read_text(encoding="utf-8"))
    eq_ids = {e.get("id") for e in mat.get("equations", [])}
    assert mat["total_equations"] >= 10000
    assert {"EQ-WR-001", "EQ-WR-008", "EQ-WS-001", "EQ-WS-007"}.issubset(eq_ids)


# Motif Group A (2026-12-03): queries local host LanceDB mind hybrid index
@pytest.mark.host_only
def test_wave_s_lancedb_live_hybrid_recall() -> None:
    ev = json.loads((REPO_ROOT / "data" / "eval" / "wave_s_google_drive_lancedb_and_corpus_audit_2026_11_23.json").read_text(encoding="utf-8"))
    assert ev["lancedb_index_summary"]["doc_count"] >= 13200
    hits = query_mind_hybrid("Dixon-Coles bivariate Poisson low score tau", top_k=5)
    assert len(hits) == 5
    joined = " ".join(h["title"] + " " + h["snippet"] for h in hits).lower()
    assert "dixon" in joined or "poisson" in joined or "tau" in joined
