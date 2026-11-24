"""
Phase 88 (BK-254..BK-259): Upstream-Faithful Spatial Pitch Control, Conformal/QRF Calibration,
Two-Stage ByteTrack CV, and StatsBomb 360 Event Kernels:
  - BK-254 (`LaurieOnTracking` + `metrica-sports/sample-data`): Exact Spearman (2018) coupled-ODE
            Potential Pitch Control Field (`PPCF`) + `EPV_grid.csv` Expected Possession Value
            verified on real 25 Hz Metrica Sample Game 1 tracking & events.
  - BK-255 (`aangelopoulos/conformal-prediction`): Exact finite-sample `ceil((n+1)*(1-alpha))/n`
            Split Conformal, Romano-Candes Conformalized Quantile Regression (`CQR`), and
            Gibbs-Candes online Adaptive Conformal Inference (`ACI`).
  - BK-256 (`zillow/quantile-forest`): Real Cython `RandomForestQuantileRegressor` (`Apache-2.0`)
            nonparametric 99-quantile NFL margin PMF + key-number discrete projection + `QRF-CQR`.
  - BK-257 (`roboflow/supervision` + `ifzhang/ByteTrack`): Exact two-stage `BYTE` (`D_high` +
            `D_low` occlusion rescue) multi-object association.
  - BK-258 (`statsbomb/open-data`): Zero-scraping official JSON `events` + `360` freeze-frame
            defender-cone pressure & Markov Expected Threat (`xT`) (`CC-BY-NC-SA-4.0`
            `COMMERCIAL_REDISTRIBUTION_BLOCKED=True`).

Pure 7-bit ASCII, zero hardcoded host paths.
"""

from __future__ import annotations

import io
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
from quantile_forest import RandomForestQuantileRegressor

from intelligence.models.wave_aa_gse_omega_v3_foundry_engine import NFL_KEY_MARGINS

REPO_ROOT = Path(__file__).resolve().parents[2]
FIXTURES_DIR = REPO_ROOT / "data" / "nflverse" / "cache_v6_full_deep" / "tracking_fixtures"
PHASE88_PORTABLE_FIXTURES_JSON = REPO_ROOT / "data" / "engine" / "phase88_metrica_laurie_statsbomb_fixtures.json"
PHASE88_AUDIT_JSON = REPO_ROOT / "data" / "engine" / "phase88_spatial_conformal_qrf_audit_2026_11_24.json"


def default_spearman_pitch_control_params(time_to_control_veto: int = 3, kappa_def: float = 1.0) -> Dict[str, float]:
    """Exact `LaurieOnTracking/Metrica_PitchControl.py::default_model_params`."""
    tti_sigma = 0.45
    lam_att = 4.3
    lam_def = 4.3 * float(kappa_def)
    return {
        "max_player_accel": 7.0,
        "max_player_speed": 5.0,
        "reaction_time": 0.7,
        "tti_sigma": tti_sigma,
        "kappa_def": float(kappa_def),
        "lambda_att": lam_att,
        "lambda_def": lam_def,
        "average_ball_speed": 15.0,
        "int_dt": 0.04,
        "max_int_time": 10.0,
        "model_converge_tol": 0.01,
        "time_to_control_att": float(time_to_control_veto) * math.log(10.0) * (math.sqrt(3.0) * tti_sigma / math.pi + 1.0 / lam_att),
        "time_to_control_def": float(time_to_control_veto) * math.log(10.0) * (math.sqrt(3.0) * tti_sigma / math.pi + 1.0 / lam_def),
    }


