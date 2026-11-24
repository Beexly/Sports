"""Clean-room spatial pitch/field control & receiver separation graph physics.

Adapted from `UnravelSports/unravelsports` (MPL-2.0) (`unravel/american_football/graphs/` &
`unravel/utils/features/utils.py`): implements velocity-projected time-to-intercept pitch control,
exact 20-dim NFL GNN node features, 9-dim NFL GNN edge features, Delaunay / team-split / ball
adjacency matrices, causal receiver-separation indices, and BDB 2025/2026 pre-snap spatial priors.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Iterable

import numpy as np
import pandas as pd
from scipy.spatial import Delaunay


NFL_X_MIN = 0.0
NFL_X_MAX = 120.0
NFL_Y_MIN = 0.0
NFL_Y_MAX = 53.3
NFL_END_ZONE_X = 110.0
NFL_PITCH_LENGTH = 120.0
NFL_PITCH_WIDTH = 53.3
NFL_MAX_PLAYER_SPEED = 11.5
NFL_MAX_BALL_SPEED = 30.0
NFL_MAX_ACCEL = 10.0


def _sigmoid(x: float) -> float:
    if x >= 35.0:
        return 1.0
    if x <= -35.0:
        return 0.0
    return 1.0 / (1.0 + math.exp(-x))


def normalize_between(value: np.ndarray | float, min_value: float, max_value: float) -> np.ndarray:
    """Exact UnravelSports linear min-max scaling."""
    arr = np.asarray(value, dtype=np.float64)
    span = float(max_value) - float(min_value)
    if abs(span) < 1e-12:
        return np.zeros_like(arr, dtype=np.float64)
    return (arr - float(min_value)) / span


def normalize_distance(value: np.ndarray | float, max_distance: float) -> np.ndarray:
    """Exact UnravelSports distance normalization `[0, 1]`."""
    return np.asarray(value, dtype=np.float64) / max(1e-6, float(max_distance))


def normalize_sincos(value: np.ndarray | float) -> np.ndarray:
    """Exact UnravelSports `[-1, 1] -> [0, 1]` trigonometric scaling."""
    return (np.asarray(value, dtype=np.float64) + 1.0) / 2.0


def unit_vector_from_angle(value: np.ndarray, angle_radians: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Per-player 2D unit velocity/acceleration components normalized by vector norm."""
    mag = np.nan_to_num(np.asarray(value, dtype=np.float64), nan=0.0)
    ang = np.nan_to_num(np.asarray(angle_radians, dtype=np.float64), nan=0.0)
    vx = mag * np.cos(ang)
    vy = mag * np.sin(ang)
    norms = np.hypot(vx, vy)
    safe = np.where(norms > 1e-9, norms, 1.0)
    ux = np.where(norms > 1e-9, vx / safe, 0.0)
    uy = np.where(norms > 1e-9, vy / safe, 0.0)
    return ux, uy


