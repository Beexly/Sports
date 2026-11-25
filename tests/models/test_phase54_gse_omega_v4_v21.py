"""
Task 2 (Phase 54, V21) Tests:
  - BK-121: Switching-LDS QB/Coach State Propagator (0.64 offseason / 0.972 weekly QB play decay,
    +2.8 Kalman / +3.2 TrueSkill variance spikes on QB/coach change, 0.58x backup loss damping,
    K12 n/(n+160) QB2 archetype shrinkage).
  - BK-122: 100% Online <s Nested Pre-Season Controller + 3-Week Purged CPCV.
  - BK-123: Online Causal Two-Team FTN Ridge Deconvolution + Fast-Regime (alpha=0.032) Game-Total Engine.
  - BK-124: Exact 45-Tree Depth-2 JSON GBDT Serializer & Pure-NumPy Evaluator (< 1e-12 parity).
  - BK-125 (K05): 64-Member Deterministic Square-Root ETKF + 3-Regime DMA + Gaspari-Cohn Localization.
  - BK-126: Exact 2026 Schedule Graph-Laplacian (L_2026)^+ Effective Resistance + Leak-Cleaned Wk11 Holdout
    + Standalone CLI `gse_omega_v4_dynamic_engine.py` (--self-test & --injury-updates).
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np

from intelligence.models.phase54_gse_omega_v4_dynamic_switching_engine_v21 import (
    bk121_switching_lds_qb_coach_state_propagator,
    bk122_online_nested_pre_season_controller,
    bk123_online_ftn_ridge_deconvolution_and_fast_total,
    bk124_exact_45tree_depth2_gbdt_serializer,
    bk125_k05_shared_etkf_dma_state_bus,
    bk126_exact_2026_laplacian_effective_resistance,
    predict_45tree_gbdt_from_json,
    run_phase54_gse_omega_v4_v21,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_bk121_backup_loss_damping_and_switching_lds_variance_spikes():
    # Compare identical 17-pt loss under healthy veteran starter (450 plays) vs short-term backup (40 plays)
    res_starter = bk121_switching_lds_qb_coach_state_propagator(
        prior_elo=4.0,
        prior_kal_mu=4.0,
        prior_kal_var=5.0,
        prior_ts_mu=4.0,
        prior_ts_var=6.0,
        realized_margin=-14.0,
        expected_hfa=2.0,
        qb_decayed_plays=450.0,
        qb_changed=False,
        coach_changed=False,
    )
    res_backup = bk121_switching_lds_qb_coach_state_propagator(
        prior_elo=4.0,
        prior_kal_mu=4.0,
        prior_kal_var=5.0,
        prior_ts_mu=4.0,
        prior_ts_var=6.0,
        realized_margin=-14.0,
        expected_hfa=2.0,
        qb_decayed_plays=40.0,
        qb_changed=False,
        coach_changed=False,
    )
    assert res_backup["damping_factor"] == 0.58
    assert res_starter["damping_factor"] == 1.00
    # Backup loss preserves starter team rating much better than un-damped starter loss
    assert res_backup["post_elo"] > res_starter["post_elo"] + 0.5
    assert res_backup["post_kal_mu"] > res_starter["post_kal_mu"] + 0.2

    # Switching-LDS variance spike (+2.8 Kalman P_off, +3.2 TrueSkill var) when QB or coach changes
    res_switch = bk121_switching_lds_qb_coach_state_propagator(
        prior_elo=0.0,
        prior_kal_mu=0.0,
        prior_kal_var=5.0,
        prior_ts_mu=0.0,
        prior_ts_var=6.0,
        realized_margin=10.0,
        expected_hfa=2.0,
        qb_decayed_plays=200.0,
        qb_changed=True,
        coach_changed=False,
    )
    assert abs(res_switch["pre_kal_var_spiked"] - 7.8) < 1e-9
    assert abs(res_switch["pre_ts_var_spiked"] - 9.2) < 1e-9


def test_bk122_online_nested_controller_and_3wk_purged_cpcv():
    rng = np.random.default_rng(7)
    n = 360
    seasons = np.repeat(np.arange(2020, 2026), 60)
    weeks = np.tile(np.repeat(np.arange(1, 13), 5), 6)
    X = rng.normal(size=(n, 8))
    logits = 0.75 * X[:, 0] - 0.55 * X[:, 1] + 0.35 * X[:, 2]
    y = (rng.uniform(size=n) < (1.0 / (1.0 + np.exp(-logits)))).astype(int)

    ctrl = bk122_online_nested_pre_season_controller(
        X=X, y=y, seasons=seasons, weeks=weeks, eval_season=2025, embargo_weeks=3
    )
    assert ctrl["eval_season"] == 2025
    assert ctrl["max_train_season_used"] == 2024
    assert ctrl["cpcv_min_embargo_weeks_verified"] >= 3
    assert ctrl["selected_l2"] > 0.0
    assert 0 in ctrl["selected_feature_indices"]


def test_bk123_online_ftn_ridge_deconvolution_and_fast_total():
    # Synthetic two-team schedule where Team 0 faces elite pass-rush defenses
    games = [
        {"off": "KC", "def": "CLE", "pa_rate": 0.34, "motion_rate": 0.68, "plays": 65},
        {"off": "CLE", "def": "KC", "pa_rate": 0.22, "motion_rate": 0.45, "plays": 60},
        {"off": "KC", "def": "BAL", "pa_rate": 0.36, "motion_rate": 0.71, "plays": 68},
        {"off": "BAL", "def": "CLE", "pa_rate": 0.28, "motion_rate": 0.58, "plays": 62},
    ]
    dec = bk123_online_ftn_ridge_deconvolution_and_fast_total(
        ftn_team_games=games, ridge_lambda=1.75, home_team="KC", away_team="CLE", is_dome=False, wind_mph=8.0
    )
    assert dec["off_pa_deconv"]["KC"] > dec["off_pa_deconv"]["CLE"]
    assert 34.0 <= dec["fast_regime_total_proj"] <= 56.0


def test_bk124_exact_45tree_depth2_gbdt_json_parity():
    rng = np.random.default_rng(123)
    X_tr = rng.normal(size=(400, 10))
    y_tr = (0.8 * X_tr[:, 0] - 0.6 * X_tr[:, 1] + 0.5 * X_tr[:, 2] * X_tr[:, 3] + rng.normal(0, 0.7, 400) > 0).astype(int)
    X_te = rng.normal(size=(100, 10))

    ser = bk124_exact_45tree_depth2_gbdt_serializer(X_tr, y_tr, X_te)
    assert ser["n_trees"] == 45
    assert ser["max_depth"] == 2
    p_json = predict_45tree_gbdt_from_json(X_te, ser["json_bundle"])
    assert float(np.max(np.abs(p_json - ser["sklearn_probs"]))) < 1e-12


def test_bk125_etkf_dma_and_bk126_2026_laplacian():
    rng = np.random.default_rng(99)
    prior_ens = rng.normal(0.0, 1.5, size=(12, 64))
    H = np.zeros((4, 12))
    for i in range(4):
        H[i, i] = 1.0
    y_obs = np.array([1.2, -0.8, 0.5, 2.0])
    R_diag = np.full(4, 1.5)
    dist_mat = np.abs(np.subtract.outer(np.arange(12, dtype=float), np.arange(12, dtype=float)))

    etkf = bk125_k05_shared_etkf_dma_state_bus(
        prior_ensemble=prior_ens,
        H=H,
        y_obs=y_obs,
        R_diag=R_diag,
        prior_dma_weights=np.array([1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0]),
        dist_matrix=dist_mat,
        loc_radius=4.0,
    )
    assert etkf["ensemble_size"] == 64
    assert abs(sum(etkf["post_dma_weights"]) - 1.0) < 1e-12
    assert etkf["min_transform_eig"] >= 1.0 - 1e-12
    assert etkf["gaspari_cohn_far_zero_verified"] is True

    edges_2026 = [("KC", "BAL", 7.0), ("BUF", "MIA", 21.0), ("DET", "GB", 10.0), ("BAL", "BUF", 14.0), ("KC", "BUF", -9.0)]
    lap = bk126_exact_2026_laplacian_effective_resistance(edges_2026, "KC", "MIA")
    assert lap["r_eff"] > 0.0
    assert lap["r_eff"] != 0.22


def test_full_phase54_omega_v4_walkforward_and_standalone_cli():
    out = run_phase54_gse_omega_v4_v21()
    assert out["status"] == "OK"
    assert out["zero_bookmaker_verified"] is True
    assert out["walkforward_2016_2026"]["n_games"] >= 2750
    assert out["walkforward_2016_2026"]["brier"] <= 0.2175
    murphy = out["walkforward_2016_2026"]["murphy_decomposition"]
    assert abs((murphy["reliability"] - murphy["resolution"] + murphy["uncertainty"]) - out["walkforward_2016_2026"]["brier"]) < 1e-5
    assert 0.90 <= out["walkforward_2016_2026"]["probast_cal_slope"] <= 1.10
    assert out["walkforward_2016_2026"]["total_mae_pts"] < 11.0
    assert out["week11_2026_leak_cleaned_holdout"]["n_games"] == 13

    assert (REPO_ROOT / "data" / "engine" / "gse_omega_v4_trained_bundle.json").exists()
    assert (REPO_ROOT / "data" / "engine" / "gse_v4_critical_ablation_ledger.csv").exists()

    # Verify standalone CLI (--self-test and --injury-updates) + true zero-ML-dependency isolation
    cli_path = REPO_ROOT / "intelligence" / "models" / "gse_omega_v4_dynamic_engine.py"
    r1 = subprocess.run([sys.executable, str(cli_path), "--self-test"], capture_output=True, text=True, check=True)
    j1 = json.loads(r1.stdout)
    assert j1["self_test_passed"] is True
    assert j1["gbdt_45tree_max_diff"] < 1e-12

    iso_cmd = (
        "import importlib.util, sys; "
        f"spec = importlib.util.spec_from_file_location('omega_v4_cli', {str(cli_path)!r}); "
        "mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); "
        "heavy = [m for m in ('sklearn', 'lightgbm', 'catboost', 'scipy', 'pandas') if m in sys.modules]; "
        "assert not heavy, f'Leaked heavy deps: {heavy}'"
    )
    subprocess.run([sys.executable, "-c", iso_cmd], check=True)

    upd = json.dumps({"KC": {"qb_out": True, "backup_plays": 45, "backup_epa_pp": -0.09}})
    r2 = subprocess.run(
        [sys.executable, str(cli_path), "--week12-card", "--injury-updates", upd],
        capture_output=True,
        text=True,
        check=True,
    )
    j2 = json.loads(r2.stdout)
    assert len(j2["week12_games"]) == 16
    assert j2["injury_overrides_applied"] == ["KC"]
