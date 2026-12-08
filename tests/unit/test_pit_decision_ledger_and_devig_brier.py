from __future__ import annotations

import copy
import math
import sys
from pathlib import Path

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.calibration.pit_decision_ledger_and_devig_brier import (
    NonAdaptedLedgerError,
    absorbed_martingale_local_vol,
    american_to_raw_implied,
    audit_raw_vs_devig_brier,
    build_and_audit_pit_decision_ledger,
    confidence_blended_friction_kelly,
    decimal_to_raw_implied,
    devig_odds_to_simplex,
    evaluate_event_gated_inplay_entry,
    evaluate_first_crossing_cashout,
    verify_frozen_decision_ledger_integrity,
)
from scripts.ops.gse_sniper_card import SniperCandidate, evaluate_sniper_candidate


def test_raw_vig_winner_brier_fallacy_and_simplex_devigging() -> None:
    # Coin flip at -110 / -110 has true fair prob [0.5, 0.5] and binary Brier 0.25.
    # Evaluating (P_raw_winner - 1)^2 fabricates fake improvement (~0.226757 vs 0.250000).
    p_minus_110 = american_to_raw_implied(-110)
    assert math.isclose(p_minus_110, 110.0 / 210.0, rel_tol=0.0, abs_tol=1e-12)
    assert math.isclose(decimal_to_raw_implied(2.0), 0.5, rel_tol=0.0, abs_tol=1e-12)

    raw_matrix = np.array([[p_minus_110, p_minus_110], [p_minus_110, p_minus_110]], dtype=np.float64)
    audit_2way = audit_raw_vs_devig_brier(raw_matrix, outcome_indices=[0, 1], devig_method="power")
    assert math.isclose(audit_2way["binary_brier_devig_market"], 0.25, abs_tol=1e-9)
    assert math.isclose(audit_2way["fair_winner_brier"], audit_2way["binary_brier_devig_market"], abs_tol=1e-9)
    assert math.isclose(audit_2way["maniscalco_raw_winner_brier"], (100.0 / 210.0) ** 2, abs_tol=1e-9)
    assert audit_2way["vig_induced_optimistic_brier_bias"] > 0.023
    assert math.isclose(audit_2way["aleatoric_irreducible_brier_floor"], 0.25, abs_tol=1e-9)

    # 3-way balanced uniform market has multiclass Brier = 2/3, matching SSRN 7103799 benchmark
    raw_3way = np.full((6, 3), 1.08 / 3.0, dtype=np.float64)
    audit_3way = audit_raw_vs_devig_brier(raw_3way, outcome_indices=[0, 1, 2, 0, 1, 2], devig_method="power")
    assert audit_3way["binary_brier_devig_market"] is None
    assert math.isclose(audit_3way["uniform_baseline_brier"], 2.0 / 3.0, abs_tol=1e-12)
    assert math.isclose(audit_3way["multiclass_brier_devig_market"], 2.0 / 3.0, abs_tol=1e-9)

    # Power devig strips more longshot bias from asymmetric quotes than multiplicative devig
    skewed = np.array([0.75, 0.30], dtype=np.float64)
    q_mult = devig_odds_to_simplex(skewed, method="multiplicative")
    q_pow = devig_odds_to_simplex(skewed, method="power")
    assert abs(float(np.sum(q_pow)) - 1.0) <= 1e-9
    assert q_pow[1] < q_mult[1]

    # Non-simplex model predictions must fail closed
    with pytest.raises(ValueError, match="simplex"):
        audit_raw_vs_devig_brier(
            raw_matrix,
            outcome_indices=[0, 1],
            model_probs_matrix=np.array([[0.55, 0.55], [0.55, 0.55]]),
        )


def test_aleatoric_floor_and_market_relative_bss() -> None:
    rng = np.random.default_rng(123)
    n = 4000
    q_true = rng.uniform(0.15, 0.85, size=n)
    q_mat = np.column_stack([1.0 - q_true, q_true])
    # Add 4.5% bookmaker overround symmetrically in power space
    raw_mat = np.power(q_mat, 1.0 / 1.06)
    y = rng.binomial(1, q_true)

    # Weak uniform guess (0.50/0.50) must get negative BSS vs sharp de-vigged market
    uniform_mod = np.full((n, 2), 0.50, dtype=np.float64)
    audit_unif = audit_raw_vs_devig_brier(raw_mat, y, model_probs_matrix=uniform_mod, devig_method="power")
    assert audit_unif["bss_market_vs_uniform"] > 0.10
    assert audit_unif["bss_model_vs_devig_market"] < 0.0
    assert 0.85 < audit_unif["market_resolution_capture_ratio"] < 1.15

    # Superior signal adding true latent shift beats de-vigged market
    z = np.log(q_true / (1.0 - q_true))
    p_sharp_true = 1.0 / (1.0 + np.exp(-(z + 0.35 * (2.0 * y - 1.0))))
    sharp_mod = np.column_stack([1.0 - p_sharp_true, p_sharp_true])
    audit_sharp = audit_raw_vs_devig_brier(raw_mat, y, model_probs_matrix=sharp_mod, devig_method="power")
    assert audit_sharp["bss_model_vs_devig_market"] > 0.0


