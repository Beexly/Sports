"""Unit tests for Weeks 9-13 & Dec 7 MNF Forensic Learning-Loop Hard Guardrails & MILP Wiring."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from intelligence.gates.learning_loop_w9_w13_guardrails import (  # noqa: E402
    evaluate_dfs_lineup_guardrails,
    evaluate_predictions_ticket_guardrails,
)
from scripts.ops.dfs_stochastic_milp_optimizer import optimize_dfs_portfolio  # noqa: E402


def test_predictions_blocks_w9_w13_failure_specimens() -> None:
    # 1. Bryce Young W13 garbage-time prevent trap
    res_young = evaluate_predictions_ticket_guardrails(
        [
            {
                "market": "qb_pass_yds",
                "direction": "UNDER",
                "period": "FULL",
                "line": 218.5,
                "game_id": "CAR_MIN",
                "team": "CAR",
                "opponent": "MIN",
                "team_spread": 6.5,
            }
        ]
    )
    assert not res_young["allowed"]
    assert any(v["rule_id"] == "GARBAGE_TIME_QB_PASS_YDS_UNDER_BLOCK" for v in res_young["violations"])

    # Positive control: 1H Pass Yds Under is allowed
    res_young_1h = evaluate_predictions_ticket_guardrails(
        [
            {
                "market": "qb_pass_yds",
                "direction": "UNDER",
                "period": "1H",
                "line": 105.5,
                "game_id": "CAR_MIN",
                "team": "CAR",
                "opponent": "MIN",
                "team_spread": 6.5,
            }
        ]
    )
    assert res_young_1h["allowed"]

    # 2. Xavier Hutchinson W13 low-line WR Under glued to Total/TD Under combo
    res_hutch = evaluate_predictions_ticket_guardrails(
        [
            {"market": "alt_total", "direction": "UNDER", "line": 39.5, "game_id": "HOU_PIT"},
            {"market": "total_tds", "direction": "UNDER", "line": 3.5, "game_id": "HOU_PIT"},
            {"market": "wr_rec_yds", "direction": "UNDER", "line": 24.5, "game_id": "HOU_PIT"},
        ]
    )
    assert not res_hutch["allowed"]
    assert any(v["rule_id"] == "FRAGILE_WR_LOW_LINE_UNDER_COMBO_BLOCK" for v in res_hutch["violations"])

    # 3. Samaje Perine W13 backup RB receiving Over vs elite pass rush (CLE)
    res_perine = evaluate_predictions_ticket_guardrails(
        [
            {
                "market": "rb_rec_yds",
                "direction": "OVER",
                "line": 6.5,
                "game_id": "CIN_CLE",
                "is_backup_rb": True,
                "starter_active": True,
                "opp_pass_rush_tier": "ELITE",
            }
        ]
    )
    assert not res_perine["allowed"]
    assert any(v["rule_id"] == "BACKUP_RB_REC_PASS_PRO_TRAP_BLOCK" for v in res_perine["violations"])

    # 4. Tyler Shough W12 Over 1.5 Pass TDs + CIN -8.5 conflict
    res_shough = evaluate_predictions_ticket_guardrails(
        [
            {
                "market": "qb_pass_tds",
                "direction": "OVER",
                "line": 1.5,
                "game_id": "NO_CIN",
                "team": "NO",
                "opponent": "CIN",
                "team_implied_total": 18.0,
                "team_spread": 8.5,
            }
        ],
        existing_slate_legs=[{"market": "spread", "line": -8.5, "game_id": "NO_CIN", "team": "CIN"}],
    )
    assert not res_shough["allowed"]
    assert any(v["rule_id"] == "LOW_TOTAL_UNDERDOG_PASS_TD_OVER_BLOCK" for v in res_shough["violations"])


def test_predictions_enforces_dec7_mnf_two_leg_cap_and_contradictory_script() -> None:
    # 3-leg core ticket blocked unless tagged LOTTERY / <=0.15u
    three_leg_core = evaluate_predictions_ticket_guardrails(
        [
            {"market": "team_total", "direction": "UNDER", "line": 24.5, "game_id": "BUF_LA"},
            {"market": "spread", "direction": "SIDE", "line": -2.5, "game_id": "GB_DET"},
            {"market": "longest_fg", "direction": "UNDER", "line": 48.5, "game_id": "KC_LAC"},
        ]
    )
    assert not three_leg_core["allowed"]
    assert any(v["rule_id"] == "CORE_PARLAY_TWO_LEG_CAP_BLOCK" for v in three_leg_core["violations"])

    three_leg_lottery = evaluate_predictions_ticket_guardrails(
        [
            {"market": "team_total", "direction": "UNDER", "line": 24.5, "game_id": "BUF_LA"},
            {"market": "spread", "direction": "SIDE", "line": -2.5, "game_id": "GB_DET"},
            {"market": "longest_fg", "direction": "UNDER", "line": 48.5, "game_id": "KC_LAC"},
        ],
        ticket_tier="LOTTERY",
        stake_units=0.10,
    )
    assert three_leg_lottery["allowed"]

    # T5 Dec 7 MNF contradictory script: Alt Total UNDER 54.5 + 3 WR Over legs in DAL_SEA
    t5_mnf = evaluate_predictions_ticket_guardrails(
        [
            {"market": "alt_total", "direction": "UNDER", "line": 54.5, "game_id": "DAL_SEA"},
            {"market": "wr_rec_yds", "direction": "OVER", "line": 80.0, "game_id": "DAL_SEA", "team": "DAL"},
            {"market": "wr_rec_yds", "direction": "OVER", "line": 50.0, "game_id": "DAL_SEA", "team": "DAL"},
            {"market": "wr_rec_yds", "direction": "OVER", "line": 6.5, "game_id": "DAL_SEA", "team": "SEA"},
        ],
        ticket_tier="LOTTERY",
        stake_units=0.10,
    )
    assert not t5_mnf["allowed"]
    assert any(v["rule_id"] == "CONTRADICTORY_SCRIPT_COMBO_BLOCK" for v in t5_mnf["violations"])


def test_predictions_approves_environment_superpower_tickets() -> None:
    res_fg = evaluate_predictions_ticket_guardrails(
        [{"market": "longest_fg", "direction": "UNDER", "line": 49.5, "game_id": "HOU_PIT"}]
    )
    assert res_fg["allowed"]
    assert res_fg["tier"] == "CORE_ENVIRONMENT_SUPERPOWER"

    res_car_tb = evaluate_predictions_ticket_guardrails(
        [
            {"market": "ml", "direction": "SIDE", "game_id": "CAR_TB", "team": "CAR"},
            {"market": "team_total", "direction": "UNDER", "line": 24.5, "game_id": "CAR_TB", "team": "TB"},
        ]
    )
    assert res_car_tb["allowed"]
    assert res_car_tb["tier"] == "CORE_ENVIRONMENT_SUPERPOWER"


def test_dfs_lineup_guardrails_reject_thanksgiving_w9_w13_and_post_surgery_leaks() -> None:
    bad_lineup = pd.DataFrame(
        [
            {"player": "M. Willis", "position": "QB", "salary": 5100, "team": "MIA", "opponent": "DET", "game_total": 41.0, "proj_rush_yds": 15.0},
            {"player": "J. Gibbs", "position": "RB", "salary": 9500, "team": "DET", "opponent": "MIA"},
            {"player": "E. Johnson", "position": "RB", "salary": 7200, "team": "KC", "opponent": "BUF"},
            {"player": "C. Lamb", "position": "WR", "salary": 8300, "team": "DAL", "opponent": "PHI"},
            {"player": "J. Addison", "position": "WR", "salary": 4600, "team": "MIN", "opponent": "CAR", "returning_from_injury": True, "expected_snap_pct": 0.41},
            {"player": "D. Cooper", "position": "WR", "salary": 3600, "team": "PHI", "opponent": "DAL", "route_participation": 0.30, "target_share": 0.06},
            {"player": "K. Raymond", "position": "WR", "salary": 3500, "team": "CHI", "opponent": "DET", "route_participation": 0.48, "target_share": 0.10},
            {"player": "B. Spann-Ford", "position": "TE", "salary": 3000, "team": "DAL", "opponent": "PHI", "is_blocking_te": True, "route_participation": 0.25, "target_share": 0.04},
            {"player": "Titans", "position": "DST", "salary": 2000, "team": "TEN", "opponent": "JAX", "opp_implied_total": 27.5},
        ]
    )
    res = evaluate_dfs_lineup_guardrails(bad_lineup)
    assert not res["allowed"]
    rule_ids = {v["rule_id"] for v in res["violations"]}
    assert "MAX_ONE_SUB_4K_PUNT_RULE" in rule_ids
    assert "BLOCKING_TE_AND_LOW_TARGET_SHARE_BLOCK" in rule_ids
    assert "CHEAP_QB_SHOOTOUT_ENV_RULE" in rule_ids
    assert "PUNT_DST_OPP_TOTAL_CAP" in rule_ids
    assert "POST_SURGERY_SNAP_CAP_BLOCK" in rule_ids


def test_milp_optimizer_enforces_w9_w13_guardrails_and_preserves_default() -> None:
    pool = pd.DataFrame(
        [
            {"player": "M. Willis", "position": "QB", "salary": 5100, "projection": 28.0, "team": "MIA", "opponent": "DET", "game_total": 41.0, "proj_rush_yds": 15.0},
            {"player": "J. Milton III", "position": "QB", "salary": 4600, "projection": 22.0, "team": "PHI", "opponent": "DAL", "game_total": 52.5, "proj_rush_yds": 20.0},
            {"player": "J. Gibbs", "position": "RB", "salary": 9500, "projection": 24.0, "team": "DET", "opponent": "MIA"},
            {"player": "E. Johnson", "position": "RB", "salary": 7200, "projection": 18.0, "team": "KC", "opponent": "BUF"},
            {"player": "O. Hampton", "position": "RB", "salary": 5600, "projection": 15.0, "team": "LAC", "opponent": "NE"},
            {"player": "D. Cooper", "position": "WR", "salary": 3600, "projection": 16.0, "team": "PHI", "opponent": "DAL", "route_participation": 0.30, "target_share": 0.06},
            {"player": "R. Flournoy", "position": "WR", "salary": 3800, "projection": 15.5, "team": "DAL", "opponent": "PHI", "route_participation": 0.70, "target_share": 0.088},
            {"player": "J. Addison", "position": "WR", "salary": 4600, "projection": 16.5, "team": "MIN", "opponent": "CAR", "returning_from_injury": True, "expected_snap_pct": 0.41},
            {"player": "Clean Punt WR", "position": "WR", "salary": 3900, "projection": 11.0, "team": "PHI", "opponent": "DAL", "route_participation": 0.78, "target_share": 0.16},
            {"player": "C. Lamb", "position": "WR", "salary": 8300, "projection": 22.0, "team": "DAL", "opponent": "PHI"},
            {"player": "A. St. Brown", "position": "WR", "salary": 7700, "projection": 20.5, "team": "DET", "opponent": "MIA"},
            {"player": "J. Meyers", "position": "WR", "salary": 4500, "projection": 13.0, "team": "JAX", "opponent": "TEN"},
            {"player": "J. Waddle", "position": "WR", "salary": 6100, "projection": 15.5, "team": "MIA", "opponent": "DET"},
            {"player": "B. Spann-Ford", "position": "TE", "salary": 3000, "projection": 14.0, "team": "DAL", "opponent": "PHI", "is_blocking_te": True, "route_participation": 0.25, "target_share": 0.04},
            {"player": "T. Warren", "position": "TE", "salary": 5200, "projection": 14.5, "team": "IND", "opponent": "NYG", "is_blocking_te": False, "route_participation": 0.85, "target_share": 0.24},
            {"player": "Titans", "position": "DST", "salary": 2000, "projection": 11.0, "team": "TEN", "opponent": "JAX", "opp_implied_total": 27.5},
            {"player": "Raiders", "position": "DST", "salary": 2300, "projection": 7.5, "team": "LV", "opponent": "CLE", "opp_implied_total": 19.5},
        ]
    )

    default_lineups = optimize_dfs_portfolio(pool, num_lineups=1, require_qb_stack=False)
    assert len(default_lineups) == 1

    guarded_lineups = optimize_dfs_portfolio(
        pool,
        num_lineups=1,
        require_qb_stack=True,
        enforce_w9_w13_guardrails=True,
    )
    assert len(guarded_lineups) == 1
    chosen = guarded_lineups[0]
    names = set(chosen["player"].tolist())
    assert "J. Milton III" in names
    assert "Raiders" in names
    assert "M. Willis" not in names
    assert "D. Cooper" not in names
    assert "R. Flournoy" not in names
    assert "J. Addison" not in names
    assert "B. Spann-Ford" not in names
    assert "Titans" not in names

    audit = evaluate_dfs_lineup_guardrails(chosen)
    assert audit["allowed"], audit["violations"]
