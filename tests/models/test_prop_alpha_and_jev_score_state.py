"""Unit tests for Phase 4 JEV Score-State Transition Model & Phase 5 Prop Alpha fixes."""

from __future__ import annotations

import numpy as np

from intelligence.jev.score_state_transition_model import CausalScoreStateTransitionModel
from intelligence.models.prop_distribution_calibrator import compute_healthy_role_usage


def test_jev_score_state_monotonicity_and_empirical_tail_rates() -> None:
    model = CausalScoreStateTransitionModel.fit_from_pbp(max_week=10)
    assert model.max_week_fitted == 10
    assert model.global_prior.n_snaps > 10000

    p_lead = model.calibrated_snap_probabilities(qtr=3, down=1, ydstogo=10, yardline_100=65, score_diff=10.0)
    p_neut = model.calibrated_snap_probabilities(qtr=3, down=1, ydstogo=10, yardline_100=65, score_diff=0.0)
    p_trail = model.calibrated_snap_probabilities(qtr=3, down=1, ydstogo=10, yardline_100=65, score_diff=-10.0)

    # Strict score-state pass monotonicity (fixes flat 0.6534 bug!)
    assert p_lead["pass_prob"] < p_neut["pass_prob"] < p_trail["pass_prob"]
    # Explosive and sack/TFL rates match 2026 empirical NFL rates (fixing 2x under-projection)
    assert 0.11 <= p_neut["explosive_prob"] <= 0.22
    assert 0.05 <= p_neut["sack_tfl_prob"] <= 0.12

    # 4th-down policy fixes H1 midfield over-aggression
    assert model.should_go_for_fourth_down(qtr=1, ydstogo=5, yardline_100=45, score_diff=0.0) == "punt"
    assert model.should_go_for_fourth_down(qtr=2, ydstogo=4, yardline_100=28, score_diff=0.0) == "field_goal"
    assert model.should_go_for_fourth_down(qtr=4, ydstogo=6, yardline_100=45, score_diff=-10.0) == "go"


def test_healthy_role_usage_dixon_coles_recency_decay() -> None:
    pbp = {
        1: {"receptions": 1.0, "rec_yds": 10.0},
        2: {"receptions": 1.0, "rec_yds": 12.0},
        9: {"receptions": 7.0, "rec_yds": 85.0},
        10: {"receptions": 8.0, "rec_yds": 95.0},
    }
    snaps = {1: 0.40, 2: 0.45, 9: 0.88, 10: 0.90}
    flat = compute_healthy_role_usage(pbp, snaps, recency_decay_xi=0.0)
    decayed = compute_healthy_role_usage(pbp, snaps, recency_decay_xi=0.25)
    # Expanding role gets properly up-weighted with Dixon-Coles recency decay
    assert decayed["receptions_pg"] > flat["receptions_pg"] + 1.5
    assert decayed["rec_yds_pg"] > flat["rec_yds_pg"] + 15.0


def test_prop_alpha_history_cache_zero_future_leakage() -> None:
    from intelligence.models.prop_alpha_feature_and_projection_engine import (
        _build_player_history_cache_for_week,
        load_2026_player_week_panel,
    )

    sp, _, _ = load_2026_player_week_panel()
    sp_sorted = sp.sort_values(["name_key", "week"])
    cache_w6 = _build_player_history_cache_for_week(sp_sorted, target_week=6)
    assert len(cache_w6) > 100
    for entry in cache_w6.values():
        assert float(np.max(entry["week"])) < 6.0

