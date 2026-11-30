#!/usr/bin/env python3
"""Backtest the prop dispersion calibration against settled Week 12 finals.

Compares, on the same props and the same simulated means:
  RAW       p_over = Phi((mean - line) / raw_model_sd)
  CALIBRATED p_over = Phi((mean + bias - line) / (raw_model_sd * dispersion_ratio))

with bias and dispersion_ratio taken from data/engine/prop_calibration_map_2026.json
(39 settled games, 982 player-projections). Reports Brier, log loss, accuracy and
calibration bins for every prop whose line the engine actually evaluated.

Reads the pre-patch bundles in data/audits/t35_late_window_rerun (they hold the
raw means/sds) plus the Week 12 noon bundles in data/audits/t35_late_window_rerun
and ESPN box scores under data/engine/prop_calibration_boxscores.

Usage: python scripts/ops/backtest_prop_calibration.py
"""
from __future__ import annotations

import json
import math
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
BUNDLES = REPO_ROOT / "data" / "audits" / "t35_late_window_rerun"
CACHE = REPO_ROOT / "data" / "engine" / "prop_calibration_boxscores"
MAP = REPO_ROOT / "data" / "engine" / "prop_calibration_map_2026.json"
OUT = REPO_ROOT / "data" / "audits" / "prop_calibration_backtest_week12.json"

GAME_EVENTS = {
    "SEA_SF": "401873091", "LV_CLE": "401873086", "CAR_TB": "401873094",
    "NYG_IND": "401873088", "NYJ_MIA": "401873089", "NO_CIN": "401873087",
    "ATL_MIN": "401873084", "TEN_JAX": "401873090", "BAL_HOU": "401873085",
}

MARKET_TO_STAT = {
    "Total Rushing Yards (incl. overtime)": "rush_yds",
    "Total Rushing Plus Receiving Yards (incl. overtime)": None,
    "Total Receptions (incl. overtime)": "receptions",
    "Total Receiving Yards (incl. overtime)": "rec_yds",
    "Total Passing Yards (incl. overtime)": "pass_yds",
    "Total Pass Completions (incl. overtime)": "pass_completions",
    "Total Carries (incl. overtime)": "carries",
}

STAT_ACTUAL = {
    "rush_yds": ("rushing", "YDS"),
    "receptions": ("receiving", "REC"),
    "rec_yds": ("receiving", "YDS"),
    "pass_yds": ("passing", "YDS"),
    "pass_completions": ("passing", "C/ATT"),
    "carries": ("rushing", "CAR"),
}


def phi(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def box(event_id: str) -> dict[str, dict]:
    p = CACHE / f"{event_id}.json"
    if not p.is_file():
        return {}
    doc = json.loads(p.read_text(encoding="utf-8"))
    out: dict[str, dict] = {}
    for team in (doc.get("boxscore") or {}).get("players") or []:
        for cat in team.get("statistics") or []:
            name, labels = cat.get("name"), cat.get("labels") or []
            for a in cat.get("athletes") or []:
                nm = (a.get("athlete") or {}).get("displayName")
                if not nm:
                    continue
                rec = out.setdefault(nm, {})
                for label, val in zip(labels, a.get("stats") or []):
                    rec[f"{name}.{label}"] = val
    return out


def num(raw):
    if raw is None:
        return None
    s = str(raw)
    try:
        return float(s.split("/")[0]) if "/" in s else float(s)
    except ValueError:
        return None


def brier(ps, ys):
    return sum((p - y) ** 2 for p, y in zip(ps, ys)) / len(ps) if ps else None


def logloss(ps, ys):
    eps = 1e-9
    return -sum(y * math.log(max(eps, p)) + (1 - y) * math.log(max(eps, 1 - p)) for p, y in zip(ps, ys)) / len(ps) if ps else None


def main() -> int:
    fam = json.loads(MAP.read_text(encoding="utf-8"))["families"]
    rows = []
    for tag, ev in GAME_EVENTS.items():
        bundle = BUNDLES / f"{tag}.json"
        if not bundle.is_file():
            bundle = REPO_ROOT / "data" / "engine" / f"connected_workflow_dossier_{tag.lower()}_week12.json"
        if not bundle.is_file():
            continue
        b = json.loads(bundle.read_text(encoding="utf-8"))
        props = ((b.get("stage5_360_conjunction_gate") or {}).get("core_prop_evaluations")) or []
        actuals = box(ev)
        if not actuals:
            continue
        for p in props:
            stat = MARKET_TO_STAT.get(str(p.get("market") or ""))
            if not stat or stat not in fam:
                continue
            rec = actuals.get(p.get("athlete"))
            if not rec:
                continue
            cat, label = STAT_ACTUAL[stat]
            actual = num(rec.get(f"{cat}.{label}"))
            line = p.get("line")
            mean = p.get("post_sim_mean")
            sd = p.get("post_sim_std")
            if actual is None or line is None or mean is None or not sd:
                continue
            f = fam[stat]
            p_raw = phi((float(mean) - float(line)) / float(sd))
            p_cal = phi((float(mean) + f["bias"] - float(line)) / (float(sd) * f["dispersion_ratio"]))
            y = 1.0 if actual > float(line) else 0.0
            rows.append({
                "game": tag, "player": p.get("athlete"), "stat": stat, "line": float(line),
                "mean": float(mean), "sd": float(sd), "actual": actual,
                "p_raw": round(p_raw, 4), "p_cal": round(p_cal, 4), "y": y,
                "ratio": f["dispersion_ratio"], "bias": f["bias"],
            })
    if not rows:
        print("[backtest] no matched props; box score cache missing?")
        return 1

    ys = [r["y"] for r in rows]
    pr = [r["p_raw"] for r in rows]
    pc = [r["p_cal"] for r in rows]
    print(f"[backtest] props matched: {len(rows)}")
    print(f"  RAW        brier={brier(pr, ys):.4f} logloss={logloss(pr, ys):.4f} mean_p={sum(pr)/len(pr):.3f} base_rate={sum(ys)/len(ys):.3f}")
    print(f"  CALIBRATED brier={brier(pc, ys):.4f} logloss={logloss(pc, ys):.4f} mean_p={sum(pc)/len(pc):.3f}")

    def bucket(ps, lo, hi):
        idx = [i for i, p in enumerate(ps) if lo <= p < hi]
        if not idx:
            return None
        return len(idx), sum(ps[i] for i in idx) / len(idx), sum(ys[i] for i in idx) / len(idx)

    print("\n  CALIBRATION BINS (calibrated p): n, predicted, actual")
    for lo, hi in ((0.0, 0.4), (0.4, 0.5), (0.5, 0.55), (0.55, 0.6), (0.6, 0.65), (0.65, 0.75), (0.75, 1.01)):
        r = bucket(pc, lo, hi)
        if r:
            print(f"    [{lo:.2f},{hi:.2f}) n={r[0]:3d} predicted={r[1]:.3f} actual={r[2]:.3f}")

    print("\n  EDGE THRESHOLD BEHAVIOUR")
    for thr in (0.52, 0.55, 0.58, 0.60, 0.65):
        for name, ps in (("raw", pr), ("cal", pc)):
            sel = [(p, y) for p, y in zip(ps, ys) if p >= thr]
            if sel:
                hit = sum(y for _p, y in sel) / len(sel)
                print(f"    p>={thr:.2f} {name:3s} n={len(sel):3d} hit={hit:.3f} pred={sum(p for p,_ in sel)/len(sel):.3f}")

    OUT.write_text(json.dumps({"rows": rows}, indent=1), encoding="utf-8")
    print(f"\n[backtest] wrote {OUT.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
