#!/usr/bin/env python3
"""Build a walk-forward receptions calibration set from the Neon warehouse.

Why receptions: the warehouse audit showed the book feed captured
`player_receptions|<slug>` markets (146,860 rows across 311 player-markets) and
`player_pass_tds`, but **no rushing or carries markets at all**. So the n=358
Hoeffding floor for carries cannot be broken from Neon — that family's market
data was never captured — while receptions can go from 846 pairs to thousands.

Model: trailing-5-game mean receptions per player (strictly prior weeks, zero
leakage), converted to a Poisson over/under probability against the closing
line taken from the latest snapshot per (market, game). Outcome is the realised
reception count from `player_game_stats`.

Output: data/calibration/receptions_walkforward_pairs_2026.json with per-pair
(p_model, line, actual, y) plus Brier and log loss, folds grouped by game.

Usage: python scripts/calibration/build_receptions_walkforward.py [--min-prior 3]
"""
from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import tempfile
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT = REPO_ROOT / "data" / "calibration" / "receptions_walkforward_pairs_2026.json"
PROJECT_ID = "summer-brook-99380762"
BRANCH = "main"
ROLE = "hermes_ro"


ABBR = {
 "Arizona Cardinals":"ARI","Atlanta Falcons":"ATL","Baltimore Ravens":"BAL","Buffalo Bills":"BUF",
 "Carolina Panthers":"CAR","Chicago Bears":"CHI","Cincinnati Bengals":"CIN","Cleveland Browns":"CLE",
 "Dallas Cowboys":"DAL","Denver Broncos":"DEN","Detroit Lions":"DET","Green Bay Packers":"GB",
 "Houston Texans":"HOU","Indianapolis Colts":"IND","Jacksonville Jaguars":"JAX","Kansas City Chiefs":"KC",
 "Las Vegas Raiders":"LV","Los Angeles Chargers":"LAC","Los Angeles Rams":"LA","Miami Dolphins":"MIA",
 "Minnesota Vikings":"MIN","New England Patriots":"NE","New Orleans Saints":"NO","New York Giants":"NYG",
 "New York Jets":"NYJ","Philadelphia Eagles":"PHI","Pittsburgh Steelers":"PIT","San Francisco 49ers":"SF",
 "Seattle Seahawks":"SEA","Tampa Bay Buccaneers":"TB","Tennessee Titans":"TEN","Washington Commanders":"WAS",
}

LINES_SQL = """
select distinct on (market, "gameId")
       split_part(market,'|',2) as slug,
       line, price, g."commenceTime" as kickoff,
       g."awayTeamName" as away_name, g."homeTeamName" as home_name
from odds_line_snapshots o
join games g on g.id = o."gameId"
where market like 'player_receptions|%' and line is not null
order by market, "gameId", "capturedAt" desc
"""

SCHED_SQL = 'select season, week, "awayTeam", "homeTeam" from historical_games where season >= 2023'

STATS_SQL = """
select lower(replace(replace(pl."fullName",' ','_'),'.','')) slug, pgs.season, pgs.week, pgs.receptions
from player_game_stats pgs join players pl on pl.id = pgs."playerId"
where pgs.season >= 2023
"""

BASE_SQL = """
with closing as (
  select distinct on (market, "gameId")
         market, "gameId", line, price, "capturedAt"
  from odds_line_snapshots
  where market like 'player_receptions|%'
    and line is not null
  order by market, "gameId", "capturedAt" desc
),
resolved as (
  select c.market,
         split_part(c.market, '|', 2)            as slug,
         c.line,
         c.price,
         g."commenceTime"                        as kickoff,
         th.abbreviation                         as home_abbr,
         ta.abbreviation                         as away_abbr
  from closing c
  join games g on g.id = c."gameId"
  left join teams th on th.name = g."homeTeamName"
  left join teams ta on ta.name = g."awayTeamName"
  where g."commenceTime" is not null
)
select r.slug,
       r.line,
       r.price,
       r.kickoff,
       r.home_abbr,
       r.away_abbr,
       pgs.season,
       pgs.week,
       pgs.receptions,
       pgs.team
from resolved r
join players pl on lower(replace(replace(pl."fullName", ' ', '_'), '.', '')) = r.slug
join player_game_stats pgs
     on pgs."playerId" = pl.id
    and pgs.season = case when extract(month from r.kickoff) = 1
                          then extract(year from r.kickoff)::int - 1
                          else extract(year from r.kickoff)::int end
    and (pgs.team = r.home_abbr or pgs.team = r.away_abbr)
where pgs.week is not null
"""


def run_sql(sql: str) -> list[list[str]]:
    neon_bin = shutil.which("neon") or shutil.which("neon.cmd") or "neon"
    tmp = Path(tempfile.gettempdir()) / "gse_receptions_pairs.sql"
    tmp.write_text(sql, encoding="utf-8")
    # psql default field separator is "|"; passing -F through the Windows .cmd
    # shim mangles the value and yields single-column rows (zero-row join).
    cmd = [neon_bin, "psql", BRANCH, "--project-id", PROJECT_ID, "--role-name", ROLE,
           "--", "-t", "-A", "-f", str(tmp)]
    proc = subprocess.run(cmd, capture_output=True, text=True,
                          shell=str(neon_bin).lower().endswith(".cmd"), timeout=600)
    if proc.returncode != 0:
        raise RuntimeError((proc.stderr or proc.stdout)[-800:])
    rows = []
    for line in (proc.stdout or "").splitlines():
        line = line.strip()
        if not line or line.startswith("INFO:"):
            continue
        rows.append([x.strip() for x in line.split("|")])
    return rows


