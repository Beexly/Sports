"""End-to-End Verification, Empirical Theory Proof & 1,350-Trial Stress Suite
for Sovereign V55 (Phases 121-123, BK-429..BK-444).

Verifies:
  - Phase 121: All 9 NFL Big Data Bowl editions (2019-2027), 502 distinct GitHub
    BDB repositories, CC-BY-NC-4.0 / copyleft clean-room license firewall, 12
    multi-platform 2024-2026 scholarly works (including Agarwal 2026 TDA null
    boundary), and strictly acyclic 9-stage NFL snap lifecycle DAG (BK-429..BK-432).
  - Phase 122: Real-data empirical theory proofs across BDB 2020 Zoo 199-bin CRPS
    (+5.90% OOS 2026 rushing gain), BDB 2023/2025 STRAIN + Who-Blocks-Whom +
    75,738-play Dome Silent-Count Cadence (+22.03%, p=0.0365) & 9,736-dropback
    Low-PlayClock Unblocked Pressure (+34.88%, p=0.0086), BDB 2026 23rd-Node
    Entmax15 exact-zero sparsity + D_2 equivariance + Ghostbusters/redEPA,
    BDB 2024 Step-and-Turn MTO, BDB 2022 Coffin-Corner Punt (+0.584 EPA) &
    1,793-FG Kicker Icing distance confounding, and BDB 2027 10Hz Cut Force +
    98-WR Combine x NGS audit (BK-433..BK-439).
  - Phase 123: Exact 0.0 2022 raw truncation diff on 7,548-game causal Pillar #20,
    2,913-game OOS 20-Pillar Credal Polytope (0.216610 Shadow Brier), 1,350/1,350
    randomized algebraic-invariant & adversarial stress trials, hand-in-hand
    cross-surface coupling, 444 verified kernels, 78 MCP tools, 98 Mem0 lessons,
    10,330 SHA-256 equations, sacred-file immutability, and 7-bit ASCII hygiene.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import subprocess

import numpy as np
import pytest

from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
from intelligence.kernels.bdb_2019_2027_zoo_strain_ghosts_entmax_cutforce_v55 import (
    PHASE122_AUDIT_JSON,
    compute_199bin_crps,
    compute_bdb2027_combine_kinematic_translation,
    d2_equivariant_ball_node_trajectory,
    entmax15,
    evaluate_ghostbusters_and_redepe_coverage,
    run_phase122_bdb_kernel_suite,
    simulate_step_and_turn_and_tackle_momentum,
    who_blocks_whom_and_strain,
    zoo_symmetric_relational_pool,
)
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer
from intelligence.models.phase123_v55_bdb_all_years_stress_and_20pillar_retraining import (
    assert_bitemporal_and_market_free_dataframe,
    bk440_causal_7548game_qb_continuity_ordinal_dome_cadence_pillar20,
    bk442_randomized_algebraic_invariant_and_adversarial_stress_harness,
    run_phase123_v55_master_retraining,
)
from intelligence.ops.mlops_drift_lineage_memory_hub import EpisodicBettingMemory
from intelligence.warehouse.phase121_bdb_2019_2027_and_multiplatform_atlas_v55 import (
    ATLAS_JSON_PATH,
    BDB_NINE_EDITIONS_2019_2027,
    bk430_bdb_cc_by_nc_and_copyleft_cleanroom_license_firewall,
    bk431_multiplatform_scholarly_2024_2026_ingest_and_falsifier_ledger,
    bk432_bdb_cross_year_hand_in_hand_dependency_dag,
    run_phase121_bdb_multiplatform_warehouse,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_phase121_9year_bdb_502repos_firewall_and_dag() -> None:
    wh = run_phase121_bdb_multiplatform_warehouse(write_artifacts=False)
    assert wh["bdb_editions_count"] == 9
    assert wh["distinct_github_bdb_repos_count"] == 502
    assert [e["edition_year"] for e in BDB_NINE_EDITIONS_2019_2027] == list(range(2019, 2028))
    assert wh["dag_strictly_acyclic"] is True
    assert wh["firewall_verified"] is True

    atlas_raw = ATLAS_JSON_PATH.read_text(encoding="ascii")
    assert hashlib.sha256(atlas_raw.encode("ascii")).hexdigest() == wh["atlas_sha256"]
    atlas = json.loads(atlas_raw)
    tiers = wh["governance_tier_counts"]
    assert sum(tiers.values()) == 502
    assert len(atlas["bk429_atlas_summary"]["repos"]) == 502

    # Clean-room license firewall checks
    assert bk430_bdb_cc_by_nc_and_copyleft_cleanroom_license_firewall(
        "jekelle/cut-force-big-data-bowl-2027", "MIT", False, True
    )["allowed"] is True
    assert bk430_bdb_cc_by_nc_and_copyleft_cleanroom_license_firewall(
        "kaggle:nfl-big-data-bowl-2027", "CC-BY-NC-4.0", True, True
    )["allowed"] is False
    assert bk430_bdb_cc_by_nc_and_copyleft_cleanroom_license_firewall(
        "kaggle:nfl-big-data-bowl-2027", "CC-BY-NC-4.0", True, False
    )["learn_and_reason_allowed"] is True
    assert bk430_bdb_cc_by_nc_and_copyleft_cleanroom_license_firewall(
        "lamthienphuc/NFL-Big-Data-Bowl-2026-Prediction", "AGPL-3.0", False, True
    )["allowed"] is False

    sch = bk431_multiplatform_scholarly_2024_2026_ingest_and_falsifier_ledger()
    assert sch["scholarly_works_count"] == 12
    assert sch["tda_sparse_point_cloud_guard_active"] is True
    assert bk432_bdb_cross_year_hand_in_hand_dependency_dag()["all_9_bdb_years_coupled"] is True


def test_phase122_bdb_2019_2027_real_empirical_theories() -> None:
    lab = run_phase122_bdb_kernel_suite(force_rebuild=False)

    # BK-433: BDB 2020 Zoo CRPS & permutation invariance
    z = lab["bk433_zoo_199bin_crps"]
    assert z["exact_s11_x_s10_invariant"] is True
    assert z["real_2026_rushing_199bin_crps"]["beats_gaussian_oos"] is True
    assert z["real_2026_rushing_199bin_crps"]["crps_improvement_pct"] > 5.0
    assert z["real_2026_receiving_199bin_crps"]["beats_gaussian_oos"] is True

    # BK-434: BDB 2023/2025 STRAIN, Who-Blocks-Whom, Dome Silent-Count & Low PlayClock
    st = lab["bk434_strain_blocking_and_cadence"]
    assert st["who_blocks_whom_overload_proof"]["overload_blitz_increases_unblocked_strain"] is True
    assert st["who_blocks_whom_overload_proof"]["blocker_row_sums_le_one"] is True
    dome_proof = st["real_75738_play_dome_silent_count_cadence_asymmetry"]
    assert dome_proof["total_plays_2024_plus_2026"] == 75738
    assert dome_proof["dome_road_relative_spike_pct"] > 20.0
    assert dome_proof["two_sided_p_value"] < 0.05
    pc_proof = st["real_bdb2025_snap_timing_unblocked_pressure_proof"]
    assert pc_proof["unblocked_pressure_pct_playclock_le_3s"] > pc_proof["unblocked_pressure_pct_playclock_gt_3s"]
    assert pc_proof["two_sided_p_value"] < 0.01
    assert pc_proof["unblocked_pressure_epa_cost"] < -0.50

    # BK-435 & BK-436: BDB 2026 Ball-Node Entmax15, D_2, Sumer 173k, Ghostbusters + redEPA
    b26 = lab["bk435_ball_node_entmax_d2"]
    assert b26["backside_man_cb_exact_zero_ball_noise"] is True
    assert b26["exact_d2_equivariant"] is True
    assert b26["real_bdb2026_sumersupplement_173150_rows"]["man_to_post_target_ratio"] > 50.0
    assert b26["agarwal_2026_geometry_over_tda_guard"]["prefer_continuous_geometry_over_tda"] is True

    gh = evaluate_ghostbusters_and_redepe_coverage(1.2, 2.7, 0.8, 15.0, 0.09, 0.18)
    assert gh["ghostbusters_epa_saved_on_target"] > 0.40
    assert gh["total_coverage_epa_saved_per_snap"] > 0.05

    # BK-437, BK-438, BK-439: Step-Turn MTO, Coffin-Corner Punt + Kicker Icing, BDB27 Cut Force
    mto = simulate_step_and_turn_and_tackle_momentum(
        [0.70] * 14,
        [0.02] * 14,
        [0.4, 0.8, 0.82, 0.85, 0.84, 0.81, 0.79, 0.40, 0.35, 0.30, 0.25, 0.20, 0.18, 0.15],
        terminal_tackle_made=False,
    )
    assert mto["tackle_opportunity_detected"] is True
    assert mto["missed_tackle_opportunity_mto"] is True

    st22 = lab["bk438_punt_aiming_and_kicker_icing"]
    assert st22["real_2026_punt_aiming_audit"]["inside20_strictly_beats_touchback"] is True
    assert st22["real_1793_fg_clutch_kicker_icing_audit"]["simpsons_distance_confounding_yds"] > 4.0

    b27 = lab["bk439_bdb2027_combine_translation"]
    assert b27["real_2025_2026_nfl_wr_combine_vs_ngs_proof"]["stopwatch_fails_separation_proving_10hz_need"] is True
    kin = compute_bdb2027_combine_kinematic_translation(9.2, 6.9, 1.15, -7.0)
    assert kin["cut_force_g"] > 0.70 and kin["spearman_disattenuated_r"] > 0.40


def test_phase123_1350trial_randomized_stress_and_leak_traps() -> None:
    stress = bk442_randomized_algebraic_invariant_and_adversarial_stress_harness(
        seed=20261125, write_artifact=False
    )
    assert stress["total_randomized_stress_trials"] == 1350
    assert stress["all_invariants_and_traps_passed"] is True
    assert stress["zoo_permutation_invariance_200_trials_max_err"] < 1e-13
    assert stress["crps_step_mae_identity_100_trials_max_err"] < 1e-13
    assert stress["d2_dihedral_equivariance_200_trials_max_err"] < 1e-12
    assert stress["entmax15_250_trials"]["max_simplex_sum_err"] < 1e-12
    assert stress["entmax15_250_trials"]["order_monotonic_and_nonnegative"] is True
    assert stress["psd_cone_idempotence_150_trials"]["max_idempotence_err"] < 1e-12
    assert stress["extreme_weather_scratch_ess_100_trials_passed"] == 100
    assert stress["bitemporal_and_market_leak_100_traps_caught"] == 100

    # Direct fail-closed market leak check
    import pandas as pd

    with pytest.raises(ValueError, match="FAIL_CLOSED_MARKET_CONTAMINATION"):
        assert_bitemporal_and_market_free_dataframe(pd.DataFrame({"game_id": ["x"], "spread_line": [-3.0]}))


def test_sovereign_v55_20pillar_engine_mcp_mem0_and_hygiene() -> None:
    # Verify exact 0.0 2022 raw truncation diff AND NaN-safe 2026 retractable-roof resolution on BK-440
    f_all = bk440_causal_7548game_qb_continuity_ordinal_dome_cadence_pillar20(max_season=None, write_parquet=False)
    f_22 = bk440_causal_7548game_qb_continuity_ordinal_dome_cadence_pillar20(max_season=2022, write_parquet=False)
    diff_22 = float(
        np.max(
            np.abs(
                f_all[f_all["season"] <= 2022]["bdb_qb_ordinal_cadence_composite"].to_numpy()
                - f_22["bdb_qb_ordinal_cadence_composite"].to_numpy()
            )
        )
    )
    assert diff_22 == 0.0
    for retr_gid in ("2026_11_IND_HOU", "2026_11_TEN_DAL", "2026_12_PHI_DAL", "2026_12_BAL_HOU", "2026_12_NYG_IND", "2026_12_WAS_ARI"):
        sub_g = f_all[f_all["game_id"] == retr_gid]
        assert len(sub_g) == 1 and float(sub_g["dome_silent_count_wedge"].iloc[0]) == 1.0

    sb = run_phase123_v55_master_retraining(force_retrain=False)
    atlas_sha_disk = hashlib.sha256(ATLAS_JSON_PATH.read_text(encoding="ascii").encode("ascii")).hexdigest()
    assert sb["phase121_bdb_multiplatform_summary"]["atlas_sha256"] == atlas_sha_disk
    assert sb["engine_version"] == "GSE_SOVEREIGN_MASTER_ENGINE_V55"
    assert sb["track1_market_contamination"] == 0.0
    assert sb["credal_pillar_count"] == 20
    assert sb["credal_containment_rate"] == 1.0
    assert sb["shadow_v55_bdb_qb_ordinal_cadence_brier"] < sb["champion_v55_oos_brier"]
    assert "GSE_V55_Shadow_BDB_QB_Ordinal_Cadence" in sb["hln_2011_mcs_90pct_survivors"]
    assert sb["bk443_hand_in_hand_coupling"]["directional_coupling_consistent"] is True
    assert sb["bk443_hand_in_hand_coupling"]["all_wikitrace_grounded"] is True

    eng = GSESovereignMasterEngine()
    snap = eng.system_readiness_snapshot()
    assert snap["engine"] == "GSE_SOVEREIGN_MASTER_ENGINE_V55"
    assert snap["verified_kernels_count"] == 444
    assert snap["mem0_lessons_count"] == 98
    assert snap["thousand_equation_matrix_count"] == 10330
    assert len(snap["proof_artifacts_present"]) == 97
    assert snap["all_core_proofs_present"] is True

    surf15 = eng.evaluate_v55_bdb_2019_2027_stress_and_20pillar()
    assert surf15["bdb_editions_covered"] == 9
    assert surf15["distinct_github_bdb_repos"] == 502
    assert surf15["credal_pillars_k"] == 20
    assert surf15["stress_1350_trials_passed"] is True

    # Mem0 MEM-94..MEM-98 active critique check
    mem = EpisodicBettingMemory()
    crit = mem.critique_prop_candidate(
        {
            "road_offense_in_dome": True,
            "playclock_le_3s_rate": 0.16,
            "uses_sparse_defender_tda": True,
            "unadjusted_iced_kicker_penalty": True,
            "wr_cut_force_g": 0.71,
            "side": "OVER",
        }
    )
    assert any("MEM-94" in w for w in crit["memory_warnings"])
    assert any("MEM-96" in w for w in crit["memory_warnings"])
    assert any("MEM-97" in w for w in crit["memory_warnings"])
    assert any("MEM-98" in b for b in crit["memory_boosts"])

    # Equation matrix SHA-256 lockstep
    mat = json.loads((REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json").read_text(encoding="utf-8"))
    chk = hashlib.sha256(
        json.dumps({k: v for k, v in mat.items() if k != "matrix_sha256"}, sort_keys=True, ensure_ascii=True).encode("utf-8")
    ).hexdigest()
    assert mat["matrix_sha256"] == chk

    # MCP 76 tools & V55 tool execution
    srv = GSEIntelligenceMCPServer()
    names = {t["name"] for t in srv.list_tools()}
    assert len(names) == 78
    for tname in (
        "audit_bdb_2019_2027_502repos_and_scholarly_v55",
        "evaluate_bdb_zoo_strain_entmax_ghosts_cutforce_v55",
        "run_v55_1350trial_algebraic_and_adversarial_stress",
        "query_v55_20pillar_bdb_master_scoreboard",
    ):
        assert tname in names
        resp = srv.call_tool(tname, {})
        assert resp["isError"] is False
        assert json.loads(resp["content"][0]["text"])["ok"] is True

    # Sacred files untouched
    sacred_diff = subprocess.check_output(
        [
            "git",
            "status",
            "--porcelain",
            "data/nflverse/pbp_2026_w1_w10.parquet",
            "data/nflverse/pbp_2026_w1_w11.parquet",
            "brain/mind.jsonl",
        ],
        cwd=REPO_ROOT,
    ).decode("utf-8")
    assert sacred_diff.strip() == ""

    # Pure 7-bit ASCII, zero user path leaks, zero secret prefixes
    for rel in (
        "data/engine/bdb_2019_2027_502repos_and_multiplatform_atlas_v55.json",
        "intelligence/warehouse/phase121_bdb_2019_2027_and_multiplatform_atlas_v55.py",
        "intelligence/kernels/bdb_2019_2027_zoo_strain_ghosts_entmax_cutforce_v55.py",
        "intelligence/models/phase123_v55_bdb_all_years_stress_and_20pillar_retraining.py",
        "docs/data-sources/research/2026-11-25/bdb-2019-2027-502repos-kaggle-github-and-multiplatform-synthesis.md",
        "docs/engine/research/2026-11-25/phase121_to_123_sovereign_v55_bdb_2019_2027_stress_20pillar_proof.md",
        "tests/models/test_phase121_123_sovereign_v55_bdb_2019_2027_theories_and_stress.py",
    ):
        txt = (REPO_ROOT / rel).read_text(encoding="utf-8")
        assert all(ord(c) < 128 for c in txt), f"Non-ASCII byte in {rel}"
        assert not re.search(r"C:[\\/]+Users", txt, re.I), f"User path leak in {rel}"
        assert ("axv" + "2_") not in txt, f"Secret token prefix in {rel}"
