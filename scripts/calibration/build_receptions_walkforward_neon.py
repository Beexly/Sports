#!/usr/bin/env python3
"""Build walk-forward receptions calibration pairs from the Neon warehouse.

Fills the gap the local 9-pair builder could not: the warehouse holds
146,860 the-odds-api `player_receptions` snapshots (56 games, 2026-08-22..
2026-10-13) that were never joined to outcomes. Join path:

  odds_line_snapshots.gameId  -> games.id            (provider event -> internal)
  games.{home,away}TeamName   -> nflverse team codes  (date/week bridge)
  market slug                 -> players.fullName     -> players.id
  players.id + season + week  -> player_game_stats.receptions

Carries / rushing-yards props are NOT in this warehouse (0 rows), so this
builder is deliberately receptions-only. Zero future leakage: a pair is
emitted only when the outcome game is already settled, and `prior_games`
counts strictly earlier weeks for that player.
"""
from __future__ import annotations

import json
import math
import shutil
import subprocess
import tempfile
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

REPO = Path(__file__).resolve().parents[2]
BRANCH = "main"
PROJECT_ID = "summer-brook-99380762"
ROLE = "hermes_ro"

NFL_NAMES = {
    "Atlanta Falcons": "ATL", "Baltimore Ravens": "BAL", "Buffalo Bills": "BUF",
    "Carolina Panthers": "CAR", "Chicago Bears": "CHI", "Cincinnati Bengals": "CIN",
    "Cleveland Browns": "CLE", "Dallas Cowboys": "DAL", "Denver Broncos": "DEN",
    "Detroit Lions": "DET", "Green Bay Packers": "GB", "Houston Texans": "HOU",
    "Indianapolis Colts": "IND", "Jacksonville Jaguars": "JAX", "Kansas City Chiefs": "KC",
    "Los Angeles Chargers": "LAC", "Los Angeles Rams": "LAR", "Miami Dolphins": "MIA",
    "Minnesota Vikings": "MIN", "New England Patriots": "NE", "New Orleans Saints": "NO",
    "New York Giants": "NYG", "New York Jets": "NYJ", "Philadelphia Eagles": "PHI",
    "Pittsburgh Steelers": "PIT", "San Francisco 49ers": "SF", "Seattle Seahawks": "SEA",
    "Tampa Bay Buccaneers": "TB", "Tennessee Titans": "TEN", "Washington Commanders": "WAS",
}


def run_sql(sql: str) -> list[list[str]]:
    neon_bin = shutil.which("neon") or shutil.which("neon.cmd") or "neon"
    tmp = Path(tempfile.gettempdir()) / "gse_rec_neon_pairs.sql"
    tmp.write_text(sql, encoding="utf-8")
    cmd = [neon_bin, "psql", BRANCH, "--project-id", PROJECT_ID, "--role-name", ROLE,
           "--", "-f", str(tmp)]
    proc = subprocess.run(cmd, capture_output=True, text=True,
                          shell=str(neon_bin).lower().endswith(".cmd"), timeout=600)
    if proc.returncode != 0:
        raise RuntimeError((proc.stderr or proc.stdout)[-1000:])
    rows = []
    for line in (proc.stdout or "").splitlines():
        s = line.strip()
        if (not s or s.startswith("INFO:") or set(s) <= set("- ")
                or s.lower().startswith(("error:", "insert", "select ", " rows)"))):
            continue
        if " | " in s or "|" in s:
            rows.append([x.strip() for x in s.split("|")])
    return rows


def table(cols: list[str], rows: list[list[str]]) -> pd.DataFrame:
    clean = [r for r in rows if len(r) == len(cols)]
    return pd.DataFrame(clean, columns=cols)