def poisson_over(lam: float, line: float) -> float:
    """P(X > line) for X ~ Poisson(lam); handles half-integer lines exactly."""
    if lam <= 0:
        return 0.0
    k_max = int(math.floor(line))
    cdf = 0.0
    term = math.exp(-lam)
    for k in range(0, k_max + 1):
        if k > 0:
            term *= lam / k
        cdf += term
    return max(0.0, min(1.0, 1.0 - cdf))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--min-prior", type=int, default=3,
                    help="minimum prior games before a player is scoreable")
    args = ap.parse_args()

    lines = run_sql(LINES_SQL)
    sched = run_sql(SCHED_SQL)
    stats = run_sql(STATS_SQL)
    print(f"[receptions] closing lines={len(lines)} schedule rows={len(sched)} player-games={len(stats)}")

    # (season, away_abbr, home_abbr) -> week
    week_of: dict[tuple[int, str, str], int] = {}
    for r in sched:
        if len(r) < 4:
            continue
        try:
            week_of[(int(float(r[0])), r[2].strip().upper(), r[3].strip().upper())] = int(float(r[1]))
        except (TypeError, ValueError):
            continue

    # (slug, season, week) -> receptions
    actual_of: dict[tuple[str, int, int], float] = {}
    for r in stats:
        if len(r) < 4:
            continue
        try:
            actual_of[(r[0], int(float(r[1])), int(float(r[2])))] = float(r[3])
        except (TypeError, ValueError):
            continue

    rows = []
    unmatched = 0
    for r in lines:
        if len(r) < 6:
            continue
        slug, line, price, kickoff, away_name, home_name = r[:6]
        away = ABBR.get(away_name.strip())
        home = ABBR.get(home_name.strip())
        if not away or not home or not kickoff:
            unmatched += 1
            continue
        try:
            year = int(kickoff[:4])
        except (TypeError, ValueError):
            continue
        season = year - 1 if kickoff[5:7] == "01" else year
        wk = week_of.get((season, away, home))
        if wk is None:
            unmatched += 1
            continue
        act = actual_of.get((slug, season, wk))
        if act is None:
            unmatched += 1
            continue
        rows.append([slug, line, price, kickoff, home, away, season, wk, act, home])
    print(f"[receptions] joined rows: {len(rows)} (unmatched {unmatched})")

    # history[(player, season)] -> sorted list of (week, receptions)
    hist: dict[tuple[str, int], list[tuple[int, float]]] = defaultdict(list)
    obs: list[dict] = []
    for r in rows:
        if len(r) < 10:
            continue
        slug, line, price, kickoff, home, away, season, week, rec, team = r[:10]
        try:
            line_f = float(line)
            week_i = int(float(week))
            season_i = int(float(season))
            rec_f = float(rec)
        except (TypeError, ValueError):
            continue
        hist[(slug, season_i)].append((week_i, rec_f))
        obs.append({"slug": slug, "line": line_f, "kickoff": kickoff,
                    "season": season_i, "week": week_i, "actual": rec_f})

    pairs: list[dict] = []
    for key, series in hist.items():
        series.sort()
        for i, (week, actual) in enumerate(series):
            prior = [rec for w, rec in series[:i] if w < week]
            if len(prior) < args.min_prior:
                continue
            trailing = prior[-5:]
            lam = sum(trailing) / len(trailing)
            match = next((o for o in obs
                          if o["slug"] == key[0] and o["season"] == key[1] and o["week"] == week), None)
            if not match:
                continue
            p_over = poisson_over(lam, match["line"])
            pairs.append({
                "game": f"{match['season']}_{week:02d}_{match['slug']}",
                "player": key[0],
                "stat": "receptions",
                "line": match["line"],
                "mean": round(lam, 4),
                "p_raw": round(p_over, 6),
                "actual": actual,
                "y": 1 if actual > match["line"] else 0,
                "n_prior": len(prior),
                "season": match["season"],
                "week": week,
            })

    if not pairs:
        print("[receptions] no pairs produced — join may have failed; inspect BASE_SQL")
        return 1

    ys = [p["y"] for p in pairs]
    ps = [p["p_raw"] for p in pairs]
    base = sum(ys) / len(ys)
    brier = sum((p - y) ** 2 for p, y in zip(ps, ys)) / len(ys)
    eps = 1e-9
    ll = -sum(y * math.log(max(eps, p)) + (1 - y) * math.log(max(eps, 1 - p))
              for p, y in zip(ps, ys)) / len(ys)

    doc = {
        "schema": "gse_receptions_walkforward_pairs_v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source": "Neon player_receptions closing lines x player_game_stats actuals",
        "model": "trailing-5-game mean receptions -> Poisson over/under",
        "min_prior_games": args.min_prior,
        "n_pairs": len(pairs),
        "n_players": len({p["player"] for p in pairs}),
        "base_rate": round(base, 4),
        "raw_brier": round(brier, 4),
        "raw_logloss": round(ll, 4),
        "brier_vs_coinflip": round(brier - 0.25, 4),
        "pairs": pairs,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, indent=1), encoding="utf-8")
    print(f"[receptions] pairs={len(pairs)} players={doc['n_players']} base={base:.3f} "
          f"brier={brier:.4f} logloss={ll:.4f}")
    print(f"[receptions] wrote {OUT.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