def compute_nfl_gnn_node_features(
    x: Iterable[float],
    y: Iterable[float],
    s: Iterable[float],
    a: Iterable[float],
    o_rad: Iterable[float],
    dir_rad: Iterable[float],
    team: Iterable[str],
    official_position: Iterable[str],
    possession_team: str,
    height_cm: Iterable[float],
    weight_kg: Iterable[float],
    ball_id: str = "football",
    global_graph_features: Iterable[float] | None = None,
    defending_team_node_value: float = 0.0,
    attacking_non_qb_node_value: float = 0.1,
) -> np.ndarray:
    """Compute UnravelSports exact 20-dim NFL GNN node feature tensor per play snapshot.

    Matches `unravel/american_football/graphs/features/node_features.py` column order:
    `[x_norm, y_norm, uv_sx, uv_sy, s_norm, uv_ax, uv_ay, a_norm, dir_sin, dir_cos,
      o_sin, o_cos, dist_to_goal, dist_to_ball, dist_to_endzone, is_poss, is_qb,
      is_ball, weight_norm, height_norm]` (+ optional global features on the ball row).
    """
    x_a = np.asarray(list(x), dtype=np.float64)
    y_a = np.asarray(list(y), dtype=np.float64)
    s_a = np.asarray(list(s), dtype=np.float64)
    a_a = np.asarray(list(a), dtype=np.float64)
    o_a = np.asarray(list(o_rad), dtype=np.float64)
    d_a = np.asarray(list(dir_rad), dtype=np.float64)
    t_a = np.asarray(list(team), dtype=object)
    pos_a = np.asarray(list(official_position), dtype=object)
    h_a = np.asarray(list(height_cm), dtype=np.float64)
    w_a = np.asarray(list(weight_kg), dtype=np.float64)

    n = len(x_a)
    if n == 0:
        return np.zeros((0, 20), dtype=np.float64)

    positions = np.stack((x_a, y_a), axis=-1)
    goal_mouth = np.asarray([NFL_X_MAX, (NFL_Y_MAX + NFL_Y_MIN) / 2.0], dtype=np.float64)
    max_diag = math.hypot(NFL_PITCH_LENGTH, NFL_PITCH_WIDTH)

    ball_matches = np.where(t_a == ball_id)[0]
    if len(ball_matches) >= 1:
        ball_index = int(ball_matches[0])
        ball_pos = positions[ball_index]
    else:
        ball_index = 0
        ball_pos = np.asarray([np.nan, np.nan], dtype=np.float64)

    x_norm = normalize_between(x_a, NFL_X_MIN, NFL_X_MAX)
    y_norm = normalize_between(y_a, NFL_Y_MIN, NFL_Y_MAX)
    uv_sx, uv_sy = unit_vector_from_angle(s_a, d_a)
    ball_mask = t_a == ball_id
    s_norm = np.where(
        ball_mask,
        np.clip(np.nan_to_num(s_a, nan=0.0) / NFL_MAX_BALL_SPEED, 0.0, 1.0),
        np.clip(np.nan_to_num(s_a, nan=0.0) / NFL_MAX_PLAYER_SPEED, 0.0, 1.0),
    )
    uv_ax, uv_ay = unit_vector_from_angle(a_a, d_a)
    a_norm = np.clip(np.nan_to_num(a_a, nan=0.0) / NFL_MAX_ACCEL, -1.0, 1.0)

    dir_sin = normalize_sincos(np.nan_to_num(np.sin(d_a)))
    dir_cos = normalize_sincos(np.nan_to_num(np.cos(d_a)))
    o_sin = normalize_sincos(np.nan_to_num(np.sin(o_a)))
    o_cos = normalize_sincos(np.nan_to_num(np.cos(o_a)))

    dist_to_goal = normalize_distance(np.linalg.norm(positions - goal_mouth, axis=1), max_diag)
    dist_to_ball = normalize_distance(np.linalg.norm(positions - ball_pos, axis=1), max_diag)
    dist_to_ez = normalize_between(NFL_END_ZONE_X - x_a, 0.0, NFL_PITCH_LENGTH)

    is_poss = np.where(t_a == possession_team, 1.0, float(defending_team_node_value))
    is_qb = np.where(
        pos_a == "QB",
        1.0,
        np.where(t_a == possession_team, float(attacking_non_qb_node_value), 0.0),
    )
    is_ball = np.where(ball_mask, 1.0, 0.0)
    w_norm = normalize_between(w_a, 60.0, 200.0)
    h_norm = normalize_between(h_a, 150.0, 225.0)

    X = np.nan_to_num(
        np.stack(
            (
                x_norm, y_norm, uv_sx, uv_sy, s_norm,
                uv_ax, uv_ay, a_norm, dir_sin, dir_cos,
                o_sin, o_cos, dist_to_goal, dist_to_ball, dist_to_ez,
                is_poss, is_qb, is_ball, w_norm, h_norm,
            ),
            axis=-1,
        )
    )
    if global_graph_features is not None:
        gf = np.asarray(list(global_graph_features), dtype=np.float64)
        if gf.size > 0:
            eg = np.zeros((X.shape[0], gf.size), dtype=np.float64)
            eg[ball_index] = np.nan_to_num(gf)
            X = np.hstack((X, eg))
    return X


