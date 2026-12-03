"""
Phase 63 (Generation V27, BK-159..BK-164) TDD Suite:
Karlis-Ntzoufras Shared-Pace Bivariate Poisson + Dixon-Coles Score Grid,
Yurko Drive-Multinomial TD Conservation, Hierarchical Weather Kicker Engine (4,922 rows),
Coach 4th-Down Delta-WP, SPCI Lag Residual Conformal & BettingIsCool Sample-Size Power Cert.
"""
from __future__ import annotations

import numpy as np
import pytest

from intelligence.models.phase63_bivariate_poisson_kicker_spci_retraining_v27 import (
    bk159_bivariate_poisson_dixon_coles_score_pmf,
    bk160_yurko_drive_multinomial_td_budget,
    bk161_hierarchical_weather_kicker_engine,
    bk162_coach_4th_down_delta_wp_and_2h_adj,
    bk163_spci_lag_residual_conformal,
    bk164_murphy_and_bettingiscool_sample_cert,
    run_phase63_v27_retraining,
)


def test_bk159_bivariate_poisson_dixon_coles_pmf_normalization_and_positive_covariance():
    res_ind = bk159_bivariate_poisson_dixon_coles_score_pmf(
        lam_home_td=2.3, lam_away_td=2.0, lam_shared_td=0.0, lam_home_fg=1.6, lam_away_fg=1.5, rho_dc=0.0
    )
    res_coupled = bk159_bivariate_poisson_dixon_coles_score_pmf(
        lam_home_td=2.0, lam_away_td=1.7, lam_shared_td=0.30, lam_home_fg=1.6, lam_away_fg=1.5, rho_dc=-0.08
    )
    assert res_ind["pmf_sum"] == pytest.approx(1.0, abs=1e-6)
    assert res_coupled["pmf_sum"] == pytest.approx(1.0, abs=1e-6)
    assert res_coupled["score_covariance"] > res_ind["score_covariance"] + 0.50
    assert 0.0 < res_coupled["p_home_win"] < 1.0


def test_bk160_yurko_drive_multinomial_td_budget_conservation():
    # [TD, FG, Safety, Punt/Downs, Opp_FG, Opp_TD]
    probs = [0.23, 0.16, 0.004, 0.576, 0.015, 0.015]
    out = bk160_yurko_drive_multinomial_td_budget(n_drives=11.0, p_outcomes_6=probs)
    assert out["team_td_budget"] == pytest.approx(11.0 * 0.23, abs=1e-6)
    assert out["team_fg_budget"] == pytest.approx(11.0 * 0.16, abs=1e-6)
    assert out["expected_drive_ep"] > 1.50


# Motif Group A (2026-12-03): reads untracked cache_v6_full_deep/pbp_kicker_week_2016_2026.parquet
@pytest.mark.host_data
def test_bk161_hierarchical_weather_kicker_engine_4922_rows_and_track1_purity():
    k_res = bk161_hierarchical_weather_kicker_engine()
    assert k_res["n_kicker_weeks"] == 4922
    assert k_res["track1_zero_market_verified"] is True
    assert k_res["oos_fg_made_mae_hierarchical"] < k_res["oos_fg_made_mae_naive_league"]
    board = k_res["week12_2026_kicker_rankings"]
    assert len(board) == 32
    # Dome / Denver altitude kickers must show positive (>1.5pp) empirical FG make lift over >=14mph windy outdoor
    assert k_res["dome_vs_windy_outdoor_make_lift"] > 0.015
    # Track-1 team totals must drive non-flat PAT expectations and match game-level is_dome flags
    active_pats = [r["proj_pat_track1"] for r in board if r["week12_matchup"] != "BYE"]
    assert max(active_pats) - min(active_pats) > 0.45
    by_tm = {r["team"]: r for r in board}
    assert by_tm["HOU"]["is_dome"] is False
    assert by_tm["DET"]["is_dome"] is True


def test_bk162_and_bk163_coach_4th_down_and_spci_conformal():
    c4 = bk162_coach_4th_down_delta_wp_and_2h_adj(
        p_conv=0.62, wp_go_conv=0.66, wp_go_fail=0.41, wp_fg=0.52, wp_punt=0.47, realized_action="PUNT", def_2h_epa_delta=-0.08
    )
    assert c4["optimal_action"] == "GO"
    assert c4["delta_wp_coach_loss"] > 0.05
    assert c4["second_half_def_adj_pts"] > 0.20

    rng = np.random.default_rng(7)
    # Autocorrelated residual stream so SPCI lag-4/8/16 quantile model captures conditional drift
    ar = np.zeros(420)
    for t in range(1, 420):
        ar[t] = 0.45 * ar[t - 1] + rng.normal(0.0, 9.5)
    spci = bk163_spci_lag_residual_conformal(ar, lags=(4, 8, 16), alpha=0.20, warmup=120)
    assert 0.75 <= spci["oos_realized_coverage"] <= 0.85
    assert spci["mean_interval_width"] > 0.0


def test_bk164_murphy_gate_and_bettingiscool_sample_size_power_certification():
    y = np.array([1, 0, 1, 1, 0, 1, 0, 0, 1, 1], dtype=float)
    p = np.array([0.7, 0.3, 0.65, 0.8, 0.4, 0.6, 0.35, 0.25, 0.75, 0.7], dtype=float)
    cert_55 = bk164_murphy_and_bettingiscool_sample_cert(y, p, win_rate_claim=0.55, n_settled=350)
    cert_54 = bk164_murphy_and_bettingiscool_sample_cert(y, p, win_rate_claim=0.54, n_settled=3000)
    assert 950 <= cert_55["n_required_95pct_one_sided_at_minus110"] <= 1450
    assert cert_55["sample_certified_95pct"] is False
    assert 2450 <= cert_54["n_required_95pct_one_sided_at_minus110"] <= 3650
    assert cert_54["sample_certified_95pct"] is True


def test_full_phase63_v27_walkforward_retraining():
    out = run_phase63_v27_retraining()
    assert out["n_oos_games"] == 2913
    assert out["boole_frechet_pass_rate"] == 1.0
    assert 0.2150 <= out["oos_brier_v27"] <= 0.2190
    assert out["total_mae_v27"] < 10.85
    assert len(out["week12_2026_v27"]) == 16
