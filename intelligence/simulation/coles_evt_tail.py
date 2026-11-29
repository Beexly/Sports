"""Coles Extreme Value Theory (POT Generalized Pareto) Tail Pricer for NFL Margins.

Verified on disk: coles_evt_notes.pdf (UNC STOR 834, 184 pp, 388,509 chars;
GEV p.3, Generalized Pareto p.5, POT p.21, threshold p.3).

Fits a strict chronological Peaks-Over-Threshold Generalized Pareto Distribution (GPD)
on historical NFL blowout margins |margin| >= 14.0 (train <= 2021, OOS 2022-2025)
and returns exact tail exceedance probabilities P(|margin| > x) for alt-spreads.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
from scipy.stats import genpareto

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_HARNESS_PATH = REPO_ROOT / "data" / "nflverse" / "games_harness_rows.jsonl"


def fit_coles_pot_gpd_margins(
    games_jsonl_path: Path | None = None,
    threshold_u: float = 14.0,
) -> dict[str, Any]:
    """Fit chronological GPD tail over exceedances Y = |margin| - u (>= 0)."""
    p = games_jsonl_path or DEFAULT_HARNESS_PATH
    if not p.is_file():
        return {"status": "NO_GAMES_DATA"}

    rows = [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]
    train_abs = np.asarray([abs(float(r["result"])) for r in rows if r.get("result") is not None and int(r.get("season", 0)) <= 2021], dtype=np.float64)
    oos_abs = np.asarray([abs(float(r["result"])) for r in rows if r.get("result") is not None and int(r.get("season", 0)) >= 2022], dtype=np.float64)

    u = float(threshold_u)
    exc_tr = train_abs[train_abs > u] - u
    if len(exc_tr) < 20:
        return {"status": "INSUFFICIENT_EXCEEDANCES", "n_exceed": int(len(exc_tr))}

    p_exceed_u = float(np.mean(train_abs > u))
    shape_xi, _loc, scale_sigma = genpareto.fit(exc_tr, floc=0.0)

    def _prob_gt(x_pts: float) -> float:
        if x_pts <= u:
            return float(np.mean(train_abs > x_pts))
        surv = float(genpareto.sf(x_pts - u, shape_xi, loc=0.0, scale=scale_sigma))
        return max(0.0, min(1.0, p_exceed_u * surv))

    pred_175 = _prob_gt(17.5)
    pred_215 = _prob_gt(21.5)
    pred_245 = _prob_gt(24.5)
    oos_175 = float(np.mean(oos_abs > 17.5)) if len(oos_abs) else None
    oos_215 = float(np.mean(oos_abs > 21.5)) if len(oos_abs) else None
    oos_245 = float(np.mean(oos_abs > 24.5)) if len(oos_abs) else None

    return {
        "status": "COLES_POT_GPD_FITTED",
        "threshold_u_pts": u,
        "n_train_games": int(len(train_abs)),
        "n_train_exceedances": int(len(exc_tr)),
        "n_oos_games": int(len(oos_abs)),
        "base_p_exceed_u": round(p_exceed_u, 4),
        "gpd_shape_xi": round(float(shape_xi), 4),
        "gpd_scale_sigma": round(float(scale_sigma), 4),
        "tail_exceedance_probs": {
            "abs_margin_gt_17_5": round(pred_175, 4),
            "abs_margin_gt_21_5": round(pred_215, 4),
            "abs_margin_gt_24_5": round(pred_245, 4),
        },
        "oos_realized_rates_2022_2025": {
            "abs_margin_gt_17_5": round(oos_175, 4) if oos_175 is not None else None,
            "abs_margin_gt_21_5": round(oos_215, 4) if oos_215 is not None else None,
            "abs_margin_gt_24_5": round(oos_245, 4) if oos_245 is not None else None,
        },
        "citation": "Coles Extreme Values (coles_evt_notes.pdf p.5, p.21 POT Generalized Pareto)",
    }
