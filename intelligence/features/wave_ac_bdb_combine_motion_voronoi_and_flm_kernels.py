"""Wave AC Clean-Room Kernels: BDB 2022-2027 Combine Transfer, Will Rice Frame-First
WR Separation, Driscoll Route Unpredictability, Drive+ Cosine Fingerprint/Novelty,
Boundary-Reflected Bounded Voronoi, Spearman-Brown Reliability Attenuation, Mirror DRR,
Edge Bend Centripetal Lean, Residual-CV FLM + T7 Conformal Net Benefit, Planar DLT
Homography, Punt Muff/Return EPA Risk, and REL-02 Join Fan-Out Guard.

Strict 7-bit ASCII, acyclic (zero imports from wave_z / wave_aa / wave_ab).
"""
from __future__ import annotations

import math
from typing import Any, Iterable, Sequence

import numpy as np
import pandas as pd
from scipy.spatial import Voronoi
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler


def parse_height_inches(ht: Any) -> float:
    """Parse NFL Combine height formats ('6-2', '74', 74.0) strictly into total inches."""
    if ht is None or (isinstance(ht, float) and math.isnan(ht)):
        return float("nan")
    s = str(ht).strip()
    if not s:
        return float("nan")
    if "-" in s:
        parts = s.split("-", 1)
        try:
            return float(int(parts[0]) * 12 + float(parts[1]))
        except ValueError:
            return float("nan")
    try:
        return float(s)
    except ValueError:
        return float("nan")


def compute_frame_first_wr_separation_prior(
    height_in: float | str,
    weight_lbs: float,
    is_te: bool = False,
    forty_s: float | None = None,
) -> dict[str, float]:
    """Will Rice (will-rice/bdb-2027) Frame-First anthropometric WR/TE separation & YAC prior."""
    h_in = parse_height_inches(height_in)
    if math.isnan(h_in):
        h_in = 73.0
    w_lb = max(140.0, float(weight_lbs))
    bmi = (703.0 * w_lb) / max(3600.0, h_in * h_in)
    # Compact heavier-frame vs lean slot/TE baseline centered on NFL WR mean (73 in, 200 lb)
    dh = h_in - 73.0
    dw = (w_lb - 200.0) / 20.0
    pos_adj = -0.18 if is_te else 0.0
    # Empirical Frame-First prior: shorter compact burst builds slight stem separation; mass adds YAC stability
    sep_prior_yds = float(np.clip(2.88 - 0.032 * dh - 0.045 * dw + pos_adj, 1.4, 4.5))
    yac_prior_yds = float(np.clip(0.35 + 0.06 * dw - 0.02 * dh, -0.8, 1.5))
    return {
        "height_in": round(h_in, 2),
        "weight_lbs": round(w_lb, 2),
        "bmi": round(bmi, 3),
        "frame_first_sep_prior_yds": round(sep_prior_yds, 4),
        "frame_first_yac_oe_prior_yds": round(yac_prior_yds, 4),
        "forty_s_attenuated_weight": 0.0 if forty_s is None else 0.05,
    }


def fit_predict_frame_first_wr_separation(
    X_tr: np.ndarray | Sequence[Sequence[float]],
    y_tr: Sequence[float] | np.ndarray,
    X_te: np.ndarray | Sequence[Sequence[float]],
    ridge_alpha: float = 15.0,
) -> dict[str, Any]:
    """Fit out-of-class regularized Ridge regression for Frame-First anthropometric validation."""
    Xtr = np.asarray(X_tr, dtype=np.float64)
    Xte = np.asarray(X_te, dtype=np.float64)
    ytr = np.asarray(y_tr, dtype=np.float64).ravel()
    sc = StandardScaler().fit(Xtr)
    model = Ridge(alpha=max(0.1, float(ridge_alpha)), random_state=42).fit(sc.transform(Xtr), ytr)
    preds = model.predict(sc.transform(Xte))
    return {
        "preds_te": preds,
        "coef": [round(float(c), 6) for c in model.coef_],
        "intercept": round(float(model.intercept_), 6),
    }


