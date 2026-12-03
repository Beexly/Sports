import pytest
import json
from pathlib import Path
import numpy as np

from intelligence.audit.multi_season_walkforward_harness import (
    build_multi_season_feature_frame,
    evaluate_dfs_portfolio_backtest,
    evaluate_prop_and_period_calibration,
    load_settled_week11_sunday_ground_truth,
)


# Motif Group A (2026-12-03): reads untracked local nov22_sun_mon_jev_pass3_worlds npz
@pytest.mark.host_data
def test_week11_baseline_reproduces_cycle16_forensics():
    repo = Path(__file__).resolve().parents[2]
    actuals = load_settled_week11_sunday_ground_truth(repo)
    assert len(actuals["games"]) == 11
    assert actuals["games"]["TEN@DAL"]["actual_total"] == 81
    assert actuals["games"]["MIN@SF"]["home_score"] == 35
    assert actuals["games"]["MIN@SF"]["away_score"] == 10
    assert actuals["players"]["Joe Milton III"]["dk_pts"] == 6.34

    verdicts = json.loads((repo / "data/engine/nov22_sun_mon_360_stage5_verdicts_2026_11_21.json").read_text(encoding="utf-8"))
    summary = json.loads((repo / "data/engine/nov22_sun_mon_jev_pass3_summary_2026_11_21.json").read_text(encoding="utf-8"))
    npz = np.load(repo / "data/engine/nov22_sun_mon_jev_pass3_worlds_2026_11_21.npz")
    report = evaluate_prop_and_period_calibration(npz, summary["players_baseline"], verdicts, actuals)

    assert report["periods"]["overall"]["wins"] == 28
    assert report["periods"]["overall"]["losses"] == 34
    assert report["props"]["overall"]["total"] == 238
    assert 10.5 <= report["props"]["by_market"]["rush_yds"]["signed_bias"] <= 11.5
    assert report["props"]["iqr_coverage_pct"] >= 0.63


def test_multi_season_feature_frame_zero_leakage():
    repo = Path(__file__).resolve().parents[2]
    df = build_multi_season_feature_frame(repo, max_season=2026, max_week=10)
    assert len(df) >= 500
    assert int(df.loc[df["season"] == 2026, "week"].max()) <= 10
    assert {"home_spread_line", "total_line", "actual_total", "actual_home_margin", "is_indoor"}.issubset(df.columns)


def test_dfs_portfolio_backtest_scores_roster():
    repo = Path(__file__).resolve().parents[2]
    actuals = load_settled_week11_sunday_ground_truth(repo)
    res = evaluate_dfs_portfolio_backtest(
        lineups=[{"id": "TEST-1", "players": ["Joe Milton III|PHI", "CeeDee Lamb|DAL", "Jonah Coleman|DEN"]}],
        actuals=actuals,
        field_scores=np.array([120.0, 140.0, 160.0]),
    )
    assert len(res["lineups"]) == 1
    assert res["lineups"][0]["realized_dk_pts"] > 75.0
