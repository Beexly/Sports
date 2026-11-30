#!/usr/bin/env python3
"""Fit the prop calibration map: per-family bias and dispersion from settled games.

WHY: per-slate audit of Week 12 noon finals showed the conserved prop
projections have near-zero mean bias but model SDs 1.8x-2.9x narrower than
realised outcomes (carries 2.52 vs 6.74, rush yds 12.0 vs 35.3, rec yds 14.1 vs
33.4). A normal with a quarter of the real spread manufactures edges: a 1-SD
lead prints as ~70% when it is ~55%. That is why prop hit rate sits near 50%
while the family Brier skill is negative.

This script measures, per stat family, over every dossier that has a matching
ESPN final:
  * bias        = mean(actual - model)
  * disp_ratio  = sd(actual) / mean(model sd)
  * mae
and writes data/engine/prop_calibration_map_2026.json for downstream widening.

Usage:
  python scripts/ops/build_prop_calibration.py
  python scripts/ops/build_prop_calibration.py --min-n 20
"""
from __future__ import annotations

import argparse
import json
import statistics as st
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT = REPO_ROOT / "data" / "engine" / "prop_calibration_map_2026.json"
CACHE = REPO_ROOT / "data" / "engine" / "prop_calibration_boxscores"
CACHE.mkdir(parents=True, exist_ok=True)

CANDIDATE_DATES = [
    "20261101", "20261102", "20261105", "20261108", "20261109",
    "20261112", "20261115", "20261116", "20261119", "20261122",
    "20261123", "20261126", "20261127", "20261129",
]

STAT_MAP = {
    "carries": ("rushing", "CAR", "count"),
    "rush_yds": ("rushing", "YDS", "yards"),
    "rush_tds": ("rushing", "TD", "count"),
    "receptions": ("receiving", "REC", "count"),
    "rec_yds": ("receiving", "YDS", "yards"),
    "rec_tds": ("receiving", "TD", "count"),
    "pass_completions": ("passing", "C/ATT", "ratio_count"),
    "pass_yds": ("passing", "YDS", "yards"),
    "pass_tds": ("passing", "TD", "count"),
}


def _get(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "gse-prop-cal/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def event_index() -> dict[tuple[str, str], str]:
    """(away, home) -> event id across the candidate dates."""
    idx: dict[tuple[str, str], str] = {}
    for d in CANDIDATE_DATES:
        try:
            doc = _get(f"https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard?dates={d}")
        except Exception:  # noqa: BLE001
            continue
        for ev in doc.get("events") or []:
            comp = (ev.get("competitions") or [{}])[0]
            stt = ((comp.get("status") or {}).get("type") or {}).get("state")
            if stt != "post":
                continue
            teams = {c.get("homeAway"): (c.get("team") or {}).get("abbreviation", "").upper()
                     for c in comp.get("competitors") or []}
            a, h = teams.get("away"), teams.get("home")
            if a and h:
                idx[(a, h)] = ev.get("id")
    return idx


def boxscore(event_id: str) -> dict[str, dict]:
    path = CACHE / f"{event_id}.json"
    if not path.is_file():
        doc = _get(f"https://site.api.espn.com/apis/site/v2/sports/football/nfl/summary?event={event_id}")
        path.write_text(json.dumps(doc), encoding="utf-8")
    else:
        doc = json.loads(path.read_text(encoding="utf-8"))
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


def to_float(raw) -> float | None:
    if raw is None:
        return None
    s = str(raw)
    try:
        return float(s.split("/")[0]) if "/" in s else float(s)
    except ValueError:
        return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-n", type=int, default=20)
    args = ap.parse_args()

    idx = event_index()
    print(f"[prop-cal] events indexed: {len(idx)}")

    samples: dict[str, list[tuple[float, float, float]]] = {k: [] for k in STAT_MAP}
    games_used = 0
    matched_players = 0

    for dossier in sorted(REPO_ROOT.glob("data/engine/connected_workflow_dossier_*_week*.json")):
        try:
            d = json.loads(dossier.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            continue
        away, home = str(d.get("away", "")).upper(), str(d.get("home", "")).upper()
        if not away or not home:
            parts = dossier.stem.split("_")
            if len(parts) >= 4:
                away, home = parts[-3].upper(), parts[-2].upper()
        ev = idx.get((away, home))
        if not ev:
            continue
        projs = (((d.get("stage3_4_conserved_post_sim_projections") or {})
                  .get("athlete_post_sim_projections")) or {})
        if not projs:
            continue
        box = boxscore(ev)
        games_used += 1
        for nm, rec in projs.items():
            actuals = box.get(nm)
            if not actuals:
                continue
            matched_players += 1
            for stat, (cat, label, _kind) in STAT_MAP.items():
                pr = (rec.get("projections") or {}).get(stat)
                if not pr:
                    continue
                actual = to_float(actuals.get(f"{cat}.{label}"))
                if actual is None:
                    continue
                samples[stat].append((float(pr["mean"]), float(pr.get("std") or 0.0), actual))

    print(f"[prop-cal] games used: {games_used} | player-projections matched: {matched_players}")

    families: dict[str, dict] = {}
    for stat, rows in samples.items():
        if len(rows) < args.min_n:
            print(f"[prop-cal] {stat:18s} n={len(rows):4d} -> below min-n {args.min_n}, skipped")
            continue
        model = [r[0] for r in rows]
        sds = [r[1] for r in rows if r[1] > 0]
        actual = [r[2] for r in rows]
        bias = st.mean(actual) - st.mean(model)
        mae = st.mean([abs(r[2] - r[0]) for r in rows])
        sd_a = st.pstdev(actual) if len(actual) > 1 else 0.0
        sd_m = st.mean(sds) if sds else 0.0
        ratio = (sd_a / sd_m) if sd_m else 1.0
        cover = sum(1 for m, _s, a in rows if abs(a - m) <= 1.0 * (sd_m or 1.0)) / len(rows)
        families[stat] = {
            "n": len(rows),
            "model_mean": round(st.mean(model), 4),
            "actual_mean": round(st.mean(actual), 4),
            "bias": round(bias, 4),
            "mae": round(mae, 4),
            "model_sd_mean": round(sd_m, 4),
            "actual_sd": round(sd_a, 4),
            "dispersion_ratio": round(ratio, 4),
            "within_1_model_sd_pct": round(cover, 4),
        }
        print(f"[prop-cal] {stat:18s} n={len(rows):4d} bias={bias:+.2f} mae={mae:6.2f} "
              f"sd_model={sd_m:6.2f} sd_actual={sd_a:7.2f} ratio={ratio:5.2f} cover1sd={cover:.2f}")

    doc = {
        "schema": "gse_prop_calibration_map_v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source": "connected_workflow_dossier athlete_post_sim_projections vs ESPN box scores",
        "games_used": games_used,
        "player_projections_matched": matched_players,
        "min_n": args.min_n,
        "families": families,
        "application": {
            "corrected_mean": "model_mean + bias",
            "corrected_sd": "model_sd * dispersion_ratio",
            "rule": "never publish a prop whose calibrated edge is below the family floor; "
                    "recompute p_over with the corrected mean and sd instead of the raw normal",
        },
    }
    OUT.write_text(json.dumps(doc, indent=1), encoding="utf-8")
    print(f"[prop-cal] wrote {OUT.relative_to(REPO_ROOT)} with {len(families)} families")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
