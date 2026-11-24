"""
Phase 65 (Generation V29 DFS & Track-2 Market Governance, BK-171..BK-174) TDD Suite:
@cmain7 Band-by-Band & Positional Ownership Bias De-Flattening,
@rufusjonz $50,000-MILP Tiered QB Exposure Budgets, 3x-6x Salary Multiples & Exposure-Gap Diagnostic,
@ToeTagginTambo Two-State Conditional Ownership Late-Swap (>=16:00 ROV_FLEX),
and @ev_strike / @BettingIsCool Multi-Method Devig + CLV Certification Workbench.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from intelligence.models.phase65_ownership_lateswap_evstrike_workbench_v29 import (
    bk171_calibrate_ownership_by_band_and_pos,
    bk172_solve_tiered_qb_gpp_portfolio_and_exposure_gaps,
    bk173_two_state_conditional_ownership_lateswap,
    bk174_evstrike_class_multimethod_devig_workbench,
    run_phase65_v29_dfs_and_market_workbench,
)


def _synthetic_slate_df() -> pd.DataFrame:
    rows = []
    # 6 QBs (3 early 13:00, 3 late 16:25)
    qbs = [
        ("QB1", "Josh Allen", "QB", "BUF", 7800, 24.5, 0.22, 1625, False),
        ("QB2", "Lamar Jackson", "QB", "BAL", 7600, 23.8, 0.18, 1300, False),
        ("QB3", "Brock Purdy", "QB", "SF", 6500, 21.2, 0.16, 1605, False),
        ("QB4", "Caleb Williams", "QB", "CHI", 5800, 19.4, 0.14, 1300, False),
        ("QB5", "Drake Maye", "QB", "NE", 5500, 18.8, 0.11, 1300, False),
        ("QB6", "Fragile Backup", "QB", "NYG", 4800, 14.2, 0.04, 1300, True),
    ]
    for pid, nm, pos, tm, sal, proj, own, ktime, frag in qbs:
        rows.append({
            "player_id": pid, "name": nm, "pos": pos, "team": tm, "salary": sal,
            "proj_pts": proj, "proj_sd": 6.8, "raw_own": own, "kickoff_hhmm": ktime, "is_fragile": frag,
        })
    # RBs, WRs, TEs, DSTs with realistic salaries so $50,000 9-man MILP is feasible
    for i in range(1, 11):
        rows.append({
            "player_id": f"RB{i}", "name": f"Runner {i}", "pos": "RB", "team": f"T{i%6}",
            "salary": 4600 + 320 * i, "proj_pts": 12.0 + 0.95 * i, "proj_sd": 5.4,
            "raw_own": 0.06 + 0.025 * i, "kickoff_hhmm": 1625 if i % 2 == 0 else 1300, "is_fragile": False,
        })
    for i in range(1, 15):
        rows.append({
            "player_id": f"WR{i}", "name": f"Receiver {i}", "pos": "WR", "team": f"T{i%6}",
            "salary": 3800 + 310 * i, "proj_pts": 10.5 + 0.85 * i, "proj_sd": 6.2,
            "raw_own": 0.05 + 0.022 * i, "kickoff_hhmm": 1625 if i % 3 == 0 else 1300, "is_fragile": False,
        })
    for i in range(1, 7):
        rows.append({
            "player_id": f"TE{i}", "name": f"TightEnd {i}", "pos": "TE", "team": f"T{i%6}",
            "salary": 3200 + 350 * i, "proj_pts": 8.5 + 0.90 * i, "proj_sd": 4.8,
            "raw_own": 0.07 + 0.05 * i, "kickoff_hhmm": 1625 if i <= 2 else 1300, "is_fragile": False,
        })
    for i in range(1, 6):
        rows.append({
            "player_id": f"DST{i}", "name": f"Defense {i}", "pos": "DST", "team": f"D{i}",
            "salary": 2400 + 250 * i, "proj_pts": 6.8 + 0.55 * i, "proj_sd": 4.6,
            "raw_own": 0.08 + 0.03 * i, "kickoff_hhmm": 1300, "is_fragile": False,
        })
    return pd.DataFrame(rows)


def test_bk171_band_by_band_and_positional_ownership_de_flattening():
    raw = np.array([0.18, 0.54, 0.30, 0.15], dtype=float)
    pos = ["WR", "RB", "TE", "DST"]
    cal = bk171_calibrate_ownership_by_band_and_pos(raw, pos)
    # 10-25% WR slightly compressed; 50%+ chalk RB expanded; 25-50% TE boosted (+3.8pp prior); DST reduced (-2.5pp)
    assert cal[0] < raw[0]
    assert cal[1] > raw[1]
    assert cal[2] > raw[2]
    assert cal[3] < raw[3]


def test_bk172_tiered_qb_gpp_milp_50k_cap_salary_multiples_and_exposure_gaps():
    slate = _synthetic_slate_df()
    res = bk172_solve_tiered_qb_gpp_portfolio_and_exposure_gaps(slate, n_lineups=20)
    assert res["n_lineups_generated"] == 20
    assert res["max_observed_lineup_salary"] <= 50000
    assert res["min_players_per_lineup"] == 9
    assert res["max_players_per_lineup"] == 9
    # Fragile QB6 capped at <= 5% (at most 1 of 20 lineups)
    frag_exp = res["qb_exposure_table"].get("QB6", 0.0)
    assert frag_exp <= 0.05 + 1e-9
    # Every QB row has 3x, 4x, 5x, 6x value-threshold columns
    assert all(k in res["qb_ceiling_multiples"][0] for k in ("pts_for_3x", "pts_for_4x", "p85_ceiling", "p99_ceiling"))
    assert len(res["exposure_gap_diagnostic"]) > 0


def test_bk173_two_state_conditional_ownership_lateswap_only_touches_late_window():
    slate = _synthetic_slate_df()
    # RB2 is a 16:25 starter; simulate questionable news -> Omega_IN vs Omega_OUT
    ls = bk173_two_state_conditional_ownership_lateswap(slate, questionable_player_id="RB2")
    assert ls["questionable_kickoff_hhmm"] >= 1600
    assert ls["omega_out_beneficiary_own_boost"] > 0.01
    assert ls["pivot_lineup_salary"] <= 50000
    assert "RB2" not in ls["omega_out_late_pivot_players"]
    # Early 13:00 locked players cannot have conditional ownership shift after 13:00 lock!
    assert ls["early_locked_ownership_delta_l1"] == pytest.approx(0.0, abs=1e-9)


def test_bk174_evstrike_multimethod_devig_and_track2_isolation():
    wb = bk174_evstrike_class_multimethod_devig_workbench(
        odds_side_a=-145,
        odds_side_b=122,
        model_prob_a=0.615,
        clv_open_prob_a=0.562,
        n_settled_bets=1200,
    )
    for m in ("multiplicative", "additive", "power", "shin", "goto_flb"):
        p_a, p_b = wb["devig_methods"][m]
        assert p_a + p_b == pytest.approx(1.0, abs=1e-6)
        assert 0.54 < p_a < 0.60
    assert wb["track2_isolated"] is True
    assert wb["clv_bps_vs_close"] != 0.0

    full = run_phase65_v29_dfs_and_market_workbench()
    assert full["track1_contamination_pct"] == 0.0
    assert full["dfs_10week_backtest"]["max_observed_lineup_salary"] <= 50000
