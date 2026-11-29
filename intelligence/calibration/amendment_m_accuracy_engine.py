#!/usr/bin/env python3
"""WIRING-ORDER-V2 Amendment Item M: Accuracy Engine (STRICT ASCII).

Implements CASI (Efron & Hastie) accuracy diagnostics on live repo data:
  1. Infinitesimal Jackknife SE (Ch. 10.3 eqs. 10.40-10.41, Ch. 17 bagged stack, Ch. 20 selection freq).
  2. Jackknife-after-bootstrap relative error flagging (unstable above 0.30).
  3. Empirical game-level influence & top-3 variance share on headline Brier & CLV stats (Ch. 10.5).
  4. BCa bootstrap eigenvalue band at B=8000 on 2026 game-level SGP box-stat correlation matrix (Ch. 11)
     plus Fisher z correlation interval anchor (r_hat=0.498, n=22 => [0.093, 0.750], Ch. 3.1).

Emits: data/calibration/amendment_m_accuracy_2026_11_29.json
"""
from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import norm
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

from intelligence.calibration.walkforward_signal_weights_v2 import _build_historical_game_panel

REPO_ROOT = Path(__file__).resolve().parents[2]
PBP_2026_PATH = REPO_ROOT / "intelligence" / "coaching" / "data" / "play_by_play_2026.parquet"
ODDS_2026_PATH = REPO_ROOT / "data" / "market" / "nfl_2026_odds_open_close.csv"
DEFAULT_OUT_PATH = REPO_ROOT / "data" / "calibration" / "amendment_m_accuracy_2026_11_29.json"
REFIT_CADENCE = "weekly_tuesday_post_mnf_settlement"


def fisher_z_corr_interval(r_hat: float, n_obs: int, alpha: float = 0.05) -> tuple[float, float]:
    """Exact Fisher z transformation 95% CI (CASI Ch. 3.1)."""
    rc = max(-0.999, min(0.999, float(r_hat)))
    z = 0.5 * math.log((1.0 + rc) / (1.0 - rc))
    se = 1.0 / math.sqrt(max(4.0, float(n_obs) - 3.0))
    z_crit = float(norm.ppf(1.0 - alpha / 2.0))
    lo = math.tanh(z - z_crit * se)
    hi = math.tanh(z + z_crit * se)
    return round(lo, 4), round(hi, 4)


def infinitesimal_jackknife_ensemble(
    X_tr: np.ndarray,
    y_tr: np.ndarray,
    X_te: np.ndarray,
    y_te: np.ndarray,
    feature_names: list[str],
    B: int = 300,
    seed: int = 2026,
) -> dict[str, Any]:
    """Compute CASI Ch. 10.3/17/20 Infinitesimal Jackknife SEs & Jackknife-after-Bootstrap error."""
    rng = np.random.default_rng(int(seed))
    n_tr = len(y_tr)
    n_te = len(y_te)
    # Count matrix N_b,i shape (B, n_tr)
    counts = np.zeros((B, n_tr), dtype=np.float64)
    brier_boots = np.zeros(B, dtype=np.float64)
    sel_matrix = np.zeros((B, X_tr.shape[1]), dtype=np.float64)
    pred_sample = np.zeros((B, min(40, n_te)), dtype=np.float64)

    for b in range(B):
        idx = rng.integers(0, n_tr, size=n_tr)
        cnt = np.bincount(idx, minlength=n_tr).astype(np.float64)
        counts[b] = cnt
        clf = LogisticRegression(C=1.0, l1_ratio=1.0, solver="liblinear", max_iter=300).fit(X_tr[idx], y_tr[idx])
        p_te = np.clip(clf.predict_proba(X_te)[:, 1], 1e-6, 1.0 - 1e-6)
        brier_boots[b] = float(np.mean((p_te - y_te) ** 2))
        sel_matrix[b] = (np.abs(clf.coef_[0]) > 1e-4).astype(np.float64)
        pred_sample[b] = p_te[: pred_sample.shape[1]]

    # Center across B: Cov_b(N*_bi, theta*_b) -> IJ variance = sum_i Cov_i^2 (CASI eq. 10.41)
    c_centered = counts - np.mean(counts, axis=0, keepdims=True)

    def _ij_jab(theta_vec: np.ndarray) -> tuple[float, float, float]:
        t_c = theta_vec - float(np.mean(theta_vec))
        cov_i = (c_centered.T @ t_c) / float(B)
        ij_se = float(math.sqrt(max(0.0, float(np.sum(cov_i ** 2)))))
        boot_se = float(np.std(theta_vec, ddof=1))
        # Jackknife-after-bootstrap using leave-i-out subset (counts[:, i] == 0) across 80 sampled rows
        sub_idx = np.linspace(0, n_tr - 1, min(120, n_tr), dtype=int)
        se_loo = []
        for i in sub_idx:
            mask = counts[:, i] == 0
            if int(mask.sum()) >= 15:
                se_loo.append(float(np.std(theta_vec[mask], ddof=1)))
        if len(se_loo) >= 10:
            jab_var = ((n_tr - 1.0) / float(len(se_loo))) * float(np.sum((np.asarray(se_loo) - float(np.mean(se_loo))) ** 2))
            jab_se_of_se = math.sqrt(max(0.0, jab_var))
        else:
            jab_se_of_se = 0.0
        rel_err = jab_se_of_se / max(1e-9, boot_se)
        return ij_se, boot_se, rel_err

    ij_brier, boot_brier, rel_brier = _ij_jab(brier_boots)
    # Bagged ensemble per-game IJ SE (first 40 games mean)
    bag_ij_list = []
    for g_idx in range(pred_sample.shape[1]):
        ij_g, _, _ = _ij_jab(pred_sample[:, g_idx])
        bag_ij_list.append(ij_g)

    # Selection frequency IJ SE vs naive binomial SE (CASI Ch. 20)
    sel_report: list[dict[str, Any]] = []
    for fi, fname in enumerate(feature_names):
        p_sel = float(np.mean(sel_matrix[:, fi]))
        binom_se = math.sqrt(max(0.0, p_sel * (1.0 - p_sel)) / B)
        ij_sel, _, rel_sel = _ij_jab(sel_matrix[:, fi])
        sel_report.append({
            "feature": fname,
            "selection_freq": round(p_sel, 4),
            "ij_se": round(ij_sel, 6),
            "naive_binomial_se": round(binom_se, 6),
            "se_relative_error": round(rel_sel, 4),
            "unstable_se_flag": bool(rel_sel > 0.30),
        })

    return {
        "n_bootstrap": int(B),
        "ij_se": round(ij_brier, 6),
        "bootstrap_se_brier": round(boot_brier, 6),
        "se_relative_error": round(rel_brier, 4),
        "unstable_se_flag": bool(rel_brier > 0.30),
        "bagged_mean_prediction_ij_se": round(float(np.mean(bag_ij_list)), 6),
        "selection_frequency_diagnostics": sel_report,
    }


