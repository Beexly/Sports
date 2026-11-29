from __future__ import annotations

import copy
import importlib.util
import io
import json
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]


def _load_dossier_guard():
    guard_path = REPO_ROOT / "scripts" / "guardrails" / "connected-workflow-dossier-guard.py"
    spec = importlib.util.spec_from_file_location("connected_workflow_dossier_guard", guard_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _build_synthetic_dossier(
    master_sha: str,
    ranked_comparisons: list[dict[str, Any]],
    *,
    ranked_parlays: list[dict[str, Any]] | None = None,
    questionable_players: list[dict[str, Any]] | None = None,
    decoy_audit: dict[str, Any] | None = None,
    top_15_plays: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    from scripts.ops.gse_v50_5gate_continuous_verifier import CANONICAL_9_STAGE_DAG

    # Deterministic dummy receipt that satisfies verify_execution_receipt
    exec_receipt = {
        "schema": "gse_sovereign_execution_receipt_v1",
        "gates_1_to_5_pass": True,
        "dag_stages_count": len(CANONICAL_9_STAGE_DAG),
        "kernels_invoked_count": 560,
        "zero_bookmaker_pre_stage5_verified": True,
        "execution_receipt_sha256": "b" * 64,
    }
    s0_h = "1" * 64
    s1a_h = "2" * 64
    s1b_h = "3" * 64
    s2_h = "4" * 64
    s34_h = "5" * 64
    s5_h = "6" * 64

    return {
        "schema": "gse_connected_workflow_dossier_v2",
        "season": 2026,
        "week": 12,
        "matchup": "CHI @ DET",
        "kickoff_utc": "2026-11-26T17:30:00Z",
        "master_bundle_sha256": master_sha,
        "execution_receipt": exec_receipt,
        "stage0_roster_and_board_allowlist": {
            "season": 2026,
            "week": 12,
            "confirmed_qb1": {"CHI": "Caleb Williams", "DET": "Jared Goff"},
            "excluded_players_union": [],
            "questionable_players": questionable_players or [],
            "stage0_receipt_sha256": s0_h,
        },
        "stage1a_coaching_mind_and_schemes": {
            "parent_stage0_receipt_sha256": s0_h,
            "coaching_modules_imported_and_verified": 40,
            "python_31_intelligence_subpackages_and_31_datasets": {
                "intelligence_31_subpackages": {"subpackages_connected_count": 31}
            },
            "stage1a_receipt_sha256": s1a_h,
        },
        "stage1b_5367_equations_pre_sim_review": {
            "parent_stage1a_receipt_sha256": s1a_h,
            "master_situational_reasoning_aggregator": {"streams_executed_count": 22},
            "x_situational_80_rules": {"evaluated_count": 80},
            "stage1b_receipt_sha256": s1b_h,
        },
        "stage2_jev_spine_and_10k_simulation": {
            "parent_stage1b_receipt_sha256": s1b_h,
            "stage2_receipt_sha256": s2_h,
        },
        "stage3_4_conserved_post_sim_projections": {
            "parent_stage2_receipt_sha256": s2_h,
            "derivatives_and_exotics_360": {"quarters": True},
            "injury_decoy_audit": decoy_audit or {},
            "stage3_4_receipt_sha256": s34_h,
        },
        "stage5_360_conjunction_gate": {
            "parent_stage3_4_receipt_sha256": s34_h,
            "stage5_receipt_sha256": s5_h,
            "top_15_antigrift_enforced": True,
            "dual_panel_ledger_summary": {
                "panel_a": "15,947 replay",
                "panel_b_official_new_engine_ledger": {"record": "16-5"},
            },
            "game_line_evaluations": [
                {"market": "Spread", "decision": "PASS", "publishAllowed": False, "confidence_score": "54/100"}
            ],
            "core_prop_evaluations": [],
            "top_15_ranked_prop_plays": top_15_plays if top_15_plays is not None else [],
            "coach_first_books_last_and_anchor_parlays": {
                "ranked_prop_comparisons": ranked_comparisons,
                "ranked_two_leg_anchor_parlays": ranked_parlays or [],
            },
        },
    }


def test_pillar1_deterministic_card_compiler_rejects_gb_lar_bypasses_and_enforces_caps(tmp_path: Path):
    from scripts.ops.compile_official_confidence_card import compile_official_card_from_dossier

    gb_lar_dossier = REPO_ROOT / "data" / "engine" / "connected_workflow_dossier_gb_lar_week12.json"
    compiled_gb_lar = compile_official_card_from_dossier(gb_lar_dossier, dry_run=True)

    singles = compiled_gb_lar["official_tracked_single_confidence_picks"]
    assert compiled_gb_lar["schema"] == "gse_official_tracked_confidence_card_v2"
    assert compiled_gb_lar["compiled_by"] == "scripts/ops/compile_official_confidence_card.py"
    assert len(compiled_gb_lar["compiler_card_sha256"]) == 64
    assert all(p["antigrift_passed"] is True and p["sniper_stage5_eligible"] is True for p in singles)
    # 9 of 10 manual picks failed antigrift/stage5; only qualifying Savion Williams survives
    rejected_names = {p["athlete"] for p in singles}
    assert "Kaleb Johnson" not in rejected_names
    assert "Jared Verse" not in rejected_names
    assert "Savion Williams" in rejected_names
    # Banned PLAYER_VOLUME_OVER anchors must be empty
    assert compiled_gb_lar["official_tracked_giveaway_x_high_conf_parlays"] == []

    # Synthetic dossier stress-test: 1.50u cluster cap, QB micro-UNDER ban, Questionable decoy veto, GAME_ENV parlay keep
    master_sha = "c" * 64
    ranked = [
        {"athlete": "Amon-Ra St. Brown", "team": "DET", "position": "WR", "market": "Total Receiving Yards (incl. overtime)", "stat_key": "rec_yds", "book_line": 74.5, "lean": "OVER", "american_odds": -110, "win_prob": 0.61, "devig_market_prob": 0.50, "edge_vs_devig": 0.11, "antigrift_passed": True, "sniper_stage5_eligible": True},
        {"athlete": "Jahmyr Gibbs", "team": "DET", "position": "RB", "market": "Total Rushing Yards (incl. overtime)", "stat_key": "rush_yds", "book_line": 68.5, "lean": "OVER", "american_odds": -115, "win_prob": 0.60, "devig_market_prob": 0.50, "edge_vs_devig": 0.10, "antigrift_passed": True, "sniper_stage5_eligible": True},
        {"athlete": "Sam LaPorta", "team": "DET", "position": "TE", "market": "Total Receiving Yards (incl. overtime)", "stat_key": "rec_yds", "book_line": 44.5, "lean": "OVER", "american_odds": -110, "win_prob": 0.59, "devig_market_prob": 0.50, "edge_vs_devig": 0.09, "antigrift_passed": True, "sniper_stage5_eligible": True},
        {"athlete": "Jared Goff", "team": "DET", "position": "QB", "market": "Total Rushing Yards (incl. overtime)", "stat_key": "rush_yds", "book_line": 5.5, "lean": "UNDER", "american_odds": -115, "win_prob": 0.60, "devig_market_prob": 0.50, "edge_vs_devig": 0.10, "antigrift_passed": True, "sniper_stage5_eligible": True},
        {"athlete": "Jameson Williams", "team": "DET", "position": "WR", "market": "Total Receiving Yards (incl. overtime)", "stat_key": "rec_yds", "book_line": 48.5, "lean": "OVER", "american_odds": -110, "win_prob": 0.62, "devig_market_prob": 0.50, "edge_vs_devig": 0.12, "antigrift_passed": True, "sniper_stage5_eligible": True},
    ]
    parlays = [
        {
            "anchor_leg": {"label": "Jared Goff 225+ Pass Yds", "kind": "player_milestone_over", "anchor_category": "PLAYER_VOLUME_OVER"},
            "edge_leg": {"athlete": "Amon-Ra St. Brown", "market": "Total Receiving Yards (incl. overtime)"},
        },
        {
            "anchor_leg": {"label": "DET -2.5 Alt Spread", "kind": "alt_home_spread", "anchor_category": "GAME_ENV"},
            "edge_leg": {"athlete": "Amon-Ra St. Brown", "market": "Total Receiving Yards (incl. overtime)"},
        },
    ]
    syn_dossier = _build_synthetic_dossier(
        master_sha,
        ranked,
        ranked_parlays=parlays,
        questionable_players=[{"name": "Jameson Williams", "team": "DET", "position": "WR"}],
        decoy_audit={"Jameson Williams": {"questionable": True, "is_decoy_trap": True, "block_over_bets": True}},
    )
    d_path = tmp_path / "connected_workflow_dossier_chi_det_week12.json"
    c_path = tmp_path / "week12_chi_det_official_confidence_card_2026_11_26.json"
    d_path.write_text(json.dumps(syn_dossier), encoding="utf-8")

    compiled = compile_official_card_from_dossier(d_path, out_card_path=c_path)
    out_singles = compiled["official_tracked_single_confidence_picks"]
    assert all(s["athlete"] != "Jared Goff" for s in out_singles)  # QB rush UNDER <= 6.5 banned
    assert all(s["athlete"] != "Jameson Williams" for s in out_singles)  # Questionable decoy OVER vetoed
    det_over_u = sum(s["recommended_units"] for s in out_singles if s["team"] == "DET" and s["lean"] == "OVER")
    assert det_over_u <= 1.50 + 1e-6
    assert len(compiled["official_tracked_giveaway_x_high_conf_parlays"]) == 1
    assert compiled["official_tracked_giveaway_x_high_conf_parlays"][0]["anchor_category"] == "GAME_ENV"


def test_pillar2_guardrail_crosschecks_dossier_sha_cluster_cap_and_rejects_tampering(tmp_path: Path):
    from scripts.ops.compile_official_confidence_card import (
        compile_official_card_from_dossier,
        compute_compiler_card_sha256,
    )

    guard = _load_dossier_guard()
    # Immutable settled 11/25 card must remain valid
    legacy_card = REPO_ROOT / "data" / "engine" / "week12_gb_lar_official_confidence_card_2026_11_25.json"
    guard.verify_official_confidence_cards([legacy_card])

    master_sha = "d" * 64
    ranked = [
        {"athlete": "Amon-Ra St. Brown", "team": "DET", "position": "WR", "market": "Total Receiving Yards (incl. overtime)", "stat_key": "rec_yds", "book_line": 74.5, "lean": "OVER", "american_odds": -110, "win_prob": 0.60, "devig_market_prob": 0.50, "edge_vs_devig": 0.10, "antigrift_passed": True, "sniper_stage5_eligible": True},
        {"athlete": "DJ Moore", "team": "CHI", "position": "WR", "market": "Total Receiving Yards (incl. overtime)", "stat_key": "rec_yds", "book_line": 55.5, "lean": "OVER", "american_odds": -110, "win_prob": 0.59, "devig_market_prob": 0.50, "edge_vs_devig": 0.09, "antigrift_passed": True, "sniper_stage5_eligible": True},
    ]
    d_path = tmp_path / "connected_workflow_dossier_chi_det_week12.json"
    c_path = tmp_path / "week12_chi_det_official_confidence_card_2026_11_26.json"
    d_path.write_text(json.dumps(_build_synthetic_dossier(master_sha, ranked)), encoding="utf-8")
    valid_card = compile_official_card_from_dossier(d_path, out_card_path=c_path)
    guard.verify_official_confidence_cards([c_path])

    # Vector A: Tampered compiler_card_sha256
    tamper_sha = copy.deepcopy(valid_card)
    tamper_sha["compiler_card_sha256"] = "e" * 64
    bad_a = tmp_path / "bad_sha.json"
    bad_a.write_text(json.dumps(tamper_sha), encoding="utf-8")
    with pytest.raises(RuntimeError, match="compiler_card_sha256"):
        guard.verify_official_confidence_cards([bad_a])

    # Vector B: Injecting antigrift_passed=False pick (recomputed sha256 still must fail dossier check)
    inject_bad_pick = copy.deepcopy(valid_card)
    inject_bad_pick["official_tracked_single_confidence_picks"].append({
        "pick_id": "SNEAK_1", "athlete": "Sneaky RB", "team": "CHI", "position": "RB",
        "market": "Total Rushing Yards (incl. overtime)", "stat_key": "rush_yds",
        "lean": "OVER", "line": 40.5, "confidence": "64/100", "recommended_units": 0.50,
    })
    inject_bad_pick["compiler_card_sha256"] = compute_compiler_card_sha256(inject_bad_pick)
    bad_b = tmp_path / "bad_pick.json"
    bad_b.write_text(json.dumps(inject_bad_pick), encoding="utf-8")
    with pytest.raises(RuntimeError, match="antigrift_passed"):
        guard.verify_official_confidence_cards([bad_b])

    # Vector C: Correlated offensive-volume OVER cluster > 1.50u
    over_cap = copy.deepcopy(valid_card)
    over_cap["official_tracked_single_confidence_picks"][0]["recommended_units"] = 1.75
    over_cap["compiler_card_sha256"] = compute_compiler_card_sha256(over_cap)
    bad_c = tmp_path / "bad_cap.json"
    bad_c.write_text(json.dumps(over_cap), encoding="utf-8")
    with pytest.raises(RuntimeError, match="1.50u"):
        guard.verify_official_confidence_cards([bad_c])

    # Vector D: PLAYER_VOLUME_OVER parlay anchor
    bad_anc = copy.deepcopy(valid_card)
    bad_anc["official_tracked_giveaway_x_high_conf_parlays"] = [{
        "anchor_leg": {"label": "Jared Goff 225+ Pass Yds", "kind": "player_milestone_over", "anchor_category": "PLAYER_VOLUME_OVER"},
        "edge_leg": {"athlete": "Amon-Ra St. Brown", "market": "Total Receiving Yards (incl. overtime)"},
    }]
    bad_anc["compiler_card_sha256"] = compute_compiler_card_sha256(bad_anc)
    bad_d = tmp_path / "bad_anchor.json"
    bad_d.write_text(json.dumps(bad_anc), encoding="utf-8")
    with pytest.raises(RuntimeError, match="PLAYER_VOLUME_OVER"):
        guard.verify_official_confidence_cards([bad_d])


def test_pillar3_stage0_live_espn_inactives_catch_defensive_mlb_and_never_restores_out(monkeypatch, tmp_path: Path):
    from scripts.ops import build_live_stage0_truth as s0_mod

    fake_summary = {
        "injuries": [
            {
                "team": {"abbreviation": "IND"},
                "injuries": [
                    {
                        "athlete": {"displayName": "Zaire Franklin", "position": {"abbreviation": "MLB"}},
                        "status": "Out",
                        "shortComment": "Ankle - inactive",
                    }
                ],
            },
            {
                "team": {"abbreviation": "DET"},
                "injuries": [
                    {
                        "athlete": {"displayName": "Amon-Ra St. Brown", "position": {"abbreviation": "WR"}},
                        "status": "Questionable",
                        "shortComment": "Knee - limited",
                    }
                ],
            },
        ]
    }

    class _FakeResp:
        def __init__(self, payload: dict[str, Any]):
            self._bytes = json.dumps(payload).encode("utf-8")

        def read(self) -> bytes:
            return self._bytes

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    monkeypatch.setattr(s0_mod.urllib.request, "urlopen", lambda req, timeout=4: _FakeResp(fake_summary))
    sb_file = tmp_path / "scoreboard.json"
    sb_file.write_text(json.dumps({"events": [{"id": "401772999", "date": "2026-11-26T17:30:00Z", "competitions": [{"competitors": [{"team": {"abbreviation": "CHI"}}, {"team": {"abbreviation": "DET"}}], "status": {"type": {"state": "pre", "name": "STATUS_SCHEDULED"}}}]}]}), encoding="utf-8")

    # Also test offline context snapshot fallback
    snap_p = tmp_path / "snapshot.json"
    snap_p.write_text(json.dumps({"injuries": [{"name": "Test Edge", "team": "CHI", "position": "LB", "status": "Out"}]}), encoding="utf-8")
    snap_res = s0_mod.fetch_espn_live_game_injuries([], offline=True, snapshot_path=snap_p)
    assert any(r["full_name"] == "Test Edge" and r["report_status"] == "Out" for r in snap_res)

    truth = s0_mod.build_live_stage0_truth(season=2026, week=12, scoreboard_file=sb_file, offline=False)
    excl_names = {p["name"] for p in truth["excluded_players"]}
    q_names = {p["name"] for p in truth["questionable_players"]}
    assert "Zaire Franklin" in excl_names
    assert "Amon-Ra St. Brown" in q_names
    assert truth["espn_live_inactives_count"] >= 1

    # Confirm guard_questionable_active_returners NEVER restores Zaire Franklin even with "0 snaps" reason
    cleaned, restored = s0_mod.guard_questionable_active_returners(
        [{"name": "Zaire Franklin", "team": "IND", "reason": "0 snaps in week 11"}],
        [{"full_name": "Zaire Franklin", "report_status": "Questionable"}, {"full_name": "Zaire Franklin", "report_status": "Out"}],
    )
    assert any(p["name"] == "Zaire Franklin" for p in cleaned)
    assert restored == []


def test_pillar4_sovereign_v61_ewma_mlb_out_run_shift_and_default_anchor_gate(monkeypatch):
    from intelligence.kernels.sovereign_v61_true_coach_first_zero_book_sim_engine import (
        _ewma_weighted_mean,
        compile_holistic_coach_psych_nutrition_and_sovereign_tensor,
        evaluate_books_last_and_anchor_parlays,
        simulate_pure_coach_first_matchup,
    )

    # Collapsing recent usage responds steeply under EWMA decay=0.65 vs naive season mean (50.0)
    ewma_drop = _ewma_weighted_mean([(1, 100.0), (2, 80.0), (3, 10.0), (4, 10.0)], decay=0.65)
    assert ewma_drop < 35.0

    t_base = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
        away_team="GB", home_team="LAR", week=12, excluded_players=[]
    )
    t_mlb_out = compile_holistic_coach_psych_nutrition_and_sovereign_tensor(
        away_team="GB",
        home_team="LAR",
        week=12,
        excluded_players=[{"name": "Edgerrin Cooper", "team": "GB", "position": "MLB", "status": "Out"}],
    )
    assert t_mlb_out["home"]["opp_dl_lb_out_cnt"] == t_base["home"]["opp_dl_lb_out_cnt"] + 1
    assert t_mlb_out["home"]["eff_pass_rate"] <= t_base["home"]["eff_pass_rate"]

    # Default parlay anchor gate rejects PLAYER_VOLUME_OVER unless env flag explicitly enabled
    monkeypatch.delenv("GSE_ALLOW_PLAYER_VOLUME_ANCHORS", raising=False)
    sim = simulate_pure_coach_first_matchup(t_base, n_sims=60, seed=42)
    alloc_stub = {"player_vectors": {}, "player_summaries": {}}
    pack = evaluate_books_last_and_anchor_parlays(
        sim,
        alloc_stub,
        book_anchor_candidates=[
            {"label": "Jordan Love 200+ Pass Yds", "kind": "player_milestone_over", "anchor_category": "PLAYER_VOLUME_OVER", "athlete": "Jordan Love", "stat_key": "pass_yds", "line": 200, "american_odds": -305},
        ],
    )
    assert pack["qualifying_coach_script_anchors"] == []
    assert pack["anchor_plus_edge_two_leg_parlays"] == []


def test_pillar5_top15_antigrift_guard_and_v65_bridge(tmp_path: Path):
    from scripts.ops.gse_connected_game_workflow import _collect_coach_safe_legacy_causal_and_kernel_priors

    guard = _load_dossier_guard()
    bad_dossier = _build_synthetic_dossier(
        "f" * 64,
        ranked_comparisons=[{
            "athlete": "Fake Bypass", "market": "Total Rushing Yards (incl. overtime)",
            "antigrift_passed": False, "sniper_stage5_eligible": False,
        }],
        top_15_plays=[{
            "athlete": "Fake Bypass", "market": "Total Rushing Yards (incl. overtime)",
            "decision": "PLAY", "publishAllowed": True,
        }],
    )
    bad_d_path = tmp_path / "connected_workflow_dossier_chi_det_week12.json"
    bad_d_path.write_text(json.dumps(bad_dossier), encoding="utf-8")
    with pytest.raises(RuntimeError, match="top_15_ranked_prop_plays bypasses Stage-5"):
        guard.verify_connected_workflow_json(bad_d_path)

    bridge = _collect_coach_safe_legacy_causal_and_kernel_priors(
        away="CHI", home="DET", week=12, env_cfg={"is_indoor": True}, turb_block={"away": {}, "home": {}}
    )
    assert 0.05 <= bridge["v65_oos_calibrated_home_win_prob"] <= 0.95


def test_pillar6_gameday_cadence_schedule_and_command_chain():
    from scripts.ops.run_gameday_cadence_pipeline import (
        build_gameday_cadence_schedule,
        run_fail_closed_matchup_cadence,
        run_fail_closed_window_cadence,
    )

    sched = build_gameday_cadence_schedule(season=2026, week=12)
    by_id = {w["window_id"]: w for w in sched["windows"]}
    assert by_id["W12_THANKSGIVING_EARLY"]["cadence_trigger_utc"] == "2026-11-26T16:35:00Z"
    assert by_id["W12_THANKSGIVING_LATE"]["cadence_trigger_utc"] == "2026-11-26T20:05:00Z"
    assert by_id["W12_THANKSGIVING_NIGHT"]["cadence_trigger_utc"] == "2026-11-26T23:55:00Z"
    assert by_id["W12_BLACK_FRIDAY"]["cadence_trigger_utc"] == "2026-11-27T18:35:00Z"
    assert by_id["W12_SUNDAY_LATE_A"]["cadence_trigger_utc"] == "2026-11-29T19:38:00Z"
    assert by_id["W12_SUNDAY_LATE_B"]["cadence_trigger_utc"] == "2026-11-29T19:58:00Z"
    assert {"away": "CHI", "home": "DET"} in by_id["W12_THANKSGIVING_EARLY"]["matchups"]

    dry = run_fail_closed_matchup_cadence("CHI", "DET", season=2026, week=12, dry_run=True)
    assert dry["status"] == "DRY_RUN_PLANNED"
    joined = [" ".join(s["command"]) for s in dry["steps"]]
    assert len(joined) == 5
    assert "build_live_stage0_truth.py" in joined[0]
    assert "gse_connected_game_workflow.py" in joined[1]
    assert "--season" not in joined[1]
    assert "--week 12" in joined[1] and "--coach-first" in joined[1]
    assert "compile_official_confidence_card.py" in joined[2]
    assert "connected-workflow-dossier-guard.py" in joined[3]
    assert "run_pregame_consistency_gate.py" in joined[4] and "--strict" in joined[4]

    win_dry = run_fail_closed_window_cadence("W12_SUNDAY_EARLY", season=2026, week=12, dry_run=True)
    assert win_dry["status"] == "DRY_RUN_PLANNED"
    assert win_dry["matchups_count"] == len(by_id["W12_SUNDAY_EARLY"]["matchups"])
    assert "run_pregame_consistency_gate.py" in " ".join((win_dry.get("window_gate_step") or {}).get("command") or [])
    if win_dry["matchups_count"] > 0:
        assert len(win_dry["steps"]) == 1 + 3 * win_dry["matchups_count"]
