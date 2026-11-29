#!/usr/bin/env python3
"""
Wiring Order V2 Items B, AC, and G:
Millington & Powers (2026) `treecomp` Forest Similarity & Two-Stage Hurdle Diagnostics
+ Decroos (2020) VAEP k=10 Action Valuation & Scoring-Rule Calibration Governance.

Weekly-Cycle Pre-Simulation Layers:
  - Items B & AC: `usage` and `matchups` (runs BEFORE Monte Carlo simulation)
  - Item G: `usage` and `situations` (state-delta valuation & probability governance)

References:
  - Millington, E., & Powers, S. (2026). Models in the War Room. Journal of Sports Analytics, 1-12.
    Reference R package: https://github.com/elisabethmill/treecomp
  - Decroos, T. (2020). Soccer Analytics Meets Artificial Intelligence: Learning Value and Style
    from Soccer Event Stream Data (PhD Dissertation, KU Leuven; Chs. 3, 5, 9).
  - Efron, B., & Hastie, T. (2016). Computer Age Statistical Inference (CASI), Chs. 11, 12, 17.
  - James, G., Witten, D., Hastie, T., & Tibshirani, R. (2021). ISLR 2e, Chs. 5, 6, 8.
"""

from __future__ import annotations

import hashlib
import inspect
import json
import math
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

import numpy as np
import pandas as pd
import sklearn
from scipy.optimize import minimize_scalar
from sklearn.calibration import IsotonicRegression
from sklearn.ensemble import (
    ExtraTreesClassifier,
    ExtraTreesRegressor,
    GradientBoostingClassifier,
    GradientBoostingRegressor,
    HistGradientBoostingClassifier,
    HistGradientBoostingRegressor,
    RandomForestClassifier,
    RandomForestRegressor,
)
from sklearn.ensemble._forest import _generate_sample_indices, _get_n_samples_bootstrap
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss

REPO_ROOT = Path(__file__).resolve().parents[2]
NFLVERSE_DIR = REPO_ROOT / "data" / "nflverse"
LIVE_W11_DIR = NFLVERSE_DIR / "pbp" / "w11_w12_live"
CALIBRATION_OUT_PATH = (
    REPO_ROOT
    / "data"
    / "calibration"
    / "wiring_order_v2_treecomp_vaep_and_props_2026_11_29.json"
)

SUPPORTED_FOREST_TYPES = (
    RandomForestRegressor,
    RandomForestClassifier,
    ExtraTreesRegressor,
    ExtraTreesClassifier,
)

UNSUPPORTED_BOOSTED_TYPES = (
    GradientBoostingRegressor,
    GradientBoostingClassifier,
    HistGradientBoostingRegressor,
    HistGradientBoostingClassifier,
)

SUPPORTED_FOREST_FAMILIES: List[str] = ["RandomForest", "ranger"]
GRADIENT_BOOSTING_SIMILARITY_STATUS: str = "OPEN_BUILD_ITEM_NOT_CLAIMED_BY_TREECOMP"

#: Millington & Powers (2026, pp. 10-11) & Amendment Item AC / Delivery 22 Squeeze Overclaim #4.
BOOSTED_TREE_SIMILARITY_EXTENSION_NOTE: Dict[str, Any] = {
    "supported_forest_families": SUPPORTED_FOREST_FAMILIES,
    "gradient_boosting_similarity_status": GRADIENT_BOOSTING_SIMILARITY_STATUS,
    "status": "OPEN_EXTENSION_SCOPED",
    "sklearn_supported_classes": [
        "RandomForestRegressor",
        "RandomForestClassifier",
        "ExtraTreesRegressor",
        "ExtraTreesClassifier",
    ],
    "excluded_boosted_classes": [
        "GradientBoostingRegressor",
        "GradientBoostingClassifier",
        "HistGradientBoostingRegressor",
        "HistGradientBoostingClassifier",
        "XGBoost",
        "LightGBM",
        "CatBoost",
    ],
    "mathematical_reason": (
        "Random forests (RandomForest / ranger) average independent trees so terminal-node co-occurrence "
        "weights w_{0,i} >= 0 form a convex combination summing to 1 with w @ y == predict(x_0). "
        "Gradient-boosted trees fit sequential shrinkage-scaled trees to negative gradients/residuals, "
        "so observation influence across stages m=1..M produces signed (non-convex) linear weights "
        "requiring recursive Jacobian/residual-projection unrolling rather than leaf co-occurrence."
    ),
    "source_citation": "Millington & Powers (2026, Sec. Software p. 3 & Future Work pp. 10-11); Wiring Order V2 Item AC.",
}

#: Reference shrinkage constant from Millington & Powers (2026, Eq. 3, p. 4).
WAR_ROOM_REFERENCE_C_HAT: float = 20.7


class UnsupportedBoostedTreeSimilarityError(TypeError):
    """Raised when extract_similarity is called on a boosted or non-forest estimator."""


class IngestionQARangeError(ValueError):
    """Raised when player rate or attempt features violate physical ingestion bounds."""


class ZeroConflatedTargetError(ValueError):
    """Raised when a hurdle model is handed a zero-conflated EPA/percentile target without approval."""


class ScoringRuleMismatchError(ValueError):
    """Raised when downstream probability arithmetic mismatches the proper scoring rule."""


def _call_get_n_samples_bootstrap(n_samples: int, max_samples: Any) -> int:
    sig = inspect.signature(_get_n_samples_bootstrap)
    if "sample_weight" in sig.parameters:
        return int(_get_n_samples_bootstrap(n_samples, max_samples, None))
    return int(_get_n_samples_bootstrap(n_samples, max_samples))


def _call_generate_sample_indices(
    random_state: Any, n_samples: int, n_samples_bootstrap: int
) -> np.ndarray:
    sig = inspect.signature(_generate_sample_indices)
    if "sample_weight" in sig.parameters:
        return _generate_sample_indices(random_state, n_samples, n_samples_bootstrap, None)
    return _generate_sample_indices(random_state, n_samples, n_samples_bootstrap)


def _to_2d_float_array(
    data: Union[np.ndarray, pd.DataFrame, Sequence[Sequence[float]]],
    feature_names: Optional[Sequence[str]] = None,
) -> np.ndarray:
    if isinstance(data, pd.DataFrame):
        if feature_names is not None and all(c in data.columns for c in feature_names):
            arr = data.loc[:, list(feature_names)].to_numpy(dtype=np.float64)
        else:
            arr = data.to_numpy(dtype=np.float64)
    else:
        arr = np.asarray(data, dtype=np.float64)
    if arr.ndim == 1:
        arr = arr.reshape(1, -1)
    return arr


def _detect_exact_training_reference(
    fitted_forest: Any, X_ref: np.ndarray
) -> bool:
    """
    Verifies whether `X_ref` is the exact training feature matrix `X_train` used to
    fit `fitted_forest` by checking whether bootstrap leaf sample multiplicities on
    `X_ref` match `est.tree_.weighted_n_node_samples` across check trees.
    """
    estimators = getattr(fitted_forest, "estimators_", None)
    if not estimators:
        return False
    n_ref = len(X_ref)
    if n_ref == 0:
        return False

    is_bootstrap = bool(getattr(fitted_forest, "bootstrap", False))
    try:
        n_bs = (
            _call_get_n_samples_bootstrap(n_ref, getattr(fitted_forest, "max_samples", None))
            if is_bootstrap
            else n_ref
        )
    except ValueError:
        return False

    check_count = min(3, len(estimators))
    for b_idx in range(check_count):
        est = estimators[b_idx]
        leaves_ref = est.apply(X_ref)
        if is_bootstrap:
            s_idx = _call_generate_sample_indices(est.random_state, n_ref, n_bs)
            mult = np.bincount(s_idx, minlength=n_ref).astype(np.float64)
        else:
            mult = np.ones(n_ref, dtype=np.float64)
        node_counts = np.bincount(leaves_ref, weights=mult, minlength=est.tree_.node_count)
        leaf_mask = est.tree_.children_left == -1
        if not np.allclose(
            node_counts[leaf_mask],
            est.tree_.weighted_n_node_samples[leaf_mask],
            atol=1e-9,
        ):
            return False
    return True


def extract_similarity(
    fitted_forest: Any,
    new_data: Union[np.ndarray, pd.DataFrame, Sequence[Sequence[float]]],
    ref_data: Union[np.ndarray, pd.DataFrame, Sequence[Sequence[float]]],
    is_training_ref: Optional[bool] = None,
) -> np.ndarray:
    """
    Millington & Powers (2026) `treecomp::extract_similarity(fitted_forest, new_data, ref_data)`.

    Computes exact terminal-node co-occurrence similarity weights:
        w_hat_{0,i} = (1 / B) * sum_{b=1}^B (n_{b,i} / |T_{b,0}|) * I(T_b(x_0) == T_b(x_i))

    Properties:
      - Supports RandomForestRegressor, RandomForestClassifier, ExtraTreesRegressor,
        and ExtraTreesClassifier (raises UnsupportedBoostedTreeSimilarityError on
        gradient-boosted models per Millington & Powers p. 3 & pp. 10-11).
      - Separates `ref_data` from `train_data` so comps can be drawn against a curated
        reference pool (`is_training_ref=False` -> n_{b,i} = 1 over reference candidates).
      - When `ref_data` equals `train_data` (`is_training_ref=True`, auto-detected),
        exact bootstrap multiplicities n_{b,i} are applied so that:
          * For regressors: `W @ y_train == fitted_forest.predict(new_data)` to ~1e-15.
          * For binary classifiers: `W @ y_train == fitted_forest.predict_proba(new_data)[:, 1]` to ~1e-15.

    Returns:
      2D numpy array of shape `(len(new_data), len(ref_data))` with non-negative weights.
    """
    if isinstance(fitted_forest, UNSUPPORTED_BOOSTED_TYPES) or "Boost" in type(fitted_forest).__name__:
        raise UnsupportedBoostedTreeSimilarityError(
            f"extract_similarity supports random forest / ExtraTrees objects only, got "
            f"{type(fitted_forest).__name__}. {BOOSTED_TREE_SIMILARITY_EXTENSION_NOTE['mathematical_reason']}"
        )
    if not isinstance(fitted_forest, SUPPORTED_FOREST_TYPES):
        raise UnsupportedBoostedTreeSimilarityError(
            f"Unsupported estimator type {type(fitted_forest).__name__}; expected one of "
            f"{[c.__name__ for c in SUPPORTED_FOREST_TYPES]}."
        )
    if not hasattr(fitted_forest, "estimators_") or len(fitted_forest.estimators_) == 0:
        raise ValueError("fitted_forest must be fitted before calling extract_similarity.")

    feat_names = getattr(fitted_forest, "feature_names_in_", None)
    X_new = _to_2d_float_array(new_data, feat_names)
    X_ref = _to_2d_float_array(ref_data, feat_names)

    n_new = X_new.shape[0]
    n_ref = X_ref.shape[0]
    if n_ref == 0:
        raise ValueError("ref_data must contain at least one observation.")

    use_train_mult = (
        _detect_exact_training_reference(fitted_forest, X_ref)
        if is_training_ref is None
        else bool(is_training_ref)
    )
    is_bootstrap = bool(getattr(fitted_forest, "bootstrap", False)) and use_train_mult
    n_bs = (
        _call_get_n_samples_bootstrap(n_ref, getattr(fitted_forest, "max_samples", None))
        if is_bootstrap
        else n_ref
    )

    W = np.zeros((n_new, n_ref), dtype=np.float64)
    active_tree_counts = np.zeros(n_new, dtype=np.float64)

    for est in fitted_forest.estimators_:
        leaves_ref = est.apply(X_ref)
        leaves_new = est.apply(X_new)
        if is_bootstrap:
            s_idx = _call_generate_sample_indices(est.random_state, n_ref, n_bs)
            mult = np.bincount(s_idx, minlength=n_ref).astype(np.float64)
        else:
            mult = np.ones(n_ref, dtype=np.float64)

        node_denom = np.bincount(leaves_ref, weights=mult, minlength=est.tree_.node_count)
        query_denoms = node_denom[leaves_new]  # (n_new,)
        valid_q = query_denoms > 0.0
        if not np.any(valid_q):
            continue
        active_tree_counts[valid_q] += 1.0
        co_occ = (leaves_new[valid_q, None] == leaves_ref[None, :]).astype(np.float64)
        W[valid_q] += (co_occ * mult[None, :]) / query_denoms[valid_q, None]

    safe_counts = np.where(active_tree_counts > 0.0, active_tree_counts, 1.0)
    W /= safe_counts[:, None]
    return W


