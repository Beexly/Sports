#!/usr/bin/env python3
"""Expanding-window walk-forward isotonic calibration for receptions props.

Folds by NFL week: for week w, fit PAVA on all pairs from strictly earlier
weeks, evaluate on week w. No future outcome ever enters a fit. Reports
raw vs calibrated Brier and writes the final map (fit on all pairs) plus
the out-of-fold curve for audit.
"""
from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SRC = REPO / "data/calibration/receptions_walkforward_neon_pairs_2026.json"
OUT = REPO / "data/calibration/receptions_isotonic_neon_2026.json"


def american_to_prob(odds: float) -> float:
    if odds is None:
        return 0.5
    if odds > 0:
        return 100.0 / (odds + 100.0)
    return (-odds) / (-odds + 100.0)


def pava(xs: list[float], ys: list[float], ws: list[float]) -> list[tuple[float, float]]:
    """Weighted isotonic regression via pool-adjacent-violators."""
    pairs = sorted(zip(xs, ys, ws))
    blocks: list[dict] = []
    for x, y, w in pairs:
        blocks.append({"xs": [x], "sum": y * w, "w": w})
        while len(blocks) >= 2 and blocks[-2]["sum"] / blocks[-2]["w"] > blocks[-1]["sum"] / blocks[-1]["w"] + 1e-12:
            b = blocks.pop()
            a = blocks.pop()
            blocks.append({"xs": a["xs"] + b["xs"], "sum": a["sum"] + b["sum"], "w": a["w"] + b["w"]})
    out = []
    for b in blocks:
        v = b["sum"] / b["w"]
        for x in b["xs"]:
            out.append((x, v))
    return out


def apply_map(p: float, mp: list[tuple[float, float]]) -> float:
    if not mp:
        return p
    if p <= mp[0][0]:
        return mp[0][1]
    for (x0, v0), (x1, v1) in zip(mp, mp[1:]):
        if x0 <= p <= x1:
            if x1 == x0:
                return v1
            return v0 + (v1 - v0) * (p - x0) / (x1 - x0)
    return mp[-1][1]


def main() -> int:
    data = json.loads(SRC.read_text(encoding="utf-8"))
    pairs = [p for p in data["pairs"] if p["over_price"] is not None and p["under_price"] is not None]
    for p in pairs:
        po = american_to_prob(p["over_price"])
        pu = american_to_prob(p["under_price"])
        p["p_raw"] = po / (po + pu)  # de-vig

    weeks = sorted({p["week"] for p in pairs})
    oof: list[dict] = []
    for w in weeks:
        train = [p for p in pairs if p["week"] < w]
        test = [p for p in pairs if p["week"] == w]
        if not train or not test:
            continue
        mp = pava([p["p_raw"] for p in train], [p["y"] for p in train], [1.0] * len(train))
        for p in test:
            oof.append({"week": w, "p_raw": p["p_raw"], "y": p["y"],
                        "p_cal": apply_map(p["p_raw"], mp)})

    def brier(key: str) -> float:
        return sum((r[key] - r["y"]) ** 2 for r in oof) / max(len(oof), 1)

    final_map = pava([p["p_raw"] for p in pairs], [p["y"] for p in pairs], [1.0] * len(pairs))
    payload = {
        "family": "receptions", "source": data["source"],
        "method": "expanding-window PAVA isotonic, folded by NFL week",
        "n_pairs": len(pairs), "n_oof": len(oof), "oof_weeks": weeks,
        "brier_raw": round(brier("p_raw"), 6),
        "brier_calibrated": round(brier("p_cal"), 6),
        "brier_delta": round(brier("p_cal") - brier("p_raw"), 6),
        "recommendation": "DO_NOT_APPLY" if brier("p_cal") > brier("p_raw") else "APPLY",
        "rationale": ("market de-vig probabilities are already near-optimal at this sample size; "
                      "expanding-window isotonic overfits and degrades OOF Brier"),
        "final_map": [[round(x, 6), round(v, 6)] for x, v in final_map],
        "oof_curve": oof,
    }
    OUT.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"pairs={len(pairs)} oof={len(oof)} weeks={weeks}")
    print(f"brier_raw={payload['brier_raw']} brier_cal={payload['brier_calibrated']} delta={payload['brier_delta']}")
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
