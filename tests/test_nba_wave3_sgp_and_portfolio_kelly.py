"""
Tests for NBA Wave 3 Both-Teams D-Vine Copula SGP (BK-566, arXiv:2602.10385)
and Simultaneous Correlated Portfolio CVaR-Kelly (BK-164).

Pure 7-bit ASCII only.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
from scipy import stats

from intelligence.nba.nba_sgp_and_portfolio_kelly import (
    BothTeamsSgpDependenceConfig,
    BothTeamsSgpResult,
    PortfolioBetCandidate,
    PortfolioCvarKellyConfig,
    SgpLeg,
    build_both_teams_leg_correlation_matrix,
    dvine_partial_correlations_from_matrix,
    evaluate_both_teams_dvine_sgp,
    optimize_correlated_cvar_kelly,
    sample_dvine_copula,
)


def test_pure_7bit_ascii_source_files() -> None:
    root = Path(__file__).resolve().parents[1]
    for rel in (
        "intelligence/nba/nba_sgp_and_portfolio_kelly.py",
        "tests/test_nba_wave3_sgp_and_portfolio_kelly.py",
    ):
        text = (root / rel).read_text(encoding="utf-8")
        assert all(ord(ch) < 128 for ch in text), f"Non-ASCII byte found in {rel}"


def test_bk566_strict_shadow_only_lock() -> None:
    cfg = BothTeamsSgpDependenceConfig()
    assert cfg.shadow_only is True
    assert cfg.publish_official_picks_allowed is False

    with pytest.raises(ValueError, match="shadow_only"):
        BothTeamsSgpDependenceConfig(shadow_only=False)

    with pytest.raises(ValueError, match="publish_official_picks_allowed"):
        BothTeamsSgpDependenceConfig(publish_official_picks_allowed=True)

    with pytest.raises(ValueError, match="shadow_only"):
        BothTeamsSgpResult(
            joint_prob=0.25,
            naive_independent_prob=0.25,
            correlation_multiplier=1.0,
            fair_decimal_odds=4.0,
            empirical_leg_probs=(0.5, 0.5),
            corr_matrix=np.eye(2),
            partial_correlations=[[0.0]],
            copula_family="student_t",
            n_draws=1024,
            shadow_only=False,
            publish_official_picks_allowed=False,
        )


def test_bk566_positive_and_negative_correlation_directionality() -> None:
    # 1) Opposing team stars both OVER in fast-pace game -> positive correlation
    opp_over_legs = [
        SgpLeg("l1", "BOS", "tatum", "pts", "over", 0.55),
        SgpLeg("l2", "MIL", "giannis", "pts", "over", 0.55),
    ]
    cfg_pos = BothTeamsSgpDependenceConfig(
        pace_corr=0.25,
        blowout_foulout_corr=0.10,
        opponent_pace_positive_corr=0.25,
        copula_family="student_t",
        n_draws=8192,
    )
    res_pos = evaluate_both_teams_dvine_sgp(opp_over_legs, config=cfg_pos)
    assert res_pos.shadow_only is True
    assert res_pos.publish_official_picks_allowed is False
    assert res_pos.kernel_id == "BK-566"
    assert res_pos.arxiv_ref == "arXiv:2602.10385"
    assert res_pos.corr_matrix[0, 1] > 0.25
    assert res_pos.joint_prob > res_pos.naive_independent_prob
    assert res_pos.correlation_multiplier > 1.0

    # 2) Opposing team stars OVER vs UNDER -> negative signed correlation
    opp_split_legs = [
        SgpLeg("l1", "BOS", "tatum", "pts", "over", 0.55),
        SgpLeg("l2", "MIL", "giannis", "pts", "under", 0.55),
    ]
    res_split = evaluate_both_teams_dvine_sgp(opp_split_legs, config=cfg_pos)
    assert res_split.corr_matrix[0, 1] < -0.25
    assert res_split.joint_prob < res_split.naive_independent_prob
    assert res_split.correlation_multiplier < 1.0

    # 3) Teammates both OVER with usage cannibalization -> negative correlation
    teammate_legs = [
        SgpLeg("t1", "BOS", "tatum", "pts", "over", 0.54),
        SgpLeg("t2", "BOS", "brown", "pts", "over", 0.54),
    ]
    cfg_team = BothTeamsSgpDependenceConfig(
        pace_corr=0.05,
        blowout_foulout_corr=0.0,
        teammate_usage_negative_corr=-0.35,
        copula_family="gaussian",
        n_draws=8192,
    )
    res_team = evaluate_both_teams_dvine_sgp(teammate_legs, config=cfg_team)
    assert res_team.corr_matrix[0, 1] < -0.20
    assert res_team.joint_prob < res_team.naive_independent_prob


@pytest.mark.parametrize("family", ["gaussian", "student_t"])
def test_bk566_dvine_qmc_coherence_and_marginals(family: str) -> None:
    legs = [
        SgpLeg("a1", "LAL", "lebron", "pts", "over", 0.58),
        SgpLeg("a2", "LAL", "davis", "reb", "over", 0.52),
        SgpLeg("b1", "DEN", "jokic", "ast", "over", 0.60),
        SgpLeg("b2", "DEN", "murray", "pts", "under", 0.48),
    ]
    cfg = BothTeamsSgpDependenceConfig(
        copula_family=family,
        student_t_df=6.0,
        n_draws=8192,
        use_qmc=True,
        seed=20261204,
    )
    res1 = evaluate_both_teams_dvine_sgp(legs, config=cfg)
    res2 = evaluate_both_teams_dvine_sgp(legs, config=cfg)

    # Deterministic reproducibility
    assert res1.joint_prob == pytest.approx(res2.joint_prob, abs=1e-12)
    assert res1.shadow_only is True
    assert res1.publish_official_picks_allowed is False

    # Quasi-MC marginal coherence
    for leg, emp_p in zip(legs, res1.empirical_leg_probs):
        assert emp_p == pytest.approx(leg.prob, abs=0.01)

    # Check empirical copula correlation matches target R_signed
    R = build_both_teams_leg_correlation_matrix(legs, config=cfg)
    trees = dvine_partial_correlations_from_matrix(R)
    assert len(trees) == len(legs) - 1

    U = sample_dvine_copula(
        corr_matrix=R,
        n_draws=8192,
        family=family,
        df=6.0,
        use_qmc=True,
        seed=20261204,
    )
    if family == "gaussian":
        Z_emp = stats.norm.ppf(U)
        R_emp = np.corrcoef(Z_emp, rowvar=False)
        assert np.max(np.abs(R_emp - R)) < 0.04
    else:
        T_emp = stats.t.ppf(U, df=6.0)
        R_emp = np.corrcoef(T_emp, rowvar=False)
        assert np.max(np.abs(R_emp - R)) < 0.08


def test_bk164_correlation_shrinkage_and_ev_exclusion() -> None:
    cands = [
        PortfolioBetCandidate("g1_spread", "LAL_DEN", win_prob=0.58, decimal_odds=1.91, market_type="game"),
        PortfolioBetCandidate("g1_prop1", "LAL_DEN", win_prob=0.57, decimal_odds=1.91, market_type="prop"),
        PortfolioBetCandidate("neg_ev", "BOS_MIL", win_prob=0.45, decimal_odds=1.91, market_type="game"),
        PortfolioBetCandidate("zero_ev", "BOS_MIL", win_prob=0.50, decimal_odds=2.00, market_type="prop"),
    ]
    cfg = PortfolioCvarKellyConfig(
        kelly_fraction=0.50,
        max_single_bet_fraction=0.10,
        max_game_exposure=0.20,
        max_total_exposure=0.40,
        max_cvar_loss=0.25,
        n_scenarios=2048,
        seed=42,
    )

    corr_uncorr = np.eye(4)
    res_uncorr = optimize_correlated_cvar_kelly(
        cands, corr_uncorr, config=cfg, is_corr_matrix=True
    )

    corr_pos = np.eye(4)
    corr_pos[0, 1] = 0.70
    corr_pos[1, 0] = 0.70
    res_pos = optimize_correlated_cvar_kelly(
        cands, corr_pos, config=cfg, is_corr_matrix=True
    )

    # Zero and negative EV bets strictly excluded
    for res in (res_uncorr, res_pos):
        assert res.stakes["neg_ev"] == 0.0
        assert res.stakes["zero_ev"] == 0.0
        assert set(res.excluded_bet_ids) == {"neg_ev", "zero_ev"}
        assert np.all(res.stakes_vector >= 0.0)

    # Positive correlation shrinks combined stake on correlated pair
    pair_uncorr = res_uncorr.stakes["g1_spread"] + res_uncorr.stakes["g1_prop1"]
    pair_pos = res_pos.stakes["g1_spread"] + res_pos.stakes["g1_prop1"]
    assert pair_pos < pair_uncorr


def test_bk164_cvar_and_exposure_constraints_satisfied() -> None:
    cands = [
        PortfolioBetCandidate("b1", "GAME1", win_prob=0.60, decimal_odds=1.95, market_type="game"),
        PortfolioBetCandidate("b2", "GAME1", win_prob=0.58, decimal_odds=1.95, market_type="prop"),
        PortfolioBetCandidate("b3", "GAME2", win_prob=0.59, decimal_odds=1.95, market_type="game"),
        PortfolioBetCandidate("b4", "GAME2", win_prob=0.57, decimal_odds=1.95, market_type="prop"),
    ]
    corr = np.array(
        [
            [1.0, 0.55, 0.10, 0.05],
            [0.55, 1.0, 0.05, 0.10],
            [0.10, 0.05, 1.0, 0.50],
            [0.05, 0.10, 0.50, 1.0],
        ]
    )
    stds = np.array([c.return_std for c in cands])
    sigma = np.outer(stds, stds) * corr

    cfg = PortfolioCvarKellyConfig(
        kelly_fraction=0.25,
        max_single_bet_fraction=0.04,
        max_game_exposure=0.05,
        max_total_exposure=0.09,
        cvar_alpha=0.95,
        max_cvar_loss=0.03,
        n_scenarios=2048,
        seed=99,
    )
    res = optimize_correlated_cvar_kelly(cands, sigma, config=cfg, is_corr_matrix=False)

    assert res.kernel_id == "BK-164"
    assert res.cvar_constraint_satisfied is True
    assert res.game_caps_satisfied is True
    assert res.total_cap_satisfied is True
    assert res.cvar_loss <= cfg.max_cvar_loss + 1e-6
    assert res.total_exposure <= cfg.max_total_exposure + 1e-6
    assert all(v <= cfg.max_game_exposure + 1e-6 for v in res.game_exposures.values())
    assert all(0.0 <= v <= cfg.max_single_bet_fraction + 1e-6 for v in res.stakes.values())
    assert res.expected_return > 0.0


def test_bk164_all_nonpositive_ev_returns_zero_stakes() -> None:
    cands = [
        PortfolioBetCandidate("bad1", "G1", win_prob=0.48, decimal_odds=1.91),
        PortfolioBetCandidate("bad2", "G2", win_prob=0.50, decimal_odds=2.00),
    ]
    res = optimize_correlated_cvar_kelly(cands, np.eye(2), is_corr_matrix=True)
    assert res.total_exposure == 0.0
    assert res.cvar_loss == 0.0
    assert res.cvar_constraint_satisfied is True
    assert set(res.excluded_bet_ids) == {"bad1", "bad2"}