def compute_mccaffrey_ess(weights: np.ndarray) -> Union[float, np.ndarray]:
    """
    McCaffrey Effective Sample Size: ESS = 1 / sum_i w_{0,i}^2 (normalized if sum != 1).
    Accepts 1D weight vector `(n_ref,)` or 2D weight matrix `(n_new, n_ref)`.
    """
    arr = np.asarray(weights, dtype=np.float64)
    if arr.ndim == 1:
        s = float(np.sum(arr))
        if s <= 1e-15:
            return 0.0
        w_norm = arr / s
        denom = float(np.sum(w_norm * w_norm))
        return float(1.0 / denom) if denom > 1e-15 else 0.0
    row_sums = np.sum(arr, axis=1, keepdims=True)
    w_norm = np.where(row_sums > 1e-15, arr / np.maximum(row_sums, 1e-15), 0.0)
    sq_sum = np.sum(w_norm * w_norm, axis=1)
    return np.where(sq_sum > 1e-15, 1.0 / sq_sum, 0.0)


def extract_forest_metadata(fitted_forest: Any) -> Dict[str, Any]:
    """Extracts forest version and standardized `(n_estimators, mtry, min_node_size, max_depth)`."""
    n_feat = int(getattr(fitted_forest, "n_features_in_", 0))
    max_features = getattr(fitted_forest, "max_features", None)
    if isinstance(max_features, int):
        mtry_resolved: Union[int, float, str] = int(max_features)
    elif isinstance(max_features, float):
        mtry_resolved = max(1, int(round(max_features * max(1, n_feat))))
    elif max_features == "sqrt":
        mtry_resolved = max(1, int(math.sqrt(max(1, n_feat))))
    elif max_features == "log2":
        mtry_resolved = max(1, int(math.log2(max(1, n_feat))))
    elif max_features is None:
        mtry_resolved = n_feat
    else:
        mtry_resolved = str(max_features)

    return {
        "forest_version": f"sklearn-{sklearn.__version__}:{type(fitted_forest).__name__}",
        "hyperparameters": {
            "n_estimators": int(getattr(fitted_forest, "n_estimators", len(fitted_forest.estimators_))),
            "mtry": mtry_resolved,
            "min_node_size": int(getattr(fitted_forest, "min_samples_leaf", 1)),
            "max_depth": getattr(fitted_forest, "max_depth", None),
        },
    }


def format_top_comps(
    weight_row: np.ndarray,
    ref_metadata: pd.DataFrame,
    ref_outcomes: np.ndarray,
    top_k: int = 10,
) -> Tuple[List[Dict[str, Any]], float]:
    """Returns top-k comps with IDs, weights, realized outcomes, and top-k mass."""
    order = np.argsort(-weight_row)[: min(top_k, len(weight_row))]
    top_mass = float(np.sum(weight_row[order]))
    comps: List[Dict[str, Any]] = []
    for rank_i, idx in enumerate(order, start=1):
        w_val = float(weight_row[int(idx)])
        if w_val <= 0.0:
            continue
        row_meta = ref_metadata.iloc[int(idx)]
        comps.append(
            {
                "rank": rank_i,
                "player_id": str(row_meta.get("player_id", "")),
                "player_name": str(
                    row_meta.get("player_display_name")
                    or row_meta.get("player_name")
                    or row_meta.get("player", "")
                ),
                "game_id": str(row_meta.get("game_id", "")),
                "team": str(row_meta.get("team", "")),
                "season": int(row_meta.get("season", 2026)),
                "week": int(row_meta.get("week", 0)),
                "weight": round(w_val, 6),
                "realized_outcome": round(float(ref_outcomes[int(idx)]), 4),
                "realized_y": round(float(ref_outcomes[int(idx)]), 4),
            }
        )
    return comps, round(top_mass, 6)


# ---------------------------------------------------------------------------
# Playing-Time Empirical Shrinkage (c_hat = 20.7) & Ingestion QA Gate
# ---------------------------------------------------------------------------


def shrink_rate_with_playing_time(
    observed_rate: Union[float, np.ndarray],
    exposure_attempts: Union[float, np.ndarray],
    c_hat: float = WAR_ROOM_REFERENCE_C_HAT,
    prior_center: float = 0.0,
) -> Union[float, np.ndarray]:
    """
    Millington & Powers (2026, Eq. 3, p. 4) playing-time empirical shrinkage:
        shrunk = (ATT * observed_rate + c_hat * prior_center) / (ATT + c_hat)

    Reference fixture (prior_center=0.0, c_hat=20.7):
        26 * 64.7 / (26 + 20.7) = 36.021413... -> 36.021
    """
    num = np.asarray(exposure_attempts, dtype=np.float64) * np.asarray(
        observed_rate, dtype=np.float64
    ) + c_hat * prior_center
    den = np.asarray(exposure_attempts, dtype=np.float64) + c_hat
    res = np.where(den > 0.0, num / den, prior_center)
    if np.ndim(observed_rate) == 0 and np.ndim(exposure_attempts) == 0:
        return float(res)
    return res


def estimate_playing_time_shrinkage_c_with_selection_audit(
    early_df: pd.DataFrame,
    late_df: pd.DataFrame,
    player_col: str = "player_id",
    exposure_col: str = "attempts",
    rate_col: str = "rate_metric",
    prior_center: float = 0.0,
) -> Dict[str, Any]:
    """
    Estimates c_hat by minimizing next-period squared error on continuing players Q:
        c_hat = argmin_{c > 0} sum_{q in Q} (Y'_q - (ATT_q * Y_q + c * prior) / (ATT_q + c))^2

    Audits survivorship/continuing-sample selection bias between continuing players (observed
    in both periods) and one-and-done / non-continuing players (observed only in period 1),
    per Millington & Powers squeeze item 7 / Amendment Item AC.
    """
    e_valid = early_df[early_df[exposure_col] > 0].copy()
    l_valid = late_df[late_df[exposure_col] > 0].copy()

    merged = e_valid.merge(
        l_valid[[player_col, exposure_col, rate_col]],
        on=player_col,
        how="left",
        suffixes=("_early", "_late"),
    )
    continuing = merged[merged[f"{rate_col}_late"].notna()].copy()
    one_and_done = merged[merged[f"{rate_col}_late"].isna()].copy()

    if len(continuing) >= 3:
        att_q = continuing[f"{exposure_col}_early"].to_numpy(dtype=np.float64)
        y_q = continuing[f"{rate_col}_early"].to_numpy(dtype=np.float64)
        y_next = continuing[f"{rate_col}_late"].to_numpy(dtype=np.float64)

        def _loss(c_val: float) -> float:
            pred = (att_q * y_q + c_val * prior_center) / (att_q + c_val)
            return float(np.mean((y_next - pred) ** 2))

        opt = minimize_scalar(_loss, bounds=(0.5, 500.0), method="bounded")
        c_hat_fitted = float(opt.x)
        mse_shrunk = float(opt.fun)
        mse_unshrunk = float(np.mean((y_next - y_q) ** 2))
    else:
        c_hat_fitted = WAR_ROOM_REFERENCE_C_HAT
        mse_shrunk = 0.0
        mse_unshrunk = 0.0

    cont_mean_rate = float(continuing[f"{rate_col}_early"].mean()) if len(continuing) else 0.0
    oad_mean_rate = float(one_and_done[f"{rate_col}_early"].mean()) if len(one_and_done) else 0.0
    cont_mean_exp = float(continuing[f"{exposure_col}_early"].mean()) if len(continuing) else 0.0
    oad_mean_exp = float(one_and_done[f"{exposure_col}_early"].mean()) if len(one_and_done) else 0.0
    selection_rate_gap = cont_mean_rate - oad_mean_rate
    exposure_ratio = (cont_mean_exp / max(1.0, oad_mean_exp)) if len(one_and_done) else 1.0
    # Inflate c for one-and-done / low-exposure cohorts when continuing selection bias is positive
    c_hat_one_and_done_adjusted = c_hat_fitted * max(1.0, min(2.5, math.sqrt(max(1.0, exposure_ratio))))

    fixture_check = shrink_rate_with_playing_time(64.7, 26.0, c_hat=WAR_ROOM_REFERENCE_C_HAT, prior_center=0.0)

    return {
        "c_hat_war_room_reference": WAR_ROOM_REFERENCE_C_HAT,
        "war_room_fixture_26_att_64_7_qbr": round(float(fixture_check), 3),
        "war_room_fixture_exact_match": round(float(fixture_check), 3) == 36.021,
        "c_hat_fitted_continuing": round(c_hat_fitted, 4),
        "c_hat_one_and_done_adjusted": round(c_hat_one_and_done_adjusted, 4),
        "next_period_mse_shrunk": round(mse_shrunk, 4),
        "next_period_mse_unshrunk": round(mse_unshrunk, 4),
        "shrinkage_selection_audit": {
            "n_total_early": int(len(merged)),
            "n_continuing": int(len(continuing)),
            "n_one_and_done": int(len(one_and_done)),
            "continuing_share": round(len(continuing) / max(1, len(merged)), 4),
            "continuing_mean_exposure": round(cont_mean_exp, 3),
            "one_and_done_mean_exposure": round(oad_mean_exp, 3),
            "continuing_mean_rate": round(cont_mean_rate, 4),
            "one_and_done_mean_rate": round(oad_mean_rate, 4),
            "continuing_vs_one_and_done_rate_gap": round(selection_rate_gap, 4),
            "selection_bias_detected": abs(selection_rate_gap) > 0.05 * max(1.0, abs(cont_mean_rate)),
            "one_and_done_separate_c_required": bool(len(one_and_done) > 0 and cont_mean_exp > oad_mean_exp),
        },
    }


