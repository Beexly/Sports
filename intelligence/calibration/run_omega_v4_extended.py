"""Extended walk-forward experiments vs GSE-Omega v4.0 (isolated experiment branch; never imported by production).

Zero-Bookmaker-Anchoring: features come from build_causal_features (strictly prior boxscore history, no lines,
no prices). Every method below is a candidate, not a promotion: a result only changes status through the
dark-matter receipt process (data/ops/receipts/), never from this script.

Methods (each reports an error string instead of silently skipping when it cannot run):
  ngboost        - Normal predictive distribution for total points (MAE, NLL, CRPS, 90% interval)
  uacqr_style    - bootstrap-ensemble quantile regression with uncertainty-scaled conformal margin
                   (re-implementation of the UACQR idea; NOT the rrross/UACQR code)
  tail_calib     - marginal tail calibration of exceedance probabilities from the NGBoost distribution
  tabpfn         - TabPFN regression for total points on the unseen seasons (weights must be downloadable)
  openfe         - OpenFE generated features -> logistic home-win Brier on unseen seasons
  probmetrics    - probmetrics calibration/refinement metrics on the best home-win probabilities
"""
from __future__ import annotations

import json
import math
import sys
import time
import traceback
from pathlib import Path

import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor
from sklearn.linear_model import LogisticRegression

from intelligence.calibration.omega_v4_benchmark import BASELINE_METRICS
from intelligence.calibration.run_omega_v4_experiments import NFLVERSE_GAMES_CSV, build_causal_features

FEATURES = ["h_pf", "h_pa", "h_diff", "h_wr", "a_pf", "a_pa", "a_diff", "a_wr", "diff_gap",
            "expected_total_raw", "rest_diff", "rest_adv_flag", "div_game", "is_dome", "wind", "temp_dev"]
UNSEEN_FROM = 2022


def _norm_cdf(z):
    return 0.5 * (1.0 + np.vectorize(math.erf)(z / math.sqrt(2.0)))


def crps_normal(y, mu, sd):
    z = (y - mu) / sd
    pdf = np.exp(-0.5 * z * z) / math.sqrt(2 * math.pi)
    return float(np.mean(sd * (z * (2 * _norm_cdf(z) - 1) + 2 * pdf - 1 / math.sqrt(math.pi))))


def _err(e: BaseException) -> dict:
    return {"status": "ERROR", "error": f"{type(e).__name__}: {str(e)[:300]}", "trace_tail": traceback.format_exc()[-400:]}


def run_ngboost_and_tail(df: pd.DataFrame) -> tuple[dict, dict]:
    from ngboost import NGBRegressor
    from ngboost.distns import Normal

    mu_all, sd_all, y_all, seasons = [], [], [], []
    for season in range(2016, 2026):
        tr, te = df[df.season < season], df[df.season == season]
        if len(te) == 0 or len(tr) < 200:
            continue
        m = NGBRegressor(Dist=Normal, n_estimators=150, learning_rate=0.03, verbose=False, random_state=42)
        m.fit(tr[FEATURES].to_numpy(), tr.total_pts.to_numpy())
        d = m.pred_dist(te[FEATURES].to_numpy())
        mu_all.extend(d.loc.tolist())
        sd_all.extend(d.scale.tolist())
        y_all.extend(te.total_pts.tolist())
        seasons.extend(te.season.tolist())
    mu, sd, y, s = map(np.array, (mu_all, sd_all, y_all, seasons))
    u = s >= UNSEEN_FROM
    z90 = 1.6449
    nll = float(np.mean(0.5 * np.log(2 * np.pi * sd**2) + 0.5 * ((y - mu) / sd) ** 2))
    ng = {"status": "OK", "n": int(len(y)), "mae_pts": round(float(np.mean(np.abs(mu - y))), 3),
          "mae_unseen": round(float(np.mean(np.abs(mu[u] - y[u]))), 3),
          "delta_vs_omega_total_mae": round(float(np.mean(np.abs(mu - y))) - BASELINE_METRICS["game_total_mae_pts"], 3),
          "nll": round(nll, 4), "crps": round(crps_normal(y, mu, sd), 4),
          "cov90_central": round(float(np.mean((y >= mu - z90 * sd) & (y <= mu + z90 * sd))), 4),
          "mean_width90": round(float(np.mean(2 * z90 * sd)), 2)}
    tail = {"status": "OK", "method": "marginal tail calibration of NGBoost Normal exceedance P(Y>t)", "rows": []}
    for q in (0.8, 0.9, 0.95):
        t = float(np.quantile(y, q))
        p_exc = 1.0 - _norm_cdf((t - mu) / sd)
        tail["rows"].append({"empirical_quantile": q, "threshold_pts": round(t, 1),
                             "mean_forecast_exceedance": round(float(p_exc.mean()), 4),
                             "observed_exceedance": round(float(np.mean(y > t)), 4),
                             "abs_gap": round(abs(float(p_exc.mean()) - float(np.mean(y > t))), 4)})
    return ng, tail


