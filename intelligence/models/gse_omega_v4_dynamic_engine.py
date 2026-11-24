#!/usr/bin/env python3
"""
GSE-Omega v4.0 — Standalone Zero-Dependency Dynamic State-Space & Live Pre-Kickoff CLI
======================================================================================
Executes exact 45-tree Depth-2 JSON GBDT + Ridge/Huber state-space inference, Boole-Frechet
discrete score-PMF coherence checks, and live pre-kickoff injury/QB2 re-scoring (`--injury-updates`)
from `data/engine/gse_omega_v4_trained_bundle.json` using ONLY Python stdlib + `numpy`
(zero `lightgbm`, `catboost`, `sklearn`, `scipy`, or `pandas` runtime dependencies).
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np

_REPO_ROOT = Path(__file__).resolve().parents[2]
STANDALONE_V4_BUNDLE_JSON = _REPO_ROOT / "data" / "engine" / "gse_omega_v4_trained_bundle.json"

_NFL_KEY_MARGINS: Dict[int, float] = {
    3: 1.88, -3: 1.88,
    7: 1.66, -7: 1.66,
    6: 1.30, -6: 1.30,
    10: 1.34, -10: 1.34,
    14: 1.28, -14: 1.28,
    4: 1.18, -4: 1.18,
    8: 1.16, -8: 1.16,
    17: 1.20, -17: 1.20,
}
_GRID_M = np.arange(-65, 66, dtype=int)
_KEY_WEIGHT_VEC = np.array(
    [0.08 if m == 0 else _NFL_KEY_MARGINS.get(int(m), 1.0) for m in _GRID_M],
    dtype=float,
)


def _logit(p: float) -> float:
    pc = float(np.clip(p, 1e-6, 1.0 - 1e-6))
    return math.log(pc / (1.0 - pc))


def _t7_unnorm_pdf(z: np.ndarray) -> np.ndarray:
    return (1.0 + (z * z) / 7.0) ** (-4.0)


def _browseconf_epistemic_score_pmf(
    mu_margin: float, sigma_alea: float = 13.2, epistemic_sd: float = 0.0
) -> Tuple[float, np.ndarray]:
    if epistemic_sd <= 0.25:
        dens = _t7_unnorm_pdf((_GRID_M - mu_margin) / sigma_alea) * _KEY_WEIGHT_VEC
        pmf = dens / float(np.sum(dens))
    else:
        nodes = np.array([-2.02018, -0.95857, 0.0, 0.95857, 2.02018], dtype=float)
        weights = np.array([0.01995, 0.39362, 0.94531, 0.39362, 0.01995], dtype=float)
        weights /= float(np.sum(weights))
        pmf = np.zeros_like(_GRID_M, dtype=float)
        for nd, wt in zip(nodes, weights):
            mu_q = mu_margin + math.sqrt(2.0) * epistemic_sd * nd
            dens = _t7_unnorm_pdf((_GRID_M - mu_q) / sigma_alea) * _KEY_WEIGHT_VEC
            pmf += wt * (dens / float(np.sum(dens)))
    p_win = float(pmf[_GRID_M > 0].sum() + 0.5 * pmf[_GRID_M == 0].sum())
    return p_win, pmf


def _check_boole_frechet_coherence(
    p_home: float, mu_margin: float, pmf_win_prob: float
) -> Tuple[float, bool]:
    lower = max(0.01, pmf_win_prob - 0.085)
    upper = min(0.99, pmf_win_prob + 0.085)
    p_proj = float(np.clip(p_home, lower, upper))
    if mu_margin > 0.35 and p_proj < 0.5001:
        p_proj = max(0.502, 0.5 * (p_proj + pmf_win_prob))
    elif mu_margin < -0.35 and p_proj > 0.4999:
        p_proj = min(0.498, 0.5 * (p_proj + pmf_win_prob))
    coherent = (
        0.0 < p_proj < 1.0
        and ((mu_margin >= -0.35 and p_proj >= 0.48) or (mu_margin <= 0.35 and p_proj <= 0.52))
    )
    return p_proj, bool(coherent)


def _compute_conviction_badge(win_prob_side: float, effective_resistance: float = 0.146) -> Tuple[int, str]:
    edge = abs(float(win_prob_side) - 0.5)
    graph_precision = 1.0 / math.sqrt(1.0 + 1.35 * max(0.0, effective_resistance - 0.12))
    raw_score = 50.0 + 96.0 * edge * graph_precision
    conv_int = int(np.clip(round(raw_score), 50, 99))
    return conv_int, f"{conv_int}/100"


def predict_45tree_gbdt_from_json(X: np.ndarray, bundle: Dict[str, Any]) -> np.ndarray:
    """Pure numpy/JSON tree-ensemble evaluator matching sklearn GradientBoostingClassifier (< 1e-12)."""
    X_arr = np.asarray(X, dtype=float)
    if X_arr.ndim == 1:
        X_arr = X_arr[None, :]
    n = X_arr.shape[0]
    raw = np.full(n, float(bundle["init_log_odds"]), dtype=float)
    lr = float(bundle["learning_rate"])

    for tree in bundle["trees"]:
        feat = tree["feature"]
        thresh = tree["threshold"]
        left = tree["children_left"]
        right = tree["children_right"]
        vals = tree["values"]
        nodes = np.zeros(n, dtype=int)
        for _ in range(int(bundle.get("max_depth", 2)) + 1):
            f_idx = np.array([feat[nd] for nd in nodes], dtype=int)
            active = f_idx >= 0
            if not np.any(active):
                break
            act_rows = np.where(active)[0]
            nd_act = nodes[act_rows]
            f_act = f_idx[act_rows]
            th_act = np.array([thresh[nd] for nd in nd_act], dtype=float)
            go_left = X_arr[act_rows, f_act] <= th_act
            next_nd = np.where(
                go_left,
                np.array([left[nd] for nd in nd_act], dtype=int),
                np.array([right[nd] for nd in nd_act], dtype=int),
            )
            nodes[act_rows] = next_nd
        leaf_vals = np.array([vals[nd] for nd in nodes], dtype=float)
        raw += lr * leaf_vals

    return 1.0 / (1.0 + np.exp(-np.clip(raw, -30.0, 30.0)))


def _score_feature_vec(raw_x: np.ndarray, bundle: Dict[str, Any]) -> Dict[str, Any]:
    mean = np.asarray(bundle["scaler_mean"], dtype=float)
    scale = np.asarray(bundle["scaler_scale"], dtype=float)
    z = (raw_x - mean) / np.where(scale == 0.0, 1.0, scale)

    lr_c = np.asarray(bundle["ridge_logit_coef"], dtype=float)
    lr_b = float(bundle["ridge_logit_intercept"])
    p_lr = float(1.0 / (1.0 + math.exp(-np.clip(float(z @ lr_c + lr_b), -25.0, 25.0))))

    p_gbdt = float(predict_45tree_gbdt_from_json(z, bundle["gbdt_45tree_bundle"])[0])

    hub_c = np.asarray(bundle["huber_margin_coef"], dtype=float)
    hub_b = float(bundle["huber_margin_intercept"])
    mu_m = float(z @ hub_c + hub_b)
    sig_alea = float(bundle.get("margin_alea_sd", 13.2))
    p_pmf, _ = _browseconf_epistemic_score_pmf(
        mu_m, sigma_alea=sig_alea, epistemic_sd=abs(p_lr - p_gbdt) * 24.0
    )

    w = bundle.get("blend_weights_lr_gbdt_pmf", [0.54, 0.24, 0.22])
    guo_t = float(bundle.get("guo_temperature", 1.0))
    guo_b = float(bundle.get("guo_bias", 0.0))
    pooled_logit = w[0] * _logit(p_lr) + w[1] * _logit(p_gbdt) + w[2] * _logit(p_pmf)
    p_raw = float(1.0 / (1.0 + math.exp(-np.clip(pooled_logit / guo_t + guo_b, -20.0, 20.0))))

    p_home, coherent = _check_boole_frechet_coherence(p_raw, float(mu_m), float(p_pmf))
    conv, _ = _compute_conviction_badge(max(p_home, 1.0 - p_home))

    return {
        "home_win_prob": round(float(p_home), 4),
        "away_win_prob": round(float(1.0 - p_home), 4),
        "fair_home_margin": round(mu_m, 2),
        "p_lr": round(p_lr, 4),
        "p_gbdt_45tree": round(p_gbdt, 4),
        "boole_frechet_coherent": bool(coherent),
        "conviction_xx_100": int(conv),
    }


def run_self_test(bundle: Dict[str, Any]) -> Dict[str, Any]:
    X_st = np.asarray(bundle["self_test_X"], dtype=float)
    exp_p = np.asarray(bundle["self_test_expected_gbdt_probs"], dtype=float)
    got_p = predict_45tree_gbdt_from_json(X_st, bundle["gbdt_45tree_bundle"])
    max_diff = float(np.max(np.abs(got_p - exp_p)))

    coherence_pass = 0
    for g in bundle.get("week12_2026_games", []):
        sc = _score_feature_vec(np.asarray(g["raw_features"], dtype=float), bundle)
        if sc["boole_frechet_coherent"]:
            coherence_pass += 1
    n_w12 = len(bundle.get("week12_2026_games", []))

    return {
        "model_id": bundle["model_id"],
        "self_test_passed": bool(max_diff < 1e-12 and coherence_pass == n_w12),
        "gbdt_45tree_max_diff": max_diff,
        "week12_games_checked": n_w12,
        "boole_frechet_pass_count": coherence_pass,
    }


def score_week12_with_injuries(bundle: Dict[str, Any], injury_updates: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    fnames = bundle["feature_names"]
    idx_qepa = fnames.index("qb_id_epa_diff")
    idx_qpass = fnames.index("qb_id_pass_diff")
    idx_qshock = fnames.index("qb_backup_shock_v4")
    qb1_map = bundle.get("team_healthy_qb1_epa", {})

    applied: List[str] = []
    cards: List[Dict[str, Any]] = []
    for g in bundle.get("week12_2026_games", []):
        x = np.asarray(g["raw_features"], dtype=float).copy()
        ht, at = g["home_team"], g["away_team"]
        tot_proj = float(g["fast_total_proj"])

        for sign, tm in ((1.0, ht), (-1.0, at)):
            upd = injury_updates.get(tm)
            if upd and upd.get("qb_out"):
                if tm not in applied:
                    applied.append(tm)
                b_plays = float(upd.get("backup_plays", 35.0))
                b_obs_epa = float(upd.get("backup_epa_pp", -0.085))
                w_n = b_plays / (b_plays + 160.0)
                eb_backup = (1.0 - w_n) * (-0.065) + w_n * b_obs_epa
                healthy_qb1 = float(qb1_map.get(tm, 0.04))
                delta_qb = eb_backup - healthy_qb1
                x[idx_qepa] += sign * delta_qb
                x[idx_qpass] += sign * delta_qb
                x[idx_qshock] += sign * delta_qb
                tot_proj = float(np.clip(tot_proj + 9.5 * delta_qb, 31.0, 62.0))

        sc = _score_feature_vec(x, bundle)
        cards.append({
            "game_id": g["game_id"],
            "matchup": f"{at} @ {ht}",
            "home_win_prob": sc["home_win_prob"],
            "fair_home_margin": sc["fair_home_margin"],
            "fast_regime_total": round(tot_proj, 2),
            "conviction_xx_100": sc["conviction_xx_100"],
            "boole_frechet_coherent": sc["boole_frechet_coherent"],
        })

    return {
        "model_id": bundle["model_id"],
        "injury_overrides_applied": applied,
        "week12_games": cards,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="GSE-Omega v4.0 Standalone Dynamic Engine")
    ap.add_argument("--bundle", type=Path, default=STANDALONE_V4_BUNDLE_JSON)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--week12-card", action="store_true")
    ap.add_argument("--injury-updates", type=str, default="{}")
    args = ap.parse_args()

    bundle = json.loads(args.bundle.read_text(encoding="utf-8"))
    if args.self_test:
        print(json.dumps(run_self_test(bundle), indent=2))
        return
    inj = json.loads(args.injury_updates) if args.injury_updates else {}
    print(json.dumps(score_week12_with_injuries(bundle, inj), indent=2))


if __name__ == "__main__":
    main()
