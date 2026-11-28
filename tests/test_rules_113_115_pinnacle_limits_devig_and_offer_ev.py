"""Tests for Rules 113-116: Pinnacle 4.09% prop hold & maxRiskStake caps,
two-way de-vig attribution, per-sport calibration & NHL/NBA shopping law,
DFS tournament overlap/duplication metrics, and Offer EV parity.
"""

from __future__ import annotations

from intelligence.engine.canonical_unified_engine import evaluate_play_on_canonical_spine
from intelligence.engine.unified_stack_orchestrator import evaluate_unified_stack_play
from intelligence.markets.pinnacle_prop_limits_and_offer_ev import (
    compute_prop_limit_aware_kelly_cap,
    devig_two_way_proportional,
    estimate_offer_ev_py,
    evaluate_dfs_tournament_portfolio_metrics,
    evaluate_sport_calibration_and_shopping_law,
)


def test_rule_113_pinnacle_prop_hold_and_limit_aware_kelly_cap():
    inside = compute_prop_limit_aware_kelly_cap("TOTAL_POINTS", raw_edge=0.03)
    assert inside["inside_sharp_hold_veto"] is True
    assert inside["effective_max_kelly"] == 0.0

    tight = compute_prop_limit_aware_kelly_cap("TOTAL_POINTS", raw_edge=0.06)
    wide = compute_prop_limit_aware_kelly_cap("TOTAL_REBOUNDS", raw_edge=0.06)
    assert tight["inferred_limit_usd"] == 250.0
    assert wide["inferred_limit_usd"] == 1000.0
    assert tight["effective_max_kelly"] == 0.0125
    assert wide["effective_max_kelly"] == 0.05

    stacked_tight = evaluate_unified_stack_play(
        game_id="2026_12_NE_LAC",
        matchup="NE @ LAC",
        market="PASS_TD",
        selection="Drake Maye OVER 1.5 Pass TDs",
        candidate_side="OVER",
        side_american=105.0,
        opp_american=-125.0,
        p_situational_raw=0.58,
        p_sit_low_90=0.54,
        p_sit_high_90=0.62,
        prop_limit_usd=250.0,
    )
    assert stacked_tight["kelly_fraction"] <= 0.0125


def test_rules_114_and_116_devig_persport_and_single_book_shopping():
    dv = devig_two_way_proportional(-110, -110)
    assert abs(dv["fair"] - 0.5) < 1e-6
    assert abs(dv["hold"] - 0.047619) < 1e-4

    raw_violation = evaluate_sport_calibration_and_shopping_law(
        "NFL", scored_against_raw_implied=True
    )
    assert raw_violation["blocked"] is True
    assert "RULE_114_DEVIGGED_FAIR_ATTRIBUTION_AND_PERSPORT_CALIBRATION_VETO" in raw_violation["vetoes"]

    nhl_1book = evaluate_sport_calibration_and_shopping_law("NHL", books_shopped_count=1)
    nhl_12book = evaluate_sport_calibration_and_shopping_law("NHL", books_shopped_count=12)
    ncaaf_1book = evaluate_sport_calibration_and_shopping_law("NCAAF", books_shopped_count=1)
    assert nhl_1book["blocked"] is True
    assert nhl_12book["blocked"] is False
    assert ncaaf_1book["blocked"] is False


def test_rule_115_dfs_tournament_portfolio_overlap_and_duplication():
    lu_a = [{"id": f"p{i}", "proj": 16.0, "own": 10.0} for i in range(8)]
    lu_b_clone = [{"id": f"p{i}", "proj": 16.0, "own": 10.0} for i in range(7)] + [
        {"id": "p99", "proj": 14.0, "own": 5.0}
    ]
    bad = evaluate_dfs_tournament_portfolio_metrics([lu_a, lu_b_clone], max_allowed_overlap=6)
    assert bad["max_observed_overlap"] == 7
    assert bad["overlap_compliant"] is False
    assert "RULE_115_DFS_PORTFOLIO_MAX_OVERLAP_EXCEEDED_VETO" in bad["vetoes"]

    lu_c_diverse = [{"id": f"q{i}", "proj": 15.5, "own": 8.0} for i in range(8)]
    good = evaluate_dfs_tournament_portfolio_metrics([lu_a, lu_c_diverse], max_allowed_overlap=6)
    assert good["overlap_compliant"] is True
    assert good["lineup_metrics"][0]["ceiling_p99"] > good["lineup_metrics"][0]["median_points"]


