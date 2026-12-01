#!/usr/bin/env python3
"""Settle committed kicker prop lines (dossiers) against committed ESPN boxscores."""
from __future__ import annotations

import glob
import json
import os
import re
from collections import Counter, defaultdict

NORM = {
    "WSH": "WAS", "WAS": "WAS", "LA": "LAR", "LAR": "LAR", "STL": "LAR", "SL": "LAR",
    "JAC": "JAX", "JAX": "JAX", "OAK": "LV", "LV": "LV", "SD": "LAC", "LAC": "LAC",
    "ARZ": "ARI", "ARI": "ARI", "BLT": "BAL", "BAL": "BAL", "CLV": "CLE", "CLE": "CLE",
    "HST": "HOU", "HOU": "HOU",
}

FAMILY = {
    "Total Field Goals Made (incl. overtime)": "fg_made",
    "Total Extra Points Made (incl. overtime)": "xp_made",
    "Total Kicking Points (incl. overtime)": "kicking_points",
}


def norm_team(t):
    t = str(t or "").strip().upper()
    return NORM.get(t, t)


def load_boxscores():
    out = {}
    for p in sorted(glob.glob("/tmp/bs/*.json")):
        d = json.load(open(p))
        hdr = d.get("header") or {}
        comp = (hdr.get("competitions") or [{}])[0]
        week = hdr.get("week")
        season = (hdr.get("season") or {}).get("year")
        status = ((comp.get("status") or {}).get("type") or {})
        teams = [norm_team((c.get("team") or {}).get("abbreviation")) for c in (comp.get("competitors") or [])]
        if len(teams) != 2:
            continue
        key = (int(week) if week is not None else None, frozenset(teams))
        kick = {}
        for team_blk in ((d.get("boxscore") or {}).get("players") or []):
            ab = norm_team((team_blk.get("team") or {}).get("abbreviation"))
            for g in (team_blk.get("statistics") or []):
                if g.get("name") != "kicking":
                    continue
                labels = g.get("labels") or []
                for a in (g.get("athletes") or []):
                    rec = dict(zip(labels, a.get("stats") or []))
                    kick.setdefault(ab, []).append({
                        "athlete": (a.get("athlete") or {}).get("displayName"),
                        "fg": rec.get("FG"), "pct": rec.get("PCT"), "long": rec.get("LONG"),
                        "xp": rec.get("XP"), "pts": rec.get("PTS"),
                    })
        out[key] = {"game_id": os.path.basename(p)[:-5], "week": week, "season": season,
                    "completed": status.get("completed"), "status": status.get("detail"),
                    "date": comp.get("date"), "teams": teams, "kicking": kick}
    return out


def parse_made(s):
    if s is None:
        return None
    m = re.match(r"^\s*(\d+)\s*/\s*(\d+)\s*$", str(s))
    if m:
        return int(m.group(1))
    try:
        return int(float(str(s)))
    except (TypeError, ValueError):
        return None


def actual_for(fam, row):
    if fam == "fg_made":
        return parse_made(row.get("fg"))
    if fam == "xp_made":
        return parse_made(row.get("xp"))
    if fam == "kicking_points":
        try:
            return int(float(row.get("pts")))
        except (TypeError, ValueError):
            return None
    return None


def main():
    games = load_boxscores()
    by_pair = defaultdict(list)
    for (wk, pair), g in games.items():
        by_pair[(wk, pair)].append(g)

    obs, unmatched = [], []
    for p in sorted(glob.glob("/tmp/dos/*.json")):
        d = json.load(open(p))
        week = d.get("week")
        matchup = str(d.get("matchup") or "")
        mt = re.findall(r"[A-Z]{2,3}", matchup)
        if len(mt) < 2:
            unmatched.append({"file": os.path.basename(p), "reason": "no matchup teams"})
            continue
        pair = frozenset({norm_team(mt[0]), norm_team(mt[1])})
        cands = by_pair.get((int(week), pair)) if week is not None else None
        if not cands:
            unmatched.append({"file": os.path.basename(p), "reason": f"no boxscore week={week} pair={sorted(pair)}"})
            continue
        g = cands[0]
        gate = d.get("stage5_360_conjunction_gate_and_call_sheet") or {}
        for e in (gate.get("core_prop_evaluations") or []):
            market = str(e.get("market") or "")
            fam = FAMILY.get(market)
            if fam is None:
                continue
            team = norm_team(e.get("team"))
            athlete = e.get("athlete")
            rows = (g.get("kicking") or {}).get(team) or []
            match = None
            for r in rows:
                if r.get("athlete") == athlete:
                    match = r
                    break
            if match is None and len(rows) == 1:
                match = rows[0]
            if match is None:
                unmatched.append({"file": os.path.basename(p), "reason": f"no kicker row {athlete}/{team}"})
                continue
            actual = actual_for(fam, match)
            line, p_over = e.get("line"), e.get("model_prob_over")
            if actual is None or line is None or p_over is None:
                unmatched.append({"file": os.path.basename(p), "reason": f"missing actual/line/p {athlete} {fam}"})
                continue
            obs.append({"family": fam, "week": int(week), "game_id": g["game_id"],
                        "file": os.path.basename(p), "matchup": matchup, "athlete": athlete,
                        "team": team, "line": float(line), "actual": int(actual),
                        "p_over": float(p_over), "y_over": 1 if actual > float(line) else 0,
                        "raw_stat": {"fg": match.get("fg"), "xp": match.get("xp"), "pts": match.get("pts")}})

    by_fam_week = Counter((o["family"], o["week"]) for o in obs)
    by_fam = Counter(o["family"] for o in obs)
    summary = {
        "n_games_with_boxscore": len(games),
        "n_observations_total": len(obs),
        "n_by_family": dict(sorted(by_fam.items())),
        "n_by_family_week": {f"{k[0]}@w{k[1]}": v for k, v in sorted(by_fam_week.items())},
        "unmatched": unmatched,
        "observations": obs,
    }
    os.makedirs("/opt/data/work/findings", exist_ok=True)
    with open("/opt/data/work/findings/kicker_oos.json", "w") as fh:
        json.dump(summary, fh, indent=1)
    print(json.dumps({k: v for k, v in summary.items() if k != "observations"}, indent=1))


if __name__ == "__main__":
    main()
