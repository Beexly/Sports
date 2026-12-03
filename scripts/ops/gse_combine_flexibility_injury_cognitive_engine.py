"""GSE Combine Flexibility, Bilateral Asymmetry, Injury-Type Hazard & Cognitive Engine.

Zero-leakage, pure Python/numpy/scipy/pandas analytical module bridging 10 Hz
Scouting Combine optical tracking and regular-season NFL play telemetry:
  1. Signed 10 Hz kinematics (`a_long = ds/dt`, wrapped angular velocity `omega`,
     centripetal acceleration `a_lat = s * omega`, path curvature `kappa`, jerk).
  2. Pillar 1: Kinematic Flexibility & Bilateral Asymmetry Score (`0..100`) +
     left-vs-right turn symmetry deficit (`%`) + mass-adjusted braking load.
  3. Pillar 2: Competing-Risks Athletic Injury Risk & Specific Injury-Type Hazard
     combining Combine flexibility/asymmetry/decel load with pre-NFL athletic
     history across 5 normalized categories (`hamstring_soft_tissue`,
     `knee_noncontact_decel`, `ankle_foot_torque`, `groin_hip_flexor`,
     `upper_body_contact`).
  4. Pillar 3: Dual-Layer Football Intelligence Index:
     - Layer A (`CPAE`): On-field Cognitive Processing Residual comparing
       high-entropy snaps (pre-snap motion, coverage switch, blitz/multi-rush)
       versus low-entropy snaps and Combine physical ceiling.
     - Layer B (`GPII`): Prospect Intelligence & Human-Factor Rubric covering
       football IQ, ambiguity processing speed, contract/media/social maturity,
       work-ethic consistency, and scouting-report trait polarity.

Clean-room compliant: strictly NFL sports analytics; contains zero raw Kaggle
data rows and zero non-sports terminology.
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
from typing import Any, Mapping, Sequence

import numpy as np
import pandas as pd
from scipy import stats

DT_10HZ_SEC = 0.10
MAX_SANE_SPEED_YDS_S = 13.5
ASYMMETRY_ELEVATED_PCT = 10.0
ASYMMETRY_HIGH_PCT = 15.0

INJURY_CATEGORIES: tuple[str, ...] = (
    "hamstring_soft_tissue",
    "knee_noncontact_decel",
    "ankle_foot_torque",
    "groin_hip_flexor",
    "upper_body_contact",
)


def _wrap_angle_diff_rad(curr_deg: float, prev_deg: float) -> float:
    """Return shortest signed angular delta in radians within [-pi, pi]."""
    delta_deg = (float(curr_deg) - float(prev_deg) + 180.0) % 360.0 - 180.0
    return math.radians(delta_deg)


def compute_signed_kinematics(
    frames: Sequence[Mapping[str, Any]],
    *,
    dt_sec: float = DT_10HZ_SEC,
    min_active_speed: float = 0.80,
) -> list[dict[str, float]]:
    """Derive signed 10 Hz kinematics from `(x, y, s, dir)` frames.

    Official tracking `a` is an unsigned magnitude (>= 0). This computes true
    signed longitudinal acceleration `a_long = ds/dt`, signed turning rate
    `omega`, centripetal load `a_lat = s * omega`, curvature `kappa`, and jerk.
    """
    if dt_sec <= 0.0:
        raise ValueError("dt_sec must be positive")
    if not frames:
        return []

    speeds = [min(MAX_SANE_SPEED_YDS_S, max(0.0, float(f.get("s", 0.0)))) for f in frames]
    dirs = [float(f.get("dir", 0.0)) for f in frames]

    # Trim dead stationary frames before movement onset when present (2024 drill guard)
    start_idx = 0
    for idx, spd in enumerate(speeds):
        if spd >= min_active_speed:
            start_idx = idx
            break
    speeds = speeds[start_idx:]
    dirs = dirs[start_idx:]
    n = len(speeds)
    if n == 0:
        return []

    out: list[dict[str, float]] = []
    prev_a_long = 0.0
    prev_a_lat = 0.0
    for i in range(n):
        s_i = speeds[i]
        if i == 0:
            a_long = 0.0
            omega = 0.0
        else:
            a_long = (speeds[i] - speeds[i - 1]) / dt_sec
            omega = _wrap_angle_diff_rad(dirs[i], dirs[i - 1]) / dt_sec

        a_lat = s_i * omega
        kappa = abs(omega) / max(s_i, 0.50)
        jerk_long = (a_long - prev_a_long) / dt_sec if i > 0 else 0.0
        jerk_lat = (a_lat - prev_a_lat) / dt_sec if i > 0 else 0.0
        prev_a_long = a_long
        prev_a_lat = a_lat
        out.append(
            {
                "t_sec": round(i * dt_sec, 2),
                "s": round(s_i, 4),
                "a_long": round(a_long, 4),
                "omega": round(omega, 4),
                "a_lat": round(a_lat, 4),
                "kappa": round(kappa, 4),
                "jerk_long": round(jerk_long, 4),
                "jerk_lat": round(jerk_lat, 4),
            }
        )
    return out


def compute_flexibility_and_asymmetry(
    frames: Sequence[Mapping[str, Any]],
    *,
    weight_lbs: float = 215.0,
    dt_sec: float = DT_10HZ_SEC,
) -> dict[str, Any]:
    """Compute Kinematic Flexibility Score (0-100), Bilateral Asymmetry %, & Braking Load."""
    if weight_lbs <= 0.0 or not math.isfinite(weight_lbs):
        raise ValueError("weight_lbs must be positive and finite")
    kin = compute_signed_kinematics(frames, dt_sec=dt_sec)
    if len(kin) < 3:
        raise ValueError("At least 3 active tracking frames are required")

    s_arr = np.asarray([k["s"] for k in kin], dtype=float)
    a_long = np.asarray([k["a_long"] for k in kin], dtype=float)
    omega = np.asarray([k["omega"] for k in kin], dtype=float)
    a_lat = np.asarray([k["a_lat"] for k in kin], dtype=float)
    kappa = np.asarray([k["kappa"] for k in kin], dtype=float)
    jerk_lat = np.asarray([k["jerk_lat"] for k in kin], dtype=float)

    turn_mask = (np.abs(omega) >= 0.35) & (s_arr >= 1.5)
    if np.any(turn_mask):
        turn_speed_retention = float(np.mean(s_arr[turn_mask]) / max(float(np.max(s_arr)), 1.0))
        turn_curvature_p90 = float(np.percentile(kappa[turn_mask], 90))
        lat_jerk_rms = float(np.sqrt(np.mean(jerk_lat[turn_mask] ** 2)))
    else:
        turn_speed_retention = float(np.mean(s_arr) / max(float(np.max(s_arr)), 1.0))
        turn_curvature_p90 = 0.05
        lat_jerk_rms = float(np.sqrt(np.mean(jerk_lat**2)))

    # Smooth fluid hip/ankle bend keeps high speed through curves with low lateral chatter
    smoothness = 1.0 / (1.0 + 0.035 * lat_jerk_rms)
    bend_power = min(1.0, (turn_curvature_p90 * float(np.max(s_arr))) / 6.5)
    raw_compliance = (0.48 * turn_speed_retention) + (0.32 * bend_power) + (0.20 * smoothness)

    neg_accels = -a_long[a_long < 0.0]
    peak_decel = float(np.percentile(neg_accels, 95)) if neg_accels.size > 0 else 0.0
    eccentric_braking_load_index = round((weight_lbs / 200.0) * peak_decel, 4)

    # Bilateral asymmetry comparing left turns (omega > 0) vs right turns (omega < 0)
    left_idx = np.where((omega > 0.35) & (s_arr >= 1.2))[0]
    right_idx = np.where((omega < -0.35) & (s_arr >= 1.2))[0]
    if left_idx.size >= 2 and right_idx.size >= 2:
        l_lat = float(np.percentile(np.abs(a_lat[left_idx]), 85))
        r_lat = float(np.percentile(np.abs(a_lat[right_idx]), 85))
        l_spd = float(np.mean(s_arr[left_idx]))
        r_spd = float(np.mean(s_arr[right_idx]))
        l_brk = float(np.mean(np.maximum(0.0, -a_long[left_idx])))
        r_brk = float(np.mean(np.maximum(0.0, -a_long[right_idx])))

        asym_lat = abs(l_lat - r_lat) / max((l_lat + r_lat) * 0.5, 0.25)
        asym_spd = abs(l_spd - r_spd) / max((l_spd + r_spd) * 0.5, 0.50)
        asym_brk = abs(l_brk - r_brk) / max((l_brk + r_brk) * 0.5, 0.50)
        bilateral_asymmetry_pct = round(100.0 * (0.50 * asym_lat + 0.30 * asym_spd + 0.20 * asym_brk), 2)
    else:
        bilateral_asymmetry_pct = 0.0

    asym_penalty = min(0.35, (bilateral_asymmetry_pct / 100.0) * 1.15)
    flexibility_score = round(max(0.0, min(100.0, 100.0 * (0.20 + 0.80 * raw_compliance - asym_penalty))), 2)

    if bilateral_asymmetry_pct > ASYMMETRY_HIGH_PCT:
        asym_tier = "HIGH"
    elif bilateral_asymmetry_pct > ASYMMETRY_ELEVATED_PCT:
        asym_tier = "ELEVATED"
    else:
        asym_tier = "LOW"

    return {
        "flexibility_score": flexibility_score,
        "curvilinear_compliance": round(raw_compliance, 4),
        "bilateral_asymmetry_pct": bilateral_asymmetry_pct,
        "asymmetry_alert_tier": asym_tier,
        "peak_decel_yds_s2": round(peak_decel, 4),
        "eccentric_braking_load_index": eccentric_braking_load_index,
        "peak_centripetal_g_proxy": round(float(np.max(np.abs(a_lat))) / 10.72, 4),
        "turn_frames_used": int(np.sum(turn_mask)),
    }


def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-max(-20.0, min(20.0, x))))


def predict_injury_hazard_profile(
    *,
    flexibility_score: float,
    bilateral_asymmetry_pct: float,
    eccentric_braking_load_index: float,
    hs_prior_injuries: int = 0,
    college_prior_injuries: int = 0,
    prior_soft_tissue_flag: bool = False,
    prior_knee_flag: bool = False,
    prior_ankle_flag: bool = False,
    college_workload_snaps: int = 1200,
    position_group: str = "SKILL",
) -> dict[str, Any]:
    """Compute Competing-Risks Athletic Injury Risk & Specific Injury-Type Hazard Breakdown."""
    flex = max(0.0, min(100.0, float(flexibility_score)))
    asym = max(0.0, float(bilateral_asymmetry_pct))
    brake = max(0.0, float(eccentric_braking_load_index))
    hs_cnt = max(0, int(hs_prior_injuries))
    col_cnt = max(0, int(college_prior_injuries))
    snaps = max(0, int(college_workload_snaps))
    pos = position_group.upper().strip()

    # Logit risk centered around ~0.28 baseline seasonal NFL injury-report probability
    logit_risk = (
        -1.25
        + 0.018 * max(0.0, 62.0 - flex)
        + 0.048 * asym
        + 0.075 * max(0.0, brake - 4.0)
        + 0.22 * min(4, hs_cnt)
        + 0.34 * min(5, col_cnt)
        + (0.26 if prior_soft_tissue_flag else 0.0)
        + (0.30 if prior_knee_flag else 0.0)
        + (0.24 if prior_ankle_flag else 0.0)
        + 0.14 * max(0.0, (snaps - 1600) / 1000.0)
    )
    overall_prob = round(_sigmoid(logit_risk), 4)

    # Competing-risks category intensity scores before softmax normalization
    is_trench = pos in {"OL", "DL", "EDGE", "T", "G", "C", "DT", "DE", "NT"}
    logits_by_cat = {
        "hamstring_soft_tissue": (
            0.35
            + 0.024 * max(0.0, 65.0 - flex)
            + 0.055 * max(0.0, brake - 3.5)
            + (0.85 if prior_soft_tissue_flag else 0.0)
            + (0.30 if not is_trench else -0.25)
        ),
        "knee_noncontact_decel": (
            0.40
            + 0.068 * asym
            + 0.048 * max(0.0, brake - 4.0)
            + (0.95 if prior_knee_flag else 0.0)
        ),
        "ankle_foot_torque": (
            0.25
            + 0.045 * asym
            + 0.015 * max(0.0, 60.0 - flex)
            + (0.85 if prior_ankle_flag else 0.0)
            + (0.20 if is_trench else 0.0)
        ),
        "groin_hip_flexor": (
            -0.15
            + 0.032 * max(0.0, 62.0 - flex)
            + 0.030 * asym
            + (0.40 if prior_soft_tissue_flag else 0.0)
        ),
        "upper_body_contact": (
            0.05
            + 0.10 * min(4, col_cnt)
            + (0.65 if is_trench else -0.15)
        ),
    }
    max_l = max(logits_by_cat.values())
    exp_scores = {k: math.exp(v - max_l) for k, v in logits_by_cat.items()}
    denom = sum(exp_scores.values())
    cond_shares = {k: round(exp_scores[k] / denom, 4) for k in INJURY_CATEGORIES}
    # Adjust largest category by rounding residual so exact sum == 1.0
    drift = round(1.0 - sum(cond_shares.values()), 4)
    if drift != 0.0:
        top_cat = max(INJURY_CATEGORIES, key=lambda c: cond_shares[c])
        cond_shares[top_cat] = round(cond_shares[top_cat] + drift, 4)

    cat_probs = {k: round(overall_prob * cond_shares[k], 4) for k in INJURY_CATEGORIES}
    primary_predicted = max(INJURY_CATEGORIES, key=lambda c: cond_shares[c])

    return {
        "overall_injury_risk_prob": overall_prob,
        "risk_tier": "HIGH" if overall_prob >= 0.48 else ("MODERATE" if overall_prob >= 0.30 else "LOW"),
        "primary_predicted_category": primary_predicted,
        "conditional_type_shares": cond_shares,
        "category_probabilities": cat_probs,
    }


def compute_cognitive_processing_residual(
    *,
    high_entropy_perf_z: float,
    low_entropy_perf_z: float,
    physical_combine_z: float,
) -> dict[str, float]:
    """Compute Cognitive Processing Under Chaos Residual (`CPAE`).

    Measures how well a player maintains or elevates on-field execution on
    high-entropy snaps (pre-snap motion, coverage switch, blitz/stunt)
    relative to calm snaps and Combine physical traits.
    """
    for val, name in (
        (high_entropy_perf_z, "high_entropy_perf_z"),
        (low_entropy_perf_z, "low_entropy_perf_z"),
        (physical_combine_z, "physical_combine_z"),
    ):
        if not math.isfinite(val):
            raise ValueError(f"{name} must be finite")

    entropy_delta_z = float(high_entropy_perf_z) - float(low_entropy_perf_z)
    residual_over_traits = float(high_entropy_perf_z) - (0.35 * float(low_entropy_perf_z) + 0.25 * float(physical_combine_z))
    cpae_score = round(max(0.0, min(100.0, 50.0 + 18.0 * entropy_delta_z + 12.0 * residual_over_traits)), 2)
    return {
        "cpae_score": cpae_score,
        "entropy_delta_z": round(entropy_delta_z, 4),
        "residual_over_traits_z": round(residual_over_traits, 4),
    }


def score_prospect_intelligence_rubric(
    *,
    technical_iq_0_100: float,
    ambiguity_decision_speed_0_100: float,
    contract_media_maturity_0_100: float,
    work_ethic_consistency_0_100: float,
    scouting_polarity_z: float = 0.0,
) -> dict[str, Any]:
    """Compute structured GSE Prospect Intelligence Index (`GPII`, 0-100)."""
    weights = {
        "technical_iq": 0.30,
        "ambiguity_decision_speed": 0.25,
        "contract_media_maturity": 0.20,
        "work_ethic_consistency": 0.25,
    }
    vals = {
        "technical_iq": technical_iq_0_100,
        "ambiguity_decision_speed": ambiguity_decision_speed_0_100,
        "contract_media_maturity": contract_media_maturity_0_100,
        "work_ethic_consistency": work_ethic_consistency_0_100,
    }
    for k, v in vals.items():
        if not (0.0 <= float(v) <= 100.0):
            raise ValueError(f"{k} must be in [0, 100]")
    if not math.isfinite(scouting_polarity_z):
        raise ValueError("scouting_polarity_z must be finite")

    weighted_base = sum(weights[k] * float(vals[k]) for k in weights)
    polarity_adj = max(-8.0, min(8.0, 4.0 * float(scouting_polarity_z)))
    gpii = round(max(0.0, min(100.0, weighted_base + polarity_adj)), 2)
    tier = "ELITE" if gpii >= 80.0 else ("ABOVE_AVG" if gpii >= 65.0 else ("AVERAGE" if gpii >= 45.0 else "CONCERN"))
    return {
        "gpii_score": gpii,
        "tier": tier,
        "weights": weights,
        "scouting_polarity_adj": round(polarity_adj, 2),
    }


def _map_injury_bucket(raw_label: Any) -> str:
    txt = str(raw_label or "").strip().lower()
    if any(k in txt for k in ("hamstring", "quad", "calf")):
        return "hamstring_soft_tissue"
    if any(k in txt for k in ("knee", "acl", "mcl", "pcl", "lcl")):
        return "knee_noncontact_decel"
    if any(k in txt for k in ("ankle", "foot", "toe", "achilles", "heel")):
        return "ankle_foot_torque"
    if any(k in txt for k in ("groin", "hip", "abdom", "oblique", "pelvis")):
        return "groin_hip_flexor"
    if any(k in txt for k in ("shoulder", "pec", "elbow", "wrist", "hand", "thumb", "finger", "rib", "back", "neck", "chest")):
        return "upper_body_contact"
    return "other_report"


def _safe_pearson(x: pd.Series, y: pd.Series) -> dict[str, Any]:
    sub = pd.DataFrame({"x": pd.to_numeric(x, errors="coerce"), "y": pd.to_numeric(y, errors="coerce")}).dropna()
    n = len(sub)
    if n < 8 or sub["x"].std() == 0 or sub["y"].std() == 0:
        return {"n": int(n), "r": None, "p_value": None}
    r, p = stats.pearsonr(sub["x"], sub["y"])
    return {"n": int(n), "r": round(float(r), 4), "p_value": round(float(p), 6)}


def run_empirical_bdb2027_audit(data_dir: pathlib.Path, out_json: pathlib.Path | None = None) -> dict[str, Any]:
    """Run vectorized audit across all real BDB 2027 rookies + nflverse enrichment."""
    players = pd.read_csv(data_dir / "players.csv")
    combine_res = pd.read_csv(data_dir / "combine_results.csv")
    career = pd.read_csv(data_dir / "player_career_successes.csv")
    enr_classes = pd.read_csv(data_dir / "enrichment" / "rookie_classes_2023_2025.csv")

    inj_frames = [pd.read_parquet(data_dir / "nflverse_injuries" / f"injuries_{y}.parquet") for y in (2023, 2024, 2025)]
    inj_all = pd.concat(inj_frames, ignore_index=True)

    # 1. Combine 10 Hz player kinematics across all events (PLAYER rows only)
    ct = pd.read_csv(
        data_dir / "combine_tracking.csv",
        usecols=["event_id", "nfl_id", "entity_type", "time", "drill_type", "drill_name", "s", "dir"],
    )
    ct = ct[(ct["entity_type"] == "PLAYER") & ct["nfl_id"].notna() & (ct["s"] >= 0.80)].copy()
    ct = ct.sort_values(["event_id", "time"])

    g = ct.groupby("event_id", sort=False)
    ct["s_clamped"] = ct["s"].clip(upper=MAX_SANE_SPEED_YDS_S)
    ct["ds"] = g["s_clamped"].diff()
    ct["ddir"] = ((g["dir"].diff() + 180.0) % 360.0) - 180.0
    ct["a_long"] = ct["ds"] / DT_10HZ_SEC
    ct["omega"] = np.deg2rad(ct["ddir"]) / DT_10HZ_SEC
    ct["a_lat"] = ct["s_clamped"] * ct["omega"]
    ct["kappa"] = ct["omega"].abs() / ct["s_clamped"].clip(lower=0.50)
    ct["jerk_lat"] = g["a_lat"].diff() / DT_10HZ_SEC

    # Event-level metrics per player
    turn_rows = ct[(ct["omega"].abs() >= 0.35) & (ct["s_clamped"] >= 1.50)].copy()
    event_peak_s = ct.groupby("event_id")["s_clamped"].max().rename("event_peak_s")
    event_peak_decel = ct[ct["a_long"] < 0].groupby("event_id")["a_long"].apply(lambda x: float(np.percentile(-x, 95))).rename("event_peak_decel")

    turn_stats = turn_rows.groupby("event_id").agg(
        nfl_id=("nfl_id", "first"),
        drill_type=("drill_type", "first"),
        turn_mean_s=("s_clamped", "mean"),
        turn_kappa_p90=("kappa", lambda x: float(np.percentile(x, 90))),
        turn_jerk_rms=("jerk_lat", lambda x: float(np.sqrt(np.mean(np.square(x.dropna())))) if x.notna().any() else 5.0),
    )
    ev_summary = turn_stats.join(event_peak_s, how="left").join(event_peak_decel, how="left").fillna({"event_peak_decel": 0.0})
    ev_summary["speed_ret"] = ev_summary["turn_mean_s"] / ev_summary["event_peak_s"].clip(lower=1.0)
    ev_summary["smoothness"] = 1.0 / (1.0 + 0.035 * ev_summary["turn_jerk_rms"])
    ev_summary["bend_power"] = (ev_summary["turn_kappa_p90"] * ev_summary["event_peak_s"] / 6.5).clip(upper=1.0)
    ev_summary["event_compliance"] = 0.48 * ev_summary["speed_ret"] + 0.32 * ev_summary["bend_power"] + 0.20 * ev_summary["smoothness"]

    # Bilateral turning asymmetry across each athlete's SKILL/AGILITY turning frames (exclude linear 40-yd)
    agil_turns = turn_rows[turn_rows["drill_type"] != "FORTY_YARD_DASH"].copy()
    left_agg = agil_turns[agil_turns["omega"] > 0.35].groupby("nfl_id").agg(
        l_n=("a_lat", "size"),
        l_lat=("a_lat", lambda x: float(np.percentile(np.abs(x), 85))),
        l_spd=("s_clamped", "mean"),
    )
    right_agg = agil_turns[agil_turns["omega"] < -0.35].groupby("nfl_id").agg(
        r_n=("a_lat", "size"),
        r_lat=("a_lat", lambda x: float(np.percentile(np.abs(x), 85))),
        r_spd=("s_clamped", "mean"),
    )
    asym_df = left_agg.join(right_agg, how="inner")
    asym_df = asym_df[(asym_df["l_n"] >= 3) & (asym_df["r_n"] >= 3)].copy()
    asym_df["asym_lat"] = (asym_df["l_lat"] - asym_df["r_lat"]).abs() / ((asym_df["l_lat"] + asym_df["r_lat"]) * 0.5).clip(lower=0.25)
    asym_df["asym_spd"] = (asym_df["l_spd"] - asym_df["r_spd"]).abs() / ((asym_df["l_spd"] + asym_df["r_spd"]) * 0.5).clip(lower=0.50)
    asym_df["bilateral_asymmetry_pct"] = (100.0 * (0.625 * asym_df["asym_lat"] + 0.375 * asym_df["asym_spd"])).round(2)

    player_kin = ev_summary.groupby("nfl_id").agg(
        curvilinear_compliance=("event_compliance", "mean"),
        peak_decel=("event_peak_decel", "max"),
        event_count=("event_compliance", "size"),
    )
    player_kin = player_kin.join(asym_df[["bilateral_asymmetry_pct"]], how="left").fillna({"bilateral_asymmetry_pct": 0.0})
    player_kin["flexibility_score"] = (
        100.0 * (0.20 + 0.80 * player_kin["curvilinear_compliance"] - (player_kin["bilateral_asymmetry_pct"] / 100.0 * 1.15).clip(upper=0.35))
    ).clip(0.0, 100.0)

    # 2. Join Combine anthropometrics, Career snaps, and Enrichment injury weeks + nflverse injury-type reports
    master = (
        players.merge(combine_res[["nfl_id", "combine_position", "combine_weight", "forty", "three_cone", "short_shuttle", "ngs_athleticism_score", "ngs_final_score"]], on="nfl_id", how="left")
        .merge(career, on="nfl_id", how="left")
        .merge(enr_classes[["nfl_id", "gsis_id", "drafted", "position_group", "weeks_status_res", "injury_weeks_out", "reg_games_with_snap"]], on="nfl_id", how="left")
        .merge(player_kin, on="nfl_id", how="left")
    )
    master["total_career_snaps"] = master["career_offensive_snaps"].fillna(0) + master["career_defensive_snaps"].fillna(0)
    master["eccentric_braking_load"] = (master["combine_weight"].fillna(215.0) / 200.0) * master["peak_decel"].fillna(0.0)
    # Within-position standardized flexibility & braking to remove OL vs WR position confounding
    pos_col = master["position_group"].fillna(master["combine_position"]).fillna("OTHER")
    master["flex_pos_z"] = master.groupby(pos_col)["flexibility_score"].transform(
        lambda s: (s - s.mean()) / s.std() if s.std() and s.std() > 0 else 0.0
    )
    master["brake_pos_z"] = master.groupby(pos_col)["eccentric_braking_load"].transform(
        lambda s: (s - s.mean()) / s.std() if s.std() and s.std() > 0 else 0.0
    )

    # Map nflverse injuries onto our rookie cohort via gsis_id (non-empty injury labels only)
    cohort_gsis = set(master["gsis_id"].dropna().astype(str))
    inj_cohort = inj_all[
        inj_all["gsis_id"].astype(str).isin(cohort_gsis)
        & inj_all["report_primary_injury"].notna()
        & (inj_all["report_primary_injury"].astype(str).str.strip() != "")
    ].copy()
    inj_cohort["bucket"] = inj_cohort["report_primary_injury"].map(_map_injury_bucket)
    inj_bucket_counts = {str(k): int(v) for k, v in inj_cohort["bucket"].value_counts().items()}

    player_has_soft = set(inj_cohort[inj_cohort["bucket"] == "hamstring_soft_tissue"]["gsis_id"].astype(str))
    player_has_knee = set(inj_cohort[inj_cohort["bucket"] == "knee_noncontact_decel"]["gsis_id"].astype(str))
    player_has_ankle = set(inj_cohort[inj_cohort["bucket"] == "ankle_foot_torque"]["gsis_id"].astype(str))

    master["has_soft_tissue_inj"] = master["gsis_id"].astype(str).isin(player_has_soft).astype(int)
    master["has_knee_inj"] = master["gsis_id"].astype(str).isin(player_has_knee).astype(int)
    master["has_ankle_inj"] = master["gsis_id"].astype(str).isin(player_has_ankle).astype(int)
    master["any_lower_body_inj"] = ((master["has_soft_tissue_inj"] + master["has_knee_inj"] + master["has_ankle_inj"]) > 0).astype(int)
    master["inj_weeks_per_1k_snaps"] = 1000.0 * master["injury_weeks_out"].fillna(0.0) / master["total_career_snaps"].clip(lower=100.0)

    qualified = master[master["total_career_snaps"] >= 50].copy()
    asym_elev = qualified[qualified["bilateral_asymmetry_pct"] > ASYMMETRY_ELEVATED_PCT]
    asym_norm = qualified[qualified["bilateral_asymmetry_pct"] <= ASYMMETRY_ELEVATED_PCT]

    # 3. On-Field Cognitive / Processing Entropy Audit (player_play.csv: play-level chaos flags)
    pp = pd.read_csv(
        data_dir / "player_play.csv",
        usecols=[
            "game_id",
            "play_id",
            "nfl_id",
            "lined_up_position",
            "in_motion_at_ball_snap",
            "coverage_assignment",
            "coverage_assignment_at_snap",
            "separation_at_pass_forward",
            "pressure_allowed",
            "pass_rushers_encountered",
            "time_to_pressure",
            "player_get_off",
            "expected_points_added",
            "target",
            "blitzing",
        ],
    )
    pp["row_chaos"] = (
        (pp["in_motion_at_ball_snap"] == True)  # noqa: E712
        | (
            pp["coverage_assignment"].notna()
            & pp["coverage_assignment_at_snap"].notna()
            & (pp["coverage_assignment"] != pp["coverage_assignment_at_snap"])
        )
        | (pp["blitzing"] == True)  # noqa: E712
        | (pp["pass_rushers_encountered"].fillna(0.0) >= 2.0)
    )
    play_chaos = pp.groupby(["game_id", "play_id"])["row_chaos"].any().rename("is_high_entropy")
    pp = pp.merge(play_chaos, on=["game_id", "play_id"], how="left")

    wr_plays = pp[pp["target"] == True].dropna(subset=["separation_at_pass_forward"])  # noqa: E712
    wr_hi = wr_plays[wr_plays["is_high_entropy"]].groupby("nfl_id")["separation_at_pass_forward"].mean()
    wr_lo = wr_plays[~wr_plays["is_high_entropy"]].groupby("nfl_id")["separation_at_pass_forward"].mean()
    wr_pair = pd.DataFrame({"hi_sep": wr_hi, "lo_sep": wr_lo}).dropna()

    ol_plays = pp[pp["lined_up_position"].isin(["T", "G", "C"]) & pp["pressure_allowed"].notna()].copy()
    ol_plays["pres_num"] = ol_plays["pressure_allowed"].astype(float)
    ol_hi = ol_plays[ol_plays["is_high_entropy"]].groupby("nfl_id")["pres_num"].mean()
    ol_lo = ol_plays[~ol_plays["is_high_entropy"]].groupby("nfl_id")["pres_num"].mean()
    ol_pair = pd.DataFrame({"hi_pres": ol_hi, "lo_pres": ol_lo}).dropna()

    dl_plays = pp[pp["lined_up_position"].isin(["DE", "DT", "NT", "EDGE", "OLB"])].dropna(subset=["player_get_off"])
    dl_blitz_getoff = dl_plays[dl_plays["blitzing"] == True]["player_get_off"].mean()  # noqa: E712
    dl_std_getoff = dl_plays[dl_plays["blitzing"] == False]["player_get_off"].mean()  # noqa: E712

    # Paired WR high-entropy vs low-entropy separation correlation with career snaps
    wr_pair_m = wr_pair.join(master.set_index("nfl_id")[["total_career_snaps", "draft_overall_pick", "flexibility_score", "ngs_athleticism_score"]])
    wr_pair_m["sep_chaos_delta"] = wr_pair_m["hi_sep"] - wr_pair_m["lo_sep"]

    summary: dict[str, Any] = {
        "schema": "gse_bdb2027_empirical_audit_v1",
        "total_prospects": int(len(players)),
        "qualified_50_snap_prospects": int(len(qualified)),
        "three_cone_opt_out_rate_pct": round(100.0 * float(combine_res["three_cone"].isna().mean()), 2),
        "short_shuttle_opt_out_rate_pct": round(100.0 * float(combine_res["short_shuttle"].isna().mean()), 2),
        "combine_tracking_player_coverage": int(player_kin["event_count"].notna().sum()),
        "flexibility_and_asymmetry": {
            "flexibility_mean": round(float(master["flexibility_score"].mean()), 2),
            "flexibility_std": round(float(master["flexibility_score"].std()), 2),
            "asymmetry_measured_n": int((master["bilateral_asymmetry_pct"] > 0).sum()),
            "asymmetry_elevated_gt10pct_n": int(len(asym_elev)),
            "corr_flexibility_vs_career_snaps_all": _safe_pearson(master["flexibility_score"], master["total_career_snaps"]),
            "corr_flex_pos_z_vs_career_snaps_all": _safe_pearson(master["flex_pos_z"], master["total_career_snaps"]),
            "corr_flexibility_vs_ngs_ath": _safe_pearson(master["flexibility_score"], master["ngs_athleticism_score"]),
            "corr_asym_vs_injury_weeks_out_qual": _safe_pearson(qualified["bilateral_asymmetry_pct"], qualified["injury_weeks_out"]),
        },
        "injury_hazard_and_types": {
            "cohort_nflverse_injury_rows": int(len(inj_cohort)),
            "injury_category_row_counts": inj_bucket_counts,
            "elevated_asym_gt10_lower_body_rate": round(float(asym_elev["any_lower_body_inj"].mean()), 4) if len(asym_elev) else None,
            "normal_asym_le10_lower_body_rate": round(float(asym_norm["any_lower_body_inj"].mean()), 4) if len(asym_norm) else None,
            "elevated_asym_mean_inj_weeks_out": round(float(asym_elev["injury_weeks_out"].mean()), 3) if len(asym_elev) else None,
            "normal_asym_mean_inj_weeks_out": round(float(asym_norm["injury_weeks_out"].mean()), 3) if len(asym_norm) else None,
            "corr_brake_pos_z_vs_knee_inj": _safe_pearson(qualified["brake_pos_z"], qualified["has_knee_inj"]),
            "corr_flex_pos_z_vs_hamstring_inj": _safe_pearson(qualified["flex_pos_z"], qualified["has_soft_tissue_inj"]),
            "corr_flex_pos_z_vs_inj_weeks_per_1k": _safe_pearson(qualified["flex_pos_z"], qualified["inj_weeks_per_1k_snaps"]),
            "corr_brake_pos_z_vs_inj_weeks_per_1k": _safe_pearson(qualified["brake_pos_z"], qualified["inj_weeks_per_1k_snaps"]),
        },
        "cognitive_entropy_on_field": {
            "player_play_rows": int(len(pp)),
            "high_entropy_rows": int(pp["is_high_entropy"].sum()),
            "wr_paired_n": int(len(wr_pair)),
            "wr_high_entropy_sep_mean_yds": round(float(wr_pair["hi_sep"].mean()), 4) if len(wr_pair) else None,
            "wr_low_entropy_sep_mean_yds": round(float(wr_pair["lo_sep"].mean()), 4) if len(wr_pair) else None,
            "wr_corr_sep_chaos_delta_vs_snaps": _safe_pearson(wr_pair_m["sep_chaos_delta"], wr_pair_m["total_career_snaps"]),
            "ol_paired_n": int(len(ol_pair)),
            "ol_high_entropy_pressure_rate": round(float(ol_pair["hi_pres"].mean()), 4) if len(ol_pair) else None,
            "ol_low_entropy_pressure_rate": round(float(ol_pair["lo_pres"].mean()), 4) if len(ol_pair) else None,
            "dl_blitz_getoff_mean_s": round(float(dl_blitz_getoff), 4) if pd.notna(dl_blitz_getoff) else None,
            "dl_nonblitz_getoff_mean_s": round(float(dl_std_getoff), 4) if pd.notna(dl_std_getoff) else None,
        },
    }
    if out_json is not None:
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run-bdb-audit", type=pathlib.Path, help="Path to isolated BDB 2027 scratch data folder")
    ap.add_argument("--out-json", type=pathlib.Path, help="Path to write aggregate audit JSON")
    args = ap.parse_args(argv)
    if args.run_bdb_audit:
        res = run_empirical_bdb2027_audit(args.run_bdb_audit, args.out_json)
        print(json.dumps(res, indent=2))
    else:
        ap.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
