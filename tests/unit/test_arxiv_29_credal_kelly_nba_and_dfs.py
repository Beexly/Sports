#!/usr/bin/env python3
"""Unit tests for the 29-paper arXiv batch (credal/Kelly, NBA scorekeeper/G-score, DFS Clark-max).

Pure 7-bit ASCII only. Relative Path(__file__) roots only.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from intelligence.calibration.arxiv_29_credal_kelly_and_regret import (
    beuoy_iterative_kelly_credibility_path,
    beuoy_multinomial_eigenvector_credibility,
    derr_williamson_fair_gamble_decomposition,
    lohr_relative_likelihood_credal_set,
    singh_randomized_imprecise_brier_score,
    uhrin_adaptive_drawdown_fractional_kelly,
)
from intelligence.dfs.dfs_literature_optimization_engine import (
    clark_expected_max_two_correlated_lineups,
    evaluate_lineup_with_8_dfs_equations,
    gullholm_salary_dispersion_diversity,
)
from intelligence.nba.nba_trap_and_gravity_firewalls import audit_nba_prop_candidate_traps
from intelligence.nba.rosenof_fantasy_basketball_valuation import (
    compute_rosenof_counting_g_scores,
    compute_rosenof_dynamic_h0_weights,
    compute_rosenof_percentage_g_scores,
    compute_rosenof_roto_balance_utility,
)
from scripts.ops.gse_sniper_card import SniperCandidate, evaluate_sniper_candidate


REPO_ROOT = Path(__file__).resolve().parents[2]


def test_beuoy_table2_iterative_kelly_credibility_path_and_conservation():
    # Beuoy (arXiv:2602.09982) Table 2 exact 4-step two-forecaster contest
    probs = [
        [0.8, 0.5],
        [0.5, 0.5],
        [0.5, 0.8],
        [0.8, 0.8],
    ]
    res = beuoy_iterative_kelly_credibility_path(probs)

    expected_m = [0.65, 0.5, 60.5 / 91.0, 0.8]
    assert res["market_clearing_probs"] == pytest.approx(expected_m, abs=1e-12)
    assert res["bankroll_conservation_err"] < 1e-12
    assert res["win_share_zero_sum_err"] < 1e-12
    assert res["final_win_shares"] == pytest.approx([0.0, 0.0], abs=1e-12)
    # Marked-to-market credibilities round to Table 2 values (0.41, 0.59)
    assert round(res["final_credibilities"][0], 2) == 0.41
    assert round(res["final_credibilities"][1], 2) == 0.59

    for outcome in (0, 1):
        settled = beuoy_iterative_kelly_credibility_path(probs, settled_outcome=outcome)
        assert sum(settled["settled_bankrolls"]) == pytest.approx(1.0, abs=1e-12)


def test_beuoy_multinomial_eigenvector_credibility_fixed_point():
    p_mat = np.array(
        [
            [0.60, 0.45, 0.25],
            [0.25, 0.35, 0.35],
            [0.15, 0.20, 0.40],
        ],
        dtype=np.float64,
    )
    w_mat = np.array(
        [
            [0.50, 0.30, 0.20],
            [0.20, 0.50, 0.30],
            [0.15, 0.25, 0.60],
        ],
        dtype=np.float64,
    )
    res = beuoy_multinomial_eigenvector_credibility(p_mat, w_mat)

    assert res["eigen_residual_linf"] < 1e-10
    cred = np.asarray(res["credibility"], dtype=np.float64)
    m_vec = np.asarray(res["market_clearing_probs"], dtype=np.float64)
    assert float(np.sum(cred)) == pytest.approx(1.0, abs=1e-10)
    assert float(np.sum(m_vec)) == pytest.approx(1.0, abs=1e-10)
    assert (p_mat @ cred) == pytest.approx(m_vec, abs=1e-10)


def test_lohr_credal_alpha_cut_monotonicity_and_sniper_gate():
    log_liks = [0.0, -0.5, -1.8, -3.5]
    probs = [0.58, 0.54, 0.49, 0.44]

    tight = lohr_relative_likelihood_credal_set(log_liks, probs, alpha=0.70)
    medium = lohr_relative_likelihood_credal_set(log_liks, probs, alpha=0.25)
    wide = lohr_relative_likelihood_credal_set(log_liks, probs, alpha=0.05)

    assert tight["active_count"] <= medium["active_count"] <= wide["active_count"]
    assert tight["epistemic_width"] <= medium["epistemic_width"] <= wide["epistemic_width"]
    for env in (tight, medium, wide):
        assert env["p_low"] <= env["p_mle"] <= env["p_high"]

    blocked = SniperCandidate(
        "g_lohr_1",
        "KC@BUF",
        "Spread",
        "KC -2.5",
        -110,
        0.58,
        0.55,
        0.61,
        0.50,
        credal_relative_likelihood_low=0.51,
    )
    res_block = evaluate_sniper_candidate(blocked)
    assert res_block["approved"] is False
    assert any(r.startswith("FAIL_LOHR_CREDAL_RL_GATE:") for r in res_block["reasons"])

    cleared = SniperCandidate(
        "g_lohr_2",
        "KC@BUF",
        "Spread",
        "KC -2.5",
        -110,
        0.58,
        0.55,
        0.61,
        0.50,
        credal_relative_likelihood_low=0.555,
    )
    res_clear = evaluate_sniper_candidate(cleared)
    assert res_clear["approved"] is True


def test_singh_beta_imprecise_brier_matches_monte_carlo_and_uniform_penalty():
    p_lo = np.array([0.35, 0.48, 0.55, 0.62, 0.72, 0.40])
    p_hi = np.array([0.55, 0.66, 0.75, 0.78, 0.88, 0.60])
    outcomes = np.array([0, 1, 1, 0, 1, 0])

    # Beta(1, 1) == Uniform(0, 1) -> exact Var(lambda) == 1/12
    unif_res = singh_randomized_imprecise_brier_score(
        p_lo, p_hi, outcomes, beta_a=1.0, beta_b=1.0, pessimistic_breakeven=0.52
    )
    assert unif_res["var_lambda"] == pytest.approx(1.0 / 12.0, abs=1e-12)
    expected_penalty = float(np.mean((p_hi - p_lo) ** 2)) / 12.0
    assert unif_res["epistemic_penalty_component"] == pytest.approx(expected_penalty, abs=1e-12)
    assert unif_res["pessimistic_approved_count"] == 3  # [0.55, 0.62, 0.72] > 0.52

    rng = np.random.default_rng(20261208)
    for a, b in ((1.0, 1.0), (2.0, 5.0)):
        exact = singh_randomized_imprecise_brier_score(p_lo, p_hi, outcomes, beta_a=a, beta_b=b)
        lam = rng.beta(a, b, size=(50_000, len(p_lo)))
        p_mix = (1.0 - lam) * p_lo[np.newaxis, :] + lam * p_hi[np.newaxis, :]
        mc_brier = float(np.mean((p_mix - outcomes[np.newaxis, :]) ** 2))
        assert exact["imprecise_brier"] == pytest.approx(mc_brier, abs=6e-4)


def test_derr_williamson_fair_gamble_decomposition_and_uhrin_adaptive_kelly():
    # Exact binned identity holds when within-bin probabilities match bin average
    binned_probs = [0.25, 0.25, 0.25, 0.25, 0.75, 0.75, 0.75, 0.75]
    binned_y = [0, 0, 0, 1, 1, 1, 1, 0]
    decomp = derr_williamson_fair_gamble_decomposition(binned_probs, binned_y, n_bins=10)
    assert (
        decomp["calibration_gamble_loss"] + decomp["refinement_regret_loss"]
        == pytest.approx(decomp["total_brier"], abs=1e-12)
    )
    assert decomp["calibration_gamble_loss"] == pytest.approx(0.0, abs=1e-12)

    # Miscalibrated gamble leaks positive calibration gamble loss and edge
    miscal = derr_williamson_fair_gamble_decomposition(
        [0.85, 0.85, 0.85, 0.85, 0.85], [0, 0, 1, 0, 0], n_bins=10
    )
    assert miscal["calibration_gamble_loss"] > 0.35
    assert miscal["max_bin_fair_gamble_edge"] == pytest.approx(0.65, abs=1e-12)

    # Uhrin drawdown and epistemic-width monotonic dampening
    s_fresh = uhrin_adaptive_drawdown_fractional_kelly(0.58, 1.90909, 100.0, 100.0, epistemic_width=0.0)
    s_mid_dd = uhrin_adaptive_drawdown_fractional_kelly(0.58, 1.90909, 87.5, 100.0, epistemic_width=0.0)
    s_cut_dd = uhrin_adaptive_drawdown_fractional_kelly(0.58, 1.90909, 75.0, 100.0, epistemic_width=0.0)
    assert s_fresh["recommended_stake_fraction"] > s_mid_dd["recommended_stake_fraction"] > 0.0
    assert s_cut_dd["drawdown_halted"] is True
    assert s_cut_dd["recommended_stake_fraction"] == 0.0

    s_wide = uhrin_adaptive_drawdown_fractional_kelly(0.58, 1.90909, 100.0, 100.0, epistemic_width=0.50)
    assert s_fresh["recommended_stake_fraction"] > s_wide["recommended_stake_fraction"] > 0.0


def test_rosenof_counting_percentage_dynamic_h0_and_roto_utility():
    # Single-week static snapshot: tau == 0 -> G == Z strictly
    weekly_static = np.array(
        [
            [[28.0, 2.0]],
            [[22.0, 3.0]],
            [[16.0, 4.0]],
        ]
    )
    res_static = compute_rosenof_counting_g_scores(weekly_static, negative_cat_indices=(1,))
    assert np.allclose(res_static["g_scores_per_cat"], res_static["z_scores_per_cat"], atol=1e-12)
    # Higher turnovers on player 2 -> negative score after sign inversion
    assert res_static["z_scores_per_cat"][0][1] > 0.0 > res_static["z_scores_per_cat"][2][1]

    # Multi-week stochastic fluctuations: tau > 0 -> |G| < |Z| strictly for non-zero scores
    weekly_stoch = np.array(
        [
            [[34.0, 1.0], [22.0, 3.0], [32.0, 1.0], [24.0, 3.0]],
            [[25.0, 2.0], [19.0, 4.0], [26.0, 2.0], [18.0, 4.0]],
            [[19.0, 3.0], [13.0, 5.0], [20.0, 3.0], [12.0, 5.0]],
        ]
    )
    res_stoch = compute_rosenof_counting_g_scores(weekly_stoch, negative_cat_indices=(1,), n_roster_slots=13)
    assert all(tau > 0.0 for tau in res_stoch["tau_per_cat"])
    assert abs(res_stoch["g_scores_per_cat"][0][0]) < abs(res_stoch["z_scores_per_cat"][0][0])
    assert abs(res_stoch["g_scores_per_cat"][2][1]) < abs(res_stoch["z_scores_per_cat"][2][1])

    # Percentage G-scores: W=1 equivalence & W>1 shrinkage
    att_1w = np.array([[20.0], [15.0], [10.0]])
    rat_1w = np.array([[0.55], [0.47], [0.40]])
    pct_1w = compute_rosenof_percentage_g_scores(att_1w, rat_1w)
    assert pct_1w["g_scores"] == pytest.approx(pct_1w["z_scores"], abs=1e-12)

    att_3w = np.array([[22.0, 18.0, 20.0], [15.0, 16.0, 14.0], [11.0, 9.0, 10.0]])
    rat_3w = np.array([[0.60, 0.45, 0.58], [0.48, 0.46, 0.47], [0.35, 0.44, 0.41]])
    pct_3w = compute_rosenof_percentage_g_scores(att_3w, rat_3w)
    assert pct_3w["tau_r"] > 0.0
    assert abs(pct_3w["g_scores"][0]) < abs(pct_3w["z_scores"][0])

    # Dynamic H0: coin-flip swing category outweighs lopsided/punted categories
    h0 = compute_rosenof_dynamic_h0_weights(
        team_cat_margins=[0.0, 2.5, -2.5],
        cat_diff_stds=[1.0, 1.0, 1.0],
    )
    w = h0["normalized_weights"]
    assert float(np.mean(w)) == pytest.approx(1.0, abs=1e-12)
    assert h0["dominant_swing_category_idx"] == 0
    assert w[0] > w[1] and w[0] > w[2]

    # Roto balance utility: balanced (+1 sigma, +1 sigma) beats extreme (+2 sigma, +0 sigma)
    bal = compute_rosenof_roto_balance_utility([11.0, 11.0], [10.0, 10.0], [1.0, 1.0], n_opponents=11)
    skew = compute_rosenof_roto_balance_utility([12.0, 10.0], [10.0, 10.0], [1.0, 1.0], n_opponents=11)
    assert bal["total_expected_roto_points"] > skew["total_expected_roto_points"]


def test_van_bommel_bornn_nba_rule6_scorekeeper_firewall():
    # Direct multiplier checks
    stingy_over = audit_nba_prop_candidate_traps(
        {
            "market": "assists",
            "lean": "OVER",
            "line": 7.5,
            "scorekeeper_multiplier": 0.92,
        }
    )
    assert stingy_over["passed"] is False
    assert "TRAP_NBA_STINGY_SCOREKEEPER_OVER" in stingy_over["traps"]
    assert stingy_over["resolved_scorekeeper_multiplier"] == pytest.approx(0.92, abs=1e-4)

    generous_under = audit_nba_prop_candidate_traps(
        {
            "market": "blocks",
            "lean": "UNDER",
            "line": 1.5,
            "scorekeeper_multiplier": 1.07,
        }
    )
    assert generous_under["passed"] is False
    assert "TRAP_NBA_GENEROUS_SCOREKEEPER_UNDER" in generous_under["traps"]

    # Dynamic resolution through Empirical-Bayes get_effective_scorekeeper_multiplier artifacts
    sk_artifacts = {
        "arenas": {
            "HOU": {"AST": {"home_multiplier": 0.94, "away_multiplier": 0.95}},
            "DEN": {"AST": {"home_multiplier": 1.06, "away_multiplier": 1.04}},
        }
    }
    hou_pg_over = audit_nba_prop_candidate_traps(
        {
            "market": "player_assists",
            "lean": "OVER",
            "line": 8.5,
            "home_team": "HOU",
            "team": "HOU",
            "position": "PG",
            "scorekeeper_artifacts": sk_artifacts,
        }
    )
    assert "TRAP_NBA_STINGY_SCOREKEEPER_OVER" in hou_pg_over["traps"]
    assert hou_pg_over["resolved_scorekeeper_multiplier"] < 0.94

    den_away_under = audit_nba_prop_candidate_traps(
        {
            "market": "ast",
            "lean": "UNDER",
            "line": 6.5,
            "home_team": "DEN",
            "team": "LAL",
            "position": "PG",
            "scorekeeper_artifacts": sk_artifacts,
        }
    )
    assert "TRAP_NBA_GENEROUS_SCOREKEEPER_UNDER" in den_away_under["traps"]
    assert den_away_under["resolved_scorekeeper_multiplier"] > 1.04

    neutral = audit_nba_prop_candidate_traps(
        {
            "market": "assists",
            "lean": "OVER",
            "line": 6.5,
            "home_team": "BOS",
            "team": "BOS",
            "scorekeeper_artifacts": sk_artifacts,
        }
    )
    assert neutral["passed"] is True
    assert neutral["resolved_scorekeeper_multiplier"] == pytest.approx(1.0, abs=1e-4)


def test_bergman_clark_expected_max_matches_monte_carlo_and_gullholm_diversity():
    mu = np.array([22.0, 16.0, 14.0, 11.0])
    cov = np.array(
        [
            [49.0, 16.0, 4.0, -3.0],
            [16.0, 36.0, 2.0, 1.0],
            [4.0, 2.0, 25.0, 5.0],
            [-3.0, 1.0, 5.0, 20.0],
        ]
    )
    x1 = np.array([1.0, 1.0, 0.0, 0.0])
    x2 = np.array([0.0, 1.0, 1.0, 0.0])
    res = clark_expected_max_two_correlated_lineups(mu, cov, x1, x2)

    rng = np.random.default_rng(42)
    samples = rng.multivariate_normal(mu, cov, size=200_000)
    z1 = samples @ x1
    z2 = samples @ x2
    mc_max = float(np.mean(np.maximum(z1, z2)))
    assert res["expected_max"] == pytest.approx(mc_max, abs=0.05)

    # Degenerate zero-variance-difference case x1 == x2
    same = clark_expected_max_two_correlated_lineups(mu, cov, x1, x1)
    assert same["theta_diff_std"] == pytest.approx(0.0, abs=1e-12)
    assert same["expected_max"] == pytest.approx(same["mu_lineup_1"], abs=1e-12)

    # Strict monotonicity: lower correlation between two equal-mean/equal-var lineups raises E[max]
    mu_pair = np.array([100.0, 100.0])
    v = 100.0
    exps = []
    for rho in (0.85, 0.0, -0.50):
        c_mat = np.array([[v, rho * v], [rho * v, v]])
        r_rho = clark_expected_max_two_correlated_lineups(mu_pair, c_mat, [1.0, 0.0], [0.0, 1.0])
        exps.append(r_rho["expected_max"])
    assert exps[0] < exps[1] < exps[2]

    # Gullholm salary dispersion diversity + 8-equation lineup evaluation
    stars_and_scrubs = [
        {"player_id": "qb1", "position": "QB", "team": "BUF", "opponent": "MIA", "salary": 8800, "projection": 24.5, "ownership_pct": 12.0, "std": 7.5},
        {"player_id": "wr1", "position": "WR", "team": "BUF", "opponent": "MIA", "salary": 9200, "projection": 21.0, "ownership_pct": 14.0, "std": 8.0},
        {"player_id": "rb1", "position": "RB", "team": "MIA", "opponent": "BUF", "salary": 8500, "projection": 19.5, "ownership_pct": 15.0, "std": 6.5},
        {"player_id": "wr2", "position": "WR", "team": "MIA", "opponent": "BUF", "salary": 7400, "projection": 16.5, "ownership_pct": 9.0, "std": 6.0},
        {"player_id": "te1", "position": "TE", "team": "BUF", "opponent": "MIA", "salary": 4200, "projection": 11.0, "ownership_pct": 6.0, "std": 5.0},
        {"player_id": "wr3", "position": "WR", "team": "CIN", "opponent": "BAL", "salary": 3500, "projection": 9.8, "ownership_pct": 4.0, "std": 4.5},
        {"player_id": "rb2", "position": "RB", "team": "CIN", "opponent": "BAL", "salary": 4900, "projection": 12.4, "ownership_pct": 8.0, "std": 5.2},
        {"player_id": "dst1", "position": "DST", "team": "CIN", "opponent": "BAL", "salary": 3200, "projection": 7.8, "ownership_pct": 5.0, "std": 3.5},
    ]
    flat_lineup = [
        {"player_id": f"flat_{i}", "position": "WR", "team": "NYJ", "opponent": "NE", "salary": 6200, "projection": 13.0}
        for i in range(8)
    ]
    div_good = gullholm_salary_dispersion_diversity(stars_and_scrubs)
    div_flat = gullholm_salary_dispersion_diversity(flat_lineup)
    assert div_good["is_salary_diverse"] is True
    assert div_flat["is_salary_diverse"] is False
    assert div_good["salary_cv"] > div_flat["salary_cv"]

    eval8 = evaluate_lineup_with_8_dfs_equations(stars_and_scrubs, prior_lineups=[flat_lineup])
    eq8 = eval8["eq_dfs_08_bergman_max_and_gullholm_diversity"]
    assert eq8["prior_lineups_compared"] == 1
    assert eq8["min_expected_max_over_prior"] > 120.0
    assert eq8["clark_marginal_uplift"] > 0.0


def test_arxiv_29_receipt_feed_and_ascii_compliance():
    receipt_path = REPO_ROOT / "docs/arxiv-program/research/2026-12-08/arxiv_29_paper_batch_receipt_2026_12_08.json"
    feed_path = REPO_ROOT / "brain/feeds/2026-12-08/arxiv_29_batch_calibration_credal_nba_dfs_2026_12_08.jsonl"
    synth_path = REPO_ROOT / "docs/arxiv-program/research/2026-12-08/ARXIV-29-PAPER-CALIBRATION-CREDAL-NBA-AND-DFS-SYNTHESIS.md"

    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    assert receipt["COMMERCIAL_USE_BLOCKED"] is True
    assert receipt["LEARN_AND_REASON_ONLY"] is True
    assert receipt["requested_count"] == 29
    assert receipt["retrieved_count"] == 29
    receipt_ids = {s["arxiv_id"] for s in receipt["sources"]}
    assert len(receipt_ids) == 29

    feed_lines = [l for l in feed_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    assert len(feed_lines) == 29
    feed_ids = set()
    for line in feed_lines:
        assert line.isascii()
        row = json.loads(line)
        feed_ids.add(row["arxiv_id"])
    assert feed_ids == receipt_ids

    for p in (receipt_path, feed_path, synth_path):
        assert p.read_text(encoding="utf-8").isascii(), f"Non-ASCII character in {p}"
