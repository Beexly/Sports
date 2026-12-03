"""D-Vine Copula conditional prop quantile engine, pinball Q-GBM, nflfastR features & POT Sinkhorn.

Combines:
1. DVinePropDistributionModel powered by pyvinecopulib (MIT) with Gaussian-copula fallback.
2. Joint SGP tail-probability estimator via multi-leg Vinecop simulation.
3. QuantileGBMPropModel powered by LightGBM quantile objectives with non-crossing repair.
4. nflfastR model_data.R canonical EPA/WP/next-score-half play filtering & feature transform.
5. POT (Python Optimal Transport) Sinkhorn-Knopp injured-share conservation engine.
"""
from __future__ import annotations

import math
from typing import Any, Sequence

import numpy as np

try:
    import pyvinecopulib as pv  # type: ignore

    HAS_PYVINECOPULIB = True
except Exception:
    pv = None
    HAS_PYVINECOPULIB = False

try:
    import ot  # type: ignore

    HAS_POT = True
except Exception:
    ot = None
    HAS_POT = False

try:
    import lightgbm as lgb  # type: ignore

    HAS_LGBM = True
except Exception:
    lgb = None
    HAS_LGBM = False


def _rank_pit(col: np.ndarray) -> np.ndarray:
    """Probability integral transform into (0, 1) using midpoint plotting positions."""
    n = len(col)
    if n == 0:
        return np.array([], dtype=np.float64)
    order = np.argsort(col, kind="mergesort")
    ranks = np.empty(n, dtype=np.float64)
    ranks[order] = np.arange(1, n + 1, dtype=np.float64)
    # Break exact ties symmetrically
    _, inv, counts = np.unique(col, return_inverse=True, return_counts=True)
    if np.any(counts > 1):
        sum_ranks = np.bincount(inv, weights=ranks)
        avg_ranks = sum_ranks / counts
        ranks = avg_ranks[inv]
    u = (ranks - 0.5) / float(n)
    return np.clip(u, 0.005, 0.995)


def _norm_cdf(x: np.ndarray) -> np.ndarray:
    v_erf = np.vectorize(math.erf, otypes=[np.float64])
    return 0.5 * (1.0 + v_erf(x / math.sqrt(2.0)))


def _norm_ppf(u: np.ndarray) -> np.ndarray:
    """Rational approximation (Acklam) for standard normal inverse CDF."""
    u_arr = np.clip(np.asarray(u, dtype=np.float64), 1e-6, 1.0 - 1e-6)
    a = [-3.969683028665376e01, 2.209460984245205e02, -2.759285104469687e02, 1.383577518672690e02, -3.066479806614716e01, 2.506628277459239e00]
    b = [-5.447609879822406e01, 1.615858368580409e02, -1.556989798598866e02, 6.680131188771972e01, -1.328068155288572e01]
    c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e00, -2.549732539343734e00, 4.374664141464968e00, 2.938163982698783e00]
    d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e00, 3.754408661907416e00]
    plow = 0.02425
    phigh = 1.0 - plow
    out = np.empty_like(u_arr)

    lo_mask = u_arr < plow
    if np.any(lo_mask):
        q = np.sqrt(-2.0 * np.log(u_arr[lo_mask]))
        num = (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5])
        den = ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1.0)
        out[lo_mask] = num / den

    mid_mask = (u_arr >= plow) & (u_arr <= phigh)
    if np.any(mid_mask):
        q = u_arr[mid_mask] - 0.5
        r = q * q
        num = (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q
        den = (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1.0)
        out[mid_mask] = num / den

    hi_mask = u_arr > phigh
    if np.any(hi_mask):
        q = np.sqrt(-2.0 * np.log(1.0 - u_arr[hi_mask]))
        num = (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5])
        den = ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1.0)
        out[hi_mask] = -(num / den)
    return out


