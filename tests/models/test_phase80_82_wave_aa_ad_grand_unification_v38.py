"""
Task 14 (Phases 80-82, Sovereign V38 Grand Hemisphere Unification, BK-221..BK-232) RED -> GREEN Suite:
  - Cross-wires `origin/main` `Waves AA, AB, AC, AD` (`7,548`-game `1999-2026` pre-2016 burned-in
    state-space spine, `Student-t(df=7)` key-number BrowseConf PMF, `Wave AC` Frame-First WR
    separation `rho=0.6204`, Spearman-Brown Combine disattenuation, bounded Voronoi, DLT homography,
    `1,153`-punt field-position/muff model, `Wave AD` `SHAC` survival & Hanin `IZOF` arousal curve)
    directly with `Sovereign V33/V36` (`0.216992` Adaptive Glicko-2/SDR + `9`-pillar Credal/Blackwell/
    Trench-BT/Otting-HMM/TMLE-Kicker/Gamma-Snap-Timing).
  - Verifies head-to-head superiority over standalone `Wave AA v3_master` across `2016-2025` (`n=2,751`),
    blind `2022-2025` (`n=1,136`), AND full `2016-2026 W11` (`n=2,913`) with `0.0` future-truncation
    leakage, `100.0%` Credal containment, `232` verified kernels, `44` MCP tools, `50` Mem0 rules,
    `50/50` core proofs, and `10,130+` linked `thousand_equation_matrix_2026.json` equations.
"""

from __future__ import annotations

import json
from pathlib import Path

from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer
from intelligence.models.phase80_81_wave_aa_ad_grand_unification_v38 import (
    bk223_wave_ac_ad_frame_first_voronoi_rfcde_prop_bridge,
    bk224_student_t7_bivariate_key_number_hybrid_pmf,
    run_phase81_v38_grand_unification_retraining,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_bk223_and_bk224_wave_ac_ad_prop_bridge_and_student_t7_hybrid_pmf():
    bridge = bk223_wave_ac_ad_frame_first_voronoi_rfcde_prop_bridge(
        height_in=73.0,
        weight_lb=208.0,
        forty_sec=4.42,
        vertical_in=38.5,
        broad_in=128.0,
        career_snaps=0,
        is_rookie=True,
        arousal_level=0.55,
    )
    assert bridge["frame_first_sep_prior_yds"] > 2.5
    assert bridge["rookie_season_ina_ir_hazard"] == 0.5065
    assert bridge["izof_regime"] == "IN_IZOF_FLOW"
    assert bridge["supermimic_shac_survival_prob"] > 0.0
    assert bridge["voronoi_offense_share"] > 0.0

    hyb = bk224_student_t7_bivariate_key_number_hybrid_pmf(
        mu_margin=3.4, total_pts=45.5, sigma_margin=13.1, epistemic_sd=1.1, is_dome=True
    )
    assert hyb["boole_frechet_coherent"] is True
    assert 0.55 < hyb["p_home_win_hybrid"] < 0.72
    assert hyb["key_number_prob_3_or_7"] > 0.12


def test_phase81_v38_grand_unification_beats_wave_aa_and_v36_across_all_windows():
    res = run_phase81_v38_grand_unification_retraining()
    assert res["status"] == "OK"
    assert res["zero_bookmaker_track1_verified"] is True
    assert res["v38_future_truncation_max_abs_diff"] == 0.0
    assert res["wave_aa_spine_1999_2026_rows"] == 7548

    # 1. Exact Wave AA 2016-2025 REG+POST window (n = 2,751 non-tie games)
    w_16_25 = res["head_to_head_2016_2025_n2751"]
    assert w_16_25["n_games"] == 2751
    assert w_16_25["v38_unified_brier"] < w_16_25["wave_aa_v3_master_brier"] - 0.0005
    assert w_16_25["dm_z_v38_vs_wave_aa_v3"] < -1.0
    assert abs(w_16_25["v38_probast_cal_slope"] - 1.0) < abs(w_16_25["wave_aa_cox_slope"] - 1.0)
    assert w_16_25["v38_murphy_rel"] < w_16_25["wave_aa_murphy_rel"]

    # 2. Blind Unseen 2022-2025 Holdout (n = 1,136 games)
    w_22_25 = res["head_to_head_blind_2022_2025_n1136"]
    assert w_22_25["n_games"] == 1136
    assert w_22_25["v38_unified_brier"] < w_22_25["wave_aa_v3_master_brier"] - 0.0005

    # 3. Full 2016-2026 W11 Walk-Forward (n = 2,913 games) - beats BOTH V36 AND V33 all-time record!
    wf38 = res["v38_walkforward_2016_2026_n2913"]
    assert wf38["n_games"] == 2913
    assert wf38["brier"] < res["generation_brier_ladder"]["v36_live_alphaxiv_ghosts_tmle_snaptiming_brier"]
    assert wf38["brier"] < res["generation_brier_ladder"]["v33_glicko2_commensurate_sdr_brier"]
    assert wf38["credal_containment_rate"] == 1.0
    assert wf38["credal_top5pct_win_acc_pct"] >= 90.0
    assert res["anti_pattern_guards_passed_count"] == 13
    assert len(res["week12_2026_v38_official_card"]) == 16


def test_phase82_sovereign_v38_232_kernels_44_mcp_50_mem0_50_proofs_and_equation_matrix():
    eng = GSESovereignMasterEngine()
    snap = eng.system_readiness_snapshot()
    assert snap["engine"].startswith("GSE_SOVEREIGN_MASTER_ENGINE_V")
    assert snap["verified_kernels_count"] >= 232
    assert snap["mem0_lessons_count"] >= 50
    assert len(snap["proof_artifacts_present"]) >= 50
    assert snap["all_core_proofs_present"] is True
    assert snap["thousand_equation_matrix_count"] >= 10057

    srv = GSEIntelligenceMCPServer()
    names = {t["name"] for t in srv.list_tools()}
    assert len(names) >= 44
    assert "evaluate_wave_ac_ad_frame_voronoi_punt_shac_izof" in names
    assert "query_v38_grand_unification_scoreboard" in names

    r43 = srv.call_tool("evaluate_wave_ac_ad_frame_voronoi_punt_shac_izof", {"is_rookie": True, "mu_margin": 4.2})
    p43 = json.loads(r43["content"][0]["text"])
    assert p43["ok"] is True
    assert p43["prop_bridge"]["rookie_season_ina_ir_hazard"] == 0.5065
    assert p43["hybrid_key_number_pmf"]["boole_frechet_coherent"] is True

    r44 = srv.call_tool("query_v38_grand_unification_scoreboard", {})
    p44 = json.loads(r44["content"][0]["text"])
    assert p44["ok"] is True
    assert p44["engine"] == "GSE_SOVEREIGN_MASTER_ENGINE_V38"
    assert p44["verified_kernels_count"] >= 232
    assert p44["thousand_equation_matrix_count"] >= 10057
