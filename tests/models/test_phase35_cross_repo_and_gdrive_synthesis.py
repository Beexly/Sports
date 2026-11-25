"""
Unit & Integration Tests for Phase 35:
  - BK-43: Hazan (2022) Online Convex Optimization (Hedge) dynamic ensemble weights
  - BK-44: Anytime-Valid Ville/Shafer E-Process Martingale + Motif Proper Brier Skill Score
  - BK-45: Clean-Room Spatial Ghost Coverage Density, HMM Coverage Decoder & Within-Play EV
  - BK-46: nfl-farm Empirical Survivors (C5 CB1-Out, C13 Rookie Ramp, C27 Safety-Out Deep-Shell)
           + FantasyGuru Scheme Concentration & L4 Pivot Deltas
"""

from __future__ import annotations

from intelligence.kernels.cross_repo_and_gdrive_synthesis_v10 import (
    bk43_hazan_hedge_online_ensemble_update,
    bk44_eprocess_martingale_and_brier_skill,
    bk45_ghost_density_hmm_coverage_and_ev,
    bk46_nfl_farm_and_scheme_shift_modifiers,
)


def test_bk43_hazan_hedge_shifts_weight_to_lower_loss_expert() -> None:
    w0 = [0.25, 0.25, 0.25, 0.25]
    losses = [0.10, 0.45, 0.30, 0.50]
    out = bk43_hazan_hedge_online_ensemble_update(w0, losses, eta=2.0, min_weight=0.05)
    w1 = out["weights_next"]
    assert abs(sum(w1) - 1.0) < 1e-5
    assert w1[0] > w1[2] > w1[1] > w1[3]
    assert min(w1) >= 0.05 - 1e-6


def test_bk44_eprocess_martingale_rejects_null_on_real_edge_and_holds_on_noise() -> None:
    # Strong calibrated edge: model predicts 0.72 vs market 0.50, outcomes hit 75% (n=120)
    n = 120
    p = [0.72] * n
    q = [0.50] * n
    y = [1.0 if (i % 4 != 0) else 0.0 for i in range(n)]
    res = bk44_eprocess_martingale_and_brier_skill(p, q, y, alpha=0.05)
    assert res["e_value"] > 20.0
    assert res["reject_null_alpha"] is True
    assert res["brier_delta"] < 0.0
    assert res["motif_brier_skill_vs_base"] > 0.20

    # Zero-edge overconfident noise: model claims 0.70 vs market 0.50 but hits only 50%
    y_noise = [1.0 if (i % 2 == 0) else 0.0 for i in range(n)]
    res_n = bk44_eprocess_martingale_and_brier_skill(p, q, y_noise, alpha=0.05)
    assert res_n["e_value"] < 1.0
    assert res_n["reject_null_alpha"] is False


def test_bk45_ghost_density_and_hmm_man_zone_decoder() -> None:
    # Defender follows pre-snap motion closely (dx=1.2, dy=0.3) -> MAN_FOLLOW
    man_res = bk45_ghost_density_hmm_coverage_and_ev(
        air_yards=12.0, separation=3.5, cushion=5.0, motion_dx=1.2, motion_dy=0.3,
    )
    assert man_res["coverage_responsibility"] == "MAN_FOLLOW"
    assert man_res["hmm_posterior_man_prob"] >= 0.70
    assert man_res["within_play_ev_yds"] > 5.0

    # Defender stays stationary on pre-snap motion (dx=0.1, dy=0.1) -> ZONE_SPOT_DROP
    zone_res = bk45_ghost_density_hmm_coverage_and_ev(
        air_yards=12.0, separation=3.5, cushion=5.0, motion_dx=0.1, motion_dy=0.1,
    )
    assert zone_res["coverage_responsibility"] == "ZONE_SPOT_DROP"
    assert zone_res["hmm_posterior_man_prob"] <= 0.32


def test_bk46_nfl_farm_c5_c13_c27_survivors_and_scheme_pivots() -> None:
    # Safety Out caps deep WR explosives (C27) while boosting underneath TE volume!
    wr_deep = bk46_nfl_farm_and_scheme_shift_modifiers("WR_DEEP", opp_starting_safety_out=True)
    te_under = bk46_nfl_farm_and_scheme_shift_modifiers("TE", opp_starting_safety_out=True, is_rookie_wr_te=True, week=10, proe_delta_l4_vs_szn=0.05)
    assert wr_deep["explosive_multiplier"] < 0.90
    assert "C27_SAFETY_OUT_DEEP_SHELL_CAP" in wr_deep["active_signals"]
    assert te_under["volume_multiplier"] > 1.15
    assert "C27_SAFETY_OUT_UNDERNEATH_CHECKDOWN_BOOST" in te_under["active_signals"]
    assert "C13_ROOKIE_MIDSEASON_ROUTE_RAMP" in te_under["active_signals"]
    assert "SCHEME_L4_PASS_PIVOT_SURGE" in te_under["active_signals"]

    # Starting CB Out boosts outside WR separation (C5)
    cb_out = bk46_nfl_farm_and_scheme_shift_modifiers("WR1", opp_starting_cb_out=True, wr_funnel_share=0.29)
    assert abs(cb_out["sep_delta_yds"] - 0.079) < 1e-4
    assert "C5_STARTING_CB_OUT_SEP_BOOST" in cb_out["active_signals"]
    assert "SCHEME_WR1_TARGET_FUNNEL" in cb_out["active_signals"]
