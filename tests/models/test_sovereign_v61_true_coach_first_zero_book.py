"""
Tests for Sovereign V61 True Coach-First Zero-Bookmaker Engine, Stage 0..4 Market
Sequestration, Walk-Forward 2026 OOS Validation, Books-Last Stage 5, Empirical-World
Anchor (-310) + Edge (-110) Parlay Matrix, and Python/TypeScript < 1e-9 Parity.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess  # nosec B404
import tempfile
from datetime import date
from pathlib import Path

import numpy as np
import pytest

from intelligence.gse_unified_sovereign_engine import GSESovereignMasterEngine
from intelligence.kernels.sovereign_v61_true_coach_first_zero_book_sim_engine import (
    BookmakerContaminationError,
    allocate_pure_coach_first_players,
    assert_zero_bookmaker_contamination_pre_stage5,
    compile_holistic_coach_psych_nutrition_and_sovereign_tensor,
    evaluate_books_last_and_anchor_parlays,
    run_walkforward_2026_zero_book_oos_validation,
    simulate_pure_coach_first_matchup,
)
from intelligence.mcp.gse_intelligence_mcp_server import GSEIntelligenceMCPServer
from scripts.ops.gse_connected_game_workflow import execute_connected_game_workflow

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_v61_bookmaker_contamination_firewall_blocks_forbidden_keys() -> None:
    clean = {
        "away_team": "GB",
        "home_team": "LAR",
        "week": 12,
        "coach_proe": 0.042,
        "nested": [{"glycogen_tank": 1.035, "wind_mph": 0.0}],
    }
    seal = assert_zero_bookmaker_contamination_pre_stage5(clean)
    assert len(seal) == 64

    for bad_key in ("posted_home_spread", "vegas_total", "american_odds", "core_lines", "dk_line", "devig_prob"):
        with pytest.raises(BookmakerContaminationError):
            assert_zero_bookmaker_contamination_pre_stage5({"clean": 1, "sub": {bad_key: -3.0}})


def test_v61_exact_zero_bookmaker_projection_invariance_under_massive_line_perturbation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GSE_OPERATOR_APPROVED_SIM_WEEKS", "12")
    from scripts.ops.enforce_stage0_roster_and_board_allowlist import (
        load_stage0_game_roster_allowlist,
    )
    from scripts.ops.gse_connected_game_workflow import (
        run_stage2_jev_spine_and_10k_world_simulation,
        run_stage3_and_4_conserved_post_sim_projections,
        run_stage5_360_conjunction_gate,
    )

    orig_board_rel = "data/engine/week12_gb_lar_dk_full_board_2026_11_25.json"
    orig_board_path = REPO_ROOT / orig_board_rel
    board_data = json.loads(orig_board_path.read_text(encoding="utf-8"))
    cached_dossier = json.loads(
        (REPO_ROOT / "data/engine/connected_workflow_dossier_gb_lar_week12.json").read_text(encoding="utf-8")
    )
    s1a = cached_dossier["stage1a_coaching_mind_and_schemes"]
    s1b = cached_dossier["stage1b_5367_equations_pre_sim_review"]

    perturbed_rel = "data/engine/_tmp_test_v61_perturbed_gb_lar_board.json"
    perturbed_path = REPO_ROOT / perturbed_rel
    perturbed_board = json.loads(json.dumps(board_data))
    for prop in perturbed_board.get("props", []):
        if isinstance(prop.get("line"), (int, float)):
            prop["line"] = float(prop["line"]) + 45.0
        if isinstance(prop.get("open_line"), (int, float)):
            prop["open_line"] = float(prop["open_line"]) - 30.0

    perturbed_path.write_text(json.dumps(perturbed_board), encoding="utf-8")
    try:
        def _run_sequestered_stages(b_rel: str) -> tuple[dict, dict, dict]:
            s0 = load_stage0_game_roster_allowlist(
                away="GB", home="LAR", week=12, board_rel_path=b_rel, today=date(2026, 11, 29)
            )
            s0["pure_coach_first_mode"] = True
            saved = {}
            for anm, ainf in (s0.get("verified_board_athletes") or {}).items():
                saved[anm] = (dict(ainf.get("core_lines") or {}), dict(ainf.get("open_lines") or {}))
                ainf["core_lines"] = {}
                ainf["open_lines"] = {}
            s2, sim_a, sim_b = run_stage2_jev_spine_and_10k_world_simulation(s0, s1a, s1b, n_sims=1500, seed_offset=7)
            s34 = run_stage3_and_4_conserved_post_sim_projections(s0, s2, sim_a, sim_b, seed_offset=7)
            s0.pop("pure_coach_first_mode", None)
            for anm, (cl, ol) in saved.items():
                s0["verified_board_athletes"][anm]["core_lines"] = cl
                s0["verified_board_athletes"][anm]["open_lines"] = ol
            s5 = run_stage5_360_conjunction_gate(s0, s1a, s1b, s2, s34, sim_a, board_rel_path=b_rel, seed_offset=7)
            return s2, s34, s5

        s2_orig, s34_orig, s5_orig = _run_sequestered_stages(orig_board_rel)
        s2_pert, s34_pert, s5_pert = _run_sequestered_stages(perturbed_rel)
    finally:
        perturbed_path.unlink(missing_ok=True)

    # Stages 2, 3 & 4 MUST be 100.0000% invariant (exact 0.0 difference) to DraftKings prop lines!
    assert s2_orig["sovereign_v61_coach_first_summary"] == s2_pert["sovereign_v61_coach_first_summary"]

    ath_orig = s34_orig["athlete_post_sim_projections"]
    ath_pert = s34_pert["athlete_post_sim_projections"]
    for check_nm, sk in (
        ("Jordan Love", "pass_yds"),
        ("Matthew Stafford", "pass_yds"),
        ("Christian Watson", "rec_yds"),
        ("Matthew Golden", "rec_yds"),
        ("Kyren Williams", "rush_yds"),
        ("Blake Corum", "rush_yds"),
    ):
        if check_nm in ath_orig:
            assert ath_orig[check_nm]["projections"][sk] == ath_pert[check_nm]["projections"][sk]
            assert ath_orig[check_nm]["board_lines"] == {}

    # Stage 5 enters strictly LAST and DOES see the +45.0 shifted book lines!
    s5_orig_p = s5_orig["coach_first_books_last_and_anchor_parlays"]["ranked_prop_comparisons"]
    s5_pert_p = s5_pert["coach_first_books_last_and_anchor_parlays"]["ranked_prop_comparisons"]
    assert s5_orig_p != s5_pert_p


def test_v61_physical_conservation_trade_rebinding_and_week12_live_weather() -> None:
    kc_buf_tensor = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
        away_team="KC",
        home_team="BUF",
        week=12,
        away_qb1_name="Patrick Mahomes",
        home_qb1_name="Josh Allen",
        auto_hydrate_week12_weather=True,
    )
    assert kc_buf_tensor["is_indoor"] is False
    assert kc_buf_tensor["wind_mph"] > 16.0
    assert kc_buf_tensor["wave_ah_bk417_dynamic_kickoff_ep"]["net_next_possession_ep"] == pytest.approx(5.8339, abs=0.05)

    sim_kc = simulate_pure_coach_first_matchup(kc_buf_tensor, n_sims=2000, seed=42)
    vecs = sim_kc["vectors"]
    assert int(np.sum(vecs["away_pass_tds"] > vecs["away_pass_comp"])) == 0
    assert int(np.sum(vecs["home_pass_tds"] > vecs["home_pass_comp"])) == 0

    alloc_kc = allocate_pure_coach_first_players(kc_buf_tensor, sim_kc, seed=42)
    assert "Kenneth Walker III" in alloc_kc["player_summaries"]
    assert alloc_kc["player_summaries"]["Kenneth Walker III"]["team"] == "KC"

    sea_ari_tensor = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
        away_team="SEA",
        home_team="ARI",
        week=12,
        auto_hydrate_week12_weather=True,
    )
    sim_sea = simulate_pure_coach_first_matchup(sea_ari_tensor, n_sims=1000, seed=43)
    alloc_sea = allocate_pure_coach_first_players(sea_ari_tensor, sim_sea, seed=43)
    assert "Kenneth Walker III" not in alloc_sea["player_summaries"]

    gb_lar_tensor = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
        away_team="GB",
        home_team="LAR",
        week=12,
        away_rest_days=14.0,
        home_rest_days=7.0,
        away_qb1_name="Jordan Love",
        home_qb1_name="Matthew Stafford",
        auto_hydrate_week12_weather=True,
    )
    sim_gb = simulate_pure_coach_first_matchup(gb_lar_tensor, n_sims=2500, seed=20261125)
    alloc_gb = allocate_pure_coach_first_players(gb_lar_tensor, sim_gb, seed=20261125)
    jacobs_ry = alloc_gb["player_summaries"]["Josh Jacobs"]["projections"]["rush_yds"]["mean"]
    kaleb_ry = alloc_gb["player_summaries"]["Kaleb Johnson"]["projections"]["rush_yds"]["mean"]
    assert jacobs_ry > 38.0
    assert jacobs_ry > kaleb_ry * 1.25


def test_v61_walkforward_2026_zero_book_oos_beats_naive_baseline() -> None:
    oos = run_walkforward_2026_zero_book_oos_validation(
        start_week=5,
        end_week=11,
        n_sims_per_game=1500,
        seed=20261125,
    )
    assert oos["zero_bookmaker_verified"] is True
    assert oos["n_oos_games"] >= 90
    assert oos["v61_coach_first_brier"] < oos["naive_unconditioned_pbp_brier"]
    assert oos["brier_improvement_bps"] > 20.0
    assert oos["v61_margin_mae"] < oos["naive_margin_mae"]
    assert 0.01 < oos["margin_199bin_crps"] < 0.08
    assert 125.0 <= oos["sim_mean_scrimmage_plays"] <= 145.0


def test_v61_books_last_and_anchor_parlays_plus_ts_parity() -> None:
    board_data = json.loads((REPO_ROOT / "data/engine/week12_gb_lar_dk_full_board_2026_11_25.json").read_text(encoding="utf-8"))
    stage0_truth = json.loads((REPO_ROOT / "data/nflverse/stage0_truth_s2026_w12.json").read_text(encoding="utf-8"))
    tensor = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
        away_team="GB",
        home_team="LAR",
        week=12,
        away_rest_days=14.0,
        home_rest_days=7.0,
        is_primetime=True,
        away_qb1_name="Jordan Love",
        home_qb1_name="Matthew Stafford",
        excluded_players=stage0_truth.get("excluded_players", []),
        auto_hydrate_week12_weather=True,
    )
    sim = simulate_pure_coach_first_matchup(tensor, n_sims=5000, seed=20261125)
    alloc = allocate_pure_coach_first_players(
        tensor, sim, excluded_players=stage0_truth.get("excluded_players", []), seed=20261125
    )
    s5 = evaluate_books_last_and_anchor_parlays(
        sim,
        alloc,
        book_game_lines={"posted_home_spread": -3.0, "posted_total": 48.5},
        book_props=board_data.get("props", []),
        book_anchor_candidates=[
            {"label": "GB +8.5 Alt Spread", "kind": "alt_away_spread", "team": "GB", "line": -8.5, "american_odds": -310},
            {"label": "Alt Total Under 52.5", "kind": "alt_total_under", "line": 52.5, "american_odds": -295},
            {"label": "Jordan Love 225+ Pass Yds", "kind": "player_milestone_over", "team": "GB", "athlete": "Jordan Love", "stat_key": "pass_yds", "line": 225.0, "american_odds": -310},
        ],
    )
    assert s5["books_entered_strictly_last"] is True
    parlays = s5["anchor_plus_edge_two_leg_parlays"]
    assert len(parlays) >= 2
    top_p = parlays[0]
    assert top_p["operator_research_only"] is True
    assert -420 <= top_p["anchor_odds"] <= -195
    assert -145 <= top_p["edge_odds"] <= 125
    assert top_p["expected_roi_pct"] > 3.5
    assert top_p["joint_prob_low_90"] > top_p["parlay_breakeven_prob"]

    # Verify Python vs TypeScript < 1e-9 parity via npx tsx
    ts_mod_uri = (
        REPO_ROOT
        / "packages"
        / "prediction-engine"
        / "src"
        / "sovereign-v61-coach-first-zero-book.ts"
    ).as_uri()
    ts_script = f"""
