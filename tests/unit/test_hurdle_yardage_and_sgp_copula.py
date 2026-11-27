"""Unit tests for Two-Stage Hurdle Gamma/Lognormal Yardage Pricer & Student-t SGP Copula."""
from __future__ import annotations

import pytest

from intelligence.markets import (
    HurdleYardageSpec,
    SgpLegSpec,
    evaluate_sgp_student_t_copula,
    hurdle_spec_from_quantiles,
    price_hurdle_yardage_prop,
)


def test_hurdle_zero_mass_and_monotonic_cdf_gamma_and_lognormal() -> None:
    spec_full = HurdleYardageSpec(
        player="WR Alpha",
        team="DET",
        market="rec_yds",
        p_active_positive=1.0,
        cond_mean=55.0,
        cond_cv=0.65,
        family="gamma",
    )
    spec_hurdle = HurdleYardageSpec(
        player="WR Alpha",
        team="DET",
        market="rec_yds",
        p_active_positive=0.82,
        cond_mean=55.0,
        cond_cv=0.65,
        family="gamma",
    )
    r_full = price_hurdle_yardage_prop(spec_full, line=45.5, over_american=-110, under_american=-110)
    r_hurdle = price_hurdle_yardage_prop(spec_hurdle, line=45.5, over_american=-110, under_american=-110)
    assert r_hurdle["p_zero"] == pytest.approx(0.18, abs=1e-6)
    assert r_hurdle["p_under"] > r_full["p_under"]
    assert abs((r_hurdle["p_over"] + r_hurdle["p_under"]) - 1.0) < 1e-5

    # Monotonic CDF in Lognormal & Gamma families
    for fam in ("gamma", "lognormal"):
        sp = hurdle_spec_from_quantiles("TE One", "KC", "rec_yds", 22.0, 38.0, 56.0, p_active_positive=0.90, family=fam)
        p_lo = price_hurdle_yardage_prop(sp, line=24.5)["p_under"]
        p_mid = price_hurdle_yardage_prop(sp, line=38.5)["p_under"]
        p_hi = price_hurdle_yardage_prop(sp, line=54.5)["p_under"]
        assert 0.0 < p_lo <= p_mid <= p_hi < 1.0


def test_rule87_low_floor_right_tail_under_trap_veto() -> None:
    # Low-floor WR3 receiving line (11.5 yds) where a single catch (~12 ypt) explodes past the line
    wr3_spec = HurdleYardageSpec(
        player="Cyrus Allen Type WR3",
        team="CAR",
        market="rec_yds",
        p_active_positive=0.72,
        cond_mean=18.0,
        cond_cv=0.85,
        family="gamma",
        avg_yards_per_touch=12.5,
    )
    res = price_hurdle_yardage_prop(wr3_spec, line=11.5, over_american=105, under_american=-135, lean="UNDER")
    assert res["low_floor_under_trap"] is True
    assert "RULE_087_LOW_FLOOR_RIGHT_TAIL_UNDER_TRAP" in res["vetoes"]
    assert res["kelly_fraction"] == 0.0

    # Normal core line (e.g. 58.5) Under is NOT trapped by low-floor <=16.5 Rule 87
    wr1_spec = HurdleYardageSpec(
        player="WR1",
        team="SF",
        market="rec_yds",
        p_active_positive=0.96,
        cond_mean=42.0,
        cond_cv=0.45,
        family="gamma",
        avg_yards_per_touch=11.0,
    )
    res_core = price_hurdle_yardage_prop(wr1_spec, line=58.5, over_american=-110, under_american=-110, lean="UNDER")
    assert res_core["low_floor_under_trap"] is False
    assert res_core["vetoes"] == []


def test_student_t_copula_tail_dependence_and_rule88_vetoes() -> None:
    # High-tail shootout correlation: Student-t copula captures heavier joint tail co-movement than Gaussian
    legs_tail = [
        SgpLegSpec("qb", "CIN", "pass_yds", "OVER", 0.20, role_tag="qb_pass_over"),
        SgpLegSpec("wr1", "CIN", "rec_yds", "OVER", 0.20, role_tag="wr_rec_over"),
    ]
    corr_pos = [[1.0, 0.72], [0.72, 1.0]]
    fair_res = evaluate_sgp_student_t_copula(
        legs_tail,
        corr_pos,
        book_american_odds=850.0,  # ~10.53% implied; true joint tail > ~9-11%
        df=5.0,
        n_sims=20000,
    )
    assert fair_res["p_joint_student_t"] > fair_res["p_joint_gaussian"] > fair_res["p_indep"]

    # Rule 88 heavy sportsbook correlation tax veto (>18% tax)
    taxed_res = evaluate_sgp_student_t_copula(
        legs_tail,
        corr_pos,
        book_american_odds=300.0,  # 25% implied prob on ~10% true event => huge tax
        df=5.0,
        n_sims=20000,
    )
    assert taxed_res["approved"] is False
    assert taxed_res["correlation_tax"] > 0.18
    assert "RULE_088_SGP_SCRIPT_CONTRADICTION_OR_TAX_OVER_18PCT" in taxed_res["vetoes"]
    assert taxed_res["kelly_fraction"] == 0.0

    # Rule 88 game-script contradiction + Rule 80 >=50.5 dome alt total under anchor
    contra_legs = [
        SgpLegSpec("rb", "DET", "rush_yds", "OVER", 0.55, role_tag="rb_rush_over"),
        SgpLegSpec("qb", "DET", "pass_yds", "OVER", 0.55, role_tag="qb_pass_over"),
        SgpLegSpec("tot", "DET", "alt_total", "UNDER", 0.60, role_tag="dome_alt_total_under"),
    ]
    corr_3 = [
        [1.0, -0.35, 0.10],
        [-0.35, 1.0, -0.45],
        [0.10, -0.45, 1.0],
    ]
    contra_res = evaluate_sgp_student_t_copula(
        contra_legs,
        corr_3,
        book_american_odds=650.0,
        environment="indoor_dome",
        closing_total=52.5,
    )
    assert contra_res["approved"] is False
    assert "RULE_088_SGP_SCRIPT_CONTRADICTION_OR_TAX_OVER_18PCT" in contra_res["vetoes"]
    assert "RULE_080_DOME_ALT_TOTAL_UNDER_ANCHOR_50_5" in contra_res["vetoes"]
    assert contra_res["contradictions"]