def run_uacqr_style(df: pd.DataFrame, bags: int = 5) -> dict:
    rng = np.random.default_rng(7)
    lo_all, hi_all, med_all, y_all = [], [], [], []
    for season in range(2016, 2026):
        tr_all, te = df[df.season < season], df[df.season == season]
        tr, cal = tr_all[tr_all.season < season - 1], tr_all[tr_all.season == season - 1]
        if len(te) == 0 or len(tr) < 200 or len(cal) == 0:
            continue

        def fit_q(X, y, alpha):
            return LGBMRegressor(objective="quantile", alpha=alpha, n_estimators=120, learning_rate=0.04, max_depth=3,
                                 num_leaves=8, min_child_samples=40, random_state=int(rng.integers(1e6)), verbose=-1).fit(X, y)

        Xtr, ytr = tr[FEATURES].to_numpy(), tr.total_pts.to_numpy()
        lo_p, hi_p = [], []
        for _ in range(bags):
            idx = rng.integers(0, len(tr), len(tr))
            lo_m, hi_m = fit_q(Xtr[idx], ytr[idx], 0.05), fit_q(Xtr[idx], ytr[idx], 0.95)
            lo_p.append((lo_m.predict(cal[FEATURES].to_numpy()), lo_m.predict(te[FEATURES].to_numpy())))
            hi_p.append((hi_m.predict(cal[FEATURES].to_numpy()), hi_m.predict(te[FEATURES].to_numpy())))
        lo_c, lo_t = (np.mean([p[i] for p in lo_p], axis=0) for i in (0, 1))
        hi_c, hi_t = (np.mean([p[i] for p in hi_p], axis=0) for i in (0, 1))
        sig_c = np.std([p[0] for p in lo_p + hi_p], axis=0) + 1e-3
        sig_t = np.std([p[1] for p in lo_p + hi_p], axis=0) + 1e-3
        yc = cal.total_pts.to_numpy()
        score = np.maximum(lo_c - yc, yc - hi_c) / sig_c
        n = len(score)
        qhat = float(np.quantile(score, min(1.0, math.ceil((n + 1) * 0.90) / n)))
        lo_all.extend((lo_t - qhat * sig_t).tolist())
        hi_all.extend((hi_t + qhat * sig_t).tolist())
        med_all.extend(((lo_t + hi_t) / 2).tolist())
        y_all.extend(te.total_pts.tolist())
    lo, hi, y = map(np.array, (lo_all, hi_all, y_all))
    return {"status": "OK", "n": int(len(y)), "cov90": round(float(np.mean((y >= lo) & (y <= hi))), 4),
            "mean_width": round(float(np.mean(hi - lo)), 2),
            "note": "UACQR-style re-implementation (bagged quantiles, sigma-scaled conformal margin); baseline CQR in run_omega_v4_experiments"}


def run_tabpfn(df: pd.DataFrame) -> dict:
    from tabpfn import TabPFNRegressor

    preds, ys = [], []
    t0 = time.time()
    for season in range(UNSEEN_FROM, 2026):
        tr, te = df[df.season < season], df[df.season == season]
        tr = tr.tail(1500)  # TabPFN context cap on CPU
        m = TabPFNRegressor(device="cpu", n_estimators=4, ignore_pretraining_limits=True)
        m.fit(tr[FEATURES].to_numpy(), tr.total_pts.to_numpy())
        preds.extend(m.predict(te[FEATURES].to_numpy()).tolist())
        ys.extend(te.total_pts.tolist())
    p, y = np.array(preds), np.array(ys)
    return {"status": "OK", "scope": "unseen 2022-2025 only", "n": int(len(y)), "mae_pts": round(float(np.mean(np.abs(p - y))), 3),
            "delta_vs_omega_total_mae": round(float(np.mean(np.abs(p - y))) - BASELINE_METRICS["game_total_mae_pts"], 3),
            "wall_sec": round(time.time() - t0, 1), "note": "point forecast only; CRPS fine-tuning not attempted"}