class DVinePropDistributionModel:
    """D-Vine copula conditional quantile estimator for continuous/discrete player props."""

    def __init__(self, seed: int = 20261203) -> None:
        self.seed = int(seed)
        self._sorted_cols: list[np.ndarray] = []
        self._ecdf_u: list[np.ndarray] = []
        self._cop: Any = None
        self._gauss_corr: np.ndarray | None = None
        self._dim = 0
        self._backend = "unfitted"

    def fit(self, covariates: np.ndarray, target: np.ndarray) -> "DVinePropDistributionModel":
        X = np.asarray(covariates, dtype=np.float64)
        if X.ndim == 1:
            X = X[:, None]
        y = np.asarray(target, dtype=np.float64).reshape(-1, 1)
        data = np.hstack([X, y])
        n, d = data.shape
        self._dim = d
        self._sorted_cols = []
        self._ecdf_u = []
        u_mat = np.empty_like(data, dtype=np.float64)
        for j in range(d):
            col = data[:, j]
            self._sorted_cols.append(np.sort(col))
            self._ecdf_u.append(np.linspace(0.5 / n, 1.0 - 0.5 / n, n))
            u_mat[:, j] = _rank_pit(col)

        if HAS_PYVINECOPULIB and n >= 20:
            try:
                fams = [
                    pv.BicopFamily.gaussian,
                    pv.BicopFamily.student,
                    pv.BicopFamily.clayton,
                    pv.BicopFamily.gumbel,
                    pv.BicopFamily.frank,
                ]
                controls = pv.FitControlsVinecop(family_set=fams)
                try:
                    struct = pv.DVineStructure(order=list(range(1, d + 1)))
                    self._cop = pv.Vinecop.from_data(u_mat, structure=struct, controls=controls)
                except Exception:
                    self._cop = pv.Vinecop.from_data(u_mat, controls=controls)
                self._backend = "pyvinecopulib"
                return self
            except Exception:
                self._cop = None

        z_mat = _norm_ppf(u_mat)
        corr = np.corrcoef(z_mat, rowvar=False)
        if np.ndim(corr) == 0:
            corr = np.eye(d)
        self._gauss_corr = 0.98 * corr + 0.02 * np.eye(d)
        self._backend = "gaussian_copula_fallback"
        return self

    def _to_uniform(self, col_idx: int, val: float) -> float:
        s = self._sorted_cols[col_idx]
        u = self._ecdf_u[col_idx]
        return float(np.clip(np.interp(float(val), s, u), 0.01, 0.99))

    def _from_uniform(self, col_idx: int, u_vals: np.ndarray) -> np.ndarray:
        s = self._sorted_cols[col_idx]
        u = self._ecdf_u[col_idx]
        return np.interp(np.clip(u_vals, 0.001, 0.999), u, s)

    def predict_conditional_quantiles(
        self,
        covariate_row: Sequence[float],
        line: float | None = None,
        n_draws: int = 800,
    ) -> dict[str, Any]:
        if self._dim == 0:
            raise RuntimeError("DVinePropDistributionModel must be fitted before predict")
        u_cov = np.array([self._to_uniform(j, v) for j, v in enumerate(covariate_row)], dtype=np.float64)
        rng = np.random.default_rng(self.seed)

        if self._backend == "pyvinecopulib" and self._cop is not None:
            eps_grid = np.linspace(0.01, 0.99, int(n_draws))
            probe = np.hstack([u_cov, [0.5]])[None, :]
            try:
                ros = self._cop.rosenblatt(probe)
                cond_block = np.repeat(ros[:, :-1], len(eps_grid), axis=0)
                ros_draws = np.column_stack([cond_block, eps_grid])
                u_draws = self._cop.inverse_rosenblatt(ros_draws)[:, -1]
            except Exception:
                sim = self._cop.sample(int(n_draws), seeds=[self.seed])
                u_draws = sim[:, -1]
            y_samples = self._from_uniform(self._dim - 1, u_draws)
        else:
            corr = self._gauss_corr if self._gauss_corr is not None else np.eye(self._dim)
            z_cov = _norm_ppf(u_cov)
            c_xx = corr[:-1, :-1]
            c_xy = corr[:-1, -1]
            inv_xx = np.linalg.pinv(c_xx)
            cond_mean = float(c_xy @ inv_xx @ z_cov)
            cond_var = max(0.05, float(corr[-1, -1] - c_xy @ inv_xx @ c_xy))
            z_y = cond_mean + math.sqrt(cond_var) * rng.standard_normal(int(n_draws))
            u_draws = _norm_cdf(z_y)
            y_samples = self._from_uniform(self._dim - 1, u_draws)

        q10, q25, q50, q75, q90 = [float(np.quantile(y_samples, q)) for q in (0.10, 0.25, 0.50, 0.75, 0.90)]
        iqr = max(0.1, q75 - q25)
        span = max(1.0, float(self._sorted_cols[-1][-1] - self._sorted_cols[-1][0]))
        conf_100 = int(round(min(78.0, max(50.0, 78.0 - 28.0 * (iqr / span)))))
        p_over = float(np.mean(y_samples > float(line))) if line is not None else None
        return {
            "floor_q10": round(q10, 2),
            "q25": round(q25, 2),
            "median_q50": round(q50, 2),
            "q75": round(q75, 2),
            "ceil_q90": round(q90, 2),
            "iqr": round(iqr, 2),
            "confidence_100": f"{conf_100}/100",
            "p_over_line": round(p_over, 4) if p_over is not None else None,
            "backend": self._backend,
        }


