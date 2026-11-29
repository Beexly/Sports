"""Tests for Wave 1 (Wave 5 info theory, split conformal, e-processes, SPC/TOST, Hedge online weights)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INTELLIGENCE = ROOT / "intelligence"
for p in (str(INTELLIGENCE), str(INTELLIGENCE / "qb-behavior" / "src")):
    if p not in sys.path:
        sys.path.insert(0, p)
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from reasoning.bayes import correlated_update
from reasoning.signals import MarketPrior, Signal
from reasoning.wave5_information_and_monitoring import (
    armstrong_cascade_reading,
    bayesian_information_reward,
    conformal_prediction_band,
    csiszar_shields_evidence_audit,
    e_process_monitor,
    factor_graph_qb_linked_props,
    fit_split_conformal_calibrator,
    hierarchical_pooling,
    kl_divergence_bernoulli_nats,
    montgomery_spc_drift_monitor,
    montgomery_tost_equivalence,
)
from reasoning_engine.run_game import reason_game


def test_kl_and_korb_nicholson_prior_echo_is_zero():
    assert kl_divergence_bernoulli_nats(0.55, 0.55) == 0.0
    assert kl_divergence_bernoulli_nats(0.65, 0.50) > 0.04
    echo = bayesian_information_reward(0.52, 0.52, outcome=1)
    assert echo["prior_echo_zero_verified"] is True
    assert echo["expected_reward_under_model_nats"] == 0.0
    assert echo["realized_reward_nats"] == 0.0
    gained = bayesian_information_reward(0.68, 0.50, outcome=1)
    assert gained["expected_reward_under_model_nats"] > 0.0
    assert gained["realized_reward_nats"] > 0.0


def test_csiszar_shields_eprocess_and_montgomery_spc_tost():
    cs = csiszar_shields_evidence_audit(p_obs=0.62, p_null=0.50, n=300, k_params=2)
    assert cs["sanov_upper_bound"] < 0.05
    assert cs["passes_stein_gate"] is True
    assert cs["kt_add_half_prob"] != cs["laplace_add_one_prob"]
    assert cs["extra_laplace_regret_bits"] > 0.0
    assert cs["mdl_penalty_bits"] > 0.0

    # E-process stays around 1 under exact null average, surges on true signal stream
    e_null = e_process_monitor([0.5, 0.5, 0.5, 0.5, 0.5], null_mean=0.5, bet_fraction=0.25)
    assert e_null["e_value"] == 1.0
    e_sig = e_process_monitor([1.0] * 120, null_mean=0.5, bet_fraction=0.25)
    assert e_sig["reject_null_at_alpha_05"] is True
    assert e_sig["confidence_sequence_95"]["lower"] > 0.5

    # Montgomery CUSUM + EWMA detects sustained 1.5-sigma shift
    spc_clean = montgomery_spc_drift_monitor([0.0, 0.02, -0.01, 0.01, -0.02], target_mean=0.0, target_std=0.1)
    assert spc_clean["any_drift_alert"] is False
    spc_shift = montgomery_spc_drift_monitor([0.16] * 12, target_mean=0.0, target_std=0.1)
    assert spc_shift["cusum_out_of_control"] is True
    assert spc_shift["any_drift_alert"] is True

    tost_ok = montgomery_tost_equivalence([0.0002, -0.0001, 0.0003, -0.0002, 0.0001] * 8, delta_margin=0.01)
    assert tost_ok["equivalent_within_delta"] is True
    assert tost_ok["phi_parameter"] > 0.0


def test_split_conformal_hierarchical_and_factor_graph():
    cal_state = fit_split_conformal_calibrator(alpha=0.10)
    assert cal_state["n_cal"] >= 200
    assert cal_state["empirical_block_coverage"] >= 0.85
    band = conformal_prediction_band(0.63, cal_state)
    assert 0.0 < band["lower"] < band["calibrated_prob"] < band["upper"] < 1.0
    assert band["coverage_target"] == 0.9

    hp = hierarchical_pooling(0.80, n_obs=5, group_mean=0.50, between_var=0.02, within_var=0.20)
    assert 0.50 < hp["pooled_estimate"] < 0.80

    arm = armstrong_cascade_reading(0.55, 0.88, ticket_pct=0.82, money_pct=0.49)
    assert arm["silver_s1_extreme_tail"] is True
    assert arm["easley_kleinberg_cascade_detected"] is True
    assert arm["cascade_discount"] > 0.0

    fg = factor_graph_qb_linked_props(250.0, 1.9, 76.0, 0.42)
    assert "qb_pass_yards~wr_rec_yards" in fg["pairwise_correlations"]
    assert fg["copula_a13_status"] == "WIRED_NELSEN_2E_SKLAR_ARCHIMEDEAN"
    assert fg["nelsen_copula_sgp"]["gumbel_upper_joint_prob"] > fg["nelsen_copula_sgp"]["independence_joint_prob"]


def test_bayes_reason_game_and_shipped_artifacts_have_wave5_fields():
    prior = MarketPrior(
        hypothesis="BUF@KC home win",
        prior=0.57,
        source="engine_matchup:BUF@KC",
        prior_origin="engine_matchup",
        market_devig_prob=0.51,
        market_source="test-devig",
        market_weight=0.05,
    )
    sig = Signal(
        domain="on_field",
        metric="pass_epa_per_play_edge",
        subject="KC",
        direction="supports",
        hypothesis="BUF@KC home win",
        likelihood_ratio=1.14,
        verification="MEASURED",
        value=0.09,
        source="play_by_play_2026.parquet",
    )
    u = correlated_update(prior, [sig])
    assert u.kl_vs_market_nats is not None and u.kl_vs_market_nats > 0.0
    assert u.bayesian_information_reward is not None
    assert u.online_weights_meta is not None and str(u.online_weights_meta["mode"]).startswith("online_hedge_weighted")

    doc = reason_game(
        home="KC",
        away="BUF",
        week=13,
        season=2026,
        market_priors=[prior],
        ingested_signals=[sig],
    )
    assert doc["probability_before_calibration"] is not None
    assert doc["probability_after_calibration"] is not None
    assert isinstance(doc["conformal_band"], dict)
    assert doc["conformal_band"]["coverage_target"] == 0.9

    sb = json.loads((ROOT / "intelligence" / "reasoning_engine" / "traces" / "slate-board-w13-final.json").read_text(encoding="utf-8"))
    assert sb["online_weights_artifact"]["n_updates"] > 1000
    assert sb["feed_health_martingale_artifact"]["loader_count"] >= 7
    ml0 = next(c for c in sb["games"][0]["ranked_board"]["candidates"] if c["play"] == "MONEYLINE")
    assert "kl_vs_market_nats" in ml0
    assert "conformal_band" in ml0
    assert "e_value" in ml0

    cp = json.loads((ROOT / "data" / "context_packets" / "2026_09_JAX_BAL.json").read_text(encoding="utf-8"))
    assert "factor_graph_qb_linked_props" in cp["layers"]["L22_receiving_separation_and_yac"]["signals"]
    l26 = cp["layers"]["L26_market_price_check_last"]["signals"]
    assert "e_value" in l26 and "conformal_band" in l26 and "kl_vs_market_nats" in l26
