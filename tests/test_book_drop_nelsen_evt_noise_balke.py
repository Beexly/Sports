"""Tests for Garrett 2026-11-29 Book Drop & Newly Unlocked Theorems:
Nelsen 2e Sklar/Clayton/Gumbel SGP Copula, Coles POT GPD EVT Tails,
Kahneman Noise Decomposition, Balke-Pearl IV LP Bounds, and Manifest/Feed Integrity.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from intelligence.causal.wave5_causal_and_redteam_audits import balke_pearl_iv_bounds
from intelligence.props.nelsen_sgp_copula import (
    archimedean_tail_dependence,
    clayton_copula_cdf,
    frechet_hoeffding_bounds,
    gaussian_copula_cdf,
    gumbel_copula_cdf,
    price_qb_wr_sgp_copula,
)
from intelligence.reasoning.wave5_information_and_monitoring import kahneman_noise_decomposition
from intelligence.simulation.coles_evt_tail import fit_coles_pot_gpd_margins


def test_nelsen_copula_frechet_bounds_and_tail_dependence():
    for u, v in ((0.35, 0.45), (0.55, 0.62), (0.80, 0.70)):
        w_b, m_b = frechet_hoeffding_bounds(u, v)
        cg = gaussian_copula_cdf(u, v, 0.55)
        cc = clayton_copula_cdf(u, v, 1.8)
        cm = gumbel_copula_cdf(u, v, 1.9)
        assert w_b <= cg <= m_b
        assert w_b <= cc <= m_b
        assert w_b <= cm <= m_b

    tails = archimedean_tail_dependence(theta_clayton=2.0, theta_gumbel=2.0)
    assert 0.65 < tails["clayton_lambda_L"] < 0.75
    assert 0.55 < tails["gumbel_lambda_U"] < 0.62

    sgp = price_qb_wr_sgp_copula(0.55, 0.48)
    assert sgp["gumbel_upper_joint_prob"] > sgp["independence_joint_prob"]
    assert sgp["sgp_lift_gumbel_vs_indep"] > 1.15


def test_coles_pot_gpd_monotonic_tails_and_oos_calibration():
    evt = fit_coles_pot_gpd_margins()
    assert evt["status"] == "COLES_POT_GPD_FITTED"
    probs = evt["tail_exceedance_probs"]
    assert 0.0 < probs["abs_margin_gt_24_5"] < probs["abs_margin_gt_21_5"] < probs["abs_margin_gt_17_5"] < evt["base_p_exceed_u"]
    oos = evt["oos_realized_rates_2022_2025"]
    assert abs(probs["abs_margin_gt_17_5"] - oos["abs_margin_gt_17_5"]) < 0.05


def test_kahneman_noise_and_balke_pearl_iv_lp_bounds():
    dec = kahneman_noise_decomposition([[0.50, 0.60, 0.55], [0.58, 0.62, 0.52], [0.46, 0.57, 0.61]])
    assert dec["identity_verified"] is True
    assert dec["system_noise_std"] > 0.0

    bp = balke_pearl_iv_bounds(
        p_y1_d1_z1=0.35, p_y1_d0_z1=0.10, p_y0_d1_z1=0.30, p_y0_d0_z1=0.25,
        p_y1_d1_z0=0.15, p_y1_d0_z0=0.25, p_y0_d1_z0=0.20, p_y0_d0_z0=0.40,
    )
    assert bp["iv_assumptions_feasible"] is True
    assert -1.0 <= bp["ace_lower_bound"] <= bp["ace_upper_bound"] <= 1.0


def test_manifest_and_trainer_jsonl_feed_integrity():
    m = json.loads((ROOT / "data" / "mind" / "needed_books_acquisition_manifest_2026_11_29.json").read_text(encoding="utf-8"))
    assert m["remote_urls_verified_pdf"] >= 20
    assert m["local_downloads_verified"] == 36
    feed_lines = (ROOT / "data" / "mind" / "feeds" / "books_needed_gap_closure_2026_11_29.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(feed_lines) >= 55
    for ln in feed_lines[:5]:
        row = json.loads(ln)
        assert row["schema"] == "books_needed_gap_closure_row_v1"
        assert row["sha256"] and row["pages"] > 0