def joint_sgp_tail_probability(
    columns: dict[str, np.ndarray],
    conditions: Sequence[tuple[str, str, float]],
    n_draws: int = 10000,
    seed: int = 20261203,
) -> dict[str, Any]:
    """Compute joint correlated probability vs independence assumption using a Vinecop."""
    names = list(columns.keys())
    mats = [np.asarray(columns[k], dtype=np.float64) for k in names]
    data = np.column_stack(mats)
    n, d = data.shape
    u_mat = np.column_stack([_rank_pit(data[:, j]) for j in range(d)])
    sorted_cols = [np.sort(data[:, j]) for j in range(d)]
    ecdf_u = np.linspace(0.5 / n, 1.0 - 0.5 / n, n)

    backend = "gaussian_copula_fallback"
    if HAS_PYVINECOPULIB and n >= 20:
        try:
            controls = pv.FitControlsVinecop(
                family_set=[pv.BicopFamily.gaussian, pv.BicopFamily.clayton, pv.BicopFamily.frank, pv.BicopFamily.gumbel]
            )
            cop = pv.Vinecop.from_data(u_mat, controls=controls)
            u_sim = cop.sample(int(n_draws), seeds=[int(seed)])
            backend = "pyvinecopulib"
        except Exception:
            u_sim = None
    else:
        u_sim = None

    if u_sim is None:
        z_mat = _norm_ppf(u_mat)
        corr = np.corrcoef(z_mat, rowvar=False)
        corr = 0.98 * corr + 0.02 * np.eye(d)
        rng = np.random.default_rng(int(seed))
        z_sim = rng.multivariate_normal(np.zeros(d), corr, size=int(n_draws))
        u_sim = _norm_cdf(z_sim)

    sim_cols = {
        names[j]: np.interp(np.clip(u_sim[:, j], 0.001, 0.999), ecdf_u, sorted_cols[j])
        for j in range(d)
    }

    joint_mask = np.ones(int(n_draws), dtype=bool)
    indep_prob = 1.0
    marginal_probs: dict[str, float] = {}
    for col, op, thresh in conditions:
        arr = sim_cols[col]
        if op == ">":
            m = arr > float(thresh)
        elif op == ">=":
            m = arr >= float(thresh)
        elif op == "<":
            m = arr < float(thresh)
        else:
            m = arr <= float(thresh)
        p_leg = float(np.mean(m))
        marginal_probs[col] = round(p_leg, 4)
        indep_prob *= p_leg
        joint_mask &= m

    joint_p = float(np.mean(joint_mask))
    mult = joint_p / max(1e-6, indep_prob)
    return {
        "joint_prob": round(joint_p, 4),
        "independent_prob": round(indep_prob, 4),
        "correlation_multiplier": round(mult, 4),
        "marginal_probs": marginal_probs,
        "backend": backend,
    }


class QuantileGBMPropModel:
    """Pinball-loss gradient boosted conditional quantile estimators with non-crossing enforcement."""

    def __init__(self, quantiles: Sequence[float] = (0.10, 0.25, 0.50, 0.75, 0.90), seed: int = 42) -> None:
        self.quantiles = tuple(sorted(float(q) for q in quantiles))
        self.seed = int(seed)
        self._models: dict[float, Any] = {}
        self._fallback_resid_quantiles: dict[float, float] = {}
        self._coef: np.ndarray | None = None
        self._backend = "unfitted"

    def fit(self, X: np.ndarray, y: np.ndarray) -> "QuantileGBMPropModel":
        X_arr = np.asarray(X, dtype=np.float64)
        if X_arr.ndim == 1:
            X_arr = X_arr[:, None]
        y_arr = np.asarray(y, dtype=np.float64).reshape(-1)
        if HAS_LGBM and len(y_arr) >= 25:
            try:
                self._models = {}
                for q in self.quantiles:
                    m = lgb.LGBMRegressor(
                        objective="quantile",
                        alpha=q,
                        n_estimators=40,
                        learning_rate=0.08,
                        num_leaves=15,
                        min_child_samples=5,
                        random_state=self.seed,
                        verbose=-1,
                    )
                    m.fit(X_arr, y_arr)
                    self._models[q] = m
                self._backend = "lightgbm_quantile"
                return self
            except Exception:
                self._models = {}

        # Ridge linear + residual empirical quantile fallback
        X_aug = np.column_stack([np.ones(len(X_arr)), X_arr])
        self._coef = np.linalg.lstsq(X_aug, y_arr, rcond=None)[0]
        resid = y_arr - (X_aug @ self._coef)
        self._fallback_resid_quantiles = {q: float(np.quantile(resid, q)) for q in self.quantiles}
        self._backend = "linear_quantile_fallback"
        return self

    def predict(self, X: np.ndarray) -> dict[str, Any]:
        X_arr = np.asarray(X, dtype=np.float64)
        if X_arr.ndim == 1:
            X_arr = X_arr[:, None]
        n = len(X_arr)
        mat = np.empty((n, len(self.quantiles)), dtype=np.float64)
        if self._backend == "lightgbm_quantile":
            for idx, q in enumerate(self.quantiles):
                mat[:, idx] = self._models[q].predict(X_arr)
        else:
            X_aug = np.column_stack([np.ones(n), X_arr])
            base = X_aug @ (self._coef if self._coef is not None else np.zeros(X_aug.shape[1]))
            for idx, q in enumerate(self.quantiles):
                mat[:, idx] = base + self._fallback_resid_quantiles.get(q, 0.0)

        # Enforce non-crossing q10 <= q25 <= q50 <= q75 <= q90 per row
        mat = np.maximum.accumulate(mat, axis=1)
        rows = []
        for r in range(n):
            rows.append({f"q{int(round(q * 100)):02d}": round(float(mat[r, c]), 2) for c, q in enumerate(self.quantiles)})
        return {"backend": self._backend, "predictions": rows}


