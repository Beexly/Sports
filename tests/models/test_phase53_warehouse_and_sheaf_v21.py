"""
Task 1 (Phase 53, V21) Tests:
  - Leak-cleaned 60-table 2026 NFL Postgame Master Warehouse (subtracts Nov 19 TNF IND 3 @ HOU 26)
  - OSF out-of-domain slug quarantine (e7dyx UK heating dataset quarantined; Goal-line Algorithms logged)
  - BK-117: Clean-room Sheaf Cohomology Multi-Source Reconciler (consistent / statistical / structural / self_consistent_wrong_vs_ledger)
  - BK-118 (K18): Zero-Scale-Drift VLM/Table Assertion Gate ([0,1] vs [0,100], centering, simplex, Spearman polarity)
  - BK-119 (K19): Romano-Wolf / Extreme-Value Cherry-Pick Deflator + Positive-Part Morris-James-Stein Unequal-Variance Shrinkage
  - BK-120: PET-PEESE & Hedges' g REML Meta-Regression Pooler
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from intelligence.warehouse.phase53_multimodal_60table_and_sheaf_reconciler_v21 import (
    bk117_sheaf_cohomology_multisource_reconciler,
    bk118_k18_zero_drift_table_assertion_gate,
    bk119_k19_romano_wolf_cherry_pick_eb_shrinkage,
    bk120_pet_peese_hedges_g_meta_pool,
    load_leak_cleaned_2026_master_tables,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_leak_cleaned_2026_60tables_tnf_fix_and_osf_quarantine():
    bundle = load_leak_cleaned_2026_master_tables()
    assert bundle["table_count"] == 60
    assert bundle["osf_quarantine"]["e7dyx"]["quarantined"] is True
    assert bundle["osf_quarantine"]["orkg_673822077_goal_line"]["logged"] is True

    afc_df = bundle["dataframes"]["pfr_2026_afc_standings_pre_wk11_sun"]
    hou = afc_df[afc_df.iloc[:, 0].astype(str).str.contains("Houston")].iloc[0]
    ind = afc_df[afc_df.iloc[:, 0].astype(str).str.contains("Indianapolis")].iloc[0]
    assert int(hou["W"]) == 3 and int(hou["L"]) == 6
    assert int(hou["PF"]) == 233 and int(hou["PA"]) == 219
    assert int(ind["W"]) == 3 and int(ind["L"]) == 7
    assert int(ind["PF"]) == 208 and int(ind["PA"]) == 271


def test_bk117_sheaf_cohomology_multisource_reconciler():
    base = np.array([24.0, 20.0, 27.0, 17.0])
    # 1. Consistent feeds
    r_ok = bk117_sheaf_cohomology_multisource_reconciler(
        {"espn": base, "nflverse": base + 0.01, "pfr": base - 0.01},
        {("espn", "nflverse"): 1.0, ("nflverse", "pfr"): 1.0, ("espn", "pfr"): 1.0},
        ledger_anchor=base,
    )
    assert r_ok["diagnostic_class"] == "consistent"

    # 2. Self-consistent echo-chamber wrong vs primary ledger
    r_echo = bk117_sheaf_cohomology_multisource_reconciler(
        {"scrape_a": base + 3.5, "scrape_b": base + 3.5, "scrape_c": base + 3.5},
        {("scrape_a", "scrape_b"): 1.0, ("scrape_b", "scrape_c"): 1.0, ("scrape_a", "scrape_c"): 1.0},
        ledger_anchor=base,
    )
    assert r_echo["diagnostic_class"] == "self_consistent_wrong_vs_ledger"

    # 3. Structural constant datum offset across one feed
    r_struct = bk117_sheaf_cohomology_multisource_reconciler(
        {"espn": base, "nflverse": base, "shifted_feed": base + 7.0},
        {("espn", "nflverse"): 1.0, ("nflverse", "shifted_feed"): 1.0, ("espn", "shifted_feed"): 1.0},
        ledger_anchor=base,
    )
    assert r_struct["diagnostic_class"] == "structural"
    assert np.max(np.abs(r_struct["reconciled_vector"] - base)) < 0.25


def test_bk118_k18_scale_centering_simplex_and_polarity_gates():
    rng = np.random.default_rng(42)
    anchor = np.linspace(0.04, 0.13, 32)
    # Percentage [0, 100] input (e.g. 8.5 instead of 0.085) auto-disambiguated to s*=100
    pct_input = (anchor * 100.0 + rng.normal(0.0, 0.05, 32))[:, None]
    res_pct = bk118_k18_zero_drift_table_assertion_gate(
        pct_input, ref_mean=0.085, ref_sd=0.026, db_anchor=anchor, is_simplex=False
    )
    assert res_pct["quarantine"] is False
    assert res_pct["scale_divisor"] == 100

    # Polarity inversion (-anchor) must quarantine
    inv_input = (0.17 - anchor)[:, None]
    res_inv = bk118_k18_zero_drift_table_assertion_gate(
        inv_input, ref_mean=0.085, ref_sd=0.026, db_anchor=anchor, is_simplex=False
    )
    assert res_inv["quarantine"] is True
    assert res_inv["pass_polarity"] is False

    # Simplex violation (>2.0pp row sum drift) must quarantine
    bad_simplex = np.full((32, 4), 0.27)  # row sum = 1.08
    res_sim = bk118_k18_zero_drift_table_assertion_gate(
        bad_simplex, ref_mean=0.25, ref_sd=0.05, db_anchor=anchor, is_simplex=True
    )
    assert res_sim["quarantine"] is True
    assert res_sim["pass_simplex"] is False


def test_bk119_cherry_pick_deflator_and_bk120_pet_peese():
    y = np.array([3.10, 2.40, 1.85, 1.50, 1.20, 0.95])
    n = np.array([280.0, 210.0, 160.0, 140.0, 90.0, 20.0])

    # Canonical M_eff == 1 -> zero cherry-pick penalty; higher n gets larger B_i_plus
    canon = bk119_k19_romano_wolf_cherry_pick_eb_shrinkage(
        y, n, filter_cardinalities=[1], tau_between_sq=0.35, sigma_within_sq=18.0
    )
    assert canon["m_eff"] == 1.0
    assert canon["shrinkage_B_plus"][0] > canon["shrinkage_B_plus"][-1]

    # 4-filter cherry-picked slice (M_search = 192) -> shaves ~2.59 sigma of winner's curse
    cherry = bk119_k19_romano_wolf_cherry_pick_eb_shrinkage(
        y, n, filter_cardinalities=[6, 4, 2, 4], tau_between_sq=0.35, sigma_within_sq=18.0
    )
    assert cherry["m_search"] == 192
    assert 2.40 <= cherry["z_penalty_sigma"] <= 2.75
    assert cherry["shrunk_estimates"][0] < canon["shrunk_estimates"][0]

    # BK-120 PET-PEESE meta-regression falls back safely when M < 5 and clamps to [-1.20, +1.20]
    mp_small = bk120_pet_peese_hedges_g_meta_pool(
        thetas=np.array([0.45, 0.52, 0.38]),
        ses=np.array([0.12, 0.15, 0.10]),
        sigma_pools=np.array([1.0, 1.0, 1.0]),
        n_effs=np.array([120.0, 95.0, 150.0]),
    )
    assert mp_small["mode"] == "REML_SHRUNK_FALLBACK"
    assert -1.20 <= mp_small["g_pool"] <= 1.20
