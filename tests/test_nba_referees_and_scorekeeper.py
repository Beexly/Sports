#!/usr/bin/env python3
"""
Tests for Duma (2026) Conditioned Empirical-Bayes 3-Referee Crew Estimator
and van Bommel & Bornn (arXiv:1602.08754v2) Causal Arena Scorekeeper Bias (w2-s02).

Pure 7-bit ASCII only. Relative Path(__file__) roots only.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from intelligence.nba.nba_live_feeds import CANONICAL_NBA_TEAMS
from intelligence.nba.referees.nba_referee_and_scorekeeper_eb import (
    ALLOWED_CREW_TARGETS,
    HONEST_EMPTY_UNASSIGNED_CREW,
    RefereeSideBetBiasError,
    apply_crew_prior_to_market,
    build_and_write_nba_referee_and_scorekeeper_eb,
    estimate_duma_referee_crew_eb,
    fit_causal_arena_scorekeeper_bias,
    get_effective_scorekeeper_multiplier,
    normalize_referee_name,
    reapply_scorekeeper_bias_downstream,
    strip_player_box_history_upstream,
    strip_scorekeeper_bias_upstream,
)


REPO_ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = REPO_ROOT / "intelligence" / "nba" / "referees" / "nba_referee_and_scorekeeper_eb.py"
TEST_PATH = REPO_ROOT / "tests" / "test_nba_referees_and_scorekeeper.py"
OUT_JSON_PATH = REPO_ROOT / "data" / "nba" / "nba_referee_and_scorekeeper_eb.json"


def _build_synthetic_scorekeeper_frames() -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Build a deterministic paired home/away synthetic league where:
    - DEN arena has generous AST scorekeeper (both home + away inflated, plus extra home boost)
    - HOU arena has stingy AST scorekeeper
    - Future rows >= 2026-11-20 carry extreme outliers to test < game_date isolation
    """
    teams = ["DEN", "HOU", "BOS", "LAL"]
    rows = []
    p_rows = []
    gid = 1000
    dates = [
        "2026-11-01",
        "2026-11-03",
        "2026-11-05",
        "2026-11-07",
        "2026-11-09",
        "2026-11-11",
        "2026-11-13",
        "2026-11-15",
    ]
    for d_idx, gdate in enumerate(dates):
        for h in teams:
            for a in teams:
                if h == a:
                    continue
                gid += 1
                # Arena effects: DEN generous (+3.5 home, +2.0 away), HOU stingy (-2.5 home, -1.8 away)
                ast_arena_h = 3.5 if h == "DEN" else (-2.5 if h == "HOU" else 0.0)
                ast_arena_a = 2.0 if h == "DEN" else (-1.8 if h == "HOU" else 0.0)
                blk_arena_h = 1.4 if h == "DEN" else (-1.0 if h == "HOU" else 0.0)
                stl_arena_h = 1.2 if h == "DEN" else (-1.1 if h == "HOU" else 0.0)

                rows.append(
                    {
                        "game_id": gid,
                        "season": 2027,
                        "season_type": 2,
                        "game_date": gdate,
                        "team_abbreviation": h,
                        "opponent_team_abbreviation": a,
                        "team_home_away": "home",
                        "assists": 25.0 + ast_arena_h + 0.1 * (d_idx % 2),
                        "blocks": 5.0 + blk_arena_h,
                        "steals": 8.0 + stl_arena_h,
                        "field_goals_made": 40.0,
                        "field_goals_attempted": 86.0,
                        "three_point_field_goals_attempted": 34.0,
                        "free_throws_attempted": 22.0,
                        "offensive_rebounds": 10.0,
                        "turnovers": 13.0,
                    }
                )
                rows.append(
                    {
                        "game_id": gid,
                        "season": 2027,
                        "season_type": 2,
                        "game_date": gdate,
                        "team_abbreviation": a,
                        "opponent_team_abbreviation": h,
                        "team_home_away": "away",
                        "assists": 24.0 + ast_arena_a,
                        "blocks": 4.7,
                        "steals": 7.8,
                        "field_goals_made": 40.0,
                        "field_goals_attempted": 86.0,
                        "three_point_field_goals_attempted": 34.0,
                        "free_throws_attempted": 21.0,
                        "offensive_rebounds": 10.0,
                        "turnovers": 13.0,
                    }
                )
                p_rows.append(
                    {
                        "game_id": gid,
                        "season": 2027,
                        "season_type": 2,
                        "game_date": gdate,
                        "athlete_id": f"{h}_PG",
                        "athlete_display_name": f"{h} Guard",
                        "athlete_position_abbreviation": "PG",
                        "team_abbreviation": h,
                        "opponent_team_abbreviation": a,
                        "home_away": "home",
                        "minutes": 34.0,
                        "assists": 8.2,
                        "blocks": 0.4,
                        "steals": 1.4,
                        "did_not_play": False,
                    }
                )
                p_rows.append(
                    {
                        "game_id": gid,
                        "season": 2027,
                        "season_type": 2,
                        "game_date": gdate,
                        "athlete_id": f"{h}_PG",
                        "athlete_display_name": f"{h} Guard",
                        "athlete_position_abbreviation": "PG",
                        "team_abbreviation": h,
                        "opponent_team_abbreviation": a,
                        "home_away": "away",
                        "minutes": 34.0,
                        "assists": 7.5,
                        "blocks": 0.4,
                        "steals": 1.3,
                        "did_not_play": False,
                    }
                )
                p_rows.append(
                    {
                        "game_id": gid,
                        "season": 2027,
                        "season_type": 2,
                        "game_date": gdate,
                        "athlete_id": f"{h}_C",
                        "athlete_display_name": f"{h} Center",
                        "athlete_position_abbreviation": "C",
                        "team_abbreviation": h,
                        "opponent_team_abbreviation": a,
                        "home_away": "home",
                        "minutes": 30.0,
                        "assists": 2.1,
                        "blocks": 1.8,
                        "steals": 0.7,
                        "did_not_play": False,
                    }
                )
                p_rows.append(
                    {
                        "game_id": gid,
                        "season": 2027,
                        "season_type": 2,
                        "game_date": gdate,
                        "athlete_id": f"{h}_C",
                        "athlete_display_name": f"{h} Center",
                        "athlete_position_abbreviation": "C",
                        "team_abbreviation": h,
                        "opponent_team_abbreviation": a,
                        "home_away": "away",
                        "minutes": 30.0,
                        "assists": 2.05,
                        "blocks": 1.7,
                        "steals": 0.7,
                        "did_not_play": False,
                    }
                )

    # Inject future outlier rows ON and AFTER 2026-11-20 that MUST NEVER leak.
    for fut_date in ("2026-11-20", "2026-11-25"):
        gid += 1
        rows.append(
            {
                "game_id": gid,
                "season": 2027,
                "season_type": 2,
                "game_date": fut_date,
                "team_abbreviation": "HOU",
                "opponent_team_abbreviation": "DEN",
                "team_home_away": "home",
                "assists": 99.0,
                "blocks": 35.0,
                "steals": 35.0,
                "field_goals_made": 45.0,
                "field_goals_attempted": 90.0,
                "three_point_field_goals_attempted": 30.0,
                "free_throws_attempted": 20.0,
                "offensive_rebounds": 10.0,
                "turnovers": 12.0,
            }
        )
        rows.append(
            {
                "game_id": gid,
                "season": 2027,
                "season_type": 2,
                "game_date": fut_date,
                "team_abbreviation": "DEN",
                "opponent_team_abbreviation": "HOU",
                "team_home_away": "away",
                "assists": 1.0,
                "blocks": 0.0,
                "steals": 0.0,
                "field_goals_made": 40.0,
                "field_goals_attempted": 85.0,
                "three_point_field_goals_attempted": 30.0,
                "free_throws_attempted": 20.0,
                "offensive_rebounds": 10.0,
                "turnovers": 12.0,
            }
        )
    return pd.DataFrame(rows), pd.DataFrame(p_rows)


