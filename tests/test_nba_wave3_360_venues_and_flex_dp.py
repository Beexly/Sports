#!/usr/bin/env python3
"""
Tests for Wave 3 NBA 360 Multi-Venue Spine, Draftables Verification, CRC Sheaf H^1,
V59 Pick'em Flex DP (PUSH_VOID_DOWNGRADE), and Optimizer/Scanner Wiring (w3-s01).
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import math
from pathlib import Path
import sys
from typing import Any, Dict, List

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.nba.nba_360_multi_venue_spine import (  # noqa: E402
    DK_NBA_LEAGUE_ID,
    PUSH_VOID_DOWNGRADE_MODE,
    check_nba_venue_sheaf_consistency,
    evaluate_crc_sheaf_h1_consistency,
    evaluate_nba_integer_line_flex_ev,
    merge_dk_draftables_into_pool,
    parse_actionnetwork_nba_splits,
    parse_dk_nba_42648_360_markets,
    parse_dk_nba_draftables,
    parse_kalshi_nba_markets_batch,
    parse_kalshi_nba_orderbook,
)
from intelligence.nba.dfs.nba_dk_classic_and_showdown_optimizer import (  # noqa: E402
    optimize_dk_nba_classic_portfolio,
    optimize_dk_nba_showdown_portfolio,
)
from scripts.ops.gse_ev_pickem_scanner import build_ev_opportunities  # noqa: E402


# ---------------------------------------------------------------------------
# 1. DraftKings NBA League 42648 360 Markets
# ---------------------------------------------------------------------------


def test_dk_42648_360_markets_open_line_move_and_devig() -> None:
    payload = {
        "events": [{"id": "ev1", "name": "BOS @ NYK"}],
        "markets": [
            {"id": "m_spread", "eventId": "ev1", "name": "Spread", "open_line": -4.5},
            {"id": "m_total", "eventId": "ev1", "name": "Total"},
        ],
        "selections": [
            {"marketId": "m_spread", "label": "BOS -6.0", "points": -6.0, "displayOdds": {"american": "-112"}},
            {"marketId": "m_spread", "label": "NYK +6.0", "points": 6.0, "displayOdds": {"american": "-108"}},
            {"marketId": "m_total", "label": "Over 224.5", "points": 224.5, "displayOdds": {"american": "-115"}},
            {"marketId": "m_total", "label": "Under 224.5", "points": 224.5, "displayOdds": {"american": "-105"}},
        ],
    }
    rows = parse_dk_nba_42648_360_markets(payload, open_lines={"ev1:Total": 222.0})
    assert len(rows) == 2

    spread_row = rows[0]
    assert spread_row["league_id"] == DK_NBA_LEAGUE_ID == 42648
    assert spread_row["open_line"] == -4.5
    assert spread_row["line"] == -6.0
    assert spread_row["line_move"] == pytest.approx(-1.5, abs=1e-6)
    assert spread_row["fair_prob_a"] + spread_row["fair_prob_b"] == pytest.approx(1.0, abs=1e-5)
    assert spread_row["vig_pct"] > 0.0

    total_row = rows[1]
    assert total_row["open_line"] == 222.0
    assert total_row["line"] == 224.5
    assert total_row["line_move"] == pytest.approx(2.5, abs=1e-6)
    assert total_row["fair_prob_a"] > total_row["fair_prob_b"]


# ---------------------------------------------------------------------------
# 2. Real DraftKings Classic/Showdown Draftables Verification
# ---------------------------------------------------------------------------


def test_dk_draftables_verified_true_and_false_never_faked() -> None:
    empty_res = parse_dk_nba_draftables(None, draft_group_id=101, mode="classic")
    assert empty_res["dk_draftables_verified"] is False
    assert empty_res["players_count"] == 0

    zero_sal_res = parse_dk_nba_draftables(
        {"draftables": [{"displayName": "Bad Row", "salary": 0, "teamAbbreviation": "BOS"}]},
        draft_group_id=101,
    )
    assert zero_sal_res["dk_draftables_verified"] is False

    real_payload = {
        "draftables": [
            {
                "draftableId": 1001,
                "playerDkId": 5001,
                "displayName": "Jayson Tatum",
                "position": "SF/PF",
                "teamAbbreviation": "BOS",
                "salary": 9800,
                "rosterSlotId": 460,
                "status": "None",
                "competition": {"competitionId": "g1", "startTime": "2026-12-04T00:00:00Z"},
            },
            {
                "draftableId": 1002,
                "playerDkId": 5001,
                "displayName": "Jayson Tatum",
                "position": "CPT",
                "teamAbbreviation": "BOS",
                "salary": 14700,
                "rosterSlotId": 511,
                "status": "None",
                "competition": {"competitionId": "g1", "startTime": "2026-12-04T00:00:00Z"},
            },
        ]
    }
    real_res = parse_dk_nba_draftables(real_payload, draft_group_id=101, mode="showdown")
    assert real_res["dk_draftables_verified"] is True
    assert real_res["players_count"] == 1
    assert real_res["players"][0]["salary"] == 9800
    assert real_res["players"][0]["cpt_salary"] == 14700

    pool = [{"player": "Jayson Tatum", "team": "BOS", "salary": 8000}]
    merged_ok, ok_flag = merge_dk_draftables_into_pool(pool, real_res)
    assert ok_flag is True
    assert merged_ok[0]["salary"] == 9800
    assert merged_ok[0]["dk_draftables_verified"] is True

    merged_no, no_flag = merge_dk_draftables_into_pool(pool, empty_res)
    assert no_flag is False
    assert merged_no[0]["salary"] == 8000
    assert merged_no[0]["dk_draftables_verified"] is False


# ---------------------------------------------------------------------------
# 3. ActionNetwork Splits & RLM
# ---------------------------------------------------------------------------


def test_actionnetwork_nba_splits_and_rlm_flag() -> None:
    payload = {
        "games": [
            {
                "id": 9001,
                "away_team_id": 1,
                "home_team_id": 2,
                "teams": [{"id": 1, "abbr": "LAL"}, {"id": 2, "abbr": "BOS"}],
                "markets": {
                    "15": {
                        "event": {
                            "spread": [
                                {
                                    "side": "away",
                                    "value": 5.5,
                                    "open_line": 4.0,
                                    "odds": -110,
                                    "bet_info": {"tickets": {"percent": 72}, "money": {"percent": 41}},
                                },
                                {
                                    "side": "home",
                                    "value": -5.5,
                                    "open_line": -4.0,
                                    "odds": -110,
                                    "bet_info": {"tickets": {"percent": 28}, "money": {"percent": 59}},
                                },
                            ]
                        }
                    }
                },
            }
        ]
    }
    splits = parse_actionnetwork_nba_splits(payload)
    assert len(splits) == 2
    away_s, home_s = splits[0], splits[1]
    assert away_s["public_ticket_pct"] == 72.0
    assert away_s["public_money_pct"] == 41.0
    assert away_s["rlm_flag"] is True  # 72% public tickets on away, yet line moved +1.5 against away
    assert home_s["sharp_divergence_flag"] is True  # 59% money vs 28% tickets
    assert home_s["rlm_flag"] is True


# ---------------------------------------------------------------------------
# 4. Kalshi KXNBAGAME / KXNBASPREAD / KXNBATOTAL Orderbook Ladders
# ---------------------------------------------------------------------------


def test_kalshi_nba_orderbook_ladder_bid_ask_mid() -> None:
    ob_game = {
        "orderbook": {
            "yes": [[52, 100], [54, 50]],
            "no": [[42, 80], [44, 40]],
        }
    }
    parsed = parse_kalshi_nba_orderbook(
        ob_game,
        ticker="KXNBAGAME-26DEC04BOSNYK-BOS",
        series_ticker="KXNBAGAME",
    )
    assert parsed["ok"] is True
    assert parsed["series_ticker"] == "KXNBAGAME"
    assert parsed["bid"] == pytest.approx(0.54, abs=1e-6)
    assert parsed["ask"] == pytest.approx(0.56, abs=1e-6)  # 1.0 - 0.44
    assert parsed["mid_prob"] == pytest.approx(0.55, abs=1e-6)
    assert parsed["bid_depth"] == 150
    assert parsed["ask_depth"] == 120

    batch = parse_kalshi_nba_markets_batch(
        [
            {"ticker": "KXNBASPREAD-26DEC04-BOS4", "series_ticker": "KXNBASPREAD", "title": "BOS -4.5"},
            {"ticker": "KXNBATOTAL-26DEC04-224", "series_ticker": "KXNBATOTAL", "title": "Over 224.5"},
        ],
        {
            "KXNBASPREAD-26DEC04-BOS4": {"orderbook": {"yes": [[48, 20]], "no": [[48, 25]]}},
            "KXNBATOTAL-26DEC04-224": {"orderbook": {"yes": [[50, 30]], "no": [[46, 30]]}},
        },
    )
    assert len(batch) == 2
    assert batch[0]["mid_prob"] == pytest.approx(0.50, abs=1e-6)
    assert batch[1]["mid_prob"] == pytest.approx(0.52, abs=1e-6)


# ---------------------------------------------------------------------------
# 5. CRC Sheaf H^1 Cohomological Consistency Gate
# ---------------------------------------------------------------------------


def test_crc_sheaf_h1_all_four_classifications() -> None:
    # 1. Consistent
    res_ok = check_nba_venue_sheaf_consistency(
        {"Pinnacle": 0.56, "DraftKings": 0.56, "Kalshi": 0.56},
        reference_prob=0.56,
    )
    assert res_ok["consistency_class"] == "consistent"
    assert res_ok["passed"] is True
    assert res_ok["dim_H1"] > 0

    # 2. Statistical (tree graph with disagreement, zero holonomy)
    res_stat = evaluate_crc_sheaf_h1_consistency(
        ["Pinnacle", "DraftKings", "Kalshi"],
        [("Pinnacle", "DraftKings", 0.0), ("DraftKings", "Kalshi", 0.0)],
        {"Pinnacle": [0.58, 0.42], "DraftKings": [0.58, 0.42], "Kalshi": [0.46, 0.54]},
        d=2,
        energy_tol=1e-3,
    )
    assert res_stat["consistency_class"] == "statistical"
    assert res_stat["holonomy_flag"] is False
    assert res_stat["passed"] is False

    # 3. Structural (non-zero SO(2) cycle holonomy on triangle)
    res_struct = evaluate_crc_sheaf_h1_consistency(
        ["A", "B", "C"],
        [("A", "B", 0.0), ("B", "C", 0.0), ("C", "A", math.pi / 3.0)],
        {"A": [1.0, 0.0], "B": [1.0, 0.0], "C": [1.0, 0.0]},
        d=2,
        energy_tol=1e-4,
    )
    assert res_struct["consistency_class"] == "structural"
    assert res_struct["holonomy_flag"] is True
    assert res_struct["bad_cycles_count"] >= 1

    # 4. Self-consistent wrong vs ledger
    res_ledger = check_nba_venue_sheaf_consistency(
        {"Pinnacle": 0.52, "DraftKings": 0.52, "Kalshi": 0.52},
        reference_prob=0.64,
        energy_tol=1e-3,
        mismatch_tol=1e-3,
    )
    assert res_ledger["consistency_class"] == "self_consistent_wrong_vs_ledger"
    assert res_ledger["energy"] < 1e-6
    assert res_ledger["grounding_mismatch"] > 1e-3


# ---------------------------------------------------------------------------
# 6. V59 Exact Multinomial Pick'em Flex DP (PUSH_VOID_DOWNGRADE)
# ---------------------------------------------------------------------------


def test_v59_flex_dp_push_void_downgrade_on_integer_nba_lines() -> None:
    int_legs = [
        {
            "stat_key": "pts",
            "soft_line": 24.0,
            "sharp_line": 24.5,
            "direction": "OVER",
            "sharp_fair_over_prob": 0.56,
            "p_dnp_reboot": 0.01,
        }
        for _ in range(5)
    ]
    res5 = evaluate_nba_integer_line_flex_ev(int_legs, slip_type="5_flex")
    assert res5["push_void_downgrade_mode"] == PUSH_VOID_DOWNGRADE_MODE == "PUSH_VOID_DOWNGRADE"
    assert res5["integer_line_legs_count"] == 5
    assert res5["push_or_reboot_downgrade_prob"] > 0.05
    assert res5["exact_slip_roi_pct"] != res5["naive_binomial_roi_pct"]

    res6 = evaluate_nba_integer_line_flex_ev(int_legs + [int_legs[0]], slip_type="6_flex")
    assert res6["push_void_downgrade_mode"] == "PUSH_VOID_DOWNGRADE"
    assert res6["integer_line_legs_count"] == 6
    assert res6["push_or_reboot_downgrade_prob"] > 0.05


# ---------------------------------------------------------------------------
# 7. Optimizer & Scanner Wiring Tests
# ---------------------------------------------------------------------------


def _sample_nba_dfs_pool() -> List[Dict[str, Any]]:
    specs = [
        ("P1", "PG", "BOS", "NYK", "G1", 9200, 44.0),
        ("P2", "SG", "BOS", "NYK", "G1", 7400, 35.0),
        ("P3", "SF", "BOS", "NYK", "G1", 6600, 31.0),
        ("P4", "PF", "NYK", "BOS", "G1", 8100, 38.0),
        ("P5", "C", "NYK", "BOS", "G1", 7200, 34.0),
        ("P6", "PG/SG", "LAL", "DEN", "G2", 8600, 41.0),
        ("P7", "SF/PF", "LAL", "DEN", "G2", 5200, 26.0),
        ("P8", "C", "DEN", "LAL", "G2", 4800, 25.0),
        ("P9", "SG/SF", "DEN", "LAL", "G2", 4400, 22.0),
        ("P10", "PF/C", "LAL", "DEN", "G2", 4100, 20.0),
    ]
    return [
        {
            "player_id": nm,
            "player": nm,
            "position": pos,
            "team": tm,
            "opponent": opp,
            "game_id": gid,
            "salary": sal,
            "cpt_salary": int(round(sal * 1.5)),
            "raw_projection": proj,
            "projection": proj,
            "expected_minutes": 30.0,
            "status": "ACTIVE",
        }
        for nm, pos, tm, opp, gid, sal, proj in specs
    ]


def test_optimizer_wires_real_dk_draftables_and_propagates_verified_flag() -> None:
    pool = _sample_nba_dfs_pool()

    # Without real DK draftables -> strictly False
    res_unverified = optimize_dk_nba_classic_portfolio(
        pool,
        n_lineups=1,
        n_worlds=200,
        n_field_lineups=20,
        apply_tweedie_shrinkage=False,
    )
    assert res_unverified["dk_draftables_verified"] is False
    assert res_unverified["constraints_verified"]["dk_draftables_verified"] is False

    # With real DK draftables -> strictly True and updated salary applied
    dk_payload = {
        "draftables": [
            {
                "draftableId": 100 + idx,
                "playerDkId": 200 + idx,
                "displayName": p["player"],
                "position": p["position"],
                "teamAbbreviation": p["team"],
                "salary": p["salary"] - 200,
                "rosterSlotId": 458,
                "status": "None",
            }
            for idx, p in enumerate(pool)
        ]
    }
    res_verified = optimize_dk_nba_classic_portfolio(
        pool,
        n_lineups=1,
        n_worlds=200,
        n_field_lineups=20,
        apply_tweedie_shrinkage=False,
        dk_draftables_payload=dk_payload,
    )
    assert res_verified["dk_draftables_verified"] is True
    assert res_verified["constraints_verified"]["dk_draftables_verified"] is True

    sd_pool = [p for p in pool if p["game_id"] == "G1"] + [
        {
            "player_id": "P11",
            "player": "P11",
            "position": "SG",
            "team": "NYK",
            "opponent": "BOS",
            "game_id": "G1",
            "salary": 4500,
            "cpt_salary": 6750,
            "raw_projection": 21.0,
            "projection": 21.0,
            "expected_minutes": 24.0,
            "status": "ACTIVE",
        }
    ]
    sd_unverified = optimize_dk_nba_showdown_portfolio(
        sd_pool,
        n_lineups=1,
        n_worlds=200,
        n_field_lineups=20,
        apply_tweedie_shrinkage=False,
    )
    assert sd_unverified["dk_draftables_verified"] is False


def test_scanner_wires_v59_flex_dp_and_crc_sheaf_h1_for_nba() -> None:
    now = datetime(2026, 12, 4, 18, 0, 0, tzinfo=timezone.utc)
    future_iso = (now + timedelta(hours=3)).isoformat()
    fresh_iso = (now - timedelta(minutes=2)).isoformat()

    pp_rows = [
        {
            "book": "PrizePicks",
            "sport": "NBA",
            "player_name": "Jalen Brunson",
            "player_key": "jalen brunson",
            "team": "NYK",
            "position": "PG",
            "stat_display": "Points",
            "stat_key": "pts",
            "line": 25.0,
            "start_time": future_iso,
            "updated_at": fresh_iso,
            "snapshot_fetched_at": fresh_iso,
        }
    ]
    pinnacle_lookup = {
        ("NBA", "jalen brunson", "pts"): {
            "sport": "NBA",
            "player_name": "Jalen Brunson",
            "stat_display": "Points",
            "line": 26.5,
            "fair_over_prob": 0.56,
            "fair_under_prob": 0.44,
            "over_american": -125,
            "under_american": -102,
            "matchup_id": 777,
            "start_time": future_iso,
            "updated_at": fresh_iso,
        }
    }
    # Without >= 3 external venues, scanner must NOT fabricate a 2-node tree
    board_2node = build_ev_opportunities(
        pp_rows,
        [],
        pinnacle_lookup=pinnacle_lookup,
        now=now,
        require_fresh_minutes=15,
        sharp_only=True,
        min_ev_5flex_pct=3.0,
        nba_excluded_players=set(),
    )
    assert len(board_2node["edges"]) == 1
    assert board_2node["edges"][0]["sheaf_consistency_class"] == "INSUFFICIENT_VENUES_LT_3"
    assert board_2node["edges"][0]["sheaf_h1_dim"] == 0

    # With >= 3 real venues (Pinnacle + DraftKings_42648 + ActionNetwork + Kalshi), real Sheaf H^1 runs
    board = build_ev_opportunities(
        pp_rows,
        [],
        pinnacle_lookup=pinnacle_lookup,
        now=now,
        require_fresh_minutes=15,
        sharp_only=True,
        min_ev_5flex_pct=3.0,
        nba_excluded_players=set(),
        nba_venue_probs={
            "NYK": {
                "DraftKings_42648": 0.562,
                "ActionNetwork": 0.555,
                "Kalshi": 0.558,
            }
        },
    )
    assert len(board["edges"]) == 1
    edge = board["edges"][0]
    assert edge["flex_dp_mode"] == "PUSH_VOID_DOWNGRADE"
    assert edge["is_integer_line"] is True
    assert "exact_5flex_slip_roi_pct" in edge
    assert "exact_6flex_slip_roi_pct" in edge
    assert edge["push_or_reboot_downgrade_prob"] > 0.05
    assert edge["sheaf_venues_count"] >= 3
    assert edge["sheaf_h1_dim"] >= 1
    assert edge["sheaf_consistency_class"] in {
        "consistent",
        "statistical",
        "structural",
        "self_consistent_wrong_vs_ledger",
    }
    assert isinstance(edge["sheaf_h1_dim"], int)
    assert isinstance(edge["sheaf_energy"], float)