def test_pit_frozen_decision_ledger_adaptation_hash_chain_and_drift() -> None:
    rng = np.random.default_rng(7103799)
    n_epochs = 12
    rows_per_epoch = 10
    n = n_epochs * rows_per_epoch

    epochs = np.repeat(np.arange(1, n_epochs + 1), rows_per_epoch)
    decision_ids = [f"w{ep}_g{i}" for i, ep in enumerate(epochs)]
    q1 = rng.uniform(0.25, 0.75, size=n)
    q_mat = np.column_stack([1.0 - q1, q1])

    # Overconfident model raw logits (needs beta < 1 shrinkage once outcomes accumulate)
    raw_p1 = 1.0 / (1.0 + np.exp(-2.4 * np.log(q1 / (1.0 - q1))))
    raw_mat = np.column_stack([1.0 - raw_p1, raw_p1])
    y = rng.binomial(1, q1)

    ledger = build_and_audit_pit_decision_ledger(
        decision_ids=decision_ids,
        epoch_indices=epochs,
        raw_probs_matrix=raw_mat,
        devig_market_matrix=q_mat,
        outcome_indices=y,
        min_warmup=20,
    )
    assert ledger["ledger_integrity_ok"] is True
    assert ledger["max_prob_restatement_l_inf"] > 0.05
    assert ledger["non_adapted_optimism_drift"] > 0.0
    assert ledger["beta_retro"] < 0.7

    # Warmup rows (< 20 settled) stay at exact beta_pit == 1.0; epoch 5 freezes strictly on epochs 1..4
    for row in ledger["entries"][:20]:
        assert row["beta_pit"] == 1.0

    # Strictly causal non-peeking: changing future outcomes (epochs >= 6) must NOT alter epoch <= 6 entries
    y_perturbed = y.copy()
    y_perturbed[epochs >= 6] = 1 - y_perturbed[epochs >= 6]
    ledger_pert = build_and_audit_pit_decision_ledger(
        decision_ids=decision_ids,
        epoch_indices=epochs,
        raw_probs_matrix=raw_mat,
        devig_market_matrix=q_mat,
        outcome_indices=y_perturbed,
        min_warmup=20,
    )
    for idx in range(60):  # epochs 1..6
        assert ledger["entries"][idx]["p_pit_frozen"] == ledger_pert["entries"][idx]["p_pit_frozen"]
        assert ledger["entries"][idx]["entry_sha256"] == ledger_pert["entries"][idx]["entry_sha256"]

    # Mutating post-event outcome label preserves pre-kickoff decision hash; mutating prediction triggers tamper error
    reordered_outcome = copy.deepcopy(ledger["entries"])
    reordered_outcome[0]["outcome_idx"] = 1 - reordered_outcome[0]["outcome_idx"]
    assert verify_frozen_decision_ledger_integrity(reordered_outcome) is True

    tampered = copy.deepcopy(ledger["entries"])
    tampered[25]["p_pit_frozen"][0] += 0.001
    with pytest.raises(NonAdaptedLedgerError, match="tampered"):
        verify_frozen_decision_ledger_integrity(tampered)

    # Non-monotonic epoch order fails fast
    bad_epochs = epochs.copy()
    bad_epochs[15] = 1
    with pytest.raises(NonAdaptedLedgerError, match="non-decreasing"):
        build_and_audit_pit_decision_ledger(decision_ids, bad_epochs, raw_mat, q_mat, y)