def test_strict_lt_game_date_causality_scorekeeper() -> None:
    tb_df, pb_df = _build_synthetic_scorekeeper_frames()
    cutoff = "2026-11-20"

    fit_with_future = fit_causal_arena_scorekeeper_bias(
        cutoff,
        team_box_df=tb_df,
        player_box_df=pb_df,
        ridge_lambda=5.0,
    )
    fit_without_future = fit_causal_arena_scorekeeper_bias(
        cutoff,
        team_box_df=tb_df[tb_df["game_date"] < cutoff].copy(),
        player_box_df=pb_df[pb_df["game_date"] < cutoff].copy(),
        ridge_lambda=5.0,
    )

    assert fit_with_future["cutoff_game_date"] == cutoff
    assert fit_with_future["max_game_date"] == "2026-11-15"
    assert fit_with_future["max_game_date"] < cutoff
    assert fit_with_future["n_games"] == fit_without_future["n_games"]
    assert fit_with_future["arenas"] == fit_without_future["arenas"]
    assert fit_with_future["arenas"]["DEN"]["AST"]["total_home_bias"] > 0.0
    assert fit_with_future["arenas"]["HOU"]["AST"]["total_home_bias"] < 0.0

    # Real lake walk-forward monotonicity check (< 2024-11-01 vs < 2026-12-02)
    real_early = fit_causal_arena_scorekeeper_bias("2024-11-01")
    real_late = fit_causal_arena_scorekeeper_bias("2026-12-02")
    assert real_early["max_game_date"] < "2024-11-01"
    assert real_late["max_game_date"] < "2026-12-02"
    assert real_late["n_games"] > real_early["n_games"]


