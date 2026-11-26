"""Regression tests locking every 2026-11-25 operational lesson into code."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

from intelligence.kernels.recent_snap_role_trap_firewall import audit_prop_candidate_traps
from scripts.ops.build_game_boards_360 import extract_live_period_and_team_markets
from scripts.ops.build_live_stage0_truth import (
    detect_book_pulled_stars,
    guard_questionable_active_returners,
)


def _load_dossier_guard_module():
    guard_path = Path(__file__).resolve().parents[1] / "scripts" / "guardrails" / "connected-workflow-dossier-guard.py"
    spec = importlib.util.spec_from_file_location("connected_workflow_dossier_guard", guard_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_josh_jacobs_book_pulled_star_detection():
    depth_charts = {
        "GB": {
            "RB": [{"player_name": "Josh Jacobs", "pos_rank": "1"}, {"player_name": "Kaleb Johnson", "pos_rank": "2"}],
            "WR": [{"player_name": "Matthew Golden", "pos_rank": "1"}],
        }
    }
    board_props = [
        {"team": "GB", "athlete": "Jordan Love"},
        {"team": "GB", "athlete": "Matthew Golden"},
        {"team": "GB", "athlete": "Christian Watson"},
        {"team": "GB", "athlete": "Kaleb Johnson"},
        {"team": "GB", "athlete": "Tucker Kraft"},
    ]
    flagged = detect_book_pulled_stars(depth_charts, board_props, excluded_players=[])
    assert any(x["name"] == "Josh Jacobs" and x["status"] == "BOOK_PULLED_LIKELY_OUT" for x in flagged)


def test_parsons_franklin_questionable_active_returners_not_excluded():
    excluded = [
        {"name": "Micah Parsons", "team": "GB", "position": "LB", "reason": "0 snaps in 2026 (Knee ACL Surgery)"},
        {"name": "Zaire Franklin", "team": "GB", "position": "LB", "reason": "0 snaps Weeks 7-10 (Shin Fracture)"},
        {"name": "Davante Adams", "team": "LAR", "position": "WR", "reason": "IR - Injured Reserve"},
    ]
    live_injuries = [
        {"full_name": "Micah Parsons", "report_status": "Questionable"},
        {"full_name": "Zaire Franklin", "report_status": "Questionable"},
        {"full_name": "Davante Adams", "report_status": "Out"},
    ]
    cleaned, restored = guard_questionable_active_returners(excluded, live_injuries)
    assert [p["name"] for p in cleaned] == ["Davante Adams"]
    assert {p["name"] for p in restored} == {"Micah Parsons", "Zaire Franklin"}


def test_recent_snap_and_role_log_trap_firewall():
    # 1. Tutu Atwell 21% snaps OVER WR trap
    res_atwell = audit_prop_candidate_traps(
        {"position": "WR", "stat_key": "rec_yds", "lean": "OVER", "line": 18.5, "confidence": "62/100"},
        recent_logs=[{"receiving_yards": 11.0}, {"receiving_yards": 14.0}],
        latest_snap_pct=0.21,
    )
    assert not res_atwell["passed"] and "TRAP_LOW_SNAP_WR_OVER" in res_atwell["traps"]

    # 2. Colby Parkinson 70% snaps blocking TE trap (13y, 11y)
    res_parkinson = audit_prop_candidate_traps(
        {"position": "TE", "stat_key": "rec_yds", "lean": "OVER", "line": 24.5, "confidence": "61/100"},
        recent_logs=[{"receiving_yards": 13.0}, {"receiving_yards": 11.0}],
        latest_snap_pct=0.70,
    )
    assert not res_parkinson["passed"] and "TRAP_BLOCKING_TE_13P_OVER" in res_parkinson["traps"]

    # 3. Blake Corum 51% co-starter UNDER 56.5 rush yds trap (93, 73, 58, 100)
    res_corum = audit_prop_candidate_traps(
        {"position": "RB", "stat_key": "rush_yds", "lean": "UNDER", "line": 56.5, "confidence": "65/100"},
        recent_logs=[{"rushing_yards": 93.0}, {"rushing_yards": 73.0}, {"rushing_yards": 58.0}, {"rushing_yards": 100.0}],
        latest_snap_pct=0.51,
    )
    assert not res_corum["passed"] and "TRAP_CO_STARTER_RB_UNDER" in res_corum["traps"]

    # 4. Raw 88/100 unshrunk prob & McManus PAT 2.5 -> 1.5 stale move
    res_unshrunk = audit_prop_candidate_traps(
        {"position": "K", "stat_key": "pat_made", "lean": "UNDER", "line": 1.5, "open_line": 2.5, "confidence": "88/100"},
        recent_logs=[],
        latest_snap_pct=None,
    )
    assert "TRAP_UNSHRUNK_RAW_CONFIDENCE" in res_unshrunk["traps"]
    assert "TRAP_STALE_LINE_MOVED_PAST_EDGE" in res_unshrunk["traps"]

    # 5. Legitimate play passes (Tyler Higbee U29.5 from 30.0 at 68/100; <1.0 move)
    res_higbee = audit_prop_candidate_traps(
        {"position": "TE", "stat_key": "rec_yds", "lean": "UNDER", "line": 29.5, "open_line": 30.0, "confidence": "68/100"},
        recent_logs=[{"receiving_yards": 13.0}, {"receiving_yards": 17.0}],
        latest_snap_pct=0.67,
    )
    assert res_higbee["passed"] is True


def test_extract_live_period_and_team_markets_no_fake_halving():
    raw_props = [
        {
            "type": {"name": "1st Half Total"},
            "open": {"target": {"value": 22.5}},
            "current": {"target": {"value": 21.5}, "over": {"american": "-110"}, "under": {"american": "-110"}},
        },
        {
            "type": {"name": "Team 1st Half Total Points"},
            "team": {"$ref": "https://sports.core.api.espn.com/v2/sports/football/leagues/nfl/seasons/2026/teams/9"},
            "open": {"target": {"value": 9.5}},
            "current": {"target": {"value": 9.5}},
        },
    ]
    out = extract_live_period_and_team_markets(raw_props, "GB", "LAR", tid_map={"9": "GB"})
    assert len(out) == 2
    assert out[0]["line"] == 21.5 and out[0]["line_move"] == -1.0 and out[0]["two_sided_valid"] is True
    assert out[1]["team"] == "GB" and out[1]["needs_sportsbook_price_check"] is True


def test_official_confidence_card_guard_rejects_unshrunk_and_passes_locked(tmp_path: Path):
    guard = _load_dossier_guard_module()
    live_card = Path(__file__).resolve().parents[1] / "data" / "engine" / "week12_gb_lar_official_confidence_card_2026_11_25.json"
    guard.verify_official_confidence_cards([live_card])

    bad_card = tmp_path / "week99_bad_official_confidence_card_2026_11_25.json"
    bad_card.write_text(
        json.dumps(
            {
                "master_bundle_sha256": "a" * 64,
                "official_tracked_single_confidence_picks": [{"pick_id": "BAD_1", "confidence": "88/100"}],
            }
        ),
        encoding="utf-8",
    )
    try:
        guard.verify_official_confidence_cards([bad_card])
        raise AssertionError("Expected verify_official_confidence_cards to reject 88/100")
    except RuntimeError as exc:
        assert "exceeds calibrated 78/100 ceiling" in str(exc)


def test_sovereign_v61_5gate_execution_receipt_end_to_end(tmp_path: Path):
    from scripts.ops.gse_v50_5gate_continuous_verifier import CANONICAL_9_STAGE_DAG, run_all_5_gates

    gate_report = run_all_5_gates()
    assert gate_report["dag_stages_verified"] == len(CANONICAL_9_STAGE_DAG) == 9
    for key in (
        "gate_1_aws_cedar_kiro",
        "gate_2_google_nvidia_numerics",
        "gate_3_claude_alibaba_dag",
        "gate_4_alphaevolve_falsification",
        "gate_5_walkforward_mcs_gatekeeper",
    ):
        assert str(gate_report[key]).startswith("PASS")

    guard = _load_dossier_guard_module()
    root = Path(__file__).resolve().parents[1]
    dossier_path = root / "data" / "engine" / "connected_workflow_dossier_gb_lar_week12.json"
    card_path = root / "data" / "engine" / "week12_gb_lar_official_confidence_card_2026_11_25.json"

    guard.verify_connected_workflow_json(dossier_path)
    dossier = json.loads(dossier_path.read_text(encoding="utf-8"))
    exec_r = dossier["execution_receipt"]
    assert exec_r["gates_1_to_5_pass"] is True
    assert exec_r["dag_stages_count"] == 9
    assert exec_r["kernels_invoked_count"] >= 556
    assert exec_r["zero_bookmaker_pre_stage5_verified"] is True
    assert len(exec_r["execution_receipt_sha256"]) == 64

    card = json.loads(card_path.read_text(encoding="utf-8"))
    assert card["master_bundle_sha256"] == dossier["master_bundle_sha256"]
    assert card["execution_receipt"]["execution_receipt_sha256"] == exec_r["execution_receipt_sha256"]
    guard.verify_official_confidence_cards([card_path])

    failed_card = tmp_path / "week12_failed_receipt_official_confidence_card_2026_11_25.json"
    failed_card.write_text(
        json.dumps(
            {
                "week": 12,
                "master_bundle_sha256": dossier["master_bundle_sha256"],
                "execution_receipt": {**exec_r, "gates_1_to_5_pass": False},
                "official_tracked_single_confidence_picks": [],
            }
        ),
        encoding="utf-8",
    )
    try:
        guard.verify_official_confidence_cards([failed_card])
        raise AssertionError("Expected verify_official_confidence_cards to fail closed on gates_1_to_5_pass=False")
    except RuntimeError as exc:
        assert "gates_1_to_5_pass" in str(exc)


def test_wiring_integrity_guard_and_parkinson_firewall_in_dossier():
    wg_path = Path(__file__).resolve().parents[1] / "scripts" / "guardrails" / "wiring-integrity-guard.py"
    spec = importlib.util.spec_from_file_location("wiring_integrity_guard", wg_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.verify_repo_wiring_integrity()

    dossier_path = Path(__file__).resolve().parents[1] / "data" / "engine" / "connected_workflow_dossier_gb_lar_week12.json"
    dossier = json.loads(dossier_path.read_text(encoding="utf-8"))
    props = (dossier.get("stage5_360_conjunction_gate") or {}).get("core_prop_evaluations") or []
    parkinson_props = [p for p in props if p.get("athlete") == "Colby Parkinson" and p.get("model_lean") == "OVER"]
    assert parkinson_props, "Expected Colby Parkinson prop evaluations in Week 12 GB @ LAR dossier"
    for p in parkinson_props:
        assert p.get("publishAllowed") is False
        assert p.get("decision") == "PASS_TRAP_FIREWALL"
        assert "TRAP_BLOCKING_TE_13P_OVER" in (p.get("trap_firewall") or {}).get("traps", [])
