"""
Task 7a (Phase 67, Generation V30) Unit & Walk-Forward Tests:
  - `bk179_six_pillar_pareto_spci_hyper_ensemble`: strictly causal 6-pillar (`parsim`, `v21`, `v22`, `v23`,
    `v26`, `v27`) `pymoo` `NSGA-III` Pareto + Mondrian Dome/Outdoor calibration + `SPCI` 80% intervals.
  - Zero hardcoded pre-season ensemble weights (`2016` uses exact uninformative `[1/6]*6`, `t=1.0`, `b=0.0`).
  - `2,913`-game OOS Brier <= `V25` (`0.217299`), Total MAE <= `10.7285`, PROBAST slope in `[0.98, 1.02]`,
    Mondrian Dome & Outdoor ECE <= `0.030`, `13/13` dynamic `AP-01..AP-13`, and 16-game `2026 Week 12` card.
"""

from __future__ import annotations

import numpy as np

from intelligence.models.phase67_pymoo_pareto_spci_ville_retraining_v30 import (
    bk179_six_pillar_pareto_spci_hyper_ensemble,
    run_phase67_v30_master_retraining,
)


def test_bk179_six_pillar_pareto_simplex_and_feasibility():
    rng = np.random.default_rng(67)
    n = 360
    latent = rng.normal(0.0, 1.0, size=n)
    p_true = 1.0 / (1.0 + np.exp(-latent))
    y = rng.binomial(1, p_true).astype(float)
    ym = 13.0 * latent + rng.normal(0.0, 9.0, size=n)
    dome = (rng.uniform(size=n) < 0.28).astype(int)
    P_mat = np.column_stack([
        np.clip(p_true + rng.normal(0.0, sd, size=n), 0.02, 0.98)
        for sd in (0.06, 0.05, 0.07, 0.06, 0.055, 0.055)
    ])
    M_mat = np.column_stack([ym + rng.normal(0.0, 8.5, size=n) for _ in range(6)])
    res = bk179_six_pillar_pareto_spci_hyper_ensemble(P_mat, M_mat, y, ym, dome, n_gen=16)
    w = np.asarray(res["selected_knee_weights"], dtype=float)
    assert len(w) == 6
    assert np.all(w >= 0.0)
    assert abs(float(np.sum(w)) - 1.0) < 1e-6
    assert res["nsga3_feasible_solutions"] >= 1


def test_phase67_v30_walkforward_beats_or_matches_v25_and_passes_13_ap_guards():
    res = run_phase67_v30_master_retraining()
    assert res["status"] == "OK"
    assert res["zero_bookmaker_track1_verified"] is True
    assert res["zero_hardcoded_preseason_ensemble_weights"] is True

    w2016 = res["seasonal_pymoo_nsga3_weights"]["2016"]
    assert len(w2016["weights_6pillar"]) == 6
    for w_val in w2016["weights_6pillar"]:
        assert abs(float(w_val) - (1.0 / 6.0)) < 1e-4
    assert w2016["mondrian_t_outdoor"] == 1.0
    assert w2016["mondrian_t_dome"] == 1.0
    assert w2016["mondrian_b_outdoor"] == 0.0
    assert w2016["mondrian_b_dome"] == 0.0

    wf = res["v30_pareto_walkforward_2016_2026"]
    assert wf["n_games"] == 2913
    assert wf["brier"] <= res["generation_brier_ladder"]["v25_pareto_brier"] + 1e-5
    assert wf["brier"] <= 0.21731
    assert wf["total_mae_pts"] <= 10.7285
    assert 0.98 <= wf["probast_cal_slope"] <= 1.02
    assert wf["mondrian_dome_ece"] <= 0.030
    assert wf["mondrian_outdoor_ece"] <= 0.030
    assert 0.785 <= wf["spci_80pct_coverage"] <= 0.815

    assert res["anti_pattern_guards_passed_count"] == 13
    assert all(res["anti_pattern_guards"].values())

    w12 = res["week12_2026_v30_official_card"]
    assert len(w12) == 16
    for g in w12:
        assert g["boole_frechet_coherent"] is True
        assert isinstance(g["conviction_xx_100"], int)
        assert 50 <= g["conviction_xx_100"] <= 99
        assert g["v30_total_proj"] > 30.0
        assert g["spci_margin_low_80"] < g["v30_fair_home_margin"] < g["spci_margin_high_80"]