def test_strict_lt_game_date_causality_referee_eb() -> None:
    cutoff = "2026-11-20"
    fake_baseline = {
        "cutoff_game_date": cutoff,
        "causality_rule": "strict_lt_game_date",
        "n_games": 500,
        "max_game_date": "2026-11-19",
        "pf_per_48_mean": 40.0,
        "fta_per_48_mean": 44.0,
        "pace_poss_per_48_mean": 98.0,
        "sigma2_pf_per_48": 36.0,
        "sigma2_fta_per_48": 64.0,
        "sigma2_pace_per_48": 16.0,
        "game_residuals_by_id": {},
    }

    hist_past = []
    # Ref A: 35 historical games with +4.5 PF/48 and +6.0 FTA/48 and -2.0 pace (high-whistle slow crew)
    for i in range(35):
        hist_past.append(
            {
                "game_id": 5000 + i,
                "game_date": f"2026-10-{(i % 25) + 1:02d}",
                "crew_chief": "Scott Foster (#48)",
                "referee": "Ray Acosta (#54)",
                "umpire": "Nate Cearley (#84)",
                "resid_pf_per_48": 4.5,
                "resid_fta_per_48": 6.0,
                "resid_pace_per_48": -2.0,
            }
        )
    # Ref B (low-sample): only 2 historical games with same raw residual -> must shrink more!
    for j in range(2):
        hist_past.append(
            {
                "game_id": 6000 + j,
                "game_date": f"2026-11-0{j + 1}",
                "crew_chief": "James Capers (#19)",
                "referee": "Aaron Smith (#51)",
                "umpire": "Brandon Schwab (#49)",
                "resid_pf_per_48": 4.5,
                "resid_fta_per_48": 6.0,
                "resid_pace_per_48": -2.0,
            }
        )

    # Future rows (>= 2026-11-20) with extreme negative residuals that must NEVER leak
    hist_with_future = list(hist_past) + [
        {
            "game_id": 9001,
            "game_date": "2026-11-20",
            "crew_chief": "Scott Foster (#48)",
            "referee": "Ray Acosta (#54)",
            "umpire": "Nate Cearley (#84)",
            "resid_pf_per_48": -50.0,
            "resid_fta_per_48": -50.0,
            "resid_pace_per_48": 40.0,
        },
        {
            "game_id": 9002,
            "game_date": "2026-11-25",
            "crew_chief": "Scott Foster (#48)",
            "referee": "Ray Acosta (#54)",
            "umpire": "Nate Cearley (#84)",
            "resid_pf_per_48": -50.0,
            "resid_fta_per_48": -50.0,
            "resid_pace_per_48": 40.0,
        },
    ]

    assignments = [
        {
            "game": "Memphis @ Detroit",
            "away_team": "MEM",
            "home_team": "DET",
            "crew_chief": "Scott Foster (#48)",
            "referee": "Ray Acosta (#54)",
            "umpire": "Nate Cearley (#84)",
        },
        {
            "game": "Denver @ Philadelphia",
            "away_team": "DEN",
            "home_team": "PHI",
            "crew_chief": "James Capers (#19)",
            "referee": "Aaron Smith (#51)",
            "umpire": "Brandon Schwab (#49)",
        },
    ]

    res_clean = estimate_duma_referee_crew_eb(
        cutoff,
        assignments=assignments,
        referee_game_history=hist_past,
        lake_baseline=fake_baseline,
    )
    res_future = estimate_duma_referee_crew_eb(
        cutoff,
        assignments=assignments,
        referee_game_history=hist_with_future,
        lake_baseline=fake_baseline,
    )

    assert res_future["ref_history_future_rows_dropped"] == 2
    assert res_clean["games"] == res_future["games"]

    crew_high_n = res_clean["games"][0]
    crew_low_n = res_clean["games"][1]
    assert crew_high_n["honest_empty"] is None
    assert crew_high_n["pf_per_48_mult"] > crew_low_n["pf_per_48_mult"] > 1.0
    assert crew_high_n["fta_per_48_mult"] > crew_low_n["fta_per_48_mult"] > 1.0
    assert crew_high_n["pace_drag"] > 0.0
    assert crew_high_n["whistle_z"] > crew_low_n["whistle_z"] > 0.0
    assert 0.0 < crew_high_n["crew_eb_var"] < crew_low_n["crew_eb_var"]
    assert normalize_referee_name("Scott Foster (#48)") == "scott foster"


