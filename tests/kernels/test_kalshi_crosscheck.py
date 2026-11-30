"""Tests for the Kalshi audit-only moneyline cross-check."""
from __future__ import annotations

import pytest

from scripts.ops.kalshi_crosscheck import crosscheck, resolve_game, self_test

MARKETS = [
    {"ticker": "KXNFLGAME-26DEC07DALSEA-SEA", "event_ticker": "KXNFLGAME-26DEC07DALSEA", "created_time": "2026-11-24T05:00:00Z",
     "yes_bid_dollars": "0.72", "yes_ask_dollars": "0.74"},
    {"ticker": "KXNFLGAME-26DEC07DALSEA-DAL", "event_ticker": "KXNFLGAME-26DEC07DALSEA", "created_time": "2026-11-24T05:00:00Z",
     "yes_bid_dollars": "0.26", "yes_ask_dollars": "0.28"},
]


def test_self_test_passes():
    assert self_test()["passes"] is True


def test_devig_and_agreement():
    r = crosscheck(MARKETS, "DAL", "SEA", 0.73)
    assert r["resolved"] is True
    assert r["home_prob_devig"] == pytest.approx(0.73)
    assert r["verdict"] == "AGREES"
    assert r["market_weight"] == 0.0
    assert r["publish_blocked"] is False


def test_divergence_flags_review_but_never_blocks():
    r = crosscheck(MARKETS, "DAL", "SEA", 0.30)
    assert r["verdict"] == "REVIEW"
    assert r["abs_delta"] > r["threshold"]
    assert r["publish_blocked"] is False


def test_cross_game_teams_do_not_pair():
    stray = {"ticker": "KXNFLGAME-26DEC06CINCLE-CIN", "event_ticker": "KXNFLGAME-26DEC06CINCLE",
             "created_time": "2026-11-24T06:00:00Z", "yes_bid_dollars": "0.74", "yes_ask_dollars": "0.76"}
    r = resolve_game(MARKETS + [stray], "NO", "CIN")
    assert r["resolved"] is False and r["reason"] == "NO_MATCHING_CONTRACT"


def test_unknown_team_fail_closed():
    r = resolve_game(MARKETS, "XXX", "SEA")
    assert r["resolved"] is False
    assert r["reason"] == "UNKNOWN_TEAM"


def test_no_contract_fail_closed():
    r = resolve_game(MARKETS, "NYG", "IND")
    assert r["resolved"] is False
    assert r["reason"] == "NO_MATCHING_CONTRACT"
