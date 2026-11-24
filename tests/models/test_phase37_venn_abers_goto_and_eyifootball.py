"""
Phase 37 Unit Tests:
  - BK-50: Venn-ABERS Inductive Conformal Probability Calibrator (exact finite-sample bounds & monotonicity)
  - BK-51: goto_conversion equal-SE favorite-longshot bias de-vig + PrizePicks/Underdog Pick'em EV
  - BK-52: EYI NFL Analytics Reverse-Engineering Part 2 Football Physics Composite
"""

from __future__ import annotations

import numpy as np
import pytest

from intelligence.kernels.venn_abers_goto_and_eyifootball_v12 import (
    VennABERSCalibrator,
    bk51_american_to_implied,
    bk51_goto_conversion_devig,
    bk51_pickem_flex_ev,
    bk52_eyi_football_physics_composite,
)


def test_bk50_venn_abers_monotonicity_and_bounds():
    rng = np.random.default_rng(42)
    scores = rng.uniform(0.45, 0.90, size=400)
    # True probability increases cleanly with score
    true_p = np.clip(0.35 + 0.65 * (scores - 0.45) / 0.45, 0.05, 0.95)
    y = (rng.uniform(0.0, 1.0, size=400) < true_p).astype(int)

    va = VennABERSCalibrator.fit(scores, y)
    low = va.predict_interval(0.50)
    mid = va.predict_interval(0.68)
    high = va.predict_interval(0.86)

    for res in (low, mid, high):
        assert 0.0 <= res["p_lower"] <= res["p_venn_abers"] <= res["p_upper"] <= 1.0
        assert res["va_width"] >= 0.0
    assert high["p_venn_abers"] > mid["p_venn_abers"] > low["p_venn_abers"]
    assert high["p_lower"] >= 0.70

    # Large-N knot branch (>600 samples)
    big_s = rng.uniform(0.45, 0.90, size=1500)
    big_y = (rng.uniform(0.0, 1.0, size=1500) < np.clip(big_s, 0.05, 0.95)).astype(int)
    va_big = VennABERSCalibrator.fit(big_s, big_y)
    r_big = va_big.predict_interval(0.82)
    assert r_big["p_lower"] <= r_big["p_venn_abers"] <= r_big["p_upper"]
    assert r_big["p_venn_abers"] > 0.72


def test_bk51_goto_conversion_flb_devig_and_pickem_ev():
    # Favorite -300 (0.75) vs Underdog +250 (0.2857) -> sum = 1.0357
    p_fav = bk51_american_to_implied(-300)
    p_dog = bk51_american_to_implied(+250)
    res = bk51_goto_conversion_devig([p_fav, p_dog])
    assert sum(res["fair_probs"]) == pytest.approx(1.0, abs=1e-5)
    # Favorite-Longshot Bias removal shifts fair prob slightly MORE toward favorite than naive multiplicative
    naive_fav = p_fav / (p_fav + p_dog)
    assert res["fair_probs"][0] > naive_fav
    assert res["overround"] > 0.03

    # PrizePicks 5-Flex EV: 54.25% is breakeven, 60% is massively +EV
    be_ev = bk51_pickem_flex_ev(0.5425, "prizepicks_5flex")
    assert abs(be_ev["expected_roi_pct"]) < 0.3
    assert be_ev["passes_3pct_ev_gate"] is False

    sharp_ev = bk51_pickem_flex_ev(0.60, "prizepicks_5flex")
    assert sharp_ev["expected_roi_pct"] > 20.0
    assert sharp_ev["passes_3pct_ev_gate"] is True


def test_bk52_eyi_football_physics_composite():
    buy_low = bk52_eyi_football_physics_composite(
        under_center_epa=0.42,
        shotgun_epa=-0.06,
        route_participation_pct=0.88,
        tprr=0.11,
        first_downs_per_route_run=0.125,
        ol_ybc_per_att=2.85,
        rb_yac_per_att=3.10,
        qb_cpoe=5.2,
        qb_epa_per_db=-0.02,
    )
    assert buy_low["under_center_minus_shotgun_epa"] == pytest.approx(0.48, abs=1e-4)
    assert buy_low["is_cardio_buy_low"] is True
    assert buy_low["arby_rb_matchup_z"] > 1.0
    assert buy_low["qb_cpoe_epa_diagnostic"] == "ACCURACY_OUTPACING_EPA_REBOUND_UP"