def test_honest_empty_unassigned_crew_handling() -> None:
    cutoff = "2026-12-02"
    fake_baseline = {
        "cutoff_game_date": cutoff,
        "pf_per_48_mean": 39.5,
        "fta_per_48_mean": 44.5,
        "pace_poss_per_48_mean": 99.0,
        "sigma2_pf_per_48": 36.0,
        "sigma2_fta_per_48": 64.0,
        "sigma2_pace_per_48": 18.0,
        "game_residuals_by_id": {},
    }

    # Case 1: Empty slate (pre-9 AM ET before official.nba.com posts crews)
    empty_res = estimate_duma_referee_crew_eb(
        cutoff,
        assignments=[],
        lake_baseline=fake_baseline,
    )
    assert empty_res["status"] == "HONEST_EMPTY_UNASSIGNED_CREW"
    assert empty_res["honest_empty"] == HONEST_EMPTY_UNASSIGNED_CREW
    assert empty_res["ref_bias_side_bet_banned"] is True
    stub = empty_res["games"][0]
    assert stub["honest_empty"] == HONEST_EMPTY_UNASSIGNED_CREW
    assert stub["fta_per_48_mult"] == 1.0
    assert stub["pf_per_48_mult"] == 1.0
    assert stub["pace_drag"] == 0.0
    assert stub["whistle_z"] == 0.0
    assert stub["crew_eb_var"] > 0.0

    # Case 2: Partially posted matchup with missing officials
    partial_res = estimate_duma_referee_crew_eb(
        cutoff,
        assignments=[
            {
                "game": "Charlotte @ Boston",
                "away_team": "CHA",
                "home_team": "BOS",
                "crew_chief": "",
                "referee": "",
                "umpire": "",
            }
        ],
        lake_baseline=fake_baseline,
    )
    assert partial_res["games"][0]["honest_empty"] == HONEST_EMPTY_UNASSIGNED_CREW
    assert partial_res["games"][0]["status"] == "HONEST_EMPTY_UNASSIGNED_CREW"