import {{
  assertZeroBookmakerContaminationPreStage5,
  isNflRule432OobClockStopWindow,
  evaluateEmpiricalAnchorEdgeParlay,
}} from {json.dumps(ts_mod_uri)};

const seal = assertZeroBookmakerContaminationPreStage5({{ away: "GB", home: "LAR", week: 12 }});
const c1 = isNflRule432OobClockStopWindow(0, 115);
const c2 = isNflRule432OobClockStopWindow(0, 420);
const anc = Array.from({{ length: 1000 }}, (_, i) => i < 790);
const edg = Array.from({{ length: 1000 }}, (_, i) => i < 580);
const res = evaluateEmpiricalAnchorEdgeParlay({{
  anchorLabel: "GB +8.5",
  anchorAmericanOdds: -310,
  anchorHits: anc,
  edgeLabel: "Blake Corum UNDER 56.5",
  edgeAmericanOdds: -110,
  edgeHits: edg,
}});
console.log(JSON.stringify({{ seal, c1, c2, res }}));
"""
    tsx_bin = next(
        (
            str(Path(cand).resolve())
            for cand in (
                shutil.which("tsx"),
                shutil.which("tsx.cmd"),
                str(REPO_ROOT / "node_modules" / ".bin" / "tsx"),
                str(REPO_ROOT / "node_modules" / ".bin" / "tsx.cmd"),
                str(REPO_ROOT / "apps" / "web" / "node_modules" / ".bin" / "tsx"),
                str(REPO_ROOT / "apps" / "web" / "node_modules" / ".bin" / "tsx.cmd"),
                "/tmp/tsx-bin/node_modules/.bin/tsx",
            )
            if cand and Path(cand).is_file()
        ),
        None,
    )
    if tsx_bin is None:
        pytest.skip("tsx binary not installed in current test environment")

    tmp_dir = REPO_ROOT / ".tmp_ts_parity"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    tmp_ts: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", suffix=".ts", dir=str(tmp_dir), delete=False, encoding="utf-8"
        ) as tf:
            tf.write(ts_script)
            tmp_ts = Path(tf.name)
        proc = subprocess.run(  # nosec B603
            [tsx_bin, str(tmp_ts)],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=True,
        )
    finally:
        if tmp_ts is not None:
            tmp_ts.unlink(missing_ok=True)
        try:
            tmp_dir.rmdir()
        except OSError:
            pass
    ts_out = json.loads(proc.stdout.strip().splitlines()[-1])
    py_seal = assert_zero_bookmaker_contamination_pre_stage5({"away": "GB", "home": "LAR", "week": 12})
    assert ts_out["seal"] == py_seal
    assert ts_out["c1"] is True
    assert ts_out["c2"] is False
    # Exact joint prob = 580/1000 = 0.580; combined decimal = (1 + 100/310) * (1 + 100/110) = 2.524926686
    exp_dec = (1.0 + 100.0 / 310.0) * (1.0 + 100.0 / 110.0)
    exp_roi = (0.580 * exp_dec - 1.0) * 100.0
    assert abs(float(ts_out["res"]["combinedDecimalOdds"]) - exp_dec) < 1e-12
    assert abs(float(ts_out["res"]["expectedRoiPct"]) - exp_roi) < 1e-12


def test_v61_master_engine_and_mcp_preserve_v59_lockstep_and_expose_v61_surfaces() -> None:
    eng = GSESovereignMasterEngine()
    snap59 = eng.system_readiness_snapshot()
    assert snap59["engine"] == "GSE_SOVEREIGN_MASTER_ENGINE_V59"
    assert snap59["verified_kernels_count"] == 540
    assert snap59["mem0_lessons_count"] == 122
    assert snap59["thousand_equation_matrix_count"] == 10414
    assert len(snap59["proof_artifacts_present"]) == 122

    snap61 = eng.system_readiness_snapshot_v61()
    assert snap61["engine_v61"] == "GSE_SOVEREIGN_MASTER_ENGINE_V61"
    assert snap61["active_kernels_through_v61"] == 556
    assert snap61["surfaces_exposed_count"] == 21

    s21 = eng.evaluate_v61_true_coach_first_zero_book_and_anchor_parlays(n_sims=1200)
    assert s21["engine"] == "GSE_SOVEREIGN_MASTER_ENGINE_V61"
    assert s21["players_projected_count"] >= 20

    mcp = GSEIntelligenceMCPServer()
    assert len(mcp.list_tools()) == 94
    assert len(mcp.list_tools(include_v61_extensions=True)) == 97
    mcp_res = mcp.call_tool("simulate_v61_pure_coach_first_zero_book_matchup", {"away_team": "GB", "home_team": "LAR", "week": 12, "n_sims": 1000})
    assert mcp_res["isError"] is False
    parsed = json.loads(mcp_res["content"][0]["text"])
    assert parsed["ok"] is True
    assert parsed["engine"] == "GSE_SOVEREIGN_MASTER_ENGINE_V61"