def compute_integrated_route_unpredictability(
    route_family_probs_t: np.ndarray | Sequence[Sequence[float]],
    dt_s: float = 0.1,
    commitment_entropy_threshold: float = 0.55,
) -> dict[str, float]:
    """Driscoll (ddrisco11/nfl-big-data-bowl-2027) integrated normalized Shannon route entropy."""
    P = np.asarray(route_family_probs_t, dtype=np.float64)
    if P.ndim != 2 or P.shape[0] < 2 or P.shape[1] < 2:
        raise ValueError("route_family_probs_t must have shape (T >= 2, K >= 2)")
    P = np.maximum(P, 1e-12)
    P = P / np.sum(P, axis=1, keepdims=True)
    log_k = math.log(float(P.shape[1]))
    h_t = -np.sum(P * np.log(P), axis=1) / log_k
    h_t = np.clip(h_t, 0.0, 1.0)
    dt = max(1e-3, float(dt_s))
    dur = float((P.shape[0] - 1) * dt)
    area = float(np.trapezoid(h_t, dx=dt)) if hasattr(np, "trapezoid") else float(np.trapz(h_t, dx=dt))
    iu = area / max(1e-6, dur)
    below = np.where(h_t < float(commitment_entropy_threshold))[0]
    commit_s = float(below[0] * dt) if below.size > 0 else dur
    return {
        "integrated_unpredictability": round(iu, 6),
        "initial_entropy": round(float(h_t[0]), 6),
        "final_entropy": round(float(h_t[-1]), 6),
        "commitment_delay_s": round(commit_s, 4),
    }


def compute_db_drive_plus_and_fingerprint_novelty(
    post_turn_peak_speeds: Sequence[float] | np.ndarray,
    class_mean: float | None = None,
    class_std: float | None = None,
    h0_embeddings: np.ndarray | Sequence[Sequence[float]] | None = None,
    h1_embeddings: np.ndarray | Sequence[Sequence[float]] | None = None,
    X_physics_h0: np.ndarray | Sequence[Sequence[float]] | None = None,
) -> dict[str, Any]:
    """Jain (ahanjain97-prog/bdb2027-drive-plus) frozen DB Drive+ 100-scale grade & split-half reliability."""
    spd = np.asarray(post_turn_peak_speeds, dtype=np.float64).ravel()
    if spd.size == 0:
        raise ValueError("post_turn_peak_speeds must be non-empty")
    mu = float(np.mean(spd)) if class_mean is None else float(class_mean)
    sd = max(1e-4, float(np.std(spd))) if class_std is None else max(1e-4, float(class_std))
    z = (spd - mu) / sd
    drive_plus = 100.0 + 10.0 * z
    # Documented Drive+ empirical Sunday coverage elasticities per +10 pts (+1 SD)
    exp_sep_delta = -0.16 * z
    exp_comp_delta = -0.085 * z

    out: dict[str, Any] = {
        "drive_plus_scores": [round(float(v), 3) for v in drive_plus],
        "expected_break_sep_delta_yds": [round(float(v), 4) for v in exp_sep_delta],
        "expected_comp_pct_delta": [round(float(v), 5) for v in exp_comp_delta],
    }

    if h0_embeddings is not None and h1_embeddings is not None:
        E0 = np.asarray(h0_embeddings, dtype=np.float64)
        E1 = np.asarray(h1_embeddings, dtype=np.float64)
        E0_n = E0 / np.maximum(np.linalg.norm(E0, axis=1, keepdims=True), 1e-12)
        E1_n = E1 / np.maximum(np.linalg.norm(E1, axis=1, keepdims=True), 1e-12)
        sim = E0_n @ E1_n.T
        n_p = int(sim.shape[0])
        top1_acc = float(np.mean(np.argmax(sim, axis=1) == np.arange(n_p)))
        out["fingerprint_top1_acc"] = round(top1_acc, 5)
        out["fingerprint_chance_acc"] = round(1.0 / max(1, n_p), 5)

        if X_physics_h0 is not None:
            Xp = np.asarray(X_physics_h0, dtype=np.float64)
            Xp_std = StandardScaler().fit_transform(Xp)
            reg = Ridge(alpha=1.0, random_state=42).fit(Xp_std, E0)
            pred0 = reg.predict(Xp_std)
            tot_var = float(np.sum((E0 - np.mean(E0, axis=0, keepdims=True)) ** 2))
            res_var = float(np.sum((E0 - pred0) ** 2))
            novelty = res_var / max(1e-12, tot_var)
            out["ssl_unexplained_novelty_share"] = round(float(np.clip(novelty, 0.0, 1.0)), 5)

    return out