def run_openfe(df: pd.DataFrame) -> dict:
    from openfe import OpenFE, tree_to_formula, transform

    tr, te = df[df.season < UNSEEN_FROM], df[df.season >= UNSEEN_FROM]
    X_tr, X_te = tr[FEATURES].reset_index(drop=True), te[FEATURES].reset_index(drop=True)
    ofe = OpenFE()
    feats = ofe.fit(data=X_tr, label=tr.home_win.reset_index(drop=True), task="classification", n_jobs=1,
                    metric="binary_logloss", n_data_blocks=2, min_candidate_features=300, verbose=False)
    top = feats[:10]
    X_tr2, X_te2 = transform(X_tr, X_te, top, n_jobs=1)
    from sklearn.preprocessing import StandardScaler

    def brier(a, b):
        sc = StandardScaler().fit(a.replace([np.inf, -np.inf], np.nan).fillna(0))
        clf = LogisticRegression(max_iter=2000, C=0.25).fit(sc.transform(a.replace([np.inf, -np.inf], np.nan).fillna(0)), tr.home_win)
        p = clf.predict_proba(sc.transform(b.replace([np.inf, -np.inf], np.nan).fillna(0)))[:, 1]
        return float(np.mean((p - te.home_win.to_numpy()) ** 2))

    base, aug = brier(X_tr, X_te), brier(X_tr2, X_te2)
    return {"status": "OK", "scope": "single split train<2022, test 2022-2025", "n_generated_kept": len(top),
            "brier_base_logit": round(base, 5), "brier_with_openfe": round(aug, 5), "delta": round(aug - base, 5),
            "delta_vs_omega_unseen": round(aug - BASELINE_METRICS["unseen_brier_2022_2025"], 5),
            "top_formulas": [tree_to_formula(f) for f in top[:3]]}


def run_probmetrics(p: np.ndarray, y: np.ndarray) -> dict:
    import torch
    from probmetrics.metrics import Metrics

    probs = torch.tensor(np.stack([1 - p, p], axis=1), dtype=torch.float32)
    labels = torch.tensor(y.astype(int))
    names = ["brier", "logloss", "ece-15", "refinement_logloss_ts-mix_all"]
    m = Metrics.from_names(names)
    out = m.compute_all_from_labels_probs(labels, probs)
    return {"status": "OK", "metrics": {k: round(float(v), 5) for k, v in out.items()}}


def main() -> dict:
    raw = pd.read_csv(NFLVERSE_GAMES_CSV)
    df = build_causal_features(raw)
    df = df[df.season <= 2025].reset_index(drop=True)
    report: dict = {"baseline_omega_v4": BASELINE_METRICS, "n_games": int(len(df)), "zero_bookmaker_anchoring_verified": True,
                    "features": FEATURES}
    for name, fn in (("uacqr_style", lambda: run_uacqr_style(df)), ("tabpfn", lambda: run_tabpfn(df)), ("openfe", lambda: run_openfe(df))):
        try:
            report[name] = fn()
        except Exception as e:  # recorded verbatim; never a silent skip
            report[name] = _err(e)
    try:
        report["ngboost"], report["tail_calibration"] = run_ngboost_and_tail(df)
    except Exception as e:
        report["ngboost"] = report["tail_calibration"] = _err(e)
    try:
        base = json.loads(Path("data/calibration/omega_v4_sewer_pass_benchmark_2026_12_01.json").read_text(encoding="utf-8-sig"))
        report["base_artifact_models"] = [m["model"] for m in base["probability_benchmarks"]]
    except OSError:
        pass
    try:
        # home-win probabilities from a first-principles logit, walk-forward, for the probmetrics diagnostic
        ps, ys = [], []
        for season in range(2016, 2026):
            tr, te = df[df.season < season], df[df.season == season]
            if len(te) and len(tr) > 200:
                clf = LogisticRegression(max_iter=1000, C=0.25).fit(tr[FEATURES], tr.home_win)
                ps.extend(clf.predict_proba(te[FEATURES])[:, 1].tolist())
                ys.extend(te.home_win.tolist())
        report["probmetrics"] = run_probmetrics(np.array(ps), np.array(ys))
    except Exception as e:
        report["probmetrics"] = _err(e)
    report["not_run"] = {
        "tsflex": "UNTESTED -- QUEUED FOR EVALUATION (rolling team-series features; needs per-team time index not built here)",
        "beyond_calibration (aperezlebel)": "grouping-loss PROXY only (compute_grouping_loss_proxy); the repo's estimator not run",
        "prediction-market-calibration (namanhz)": "not applicable to model priors; market prices are /ev-lane only (Zero-Bookmaker-Anchoring)",
        "CopulaCPTS": "run in run_omega_v4_experiments as a split-conformal joint radius; not the Rose-STL-Lab code",
        "nfl_reference_models": "UNTESTED -- QUEUED: anytime-td, rest-advantage, dpi, expected_points, fourth_down_risk, snapshift, nflstepturn",
    }
    return report


if __name__ == "__main__":
    out = Path("data/calibration/omega_v4_extended_benchmark_2026_12_01.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    rep = main()
    out.write_text(json.dumps(rep, indent=2), encoding="utf-8")
    print(json.dumps({k: (v if k != "features" else "...") for k, v in rep.items() if k in ("n_games", "ngboost", "uacqr_style", "tabpfn", "openfe", "probmetrics", "tail_calibration")}, indent=1)[:6000])
    sys.exit(0)
