"""
End-to-End Verification Suite for Phases 109-111 (`GSE_SOVEREIGN_MASTER_ENGINE_V49`, `BK-343..BK-354`):
  - Phase 109 (`BK-343..BK-346`): Motif `14,438`-record full-day sweep warehouse (`IG PM d6979f2` 70 +
    `X PM f51744c` 82, `0` duplicates, comment-gate quarantine), `MeMo` (`arXiv:2605.15156`) 5-step
    document-ID-free reflection pipeline + TIES merging + 3-stage frozen-executive interview,
    `PocketPal AI` (`MIT`) GGUF RAM-floor & abliterated-weight gate, and `@NoFilm_Analysis`
    draft-capital x internal-grade interaction prior.
  - Phase 110 (`BK-347..BK-351`): LA Rams `6+ DB` Dime climb (`2023-2026`, `#1` `5.238` DBs/snap) +
    Spagnuolo/Shula robber conversion vs 5-out blitz counter, `@SumerSports` `#1 C.Stroud` / `#32 B.Nix`
    throws past sticks + `Fitzpatrick` / `Van Ginkel` / `Turner` tackling finish, `0.0` `2022` raw
    truncation diff causal panel, WR RZ share/conversion separator (`Golden` vs `Boston`), and
    `#1 GB @ LAR` / `#2 CAR @ TB` conditional Week 12 playoff-leverage simulator.
  - Phase 111 (`BK-352..BK-354`): Paired-event Empirical-Bernstein & Ville e-value Falsifier Gate
    (`Anti-DEC-062` identity/oracle invariants, `0.216715` champion hold, `0.216662` Pillar-17 shadow
    rest Brier), `GB @ LAR` Tale-of-the-Tape card (`Corum 5.63 YPC` vs `Kyren Williams 3.96 YPC`),
    `354` kernels, `62` MCP tools, `80` Mem0 rules, `80` proofs, and `10,208` SHA-256 equations.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
from intelligence.kernels.rams_dime_blitz_counter_sumer_matchup_v49 import (
    bk347_rams_dime_and_protection_robber_counter_kernel,
    run_phase110_pm_sweep_falsification_suite,
)
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer
from intelligence.models.phase111_v49_motif14438_gbla_memo_master_retraining import (
    bk353_generate_tale_of_the_tape_matchup_card,
    run_phase111_v49_master_retraining,
)
from intelligence.ops.mlops_drift_lineage_memory_hub import EpisodicBettingMemory
from intelligence.warehouse.phase109_motif_14438_pm_sweeps_and_memo_warehouse_v49 import (
    _SHORTCUT_AUDIT_RE,
    _sanitize_memo_step3_self_contained,
    bk345_pocketpal_offline_gguf_capacity_and_safety_gate,
    run_phase109_motif_14438_and_memo_suite,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_phase109_motif_14438_pm_warehouse_memo_pocketpal_and_draft_interaction():
    p109 = run_phase109_motif_14438_and_memo_suite(force_rebuild=False)
    assert p109["corpus_running_total"] == 14438
    w = p109["bk343_motif_14438_pm_warehouse"]
    assert w["exact_14438_verified"] is True
    assert w["duplicate_keys_count"] == 0
    assert all(d["exact_records_match"] and d["exact_bytes_match"] for d in w["per_delta_audit"])

    memo = p109["bk344_memo_arxiv_2605_15156"]
    assert memo["arxiv_id"] == "2605.15156"
    assert "Singapore" in memo["lead_institution_verified"]
    assert memo["shortcut_violations_count"] == 0
    assert memo["zero_doc_id_shortcuts_verified"] is True
    assert len(memo["reflection_qa_pairs"]) >= 29
    assert all(_SHORTCUT_AUDIT_RE.search(r["answer"]) is None for r in memo["reflection_qa_pairs"])

    adv_raw = (
        "Companion post to the W6 dossier (main record: status 2125378940361744612 in this delta) "
        "plus companion posts 2125328877257888000 and 2125303273452421179, row 29, this post, "
        "second post, new status ID. See the W6 main record for the full dossier treatment."
    )
    assert _SHORTCUT_AUDIT_RE.search(adv_raw) is not None
    assert _SHORTCUT_AUDIT_RE.search(_sanitize_memo_step3_self_contained(adv_raw)) is None
    assert memo["memo_beats_noisy_flat_rag"] is True

    pp = bk345_pocketpal_offline_gguf_capacity_and_safety_gate(device_ram_gb=8.0)
    assert pp["license_spdx"] == "MIT"
    assert pp["creator_comment_gate_status"] == "UNRESOLVED_BY_DESIGN_READ_ONLY_SWEEP"
    ablit = next(x for x in pp["evaluated_gguf_profiles"] if "Abliterated" in x["model_id"])
    assert ablit["gate_verdict"] == "BLOCKED_ABLITERATED_UNSAFE"
    assert all(x["gse_customer_surface_cleared"] is False for x in pp["evaluated_gguf_profiles"])

    assert p109["bk346_draft_capital_interaction_prior"]["bottom_tier_separated_below_naive"] is True


def test_phase110_rams_dime_robber_sumersports_rz_and_week12_playoff_leverage():
    robber_trap = bk347_rams_dime_and_protection_robber_counter_kernel(
        def_converts_blocked_rushers_to_robbers=True,
        off_keeps_rb_te_max_protect=True,
    )
    five_out_counter = bk347_rams_dime_and_protection_robber_counter_kernel(
        def_converts_blocked_rushers_to_robbers=False,
        off_keeps_rb_te_max_protect=False,
        ol_one_on_one_pass_block_win_rate=0.98,
        qb_hot_throw_cpoe_vs_blitz=0.08,
    )
    assert robber_trap["protection_counter_epa_delta"] < -0.09
    assert five_out_counter["protection_counter_epa_delta"] > 0.10
    assert robber_trap["la_monotonic_dime_climb_verified"] is True
    assert robber_trap["rest_of_nfl_monotonic_dime_drop_verified"] is True
    assert robber_trap["la_2026_nfl_db_snap_rank"] == 1

    p110 = run_phase110_pm_sweep_falsification_suite(force_rebuild=False)
    assert p110["games_covered"] == 7548
    assert p110["bitemporal_raw_truncation_2022_max_diff"] == 0.0
    assert p110["bk348_sumersports_clock_sticks_tackling"]["stroud_no1_and_nix_no32_replicated"] is True
    assert p110["bk350_wr_rz_share_vs_conversion"]["boston_vs_golden_conversion_separation_verified"] is True

    lev = p110["bk351_week12_playoff_leverage_and_kalshi"]
    assert lev["car_at_tb_and_gb_at_la_in_top_tier"] is True
    assert lev["track1_contamination_from_kalshi"] == 0.0
    assert lev["week12_leverage_board"][0]["game_id"] == "2026_12_GB_LA"
    assert lev["week12_leverage_board"][1]["game_id"] == "2026_12_CAR_TB"


def test_phase111_sovereign_v49_falsifier_gate_gbla_card_354_kernels_62_mcp_80_mem0(tmp_path: Path):
    sb = run_phase111_v49_master_retraining(force_retrain=False)
    assert sb["engine_version"] == "GSE_SOVEREIGN_MASTER_ENGINE_V49"
    assert sb["corpus_running_total"] == 14438
    assert sb["track1_bookmaker_contamination_pct"] == 0.0
    assert sb["bitemporal_raw_truncation_2022_max_diff"] == 0.0

    anti = sb["promotion_gate_anti_dec062_invariants"]
    assert anti["identity_fixed_point_not_eligible"] is True
    assert anti["oracle_promotes_leg1_eligible"] is True

    verdicts = {b["feature_bind"]: b for b in sb["bind_falsifier_verdicts"]}
    assert verdicts["net_sack_ledger_diff"]["verdict"] == "KILLED"
    assert verdicts["dime_6db_rate_diff"]["verdict"] == "PARKED"
    assert verdicts["schedule_rest_days_diff"]["verdict"] == "SHADOW"
    assert verdicts["schedule_rest_days_diff"]["challenger_oos_brier"] < sb["oos_brier_progression"]["v48_brier"]
    assert sb["oos_brier_progression"]["v49_beats_or_ties_v48"] is True
    assert sb["credal_17pillar_and_conformal_audit"]["credal_pillars_k"] == 17
    assert sb["credal_17pillar_and_conformal_audit"]["credal_containment_rate"] == 1.0

    tape = bk353_generate_tale_of_the_tape_matchup_card("GB", "LA")
    assert tape["away_rush_epa_nfl_rank"] == 32
    assert tape["home_def_rush_epa_nfl_rank"] == 2
    assert tape["home_backfield_efficiency_flip_alert"] is True

    mat = json.loads((REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json").read_text(encoding="utf-8"))
    assert mat["total_equations"] >= 10208
    chk = hashlib.sha256(
        json.dumps({k: v for k, v in mat.items() if k != "matrix_sha256"}, sort_keys=True, ensure_ascii=True).encode("utf-8")
    ).hexdigest()
    assert mat["matrix_sha256"] == chk

    eng = GSESovereignMasterEngine()
    snap = eng.system_readiness_snapshot()
    assert snap["engine"].startswith("GSE_SOVEREIGN_MASTER_ENGINE_V")
    assert snap["verified_kernels_count"] >= 354
    assert snap["mem0_lessons_count"] >= 80
    assert snap["thousand_equation_matrix_count"] >= 10208
    assert len(snap["proof_artifacts_present"]) >= 80
    assert snap["all_core_proofs_present"] is True

    surf9 = eng.evaluate_v49_motif14438_memo_and_tale_of_tape("GB", "LA")
    assert surf9["tale_of_the_tape_card"]["home_backfield_efficiency_flip_alert"] is True

    mem = EpisodicBettingMemory()
    crit = mem.critique_prop_candidate(
        {"side": "OVER", "max_protect_into_sim_robber_defense": True, "rb_committee_last5_ypc_flip_against": True}
    )
    assert any("MEM-78" in w for w in crit["memory_warnings"])
    assert any("MEM-79" in w for w in crit["memory_warnings"])

    srv = GSEIntelligenceMCPServer()
    names = {t["name"] for t in srv.list_tools()}
    assert len(names) >= 62
    for tname, targs in (
        ("evaluate_motif_14438_pm_falsifier_and_memo_memory", {"device_ram_gb": 8.0}),
        ("generate_tale_of_the_tape_matchup_card", {"away_team": "GB", "home_team": "LA"}),
    ):
        assert tname in names
        resp = srv.call_tool(tname, targs)
        assert resp["isError"] is False
        assert json.loads(resp["content"][0]["text"])["ok"] is True

    st_out = tmp_path / "v49_status.json"
    sb_out = tmp_path / "v49_sb.json"
    cli = REPO_ROOT / ".agents" / "skills" / "gse-continuous-omni-intelligence-trainer" / "scripts" / "omni_trainer_cli.py"
    subprocess.run([sys.executable, str(cli), "--action", "status", "--output", str(st_out)], check=True)
    subprocess.run([sys.executable, str(cli), "--action", "v49-master-scoreboard", "--output", str(sb_out)], check=True)
    assert json.loads(st_out.read_text(encoding="utf-8"))["mcp_tool_count"] >= 62
    assert json.loads(sb_out.read_text(encoding="utf-8"))["engine_version"] == "GSE_SOVEREIGN_MASTER_ENGINE_V49"
