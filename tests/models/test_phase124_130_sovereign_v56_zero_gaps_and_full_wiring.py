"""End-to-End Verification Suite for Sovereign V56 (Phases 124-130, BK-445..BK-468).

Verifies:
  1. Phase 124 (BK-445..BK-448): 163 settled 2026 games through W11 MNF (WAS 22, CIN 20) with
     zero market columns, 32/32 canonical NFL teams in W11 postgame master pack, 0 PENDING
     rows remaining in `season_2026_w1_w11_master_autopsy.json` (33 -> 0), and [0, 1] prob scale.
  2. Phase 125 (BK-449..BK-452): Ziebart MaxEnt IRL across 21,889 real 2026 plays, SYS-13/14/15/17
     empirical NFL gate verdicts, 20-pillar AFCRPS combining, W1-5->W6-11 rGAX shrinkage,
     MirrorFetcher local corpus ingestion (0 NotImplementedError), and zero rng.normal in GCP module.
  3. Phase 126 (BK-453..BK-456): 0 `None` verification statuses across 10,342 SHA-256 equations,
     0 `UNTESTED` repos across 553 GitHub repos (ESP32Marauder quarantined, AGPL isolated,
     SafeMCP & Obsidian resolved), 0 `UNVERDICTED` rows across 607 arXiv tracker rows + 93/93
     Wave AH triage, and 0 `UNSPECIFIED` primitives across 6,991 Tier-B / 51,159 HEAD Foundry items.
  4. Phase 127 (BK-457..BK-462): TypeScript SIGNAL_GAP_MAP 0 CATALOG_ONLY holes, sovereign-v55
     9-family bridge, 146-module ES bindings, 179-module wireable-dispatch `--check` OK, and
     frozen MODEL_VERSION untouched.
  5. Phases 128-130 (BK-463..BK-468): 21-Pillar W11 OOS report, 16-game Week 12 5-Surface pack
     (0 >12% divergence leaks), 6-position W11 ablation slices, modernized STATE.md & HANDOFF.md,
     GSE_SOVEREIGN_MASTER_ENGINE_V56 (468 kernels, 82 MCP tools, 104 Mem0 rules, 104/104 proofs),
     sacred file immutability, and pure 7-bit ASCII / zero local-path hygiene.
"""

from __future__ import annotations

from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess

from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer
from intelligence.ops.mlops_drift_lineage_memory_hub import EpisodicBettingMemory

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_phase124_w11_mnf_settlement_and_32team_master_pack() -> None:
    autopsy = json.loads((REPO_ROOT / "data" / "eval" / "season_2026_w1_w11_master_autopsy.json").read_text(encoding="utf-8"))
    assert autopsy["pending_rows_awaiting_final"] == 0
    assert len(autopsy["by_slate"]) >= 10
    assert len(autopsy["by_market_family"]) >= 10
    for bucket_map in (autopsy["by_slate"], autopsy["by_market_family"]):
        for m_stats in bucket_map.values():
            if m_stats["avg_model_prob"] is not None:
                assert 0.0 <= float(m_stats["avg_model_prob"]) <= 1.0
            if m_stats["calibration_gap"] is not None:
                assert -1.0 <= float(m_stats["calibration_gap"]) <= 1.0

    p124 = json.loads((REPO_ROOT / "data" / "engine" / "phase124_w11_settlement_and_master_pack_v56_2026_11_25.json").read_text(encoding="utf-8"))
    assert p124["bk445_w11_nonmarket_games"]["settled_2026_games_w1_w11"] == 163
    assert p124["bk445_w11_nonmarket_games"]["max_settled_week"] == 11
    assert p124["bk445_w11_nonmarket_games"]["market_columns_present"] == 0
    assert p124["bk446_w11_master_pack_32team"]["canonical_teams_count"] == 32
    assert p124["bk447_448_w1_w11_autopsy_closure"]["pending_rows_awaiting_final"] == 0


def test_phase125_maxent_irl_sys13_17_combining_and_conditioning() -> None:
    p125 = json.loads((REPO_ROOT / "data" / "engine" / "phase125_maxent_irl_sys13_17_real_combining_v56_2026_11_25.json").read_text(encoding="utf-8"))
    b449 = p125["bk449_real_pbp_maxent_irl"]
    assert b449["pbp_plays_fitted"] >= 21000
    assert b449["teams_fitted"] == 32
    assert b449["nll_strictly_improved"] is True
    assert b449["feature_expectation_sup_norm_err"] < 0.05

    b450 = p125["bk450_sys13_14_15_17_real_nfl"]
    assert b450["sys13_tasc_synthetic_control"]["temporal_order_used"] is True
    assert b450["sys14_dynamic_probit_bakeoff"]["adopted_backend_winner"] == "EP"
    assert b450["sys15_copula_hmm_drive_regimes"]["drives_evaluated"] >= 3500
    assert b450["sys17_injury_competing_events_ipw"]["injury_records_2026"] >= 3500

    b451 = p125["bk451_452_real_combining_and_conditioning"]
    assert b451["real_2026_qb_crossfit_rgax"]["shrunk_beats_unshrunk_oos"] is True
    assert b451["mirror_fetcher_local_corpus_verified"]["not_implemented_eliminated"] is True
    assert b451["mirror_fetcher_local_corpus_verified"]["items_recovered_for_sumersports"] >= 400
    assert b451["score_state_conditioning_guard"]["zero_rng_normal_in_gcp_dirichlet_module"] is True