def test_trap_blocker_12_side_bet_ban_and_allowed_targets() -> None:
    crew_entry = {
        "fta_per_48_mult": 1.06,
        "pf_per_48_mult": 1.05,
        "pace_drag": 1.2,
        "whistle_z": 1.8,
        "crew_eb_var": 0.45,
        "honest_empty": None,
        "allowed_targets": list(ALLOWED_CREW_TARGETS),
        "ref_bias_side_bet_banned": True,
    }

    # Allowed targets work cleanly
    for target in ("totals", "foul_hazard", "fta_scorer_props"):
        applied = apply_crew_prior_to_market(crew_entry, target, base_value=10.0)
        assert applied["applied"] is True
        assert applied["ref_bias_side_bet_banned"] is True
        assert applied["trap_blocker_12_enforced"] is True

    # Banned side-bet targets MUST raise RefereeSideBetBiasError by default
    for banned in ("spread", "moneyline", "side", "ref_hates_team", "team_spread", "h2h"):
        with pytest.raises(RefereeSideBetBiasError):
            apply_crew_prior_to_market(crew_entry, banned, base_value=-3.5)

        blocked = apply_crew_prior_to_market(
            crew_entry, banned, base_value=-3.5, raise_on_banned=False
        )
        assert blocked["applied"] is False
        assert blocked["ref_bias_side_bet_banned"] is True
        assert blocked["multiplier"] == 1.0
        assert blocked["adjusted_value"] == -3.5


def test_two_sided_scorekeeper_bias_strip_then_reapply_and_trap3() -> None:
    tb_df, pb_df = _build_synthetic_scorekeeper_frames()
    model = fit_causal_arena_scorekeeper_bias(
        "2026-11-20",
        team_box_df=tb_df,
        player_box_df=pb_df,
        ridge_lambda=2.0,
    )

    # 1. Exact round-trip self-consistency across AST, BLK, STL and PG/C/None
    for stat in ("AST", "BLK", "STL"):
        for arena in ("DEN", "HOU", "BOS"):
            for is_home in (True, False):
                for pos in ("PG", "C", None):
                    raw_val = 7.5
                    stripped = strip_scorekeeper_bias_upstream(
                        raw_val,
                        arena=arena,
                        is_home=is_home,
                        stat=stat,
                        scorekeeper_model=model,
                        position=pos,
                    )
                    reapplied = reapply_scorekeeper_bias_downstream(
                        stripped["debiased_value"],
                        venue_arena=arena,
                        is_home=is_home,
                        stat=stat,
                        scorekeeper_model=model,
                        position=pos,
                    )
                    assert reapplied["projected_value"] == pytest.approx(raw_val, abs=1e-5)

    # 2. Trap-Blocker #3: Generous home team player moving on the road to stingy arena
    raw_home_ast = 8.0
    stripped_den = strip_scorekeeper_bias_upstream(
        raw_home_ast,
        arena="DEN",
        is_home=True,
        stat="AST",
        scorekeeper_model=model,
        position="PG",
    )
    assert stripped_den["applied_multiplier"] > 1.0
    assert stripped_den["debiased_value"] < raw_home_ast

    proj_at_hou_road = reapply_scorekeeper_bias_downstream(
        stripped_den["debiased_value"],
        venue_arena="HOU",
        is_home=False,
        stat="AST",
        scorekeeper_model=model,
        position="PG",
    )
    assert proj_at_hou_road["venue_multiplier"] < 1.0
    assert proj_at_hou_road["projected_value"] < stripped_den["debiased_value"] < raw_home_ast

    # 3. Multi-game player box history upstream strip
    hist_logs = [
        {"assists": 8.5, "arena": "DEN", "is_home": True, "position": "PG"},
        {"assists": 8.0, "arena": "DEN", "is_home": True, "position": "PG"},
        {"assists": 7.4, "arena": "HOU", "is_home": False, "position": "PG"},
    ]
    hist_stripped = strip_player_box_history_upstream(
        hist_logs, scorekeeper_model=model, stat="AST", position="PG"
    )
    assert hist_stripped["n_games"] == 3
    assert hist_stripped["debiased_true_mean"] < hist_stripped["raw_mean"]

    # 4. Position-heterogeneous AST inflation guardrail: PG > C in generous arena
    assert model["position_ast_guardrails"]["pg_gt_c_guardrail_verified"] is True
    pg_mult = get_effective_scorekeeper_multiplier(
        model, arena="DEN", is_home=True, stat="AST", position="PG"
    )
    c_mult = get_effective_scorekeeper_multiplier(
        model, arena="DEN", is_home=True, stat="AST", position="C"
    )
    assert pg_mult > c_mult > 1.0