def compute_nfl_gnn_adjacency(
    positions_xy: np.ndarray,
    team: Iterable[str],
    possession_team: str,
    matrix_type: str = "delaunay",
    connect_type: str = "ball",
    ball_id: str = "football",
) -> np.ndarray:
    """Compute UnravelSports NFL adjacency matrix (`dense`, `dense_ap`, `dense_dp`, `split_by_team`, `delaunay`)."""
    t_a = np.asarray(list(team), dtype=object)
    pts = np.asarray(positions_xy, dtype=np.float64)
    n = len(t_a)
    if n == 0:
        return np.zeros((0, 0), dtype=np.int32)

    mtype = str(matrix_type or "dense").strip().lower()
    if mtype == "dense":
        adj = np.ones((n, n), dtype=np.int32)
    elif mtype == "dense_ap":
        is_att = t_a == possession_team
        adj = np.outer(is_att, is_att).astype(np.int32)
    elif mtype == "dense_dp":
        excl = {ball_id, possession_team}
        def_teams = [x for x in t_a if x not in excl]
        def_tm = def_teams[0] if def_teams else ""
        is_def = t_a == def_tm
        adj = np.outer(is_def, is_def).astype(np.int32)
    elif mtype == "split_by_team":
        adj = np.equal(t_a[:, None], t_a[None, :]).astype(np.int32)
    elif mtype == "delaunay":
        adj = np.eye(n, dtype=np.int32)
        valid = np.where(np.all(np.isfinite(pts), axis=1))[0]
        if len(valid) >= 4:
            try:
                tri = Delaunay(pts[valid])
                for simplex in tri.simplices:
                    for a_i in range(3):
                        for b_i in range(a_i + 1, 3):
                            u, v = int(valid[simplex[a_i]]), int(valid[simplex[b_i]])
                            adj[u, v] = 1
                            adj[v, u] = 1
            except Exception:
                adj = np.ones((n, n), dtype=np.int32)
        else:
            adj = np.ones((n, n), dtype=np.int32)
    else:
        raise ValueError(f"Unsupported matrix_type='{matrix_type}'")

    if str(connect_type or "").strip().lower() == "ball":
        ball_mask = (t_a[:, None] == ball_id) | (t_a[None, :] == ball_id)
        adj = np.where(ball_mask, 1, adj)
    return adj