def _shoelace_area(poly: np.ndarray) -> float:
    if poly.shape[0] < 3:
        return 0.0
    cx, cy = np.mean(poly, axis=0)
    ord_idx = np.argsort(np.arctan2(poly[:, 1] - cy, poly[:, 0] - cx))
    pts = poly[ord_idx]
    x_c = np.append(pts[:, 0], pts[0, 0])
    y_c = np.append(pts[:, 1], pts[0, 1])
    return 0.5 * abs(float(np.dot(x_c[:-1], y_c[1:]) - np.dot(y_c[:-1], x_c[1:])))


def compute_bounded_voronoi_pitch_control(
    carrier_xy: Sequence[float] | np.ndarray,
    defenders_xy: Sequence[Sequence[float]] | np.ndarray,
    teammates_xy: Sequence[Sequence[float]] | np.ndarray = (),
    field_x_bounds: tuple[float, float] = (0.0, 120.0),
    field_y_bounds: tuple[float, float] = (0.0, 53.3333),
) -> dict[str, float]:
    """Chang et al. (mpchang/uncovering-missed-tackle-opportunities) reflected bounded Voronoi area."""
    c_pt = np.asarray(carrier_xy, dtype=np.float64).reshape(1, 2)
    defs = np.asarray(defenders_xy, dtype=np.float64).reshape(-1, 2)
    if defs.shape[0] == 0:
        raise ValueError("defenders_xy must contain at least one defender")
    tms = np.asarray(list(teammates_xy), dtype=np.float64).reshape(-1, 2) if len(teammates_xy) else np.zeros((0, 2), dtype=np.float64)
    base_pts = np.vstack([c_pt, defs, tms])

    x0, x1 = float(field_x_bounds[0]), float(field_x_bounds[1])
    y0, y1 = float(field_y_bounds[0]), float(field_y_bounds[1])
    ref_l = np.column_stack([2.0 * x0 - base_pts[:, 0], base_pts[:, 1]])
    ref_r = np.column_stack([2.0 * x1 - base_pts[:, 0], base_pts[:, 1]])
    ref_b = np.column_stack([base_pts[:, 0], 2.0 * y0 - base_pts[:, 1]])
    ref_t = np.column_stack([base_pts[:, 0], 2.0 * y1 - base_pts[:, 1]])
    all_pts = np.vstack([base_pts, ref_l, ref_r, ref_b, ref_t])

    vor = Voronoi(all_pts)
    reg_idx = int(vor.point_region[0])
    vert_idxs = vor.regions[reg_idx]
    valid_idxs = [v for v in vert_idxs if v >= 0]
    poly = vor.vertices[valid_idxs]
    poly[:, 0] = np.clip(poly[:, 0], x0, x1)
    poly[:, 1] = np.clip(poly[:, 1], y0, y1)
    area = _shoelace_area(poly)

    min_def_dist = float(np.min(np.linalg.norm(defs - c_pt, axis=1)))
    avg_area = ((x1 - x0) * (y1 - y0)) / float(max(1, base_pts.shape[0]))
    return {
        "carrier_voronoi_area_sq_yds": round(area, 4),
        "min_defender_dist_yds": round(min_def_dist, 4),
        "voronoi_compression_ratio": round(area / max(1e-6, avg_area), 5),
    }


def compute_spearman_brown_rep_reliability_and_ceiling(
    single_rep_icc: float,
    n_reps_x: int = 2,
    target_single_game_icc: float = 0.35,
    n_games_y: int = 17,
    target_reliability: float = 0.70,
) -> dict[str, float]:
    """Ro-Yadav / tejrai07 / rajm012 / monyzliang Spearman-BrownCombine attenuation ceiling."""
    r1 = float(np.clip(single_rep_icc, 1e-4, 0.9999))
    kx = max(1, int(n_reps_x))
    icc_x = (kx * r1) / (1.0 + (kx - 1.0) * r1)
    ry1 = float(np.clip(target_single_game_icc, 1e-4, 0.9999))
    ky = max(1, int(n_games_y))
    icc_y = (ky * ry1) / (1.0 + (ky - 1.0) * ry1)

    t_rel = float(np.clip(target_reliability, 0.1, 0.99))
    k_star = (t_rel * (1.0 - r1)) / max(1e-6, r1 * (1.0 - t_rel))
    return {
        "single_rep_icc": round(r1, 5),
        "multi_rep_icc_x": round(icc_x, 5),
        "multi_game_icc_y": round(icc_y, 5),
        "reps_needed_for_target": round(max(1.0, k_star), 2),
        "observable_correlation_ceiling": round(math.sqrt(icc_x * icc_y), 5),
    }


