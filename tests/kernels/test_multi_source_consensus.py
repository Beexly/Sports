"""Tests for multi-source price consensus (Kalshi + DraftKings via ESPN)."""
from __future__ import annotations

import pytest

from scripts.ops.multi_source_consensus import consensus

M = [
    {"ticker": "KXNFLGAME-26DEC07DALSEA-SEA", "event_ticker": "KXNFLGAME-26DEC07DALSEA",
     "created_time": "2026-11-24T05:00:00Z", "yes_bid_dollars": "0.72", "yes_ask_dollars": "0.74"},
    {"ticker": "KXNFLGAME-26DEC07DALSEA-DAL", "event_ticker": "KXNFLGAME-26DEC07DALSEA",
     "created_time": "2026-11-24T05:00:00Z", "yes_bid_dollars": "0.26", "yes_ask_dollars": "0.28"},
]


def board(home_odds: str, away_odds: str) -> dict:
    return {"events": [{"competitions": [{
        "competitors": [
            {"homeAway": "away", "team": {"abbreviation": "DAL"}},
            {"homeAway": "home", "team": {"abbreviation": "SEA"}},
        ],
        "odds": [{"moneyline": {"home": {"close": {"odds": home_odds}},
                                 "away": {"close": {"odds": away_odds}}}}],
    }]}]}


def test_two_sources_agree():
    r = consensus("DAL", "SEA", 0.73, M, board("-320", "+260"))
    assert r["n_sources"] == 2 and r["verdict"] == "AGREES"
    assert r["market_weight"] == 0.0 and r["publish_blocked"] is False


def test_model_divergence_review():
    r = consensus("DAL", "SEA", 0.20, M, board("-320", "+260"))
    assert r["verdict"] == "REVIEW" and "MODEL_DIVERGENCE" in r["reasons"]


def test_single_source_unverified():
    r = consensus("DAL", "SEA", 0.73, M, {})
    assert r["verdict"] == "UNVERIFIED" and "INSUFFICIENT_INDEPENDENT_SOURCES" in r["reasons"]


def test_source_disagreement_detected():
    r = consensus("DAL", "SEA", 0.73, M, board("-1200", "+750"))
    assert "SOURCES_DISAGREE" in r["reasons"] and r["verdict"] == "REVIEW"


def test_cross_game_kalshi_excluded():
    stray = {"ticker": "KXNFLGAME-26DEC06CINCLE-CIN", "event_ticker": "KXNFLGAME-26DEC06CINCLE",
             "created_time": "2026-11-24T06:00:00Z", "yes_bid_dollars": "0.74", "yes_ask_dollars": "0.76"}
    r = consensus("NO", "CIN", 0.75, M + [stray], {})
    assert r["n_sources"] == 0 and r["verdict"] == "UNVERIFIED"


def test_self_test_passes():
    from scripts.ops.multi_source_consensus import self_test
    assert self_test()["passes"] is True
