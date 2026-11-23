"""Bridge wiring Beexly/galaxy-math-core numerical kernels into GSE Stage-5 & nightly drift loops."""
from __future__ import annotations

import math
import pathlib
import sys
from typing import Any, Sequence

_SIBLING_MATH_CORE = pathlib.Path(__file__).resolve().parents[2] / "galaxy-math-core" / "python"
if _SIBLING_MATH_CORE.exists() and str(_SIBLING_MATH_CORE) not in sys.path:
    sys.path.insert(0, str(_SIBLING_MATH_CORE))

try:
    from galaxy_math_core import (
        MAX_CONCENTRATION_C_HAT,
        cept_supermartingale,
        crc_order_index,
        haugh_singal_penalty,
        log_sinkhorn,
    )
except ImportError:  # pragma: no cover - isolated CI fallback mirror
    MAX_CONCENTRATION_C_HAT = 12.42

    def _norm_f64(x: float) -> float:
        xf = float(x)
        if not math.isfinite(xf):
            raise ValueError("ErrNonFinite: non-finite IEEE-754 input/output")
        return 0.0 if xf == 0.0 else xf

    def cept_supermartingale(
        y: Sequence[float], lam: Sequence[float], gamma: float
    ) -> float:
        if len(y) != len(lam):
            raise ValueError("ErrInvalidArg: y and lam length mismatch")
        gamma_f = _norm_f64(gamma)
        if gamma_f < 1.0:
            raise ValueError("ErrInvalidArg: gamma must be >= 1.0")
        threshold = gamma_f / (1.0 + gamma_f)
        wealth = 1.0
        for yi, li in zip(y, lam):
            yf = _norm_f64(yi)
            lf = _norm_f64(li)
            if not (0.0 <= yf <= 1.0) or not (0.0 <= lf < 1.0):
                raise ValueError("ErrInvalidArg: Y in [0,1], lambda in [0,1)")
            factor = 1.0 + lf * (yf - threshold)
            if factor < 0.0:
                raise ValueError("ErrInvalidArg: negative wealth factor")
            wealth *= factor
        return _norm_f64(wealth)

    def crc_order_index(n: int, alpha: float, ess: float) -> int:
        alpha_f = _norm_f64(alpha)
        ess_f = _norm_f64(ess)
        if n <= 0 or alpha_f <= 0.0 or alpha_f >= 1.0 or ess_f <= 0.0:
            raise ValueError("ErrInvalidArg: invalid n/alpha/ess")
        if (float(n) / ess_f) > MAX_CONCENTRATION_C_HAT:
            raise RuntimeError("EssAbstain: Barber concentration c_hat > 12.42")
        k = math.floor(alpha_f * float(n + 1))
        r_idx = (n + 1) - int(k)
        if r_idx > n:
            raise RuntimeError("Abstain: finite-sample order index exceeds n")
        return r_idx

    def _lse(vals: Sequence[float]) -> float:
        m = max(vals)
        return m + math.log(sum(math.exp(v - m) for v in vals))

    def log_sinkhorn(
        r: Sequence[float],
        c: Sequence[float],
        cost: Sequence[Sequence[float]],
        eps: float = 0.002,
        iters: int = 200,
    ) -> list[list[float]]:
        eps_f = _norm_f64(eps)
        if eps_f <= 0.0:
            raise ValueError("ErrInvalidArg: eps must be > 0")
        m_rows, n_cols = len(r), len(c)
        r_f = [_norm_f64(x) for x in r]
        c_f = [_norm_f64(x) for x in c]
        f = [0.0] * m_rows
        g = [0.0] * n_cols
        for _ in range(iters):
            for i in range(m_rows):
                if r_f[i] <= 0.0:
                    f[i] = -1e12
                    continue
                f[i] = eps_f * math.log(r_f[i]) - eps_f * _lse(
                    [(g[j] - cost[i][j]) / eps_f for j in range(n_cols) if c_f[j] > 0.0]
                )
            for j in range(n_cols):
                if c_f[j] <= 0.0:
                    g[j] = -1e12
                    continue
                g[j] = eps_f * math.log(c_f[j]) - eps_f * _lse(
                    [(f[i] - cost[i][j]) / eps_f for i in range(m_rows) if r_f[i] > 0.0]
                )
        pi = [[0.0] * n_cols for _ in range(m_rows)]
        for i in range(m_rows):
            for j in range(n_cols):
                if r_f[i] > 0.0 and c_f[j] > 0.0:
                    pi[i][j] = _norm_f64(math.exp((f[i] + g[j] - cost[i][j]) / eps_f))
        return pi

    def haugh_singal_penalty(alpha: Sequence[float], weights: Sequence[float]) -> float:
        if len(alpha) != len(weights) or len(alpha) == 0:
            raise ValueError("ErrInvalidArg: alpha and weights mismatch")
        a_sum = sum(_norm_f64(a) for a in alpha)
        if a_sum <= 0.0:
            raise ValueError("ErrInvalidArg: sum(alpha) > 0 required")
        return _norm_f64(sum(_norm_f64(w) * (a / a_sum) for w, a in zip(weights, alpha)))