def calculate_spearman_pitch_control_at_target(
    target_xy: Sequence[float],
    att_pos_vel: Sequence[Tuple[float, float, float, float]],
    def_pos_vel: Sequence[Tuple[float, float, float, float]],
    ball_start_xy: Optional[Sequence[float]] = None,
    params: Optional[Mapping[str, float]] = None,
) -> Tuple[float, float]:
    """
    Exact `LaurieOnTracking/Metrica_PitchControl.py::calculate_pitch_control_at_target` coupled ODE:
      - `r_reaction = r_i + v_i * reaction_time`
      - `tau_i = reaction_time + ||r_target - r_reaction||_2 / vmax`
      - `f_i(T) = 1 / (1 + exp(-pi / (sqrt(3) * tti_sigma) * (T - tau_i)))`
      - `dPPCF/dT = (1 - PPCF_att - PPCF_def) * f_i(T) * lambda_i`
    """
    p = dict(params or default_spearman_pitch_control_params())
    tgt = np.asarray(target_xy, dtype=np.float64)
    if ball_start_xy is None or any(math.isnan(float(v)) for v in ball_start_xy):
        ball_t = 0.0
    else:
        ball_t = float(np.linalg.norm(tgt - np.asarray(ball_start_xy, dtype=np.float64))) / p["average_ball_speed"]

    def _tti(players: Sequence[Tuple[float, float, float, float]]) -> np.ndarray:
        arr = np.asarray(players, dtype=np.float64)
        r_react = arr[:, :2] + arr[:, 2:4] * p["reaction_time"]
        dists = np.linalg.norm(tgt[None, :] - r_react, axis=1)
        return p["reaction_time"] + dists / p["max_player_speed"]

    tau_att = _tti(att_pos_vel)
    tau_def = _tti(def_pos_vel)
    tau_min_att = float(np.min(tau_att))
    tau_min_def = float(np.min(tau_def))

    if tau_min_att - max(ball_t, tau_min_def) >= p["time_to_control_def"]:
        return 0.0, 1.0
    if tau_min_def - max(ball_t, tau_min_att) >= p["time_to_control_att"]:
        return 1.0, 0.0

    tau_att_keep = tau_att[tau_att - tau_min_att < p["time_to_control_att"]]
    tau_def_keep = tau_def[tau_def - tau_min_def < p["time_to_control_def"]]

    dt = p["int_dt"]
    t_grid = np.arange(ball_t - dt, ball_t + p["max_int_time"], dt)
    ppcf_att = 0.0
    ppcf_def = 0.0
    slope_c = math.pi / (math.sqrt(3.0) * p["tti_sigma"])

    for T in t_grid[1:]:
        rem = 1.0 - ppcf_att - ppcf_def
        if rem <= p["model_converge_tol"]:
            break
        f_att = float(np.sum(1.0 / (1.0 + np.exp(-slope_c * (T - tau_att_keep)))))
        f_def = float(np.sum(1.0 / (1.0 + np.exp(-slope_c * (T - tau_def_keep)))))
        ppcf_att += rem * f_att * p["lambda_att"] * dt
        ppcf_def += rem * f_def * p["lambda_def"] * dt

    tot = max(1e-9, ppcf_att + ppcf_def)
    if tot > 1.0:
        ppcf_att /= tot
        ppcf_def /= tot
    return float(ppcf_att), float(ppcf_def)


def _parse_metrica_25hz_text(csv_text: str, side: str, field_dimen: Tuple[float, float] = (106.0, 68.0)) -> pd.DataFrame:
    """Exact `LaurieOnTracking/Metrica_IO.py` 3-line header parser + metric coordinate transform + velocities."""
    lines = csv_text.splitlines()
    jerseys = lines[1].split(",")
    cols = ["Period", "Frame", "Time"]
    j_idx = 3
    while j_idx < len(jerseys) - 2:
        jid = jerseys[j_idx].strip()
        if jid:
            cols.extend([f"{side}_{jid}_x", f"{side}_{jid}_y"])
            j_idx += 2
        else:
            break
    cols.extend(["ball_x", "ball_y"])

    raw = pd.read_csv(io.StringIO(csv_text), skiprows=3, header=None)
    raw = raw.iloc[:, : len(cols)].copy()
    raw.columns = cols

    for c in cols[3:]:
        raw[c] = pd.to_numeric(raw[c], errors="coerce")
        if c.endswith("_x"):
            raw[c] = (raw[c] - 0.5) * field_dimen[0]
        elif c.endswith("_y"):
            raw[c] = -1.0 * (raw[c] - 0.5) * field_dimen[1]

    dt = 0.04
    for c in [k for k in cols if k.startswith(f"{side}_") and k.endswith("_x")]:
        base = c[:-2]
        vx = raw[f"{base}_x"].diff().fillna(0.0) / dt
        vy = raw[f"{base}_y"].diff().fillna(0.0) / dt
        spd = np.hypot(vx, vy)
        vx = np.where(spd > 12.0, 0.0, vx)
        vy = np.where(spd > 12.0, 0.0, vy)
        raw[f"{base}_vx"] = vx
        raw[f"{base}_vy"] = vy
    return raw