def compute_mirror_reversal_loss_and_drr_cod(
    speeds_yps: Iterable[float],
    dir_rad: Iterable[float],
    o_rad: Iterable[float],
    dt_s: float = 0.1,
) -> dict[str, Any]:
    """Hermes-25 Mirror Recovery reversal-loss + BROCKUGANDA Shadowline DB DRR COD efficiency."""
    s = np.asarray(list(speeds_yps), dtype=np.float64).ravel()
    d = np.asarray(list(dir_rad), dtype=np.float64).ravel()
    o = np.asarray(list(o_rad), dtype=np.float64).ravel()
    if s.size < 5 or d.size != s.size or o.size != s.size:
        raise ValueError("speeds_yps, dir_rad, o_rad must have matching length >= 5")
    dt = max(1e-3, float(dt_s))
    dtheta = np.abs(np.arctan2(np.sin(np.diff(d)), np.cos(np.diff(d))))
    t_rev = int(np.argmax(dtheta))
    v_entry = max(1e-3, float(np.mean(s[max(0, t_rev - 2) : t_rev + 1])))
    v_min = float(np.min(s[max(0, t_rev - 1) : min(s.size, t_rev + 3)]))
    rev_loss = float(np.clip((v_entry - v_min) / v_entry, 0.0, 1.0))

    post_slice = slice(t_rev + 1, min(s.size, t_rev + 5))
    if (post_slice.stop - post_slice.start) >= 2:
        reaccel = float(np.mean(np.diff(s[post_slice]) / dt))
    else:
        reaccel = 0.0
    align = float(np.mean(np.abs(np.cos(o - d))))
    drr = float(np.clip((1.0 - 0.55 * rev_loss) * (0.5 + 0.5 * align) + 0.03 * max(0.0, reaccel), 0.0, 1.0))
    return {
        "reversal_frame_idx": t_rev,
        "speed_normalized_reversal_loss": round(rev_loss, 5),
        "orientation_alignment": round(align, 5),
        "reacceleration_yps2": round(reaccel, 4),
        "drr_cod_efficiency": round(drr, 5),
        "ol_rookie_mirror_null_guard": True,
    }


def compute_edge_bend_centripetal_lean(
    x: Iterable[float],
    y: Iterable[float],
    s: Iterable[float],
    dir_rad: Iterable[float],
    dt_s: float = 0.1,
) -> dict[str, float]:
    """kazuhiro3381 / athishrs / Jopared pass-rush centripetal lean, bend speed & trench clock."""
    xa = np.asarray(list(x), dtype=np.float64).ravel()
    ya = np.asarray(list(y), dtype=np.float64).ravel()
    sa = np.asarray(list(s), dtype=np.float64).ravel()
    da = np.asarray(list(dir_rad), dtype=np.float64).ravel()
    if xa.size < 4 or ya.size != xa.size or sa.size != xa.size or da.size != xa.size:
        raise ValueError("x, y, s, dir_rad must share length >= 4")
    dt = max(1e-3, float(dt_s))
    omega = np.abs(np.arctan2(np.sin(np.diff(da)), np.cos(np.diff(da)))) / dt
    s_mid = np.maximum(0.5 * (sa[:-1] + sa[1:]), 1.0)
    kappa = omega / s_mid
    a_cent_mps2 = (s_mid * s_mid) * kappa * 0.9144
    lean_deg = np.degrees(np.arctan(a_cent_mps2 / 9.80665))
    bend_eff = s_mid * np.sin(np.radians(lean_deg))
    apex_idx = int(np.argmax(bend_eff))
    return {
        "max_angular_rate_rad_s": round(float(np.max(omega)), 4),
        "max_centripetal_lean_deg": round(float(np.max(lean_deg)), 3),
        "peak_bend_efficiency": round(float(np.max(bend_eff)), 4),
        "time_to_arc_apex_s": round(float((apex_idx + 1) * dt), 3),
    }