def empirical_influence_top3(
    game_ids: list[str],
    values: np.ndarray,
) -> dict[str, Any]:
    """CASI Ch. 10.5 empirical influence: U_i = values_i - mean(values); rank top-3 variance share."""
    v = np.asarray(values, dtype=np.float64)
    n = len(v)
    if n < 3:
        return {"n": n, "influence_top3_games": [], "top3_variance_share_pct": 0.0}
    u = v - float(np.mean(v))
    u_sq = u ** 2
    tot_sq = max(1e-12, float(np.sum(u_sq)))
    order = np.argsort(-u_sq)[:3]
    top3 = [
        {
            "game_id": str(game_ids[i]),
            "empirical_influence": round(float(u[i]), 6),
            "variance_share_pct": round(100.0 * float(u_sq[i]) / tot_sq, 2),
        }
        for i in order
    ]
    top3_share = round(100.0 * float(np.sum(u_sq[order])) / tot_sq, 2)
    return {
        "n": int(n),
        "mean": round(float(np.mean(v)), 6),
        "empirical_se": round(math.sqrt(tot_sq / float(n * max(1, n - 1))), 6),
        "influence_top3_games": top3,
        "top3_variance_share_pct": top3_share,
    }


def bca_max_eigenvalue_band(B: int = 8000, seed: int = 2026) -> dict[str, Any]:
    """CASI Ch. 11 BCa bootstrap confidence interval (B=8000) for SGP team-game stat correlation max eigenvalue."""
    if not PBP_2026_PATH.is_file():
        return {"status": "MISSING_PBP_2026"}
    pbp = pd.read_parquet(
        PBP_2026_PATH,
        columns=["game_id", "posteam", "passing_yards", "rushing_yards", "pass_touchdown", "sack"],
    )
    grp = pbp.groupby(["game_id", "posteam"], as_index=False).agg(
        pass_yds=("passing_yards", "sum"),
        rush_yds=("rushing_yards", "sum"),
        pass_tds=("pass_touchdown", "sum"),
        sacks=("sack", "sum"),
    )
    mat = grp[["pass_yds", "rush_yds", "pass_tds", "sacks"]].to_numpy(dtype=np.float64)
    n = mat.shape[0]

    def _max_eig(m: np.ndarray) -> float:
        c = np.corrcoef(m, rowvar=False)
        c = np.nan_to_num(c, nan=0.0)
        eigs = np.linalg.eigvalsh(c)
        return float(np.max(eigs))

    theta_hat = _max_eig(mat)
    rng = np.random.default_rng(int(seed))
    boot = np.empty(int(B), dtype=np.float64)
    for b in range(int(B)):
        idx = rng.integers(0, n, size=n)
        boot[b] = _max_eig(mat[idx])

    # Jackknife acceleration a_hat
    jk = np.array([_max_eig(np.delete(mat, i, axis=0)) for i in range(n)], dtype=np.float64)
    jk_m = float(np.mean(jk))
    diff = jk_m - jk
    num = float(np.sum(diff ** 3))
    den = 6.0 * ((float(np.sum(diff ** 2))) ** 1.5)
    a_hat = num / den if den > 1e-12 else 0.0

    prop_lt = min(1.0 - 1e-6, max(1e-6, float(np.mean(boot < theta_hat))))
    z0 = float(norm.ppf(prop_lt))

    def _bca_q(alpha_p: float) -> float:
        za = float(norm.ppf(alpha_p))
        adj = norm.cdf(z0 + (z0 + za) / max(1e-6, 1.0 - a_hat * (z0 + za)))
        return float(np.quantile(boot, min(1.0, max(0.0, adj))))

    lo = _bca_q(0.025)
    hi = _bca_q(0.975)
    return {
        "n_team_games": int(n),
        "n_bootstrap": int(B),
        "variables": ["pass_yds", "rush_yds", "pass_tds", "sacks"],
        "max_eigenvalue_hat": round(theta_hat, 6),
        "bca_eigenvalue_band": [round(lo, 6), round(hi, 6)],
        "bca_z0": round(z0, 6),
        "bca_acceleration": round(a_hat, 6),
        "fisher_z_casi_ch3_anchor": {
            "n": 22,
            "r_hat": 0.498,
            "ci95": list(fisher_z_corr_interval(0.498, 22)),
        },
        "citation": "CASI Ch. 11 BCa B=8000 Eigenvalue Band & Ch. 3.1 Fisher z Interval",
    }


