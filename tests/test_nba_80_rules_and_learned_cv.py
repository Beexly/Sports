#!/usr/bin/env python3
"""
Tests for NBA 80-Rule Situational Firewall, 14 Trap-Blockers, MS-PEM IPW Load-Injury Hazard,
Rate-Normalized Davila GARCH(1,1), Treecomp + McCaffrey ESS + Parikh Position Isolation,
and Strictly Causal 10-Fold Walk-Forward CV Learned Weights (w2-s05).

Pure 7-bit ASCII only. Relative Path(__file__) roots only.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pytest

from intelligence.dfs.parikh_position_features_and_count_scoring import (
    SharedPositionFeatureDefectError,
    validate_per_position_feature_sets,
)
from intelligence.nba.reasoning.nba_80_rules_and_learned_weights import (
    DEFAULT_OUTPUT_JSON,
    NBA_80_RULES_CATALOG,
    NBA_POSITION_FEATURE_SPECS,
    TRAP_BLOCKER_14_CATALOG,
    evaluate_nba_80_rules,
    fit_rate_normalized_garch11,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = REPO_ROOT / "intelligence" / "nba" / "reasoning" / "nba_80_rules_and_learned_weights.py"
TEST_PATH = Path(__file__).resolve()


def test_pure_7bit_ascii_all_owned_files() -> None:
    for p in (MODULE_PATH, TEST_PATH, DEFAULT_OUTPUT_JSON):
        if p.exists():
            raw = p.read_bytes()
            non_ascii = [idx for idx, b in enumerate(raw) if b >= 128]
            assert not non_ascii, f"Non-ASCII bytes in {p}: {non_ascii[:10]}"


def test_nba_80_rules_catalog_and_all_14_trap_blockers() -> None:
    assert len(TRAP_BLOCKER_14_CATALOG) == 14
    assert len(NBA_80_RULES_CATALOG) == 80

    res_clean = evaluate_nba_80_rules({})
    assert res_clean["rules_evaluated_count"] == 80
    assert res_clean["trap_blockers_covered"] == 14
    assert len(res_clean["rules"]) == 80
    assert all(cnt >= 5 for cnt in res_clean["trap_blocker_counts"].values())
    assert res_clean["veto_triggered"] is False

    # Adversarial context triggering all 14 Trap-Blockers
    adv_ctx = {
        "strategy": "unfiltered_high_volume_spray",
        "selection_metric": "accuracy",
        "ece_bins_nonempty_pct": 0.65,
        "has_two_sided_sharp_line": False,
        "garch_normalized_by_exposure": False,
        "garch_ranked_by_unconditional_variance": False,
        "in_game_star_exit": True,
        "player_mpg": 8.0,
        "player_gp": 6,
        "prop_market": "player_assists",
        "home_scorekeeper_bias": 2.32,
        "away_scorekeeper_bias": -3.44,
        "uses_raw_opp_3p_pct": True,
        "includes_team_oob_reb_sink": True,
        "assist_hold_sec": 2.6,
        "vacated_usage_delta": 0.12,
        "synergy_possessions": 18.0,
        "home_b2b": True,
        "home_3in4": True,
        "revenge_weight_requested": 0.25,
        "max_feature_abs_rho": 0.78,
        "rest_days": 8.0,
        "sim_team_fga": 103.0,
        "dk_reb_weight": 0.5,
        "dk_ast_weight": 1.25,
        "ref_applied_to_side_or_spread": True,
        "abs_moneyline": 3200.0,
        "endgame_lead": 3,
        "endgame_clock_sec": 4.2,
        "opp_oroft_prob": 0.62,
        "min_team_gp": 5,
        "ot_indicator_included_in_fit": False,
        "naive_hwse_hr_lt_1_uncorrected": True,
        "available_at_lt_tipoff": False,
    }
    res_adv = evaluate_nba_80_rules(adv_ctx)
    assert res_adv["rules_evaluated_count"] == 80
    assert res_adv["veto_triggered"] is True
    for tb_id in TRAP_BLOCKER_14_CATALOG:
        if tb_id == "TB-13":
            # TB-13 triggered NBA-R70 for t_s >= 3.0s
            assert res_adv["trap_blocker_triggered_counts"][tb_id] >= 1
        else:
            assert res_adv["trap_blocker_triggered_counts"][tb_id] >= 1, f"Trap-Blocker {tb_id} did not trigger"

    # Hard-zero revenge check
    r49 = next(r for r in res_adv["rules"] if r["rule_id"] == "NBA-R49")
    assert r49["triggered"] is True
    assert r49["action"] == "HARD_ZERO"
    assert r49["adjustment"] == 0.0

    # Foul-up-3 clock < 3.0s check
    res_foul3_short = evaluate_nba_80_rules({"endgame_lead": 3, "endgame_clock_sec": 2.1})
    r69 = next(r for r in res_foul3_short["rules"] if r["rule_id"] == "NBA-R69")
    assert r69["triggered"] is True


def test_rate_normalized_garch11_enforces_comb15_exposure_constitution() -> None:
    rng = np.random.default_rng(42)
    minutes = rng.uniform(14.0, 38.0, size=60)
    # Constant low-volatility rate per minute + mild ARCH cluster
    rates = 0.55 + rng.normal(0.0, 0.04, size=60)
    counts = rates * minutes

    with pytest.raises(ValueError, match="Trap-Blocker #2"):
        fit_rate_normalized_garch11(counts, minutes, normalize_by_exposure=False)

    res = fit_rate_normalized_garch11(counts, minutes, min_exposure=10.0, normalize_by_exposure=True)
    assert res["exposure_normalized"] is True
    assert res["ranking_metric"] == "unconditional_variance_omega_over_1_minus_alpha_minus_beta"
    assert res["persistence_alpha_plus_beta"] < 0.995
    expected_uncond = res["omega"] / max(1e-6, 1.0 - res["alpha"] - res["beta"])
    assert abs(res["unconditional_variance"] - expected_uncond) < 1e-4
    # Raw counts fluctuate wildly with minutes, inflating raw variance above normalized per-minute variance
    assert res["naive_raw_count_diagnostic_only"]["raw_unconditional_variance"] > res["unconditional_variance"]


def test_parikh_pg_sg_sf_pf_c_position_isolation() -> None:
    assert tuple(NBA_POSITION_FEATURE_SPECS.keys()) == ("PG", "SG", "SF", "PF", "C")
    res = validate_per_position_feature_sets(NBA_POSITION_FEATURE_SPECS)
    assert res["all_distinct"] is True
    assert set(res["positions_checked"]) == {"PG", "SG", "SF", "PF", "C"}

    # Sharing an identical feature set across two positions must raise SharedPositionFeatureDefectError
    bad_specs = dict(NBA_POSITION_FEATURE_SPECS)
    bad_specs["SG"] = list(NBA_POSITION_FEATURE_SPECS["PG"])
    with pytest.raises(SharedPositionFeatureDefectError):
        validate_per_position_feature_sets(bad_specs)


def test_generated_json_artifact_schema_causal_cv_mspem_garch_treecomp() -> None:
    assert DEFAULT_OUTPUT_JSON.is_file(), f"Missing generated artifact: {DEFAULT_OUTPUT_JSON}"
    data = json.loads(DEFAULT_OUTPUT_JSON.read_text(encoding="utf-8"))

    assert data["rules_evaluated_count"] == 80
    assert data["trap_blockers_covered"] == 14

    tw = data["training_window"]
    assert tw["seasons"] == list(range(2018, 2027))
    assert tw["k_folds"] == 10
    assert tw["expanding_window_causal_cv"] is True
    assert tw["n_games"] >= 9000
    for fold in tw["fold_timestamp_bounds"]:
        assert fold["strict_causal_order"] is True
        assert fold["max_train_timestamp"] < fold["min_val_timestamp"]

    # Coefficients provenance & zero hand-set placeholder LRs
    coeffs = data["learned_coefficients"]
    assert len(coeffs) >= 14
    promoted = [k for k, v in coeffs.items() if v["provenance_class"] == "LEARNED_WALK_FORWARD_CV"]
    shadow = [k for k, v in coeffs.items() if v["provenance_class"] == "SHADOW_UNPROMOTED"]
    assert len(promoted) >= 4
    assert len(shadow) >= 4

    for fname, rec in coeffs.items():
        assert rec["provenance_class"] in {"LEARNED_WALK_FORWARD_CV", "SHADOW_UNPROMOTED"}
        assert "bh_q_value" in rec and "ville_m_t" in rec
        if rec["provenance_class"] == "LEARNED_WALK_FORWARD_CV":
            assert rec["bh_q_value"] < 0.05
            assert rec["ville_m_t"] >= 20.0
            expected_lr = round(math.exp(abs(rec["beta_standardized"])), 6)
            assert abs(rec["learned_lr"] - expected_lr) < 1e-4
        else:
            assert rec["learned_lr"] == 1.0
            assert rec["effective_beta"] == 0.0

    # Trap-Blocker forced shadows
    assert coeffs["revenge_narrative_flag"]["provenance_class"] == "SHADOW_UNPROMOTED"
    assert coeffs["revenge_narrative_flag"]["learned_lr"] == 1.0
    assert coeffs["raw_opp_3p_pct_diff"]["provenance_class"] == "SHADOW_UNPROMOTED"
    assert coeffs["raw_opp_3p_pct_diff"]["learned_lr"] == 1.0

    # MS-PEM IPW audit & HWSE survival bias fix
    mspem = data["mspem_ipw_audit"]
    assert mspem["ipw_stabilized_weights"]["truncation_percentiles"] == [1, 99]
    assert len(mspem["wce_lag_weights_10g"]) == 10
    assert mspem["survival_engine_wiring"]["immortal_time_audit_pass"] is True
    assert mspem["survival_engine_wiring"]["immortal_time_violations"] == 0
    assert mspem["ms_pem_real_nba_panel"]["ipw_attenuates_hwse_protective_bias"] is True
    cf = mspem["hwse_counterfactual_proof"]
    assert cf["naive_hr_lt_1_bias_detected"] is True
    assert cf["naive_cox_efron_hr"] < 1.0
    assert cf["ipw_weighted_cox_efron_hr"] >= 1.0
    assert mspem["fixes_naive_hr_lt_1_survival_bias"] is True

    # GARCH exposure audit
    garch = data["garch_exposure_audit"]
    assert garch["exposure_normalized_before_garch"] is True
    assert garch["ranking_metric"] == "unconditional_variance_omega_over_1_minus_alpha_minus_beta"
    assert garch["qualified_players_audited"] >= 20
    top5 = garch["most_consistent_top5"]
    assert [r["unconditional_variance"] for r in top5] == sorted(r["unconditional_variance"] for r in top5)

    # Position isolation, exposure-offset count models, Treecomp & McCaffrey ESS, Trap-Blocker #10
    pos_audit = data["position_isolation_and_treecomp_audit"]
    assert pos_audit["per_position_isolation"]["all_distinct"] is True
    for pos in ("PG", "SG", "SF", "PF", "C"):
        cm = pos_audit["count_models_by_position"][pos]
        assert cm["exposure_offset"] == "log(minutes)"
        assert cm["selected_family"] in {"Poisson", "NB2"}
    assert pos_audit["treecomp_hurdle_and_ess"]["mccaffrey_ess_uniform_50_check"] == pytest.approx(50.0, rel=1e-3)
    assert pos_audit["treecomp_hurdle_and_ess"]["mccaffrey_ess_mean"] > 1.0
    tb10 = pos_audit["trap_blocker_10_compact_vs_bloated_1se_cv"]
    assert tb10["compact_n_features"] < tb10["bloated_n_features"]
    assert tb10["compact_beats_bloated"] is True


def test_direct_walkforward_cv_and_mspem_ipw_execution() -> None:
    from intelligence.nba.reasoning.nba_80_rules_and_learned_weights import (
        fit_nba_learned_weights_walkforward,
        fit_nba_mspem_ipw_load_hazard,
    )

    cv_out = fit_nba_learned_weights_walkforward(output_path=None, include_heavy_audits=False)
    assert cv_out["rules_evaluated_count"] == 80
    assert cv_out["training_window"]["k_folds"] == 10
    assert cv_out["training_window"]["n_games"] >= 9000
    assert cv_out["promotion_summary"]["promoted_count"] >= 4
    assert cv_out["promotion_summary"]["zero_placeholder_lrs_verified"] is True

    mspem_out = fit_nba_mspem_ipw_load_hazard(max_seasons=(2024, 2026))
    assert mspem_out["fixes_naive_hr_lt_1_survival_bias"] is True
    assert mspem_out["survival_engine_wiring"]["immortal_time_audit_pass"] is True
    assert mspem_out["ms_pem_real_nba_panel"]["ipw_attenuates_hwse_protective_bias"] is True