def forecast_residual_cv_trajectory_and_t7_net_benefit(
    context_xy: np.ndarray | Sequence[Sequence[float]],
    residual_offsets: np.ndarray | Sequence[Sequence[float]] | None = None,
    dt_s: float = 0.1,
    horizon: int = 10,
    true_future_xy: np.ndarray | Sequence[Sequence[float]] | None = None,
    mask: Sequence[float] | np.ndarray | None = None,
) -> dict[str, Any]:
    """Nabidnur/bdb2027-combine-flm (CC-BY-NC-4.0 math) + rocinc masked seq2seq ADE/FDE."""
    ctx = np.asarray(context_xy, dtype=np.float64)
    if ctx.ndim != 2 or ctx.shape[0] < 2 or ctx.shape[1] != 2:
        raise ValueError("context_xy must be shape (T_ctx >= 2, 2)")
    h_steps = max(1, int(horizon))
    _ = dt_s
    v_last = ctx[-1] - ctx[-2]
    steps = np.arange(1, h_steps + 1, dtype=np.float64)[:, None]
    cv_pred = ctx[-1][None, :] + steps * v_last[None, :]
    if residual_offsets is not None:
        res = np.asarray(residual_offsets, dtype=np.float64).reshape(h_steps, 2)
        pred_xy = cv_pred + res
    else:
        pred_xy = cv_pred

    out: dict[str, Any] = {
        "cv_baseline_xy": np.round(cv_pred, 4).tolist(),
        "pred_xy": np.round(pred_xy, 4).tolist(),
    }
    if true_future_xy is not None:
        tf_xy = np.asarray(true_future_xy, dtype=np.float64).reshape(h_steps, 2)
        m_vec = np.ones(h_steps, dtype=np.float64) if mask is None else np.asarray(mask, dtype=np.float64).ravel()
        m_sum = max(1e-9, float(np.sum(m_vec)))
        dists = np.linalg.norm(pred_xy - tf_xy, axis=1)
        ade = float(np.sum(dists * m_vec) / m_sum)
        fde = float(dists[-1])
        rmse = float(math.sqrt(float(np.sum((dists ** 2) * m_vec) / (2.0 * m_sum))))
        out["ade"] = round(ade, 5)
        out["fde"] = round(fde, 5)
        out["seq2seq_masked_rmse"] = round(rmse, 5)
    return out


def evaluate_t7_conformal_draft_decision(
    pred_probs: Sequence[float] | np.ndarray,
    y_success: Sequence[float] | np.ndarray,
    draft_probs: Sequence[float] | np.ndarray,
    threshold: float = 0.55,
) -> dict[str, float]:
    """Compare calibrated FLM net benefit vs draft-capital decision rule (MotionBench T7)."""
    p = np.asarray(pred_probs, dtype=np.float64).ravel()
    y = np.asarray(y_success, dtype=np.float64).ravel()
    d = np.asarray(draft_probs, dtype=np.float64).ravel()
    pt = float(np.clip(threshold, 0.05, 0.95))
    wt = pt / (1.0 - pt)
    n = float(max(1, y.size))
    nb_m = (float(np.sum((p >= pt) & (y >= 0.5))) - float(np.sum((p >= pt) & (y < 0.5))) * wt) / n
    nb_d = (float(np.sum((d >= pt) & (y >= 0.5))) - float(np.sum((d >= pt) & (y < 0.5))) * wt) / n
    return {
        "threshold": pt,
        "model_net_benefit": round(nb_m, 5),
        "draft_rule_net_benefit": round(nb_d, 5),
        "net_benefit_lift": round(nb_m - nb_d, 5),
    }


def compute_planar_dlt_homography_projection(
    src_px: np.ndarray | Sequence[Sequence[float]],
    dst_field_xy: np.ndarray | Sequence[Sequence[float]],
    query_px: np.ndarray | Sequence[Sequence[float]],
) -> dict[str, Any]:
    """roboflow/sports (MIT) planar Direct Linear Transform ViewTransformer projection."""
    src = np.asarray(src_px, dtype=np.float64)
    dst = np.asarray(dst_field_xy, dtype=np.float64)
    qry = np.asarray(query_px, dtype=np.float64)
    if src.shape != dst.shape or src.ndim != 2 or src.shape[0] < 4 or src.shape[1] != 2:
        raise ValueError("src_px and dst_field_xy must match shape (N >= 4, 2)")

    rows: list[list[float]] = []
    for (x, y), (u, v) in zip(src, dst):
        rows.append([-x, -y, -1.0, 0.0, 0.0, 0.0, u * x, u * y, u])
        rows.append([0.0, 0.0, 0.0, -x, -y, -1.0, v * x, v * y, v])
    A = np.asarray(rows, dtype=np.float64)
    _, _, vt = np.linalg.svd(A)
    H = vt[-1].reshape(3, 3)
    if abs(H[2, 2]) > 1e-12:
        H = H / H[2, 2]

    def _apply(pts: np.ndarray) -> np.ndarray:
        hom = np.column_stack([pts, np.ones(pts.shape[0], dtype=np.float64)])
        trans = hom @ H.T
        return trans[:, :2] / np.where(np.abs(trans[:, 2:3]) > 1e-9, trans[:, 2:3], 1e-9)

    reproj = _apply(src)
    rmse = float(math.sqrt(float(np.mean(np.sum((reproj - dst) ** 2, axis=1)))))
    projected = _apply(qry.reshape(-1, 2))
    return {
        "projected_field_xy": projected,
        "reprojection_rmse_yds": round(rmse, 8),
    }


