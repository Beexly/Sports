"""Tests for WIRING-ORDER-V2 Walk-Forward CV / BH-FDR / Diebold Ch. 11, Wong/Buchdahl/Kelly Microstructure,
Real 2026 Datasets + Situational Atlas, Pre-Sim Simulator Conditioning + Baker-McHale KL, and Polymarket Hold.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from intelligence.calibration.betting_market_microstructure_2026 import (
    buchdahl_skill_vs_luck_pvalue,
    build_market_microstructure_audit,
    compute_wong_key_number_half_point_table,
    evaluate_2026_open_close_clv_and_buchdahl_audit,
    fractional_kelly_stake,
    load_public_betting_splits_2026,
)
from intelligence.calibration.walkforward_signal_weights_v2 import (
    fit_and_save_walkforward_weights,
    learned_lr_for_signal,
)
from intelligence.reasoning.layers.layer_registry import build_context_packet
from intelligence.reasoning.signals import signals_from_weather


def test_walkforward_cv_v2_replaces_frozen_magic_lrs_and_validates_diebold():
    res = fit_and_save_walkforward_weights(write_artifact=False)
    hp = res["historical_panel_1999_2025"]
    tp = res["historical_totals_panel_1999_2025"]
    assert hp["n_obs"] >= 6000
    assert hp["k_folds"] == 10
    assert hp["features"]["team_epa_margin_prior_diff"]["fdr_passed"] is True
    assert hp["features"]["team_epa_margin_prior_diff"]["effective_lr_per_sd"] > 1.2
    assert tp["features"]["wind_above_12_mph_tot"]["fdr_passed"] is True
    assert tp["features"]["wind_above_12_mph_tot"]["bh_fdr_q_value"] < 0.05
    d_ml = hp["diebold_ch11"]
    assert 0.5 < d_ml["calibration_slope"] < 2.0
    assert d_ml["pit_ks_pvalue"] > 0.05
    assert d_ml["murphy_brier"]["identity_holds"] is True
    assert res["refit_cadence"] == "weekly_tuesday_post_mnf_settlement"

    # Weather wind uses CV-learned Totals FDR weight, uncalibrated scouting defaults honestly to 1.0
    lr_w, src_w = learned_lr_for_signal("wind_kmh")
    lr_sc, src_sc = learned_lr_for_signal("scouting_peak_burst_speed")
    assert lr_w > 1.05 and "FDR_q=" in src_w
    assert lr_sc == 1.0 and "UNPROVEN_ZERO_DATED_LABELS" in src_sc

    # Verify zero frozen 1.06-1.16 magic literals remain in signals.py loaders
    sig_src = (ROOT / "intelligence" / "reasoning" / "signals.py").read_text(encoding="utf-8")
    for magic in ("likelihood_ratio=1.06", "likelihood_ratio=1.07", "likelihood_ratio=1.08", "likelihood_ratio=1.09",
                  "likelihood_ratio=1.10", "likelihood_ratio=1.12", "likelihood_ratio=1.14", "likelihood_ratio=1.16"):
        assert magic not in sig_src

    w_sigs = signals_from_weather(
        ROOT / "docs/data-sources/research/2026-10-18/weather-pilot/weather-stadium-pilot.json",
        {"Highmark Stadium": "KC@BUF total over", "Empower Field at Mile High": "BUF@DEN total over"},
    )
    assert all("walkforward_cv_v2" in s.note for s in w_sigs)


def test_wong_buchdahl_kelly_2026_datasets_and_polymarket_hold():
    wong = compute_wong_key_number_half_point_table()
    kn = wong["key_numbers"]
    assert kn["3"]["full_sample_freq"] > kn["7"]["full_sample_freq"] > 0.05

    k_pos = fractional_kelly_stake(0.58, 1.9091, fraction=0.25, max_bankroll_cap=0.05)
    k_neg = fractional_kelly_stake(0.45, 1.9091, fraction=0.25, max_bankroll_cap=0.05)
    assert 0.0 < k_pos["recommended_stake"] <= 0.05
    assert k_neg["recommended_stake"] == 0.0

    b_skill = buchdahl_skill_vs_luck_pvalue(n_bets=500, observed_yield=0.08, avg_decimal_odds=2.0)
    b_noise = buchdahl_skill_vs_luck_pvalue(n_bets=20, observed_yield=0.01, avg_decimal_odds=2.0)
    assert b_skill["passes_0_05"] is True
    assert b_noise["passes_0_05"] is False

    clv = evaluate_2026_open_close_clv_and_buchdahl_audit()
    assert clv["n_games_2026"] >= 150
    assert clv["close_brier_2026"] < clv["open_brier_2026"]
    assert clv["vakyr_benchmark"]["total_bin_observations"] > 200000

    splits = load_public_betting_splits_2026()
    assert len(splits) >= 100
    assert ("NE", "SEA") in splits

    # Strict Polymarket compliance hold: archive (3) / kalshi-polymarket price gaps MUST NEVER sit inside data/
    gaps_files = list((ROOT / "data").rglob("*price-gaps*"))
    assert len(gaps_files) == 0
    w2_man = json.loads((ROOT / "data" / "mind" / "garrett_wave2_books_and_datasets_manifest_2026_11_29.json").read_text(encoding="utf-8"))
    z3 = next(z for z in w2_man["zip_datasets"] if z["filename"] == "archive (3).zip")
    assert z3["status"] == "COMPLIANCE_HOLD_POLYMARKET_NOT_WIRED_TO_LIVE_ENGINE"


def test_situational_atlas_packets_and_sim_presim_kl_artifacts():
    pkt_bal = json.loads((ROOT / "data" / "context_packets" / "2026_09_JAX_BAL.json").read_text(encoding="utf-8"))
    pkt_den = json.loads((ROOT / "data" / "context_packets" / "2026_09_BUF_DEN.json").read_text(encoding="utf-8"))
    assert pkt_bal["layers"]["L06_venue_surface_and_weather"]["signals"]["venue_acoustic_noise_index"] is not None
    assert pkt_bal["layers"]["L17_player_vs_scheme"]["signals"]["clock_iq_2026_atlas"]["home_clock_iq"] is not None
    assert pkt_bal["layers"]["L26_market_price_check_last"]["signals"]["learned_weights_v2_artifact"] == "data/calibration/walkforward_cv_learned_weights_2026_11_29.json"
    assert pkt_den["layers"]["L06_venue_surface_and_weather"]["signals"]["venue_acoustic_noise_index"] != pkt_bal["layers"]["L06_venue_surface_and_weather"]["signals"]["venue_acoustic_noise_index"]

    sim = json.loads((ROOT / "data" / "engine" / "sim_wave5_verified_2026_09_JAX_BAL.json").read_text(encoding="utf-8"))
    assert "pre_sim_reasoning_consumed" in sim
    assert sim["pre_sim_reasoning_consumed"]["packet_game_id"] == "2026_09_JAX_BAL"
    bm = sim["baker_mchale_exact_score_crosscheck"]
    assert "kl_divergence_mc_vs_bm_nats" in bm and bm["kl_divergence_mc_vs_bm_nats"] >= 0.0
    assert "disagreement_flag" in bm
    assert sim["factor_graph_qb_props"]["copula_a13_status"] == "WIRED_NELSEN_2E_SKLAR_ARCHIMEDEAN"
    assert "coles_evt_blowout_tails" in sim

    board = json.loads((ROOT / "intelligence" / "reasoning_engine" / "traces" / "slate-board-w13-final.json").read_text(encoding="utf-8"))
    assert board["learned_weights_v2_artifact"]["refit_cadence"] == "weekly_tuesday_post_mnf_settlement"
    assert board["market_microstructure_artifact"]["key_3_freq"] > 0.14
