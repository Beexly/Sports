"""Hansen (2005) Model Confidence Set for NFL forecast model comparison.

Pairwise Diebold-Mariano tests answer "is A better than B". Once A and B are
chosen from a searched family of models, those p-values are no longer valid.
The Model Confidence Set instead returns the subset of models that cannot be
separated from the best at level alpha, using a stationary bootstrap over games
so that week-to-week correlation is respected.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np

__all__ = [
    "MCSResult",
    "ModelConfidenceSet",
    "brier_loss_vector",
    "log_loss_vector",
    "losses_from_forecast_mapping",
    "losses_from_benchmark_json",
]


def brier_loss_vector(y_true: np.ndarray, p: np.ndarray) -> np.ndarray:
    y = np.asarray(y_true, dtype=np.float64)
    q = np.clip(np.asarray(p, dtype=np.float64), 1e-12, 1.0 - 1e-12)
    return (q - y) ** 2


def log_loss_vector(y_true: np.ndarray, p: np.ndarray) -> np.ndarray:
    y = np.asarray(y_true, dtype=np.float64)
    q = np.clip(np.asarray(p, dtype=np.float64), 1e-12, 1.0 - 1e-12)
    return -(y * np.log(q) + (1.0 - y) * np.log(1.0 - q))


@dataclass
class MCSResult:
    """Outcome of a Model Confidence Set run."""

    included: list[str]
    eliminated: list[str]
    elimination_order: list[str]
    set_p_values: dict[str, float]
    model_p_values: dict[str, float]
    statistic: float
    alpha: float
    n_observations: int
    n_bootstrap: int
    block_length: int

    def as_dict(self) -> dict[str, Any]:
        return {
            "included": list(self.included),
            "eliminated": list(self.eliminated),
            "elimination_order": list(self.elimination_order),
            "set_p_values": {k: round(float(v), 6) for k, v in self.set_p_values.items()},
            "model_p_values": {k: round(float(v), 6) for k, v in self.model_p_values.items()},
            "statistic": round(float(self.statistic), 6),
            "alpha": float(self.alpha),
            "n_observations": int(self.n_observations),
            "n_bootstrap": int(self.n_bootstrap),
            "block_length": int(self.block_length),
        }


class ModelConfidenceSet:
    """Range-statistic Model Confidence Set with a stationary bootstrap.

    losses: (n_observations, n_models) array of per-game losses, lower is better.
    names: model labels, same order as the loss columns.
    """

    def __init__(
        self,
        losses: np.ndarray,
        names: Sequence[str],
        alpha: float = 0.10,
        n_bootstrap: int = 1000,
        block_length: int = 16,
        seed: int = 20261124,
    ) -> None:
        arr = np.asarray(losses, dtype=np.float64)
        if arr.ndim != 2:
            raise ValueError("losses must be a 2-D (n_observations, n_models) array")
        if arr.shape[1] != len(names):
            raise ValueError("names must have one entry per loss column")
        if not np.all(np.isfinite(arr)):
            raise ValueError("losses contain non-finite values")
        if not (0.0 < alpha < 1.0):
            raise ValueError("alpha must lie in (0, 1)")

        self.losses = arr
        self.names = list(names)
        self.alpha = float(alpha)
        self.n_bootstrap = int(n_bootstrap)
        self.block_length = max(1, int(block_length))
        self.seed = int(seed)

    # -- internals ---------------------------------------------------

    def _block_indices(self, n: int, rng: np.random.Generator) -> np.ndarray:
        """Politis-Romano stationary bootstrap index draw."""
        p_new = 1.0 / float(self.block_length)
        idx = np.empty(n, dtype=np.int64)
        cur = int(rng.integers(n))
        for t in range(n):
            idx[t] = cur
            cur = int(rng.integers(n)) if rng.random() < p_new else (cur + 1) % n
        return idx

    @staticmethod
    def _dbar_and_se(sub: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        n, m = sub.shape
        mu = sub.mean(axis=0)
        dbar = mu[:, None] - mu[None, :]
        if m == 1:
            return dbar, np.full((1, 1), np.inf)
        cov = np.cov(sub, rowvar=False, ddof=1)
        cov = np.atleast_2d(cov)
        diag = np.diag(cov)
        var_diff = (diag[:, None] + diag[None, :] - 2.0 * cov) / float(n)
        se = np.sqrt(np.maximum(var_diff, 1e-16))
        np.fill_diagonal(se, np.inf)
        return dbar, se

    def _range_statistic(self, dbar: np.ndarray, se: np.ndarray) -> float:
        return float(np.max(np.abs(dbar) / se))

    def _elimination_scores(self, dbar: np.ndarray, se: np.ndarray) -> np.ndarray:
        """Signed max pairwise t-ratio per model (HLN 2011 Eq. 8: e_{R,M} = argmax_i max_{j != i} t_{ij})."""
        t = dbar / se
        np.fill_diagonal(t, -np.inf)
        return np.max(t, axis=1)

    def _bootstrap_p_value(
        self, sub: np.ndarray, dbar_obs: np.ndarray, se_obs: np.ndarray, rng: np.random.Generator
    ) -> tuple[float, float]:
        t_obs = self._range_statistic(dbar_obs, se_obs)
        exceed = 0
        n = sub.shape[0]
        for _ in range(self.n_bootstrap):
            rows = self._block_indices(n, rng)
            dbar_b, se_b = self._dbar_and_se(sub[rows])
            recentered = np.abs(dbar_b - dbar_obs) / se_b
            if np.max(recentered) >= t_obs:
                exceed += 1
        p = (1.0 + exceed) / (1.0 + self.n_bootstrap)
        return p, t_obs

    # -- public ------------------------------------------------------

    def run(self) -> MCSResult:
        rng = np.random.default_rng(self.seed)
        active = list(range(len(self.names)))
        eliminated: list[str] = []
        set_p_values: dict[str, float] = {}
        model_p_values: dict[str, float] = {}
        previous_p = 0.0
        last_stat = float("nan")

        while True:
            sub = self.losses[:, active]
            dbar, se = self._dbar_and_se(sub)
            p, stat = self._bootstrap_p_value(sub, dbar, se, rng)
            last_stat = stat
            p_adj = max(p, previous_p)
            names_active = [self.names[i] for i in active]
            for nm in names_active:
                set_p_values[nm] = p_adj

            if p_adj > self.alpha or len(active) == 1:
                for nm in names_active:
                    model_p_values[nm] = p_adj
                break

            scores = self._elimination_scores(dbar, se)
            worst_local = int(np.argmax(scores))
            worst_name = names_active[worst_local]
            model_p_values[worst_name] = p_adj
            eliminated.append(worst_name)
            active.pop(worst_local)
            previous_p = p_adj

        included = [self.names[i] for i in active]
        return MCSResult(
            included=included,
            eliminated=eliminated,
            elimination_order=list(eliminated),
            set_p_values=set_p_values,
            model_p_values=model_p_values,
            statistic=last_stat,
            alpha=self.alpha,
            n_observations=int(self.losses.shape[0]),
            n_bootstrap=self.n_bootstrap,
            block_length=self.block_length,
        )


# -- builders --------------------------------------------------------


def losses_from_forecast_mapping(
    y_true: Sequence[float],
    forecasts: Mapping[str, Sequence[float]],
    loss: str = "brier",
) -> tuple[list[str], np.ndarray]:
    """Build a loss matrix from {model_name: probability_vector}."""
    y = np.asarray(y_true, dtype=np.float64)
    fn = brier_loss_vector if loss == "brier" else log_loss_vector
    names = list(forecasts.keys())
    cols = []
    for nm in names:
        p = np.asarray(forecasts[nm], dtype=np.float64)
        if p.shape != y.shape:
            raise ValueError(f"forecast for {nm} has shape {p.shape}, expected {y.shape}")
        cols.append(fn(y, p))
    return names, np.column_stack(cols)


def losses_from_benchmark_json(path: str | Path, loss: str = "brier") -> tuple[list[str], np.ndarray]:
    """Best-effort loader for the Wave AA / Sovereign per-game benchmark JSON.

    Accepts either {"models": {name: {"y": [...], "p": [...]}}} or
    {"predictions": [{"model": name, "y": v, "p": q}, ...]}.
    If your schema differs, pass an explicit mapping to
    losses_from_forecast_mapping instead.
    """
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    fn = brier_loss_vector if loss == "brier" else log_loss_vector

    models = payload.get("models") or payload.get("forecasts")
    if isinstance(models, dict) and models:
        y_key = next((k for k in ("y", "y_true", "outcome", "result") if k in next(iter(models.values()))), None)
        p_key = next((k for k in ("p", "prob", "yhat", "pred", "probability") if k in next(iter(models.values()))), None)
        if y_key and p_key:
            first = next(iter(models.values()))
            y = np.asarray(first[y_key], dtype=np.float64)
            names = list(models.keys())
            cols = [fn(y, np.asarray(models[n][p_key], dtype=np.float64)) for n in names]
            return names, np.column_stack(cols)

    rows = payload.get("predictions") or payload.get("per_game") or payload.get("rows")
    if isinstance(rows, list) and rows and isinstance(rows[0], dict):
        names = sorted({r["model"] for r in rows})
        by_model: dict[str, list[tuple[float, float]]] = {n: [] for n in names}
        for r in rows:
            by_model[r["model"]].append((float(r["y"]), float(r["p"])))
        y = np.asarray([a for a, _ in by_model[names[0]]], dtype=np.float64)
        cols = [fn(y, np.asarray([b for _, b in by_model[n]], dtype=np.float64)) for n in names]
        return names, np.column_stack(cols)

    raise ValueError(
        "Unrecognized benchmark schema. Found top-level keys: "
        f"{sorted(payload.keys())}. Pass an explicit mapping to "
        "losses_from_forecast_mapping instead."
    )