def test_offer_ev_python_ts_parity_and_canonical_spine_rules_113_116():
    assert estimate_offer_ev_py("Bet $5, get a bonus") is None
    assert estimate_offer_ev_py("$500 bonus, rollover applies") is None
    assert estimate_offer_ev_py("$500 bonus: no deposit rollover, wagering requirements apply to bonus") is None
    assert estimate_offer_ev_py("$500 bonus: deposit 0x rollover, wagering requirements apply to bonus") is None
    welcome = estimate_offer_ev_py("$1,000 welcome bonus, no rollover")
    assert welcome is not None and welcome["rollover"] == 0 and welcome["ev_per_100"] == 100.0 and welcome["verdict"] == "take"
    roll14 = estimate_offer_ev_py("$500 bonus, 14.0x rollover")
    assert roll14 is not None and roll14["rollover"] == 14 and roll14["ev_per_100"] <= 0.0 and roll14["verdict"] == "avoid"
    casino35 = estimate_offer_ev_py("$2,000 casino bonus, rollover 35x")
    assert casino35 is not None and casino35["hold_used"] == 0.045 and casino35["ev_per_100"] == -87.5
    dep_qual = estimate_offer_ev_py("Deposit $500 to get a $100 bonus")
    assert dep_qual is not None and dep_qual["bonus_usd"] == 100.0
    dep_range = estimate_offer_ev_py("Deposit between $10 and $1,000 to get a $100 bonus")
    assert dep_range is not None and dep_range["bonus_usd"] == 100.0
    wager_after = estimate_offer_ev_py("$500 bonus, wager 35x")
    assert wager_after is not None and wager_after["rollover"] == 35 and wager_after["verdict"] == "avoid"
    multi_roll = estimate_offer_ev_py("$500 bonus: deposit 0x rollover, bonus 20x rollover")
    assert multi_roll is not None and multi_roll["rollover"] == 20 and multi_roll["verdict"] == "avoid"
    adj_bonus_roll = estimate_offer_ev_py("$500 bonus: deposit 0x rollover, 20x bonus rollover")
    assert adj_bonus_roll is not None and adj_bonus_roll["rollover"] == 20 and adj_bonus_roll["verdict"] == "avoid"
    casino_adj_roll = estimate_offer_ev_py("$2,000 bonus, 35x casino rollover")
    assert casino_adj_roll is not None and casino_adj_roll["rollover"] == 35 and casino_adj_roll["ev_per_100"] == -87.5
    free_bet_cash_win = estimate_offer_ev_py("$100 free bet, winnings paid in cash, no rollover")
    assert (
        free_bet_cash_win is not None
        and free_bet_cash_win["rollover"] == 0
        and free_bet_cash_win["ev_per_100"] == 70.0
        and free_bet_cash_win["verdict"] == "take-if-cash"
        and "70 % free-play conversion" in free_bet_cash_win["note"]
    )
    casino_half_up = estimate_offer_ev_py("$100 casino bonus, 0.5x rollover")
    assert casino_half_up is not None and casino_half_up["ev_per_100"] == 67.75
    suffix_qual = estimate_offer_ev_py("$50 bonus with a $100 deposit")
    assert suffix_qual is not None and suffix_qual["bonus_usd"] == 50

    from intelligence.engine import evaluate_v6_calibrated_fusion_and_prop_guard

    neg_edge_prop = evaluate_v6_calibrated_fusion_and_prop_guard(
        p_market_shin=0.58,
        p_dist_raw=0.45,
        fusion_weight=0.35,
        starter_confirmed=True,
        market_family="SPORTSBOOK_TWO_WAY",
        settled_boxscore_n=100,
        prop_hold=0.045,
    )
    assert "RULE_113_PROP_EDGE_INSIDE_PINNACLE_409_HOLD" in neg_edge_prop["vetoes"]

    blocked = evaluate_play_on_canonical_spine({
        "game_id": "2026_12_NE_LAC",
        "matchup": "NE @ LAC",
        "away_team": "NE",
        "home_team": "LAC",
        "market": "REC_YDS",
        "selection": "Ladd McConkey OVER 62.5 Rec Yds",
        "candidate_side": "OVER",
        "p_situational_raw": 0.57,
        "prop_edge_inside_sharp_hold_veto": True,
        "raw_implied_or_blended_sport_violation": True,
        "dfs_portfolio_overlap_violation": True,
        "single_book_unshopped_nhl_nba_veto": True,
    })
    assert blocked["approved"] is False
    vetoes = blocked["vetoes"]
    assert "RULE_113_PINNACLE_PROP_HOLD_409_AND_MAX_RISK_STAKE_VETO" in vetoes
    assert "RULE_114_DEVIGGED_FAIR_ATTRIBUTION_AND_PERSPORT_CALIBRATION_VETO" in vetoes
    assert "RULE_115_DFS_PORTFOLIO_MAX_OVERLAP_EXCEEDED_VETO" in vetoes
    assert "RULE_116_SINGLE_BOOK_UNSHOPPED_NHL_NBA_VETO" in vetoes

