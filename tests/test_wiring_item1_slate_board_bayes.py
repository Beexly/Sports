"""Tests for WIRING-ORDER Item 1: matchup-first priors, real ingested_signals,
market price-check entered LAST (weight=0.05, cap=0.08), and explicit
'no signal edge - market only' labeling when a candidate equals the de-vigged line.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INTELLIGENCE = ROOT / "intelligence"
for p in (str(INTELLIGENCE), str(INTELLIGENCE / "qb-behavior" / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from reasoning.bayes import (
    MARKET_CHECK_WEIGHT_CAP,
    MARKET_CHECK_WEIGHT_DEFAULT,
    correlated_update,
    market_price_check,
)
from reasoning.signals import MarketPrior, Signal
from reasoning_engine.run_game import reason_game


def test_market_price_check_enters_last_and_clamps_to_cap():
    mc = market_price_check(engine_posterior=0.62, market_devig_prob=0.50, weight=0.50)
    assert mc["entered_last"] is True
    assert mc["weight_cap"] == MARKET_CHECK_WEIGHT_CAP == 0.08
    assert mc["weight_applied"] == 0.08
    # Blend stays near engine posterior (0.62) rather than snapping to 0.50
    assert 0.60 < mc["post_market_posterior"] < 0.62


def test_correlated_update_records_contributions_and_market_last():
    prior = MarketPrior(
        hypothesis="BUF@KC home win",
        prior=0.58,
        source="engine_matchup:BUF@KC",
        prior_origin="engine_matchup",
        market_devig_prob=0.51,
        market_source="espn-inline DraftKings -105/-105 de-vig",
        market_weight=MARKET_CHECK_WEIGHT_DEFAULT,
    )
    sigs = [
        Signal(
            domain="on_field",
            metric="pass_epa_per_play_edge",
            subject="KC vs BUF",
            direction="supports",
            hypothesis="BUF@KC home win",
            likelihood_ratio=1.15,
            verification="MEASURED",
            value=0.08,
            source="coaching/data/play_by_play_2026.parquet",
        )
    ]
    u = correlated_update(prior, sigs)
    assert u.prior_origin == "engine_matchup"
    assert len(u.signal_contributions) == 1
    assert u.signal_contributions[0]["metric"] == "pass_epa_per_play_edge"
    assert u.signal_contributions[0]["log_odds_shift"] > 0
    assert u.market_check is not None
    assert u.market_check["entered_last"] is True
    assert u.market_check["weight_applied"] == 0.05
    assert abs(u.posterior - 0.51) > 0.05
    assert u.edge_label == "signal_backed"


def test_no_signal_edge_market_only_label_when_equal_to_devig():
    prior = MarketPrior(
        hypothesis="NYJ@CLE home win",
        prior=0.45,
        source="espn-inline DraftKings +120/-140 de-vig",
        prior_origin="market_devig",
        market_devig_prob=0.45,
        market_weight=1.0,
    )
    u = correlated_update(prior, [])
    assert u.posterior == 0.45
    assert u.edge_label == "no signal edge \u2014 market only"


def test_reason_game_passes_signals_and_exposes_contributions():
    mp = [
        MarketPrior(hypothesis="PIT@CLE home win", prior=0.41, source="test-market"),
        MarketPrior(hypothesis="PIT@CLE away win", prior=0.59, source="test-market"),
    ]
    doc = reason_game(home="CLE", away="PIT", week=4, season=2026, market_priors=mp)
    rb = doc["ranked_board"]
    assert rb["engine_prior_meta"]["origin"] == "engine_matchup"
    ml = next(c for c in rb["candidates"] if c["play"] == "MONEYLINE")
    assert ml["engine_prior_home"] != ml["market_devig_home"]
    assert ml["posterior_home"] != ml["market_devig_home"]
    assert len(ml["signal_contributions"]) > 0
    assert ml["market_price_check_home"]["entered_last"] is True
    assert ml["market_price_check_home"]["weight_applied"] == 0.05
