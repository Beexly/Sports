"""Roboflow Supervision + Roboflow Sports NFL Film Tracking, Homography & Pitch Control Pipeline.

Adapted cleanly from MIT-licensed `roboflow/supervision` (installed locally) and
`roboflow/sports` (`sports/common/view.py`, `ball.py`, `team.py`): maps broadcast camera
detections to canonical 120x53.3 yard NFL field coordinates via OpenCV homography + image warp,
tracks football trajectories via rolling-buffer centroid outlier rejection (`NFLBallTracker`),
assigns persistent ByteTrack IDs with instantaneous velocity vectors, clusters jerseys into offense
vs defense via turf-filtered CIELAB KMeans, and computes 2D Voronoi territory share + velocity-weighted
target control via `spatial_tracking_graph_physics`.
"""
from __future__ import annotations

from collections import deque
from typing import Any
import warnings

import cv2
import numpy as np
from sklearn.cluster import KMeans
try:
    import supervision as sv
except ImportError:  # pragma: no cover - optional CV helper in minimal CI envs
    sv = None  # type: ignore[assignment]

from intelligence.features.spatial_tracking_graph_physics import (
    compute_velocity_weighted_field_control,
)

NFL_FIELD_LENGTH_YDS = 120.0
NFL_FIELD_WIDTH_YDS = 53.3


class NFLViewTransformer:
    """Broadcast pixel -> canonical NFL field `(x in [0, 120], y in [0, 53.3])` homography."""

    def __init__(self, source_px: np.ndarray, target_yds: np.ndarray) -> None:
        src = np.asarray(source_px, dtype=np.float32)
        dst = np.asarray(target_yds, dtype=np.float32)
        if src.shape != dst.shape or src.shape[0] < 4 or src.shape[1] != 2:
            raise ValueError("Expected >= 4 matching (x, y) keypoints for homography estimation")
        matrix, _ = cv2.findHomography(src, dst)
        if matrix is None:
            raise RuntimeError("cv2.findHomography failed for provided keypoints")
        self.matrix = matrix

    def transform_points(self, points_px: np.ndarray) -> np.ndarray:
        pts = np.asarray(points_px, dtype=np.float32)
        if pts.size == 0:
            return pts.reshape(0, 2)
        reshaped = pts.reshape(-1, 1, 2)
        transformed = cv2.perspectiveTransform(reshaped, self.matrix)
        return transformed.reshape(-1, 2)

    def transform_image(self, image: np.ndarray, resolution_wh: tuple[int, int]) -> np.ndarray:
        """Perspective-warp broadcast image to top-down NFL field canvas (`roboflow/sports` `view.py`)."""
        img = np.asarray(image)
        if img.ndim not in (2, 3):
            raise ValueError("Image must be 2D grayscale or 3D color")
        return cv2.warpPerspective(img, self.matrix, (int(resolution_wh[0]), int(resolution_wh[1])))


class NFLBallTracker:
    """Rolling-buffer centroid outlier filter for football detections (`roboflow/sports` `ball.py`)."""

    def __init__(self, buffer_size: int = 10) -> None:
        self.buffer: deque[np.ndarray] = deque(maxlen=max(1, int(buffer_size)))

    def update(
        self,
        xyxy: np.ndarray,
        confidence: np.ndarray | None = None,
        view_transformer: NFLViewTransformer | None = None,
    ) -> dict[str, Any] | None:
        boxes = np.asarray(xyxy, dtype=np.float32)
        if boxes.size == 0:
            self.buffer.append(np.empty((0, 2), dtype=np.float32))
            return None
        centers = np.column_stack(((boxes[:, 0] + boxes[:, 2]) * 0.5, (boxes[:, 1] + boxes[:, 3]) * 0.5))
        self.buffer.append(centers)
        non_empty = [b for b in self.buffer if len(b) > 0]
        centroid = np.mean(np.concatenate(non_empty, axis=0), axis=0)
        dists = np.linalg.norm(centers - centroid, axis=1)
        idx = int(np.argmin(dists))
        chosen_center = centers[[idx]]
        field_pt = (
            view_transformer.transform_points(chosen_center)[0]
            if view_transformer is not None
            else chosen_center[0]
        )
        return {
            "selected_index": idx,
            "xyxy": [round(float(v), 3) for v in boxes[idx]],
            "centroid_distance_px": round(float(dists[idx]), 4),
            "confidence": round(float(confidence[idx]), 4) if confidence is not None and len(confidence) > idx else None,
            "field_x": round(float(field_pt[0]), 4),
            "field_y": round(float(field_pt[1]), 4),
        }


