"""Wave AC tests: 11 new clean-room BDB/Drive+/Voronoi/Spearman-Brown/DRR/Bend/FLM/DLT/Punt/REL-02 kernels,
live prop & physics module wiring, all 42 exact submitted URLs with GPL/NC quarantines,
real Frame-First + BDB25 + 2026 Punt + Rookie enrichment benchmarks, matrix hash & additive LanceDB Mind.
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
from intelligence.features.bdb_trench_combine_physics import (
    compute_bounded_voronoi_pitch_control as wired_voronoi_fn,
    compute_planar_dlt_homography_projection as wired_dlt_fn,
)
from intelligence.features.wave_ac_bdb_combine_motion_voronoi_and_flm_kernels import (
    compute_bounded_voronoi_pitch_control,
    compute_db_drive_plus_and_fingerprint_novelty,
    compute_edge_bend_centripetal_lean,
    compute_frame_first_wr_separation_prior,
    compute_integrated_route_unpredictability,
    compute_mirror_reversal_loss_and_drr_cod,
    compute_planar_dlt_homography_projection,
    compute_punt_hang_return_muff_epa_risk,
    compute_spearman_brown_rep_reliability_and_ceiling,
    evaluate_t7_conformal_draft_decision,
    fit_predict_frame_first_wr_separation,
    forecast_residual_cv_trajectory_and_t7_net_benefit,
    parse_height_inches,
    validate_bdb2027_join_fanout_guard,
)
from intelligence.models.prop_quantile_matchup_engine import compute_rookie_wr_combine_frame_and_soe_prior

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_wave_ac_kernels_and_live_wiring() -> None:
    assert abs(parse_height_inches("6-2") - 74.0) < 1e-9
    ff = compute_frame_first_wr_separation_prior("5-11", 190.0, is_te=False, forty_s=4.42)
    assert ff["height_in"] == 71.0 and 2.5 < ff["frame_first_sep_prior_yds"] < 3.5

    fit = fit_predict_frame_first_wr_separation([[71.0, 190.0], [74.0, 215.0], [76.0, 245.0]], [3.1, 2.7, 2.3], [[72.0, 195.0]])
    assert len(fit["preds_te"]) == 1 and math.isfinite(float(fit["preds_te"][0]))

    iu = compute_integrated_route_unpredictability(
        [[1 / 6] * 6, [0.4, 0.2, 0.2, 0.1, 0.05, 0.05], [0.90, 0.02, 0.02, 0.02, 0.02, 0.02]]
    )
    assert iu["initial_entropy"] > iu["final_entropy"] and 0.0 < iu["integrated_unpredictability"] < 1.0

    drv = compute_db_drive_plus_and_fingerprint_novelty(
        [8.5, 9.0, 9.5],
        h0_embeddings=[[1.0, 0.0], [0.0, 1.0], [0.7, 0.7]],
        h1_embeddings=[[0.99, 0.01], [0.02, 0.98], [0.71, 0.70]],
        X_physics_h0=[[1.0], [2.0], [1.5]],
    )
    assert drv["drive_plus_scores"][2] > drv["drive_plus_scores"][0]
    assert drv["fingerprint_top1_acc"] == 1.0 and 0.0 <= drv["ssl_unexplained_novelty_share"] <= 1.0

    vor = compute_bounded_voronoi_pitch_control([50.0, 26.6], [[52.0, 26.6], [48.0, 30.0], [50.0, 22.0]])
    assert 0.0 < vor["carrier_voronoi_area_sq_yds"] < 400.0
    assert wired_voronoi_fn is compute_bounded_voronoi_pitch_control

    sb_hi = compute_spearman_brown_rep_reliability_and_ceiling(0.96, n_reps_x=2)
    sb_lo = compute_spearman_brown_rep_reliability_and_ceiling(0.36, n_reps_x=2)
    assert sb_hi["observable_correlation_ceiling"] > sb_lo["observable_correlation_ceiling"]
    assert sb_lo["reps_needed_for_target"] > sb_hi["reps_needed_for_target"]

    drr = compute_mirror_reversal_loss_and_drr_cod([6.0, 5.0, 2.5, 4.0, 5.8], [0.0, 0.1, 2.9, 3.0, 3.1], [0.0, 0.2, 2.8, 3.0, 3.1])
    assert 0.0 <= drr["drr_cod_efficiency"] <= 1.0 and drr["ol_rookie_mirror_null_guard"] is True

    bend = compute_edge_bend_centripetal_lean([0, 1, 2.5, 4], [0, 0.2, 1.0, 2.5], [6, 7.5, 8.2, 8.5], [0.1, 0.5, 0.9, 1.2])
    assert bend["max_centripetal_lean_deg"] > 0.0 and bend["peak_bend_efficiency"] > 0.0

    flm = forecast_residual_cv_trajectory_and_t7_net_benefit(
        [[0.0, 0.0], [1.0, 0.0], [2.0, 0.0]], horizon=3, true_future_xy=[[3.0, 0.0], [4.0, 0.0], [5.0, 0.0]]
    )
    assert flm["ade"] < 1e-6 and flm["fde"] < 1e-6
    t7 = evaluate_t7_conformal_draft_decision([0.8, 0.7, 0.2], [1, 1, 0], [0.4, 0.6, 0.7])
    assert t7["net_benefit_lift"] > 0.0

    dlt = compute_planar_dlt_homography_projection([[0, 0], [100, 0], [100, 50], [0, 50]], [[10, 5], [30, 5], [30, 25], [10, 25]], [[50, 25]])
    assert dlt["reprojection_rmse_yds"] < 1e-5
    assert abs(float(dlt["projected_field_xy"][0][0]) - 20.0) < 1e-4
    assert wired_dlt_fn is compute_planar_dlt_homography_projection

    punt = compute_punt_hang_return_muff_epa_risk(45.0, 4.7, 1.2, 70.0)
    assert punt["p_muff_risk"] > 0.02 and punt["expected_net_punt_yds"] > 30.0

    left = pd.DataFrame([{"nflId": 1}, {"nflId": 2}])
    right_dup = pd.DataFrame([{"nflId": 1}, {"nflId": 1}, {"nflId": 1}, {"nflId": 2}])
    blocked = False
    try:
        validate_bdb2027_join_fanout_guard(left, right_dup, key_col="nflId", max_expansion_ratio=1.05)
    except ValueError:
        blocked = True
    assert blocked is True

    blended = compute_rookie_wr_combine_frame_and_soe_prior("6-1", 202.0, observed_soe=0.40, route_count=29)
    assert abs(blended["shrunk_soe_yds"] - 0.20) < 1e-3 and blended["blended_separation_expectation_yds"] > 2.5


# Motif Group A (2026-12-03): queries local host LanceDB mind hybrid index
@pytest.mark.host_only
def test_wave_ac_artifacts_42_urls_quarantines_matrix_and_lancedb() -> None:
    expected_42 = [
        "https://github.com/nflverse/nflverse-pfr",
        "https://github.com/roboflow/sports",
        "https://github.com/roboflow/supervision",
        "https://github.com/natehawk2/NFL-Big-Data-Bowl-2022",
        "https://github.com/getstrained/bdb-strain",
        "https://github.com/mpchang/uncovering-missed-tackle-opportunities",
        "https://github.com/maddyelwood/BDB2025",
        "https://github.com/dgrifka/nfl_motion_coverage_overlap",
        "https://github.com/rembertdesigns/nfl-big-data-bowl-2026",
        "https://github.com/VirtualVale/04_kaggleNFL_trajectory_prediction",
        "https://github.com/rocinc/NFL-Trajectory-Prediction",
        "https://github.com/nflverse/ngs-data",
        "https://github.com/sportsdataverse/sportsdataverse-py",
        "https://github.com/nflverse/nfl4th",
        "https://github.com/nflverse/nflseedR",
        "https://github.com/nflverse/nflfastR",
        "https://github.com/nflverse/nflv",
        "https://github.com/nflverse/nflreadpyerse-data",
        "https://github.com/ChristianVaikona/nfl-bdb-2027",
        "https://github.com/Hermes-25/nfl-bdb-2027-mirror-recovery",
        "https://github.com/ahanjain97-prog/bdb2027-drive-plus",
        "https://github.com/KaushalSingh-2007/nfl-big-data-bowl-2027",
        "https://github.com/takayuki-0127/bdb2027-combine-transfer",
        "https://github.com/will-rice/bdb-2027",
        "https://github.com/tdogukan470-jpg/nfl-bdb-2027",
        "https://github.com/rajm012/nfl-kaggle",
        "https://github.com/ddrisco11/nfl-big-data-bowl-2027",
        "https://github.com/Abdelhaleem1/nfl-big-data-bowl-2027-docs",
        "https://github.com/Ro-Yadav/USC-NFL-Big-Data-Bowl-2027",
        "https://github.com/sports-data-hq/big-data-bowl-2027-starter",
        "https://huggingface.co/Nabidnur/bdb2027-combine-flm",
        "https://github.com/bpapiernik/NFL-Big-Data-Bowl-2027",
        "https://github.com/mullenrd/BDB-2027",
        "https://github.com/nflverse/nflreadpy",
        "https://www.kaggle.com/competitions/nfl-big-data-bowl-2027",
        "https://www.kaggle.com/competitions/nfl-big-data-bowl-2027/data",
        "https://www.kaggle.com/code/monyzliang/the-first-step-is-a-mirage-nfl-bdb-2027",
        "https://www.kaggle.com/code/athishrs/bdb27-clock-trenches-tape",
        "https://www.kaggle.com/code/kazuhiro3381/bdb2027-bend-beats-burst",
        "https://github.com/tejrai07/kaggle-NFL-BIG-data-bowl-2027",
        "https://github.com/BROCKUGANDA/shadowline",
        "https://github.com/Jopared/bdb2027-trench-matchup",
    ]
    cat_p = REPO_ROOT / "data" / "engine" / "wave_ac_42_bdb_nflverse_catalog_2026_11_24.json"
    ev_p = REPO_ROOT / "data" / "eval" / "wave_ac_42_bdb_nflverse_benchmark_2026_11_24.json"
    sh_p = REPO_ROOT / "data" / "mind_staging" / "mind_2026_11_24_wave_ac_42_bdb_nflverse_links.jsonl"
    doc_p = REPO_ROOT / "docs" / "data-sources" / "research" / "2026-11-24" / "wave_ac_42_bdb_nflverse_roboflow_flm_synthesis_2026_11_24.md"

    for p in (cat_p, ev_p, sh_p, doc_p):
        assert p.is_file(), f"Missing {p}"
        txt = p.read_text(encoding="utf-8")
        assert all(ord(c) < 128 for c in txt), f"Non-ASCII in {p}"
        assert not re.search(r"C:[\\/]+Users", txt, re.I), f"User path leak in {p}"

    cat = json.loads(cat_p.read_text(encoding="utf-8"))
    assert cat["submitted_url_count"] == 42
    assert set(cat["submitted_urls"]) == set(expected_42)
    by_url = {e["url"]: e for e in cat["entries"]}
    assert by_url["https://github.com/nflverse/nflverse-pfr"]["production_allowed"] is False
    assert by_url["https://huggingface.co/Nabidnur/bdb2027-combine-flm"]["production_allowed"] is False
    assert "404" in by_url["https://github.com/nflverse/nflv"]["status"]
    assert "404" in by_url["https://github.com/nflverse/nflreadpyerse-data"]["status"]

    ev = json.loads(ev_p.read_text(encoding="utf-8"))
    assert ev["lancedb_index_summary"]["doc_count"] > 20297
    assert ev["benchmark_1_frame_first_wr_te"]["total_matched_wr_te"] > 100
    assert ev["benchmark_2_bdb25_coverage_and_clock"]["n_plays"] > 10000
    assert ev["benchmark_3_2026_punts"]["n_total_2026_punts"] > 500
    assert ev["benchmark_4_reliability_injury_and_proofs"]["physics_kernel_proofs"]["dlt_homography_reproj_rmse"] < 1e-5

    mat = json.loads((REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json").read_text(encoding="utf-8"))
    chk = hashlib.sha256(
        json.dumps({k: v for k, v in mat.items() if k != "matrix_sha256"}, sort_keys=True, ensure_ascii=True).encode("utf-8")
    ).hexdigest()
    assert mat["matrix_sha256"] == chk
    eq_ids = {e.get("id") for e in mat.get("equations", [])}
    assert {f"EQ-WAC-{i:03d}" for i in range(1, 11)}.issubset(eq_ids)

    hits = query_mind_hybrid("Frame First Combine Voronoi Route Unpredictability", top_k=3)
    assert len(hits) == 3
