"""Tests for V71 Damaged-Series Conversion, Behind-LOS Throw Rate, Nov 27 Sweep & Lakens/GUARD."""
from __future__ import annotations

from pathlib import Path
import pytest

from intelligence.coaching.damaged_series_and_behind_los_engine import (
    PBP_2026_PATH,
    SWEEP_CSV_DIR,
    compute_behind_los_throw_profile,
    compute_damaged_series_conversion_profile,
    evaluate_lakens_equivalence_and_guard_harness_telemetry,
    evaluate_v71_damaged_series_behind_los_and_sweep,
    load_nov27_morning_analytics_sweep_priors,
)
from intelligence.kernels.sovereign_v61_true_coach_first_zero_book_sim_engine import (
    assert_zero_bookmaker_contamination_pre_stage5,
)


def test_v71_behind_los_and_damaged_series_strict_antisymmetry_and_zero_book() -> None:
    if not PBP_2026_PATH.is_file() or not SWEEP_CSV_DIR.is_dir():
        pytest.skip("Local Nov 27 PBP/CSV sweep fixtures not tracked on CI runner")
    res_dp = evaluate_v71_damaged_series_behind_los_and_sweep("DEN", "PIT", as_of_week=12)
    res_pd = evaluate_v71_damaged_series_behind_los_and_sweep("PIT", "DEN", as_of_week=12)

    # Zero bookmaker pre-Stage-5 check
    assert_zero_bookmaker_contamination_pre_stage5(res_dp)

    # Exact swap antisymmetry across all home_minus_away deltas
    assert abs(res_dp["net_home_v71_epa_delta"] + res_pd["net_home_v71_epa_delta"]) < 1e-6
    assert (
        abs(
            res_dp["behind_los_throw_profile"]["home_minus_away_blos_epa_delta"]
            + res_pd["behind_los_throw_profile"]["home_minus_away_blos_epa_delta"]
        )
        < 1e-6
    )
    assert (
        abs(
            res_dp["damaged_series_conversion_profile"]["home_minus_away_damaged_series_epa_delta"]
            + res_pd["damaged_series_conversion_profile"]["home_minus_away_damaged_series_epa_delta"]
        )
        < 1e-6
    )
    assert (
        abs(
            res_dp["nov27_morning_sweep_priors"]["home_minus_away_sweep_epa_delta"]
            + res_pd["nov27_morning_sweep_priors"]["home_minus_away_sweep_epa_delta"]
        )
        < 1e-6
    )

    # Real PBP counts populated for DEN & PIT
    blos = res_dp["behind_los_throw_profile"]
    assert blos["away"]["pass_attempts"] > 200
    assert blos["home"]["pass_attempts"] > 200
    assert 0.10 <= blos["away"]["behind_los_rate"] <= 0.45
    assert 0.10 <= blos["home"]["behind_los_rate"] <= 0.45

    dmg = res_dp["damaged_series_conversion_profile"]
    assert dmg["away"]["off_damaged_series"] >= 20
    assert dmg["home"]["off_damaged_series"] >= 30

    # Nov 27 morning 21-CSV sweep ingested (PIT confirmed QB1 = Mason Rudolph, never released Rodgers)
    swp = load_nov27_morning_analytics_sweep_priors("DEN", "PIT")
    assert swp["csv_files_indexed"] >= 21
    assert swp["away"]["avg_time_to_throw_s"] == 2.98
    assert swp["away"]["clean_cpoe_allowed"] == -1.6
    assert swp["home"]["team"] == "PIT"
    assert swp["home"]["qb_key"] == "RUDOLPH"

    # Lakens TOST & GUARD harness telemetry
    tost = evaluate_lakens_equivalence_and_guard_harness_telemetry(prob_a=0.505, prob_b=0.500, n_samples=10000, sesoi_margin=0.020)
    assert tost["tost_practically_equivalent_to_pass"] is True
    assert tost["guard_harness_telemetry"]["corpus_records_total"] == 15000