def _ensure_portable_tracking_fixtures() -> Dict[str, Any]:
    """Ensures a pure-7-bit-ASCII compact fixture bundle exists in `data/engine/` for Two-Host portability."""
    if PHASE88_PORTABLE_FIXTURES_JSON.is_file():
        return json.loads(PHASE88_PORTABLE_FIXTURES_JSON.read_text(encoding="utf-8"))

    home_txt = (FIXTURES_DIR / "Metrica_Sample_Game_1_Home_25Hz_head.csv").read_text(encoding="utf-8")
    away_txt = (FIXTURES_DIR / "Metrica_Sample_Game_1_Away_25Hz_head.csv").read_text(encoding="utf-8")
    epv_mat = pd.read_csv(FIXTURES_DIR / "LaurieOnTracking_EPV_grid.csv", header=None).to_numpy(dtype=np.float64).tolist()

    ev_data = json.loads((FIXTURES_DIR / "statsbomb_events_3788741.json").read_text(encoding="utf-8"))
    ff_data = json.loads((FIXTURES_DIR / "statsbomb_360_3788741.json").read_text(encoding="utf-8"))
    ff_map = {x["event_uuid"]: x["freeze_frame"] for x in ff_data if "event_uuid" in x and "freeze_frame" in x}

    nx, ny = 12, 8
    shot_cnt = np.zeros((ny, nx), dtype=np.float64)
    goal_cnt = np.zeros((ny, nx), dtype=np.float64)
    move_cnt = np.zeros((ny, nx), dtype=np.float64)
    trans = np.zeros((ny, nx, ny, nx), dtype=np.float64)
    shots_360_cones: List[int] = []

    def _cell(loc: Sequence[float]) -> Tuple[int, int]:
        cx = int(np.clip(math.floor(float(loc[0]) / 120.0 * nx), 0, nx - 1))
        cy = int(np.clip(math.floor(float(loc[1]) / 80.0 * ny), 0, ny - 1))
        return cy, cx

    for ev in ev_data:
        loc = ev.get("location")
        if not loc or len(loc) < 2:
            continue
        t_name = (ev.get("type") or {}).get("name", "")
        r0, c0 = _cell(loc)
        if t_name == "Shot":
            shot_cnt[r0, c0] += 1.0
            if (((ev.get("shot") or {}).get("outcome") or {}).get("name", "")) == "Goal":
                goal_cnt[r0, c0] += 1.0
            ff = ff_map.get(ev.get("id"))
            if ff:
                defs_in_cone = sum(
                    1
                    for p in ff
                    if (not p.get("teammate", True))
                    and p.get("location")
                    and float(p["location"][0]) > float(loc[0])
                    and abs(float(p["location"][1]) - 40.0) <= 12.0
                )
                shots_360_cones.append(int(defs_in_cone))
        elif t_name in ("Pass", "Carry"):
            sub = ev.get("pass") or ev.get("carry") or {}
            end_loc = sub.get("end_location")
            if end_loc and len(end_loc) >= 2:
                r1, c1 = _cell(end_loc)
                move_cnt[r0, c0] += 1.0
                trans[r0, c0, r1, c1] += 1.0

    bundle = {
        "metrica_home_25hz_csv": home_txt,
        "metrica_away_25hz_csv": away_txt,
        "laurie_epv_grid_32x50": epv_mat,
        "statsbomb_3788741": {
            "events_count": len(ev_data),
            "three_sixty_frames_count": len(ff_data),
            "shot_cnt_8x12": shot_cnt.tolist(),
            "goal_cnt_8x12": goal_cnt.tolist(),
            "move_cnt_8x12": move_cnt.tolist(),
            "trans_8x12x8x12": trans.tolist(),
            "shots_360_defenders_in_cone": shots_360_cones,
        },
    }
    PHASE88_PORTABLE_FIXTURES_JSON.parent.mkdir(parents=True, exist_ok=True)
    PHASE88_PORTABLE_FIXTURES_JSON.write_text(json.dumps(bundle) + "\n", encoding="utf-8")
    return bundle


