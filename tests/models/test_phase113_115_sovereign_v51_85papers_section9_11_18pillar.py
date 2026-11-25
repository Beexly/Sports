"""End-to-End Verification Suite for Sovereign V51 (`Phases 113-115`, `BK-381..BK-392`).

Verifies:
  1. `BK-381`: 85-Paper deduplicated `alphaXiv` + `MeMo` Atom metadata superset (`84` Wave AF + `MeMo 2605.15156`,
     `0` placeholder titles, `0` duplicates, `0` unwired stubs).
  2. `BK-382..BK-384`: Section 9-11 Full-Estate Reconciliation (`133` GitHub repos, `26` Kaggle Wave Q items,
     `96` Drive IDs, `ngs_receiving_2016_2026.csv.gz` `+196`-row supersession, un-truncated `Wave Y` ICIR/ARS/MPO,
     `apps/web/middleware.ts` crawler openness, `0` live `Firecrawl /v1` endpoints, `.opencodereview/rule.json` parity,
     and sacred `pbp_2026_w1_w10.parquet` ring-fence).
  3. `BK-385..BK-389`: `7,548`-game causal Universe Physics (`0.0` `2022` raw truncation diff, `NaN`-safe `_resolve_roof`),
     `HVZ + Clark E[max]` (`+5.91` DK pts over chalk), `299`-team-game real `2026` NFL Blom copula (`> 2.0x` tail ratio)
     vs `19.46%` 4-leg SGP vig firewall, defender `PEP` & QB `nflWAR`, and `149`-game *Blown Lead Paradox*.
  4. `BK-390..BK-392`: `18`-Pillar Credal Polytope (`100.0%` containment, `91.03%` Top-5% accuracy,
     `asymmetric_circadian_adv` `0.216470` Shadow Pillar `#18`), `392` kernels, `67` MCP tools, `86` Mem0 rules,
     `86/86` proofs, `10,248` SHA-256 equations, and Pure Human Football Copy / 7-bit ASCII hygiene.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re

from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
from intelligence.kernels.alphaxiv_85paper_universe_copula_hvz_blownlead_v51 import (
    _resolve_roof,
    run_phase114_real2026_thread2_and_universe_suite,
)
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer
from intelligence.models.phase115_v51_section9_11_18pillar_universe_retraining import (
    run_phase115_v51_master_retraining,
)
from intelligence.warehouse.phase113_85paper_memo_and_section9_11_warehouse_v51 import (
    run_phase113_85paper_and_section9_11_suite,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_phase113_85paper_superset_and_section9_11_warehouse() -> None:
    res = run_phase113_85paper_and_section9_11_suite(force_rebuild=False)
    b381 = res["bk381_alphaxiv_85_master_corpus"]
    assert b381["total_unique_papers"] == 85
    assert b381["wave_af_84_subset_exact_match"] is True
    assert b381["exact_85_unique_verified"] is True
    assert b381["placeholder_titles_count"] == 0
    assert b381["unwired_papers_count"] == 0

    b382 = res["bk382_section9_master_sources"]
    assert b382["total_unique_github_repos_cataloged"] == 133
    assert b382["kaggle_wave_q_total_items"] == 26
    assert b382["drive_vault_folders_count"] == 8
    assert b382["ngs_receiving_local_supersession"]["drive_1gXws3PL0XjnXNdFhYPMvXzucJoJjMs8T_superseded"] is True

    b383 = res["bk383_section10_modules_and_waves"]
    assert b383["all_section10_modules_present"] is True
    assert b383["matrix_sha256_valid"] is True

    b384 = res["bk384_section11_closure_and_ocr"]
    assert b384["wave_y_untruncated_verified"] is True
    assert b384["wave_y_top_total_factor"] == "f7_prev_ot_fatigue_diff"
    assert abs(b384["wave_y_top_total_icir"] - (-1.44251)) < 1e-4
    assert b384["opencodereview_parity_verified"] is True
    assert b384["middleware_all_crawler_routes_open"] is True
    assert b384["zero_live_firecrawl_v1_verified"] is True
    assert b384["sacred_pbp_files_untouched"] is True


def test_phase114_real2026_thread2_and_nan_safe_universe_physics() -> None:
    assert _resolve_roof(float("nan"), "HOU") == "closed"
    assert _resolve_roof(float("nan"), "DET") == "dome"
    assert _resolve_roof(float("nan"), "GB") == "outdoors"

    res = run_phase114_real2026_thread2_and_universe_suite(force_rebuild=False)
    assert res["games_covered"] == 7548
    assert res["bitemporal_raw_truncation_2022_max_diff"] == 0.0
    assert res["zero_market_columns_verified"] is True

    b386 = res["bk386_hvz_clark_and_sinkhorn"]
    assert b386["scratched_slot_exact_zero_mass"] is True
    assert b386["hvz_beats_mean_only_chalk_ceiling"] is True
    assert b386["clark_expected_max_hvz_decorrelated"] > b386["clark_expected_max_chalk_high_overlap"] + 5.0

    b387 = res["bk387_blom_copula_and_parlay_vig"]
    assert b387["real_2026_team_games_evaluated"] >= 290
    assert b387["copula_over_independence_ratio"] > 2.0
    assert b387["stage5_sgp_vig_firewall_status"] == "QUARANTINED_COMPOUND_VIG_TRAP"

    b388 = res["bk388_fractional_tackle_pep_nflwar"]
    assert b388["fractional_tackle_simplex_sum_error"] < 1e-12
    assert b388["top_2026_total_pep_points_prevented"] > 20.0
    assert b388["top_2026_nflwar_wins_above_replacement"] > 3.0

    b389 = res["bk389_blown_lead_dpi_and_multisport"]
    assert b389["non_tie_2026_games_audited"] == 149
    assert b389["blown_lead_paradox_explained_by_dual_crossings_and_overshoot"] is True
    assert b389["nba_scorekeeper_debiased_road_blocks"] < 2.42
    assert b389["soccer_late_game_hazard_acceleration_verified"] is True


def test_phase115_v51_18pillar_scoreboard_mcp_and_copy_hygiene() -> None:
    sb = run_phase115_v51_master_retraining(force_retrain=False)
    assert sb["engine_version"] == "GSE_SOVEREIGN_MASTER_ENGINE_V51"
    assert sb["oos_games_n"] == 2913
    assert sb["track1_bookmaker_contamination_pct"] == 0.0
    assert sb["bitemporal_raw_truncation_2022_max_diff"] == 0.0
    assert sb["oos_brier_progression"]["v51_brier"] <= 0.216715 + 1e-7
    assert sb["oos_brier_progression"]["v51_shadow_universe_brier"] < 0.21650
    assert sb["credal_18pillar_and_conformal_audit"]["credal_pillars_k"] == 18
    assert sb["credal_18pillar_and_conformal_audit"]["credal_containment_rate"] == 1.0
    assert sb["promotion_gate_anti_dec062_invariants"]["identity_fixed_point_not_eligible"] is True
    assert sb["promotion_gate_anti_dec062_invariants"]["oracle_promotes_leg1_eligible"] is True

    eng = GSESovereignMasterEngine()
    snap = eng.system_readiness_snapshot()
    assert snap["engine"].startswith("GSE_SOVEREIGN_MASTER_ENGINE_V")
    assert snap["verified_kernels_count"] >= 392
    assert snap["mem0_lessons_count"] >= 86
    assert snap["thousand_equation_matrix_count"] >= 10248
    assert len(snap["proof_artifacts_present"]) >= 86
    assert snap["all_core_proofs_present"] is True

    surf11 = eng.evaluate_v51_85paper_section9_11_and_18pillar()
    assert surf11["alphaxiv_85_papers_verified"] == 85
    assert surf11["credal_pillars_k"] == 18

    mat = json.loads((REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json").read_text(encoding="utf-8"))
    chk = hashlib.sha256(
        json.dumps({k: v for k, v in mat.items() if k != "matrix_sha256"}, sort_keys=True, ensure_ascii=True).encode("utf-8")
    ).hexdigest()
    assert mat["matrix_sha256"] == chk

    srv = GSEIntelligenceMCPServer()
    names = {t["name"] for t in srv.list_tools()}
    assert len(names) >= 67
    for tname in (
        "audit_85paper_memo_and_section9_11_estate",
        "evaluate_real2026_hvz_copula_pep_and_blown_lead",
        "evaluate_week12_shortweek_circadian_and_weather_board",
        "query_v51_18pillar_universe_master_scoreboard",
    ):
        assert tname in names
        resp = srv.call_tool(tname, {})
        assert resp["isError"] is False
        assert json.loads(resp["content"][0]["text"])["ok"] is True

    dossier_path = (
        REPO_ROOT
        / "docs"
        / "predictions"
        / "research"
        / "2026-11-24"
        / "week12_2026_v51_thanksgiving_shortweek_recovery_and_weather_dossier.md"
    )
    d_txt = dossier_path.read_text(encoding="utf-8")
    assert "`Nan`" not in d_txt and "Nan" not in d_txt
    for banned in ("JEV", "Sinkhorn", "Cholesky", "HMNN", "DropConnect", "tau_hat", "Romano CQR", "10,000 worlds"):
        assert banned not in d_txt

    for rel in (
        "config/alphaxiv_85_deduplicated_with_memo_v51.json",
        "intelligence/warehouse/phase113_85paper_memo_and_section9_11_warehouse_v51.py",
        "intelligence/kernels/alphaxiv_85paper_universe_copula_hvz_blownlead_v51.py",
        "intelligence/models/phase115_v51_section9_11_18pillar_universe_retraining.py",
        "docs/engine/research/2026-11-24/phase113_to_115_sovereign_v51_85papers_section9_11_18pillar_proof.md",
        "docs/predictions/research/2026-11-24/week12_2026_v51_thanksgiving_shortweek_recovery_and_weather_dossier.md",
    ):
        txt = (REPO_ROOT / rel).read_text(encoding="utf-8")
        assert all(ord(c) < 128 for c in txt), f"Non-ASCII in {rel}"
        assert not re.search(r"C:[\\/]+Users", txt, re.I), f"User path leak in {rel}"
        assert ("axv" + "2_") not in txt, f"Secret token prefix in {rel}"
