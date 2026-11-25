"""Tests for Sovereign V60 Clean-Room Kernels (BK-541..BK-546), Python<->TS Parity & GB@LAR Triple-Check."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from intelligence.kernels.x_sweep_nov25_am_bayesian_qb_wowy_pgwe_fg55_v60 import (
    compute_bayesian_qb_posterior,
    compute_bayesian_qb_starter_mixture,
    compute_fg55_era_regime_shift_prior,
    compute_pgwe_single_game_prob,
    compute_wowy_hapm_stability_blend,
    reproduce_2026_pgwe_32team_fraud_table,
    run_8point_antigrift_prop_self_audit,
    simulate_nfc_playoff_leverage_gb_lar,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_bk541_bayesian_qb_posterior_and_200_random_mixture_trials() -> None:
    rodgers = compute_bayesian_qb_posterior(-0.0610, 1.2498, 341)
    rudolph = compute_bayesian_qb_posterior(-0.0250, 1.3100, 92)
    love = compute_bayesian_qb_posterior(0.1236, 1.3767, 394)
    stafford = compute_bayesian_qb_posterior(0.0924, 1.2774, 385)

    assert love["posterior_mean"] > stafford["posterior_mean"] > rodgers["posterior_mean"]
    assert love["ci90_low"] < love["posterior_mean"] < love["ci90_high"]
    assert 0.75 < rodgers["shrinkage_weight_data"] < 0.85

    # Verify Law of Total Variance identity across 200 randomized mixture configurations
    mix_unverified = compute_bayesian_qb_starter_mixture(
        rodgers, rudolph, prob_qb1_starts=0.92, expected_dropbacks=33.0, status_tag="UNVERIFIED_SINGLE_SOURCE"
    )
    mix_50_50 = compute_bayesian_qb_starter_mixture(
        rodgers, rudolph, prob_qb1_starts=0.50, expected_dropbacks=33.0, status_tag="UNVERIFIED_STRESS"
    )
    assert mix_50_50["between_qb_regime_variance"] > mix_unverified["between_qb_regime_variance"]

    rng = np.random.default_rng(20261125)
    for _ in range(200):
        q1 = compute_bayesian_qb_posterior(float(rng.uniform(-0.25, 0.25)), float(rng.uniform(0.9, 1.6)), int(rng.integers(10, 450)))
        q2 = compute_bayesian_qb_posterior(float(rng.uniform(-0.30, 0.20)), float(rng.uniform(0.9, 1.6)), int(rng.integers(5, 250)))
        w = float(rng.uniform(0.0, 1.0))
        m = compute_bayesian_qb_starter_mixture(q1, q2, w, expected_dropbacks=35.0)
        expected_mu = w * q1["posterior_mean"] + (1.0 - w) * q2["posterior_mean"]
        expected_var = (
            w * (q1["posterior_mean_sd"] ** 2)
            + (1.0 - w) * (q2["posterior_mean_sd"] ** 2)
            + w * (1.0 - w) * ((q1["posterior_mean"] - q2["posterior_mean"]) ** 2)
        )
        assert abs(m["mixture_epa_per_dropback"] - expected_mu) < 2e-6
        assert abs(m["mixture_talent_sd"] - np.sqrt(expected_var)) < 2e-6


def test_bk542_wowy_hapm_role_stability_higbee_and_parkinson() -> None:
    # Tyler Higbee: season 33.78 yds/g (inflated by W5 83-yd game), L4 = 14.50 yds/g
    higbee = compute_wowy_hapm_stability_blend(
        season_per_game=33.78,
        recent_l4_per_game=14.50,
        games_played=9,
        without_teammate_delta=-1.5,
        without_teammate_snaps=58,
    )
    assert higbee["hapm_projected_per_game"] < 24.5

    # Colby Parkinson: season 2.50 rec/g, L4 = 4.00 rec/g -> stabilized > 3.1 rec/g
    parkinson = compute_wowy_hapm_stability_blend(
        season_per_game=2.50,
        recent_l4_per_game=4.00,
        games_played=8,
    )
    assert parkinson["hapm_projected_per_game"] > 3.20


def test_bk543_reproduce_32team_pgwe_fraud_table() -> None:
    res = reproduce_2026_pgwe_32team_fraud_table(REPO_ROOT)
    assert res["ok"] is True
    assert res["teams_count"] == 32
    assert res["top_overperformer"] == "DEN"
    assert res["top_underperformer"] == "HOU"
    by_tm = res["by_team"]
    assert by_tm["DEN"]["fraud_delta_wins"] > 1.40
    assert by_tm["HOU"]["fraud_delta_wins"] < -1.60
    # LAR play-grade PGWE materially exceeds GB entering tonight
    assert by_tm["LAR"]["pgwe_wins"] > by_tm["GB"]["pgwe_wins"] + 1.50


def test_bk544_fg55_era_regime_shift_prior() -> None:
    fg56_dome = compute_fg55_era_regime_shift_prior(56.0, season=2026, is_indoor=True)
    assert fg56_dome["modern_era_make_prob"] > 0.70
    assert fg56_dome["regime_shift_prob_gain"] > 0.16

    fg57_wind = compute_fg55_era_regime_shift_prior(57.0, season=2026, is_indoor=False, wind_mph=18.0)
    assert fg57_wind["modern_era_make_prob"] < fg56_dome["modern_era_make_prob"]


def test_bk545_8point_antigrift_prop_self_audit() -> None:
    # 1. Clean Golden-Band Sniper play passes all 8 checks
    love_rush = run_8point_antigrift_prop_self_audit(
        has_two_sided_price=True,
        american_odds_on_lean=-115,
        opposite_american_odds=-115,
        post_sim_mean=2.38,
        post_sim_p50=0.0,
        line=3.5,
        lean_side="UNDER",
        model_win_prob=0.612,
        devig_market_prob=0.500,
        recent_l4_mean=3.25,
    )
    assert love_rush["all_8_passed"] is True
    assert love_rush["passed_count"] == 8

    # 2. Emergency WR1 Under (Mumpfield) rejected by checks 4 & 5
    mumpfield_trap = run_8point_antigrift_prop_self_audit(
        has_two_sided_price=True,
        american_odds_on_lean=115,
        opposite_american_odds=-150,
        post_sim_mean=2.60,
        post_sim_p50=1.90,
        line=2.5,
        lean_side="UNDER",
        model_win_prob=0.556,
        devig_market_prob=0.437,
        recent_l4_mean=1.50,
        is_emergency_injury_beneficiary=True,
    )
    assert mumpfield_trap["all_8_passed"] is False
    assert "4_mean_and_median_both_confirm_lean" in mumpfield_trap["failed_checks"]
    assert "5_no_under_on_emergency_injury_wr1" in mumpfield_trap["failed_checks"]

    # 3. Parkinson Under 2.5 Rec rejected by L4 role check (L4 mean = 4.00 > 2.5 * 1.18)
    parkinson_trap = run_8point_antigrift_prop_self_audit(
        has_two_sided_price=True,
        american_odds_on_lean=-105,
        opposite_american_odds=-125,
        post_sim_mean=2.40,
        post_sim_p50=1.80,
        line=2.5,
        lean_side="UNDER",
        model_win_prob=0.570,
        devig_market_prob=0.480,
        recent_l4_mean=4.00,
    )
    assert parkinson_trap["all_8_passed"] is False
    assert "6_recent_l4_role_consistent" in parkinson_trap["failed_checks"]

    # 4. Heavy juice (-185 Stafford Rush Yds) rejected by check 2
    stafford_juice = run_8point_antigrift_prop_self_audit(
        has_two_sided_price=True,
        american_odds_on_lean=-185,
        opposite_american_odds=140,
        post_sim_mean=0.40,
        post_sim_p50=0.0,
        line=0.5,
        lean_side="UNDER",
        model_win_prob=0.645,
        devig_market_prob=0.609,
        recent_l4_mean=-1.0,
    )
    assert stafford_juice["all_8_passed"] is False
    assert "2_juice_better_than_minus_175" in stafford_juice["failed_checks"]


def test_bk546_playoff_leverage_5seed_50000_season_stability() -> None:
    gb_swings = []
    lar_swings = []
    for sd in (101, 202, 303, 404, 505):
        out = simulate_nfc_playoff_leverage_gb_lar(n_seasons=10000, seed=sd)
        assert out["high_stakes_fourth_down_aggression_flag"] is True
        gb_swings.append(out["gb_playoff_leverage_swing"])
        lar_swings.append(out["lar_playoff_leverage_swing"])
    assert max(gb_swings) - min(gb_swings) < 0.025
    assert max(lar_swings) - min(lar_swings) < 0.025


def test_ts_cross_language_parity_v60() -> None:
    tsx_bin = shutil.which("tsx") or "/tmp/tsx-bin/node_modules/.bin/tsx"
    if not Path(tsx_bin).is_file():
        pytest.skip("tsx binary not installed in current test environment")

    py_qb = compute_bayesian_qb_posterior(0.1236, 1.3767, 394)
    py_wowy = compute_wowy_hapm_stability_blend(33.78, 14.50, 9, 4, -1.5, 58)
    py_pgwe = compute_pgwe_single_game_prob(0.085, 0.042, -1.0)
    py_fg = compute_fg55_era_regime_shift_prior(56.0, 2026, True, 0.0)

    script = (
        "import { computeBayesianQbPosterior, computeWowyHapmStabilityBlend, "
        "computePgweSingleGameProb, computeFg55EraRegimeShiftPrior } "
        "from './packages/prediction-engine/src/sovereign-v60-xsweep-bayesian-wowy-pgwe.ts';"
        "console.log(JSON.stringify({"
        "qb: computeBayesianQbPosterior(0.1236, 1.3767, 394),"
        "wowy: computeWowyHapmStabilityBlend(33.78, 14.50, 9, 4, -1.5, 58),"
        "pgwe: computePgweSingleGameProb(0.085, 0.042, -1.0),"
        "fg: computeFg55EraRegimeShiftPrior(56.0, 2026, true, 0.0)"
        "}));"
    )
    res = subprocess.run(
        [tsx_bin, "-e", script],
        cwd=str(REPO_ROOT),
        check=True,
        capture_output=True,
        text=True,
        env={**os.environ, "PATH": f"/tmp/tsx-bin/node_modules/.bin:{os.environ.get('PATH', '')}"},
    )
    ts = json.loads(res.stdout.strip())
    assert abs(ts["qb"]["posteriorMean"] - py_qb["posterior_mean"]) < 1e-9
    assert abs(ts["qb"]["posteriorMeanSd"] - py_qb["posterior_mean_sd"]) < 1e-9
    assert abs(ts["wowy"]["hapmProjectedPerGame"] - py_wowy["hapm_projected_per_game"]) < 1e-9
    assert abs(ts["pgwe"] - py_pgwe) < 1e-9
    assert abs(ts["fg"]["modernEraMakeProb"] - py_fg["modern_era_make_prob"]) < 1e-9
