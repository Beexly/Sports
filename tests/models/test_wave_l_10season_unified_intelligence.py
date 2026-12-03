"""Wave L tests: 10-season causal game intelligence, books/PDFs LanceDB, empirical weighting, and 11-market props."""
from __future__ import annotations

import pytest
import hashlib
import json
from pathlib import Path
import re

import numpy as np

from intelligence.corpus.affine_knowledge_canvas_exporter import export_affine_canvas
from intelligence.corpus.lancedb_hybrid_mind_rag import query_mind_hybrid
from intelligence.features.unified_10season_game_intelligence_engine import (
    INTELLIGENCE_FAMILIES,
    build_10season_causal_game_matrix,
)
from intelligence.ingest.har_api_contract_extractor import extract_typed_api_contracts_from_har
from intelligence.vision.roboflow_sports_supervision_pipeline import (
    JerseyTeamClusterer,
    NFLViewTransformer,
    SupervisionByteTrackNFLTracker,
    compute_nfl_voronoi_field_control,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


# Motif Group A (2026-12-03): queries local host LanceDB mind hybrid index
@pytest.mark.host_only
def test_10season_warehouse_and_books_manifests_clean() -> None:
    wh_p = REPO_ROOT / "data" / "engine" / "nfl_10season_warehouse_manifest_2026_11_23.json"
    bk_p = REPO_ROOT / "data" / "engine" / "wave_l_books_pdfs_extraction_manifest_2026_11_23.json"
    assert wh_p.is_file() and bk_p.is_file()
    for p in (wh_p, bk_p):
        raw = p.read_text(encoding="utf-8")
        assert all(ord(c) < 128 for c in raw)
        assert not re.search(r"C:\\Users|C:/Users", raw, re.I)

    wh = json.loads(wh_p.read_text(encoding="utf-8"))
    assert wh["tables_ok"] == wh["table_count"] == 16
    bk = json.loads(bk_p.read_text(encoding="utf-8"))
    assert bk["pdfs_extracted"] >= 150
    assert bk["total_parsed_valid_equations"] >= 100
    assert bk["lancedb_total_docs"] >= 10000

    # LanceDB semantic retrieval across ingested books & equations
    hits = query_mind_hybrid("aerodynamic drag crosswind outdoor temperature passing", top_k=5)
    assert hits and hits[0]["rrf_score"] > 0.0


# Motif Group A (2026-12-03): reads untracked 10-season cache_v6_full_deep warehouse
@pytest.mark.host_data
def test_10season_game_matrix_strict_causality_and_all_8_families() -> None:
    df_2025 = build_10season_causal_game_matrix(REPO_ROOT, min_season=2018, max_season=2025)
    assert not df_2025.empty
    assert int(df_2025["season"].max()) == 2025

    df_2026_w10 = build_10season_causal_game_matrix(REPO_ROOT, min_season=2024, max_season=2026, max_week_2026=10)
    assert int(df_2026_w10.loc[df_2026_w10["season"] == 2026, "week"].max()) <= 10

    for fam, cols in INTELLIGENCE_FAMILIES.items():
        for col in cols:
            assert col in df_2025.columns, f"Missing {fam} feature {col}"
            assert df_2025[col].notna().all(), f"NaN found in {col}"


def test_learned_weights_and_11_market_benchmark_artifacts() -> None:
    wt_p = REPO_ROOT / "data" / "engine" / "learned_10season_factor_weights_2026.json"
    ev_p = REPO_ROOT / "data" / "eval" / "wave_l_10season_root_cause_and_weighting_benchmark_2026_11_23.json"
    assert wt_p.is_file() and ev_p.is_file()
    wt_raw = wt_p.read_text(encoding="utf-8")
    assert all(ord(c) < 128 for c in wt_raw)
    assert not re.search(r"C:\\Users|C:/Users", wt_raw, re.I)

    wt = json.loads(wt_raw)
    chk = hashlib.sha256(
        json.dumps({k: v for k, v in wt.items() if k != "weights_sha256"}, sort_keys=True, ensure_ascii=True).encode("utf-8")
    ).hexdigest()
    assert wt["weights_sha256"] == chk
    assert len(wt["empirical_snap_state_calibration"]["cells"]) == 12

    ev = json.loads(ev_p.read_text(encoding="utf-8"))
    props = ev["player_props_8season_2018_2026_11markets"]
    assert len(props["continuous_7_markets_2026_oos"]["by_market"]) == 7
    assert set(props["discrete_4_markets_2026_oos"].keys()) == {"anytime_td", "pass_tds", "ints", "fg_made"}
    for mkt, metrics in props["discrete_4_markets_2026_oos"].items():
        assert metrics["n"] > 0 and 0.0 < metrics["brier"] < 0.35, f"Bad discrete head {mkt}: {metrics}"


def test_roboflow_supervision_homography_bytetrack_and_affine_canvas(tmp_path: Path) -> None:
    src = np.array([[0.0, 0.0], [1200.0, 0.0], [1200.0, 533.0], [0.0, 533.0]], dtype=np.float32)
    dst = np.array([[0.0, 0.0], [120.0, 0.0], [120.0, 53.3], [0.0, 53.3]], dtype=np.float32)
    vt = NFLViewTransformer(src, dst)
    mapped = vt.transform_points(np.array([[600.0, 266.5]], dtype=np.float32))
    assert np.allclose(mapped[0], [60.0, 26.65], atol=0.5)

    clusterer = JerseyTeamClusterer()
    labels = clusterer.fit_predict(np.array([[220, 20, 20], [210, 25, 25], [20, 20, 220], [25, 25, 210]]))
    assert labels[0] == labels[1] and labels[2] == labels[3] and labels[0] != labels[2]

    tracker = SupervisionByteTrackNFLTracker(fps=10.0)
    boxes = np.array([[580.0, 220.0, 620.0, 266.5]], dtype=np.float32)
    t1 = tracker.update(boxes, np.array([0.95]), np.array([0]), frame_idx=0, view_transformer=vt)
    boxes2 = np.array([[586.0, 220.0, 626.0, 266.5]], dtype=np.float32)
    t2 = tracker.update(boxes2, np.array([0.95]), np.array([0]), frame_idx=1, view_transformer=vt)
    assert t1 and t2 and t2[0]["vx_yps"] > 0.0

    vor = compute_nfl_voronoi_field_control(
        offense_xyv=[(55.0, 26.0, 6.0, 0.0)],
        defense_xyv=[(40.0, 26.0, 1.0, 0.0)],
        target_xy=(62.0, 26.0),
    )
    assert abs((vor["voronoi_offense_share"] + vor["voronoi_defense_share"]) - 1.0) < 1e-6
    assert vor["target_offense_control_prob"] > 0.70

    canvas_res = export_affine_canvas(out_md_path=tmp_path / "canvas.md")
    assert canvas_res["ok"] and canvas_res["nodes"] >= 9 and canvas_res["edges"] >= 8


def test_har_contract_extractor_and_wave_l_8_repo_catalog() -> None:
    har = {
        "log": {
            "entries": [
                {
                    "request": {
                        "method": "GET",
                        "url": "https://api.example.com/v1/games/401873078/odds",
                        "headers": [
                            {"name": "Authorization", "value": "Bearer SECRET"},
                            {"name": "Cookie", "value": "sid=123"},
                            {"name": "Accept", "value": "application/json"},
                        ],
                    },
                    "response": {
                        "status": 200,
                        "headers": [{"name": "Content-Type", "value": "application/json"}],
                        "content": {"text": '{"gameId": "401873078", "spread": -2.5, "ok": true}'},
                    },
                },
                {
                    "request": {"method": "GET", "url": "https://api.example.com/v1/protected", "headers": []},
                    "response": {
                        "status": 403,
                        "headers": [{"name": "cf-mitigated", "value": "challenge"}],
                        "content": {"text": "Just a moment... turnstile"},
                    },
                },
            ]
        }
    }
    res = extract_typed_api_contracts_from_har(har, allowed_hosts={"api.example.com"})
    assert res["contract_count"] == 1
    assert res["blocked_challenge_count"] == 1
    c0 = res["contracts"][0]
    assert c0["path_template"] == "/v1/games/{id}/odds"
    assert c0["credentials_stripped"] is True
    assert "authorization" not in c0["safe_request_headers"]
    assert "cookie" not in c0["safe_request_headers"]
    assert c0["response_schema"]["spread"] == "float"

    cat_p = REPO_ROOT / "data" / "engine" / "wave_l_8_repo_vision_agent_catalog_2026_11_23.json"
    cat_raw = cat_p.read_text(encoding="utf-8")
    assert all(ord(ch) < 128 for ch in cat_raw)
    assert not re.search(r"C:\\Users|C:/Users", cat_raw, re.I)
    cat = json.loads(cat_raw)
    assert cat["unique_repo_count"] == 8
