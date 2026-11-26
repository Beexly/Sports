"""Regression, causality, antisymmetry, cache & calibration tests for Sovereign V65."""
from __future__ import annotations

import json
import os
from pathlib import Path

import pandas as pd

from intelligence.coaching._shared_nflverse_cache import (
    clear_shared_nflverse_cache,
    read_parquet_cached,
    shared_nflverse_cache_stats,
)
from intelligence.coaching.causal_positional_vulnerability_engine import (
    evaluate_causal_15p_matchup,
)
from intelligence.coaching.penalty_discipline_and_defender_coverage_16d import (
    evaluate_causal_16d_penalty_coverage_matchup,
)
from intelligence.coaching.schedule_cleaned_epa import compute_schedule_adjusted_epa
from intelligence.kernels.sovereign_v61_true_coach_first_zero_book_sim_engine import (
    assert_zero_bookmaker_contamination_pre_stage5,
)
from scripts.ops.gse_connected_game_workflow import (
    _collect_coach_safe_legacy_causal_and_kernel_priors,
)
from scripts.ops.train_and_calibrate_sovereign_v65_walkforward import (
    CALIBRATION_OUT_PATH,
    FEATURE_ORDER,
    FEED_OUT_PATH,
    extract_causal_stage2_feature_vector,
    load_2026_settled_nonmarket_games,
)


def test_shared_cache_key_invalidation_and_16d_schedule_epa_vectorization(tmp_path: Path) -> None:
    clear_shared_nflverse_cache()
    pq_file = tmp_path / "mini.parquet"
    pd.DataFrame({"week": [1, 2], "val": [10.0, 20.0]}).to_parquet(pq_file, index=False)

    d1 = read_parquet_cached(pq_file, columns=["week", "val"])
    d2 = read_parquet_cached(pq_file, columns=["week", "val"])
    assert d1 is d2
    st1 = shared_nflverse_cache_stats()
    assert st1["misses"] >= 1 and st1["hits"] >= 1

    # Touching/overwriting file with altered size or mtime invalidates cache key cleanly
    pd.DataFrame({"week": [1, 2, 3], "val": [10.0, 20.0, 99.0]}).to_parquet(pq_file, index=False)
    os.utime(pq_file, (pq_file.stat().st_atime + 5, pq_file.stat().st_mtime + 5))
    d3 = read_parquet_cached(pq_file, columns=["week", "val"])
    assert len(d3) == 3

    res_16d = evaluate_causal_16d_penalty_coverage_matchup("GB", "LA", None, as_of_week=12)
    assert res_16d["available"] is True and res_16d["as_of_week"] == 12

    mini_pbp = pd.DataFrame(
        {
            "game_id": ["g1", "g1", "g2", "g2"],
            "posteam": ["GB", "LAR", "BUF", "KC"],
            "defteam": ["LAR", "GB", "KC", "BUF"],
            "posteam_type": ["away", "home", "away", "home"],
            "epa": [0.25, -0.10, 0.30, 0.05],
            "play_type": ["pass", "run", "pass", "pass"],
        }
    )
    sc = compute_schedule_adjusted_epa(mini_pbp, ridge_lambda=5.0)
    assert sc["plays"] == 4 and len(sc["teams"]) == 4


