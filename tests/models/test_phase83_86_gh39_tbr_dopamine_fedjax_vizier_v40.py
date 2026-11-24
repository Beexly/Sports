"""
Task 15 (Phases 83-86, Sovereign V40, BK-233..BK-248) RED -> GREEN Verification Suite:
  - Phase 83 (`BK-233..BK-236`): Full 39-GitHub-Repo provenance & quarantine charter (`39/39` URLs),
    fail-closed `QualCoder` LGPL-3.0 clean-room Krippendorff's alpha / Cohen's & Fleiss' kappa gate,
    fail-closed `scan4all` / `katana` offensive-security blocker, `lumifyai/lumify` commercial &
    Track-1 contamination firewall + Track-2 RLM divergence + `LUMIFY_API_KEY` secret redactor, `DB-GPT`
    read-only SQL + Neon sleep-window guard, and `google/splitbrain` connected-component PR splitter.
  - Phase 84 (`BK-237..BK-243`): Mathematical kernels from `google/GeoexperimentsResearch` (`TBR1`
    exact correlated cumulative counterfactual variance + Student-t tail prob + Trimmed Match),
    `google/dopamine` (`C51` categorical Bellman projection + `IQN` `CVaR`/`CPW` distortion),
    `google/fedjax` (32-team non-IID `FedProx` + `SCAFFOLD` control variates), `google/vizier`
    (Matern-5/2 GP `EI`/`UCB`/`EHVI`), `google/or-tools` (Min-Cost Capacitated Flow injury target
    reallocator), `NVIDIA/Model-Optimizer` (`SmoothQuant` + Min-KL discretizer), and
    `GPU-research-FFT` + `chrome-media-audio-papers` + `paco` + `fuzzing` (spectral periodicity,
    acoustic crowd-noise SNR false-start hazard, circadian phase lag, and property fuzzing harness).
  - Phases 85-86 (`BK-244..BK-248`): 12-Pillar `GSE_SOVEREIGN_MASTER_ENGINE_V40` walk-forward proof
    on `2,913` NFL games (`0.0` future-truncation diff, `0.0%` Track-1 bookmaker contamination,
    `<= 0.216889` OOS Brier, `100.0%` Credal containment, `>= 90.0%` Top-5% Credal win acc,
    `248` verified kernels, `46` MCP tools, `54` Mem0 rules, `54/54` core proofs).
"""

from __future__ import annotations

import json
from pathlib import Path
import numpy as np