def test_real_lake_scorekeeper_and_live_artifact_integrity() -> None:
    if not OUT_JSON_PATH.is_file():
        build_and_write_nba_referee_and_scorekeeper_eb(game_date="2026-12-02")

    art = json.loads(OUT_JSON_PATH.read_text(encoding="utf-8"))
    assert art["schema_version"] == "nba_referee_and_scorekeeper_eb_v1"
    assert art["causality_rule"] == "strict_lt_game_date"
    cutoff = art["cutoff_game_date"]

    ref_est = art["referee_crew_estimator"]
    assert ref_est["allowed_targets"] == list(ALLOWED_CREW_TARGETS)
    assert ref_est["ref_bias_side_bet_banned"] is True
    assert ref_est["trap_blocker_12_enforced"] is True
    assert ref_est["lake_baseline"]["n_games"] >= 11000
    assert ref_est["lake_baseline"]["max_game_date"] < cutoff
    assert ref_est["lake_baseline"]["pbp_total_fouls"] >= 400000
    assert len(ref_est["games"]) >= 1
    for g in ref_est["games"]:
        assert g["ref_bias_side_bet_banned"] is True
        assert g["allowed_targets"] == list(ALLOWED_CREW_TARGETS)
        assert g["crew_eb_var"] > 0.0

    sk_mod = art["scorekeeper_bias_model"]
    assert sk_mod["n_games"] >= 11000
    assert sk_mod["max_game_date"] < cutoff
    assert set(sk_mod["arenas"].keys()) == CANONICAL_NBA_TEAMS
    assert sk_mod["spreads"]["AST_total_home_bias_spread"] > 0.8
    assert sk_mod["spreads"]["BLK_total_home_bias_spread"] > 0.3
    assert sk_mod["spreads"]["STL_total_home_bias_spread"] > 0.3
    assert sk_mod["position_ast_guardrails"]["pg_gt_c_guardrail_verified"] is True


def test_owned_files_pure_7bit_ascii_and_no_hardcoded_home_paths() -> None:
    home_prefix = "/" + "home" + "/"
    for p in (MODULE_PATH, TEST_PATH, OUT_JSON_PATH):
        assert p.is_file(), f"Missing owned file: {p}"
        txt = p.read_text(encoding="utf-8")
        assert all(ord(ch) < 128 for ch in txt), f"Non-ASCII byte found in {p}"
        assert home_prefix not in txt, f"Hardcoded home path found in {p}"