def test_friction_kelly_and_sniper_card_devig_pit_quarantine() -> None:
    # High-confidence outlier (> 12%) is quarantined with 0 stake
    outlier = confidence_blended_friction_kelly(p_pit=0.68, q_devig=0.50, american_odds=-110)
    assert outlier["quarantined"] is True
    assert outlier["approved"] is False
    assert outlier["reason"] == "PASS_MODEL_DIVERGENCE_AUDIT"
    assert outlier["stake_fraction"] == 0.0

    # Longshot penalty makes marginal +160 bet PASS unless margin exceeds friction threshold
    longshot_blocked = confidence_blended_friction_kelly(
        p_pit=0.455,
        q_devig=0.39,
        american_odds=+150,  # breakeven 0.400
        confidence_weight=0.95,  # clipped to 0.75 -> p_blend = 0.43875 -> vig edge 0.03875 >= 0.015 + 0.12*(0.11)^2
    )
    assert longshot_blocked["confidence_weight_applied"] == 0.75
    assert longshot_blocked["approved"] is True
    assert 0.0 < longshot_blocked["stake_fraction"] <= 0.03

    # SniperCandidate with non-adapted flag or raw undevigged market_fair_prob is quarantined
    bad_pit = SniperCandidate(
        "g_non_pit", "BUF@MIA", "Spread", "BUF -2.5", -110,
        p_mean=0.58, p_low_90=0.545, p_high_90=0.615, market_fair_prob=0.50,
        opposite_american_odds=-110, pit_ledger_adapted=False,
    )
    res_bad_pit = evaluate_sniper_candidate(bad_pit)
    assert res_bad_pit["approved"] is False
    assert "QUARANTINE_NON_ADAPTED_CALIBRATION" in res_bad_pit["reasons"]

    raw_vig_trap = SniperCandidate(
        "g_raw_vig", "BUF@MIA", "Spread", "BUF -2.5", -110,
        p_mean=0.58, p_low_90=0.545, p_high_90=0.615,
        market_fair_prob=0.5238,  # un-devigged 110/210 instead of 0.5000
        opposite_american_odds=-110,
    )
    res_raw_vig = evaluate_sniper_candidate(raw_vig_trap)
    assert res_raw_vig["approved"] is False
    assert any(r.startswith("QUARANTINE_UNDEVIGGED_MARKET_PROB:") for r in res_raw_vig["reasons"])

    clean_devig = SniperCandidate(
        "g_clean", "BUF@MIA", "Spread", "BUF -2.5", -110,
        p_mean=0.58, p_low_90=0.545, p_high_90=0.615,
        market_fair_prob=0.50,
        opposite_american_odds=-110,
        independent_confirmed_signals=2,
        rush_scheme_stress_tested=True,
    )
    assert evaluate_sniper_candidate(clean_devig)["approved"] is True


def test_event_gated_inplay_entry_and_absorbed_martingale_local_vol() -> None:
    # Without material event, pre-match disagreement re-observation is strictly blocked
    no_event = evaluate_event_gated_inplay_entry(
        p_pre_pit=0.56,
        q_pre_devig=0.50,
        p_live_cond=0.57,
        q_live_devig=0.50,
        live_american_odds=-110,
        remaining_info_ratio=0.75,
        material_event_occurred=False,
        event_type="",
    )
    assert no_event["approved"] is False
    assert no_event["reason"] == "BLOCKED_PRE_EVENT_DISAGREEMENT_REOBSERVATION"

    # With material event but zero new innovation edge over decayed prior, still blocked
    stale_innovation = evaluate_event_gated_inplay_entry(
        p_pre_pit=0.56,
        q_pre_devig=0.50,
        p_live_cond=0.54 + math.sqrt(0.64) * 0.06,
        q_live_devig=0.54,
        live_american_odds=-120,
        remaining_info_ratio=0.64,
        material_event_occurred=True,
        event_type="KICKOFF_RETURN",
    )
    assert stale_innovation["approved"] is False
    assert stale_innovation["reason"] == "BLOCKED_INSUFFICIENT_INNOVATION_EDGE"

    # Fresh event with genuine innovation clears both innovation and vig gates
    fresh_innovation = evaluate_event_gated_inplay_entry(
        p_pre_pit=0.52,
        q_pre_devig=0.50,
        p_live_cond=0.63,
        q_live_devig=0.54,
        live_american_odds=-125,  # breakeven 0.5556
        remaining_info_ratio=0.64,
        material_event_occurred=True,
        event_type="OPPONENT_REDZONE_TURNOVER",
    )
    assert fresh_innovation["approved"] is True
    assert fresh_innovation["reason"] == "APPROVED_EVENT_GATED_INNOVATION"

    # Absorbed martingale local volatility vanishes at {0, 1}, symmetric, peaks at p=0.5
    assert absorbed_martingale_local_vol(0.0) == 0.0
    assert absorbed_martingale_local_vol(1.0) == 0.0
    assert math.isclose(absorbed_martingale_local_vol(0.25), absorbed_martingale_local_vol(0.75), abs_tol=1e-12)
    assert math.isclose(absorbed_martingale_local_vol(0.5), 1.0 / math.sqrt(2.0 * math.pi), abs_tol=1e-12)
    assert absorbed_martingale_local_vol(0.5) > absorbed_martingale_local_vol(0.25) > absorbed_martingale_local_vol(0.05)

    hold = evaluate_first_crossing_cashout(p_live_cond=0.55, q_live_bid=0.57, remaining_info_R=0.5)
    assert hold["cashout_triggered"] is False
    assert hold["action"] == "HOLD"

    cashout = evaluate_first_crossing_cashout(p_live_cond=0.55, q_live_bid=0.86, remaining_info_R=0.5)
    assert cashout["cashout_triggered"] is True
    assert cashout["action"] == "CASH_OUT_FIRST_CROSSING"
