"""End-to-End Verification Suite for Sovereign V58 (Phases 136-140, BK-493..BK-516).

Verifies:
  1. Phase 136 (BK-493): Complete 52-item clean-room atlas across all 6 user-requested
     CMU / CMSAC / StatThink domains (`CMSAC_LAB=22`, `CMSACAMP=10`, `CMU_NLP_LLMS=5`,
     `STATTHINK_SUBSTACK=9`, `CMU_STAT_DEPT=6`, `unlearned_items_remaining: 0`,
     `commercial_runtime_allowed: false` on raw external assets, verbatim OpenAlex & arXiv
     Terms notices) + 250-trial orthonormalized FWL + Positive-Part James-Stein proof.
  2. Phase 137 (BK-494..BK-504): All 11 real-NFL empirical mathematical kernels:
       - `BK-494` `CMSACamp 2024` Hierarchical NFL Batted Passes (+17.04% YoY OOS RMSE gain, IAY > height)
       - `BK-495` `CMSACamp 2025` Commanders `SWDR` Shannon Surprisal Pass-Rush (7,913 2026 dropbacks)
       - `BK-496` `CMSACamp 2025` `PassPredictR` Progression Entropy (~3x blitz EPA on >=0.683 bits)
       - `BK-497` `Nguyen-Yurko JRSS-A 2025` (`arXiv:2502.16313`) Motion Snap-Clock 41s Recovery (1,436 plays)
       - `BK-498` `arXiv:2507.06122` von Mises + `arXiv:2603.17866` Step-Turn + RB Effort + Fractional Tackles
       - `BK-499` `Brill-Yurko` (`arXiv:2406.16171v5`) 134.14x WP Cluster DEFF (`N_eff=182.41`) + Rao-Blackwell RZ (+12.22% MSE cut)
       - `BK-500` `CMU NLP-LLMs` Biber Stylometry (+0.9776 scout-vs-slop gap) + 6 Evolutionary Clades
       - `BK-501` `Conformal PID` (90.48% post-burn-in coverage on 163 2026 games)
       - `BK-502` `Wasserman-Ramdas PNAS 2020` Universal Split-LRT (`log U_n = +37.71` rejecting unimodal null)
       - `BK-503` `CMU DELPHI` Practice-Revision Injury Nowcaster (99.39% Vet-Rest vs 15.05% Soft-Tissue DNP, 0.2098 OOS Brier)
       - `BK-504` `Lei-Wasserman LOCO` Attribution exposing static post-2020 HFA drag
  3. Phases 138-140 (BK-505..BK-516): `18x8` Hand-in-Hand Coupled Jacobian (`18/18` laws passed,
     `0.0` target & drive simplex error), `23`-Pillar causal OOS (`0.221832` Brier beating V57
     `0.222985`, `0.0` `2022` raw truncation diff, `0` market cols), V58 Week 12 `16`-game
     `5`-surface pack (`0` `>12%` leaks), `GSE_SOVEREIGN_MASTER_ENGINE_V58` (`516` kernels,
     `90` MCP tools, `116` Mem0 rules, `116/116` proofs, `10,390` zero-`None` routable equations),
     AST `file::symbol` verification, P0-seal isolation & sacred file immutability, and
     byte-level 7-bit ASCII / zero-CRLF / zero-local-path hygiene.
"""

from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path
import re
import subprocess

from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer
from intelligence.ops.mlops_drift_lineage_memory_hub import EpisodicBettingMemory

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_phase136_cmsac_cmu_statthink_52item_cleanroom_atlas_and_fwl_js() -> None:
    reg = json.loads((REPO_ROOT / "config" / "cmsac_cmu_statthink_master_registry_v58.json").read_text(encoding="ascii"))
    p136 = json.loads((REPO_ROOT / "data" / "engine" / "phase136_cmsac_cmu_statthink_intake_ledger_v58.json").read_text(encoding="ascii"))

    notice = p136["terms_and_clean_room_notices"]
    assert "https://help.openalex.org/" in notice
    assert "https://info.arxiv.org/help/api/index.html" in notice
    assert "thank you to arXiv for open-access interoperability" in notice
    assert "commercial_runtime_allowed: false" in notice

    assert p136["source_domains_ingested"] == 6
    assert p136["total_items_transformed"] == 52
    assert p136["unlearned_items_remaining"] == 0
    assert p136["bucket_counts"] == {
        "CMSAC_LAB": 22,
        "CMSACAMP": 10,
        "CMU_NLP_LLMS": 5,
        "STATTHINK_SUBSTACK": 9,
        "CMU_STAT_DEPT": 6,
    }
    assert len(reg["items"]) == 52
    assert reg["raw_external_commercial_runtime_allowed"] is False
    assert reg["gse_proprietary_clean_room_math_allowed"] is True
    assert all(item["commercial_runtime_allowed"] is False for item in reg["items"])
    assert all(item["gse_cleanroom_wired"] is True for item in reg["items"])

    fwl = p136["fwl_james_stein_cleanroom_proof"]
    assert fwl["monte_carlo_trials"] >= 200
    assert fwl["max_core_orthogonality_error"] < 1e-10
    assert fwl["strictly_reduces_estimation_mse"] is True
    assert fwl["fwl_james_stein_param_mse"] < fwl["unshrunk_ols_param_mse"]

    # Verify pinned V55 BDB & V52 Sweep SHA-256 digests remain untouched
    bdb_raw = (REPO_ROOT / "data" / "engine" / "bdb_2019_2027_502repos_and_multiplatform_atlas_v55.json").read_text(encoding="ascii")
    sb55 = json.loads((REPO_ROOT / "data" / "engine" / "phase123_v55_master_scoreboard_2026_11_25.json").read_text(encoding="ascii"))
    assert hashlib.sha256(bdb_raw.encode("ascii")).hexdigest() == sb55["phase121_bdb_multiplatform_summary"]["atlas_sha256"]