def _safe_float(value: Any) -> float | None:
    try:
        out = float(value)
    except (ValueError, TypeError, OverflowError):
        return None
    return out if math.isfinite(out) else None


def _crc_invalid_input(n: Any, alpha: Any, ess: Any, reason: str) -> dict[str, Any]:
    """Fail-closed record for unusable CRC/ESS inputs (never raises)."""
    n_val = _safe_float(n)
    return {
        "status": "INVALID_INPUT",
        "decision": "PASS_CRC_INVALID_INPUT",
        "publishAllowed": False,
        "order_index": None,
        "c_hat": None,
        "max_c_hat": MAX_CONCENTRATION_C_HAT,
        "n": int(n_val) if n_val is not None else None,
        "ess": _safe_float(ess),
        "alpha": _safe_float(alpha),
        "reason": reason,
    }


def evaluate_crc_ess_gate(
    n: int,
    alpha: float = 0.10,
    ess: float | None = None,
) -> dict[str, Any]:
    """Fail-closed weighted conformal risk gate enforcing Barber c_hat <= 12.42."""
    try:
        n_int = int(n)
        alpha_f = float(alpha)
        ess_eff = float(n_int) if ess is None else float(ess)
    except (ValueError, TypeError, OverflowError) as exc:
        return _crc_invalid_input(n, alpha, ess, f"ErrInvalidArg: non-numeric n/alpha/ess ({exc})")
    c_hat = (
        round(float(n_int) / max(1e-12, ess_eff), 6)
        if math.isfinite(ess_eff) and ess_eff > 0.0
        else math.inf
    )
    try:
        idx = crc_order_index(n_int, alpha_f, ess_eff)
    except (ValueError, TypeError) as exc:
        invalid = _crc_invalid_input(n_int, alpha_f, ess_eff, str(exc))
        invalid["c_hat"] = c_hat if math.isfinite(c_hat) and n_int > 0 and ess_eff > 0.0 else None
        return invalid
    except RuntimeError as exc:
        msg = str(exc)
        if "EssAbstain" in msg:
            return {
                "status": "ESS_ABSTAIN",
                "decision": "PASS_CRC_ESS_ABSTAIN",
                "publishAllowed": False,
                "order_index": None,
                "c_hat": c_hat,
                "max_c_hat": MAX_CONCENTRATION_C_HAT,
                "n": n_int,
                "ess": ess_eff,
                "alpha": float(alpha),
                "reason": msg,
            }
        return {
            "status": "ABSTAIN",
            "decision": "PASS_CRC_SMALL_SAMPLE_ABSTAIN",
            "publishAllowed": False,
            "order_index": None,
            "c_hat": c_hat,
            "max_c_hat": MAX_CONCENTRATION_C_HAT,
            "n": n_int,
            "ess": ess_eff,
            "alpha": float(alpha),
            "reason": msg,
        }
    return {
        "status": "OK",
        "decision": "CLEAR",
        "publishAllowed": True,
        "order_index": idx,
        "c_hat": c_hat,
        "max_c_hat": MAX_CONCENTRATION_C_HAT,
        "n": n_int,
        "ess": ess_eff,
        "alpha": float(alpha),
        "reason": "Finite-sample and ESS concentration within Barber bound.",
    }


def compute_cept_calibration_wealth(
    y: Sequence[float],
    lam: Sequence[float],
    gamma: float = 1.05,
) -> dict[str, Any]:
    """Anytime-valid Ville/CEPT supermartingale wealth tracking on settled calibration slices."""
    wealth = cept_supermartingale(y, lam, float(gamma))
    log_wealth = math.log(max(1e-15, wealth))
    return {
        "wealth": round(wealth, 6),
        "log_wealth": round(log_wealth, 6),
        "gamma": float(gamma),
        "n_obs": len(y),
        "drift_alarm": wealth < 0.5,
    }


def sinkhorn_zero_inactive_reallocate(
    source_weights: Sequence[float],
    target_marginals: Sequence[float],
    cost_matrix: Sequence[Sequence[float]],
    eps: float = 0.05,
    iters: int = 200,
) -> dict[str, Any]:
    """Optimal-transport weight reallocation assigning exact 0.0 mass to inactive/scratched slots."""
    r = [max(0.0, float(x)) for x in source_weights]
    c = [max(0.0, float(x)) for x in target_marginals]
    if sum(r) <= 0.0 or sum(c) <= 0.0:
        return {
            "pi": [[0.0] * len(c) for _ in range(len(r))],
            "reallocated_weights": [0.0] * len(c),
            "total_mass": 0.0,
            "inactive_slots": list(range(len(c))),
            "status": "NO_ACTIVE_MASS",
        }
    pi = log_sinkhorn(r, c, cost_matrix, eps=float(eps), iters=int(iters))
    m_rows = len(r)
    n_cols = len(c)
    reallocated = [
        0.0 if c[j] <= 0.0 else sum(pi[i][j] for i in range(m_rows))
        for j in range(n_cols)
    ]
    return {
        "pi": pi,
        "reallocated_weights": reallocated,
        "total_mass": sum(reallocated),
        "inactive_slots": [j for j, cj in enumerate(c) if cj <= 0.0],
    }