def main() -> int:
    # 1. CLOSE receptions over/under lines.
    lines = table(
        ["game_id", "slug", "side", "line", "price"],
        run_sql("""SELECT "gameId", split_part(market,'|',2) AS slug, side, line, price
FROM public.odds_line_snapshots
WHERE market ILIKE 'player_receptions|%' AND phase='CLOSE'
  AND side IN ('over','under');"""),
    )
    for c in ("line", "price"):
        lines[c] = pd.to_numeric(lines[c], errors="coerce")
    lines = lines.dropna(subset=["line"])

    # 2. game names for week bridge.
    games = table(
        ["id", "home", "away"],
        run_sql("""SELECT id, "homeTeamName", "awayTeamName" FROM public.games
WHERE id IN (SELECT DISTINCT "gameId" FROM public.odds_line_snapshots
             WHERE market ILIKE 'player_receptions|%' AND phase='CLOSE');"""),
    )
    games["home_code"] = games["home"].map(NFL_NAMES)
    games["away_code"] = games["away"].map(NFL_NAMES)
    games = games.dropna(subset=["home_code", "away_code"])  # drops college games

    # 3. players slug bridge.
    players = table(
        ["player_id", "full_name"],
        run_sql('SELECT id, "fullName" FROM public.players;'),
    )
    players["slug"] = players["full_name"].str.lower().str.replace(" ", "_", regex=False)
    players = players.drop_duplicates("slug")

    # 4. settled 2026 outcomes.
    outcomes = table(
        ["player_id", "week", "receptions"],
        run_sql("""SELECT "playerId", week, receptions FROM public.player_game_stats
WHERE season=2026 AND week IS NOT NULL AND receptions IS NOT NULL;"""),
    )
    outcomes["week"] = pd.to_numeric(outcomes["week"], errors="coerce")
    outcomes["receptions"] = pd.to_numeric(outcomes["receptions"], errors="coerce")
    outcomes = outcomes.dropna()

    # 5. nflverse schedule -> (home, away, week) for season 2026 regular games.
    sched = pq.read_table(
        REPO / "data/nflverse/schedules_games_through_2026_w10.parquet",
        filters=[("season", "=", 2026), ("game_type", "=", "REG")],
    ).to_pandas()
    week_by_match = {}
    for h, a, w in zip(sched["home_team"], sched["away_team"], sched["week"]):
        week_by_match[(h, a)] = int(w)
    games["week"] = [week_by_match.get((h, a)) for h, a in zip(games["home_code"], games["away_code"])]
    games = games.dropna(subset=["week"])
    games["week"] = games["week"].astype(int)

    # 6. Join: lines -> games(week) -> players -> outcomes.
    df = (lines.merge(games[["id", "week"]], left_on="game_id", right_on="id", how="inner")
               .merge(players[["slug", "player_id"]], on="slug", how="inner")
               .merge(outcomes, on=["player_id", "week"], how="inner"))
    if df.empty:
        print("NO PAIRS: joins produced zero rows")
        return 2

    # Dedupe to one over + one under per (game, player, line): latest CLOSE snapshot.
    df = df.sort_values(["game_id", "slug", "line", "side"]).drop_duplicates(
        ["game_id", "slug", "line", "side"], keep="last")

    # Each (game, player, line) -> one scored pair using the over price's implied p.
    over = df[df["side"] == "over"].copy()
    under = df[df["side"] == "under"][["game_id", "slug", "line", "price"]].rename(
        columns={"price": "under_price"})
    over = over.merge(under, on=["game_id", "slug", "line"], how="left")
    over["y"] = (over["receptions"] > over["line"]).astype(int)
    over["push"] = (over["receptions"] == over["line"]).astype(int)

    # Walk-forward prior-game count: count ALL settled games the player had in
    # strictly earlier weeks (not just weeks that happened to carry a prop),
    # so the fold is by game and leaks no future outcome.
    prior = (outcomes.groupby(["player_id", "week"]).size().reset_index(name="n"))
    prior = prior.sort_values(["player_id", "week"])
    prior["prior_games"] = prior.groupby("player_id")["n"].cumsum() - prior["n"]
    over = over.merge(prior[["player_id", "week", "prior_games"]], on=["player_id", "week"], how="left")

    pairs = []
    for r in over.itertuples(index=False):
        pairs.append({
            "family": "receptions", "game_id": r.game_id, "player_id": r.player_id,
            "player": r.slug, "week": int(r.week), "line": float(r.line),
            "over_price": None if pd.isna(r.price) else float(r.price),
            "under_price": None if pd.isna(getattr(r, "under_price", float("nan"))) else float(r.under_price),
            "y": int(r.y), "push": int(r.push), "actual": float(r.receptions),
            "prior_games": int(r.prior_games) if not pd.isna(r.prior_games) else 0,
        })

    out = REPO / "data/calibration/receptions_walkforward_neon_pairs_2026.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "source": "neon.public.odds_line_snapshots + player_game_stats",
        "citation": "warehouse audit 2026-11-30; 146,860 receptions snapshots / 56 games",
        "walk_forward": "folded by game week; prior_games counts strictly earlier weeks",
        "n_pairs": len(pairs),
        "n_nfl_prop_games": int(games["id"].nunique()),
        "weeks": sorted(over["week"].unique().tolist()),
        "pairs": pairs,
    }
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    n358 = sum(1 for p in pairs if p["prior_games"] >= 3)
    print(f"pairs={len(pairs)} nfl_prop_games={payload['n_nfl_prop_games']} "
          f"weeks={payload['weeks']} walk_forward_ge3={n358}")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
