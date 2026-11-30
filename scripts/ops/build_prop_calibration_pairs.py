#!/usr/bin/env python3
"""Build the real (p, outcome) calibration pairs for player props.

ROOT CAUSE this fixes: for week >= 12 the workflow fed
`calibrate_v66_prop_projection` a hardcoded 12-point synthetic grid
(`v66_cal_grid` / `v66_lbl_grid`), so every published prop probability was an
output of a toy fixture rather than of settled outcomes. That is why props
graded near 50%.

This script builds the honest dataset instead: for every dossier that has a
Stage 5 core prop with a line, a simulated mean and sd, and a matching ESPN
final, it records the raw model probability and the binary outcome. It then fits
the probability temperature that minimises log loss and writes both artifacts:

  data/engine/prop_calibration_pairs_2026.json
  data/engine/prop_calibration_map_2026.json   (adds probability_temperature)

Usage: python scripts/ops/build_prop_calibration_pairs.py
"""
from __future__ import annotations

import json
import math
import statistics as st
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CACHE = REPO_ROOT / "data" / "engine" / "prop_calibration_boxscores"
MAP = REPO_ROOT / "data" / "engine" / "prop_calibration_map_2026.json"
PAIRS = REPO_ROOT / "data" / "engine" / "prop_calibration_pairs_2026.json"

GAME_EVENTS = {
    "sea_sf": "401873091", "lv_cle": "401873086", "car_tb": "401873094",
    "nyg_ind": "401873088", "nyj_mia": "401873089", "no_cin": "401873087",
    "atl_min": "401873084", "ten_jax": "401873090", "bal_hou": "401873085",
    "was_ari": "401873092", "ne_lac": "401873093",
}

MARKET_TO_STAT = {
    "Total Rushing Yards (incl. overtime)": "rush_yds",
    "Total Receptions (incl. overtime)": "receptions",
    "Total Receiving Yards (incl. overtime)": "rec_yds",
    "Total Passing Yards (incl. overtime)": "pass_yds",
    "Total Pass Completions (incl. overtime)": "pass_completions",
    "Total Carries (incl. overtime)": "carries",
    "Total Passing Touchdowns (incl. overtime)": "pass_tds",
}

