"""Wave K regression tests: live nflreadpy/ff_opportunity causality, Fellegi-Sunter linkage,
spatial tracking physics, LanceDB hybrid Mind RAG, 17-backend OCR/ColPali/AGPL router, and 26-repo catalog.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re

import numpy as np
import pytest

from intelligence.corpus.lancedb_hybrid_mind_rag import (
    build_mind_index,
    query_mind_hybrid,
)
from intelligence.features.multi_season_ngs_ftn_qbr_feature_store import (
    build_asof_player_and_defense_snapshots,
    build_causal_player_week_frame,
)
from intelligence.features.spatial_tracking_graph_physics import (
    compute_receiver_separation_graph_features,
    compute_velocity_weighted_field_control,
)
from intelligence.identity.entity_resolver import (
    CanonicalEntityResolver,
    EntityResolutionContaminationError,
)
from intelligence.identity.fellegi_sunter_linkage import (
    FellegiSunterPlayerLinker,
    normalize_player_name,
    resolve_with_contamination_guard,
)
from intelligence.ingest.multimodal_ocr_visual_router import (
    OCR_BACKEND_REGISTRY,
    build_vlm_ocr_chat_payload,
    colpali_maxsim_score,
    omnidocbench_normalized_edit_fidelity,
    select_optimal_ocr_backend,
    vidore_ndcg_at_k,
)
from intelligence.ingest.nflreadpy_adapter import load_game_pbp

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_nflreadpy_adapter_backwards_compatible_load_game_pbp(monkeypatch) -> None:
    import intelligence.ingest.nflreadpy_adapter as adapter

    class _FakePolars:
        def __init__(self, rows):
            self._rows = rows

        def filter(self, mask):
            return self

        def __getitem__(self, key):
            return 10

        def select(self, cols):
            return self

        def to_dicts(self):
            return self._rows

    sample = [{
        "game_id": "2026_10_BUF_KC",
        "play_id": 101.0,
        "posteam": "BUF",
        "defteam": "KC",
        "down": 1.0,
        "ydstogo": 10.0,
        "yards_gained": 7.0,
        "epa": float("nan"),
        "wp": 0.52,
    }]
    monkeypatch.setattr(adapter.nflreadpy, "load_pbp", lambda season: _FakePolars(sample))
    rows = load_game_pbp(2026, week=None)
    assert len(rows) == 1
    assert rows[0]["epa"] is None
    assert rows[0]["posteam"] == "BUF"


def test_ff_opportunity_and_live_feature_store_strict_causality() -> None:
    df_w10 = build_causal_player_week_frame(REPO_ROOT, max_season=2026, max_week=10)
    assert not df_w10.empty
    df26_w10 = df_w10[df_w10["season"] == 2026]
    assert int(df26_w10["week"].max()) <= 10
    assert "separation_control_index" in df_w10.columns

    snap_w10 = build_asof_player_and_defense_snapshots(REPO_ROOT, season=2026, as_of_week=10)
    assert all(int(p.get("max_week_seen", 0)) <= 10 for p in snap_w10["players"].values())


def test_fellegi_sunter_linkage_and_contamination_guard() -> None:
    linker = FellegiSunterPlayerLinker([
        {"canonical_id": "P1", "canonical_name": "DJ Moore", "current_team_id": "CHI", "position": "WR"},
        {"canonical_id": "P2", "canonical_name": "Kenneth Walker III", "current_team_id": "SEA", "position": "RB"},
        {"canonical_id": "P3", "canonical_name": "Amon-Ra St. Brown", "current_team_id": "DET", "position": "WR"},
    ])
    m1 = linker.match_best("D.J. Moore", team="CHI", position="WR")
    m2 = linker.match_best("Kenneth Walker", team="SEA", position="RB")
    m3 = linker.match_best("Amon-Ra St Brown", team="DET", position="WR")
    assert m1 is not None and m1["matched_name"] == "DJ Moore" and m1["match_prob"] >= 0.88
    assert m2 is not None and m2["matched_name"] == "Kenneth Walker III" and m2["match_prob"] >= 0.88
    assert m3 is not None and m3["matched_name"] == "Amon-Ra St. Brown" and m3["match_prob"] >= 0.88
    assert normalize_player_name("D.J. Moore Jr.") == "dj moore"

    # Contamination guard MUST still block forbidden 2026 team pairings (Mike Evans -> NO vs SF)
    resolver = CanonicalEntityResolver()
    with pytest.raises(EntityResolutionContaminationError):
        resolve_with_contamination_guard(
            resolver,
            "Mike Evns",
            entity_type="player",
            team_id="TB",
            as_of_date="2026-11-23",
            min_prob=0.80,
        )


def test_spatial_tracking_graph_physics() -> None:
    res = compute_velocity_weighted_field_control(
        offense_xyv=[(20.0, 25.0, 7.0, 0.0)],
        defense_xyv=[(12.0, 25.0, 1.0, 0.0)],
        target_xy=(28.0, 25.0),
    )
    assert abs((res["offense_control_prob"] + res["defense_control_prob"]) - 1.0) < 1e-6
    assert res["offense_control_prob"] > 0.70

    faster_def = compute_velocity_weighted_field_control(
        offense_xyv=[(20.0, 25.0, 2.0, 0.0)],
        defense_xyv=[(22.0, 25.0, 9.0, 0.0)],
        target_xy=(28.0, 25.0),
    )
    assert faster_def["defense_control_prob"] > res["defense_control_prob"]

    sep_feats = compute_receiver_separation_graph_features(3.4, 6.2, 2.6, 6.0, 1.8)
    assert sep_feats["separation_control_index"] > 1.0
    assert 0.0 <= sep_feats["open_window_score"] <= 1.0


def test_lancedb_hybrid_mind_rag_roundtrip(tmp_path: Path) -> None:
    docs = [
        {
            "doc_id": "EQ-WK-SPLINK-FS-001",
            "source_type": "equation_matrix",
            "family": "conformal_portfolio",
            "title": "Fellegi-Sunter Probabilistic Entity Linkage Posterior",
            "text": "Fellegi-Sunter Jaro-Winkler player entity linkage Bayes factor weights and ff_playerids crosswalk.",
        },
        {
            "doc_id": "EQ-WK-COLPALI-MAXSIM-002",
            "source_type": "equation_matrix",
            "family": "coverage_spatial",
            "title": "ColPali Late-Interaction Multimodal MaxSim Retrieval Score",
            "text": "ColPali multi-vector patch MaxSim late interaction retrieval for NFL diagrams.",
        },
    ]
    idx = build_mind_index(repo_root=REPO_ROOT, db_dir=tmp_path, docs_override=docs)
    assert idx["ok"] and idx["doc_count"] == 2
    hits = query_mind_hybrid("Fellegi-Sunter player linkage crosswalk", top_k=2, db_dir=tmp_path)
    assert hits and hits[0]["doc_id"] == "EQ-WK-SPLINK-FS-001"
    assert hits[0]["rrf_score"] > hits[1]["rrf_score"]


def test_multimodal_ocr_visual_router_and_agpl_isolation() -> None:
    assert len(OCR_BACKEND_REGISTRY) == 17
    assert OCR_BACKEND_REGISTRY["mineru"]["production_allowed"] is False
    assert OCR_BACKEND_REGISTRY["pdf_extract_kit"]["production_allowed"] is False

    cpu_choice = select_optimal_ocr_backend("scientific_layout", cuda_available=False, remote_vlm_url=None)
    assert cpu_choice["production_allowed"] is True
    assert cpu_choice["hardware_tier"] == "cpu_native"

    gpu_choice = select_optimal_ocr_backend("multi_page_equations", cuda_available=True)
    assert gpu_choice["production_allowed"] is True
    assert gpu_choice["backend_key"] == "deepseek_ocr_2"

    with pytest.raises(PermissionError):
        build_vlm_ocr_chat_payload("mineru", ["AAAA"])

    q = np.array([[1.0, 0.0], [0.0, 1.0]])
    d = np.array([[1.0, 0.0], [0.0, 1.0]])
    assert abs(colpali_maxsim_score(q, d) - 2.0) < 1e-9
    assert abs(vidore_ndcg_at_k(["d1", "d2", "d3"], {"d1", "d2"}, k=2) - 1.0) < 1e-9
    assert omnidocbench_normalized_edit_fidelity("E = mc^2", "E = mc^2") == 1.0
    assert omnidocbench_normalized_edit_fidelity("abc", "axc") == pytest.approx(2.0 / 3.0, abs=1e-6)


def test_wave_k_catalog_and_matrix_integrity() -> None:
    cat_path = REPO_ROOT / "data" / "engine" / "wave_k_26_repo_intelligence_catalog_2026_11_23.json"
    cat_raw = cat_path.read_text(encoding="utf-8")
    assert all(ord(ch) < 128 for ch in cat_raw)
    assert not re.search(r"C:\\Users|C:/Users", cat_raw, re.I)

    cat = json.loads(cat_raw)
    assert cat["unique_repo_count"] == 26
    assert "https://github.com/zai-org/GLM-OCR" in cat["duplicate_urls_in_prompt"]

    mat_path = REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json"
    mat = json.loads(mat_path.read_text(encoding="utf-8"))
    ids = {e["id"] for e in mat.get("equations") or []}
    for eq_id in (
        "EQ-WK-SPLINK-FS-001",
        "EQ-WK-COLPALI-MAXSIM-002",
        "EQ-WK-LANCEDB-RRF-003",
        "EQ-WK-UNRAVEL-PITCH-004",
        "EQ-WK-NFLREADPY-XOPP-005",
        "EQ-WK-OMNIDOC-NED-006",
    ):
        assert eq_id in ids
    expected_sha = hashlib.sha256(
        json.dumps({k: v for k, v in mat.items() if k != "matrix_sha256"}, sort_keys=True, ensure_ascii=True).encode("utf-8")
    ).hexdigest()
    assert mat["matrix_sha256"] == expected_sha