def extract_nflfastr_canonical_features(pbp_rows: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """Apply canonical EPA/WP model_data.R filtering and state feature normalization."""
    out: list[dict[str, Any]] = []
    for row in pbp_rows:
        play_type = str(row.get("play_type") or "").lower()
        if play_type not in ("pass", "run"):
            continue
        down = row.get("down")
        gsec = row.get("game_seconds_remaining")
        if down is None or gsec is None:
            continue
        roof = str(row.get("roof") or "outdoors").lower()
        out.append(
            {
                "game_id": row.get("game_id"),
                "play_type": play_type,
                "down": int(down),
                "ydstogo": float(row.get("ydstogo") or 10.0),
                "yardline_100": float(row.get("yardline_100") or 75.0),
                "qtr": int(row.get("qtr") or 1),
                "game_seconds_remaining": float(gsec),
                "score_differential": float(row.get("score_differential") or 0.0),
                "ep": float(row.get("ep") or 0.0),
                "wp": float(row.get("wp") or 0.5),
                "fg_prob": float(row.get("fg_prob") or 0.0),
                "is_dome": int(roof in ("dome", "closed", "retractable")),
                "epa": float(row.get("epa") or 0.0),
            }
        )
    return out


def pot_sinkhorn_reallocate(
    cost_matrix: np.ndarray | Sequence[Sequence[float]],
    base_shares: Sequence[float],
    out_indices: Sequence[int],
    reg: float = 0.10,
) -> tuple[list[float], float, str]:
    """Conservative injured-role target/carry reallocation using POT Sinkhorn-Knopp."""
    a = np.asarray(base_shares, dtype=np.float64)
    a = np.maximum(0.0, a)
    a = a / max(1e-12, float(np.sum(a)))
    M = np.asarray(cost_matrix, dtype=np.float64)
    out_set = {int(i) for i in out_indices}

    target_mask = np.array([0.0 if i in out_set else 1.0 for i in range(len(a))], dtype=np.float64)
    if float(np.sum(target_mask)) <= 0.0:
        return ([round(float(x), 6) for x in a], 0.0, "no_active_roles")

    b_prior = a * target_mask
    b_prior = b_prior / max(1e-12, float(np.sum(b_prior)))
    mass_moved = float(sum(a[i] for i in out_set if 0 <= i < len(a)))

    if HAS_POT:
        try:
            T = ot.sinkhorn(a, b_prior, M, float(reg), numItermax=500, stopThr=1e-9)
            post = np.sum(T, axis=0)
            for idx in out_set:
                if 0 <= idx < len(post):
                    post[idx] = 0.0
            post = post / max(1e-12, float(np.sum(post)))
            return ([round(float(x), 6) for x in post], round(mass_moved, 6), "pot_sinkhorn")
        except Exception:
            pass

    # Pure-NumPy Sinkhorn scaling fallback
    K = np.exp(-M / max(1e-4, float(reg)))
    u = np.ones_like(a)
    v = np.ones_like(b_prior)
    for _ in range(200):
        u = a / np.maximum(1e-12, K @ v)
        v = b_prior / np.maximum(1e-12, K.T @ u)
    T = np.outer(u, v) * K
    post = np.sum(T, axis=0)
    for idx in out_set:
        if 0 <= idx < len(post):
            post[idx] = 0.0
    post = post / max(1e-12, float(np.sum(post)))
    return ([round(float(x), 6) for x in post], round(mass_moved, 6), "numpy_sinkhorn_fallback")
