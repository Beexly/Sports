"""Wave 7 Step 14 — Ops Reliability Budgets, PCRk Capability Ratio & Feed Error Budget Monitor."""
from __future__ import annotations

import math
from typing import Sequence


def compute_pcrk(values: Sequence[float], lsl: float, usl: float) -> dict[str, float | bool]:
    """Process capability index PCR_k = min(USL - mu, mu - LSL) / (3 * sigma)."""
    n = len(values)
    if n < 2:
        return {"n": n, "pcrk": 0.0, "capable_ge_1_33": False}
    mu = sum(values) / n
    var = sum((x - mu) ** 2 for x in values) / (n - 1)
    sigma = max(1e-9, math.sqrt(var))
    cpk = min(usl - mu, mu - lsl) / (3.0 * sigma)
    return {
        "n": n,
        "mean": round(mu, 4),
        "sigma": round(sigma, 4),
        "pcrk": round(cpk, 4),
        "capable_ge_1_33": cpk >= 1.33,
    }


def pid_error_budget_step(
    error_rate: float,
    target_slo: float,
    integral_err: float,
    prev_err: float,
    kp: float = 0.6,
    ki: float = 0.2,
    kd: float = 0.1,
) -> dict[str, float]:
    """Discrete feedback control step (Astrom textbook absent on host; standard PID error-budget loop)."""
    err = float(error_rate) - float(target_slo)
    new_int = integral_err + err
    deriv = err - prev_err
    throttle = max(0.0, min(1.0, kp * err + ki * new_int + kd * deriv))
    return {
        "error": round(err, 6),
        "integral_err": round(new_int, 6),
        "throttle_pressure": round(throttle, 4),
        "slo_breached": error_rate > target_slo,
    }
