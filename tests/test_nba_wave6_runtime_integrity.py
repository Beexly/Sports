#!/usr/bin/env python3
"""Wave-6 runtime integrity regression tests for NBA workflow, Stage-0, and 26-layer stack."""
from __future__ import annotations

import ast
import hashlib
from pathlib import Path

import pytest

from intelligence.nba.nba_stage0_roster_and_lineup_gate import build_and_write_stage0_truth
from intelligence.nba.reasoning.nba_26_layer_context_builder import (
    assert_zero_bookmaker_contamination_pre_stage5,
    build_nba_26_layer_context_packet,
)
from intelligence.nba.reasoning.nba_80_rules_and_learned_weights import evaluate_nba_80_rules
from scripts.ops.nba_connected_game_workflow import (
    _deterministic_game_seed,
    _resolve_lineup_confirmed,
    evaluate_stage5_offer,
    select_slate_paper_plays,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_disko_confirmed_edge_clears_and_cvar_kelly_runs_without_typeerror() -> None:
    strong_confirmed = evaluate_stage5_offer(
        game_id="g_strong_1",
        matchup="BOS@LAL",
        kickoff_utc="2026-12-03T02:00:00Z",
        market_group="GAME_LINE",
        market_name="FULL_SPREAD",
        period="FULL",
        line=-3.5,
        side_a_label="LAL -3.5",
        side_b_label="BOS +3.5",
        p_sim_a=0.595,
        p_sim_b=0.405,
        p_analytic_a=0.590,
        p_analytic_b=0.410,
        price_a=-105,
        price_b=-105,
        n_worlds=10000,
        home_games_played=22,
        away_games_played=22,
        use_layer1_offset_logit_fuse=False,
        lineup_confirmed=True,
    )
    assert strong_confirmed["edge"] == pytest.approx(0.095, abs=0.005)
    assert strong_confirmed["disko_shift_gate"]["status"] == "CLEAR"
    assert strong_confirmed["decision"] == "PAPER_PLAY"
    assert strong_confirmed["fractional_kelly_multiplier"] == pytest.approx(0.20, abs=1e-9)

    second_confirmed = evaluate_stage5_offer(
        game_id="g_strong_2",
        matchup="DEN@PHX",
        kickoff_utc="2026-12-03T02:30:00Z",
        market_group="GAME_LINE",
        market_name="FULL_TOTAL",
        period="FULL",
        line=224.5,
        side_a_label="OVER 224.5",
        side_b_label="UNDER 224.5",
        p_sim_a=0.590,
        p_sim_b=0.410,
        p_analytic_a=0.585,
        p_analytic_b=0.415,
        price_a=-105,
        price_b=-105,
        n_worlds=10000,
        home_games_played=22,
        away_games_played=22,
        use_layer1_offset_logit_fuse=False,
        lineup_confirmed=True,
    )
    assert second_confirmed["decision"] == "PAPER_PLAY"

    weak_unconfirmed = evaluate_stage5_offer(
        game_id="g_weak_unconf",
        matchup="MIA@NYK",
        kickoff_utc="2026-12-03T01:00:00Z",
        market_group="GAME_LINE",
        market_name="FULL_SPREAD",
        period="FULL",
        line=-2.0,
        side_a_label="NYK -2.0",
        side_b_label="MIA +2.0",
        p_sim_a=0.558,
        p_sim_b=0.442,
        p_analytic_a=0.555,
        p_analytic_b=0.445,
        price_a=-105,
        price_b=-105,
        n_worlds=10000,
        home_games_played=80,
        away_games_played=80,
        use_layer1_offset_logit_fuse=False,
        lineup_confirmed=False,
    )
    assert weak_unconfirmed["p_low_90"] >= weak_unconfirmed["market_breakeven"] + 0.015
    assert weak_unconfirmed["decision"] == "PASS_DISTRIBUTION_SHIFT"
    assert weak_unconfirmed["disko_shift_gate"]["status"] != "CLEAR"

    slate_sel = select_slate_paper_plays(
        [strong_confirmed, second_confirmed, weak_unconfirmed],
        slate_date="2026-12-03",
        frozen_at_utc="2026-12-03T00:45:00Z",
    )
    selected = slate_sel["selected_paper_plays"]
    assert len(selected) == 2
    for play in selected:
        assert play["fractional_kelly_multiplier"] == pytest.approx(0.20, abs=1e-9)
    cvar = slate_sel["portfolio_cvar_kelly"]
    assert cvar["kernel_id"] == "BK-164"
    assert len(cvar["stakes"]) == 2
    assert float(cvar["total_exposure"]) > 0.0
    assert cvar["cvar_constraint_satisfied"] is True


def test_resolve_lineup_confirmed_and_stage0_roster_only_guard() -> None:
    five_starters = [f"Player {i}" for i in range(1, 6)]
    twelve_roster = [f"Player {i}" for i in range(1, 13)]

    stage0_confirmed = {
        "confirmed_starters_by_game": {
            "401810001": {
                "teams": {
                    "BOS": {"starters": five_starters, "roster": twelve_roster},
                    "LAL": {"starters": five_starters, "roster": twelve_roster},
                }
            }
        }
    }
    assert _resolve_lineup_confirmed(stage0_confirmed, game_id="401810001", matchup="BOS@LAL") is True
    assert _resolve_lineup_confirmed(stage0_confirmed, game_id="20261203_BOS_LAL", matchup="BOS@LAL") is True

    stage0_roster_only = {
        "confirmed_starters_by_game": {
            "401810002": {
                "teams": {
                    "BOS": {"starters": [], "roster": twelve_roster},
                    "LAL": {"starters": [], "roster": twelve_roster},
                }
            }
        }
    }
    assert _resolve_lineup_confirmed(stage0_roster_only, game_id="401810002", matchup="BOS@LAL") is False

    stage0_one_side_only = {
        "confirmed_starters_by_game": {
            "401810003": {
                "teams": {
                    "BOS": {"starters": five_starters, "roster": twelve_roster},
                    "LAL": {"starters": [], "roster": twelve_roster},
                }
            }
        }
    }
    assert _resolve_lineup_confirmed(stage0_one_side_only, game_id="401810003", matchup="BOS@LAL") is False

    roster_only_summary = {
        "rosters": [
            {
                "team": {"abbreviation": "BOS"},
                "roster": [{"starter": False, "athlete": {"displayName": f"B{i}"}} for i in range(12)],
            },
            {
                "team": {"abbreviation": "LAL"},
                "roster": [{"starter": False, "athlete": {"displayName": f"L{i}"}} for i in range(12)],
            },
        ]
    }
    confirmed_summary = {
        "rosters": [
            {
                "team": {"abbreviation": "DEN"},
                "roster": [{"starter": i < 5, "athlete": {"displayName": f"D{i}"}} for i in range(10)],
            },
            {
                "team": {"abbreviation": "PHI"},
                "roster": [{"starter": i < 5, "athlete": {"displayName": f"P{i}"}} for i in range(10)],
            },
        ]
    }
    stage0_built = build_and_write_stage0_truth(
        slate_date="2026-12-03",
        espn_scoreboard={"events": []},
        espn_injuries=[],
        official_injury_report=[],
        prizepicks_lines=[],
        underdog_lines=[],
        espn_summaries={"g_roster_only": roster_only_summary, "g_confirmed": confirmed_summary},
        write_files=False,
    )
    conf_games = stage0_built["confirmed_starters_by_game"]
    assert "g_roster_only" not in conf_games
    assert "g_confirmed" in conf_games


def test_stage1_receipt_sha256_deterministic_across_pythonhashseed() -> None:
    for rel_path in (
        "intelligence/nba/reasoning/nba_26_layer_context_builder.py",
        "scripts/ops/nba_connected_game_workflow.py",
    ):
        tree = ast.parse((REPO_ROOT / rel_path).read_text(encoding="utf-8"))
        hash_calls = [
            node.lineno
            for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "hash"
        ]
        assert hash_calls == [], f"Unexpected builtin hash() call in {rel_path}: {hash_calls}"

    expected_seed = int(hashlib.sha256(b"2026-12-03|401910077").hexdigest()[:8], 16)
    assert _deterministic_game_seed("2026-12-03", "401910077") == expected_seed

    shas = []
    for _ in range(2):
        pkt = build_nba_26_layer_context_packet(
            away_team="DEN",
            home_team="PHI",
            tipoff_utc="2026-12-03T00:00:00Z",
            as_of="2026-12-02T20:00:00Z",
            game_id="401910077",
            pure_coach_first=True,
            market_weight=0.0,
            validate=True,
        )
        l1_25 = {
            k: v
            for k, v in pkt["layers"].items()
            if k != "L26_nba_market_price_check_last"
        }
        assert "x_api_situational_flags" in l1_25["L09_nba_stage0_injuries_and_crc_sheaf"]["signals"]
        sha = assert_zero_bookmaker_contamination_pre_stage5(l1_25)
        assert len(sha) == 64
        int(sha, 16)
        shas.append(sha)

    assert shas[0] == shas[1]


def test_learned_weights_genuinely_alter_80_rules_net_adjustment() -> None:
    ctx = {
        "hot_hand_streak_z": 3.0,
        "lineup_beta_d_minus_o": 0.30,
        "opp_3pa_rate_allowed": 0.48,
    }
    weights_a = {
        "efg_pct_diff": {"oof_ridge_weight": 0.45, "oof_lgbm_weight": 0.45, "oof_blend_weight": 0.45},
        "oreb_pct_diff": {"oof_ridge_weight": 0.01, "oof_lgbm_weight": 0.01, "oof_blend_weight": 0.01},
    }
    weights_b = {
        "efg_pct_diff": {"oof_ridge_weight": 0.01, "oof_lgbm_weight": 0.01, "oof_blend_weight": 0.01},
        "oreb_pct_diff": {"oof_ridge_weight": 0.45, "oof_lgbm_weight": 0.45, "oof_blend_weight": 0.45},
    }
    res_a = evaluate_nba_80_rules(ctx, learned_weights=weights_a)
    res_b = evaluate_nba_80_rules(ctx, learned_weights=weights_b)
    assert res_a["triggered_count"] >= 2
    assert res_b["triggered_count"] == res_a["triggered_count"]
    assert res_a["net_firewall_adjustment"] != res_b["net_firewall_adjustment"]