def build_and_save_amendment_m(out_path: Path | None = None, write_artifact: bool = True) -> dict[str, Any]:
    X, y, names, seasons = _build_historical_game_panel()
    tr = seasons <= 2019
    te = seasons >= 2020
    sc = StandardScaler().fit(X[tr])
    X_tr, X_te = sc.transform(X[tr]), sc.transform(X[te])
    y_tr, y_te = y[tr], y[te]

    ij_rep = infinitesimal_jackknife_ensemble(X_tr, y_tr, X_te, y_te, names, B=250, seed=2026)

    # 2026 per-game influence on Brier & CLV
    df26 = pd.read_csv(ODDS_2026_PATH)
    df26 = df26[df26["moneyline_winner"].isin(["home", "away"])].copy()
    y26 = (df26["moneyline_winner"] == "home").astype(float).to_numpy()
    p_c = np.clip(df26["close_home_win_prob"].to_numpy(dtype=np.float64), 1e-4, 1.0 - 1e-4)
    p_o = np.clip(df26["open_home_win_prob"].to_numpy(dtype=np.float64), 1e-4, 1.0 - 1e-4)
    gids = [str(g) for g in df26["game_id"].tolist()]
    brier_losses = (p_c - y26) ** 2
    clv_diffs = p_c - p_o
    inf_brier = empirical_influence_top3(gids, brier_losses)
    inf_clv = empirical_influence_top3(gids, clv_diffs)

    eig_band = bca_max_eigenvalue_band(B=8000, seed=2026)

    payload = {
        "schema_version": 1,
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "refit_cadence": REFIT_CADENCE,
        "ij_se": ij_rep["ij_se"],
        "se_relative_error": ij_rep["se_relative_error"],
        "influence_top3_games": inf_brier["influence_top3_games"],
        "bca_eigenvalue_band": eig_band["bca_eigenvalue_band"],
        "infinitesimal_jackknife_detail": ij_rep,
        "influence_2026_brier": inf_brier,
        "influence_2026_clv": inf_clv,
        "sgp_correlation_eigenvalue_bca_8000": eig_band,
    }
    if write_artifact:
        tp = out_path or DEFAULT_OUT_PATH
        tp.parent.mkdir(parents=True, exist_ok=True)
        tp.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    return payload


if __name__ == "__main__":
    out = build_and_save_amendment_m(write_artifact=True)
    print(
        f"AMENDMENT_M ij_se={out['ij_se']} rel_err={out['se_relative_error']} "
        f"eig_band={out['bca_eigenvalue_band']} top3_share_brier={out['influence_2026_brier']['top3_variance_share_pct']}%"
    )