def compute_nfl_gnn_edge_features(
    adjacency_matrix: np.ndarray,
    positions_xy: np.ndarray,
    s: Iterable[float],
    a: Iterable[float],
    o_rad: Iterable[float],
    dir_rad: Iterable[float],
    team: Iterable[str],
    ball_id: str = "football",
) -> np.ndarray:
    """Compute UnravelSports exact 9-dim edge feature matrix `(E, 9)` for nonzero edges."""
    A = np.asarray(adjacency_matrix, dtype=np.int32)
    p = np.asarray(positions_xy, dtype=np.float64)
    s_a = np.asarray(list(s), dtype=np.float64)
    a_a = np.asarray(list(a), dtype=np.float64)
    o_a = np.asarray(list(o_rad), dtype=np.float64)
    d_a = np.asarray(list(dir_rad), dtype=np.float64)
    t_a = np.asarray(list(team), dtype=object)

    nz = np.where(A == 1)
    edge_count = int(len(nz[0]))
    if edge_count == 0:
        return np.zeros((0, 9), dtype=np.float64)

    max_diag = math.hypot(NFL_PITCH_LENGTH, NFL_PITCH_WIDTH)
    dist_mat = normalize_distance(np.linalg.norm(p[:, None, :] - p[None, :, :], axis=-1), max_diag)
    speed_diff = np.clip(np.nan_to_num(s_a[None, :] - s_a[:, None]) / NFL_MAX_PLAYER_SPEED, -1.0, 1.0)
    acc_diff = np.clip(np.nan_to_num(a_a[None, :] - a_a[:, None]) / NFL_MAX_ACCEL, -1.0, 1.0)

    vect_mat = p[:, None, :] - p[None, :, :]
    ang_pos = np.nan_to_num(np.arctan2(vect_mat[:, :, 1], vect_mat[:, :, 0]))
    pos_cos = normalize_sincos(np.nan_to_num(np.cos(ang_pos)))
    pos_sin = normalize_sincos(np.nan_to_num(np.sin(ang_pos)))

    dir_diff = d_a[None, :] - d_a[:, None]
    dir_cos = normalize_sincos(np.nan_to_num(np.cos(dir_diff)))
    dir_sin = normalize_sincos(np.nan_to_num(np.sin(dir_diff)))

    o_diff = o_a[None, :] - o_a[:, None]
    o_cos = normalize_sincos(np.nan_to_num(np.cos(o_diff)))
    o_sin = normalize_sincos(np.nan_to_num(np.sin(o_diff)))

    nan_mask = np.isnan(dist_mat)
    for m in (dist_mat, speed_diff, acc_diff, pos_cos, pos_sin, dir_cos, dir_sin, o_cos, o_sin):
        m[nan_mask] = 0.0

    _ = t_a  # retained for parity with UnravelSports signature
    _ = ball_id
    feats = np.stack(
        (
            dist_mat[nz],
            speed_diff[nz],
            acc_diff[nz],
            pos_cos[nz],
            pos_sin[nz],
            dir_cos[nz],
            dir_sin[nz],
            o_cos[nz],
            o_sin[nz],
        ),
        axis=-1,
    )
    return np.nan_to_num(feats)


def summarize_bdb_presnap_spatial_priors(
    bdb_plays_path: Path,
    bdb_cov_path: Path | None = None,
) -> dict[str, Any]:
    """Compute real empirical spatial/pressure/coverage priors from BDB25 & SumerSupplement BDB26."""
    p_path = Path(bdb_plays_path)
    if not p_path.is_file():
        return {"ok": False, "reason": "bdb_plays_missing"}
    df = pd.read_parquet(p_path)
    by_form: dict[str, dict[str, float]] = {}
    if "offenseFormation" in df.columns:
        for form, grp in df.groupby("offenseFormation"):
            if len(grp) < 50:
                continue
            by_form[str(form)] = {
                "plays": int(len(grp)),
                "mean_expected_points": round(float(pd.to_numeric(grp.get("expectedPoints"), errors="coerce").mean()), 4),
                "play_action_rate": round(float(pd.to_numeric(grp.get("playAction"), errors="coerce").fillna(0).mean()), 4),
                "unblocked_pressure_rate": round(float(pd.to_numeric(grp.get("unblockedPressure"), errors="coerce").fillna(0).mean()), 4),
                "mean_time_to_throw_s": round(float(pd.to_numeric(grp.get("timeToThrow"), errors="coerce").mean()), 4),
            }

    cov_summary: dict[str, Any] = {}
    if bdb_cov_path is not None and Path(bdb_cov_path).is_file():
        cdf = pd.read_parquet(bdb_cov_path)
        cov_counts = cdf["coverage_responsibility"].fillna("UNKNOWN").astype(str).value_counts().head(8).to_dict()
        cov_summary = {
            "rows": int(len(cdf)),
            "unique_games": int(cdf["game_id"].nunique()) if "game_id" in cdf.columns else 0,
            "targeted_defender_rate": round(float(pd.to_numeric(cdf.get("targeted_defender"), errors="coerce").fillna(0).mean()), 4),
            "top_coverage_responsibilities": {str(k): int(v) for k, v in cov_counts.items()},
        }

    return {
        "ok": True,
        "bdb_plays_rows": int(len(df)),
        "by_offense_formation": by_form,
        "coverage_supplement": cov_summary,
    }