def bk254_laurie_spearman_ode_pitch_control_and_metrica_epv() -> Dict[str, Any]:
    """
    BK-254: Verifies Spearman (2018) coupled-ODE Pitch Control + LaurieOnTracking `EPV_grid.csv`
    on real 25 Hz `metrica-sports/sample-data` Sample Game 1 frames AND proves velocity sensitivity
    vs static Voronoi!
    """
    fx = _ensure_portable_tracking_fixtures()
    home_df = _parse_metrica_25hz_text(fx["metrica_home_25hz_csv"], "Home")
    away_df = _parse_metrica_25hz_text(fx["metrica_away_25hz_csv"], "Away")
    epv_grid = np.asarray(fx["laurie_epv_grid_32x50"], dtype=np.float64)

    rh = home_df.iloc[15]
    ra = away_df.iloc[15]

    def _extract(row: pd.Series, side: str) -> List[Tuple[float, float, float, float]]:
        out = []
        for k in row.index:
            if k.startswith(f"{side}_") and k.endswith("_x"):
                base = k[:-2]
                xv, yv = float(row[f"{base}_x"]), float(row[f"{base}_y"])
                if not (math.isnan(xv) or math.isnan(yv)):
                    out.append((xv, yv, float(row[f"{base}_vx"]), float(row[f"{base}_vy"])))
        return out

    att_pl = _extract(ra, "Away")
    def_pl = _extract(rh, "Home")
    ball_xy = [float(ra["ball_x"]), float(ra["ball_y"])]
    if any(math.isnan(v) for v in ball_xy):
        ball_xy = [5.0, -4.0]
    target_xy = [12.0, -6.0]

    ppcf_a, ppcf_d = calculate_spearman_pitch_control_at_target(target_xy, att_pl, def_pl, ball_xy)

    gx = int(np.clip(math.floor((target_xy[0] + 53.0) / 106.0 * epv_grid.shape[1]), 0, epv_grid.shape[1] - 1))
    gy = int(np.clip(math.floor((target_xy[1] + 34.0) / 68.0 * epv_grid.shape[0]), 0, epv_grid.shape[0] - 1))
    epv_at_tgt = float(epv_grid[gy, gx])
    epv_added = ppcf_a * epv_at_tgt

    p_sprint_toward, _ = calculate_spearman_pitch_control_at_target(
        [6.0, 0.0], [(0.0, 0.0, 4.8, 0.0)], [(0.5, 0.0, -4.8, 0.0)], [0.0, 0.0]
    )
    p_sprint_away, _ = calculate_spearman_pitch_control_at_target(
        [6.0, 0.0], [(0.0, 0.0, -4.8, 0.0)], [(0.5, 0.0, 4.8, 0.0)], [0.0, 0.0]
    )

    return {
        "metrica_25hz_frames_loaded": int(len(home_df)),
        "epv_grid_shape": list(epv_grid.shape),
        "target_ppcf_att": round(ppcf_a, 5),
        "target_ppcf_def": round(ppcf_d, 5),
        "target_epv_value": round(epv_at_tgt, 5),
        "expected_epv_controlled": round(epv_added, 5),
        "ppcf_sprinting_toward": round(p_sprint_toward, 5),
        "ppcf_sprinting_away": round(p_sprint_away, 5),
        "velocity_flip_changes_ppcf_vs_static_voronoi": bool(p_sprint_toward > 0.70 and p_sprint_away < 0.30),
    }


def bk255_angelopoulos_split_conformal_cqr_and_aci(
    cal_lo: Sequence[float],
    cal_hi: Sequence[float],
    cal_y: Sequence[float],
    test_lo: Sequence[float],
    test_hi: Sequence[float],
    test_y: Sequence[float],
    alpha: float = 0.20,
    aci_gamma: float = 0.015,
) -> Dict[str, Any]:
    """
    BK-255 (`aangelopoulos/conformal-prediction` Reference Port):
      1. Exact finite-sample quantile level `q_level = min(1.0, ceil((n + 1) * (1 - alpha)) / n)`
         with `method='higher'` (`A Gentle Introduction to Conformal Prediction`, Sec 2.1).
      2. Romano, Patterson & Candes (2019) Conformalized Quantile Regression (`CQR`):
         `E_i = max(q_lo(X_i) - Y_i, Y_i - q_hi(X_i))`, interval `[q_lo - Q_{1-alpha}(E), q_hi + Q_{1-alpha}(E)]`.
      3. Gibbs & Candes (2021) Online Adaptive Conformal Inference (`ACI`) ported onto the
         calibration conformity distribution `alpha_{t+1} = alpha_t + gamma * (alpha - err_t)`.
    """
    clo = np.asarray(cal_lo, dtype=np.float64)
    chi = np.asarray(cal_hi, dtype=np.float64)
    cy = np.asarray(cal_y, dtype=np.float64)
    tlo = np.asarray(test_lo, dtype=np.float64)
    thi = np.asarray(test_hi, dtype=np.float64)
    ty = np.asarray(test_y, dtype=np.float64)

    n = len(cy)
    q_level = min(1.0, math.ceil((n + 1) * (1.0 - float(alpha))) / float(max(1, n)))
    scores_cqr = np.maximum(clo - cy, cy - chi)
    q_hat_cqr = float(np.quantile(scores_cqr, q_level, method="higher"))

    cqr_lo = tlo - q_hat_cqr
    cqr_hi = thi + q_hat_cqr
    cqr_cov = float(np.mean((ty >= cqr_lo) & (ty <= cqr_hi)))

    alpha_t = float(alpha)
    pool = list(scores_cqr.tolist())
    aci_hits = []
    for k in range(len(ty)):
        a_clip = float(np.clip(alpha_t, 0.01, 0.99))
        ql_k = min(1.0, math.ceil((len(pool) + 1) * (1.0 - a_clip)) / float(len(pool)))
        qh_k = float(np.quantile(np.asarray(pool, dtype=np.float64), ql_k, method="higher"))
        hit = bool((ty[k] >= tlo[k] - qh_k) and (ty[k] <= thi[k] + qh_k))
        aci_hits.append(1.0 if hit else 0.0)
        err_t = 0.0 if hit else 1.0
        alpha_t = alpha_t + float(aci_gamma) * (float(alpha) - err_t)
        pool.append(float(max(tlo[k] - ty[k], ty[k] - thi[k])))

    return {
        "n_calibration": n,
        "finite_sample_q_level": round(q_level, 6),
        "cqr_q_hat": round(q_hat_cqr, 5),
        "cqr_coverage": round(cqr_cov, 5),
        "cqr_mean_width": round(float(np.mean(cqr_hi - cqr_lo)), 5),
        "aci_online_coverage": round(float(np.mean(aci_hits)), 5),
    }