def test_stage2_bridge_all_14_streams_swap_antisymmetry_and_zero_bookmaker() -> None:
    env = {"is_indoor": True, "temp_f": 70.0, "wind_mph": 0.0}
    zero_turb = {"away": {"off_epa_delta": 0.0, "headlines": []}, "home": {"off_epa_delta": 0.0, "headlines": []}}

    b1 = _collect_coach_safe_legacy_causal_and_kernel_priors("GB", "LA", 12, env, zero_turb)
    b2 = _collect_coach_safe_legacy_causal_and_kernel_priors("LA", "GB", 12, env, zero_turb)

    assert b1["as_of_week"] == 12
    assert "15w" in b1["excluded_market_streams"]
    assert "15w" not in b1["modules_invoked"]
    assert b1["real_settled_nonmarket_games_used"] >= 160

    required_mods = {
        "15o", "15p", "15q", "15r", "15s", "15t", "15u", "15v", "15x", "15y", "15z",
        "16a", "16b", "16d", "schedule_cleaned_epa", "pgwe_luck_audit", "drive_dire_situations",
        "bk573_dixon_coles", "bk574_davidson_bt", "bk565_firth_bt", "bk566_glicko2",
        "bk575_ukf_imm", "bk577_media_janus",
    }
    assert required_mods.issubset(set(b1["modules_invoked"]))

    d1 = b1["causal_stream_home_deltas"]
    d2 = b2["causal_stream_home_deltas"]
    for key in FEATURE_ORDER:
        assert abs(float(d1[key]) + float(d2[key])) < 1e-5, f"Swap antisymmetry violated on {key}"

    assert abs(float(b1["s15o_pfr_trench_home_delta"]) + float(b2["s15o_pfr_trench_home_delta"])) < 1e-5
    assert abs(float(b1["net_home_epa_delta"]) + float(b2["net_home_epa_delta"])) < 2e-4

    # Verify sign-inversion fix directly against 15p AWAY-HOME convention
    res15p = evaluate_causal_15p_matchup("GB", "LA", env, as_of_week=12)
    assert abs(float(d1["s15p_pos_vuln"]) - (-float(res15p["stream_15p_net_pos_vuln_delta"]))) < 1e-6

    assert_zero_bookmaker_contamination_pre_stage5(b1)
    assert_zero_bookmaker_contamination_pre_stage5(b2)


def test_strict_zero_lookahead_causal_isolation_week8() -> None:
    games = [dict(g) for g in load_2026_settled_nonmarket_games()]
    ext_base = extract_causal_stage2_feature_vector("GB", "LA", week=8, include_week11_pfr=False, settled_games_override=games)
    assert ext_base["as_of_week"] == 8
    assert ext_base["s15o_pfr_trench"] == 0.0

    # Mutate all weeks >= 8 dramatically; Week 8 causal features MUST remain bit-for-bit identical
    mutated = []
    for g in games:
        gc = dict(g)
        if int(gc["week"]) >= 8:
            gc["home_score"] = 77.0
            gc["away_score"] = 0.0
            gc["margin"] = 77.0
            gc["home_win"] = 1.0
        mutated.append(gc)
    ext_mut = extract_causal_stage2_feature_vector("GB", "LA", week=8, include_week11_pfr=False, settled_games_override=mutated)

    for k in ("k_bk573_dc_td_edge", "k_bk574_davidson_bt", "k_bk565_firth_bt", "k_bk566_glicko2"):
        assert ext_base["features"][k] == ext_mut["features"][k]


def test_walkforward_oos_calibration_artifact_integrity() -> None:
    assert CALIBRATION_OUT_PATH.is_file()
    cal = json.loads(CALIBRATION_OUT_PATH.read_text(encoding="ascii"))
    assert cal["strict_zero_bookmaker_verified"] is True
    assert cal["eval_weeks"] == [4, 5, 6, 7, 8, 9, 10, 11]
    assert cal["n_oos_games"] >= 100

    for name, m in cal["candidate_oos_metrics"].items():
        mu = m["murphy"]
        reconstructed = mu["reliability"] - mu["resolution"] + mu["uncertainty"] + mu["within_bin_residual"]
        assert abs(reconstructed - m["brier_score"]) < 1e-5, f"Murphy mismatch in {name}"

    winner = cal["selected_winner_model"]
    assert cal["candidate_oos_metrics"][winner]["brier_score"] < cal["candidate_oos_metrics"]["causal_hfa_base_rate"]["brier_score"]
    assert cal["shapley_pillar_attribution"]["additivity_error"] < 1e-9

    assert FEED_OUT_PATH.is_file()
    lines = [json.loads(line) for line in FEED_OUT_PATH.read_text(encoding="ascii").splitlines() if line.strip()]
    assert len(lines) >= 2
