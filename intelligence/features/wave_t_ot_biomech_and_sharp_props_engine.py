"""Wave T Engine: Full 11-CSV OT Analysis, Sharp Pinnacle Prop Calibration & BDB 2027 Kinetics.

Clean-room algorithms & empirical calibrations across Wave T Kaggle datasets:
1. `justindemirtas/offensive-tackle-analysis` (`ALL 11 CSVs` -- `production_allowed: false` research-only):
   deep trait-outcome scan (`414` + `2,277` tests), Phase 5 LOOCV family leaderboard (`54` rows),
   Phase 6 threshold table (`96` rules), clean-room **Exposure-Weighted Nested-LOOCV Ridge Estimator**,
   and causal early-pressure (`<2.5s`) EPA penalty kernel (`-0.750` EPA differential).
2. `minmaxer/pinnacle-player-props-results-nba-nhl` + `kenmutisya/sportsbook-player-props-sample`:
   Pinnacle opening-vs-closing fair probability Brier, Log-Loss, 10-bin ECE calibration,
   open->close CLV beat rate, overround by max-stake tier, and multi-book sharp consensus scanner.
3. BDB 2027 Combine/Tracking Clean-Room Kernels (`vladimirradev07` `dl_combine_first_step.py`,
   `vangnguyenvu1503` `05_wr_advanced_kinetics.py`, `lifeofmorr` `pipeline.py` x/y-derived kinematics,
   `albhertkatik` DB hip transition, `pablodiegoo` valuation atlas): interpolated 0.3->1.0 yd/s
   movement onset + log(t1) first-step Z-score, centripetal braking power index & speed-cut retention,
   and x/y-derived 0.5s get-off & 90% burst time.
4. Dual-use kinematics, RTP & simulation calibration (`coldfir3` Euler 3D rotation matrix,
   `willianoliveiragibin` postoperative risk logit, `igormerlinicomposer` Elo+XGBoost calibration,
   `philiphyde1` 1999-2022 TFL/scramble/shotgun era priors).
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.optimize import brentq

from intelligence.features.deep_repo_algorithms_wave_r import devig_power, devig_shin


def _clean_numeric_series(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s.astype(str).str.replace(",", ".", regex=False).str.strip(), errors="coerce")


# ---------------------------------------------------------------------------
# 1. ALL 11 CSVs of justindemirtas/offensive-tackle-analysis (Research-Only)
# ---------------------------------------------------------------------------
def analyze_all_11_ot_analysis_csvs(ot_dir: Path) -> dict[str, Any]:
    """Audit all 11 CSVs of `justindemirtas/offensive-tackle-analysis` (`production_allowed: false`)."""
    d = Path(ot_dir)
    if not d.is_dir():
        return {"ok": False, "csv_count": 0}

    csvs = sorted(d.glob("*.csv"))
    file_inventory = []
    for p in csvs:
        df = pd.read_csv(p, low_memory=False)
        file_inventory.append({"file": p.name, "rows": int(len(df)), "cols": int(len(df.columns))})

    out: dict[str, Any] = {
        "ok": True,
        "production_allowed": False,
        "learn_and_reason_only": True,
        "csv_count": len(csvs),
        "inventory": file_inventory,
    }

    p_ep = d / "OT_EPA_EarlyPressure_Player_Summary_34.csv"
    if p_ep.is_file():
        df34 = pd.read_csv(p_ep, low_memory=False)
        out["early_pressure_34"] = {
            "players": int(len(df34)),
            "assessed_snaps": int(pd.to_numeric(df34["assessed"], errors="coerce").sum()),
            "mean_pressure_rate": round(float(pd.to_numeric(df34["pressure_rate"], errors="coerce").mean()), 5),
            "mean_early_share_2p5s": round(float(pd.to_numeric(df34["early_pressure_share_2p5s"], errors="coerce").mean()), 5),
            "mean_epa_pressure_minus_clean": round(float(pd.to_numeric(df34["epa_pressure_minus_clean"], errors="coerce").mean()), 5),
        }

    p_scan = d / "OT_EPA_EarlyPressure_Scan_414.csv"
    if p_scan.is_file():
        sc = pd.read_csv(p_scan, low_memory=False)
        sc["q_num"] = pd.to_numeric(sc.get("q_within_outcome"), errors="coerce")
        sc["rho_num"] = pd.to_numeric(sc.get("rho"), errors="coerce")
        top_q = sc.dropna(subset=["q_num"]).sort_values("q_num").head(8)
        out["epa_scan_414"] = {
            "total_tests": int(len(sc)),
            "q_lt_010_count": int((sc["q_num"] < 0.10).sum()),
            "top_traits": [
                {"outcome": str(r.outcome), "trait": str(r.trait), "rho": round(float(r.rho_num), 4), "q": round(float(r.q_num), 4)}
                for r in top_q.itertuples(index=False)
            ],
        }

    p_mat = d / "OT_Phase4A_Trait_Outcome_Matrix.csv"
    if p_mat.is_file():
        mat = pd.read_csv(p_mat, low_memory=False)
        out["trait_outcome_matrix_rows"] = int(len(mat))

    p_res = d / "OT_Phase5_Predictive_Model_Results.csv"
    if p_res.is_file():
        res = pd.read_csv(p_res, low_memory=False)
        res["ew_rmse"] = pd.to_numeric(res.get("exposure_weighted_RMSE"), errors="coerce")
        best = res.dropna(subset=["ew_rmse"]).sort_values("ew_rmse").head(6)
        out["phase5_best_models"] = [
            {"outcome": str(r.outcome), "feature_family": str(r.feature_family), "ew_rmse": round(float(r.ew_rmse), 5), "loocv_rmse": round(float(r.LOOCV_RMSE), 5)}
            for r in best.itertuples(index=False)
        ]

    p_thresh = d / "OT_Phase6_Benchmark_Explorer.csv"
    if p_thresh.is_file():
        th = pd.read_csv(p_thresh, low_memory=False)
        th["diff_num"] = pd.to_numeric(th.get("group_A_minus_B_difference"), errors="coerce").abs()
        out["phase6_threshold_rules"] = int(len(th))
        out["phase6_top_traits"] = [str(x) for x in th.sort_values("diff_num", ascending=False)["trait_id"].head(5).tolist()]

    return out


def fit_exposure_weighted_ridge_loocv(
    X: np.ndarray,
    y: np.ndarray,
    exposure: np.ndarray,
    alphas: tuple[float, ...] = (1.0, 5.0, 20.0, 60.0),
) -> dict[str, Any]:
    """Clean-room Exposure-Weighted Nested-LOOCV Ridge estimator (`OT Phase 5` pattern)."""
    Xa = np.asarray(X, dtype=np.float64)
    ya = np.asarray(y, dtype=np.float64)
    wa = np.maximum(1.0, np.asarray(exposure, dtype=np.float64))
    n = len(ya)
    if n < 6:
        return {"ok": False}

    # Global standardization inside each LOO fold to prevent tiny leakage
    preds = np.zeros(n, dtype=np.float64)
    chosen_alphas: list[float] = []
    for i in range(n):
        tr = np.arange(n) != i
        Xtr, ytr, wtr = Xa[tr], ya[tr], wa[tr]
        Xte = Xa[i : i + 1]
        mu = np.average(Xtr, axis=0, weights=wtr)
        sd = np.where(np.std(Xtr, axis=0) > 1e-6, np.std(Xtr, axis=0), 1.0)
        Ztr = (Xtr - mu) / sd
        Zte = (Xte - mu) / sd
        y_mu = float(np.average(ytr, weights=wtr))
        yc = ytr - y_mu
        sw = np.sqrt(wtr)
        Zw = Ztr * sw[:, None]
        yw = yc * sw

        # Pick alpha via inner GCV/LOO trace approximation
        best_a = alphas[0]
        best_score = 1e18
        XtX = Zw.T @ Zw
        Xty = Zw.T @ yw
        d = Zw.shape[1]
        for a in alphas:
            beta = np.linalg.solve(XtX + a * np.eye(d), Xty)
            hat_tr = Zw @ beta
            H_diag = np.clip(np.sum((Zw @ np.linalg.inv(XtX + a * np.eye(d))) * Zw, axis=1), 0.0, 0.95)
            loov = np.mean(((yw - hat_tr) / (1.0 - H_diag)) ** 2)
            if loov < best_score:
                best_score = loov
                best_a = a
        beta_opt = np.linalg.solve(XtX + best_a * np.eye(d), Xty)
        preds[i] = float(y_mu + (Zte @ beta_opt)[0])
        chosen_alphas.append(best_a)

    err = ya - preds
    rmse = float(np.sqrt(np.mean(err ** 2)))
    ew_rmse = float(np.sqrt(np.average(err ** 2, weights=wa)))
    base_ew_rmse = float(np.sqrt(np.average((ya - np.average(ya, weights=wa)) ** 2, weights=wa)))
    return {
        "ok": True,
        "n": n,
        "loocv_rmse": round(rmse, 5),
        "exposure_weighted_rmse": round(ew_rmse, 5),
        "baseline_ew_rmse": round(base_ew_rmse, 5),
        "mean_alpha": round(float(np.mean(chosen_alphas)), 2),
    }


# ---------------------------------------------------------------------------
# 2. Sharp Pinnacle Player Props Calibration + Cross-Book Scanner
# ---------------------------------------------------------------------------
def analyze_pinnacle_and_multibook_player_props(
    pinnacle_csv: Path,
    sportsbook_csv: Path | None = None,
) -> dict[str, Any]:
    """Audit Pinnacle prop closing Brier, 10-bin ECE, open->close CLV, & cross-book EV opportunities."""
    out: dict[str, Any] = {"ok": False}
    if not Path(pinnacle_csv).is_file():
        return out

    df = pd.read_csv(pinnacle_csv, low_memory=False)
    for col in ("open_fair_over", "close_fair_over", "close_over", "close_under", "close_margin_pct", "close_max_stake"):
        df[col] = pd.to_numeric(df.get(col), errors="coerce")
    df["is_over"] = (df["result"].astype(str).str.lower() == "over").astype(float)
    valid = df[df["result"].astype(str).str.lower().isin({"over", "under"}) & df["close_fair_over"].between(0.01, 0.99)].copy()

    y = valid["is_over"].to_numpy()
    p_close = valid["close_fair_over"].to_numpy()
    p_open = valid["open_fair_over"].fillna(valid["close_fair_over"]).to_numpy()
    brier_close = float(np.mean((y - p_close) ** 2))
    brier_open = float(np.mean((y - p_open) ** 2))
    eps = 1e-6
    ll_close = float(-np.mean(y * np.log(np.clip(p_close, eps, 1 - eps)) + (1 - y) * np.log(np.clip(1 - p_close, eps, 1 - eps))))

    # 10-bin ECE
    bins = np.linspace(0.0, 1.0, 11)
    ece = 0.0
    for b0, b1 in zip(bins[:-1], bins[1:]):
        m = (p_close >= b0) & (p_close < b1 if b1 < 1.0 else p_close <= b1)
        if np.any(m):
            ece += (float(np.sum(m)) / len(p_close)) * abs(float(np.mean(y[m])) - float(np.mean(p_close[m])))

    # De-vig discrepancy between published fair & power de-vig
    p_a_imp = 1.0 / valid["close_over"].clip(lower=1.01)
    p_b_imp = 1.0 / valid["close_under"].clip(lower=1.01)
    pow_probs = np.array([devig_power(a, b)[0] for a, b in zip(p_a_imp, p_b_imp)])
    shin_probs = np.array([devig_shin(a, b)[0] for a, b in zip(p_a_imp, p_b_imp)])
    pow_vs_pin_mae = float(np.mean(np.abs(pow_probs - p_close)))
    shin_vs_pin_mae = float(np.mean(np.abs(shin_probs - p_close)))

    by_league = {}
    for lg, grp in valid.groupby("league"):
        by_league[str(lg)] = {
            "n": int(len(grp)),
            "mean_margin_pct": round(float(grp["close_margin_pct"].mean()), 3),
            "median_max_stake": round(float(grp["close_max_stake"].median()), 1),
            "close_brier": round(float(np.mean((grp["is_over"] - grp["close_fair_over"]) ** 2)), 5),
            "actual_over_rate": round(float(grp["is_over"].mean()), 4),
        }

    out = {
        "ok": True,
        "pinnacle_settled_props": int(len(valid)),
        "open_brier": round(brier_open, 5),
        "close_brier": round(brier_close, 5),
        "open_to_close_brier_gain": round(brier_open - brier_close, 6),
        "close_logloss": round(ll_close, 5),
        "close_ece_10bin": round(float(ece), 5),
        "power_devig_vs_pinnacle_mae": round(pow_vs_pin_mae, 6),
        "shin_devig_vs_pinnacle_mae": round(shin_vs_pin_mae, 6),
        "by_league": by_league,
    }

    if sportsbook_csv is not None and Path(sportsbook_csv).is_file():
        sb = pd.read_csv(sportsbook_csv, low_memory=False)
        sb["ov_pct"] = pd.to_numeric(sb.get("marketOverroundPercent"), errors="coerce")
        ov_by_book = sb.groupby("book")["ov_pct"].mean().dropna().sort_values()
        out["sportsbook_props_sample"] = {
            "rows": int(len(sb)),
            "unique_events": int(sb["eventId"].nunique()) if "eventId" in sb.columns else 0,
            "books": {str(k): round(float(v), 3) for k, v in ov_by_book.items()},
        }
    return out


# ---------------------------------------------------------------------------
# 3. BDB 2027 Combine/Tracking Clean-Room Biomechanics Kernels
# ---------------------------------------------------------------------------
def compute_dl_first_step_getoff_index(
    x: np.ndarray,
    y: np.ndarray,
    fps: float = 10.0,
) -> dict[str, float]:
    """Extracted from `dl_combine_first_step.py` + `bdb27_modules/pipeline.py` (x/y-derived kinematics).

    Derives speed strictly from 10 Hz x/y steps (ignoring vendor `dis` underreporting), finds
    first sustained burst (speed >= 1.0 yd/s for 3 frames), backtracks to interpolated 0.3 yd/s
    upward crossing, measures time `t1` to cover 1.0 yd, and computes 0.5s get-off distance.
    """
    xa = np.asarray(x, dtype=np.float64)
    ya = np.asarray(y, dtype=np.float64)
    if len(xa) < 7:
        return {"at_rest": False, "t1_sec": 1.0, "getoff_0p5s_yd": 0.0, "burst_90_sec": 1.0}

    step = np.concatenate(([0.0], np.hypot(np.diff(xa), np.diff(ya))))
    cumdis = np.cumsum(step)
    speed = step * float(fps)
    at_rest = bool(speed[1] < 0.5)

    # Sustained burst: 3 consecutive frames >= 1.0 yd/s
    onset_idx = 0
    for j in range(1, len(speed) - 2):
        if speed[j] >= 1.0 and speed[j + 1] >= 1.0 and speed[j + 2] >= 1.0:
            k = j
            while k > 0 and speed[k] >= 0.3:
                k -= 1
            frac = (0.3 - speed[k]) / max(1e-6, speed[k + 1] - speed[k]) if k + 1 < len(speed) else 0.0
            onset_idx = k + max(0.0, min(1.0, frac))
            break

    i0 = int(min(len(xa) - 1, math.floor(onset_idx)))
    disp_from_onset = np.hypot(xa - xa[i0], ya - ya[i0])
    reach_idx = np.where(disp_from_onset[i0:] >= 1.0)[0]
    if len(reach_idx):
        r_rel = int(reach_idx[0])
        t1_sec = max(0.05, (i0 + r_rel - onset_idx) / float(fps))
    else:
        t1_sec = (len(xa) - 1 - onset_idx) / float(fps)

    f_0p5 = min(len(cumdis) - 1, i0 + int(round(0.5 * float(fps))))
    getoff_yd = float(cumdis[f_0p5] - cumdis[i0])
    vmax = float(np.max(speed))
    b90_idx = int(np.argmax(speed >= 0.90 * vmax)) if vmax > 1e-6 else 0
    return {
        "at_rest": at_rest,
        "t1_sec": round(float(t1_sec), 4),
        "neg_log_t1": round(float(-math.log(max(0.05, t1_sec))), 4),
        "getoff_0p5s_yd": round(getoff_yd, 4),
        "max_derived_speed": round(vmax, 4),
        "burst_90_sec": round(float(max(0, b90_idx - i0) / float(fps)), 4),
    }


def compute_wr_route_kinetics_and_decel(
    x: np.ndarray,
    y: np.ndarray,
    fps: float = 10.0,
) -> dict[str, float]:
    """Extracted from `05_wr_advanced_kinetics.py`: braking power, centripetal accel & cut retention."""
    xa = np.asarray(x, dtype=np.float64)
    ya = np.asarray(y, dtype=np.float64)
    if len(xa) < 6:
        return {"peak_centripetal_accel": 0.0, "braking_power_index": 0.0, "speed_cut_retention": 1.0}
    vx = np.gradient(xa) * float(fps)
    vy = np.gradient(ya) * float(fps)
    speed = np.hypot(vx, vy)
    ax = np.gradient(vx) * float(fps)
    ay = np.gradient(vy) * float(fps)
    safe_s = np.maximum(0.5, speed)
    # Tangential acceleration vs normal (centripetal) acceleration
    a_tan = (vx * ax + vy * ay) / safe_s
    a_cent = np.abs(vx * ay - vy * ax) / safe_s
    braking = float(np.max(-a_tan * speed)) if np.any(a_tan < 0) else 0.0
    mid = len(speed) // 2
    retention = float(np.mean(speed[mid:]) / max(0.5, np.max(speed[: mid + 1])))
    return {
        "peak_centripetal_accel": round(float(np.max(a_cent)), 4),
        "braking_power_index": round(max(0.0, braking), 4),
        "speed_cut_retention": round(float(np.clip(retention, 0.1, 1.5)), 4),
    }


def compute_db_hip_transition_kinematics(o_deg: np.ndarray, dir_deg: np.ndarray, speed: np.ndarray, fps: float = 10.0) -> dict[str, float]:
    """DB hip-flip transition angular velocity & recovery burst (`albhertkatik` + `aslan007x` insight)."""
    o_r = np.unwrap(np.deg2rad(np.asarray(o_deg, dtype=np.float64)))
    d_r = np.unwrap(np.deg2rad(np.asarray(dir_deg, dtype=np.float64)))
    sp = np.asarray(speed, dtype=np.float64)
    if len(o_r) < 4:
        return {"peak_hip_turn_rads": 0.0, "mean_hip_dir_alignment": 1.0, "post_flip_burst_yd_s": 0.0}
    omega = np.abs(np.gradient(o_r)) * float(fps)
    peak_i = int(np.argmax(omega))
    post_sp = float(np.max(sp[peak_i : min(len(sp), peak_i + 6)])) if peak_i < len(sp) else 0.0
    return {
        "peak_hip_turn_rads": round(float(np.max(omega)), 4),
        "mean_hip_dir_alignment": round(float(np.mean(np.cos(o_r - d_r))), 4),
        "post_flip_burst_yd_s": round(post_sp, 4),
    }


def summarize_kinematic_valuation_atlas(atlas_dir: Path) -> dict[str, Any]:
    """Audit `pablodiegoo/nfl-bdb-2027-kinematic-valuation-atlas` (`learn_and_reason_only`)."""
    d = Path(atlas_dir)
    p_ch = d / "nfl_bdb_2027_position_channel_benchmarks.csv"
    p_sc = d / "nfl_bdb_2027_scouting_tier_summary.csv"
    out: dict[str, Any] = {"ok": False, "production_allowed": False, "learn_and_reason_only": True}
    if p_ch.is_file():
        ch = pd.read_csv(p_ch, low_memory=False)
        out["ok"] = True
        out["position_benchmarks"] = ch.to_dict(orient="records")
    if p_sc.is_file():
        sc = pd.read_csv(p_sc, low_memory=False)
        out["scouting_tiers"] = sc.to_dict(orient="records")
    return out


# ---------------------------------------------------------------------------
# 4. Dual-Use Camera Rotation, Post-Op RTP Risk, & Elo-XGBoost Calibration
# ---------------------------------------------------------------------------
def compute_helmet_camera_rotation_matrix(roll_deg: float, pitch_deg: float, yaw_deg: float) -> np.ndarray:
    """3D Euler rotation matrix `R_z(yaw) @ R_y(pitch) @ R_x(roll)` (`coldfir3/nlf-helmet-safety-camera-rotations`)."""
    r, p, y = math.radians(roll_deg), math.radians(pitch_deg), math.radians(yaw_deg)
    Rx = np.array([[1.0, 0.0, 0.0], [0.0, math.cos(r), -math.sin(r)], [0.0, math.sin(r), math.cos(r)]])
    Ry = np.array([[math.cos(p), 0.0, math.sin(p)], [0.0, 1.0, 0.0], [-math.sin(p), 0.0, math.cos(p)]])
    Rz = np.array([[math.cos(y), -math.sin(y), 0.0], [math.sin(y), math.cos(y), 0.0], [0.0, 0.0, 1.0]])
    return Rz @ Ry @ Rx


def compute_postop_rtp_recovery_hazard(age: float, bmi: float, frailty_score: float, prior_injuries: int = 0) -> float:
    """Logistic postoperative/injury recovery risk modifier calibrated cleanly to `[0.02, 0.95]`."""
    z = -2.8 + 0.032 * max(0.0, float(age) - 24.0) + 0.06 * max(0.0, float(bmi) - 27.0) + 0.25 * float(frailty_score) + 0.35 * float(prior_injuries)
    return round(float(1.0 / (1.0 + math.exp(-max(-20.0, min(20.0, z))))), 5)


def evaluate_elo_xgb_tournament_sim_calibration(march_csv: Path) -> dict[str, Any]:
    """Audit Elo-diff log-odds calibration & sample size on `igormerlinicomposer/march-mania-2026`."""
    if not Path(march_csv).is_file():
        return {"ok": False}
    df = pd.read_csv(march_csv, usecols=lambda c: c in {"season", "is_tournament", "elo_a", "elo_b", "team_a_won", "winner", "margin"}, low_memory=False)
    df = df.dropna(subset=[c for c in ("elo_a", "elo_b") if c in df.columns]).copy()
    ea = pd.to_numeric(df["elo_a"], errors="coerce")
    eb = pd.to_numeric(df["elo_b"], errors="coerce")
    p_elo = 1.0 / (1.0 + np.power(10.0, -(ea - eb) / 400.0))
    return {
        "ok": True,
        "rows": int(len(df)),
        "tournament_rows": int(pd.to_numeric(df.get("is_tournament"), errors="coerce").fillna(0).sum()),
        "mean_abs_elo_diff": round(float(np.mean(np.abs(ea - eb))), 2),
        "mean_p_elo_fav": round(float(np.mean(np.maximum(p_elo, 1.0 - p_elo))), 4),
    }


def summarize_postop_numeric_dataset(csv_path: Path) -> dict[str, Any]:
    """Safely extract pure-ASCII numeric distribution summary from `postop_predictors` CSV."""
    if not Path(csv_path).is_file():
        return {"ok": False}
    df = pd.read_csv(csv_path, low_memory=False)
    if df.shape[1] < 8:
        return {"ok": True, "rows": int(len(df)), "cols": int(df.shape[1])}
    # Positional columns avoid non-ASCII column names in JSON outputs: col1=age, col3=BMI, col7=CFS
    age = _clean_numeric_series(df.iloc[:, 1]).dropna()
    bmi = _clean_numeric_series(df.iloc[:, 3]).dropna()
    cfs = _clean_numeric_series(df.iloc[:, 7]).dropna()
    return {
        "ok": True,
        "rows": int(len(df)),
        "cols": int(df.shape[1]),
        "age_mean": round(float(age.mean()), 2) if len(age) else None,
        "bmi_mean": round(float(bmi.mean()), 2) if len(bmi) else None,
        "frailty_cfs_mean": round(float(cfs.mean()), 2) if len(cfs) else None,
    }


# ---------------------------------------------------------------------------
# 5. Sovereign V66-Props Upgrade: Biomechanical Trench/Route Swap-Antisymmetry
#    & Cross Venn-Abers + Monotone Beta Sharp-Prop Calibration (`BK-579P..BK-585P`)
# ---------------------------------------------------------------------------
def compute_v66_ot_wr_cb_prop_trench_matchup(
    dl_neg_log_t1: float = 1.15,
    ot_early_pressure_share_2p5s: float = 0.045,
    opp_ol_starters_out: int = 0,
    own_dl_starters_out: int = 0,
    wr_braking_power_index: float = 18.0,
    wr_speed_cut_retention: float = 0.78,
    cb_hip_turn_rads: float = 3.20,
    cb_hip_dir_alignment: float = 0.85,
    man_coverage_rate: float = 0.30,
    own_kicker_skill_z: float = 0.0,
    opp_kicker_skill_z: float = 0.0,
    wind_mph: float = 0.0,
    is_indoor: bool = True,
    player_rest_days: float = 7.0,
    opp_rest_days: float = 7.0,
    base_snap_share: float = 0.68,
) -> dict[str, float]:
    """Sovereign V66-Props (`BK-582P`): Convert Wave T BDB27 tracking & OT `<2.5s` early-pressure
    metrics into standardized z-scores and strictly swap-antisymmetric prop matchup interactions.
    """
    from intelligence.kernels.sovereign_v66_props_fwl_venn_abers_bivariate_engine import (
        bk582_props_swap_antisymmetric_interactions,
    )

    # Standardize Wave T biomechanics around empirical NFL league baselines
    edge_z = (float(dl_neg_log_t1) - 1.15) / 0.25
    # Higher OT early_pressure_share_2p5s = weaker pass block -> lower ot_pass_block_z
    ot_z = (0.045 - float(ot_early_pressure_share_2p5s)) / 0.020
    wr_z = 0.55 * ((float(wr_braking_power_index) - 18.0) / 6.0) + 0.45 * (
        (float(wr_speed_cut_retention) - 0.78) / 0.12
    )
    cb_z = 0.60 * ((float(cb_hip_turn_rads) - 3.20) / 0.80) + 0.40 * (
        (float(cb_hip_dir_alignment) - 0.85) / 0.10
    )

    ix = bk582_props_swap_antisymmetric_interactions(
        wr_separation_z=wr_z,
        cb_coverage_grade_z=cb_z,
        man_coverage_rate=man_coverage_rate,
        edge_prwr_z=edge_z,
        ot_pass_block_z=ot_z,
        opp_ol_starters_out=opp_ol_starters_out,
        own_dl_starters_out=own_dl_starters_out,
        own_kicker_skill_z=own_kicker_skill_z,
        opp_kicker_skill_z=opp_kicker_skill_z,
        wind_mph=wind_mph,
        is_indoor=is_indoor,
        player_rest_days=player_rest_days,
        opp_rest_days=opp_rest_days,
        base_snap_share=base_snap_share,
    )
    # Causal OT <2.5s early-pressure EPA penalty (-0.750 EPA diff scaled by pressure excess)
    early_pressure_epa_penalty = -0.750 * max(0.0, float(ot_early_pressure_share_2p5s) - 0.035) * (
        1.0 + 0.25 * max(0, int(opp_ol_starters_out))
    )
    return {
        **ix,
        "edge_getoff_z": round(edge_z, 6),
        "ot_pass_block_z": round(ot_z, 6),
        "wr_kinetics_z": round(wr_z, 6),
        "cb_hip_coverage_z": round(cb_z, 6),
        "ot_early_pressure_epa_penalty": round(early_pressure_epa_penalty, 6),
    }


def calibrate_sharp_props_v66_venn_abers_beta(
    cal_raw_over_probs: list[float] | np.ndarray,
    cal_over_outcomes: list[int | float] | np.ndarray,
    query_raw_over_probs: list[float] | np.ndarray,
    cal_fold_weeks: list[int] | None = None,
    pinnacle_close_over_Decimal: list[float] | None = None,
    pinnacle_close_under_Decimal: list[float] | None = None,
) -> dict[str, Any]:
    """Sovereign V66-Props (`BK-579P + BK-580P + BK-583`): Calibrate sharp/model player-prop
    probabilities via Cross-Venn-Abers `[p0, p1]` + Identity-Anchored Monotone Beta + SmoothECE,
    with optional Power/Shin de-vigged Pinnacle benchmark comparison.
    """
    from intelligence.kernels.sovereign_v66_props_fwl_venn_abers_bivariate_engine import (
        calibrate_v66_prop_projection,
    )
    from intelligence.kernels.sovereign_v66_venn_abers_beta_fwl_smoothece_snaptiming import (
        bk583_smooth_kernel_ece_and_distance_to_calibration,
    )

    cal_p = [float(v) for v in cal_raw_over_probs]
    cal_y = [1.0 if float(v) >= 0.5 else 0.0 for v in cal_over_outcomes]
    q_p = [float(v) for v in query_raw_over_probs]

    v66_cal = calibrate_v66_prop_projection(
        cal_raw_probs=cal_p,
        cal_over_labels=cal_y,
        query_raw_probs=q_p,
        cal_fold_weeks=cal_fold_weeks,
    )
    cal_self = calibrate_v66_prop_projection(
        cal_raw_probs=cal_p,
        cal_over_labels=cal_y,
        query_raw_probs=cal_p,
        cal_fold_weeks=cal_fold_weeks,
    )
    sm_raw = bk583_smooth_kernel_ece_and_distance_to_calibration(cal_p, cal_y)
    sm_v66 = bk583_smooth_kernel_ece_and_distance_to_calibration(cal_self["p_over_pooled"], cal_y)

    pin_edges: list[float] = []
    if (
        pinnacle_close_over_Decimal is not None
        and pinnacle_close_under_Decimal is not None
        and len(pinnacle_close_over_Decimal) == len(q_p)
    ):
        for idx, p_ov in enumerate(v66_cal["p_over_pooled"]):
            imp_o = 1.0 / max(1.01, float(pinnacle_close_over_Decimal[idx]))
            imp_u = 1.0 / max(1.01, float(pinnacle_close_under_Decimal[idx]))
            fair_o, _ = devig_shin(imp_o, imp_u)
            pin_edges.append(round(float(p_ov) - float(fair_o), 6))

    return {
        "engine": "SOVEREIGN_V66_PROPS_WAVE_T_SHARP_CALIBRATOR",
        "raw_smooth_ece": sm_raw["smooth_ece"],
        "v66_calibrated_smooth_ece": sm_v66["smooth_ece"],
        "venn_abers_mode": v66_cal["venn_abers"]["mode"],
        "mean_epistemic_width": v66_cal["venn_abers"]["mean_epistemic_width"],
        "p_over_calibrated": v66_cal["p_over_pooled"],
        "p0_lower": v66_cal["venn_abers"]["p0_lower"],
        "p1_upper": v66_cal["venn_abers"]["p1_upper"],
        "stage5_decisions": v66_cal["stage5_decisions"],
        "edges_vs_shin_pinnacle": pin_edges,
    }