class JerseyTeamClusterer:
    """Two-team unsupervised jersey color separator using pure scikit-learn KMeans & CIELAB torso crops."""

    def __init__(self, random_state: int = 42) -> None:
        self.model = KMeans(n_clusters=2, n_init=10, random_state=random_state)
        self.fitted = False

    @staticmethod
    def extract_torso_lab_features(frame_bgr: np.ndarray, xyxy_boxes: np.ndarray) -> np.ndarray:
        """Crop inner player torsos, mask green field pixels in CIELAB space, and return 6-dim stats."""
        img = np.asarray(frame_bgr)
        boxes = np.asarray(xyxy_boxes, dtype=np.float32)
        h_img, w_img = img.shape[:2]
        feats: list[list[float]] = []
        for box in boxes:
            x1, y1, x2, y2 = [float(v) for v in box]
            bw = max(1.0, x2 - x1)
            bh = max(1.0, y2 - y1)
            cx1 = max(0, min(w_img - 1, int(round(x1 + 0.20 * bw))))
            cx2 = max(cx1 + 1, min(w_img, int(round(x1 + 0.80 * bw))))
            cy1 = max(0, min(h_img - 1, int(round(y1 + 0.20 * bh))))
            cy2 = max(cy1 + 1, min(h_img, int(round(y1 + 0.65 * bh))))
            crop = img[cy1:cy2, cx1:cx2]
            if crop.size == 0:
                feats.append([128.0, 128.0, 128.0, 0.0, 0.0, 0.0])
                continue
            lab = cv2.cvtColor(crop, cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float64)
            # Filter turf grass pixels (OpenCV 8-bit LAB: a* < 118 green shift & b* > 132 yellow shift)
            non_turf = lab[~((lab[:, 1] < 118.0) & (lab[:, 2] > 132.0))]
            use_px = non_turf if len(non_turf) >= 4 else lab
            mu = np.mean(use_px, axis=0)
            sd = np.std(use_px, axis=0)
            feats.append([float(mu[0]), float(mu[1]), float(mu[2]), float(sd[0]), float(sd[1]), float(sd[2])])
        return np.asarray(feats, dtype=np.float64)

    def fit_predict(self, jersey_colors_rgb: np.ndarray) -> np.ndarray:
        feats = np.asarray(jersey_colors_rgb, dtype=np.float64)
        if feats.ndim != 2 or feats.shape[0] < 2:
            raise ValueError("Need at least 2 jersey color samples to cluster teams")
        labels = self.model.fit_predict(feats)
        self.fitted = True
        return labels

    def predict(self, jersey_colors_rgb: np.ndarray) -> np.ndarray:
        if not self.fitted:
            raise RuntimeError("JerseyTeamClusterer must be fit before calling predict")
        return self.model.predict(np.asarray(jersey_colors_rgb, dtype=np.float64))