STAT_ACTUAL = {
    "rush_yds": ("rushing", "YDS"), "receptions": ("receiving", "REC"),
    "rec_yds": ("receiving", "YDS"), "pass_yds": ("passing", "YDS"),
    "pass_completions": ("passing", "C/ATT"), "carries": ("rushing", "CAR"),
    "pass_tds": ("passing", "TD"),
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


def logloss(ps, ys):
    e = 1e-9
    return -sum(y * math.log(max(e, p)) + (1 - y) * math.log(max(e, 1 - p)) for p, y in zip(ps, ys)) / len(ps)


def main() -> int:
    pairs: list[dict] = []
    used = 0
    
    # Discover all games
    game_map = discover_games()
    print(f"[pairs] Discovered {len(game_map)} games from dossier files")
    
    for dossier in sorted(REPO_ROOT.glob("data/engine/connected_workflow_dossier_*_week*.json")):
        stem = dossier.stem
        parts = stem.split("_")
        if len(parts) < 5:
            continue
        # Find "week" index
        week_idx = None
        for i, p in enumerate(parts):
            if p.startswith("week"):
                week_idx = i
                break
        if week_idx is None or week_idx < 4:
            print(f"[pairs] SKIP {stem}: no week marker")
            continue
        tag_parts = parts[3:week_idx]
        if len(tag_parts) < 2:
            print(f"[pairs] SKIP {stem}: insufficient tag parts")
            continue
        tag = "_".join(tag_parts).lower()
        
        ev = game_map.get(tag)
        if not ev:
            print(f"[pairs] SKIP {tag}: no boxscore match")
            continue
        boxscores = box(ev)
        if not boxscores:
            continue
        try:
            d = json.loads(dossier.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            continue
        props = ((d.get("stage5_360_conjunction_gate") or {}).get("core_prop_evaluations")) or []
        if not props:
            continue
        used += 1
        for p in props:
            stat = MARKET_TO_STAT.get(str(p.get("market") or ""))
            if not stat:
                continue
            rec = boxscores.get(p.get("athlete"))
            if not rec:
                continue
            cat, label = STAT_ACTUAL[stat]
            actual = num(rec.get(f"{cat}.{label}"))
            line, mean, sd = p.get("line"), p.get("post_sim_mean"), p.get("post_sim_std")
            if actual is None or line is None or mean is None or not sd:
                continue
            p_raw = phi((float(mean) - float(line)) / float(sd))
            pairs.append({
                "game": tag, "player": p.get("athlete"), "stat": stat,
                "line": float(line), "mean": float(mean), "sd": float(sd),
                "actual": actual, "p_raw": round(p_raw, 6),
                "y": 1 if actual > float(line) else 0,
            })

    if not pairs:
        print("[pairs] nothing matched")
        return 1

    ys = [r["y"] for r in pairs]
    pr = [r["p_raw"] for r in pairs]
    base = sum(ys) / len(ys)

    best_k, best_ll = 1.0, None
    for i in range(30, 111, 5):
        k = i / 100.0
        v = logloss([0.5 + k * (p - 0.5) for p in pr], ys)
        if best_ll is None or v < best_ll:
            best_k, best_ll = k, v

    # leave-one-game-out stability of k
    games = sorted({r["game"] for r in pairs})
    ks = []
    for g in games:
        tr = [r for r in pairs if r["game"] != g]
        if len(tr) < 40:
            continue
        b = None
        for i in range(30, 111, 5):
            k = i / 100.0
            v = logloss([0.5 + k * (r["p_raw"] - 0.5) for r in tr], [r["y"] for r in tr])
            if b is None or v < b[1]:
                b = (k, v)
        ks.append(b[0])

    raw_brier = sum((p - y) ** 2 for p, y in zip(pr, ys)) / len(ys)
    temp = [0.5 + best_k * (p - 0.5) for p in pr]
    cal_brier = sum((p - y) ** 2 for p, y in zip(temp, ys)) / len(ys)

    doc = {
        "schema": "gse_prop_calibration_pairs_v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "games_used": used,
        "n_pairs": len(pairs),
        "base_rate": round(base, 4),
        "temperature": best_k,
        # The name "temperature" is ambiguous across three conventions that differ
        # by up to 0.27 in probability on these very pairs. This file uses a LINEAR
        # SHRINK toward 0.5, not Kelvin-style logit temperature scaling. Recorded
        # explicitly so a reader cannot silently apply logit(p)/k and sharpen a
        # model that needs softening.
        "temperature_semantics": "linear_center_shrink",
        "temperature_formula": "p_cal = 0.5 + temperature * (p_raw - 0.5)",
        "temperature_logo_median": round(st.median(ks), 4) if ks else None,
        "temperature_logo_range": [min(ks), max(ks)] if ks else None,
        "raw_brier": round(raw_brier, 4),
        "temperature_brier": round(cal_brier, 4),
        "raw_logloss": round(logloss(pr, ys), 4),
        "temperature_logloss": round(best_ll, 4),
        "pairs": pairs,
    }
    PAIRS.write_text(json.dumps(doc, indent=1), encoding="utf-8")

    mp = json.loads(MAP.read_text(encoding="utf-8")) if MAP.is_file() else {"families": {}}
    mp["probability_temperature"] = best_k
    mp["probability_temperature_semantics"] = "linear_center_shrink"
    mp["probability_temperature_formula"] = "p_cal = 0.5 + k * (p_raw - 0.5)"
    mp["calibration_pairs_path"] = str(PAIRS.relative_to(REPO_ROOT))
    mp["calibration_pairs_n"] = len(pairs)
    mp["raw_brier"] = round(raw_brier, 4)
    mp["temperature_brier"] = round(cal_brier, 4)
    mp["generated_at_utc"] = datetime.now(timezone.utc).isoformat()
    MAP.write_text(json.dumps(mp, indent=1), encoding="utf-8")

    print(f"[pairs] games={used} pairs={len(pairs)} base_rate={base:.3f}")
    print(f"[pairs] temperature k={best_k} (LOGO median {st.median(ks) if ks else 'n/a'}, range {min(ks) if ks else '-'}..{max(ks) if ks else '-'})")
    print(f"[pairs] brier raw={raw_brier:.4f} -> temp={cal_brier:.4f} | logloss {logloss(pr, ys):.4f} -> {best_ll:.4f}")
    print(f"[pairs] wrote {PAIRS.relative_to(REPO_ROOT)} and updated {MAP.relative_to(REPO_ROOT)}")
    return 0


def discover_games() -> dict[str, str]:
    """Map dossier tags to ESPN game IDs by matching team abbreviations in boxscores."""
    dossiers = sorted(REPO_ROOT.glob("data/engine/connected_workflow_dossier_*_week*.json"))
    boxscores = {p.stem: p for p in CACHE.glob("*.json")}
    result: dict[str, str] = {}
    for dossier in dossiers:
        stem = dossier.stem
        parts = stem.split("_")
        if len(parts) < 5:
            continue
        # Find "week" index
        week_idx = None
        for i, p in enumerate(parts):
            if p.startswith("week"):
                week_idx = i
                break
        if week_idx is None or week_idx < 4:
            continue
        # Tag parts are between "dossier" (idx 2) and "week"
        tag_parts = parts[3:week_idx]
        if len(tag_parts) < 2:
            continue
        tag = "_".join(tag_parts).lower()
        away_abbr = tag_parts[-2].upper()
        home_abbr = tag_parts[-1].upper()
        for box_id, box_path in boxscores.items():
            try:
                d = json.load(open(box_path))
                header = d.get("header", {})
                comps = header.get("competitions", [{}])
                if comps:
                    comp = comps[0]
                    competitors = comp.get("competitors", [])
                    if len(competitors) >= 2:
                        away_team = competitors[1].get("team", {}).get("abbreviation", "")
                        home_team = competitors[0].get("team", {}).get("abbreviation", "")
                        if away_team == away_abbr and home_team == home_abbr:
                            result[tag] = box_id
                            break
            except Exception:
                continue
    return result


if __name__ == "__main__":
    raise SystemExit(main())
