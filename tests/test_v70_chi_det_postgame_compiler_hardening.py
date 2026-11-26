"""Regression suite verifying the 6 post-CHI@DET Stage-5 compiler and guard gates."""

from __future__ import annotations

import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.ops.compile_official_confidence_card import (
    compile_official_card_from_dossier,
    compute_compiler_card_sha256,
)


def _load_dossier_guard():
    guard_path = REPO_ROOT / "scripts" / "guardrails" / "connected-workflow-dossier-guard.py"
    spec = importlib.util.spec_from_file_location("connected_workflow_dossier_guard_v70", guard_path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


def test_chi_det_dossier_dry_run_eliminates_all_5_losses_and_unblocks_goff_rush_over() -> None:
    dossier_p = REPO_ROOT / "data" / "engine" / "connected_workflow_dossier_chi_det_week12.json"
    card = compile_official_card_from_dossier(dossier_p, dry_run=True)

    assert card["v70_chi_det_postgame_gates_enforced"] is True
    singles = card["official_tracked_single_confidence_picks"]
    assert [(s["athlete"], s["stat_key"], s["lean"], s["line"]) for s in singles] == [
        ("Jared Goff", "rush_yds", "OVER", 0.5),
        ("Isaac TeSlaa", "rec_yds", "UNDER", 19.5),
    ]
    # None of the 5 actual CHI@DET losing tickets survive
    for lost_name in ("Caleb Williams", "Sione Vaki", "D'Andre Swift", "Rome Odunze"):
        assert all(s["athlete"] != lost_name for s in singles)
    assert all(s["stat_key"] != "interceptions" for s in singles)
    # Zero Alt Total Under 64.5 parlays survive
    assert card["official_tracked_giveaway_x_high_conf_parlays"] == []


def test_kc_buf_recompiled_card_purges_mahomes_carries_allen_int_and_knox_under() -> None:
    card_p = REPO_ROOT / "data" / "engine" / "week12_kc_buf_official_confidence_card_2026_11_27.json"
    card = json.loads(card_p.read_text(encoding="utf-8"))

    assert card["v70_chi_det_postgame_gates_enforced"] is True
    singles = card["official_tracked_single_confidence_picks"]
    assert [(s["athlete"], s["stat_key"], s["lean"], s["line"]) for s in singles] == [
        ("Patrick Mahomes", "pass_completions", "UNDER", 21.5),
        ("Cyrus Allen", "rec_yds", "UNDER", 11.5),
        ("Khalil Shakir", "rec_yds", "OVER", 35.5),
    ]
    assert all(s["stat_key"] != "interceptions" for s in singles)
    assert all(s["american_odds"] >= -150 for s in singles)
    assert not any(s["team"] == "BUF" and s["lean"] == "UNDER" for s in singles)
    parlays = card["official_tracked_giveaway_x_high_conf_parlays"]
    assert [(p["parlay_id"], p["edge_athlete"], p["edge_stat_key"]) for p in parlays] == [
        ("W12_KC_BUF_PARLAY_02", "Patrick Mahomes", "pass_completions")
    ]
    assert all(p.get("edge_stat_key") != "interceptions" for p in parlays)


def test_individual_v70_gates_on_synthetic_dossier_and_guard_enforcement(tmp_path: Path) -> None:
    master_sha = "f" * 64
    base_dossier = {
        "schema": "gse_connected_workflow_dossier_v2",
        "week": 12,
        "season": 2026,
        "matchup": "CHI @ DET",
        "kickoff_utc": "2026-11-26T18:00:00Z",
        "master_bundle_sha256": master_sha,
        "execution_receipt": {
            "schema": "gse_sovereign_execution_receipt_v1",
            "gates_1_to_5_pass": True,
            "dag_stages_count": 9,
            "kernels_invoked_count": 100,
            "zero_bookmaker_pre_stage5_verified": True,
            "execution_receipt_sha256": "a" * 64,
        },
        "stage0_roster_and_board_allowlist": {"excluded_players_union": [], "questionable_players": []},
        "stage1a_coaching_mind_and_schemes": {"matchup_environment": {"is_indoor": True, "is_dome": True}},
        "stage3_4_conserved_post_sim_projections": {
            "injury_decoy_audit": {},
            "athlete_post_sim_projections": {
                "Jahmyr Gibbs": {
                    "team": "DET",
                    "position": "RB",
                    "projections": {
                        "carries": {"mean": 25.0},
                        "rush_plus_rec_yds": {"mean": 150.0},
                    },
                }
            },
        },
        "stage5_360_conjunction_gate": {
            "game_line_evaluations": [],
            "core_prop_evaluations": [],
            "coach_first_books_last_and_anchor_parlays": {
                "game_line_comparison": {
                    "gse_fair_home_spread": -7.0,
                    "book_home_spread": 1.5,
                    "gse_fair_total": 46.5,
                    "book_total": 56.5,
                },
                "ranked_prop_comparisons": [
                    {
                        "athlete": "Jared Goff", "team": "DET", "position": "QB",
                        "market": "Total Passing Interceptions (incl. overtime)", "stat_key": "interceptions",
                        "book_line": 0.5, "lean": "UNDER", "american_odds": -170,
                        "win_prob": 0.65, "devig_market_prob": 0.59, "edge_vs_devig": 0.06,
                        "antigrift_passed": True, "sniper_stage5_eligible": True,
                    },
                    {
                        "athlete": "Patrick Mahomes", "team": "KC", "position": "QB",
                        "market": "Total Carries (incl. overtime)", "stat_key": "carries",
                        "book_line": 3.5, "lean": "UNDER", "american_odds": -140,
                        "win_prob": 0.63, "devig_market_prob": 0.55, "edge_vs_devig": 0.08,
                        "antigrift_passed": True, "sniper_stage5_eligible": True,
                    },
                    {
                        "athlete": "Heavy Juice WR", "team": "DET", "position": "WR",
                        "market": "Total Receptions (incl. overtime)", "stat_key": "receptions",
                        "book_line": 3.5, "lean": "OVER", "american_odds": -165,
                        "win_prob": 0.68, "devig_market_prob": 0.60, "edge_vs_devig": 0.08,
                        "antigrift_passed": True, "sniper_stage5_eligible": True,
                    },
                    {
                        "athlete": "Sione Vaki", "team": "DET", "position": "RB",
                        "market": "Total Rushing Plus Receiving Yards (incl. overtime)", "stat_key": "rush_plus_rec_yds",
                        "book_line": 17.5, "lean": "OVER", "american_odds": -120,
                        "win_prob": 0.59, "devig_market_prob": 0.51, "edge_vs_devig": 0.08,
                        "antigrift_passed": True, "sniper_stage5_eligible": True,
                    },
                    {
                        "athlete": "Amon-Ra St. Brown", "team": "DET", "position": "WR",
                        "market": "Total Receiving Yards (incl. overtime)", "stat_key": "rec_yds",
                        "book_line": 79.5, "lean": "UNDER", "american_odds": -115,
                        "win_prob": 0.58, "devig_market_prob": 0.50, "edge_vs_devig": 0.08,
                        "antigrift_passed": True, "sniper_stage5_eligible": True,
                    },
                    {
                        "athlete": "Clean WR", "team": "DET", "position": "WR",
                        "market": "Total Receiving Yards (incl. overtime)", "stat_key": "rec_yds",
                        "book_line": 25.5, "lean": "UNDER", "american_odds": -115,
                        "win_prob": 0.58, "devig_market_prob": 0.50, "edge_vs_devig": 0.08,
                        "antigrift_passed": True, "sniper_stage5_eligible": True,
                    },
                ],
                "ranked_two_leg_anchor_parlays": [
                    {
                        "anchor_leg": "Alt Total Under 64.5",
                        "anchor_kind": "alt_total_under",
                        "anchor_category": "GAME_ENV",
                        "edge_leg": "Clean WR UNDER 25.5 rec_yds",
                        "edge_athlete": "Clean WR",
                        "edge_market": "Total Receiving Yards (incl. overtime)",
                    }
                ],
            },
        },
    }
    d_path = tmp_path / "syn_dossier.json"
    c_path = tmp_path / "syn_card.json"
    d_path.write_text(json.dumps(base_dossier), encoding="utf-8")
    compiled = compile_official_card_from_dossier(d_path, out_card_path=c_path)

    assert [s["athlete"] for s in compiled["official_tracked_single_confidence_picks"]] == ["Clean WR"]
    assert compiled["official_tracked_giveaway_x_high_conf_parlays"] == []
    rej = compiled["rejected_stage5_summary"]["rejected_counts_by_reason"]
    assert rej.get("binary_int_prop_ban") == 1
    assert rej.get("qb_rush_micro_under_ban") == 1
    assert rej.get("heavy_juice_below_minus_150") == 1
    assert rej.get("backup_rb_micro_over_cannibalization_veto") == 1
    assert rej.get("revenge_narrative_under_veto") == 1
    assert rej.get("dome_or_divergent_alt_total_under_ban") == 1

    guard = _load_dossier_guard()
    guard.verify_official_confidence_cards([c_path])

    # Guard must reject a v70 card whose single pick violates binary INT ban or -150 cap
    bad_int = copy.deepcopy(compiled)
    bad_int["official_tracked_single_confidence_picks"][0].update({
        "stat_key": "interceptions",
        "market": "Total Passing Interceptions (incl. overtime)",
    })
    bad_int["compiler_card_sha256"] = compute_compiler_card_sha256(bad_int)
    bad_int_p = tmp_path / "bad_int.json"
    bad_int_p.write_text(json.dumps(bad_int), encoding="utf-8")
    with pytest.raises(RuntimeError, match="interception"):
        guard.verify_official_confidence_cards([bad_int_p])

    bad_juice = copy.deepcopy(compiled)
    bad_juice["official_tracked_single_confidence_picks"][0]["american_odds"] = -170
    bad_juice["compiler_card_sha256"] = compute_compiler_card_sha256(bad_juice)
    bad_juice_p = tmp_path / "bad_juice.json"
    bad_juice_p.write_text(json.dumps(bad_juice), encoding="utf-8")
    with pytest.raises(RuntimeError, match="-150"):
        guard.verify_official_confidence_cards([bad_juice_p])
