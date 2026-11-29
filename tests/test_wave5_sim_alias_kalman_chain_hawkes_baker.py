"""Tests for Wave 2: Devroye AliasTableSampler, Wasserstein W1, Kalman states,
Absorbing Markov Chain N=(I-Q)^(-1), Azuma bounds, Hawkes + Michels Ch. 8 null audit,
and Baker-McHale CTMC exact-score cross-check inside gse_coach_mind_simulator.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from intelligence.simulation.wave5_sim_math_suite import (
    AliasTableSampler,
    _smoothed_two_state_diag,
    antithetic_uniforms,
    azuma_hoeffding_half_width,
    baker_mchale_exact_score_crosscheck,
    build_absorbing_chain_drive_ep,
    fit_hawkes_momentum_with_michels_null_audit,
    fit_kalman_team_qb_states,
    wasserstein_1d_yards,
)
from scripts.ops.gse_coach_mind_simulator import (
    DEFAULT_SEALED_BASELINE,
    canonical_hash,
    load_sealed_object_readonly,
    simulate_matchup_pbp,
)


def test_devroye_alias_sampler_exact_distribution_and_antithetic():
    probs = [0.05, 0.15, 0.55, 0.25]
    vals = [10, 20, 30, 40]
    sampler = AliasTableSampler(vals, probs)
    rng = np.random.default_rng(12345)
    draws = sampler.sample(rng, 40000)
    emp = [float(np.mean(draws == v)) for v in vals]
    max_tv = max(abs(e - p) for e, p in zip(emp, probs))
    assert max_tv < 0.01

    anti = antithetic_uniforms(rng, 200)
    assert len(anti) == 200
    assert abs(float(np.mean(anti)) - 0.5) < 1e-9


def test_wasserstein_yards_and_azuma_concentration():
    a = np.array([180.0, 220.0, 260.0, 300.0])
    assert wasserstein_1d_yards(a, a)["wasserstein_w1_yards"] == 0.0
    shifted = wasserstein_1d_yards(a + 17.5, a)
    assert abs(shifted["wasserstein_w1_yards"] - 17.5) < 1e-6

    hw_1k = azuma_hoeffding_half_width(1000)
    hw_10k = azuma_hoeffding_half_width(10000)
    assert abs(hw_1k / hw_10k - math.sqrt(10.0)) < 1e-4


def test_kalman_absorbing_chain_hawkes_michels_and_baker_mchale():
    kal = fit_kalman_team_qb_states(write_artifact=False)
    assert len(kal["teams"]) >= 32
    assert len(kal["qbs"]) >= 25
    assert "BAL" in kal["teams"] and "state_mean" in kal["teams"]["BAL"] and "state_var" in kal["teams"]["BAL"]

    ch = build_absorbing_chain_drive_ep(write_artifact=False)
    assert ch["n_transient_states"] == 48
    assert ch["max_absorption_row_sum_error"] < 1e-6
    assert "D1_long_own_21_50" in ch["buckets"]

    # Michels Ch. 8 null-pipeline check: i.i.d. Bernoulli sequence yields spurious high diag after smoothing
    rng = np.random.default_rng(77)
    iid_noise = (rng.random(5000) < 0.12).astype(np.float64)
    null_diag, regime_dur = _smoothed_two_state_diag(iid_noise, window=10)
    assert null_diag > 0.80 and regime_dur > 4.0

    hw = fit_hawkes_momentum_with_michels_null_audit(n_null=20, seed=77)
    assert "michels_ch8_null_pipeline_audit" in hw
    if not hw["michels_ch8_null_pipeline_audit"]["survives_michels_null_audit"]:
        assert hw["hawkes_intensity_multiplier"] == 1.0

    bm = baker_mchale_exact_score_crosscheck(24.5, 21.0)
    assert 0.50 < bm["home_win_prob_bm"] < 0.85
    assert bm["negative_state_dependence_alpha"] < 0.0
    assert len(bm["top_exact_scores"]) == 5


def test_simulator_immutability_and_shipped_wave5_fields():
    sealed_obj, digest = load_sealed_object_readonly("/opt/model/sealed_baseline.json")
    assert digest == canonical_hash(DEFAULT_SEALED_BASELINE)
    assert sealed_obj["tau"] == 0.42

    sim_res = simulate_matchup_pbp(
        away="JAX",
        home="BAL",
        away_inj=[],
        home_inj=[],
        sealed_state=sealed_obj,
        expected_hash=digest,
        n_sims=500,
        seed=99,
        return_vectors=False,
    )
    assert "AliasTableSampler" in sim_res["sampler_provenance"]
    assert "kalman_stage0_state" in sim_res and "state_mean" in sim_res["kalman_stage0_state"]["home_team"]
    assert sim_res["wasserstein_w1_yards"]["units"] == "yards"
    assert sim_res["absorbing_chain_ep_crosscheck"]["n_transient_states"] == 48
    assert sim_res["azuma_bounds"]["n_sims"] == 500
    assert "michels_ch8_null_pipeline_audit" in sim_res["hawkes_momentum_state"]
    assert "home_win_prob_bm" in sim_res["baker_mchale_exact_score_crosscheck"]
    assert "pairwise_correlations" in sim_res["factor_graph_qb_props"]

    emitted = json.loads((ROOT / "data" / "engine" / "sim_wave5_verified_2026_09_JAX_BAL.json").read_text(encoding="utf-8"))
    for k in (
        "sampler_provenance",
        "kalman_stage0_state",
        "wasserstein_w1_yards",
        "absorbing_chain_ep_crosscheck",
        "azuma_bounds",
        "hawkes_momentum_state",
        "baker_mchale_exact_score_crosscheck",
    ):
        assert k in emitted