def compute_velocity_weighted_field_control(
    offense_xyv: Iterable[tuple[float, float, float, float]],
    defense_xyv: Iterable[tuple[float, float, float, float]],
    target_xy: tuple[float, float],
    reaction_time_s: float = 0.7,
    max_speed_yps: float = 9.5,
) -> dict[str, float]:
    """Compute Fernandez-Bornn / Spearman velocity-weighted target control probabilities.

    Each player tuple is `(x, y, vx, vy)` in yards and yards/sec toward target `(tx, ty)`.
    Faster reachability with aligned velocity vectors yields lower time-to-intercept.
    """
    tx, ty = float(target_xy[0]), float(target_xy[1])
    max_v = max(1.0, float(max_speed_yps))
    t_react = max(0.05, float(reaction_time_s))

    def _min_reach_time(players: Iterable[tuple[float, float, float, float]]) -> float:
        best = 12.0
        for px, py, vx, vy in players:
            dx = tx - float(px)
            dy = ty - float(py)
            dist = math.hypot(dx, dy)
            if dist < 1e-6:
                best = min(best, 0.05)
                continue
            rx = px + float(vx) * t_react
            ry = py + float(vy) * t_react
            rem_dist = math.hypot(tx - rx, ty - ry)
            ux, uy = dx / dist, dy / dist
            v_proj = max(1.5, min(max_v, 0.5 * max_v + 0.5 * (float(vx) * ux + float(vy) * uy)))
            t_reach = t_react + rem_dist / v_proj
            if t_reach < best:
                best = t_reach
        return best

    t_off = _min_reach_time(offense_xyv)
    t_def = _min_reach_time(defense_xyv)
    diff_s = t_def - t_off
    # Steepness scaled around typical 0.15s-0.60s separation windows on NFL catches
    spatial_logit = max(-10.0, min(10.0, 2.75 * diff_s))
    off_prob = float(_sigmoid(spatial_logit))
    return {
        "offense_control_prob": round(off_prob, 6),
        "defense_control_prob": round(1.0 - off_prob, 6),
        "spatial_advantage_logit": round(spatial_logit, 6),
        "time_to_intercept_diff_s": round(diff_s, 6),
    }


def compute_receiver_separation_graph_features(
    avg_separation: float | None,
    avg_cushion: float | None,
    time_to_throw: float | None,
    box_defenders: float | None = None,
    yac_above_exp: float | None = None,
) -> dict[str, float]:
    """Synthesize spatial route-separation and box-pressure indices from NGS + charting."""
    sep = 2.8 if avg_separation is None or math.isnan(float(avg_separation)) else float(avg_separation)
    cush = 6.0 if avg_cushion is None or math.isnan(float(avg_cushion)) else float(avg_cushion)
    ttt = 2.75 if time_to_throw is None or math.isnan(float(time_to_throw)) else float(time_to_throw)
    box = 6.5 if box_defenders is None or math.isnan(float(box_defenders)) else float(box_defenders)
    yac_oe = 0.0 if yac_above_exp is None or math.isnan(float(yac_above_exp)) else float(yac_above_exp)

    # Higher separation + moderate cushion + controlled TTT creates open windows
    sep_index = (0.55 * sep + 0.15 * cush + 0.25 * max(-2.5, min(4.0, yac_oe))) / max(1.5, 0.75 * ttt)
    box_density = max(0.25, min(2.0, box / 6.5))
    open_window = float(_sigmoid(1.35 * (sep - 2.65) + 0.18 * yac_oe - 0.35 * (box - 6.5)))
    return {
        "separation_control_index": round(sep_index, 6),
        "box_pressure_density": round(box_density, 6),
        "open_window_score": round(open_window, 6),
    }