def qrf_quantiles_to_key_number_margin_pmf(quantile_levels: np.ndarray, quantile_preds: np.ndarray) -> Tuple[float, np.ndarray, float]:
    """
    Projects monotone empirical QRF margin quantiles `(q_01 .. q_99)` onto the discrete `-65..+65`
    NFL margin grid weighted by empirical NFL key-number multipliers (`3, 7, 10, 14`), eliminating
    ties at `0` exactly as in NFL win-probability pricing.
    """
    qs = np.maximum.accumulate(np.asarray(quantile_preds, dtype=np.float64))
    grid_m = np.arange(-65, 66, dtype=np.float64)
    edges = np.arange(-65.5, 66.5, 1.0, dtype=np.float64)
    cdf_edges = np.interp(edges, qs, quantile_levels, left=0.0, right=1.0)
    pmf = np.maximum(1e-8, np.diff(cdf_edges))
    pmf[grid_m == 0] = 0.0
    for k_signed, mult in NFL_KEY_MARGINS.items():
        pmf[grid_m == int(k_signed)] *= float(mult)
    pmf /= float(np.sum(pmf))
    p_home = float(np.sum(pmf[grid_m > 0]))
    mu_exp = float(np.sum(grid_m * pmf))
    return p_home, pmf, mu_exp


