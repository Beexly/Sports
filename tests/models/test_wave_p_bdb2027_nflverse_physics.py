"""Wave P unit tests for BDB 2022-2027, Combine biomechanical power, nfl4th WP, & nflseedR physics."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re

import numpy as np

from intelligence.features.bdb_trench_combine_physics import (
    apply_benjamini_hochberg_fdr,
    compute_combine_biomechanical_power,
    compute_defensive_lane_shoelace_area,
    compute_motion_coverage_overlap_volatility,
    compute_nfl4th_decision_wp,
    compute_pass_rush_strain,
    compute_play_10hz_kinematics,
    compute_playoff_clinch_motivation_state,
    compute_route_turn_and_speed_cv,
    compute_soe_reliability_shrinkage,
    compute_tackle_pursuit_opportunity,
    fit_sprint_exponential_kinematics,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_pass_rush_strain_and_sprint_ode_kinematics() -> None:
    rusher = [(6.0 - 0.2 * i, 26.0) for i in range(21)]
    qb = [(0.0, 26.0) for _ in range(21)]
    closing = compute_pass_rush_strain(rusher, qb, dt_s=0.1)
    retreating = compute_pass_rush_strain(list(reversed(rusher)), qb, dt_s=0.1)
    assert closing["strain_rate"] > 0.0 and closing["peak_strain"] > 0.0
    assert retreating["strain_rate"] < 0.0

    t = np.linspace(0.0, 4.5, 46)
    v0, tau0, t_start = 10.4, 1.25, 0.1
    z = np.clip(t - t_start, 0.0, None)
    x = v0 * (z - tau0 * (1.0 - np.exp(-z / tau0)))
    fit = fit_sprint_exponential_kinematics(t, x)
    assert abs(fit["v_max_yps"] - v0) < 0.05
    assert abs(fit["tau_accel_s"] - tau0) < 0.05
    assert fit["rmse_yds"] < 0.01


def test_combine_power_soe_shrinkage_and_fdr_firewall() -> None:
    pwr = compute_combine_biomechanical_power(
        weight_lbs=205.0, forty_s=4.38, vertical_in=37.5, broad_jump_in=126.0, realized_field_speed_yps=9.5
    )
    assert pwr["sayers_peak_power_w"] > 5000.0
    assert pwr["tee_absolute_joules"] > 4000.0 and pwr["tee_relative_j_per_kg"] > 40.0
    assert 0.5 < float(pwr["explosion_efficiency_eta"]) < 1.2
    w = pwr["reliability_prior_weights"]
    assert w["forty_peak_speed"] > w["first_step_sensor_accel"] and w["forty_peak_speed"] > w["cod_cone_shuttle"]

    assert abs(compute_soe_reliability_shrinkage(0.80, 29, 29.0, 0.0) - 0.40) < 1e-9
    fdr = apply_benjamini_hochberg_fdr([0.001, 0.02, 0.40, 0.90], alpha=0.05)
    assert fdr["q_values"][0] <= fdr["q_values"][1] <= fdr["q_values"][2] <= fdr["q_values"][3]
    assert fdr["rejected"] == [True, True, False, False]


def test_play_kinematics_route_cv_shoelace_motion_and_tackle() -> None:
    t = np.linspace(0.0, 4.5, 46)
    kin = compute_play_10hz_kinematics(t, np.zeros_like(t), np.linspace(0.5, 9.5, 46), np.full(46, 2.5), np.full(46, 0.4), np.full(46, np.pi), np.zeros(46))
    assert kin["s_max"] == 9.5 and kin["backpedal_share"] > 0.9

    route = compute_route_turn_and_speed_cv(
        [0, 2, 4, 6, 8, 9, 8.5, 7.5, 6.5, 5.5],
        [0, 0.1, 0.2, 0.3, 0.5, 1.5, 3.0, 4.5, 6.0, 7.5],
        [3.0, 5.0, 7.0, 8.2, 8.5, 5.5, 6.2, 7.0, 7.6, 8.0],
        [0, 2, 3, 4, 45, 110, 120, 120, 120, 120],
    )
    assert route["speed_retention"] > 0.5 and 0.0 < route["speed_cv"] < 1.0 and 0.0 < route["straightness_ratio"] <= 1.0

    # Unordered 7x4 rectangle -> area must equal 28.0 exactly
    area = compute_defensive_lane_shoelace_area([(48.0, 20.0), (52.0, 27.0), (48.0, 27.0), (52.0, 20.0)])
    assert abs(area - 28.0) < 1e-6

    ov = compute_motion_coverage_overlap_volatility([0.3, 0.3], [0.6, 0.5])
    assert ov["overlap_delta"] > 0.0 and ov["absolute_volatility"] > 0.0

    tkl = compute_tackle_pursuit_opportunity([(0.0, 0.0), (5.0, 5.0)], [(4.0, 4.0), (5.4, 5.3)], tackle_radius_yds=1.5)
    assert tkl["closest_frame_idx"] == 1 and tkl["tackle_opportunity_flag"] is True


def test_nfl4th_decisions_and_nflseedr_motivation() -> None:
    d_go = compute_nfl4th_decision_wp(yardline_100=40.0, ydstogo=1.0, score_diff=0.0, seconds_remaining=600.0)
    d_punt = compute_nfl4th_decision_wp(yardline_100=80.0, ydstogo=10.0, score_diff=0.0, seconds_remaining=2400.0)
    d_fg = compute_nfl4th_decision_wp(yardline_100=15.0, ydstogo=8.0, score_diff=-2.0, seconds_remaining=120.0)
    assert d_go["optimal_decision"] == "go"
    assert d_punt["optimal_decision"] == "punt"
    assert d_fg["optimal_decision"] == "fg"
    assert 0.45 <= d_go["two_pt_conv_prob"] <= 0.53

    st_clinch = compute_playoff_clinch_motivation_state(13, 2, 0, 2, 13.0, 9.0)
    st_elim = compute_playoff_clinch_motivation_state(3, 12, 0, 2, 11.0, 9.0)
    st_alive = compute_playoff_clinch_motivation_state(9, 6, 0, 2, 10.0, 9.0)
    assert st_clinch["status"] == "clinched" and st_clinch["motivation_multiplier"] < 1.0
    assert st_elim["status"] == "eliminated" and st_elim["motivation_multiplier"] < 1.0
    assert st_alive["status"] == "alive" and st_alive["motivation_multiplier"] > 1.0


def test_wave_p_catalog_matrix_and_license_hygiene() -> None:
    cat_p = REPO_ROOT / "data" / "engine" / "wave_p_bdb2027_nflverse_catalog_2026_11_23.json"
    eval_p = REPO_ROOT / "data" / "eval" / "wave_p_bdb2027_physics_and_transfer_benchmark_2026_11_23.json"
    mat_p = REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json"
    assert cat_p.is_file() and eval_p.is_file()
    for p in (cat_p, eval_p):
        raw = p.read_text(encoding="utf-8")
        assert all(ord(c) < 128 for c in raw)
        assert not re.search(r"C:\\Users|C:/Users", raw, re.I)

    cat = json.loads(cat_p.read_text(encoding="utf-8"))
    assert cat["unique_url_count"] == 41
    by_url = {e["url"]: e for e in cat["entries"]}
    assert by_url["https://github.com/nflverse/nflverse-pfr"]["production_allowed"] is False
    assert by_url["https://huggingface.co/Nabidnur/bdb2027-combine-flm"]["production_allowed"] is False

    mat = json.loads(mat_p.read_text(encoding="utf-8"))
    chk = hashlib.sha256(json.dumps({k: v for k, v in mat.items() if k != "matrix_sha256"}, sort_keys=True, ensure_ascii=True).encode("utf-8")).hexdigest()
    assert mat["matrix_sha256"] == chk and mat["total_equations"] >= 9983
