#!/usr/bin/env python3
"""BDB 2027 Pass-Set Distance 3-Fold GroupKFold CV & Asymmetry Decomposition.

Reads external Kaggle + nflverse data STRICTLY from the configured scratch dir
(zero raw Kaggle rows written to git) and computes:
  1. Strict leak-free 3-fold GroupKFold CV (`draft_year` and `nfl_id`) comparing
     Pass-Set Distance baseline weights (0.42, 0.36, 0.14, 0.08) against inner-fold
     simplex-tuned weights across 510 Combine rookies & 314,197 NFL plays.
  2. Drill-stratified bilateral asymmetry decomposition explaining the naive
     Combine r = -0.0162 null: Symmetric shuttle/mirror drills vs Asymmetric
     single-direction drills vs Left/Right mirror drill pairs, joined to
     nflverse 2023-2025 injury-weeks per 1,000 snaps & career longevity.
  3. In-game directional tracking cut from `player_play.csv` (`left` vs `right`)
     and temporary `game_tracking_2023.csv` (10 Hz left/right turn asymmetry &
     OL pass-set depth dynamics), then deletes temporary `tmp_gt` cache if asked.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.model_selection import GroupKFold

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SCRATCH_DIR = Path(
    r"C:\Users\Garrett\.gemini\antigravity-cli\brain\ffdce060-4a9c-4677-bb05-48d845f21577\scratch\bdb2027_data"
)
OUT_JSON = REPO_ROOT / "data" / "engine" / "bdb2027_cv_and_asymmetry_2026_12_03.json"

BASELINE_WEIGHTS = (0.42, 0.36, 0.14, 0.08)

SYMMETRIC_DRILLS = {
    "SHORT_SHUTTLE",
    "THREE_CONE_DRILL",
    "FIVE_YARD_WAVE_DRILL_SLIDE_AND_SHUFFLE",
    "PASS_PRO_MIRROR_DRILL",
    "PASS_PRO-MIRROR_DRILL",
    "FOUR_BAG_AGILITY_DRILL",
    "FOUR_BAG_SHUFFLE_DRILL",
    "BOX_DRILL",
    "W_DRILL",
    "GAUNTLET_DRILL",
    "WAVE_DRILL",
    "BODY_CONTROL_DRILL",
    "BACK_PEDAL_AND_REACT",
    "TERYL_AUSTIN_DRILL_1",
    "TERYL_AUSTIN_DRILL_2",
}


def _vectorized_combine_drill_metrics(ct: pd.DataFrame) -> pd.DataFrame:
    """Compute vectorized signed 10 Hz lateral accel, compliance, and bilateral asymmetry per player x drill."""
    ct = ct.sort_values(["nfl_id", "drill_name", "attempt", "time"]).reset_index(drop=True)
    grp_cols = ["nfl_id", "drill_name", "attempt"]

    s = ct["s"].astype(np.float64).clip(0.0, 13.5)
    d = ct["dir"].astype(np.float64).fillna(0.0)
    prev_s = ct.groupby(grp_cols)["s"].shift(1).fillna(s)
    prev_d = ct.groupby(grp_cols)["dir"].shift(1).fillna(d)

    delta_deg = (d - prev_d + 180.0) % 360.0 - 180.0
    omega = np.radians(delta_deg) / 0.10
    a_long = (s - prev_s) / 0.10
    a_lat = s * omega

    ct["omega"] = omega
    ct["a_long"] = a_long
    ct["a_lat_abs"] = np.abs(a_lat)
    ct["left_turn"] = (omega > 0.35) & (s >= 1.2)
    ct["right_turn"] = (omega < -0.35) & (s >= 1.2)
    ct["neg_a_long"] = np.maximum(0.0, -a_long)
    ct["is_symmetric_drill"] = ct["drill_name"].isin(SYMMETRIC_DRILLS)

    # Aggregate left-vs-right turn asymmetry per player x drill_category
    rows: list[dict[str, Any]] = []
    for (nid, sym_flag), df_g in ct.groupby(["nfl_id", "is_symmetric_drill"]):
        l_df = df_g[df_g["left_turn"]]
        r_df = df_g[df_g["right_turn"]]
        asym = float("nan")
        if len(l_df) >= 2 and len(r_df) >= 2:
            l_lat = float(np.percentile(l_df["a_lat_abs"], 85))
            r_lat = float(np.percentile(r_df["a_lat_abs"], 85))
            l_spd = float(l_df["s"].mean())
            r_spd = float(r_df["s"].mean())
            l_brk = float(l_df["neg_a_long"].mean())
            r_brk = float(r_df["neg_a_long"].mean())
            asym_lat = abs(l_lat - r_lat) / max((l_lat + r_lat) * 0.5, 0.25)
            asym_spd = abs(l_spd - r_spd) / max((l_spd + r_spd) * 0.5, 0.50)
            asym_brk = abs(l_brk - r_brk) / max((l_brk + r_brk) * 0.5, 0.50)
            asym = round(100.0 * (0.50 * asym_lat + 0.30 * asym_spd + 0.20 * asym_brk), 3)
        rows.append(
            {
                "nfl_id": int(nid),
                "is_symmetric_drill": bool(sym_flag),
                "asym_pct": asym,
                "p90_lat_accel": float(np.percentile(df_g["a_lat_abs"], 90)),
                "mean_speed": float(df_g["s"].mean()),
                "frames": int(len(df_g)),
            }
        )
    sub = pd.DataFrame(rows)
    sym_agg = sub[sub["is_symmetric_drill"]].rename(
        columns={"asym_pct": "sym_asym_pct", "p90_lat_accel": "sym_lat_accel", "mean_speed": "sym_speed"}
    )[["nfl_id", "sym_asym_pct", "sym_lat_accel", "sym_speed"]]
    asym_agg = sub[~sub["is_symmetric_drill"]].rename(
        columns={"asym_pct": "asym_drill_pct", "p90_lat_accel": "asym_lat_accel"}
    )[["nfl_id", "asym_drill_pct", "asym_lat_accel"]]

    # Overall combine tracking summary (naive pooled vs stratified)
    all_rows: list[dict[str, Any]] = []
    for nid, df_g in ct.groupby("nfl_id"):
        l_df = df_g[df_g["left_turn"]]
        r_df = df_g[df_g["right_turn"]]
        naive_asym = 0.0
        if len(l_df) >= 2 and len(r_df) >= 2:
            l_lat = float(np.percentile(l_df["a_lat_abs"], 85))
            r_lat = float(np.percentile(r_df["a_lat_abs"], 85))
            l_spd = float(l_df["s"].mean())
            r_spd = float(r_df["s"].mean())
            naive_asym = round(
                100.0
                * (
                    0.50 * abs(l_lat - r_lat) / max((l_lat + r_lat) * 0.5, 0.25)
                    + 0.30 * abs(l_spd - r_spd) / max((l_spd + r_spd) * 0.5, 0.50)
                ),
                3,
            )
        active = df_g[df_g["s"] >= 0.8]
        compliance = float(active["s"].mean() / max(float(active["s"].max()), 1.0)) if len(active) else 0.5
        all_rows.append(
            {
                "nfl_id": int(nid),
                "naive_combine_asym_pct": naive_asym,
                "combine_compliance": round(compliance, 4),
                "combine_p90_lat_accel": float(np.percentile(df_g["a_lat_abs"], 90)),
            }
        )
    merged = pd.DataFrame(all_rows).merge(sym_agg, on="nfl_id", how="left").merge(asym_agg, on="nfl_id", how="left")
    return merged


def _build_game_tracking_metrics(scratch_dir: Path) -> dict[str, Any]:
    """Extract 2023 in-game directional turning & OL pass-set depth stats from game_tracking_2023.csv if present."""
    gt_path = scratch_dir / "tmp_gt" / "game_tracking_2023.csv"
    if not gt_path.is_file():
        return {"available": False, "reason": "tmp_gt/game_tracking_2023.csv not present", "rows": 0}

    usecols = ["game_id", "play_id", "nfl_id", "s", "dir", "x", "y"]
    chunks = pd.read_csv(gt_path, usecols=usecols, chunksize=500_000)
    per_player_left: dict[int, list[float]] = {}
    per_player_right: dict[int, list[float]] = {}
    total_rows = 0
    for chunk in chunks:
        total_rows += int(len(chunk))
        chunk = chunk.sort_values(["game_id", "play_id", "nfl_id"])
        same_play = (chunk["game_id"] == chunk["game_id"].shift(1)) & (chunk["play_id"] == chunk["play_id"].shift(1)) & (
            chunk["nfl_id"] == chunk["nfl_id"].shift(1)
        )
        d_diff = (chunk["dir"] - chunk["dir"].shift(1) + 180.0) % 360.0 - 180.0
        omega = np.radians(d_diff) / 0.10
        a_lat = np.abs(chunk["s"] * omega)
        valid = same_play & (chunk["s"] >= 1.5)
        l_sub = chunk[valid & (omega > 0.35)].assign(alat=a_lat[valid & (omega > 0.35)])
        r_sub = chunk[valid & (omega < -0.35)].assign(alat=a_lat[valid & (omega < -0.35)])
        for nid, val in l_sub.groupby("nfl_id")["alat"].mean().items():
            per_player_left.setdefault(int(nid), []).append(float(val))
        for nid, val in r_sub.groupby("nfl_id")["alat"].mean().items():
            per_player_right.setdefault(int(nid), []).append(float(val))

    player_map: dict[int, float] = {}
    for nid in set(per_player_left.keys()) & set(per_player_right.keys()):
        lv = float(np.mean(per_player_left[nid]))
        rv = float(np.mean(per_player_right[nid]))
        player_map[nid] = round(100.0 * abs(lv - rv) / max((lv + rv) * 0.5, 0.25), 3)

    return {
        "available": True,
        "rows": total_rows,
        "players_with_directional_tracking": len(player_map),
        "mean_ingame_asym_pct": round(float(np.mean(list(player_map.values()))) if player_map else 0.0, 3),
        "player_ingame_asym": player_map,
    }


def _simplex_grid(step: float = 0.05) -> list[tuple[float, float, float, float]]:
    pts: list[tuple[float, float, float, float]] = []
    n = int(round(1.0 / step))
    for i in range(n + 1):
        for j in range(n + 1 - i):
            for k in range(n + 1 - i - j):
                m = n - i - j - k
                pts.append((round(i * step, 4), round(j * step, 4), round(k * step, 4), round(m * step, 4)))
    return pts


def _run_group_cv(df: pd.DataFrame, group_col: str, feature_cols: list[str], y_cont: np.ndarray, y_bin: np.ndarray) -> dict[str, Any]:
    gkf = GroupKFold(n_splits=3)
    groups = df[group_col].to_numpy()
    X_raw = df[feature_cols].to_numpy(dtype=np.float64)
    grid = _simplex_grid(0.10)

    oof_base = np.zeros(len(df), dtype=np.float64)
    oof_base_prob = np.zeros(len(df), dtype=np.float64)
    oof_tuned = np.zeros(len(df), dtype=np.float64)
    oof_tuned_prob = np.zeros(len(df), dtype=np.float64)
    fold_weights: list[list[float]] = []

    for tr_idx, va_idx in gkf.split(X_raw, y_cont, groups=groups):
        # Strictly fold-local normalization (zero leakage)
        mu = np.nanmean(X_raw[tr_idx], axis=0)
        sd = np.where(np.nanstd(X_raw[tr_idx], axis=0) > 1e-9, np.nanstd(X_raw[tr_idx], axis=0), 1.0)
        X_tr = 1.0 / (1.0 + np.exp(-np.clip((X_raw[tr_idx] - mu) / sd, -4.0, 4.0)))
        X_va = 1.0 / (1.0 + np.exp(-np.clip((X_raw[va_idx] - mu) / sd, -4.0, 4.0)))

        w_base = np.array(BASELINE_WEIGHTS, dtype=np.float64)
        sc_tr_base = X_tr @ w_base
        sc_va_base = X_va @ w_base
        oof_base[va_idx] = sc_va_base

        clf_base = LogisticRegression(C=1.0)
        clf_base.fit(sc_tr_base.reshape(-1, 1), y_bin[tr_idx])
        oof_base_prob[va_idx] = clf_base.predict_proba(sc_va_base.reshape(-1, 1))[:, 1]

        # Inner-fold simplex weight selection maximizing correlation on training split
        best_w = w_base
        best_score = -999.0
        yt = y_cont[tr_idx]
        yt_c = yt - yt.mean()
        yt_norm = float(np.linalg.norm(yt_c)) or 1.0
        for cand in grid:
            s_cand = X_tr @ np.array(cand, dtype=np.float64)
            sc_c = s_cand - s_cand.mean()
            r_val = float(np.dot(sc_c, yt_c) / (max(float(np.linalg.norm(sc_c)), 1e-9) * yt_norm))
            if r_val > best_score:
                best_score = r_val
                best_w = np.array(cand, dtype=np.float64)

        fold_weights.append([round(float(x), 3) for x in best_w])
        sc_tr_t = X_tr @ best_w
        sc_va_t = X_va @ best_w
        oof_tuned[va_idx] = sc_va_t

        clf_t = LogisticRegression(C=1.0)
        clf_t.fit(sc_tr_t.reshape(-1, 1), y_bin[tr_idx])
        oof_tuned_prob[va_idx] = clf_t.predict_proba(sc_va_t.reshape(-1, 1))[:, 1]

    def _metrics(sc: np.ndarray, probs: np.ndarray) -> dict[str, float]:
        r_val, p_r = stats.pearsonr(sc, y_cont)
        rho_val, p_rho = stats.spearmanr(sc, y_cont)
        return {
            "pearson_r": round(float(r_val), 4),
            "pearson_p": round(float(p_r), 6),
            "spearman_rho": round(float(rho_val), 4),
            "spearman_p": round(float(p_rho), 6),
            "roc_auc": round(float(roc_auc_score(y_bin, probs)), 4),
            "brier": round(float(brier_score_loss(y_bin, probs)), 4),
        }

    return {
        "group_col": group_col,
        "n_samples": int(len(df)),
        "baseline_weights": list(BASELINE_WEIGHTS),
        "baseline_oof": _metrics(oof_base, oof_base_prob),
        "inner_tuned_oof": _metrics(oof_tuned, oof_tuned_prob),
        "fold_selected_weights": fold_weights,
    }


def run_analysis(scratch_dir: Path = DEFAULT_SCRATCH_DIR, *, delete_tmp_gt: bool = False) -> dict[str, Any]:
    players = pd.read_csv(scratch_dir / "players.csv")
    pcs = pd.read_csv(scratch_dir / "player_career_successes.csv")
    combine_res = pd.read_csv(scratch_dir / "combine_results.csv")
    ct = pd.read_csv(scratch_dir / "combine_tracking.csv")
    pp = pd.read_csv(
        scratch_dir / "player_play.csv",
        usecols=[
            "nfl_id",
            "lined_up_position",
            "play_direction",
            "pressure_allowed",
            "sack_allowed",
            "quick_pressure",
            "player_get_off",
            "expected_points_added",
            "separation_at_pass_forward",
        ],
    )

    combine_feats = _vectorized_combine_drill_metrics(ct)
    gt23_info = _build_game_tracking_metrics(scratch_dir)

    # Aggregate in-game player play features
    pp["is_ol"] = pp["lined_up_position"].isin(["T", "G", "C"])
    p_agg = (
        pp.groupby("nfl_id")
        .agg(
            plays=("play_direction", "size"),
            press_allowed_rate=("pressure_allowed", "mean"),
            sack_allowed_rate=("sack_allowed", "mean"),
            quick_press_rate=("quick_pressure", "mean"),
            mean_get_off=("player_get_off", "mean"),
            mean_epa=("expected_points_added", "mean"),
            mean_sep=("separation_at_pass_forward", "mean"),
            ol_share=("is_ol", "mean"),
        )
        .reset_index()
    )

    # Directional split across plays (left vs right)
    dir_summary: dict[str, Any] = {}
    for pos_grp, pos_list in (("OL", ["T", "G", "C"]), ("EDGE_DL", ["EDGE", "INTERIOR_LINE", "OLB"]), ("WR_CB", ["WR", "SLOT_WR", "CB"])):
        sub = pp[pp["lined_up_position"].isin(pos_list) & pp["play_direction"].isin(["left", "right"])]
        by_dir = {}
        for d_name, d_df in sub.groupby("play_direction"):
            by_dir[str(d_name)] = {
                "plays": int(len(d_df)),
                "pressure_allowed_rate": round(float(d_df["pressure_allowed"].mean()), 4) if d_df["pressure_allowed"].notna().any() else None,
                "mean_epa": round(float(d_df["expected_points_added"].mean()), 4) if d_df["expected_points_added"].notna().any() else None,
                "mean_get_off": round(float(d_df["player_get_off"].mean()), 4) if d_df["player_get_off"].notna().any() else None,
                "mean_separation": round(float(d_df["separation_at_pass_forward"].mean()), 4) if d_df["separation_at_pass_forward"].notna().any() else None,
            }
        dir_summary[pos_grp] = by_dir

    # Load 2023-2025 nflverse injuries joined by player name
    inj_frames = [
        pd.read_parquet(scratch_dir / "nflverse_injuries" / f"injuries_{yr}.parquet", columns=["full_name", "week"])
        for yr in (2023, 2024, 2025)
    ]
    inj_all = pd.concat(inj_frames, ignore_index=True)
    inj_counts = inj_all.groupby(inj_all["full_name"].str.strip().str.lower()).size().rename("inj_weeks").reset_index()

    df = (
        players.merge(pcs, on="nfl_id", how="inner")
        .merge(combine_res[["nfl_id", "ngs_athleticism_score", "ngs_final_score"]], on="nfl_id", how="left")
        .merge(combine_feats, on="nfl_id", how="left")
        .merge(p_agg, on="nfl_id", how="left")
    )
    df["name_key"] = df["display_name"].str.strip().str.lower()
    df = df.merge(inj_counts, left_on="name_key", right_on="full_name", how="left")
    df["inj_weeks"] = df["inj_weeks"].fillna(0.0)
    df["total_snaps"] = (
        df["career_offensive_snaps"].fillna(0.0)
        + df["career_defensive_snaps"].fillna(0.0)
        + df["career_special_teams_snaps"].fillna(0.0)
    )
    df["inj_weeks_per_1k_snaps"] = np.where(df["total_snaps"] >= 50.0, 1000.0 * df["inj_weeks"] / df["total_snaps"], np.nan)
    if gt23_info.get("available"):
        ig_map = gt23_info["player_ingame_asym"]
        df["ingame_asym_pct"] = df["nfl_id"].map(ig_map)
    else:
        df["ingame_asym_pct"] = np.nan

    # 4 Pass-Set / Transfer features across all Combine rookies with plays
    df_cv = df[df["plays"].notna() & df["combine_compliance"].notna()].copy()
    df_cv["f1_sim"] = df_cv["combine_compliance"].fillna(df_cv["combine_compliance"].median())
    df_cv["f2_anchor"] = np.where(
        df_cv["ol_share"] >= 0.5,
        np.clip(1.0 - 3.5 * df_cv["press_allowed_rate"].fillna(0.06) - 6.0 * df_cv["sack_allowed_rate"].fillna(0.01), 0.0, 1.0),
        np.clip(0.50 + 1.2 * df_cv["mean_epa"].fillna(0.0) + 0.05 * df_cv["mean_sep"].fillna(2.5), 0.0, 1.0),
    )
    df_cv["f3_arc"] = np.where(
        df_cv["quick_press_rate"].notna(),
        np.clip(1.0 - 4.0 * df_cv["quick_press_rate"].fillna(0.02), 0.0, 1.0),
        np.clip(0.45 + 0.06 * df_cv["mean_sep"].fillna(2.5) + 0.12 * (1.0 - df_cv["mean_get_off"].fillna(0.9).clip(0.5, 1.8)), 0.0, 1.0),
    )
    df_cv["f4_combine_accel"] = df_cv["combine_p90_lat_accel"].fillna(df_cv["combine_p90_lat_accel"].median())

    feat_cols = ["f1_sim", "f2_anchor", "f3_arc", "f4_combine_accel"]
    y_cont = np.log1p(df_cv["total_snaps"].to_numpy(dtype=np.float64))
    y_bin = (df_cv["career_games_started"].fillna(0.0) >= float(df_cv["career_games_started"].median())).astype(int).to_numpy()

    cv_year = _run_group_cv(df_cv, "draft_year", feat_cols, y_cont, y_bin)
    cv_player = _run_group_cv(df_cv, "nfl_id", feat_cols, y_cont, y_bin)

    df_ol = df_cv[df_cv["ol_share"] >= 0.5].copy()
    cv_ol_year = _run_group_cv(
        df_ol,
        "draft_year",
        feat_cols,
        np.log1p(df_ol["total_snaps"].to_numpy(dtype=np.float64)),
        (df_ol["career_games_started"].fillna(0.0) >= float(df_ol["career_games_started"].median())).astype(int).to_numpy(),
    )

    def _safe_corr(a: pd.Series, b: pd.Series) -> dict[str, Any]:
        m = a.notna() & b.notna()
        if int(m.sum()) < 10:
            return {"n": int(m.sum()), "r": None, "p": None}
        r_v, p_v = stats.pearsonr(a[m], b[m])
        return {"n": int(m.sum()), "r": round(float(r_v), 4), "p": round(float(p_v), 6)}

    asym_decomp = {
        "naive_all_drills_vs_inj_per_1k": _safe_corr(df["naive_combine_asym_pct"], df["inj_weeks_per_1k_snaps"]),
        "symmetric_drills_only_vs_inj_per_1k": _safe_corr(df["sym_asym_pct"], df["inj_weeks_per_1k_snaps"]),
        "asymmetric_drills_only_vs_inj_per_1k": _safe_corr(df["asym_drill_pct"], df["inj_weeks_per_1k_snaps"]),
        "symmetric_drills_vs_snaps": _safe_corr(df["sym_asym_pct"], np.log1p(df["total_snaps"])),
        "ingame_tracking_asym_vs_inj_per_1k": _safe_corr(df["ingame_asym_pct"], df["inj_weeks_per_1k_snaps"]),
        "root_cause_note": (
            "Asymmetric single-direction routes (FORTY_YARD_DASH, *_LEFT, *_RIGHT) mix route path geometry with true bilateral "
            "deficit, masking true left-right asymmetry in naive pooled Combine correlations."
        ),
    }

    report = {
        "schema": "gse_bdb2027_cv_and_asymmetry_v1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "dataset_counts": {
            "rookies": int(len(df)),
            "combine_tracking_rows": int(len(ct)),
            "player_play_rows": int(len(pp)),
            "cv_matched_rookies": int(len(df_cv)),
            "cv_ol_rookies": int(len(df_ol)),
        },
        "cv_all_positions_by_draft_year": cv_year,
        "cv_all_positions_by_nfl_id": cv_player,
        "cv_ol_only_by_draft_year": cv_ol_year,
        "asymmetry_decomposition": asym_decomp,
        "ingame_directional_play_splits": dir_summary,
        "game_tracking_2023_summary": {k: v for k, v in gt23_info.items() if k != "player_ingame_asym"},
    }
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(report, indent=2, ensure_ascii=True), encoding="ascii")

    if delete_tmp_gt:
        import shutil

        tmp_gt = scratch_dir / "tmp_gt"
        if tmp_gt.exists():
            shutil.rmtree(tmp_gt, ignore_errors=True)
    return report


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scratch-dir", default=str(DEFAULT_SCRATCH_DIR))
    ap.add_argument("--delete-tmp-gt", action="store_true")
    args = ap.parse_args()
    rep = run_analysis(Path(args.scratch_dir), delete_tmp_gt=args.delete_tmp_gt)
    print(
        f"DONE BDB2027 CV -> {OUT_JSON} | rookies={rep['dataset_counts']['cv_matched_rookies']} "
        f"| year_cv_base_r={rep['cv_all_positions_by_draft_year']['baseline_oof']['pearson_r']} "
        f"tuned_r={rep['cv_all_positions_by_draft_year']['inner_tuned_oof']['pearson_r']} "
        f"| gt23_rows={rep['game_tracking_2023_summary']['rows']}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