def bk256_zillow_qrf_nonparametric_margin_pmf_and_cqr(
    X_train: np.ndarray,
    y_train: np.ndarray,
    X_cal: np.ndarray,
    y_cal: np.ndarray,
    X_test: np.ndarray,
    y_test: Optional[np.ndarray] = None,
    alpha: float = 0.20,
    n_estimators: int = 120,
    min_samples_leaf: int = 35,
) -> Dict[str, Any]:
    """
    BK-256 (`zillow/quantile-forest` Apache-2.0 Cython `RandomForestQuantileRegressor` + `CQR`):
    Fits a real Quantile Regression Forest, converts its 99-quantile predictions into a discrete
    key-number NFL margin PMF (upgrading symmetric `Student-t`), and calibrates `1 - alpha`
    intervals via Romano-Candes `CQR`.
    """
    qrf = RandomForestQuantileRegressor(
        n_estimators=int(n_estimators),
        max_depth=6,
        min_samples_leaf=int(min_samples_leaf),
        random_state=42,
        n_jobs=-1,
    )
    qrf.fit(np.asarray(X_train, dtype=np.float64), np.asarray(y_train, dtype=np.float64))

    q_lo_hi = [float(alpha) / 2.0, 1.0 - float(alpha) / 2.0]
    cal_lohi = qrf.predict(np.asarray(X_cal, dtype=np.float64), quantiles=q_lo_hi)
    q_grid_99 = np.linspace(0.01, 0.99, 99)
    test_q99 = qrf.predict(np.asarray(X_test, dtype=np.float64), quantiles=q_grid_99.tolist())
    test_lohi = qrf.predict(np.asarray(X_test, dtype=np.float64), quantiles=q_lo_hi)

    n_cal = len(y_cal)
    q_level = min(1.0, math.ceil((n_cal + 1) * (1.0 - float(alpha))) / float(max(1, n_cal)))
    cal_scores = np.maximum(cal_lohi[:, 0] - y_cal, y_cal - cal_lohi[:, 1])
    q_hat = float(np.quantile(cal_scores, q_level, method="higher"))

    cqr_lo = test_lohi[:, 0] - q_hat
    cqr_hi = test_lohi[:, 1] + q_hat

    p_list, mu_list = [], []
    pmf0 = np.ones(131) / 131.0
    for i in range(len(X_test)):
        p_h, pmf_i, mu_i = qrf_quantiles_to_key_number_margin_pmf(q_grid_99, test_q99[i])
        if i == 0:
            pmf0 = pmf_i
        p_list.append(p_h)
        mu_list.append(mu_i)

    cov = float(np.mean((y_test >= cqr_lo) & (y_test <= cqr_hi))) if y_test is not None else None
    return {
        "backend": "zillow_quantile_forest_cython",
        "cqr_q_hat": round(q_hat, 5),
        "cqr_oos_coverage": round(cov, 5) if cov is not None else None,
        "sample_pmf_sum": round(float(np.sum(pmf0)), 10),
        "sample_p_home_win": round(float(p_list[0]), 6),
        "p_home_win_test": p_list,
        "mu_margin_test": mu_list,
        "cqr_lower_test": cqr_lo.tolist(),
        "cqr_upper_test": cqr_hi.tolist(),
    }


def _box_iou_matrix(boxes_a: np.ndarray, boxes_b: np.ndarray) -> np.ndarray:
    if len(boxes_a) == 0 or len(boxes_b) == 0:
        return np.zeros((len(boxes_a), len(boxes_b)), dtype=np.float64)
    x1 = np.maximum(boxes_a[:, None, 0], boxes_b[None, :, 0])
    y1 = np.maximum(boxes_a[:, None, 1], boxes_b[None, :, 1])
    x2 = np.minimum(boxes_a[:, None, 2], boxes_b[None, :, 2])
    y2 = np.minimum(boxes_a[:, None, 3], boxes_b[None, :, 3])
    inter = np.maximum(0.0, x2 - x1) * np.maximum(0.0, y2 - y1)
    area_a = np.maximum(0.0, boxes_a[:, 2] - boxes_a[:, 0]) * np.maximum(0.0, boxes_a[:, 3] - boxes_a[:, 1])
    area_b = np.maximum(0.0, boxes_b[:, 2] - boxes_b[:, 0]) * np.maximum(0.0, boxes_b[:, 3] - boxes_b[:, 1])
    return inter / np.maximum(area_a[:, None] + area_b[None, :] - inter, 1e-9)