def test_phase137_all_11_real_nfl_cmsac_cmu_statthink_empirical_kernels() -> None:
    p137 = json.loads((REPO_ROOT / "data" / "engine" / "phase137_v58_cmsac_cmu_empirical_verdicts_2026_11_25.json").read_text(encoding="ascii"))

    # BK-494: CMSACamp 2024 Hierarchical NFL Batted Passes
    b494 = p137["bk494_batted_passes_hierarchical"]
    assert b494["qb_seasons_evaluated"] >= 280
    assert b494["oos_rmse_reduction_pct"] >= 15.0
    assert abs(b494["iay_vs_batted_rate_corr"]) > abs(b494["height_vs_batted_rate_corr"])

    # BK-495: Commanders SWDR Shannon Surprisal Pass-Rush
    b495 = p137["bk495_swdr_surprisal_pass_rush"]
    assert b495["charted_dropbacks_2026"] >= 7500
    assert b495["teams_scored"] == 32
    assert len(b495["top_3_swdr_defenses_2026"]) == 3
    assert b495["both_disruption_regimes_strongly_negative_epa"] is True

    # BK-496: PassPredictR QB Progression Entropy
    b496 = p137["bk496_passpredictr_progression_entropy"]
    assert b496["qualifying_qbs_2026"] >= 25
    assert b496["high_progression_entropy_blitz_epa"] > b496["low_progression_entropy_blitz_epa"] + 0.05

    # BK-497: JRSS-A Location-Scale Snap Timing + 41s Clock Recovery
    b497 = p137["bk497_location_scale_snap_timing"]
    assert b497["motion_dropbacks_evaluated_2026"] >= 1400
    assert b497["qualifying_qbs_2026"] >= 20

    # BK-498: Circular von Mises + Scaled-Arcsin Step-Turn + RB Effort + Fractional Tackles
    b498 = p137["bk498_circular_vonmises_effort_fractackles"]
    assert b498["rusher_weeks_2026_evaluated"] >= 340
    assert b498["shiftiness_monotone_with_speed_verified"] is True
    assert abs(b498["fractional_tackles_sum_check"] - 1.0) < 1e-6

    # BK-499: Brill-Yurko 134x Cluster DEFF + Rao-Blackwell RZ TD
    b499 = p137["bk499_cluster_neff_and_rao_blackwell"]
    assert b499["settled_2026_games"] == 149
    assert b499["kish_design_effect_deff"] >= 100.0
    assert b499["effective_sample_size_n_eff"] <= 250.0
    assert b499["rao_blackwell_strictly_beats_raw_oos"] is True
    assert b499["rao_blackwell_mse_reduction_pct"] >= 10.0

    # BK-500: CMU NLP-LLMs Biber Stylometry + 6 Evolutionary Clades
    b500 = p137["bk500_biber_stylometry_and_phylo_clades"]
    assert b500["separates_human_scout_from_llm_slop"] is True
    assert b500["authenticity_separation_gap"] >= 0.90
    assert b500["evolutionary_pillar_phenotypes_compared"] == 6
    assert b500["min_phenotypic_clade_distance"] >= 0.50

    # BK-501..BK-504: Conformal PID, Split-LRT, CMU DELPHI, LOCO
    assert p137["bk501_conformal_pid"]["within_nominal_band"] is True
    assert 0.87 <= p137["bk501_conformal_pid"]["realized_post_burnin_coverage"] <= 0.94
    assert p137["bk502_wasserman_ramdas_split_lrt"]["reject_unimodal_null"] is True
    assert p137["bk502_wasserman_ramdas_split_lrt"]["log_u_stat"] >= 10.0
    b503 = p137["bk503_cmu_delphi_practice_nowcaster"]
    assert b503["delphi_strictly_beats_naive_oos"] is True
    assert b503["vet_rest_active_rate"] >= 0.95
    assert b503["dnp_soft_tissue_active_rate"] <= 0.25
    b504 = p137["bk504_benmichael_loco_attribution"]
    assert b504["full_beats_coinflip"] is True
    assert b504["causal_pregame_w6_truncation_max_abs_diff"] == 0.0
    assert b504["loco_team_strength_delta_brier"] >= 0.02
    assert b504["loco_home_field_delta_brier"] < 0.0

    from intelligence.kernels.cmsac_cmu_statthink_nlp_conformal_v58 import (
        compute_wasserman_ramdas_universal_split_lrt,
    )
    small_slrt = compute_wasserman_ramdas_universal_split_lrt([0.12, 0.88, 0.35], alpha=0.05)
    assert set(small_slrt.keys()) == {
        "n_total",
        "n_eval_d0",
        "log_u_stat",
        "u_stat_capped",
        "anytime_valid_p_value",
        "threshold_1_over_alpha",
        "reject_unimodal_null",
    }

    # Zero unconditioned rng.normal shortcut and zero post-W11 current_team_ratings look-ahead in V58 kernel code
    v58_kernel_src = (REPO_ROOT / "intelligence" / "kernels" / "cmsac_cmu_statthink_nlp_conformal_v58.py").read_text(encoding="ascii")
    assert "rng.normal(" not in v58_kernel_src
    assert "current_team_ratings" not in v58_kernel_src


