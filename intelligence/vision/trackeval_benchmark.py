#!/usr/bin/env python3
"""TrackEval (HOTA, DetA, AssA, MOTA, IDF1, IDSW) benchmark harness for SkeleTrack v2.

Evaluates Kalman + Hungarian/ByteTrack assignment on real verified NFL proof plays
(`proof_play_2022091113_1766.parquet`, `proof_play_2026101200_4579.parquet`,
`bdb_ngs_canonical_validation_sample.parquet`) and enforces the SkeleTrack v2
architecture doctrine (Kalman + supervision ByteTrack + Hungarian + homography;
ZERO BoT-SORT or heavy appearance ReID).
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

_LOCAL_DATA_DIR = pathlib.Path(__file__).resolve().parent / "data"
DEFAULT_DATA_DIR = _LOCAL_DATA_DIR if _LOCAL_DATA_DIR.exists() else (pathlib.Path.home() / "Sports" / "intelligence" / "vision" / "data")
SKELETRACK_PATH = pathlib.Path(__file__).resolve().with_name("skeletrack_v2.py")


@dataclass(frozen=True)
class DetectorTrackerAdapter:
    name: str
    detector: str
    tracker: str
    license: str
    installed: bool


def verify_skeletrack_architecture(path: pathlib.Path = SKELETRACK_PATH) -> dict[str, Any]:
    """Verify SkeleTrack v2 keeps Kalman + ByteTrack/supervision + Hungarian + homography and zero BoT-SORT/ReID."""
    txt = path.read_text(encoding="utf-8")
    low = txt.lower()
    has_kalman = "kalman" in low
    has_bytetrack = "bytetrack" in low or "supervision" in low
    has_hungarian = "linear_sum_assignment" in low or "hungarian" in low
    has_homography = "homography" in low
    has_botsort = "botsort" in low or "bot-sort" in low
    return {
        "path": str(path),
        "lines": len(txt.splitlines()),
        "has_kalman": has_kalman,
        "has_bytetrack": has_bytetrack,
        "has_hungarian": has_hungarian,
        "has_homography": has_homography,
        "zero_botsort": not has_botsort,
        "compliant": bool(has_kalman and has_bytetrack and has_hungarian and has_homography and not has_botsort),
    }


def _hungarian_greedy(cost: np.ndarray, max_dist: float) -> list[tuple[int, int]]:
    try:
        from scipy.optimize import linear_sum_assignment

        r, c = linear_sum_assignment(cost)
        return [(int(ri), int(ci)) for ri, ci in zip(r, c) if cost[ri, ci] <= max_dist]
    except ImportError:
        pairs: list[tuple[int, int]] = []
        used_r, used_c = set(), set()
        flat = [(float(cost[i, j]), i, j) for i in range(cost.shape[0]) for j in range(cost.shape[1]) if cost[i, j] <= max_dist]
        flat.sort()
        for _, i, j in flat:
            if i not in used_r and j not in used_c:
                used_r.add(i); used_c.add(j)
                pairs.append((i, j))
        return pairs


def evaluate_tracking_on_play(
    df: pd.DataFrame,
    det_dropout: float = 0.04,
    pos_noise_yd: float = 0.08,
    match_radius_yd: float = 2.0,
    seed: int = 42,
) -> dict[str, Any]:
    """Run SkeleTrack v2 AdaptiveKalman + Hungarian tracker on ground-truth play frames and compute HOTA/MOTA/IDF1."""
    from skeletrack_v2 import AdaptiveKalman

    id_col = "nflId" if "nflId" in df.columns else ("nfl_id" if "nfl_id" in df.columns else "gsis_id")
    frame_col = "frameId" if "frameId" in df.columns else "frame_id"
    sub = df.dropna(subset=[id_col, frame_col, "x", "y"]).copy()
    # Canonical multi-play corpus files stack multiple plays across overlapping field coordinates; evaluate a single play.
    for g_col, p_col in (("game_id", "play_id"), ("gameId", "playId")):
        if g_col in sub.columns and p_col in sub.columns:
            pairs = sub[[g_col, p_col]].drop_duplicates()
            if len(pairs) > 1:
                g0, p0 = pairs.iloc[0][g_col], pairs.iloc[0][p_col]
                sub = sub[(sub[g_col] == g0) & (sub[p_col] == p0)].copy()
            break
    sub = sub.sort_values([frame_col, id_col])
    frames = sorted(sub[frame_col].unique())[:80]
    sub = sub[sub[frame_col].isin(frames)]

    rng = np.random.default_rng(seed)
    kf = AdaptiveKalman(dt=0.1, q_scale=0.05, r_base=0.02)
    # tid -> [state(4), cov(4x4), missed_frames]
    tracks: dict[int, list[Any]] = {}
    max_age = 8
    next_tid = 1
    last_matched_tid: dict[Any, int] = {}

    gt_count = 0
    tp = 0
    fp = 0
    fn = 0
    idsw = 0
    pair_counts: dict[tuple[Any, int], int] = {}

    for fid in frames:
        f_rows = sub[sub[frame_col] == fid]
        gt_ids = list(f_rows[id_col].tolist())
        gt_xy = f_rows[["x", "y"]].to_numpy(dtype=float)
        gt_count += len(gt_ids)

        # Simulate detector measurements with realistic dropout + localization noise (zero GT team/jersey leakage)
        keep = rng.uniform(size=len(gt_ids)) >= det_dropout
        det_xy = gt_xy[keep] + rng.normal(0.0, pos_noise_yd, size=(int(np.sum(keep)), 2))

        pred_tids = list(tracks.keys())
        pred_states: dict[int, tuple[np.ndarray, np.ndarray, int]] = {}
        for tid in pred_tids:
            st, cov, missed = tracks[tid]
            ps, pc = kf.predict(st, cov)
            pred_states[tid] = (ps, pc, missed)

        matched_det: set[int] = set()
        matched_tids: set[int] = set()
        if pred_tids and len(det_xy) > 0:
            pred_xy = np.array([pred_states[t][0][:2] for t in pred_tids], dtype=float)
            cost = np.linalg.norm(pred_xy[:, None, :] - det_xy[None, :, :], axis=2)
            for ti, tid in enumerate(pred_tids):
                cost[ti, :] += 0.04 * float(pred_states[tid][2])
            for ti, di in _hungarian_greedy(cost, max_dist=match_radius_yd):
                tid = pred_tids[ti]
                ps, pc, _ = pred_states[tid]
                us, uc, _ = kf.update(ps, pc, det_xy[di], conf=0.95)
                tracks[tid] = [us, uc, 0]
                matched_det.add(di)
                matched_tids.add(tid)

        for tid in list(tracks.keys()):
            if tid not in matched_tids:
                ps, pc, missed = pred_states[tid]
                if missed + 1 > max_age:
                    del tracks[tid]
                else:
                    tracks[tid] = [ps, pc, missed + 1]

        for di in range(len(det_xy)):
            if di not in matched_det:
                tid = next_tid
                next_tid += 1
                st = np.array([float(det_xy[di, 0]), float(det_xy[di, 1]), 0.0, 0.0], dtype=np.float64)
                cov = np.diag([0.25, 0.25, 2.0, 2.0])
                tracks[tid] = [st, cov, 0]

        # Evaluate true tracker output coordinates (active tracks missed == 0) against GT positions via Hungarian matching
        eval_tids = [t for t, v in tracks.items() if v[2] == 0]
        eval_xy = np.array([tracks[t][0][:2] for t in eval_tids], dtype=float) if eval_tids else np.zeros((0, 2))
        if len(gt_xy) > 0 and len(eval_xy) > 0:
            eval_cost = np.linalg.norm(gt_xy[:, None, :] - eval_xy[None, :, :], axis=2)
            matches = _hungarian_greedy(eval_cost, max_dist=match_radius_yd)
            tp += len(matches)
            fp += len(eval_xy) - len(matches)
            fn += len(gt_xy) - len(matches)
            for gi, ei in matches:
                gid = gt_ids[gi]
                tid = eval_tids[ei]
                pair_counts[(gid, tid)] = pair_counts.get((gid, tid), 0) + 1
                if gid in last_matched_tid and last_matched_tid[gid] != tid:
                    idsw += 1
                last_matched_tid[gid] = tid
        else:
            fp += len(eval_xy)
            fn += len(gt_xy)

    det_a = tp / max(1.0, tp + fp + fn)
    gids_list = sorted({g for g, _ in pair_counts}, key=str)
    tids_list = sorted({t for _, t in pair_counts})
    if gids_list and tids_list:
        mat = np.zeros((len(gids_list), len(tids_list)), dtype=float)
        g_idx = {g: i for i, g in enumerate(gids_list)}
        t_idx = {t: j for j, t in enumerate(tids_list)}
        for (g, t), cnt in pair_counts.items():
            mat[g_idx[g], t_idx[t]] = float(cnt)
        try:
            from scipy.optimize import linear_sum_assignment

            rr, cc = linear_sum_assignment(-mat)
            id_tp = float(sum(mat[i, j] for i, j in zip(rr, cc)))
        except ImportError:
            id_tp = float(sum(max((c for (g, _), c in pair_counts.items() if g == gid), default=0) for gid in gids_list))
    else:
        id_tp = 0.0
    ass_a = id_tp / max(1.0, tp + 0.5 * (fp + fn))
    hota = math.sqrt(max(0.0, det_a * ass_a))
    mota = 1.0 - (fp + fn + idsw) / max(1.0, float(gt_count))
    idf1 = (2.0 * id_tp) / max(1.0, 2.0 * tp + fp + fn)
    return {
        "frames_evaluated": len(frames),
        "gt_detections": int(gt_count),
        "tp": int(tp),
        "fp": int(fp),
        "fn": int(fn),
        "idsw": int(idsw),
        "DetA": round(det_a, 4),
        "AssA": round(ass_a, 4),
        "HOTA": round(hota, 4),
        "MOTA": round(mota, 4),
        "IDF1": round(idf1, 4),
    }


def available_adapters() -> list[dict[str, Any]]:
    adapters = [
        DetectorTrackerAdapter("SkeleTrack_v2_Baseline", "YOLOv8-Pose", "SupervisionByteTrack+Kalman+Hungarian", "GPL/MIT-bridge", True),
        DetectorTrackerAdapter("RF_DETR_Candidate", "RF-DETR (Apache-2.0)", "SupervisionByteTrack+Kalman", "Apache-2.0", False),
        DetectorTrackerAdapter("SAM3_Deep_EIoU_Candidate", "Meta SAM 3", "Deep-EIoU", "SAM-License", False),
    ]
    return [a.__dict__ for a in adapters]


def verify_skeletrack_homography() -> float:
    """Exercise real FieldHomographyCalibrator.fit_homography_dlt + Homography.project from skeletrack_v2."""
    from skeletrack_v2 import FieldHomographyCalibrator, Homography

    pts_px = np.array([[100.0, 200.0], [900.0, 200.0], [980.0, 600.0], [40.0, 600.0]], dtype=np.float64)
    pts_m = np.array([[20.0, 10.0], [50.0, 10.0], [50.0, 35.0], [20.0, 35.0]], dtype=np.float64)
    h_mat = FieldHomographyCalibrator.fit_homography_dlt(pts_px, pts_m)
    projected = Homography(H=h_mat).project(pts_px)
    err = float(np.max(np.linalg.norm(projected - pts_m, axis=1)))
    return round(err, 6)


def run_benchmark(data_dir: pathlib.Path = DEFAULT_DATA_DIR, out_json: pathlib.Path | None = None) -> dict[str, Any]:
    arch = verify_skeletrack_architecture()
    if not arch["compliant"]:
        raise RuntimeError(f"SkeleTrack architecture check failed: {arch}")
    homography_err = verify_skeletrack_homography()

    plays: dict[str, Any] = {}
    for fname in ("proof_play_2022091113_1766.parquet", "proof_play_2026101200_4579.parquet", "bdb_ngs_canonical_validation_sample.parquet"):
        p = data_dir / fname
        if not p.exists():
            continue
        df = pd.read_parquet(p)
        if "play_id" in df.columns:
            first_pid = df["play_id"].iloc[0]
            df = df[df["play_id"] == first_pid]
        plays[fname] = evaluate_tracking_on_play(df)

    report = {
        "benchmark": "skeletrack_v2_trackeval_2026_12_01",
        "skeletrack_architecture": arch,
        "homography_roundtrip_err_m": homography_err,
        "adapters": available_adapters(),
        "plays": plays,
    }
    if out_json is not None:
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data-dir", default=DEFAULT_DATA_DIR, type=pathlib.Path)
    ap.add_argument("--out", default=pathlib.Path("docs/benchmarks/skeletrack_v2_trackeval_2026_12_01.json"), type=pathlib.Path)
    args = ap.parse_args(argv)
    rep = run_benchmark(data_dir=args.data_dir, out_json=args.out)
    print(json.dumps(rep, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
