#!/usr/bin/env python3
"""
Verification suite for Wiring Order V2 Worker `w1-s03`:
  - Items B & AC: Millington & Powers (2026) `treecomp` similarity, McCaffrey ESS,
    Two-Stage Hurdle Forest, grid boundary detection/expansion, empirical shrinkage
    c_hat = 20.7, ingestion QA range gate, and boosted-tree scope guard.
  - Item G: Decroos (2020) k=10 VAEP per 60-snap exposure (fused vs atomic),
    Brier vs Log-Loss scoring-rule governance, and OOS calibration curve + thin-margin check.
  - Item H: Parikh (2015) strict per-position DFS features (`SharedPositionFeatureDefectError`),
    centered `f2`/`f4` matchup score non-collapse, k_KNN sweep, and Ridge `lambda_1SE`.
  - Item R: Feature Registration Standard (bitemporal `as_of_ts < kickoff_ts`, `validity_flag`,
    `games_played` with totals, ISLR Ch. 3 `block_f_statistic`, `vif_decision`, outcome ban,
    and Hamadani logistic-first screening gate).
  - Item S: Count-Model & Exposure Constitution (`exposure_offset = log(E_i)`, NB2 vs Poisson
    `dispersion_by_market`, `era_field`, CASI Ch. 8.3 truncated quadratic Poisson histogram,
    CASI Ch. 5.3-5.5 Lindsey 7-parameter flexible family vs 2-param Gamma/Normal OOS benchmark,
    paired counting + rate fields, and Parikh Eq. 2.1 per-component `floor()` scoring -> 22 pts).
  - Item Z: Bunker Pub. 8 `label_validation_block`, `substitute_target_delta`, Takeuchi S3P
    bidirectional pattern mining + Bunker Pub. 2 event-table leakage check, and Parikh Table B.1
    discrete 8-PA + 9-YA D/ST tier-distribution model wired into `dk_200pt_situational_dfs_and_projection_engine.py`.
  - Item M: CASI Ch. 11 B=8,000 BCa interval (`bca_eigenvalue_band`) + Hotelling-Jeffreys
    posterior correlation intervals in `sgp_correlation_estimator.py` and `sgp_correlations.json`.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from sklearn.ensemble import (
    ExtraTreesRegressor,
    GradientBoostingRegressor,
    HistGradientBoostingRegressor,
    RandomForestClassifier,
    RandomForestRegressor,
)

from intelligence.dfs.dk_200pt_situational_dfs_and_projection_engine import (
    construct_and_verify_200pt_dk_championship_portfolio,
    evaluate_360_degree_picks_props_parlays_and_sgps,
)
from intelligence.dfs.parikh_position_features_and_count_scoring import (
    BitemporalLeakageError,
    ConstantPositionScoreDefectError,
    DFS_CALIBRATION_OUT_PATH,
    DeterministicOutcomeFeatureError,
    EventTableLabelLeakageError,
    LIVE_W11_DIR,
    MissingGamesPlayedWithTotalsError,
    PARIKH_ALT_CALIBRATION_OUT_PATH,
    PARIKH_PA_8_TIERS,
    PARIKH_YA_9_TIERS,
    POSITION_FEATURE_SPECS,
    REQUIRED_DFS_POSITIONS,
    SharedPositionFeatureDefectError,
    UnpairedRateOnlyValuationError,
    UnvalidatedSubstituteLabelError,
    WEEK12_DFS_AUDIT_MD_OUT_PATH,
    WEEK12_DFS_AUDIT_OUT_PATH,
    audit_sequence_label_removal_against_event_table,
    bergman_expected_max_two_normal,
    build_multi_position_dfs_panel,
    compute_parikh_centered_matchup_score,
    enforce_bitemporal_and_registration_gates,
    enforce_paired_counting_and_rate_fields,
    enforce_vif_collinearity_gate,
    fit_count_model_with_exposure_offset,
    fit_lindsey_7param_exponential_family_vs_parametric,
    fit_truncated_quadratic_poisson_histogram,
    newell_61_partition_pwl_sd,
    project_dst_tier_distribution,
    score_draftkings_classic_with_floor_audit,
    score_espn_parikh_eq2_1,
    tune_position_knn_and_ridge_1se,
    validate_per_position_feature_sets,
    validate_substitute_label,
)
from intelligence.props.sgp_correlation_estimator import (
    CALIBRATION_SGP_OUT_JSON,
    OUT_JSON as SGP_CORRELATIONS_JSON_PATH,
    compute_nelsen_tau_inversion_and_tail_dependence,
    evaluate_nelsen_sgp_multileg_compatibility,
    jeffreys_correlation_posterior_interval,
)
from intelligence.props.treecomp_forest_similarity_and_vaep import (
    CALIBRATION_OUT_PATH as TREECOMP_VAEP_JSON_PATH,
    GRADIENT_BOOSTING_SIMILARITY_STATUS,
    IngestionQARangeError,
    SUPPORTED_FOREST_FAMILIES,
    ScoringRuleMismatchError,
    TwoStageHurdleForest,
    UnsupportedBoostedTreeSimilarityError,
    WAR_ROOM_REFERENCE_C_HAT,
    ZeroConflatedTargetError,
    audit_hurdle_target_choice,
    audit_player_ingestion_qa,
    check_grid_boundary_hits,
    compute_mccaffrey_ess,
    enforce_scoring_rule_by_aggregation,
    estimate_playing_time_shrinkage_c_with_selection_audit,
    extract_similarity,
    shrink_rate_with_playing_time,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


# ---------------------------------------------------------------------------
# 1. Items B & AC: treecomp, Hurdle Forest, Shrinkage, QA Gate, Scope Guard
# ---------------------------------------------------------------------------


def test_treecomp_exact_prediction_recovery_and_curated_reference_separation() -> None:
    rng = np.random.default_rng(20261129)
    X_train = rng.normal(size=(140, 6))
    y_train = 4.5 * X_train[:, 0] - 2.0 * (X_train[:, 1] ** 2) + rng.normal(scale=0.6, size=140)
    X_new = rng.normal(size=(20, 6))
    X_curated = X_train[:45].copy()

    for model in (
        RandomForestRegressor(n_estimators=60, min_samples_leaf=3, random_state=11).fit(X_train, y_train),
        ExtraTreesRegressor(n_estimators=60, min_samples_leaf=3, bootstrap=False, random_state=11).fit(X_train, y_train),
        ExtraTreesRegressor(n_estimators=60, min_samples_leaf=3, bootstrap=True, max_samples=0.8, random_state=11).fit(X_train, y_train),
    ):
        W_exact = extract_similarity(model, X_new, X_train)
        assert W_exact.shape == (20, 140)
        assert np.all(W_exact >= 0.0)
        assert np.allclose(W_exact.sum(axis=1), 1.0, atol=1e-12)
        recovered = W_exact @ y_train
        direct = model.predict(X_new)
        assert np.allclose(recovered, direct, atol=1e-12)

        # Curated reference separation (ref_data != train_data)
        W_cur = extract_similarity(model, X_new, X_curated)
        assert W_cur.shape == (20, 45)
        assert np.all(W_cur >= 0.0)
        assert np.allclose(W_cur.sum(axis=1), 1.0, atol=1e-12)
        ess_vals = compute_mccaffrey_ess(W_cur)
        assert np.all((ess_vals >= 1.0) & (ess_vals <= 45.0 + 1e-9))

    y_cls = (y_train > np.median(y_train)).astype(int)
    rfc = RandomForestClassifier(n_estimators=60, min_samples_leaf=3, random_state=19).fit(X_train, y_cls)
    W_cls = extract_similarity(rfc, X_new, X_train)
    assert np.allclose(W_cls @ y_cls, rfc.predict_proba(X_new)[:, 1], atol=1e-12)


def test_treecomp_rejects_boosted_trees_and_enforces_delivery22_scope() -> None:
    assert SUPPORTED_FOREST_FAMILIES == ["RandomForest", "ranger"]
    assert GRADIENT_BOOSTING_SIMILARITY_STATUS == "OPEN_BUILD_ITEM_NOT_CLAIMED_BY_TREECOMP"

    rng = np.random.default_rng(7)
    X = rng.normal(size=(50, 4))
    y = rng.normal(size=50)
    gbr = GradientBoostingRegressor(n_estimators=20, random_state=7).fit(X, y)
    hgbr = HistGradientBoostingRegressor(max_iter=20, random_state=7).fit(X, y)

    with pytest.raises(UnsupportedBoostedTreeSimilarityError):
        extract_similarity(gbr, X[:5], X)
    with pytest.raises(UnsupportedBoostedTreeSimilarityError):
        extract_similarity(hgbr, X[:5], X)


def test_two_stage_hurdle_forest_boundary_expansion_and_zero_conflation_gate() -> None:
    # Zero-conflated EPA/QBR target must be blocked
    with pytest.raises(ZeroConflatedTargetError):
        audit_hurdle_target_choice("QBR_reg_zero_floor")
    ok_target = audit_hurdle_target_choice("receiving_yards")
    assert ok_target["preferred_nonnegative_value_family"] is True

    # Boundary detection on Millington & Powers' mtry=1 and min_node_size=5 optima
    b_check = check_grid_boundary_hits(
        {"mtry": 1, "min_node_size": 5, "max_depth": 8},
        {"mtry": [1, 2, 4, 8], "min_node_size": [5, 10, 25], "max_depth": [4, 8, 16]},
        n_features=10,
    )
    assert b_check["grid_boundary_flag"] is True
    assert b_check["mtry_1_random_split_warning"] is True
    assert min(b_check["expanded_grid"]["min_node_size"]) < 5
    assert 3 in b_check["expanded_grid"]["mtry"]

    # Fit TwoStageHurdleForest on zero-inflated synthetic player outcomes
    rng = np.random.default_rng(99)
    n = 160
    X_df = pd.DataFrame(rng.normal(size=(n, 5)), columns=["f0", "f1", "f2", "f3", "f4"])
    active = rng.uniform(size=n) < (1.0 / (1.0 + np.exp(-1.5 * X_df["f0"])))
    y = np.where(active, np.maximum(1.0, 45.0 + 15.0 * X_df["f1"] + rng.normal(scale=6.0, size=n)), 0.0)
    meta = pd.DataFrame(
        {
            "player_id": [f"P{i:03d}" for i in range(n)],
            "player_display_name": [f"Player {i}" for i in range(n)],
            "game_id": [f"2026_{(i % 10) + 1:02d}_A_B" for i in range(n)],
            "team": ["DET"] * n,
            "season": [2026] * n,
            "week": [(i % 10) + 1 for i in range(n)],
        }
    )
    hf = TwoStageHurdleForest(target_name="receiving_yards", n_estimators=40, ess_floor=15.0, seed=99)
    hf.fit(X_df.iloc[:130], y[:130], meta.iloc[:130], X_val=X_df.iloc[130:], y_val=y[130:])
    preds = hf.predict_with_comps(X_df.iloc[130:136], query_metadata=meta.iloc[130:136], top_k=10)
    assert len(preds) == 6
    for rec in preds:
        assert "comp_top10_mass_by_stage" in rec
        assert "ess_by_stage" in rec
        assert rec["ess_by_stage"]["stage1_positive_hurdle"] > 0.0
        assert rec["ess_by_stage"]["stage2_conditional_magnitude"] > 0.0
        assert isinstance(rec["fragile_low_ess"], bool)
        assert len(rec["top_comps"]) > 0
        assert "n_estimators" in rec["hyperparameters"]
        assert "mtry" in rec["hyperparameters"]


def test_war_room_shrinkage_fixture_and_ingestion_qa_outlier_gate() -> None:
    # Exact Millington & Powers Eq. 3 worked example: 26 * 64.7 / (26 + 20.7) = 36.021
    val = shrink_rate_with_playing_time(64.7, 26.0, c_hat=WAR_ROOM_REFERENCE_C_HAT)
    assert round(float(val), 3) == 36.021

    early = pd.DataFrame(
        {
            "player_id": ["p1", "p2", "p3", "p4", "p5", "p6"],
            "attempts": [250.0, 220.0, 190.0, 180.0, 18.0, 12.0],
            "rate_metric": [72.0, 65.0, 58.0, 61.0, 28.0, 22.0],
        }
    )
    late = pd.DataFrame(
        {
            "player_id": ["p1", "p2", "p3", "p4"],
            "attempts": [260.0, 210.0, 205.0, 195.0],
            "rate_metric": [69.0, 63.0, 60.0, 59.0],
        }
    )
    sh_audit = estimate_playing_time_shrinkage_c_with_selection_audit(early, late)
    assert sh_audit["war_room_fixture_exact_match"] is True
    assert sh_audit["shrinkage_selection_audit"]["n_continuing"] == 4
    assert sh_audit["shrinkage_selection_audit"]["n_one_and_done"] == 2
    assert sh_audit["shrinkage_selection_audit"]["selection_bias_detected"] is True

    # Corrupted Millington & Powers Table 1 extreme rows must fail ingestion QA
    dirty_df = pd.DataFrame(
        [
            {"player_id": "ok1", "player_name": "Clean Starter", "passer_rating": 98.4, "ypa": 7.6, "final_games": 12, "attempts_window": 340},
            {"player_id": "bad_pr", "player_name": "Outlier PR", "passer_rating": 648.4, "ypa": 7.4, "final_games": 10, "attempts_window": 100},
            {"player_id": "bad_ypa", "player_name": "Outlier YPA", "passer_rating": 110.0, "ypa": 26.0, "final_games": 10, "attempts_window": 100},
            {"player_id": "bad_fg", "player_name": "One Game", "passer_rating": 92.0, "ypa": 7.1, "final_games": 1, "attempts_window": 25},
        ]
    )
    with pytest.raises(IngestionQARangeError):
        audit_player_ingestion_qa(dirty_df, min_games_floor=2, min_attempts_floor=15, strict=True)
    clean_df, rejected = audit_player_ingestion_qa(dirty_df, min_games_floor=2, min_attempts_floor=15, strict=False)
    assert len(clean_df) == 1
    assert len(rejected) == 3


# ---------------------------------------------------------------------------
# 2. Item G: Decroos VAEP & Scoring-Rule Calibration Curve
# ---------------------------------------------------------------------------


def test_decroos_vaep_scoring_rule_governance_and_calibrated_artifact() -> None:
    assert enforce_scoring_rule_by_aggregation("vaep_player_rating", "brier_score")["governance_pass"] is True
    assert enforce_scoring_rule_by_aggregation("simulation_trajectory", "log_loss")["governance_pass"] is True

    with pytest.raises(ScoringRuleMismatchError):
        enforce_scoring_rule_by_aggregation("vaep_player_rating", "log_loss")
    with pytest.raises(ScoringRuleMismatchError):
        enforce_scoring_rule_by_aggregation("simulation_trajectory", "brier_score")
    with pytest.raises(ScoringRuleMismatchError):
        enforce_scoring_rule_by_aggregation("vaep_player_rating", "auroc")

    assert TREECOMP_VAEP_JSON_PATH.exists()
    blob = json.loads(TREECOMP_VAEP_JSON_PATH.read_text(encoding="utf-8"))
    assert blob["supported_forest_families"] == ["RandomForest", "ranger"]
    assert blob["gradient_boosting_similarity_status"] == "OPEN_BUILD_ITEM_NOT_CLAIMED_BY_TREECOMP"

    item_b = blob["items_wired"]["Item_B_and_AC_treecomp_and_hurdle_forest"]
    for mkt in item_b["hurdle_markets"].values():
        assert mkt["exact_prediction_recovery_verified"] is True
        assert mkt["week12_projections_count"] > 0

    item_g = blob["items_wired"]["Item_G_decroos_vaep_and_scoring_rule_calibration"]
    assert item_g["lookahead_k_plays"] == 10
    assert item_g["n_scrimmage_plays_2026_w1_w11"] > 15000
    sc_cal = item_g["p_scores_k10_calibration_report"]
    assert sc_cal["beats_class_prior_brier"] is True
    assert sc_cal["decroos_reference_comparison"]["vaep_151_xgboost_brier"] == 0.00966
    assert sc_cal["decroos_reference_comparison"]["class_prior_baseline_brier"] == 0.01128
    assert len(sc_cal["calibration_curve_bins"]) >= 5
    top_p = item_g["top_25_vaep_per_60_snaps"][0]
    assert "fused_vaep_per_60_snaps" in top_p
    assert "atomic_vaep_per_60_snaps" in top_p


# ---------------------------------------------------------------------------
# 3. Items H, R, S, Z: Parikh DFS Features, Registration, Counts & D/ST Tiers
# ---------------------------------------------------------------------------


def test_item_h_per_position_feature_gate_and_parikh_constant_collapse_fix() -> None:
    pos_map = {p: [s["name"] for s in POSITION_FEATURE_SPECS[p]] for p in REQUIRED_DFS_POSITIONS}
    audit = validate_per_position_feature_sets(pos_map)
    assert audit["all_distinct"] is True
    assert set(audit["positions_checked"]) == {"QB", "RB", "WR", "TE", "K", "DST"}

    shared_defect = {
        "QB": ["f1", "f2", "f3", "f4"],
        "WR": ["f1", "f2", "f3", "f4"],
    }
    with pytest.raises(SharedPositionFeatureDefectError):
        validate_per_position_feature_sets(shared_defect)

    f1 = np.array([22.4, 18.1, 14.5, 25.0])
    f3 = np.array([19.0, 23.5, 16.2, 21.8])
    res = compute_parikh_centered_matchup_score(f1, float(np.mean(f1)), f3, float(np.mean(f3)))
    assert res["buggy_printed_formula_var"] == 0.0
    assert res["centered_score_var"] > 0.0
    assert res["non_collapse_verified"] is True

    with pytest.raises(ConstantPositionScoreDefectError):
        compute_parikh_centered_matchup_score(np.array([15.0, 15.0, 15.0]), 15.0, np.array([15.0, 15.0, 15.0]), 15.0)


def test_item_r_bitemporal_leakage_totals_outcome_ban_and_vif_gate() -> None:
    with pytest.raises(BitemporalLeakageError):
        enforce_bitemporal_and_registration_gates(
            ["games_played", "lag_targets"],
            as_of_ts="2026-11-29T18:05:00Z",
            kickoff_ts="2026-11-29T18:00:00Z",
        )
    with pytest.raises(MissingGamesPlayedWithTotalsError):
        enforce_bitemporal_and_registration_gates(
            ["season_total_passing_yards", "lag_pass_td"],
            as_of_ts="2026-11-29T12:00:00Z",
            kickoff_ts="2026-11-29T18:00:00Z",
        )
    with pytest.raises(DeterministicOutcomeFeatureError):
        enforce_bitemporal_and_registration_gates(
            ["games_played", "WinningTeam"],
            as_of_ts="2026-11-29T12:00:00Z",
            kickoff_ts="2026-11-29T18:00:00Z",
        )

    rng = np.random.default_rng(123)
    f_base = rng.normal(size=120)
    df_col = pd.DataFrame(
        {
            "games_played": rng.integers(2, 11, size=120).astype(float),
            "f_primary": f_base,
            "f_collinear_dup": f_base + rng.normal(scale=0.02, size=120),
            "f2_form_delta": rng.normal(size=120),
        }
    )
    y_col = 3.0 * f_base + 1.5 * df_col["f2_form_delta"].to_numpy() + rng.normal(size=120)
    retained, vif_rep = enforce_vif_collinearity_gate(df_col, y_col, vif_threshold=10.0)
    assert vif_rep["max_vif_before"] > 10.0
    assert vif_rep["max_vif_after"] <= 10.0
    assert "delta_r2_cost" in vif_rep
    assert len(retained) == 3


def test_item_s_parikh_eq2_1_floor_scoring_count_offsets_lindsey_and_paired_rates() -> None:
    # Exact Parikh Eq. 2.1 worked thesis example: 294 pass yds, 2 TD, 2 INT, 37 rush yds, 1 TD, 1 FL -> 22 pts
    eq21 = score_espn_parikh_eq2_1(
        pass_yds=294, pass_td=2, interceptions=2, rush_yds=37, rush_td=1, fumbles_lost=1
    )
    assert eq21["espn_floored_points"] == 22
    assert eq21["espn_unfloored_points"] == pytest.approx(23.46, abs=1e-4)
    assert eq21["unfloored_upward_drift"] == pytest.approx(1.46, abs=1e-4)

    dk_sc = score_draftkings_classic_with_floor_audit(
        pass_yds=304.8, pass_td=2, interceptions=1, rush_yds=24.6, rush_td=0
    )
    assert dk_sc["milestone_bonus_points"] == 3.0
    assert dk_sc["dk_component_floored_points"] < dk_sc["dk_unfloored_continuous_points"]

    with pytest.raises(UnpairedRateOnlyValuationError):
        enforce_paired_counting_and_rate_fields({"player": "RateOnly", "projected_rate_fpts_per_exposure": 0.45})

    rng = np.random.default_rng(55)
    exp_tr = rng.uniform(15.0, 65.0, size=200)
    x_tr = rng.normal(size=(200, 2))
    lam_tr = exp_tr * np.exp(-2.2 + 0.35 * x_tr[:, 0])
    # Overdispersed Gamma-Poisson (NB2) draws
    gamma_noise = rng.gamma(shape=4.0, scale=0.25, size=200)
    y_tr = rng.poisson(lam_tr * gamma_noise).astype(float)
    exp_te = rng.uniform(15.0, 65.0, size=60)
    x_te = rng.normal(size=(60, 2))
    y_te = rng.poisson(exp_te * np.exp(-2.2 + 0.35 * x_te[:, 0])).astype(float)

    cnt_rep = fit_count_model_with_exposure_offset(y_tr, exp_tr, x_tr, y_te, exp_te, x_te, "offense_snaps")
    assert cnt_rep["selected_family"] == "NB2"
    assert cnt_rep["exposure_offset"] == "log(offense_snaps)"
    assert cnt_rep["count_model_negative_fitted_share"] == 0.0

    hist_rep = fit_truncated_quadratic_poisson_histogram(y_tr, exp_tr, min_exposure_threshold=20.0, n_bins=10)
    assert hist_rep["n_retained_above_truncation"] > 0
    assert len(hist_rep["fitted_bin_counts"]) == 10

    y_pos_tr = rng.gamma(shape=2.5, scale=22.0, size=300)
    y_pos_te = rng.gamma(shape=2.5, scale=22.0, size=90)
    lind_rep = fit_lindsey_7param_exponential_family_vs_parametric(y_pos_tr, y_pos_te, n_bins=18)
    assert lind_rep["n_parameters_flexible"] == 7
    assert np.isfinite(lind_rep["flexible_vs_parametric_delta"])


def test_item_z_substitute_validation_event_leakage_and_dst_8pa_9ya_tiers() -> None:
    rng = np.random.default_rng(77)
    noise_lbl = rng.integers(0, 2, size=300).astype(bool)
    noise_out = rng.integers(0, 2, size=300)
    with pytest.raises(UnvalidatedSubstituteLabelError):
        validate_substitute_label(noise_lbl, noise_out, label_name="unvalidated_noise", strict=True)

    # Bunker Pub. 2 event-table leakage check: prose removing {6, 11} on 'conceding' must fail!
    vocab = {
        6: {"token": "FG_OWN", "is_scoring_label_event": True, "side": "scoring"},
        11: {"token": "TD_OWN", "is_scoring_label_event": True, "side": "scoring"},
        18: {"token": "FG_OPP", "is_scoring_label_event": True, "side": "conceding"},
        23: {"token": "TD_OPP", "is_scoring_label_event": True, "side": "conceding"},
    }
    with pytest.raises(EventTableLabelLeakageError):
        audit_sequence_label_removal_against_event_table(vocab, "conceding", removed_event_ids=[6, 11], strict=True)
    clean_audit = audit_sequence_label_removal_against_event_table(vocab, "conceding", removed_event_ids=[18, 23], strict=True)
    assert clean_audit["leakage_audit_pass"] is True

    # Parikh Table B.1 8-PA + 9-YA tier distribution
    assert len(PARIKH_PA_8_TIERS) == 8
    assert len(PARIKH_YA_9_TIERS) == 9
    dst_proj = project_dst_tier_distribution(expected_points_allowed=19.5, expected_yards_allowed=315.0, expected_sacks=3.1)
    assert len(dst_proj["pa_8_tier_probabilities"]) == 8
    assert len(dst_proj["ya_9_tier_probabilities"]) == 9
    assert sum(dst_proj["pa_8_tier_probabilities"].values()) == pytest.approx(1.0, abs=1e-3)
    assert sum(dst_proj["ya_9_tier_probabilities"].values()) == pytest.approx(1.0, abs=1e-3)

    # Verify emitted DFS calibration & pure 7-bit ASCII Week 12 audit artifacts
    assert DFS_CALIBRATION_OUT_PATH.exists()
    assert WEEK12_DFS_AUDIT_OUT_PATH.exists()
    w12_raw = WEEK12_DFS_AUDIT_OUT_PATH.read_text(encoding="utf-8")
    assert all(ord(ch) < 128 for ch in w12_raw), "docs/dfs research artifact must be pure 7-bit ASCII"

    dfs_cal = json.loads(DFS_CALIBRATION_OUT_PATH.read_text(encoding="utf-8"))
    iz = dfs_cal["items_wired"]["Item_Z_substitute_targets_patterns_and_dst_tiers"]
    assert iz["label_validation_block"]["effective_drive"]["validated"] is True
    assert iz["label_validation_block"]["quality_redzone_trip"]["validated"] is True
    assert iz["pattern_direction_coverage"]["both_directions_reported"] is True
    assert iz["pattern_direction_coverage"]["positive_scoring_patterns_count"] > 0
    assert iz["pattern_direction_coverage"]["negative_not_scoring_patterns_count"] > 0
    assert iz["substitute_target_delta"]["n_identical_team_games"] > 0


# ---------------------------------------------------------------------------
# 4. Item M SGP BCa & End-to-End dk_200pt Engine Integration
# ---------------------------------------------------------------------------


def test_item_m_sgp_bca_eigenvalue_band_and_dk_200pt_engine_wiring() -> None:
    # CASI Ch. 3.1 exact Hotelling-Jeffreys anchor: r_hat = 0.498, n = 22 -> [0.093, 0.750]
    anchor = jeffreys_correlation_posterior_interval(0.498, 22, level=0.95)
    assert round(anchor["low"], 3) == pytest.approx(0.093, abs=0.002)
    assert round(anchor["high"], 3) == pytest.approx(0.750, abs=0.002)

    assert SGP_CORRELATIONS_JSON_PATH.exists()
    sgp_blob = json.loads(SGP_CORRELATIONS_JSON_PATH.read_text(encoding="utf-8"))
    bca = sgp_blob["bca_eigenvalue_band"]
    assert bca["n_bootstrap"] == 8000
    assert bca["ci95_low"] < bca["max_eigenvalue_hat"] < bca["ci95_high"]
    assert "z0_bias_correction" in bca
    assert "a_jackknife_acceleration" in bca
    assert bca["se_unstable_above_30pct"] is False
    assert len(bca["influence_top3_games"]) == 3
    assert len(sgp_blob["posterior_correlation_intervals"]) == 6

    # Verify 360-degree SGP ticket carries BCa band and posterior intervals
    board_360 = evaluate_360_degree_picks_props_parlays_and_sgps(
        context_packet={},
        reasoning_trace={
            "final_reasoning_delta": 0.12,
            "l4_l5_deterministic_audit": {"all_5_tracks_l4_l5_verified": True},
            "market_entered_last_and_smallest": {"entered_last": True, "applied_weight": 0.05},
        },
    )
    sgp_tkt = board_360["correlated_sgp_analysis"]
    assert sgp_tkt["bca_eigenvalue_band"]["n_bootstrap"] == 8000
    assert "qb_pass_yards~wr_rec_yards" in sgp_tkt["posterior_correlation_intervals"]

    # Verify dk_200pt portfolio carries treecomp ESS/comps, paired rates, and Parikh 8-PA + 9-YA DST tiers
    dfs_res = construct_and_verify_200pt_dk_championship_portfolio(seed=42, num_sims=1000)
    v2_ov = dfs_res["wiring_order_v2_dfs_and_treecomp_overlay"]
    assert v2_ov["status"] == "WIRED"
    assert v2_ov["supported_forest_families"] == ["RandomForest", "ranger"]
    assert v2_ov["gradient_boosting_similarity_status"] == "OPEN_BUILD_ITEM_NOT_CLAIMED_BY_TREECOMP"
    assert v2_ov["treecomp_lineup_diagnostics"]["exact_prediction_recovery_verified"] is True
    assert v2_ov["dst_8pa_9ya_tier_models_evaluated"] > 0

    for lu in dfs_res["lineups"]:
        assert lu["total_salary"] <= 50000
        assert lu["clears_200pt_dk_championship_target"] is True
        dst_seen = False
        for p in lu["roster"]:
            assert p["ess"] > 0.0
            assert len(p["top_comps"]) > 0
            assert "projected_counting_fpts" in p
            assert "projected_rate_fpts_per_exposure" in p
            if p["position"] == "DST":
                dst_seen = True
                assert len(p["parikh_dst_8pa_9ya_tiers"]["pa_8_tier_probabilities"]) == 8
                assert len(p["parikh_dst_8pa_9ya_tiers"]["ya_9_tier_probabilities"]) == 9
        assert dst_seen is True


# ---------------------------------------------------------------------------
# 5. Wave-1 Refuter Round-1 Fixes (#1-#4) & Delivery 23 Items #2 and #4
# ---------------------------------------------------------------------------


def test_refutation1_pre_sim_parikh_and_historical_treecomp_drive_worlds_and_milp() -> None:
    res_on = construct_and_verify_200pt_dk_championship_portfolio(
        seed=42, num_sims=400, enable_pre_sim_parikh_treecomp=True
    )
    res_off = construct_and_verify_200pt_dk_championship_portfolio(
        seed=42, num_sims=400, enable_pre_sim_parikh_treecomp=False
    )

    ov_on = res_on["wiring_order_v2_dfs_and_treecomp_overlay"]
    ov_off = res_off["wiring_order_v2_dfs_and_treecomp_overlay"]
    assert ov_on["pre_simulation_placement"] is True
    assert ov_on["mean_abs_pre_sim_projection_shift"] > 0.05
    assert ov_off["mean_abs_pre_sim_projection_shift"] == 0.0

    # Pre-sim Parikh + historical treecomp + NB2 dispersion MUST genuinely change simulated worlds / projections!
    means_on = [lu["mean_projection_dk_pts"] for lu in res_on["lineups"]]
    means_off = [lu["mean_projection_dk_pts"] for lu in res_off["lineups"]]
    cvar_on = [lu["cvar_099_championship_dk_pts"] for lu in res_on["lineups"]]
    cvar_off = [lu["cvar_099_championship_dk_pts"] for lu in res_off["lineups"]]
    assert means_on != means_off or cvar_on != cvar_off

    # Never include prediction targets (`pool_means`) in treecomp features
    feat_names = ov_on["treecomp_lineup_diagnostics"]["feature_names_strictly_pregame"]
    assert "pool_means" not in feat_names
    assert "gse_dk_projection" not in feat_names
    assert "f3_real_opp_pos_fpts_allowed_lag" in feat_names

    resolved_wk = int(ov_on["resolved_target_week"])
    assert resolved_wk == 9
    assert ov_on["historical_weeks_used"] == "1..8"

    for lu in res_on["lineups"]:
        for p in lu["roster"]:
            assert p["f3_real_opp_pos_fpts_allowed_lag"] > 0.0
            for comp in p["top_comps"]:
                assert int(comp["week"]) < resolved_wk
                assert "realized_y" in comp
                assert np.isfinite(float(comp["realized_y"]))

    # Also verify explicit Week 12 horizon (`week < 12` -> Weeks 1..11 historical comps)
    res_w12 = construct_and_verify_200pt_dk_championship_portfolio(
        seed=42, num_sims=300, target_week=12, enable_pre_sim_parikh_treecomp=True
    )
    ov_w12 = res_w12["wiring_order_v2_dfs_and_treecomp_overlay"]
    assert ov_w12["resolved_target_week"] == 12
    assert ov_w12["historical_weeks_used"] == "1..11"
    for lu in res_w12["lineups"]:
        for p in lu["roster"]:
            for comp in p["top_comps"]:
                assert int(comp["week"]) < 12


# Motif Group A (2026-12-03): reads untracked cache_v6_full_deep/pbp_player_week_rz_air_2016_2026.parquet
@pytest.mark.host_data
def test_refutation2_zero_week11_future_leakage_into_weeks_2_to_10_walk_forward() -> None:
    spw_base = pd.read_parquet(LIVE_W11_DIR / "stats_player_week_2026.parquet")
    spw_mut = spw_base.copy()
    w11_mask = spw_mut["week"] == 11
    assert int(w11_mask.sum()) > 100

    # Massively corrupt 2026 Week 11 outcomes in memory
    for col in (
        "fantasy_points_ppr",
        "fantasy_points",
        "receiving_yards",
        "passing_yards",
        "rushing_yards",
        "receptions",
        "receiving_tds",
        "passing_tds",
        "rushing_tds",
    ):
        if col in spw_mut.columns:
            spw_mut.loc[w11_mask, col] = spw_mut.loc[w11_mask, col].fillna(0.0) * 12.0 + 450.0

    panels_base = build_multi_position_dfs_panel(spw_26_override=spw_base)
    panels_mut = build_multi_position_dfs_panel(spw_26_override=spw_mut)

    for pos in ("WR", "QB"):
        rep_base = tune_position_knn_and_ridge_1se(
            panels_base[pos][0], panels_base[pos][1], pos, POSITION_FEATURE_SPECS[pos]
        )
        rep_mut = tune_position_knn_and_ridge_1se(
            panels_mut[pos][0], panels_mut[pos][1], pos, POSITION_FEATURE_SPECS[pos]
        )
        assert rep_base["feature_registration"]["in_fold_expanding_cv_enforced"] is True
        assert rep_base["feature_registration"]["modulo_week_cv_prohibited"] is True

        rows_b = {r["week"]: r for r in rep_base["walk_forward_2026_w2_w11_scoreboard"]["per_week_rows"]}
        rows_m = {r["week"]: r for r in rep_mut["walk_forward_2026_w2_w11_scoreboard"]["per_week_rows"]}
        for w in range(2, 11):
            rb = rows_b[w]
            rm = rows_m[w]
            max_pred_diff = float(
                np.max(np.abs(np.asarray(rb["oos_predictions"]) - np.asarray(rm["oos_predictions"])))
            )
            assert max_pred_diff == 0.0, f"Future Week 11 leaked into {pos} Week {w}: diff={max_pred_diff}"
            assert rb["lambda_1se_in_fold"] == rm["lambda_1se_in_fold"]
            assert rb["retained_features_in_fold"] == rm["retained_features_in_fold"]
            assert rb["pos_specific_sum_abs_err"] == rm["pos_specific_sum_abs_err"]
            assert rb["shared_4feat_sum_abs_err"] == rm["shared_4feat_sum_abs_err"]

        # Confirm Week 11 target mutation genuinely altered Week 11 realized evaluation error
        assert rows_b[11]["pos_specific_sum_abs_err"] != rows_m[11]["pos_specific_sum_abs_err"]


def test_refutation3_and_4_distinct_week12_pbp_dst_tiers_and_ascii_markdown_report() -> None:
    assert DFS_CALIBRATION_OUT_PATH.exists()
    assert PARIKH_ALT_CALIBRATION_OUT_PATH.exists()
    assert WEEK12_DFS_AUDIT_OUT_PATH.exists()
    assert WEEK12_DFS_AUDIT_MD_OUT_PATH.exists()

    md_raw = WEEK12_DFS_AUDIT_MD_OUT_PATH.read_text(encoding="utf-8")
    assert len(md_raw) > 1500
    assert all(ord(ch) < 128 for ch in md_raw), "Week 12 Markdown report must be pure 7-bit ASCII"
    assert "Bergman" in md_raw and "Newell" in md_raw

    cal_blob = json.loads(DFS_CALIBRATION_OUT_PATH.read_text(encoding="utf-8"))
    w12_blob = json.loads(WEEK12_DFS_AUDIT_OUT_PATH.read_text(encoding="utf-8"))
    for dst_rows in (
        cal_blob["items_wired"]["Item_Z_substitute_targets_patterns_and_dst_tiers"]["dst_parikh_8pa_9ya_tier_samples"],
        w12_blob["week12_dst_pbp_tier_projections"],
    ):
        assert len(dst_rows) == 32
        uniq_pa = {round(float(d["expected_points_allowed_input"]), 3) for d in dst_rows}
        uniq_ya = {round(float(d["expected_yards_allowed_input"]), 3) for d in dst_rows}
        uniq_dk = {round(float(d["dk_dst_tier_projection"]), 4) for d in dst_rows}
        assert len(uniq_pa) >= 28
        assert len(uniq_ya) >= 28
        assert len(uniq_dk) >= 28
        for d in dst_rows:
            assert sum(d["pa_8_tier_probabilities"].values()) == pytest.approx(1.0, abs=1e-3)
            assert sum(d["ya_9_tier_probabilities"].values()) == pytest.approx(1.0, abs=1e-3)


def test_delivery23_item2_nelsen_tau_inversion_consistency_and_multileg_compatibility() -> None:
    rng = np.random.default_rng(20261129)
    z_shared = rng.normal(size=500)
    x_pos = z_shared + 0.55 * rng.normal(size=500)
    y_pos = z_shared + 0.55 * rng.normal(size=500)

    nel_pos = compute_nelsen_tau_inversion_and_tail_dependence(x_pos, y_pos, pair_name="qb~wr_test")
    tau = nel_pos["kendall_tau"]
    assert tau > 0.35
    assert nel_pos["daniels_universal_band_pass"] is True
    assert nel_pos["nelsen_thm_5_1_10_continuous_pass"] is True
    assert nel_pos["theta_gumbel"] == pytest.approx(1.0 / (1.0 - tau), rel=1e-4)
    assert nel_pos["theta_clayton"] == pytest.approx(2.0 * tau / (1.0 - tau), rel=1e-4)
    assert nel_pos["lambda_U_gumbel"] > 0.30
    assert nel_pos["lambda_L_clayton"] > 0.30
    assert nel_pos["gaussian_tail_independence_warning"] is True
    assert nel_pos["lambda_U_gaussian"] == 0.0
    assert nel_pos["lambda_L_gaussian"] == 0.0

    ex523 = nel_pos["nelsen_example_5_23_two_param"]
    assert ex523["lambda_U_recovered"] == pytest.approx(ex523["lambda_U_clamped_input"], abs=1e-5)
    assert ex523["lambda_L_recovered"] == pytest.approx(ex523["lambda_L_clamped_input"], abs=1e-5)

    # Nelsen Thm 2.10.13: countermonotonic W is never a copula for n >= 3
    w_reject = evaluate_nelsen_sgp_multileg_compatibility(
        {
            "a~b": {"kendall_tau": -0.45, "theta_clayton": -0.62, "theta_gumbel": 1.0, "theta_frank": -4.9},
            "a~c": {"kendall_tau": -0.40, "theta_clayton": -0.57, "theta_gumbel": 1.0, "theta_frank": -4.2},
            "b~c": {"kendall_tau": -0.50, "theta_clayton": -0.67, "theta_gumbel": 1.0, "theta_frank": -5.7},
        },
        n_legs=3,
    )
    assert w_reject["compatible"] is False
    assert w_reject["no_multivariate_W_for_n_gt_2"] is True
    assert w_reject["rejection_reason"] == "no_multivariate_W_for_n_gt_2"

    # Homogeneous positive 3-leg SGP satisfies Kimberling Thm 4.6.2 / Cor 4.6.3
    hom_ok = evaluate_nelsen_sgp_multileg_compatibility(
        {
            "qb_pass~wr1_rec": nel_pos,
            "qb_pass~wr2_rec": nel_pos,
            "wr1_rec~wr2_rec": nel_pos,
        },
        n_legs=3,
    )
    assert hom_ok["compatible"] is True
    assert hom_ok["completely_monotonic_inverse_generator_verified"] is True
    assert hom_ok["single_generator_archimedean_eligible"] is True

    # Heterogeneous QB-WR + RB-DST routes to PSD-projected nested/elliptical copula
    het_gate = evaluate_nelsen_sgp_multileg_compatibility(
        {
            "qb_pass~wr_rec": nel_pos,
            "rb_rush~dst_pts": {"kendall_tau": -0.22, "theta_clayton": -0.36, "theta_gumbel": 1.0, "theta_frank": -2.1},
        },
        n_legs=4,
        assembled_corr_matrix=[[1.0, 0.5, 0.0, -0.2], [0.5, 1.0, 0.0, -0.2], [0.0, 0.0, 1.0, 0.25], [-0.2, -0.2, 0.25, 1.0]],
    )
    assert het_gate["compatible"] is True
    assert het_gate["single_generator_archimedean_eligible"] is False
    assert het_gate["selected_construction"] == "PSD_Projected_Nested_or_Elliptical_Student_t_Copula"

    assert CALIBRATION_SGP_OUT_JSON.exists()
    for pth in (SGP_CORRELATIONS_JSON_PATH, CALIBRATION_SGP_OUT_JSON):
        sgp_cal = json.loads(pth.read_text(encoding="utf-8"))
        assert sgp_cal["nelsen_tau_inversion_and_tail_dependence"]["all_daniels_universal_band_pass"] is True
        assert (
            sgp_cal["nelsen_multileg_compatibility_gate"]["countermonotonic_3leg_w_rejection_fixture"][
                "no_multivariate_W_for_n_gt_2"
            ]
            is True
        )


def test_delivery23_item4_bergman_expected_max_showdown_and_newell_mmip_vs_efpip() -> None:
    # Closed-form Bergman E[max(Z1, Z2)] vs Monte Carlo + negative correlation uplift
    high_corr = bergman_expected_max_two_normal(115.0, 113.0, 400.0, 400.0, 360.0)
    low_corr = bergman_expected_max_two_normal(115.0, 113.0, 400.0, 400.0, -120.0)
    assert low_corr["expected_max_score"] > high_corr["expected_max_score"] + 5.0

    rng = np.random.default_rng(12345)
    cov_2 = np.array([[400.0, 120.0], [120.0, 361.0]])
    draws = rng.multivariate_normal([118.0, 114.5], cov_2, size=200000)
    mc_emax = float(np.mean(np.maximum(draws[:, 0], draws[:, 1])))
    cf_emax = bergman_expected_max_two_normal(118.0, 114.5, 400.0, 361.0, 120.0)["expected_max_score"]
    assert cf_emax == pytest.approx(mc_emax, abs=0.08)

    # Newell 61-partition PWL standard-deviation approximation error <= 0.02 over [0, 60]
    for var_val in np.linspace(0.0, 3600.0, 601):
        pwl_sd, err = newell_61_partition_pwl_sd(float(var_val))
        assert err <= 0.02
        assert pwl_sd >= 0.0

    for pth in (DFS_CALIBRATION_OUT_PATH, PARIKH_ALT_CALIBRATION_OUT_PATH, WEEK12_DFS_AUDIT_OUT_PATH):
        blob = json.loads(pth.read_text(encoding="utf-8"))
        bg = blob["bergman_two_entry_showdown"]
        ef = blob["efpip_max_points_lineup"]
        mm = blob["mmip_max_payout_lineup"]
        assert bg["bergman_beats_efpip_top2"] is True
        assert bg["expected_max_gain_over_efpip_top2"] > 0.0
        assert "makespan_uncorrelated_check" in bg
        assert ef["mean_fpts"] >= mm["mean_fpts"]
        assert ef["double_up_cash_prob"] >= mm["double_up_cash_prob"]
        assert mm["expected_tiered_gpp_payout"] >= ef["expected_tiered_gpp_payout"]
        assert mm["sd_pwl_61"] >= ef["sd_pwl_61"] - 1e-6
        assert mm["sd_pwl_approx_error"] <= 0.02

