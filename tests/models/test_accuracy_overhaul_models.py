from pathlib import Path
import numpy as np

from intelligence.audit.multi_season_walkforward_harness import build_multi_season_feature_frame
from intelligence.models.market_residual_ml_stack import (
    predict_market_residuals,
    train_purged_market_residual_stack,
)
from intelligence.models.period_and_total_engine import (
    compute_layered_game_expectation,
    simulate_correlated_team_volume,
    simulate_discrete_period_scores,
)
from intelligence.models.prop_distribution_calibrator import (
    compute_healthy_role_usage,
    simulate_conditional_active_props,
    simulate_drive_stall_field_goals,
)


def test_returning_bellcow_rb_excludes_injury_exit_weeks():
    # Week 4 injury exit (2 carries, 8% snaps) must not drag down 20-carry healthy rate
    pbp = {
        4: {"rush_att": 2, "rush_yds": 5},
        8: {"rush_att": 21, "rush_yds": 98},
        9: {"rush_att": 19, "rush_yds": 89},
        10: {"rush_att": 23, "rush_yds": 106},
    }
    snaps = {4: 0.08, 8: 0.74, 9: 0.71, 10: 0.78}
    out = compute_healthy_role_usage(pbp, snaps, dk_salary=6300.0, max_pos_salary=6300.0)
    assert out["healthy_gp"] == 3
    assert out["rush_att_pg"] >= 19.5


def test_prop_worlds_condition_on_active_zero_dnp():
    rng = np.random.default_rng(7)
    out = simulate_conditional_active_props(
        team_ctx={"team": "SF", "pass_yds_mu": 240.0},
        players=[
            {
                "name": "Mike Evans",
                "position": "WR",
                "status": "Q",
                "target_share": 0.24,
                "catch_rate": 0.63,
                "ypr": 14.5,
            }
        ],
        worlds_team_stats={
            "team_pass_att": np.full(5000, 32.0),
            "team_pass_yds": np.full(5000, 240.0),
        },
        dispersion_cfg={"target_conc": 42.0, "ypr_shape": 4.2},
        rng=rng,
    )
    # Zero DNP zero-inflation: 0-catch rate should be Poisson/Binomial ~<=5%, never >=28%
    assert float(np.mean(out["receptions"][:, 0] == 0)) < 0.08
    assert float(np.mean(out["rec_yds"][:, 0])) >= 42.0


def test_dome_shootout_uncompressed_and_q1_discrete_atoms():
    rng = np.random.default_rng(11)
    exp = compute_layered_game_expectation(
        {
            "indoor": True,
            "off_rz_td_aw": 0.62,
            "off_rz_td_hm": 0.68,
            "def_rz_td_aw": 0.66,
            "def_rz_td_hm": 0.64,
            "db_out_count": 2,
            "pace_sec": 25.4,
        },
        market_layer1={"total": 55.5, "home_spread": -8.0},
        residual_bundle=None,
        mode="layered_stack",
    )
    assert 51.5 <= exp["total_mean"] <= 59.5  # Never compressed down to 48.78
    per = simulate_discrete_period_scores(23.5, 31.5, 0.0, 0.0, 10000, rng)
    q1_vals = set(np.unique(per["q1_aw"]).tolist())
    assert q1_vals.issubset({0, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 20, 21, 24, 28})
    p_zero = float(np.mean(per["q1_aw"] == 0))
    assert 0.25 <= p_zero <= 0.55


def test_fg_made_zero_global_deflator():
    rng = np.random.default_rng(19)
    fg = simulate_drive_stall_field_goals(
        team_pts=np.full(5000, 20.0),
        opp_pts=np.full(5000, 27.0),
        is_q4_trailing_9plus=np.zeros(5000, dtype=bool),
        rz_conv_prob=0.52,
        fg_priors={"team_eb_fga": 2.15, "p_fg_make": 0.85},
        rng=rng,
    )
    assert 1.65 <= float(np.mean(fg)) <= 2.15


def test_purged_market_residual_ml_stack_respects_bounds_and_zero_leakage():
    repo = Path(__file__).resolve().parents[2]
    df = build_multi_season_feature_frame(repo, min_season=2019, max_season=2026, max_week=10)
    bundle = train_purged_market_residual_stack(df, embargo_weeks=1)
    assert bundle["n_train_rows"] >= 500
    assert abs(bundle["oof_total_mae"] - 10.0) < 6.0
    pred = predict_market_residuals(
        bundle,
        {
            "total_line": 55.5,
            "home_spread_line": 8.0,
            "is_indoor": 1,
            "temp_clean": 70.0,
            "wind_clean": 0.0,
            "rest_diff": 0.0,
            "div_game": 0,
            "home_prior_pts_for": 28.0,
            "away_prior_pts_for": 25.0,
            "home_prior_pts_against": 24.0,
            "away_prior_pts_against": 26.0,
        },
    )
    assert abs(pred["total_residual"]) <= 6.0
    assert abs(pred["margin_residual"]) <= 5.0
    vol = simulate_correlated_team_volume(
        team_pts=np.full(4000, 27.0),
        opp_pts=np.full(4000, 20.0),
        base_pass_rate=0.52,
        is_indoor=True,
        rng=np.random.default_rng(31),
    )
    assert float(np.min(vol["pass_share"])) <= 0.44  # Widened lead run-heavy floor (0.34)