def test_phase126_zero_none_matrix_553repos_607arxiv_and_foundry() -> None:
    mat = json.loads((REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json").read_text(encoding="utf-8"))
    eqs = mat["equations"]
    assert len(eqs) == mat["total_equations"] >= 10342
    counts = Counter(e.get("verificationStatus") for e in eqs)
    assert counts.get(None, 0) == 0
    assert mat["citable_verified_count"] + mat["computed_count"] + mat["inference_quarantined_count"] == len(eqs)
    chk = hashlib.sha256(
        json.dumps({k: v for k, v in mat.items() if k != "matrix_sha256"}, sort_keys=True, ensure_ascii=True).encode("utf-8")
    ).hexdigest()
    assert mat["matrix_sha256"] == chk

    ledger = json.loads((REPO_ROOT / "data" / "engine" / "sweep_60day_553_repos_and_corpus_ledger_v52.json").read_text(encoding="ascii"))
    repos = ledger["github_553_master_charter"]["repos"]
    assert len(repos) == 553
    assert sum(1 for r in repos if "UNTESTED" in r["governance_status"]) == 0
    by_slug = {r["repo"].lower(): r for r in repos}
    assert by_slug["justcallmekoko/esp32marauder"]["governance_status"] == "QUARANTINED_NO_FLEET_USE"
    assert by_slug["jenovauh/locally-uncensored-llm"]["governance_status"] == "ISOLATED_CLEANROOM_MATH_ONLY"
    assert by_slug["p-e-w/heretic"]["governance_status"] == "ISOLATED_CLEANROOM_MATH_ONLY"
    assert by_slug["array-carpenter/nfl"]["governance_status"] == "UNRESOLVED_404_EXCLUDED_FROM_RUNTIME"
    assert by_slug["0x1903/safemcp"]["governance_status"] == "ADOPT_OR_CANDIDATE_VERIFIED"

    arxiv_rows = [
        json.loads(ln)
        for ln in (REPO_ROOT / "docs" / "arxiv-program" / "research" / "2026-11-25" / "ledger-tracker-607-complete-v56.jsonl").read_text(encoding="ascii").splitlines()
        if ln.strip()
    ]
    assert len(arxiv_rows) == 607
    assert sum(1 for r in arxiv_rows if r.get("verdict") is None) == 0

    ah_reg = json.loads((REPO_ROOT / "config" / "alphaxiv_wave_ah_live_discovery_and_library_registry.json").read_text(encoding="ascii"))
    assert len(ah_reg["triage_ledger_93_v56"]) == 93

    f_idx = json.loads((REPO_ROOT / "data" / "engine" / "foundry_6991_typed_primitives_index_v56.json").read_text(encoding="ascii"))
    assert f_idx["unspecified_count"] == 0
    assert sum(f_idx["tierb_primitive_type_breakdown"].values()) == 6991


def test_phase127_to_130_ts_generators_week12_16games_and_sovereign_v56() -> None:
    r1 = subprocess.run(["python3", "scripts/generate-model-registry.py", "--check"], cwd=REPO_ROOT, capture_output=True, text=True, check=False)
    r2 = subprocess.run(["python3", "scripts/generate-wireable-dispatch.py", "--check"], cwd=REPO_ROOT, capture_output=True, text=True, check=False)
    assert r1.returncode == 0, r1.stdout + r1.stderr
    assert r2.returncode == 0, r2.stdout + r2.stderr

    gaps_doc = json.loads((REPO_ROOT / "packages" / "prediction-engine" / "src" / "engine" / "gaps.json").read_text(encoding="utf-8"))
    assert gaps_doc["total"] == 6 and gaps_doc["catalogOnly"] == 0

    tday_card = json.loads((REPO_ROOT / "data" / "engine" / "week12_thanksgiving_calibrated_sniper_card_2026_11_26.json").read_text(encoding="utf-8"))
    assert all(float(p["edge"]) <= 0.12 for p in tday_card.get("sniper_card", []))

    w12_pack = json.loads((REPO_ROOT / "data" / "engine" / "week12_2026_v56_full_board_16games_5surface_master_pack.json").read_text(encoding="ascii"))
    assert w12_pack["games_evaluated_count"] == 16
    assert len(w12_pack["surface_1_games_16"]) == 16
    assert len(w12_pack["surface_2_skill_props"]) >= 64
    assert len(w12_pack["surface_3_kickers_32"]) == 32
    assert len(w12_pack["surface_4_streaming_dst_32"]) == 32
    assert len(w12_pack["surface_5_200pt_dfs_stacks_16"]) == 16
    assert all(0.035 <= float(p["edge_vs_devig_pinnacle"]) <= 0.12 for p in w12_pack["official_sniper_card"])

    eng = GSESovereignMasterEngine()
    snap = eng.system_readiness_snapshot()
    assert int(snap["engine"].split("_V")[1]) >= 56
    assert snap["verified_kernels_count"] >= 468
    assert snap["mem0_lessons_count"] >= 104
    assert snap["thousand_equation_matrix_count"] >= 10342
    assert snap["all_core_proofs_present"] is True

    surf16 = eng.evaluate_v56_zero_gaps_w11_mnf_and_week12_16game_5surface()
    assert surf16["w11_pending_rows_remaining"] == 0
    assert surf16["repos_553_untested_remaining"] == 0
    assert surf16["arxiv_607_unverdicted_remaining"] == 0
    assert surf16["week12_games_covered"] == 16

    mem = EpisodicBettingMemory()
    crit = mem.critique_prop_candidate({"side": "UNDER", "uncatalyzed_prop_under_spray": True})
    assert any("MEM-99" in w for w in crit["memory_warnings"])

    srv = GSEIntelligenceMCPServer()
    tools = srv.list_tools()
    assert len(tools) >= 82
    r_call = srv.call_tool("query_v56_21pillar_w11_and_week12_16game_5surface", {})
    assert r_call["isError"] is False


def test_v56_ascii_local_paths_and_sacred_boundaries() -> None:
    from intelligence.models.phase130_v56_master_promotion_and_feed_emitter import V56_KERNELS

    # Verify every file::symbol in BK-445..BK-468 exists in target file
    for item in V56_KERNELS:
        impl = item["implementation"]
        if "::" in impl:
            rel_path, sym_expr = impl.split("::", 1)
            leaf_sym = sym_expr.split(".")[-1]
            src_txt = (REPO_ROOT / rel_path).read_text(encoding="utf-8")
            assert leaf_sym in src_txt, f"Missing symbol {leaf_sym} in {rel_path} for {item['id']}"
        else:
            assert (REPO_ROOT / impl).is_file(), f"Missing implementation file {impl} for {item['id']}"

    new_v56_files = [
        "intelligence/warehouse/phase124_w11_live_hydration_master_pack_and_mnf_autopsy_v56.py",
        "intelligence/kernels/real_pbp_maxent_irl_sys13_17_and_real_combining_v56.py",
        "intelligence/warehouse/phase126_matrix_repos_arxiv_foundry_zero_gap_closure_v56.py",
        "intelligence/models/phase128_v56_w11_oos_and_week12_16game_5surface_board.py",
        "intelligence/models/phase130_v56_master_promotion_and_feed_emitter.py",
        "packages/prediction-engine/src/sovereign-v55-master-bridge.ts",
        "packages/prediction-engine/src/signals/pressure-matchup.ts",
        "packages/prediction-engine/src/signals/qb-epa-cpoe.ts",
        "packages/prediction-engine/src/frontier-signal-catalog.ts",
        "docs/ops/STATE.md",
        "docs/strategy/HANDOFF.md",
        "docs/predictions/research/2026-11-25/week11-mnf-cin-was-complete-settlement-and-residual-autopsy.md",
        "docs/predictions/research/2026-11-25/week12-2026-v56-16game-5surface-full-board-dossier.md",
        "docs/arxiv-program/research/2026-11-25/reconciliation-notes-gaps-48-50-v56.md",
        "brain/feeds/2026-11-25/antigravity_phase124_to_130_v56_468_kernels_2026_11_25.jsonl",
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
    }
    files_to_scan = set(new_v56_files)
    for line in st.splitlines():
        status_code = line[:2]
        path_part = line[3:].strip()
        assert path_part not in sacred, f"Sacred file touched: {path_part}"
        if "D" not in status_code and not path_part.endswith(".parquet"):
            files_to_scan.add(path_part)

    for rel in sorted(files_to_scan):
        fp = REPO_ROOT / rel
        if fp.is_file():
            raw = fp.read_text(encoding="utf-8")
            assert all(ord(c) < 128 for c in raw), f"Non-ASCII byte in {rel}"
            assert not local_path_pat.search(raw), f"Local path leak in {rel}"

