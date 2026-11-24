"""
Phase 38 & Phase 39 Unit & Integration Tests:
  - Game Confluence v6 (BK-41 QBR + BK-49 OSF Student-t EPA/HFA + BK-50 Venn-ABERS + BK-51 goto_conversion)
  - BK-53 200-Pt Correlated DraftKings DFS Simulator & Exact HiGHS MILP Portfolio Optimizer
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from intelligence.dfs.gse_200pt_correlated_dfs_engine import (
    build_and_rank_200pt_portfolio,
    compute_dk_classic_points_row,
    compute_dk_dst_points,
    simulate_10k_correlated_dfs_worlds,
    solve_single_dk_classic_milp,
)


def _synthetic_slate_df() -> pd.DataFrame:
    rows = []
    teams = [("BUF", "KC"), ("KC", "BUF"), ("DET", "CHI"), ("CHI", "DET"), ("SF", "DAL"), ("DAL", "SF")]
    for tm, opp in teams:
        rows.append({"name": f"{tm}_QB", "team": tm, "opponent": opp, "position": "QB", "salary": 6800, "proj_mean": 21.5, "proj_std": 7.5, "pos_rank": 1, "dk_pts_actual": 24.0})
        rows.append({"name": f"{tm}_RB1", "team": tm, "opponent": opp, "position": "RB", "salary": 6600, "proj_mean": 17.5, "proj_std": 8.0, "pos_rank": 1, "dk_pts_actual": 19.0})
        rows.append({"name": f"{tm}_RB2", "team": tm, "opponent": opp, "position": "RB", "salary": 4500, "proj_mean": 10.2, "proj_std": 5.5, "pos_rank": 2, "dk_pts_actual": 11.0})
        rows.append({"name": f"{tm}_WR1", "team": tm, "opponent": opp, "position": "WR", "salary": 7200, "proj_mean": 18.0, "proj_std": 9.5, "pos_rank": 1, "dk_pts_actual": 23.0})
        rows.append({"name": f"{tm}_WR2", "team": tm, "opponent": opp, "position": "WR", "salary": 5100, "proj_mean": 12.2, "proj_std": 6.8, "pos_rank": 2, "dk_pts_actual": 15.0})
        rows.append({"name": f"{tm}_TE1", "team": tm, "opponent": opp, "position": "TE", "salary": 4100, "proj_mean": 10.5, "proj_std": 5.6, "pos_rank": 1, "dk_pts_actual": 13.0})
        rows.append({"name": f"{tm}_DST", "team": tm, "opponent": opp, "position": "DST", "salary": 3000, "proj_mean": 7.8, "proj_std": 5.0, "pos_rank": 1, "dk_pts_actual": 9.0})
    return pd.DataFrame(rows)


def test_dk_classic_scoring_bonuses_and_dst():
    # 315 pass yds (+3 bonus) + 3 pass TD + 1 INT + 40 rush yds = 12.6+3+12-1+4 = 30.6
    qb = pd.Series({"passing_yards": 315, "passing_tds": 3, "passing_interceptions": 1, "rushing_yards": 40})
    assert compute_dk_classic_points_row(qb) == 30.6

    # 8 rec + 112 rec yds (+3 bonus) + 2 TD = 8 + 11.2 + 3 + 12 = 34.2
    wr = pd.Series({"receptions": 8, "receiving_yards": 112, "receiving_tds": 2})
    assert compute_dk_classic_points_row(wr) == 34.2

    # Shutout (10) + 4 sacks (4) + 2 INTs (4) + 1 fum (2) = 20.0
    assert compute_dk_dst_points(0, 4, 2, 1) == 20.0


def test_bk53_correlated_milp_enforces_bk47_constraints_and_10k_worlds():
    df = _synthetic_slate_df()
    corr = {"qb_wr1": 0.44, "qb_wr2": 0.30, "qb_te1": 0.35, "qb_rb1": 0.06, "wr1_wr2": 0.02, "wr1_te1": 0.01, "qb_opp_wr1": 0.16, "rb1_dst": 0.22, "off_opp_dst": -0.45}
    worlds = simulate_10k_correlated_dfs_worlds(df, corr, n_worlds=2000, df_t=5.0, seed=7)
    assert worlds.shape == (2000, len(df))

    # Empirical QB-WR1 correlation in simulated worlds should be strongly positive (> 0.25)
    qb_idx = df.index[df["name"] == "BUF_QB"][0]
    wr1_idx = df.index[df["name"] == "BUF_WR1"][0]
    assert float(np.corrcoef(worlds[:, qb_idx], worlds[:, wr1_idx])[0, 1]) > 0.25

    sol = solve_single_dk_classic_milp(df, df["proj_mean"].to_numpy(), require_qb_stack=True)
    assert sol is not None and int(sol.sum()) == 9
    picked = df.iloc[np.where(sol == 1)[0]]
    assert int(picked["salary"].sum()) <= 50_000
    assert (picked["position"] == "QB").sum() == 1
    assert (picked["position"] == "TE").sum() == 1  # Strictly NO TE at FLEX!
    assert (picked["position"] == "DST").sum() == 1
    qb_team = picked[picked["position"] == "QB"]["team"].iloc[0]
    same_pc = picked[(picked["team"] == qb_team) & (picked["position"].isin(["WR", "TE"]))]
    assert 1 <= len(same_pc) <= 2  # Gate 03 stack rule!
    dst_opp = picked[picked["position"] == "DST"]["opponent"].iloc[0]
    assert len(picked[(picked["team"] == dst_opp) & (picked["position"] != "DST")]) == 0  # Opposing DST exclusion!

    port = build_and_rank_200pt_portfolio(df, worlds, n_lineups=6, n_candidates=14, min_unique=2, seed=7)
    assert len(port["portfolio"]) >= 4
    assert port["sim_summary"]["n_worlds"] == 2000
    assert port["sim_summary"]["portfolio_expected_best_score"] > 150.0
