"""Unit tests for scripts/ops/sync_sharp_dfs_projections.py."""
from __future__ import annotations

import copy
import sys
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[2]
_OPS_DIR = _REPO_ROOT / "scripts" / "ops"
for _p in (str(_OPS_DIR), str(_REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from sync_sharp_dfs_projections import (  # noqa: E402
    compute_dk_ppr_from_sharp_props,
    compute_dst_dual_projections,
    devigged_expected_stat,
    sync_pool_projections,
)


def test_devigged_expected_stat_symmetry() -> None:
    assert devigged_expected_stat(250.5, 0.50, 60.0) == pytest.approx(250.5, abs=0.05)
    assert devigged_expected_stat(250.5, 0.62, 60.0) > 250.5
    assert devigged_expected_stat(250.5, 0.38, 60.0) < 250.5


def test_qb_dk_ppr_scoring_no_pass_td_double_count() -> None:
    res = compute_dk_ppr_from_sharp_props(
        "QB",
        {
            "pass_yds": 265.0,
            "pass_tds": 1.9,
            "interceptions": 0.7,
            "rush_yds": 24.0,
        },
    )
    # Base: 265*0.04 + 1.9*4 - 0.7 + 24*0.1 + QB rush TD 0.12*6 = 20.62 + bonus
    assert 20.6 < res["sharp_proj"] < 23.0
    assert res["bonus_pts"] > 0.0


def test_wr_rb_dk_ppr_scoring_with_anytime_td_and_receptions() -> None:
    res = compute_dk_ppr_from_sharp_props(
        "WR",
        {
            "rec_yds": 82.0,
            "receptions": 6.4,
            "anytime_td": 0.45,
        },
    )
    # Base: 8.2 + 6.4 + 2.7 = 17.3 + 100-yd bonus expectation
    assert res["sharp_proj"] > 17.5
    assert "rec_yds" in res["matched_stats"]
    assert "receptions" in res["matched_stats"]


def test_dst_dual_projections_no_dome_wx_leak_and_monotonic() -> None:
    dome = compute_dst_dual_projections(
        17.5, spread=-3.5, is_indoor=True, wind_mph=28.0, precip_prob=90.0
    )
    outdoor_calm = compute_dst_dual_projections(
        17.5, spread=-3.5, is_indoor=False, wind_mph=5.0, precip_prob=0.0
    )
    outdoor_wind = compute_dst_dual_projections(
        17.5, spread=-3.5, is_indoor=False, wind_mph=24.0, precip_prob=75.0
    )
    high_opp = compute_dst_dual_projections(
        29.5, spread=7.0, is_indoor=False, wind_mph=5.0, precip_prob=0.0
    )

    assert dome["dst_vegas_pure"] == dome["dst_wx_adj"]
    assert outdoor_calm["dst_vegas_pure"] == outdoor_wind["dst_vegas_pure"]
    assert outdoor_wind["dst_wx_adj"] > outdoor_wind["dst_vegas_pure"]
    assert outdoor_calm["dst_vegas_pure"] > high_opp["dst_vegas_pure"]


def test_inactive_player_zeroed_and_divergence_flagged_without_mutating_pool() -> None:
    pool_doc = {
        "games": [
            {
                "homeTeam": "ARI",
                "awayTeam": "PHI",
                "homeImpliedPts": 16.5,
                "awayImpliedPts": 21.0,
                "spread": 4.5,
                "isIndoor": True,
            }
        ],
        "players": [
            {
                "name": "Joe Milton III",
                "pos": "QB",
                "team": "PHI",
                "opp": "ARI",
                "salary": 5500,
                "status": "S",
                "proj": 21.0,
                "impliedPts": 21.0,
                "slateIds": [157399],
            },
            {
                "name": "Jordan Addison",
                "pos": "WR",
                "team": "MIN",
                "opp": "CAR",
                "salary": 4600,
                "status": "S",
                "proj": 7.0,
                "impliedPts": 25.8,
                "slateIds": [157399],
            },
            {
                "name": "Cardinals",
                "pos": "DST",
                "team": "ARI",
                "opp": "PHI",
                "salary": 2800,
                "status": "S",
                "oppImpliedPts": 21.0,
                "slateIds": [157399],
            },
        ],
    }
    snapshot = copy.deepcopy(pool_doc)
    sharp_props = [
        {"player_norm": "jordan addison", "stat": "rec_yds", "line": 68.5, "p_fair_over": 0.52},
        {"player_norm": "jordan addison", "stat": "receptions", "line": 5.0, "p_fair_over": 0.54},
        {"player_norm": "jordan addison", "stat": "anytime_td", "line": 0.5, "p_fair_over": 0.36},
    ]
    report = sync_pool_projections(
        pool_doc,
        sharp_props,
        ud_lines=[],
        inactive_names={"joe milton"},
        slate_id=157399,
    )
    # Input document stays untouched
    assert pool_doc == snapshot

    by_name = {r["name"]: r for r in report["players"]}
    assert by_name["Joe Milton III"]["sharp_proj"] == 0.0
    assert by_name["Joe Milton III"]["inactive_flag"] is True
    assert by_name["Joe Milton III"]["divergence_flag"] is True
    assert by_name["Jordan Addison"]["sharp_proj"] > 13.0
    assert by_name["Jordan Addison"]["divergence_flag"] is True
    assert "dst_vegas_pure" in by_name["Cardinals"]
    assert "dst_wx_adj" in by_name["Cardinals"]
