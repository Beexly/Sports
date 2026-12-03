"""Wave O regression tests verifying every deep source-code extracted algorithm."""
from __future__ import annotations

import pytest
import hashlib
import json
from pathlib import Path
import re

import numpy as np

from intelligence.corpus.lancedb_hybrid_mind_rag import (
    compute_context_steward_thresholds,
    evaluate_context_steward_action,
    query_mind_hybrid,
)
from intelligence.eval.ag_ui_protocol_emitter import build_five_stage_agui_stream, format_agui_state_delta
from intelligence.features.spatial_tracking_graph_physics import (
    compute_nfl_gnn_adjacency,
    compute_nfl_gnn_edge_features,
    compute_nfl_gnn_node_features,
)
from intelligence.features.unified_10season_game_intelligence_engine import h2o_sigmoid_blended_target_encode
from intelligence.identity.fellegi_sunter_linkage import (
    FellegiSunterPlayerLinker,
    compute_splink_tf_adjustment_log2_bf,
    estimate_fellegi_sunter_em,
)
from intelligence.ingest.har_api_contract_extractor import (
    build_client_verification_receipt,
    evaluate_browser_version_cve_guard,
)
from intelligence.ingest.multimodal_ocr_visual_router import (
    build_chandra_layout_html_prompt,
    colpali_binary_quantize_maxsim,
    colpali_maxsim_inbatch,
    deepseek_ngram_repetition_guard,
    merge_cross_page_html_tables,
    merge_overlapping_bboxes_union_find,
    ocrflux_table_html2matrix,
    ocrflux_table_matrix2html,
    omnidocbench_table_structure_fidelity,
)
from intelligence.models.h2o_superlearner_stacked_ensemble import (
    combine_superlearner_predictions,
    fit_nonnegative_superlearner_weights,
)
from intelligence.vision.roboflow_sports_supervision_pipeline import (
    JerseyTeamClusterer,
    NFLBallTracker,
    NFLViewTransformer,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_h2o_target_encoding_and_logit_superlearner() -> None:
    te_low_n = h2o_sigmoid_blended_target_encode(2, 2.0, prior=0.5, inflection_point=12.0, smoothing=18.0)
    te_high_n = h2o_sigmoid_blended_target_encode(60, 60.0, prior=0.5, inflection_point=12.0, smoothing=18.0)
    assert 0.5 < te_low_n < te_high_n < 1.0
    assert h2o_sigmoid_blended_target_encode(0, 0.0, prior=0.45) == 0.45

    rng = np.random.default_rng(19)
    y = (rng.random(300) > 0.5).astype(float)
    p1 = np.where(y == 1.0, 0.68, 0.32)
    p2 = np.full(300, 0.50)
    oof = np.column_stack([p1, p2])
    w_log = fit_nonnegative_superlearner_weights(oof, y, metalearner_transform="logit")
    assert w_log.shape == (2,) and abs(float(w_log.sum()) - 1.0) < 1e-6 and w_log[0] > w_log[1]
    preds = combine_superlearner_predictions(oof[:5], w_log, metalearner_transform="logit")
    assert np.all((preds > 0.0) & (preds < 1.0))


def test_unravel_nfl_20d_node_9d_edge_and_delaunay_ball() -> None:
    pts = np.array([[45.0, 26.6], [48.0, 26.6], [52.0, 20.0], [52.0, 33.0], [48.0, 26.6]], dtype=np.float64)
    teams = ["KC", "KC", "BUF", "BUF", "football"]
    pos = ["QB", "WR", "CB", "S", "BALL"]
    X = compute_nfl_gnn_node_features(
        pts[:, 0], pts[:, 1], [1.5, 4.0, 3.0, 2.5, 0.0], [0.5] * 5, [0.0, 0.0, 3.1, 3.1, 0.0], [0.0] * 5,
        teams, pos, "KC", [188.0] * 4 + [0.0], [100.0] * 4 + [0.0],
        global_graph_features=[0.75, 0.25],
    )
    assert X.shape == (5, 22)
    assert X[0, 16] == 1.0 and X[4, 17] == 1.0
    adj = compute_nfl_gnn_adjacency(pts, teams, "KC", matrix_type="delaunay", connect_type="ball")
    assert adj.shape == (5, 5) and np.all(adj[4, :] == 1)
    edges = compute_nfl_gnn_edge_features(adj, pts, [1.5, 4.0, 3.0, 2.5, 0.0], [0.5] * 5, [0.0] * 5, [0.0] * 5, teams)
    assert edges.shape == (int(adj.sum()), 9)


def test_splink_em_and_tf_bayes_factor_adjustment() -> None:
    vecs = [(2, 1, 1)] * 60 + [(1, 1, 0)] * 30 + [(0, 0, 1)] * 100 + [(0, 0, 0)] * 120
    em = estimate_fellegi_sunter_em(vecs, n_levels=(3, 2, 2), init_lambda=0.25, max_iter=35)
    assert em["iterations"] >= 2 and 0.0 < em["lambda_prior"] < 0.9

    rare_adj = compute_splink_tf_adjustment_log2_bf(0.0025, 0.0002)
    comm_adj = compute_splink_tf_adjustment_log2_bf(0.0025, 0.0250)
    assert rare_adj > 0.0 and comm_adj < 0.0

    cands = (
        [{"canonical_name": "John Williams", "team": "KC", "position": "RB"} for _ in range(15)]
        + [{"canonical_name": f"Player Example{i}", "team": "SF", "position": "WR"} for i in range(484)]
        + [{"canonical_name": "Tua Tagovailoa", "team": "MIA", "position": "QB"}]
    )
    linker = FellegiSunterPlayerLinker(cands)
    sc_w = linker.score_pair("J. Williams", "John Williams", query_pos="RB", cand_pos="RB")
    sc_t = linker.score_pair("T. Tagovailoa", "Tua Tagovailoa", query_pos="QB", cand_pos="QB")
    assert sc_w["tf_log2_adjustment"] < 0.0 < sc_t["tf_log2_adjustment"]


def test_roboflow_ball_tracker_warp_and_lab_torso_crop() -> None:
    src = np.array([[0, 0], [100, 0], [100, 100], [0, 100]], dtype=np.float32)
    dst = np.array([[0, 0], [120, 0], [120, 53.3], [0, 53.3]], dtype=np.float32)
    vt = NFLViewTransformer(src, dst)
    warped = vt.transform_image(np.zeros((100, 100, 3), dtype=np.uint8), (120, 54))
    assert warped.shape == (54, 120, 3)

    bt = NFLBallTracker(buffer_size=5)
    bt.update(np.array([[48, 48, 52, 52]], dtype=np.float32), view_transformer=vt)
    res = bt.update(np.array([[5, 5, 9, 9], [49, 49, 53, 53]], dtype=np.float32), view_transformer=vt)
    assert res is not None and res["selected_index"] == 1

    frame = np.zeros((120, 120, 3), dtype=np.uint8)
    frame[:, :] = (30, 160, 30)  # green turf background
    frame[30:55, 25:45] = (30, 30, 220)  # red torso
    frame[30:55, 75:95] = (220, 40, 30)  # blue torso
    lab_feats = JerseyTeamClusterer.extract_torso_lab_features(
        frame, np.array([[15, 15, 55, 75], [65, 15, 105, 75]], dtype=np.float32)
    )
    assert lab_feats.shape == (2, 6)
    labels = JerseyTeamClusterer().fit_predict(lab_feats)
    assert labels[0] != labels[1]


def test_ocr_flux_olmocr_deepseek_colpali_chandra_omnidoc() -> None:
    merged_boxes = merge_overlapping_bboxes_union_find([(0, 0, 10, 10), (10.3, 0, 20, 10), (40, 40, 50, 50)], tolerance=0.5)
    assert len(merged_boxes) == 2

    html_in = '<table><tr><td colspan="2">Stats</td></tr><tr><td>EPA</td><td>+0.21</td></tr></table>'
    mat_html = ocrflux_table_html2matrix(html_in)
    assert "<l>" in mat_html
    roundtrip = ocrflux_table_matrix2html(mat_html)
    assert omnidocbench_table_structure_fidelity(roundtrip, html_in) == 1.0

    p1 = "<table><tr><th>Team</th><th>EPA</th></tr><tr><td>BUF</td><td>0.18</td></tr></table>"
    p2 = "<table><tr><th>Team</th><th>EPA</th></tr><tr><td>DET</td><td>0.22</td></tr></table>"
    merged_tbl = merge_cross_page_html_tables(p1, p2)
    assert merged_tbl["merged"] is True and merged_tbl["header_deduplicated"] is True and merged_tbl["row_count"] == 3

    ng = deepseek_ngram_repetition_guard("one two three four one two three four", ngram_size=4)
    assert ng["loop_detected"] is True and ng["removed_tokens"] == 1
    assert "Equation-Block" in build_chandra_layout_html_prompt()

    q = np.array([[[1.0, 0.0], [0.0, 1.0]]])
    d = np.array([[[1.0, 0.0], [0.0, 1.0]], [[-1.0, 0.0], [0.0, -1.0]]])
    scores = colpali_maxsim_inbatch(q, d)
    assert scores.shape == (1, 2) and scores[0, 0] > scores[0, 1]
    assert colpali_binary_quantize_maxsim(q[0], d[0]) == 2.0


# Motif Group A (2026-12-03): queries local host LanceDB mind hybrid index
@pytest.mark.host_only
def test_agui_1_0_dsbot_steward_rae_cve_and_wave_o_artifacts() -> None:
    delta_frame = format_agui_state_delta(
        [{"op": "replace", "path": "/selection", "value": "SECRET"}, {"op": "replace", "path": "/officialPlayCount", "value": 3}],
        run_id="r1",
    )
    evt = json.loads(delta_frame.removeprefix("data: ").strip())
    assert isinstance(evt["timestamp"], int) and evt["type"] == "STATE_DELTA"
    assert len(evt["delta"]) == 1 and evt["delta"][0]["path"] == "/officialPlayCount"

    frames = build_five_stage_agui_stream("r1", {"officialPlayCount": 3, "line": -2.5}, patch_ops=[{"op": "add", "path": "/status", "value": "ok"}])
    assert len(frames) == 22

    thr = compute_context_steward_thresholds(128000, 8000, check_ratio=0.80)
    assert thr["U"] == 120000 and thr["C"] == 96000 and thr["H"] == 114000
    assert evaluate_context_steward_action(97000, thr, compactions_so_far=0)["action"] == "compact"
    assert evaluate_context_steward_action(115000, thr, compactions_so_far=2)["action"] == "switch"

    receipt = build_client_verification_receipt({"method": "GET", "host": "api.example.com", "path_template": "/v1/odds"}, 200, 128, ["spread"])
    assert receipt["verified"] is True
    cve = evaluate_browser_version_cve_guard("Chrome/120.0.6099.109", "124.0.6367.201", ["CVE-2024-4671"])
    assert cve["outdated"] is True and "CVE-2024-4671" in str(cve["warning"])

    bench_p = REPO_ROOT / "data" / "eval" / "wave_o_deep_source_extraction_benchmark_2026_11_23.json"
    raw = bench_p.read_text(encoding="utf-8")
    assert all(ord(c) < 128 for c in raw)
    assert not re.search(r"C:\\Users|C:/Users", raw, re.I)
    mat = json.loads((REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json").read_text(encoding="utf-8"))
    chk = hashlib.sha256(json.dumps({k: v for k, v in mat.items() if k != "matrix_sha256"}, sort_keys=True, ensure_ascii=True).encode("utf-8")).hexdigest()
    assert mat["matrix_sha256"] == chk and mat["total_equations"] >= 9976
    assert query_mind_hybrid("H2O SuperLearner aerodynamic drag", top_k=3)