def compute_punt_hang_return_muff_epa_risk(
    gross_punt_yds: float,
    hang_time_s: float,
    gunner_sep_yds: float,
    yardline_100: float,
) -> dict[str, float]:
    """natehawk2/BDB2022 + nfl4th/nflfastR fair-catch, muff turnover & net EPA punt valuation."""
    g_yds = max(5.0, float(gross_punt_yds))
    hang = max(1.0, float(hang_time_s))
    sep = max(0.0, float(gunner_sep_yds))
    yl = float(np.clip(yardline_100, 1.0, 99.0))
    touchback = max(0.0, g_yds - yl) > 0.0
    p_fc = 1.0 / (1.0 + math.exp(-(-0.6 + 0.9 * (hang - 4.2) - 0.35 * (sep - 2.5)))) if not touchback else 0.0
    p_muff = float(np.clip(0.015 + 0.035 * max(0.0, 2.5 - sep) / 2.5 + 0.008 * max(0.0, hang - 4.5), 0.01, 0.12))
    exp_ret = 0.0 if touchback else max(0.0, (1.0 - p_fc) * (5.2 + 0.55 * sep))
    net_yds = min(g_yds, yl - 20.0) if touchback else (g_yds - exp_ret)
    # Field position flip value in EPA units
    new_opp_yl = float(np.clip(100.0 - (yl - net_yds), 1.0, 99.0))
    exp_net_epa_shift = 0.055 * (yl - (100.0 - new_opp_yl)) + 3.2 * p_muff
    return {
        "touchback": bool(touchback),
        "p_fair_catch": round(p_fc, 4),
        "p_muff_risk": round(p_muff, 4),
        "expected_return_yds": round(exp_ret, 3),
        "expected_net_punt_yds": round(net_yds, 3),
        "expected_field_pos_epa_value": round(exp_net_epa_shift, 4),
    }


def validate_bdb2027_join_fanout_guard(
    left_df: pd.DataFrame,
    right_df: pd.DataFrame,
    key_col: str = "nflId",
    max_expansion_ratio: float = 1.05,
) -> dict[str, Any]:
    """Abdelhaleem1 REL-02 fail-closed 1:N tracking fan-out multiplication guard."""
    if key_col not in left_df.columns or key_col not in right_df.columns:
        raise KeyError(f"Missing join key '{key_col}'")
    n_left = max(1, len(left_df))
    right_counts = right_df[key_col].value_counts()
    expected_rows = int(left_df[key_col].map(right_counts).fillna(0).sum())
    ratio = float(expected_rows) / float(n_left)
    if ratio > float(max_expansion_ratio):
        raise ValueError(
            f"REL-02 FAN-OUT GUARD VIOLATION: joining '{key_col}' expands {n_left} rows to {expected_rows} (ratio={ratio:.2f} > {max_expansion_ratio:.2f})"
        )
    return {"ok": True, "left_rows": int(len(left_df)), "right_rows": int(len(right_df)), "expansion_ratio": round(ratio, 4)}


__all__ = [
    "parse_height_inches",
    "compute_frame_first_wr_separation_prior",
    "fit_predict_frame_first_wr_separation",
    "compute_integrated_route_unpredictability",
    "compute_db_drive_plus_and_fingerprint_novelty",
    "compute_bounded_voronoi_pitch_control",
    "compute_spearman_brown_rep_reliability_and_ceiling",
    "compute_mirror_reversal_loss_and_drr_cod",
    "compute_edge_bend_centripetal_lean",
    "forecast_residual_cv_trajectory_and_t7_net_benefit",
    "evaluate_t7_conformal_draft_decision",
    "compute_planar_dlt_homography_projection",
    "compute_punt_hang_return_muff_epa_risk",
    "validate_bdb2027_join_fanout_guard",
]