def audit_player_ingestion_qa(
    df: pd.DataFrame,
    min_games_floor: int = 2,
    min_attempts_floor: int = 8,
    max_passer_rating: float = 158.3,
    min_passer_rating: float = 0.0,
    max_ypa: float = 18.0,
    min_ypa: float = -2.0,
    strict: bool = False,
) -> Tuple[pd.DataFrame, List[Dict[str, Any]]]:
    """
    Amendment Item AC Ingestion QA Range Gate.

    Catches small-attempt / single-game rate contamination BEFORE any tree split or leaf
    assignment occurs (specifically rejecting Millington & Powers Table 1 artifacts such as
    `passer_rating == 648.4`, `passer_rating == -200.0`, `YPA == 26.0`, and `final_games == 1`).
    """
    rejected: List[Dict[str, Any]] = []
    keep_mask = np.ones(len(df), dtype=bool)

    for pos_idx, (_, row) in enumerate(df.iterrows()):
        reasons: List[str] = []
        if "passer_rating" in row and pd.notna(row["passer_rating"]):
            pr = float(row["passer_rating"])
            if pr > max_passer_rating or pr < min_passer_rating:
                reasons.append(
                    f"CORRUPTED_PASSER_RATING_OUTLIER(passer_rating={pr:.2f} outside [{min_passer_rating}, {max_passer_rating}])"
                )
        if "ypa" in row and pd.notna(row["ypa"]):
            ypa_v = float(row["ypa"])
            if ypa_v > max_ypa or ypa_v < min_ypa:
                reasons.append(f"CORRUPTED_YPA_OUTLIER(ypa={ypa_v:.2f} outside [{min_ypa}, {max_ypa}])")
        if "final_games" in row and pd.notna(row["final_games"]):
            fg = float(row["final_games"])
            if fg < min_games_floor:
                reasons.append(f"BELOW_FINAL_GAMES_FLOOR(final_games={fg:.1f} < {min_games_floor})")
        if "attempts_window" in row and pd.notna(row["attempts_window"]):
            att_w = float(row["attempts_window"])
            if 0.0 < att_w < min_attempts_floor:
                reasons.append(f"BELOW_ATTEMPTS_FLOOR(attempts_window={att_w:.1f} < {min_attempts_floor})")

        if reasons:
            keep_mask[pos_idx] = False
            rejected.append(
                {
                    "row_index": int(pos_idx),
                    "player_id": str(row.get("player_id", "")),
                    "player_name": str(row.get("player_name", row.get("player_display_name", ""))),
                    "reasons": reasons,
                }
            )

    if strict and rejected:
        raise IngestionQARangeError(
            f"Ingestion QA range gate rejected {len(rejected)} contaminated rows: {rejected[:3]}"
        )
    return df.loc[keep_mask].reset_index(drop=True), rejected


def audit_hurdle_target_choice(
    target_name: str, allow_zero_conflated_override: bool = False
) -> Dict[str, Any]:
    """
    Amendment Item AC Outcome Rule:
    Rejects zero-conflated EPA/QBR targets where 0 simultaneously encodes 'never played'
    and a mid-scale or worst-possible active performance, preferring non-negative value,
    AV/nflWAR, yardage, or fantasy-point targets.
    """
    lowered = target_name.strip().lower()
    conflated_tokens = ("qbr_reg", "epa_shrunk_zero", "raw_epa_zero_imputed", "qbr_zero_floor")
    is_conflated = any(tok in lowered for tok in conflated_tokens)
    if is_conflated and not allow_zero_conflated_override:
        raise ZeroConflatedTargetError(
            f"Target '{target_name}' conflates never-played (0) with active performance scale; "
            "use Approximate Value (AV), nflWAR proxy, yardage, or non-negative fantasy points."
        )
    return {
        "target_name": target_name,
        "zero_conflated_epa_flag": is_conflated,
        "preferred_nonnegative_value_family": not is_conflated,
    }