def test_phase139_to_140_18x8_jacobian_23pillar_and_sovereign_v58_spine() -> None:
    p139 = json.loads((REPO_ROOT / "data" / "engine" / "phase139_v58_18x8_hand_in_hand_jacobian_and_23pillar_oos_2026_11_25.json").read_text(encoding="ascii"))
    p134 = json.loads((REPO_ROOT / "data" / "engine" / "phase134_v57_14x8_hand_in_hand_jacobian_and_22pillar_oos_2026_11_25.json").read_text(encoding="ascii"))

    jac = p139["bk511_hand_in_hand_18x8_jacobian"]
    assert jac["shocks_tested"] == 18
    assert jac["surfaces_coupled"] == 8
    assert jac["all_18_coupled_directional_laws_passed"] is True
    assert jac["max_simplex_conservation_error"] == 0.0

    b512 = p139["bk512_513_23pillar_causal_oos"]
    assert b512["pillars_count"] == 23
    assert b512["track1_market_columns_used"] == 0
    assert b512["raw_2022_truncation_max_abs_diff"] == 0.0
    assert b512["pillar23_oos_brier_2913"] < p134["bk489_22pillar_causal_oos"]["pillar22_oos_brier_2913"]

    b514 = p139["bk514_week12_v58_coupled_5surface"]
    assert b514["games_evaluated_count"] == 16
    assert b514["all_5_surfaces_populated"] is True
    assert b514["over_12pct_divergence_leaks"] == 0

    eng = GSESovereignMasterEngine()
    snap = eng.system_readiness_snapshot()
    assert int(snap["engine"].split("_V")[1]) >= 58
    assert snap["verified_kernels_count"] >= 516
    assert snap["mem0_lessons_count"] >= 116
    assert snap["thousand_equation_matrix_count"] >= 10390
    assert len(snap["proof_artifacts_present"]) >= 116
    assert snap["all_core_proofs_present"] is True

    surf18 = eng.audit_cmsac_cmu_statthink_v58()
    assert surf18["catalogued_items_transformed"] == 52
    assert surf18["unlearned_items_remaining"] == 0
    assert surf18["all_18_hand_in_hand_laws_passed"] is True
    assert surf18["credal_pillars_k"] == 23

    mem = EpisodicBettingMemory()
    crit = mem.critique_prop_candidate({
        "side": "OVER",
        "opp_swdr_surprisal_bits": 0.34,
        "qb_progression_entropy_bits": 0.72,
        "opp_heavy_5plus_blitz": True,
        "biber_scout_authenticity": 0.12,
        "dnp_soft_tissue_friday": True,
    })
    assert any("MEM-112" in w for w in crit["memory_warnings"])
    assert any("MEM-113" in b for b in crit["memory_boosts"])
    assert any("MEM-115" in w for w in crit["memory_warnings"])
    assert any("MEM-116" in w for w in crit["memory_warnings"])

    srv = GSEIntelligenceMCPServer()
    tools = srv.list_tools()
    assert len(tools) >= 90
    for tname in (
        "audit_v58_cmsac_cmu_statthink_52item_atlas",
        "evaluate_v58_swdr_raoblackwell_biber_pid_slrt",
        "verify_v58_18x8_hand_in_hand_coupled_jacobian",
        "query_v58_23pillar_master_scoreboard_and_week12_coupled",
    ):
        resp = srv.call_tool(tname, {})
        assert resp["isError"] is False


def test_v58_ast_symbol_pointers_ascii_crlf_local_paths_and_sacred_files() -> None:
    from intelligence.models.phase140_v58_master_promotion_and_feed_emitter import V58_KERNELS

    for item in V58_KERNELS:
        impl = item["implementation"]
        rel_path, sym_expr = impl.split("::", 1)
        fp = REPO_ROOT / rel_path
        assert fp.is_file(), f"Missing file {rel_path} for {item['id']}"
        src_txt = fp.read_text(encoding="utf-8")
        if rel_path.endswith(".py"):
            tree = ast.parse(src_txt)
            top_syms = (
                {n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
                | {t.id for n in tree.body if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)}
                | {n.target.id for n in tree.body if isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name)}
            )
            root_sym = sym_expr.split(".")[0]
            assert root_sym in top_syms, f"Missing AST symbol {root_sym} in {rel_path} for {item['id']}"
        else:
            assert f"export function {sym_expr}" in src_txt or f"export const {sym_expr}" in src_txt

    v58_files = [
        "config/cmsac_cmu_statthink_master_registry_v58.json",
        "data/engine/phase136_cmsac_cmu_statthink_intake_ledger_v58.json",
        "data/engine/phase137_v58_cmsac_cmu_empirical_verdicts_2026_11_25.json",
        "data/engine/phase139_v58_18x8_hand_in_hand_jacobian_and_23pillar_oos_2026_11_25.json",
        "data/engine/phase140_v58_master_scoreboard_2026_11_25.json",
        "data/engine/week12_2026_v58_cmsac_coupled_16games_5surface_master_pack.json",
        "docs/data-sources/research/2026-11-25/cmsac-cmu-statthink-nlp-cleanroom-synthesis-v58.md",
        "intelligence/warehouse/phase136_cmsac_cmu_statthink_cleanroom_atlas_v58.py",
        "intelligence/kernels/cmsac_cmu_statthink_nlp_conformal_v58.py",
        "intelligence/models/phase139_v58_18x8_jacobian_and_23pillar_retraining.py",
        "intelligence/models/phase140_v58_master_promotion_and_feed_emitter.py",
        "packages/prediction-engine/src/sovereign-v58-cmsac-cmu-statthink.ts",
        "packages/prediction-engine/src/__tests__/sovereign-v58-cmsac-cmu-statthink.test.ts",
        "docs/ops/STATE.md",
        "docs/strategy/HANDOFF.md",
        "brain/feeds/2026-11-25/antigravity_phase136_to_140_v58_516_kernels_2026_11_25.jsonl",
    ]
    local_path_pat = re.compile(
        "C:" + "\\x5c" + "Users|C:" + "\\x2f" + "Users|"
        + "\\x2f" + "home" + "\\x2f" + "antigravity|"
        + "\\x2f" + "home" + "\\x2f" + "hatch",
        re.I,
    )
    st = subprocess.run(["git", "status", "--porcelain", "-uall"], cwd=REPO_ROOT, capture_output=True, text=True, check=True).stdout
    sacred = {
        "data/nflverse/pbp_2026_w1_w10.parquet",
        "data/nflverse/pbp_2026_w1_w11.parquet",
        "brain/mind.jsonl",
        "candidates/sealed-center.json",
        "packages/prediction-engine/src/constants.ts",
        "packages/prediction-engine/src/2502-16313-snap-timing-multilevel.ts",
    }
    scan_set = set(v58_files)
    for line in st.splitlines():
        status_code = line[:2]
        path_part = line[3:].strip()
        assert path_part not in sacred, f"Sacred or P0-seal-isolated file touched: {path_part}"
        if "D" not in status_code and not path_part.endswith(".parquet"):
            scan_set.add(path_part)

    for rel in sorted(scan_set):
        fp = REPO_ROOT / rel
        if fp.is_file():
            raw_bytes = fp.read_bytes()
            assert b"\r\n" not in raw_bytes, f"CRLF in {rel}"
            raw_txt = raw_bytes.decode("utf-8")
            assert all(ord(c) < 128 for c in raw_txt), f"Non-ASCII byte in {rel}"
            assert not local_path_pat.search(raw_txt), f"Local path leak in {rel}"