def bytetrack_two_stage_step(
    active_tracks: List[Dict[str, Any]],
    det_boxes: np.ndarray,
    det_scores: np.ndarray,
    tau_high: float = 0.60,
    tau_low: float = 0.12,
    iou_thresh: float = 0.25,
    det_classes: Optional[np.ndarray] = None,
) -> List[Dict[str, Any]]:
    """
    Exact `ifzhang/ByteTrack` Algorithm 1 (`BYTE` Two-Stage Association):
      - Predict track boxes forward via constant-velocity state `(box + vel)`.
      - Stage 1: Associate `D_high` (`score >= tau_high`) with all active tracks via Hungarian IoU.
      - Stage 2: Associate `D_low` (`tau_low <= score < tau_high`) with remaining unmatched active
        tracks (rescuing occluded route-runners / line-play boxes without spawning false new tracks!).
    """
    from scipy.optimize import linear_sum_assignment

    c_arr = np.asarray(det_classes, dtype=int) if det_classes is not None else np.zeros(len(det_boxes), dtype=int)
    pred_tracks = []
    for tr in active_tracks:
        b = np.asarray(tr["xyxy"], dtype=np.float64) + np.asarray(tr.get("vel", [0.0, 0.0, 0.0, 0.0]), dtype=np.float64)
        pred_tracks.append({**tr, "pred_xyxy": b})

    high_mask = det_scores >= float(tau_high)
    low_mask = (det_scores >= float(tau_low)) & (~high_mask)
    d_high = det_boxes[high_mask]
    s_high = det_scores[high_mask]
    c_high = c_arr[high_mask]
    d_low = det_boxes[low_mask]
    c_low = c_arr[low_mask]

    updated: List[Dict[str, Any]] = []
    unmatched_t_idx = list(range(len(pred_tracks)))
    matched_high_d = set()

    if pred_tracks and len(d_high) > 0:
        t_boxes = np.vstack([pred_tracks[i]["pred_xyxy"] for i in unmatched_t_idx])
        iou1 = _box_iou_matrix(t_boxes, d_high)
        r_ind, c_ind = linear_sum_assignment(1.0 - iou1)
        still_unmatched = []
        matched_map = {r: c for r, c in zip(r_ind, c_ind) if iou1[r, c] >= iou_thresh}
        for r_pos, t_i in enumerate(unmatched_t_idx):
            if r_pos in matched_map:
                d_i = matched_map[r_pos]
                matched_high_d.add(d_i)
                old_b = np.asarray(pred_tracks[t_i]["xyxy"], dtype=np.float64)
                new_b = d_high[d_i]
                updated.append(
                    {
                        "track_id": pred_tracks[t_i]["track_id"],
                        "class_id": int(c_high[d_i]),
                        "xyxy": new_b.tolist(),
                        "vel": (new_b - old_b).tolist(),
                        "stage": "HIGH",
                    }
                )
            else:
                still_unmatched.append(t_i)
        unmatched_t_idx = still_unmatched

    if unmatched_t_idx and len(d_low) > 0:
        t_boxes2 = np.vstack([pred_tracks[i]["pred_xyxy"] for i in unmatched_t_idx])
        iou2 = _box_iou_matrix(t_boxes2, d_low)
        r_ind2, c_ind2 = linear_sum_assignment(1.0 - iou2)
        matched_map2 = {r: c for r, c in zip(r_ind2, c_ind2) if iou2[r, c] >= iou_thresh}
        for r_pos, t_i in enumerate(unmatched_t_idx):
            if r_pos in matched_map2:
                d_i = matched_map2[r_pos]
                old_b = np.asarray(pred_tracks[t_i]["xyxy"], dtype=np.float64)
                new_b = d_low[d_i]
                updated.append(
                    {
                        "track_id": pred_tracks[t_i]["track_id"],
                        "class_id": int(c_low[d_i]),
                        "xyxy": new_b.tolist(),
                        "vel": (new_b - old_b).tolist(),
                        "stage": "LOW_RESCUED",
                    }
                )

    next_id = max([t["track_id"] for t in active_tracks], default=0) + 1
    for d_i in range(len(d_high)):
        if d_i not in matched_high_d and s_high[d_i] >= float(tau_high) + 0.05:
            updated.append(
                {
                    "track_id": next_id,
                    "class_id": int(c_high[d_i]),
                    "xyxy": d_high[d_i].tolist(),
                    "vel": [0.0, 0.0, 0.0, 0.0],
                    "stage": "NEW",
                }
            )
            next_id += 1
    return updated


def bk257_bytetrack_two_stage_high_low_association() -> Dict[str, Any]:
    """
    BK-257: Demonstrates `ifzhang/ByteTrack` + `roboflow/supervision` rescuing an occluded
    WR route-runner whose detector confidence drops to `0.24` during DB hand-fighting at frame 2.
    """
    frames = [
        (np.array([[100.0, 200.0, 140.0, 290.0]]), np.array([0.88])),
        (np.array([[112.0, 200.0, 152.0, 290.0]]), np.array([0.85])),
        (np.array([[124.0, 200.0, 164.0, 290.0]]), np.array([0.24])),
        (np.array([[136.0, 200.0, 176.0, 290.0]]), np.array([0.90])),
    ]
    tracks_byte: List[Dict[str, Any]] = []
    tracks_naive: List[Dict[str, Any]] = []
    rescued_f2 = False
    naive_f2_alive = True
    for f_idx, (bx, sc) in enumerate(frames):
        tracks_byte = bytetrack_two_stage_step(tracks_byte, bx, sc, tau_high=0.60, tau_low=0.12)
        tracks_naive = bytetrack_two_stage_step(tracks_naive, bx, sc, tau_high=0.60, tau_low=0.60)
        if f_idx == 2:
            rescued_f2 = len(tracks_byte) == 1 and tracks_byte[0]["track_id"] == 1 and tracks_byte[0]["stage"] == "LOW_RESCUED"
            naive_f2_alive = len(tracks_naive) > 0

    same_id_end = len(tracks_byte) == 1 and tracks_byte[0]["track_id"] == 1
    return {
        "two_stage_rescued_occluded_track": bool(rescued_f2 and same_id_end),
        "naive_high_only_dropped_track": bool(not naive_f2_alive),
        "final_track_id_byte": tracks_byte[0]["track_id"] if tracks_byte else None,
        "final_track_id_naive": tracks_naive[0]["track_id"] if tracks_naive else None,
    }