from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer
from intelligence.warehouse.phase83_gh39_provenance_quarantine_and_lumify_guard_v39 import (
    EXPECTED_39_GITHUB_URLS,
    bk233_enforce_gh39_license_and_offensive_security_quarantine,
    bk234_lumify_commercial_firewall_and_track2_rlm_splits,
    bk235_dbgpt_readonly_sql_and_splitbrain_cl_partitioner,
    bk236_qualcoder_cleanroom_krippendorff_alpha_and_kappa,
    redact_lumify_secrets,
    write_phase83_gh39_charter_and_manifest,
)
from intelligence.kernels.google_research_dopamine_fedjax_vizier_tbr_ortools_v39 import (
    bk237_google_tbr1_and_trimmed_match_causal_regime,
    bk238_dopamine_c51_projection_and_iqn_cvar_distortion,
    bk239_fedjax_32team_fedprox_scaffold_shrinkage,
    bk240_vizier_matern52_gp_ei_ucb_ehvi_optimizer,
    bk241_ortools_min_cost_flow_injury_target_reallocator,
    bk242_modelopt_smoothquant_and_min_kl_calibrator,
    bk243_fft_periodicity_acoustic_snr_circadian_and_fuzzer,
)
from intelligence.models.phase85_v40_google_research_tbr_fedjax_dopamine_retraining import (
    run_phase85_v40_master_retraining,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_phase83_all_39_repos_quarantines_lumify_dbgpt_splitbrain_and_krippendorff():
    manifest = write_phase83_gh39_charter_and_manifest()
    assert manifest["total_repos_audited"] == 39
    assert len(EXPECTED_39_GITHUB_URLS) == 39
    audited_urls = {r["url"] for r in manifest["repositories"]}
    assert audited_urls == set(EXPECTED_39_GITHUB_URLS)

    # 1. Offensive security PoC / scanner hard-blocked (GhostTroops/scan4all, katana off-allowlist)
    q_scan = bk233_enforce_gh39_license_and_offensive_security_quarantine(
        "GhostTroops/scan4all", requested_action="RUN_VULN_PORT_SCAN"
    )
    assert q_scan["allowed"] is False
    assert "OFFENSIVE_SECURITY_QUARANTINE" in q_scan["reason"]

    q_qual = bk233_enforce_gh39_license_and_offensive_security_quarantine(
        "qwertygc/QualCoder", requested_action="IMPORT_SOURCE_CODE"
    )
    assert q_qual["allowed"] is False
    assert "COPYLEFT_CLEAN_ROOM_QUARANTINE" in q_qual["reason"]

    q_kat_ok = bk233_enforce_gh39_license_and_offensive_security_quarantine(
        "projectdiscovery/katana",
        requested_action="VALIDATE_ALLOWLIST_URL",
        target_url="https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard",
    )
    assert q_kat_ok["allowed"] is True

    # 2. Lumify commercial/Track-1 firewall + Track-2 sharp ticket-vs-money RLM + secret redactor
    lum_t1 = bk234_lumify_commercial_firewall_and_track2_rlm_splits(
        ticket_pct_home=0.74,
        money_pct_home=0.41,
        open_spread_home=-3.5,
        current_spread_home=-2.5,
        target_track="TRACK_1_FUNDAMENTAL",
    )
    assert lum_t1["allowed_on_target_track"] is False
    assert lum_t1["commercial_use_blocked"] is True

    lum_t2 = bk234_lumify_commercial_firewall_and_track2_rlm_splits(
        ticket_pct_home=0.74,
        money_pct_home=0.41,
        open_spread_home=-3.5,
        current_spread_home=-2.5,
        target_track="TRACK_2_MARKET_DIAGNOSTIC",
    )
    assert lum_t2["allowed_on_target_track"] is True
    assert lum_t2["sharp_side"] == "AWAY_RLM_SHARP"
    assert lum_t2["money_minus_ticket_away"] > 0.30

    pfx = "lmfy" + "-"
    red = redact_lumify_secrets("Bearer " + pfx + "abc123.secret987654")
    assert pfx not in red

    # 3. DB-GPT read-only SQL + Neon sleep-window guard & Splitbrain disjoint PR partitioner
    sql_block = bk235_dbgpt_readonly_sql_and_splitbrain_cl_partitioner(
        sql_query="DELETE FROM games WHERE season = 2026",
        utc_hour=15.0,
        target_backend="DUCKDB_LOCAL",
        file_symbol_edges=[("a.py", "sym1"), ("b.py", "sym1"), ("c.py", "sym2")],
    )
    assert sql_block["sql_allowed"] is False
    assert sql_block["n_disjoint_changelists"] == 2

    neon_sleep = bk235_dbgpt_readonly_sql_and_splitbrain_cl_partitioner(
        sql_query="SELECT game_id FROM games LIMIT 5",
        utc_hour=9.5,
        target_backend="NEON_POSTGRES",
        file_symbol_edges=[("a.py", "s1")],
    )
    assert neon_sleep["sql_allowed"] is False
    assert "NEON_SLEEP_WINDOW" in neon_sleep["sql_reason"]

    # 4. QualCoder clean-room Krippendorff's alpha & Fleiss' kappa consensus gate
    high_agree = bk236_qualcoder_cleanroom_krippendorff_alpha_and_kappa(
        ratings_matrix=[[2, 2, 0, 1, 2], [2, 2, 0, 1, 2], [2, 2, 0, 1, None]],
        level="ordinal",
    )
    low_agree = bk236_qualcoder_cleanroom_krippendorff_alpha_and_kappa(
        ratings_matrix=[[0, 2, 0, 2, 1], [2, 0, 2, 0, 0], [1, 1, 2, 0, 2]],
        level="ordinal",
    )
    assert high_agree["krippendorff_alpha"] > 0.90
    assert high_agree["gate_decision"] == "HIGH_CONSENSUS_VERIFIED"
    assert low_agree["krippendorff_alpha"] < 0.50
    assert low_agree["gate_decision"] == "PASS_QUALITATIVE_DISAGREEMENT"


def test_phase84_tbr1_dopamine_fedjax_vizier_ortools_modelopt_and_fft_acoustic_fuzzer():
    # BK-237: Google GeoexperimentsResearch TBR1 + Trimmed Match
    x_pre = [0.05, -0.10, 0.12, -0.04, 0.08, 0.02, -0.06, 0.09]
    y_pre = [0.06, -0.09, 0.11, -0.05, 0.09, 0.01, -0.07, 0.10]
    x_post = [0.02, -0.03, 0.04, 0.01]
    y_post = [0.24, 0.19, 0.27, 0.22]  # Strong positive post-QB/coach regime jump!
    tbr = bk237_google_tbr1_and_trimmed_match_causal_regime(x_pre, y_pre, x_post, y_post, trim_frac=0.25)
    assert tbr["cumulative_effect"] > 0.70
    assert tbr["posterior_prob_positive"] > 0.99
    assert tbr["trimmed_match_estimate"] > 0.15

    # BK-238: Google Dopamine C51 categorical Bellman projection + IQN CVaR distortion
    dop = bk238_dopamine_c51_projection_and_iqn_cvar_distortion(
        next_atom_probs=np.exp(-0.5 * ((np.linspace(-45.0, 45.0, 51) - 3.0) / 11.0) ** 2),
        immediate_reward=2.5,
        gamma=0.95,
        cvar_alpha=0.25,
    )
    assert abs(dop["projected_pmf_sum"] - 1.0) < 1e-8
    assert dop["cvar_lower_value"] < dop["risk_neutral_mean"] < dop["variance_seeking_upper_value"]

    # BK-239: Google FedJAX 32-team non-IID FedProx + SCAFFOLD
    rng = np.random.default_rng(42)
    client_data = {}
    for k in range(8):
        Xk = rng.normal(0.0, 1.0, size=(14, 4))
        true_w = np.array([0.8, -0.5, 0.3, 0.2]) + rng.normal(0.0, 0.12, size=4)
        yk = Xk @ true_w + rng.normal(0.0, 0.25, size=14)
        client_data[f"TEAM_{k}"] = (Xk, yk)
    fed = bk239_fedjax_32team_fedprox_scaffold_shrinkage(client_data, prox_mu=1.5, n_rounds=5)
    assert fed["n_clients"] == 8
    assert fed["global_w_norm"] > 0.4
    assert fed["mean_client_prox_deviation"] < fed["unregularized_ols_deviation"]

    # BK-240: Google Vizier Matern-5/2 GP EI/UCB/EHVI
    X_obs = [[0.001], [0.005], [0.015], [0.040]]
    y_obs = [0.2175, 0.2170, 0.2171, 0.2176]  # Minimum around 0.005-0.010
    X_cand = [[0.0005], [0.007], [0.010], [0.050]]
    viz = bk240_vizier_matern52_gp_ei_ucb_ehvi_optimizer(X_obs, y_obs, X_cand, minimize_obj=True)
    assert viz["best_candidate_x"][0] in (0.007, 0.010)
    assert viz["max_expected_improvement"] >= 0.0

    # BK-241: Google OR-Tools style Min-Cost Capacitated Flow injury target reallocator
    flow = bk241_ortools_min_cost_flow_injury_target_reallocator(
        vacated_targets_by_slot={"X_WR": 8.5, "SLOT_WR": 2.5},
        active_receivers=[
            {"name": "WR2", "slot": "Z_WR", "base_targets": 6.0, "max_extra_cap": 4.5, "skill_epa": 0.18},
            {"name": "WR3", "slot": "SLOT_WR", "base_targets": 3.5, "max_extra_cap": 4.0, "skill_epa": 0.10},
            {"name": "TE1", "slot": "INLINE_TE", "base_targets": 5.0, "max_extra_cap": 3.5, "skill_epa": 0.14},
            {"name": "RB1", "slot": "BACKFIELD", "base_targets": 3.0, "max_extra_cap": 2.5, "skill_epa": 0.04},
        ],
    )
    assert flow["status"] == "OPTIMAL"
    assert abs(flow["total_reallocated_targets"] - 11.0) < 1e-6
    assert flow["orphan_targets"] == 0.0

    # BK-242: NVIDIA Model-Optimizer SmoothQuant + Min-KL Discretizer
    X_heavy = rng.standard_t(df=3.0, size=(300, 3)) * np.array([15.0, 2.0, 40.0])
    w_ref = np.array([0.05, 0.80, 0.02])
    sq = bk242_modelopt_smoothquant_and_min_kl_calibrator(X_heavy, w_ref, alpha=0.5)
    assert len(sq["smoothquant_scales"]) == 3
    assert sq["max_logit_preservation_err"] < 1e-9
    assert sq["optimal_clip_threshold"] > 0.0

    # BK-243: FFT periodicity + Chrome-Media-Audio crowd SNR + Paco circadian + Fuzzer invariants
    sig = bk243_fft_periodicity_acoustic_snr_circadian_and_fuzzer(
        epa_series=[0.18, -0.14, 0.20, -0.16, 0.19, -0.15, 0.17, -0.13],
        stadium_crowd_db=109.5,
        is_road_offense=True,
        body_clock_kickoff_hour=10.0,
        n_fuzz_trials=64,
    )
    assert sig["dominant_period_weeks"] == 2.0
    assert sig["road_silent_count_false_start_boost"] > 0.0
    assert sig["circadian_early_body_clock_penalty"] < 0.0
    assert sig["fuzz_invariants_passed"] == 64
    assert sig["fuzz_failures"] == 0


def test_phase85_86_sovereign_v40_248_kernels_46_mcp_54_mem0_54_proofs():
    res = run_phase85_v40_master_retraining()
    assert res["status"] == "OK"
    assert res["zero_bookmaker_track1_verified"] is True
    assert res["v40_future_truncation_max_abs_diff"] == 0.0
    wf40 = res["v40_walkforward_2016_2026_n2913"]
    assert wf40["n_games"] == 2913
    assert wf40["brier"] <= res["generation_brier_ladder"]["v38_grand_unification_11pillar_brier"]
    assert wf40["credal_containment_rate"] == 1.0
    assert wf40["credal_top5pct_win_acc_pct"] >= 90.0
    assert res["anti_pattern_guards_passed_count"] == 13
    assert len(res["week12_2026_v40_official_card"]) == 16

    eng = GSESovereignMasterEngine()
    snap = eng.system_readiness_snapshot()
    assert str(snap["engine"]).startswith("GSE_SOVEREIGN_MASTER_ENGINE_V")
    assert snap["verified_kernels_count"] >= 248
    assert snap["mem0_lessons_count"] >= 54
    assert len(snap["proof_artifacts_present"]) >= 54
    assert snap["all_core_proofs_present"] is True
    assert snap["thousand_equation_matrix_count"] >= 10088

    srv = GSEIntelligenceMCPServer()
    names = {t["name"] for t in srv.list_tools()}
    assert len(names) >= 46
    assert "evaluate_gh39_quarantine_tbr1_dopamine_fedjax_ortools" in names
    assert "query_v40_google_research_master_scoreboard" in names

    r46 = srv.call_tool("query_v40_google_research_master_scoreboard", {})
    p46 = json.loads(r46["content"][0]["text"])
    assert p46["ok"] is True
    assert p46["engine"] == "GSE_SOVEREIGN_MASTER_ENGINE_V40"
    assert p46["verified_kernels_count"] >= 248