class SupervisionByteTrackNFLTracker:
    """Persistent multi-object tracker using `supervision` + `ifzhang/ByteTrack` two-stage association."""

    def __init__(self, fps: float = 30.0) -> None:
        self.fps = max(1.0, float(fps))
        self._native_sv_tracker: Any = None
        if sv is not None and hasattr(sv, "ByteTrack"):
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", FutureWarning)
                self._native_sv_tracker = sv.ByteTrack(frame_rate=int(round(self.fps)))
        self._active_byte_tracks: list[dict[str, Any]] = []
        self._last_pos_by_id: dict[int, tuple[int, float, float]] = {}

    def update(
        self,
        xyxy: np.ndarray,
        confidence: np.ndarray,
        class_id: np.ndarray,
        frame_idx: int,
        view_transformer: NFLViewTransformer | None = None,
    ) -> list[dict[str, Any]]:
        """Track detections and compute field coordinates `(x, y)` + velocity `(vx, vy)` in yds/s."""
        boxes = np.asarray(xyxy, dtype=np.float32)
        confs = np.asarray(confidence, dtype=np.float32)
        cids = np.asarray(class_id, dtype=np.int32)
        if boxes.size == 0:
            return []

        if self._native_sv_tracker is not None:
            dets = sv.Detections(xyxy=boxes, confidence=confs, class_id=cids)
            tracked = self._native_sv_tracker.update_with_detections(dets)
            anchors_px = tracked.get_anchors_coordinates(sv.Position.BOTTOM_CENTER)
            tids = tracked.tracker_id if tracked.tracker_id is not None else np.arange(len(tracked))
            out_cids = tracked.class_id if tracked.class_id is not None else np.zeros(len(tracked), dtype=int)
        else:
            from intelligence.kernels.spearman_epv_cqr_qrf_bytetrack_statsbomb_v41 import (
                bytetrack_two_stage_step,
            )

            self._active_byte_tracks = bytetrack_two_stage_step(
                self._active_byte_tracks,
                boxes.astype(np.float64),
                confs.astype(np.float64),
                tau_high=0.55,
                tau_low=0.12,
                iou_thresh=0.25,
                det_classes=cids,
            )
            if not self._active_byte_tracks:
                return []
            tr_boxes = np.asarray([t["xyxy"] for t in self._active_byte_tracks], dtype=np.float32)
            tids = np.asarray([int(t["track_id"]) for t in self._active_byte_tracks], dtype=int)
            out_cids = np.asarray([int(t.get("class_id", 0)) for t in self._active_byte_tracks], dtype=int)
            if sv is not None:
                dets_tr = sv.Detections(xyxy=tr_boxes, class_id=out_cids, tracker_id=tids)
                anchors_px = dets_tr.get_anchors_coordinates(sv.Position.BOTTOM_CENTER)
            else:
                anchors_px = np.column_stack(
                    ((tr_boxes[:, 0] + tr_boxes[:, 2]) * 0.5, tr_boxes[:, 3])
                ).astype(np.float32)

        field_pts = (
            view_transformer.transform_points(anchors_px)
            if view_transformer is not None
            else anchors_px
        )

        tracks: list[dict[str, Any]] = []
        for idx, tid_raw in enumerate(tids):
            tid = int(tid_raw)
            fx, fy = float(field_pts[idx, 0]), float(field_pts[idx, 1])
            vx, vy = 0.0, 0.0
            if tid in self._last_pos_by_id:
                prev_f, px, py = self._last_pos_by_id[tid]
                dt = max(1e-3, (int(frame_idx) - prev_f) / self.fps)
                vx = float(np.clip((fx - px) / dt, -12.0, 12.0))
                vy = float(np.clip((fy - py) / dt, -12.0, 12.0))
            self._last_pos_by_id[tid] = (int(frame_idx), fx, fy)
            tracks.append({
                "tracker_id": tid,
                "class_id": int(out_cids[idx]),
                "field_x": round(fx, 4),
                "field_y": round(fy, 4),
                "vx_yps": round(vx, 4),
                "vy_yps": round(vy, 4),
            })
        return tracks


def compute_nfl_voronoi_field_control(
    offense_xyv: list[tuple[float, float, float, float]],
    defense_xyv: list[tuple[float, float, float, float]],
    target_xy: tuple[float, float],
    grid_nx: int = 24,
    grid_ny: int = 12,
) -> dict[str, float]:
    """Compute exact 2D Voronoi territory share + velocity-weighted + Spearman ODE target control."""
    from intelligence.kernels.spearman_epv_cqr_qrf_bytetrack_statsbomb_v41 import (
        calculate_spearman_pitch_control_at_target,
    )

    off_arr = np.asarray([(x, y) for x, y, _, _ in offense_xyv], dtype=np.float64)
    def_arr = np.asarray([(x, y) for x, y, _, _ in defense_xyv], dtype=np.float64)
    if off_arr.size == 0 or def_arr.size == 0:
        raise ValueError("Both offense and defense coordinates are required for Voronoi control")

    xs = np.linspace(0.0, NFL_FIELD_LENGTH_YDS, int(grid_nx))
    ys = np.linspace(0.0, NFL_FIELD_WIDTH_YDS, int(grid_ny))
    gx, gy = np.meshgrid(xs, ys)
    grid_pts = np.column_stack([gx.ravel(), gy.ravel()])

    off_d = np.min(np.linalg.norm(grid_pts[:, None, :] - off_arr[None, :, :], axis=2), axis=1)
    def_d = np.min(np.linalg.norm(grid_pts[:, None, :] - def_arr[None, :, :], axis=2), axis=1)
    vor_off_share = float(np.mean(off_d < def_d))

    target_ctrl = compute_velocity_weighted_field_control(offense_xyv, defense_xyv, target_xy)
    sp_att, sp_def = calculate_spearman_pitch_control_at_target(target_xy, offense_xyv, defense_xyv)
    return {
        "voronoi_offense_share": round(vor_off_share, 6),
        "voronoi_defense_share": round(1.0 - vor_off_share, 6),
        "target_offense_control_prob": target_ctrl["offense_control_prob"],
        "target_defense_control_prob": target_ctrl["defense_control_prob"],
        "time_to_intercept_diff_s": target_ctrl["time_to_intercept_diff_s"],
        "spearman_ppcf_offense": round(float(sp_att), 6),
        "spearman_ppcf_defense": round(float(sp_def), 6),
    }
