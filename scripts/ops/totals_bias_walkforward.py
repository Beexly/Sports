#!/usr/bin/env python3
"""Walk-forward Totals bias diagnostic on settled 2026 games.

Measures the residual (actual_total - closing_line) against a naive
line-as-forecast baseline using strictly expanding weeks (no future leakage).
Fits a shrunk bias correction and reports OOF MAE before/after so the +4.22
under-projection claim is tested against real settled data, not asserted.

Usage: python -m scripts.ops.totals_bias_walkforward
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pyarrow.parquet as pq

REPO = Path(__file__).resolve().parents[2]
SCHEDULE = REPO / "data/nflverse/schedules_games_through_2026_w10.parquet"
OUT = REPO / "data/calibration/totals_bias_walkforward_2026.json"
SHRINK_K = 8  # weeks of pseudo-count shrinkage on the bias estimate


def load_games() -> list[dict[str, Any]]:
    t = pq.read_table(SCHEDULE, filters=[("season", "=", 2026), ("game_type", "=", "REG")])
    d = t.to_pydict()
    out = []
    for i in range(t.num_rows):
        line, hs, as_, wk = d["total_line"][i], d["home_score"][i], d["away_score"][i], d["week"][i]
        if None in (line, hs, as_, wk):
            continue
        out.append({
            "week": int(wk), "line": float(line),
            "actual": float(hs) + float(as_),
            "residual": float(hs) + float(as_) - float(line),
            "game": f"{d['away_team'][i]}@{d['home_team'][i]}",
        })
    return sorted(out, key=lambda g: g["week"])


def main() -> int:
    games = load_games()
    weeks = sorted({g["week"] for g in games})
    oof: list[dict[str, Any]] = []
    fitted: dict[int, float] = {}
    for wk in weeks:
        prior = [g for g in games if g["week"] < wk]
        current = [g for g in games if g["week"] == wk]
        if not current:
            continue
        mean_res = sum(g["residual"] for g in prior) / len(prior) if prior else 0.0
        prior_w = len(prior) / (len(prior) + SHRINK_K)
        bias = prior_w * mean_res  # shrink toward zero (unbiased line baseline)
        fitted[wk] = round(bias, 4)
        for g in current:
            oof.append({
                "week": wk, "game": g["game"], "line": g["line"],
                "actual": g["actual"], "residual": g["residual"],
                "baseline_pred": g["line"], "corrected_pred": g["line"] + bias,
            })

    raw_res = [r["residual"] for r in oof]
    corr_res = [r["actual"] - r["corrected_pred"] for r in oof]
    n = max(len(oof), 1)
    mae_raw = sum(abs(x) for x in raw_res) / n
    mae_corr = sum(abs(x) for x in corr_res) / n
    payload = {
        "source": str(SCHEDULE.relative_to(REPO)),
        "method": "expanding-week fold, shrink-toward-zero bias correction",
        "shrink_k_weeks": SHRINK_K,
        "n_games": len(oof), "weeks": weeks,
        "mean_residual": round(sum(raw_res) / n, 4),
        "mae_baseline": round(mae_raw, 4),
        "mae_corrected": round(mae_corr, 4),
        "mae_delta": round(mae_corr - mae_raw, 4),
        "recommendation": "APPLY" if mae_corr < mae_raw else "DO_NOT_APPLY",
        "weekly_fitted_bias": fitted,
        "oof": oof,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"n={len(oof)} weeks={weeks[0]}..{weeks[-1]} mean_resid={payload['mean_residual']}")
    print(f"MAE baseline={payload['mae_baseline']} corrected={payload['mae_corrected']} "
          f"delta={payload['mae_delta']} -> {payload['recommendation']}")
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
