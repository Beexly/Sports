"""NFL Big Data Bowl 2027 Pass-Set Distance & 10 Hz Combine Kinematics Prototype.

Pure Python stdlib implementation uniting Galaxy Sports Edge's proprietary
Pass-Set spatial geometry:
  - Discrete Frechet distance (`EQ-B8-08`) between observed and ideal OL pass sets
  - Pass-set depth attainment (`>= 1.10 yds` threshold)
  - Pocket anchor efficiency (`1 - depth_conceded_2_5s / 3.80`)
  - 10 Hz edge-rusher arc distance (`sum sqrt(dx^2 + dy^2)`)
  - Combine-to-field transfer composite `pass_set_distance_index` (0..100)
"""

from __future__ import annotations

import math
from typing import Any, Sequence, Tuple

EXPECTED_PASS_SET_DEPTH_YDS = 1.10
DEFAULT_POCKET_RADIUS_YDS = 3.80
DEFAULT_GETOFF_SEC = 0.83

Point2D = Tuple[float, float]


def _validate_xy_series(points: Sequence[Point2D], name: str) -> None:
    if not points:
        raise ValueError(f"{name} must contain at least 1 (x, y) point")
    for idx, pt in enumerate(points):
        if len(pt) != 2:
            raise ValueError(f"{name}[{idx}] must be a 2-tuple (x, y)")
        if not (math.isfinite(float(pt[0])) and math.isfinite(float(pt[1]))):
            raise ValueError(f"{name}[{idx}] contains non-finite coordinates")


def discrete_frechet_pass_set_distance(
    observed_xy: Sequence[Point2D],
    ideal_xy: Sequence[Point2D],
) -> dict[str, float]:
    """Compute discrete Frechet distance (yds) and inverse similarity for two pass-set curves."""
    _validate_xy_series(observed_xy, "observed_xy")
    _validate_xy_series(ideal_xy, "ideal_xy")

    p = len(observed_xy)
    q = len(ideal_xy)
    ca = [[-1.0] * q for _ in range(p)]

    for i in range(p):
        ox, oy = float(observed_xy[i][0]), float(observed_xy[i][1])
        for j in range(q):
            ix, iy = float(ideal_xy[j][0]), float(ideal_xy[j][1])
            d_ij = math.hypot(ox - ix, oy - iy)
            if i == 0 and j == 0:
                ca[i][j] = d_ij
            elif i > 0 and j == 0:
                ca[i][j] = max(ca[i - 1][0], d_ij)
            elif i == 0 and j > 0:
                ca[i][j] = max(ca[0][j - 1], d_ij)
            else:
                ca[i][j] = max(min(ca[i - 1][j], ca[i - 1][j - 1], ca[i][j - 1]), d_ij)

    d_f = ca[p - 1][q - 1]
    sim = 1.0 / (1.0 + d_f)
    return {
        "frechet_distance_yds": round(d_f, 4),
        "curve_similarity": round(sim, 4),
    }


def pass_set_depth_attainment(
    observed_depths: Sequence[float],
    expected_depth_yds: float = EXPECTED_PASS_SET_DEPTH_YDS,
) -> dict[str, float]:
    """Fraction of pass sets reaching target backward set depth."""
    if not observed_depths:
        raise ValueError("observed_depths must be non-empty")
    if expected_depth_yds <= 0.0:
        raise ValueError("expected_depth_yds must be positive")
    clean = [float(d) for d in observed_depths]
    if any(not math.isfinite(d) for d in clean):
        raise ValueError("observed_depths contains non-finite value")
    met = sum(1 for d in clean if d >= expected_depth_yds)
    return {
        "attainment": round(met / len(clean), 4),
        "n": float(len(clean)),
        "expected_depth_yds": float(expected_depth_yds),
    }


def pocket_anchor_efficiency(
    depth_conceded_2_5s_yds: float,
    pocket_radius_yds: float = DEFAULT_POCKET_RADIUS_YDS,
) -> float:
    """Measure anchor preservation (`1 - depth_conceded / pocket_radius`), clamped [0, 1]."""
    radius = float(pocket_radius_yds)
    depth = float(depth_conceded_2_5s_yds)
    if not (math.isfinite(radius) and math.isfinite(depth)):
        raise ValueError("Inputs must be finite")
    if radius <= 0.0:
        raise ValueError("pocket_radius_yds must be positive")
    if depth < 0.0:
        raise ValueError("depth_conceded_2_5s_yds must be non-negative")
    return round(max(0.0, min(1.0, 1.0 - (depth / radius))), 4)


def edge_arc_length(rusher_xy: Sequence[Point2D]) -> float:
    """Integrate 10 Hz frame-by-frame Euclidean edge rush path length (yards)."""
    _validate_xy_series(rusher_xy, "rusher_xy")
    total = 0.0
    for i in range(1, len(rusher_xy)):
        dx = float(rusher_xy[i][0]) - float(rusher_xy[i - 1][0])
        dy = float(rusher_xy[i][1]) - float(rusher_xy[i - 1][1])
        total += math.hypot(dx, dy)
    return round(total, 4)


def combine_to_field_transfer_score(
    *,
    combine_10hz_lat_accel: float,
    observed_ol_xy: Sequence[Point2D],
    ideal_ol_xy: Sequence[Point2D],
    rusher_xy: Sequence[Point2D],
    depth_conceded_2_5s: float,
    getoff_sec: float = DEFAULT_GETOFF_SEC,
) -> dict[str, Any]:
    """Compute unified Pass-Set Distance & Pocket-Hold Efficiency (PSDE) index (0..100)."""
    lat_acc = float(combine_10hz_lat_accel)
    go_sec = float(getoff_sec)
    if not (math.isfinite(lat_acc) and math.isfinite(go_sec)) or lat_acc <= 0.0 or go_sec <= 0.0:
        raise ValueError("combine_10hz_lat_accel and getoff_sec must be finite positive floats")

    frechet = discrete_frechet_pass_set_distance(observed_ol_xy, ideal_ol_xy)
    anchor_eff = pocket_anchor_efficiency(depth_conceded_2_5s)
    arc_len = edge_arc_length(rusher_xy)

    # Longer forced edge arc without deep anchor collapse raises pass-set score;
    # combine 10 Hz lateral acceleration boosts mirror adjustment readiness.
    sim = frechet["curve_similarity"]
    arc_factor = min(1.0, arc_len / 9.0)
    combine_norm = min(1.0, max(0.35, lat_acc / 4.5))
    getoff_penalty = max(0.0, (0.90 - go_sec) * 0.35)

    raw_index = (0.42 * sim + 0.36 * anchor_eff + 0.14 * arc_factor + 0.08 * combine_norm - getoff_penalty) * 100.0
    psde_index = round(max(0.0, min(100.0, raw_index)), 1)

    if psde_index >= 72.0:
        pocket_hold_label = "ELITE ANCHOR"
    elif psde_index >= 55.0:
        pocket_hold_label = "SOLID POCKET HOLD"
    elif psde_index >= 40.0:
        pocket_hold_label = "AVERAGE SET"
    else:
        pocket_hold_label = "COLLAPSE RISK"

    return {
        "pass_set_distance_index": psde_index,
        "pocket_hold_label": pocket_hold_label,
        "frechet_distance_yds": frechet["frechet_distance_yds"],
        "curve_similarity": sim,
        "pocket_anchor_efficiency": anchor_eff,
        "edge_arc_length_yds": arc_len,
        "combine_10hz_lat_accel": round(lat_acc, 3),
        "getoff_sec": round(go_sec, 3),
    }