def check_grid_boundary_hits(
    best_params: Dict[str, Any],
    param_grid: Dict[str, Sequence[Any]],
    n_features: int,
) -> Dict[str, Any]:
    """
    Detects whether tuned forest hyperparameters sit on the edge of the searched grid
    (such as Millington & Powers' regression optimum `mtry=1` or classification optimum
    `min_node_size=5`) and computes expanded candidate values when a boundary is hit.
    """
    boundary_hits: List[str] = []
    expanded_grid: Dict[str, List[Any]] = {k: list(v) for k, v in param_grid.items()}

    mtry_vals = sorted(int(x) for x in param_grid.get("mtry", []) if x is not None)
    if mtry_vals and "mtry" in best_params:
        b_mtry = int(best_params["mtry"])
        if b_mtry == mtry_vals[0]:
            boundary_hits.append(f"mtry_lower_boundary({b_mtry})")
            if b_mtry > 1 and (b_mtry - 1) not in expanded_grid["mtry"]:
                expanded_grid["mtry"] = sorted({1, max(1, b_mtry // 2), *mtry_vals})
            elif b_mtry == 1:
                # mtry=1 is the hard structural minimum (random split variable selection);
                # add denser interior neighbor mtry=2,3 to verify it is not a coarse-grid artifact.
                extra_m = [m for m in (2, 3) if m <= n_features]
                expanded_grid["mtry"] = sorted({*mtry_vals, *extra_m})
        if len(mtry_vals) > 1 and b_mtry == mtry_vals[-1] and b_mtry < n_features:
            boundary_hits.append(f"mtry_upper_boundary({b_mtry})")
            expanded_grid["mtry"] = sorted({*mtry_vals, min(n_features, b_mtry * 2), n_features})

    mns_vals = sorted(int(x) for x in param_grid.get("min_node_size", []) if x is not None)
    if mns_vals and "min_node_size" in best_params:
        b_mns = int(best_params["min_node_size"])
        if b_mns == mns_vals[0] and b_mns > 1:
            boundary_hits.append(f"min_node_size_lower_boundary({b_mns})")
            lower_ext = max(2, b_mns // 2) if b_mns > 2 else 1
            expanded_grid["min_node_size"] = sorted({lower_ext, *mns_vals})
        if len(mns_vals) > 1 and b_mns == mns_vals[-1]:
            boundary_hits.append(f"min_node_size_upper_boundary({b_mns})")
            expanded_grid["min_node_size"] = sorted({*mns_vals, int(b_mns * 1.5)})

    md_vals = sorted(int(x) for x in param_grid.get("max_depth", []) if x is not None)
    if md_vals and best_params.get("max_depth") is not None:
        b_md = int(best_params["max_depth"])
        if b_md == md_vals[0] and b_md > 2:
            boundary_hits.append(f"max_depth_lower_boundary({b_md})")
            expanded_grid["max_depth"] = sorted({max(2, b_md - 2), *md_vals})
        if len(md_vals) > 1 and b_md == md_vals[-1]:
            boundary_hits.append(f"max_depth_upper_boundary({b_md})")
            expanded_grid["max_depth"] = sorted({*md_vals, b_md * 2})

    return {
        "grid_boundary_flag": len(boundary_hits) > 0,
        "boundary_hits": boundary_hits,
        "mtry_1_random_split_warning": best_params.get("mtry") == 1,
        "expanded_grid": expanded_grid,
    }


@dataclass
class TwoStageHurdleFitSummary:
    target_name: str
    n_train: int
    n_positive_train: int
    positive_rate_train: float
    stage1_metadata: Dict[str, Any]
    stage2_metadata: Dict[str, Any]
    stage1_boundary_audit: Dict[str, Any]
    stage2_boundary_audit: Dict[str, Any]
    grid_boundary_flag: bool
    stage1_oob_brier: float
    stage1_val_brier: float
    stage2_oob_rmse: float
    stage2_val_rmse: float
    oob_test_gap: Dict[str, float]


class TwoStageHurdleForest:
    """
    Millington & Powers (2026) Two-Stage Zero-Inflated Hurdle Random Forest:
        y_hat(x_0) = P_hat(Y > 0 | x_0) * E_hat[Y | Y > 0, x_0]

    Emits per-prediction and per-stage `treecomp` similarity weights, `top_comps`,
    `comp_top10_mass_by_stage`, `ess_by_stage`, `fragile_low_ess`, `grid_boundary_flag`,
    and OOB vs held-out gap (`oob_test_gap`).
    """

    def __init__(
        self,
        target_name: str = "receiving_yards",
        n_estimators: int = 120,
        ess_floor: float = 25.0,
        seed: int = 20261129,
    ) -> None:
        self.target_audit = audit_hurdle_target_choice(target_name)
        self.target_name = target_name
        self.n_estimators = n_estimators
        self.ess_floor = ess_floor
        self.seed = seed
        self.stage1_clf: Optional[RandomForestClassifier] = None
        self.stage2_reg: Optional[RandomForestRegressor] = None
        self.X_train_stage1_: Optional[np.ndarray] = None
        self.y_train_stage1_: Optional[np.ndarray] = None
        self.meta_stage1_: Optional[pd.DataFrame] = None
        self.X_train_stage2_: Optional[np.ndarray] = None
        self.y_train_stage2_: Optional[np.ndarray] = None
        self.meta_stage2_: Optional[pd.DataFrame] = None
        self.feature_names_: List[str] = []
        self.fit_summary_: Optional[TwoStageHurdleFitSummary] = None

    def _tune_stage(
        self,
        X_tr: np.ndarray,
        y_tr: np.ndarray,
        weeks_tr: np.ndarray,
        is_classifier: bool,
    ) -> Tuple[Dict[str, int], Dict[str, Any]]:
        n_feat = X_tr.shape[1]
        init_grid = {
            "mtry": sorted({1, min(n_feat, 2), min(n_feat, max(2, int(round(math.sqrt(n_feat))))), min(n_feat, max(3, n_feat // 2))}),
            "min_node_size": [5, 12, 25],
            "max_depth": [4, 8, 14],
        }
        uniq_weeks = np.unique(weeks_tr)
        if len(uniq_weeks) >= 4:
            val_cut = uniq_weeks[int(len(uniq_weeks) * 0.75)]
            tr_mask = weeks_tr < val_cut
            va_mask = weeks_tr >= val_cut
            if np.sum(tr_mask) < 20 or np.sum(va_mask) < 10:
                tr_mask = np.arange(len(X_tr)) < int(0.8 * len(X_tr))
                va_mask = ~tr_mask
        else:
            tr_mask = np.arange(len(X_tr)) < int(0.8 * len(X_tr))
            va_mask = ~tr_mask

        def _eval_grid(grid: Dict[str, Sequence[int]]) -> Tuple[Dict[str, int], float]:
            best_score = float("inf")
            best_cfg = {"mtry": grid["mtry"][0], "min_node_size": grid["min_node_size"][0], "max_depth": grid["max_depth"][0]}
            for mtry in grid["mtry"]:
                for mns in grid["min_node_size"]:
                    for md in grid["max_depth"]:
                        if is_classifier:
                            if len(np.unique(y_tr[tr_mask])) < 2:
                                score = 0.0
                            else:
                                m = RandomForestClassifier(
                                    n_estimators=40,
                                    max_features=int(mtry),
                                    min_samples_leaf=int(mns),
                                    max_depth=int(md),
                                    random_state=self.seed,
                                    n_jobs=-1,
                                ).fit(X_tr[tr_mask], y_tr[tr_mask])
                                probs = m.predict_proba(X_tr[va_mask])[:, 1]
                                score = float(brier_score_loss(y_tr[va_mask], probs))
                        else:
                            m = RandomForestRegressor(
                                n_estimators=40,
                                max_features=int(mtry),
                                min_samples_leaf=int(mns),
                                max_depth=int(md),
                                random_state=self.seed,
                                n_jobs=-1,
                            ).fit(X_tr[tr_mask], y_tr[tr_mask])
                            preds = m.predict(X_tr[va_mask])
                            score = float(np.mean((y_tr[va_mask] - preds) ** 2))
                        if score < best_score:
                            best_score = score
                            best_cfg = {"mtry": int(mtry), "min_node_size": int(mns), "max_depth": int(md)}
            return best_cfg, best_score

        initial_best, initial_loss = _eval_grid(init_grid)
        boundary_info = check_grid_boundary_hits(initial_best, init_grid, n_features=n_feat)
        final_best = dict(initial_best)
        final_loss = initial_loss
        grid_was_expanded = False
        post_expansion_flag = False
        if boundary_info["grid_boundary_flag"] and boundary_info["expanded_grid"] != init_grid:
            grid_was_expanded = True
            final_best, final_loss = _eval_grid(boundary_info["expanded_grid"])
            post_check = check_grid_boundary_hits(final_best, boundary_info["expanded_grid"], n_features=n_feat)
            post_expansion_flag = bool(post_check["grid_boundary_flag"])

        audit = {
            "initial_grid": init_grid,
            "initial_optimum": initial_best,
            "initial_val_loss": round(initial_loss, 6),
            "initial_grid_boundary_flag": boundary_info["grid_boundary_flag"],
            "initial_boundary_hits": boundary_info["boundary_hits"],
            "grid_expanded": grid_was_expanded,
            "final_optimum": final_best,
            "final_val_loss": round(final_loss, 6),
            "post_expansion_boundary_flag": post_expansion_flag,
            "mtry_1_random_split_warning": final_best["mtry"] == 1,
        }
        return final_best, audit

    def fit(
        self,
        X_train: Union[pd.DataFrame, np.ndarray],
        y_train: Union[pd.Series, np.ndarray],
        metadata_df: pd.DataFrame,
        X_val: Optional[Union[pd.DataFrame, np.ndarray]] = None,
        y_val: Optional[Union[pd.Series, np.ndarray]] = None,
    ) -> "TwoStageHurdleForest":
        if isinstance(X_train, pd.DataFrame):
            self.feature_names_ = list(X_train.columns)
            X_arr = X_train.to_numpy(dtype=np.float64)
        else:
            X_arr = np.asarray(X_train, dtype=np.float64)
            self.feature_names_ = [f"f_{j}" for j in range(X_arr.shape[1])]

        y_arr = np.asarray(y_train, dtype=np.float64)
        y_pos_ind = (y_arr > 0.0).astype(int)
        weeks_arr = (
            metadata_df["week"].to_numpy(dtype=int)
            if "week" in metadata_df.columns
            else np.arange(len(y_arr))
        )

        # Tune Stage 1 (P(Y > 0 | x)) and Stage 2 (E[Y | Y > 0, x])
        s1_cfg, s1_audit = self._tune_stage(X_arr, y_pos_ind, weeks_arr, is_classifier=True)
        pos_mask = y_arr > 0.0
        if int(np.sum(pos_mask)) < 10:
            raise ValueError("Insufficient positive outcomes to fit Stage 2 hurdle forest.")
        s2_cfg, s2_audit = self._tune_stage(
            X_arr[pos_mask], y_arr[pos_mask], weeks_arr[pos_mask], is_classifier=False
        )

        # Handle degenerate all-positive training slice gracefully
        has_both_classes = len(np.unique(y_pos_ind)) >= 2
        self.stage1_clf = RandomForestClassifier(
            n_estimators=self.n_estimators,
            max_features=s1_cfg["mtry"],
            min_samples_leaf=s1_cfg["min_node_size"],
            max_depth=s1_cfg["max_depth"],
            oob_score=has_both_classes,
            random_state=self.seed,
            n_jobs=-1,
        ).fit(X_arr, y_pos_ind)

        self.stage2_reg = RandomForestRegressor(
            n_estimators=self.n_estimators,
            max_features=s2_cfg["mtry"],
            min_samples_leaf=s2_cfg["min_node_size"],
            max_depth=s2_cfg["max_depth"],
            oob_score=True,
            random_state=self.seed + 17,
            n_jobs=-1,
        ).fit(X_arr[pos_mask], y_arr[pos_mask])

        self.X_train_stage1_ = X_arr
        self.y_train_stage1_ = y_pos_ind.astype(np.float64)
        self.meta_stage1_ = metadata_df.reset_index(drop=True).copy()

        self.X_train_stage2_ = X_arr[pos_mask]
        self.y_train_stage2_ = y_arr[pos_mask]
        self.meta_stage2_ = metadata_df.loc[pos_mask].reset_index(drop=True).copy()

        if has_both_classes and hasattr(self.stage1_clf, "oob_decision_function_"):
            oob_p1 = np.nan_to_num(self.stage1_clf.oob_decision_function_[:, 1], nan=float(np.mean(y_pos_ind)))
            s1_oob_brier = float(brier_score_loss(y_pos_ind, oob_p1))
        else:
            s1_oob_brier = 0.0

        s2_oob_pred = np.nan_to_num(self.stage2_reg.oob_prediction_, nan=float(np.mean(y_arr[pos_mask])))
        s2_oob_rmse = float(np.sqrt(np.mean((y_arr[pos_mask] - s2_oob_pred) ** 2)))

        if X_val is not None and y_val is not None and len(y_val) > 0:
            X_v = _to_2d_float_array(X_val, self.feature_names_)
            y_v = np.asarray(y_val, dtype=np.float64)
            y_v_ind = (y_v > 0.0).astype(int)
            p_v = (
                self.stage1_clf.predict_proba(X_v)[:, 1]
                if has_both_classes
                else np.ones(len(y_v), dtype=np.float64)
            )
            s1_val_brier = float(brier_score_loss(y_v_ind, p_v))
            v_pos = y_v > 0.0
            if np.any(v_pos):
                s2_val_rmse = float(
                    np.sqrt(np.mean((y_v[v_pos] - self.stage2_reg.predict(X_v[v_pos])) ** 2))
                )
            else:
                s2_val_rmse = s2_oob_rmse
        else:
            s1_val_brier = s1_oob_brier
            s2_val_rmse = s2_oob_rmse

        self.fit_summary_ = TwoStageHurdleFitSummary(
            target_name=self.target_name,
            n_train=int(len(y_arr)),
            n_positive_train=int(np.sum(pos_mask)),
            positive_rate_train=round(float(np.mean(y_pos_ind)), 4),
            stage1_metadata=extract_forest_metadata(self.stage1_clf),
            stage2_metadata=extract_forest_metadata(self.stage2_reg),
            stage1_boundary_audit=s1_audit,
            stage2_boundary_audit=s2_audit,
            grid_boundary_flag=bool(
                s1_audit["initial_grid_boundary_flag"] or s2_audit["initial_grid_boundary_flag"]
            ),
            stage1_oob_brier=round(s1_oob_brier, 6),
            stage1_val_brier=round(s1_val_brier, 6),
            stage2_oob_rmse=round(s2_oob_rmse, 4),
            stage2_val_rmse=round(s2_val_rmse, 4),
            oob_test_gap={
                "stage1_brier_gap": round(abs(s1_val_brier - s1_oob_brier), 6),
                "stage2_rmse_gap": round(abs(s2_val_rmse - s2_oob_rmse), 4),
            },
        )
        return self

    def predict_with_comps(
        self,
        X_new: Union[pd.DataFrame, np.ndarray],
        query_metadata: Optional[pd.DataFrame] = None,
        curated_ref_X: Optional[Union[pd.DataFrame, np.ndarray]] = None,
        curated_ref_y: Optional[np.ndarray] = None,
        curated_ref_meta: Optional[pd.DataFrame] = None,
        top_k: int = 10,
    ) -> List[Dict[str, Any]]:
        if self.stage1_clf is None or self.stage2_reg is None or self.fit_summary_ is None:
            raise RuntimeError("TwoStageHurdleForest must be fitted before predict_with_comps.")

        X_q = _to_2d_float_array(X_new, self.feature_names_)
        has_both = len(self.stage1_clf.classes_) >= 2
        p_pos = (
            self.stage1_clf.predict_proba(X_q)[:, 1]
            if has_both
            else np.ones(len(X_q), dtype=np.float64)
        )
        mu_pos = self.stage2_reg.predict(X_q)
        hurdle_pred = p_pos * mu_pos

        # Stage 1 similarity against Stage 1 reference (curated or training)
        if curated_ref_X is not None and curated_ref_y is not None and curated_ref_meta is not None:
            X_r1 = _to_2d_float_array(curated_ref_X, self.feature_names_)
            y_r1 = (np.asarray(curated_ref_y, dtype=np.float64) > 0.0).astype(np.float64)
            m_r1 = curated_ref_meta.reset_index(drop=True)
            pos_r = np.asarray(curated_ref_y, dtype=np.float64) > 0.0
            X_r2 = X_r1[pos_r]
            y_r2 = np.asarray(curated_ref_y, dtype=np.float64)[pos_r]
            m_r2 = m_r1.loc[pos_r].reset_index(drop=True)
            W1 = extract_similarity(self.stage1_clf, X_q, X_r1, is_training_ref=False)
            W2 = extract_similarity(self.stage2_reg, X_q, X_r2, is_training_ref=False)
        else:
            assert self.X_train_stage1_ is not None and self.y_train_stage1_ is not None
            assert self.X_train_stage2_ is not None and self.y_train_stage2_ is not None
            assert self.meta_stage1_ is not None and self.meta_stage2_ is not None
            W1 = extract_similarity(self.stage1_clf, X_q, self.X_train_stage1_, is_training_ref=True)
            W2 = extract_similarity(self.stage2_reg, X_q, self.X_train_stage2_, is_training_ref=True)
            y_r1 = self.y_train_stage1_
            m_r1 = self.meta_stage1_
            y_r2 = self.y_train_stage2_
            m_r2 = self.meta_stage2_

        ess_s1 = np.asarray(compute_mccaffrey_ess(W1), dtype=np.float64)
        ess_s2 = np.asarray(compute_mccaffrey_ess(W2), dtype=np.float64)

        records: List[Dict[str, Any]] = []
        for q_i in range(len(X_q)):
            comps_s1, mass_s1 = format_top_comps(W1[q_i], m_r1, y_r1, top_k=top_k)
            comps_s2, mass_s2 = format_top_comps(W2[q_i], m_r2, y_r2, top_k=top_k)
            e1 = float(ess_s1[q_i])
            e2 = float(ess_s2[q_i])
            q_info: Dict[str, Any] = {}
            if query_metadata is not None and q_i < len(query_metadata):
                qm = query_metadata.iloc[q_i]
                q_info = {
                    "player_id": str(qm.get("player_id", "")),
                    "player_name": str(qm.get("player_display_name") or qm.get("player_name") or ""),
                    "position": str(qm.get("position", "")),
                    "team": str(qm.get("team", "")),
                    "opponent_team": str(qm.get("opponent_team", "")),
                    "game_id": str(qm.get("game_id", "")),
                }
            records.append(
                {
                    **q_info,
                    "target": self.target_name,
                    "hurdle_prediction": round(float(hurdle_pred[q_i]), 4),
                    "stage1_prob_positive": round(float(p_pos[q_i]), 4),
                    "stage2_conditional_mean": round(float(mu_pos[q_i]), 4),
                    "ess": round(e2, 4),
                    "ess_floor": self.ess_floor,
                    "fragile_low_ess": bool(min(e1, e2) < self.ess_floor),
                    "ess_by_stage": {
                        "stage1_positive_hurdle": round(e1, 4),
                        "stage2_conditional_magnitude": round(e2, 4),
                    },
                    "comp_top10_mass_by_stage": {
                        "stage1_positive_hurdle": mass_s1,
                        "stage2_conditional_magnitude": mass_s2,
                    },
                    "top_comps": comps_s2,
                    "top_comps_stage1": comps_s1,
                    "forest_version": self.fit_summary_.stage2_metadata["forest_version"],
                    "hyperparameters": self.fit_summary_.stage2_metadata["hyperparameters"],
                    "stage1_hyperparameters": self.fit_summary_.stage1_metadata["hyperparameters"],
                    "grid_boundary_flag": self.fit_summary_.grid_boundary_flag,
                }
            )
        return records


# ---------------------------------------------------------------------------
# Item G: Decroos (2020) VAEP k=10 Action Value & Scoring-Rule Governance
# ---------------------------------------------------------------------------

DECROOS_REFERENCE_BENCHMARK = {
    "vaep_151_xgboost_brier": 0.00966,
    "vaep_151_gam_brier": 0.00968,
    "class_prior_baseline_brier": 0.01128,
    "abs_brier_margin_over_prior": round(0.01128 - 0.00966, 6),
    "rel_brier_margin_pct": round((0.01128 - 0.00966) / 0.01128 * 100.0, 4),
}


def enforce_scoring_rule_by_aggregation(
    downstream_aggregation: str,
    selected_metric: str,
) -> Dict[str, Any]:
    """
    Decroos (2020, Ch. 5, Sec. 5.2.4) & Wiring Order V2 Item G Metric Governance:
      - Additive probability operations (summed/subtracted action deltas, player VAEP
        ratings, expected points sums) MUST be selected and evaluated on Brier score.
      - Multiplicative probability operations (play-by-play simulation chains, Markov
        trajectory likelihoods, multi-leg parlays) MUST be selected on Log-Loss.
      - AUROC is ranking-only and barred as sole probability-selection criterion.
    """
    op = downstream_aggregation.strip().lower()
    metric = selected_metric.strip().lower()

    additive_ops = {"sum", "subtract", "additive", "additive_delta", "vaep_player_rating", "expected_points_sum"}
    multiplicative_ops = {"multiply", "divide", "multiplicative", "chain", "simulation_trajectory", "parlay"}

    if metric in {"auroc", "roc_auc", "auc"}:
        raise ScoringRuleMismatchError(
            f"Metric '{selected_metric}' is a calibration-blind ranking score and cannot govern "
            f"probability selection for '{downstream_aggregation}' (Decroos Ch. 5, Sec. 5.2.4)."
        )
    if op in additive_ops:
        if metric not in {"brier", "brier_score"}:
            raise ScoringRuleMismatchError(
                f"Downstream operation '{downstream_aggregation}' sums/subtracts probabilities and "
                f"requires 'brier_score', got '{selected_metric}'."
            )
        required = "brier_score"
    elif op in multiplicative_ops:
        if metric not in {"log_loss", "logloss", "ignorance"}:
            raise ScoringRuleMismatchError(
                f"Downstream operation '{downstream_aggregation}' multiplies/chains probabilities and "
                f"requires 'log_loss', got '{selected_metric}'."
            )
        required = "log_loss"
    else:
        raise ValueError(f"Unrecognized downstream_aggregation '{downstream_aggregation}'.")

    return {
        "downstream_aggregation": downstream_aggregation,
        "required_scoring_rule": required,
        "selected_metric": metric,
        "governance_pass": True,
    }


def compute_calibration_curve_and_brier_decomposition(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    n_bins: int = 10,
    thin_margin_rel_threshold_pct: float = 20.0,
) -> Dict[str, Any]:
    """
    Computes 10-bin reliability calibration curve, ECE, calibration slope/intercept,
    Murphy (1973) Brier reliability-resolution-uncertainty decomposition, and
    Decroos class-prior baseline margin check.
    """
    y_t = np.asarray(y_true, dtype=np.float64)
    p = np.clip(np.asarray(y_prob, dtype=np.float64), 1e-6, 1.0 - 1e-6)
    n_total = len(y_t)
    base_rate = float(np.mean(y_t))

    model_brier = float(np.mean((y_t - p) ** 2))
    prior_brier = float(base_rate * (1.0 - base_rate))
    model_logloss = float(log_loss(y_t, p, labels=[0, 1]))
    prior_logloss = float(log_loss(y_t, np.full_like(p, np.clip(base_rate, 1e-6, 1.0 - 1e-6)), labels=[0, 1]))

    # Quantile/equal-mass bins for skewed rare-event probabilities
    quantiles = np.linspace(0.0, 1.0, n_bins + 1)
    edges = np.unique(np.quantile(p, quantiles))
    if len(edges) < 3:
        edges = np.linspace(0.0, 1.0, n_bins + 1)
    bin_ids = np.digitize(p, edges[1:-1], right=True)

    bins_report: List[Dict[str, Any]] = []
    ece = 0.0
    reliability = 0.0
    resolution = 0.0
    for b in range(len(edges) - 1):
        mask = bin_ids == b
        cnt = int(np.sum(mask))
        if cnt == 0:
            continue
        p_bar = float(np.mean(p[mask]))
        o_bar = float(np.mean(y_t[mask]))
        w_b = cnt / float(n_total)
        ece += w_b * abs(p_bar - o_bar)
        reliability += w_b * ((p_bar - o_bar) ** 2)
        resolution += w_b * ((o_bar - base_rate) ** 2)
        bins_report.append(
            {
                "bin_index": int(b),
                "count": cnt,
                "pred_prob_mean": round(p_bar, 6),
                "observed_rate": round(o_bar, 6),
                "abs_calibration_gap": round(abs(p_bar - o_bar), 6),
            }
        )

    # Logistic calibration slope & intercept: logit(y) ~ a + b * logit(p)
    logits = np.log(p / (1.0 - p))
    if len(np.unique(y_t)) >= 2 and np.std(logits) > 1e-8:
        lr_cal = LogisticRegression(C=1e4, solver="lbfgs", max_iter=500).fit(
            logits.reshape(-1, 1), y_t.astype(int)
        )
        cal_slope = float(lr_cal.coef_[0, 0])
        cal_intercept = float(lr_cal.intercept_[0])
    else:
        cal_slope = 1.0
        cal_intercept = 0.0

    abs_margin = prior_brier - model_brier
    rel_margin_pct = (abs_margin / prior_brier * 100.0) if prior_brier > 1e-12 else 0.0

    return {
        "n_samples": int(n_total),
        "base_event_rate": round(base_rate, 6),
        "model_brier": round(model_brier, 6),
        "class_prior_brier": round(prior_brier, 6),
        "brier_abs_margin_over_prior": round(abs_margin, 6),
        "brier_rel_margin_over_prior_pct": round(rel_margin_pct, 4),
        "beats_class_prior_brier": bool(model_brier < prior_brier),
        "thin_margin_warning_flag": bool(rel_margin_pct < thin_margin_rel_threshold_pct),
        "decroos_reference_comparison": DECROOS_REFERENCE_BENCHMARK,
        "model_log_loss": round(model_logloss, 6),
        "class_prior_log_loss": round(prior_logloss, 6),
        "ece": round(ece, 6),
        "calibration_slope": round(cal_slope, 4),
        "calibration_intercept": round(cal_intercept, 4),
        "brier_decomposition": {
            "reliability": round(reliability, 6),
            "resolution": round(resolution, 6),
            "uncertainty": round(prior_brier, 6),
        },
        "calibration_curve_bins": bins_report,
    }


def evaluate_decroos_vaep_on_2026_pbp(
    pbp_path: Optional[Path] = None,
    snaps_path: Optional[Path] = None,
    lookahead_k: int = 10,
    min_snaps_exposure: int = 120,
    seed: int = 20261129,
) -> Dict[str, Any]:
    """
    Fits Decroos (2020) k=10-play lookahead VAEP on real 2026 Week 1-11 NFL play-by-play:
        V(a_i, x) = Delta P_scores(a_i, x) - Delta P_concedes(a_i, x)

    Separates:
      - `fused` value (SPADL outcome-credited post-play state S_i^fused)
      - `atomic` value (Atomic-SPADL pre-outcome decision state S_i^atomic on pass plays,
        separating throw intent/location quality from receiver catch/drop/YAC execution)
    Normalizes per 60-snap exposure using real 2026 snap counts and emits calibrated
    out-of-sample reliability curves + Brier thin-margin audit.
    """
    enforce_scoring_rule_by_aggregation("vaep_player_rating", "brier_score")
    enforce_scoring_rule_by_aggregation("simulation_trajectory", "log_loss")

    resolved_pbp = pbp_path or (LIVE_W11_DIR / "play_by_play_2026.parquet")
    resolved_snaps = snaps_path or (LIVE_W11_DIR / "snap_counts_2026.parquet")

    cols = [
        "game_id", "week", "season_type", "game_half", "play_id",
        "posteam", "defteam", "play_type", "yardline_100", "down", "ydstogo",
        "game_seconds_remaining", "score_differential", "yards_gained",
        "air_yards", "yards_after_catch", "complete_pass", "interception",
        "fumble_lost", "sack", "sp", "touchdown", "field_goal_result",
        "passer_player_id", "passer_player_name",
        "receiver_player_id", "receiver_player_name",
        "rusher_player_id", "rusher_player_name",
    ]
    raw = pd.read_parquet(resolved_pbp, columns=cols)
    pbp = raw[
        (raw["season_type"] == "REG")
        & (raw["play_type"].isin(["pass", "run", "field_goal", "punt"]))
        & raw["posteam"].notna()
        & raw["yardline_100"].notna()
    ].copy()
    pbp = pbp.sort_values(["game_id", "game_half", "play_id"]).reset_index(drop=True)

    # Identify scoring team on scoring plays
    is_off_td = (pbp["touchdown"].fillna(0) == 1) & (pbp["interception"].fillna(0) == 0) & (pbp["fumble_lost"].fillna(0) == 0)
    is_fg_good = pbp["field_goal_result"].fillna("") == "made"
    is_def_td = (pbp["touchdown"].fillna(0) == 1) & ((pbp["interception"].fillna(0) == 1) | (pbp["fumble_lost"].fillna(0) == 1))
    scoring_team = np.where(
        is_off_td | is_fg_good,
        pbp["posteam"].astype(str),
        np.where(is_def_td, pbp["defteam"].astype(str), ""),
    )
    pbp["scoring_team"] = scoring_team

    # Build k=10-play lookahead labels within each (game_id, game_half)
    n_plays = len(pbp)
    y_scores = np.zeros(n_plays, dtype=np.int64)
    y_concedes = np.zeros(n_plays, dtype=np.int64)

    pos_arr = pbp["posteam"].astype(str).to_numpy()
    def_arr = pbp["defteam"].astype(str).to_numpy()
    sc_arr = pbp["scoring_team"].to_numpy()
    gh_key = (pbp["game_id"].astype(str) + "_" + pbp["game_half"].astype(str)).to_numpy()

    # Group boundaries for fast vectorized lookahead
    _, start_idxs, counts = np.unique(gh_key, return_index=True, return_counts=True)
    order_starts = np.argsort(start_idxs)
    for idx_g in order_starts:
        s_i = int(start_idxs[idx_g])
        e_i = s_i + int(counts[idx_g])
        sub_sc = sc_arr[s_i:e_i]
        sub_pos = pos_arr[s_i:e_i]
        sub_def = def_arr[s_i:e_i]
        m_len = e_i - s_i
        for loc in range(m_len):
            # Lookahead window F_i^k includes current action outcome + next k-1 actions (k actions total)
            win_sc = sub_sc[loc : min(m_len, loc + lookahead_k)]
            if np.any(win_sc == sub_pos[loc]):
                y_scores[s_i + loc] = 1
            if np.any(win_sc == sub_def[loc]):
                y_concedes[s_i + loc] = 1

    pbp["y_scores_k10"] = y_scores
    pbp["y_concedes_k10"] = y_concedes

    # Construct 3-action window state features (S_{i-1} pre-play, S_i^fused post-play, S_i^atomic pre-catch)
    yl_pre = pbp["yardline_100"].fillna(50.0).to_numpy(dtype=np.float64)
    down_pre = pbp["down"].fillna(1.0).to_numpy(dtype=np.float64)
    ydstogo_pre = pbp["ydstogo"].fillna(10.0).to_numpy(dtype=np.float64)
    sec_pre = pbp["game_seconds_remaining"].fillna(1800.0).to_numpy(dtype=np.float64)
    sdiff_pre = pbp["score_differential"].fillna(0.0).to_numpy(dtype=np.float64)
    yg = pbp["yards_gained"].fillna(0.0).to_numpy(dtype=np.float64)

    same_prev1 = np.zeros(n_plays, dtype=bool)
    same_prev1[1:] = (gh_key[1:] == gh_key[:-1]) & (pos_arr[1:] == pos_arr[:-1])
    same_prev2 = np.zeros(n_plays, dtype=bool)
    same_prev2[2:] = same_prev1[2:] & same_prev1[1:-1]

    prev1_yg = np.where(same_prev1, np.roll(yg, 1), 0.0)
    prev2_yg = np.where(same_prev2, np.roll(yg, 2), 0.0)
    tempo_delta = np.where(same_prev1, np.clip(np.roll(sec_pre, 1) - sec_pre, 0.0, 60.0), 40.0)
    prev1_success = np.where(same_prev1, (np.roll(yg, 1) >= 4.0).astype(np.float64), 0.5)

    # Pre-action state feature matrix X_pre (representing S_{i-1})
    X_pre = np.column_stack(
        [
            yl_pre,
            down_pre,
            ydstogo_pre,
            sec_pre,
            sdiff_pre,
            prev1_yg,
            prev2_yg,
            tempo_delta,
            prev1_success,
            (yl_pre <= 20.0).astype(np.float64),
        ]
    )

    # Post-action FUSED state S_i^fused (from realized outcome of action a_i)
    turnover = (pbp["interception"].fillna(0).to_numpy() == 1) | (pbp["fumble_lost"].fillna(0).to_numpy() == 1)
    made_first = yg >= ydstogo_pre
    yl_post_raw = np.clip(yl_pre - yg, 1.0, 99.0)
    down_post_fused = np.where(made_first, 1.0, np.minimum(4.0, down_pre + 1.0))
    ydstogo_post_fused = np.where(made_first, np.minimum(10.0, yl_post_raw), np.maximum(1.0, ydstogo_pre - yg))
    # If turnover or 4th-down fail, possession flips -> mirror field position for original team's scoring outlook
    poss_lost = turnover | ((down_pre >= 4.0) & (~made_first) & (~is_fg_good.to_numpy()))
    yl_post_fused = np.where(is_off_td.to_numpy() | is_fg_good.to_numpy(), 1.0, np.where(poss_lost, 99.0, yl_post_raw))
    down_post_fused = np.where(poss_lost, 4.0, down_post_fused)
    success_fused = ((yg >= 0.5 * ydstogo_pre) & (~poss_lost)).astype(np.float64)

    X_post_fused = np.column_stack(
        [
            yl_post_fused,
            down_post_fused,
            ydstogo_post_fused,
            np.maximum(0.0, sec_pre - 28.0),
            sdiff_pre,
            yg,
            prev1_yg,
            np.full(n_plays, 28.0),
            success_fused,
            (yl_post_fused <= 20.0).astype(np.float64),
        ]
    )

    # Post-action ATOMIC state S_i^atomic (for passes: expected state at throw release before receiver catch/YAC)
    is_pass_play = (pbp["play_type"] == "pass") & pbp["passer_player_id"].notna() & (pbp["sack"].fillna(0) == 0)
    air_y = np.clip(pbp["air_yards"].fillna(6.5).to_numpy(dtype=np.float64), -5.0, 55.0)
    Weeks = pbp["week"].to_numpy(dtype=int)
    train_mask = Weeks <= 8
    cal_mask = Weeks == 9
    oos_mask = Weeks >= 10

    # Fit completion probability model on Weeks 1..8 passes for Atomic-SPADL throw valuation
    pass_tr = is_pass_play.to_numpy() & train_mask
    X_comp_feat = np.column_stack([air_y, down_pre, ydstogo_pre, yl_pre])
    comp_y = pbp["complete_pass"].fillna(0).to_numpy(dtype=int)
    comp_clf = LogisticRegression(C=1.0, solver="lbfgs", max_iter=400).fit(
        X_comp_feat[pass_tr], comp_y[pass_tr]
    )
    p_comp_hat = comp_clf.predict_proba(X_comp_feat)[:, 1]

    # Expected post-throw state if caught at air_yards (zero receiver YACoe) vs incomplete
    yl_if_caught = np.clip(yl_pre - np.maximum(0.0, air_y), 1.0, 99.0)
    first_if_caught = air_y >= ydstogo_pre
    down_if_caught = np.where(first_if_caught, 1.0, np.minimum(4.0, down_pre + 1.0))
    ydstogo_if_caught = np.where(
        first_if_caught, np.minimum(10.0, yl_if_caught), np.maximum(1.0, ydstogo_pre - air_y)
    )
    X_if_caught = np.column_stack(
        [
            yl_if_caught,
            down_if_caught,
            ydstogo_if_caught,
            np.maximum(0.0, sec_pre - 28.0),
            sdiff_pre,
            np.maximum(0.0, air_y),
            prev1_yg,
            np.full(n_plays, 28.0),
            first_if_caught.astype(np.float64),
            (yl_if_caught <= 20.0).astype(np.float64),
        ]
    )
    down_if_inc = np.minimum(4.0, down_pre + 1.0)
    yl_if_inc = np.where(down_pre >= 4.0, 99.0, yl_pre)
    X_if_inc = np.column_stack(
        [
            yl_if_inc,
            down_if_inc,
            ydstogo_pre,
            np.maximum(0.0, sec_pre - 6.0),
            sdiff_pre,
            np.zeros(n_plays),
            prev1_yg,
            np.full(n_plays, 6.0),
            np.zeros(n_plays),
            (yl_if_inc <= 20.0).astype(np.float64),
        ]
    )

    # Walk-forward VAEP state classifiers (Weeks 1..8 train -> Week 9 isotonic recalibration -> Weeks 10..11 OOS)
    clf_scores = HistGradientBoostingClassifier(
        max_iter=120, max_depth=4, learning_rate=0.05, min_samples_leaf=40, random_state=seed
    ).fit(X_pre[train_mask], y_scores[train_mask])
    clf_concedes = HistGradientBoostingClassifier(
        max_iter=120, max_depth=4, learning_rate=0.05, min_samples_leaf=40, random_state=seed + 1
    ).fit(X_pre[train_mask], y_concedes[train_mask])

    iso_scores = IsotonicRegression(y_min=1e-4, y_max=1.0 - 1e-4, out_of_bounds="clip").fit(
        clf_scores.predict_proba(X_pre[cal_mask])[:, 1], y_scores[cal_mask]
    )
    iso_concedes = IsotonicRegression(y_min=1e-4, y_max=1.0 - 1e-4, out_of_bounds="clip").fit(
        clf_concedes.predict_proba(X_pre[cal_mask])[:, 1], y_concedes[cal_mask]
    )

    def _p_scores(X_mat: np.ndarray) -> np.ndarray:
        return np.asarray(iso_scores.predict(clf_scores.predict_proba(X_mat)[:, 1]), dtype=np.float64)

    def _p_concedes(X_mat: np.ndarray) -> np.ndarray:
        return np.asarray(iso_concedes.predict(clf_concedes.predict_proba(X_mat)[:, 1]), dtype=np.float64)

    p_sc_pre = _p_scores(X_pre)
    p_co_pre = _p_concedes(X_pre)

    # Exact terminal override for immediate scoring plays on post-state
    p_sc_post_fused = np.where(
        is_off_td.to_numpy() | is_fg_good.to_numpy(),
        1.0,
        np.where(is_def_td.to_numpy(), 0.0, _p_scores(X_post_fused)),
    )
    p_co_post_fused = np.where(
        is_def_td.to_numpy(),
        1.0,
        np.where(is_off_td.to_numpy() | is_fg_good.to_numpy(), 0.0, _p_concedes(X_post_fused)),
    )

    delta_sc_fused = p_sc_post_fused - p_sc_pre
    delta_co_fused = p_co_post_fused - p_co_pre
    vaep_fused = delta_sc_fused - delta_co_fused

    p_sc_atomic_pass = p_comp_hat * _p_scores(X_if_caught) + (1.0 - p_comp_hat) * _p_scores(X_if_inc)
    p_co_atomic_pass = p_comp_hat * _p_concedes(X_if_caught) + (1.0 - p_comp_hat) * _p_concedes(X_if_inc)
    vaep_atomic = np.where(
        is_pass_play.to_numpy(),
        (p_sc_atomic_pass - p_sc_pre) - (p_co_atomic_pass - p_co_pre),
        vaep_fused,
    )
    vaep_receiver_execution = np.where(is_pass_play.to_numpy(), vaep_fused - vaep_atomic, 0.0)

    pbp["vaep_fused"] = vaep_fused
    pbp["vaep_atomic_decision"] = vaep_atomic
    pbp["vaep_receiver_execution"] = vaep_receiver_execution

    # OOS Calibration curves on Weeks 10-11
    cal_scores_oos = compute_calibration_curve_and_brier_decomposition(
        y_scores[oos_mask], p_sc_pre[oos_mask], n_bins=10
    )
    cal_concedes_oos = compute_calibration_curve_and_brier_decomposition(
        y_concedes[oos_mask], p_co_pre[oos_mask], n_bins=10
    )

    # Aggregate per 60-snap exposure across 2026 Weeks 1-11
    snaps_df = pd.read_parquet(resolved_snaps)
    snaps_reg = snaps_df[snaps_df["game_type"] == "REG"] if "game_type" in snaps_df.columns else snaps_df
    snaps_by_name = (
        snaps_reg.groupby(["player", "team"], as_index=False)["offense_snaps"].sum()
        if "offense_snaps" in snaps_reg.columns
        else pd.DataFrame(columns=["player", "team", "offense_snaps"])
    )

    # Build player VAEP table (passers, rushers, receivers)
    pass_grp = (
        pbp.dropna(subset=["passer_player_id"])
        .groupby(["passer_player_id", "passer_player_name", "posteam"], as_index=False)
        .agg(
            pass_actions=("vaep_fused", "count"),
            fused_vaep_pass=("vaep_fused", "sum"),
            atomic_decision_vaep_pass=("vaep_atomic_decision", "sum"),
        )
        .rename(columns={"passer_player_id": "player_id", "passer_player_name": "player_name", "posteam": "team"})
    )
    rush_grp = (
        pbp.dropna(subset=["rusher_player_id"])
        .groupby(["rusher_player_id", "rusher_player_name", "posteam"], as_index=False)
        .agg(
            rush_actions=("vaep_fused", "count"),
            fused_vaep_rush=("vaep_fused", "sum"),
            atomic_vaep_rush=("vaep_atomic_decision", "sum"),
        )
        .rename(columns={"rusher_player_id": "player_id", "rusher_player_name": "player_name", "posteam": "team"})
    )
    rec_grp = (
        pbp.dropna(subset=["receiver_player_id"])
        .groupby(["receiver_player_id", "receiver_player_name", "posteam"], as_index=False)
        .agg(
            rec_actions=("vaep_fused", "count"),
            fused_vaep_rec=("vaep_fused", "sum"),
            atomic_execution_vaep_rec=("vaep_receiver_execution", "sum"),
        )
        .rename(columns={"receiver_player_id": "player_id", "receiver_player_name": "player_name", "posteam": "team"})
    )

    player_vaep = (
        pass_grp.merge(rush_grp, on=["player_id", "player_name", "team"], how="outer")
        .merge(rec_grp, on=["player_id", "player_name", "team"], how="outer")
        .fillna(0.0)
    )
    player_vaep["total_actions"] = (
        player_vaep["pass_actions"] + player_vaep["rush_actions"] + player_vaep["rec_actions"]
    ).astype(int)
    player_vaep["fused_vaep_sum"] = (
        player_vaep["fused_vaep_pass"] + player_vaep["fused_vaep_rush"] + player_vaep["fused_vaep_rec"]
    )
    player_vaep["atomic_vaep_sum"] = (
        player_vaep["atomic_decision_vaep_pass"]
        + player_vaep["atomic_vaep_rush"]
        + player_vaep["atomic_execution_vaep_rec"]
    )

    # Estimate snaps via join on stats_player_week_2026 display name -> snap_counts_2026
    spw_path = LIVE_W11_DIR / "stats_player_week_2026.parquet"
    if spw_path.exists() and len(snaps_by_name) > 0:
        spw_names = (
            pd.read_parquet(spw_path, columns=["player_id", "player_display_name", "position", "team"])
            .drop_duplicates(["player_id", "team"])
        )
        player_vaep = player_vaep.merge(spw_names, on=["player_id", "team"], how="left")
        player_vaep = player_vaep.merge(
            snaps_by_name.rename(columns={"player": "player_display_name"}),
            on=["player_display_name", "team"],
            how="left",
        )
    else:
        player_vaep["offense_snaps"] = np.nan
        player_vaep["position"] = ""

    # Fallback exposure floor if snap join misses abbreviated name
    player_vaep["snaps_exposure"] = np.maximum(
        player_vaep["offense_snaps"].fillna(0.0).to_numpy(dtype=np.float64),
        player_vaep["total_actions"].to_numpy(dtype=np.float64) * 2.1,
    )
    qualified = player_vaep[
        (player_vaep["snaps_exposure"] >= min_snaps_exposure) & (player_vaep["total_actions"] >= 25)
    ].copy()
    qualified["fused_vaep_per_60_snaps"] = 60.0 * qualified["fused_vaep_sum"] / qualified["snaps_exposure"]
    qualified["atomic_vaep_per_60_snaps"] = 60.0 * qualified["atomic_vaep_sum"] / qualified["snaps_exposure"]
    qualified["fused_minus_atomic_per_60"] = (
        qualified["fused_vaep_per_60_snaps"] - qualified["atomic_vaep_per_60_snaps"]
    )
    qualified = qualified.sort_values("fused_vaep_per_60_snaps", ascending=False).reset_index(drop=True)

    top_players = [
        {
            "player_id": str(r["player_id"]),
            "player_name": str(r.get("player_display_name") or r["player_name"]),
            "position": str(r.get("position") or ""),
            "team": str(r["team"]),
            "total_actions": int(r["total_actions"]),
            "snaps_exposure": round(float(r["snaps_exposure"]), 1),
            "fused_vaep_sum": round(float(r["fused_vaep_sum"]), 4),
            "atomic_vaep_sum": round(float(r["atomic_vaep_sum"]), 4),
            "fused_vaep_per_60_snaps": round(float(r["fused_vaep_per_60_snaps"]), 4),
            "atomic_vaep_per_60_snaps": round(float(r["atomic_vaep_per_60_snaps"]), 4),
            "fused_minus_atomic_per_60": round(float(r["fused_minus_atomic_per_60"]), 4),
        }
        for _, r in qualified.head(25).iterrows()
    ]

    return {
        "lookahead_k_plays": int(lookahead_k),
        "n_scrimmage_plays_2026_w1_w11": int(n_plays),
        "train_weeks": [1, 2, 3, 4, 5, 6, 7, 8],
        "calibration_week": [9],
        "oos_evaluation_weeks": [10, 11],
        "score_diff_feature_note": "correlation_until_proven_causal (Decroos Ch. 5 Sec. 5.3.7)",
        "scoring_rule_governance": {
            "summed_player_deltas_rule": enforce_scoring_rule_by_aggregation("vaep_player_rating", "brier_score"),
            "multiplied_play_chains_rule": enforce_scoring_rule_by_aggregation("simulation_trajectory", "log_loss"),
        },
        "p_scores_k10_calibration_report": cal_scores_oos,
        "p_concedes_k10_calibration_report": cal_concedes_oos,
        "qualified_players_rated_count": int(len(qualified)),
        "top_25_vaep_per_60_snaps": top_players,
    }


# ---------------------------------------------------------------------------
# Full Real-Data Fit on 2026 W1-W11 Player Weekly Stats -> Week 12 Projections
# ---------------------------------------------------------------------------


def build_2026_player_lag_dataset(
    spw_df: pd.DataFrame,
    games_df: Optional[pd.DataFrame] = None,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Constructs walk-forward strictly-prior-to-week-w features for 2026 Weeks 2..11
    training/validation and Week 12 upcoming active projections.
    """
    reg = spw_df[
        (spw_df["season_type"] == "REG") & spw_df["position"].isin(["QB", "RB", "WR", "TE"])
    ].copy()
    reg = reg.sort_values(["player_id", "week"]).reset_index(drop=True)

    # Compute NFL passer rating & YPA for QB ingestion QA audit
    att = reg["attempts"].fillna(0.0).to_numpy(dtype=np.float64)
    comp = reg["completions"].fillna(0.0).to_numpy(dtype=np.float64)
    pyds = reg["passing_yards"].fillna(0.0).to_numpy(dtype=np.float64)
    ptds = reg["passing_tds"].fillna(0.0).to_numpy(dtype=np.float64)
    pints = reg["passing_interceptions"].fillna(0.0).to_numpy(dtype=np.float64)

    with np.errstate(divide="ignore", invalid="ignore"):
        a_term = np.clip((np.where(att > 0, comp / att, 0.0) - 0.3) * 5.0, 0.0, 2.375)
        b_term = np.clip((np.where(att > 0, pyds / att, 0.0) - 3.0) * 0.25, 0.0, 2.375)
        c_term = np.clip(np.where(att > 0, ptds / att, 0.0) * 20.0, 0.0, 2.375)
        d_term = np.clip(2.375 - np.where(att > 0, pints / att, 0.0) * 25.0, 0.0, 2.375)
        pr_nfl = np.where(att > 0, ((a_term + b_term + c_term + d_term) / 6.0) * 100.0, np.nan)
        ypa_nfl = np.where(att > 0, pyds / att, np.nan)

    reg["passer_rating"] = pr_nfl
    reg["ypa"] = np.clip(ypa_nfl, -2.0, 18.0)  # Single-play trick passes capped before lag aggregation

    # Expanding prior-week averages (strictly weeks 1..w-1)
    stat_cols = [
        "attempts", "completions", "passing_yards", "passing_tds",
        "carries", "rushing_yards", "rushing_tds",
        "targets", "receptions", "receiving_yards", "receiving_tds",
        "target_share", "wopr", "fantasy_points_ppr",
    ]
    for c in stat_cols:
        reg[c] = reg[c].fillna(0.0).astype(np.float64)

    grp = reg.groupby("player_id", sort=False)
    reg["prior_games_played"] = grp.cumcount().astype(np.float64)
    for c in stat_cols:
        csum = grp[c].cumsum() - reg[c]
        reg[f"lag_mean_{c}"] = np.where(reg["prior_games_played"] > 0, csum / reg["prior_games_played"], 0.0)

    train_rows = reg[reg["prior_games_played"] >= 1].copy()

    # Build Week 12 projection rows for players active in Weeks 9..11
    latest = reg.groupby("player_id", as_index=False).last()
    active_w12 = latest[latest["week"] >= 8].copy()
    for c in stat_cols:
        tot_c = reg.groupby("player_id")[c].sum().reindex(active_w12["player_id"]).to_numpy(dtype=np.float64)
        gp_c = reg.groupby("player_id")["week"].count().reindex(active_w12["player_id"]).to_numpy(dtype=np.float64)
        active_w12[f"lag_mean_{c}"] = tot_c / np.maximum(1.0, gp_c)
        active_w12["prior_games_played"] = gp_c

    if games_df is not None and "week" in games_df.columns:
        w12_g = games_df[(games_df["season"] == 2026) & (games_df["week"] == 12)]
        opp_map: Dict[str, Tuple[str, str]] = {}
        for _, gr in w12_g.iterrows():
            aw = str(gr["away_team"])
            hm = str(gr["home_team"])
            gid = str(gr["game_id"])
            opp_map[aw] = (hm, gid)
            opp_map[hm] = (aw, gid)
        active_w12 = active_w12[active_w12["team"].isin(opp_map.keys())].copy()
        active_w12["opponent_team"] = [opp_map[str(t)][0] for t in active_w12["team"]]
        active_w12["game_id"] = [opp_map[str(t)][1] for t in active_w12["team"]]
        active_w12["week"] = 12

    return train_rows.reset_index(drop=True), active_w12.reset_index(drop=True)


def run_wiring_order_v2_treecomp_and_vaep_pipeline(
    write_artifact: bool = True,
    out_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Executes full Wiring Order V2 Items B, AC, and G on real 2026 Week 1-11 nflverse
    data and writes `data/calibration/wiring_order_v2_treecomp_vaep_and_props_2026_11_29.json`.
    """
    spw_path = LIVE_W11_DIR / "stats_player_week_2026.parquet"
    games_path = LIVE_W11_DIR / "games.parquet"
    spw_2026 = pd.read_parquet(spw_path)
    games_all = pd.read_parquet(games_path) if games_path.exists() else None

    # 1. Ingestion QA Gate verification (real 2026 QB seasons + synthetic War Room Table 1 outliers check)
    qb_agg = (
        spw_2026[(spw_2026["season_type"] == "REG") & (spw_2026["position"] == "QB")]
        .groupby(["player_id", "player_display_name", "team"], as_index=False)
        .agg(
            final_games=("week", "nunique"),
            attempts_window=("attempts", "sum"),
            completions=("completions", "sum"),
            passing_yards=("passing_yards", "sum"),
            passing_tds=("passing_tds", "sum"),
            passing_interceptions=("passing_interceptions", "sum"),
        )
    )
    qb_agg["ypa"] = np.where(qb_agg["attempts_window"] > 0, qb_agg["passing_yards"] / qb_agg["attempts_window"], 0.0)
    # Approximate NFL passer rating on season totals
    att_s = np.maximum(1.0, qb_agg["attempts_window"].to_numpy(dtype=np.float64))
    a_s = np.clip((qb_agg["completions"] / att_s - 0.3) * 5.0, 0.0, 2.375)
    b_s = np.clip((qb_agg["passing_yards"] / att_s - 3.0) * 0.25, 0.0, 2.375)
    c_s = np.clip((qb_agg["passing_tds"] / att_s) * 20.0, 0.0, 2.375)
    d_s = np.clip(2.375 - (qb_agg["passing_interceptions"] / att_s) * 25.0, 0.0, 2.375)
    qb_agg["passer_rating"] = ((a_s + b_s + c_s + d_s) / 6.0) * 100.0

    clean_qbs, real_qa_rejects = audit_player_ingestion_qa(
        qb_agg, min_games_floor=2, min_attempts_floor=15, strict=False
    )

    # 2. Empirical shrinkage c_hat + continuing vs one-and-done selection audit (W1-W6 -> W7-W11)
    w_early = (
        spw_2026[(spw_2026["season_type"] == "REG") & (spw_2026["week"] <= 6) & (spw_2026["position"].isin(["QB", "RB", "WR", "TE"]))]
        .groupby("player_id", as_index=False)
        .agg(
            snaps_or_touches=("fantasy_points_ppr", "count"),
            fpts_sum=("fantasy_points_ppr", "sum"),
            attempts=("attempts", "sum"),
            targets=("targets", "sum"),
            carries=("carries", "sum"),
        )
    )
    w_early["exposure_opp"] = w_early["attempts"] + w_early["targets"] + w_early["carries"]
    w_early = w_early[w_early["exposure_opp"] >= 5].copy()
    w_early["rate_metric"] = w_early["fpts_sum"] / np.maximum(1.0, w_early["snaps_or_touches"])

    w_late = (
        spw_2026[(spw_2026["season_type"] == "REG") & (spw_2026["week"] >= 7) & (spw_2026["position"].isin(["QB", "RB", "WR", "TE"]))]
        .groupby("player_id", as_index=False)
        .agg(
            snaps_or_touches=("fantasy_points_ppr", "count"),
            fpts_sum=("fantasy_points_ppr", "sum"),
            attempts=("attempts", "sum"),
            targets=("targets", "sum"),
            carries=("carries", "sum"),
        )
    )
    w_late["exposure_opp"] = w_late["attempts"] + w_late["targets"] + w_late["carries"]
    w_late = w_late[w_late["exposure_opp"] >= 5].copy()
    w_late["rate_metric"] = w_late["fpts_sum"] / np.maximum(1.0, w_late["snaps_or_touches"])

    shrinkage_report = estimate_playing_time_shrinkage_c_with_selection_audit(
        w_early, w_late, player_col="player_id", exposure_col="exposure_opp", rate_col="rate_metric"
    )

    # 3. Fit Two-Stage Hurdle Forests on 2026 W1-W11 & project Week 12 props/DFS with treecomp
    train_df, w12_df = build_2026_player_lag_dataset(spw_2026, games_all)

    markets_spec = [
        (
            "QB_passing_yards",
            "QB",
            "passing_yards",
            ["prior_games_played", "lag_mean_attempts", "lag_mean_completions", "lag_mean_passing_yards", "lag_mean_passing_tds", "lag_mean_carries"],
        ),
        (
            "RB_rushing_yards",
            "RB",
            "rushing_yards",
            ["prior_games_played", "lag_mean_carries", "lag_mean_rushing_yards", "lag_mean_rushing_tds", "lag_mean_targets", "lag_mean_receptions"],
        ),
        (
            "WR_receiving_yards",
            "WR",
            "receiving_yards",
            ["prior_games_played", "lag_mean_targets", "lag_mean_receptions", "lag_mean_receiving_yards", "lag_mean_target_share", "lag_mean_wopr"],
        ),
        (
            "ALL_SKILL_dk_ppr_fpts",
            None,
            "fantasy_points_ppr",
            ["prior_games_played", "lag_mean_attempts", "lag_mean_carries", "lag_mean_targets", "lag_mean_receptions", "lag_mean_fantasy_points_ppr"],
        ),
    ]

    hurdle_market_reports: Dict[str, Any] = {}
    for mkt_key, pos_filter, target_col, feat_cols in markets_spec:
        sub_all = train_df[train_df["position"] == pos_filter].copy() if pos_filter else train_df.copy()
        sub_tr = sub_all[sub_all["week"] <= 10].reset_index(drop=True)
        sub_va = sub_all[sub_all["week"] == 11].reset_index(drop=True)

        hf = TwoStageHurdleForest(target_name=target_col, n_estimators=100, ess_floor=25.0, seed=20261129)
        hf.fit(
            sub_tr[feat_cols],
            sub_tr[target_col],
            metadata_df=sub_tr,
            X_val=sub_va[feat_cols] if len(sub_va) > 0 else None,
            y_val=sub_va[target_col] if len(sub_va) > 0 else None,
        )

        # Verify exact prediction recovery on Week 11 when ref_data == train_data
        if len(sub_va) > 0 and hf.stage2_reg is not None and hf.X_train_stage2_ is not None and hf.y_train_stage2_ is not None:
            W_exact = extract_similarity(
                hf.stage2_reg, sub_va[feat_cols], hf.X_train_stage2_, is_training_ref=True
            )
            recovered = W_exact @ hf.y_train_stage2_
            direct = hf.stage2_reg.predict(sub_va[feat_cols].to_numpy(dtype=np.float64))
            max_recovery_err = float(np.max(np.abs(recovered - direct)))
        else:
            max_recovery_err = 0.0

        # Refit on full Weeks 1..11 for Week 12 live projections, using curated starter reference pool
        hf_full = TwoStageHurdleForest(target_name=target_col, n_estimators=100, ess_floor=25.0, seed=20261129)
        hf_full.fit(
            sub_all[feat_cols],
            sub_all[target_col],
            metadata_df=sub_all,
            X_val=sub_va[feat_cols] if len(sub_va) > 0 else None,
            y_val=sub_va[target_col] if len(sub_va) > 0 else None,
        )
        # Curated reference pool: established starter performances (prior_games_played >= 3)
        curated_ref = sub_all[sub_all["prior_games_played"] >= 3].reset_index(drop=True)
        if len(curated_ref) < 25:
            curated_ref = sub_all

        w12_sub = (w12_df[w12_df["position"] == pos_filter] if pos_filter else w12_df).copy()
        w12_sub = w12_sub.sort_values(f"lag_mean_{target_col}", ascending=False).head(20).reset_index(drop=True)
        w12_preds = hf_full.predict_with_comps(
            w12_sub[feat_cols],
            query_metadata=w12_sub,
            curated_ref_X=curated_ref[feat_cols],
            curated_ref_y=curated_ref[target_col].to_numpy(dtype=np.float64),
            curated_ref_meta=curated_ref,
            top_k=10,
        )

        assert hf.fit_summary_ is not None
        hurdle_market_reports[mkt_key] = {
            "fit_summary_walk_forward_w10_to_w11": asdict(hf.fit_summary_),
            "exact_prediction_recovery_max_abs_error": max_recovery_err,
            "exact_prediction_recovery_verified": max_recovery_err < 1e-11,
            "curated_reference_pool_size": int(len(curated_ref)),
            "week12_projections_count": len(w12_preds),
            "fragile_low_ess_count": sum(1 for r in w12_preds if r["fragile_low_ess"]),
            "week12_top_projections_with_comps": w12_preds[:10],
        }

    # 4. Run Item G Decroos VAEP on real 2026 Week 1-11 Play-by-Play
    vaep_report = evaluate_decroos_vaep_on_2026_pbp(lookahead_k=10)

    artifact: Dict[str, Any] = {
        "schema": "wiring_order_v2_treecomp_vaep_and_props_v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "weekly_cycle_layers": ["usage", "matchups", "situations"],
        "pre_simulation_placement": True,
        "refit_cadence": "weekly_tuesday_post_mnf_walk_forward",
        "supported_forest_families": SUPPORTED_FOREST_FAMILIES,
        "gradient_boosting_similarity_status": GRADIENT_BOOSTING_SIMILARITY_STATUS,
        "items_wired": {
            "Item_B_and_AC_treecomp_and_hurdle_forest": {
                "status": "WIRED",
                "supported_forest_families": SUPPORTED_FOREST_FAMILIES,
                "gradient_boosting_similarity_status": GRADIENT_BOOSTING_SIMILARITY_STATUS,
                "ingestion_qa_gate": {
                    "qualified_2026_qbs_retained": int(len(clean_qbs)),
                    "rejected_2026_low_attempt_or_outlier_qbs": len(real_qa_rejects),
                    "sample_rejections": real_qa_rejects[:5],
                },
                "playing_time_empirical_shrinkage": shrinkage_report,
                "boosted_tree_open_extension_note": BOOSTED_TREE_SIMILARITY_EXTENSION_NOTE,
                "hurdle_markets": hurdle_market_reports,
            },
            "Item_G_decroos_vaep_and_scoring_rule_calibration": {
                "status": "WIRED",
                **vaep_report,
            },
        },
    }
    artifact["digest_sha256"] = hashlib.sha256(
        json.dumps(artifact, sort_keys=True).encode("utf-8")
    ).hexdigest()

    target_out = out_path or CALIBRATION_OUT_PATH
    if write_artifact:
        target_out.parent.mkdir(parents=True, exist_ok=True)
        target_out.write_text(json.dumps(artifact, indent=2, ensure_ascii=True), encoding="utf-8")

    return artifact


if __name__ == "__main__":
    res = run_wiring_order_v2_treecomp_and_vaep_pipeline(write_artifact=True)
    print(
        json.dumps(
            {
                "artifact": str(CALIBRATION_OUT_PATH.relative_to(REPO_ROOT)),
                "markets_fitted": list(
                    res["items_wired"]["Item_B_and_AC_treecomp_and_hurdle_forest"]["hurdle_markets"].keys()
                ),
                "vaep_plays": res["items_wired"]["Item_G_decroos_vaep_and_scoring_rule_calibration"][
                    "n_scrimmage_plays_2026_w1_w11"
                ],
                "vaep_scores_oos_brier": res["items_wired"]["Item_G_decroos_vaep_and_scoring_rule_calibration"][
                    "p_scores_k10_calibration_report"
                ]["model_brier"],
                "digest_sha256": res["digest_sha256"],
            },
            indent=2,
        )
    )
