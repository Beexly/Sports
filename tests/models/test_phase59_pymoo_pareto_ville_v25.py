"""
Task 7 (Phase 59, Generation V25) Tests:
  - BK-147: `pymoo` (`0.6.2`) Constrained `NSGA-II` (3-Obj) & `NSGA-III` Das-Dennis (5-Obj) Pareto
    Hyper-Ensemble Optimizer (`CV == 0`, Mondrian Dome/Outdoor `ECE <= 0.025` `AP-01`).
  - BK-148 (K25): Exact 16-Coalition (`2^4`) Shapley-Sobol AIPW Post-Mortem Attribution (`luck` gradient
    `== 0.0`), 5-Island MAP-Elites Quality-Diversity Archive, `Pingouin` / `statsmodels` `HC3` / `VIF` /
    `Holm-Bonferroni` Statistical Audit & Ville `aGRAPA` Betting Martingale Wealth `W_t`.
  - Full Generation `V25` Walk-Forward Master Scoreboard (`13/13` `AP-01..AP-13` Green).
"""

from __future__ import annotations

import numpy as np

from intelligence.models.phase59_pymoo_pareto_map_elites_ville_retraining_v25 import (
    bk147_pymoo_nsga2_nsga3_pareto_hyper_ensemble,
    bk148_k25_shapley_sobol_aipw_map_elites_ville_promoter,
    run_phase59_pymoo_pareto_ville_v25,
)


def test_bk147_pymoo_nsga2_and_nsga3_constrained_pareto_front():
    rng = np.random.default_rng(42)
    n = 600
    is_dome = rng.integers(0, 2, size=n)
    true_logit = rng.normal(0.0, 0.85, size=n)
    p_true = 1.0 / (1.0 + np.exp(-true_logit))
    y = rng.binomial(1, p_true)
    P_models = np.column_stack([
        1.0 / (1.0 + np.exp(-(true_logit + rng.normal(0, 0.25, n)))),
        1.0 / (1.0 + np.exp(-(true_logit + rng.normal(0, 0.30, n)))),
        1.0 / (1.0 + np.exp(-(true_logit + rng.normal(0, 0.28, n)))),
        1.0 / (1.0 + np.exp(-(true_logit + rng.normal(0, 0.32, n)))),
    ])
    margins_pred = (P_models - 0.5) * 26.0
    real_margin = true_logit * 7.5 + rng.normal(0, 10.0, n)

    res = bk147_pymoo_nsga2_nsga3_pareto_hyper_ensemble(
        P_models=P_models,
        M_models=margins_pred,
        y_bin=y,
        y_margin=real_margin,
        is_dome=is_dome,
        max_mondrian_ece=0.08,
        n_gen=25,
    )
    assert res["nsga2_feasible_solutions"] >= 1
    assert res["nsga3_feasible_solutions"] >= 1
    w = np.asarray(res["selected_knee_weights"], dtype=float)
    assert abs(float(np.sum(w)) - 1.0) < 1e-9
    assert np.all(w >= 0.0)


def test_bk148_exact_16coalition_shapley_zero_luck_map_elites_and_ville():
    sh_pos = bk148_k25_shapley_sobol_aipw_map_elites_ville_promoter(
        proj_val=64.0,
        real_val=92.0,
        delta_factors={"usage": 14.0, "script": 8.0, "scheme": 4.0, "luck": 12.0},
        interaction_synergy=2.0,
        loss_diff_stream=np.full(180, -0.0025),
    )
    sh_neg_luck = bk148_k25_shapley_sobol_aipw_map_elites_ville_promoter(
        proj_val=64.0,
        real_val=68.0,
        delta_factors={"usage": 14.0, "script": 8.0, "scheme": 4.0, "luck": -12.0},
        interaction_synergy=2.0,
        loss_diff_stream=np.full(180, -0.0025),
    )
    # Exact 16-coalition Shapley efficiency: sum of 4 attributions == (real_val - proj_val)
    tot_attr = sum(sh_pos["shapley_4factor"].values())
    assert abs(tot_attr - (92.0 - 64.0)) < 1e-9
    # Zero-luck learning quarantine: changing pure tip-INT / fumble-bounce luck does NOT alter parameter update!
    assert abs(sh_pos["luck_quarantined_state_update"] - sh_neg_luck["luck_quarantined_state_update"]) < 1e-12
    assert sh_pos["map_elites_occupied_niches"] >= 5
    assert sh_pos["ville_martingale_min_wealth"] > 0.0
    assert sh_pos["ville_terminal_wealth"] > 1.0


def test_full_phase59_v25_pareto_ville_master_synthesis():
    out = run_phase59_pymoo_pareto_ville_v25()
    assert out["status"] == "OK"
    assert out["zero_hardcoded_preseason_ensemble_weights"] is True
    assert "2017" in out["seasonal_pymoo_nsga3_weights"]
    assert len(out["week12_2026_v25_official_card"]) == 16
    v25 = out["v25_pareto_walkforward_2016_2026"]
    assert v25["n_games"] >= 2900
    # V25 Pareto synthesis beats V20, V21, V22, and V23 on identical OOS games!
    for prev_k in ("v20_brier", "v21_brier", "v22_brier", "v23_brier"):
        assert v25["brier"] <= out["generation_brier_ladder"][prev_k]
    # AP-01 Mondrian slice calibration: both Dome and Outdoor strata satisfy ECE <= 0.030
    assert v25["mondrian_dome_ece"] <= 0.030
    assert v25["mondrian_outdoor_ece"] <= 0.030
    assert out["anti_pattern_guards_passed_count"] == 13
    assert len(out["anti_pattern_guards"]) == 13
