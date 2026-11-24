"""H2O-3 SuperLearner Stacked Ensemble & LOFO-Pruned Walk-Forward Engine.

Implements the exact H2O AutoML StackedEnsemble SuperLearner architecture
(`GLM` + `DRF` + `XRT` + `GBM` -> non-negative simplex-constrained convex
log-loss metalearner, plus portable MOJO-style JSON scoring export) trained with
strict expanding-window causality over the LOFO-pruned positive-signal feature set
identified in Wave L.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from sklearn.ensemble import (
    ExtraTreesClassifier,
    HistGradientBoostingClassifier,
    RandomForestClassifier,
)
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from intelligence.features.unified_10season_game_intelligence_engine import INTELLIGENCE_FAMILIES
from intelligence.models.unified_multi_season_weighted_engine import (
    _eval_ats_tiers,
    _eval_binary_probs,
)

# LOFO-pruned positive-signal Spread ATS features (eliminating noisy high-variance collinear cols)
PRUNED_SPREAD_FEATURES: list[str] = (
    INTELLIGENCE_FAMILIES["F7_situational_rest_ref"]
    + INTELLIGENCE_FAMILIES["F2_turnover_td_luck"]
    + ["f1_net_epa_ewma_diff", "f1_off_pass_epa_diff", "f1_def_epa_diff"]
    + ["spread_line", "is_home_dog", "abs_spread", "is_dome"]
)

# LOFO-aligned Totals O/U features (led by Alam aero drag, rest/OT, 4th-down WPA, trench draft cap, TD luck, motion, and closing total)
PRUNED_TOTAL_FEATURES: list[str] = (
    INTELLIGENCE_FAMILIES["F6_weather_aero_physics"]
    + INTELLIGENCE_FAMILIES["F7_situational_rest_ref"]
    + INTELLIGENCE_FAMILIES["F2_turnover_td_luck"]
    + ["f1_net_epa_ewma_diff", "f1_off_pass_epa_diff", "f1_def_epa_diff", "f8_motion_rate_diff", "f4_trench_draft_capital_diff"]
    + ["total_line", "is_dome"]
)

BASE_LEARNER_NAMES: tuple[str, ...] = ("glm", "drf", "xrt", "gbm")


def _build_base_learners() -> dict[str, Any]:
    return {
        "glm": Pipeline([
            ("imp", SimpleImputer(strategy="median")),
            ("sc", StandardScaler()),
            ("lr", LogisticRegression(C=0.04, max_iter=500, random_state=42)),
        ]),
        "drf": Pipeline([
            ("imp", SimpleImputer(strategy="median")),
            ("rf", RandomForestClassifier(
                n_estimators=140,
                max_depth=4,
                min_samples_leaf=30,
                max_features="sqrt",
                n_jobs=1,
                random_state=42,
            )),
        ]),
        "xrt": Pipeline([
            ("imp", SimpleImputer(strategy="median")),
            ("et", ExtraTreesClassifier(
                n_estimators=140,
                max_depth=4,
                min_samples_leaf=30,
                max_features="sqrt",
                n_jobs=1,
                random_state=43,
            )),
        ]),
        "gbm": HistGradientBoostingClassifier(
            max_depth=2,
            learning_rate=0.025,
            max_iter=70,
            min_samples_leaf=45,
            l2_regularization=30.0,
            random_state=42,
        ),
    }


def combine_superlearner_predictions(
    preds_matrix: np.ndarray,
    weights: np.ndarray,
    metalearner_transform: str = "none",
) -> np.ndarray:
    """Combine base learner probability predictions either linearly or in H2O-3 logit space."""
    P = np.clip(np.asarray(preds_matrix, dtype=np.float64), 1e-4, 1.0 - 1e-4)
    w = np.asarray(weights, dtype=np.float64)
    mode = str(metalearner_transform or "none").strip().lower()
    if mode == "logit":
        L = np.log(P / (1.0 - P))
        z = np.clip(L @ w, -20.0, 20.0)
        return 1.0 / (1.0 + np.exp(-z))
    return np.clip(P @ w, 1e-5, 1.0 - 1e-5)


def fit_nonnegative_superlearner_weights(
    oof_preds_matrix: np.ndarray,
    y_true: np.ndarray,
    l2_uniform_reg: float = 0.015,
    metalearner_transform: str = "none",
) -> np.ndarray:
    """Solve H2O-3 convex simplex metalearner (`none` probability space or `logit` log-odds space)."""
    P = np.clip(np.asarray(oof_preds_matrix, dtype=np.float64), 1e-4, 1.0 - 1e-4)
    y = np.asarray(y_true, dtype=np.float64)
    k = P.shape[1]
    u = np.full(k, 1.0 / k, dtype=np.float64)
    if len(y) < 30 or k <= 1:
        return u

    mode = str(metalearner_transform or "none").strip().lower()
    if mode not in {"none", "logit"}:
        raise ValueError(f"Unsupported metalearner_transform='{metalearner_transform}'")

    def _obj(w: np.ndarray) -> float:
        pw = combine_superlearner_predictions(P, w, metalearner_transform=mode)
        pw = np.clip(pw, 1e-5, 1.0 - 1e-5)
        nll = -np.mean(y * np.log(pw) + (1.0 - y) * np.log(1.0 - pw))
        reg = float(l2_uniform_reg) * float(np.sum((w - u) ** 2))
        return float(nll + reg)

    res = minimize(
        _obj,
        x0=u,
        method="SLSQP",
        bounds=[(0.0, 1.0)] * k,
        constraints=[{"type": "eq", "fun": lambda w: float(np.sum(w) - 1.0)}],
        options={"maxiter": 200, "ftol": 1e-9},
    )
    if not res.success or not np.all(np.isfinite(res.x)):
        return u
    w_opt = np.clip(res.x, 0.0, 1.0)
    s = float(np.sum(w_opt))
    return (w_opt / s) if s > 1e-9 else u


def build_h2o_mojo_scoring_spec(
    weights: np.ndarray | list[float],
    feature_names: list[str],
    schema_version: str = "gse.h2o_superlearner_mojo.v1",
    metalearner_transform: str = "none",
) -> dict[str, Any]:
    """Export portable zero-JVM JSON scoring contract mirroring H2O MOJO metadata."""
    w_list = [round(float(x), 6) for x in weights]
    payload: dict[str, Any] = {
        "schema": schema_version,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "metalearner_transform": str(metalearner_transform),
        "base_learners": dict(zip(BASE_LEARNER_NAMES, w_list)),
        "feature_names": list(feature_names),
        "feature_count": len(feature_names),
    }
    payload["spec_sha256"] = hashlib.sha256(
        json.dumps(payload, sort_keys=True, ensure_ascii=True).encode("utf-8")
    ).hexdigest()
    return payload


def _walkforward_superlearner_target(
    df_settled: pd.DataFrame,
    target_col: str,
    feature_cols: list[str],
    shrinkage_outdoor: float = 0.45,
    shrinkage_dome: float = 0.55,
    split_by_env: bool = True,
    metalearner_transform: str = "none",
) -> dict[str, Any]:
    sub = df_settled[df_settled[target_col].notna()].copy().reset_index(drop=True)
    y_all = sub[target_col].astype(float).to_numpy()
    n = len(sub)
    base_oof = np.full((n, len(BASE_LEARNER_NAMES)), np.nan, dtype=float)
    meta_pred = np.full(n, np.nan, dtype=float)
    eval_mask = np.zeros(n, dtype=bool)
    last_weights = np.full(len(BASE_LEARNER_NAMES), 1.0 / len(BASE_LEARNER_NAMES), dtype=float)

    for szn in range(2018, 2027):
        if szn < 2026:
            tr_idx = sub.index[sub["season"] < szn].to_numpy()
            te_idx = sub.index[sub["season"] == szn].to_numpy()
            folds = [(tr_idx, te_idx)] if (len(tr_idx) >= 80 and len(te_idx) > 0) else []
        else:
            wks = sorted(sub.loc[sub["season"] == 2026, "week"].unique())
            folds = []
            for wk in wks:
                tr_idx = sub.index[(sub["season"] < 2026) | ((sub["season"] == 2026) & (sub["week"] < wk))].to_numpy()
                te_idx = sub.index[(sub["season"] == 2026) & (sub["week"] == wk)].to_numpy()
                if len(tr_idx) >= 80 and len(te_idx) > 0:
                    folds.append((tr_idx, te_idx))

        for tr_idx, te_idx in folds:
            # Causal metalearner weights strictly from already-realized prior OOS rows (< fold)
            prior_oof_mask = eval_mask.copy()
            prior_oof_mask[te_idx] = False
            if int(np.sum(prior_oof_mask)) >= 80:
                w_meta = fit_nonnegative_superlearner_weights(
                    base_oof[prior_oof_mask],
                    y_all[prior_oof_mask],
                    metalearner_transform=metalearner_transform,
                )
            else:
                w_meta = np.full(len(BASE_LEARNER_NAMES), 1.0 / len(BASE_LEARNER_NAMES), dtype=float)
            last_weights = w_meta

            if split_by_env:
                groups = [(0.0, shrinkage_outdoor), (1.0, shrinkage_dome)]
            else:
                groups = [(None, shrinkage_outdoor)]

            for env_val, shrink in groups:
                if env_val is None:
                    tr_e, te_e = tr_idx, te_idx
                else:
                    tr_e = tr_idx[sub.loc[tr_idx, "is_dome"].to_numpy() == env_val]
                    te_e = te_idx[sub.loc[te_idx, "is_dome"].to_numpy() == env_val]
                if len(te_e) == 0:
                    continue
                fit_idx = tr_e if len(tr_e) >= 80 else tr_idx
                Xtr, ytr = sub.loc[fit_idx, feature_cols], y_all[fit_idx]
                Xte = sub.loc[te_e, feature_cols]

                learners = _build_base_learners()
                fold_preds = np.zeros((len(te_e), len(BASE_LEARNER_NAMES)), dtype=float)
                for j, lname in enumerate(BASE_LEARNER_NAMES):
                    clf = learners[lname].fit(Xtr, ytr)
                    p_raw = clf.predict_proba(Xte)[:, 1]
                    fold_preds[:, j] = 0.5 + shrink * (p_raw - 0.5)
                base_oof[te_e, :] = fold_preds
                meta_pred[te_e] = combine_superlearner_predictions(
                    fold_preds, w_meta, metalearner_transform=metalearner_transform
                )
                eval_mask[te_e] = True

    eval_df = sub.loc[eval_mask].reset_index(drop=True)
    y_ev = y_all[eval_mask]
    p_ev = meta_pred[eval_mask]
    base_metrics = {
        lname: _eval_binary_probs(y_ev, base_oof[eval_mask, j])
        for j, lname in enumerate(BASE_LEARNER_NAMES)
    }

    out_m = eval_df["is_dome"].to_numpy() == 0.0
    dom_m = eval_df["is_dome"].to_numpy() == 1.0
    s26_m = eval_df["season"].to_numpy() == 2026

    return {
        "metalearner_transform": str(metalearner_transform),
        "overall": _eval_binary_probs(y_ev, p_ev),
        "overall_tiers": _eval_ats_tiers(y_ev, p_ev),
        "outdoor": _eval_binary_probs(y_ev[out_m], p_ev[out_m]),
        "outdoor_tiers": _eval_ats_tiers(y_ev[out_m], p_ev[out_m]),
        "indoor_dome": _eval_binary_probs(y_ev[dom_m], p_ev[dom_m]),
        "indoor_dome_tiers": _eval_ats_tiers(y_ev[dom_m], p_ev[dom_m]),
        "season_2026_oos": _eval_binary_probs(y_ev[s26_m], p_ev[s26_m]),
        "base_learners_oos": base_metrics,
        "metalearner_weights": {k: round(float(w), 5) for k, w in zip(BASE_LEARNER_NAMES, last_weights)},
        "mojo_spec": build_h2o_mojo_scoring_spec(
            last_weights, feature_cols, metalearner_transform=metalearner_transform
        ),
    }


def run_lofo_pruned_superlearner_walkforward(df_games: pd.DataFrame) -> dict[str, Any]:
    """Run LOFO-pruned H2O-3 SuperLearner across 9 seasons (2018-2026) in `none` and `logit` space."""
    settled = df_games[df_games["is_settled"] == 1].copy()
    spread_res = _walkforward_superlearner_target(
        settled,
        "home_cover",
        PRUNED_SPREAD_FEATURES,
        shrinkage_outdoor=0.38,
        shrinkage_dome=0.52,
        split_by_env=True,
        metalearner_transform="none",
    )
    spread_logit = _walkforward_superlearner_target(
        settled,
        "home_cover",
        PRUNED_SPREAD_FEATURES,
        shrinkage_outdoor=0.38,
        shrinkage_dome=0.52,
        split_by_env=True,
        metalearner_transform="logit",
    )
    total_res = _walkforward_superlearner_target(
        settled,
        "over_hit",
        PRUNED_TOTAL_FEATURES,
        shrinkage_outdoor=0.45,
        shrinkage_dome=0.45,
        split_by_env=False,
        metalearner_transform="none",
    )
    total_logit = _walkforward_superlearner_target(
        settled,
        "over_hit",
        PRUNED_TOTAL_FEATURES,
        shrinkage_outdoor=0.45,
        shrinkage_dome=0.45,
        split_by_env=False,
        metalearner_transform="logit",
    )
    return {
        "schema": "gse.h2o_superlearner_10season_oos.v1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "pruned_spread_feature_count": len(PRUNED_SPREAD_FEATURES),
        "pruned_total_feature_count": len(PRUNED_TOTAL_FEATURES),
        "spread_ats_superlearner": spread_res,
        "spread_ats_superlearner_logit": spread_logit,
        "totals_ou_superlearner": total_res,
        "totals_ou_superlearner_logit": total_logit,
    }