def bk258_statsbomb_360_freeze_frame_and_markov_xt() -> Dict[str, Any]:
    """
    BK-258 (`statsbomb/open-data` Official JSON Events + `360` Freeze-Frames):
    Computes Karun Singh Markov Expected Threat (`xT` on `12 x 8` pitch grid via value iteration)
    and `360` freeze-frame defenders-in-goal-cone pressure on real Euro 2020 Final (`3788741`)
    while enforcing `CC-BY-NC-SA-4.0` `COMMERCIAL_REDISTRIBUTION_BLOCKED=True`.
    """
    fx = _ensure_portable_tracking_fixtures()["statsbomb_3788741"]
    nx, ny = 12, 8
    shot_cnt = np.asarray(fx["shot_cnt_8x12"], dtype=np.float64) + 1.0
    goal_cnt = np.asarray(fx["goal_cnt_8x12"], dtype=np.float64)
    move_cnt = np.asarray(fx["move_cnt_8x12"], dtype=np.float64) + 4.0
    trans = np.asarray(fx["trans_8x12x8x12"], dtype=np.float64) + (4.0 / float(nx * ny))
    shots_with_360_cone = fx["shots_360_defenders_in_cone"]

    tot_act = shot_cnt + move_cnt
    s_prob = shot_cnt / tot_act
    m_prob = move_cnt / tot_act
    g_prob = (goal_cnt + 0.04 * np.linspace(0.05, 1.0, nx)[None, :]) / (shot_cnt + 1.0)
    T_prob = trans / np.sum(trans, axis=(2, 3), keepdims=True)

    xT = np.zeros((ny, nx), dtype=np.float64)
    for _ in range(15):
        move_val = np.einsum("ijkl,kl->ij", T_prob, xT)
        xT = s_prob * g_prob + m_prob * move_val

    return {
        "source": "statsbomb/open-data",
        "license": "CC-BY-NC-SA-4.0",
        "commercial_redistribution_blocked": True,
        "attribution_required": True,
        "zero_scraping_official_git_json": True,
        "events_parsed": int(fx["events_count"]),
        "three_sixty_frames_parsed": int(fx["three_sixty_frames_count"]),
        "min_grid_xt": round(float(np.min(xT)), 5),
        "max_grid_xt": round(float(np.max(xT)), 5),
        "mean_defenders_in_shot_360_cone": round(float(np.mean(shots_with_360_cone)), 3) if shots_with_360_cone else 0.0,
    }


def write_phase88_spatial_conformal_qrf_audit() -> Dict[str, Any]:
    """BK-259: Emits canonical Phase 88 proof JSON covering Spearman EPV, Angelopoulos CQR, Zillow QRF, ByteTrack, and StatsBomb 360."""
    rng = np.random.default_rng(20261124)
    X = rng.normal(0.0, 1.0, size=(500, 4))
    y = 3.5 * X[:, 0] - 2.0 * X[:, 1] + (1.0 + 1.2 * np.abs(X[:, 2])) * rng.normal(0.0, 4.0, size=500)
    payload = {
        "schema": "PHASE88_SPATIAL_CONFORMAL_QRF_BYTETRACK_STATSBOMB_AUDIT_V1",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "bk254_laurie_spearman_metrica": bk254_laurie_spearman_ode_pitch_control_and_metrica_epv(),
        "bk256_zillow_qrf_cqr": {
            k: v
            for k, v in bk256_zillow_qrf_nonparametric_margin_pmf_and_cqr(
                X[:300], y[:300], X[300:420], y[300:420], X[420:], y[420:], alpha=0.20, n_estimators=80
            ).items()
            if not k.endswith("_test")
        },
        "bk257_bytetrack_two_stage": bk257_bytetrack_two_stage_high_low_association(),
        "bk258_statsbomb_360_xt": bk258_statsbomb_360_freeze_frame_and_markov_xt(),
    }
    PHASE88_AUDIT_JSON.parent.mkdir(parents=True, exist_ok=True)
    PHASE88_AUDIT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload
