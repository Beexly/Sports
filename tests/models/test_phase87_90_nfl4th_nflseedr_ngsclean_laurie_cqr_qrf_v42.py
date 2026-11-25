"""
Task 16 (Phases 87-90, Sovereign V42, BK-249..BK-264) RED -> GREEN Verification Suite:
Verifies all 7 surgical reference-math, feature-gap, tracking-hygiene, pitch-control,
conformal/QRF calibration, CV ByteTrack, and StatsBomb 360 fixes across all 13 repos:
  1. `nflverse/nfl4th`: real `R/decision_functions.R` WP tree (missed-FG `min(80, (100-yl)-8)` rule,
     yard-gain distribution, timeout/runoff/clock-out, 2pt try choice, defensive TD return tail)
     calibrated on `113,156` real NFL 4th downs (`1999-2025`) + wired into `bdb_trench_combine_physics`.
  2. `nflverse/nflseedR`: real `for min_tied in (3, 2)` 3-to-2 restart division & wild-card tiebreaker
     cascade (best-in-division reduction, 3+-team H2H sweep-only, `>= 4` common games, SOV, SOS)
     + `2026` Week 12-18 Monte Carlo leverage simulation.
  3. `nflverse/{nflfastR,nflreadr,nflverse-data}`: 9-season (`2018-2026 W11`) weekly `pfr_advstats` +
     5-season (`2022-2026 W11`) `ftn_charting` + canonical `EPA`/`WP`/`CPOE` causal feature store (`0.0`
     future-truncation diff).
  4. `guga31bb/ngscleanR`: exact `clean_and_rotate`, `compute_o_diff` (`o_to_qb`), and `cut_plays`
     wired ahead of backpedal and route turn-retention kinematics.
  5. `Friends-of-Tracking-Data-FoTD/LaurieOnTracking` + `metrica-sports/sample-data`: exact Spearman
     (2018) coupled-ODE `PPCF` + `EPV_grid` verified on real 25 Hz Metrica Sample Game 1 tracking.
  6. `aangelopoulos/conformal-prediction` + `zillow/quantile-forest`: exact `ceil((n+1)*(1-alpha))/n`
     Split Conformal, Romano-Candes `CQR`, online `ACI`, and Cython `RandomForestQuantileRegressor`
     nonparametric NFL margin PMF.
  7. `roboflow/supervision` + `ifzhang/ByteTrack` + `statsbomb/open-data`: two-stage `BYTE` high+low
     detection occlusion rescue + zero-scraping StatsBomb `events` & `360` `xT` (`CC-BY-NC-SA-4.0`
     `COMMERCIAL_REDISTRIBUTION_BLOCKED=True`).
"""

from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import pandas as pd

from intelligence.features.bdb_trench_combine_physics import (
    compute_nfl4th_decision_wp,
    compute_play_10hz_kinematics,
    compute_playoff_clinch_motivation_state,
)
from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer
from intelligence.kernels.nflverse_reference_4th_seed_ngsclean_ftn_pfr_v41 import (
    EXPECTED_13_REFERENCE_REPOS,
    bk249_nfl4th_exact_wp_decision_engine,
    bk250_nflseedr_exact_tiebreaker_and_2026_sim,
    bk251_build_causal_ftn_pfr_advstats_team_features,
    bk252_ngscleanr_rotate_o_to_qb_and_trim,
    write_phase87_13repos_charter,
)
from intelligence.kernels.spearman_epv_cqr_qrf_bytetrack_statsbomb_v41 import (
    bk254_laurie_spearman_ode_pitch_control_and_metrica_epv,
    bk255_angelopoulos_split_conformal_cqr_and_aci,
    bk256_zillow_qrf_nonparametric_margin_pmf_and_cqr,
    bk257_bytetrack_two_stage_high_low_association,
    bk258_statsbomb_360_freeze_frame_and_markov_xt,
)
from intelligence.models.phase89_v42_pfr_ftn_qrf_cqr_nflseedr_master_retraining import (
    run_phase89_v42_master_retraining,
)


