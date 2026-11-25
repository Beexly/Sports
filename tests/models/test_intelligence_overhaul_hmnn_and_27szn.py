"""Unit tests for Phase 2 HMNN fixes (RC-1, RC-2, RC-3) and 27-season residual engine."""

from __future__ import annotations

import numpy as np

from intelligence.models.hmnn_sequential_filter import CompactHMNNSequentialFilter
from intelligence.models.nfl_27season_market_residual_engine import devig_two_way


def test_hmnn_rc1_orthogonalizes_epa_against_closing_spread() -> None:
    hmnn = CompactHMNNSequentialFilter()
    # Give home team strong EPA (+0.15 off, +0.10 def) over 6 games
    for _ in range(6):
        hmnn.update_from_settled_game("KC", "LV", home_off_epa=0.15, away_off_epa=-0.10, home_margin_vs_spread=0.0)

    # Against a huge -14.0 spread (spread_line=+14.0), market already prices KC dominance;
    # predicted ATS home cover probability must stay near 0.50 (not 0.70+!)
    pred_big_fav = hmnn.predict_ats_home_posterior("KC", "LV", spread_line=14.0, roof="outdoors", wind_mph=5.0)
    pred_pickem = hmnn.predict_ats_home_posterior("KC", "LV", spread_line=0.0, roof="outdoors", wind_mph=5.0)
    assert "raw_logit_mean" in pred_big_fav
    assert pred_pickem["p_home_cover"] > pred_big_fav["p_home_cover"]
    assert 0.35 <= pred_big_fav["p_home_cover"] <= 0.62


def test_hmnn_rc2_symmetric_intercept_prevents_small_sample_home_streak_bias() -> None:
    hmnn = CompactHMNNSequentialFilter()
    # Simulate a noisy 30-game outdoor streak where home covered 67% (20-10)
    obs = [(0.51, 1, "outdoor")] * 20 + [(0.49, 0, "outdoor")] * 10
    hmnn.fit_environment_calibrator(obs, prior_strength=50.0)
    # RC-2 fix: strong symmetric Beta(50,50) keeps intercept bounded strictly within [-0.18, +0.18]
    assert abs(hmnn.outdoor_head.intercept) <= 0.18
    # Neutral matchup must NOT trigger >0.55 fake home cover probability
    pred = hmnn.predict_ats_home_posterior("BUF", "MIA", spread_line=3.0, roof="outdoors", wind_mph=4.0)
    assert 0.45 <= pred["p_home_cover"] <= 0.56


def test_devig_two_way_exact_normalization() -> None:
    pa, pb = devig_two_way(-110, -110)
    assert abs(pa - 0.5) < 1e-6
    assert abs(pb - 0.5) < 1e-6
    pf, pu = devig_two_way(-150, +130)
    assert abs((pf + pu) - 1.0) < 1e-6
    assert pf > pu
