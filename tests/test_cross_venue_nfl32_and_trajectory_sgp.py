"""Tests for NFL-32 / 96h cross-venue filtering and US20240202391A1 trajectory-counted SGP pricing."""
from __future__ import annotations

import numpy as np
import pytest

from intelligence.markets.cross_venue_ladder_join import NFL_32_TEAMS, match_cross_venue_ladder_pairs
from intelligence.markets.hurdle_yardage_and_sgp_copula import (
    SgpLegSpec,
    evaluate_sgp_from_trajectory_worlds,
)


def test_cross_venue_rejects_ncaaf_and_stale_horizon() -> None:
    assert len(NFL_32_TEAMS) == 32
    kalshi = [
        {
            "away_team": "BUF",
            "home_team": "PIT",
            "game_date_utc": "2026-11-29",
            "quoted_team": "PIT",
            "quoted_line": 3.0,
            "p_yes": 0.52,
            "ts": 1000.0,
            "kickoff_ts": 1000.0 + 48 * 3600,
        },
    ]
    poly = [
        {
            "away_team": "ALA",
            "home_team": "AUB",
            "game_date_utc": "2026-11-28",
            "quoted_team": "ALA",
            "quoted_line": -6.5,
            "p_yes": 0.51,
            "ts": 1000.0,
            "kickoff_ts": 1000.0 + 24 * 3600,
        },
        {
            "away_team": "DAL",
            "home_team": "NYG",
            "game_date_utc": "2026-12-10",
            "quoted_team": "DAL",
            "quoted_line": -3.5,
            "p_yes": 0.50,
            "ts": 1000.0,
            "kickoff_ts": 1000.0 + 10 * 86400,
        },
        {
            "away_team": "BUF",
            "home_team": "PIT",
            "game_date_utc": "2026-11-29",
            "quoted_team": "BUF",
            "quoted_line": -3.5,
            "p_yes": 0.44,
            "ts": 1005.0,
            "kickoff_ts": 1000.0 + 48 * 3600,
        },
        {
            "away_team": "BUF",
            "home_team": "PIT",
            "game_date_utc": "2026-11-29",
            "quoted_team": "BUF",
            "quoted_line": -2.5,
            "p_yes": 0.51,
            "ts": 1005.0,
            "kickoff_ts": 1000.0 + 48 * 3600,
        },
    ]
    out = match_cross_venue_ladder_pairs(kalshi, poly, reference_ts=1000.0, max_days_to_kickoff=4.0)
    assert out["rejected_non_nfl_quotes"] == 1
    assert out["rejected_beyond_kalshi_horizon"] == 1
    assert out["matched_pairs_count"] == 1


def test_trajectory_sgp_counts_joint_worlds_with_copula_floor() -> None:
    rng = np.random.default_rng(42)
    z = rng.normal(size=(10000, 1))
    worlds = np.column_stack(
        [
            (z[:, 0] + rng.normal(scale=0.6, size=10000)) > 0.3,
            (z[:, 0] + rng.normal(scale=0.6, size=10000)) > 0.3,
            (z[:, 0] + rng.normal(scale=0.7, size=10000)) > 0.4,
        ]
    )
    legs = [
        SgpLegSpec("qb_pass", "CIN", "pass_yds", "OVER", float(worlds[:, 0].mean()), "qb_pass_over"),
        SgpLegSpec("wr1_rec", "CIN", "rec_yds", "OVER", float(worlds[:, 1].mean()), "wr_rec_over"),
        SgpLegSpec("game_tot", "CIN", "total", "OVER", float(worlds[:, 2].mean()), "game_total_over"),
    ]
    res = evaluate_sgp_from_trajectory_worlds(legs, worlds, book_american_odds=320.0)
    assert res["pricing_mechanism"] == "MONTE_CARLO_TRAJECTORY_JOINT_COUNT_US20240202391A1"
    assert res["n_worlds"] == 10000
    assert res["p_joint_trajectory"] > res["p_indep"]
    assert res["copula_sanity_floor"]["p_joint_student_t"] > 0.0