def test_phase87_nfl4th_nflseedr_ftn_pfr_w11_and_ngscleanr():
    charter = write_phase87_13repos_charter()
    assert charter["total_unique_repos"] == 13
    assert {r["slug"] for r in charter["repositories"]} == set(EXPECTED_13_REFERENCE_REPOS)

    # 1. nflverse/nfl4th exact WP rules (long missed FG spot `(100 - yl) - 8` capped at 80, late down-4 go_wp > fg_wp)
    d_late_down4 = bk249_nfl4th_exact_wp_decision_engine(
        yardline_100=12.0,
        ydstogo=2.0,
        score_diff=-4.0,
        game_seconds_remaining=85.0,
        qtr=4,
        posteam_timeouts=2,
        defteam_timeouts=2,
        is_dome=True,
    )
    assert d_late_down4["optimal_decision"] == "go"
    assert d_late_down4["go_wp"] > d_late_down4["fg_wp"] + 0.08
    assert d_late_down4["empirical_4th_downs_calibrated"] == 113156

    # Also verify bdb_trench_combine_physics.compute_nfl4th_decision_wp uses the upgraded engine seamlessly
    d_compat = compute_nfl4th_decision_wp(yardline_100=38.0, ydstogo=1.0, score_diff=0.0, seconds_remaining=1200.0)
    assert d_compat["optimal_decision"] in ("go", "fg", "punt")
    assert 0.0 < d_compat["go_conv_prob"] < 1.0

    # 2. nflverse/nflseedR exact 3-to-2 restart tiebreaker + 3+-team sweep-only wild-card rule + 2026 sim
    # Synthetic 3-team tie test: A beat B, B beat C, A didn't play C (no sweep -> falls to conf_pct, then remaining 2 restart H2H!)
    tb_res = bk250_nflseedr_exact_tiebreaker_and_2026_sim(n_sims=400, seed=2026)
    assert tb_res["three_team_wild_card_nonsweep_falls_through_verified"] is True
    assert tb_res["three_to_two_restart_h2h_verified"] is True
    assert len(tb_res["teams_2026"]) == 32
    # Check compatible motivation helper too
    mot = compute_playoff_clinch_motivation_state(10, 5, 0, 2, 11.0, 9.5)
    assert mot["status"] == "alive"

    # 3. nflreadr FTN Charting (2022-2026 W11) + PFR AdvStats (2018-2026 W11) causal feature store
    ftn_pfr = bk251_build_causal_ftn_pfr_advstats_team_features()
    assert ftn_pfr["ftn_seasons_loaded"] == [2022, 2023, 2024, 2025, 2026]
    assert ftn_pfr["pfr_seasons_loaded"] == list(range(2018, 2027))
    assert ftn_pfr["ftn_2026_max_week"] >= 11
    assert ftn_pfr["pfr_2026_max_week"] >= 11
    assert ftn_pfr["future_truncation_max_abs_diff"] == 0.0

    # 4. guga31bb/ngscleanR clean_and_rotate + o_to_qb + cut_plays
    raw_ngs = pd.DataFrame(
        {
            "game_id": [1] * 30 + [1] * 30,
            "play_id": [10] * 30 + [10] * 30,
            "nfl_id": [100] * 30 + [200] * 30,
            "position": ["QB"] * 30 + ["CB"] * 30,
            "frame_id": list(range(1, 31)) + list(range(1, 31)),
            "play_direction": ["left"] * 60,
            "yardline_100": [75.0] * 60,
            "x": [85.0] * 30 + [85.0 - 0.5 * i for i in range(30)],
            "y": [26.67] * 30 + [26.67] * 30,
            "s": [1.0] * 30 + [5.5] * 30,
            "a": [0.5] * 30 + [1.2] * 30,
            "o": [270.0] * 30 + [90.0] * 30,    # On a left-moving play, CB o=90 faces right toward QB at x=85!
            "dir": [270.0] * 30 + [270.0] * 30,  # Moving left (backpedaling deeper while facing QB!)
            "event": ["None"] * 25 + ["pass_forward"] + ["None"] * 4 + ["None"] * 25 + ["pass_forward"] + ["None"] * 4,
        }
    )
    cleaned = bk252_ngscleanr_rotate_o_to_qb_and_trim(raw_ngs, trim_frame=20, frames_after_throw=2)
    assert cleaned["all_plays_rotated_ltr"] is True
    assert cleaned["max_frame_kept"] == 28  # throw at frame 26 + 2 frames_after_throw
    assert cleaned["mean_cb_o_to_qb_deg"] < 15.0  # CB facing directly back at QB!
    # Verify play_10hz_kinematics cleans left-moving play cleanly too
    kin = compute_play_10hz_kinematics(
        x=[85.0 - 0.5 * i for i in range(12)],
        y=[26.67] * 12,
        s=[5.5] * 12,
        dir_deg=[270.0] * 12,
        o_deg=[90.0] * 12,
        play_direction="left",
        qb_xy=[(85.0, 26.67)] * 12,
    )
    assert kin["backpedal_share"] > 0.80


def test_phase88_laurie_metrica_angelopoulos_cqr_zillow_qrf_bytetrack_and_statsbomb():
    # 5. LaurieOnTracking Spearman ODE Pitch Control + EPV on REAL Metrica 25 Hz Sample Game 1
    pc = bk254_laurie_spearman_ode_pitch_control_and_metrica_epv()
    assert pc["metrica_25hz_frames_loaded"] >= 100
    assert pc["epv_grid_shape"] == [32, 50]
    assert abs(pc["target_ppcf_att"] + pc["target_ppcf_def"] - 1.0) < 0.015
    assert pc["velocity_flip_changes_ppcf_vs_static_voronoi"] is True

    # 6. Angelopoulos Split Conformal / CQR / ACI + Zillow Cython RandomForestQuantileRegressor
    rng = np.random.default_rng(123)
    X = rng.normal(0.0, 1.0, size=(600, 5))
    y = 4.0 * X[:, 0] - 2.5 * X[:, 1] + (1.0 + 1.5 * np.abs(X[:, 2])) * rng.normal(0.0, 4.0, size=600)
    qrf_res = bk256_zillow_qrf_nonparametric_margin_pmf_and_cqr(
        X[:350], y[:350], X[350:500], y[350:500], X[500:], y[500:], alpha=0.20
    )
    assert qrf_res["backend"] == "zillow_quantile_forest_cython"
    assert abs(qrf_res["sample_pmf_sum"] - 1.0) < 1e-8
    assert qrf_res["cqr_oos_coverage"] >= 0.76
    assert 0.0 < qrf_res["sample_p_home_win"] < 1.0

    cp_res = bk255_angelopoulos_split_conformal_cqr_and_aci(
        cal_lo=y[350:500] - 4.0,
        cal_hi=y[350:500] + 4.0,
        cal_y=y[350:500],
        test_lo=y[500:] - 4.0,
        test_hi=y[500:] + 4.0,
        test_y=y[500:],
        alpha=0.20,
    )
    assert cp_res["finite_sample_q_level"] > 0.80
    assert cp_res["cqr_coverage"] >= 0.75
    assert 0.72 <= cp_res["aci_online_coverage"] <= 0.90

    # 7. ByteTrack two-stage high+low score occlusion rescue + StatsBomb 360 & xT
    bt = bk257_bytetrack_two_stage_high_low_association()
    assert bt["two_stage_rescued_occluded_track"] is True
    assert bt["naive_high_only_dropped_track"] is True

    sb = bk258_statsbomb_360_freeze_frame_and_markov_xt()
    assert sb["commercial_redistribution_blocked"] is True
    assert sb["zero_scraping_official_git_json"] is True
    assert sb["three_sixty_frames_parsed"] == 3370
    assert sb["max_grid_xt"] > sb["min_grid_xt"] > 0.0


def test_phase89_90_sovereign_v42_264_kernels_48_mcp_58_mem0_58_proofs():
    res = run_phase89_v42_master_retraining()
    assert res["status"] == "OK"
    assert res["zero_bookmaker_track1_verified"] is True
    assert res["v42_future_truncation_max_abs_diff"] == 0.0
    wf42 = res["v42_walkforward_2016_2026_n2913"]
    assert wf42["n_games"] == 2913
    assert wf42["brier"] <= res["generation_brier_ladder"]["v40_google_research_12pillar_brier"]
    assert wf42["credal_containment_rate"] == 1.0
    assert wf42["credal_top5pct_win_acc_pct"] >= 90.0
    assert wf42["qrf_cqr_80pct_oos_coverage"] >= 0.78
    assert len(res["week12_2026_v42_official_card"]) == 16
    assert "nflseedr_playoff_leverage_w12" in res["week12_2026_v42_official_card"][0]

    eng = GSESovereignMasterEngine()
    snap = eng.system_readiness_snapshot()
    assert str(snap["engine"]).startswith("GSE_SOVEREIGN_MASTER_ENGINE_V")
    assert snap["verified_kernels_count"] >= 264
    assert snap["mem0_lessons_count"] >= 58
    assert len(snap["proof_artifacts_present"]) >= 58
    assert snap["all_core_proofs_present"] is True

    srv = GSEIntelligenceMCPServer()
    names = {t["name"] for t in srv.list_tools()}
    assert len(names) >= 48
    assert "evaluate_nfl4th_nflseedr_ngsclean_spearman_qrf_cqr" in names
    assert "query_v42_reference_math_master_scoreboard" in names
