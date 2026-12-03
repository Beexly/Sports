"""Slate-level ranked boards: every game on the week's NFL slate, one call.

Wiring Order Item 1 & Item 4 (2026-11-29):
  - Reasoning-First architecture: pre-market `ReasoningPrior` is built first per
    game from causal football fundamentals, updated by learned-weight ingested
    signals (`NGS 2026`, `injuries_2026` DNP, ESPN injury digest, cognitive/coach
    deflection), and checked **LAST** at L26 against the de-vigged sportsbook
    moneyline (`market_weight = 0.05`, capped `<= 0.08`).
  - Every candidate with active signals shows `posterior != de_vigged_moneyline`
    with named `signal_contributions`, `kl_vs_market_nats`, and `conformal_band_90`;
    any candidate with zero signal edge carries explicit `"no signal edge - market only"`.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import math  # MUST precede sys.path edits so intelligence/math never shadows stdlib math
from pathlib import Path
import sys

import duckdb

HERE = Path(__file__).resolve().parent
INTELLIGENCE = HERE.parent
REPO_ROOT = INTELLIGENCE.parent
for _p in (str(REPO_ROOT), str(INTELLIGENCE), str(INTELLIGENCE / "qb-behavior" / "src")):
    if _p not in sys.path:
        sys.path.append(_p)

from reasoning import market_priors as mp  # noqa: E402
from reasoning.signals import MarketPrior, collect_game_ingested_signals  # noqa: E402
from reasoning_engine.run_game import _fallback_market_priors_from_games_parquet, reason_game  # noqa: E402

try:
    from reasoning.analyst import build_card, emit_card  # noqa: E402
except Exception:
    build_card = None  # type: ignore[assignment]
    emit_card = None  # type: ignore[assignment]


def _norm_team(abbr: str) -> str:
    u = str(abbr or "").strip().upper()
    return {"LA": "LAR", "JAC": "JAX", "WSH": "WAS", "AZ": "ARI"}.get(u, u)


def _nfl_week_to_period(week: int, season: int = 2026) -> int:
    """NFL week number -> LineStar periodId if in registry for `season` (2026 Weeks 1-6), else raw NFL week."""
    try:
        from reasoning.slate_registry import weeks as _weeks
    except Exception:
        try:
            from slate_registry import weeks as _weeks  # type: ignore
        except Exception:
            return week
    ws = _weeks() or []
    for w in ws:
        if w.get("periodId") == week:
            return week
    prefix = f"week {int(week)}"
    sn_str = str(int(season))
    for w in ws:
        name = str(w.get("name") or "").strip().lower()
        if (name == prefix or name.startswith(prefix + ",") or name.startswith(prefix + " ")) and sn_str in name:
            try:
                return int(w["periodId"])
            except (KeyError, TypeError, ValueError):
                continue
    return week


def _slate_games_from_parquet(season: int, week: int) -> tuple[list[dict], int, int, list[str]]:
    games_pq = REPO_ROOT / "data" / "nflverse" / "pbp" / "w11_w12_live" / "games.parquet"
    if not games_pq.is_file():
        games_pq = REPO_ROOT / "data" / "nflverse" / "schedules_games_through_2026_w10.parquet"
    if not games_pq.is_file():
        raise RuntimeError(f"Neither ESPN nor {games_pq} available for slate resolution")
    rows = duckdb.connect().execute(
        f"""
        SELECT away_team, home_team, away_moneyline, home_moneyline
        FROM read_parquet('{games_pq.as_posix()}')
        WHERE season = {int(season)} AND week = {int(week)}
        ORDER BY gameday, gametime, game_id
        """
    ).fetchall()
    games: list[dict] = []
    active_teams: set[str] = set()
    for at, ht, a_ml, h_ml in rows:
        a_n, h_n = _norm_team(at), _norm_team(ht)
        active_teams.add(a_n)
        active_teams.add(h_n)
        odds = None
        if a_ml is not None and h_ml is not None:
            odds = {
                "provider": {"name": "nflverse-games-parquet-prekick"},
                "moneyline": {
                    "home": {"close": {"odds": str(int(h_ml))}},
                    "away": {"close": {"odds": str(int(a_ml))}},
                },
            }
        games.append({"espn_name": f"{a_n} at {h_n}", "away": a_n, "home": h_n, "odds": odds})
    all_32 = {
        "ARI", "ATL", "BAL", "BUF", "CAR", "CHI", "CIN", "CLE", "DAL", "DEN", "DET", "GB",
        "HOU", "IND", "JAX", "KC", "LAC", "LAR", "LV", "MIA", "MIN", "NE", "NO", "NYG",
        "NYJ", "PHI", "PIT", "SEA", "SF", "TB", "TEN", "WAS",
    }
    byes = sorted(all_32 - active_teams) if games else []
    return games, int(week), int(season), byes


def slate_games(
    sport: str = "football/nfl",
    query: str = "",
    fallback_season: int = 2026,
    fallback_week: int = 12,
) -> tuple[list[dict], int, int, list[str]]:
    payload = None
    for base in mp.BASES:
        try:
            payload = mp._fetch(base.format(sport=sport) + query)
            break
        except Exception:
            continue
    if payload is None:
        return _slate_games_from_parquet(fallback_season, fallback_week)

    week = int(((payload.get("week") or {}).get("number")) or fallback_week)
    season = int(((payload.get("season") or {}).get("year")) or fallback_season)
    byes = [
        _norm_team(t.get("abbreviation") or "")
        for t in ((payload.get("week") or {}).get("teamsOnBye") or [])
    ]
    games: list[dict] = []
    for ev in payload.get("events", []):
        comps = ev.get("competitions", []) or []
        if not comps:
            continue
        comp = comps[0]
        o = (comp.get("odds") or [None])[0]
        competitors = comp.get("competitors") or []
        away = home = ""
        for c in competitors:
            ab = _norm_team(((c.get("team") or {}).get("abbreviation")) or "")
            if c.get("homeAway") == "home":
                home = ab
            else:
                away = ab
        games.append({"espn_name": ev.get("name") or "", "away": away, "home": home, "odds": o})
    if not games:
        return _slate_games_from_parquet(season, week)
    return games, week, season, byes


def priors_for_game(
    odds: dict | None,
    away: str,
    home: str,
    season: int = 2026,
    week: int = 12,
) -> tuple[list[MarketPrior], list[str]]:
    gaps: list[str] = []
    if odds:
        ml = odds.get("moneyline") or {}

        def _amer(obj: dict):
            for k in ("close", "open", "current"):
                raw = (obj.get(k) or {}).get("odds")
                if raw in (None, ""):
                    continue
                try:
                    return float(raw)
                except (TypeError, ValueError):
                    continue
            return None

        h, a = _amer(ml.get("home") or {}), _amer(ml.get("away") or {})
        if h and a:
            try:
                fa, fb, s = mp.devig_two_way(h, a)
                src = (odds.get("provider") or {}).get("name") or "espn-inline"
                return (
                    [
                        MarketPrior(
                            hypothesis=f"{away}@{home} home win",
                            prior=fa,
                            source=f"espn-inline {src} {h:+.0f}/{a:+.0f} de-vig",
                            note=f"booksum {s:.4f}",
                        ),
                        MarketPrior(
                            hypothesis=f"{away}@{home} away win",
                            prior=fb,
                            source=f"espn-inline {src} {h:+.0f}/{a:+.0f} de-vig",
                            note=f"booksum {s:.4f}",
                        ),
                    ],
                    gaps,
                )
            except ValueError as exc:
                gaps.append(f"market priors: ESPN de-vig failed ({exc})")

    # Fallback to archived pre-kickoff moneyline in games.parquet when ESPN omits started/completed games
    fb = _fallback_market_priors_from_games_parquet(home=home, away=away, season=season, week=week)
    if fb:
        return fb, gaps
    return [], gaps + ["market priors: no odds row on the slate event or games.parquet"]


def run_slate(
    sport: str = "football/nfl",
    query: str = "",
    week: int | None = None,
    season: int | None = None,
    write_cards_to_disk: bool = False,
) -> dict:
    req_wk = int(week) if week else 12
    req_sn = int(season) if season else 2026
    games, slate_week, slate_season, byes = slate_games(
        sport, query, fallback_season=req_sn, fallback_week=req_wk
    )
    wk = int(week) if week else slate_week
    gaps: list[str] = []
    if season:
        sn = int(season)
    elif slate_season:
        sn = slate_season
    else:
        sn = 2026
        gaps.append("season: not carried by the ESPN payload; defaulted to 2026")

    now = datetime.now(timezone.utc).isoformat()
    out_games = []
    cards = 0
    for g in games:
        home_ab = g["home"] or "?"
        away_ab = g["away"] or "?"
        priors, pgaps = priors_for_game(g["odds"], away_ab, home_ab, season=sn, week=wk)
        ing_sigs = (
            collect_game_ingested_signals(home=home_ab, away=away_ab, season=sn, week=wk)
            if home_ab != "?" and away_ab != "?"
            else []
        )
        doc = reason_game(
            home=home_ab,
            away=away_ab,
            week=wk,
            season=sn,
            market_priors=priors or None,
            ingested_signals=ing_sigs,
        )
        doc["away"] = away_ab
        doc["home"] = home_ab
        doc["matchup"] = f"{away_ab}@{home_ab}"
        doc["gaps"].extend(pgaps)

        if home_ab != "?" and away_ab != "?":
            try:
                period_id = _nfl_week_to_period(wk, season=sn)
                today_iso = datetime.now(timezone.utc).date().isoformat()
                if write_cards_to_disk and emit_card is not None:
                    card_path, card_meta = emit_card(home_ab, away_ab, date=today_iso, week=period_id)
                    doc["analyst_card"] = {
                        "path": str(card_path),
                        "thesis": card_meta["thesis"],
                        "conviction": card_meta["conviction"],
                        "domains": card_meta["domains"],
                        "facts": card_meta["facts"],
                    }
                    cards += 1
                elif build_card is not None:
                    _, card_meta = build_card(home_ab, away_ab, date=today_iso, week=period_id)
                    doc["analyst_card"] = {
                        "mode": "in_memory_verified",
                        "thesis": card_meta["thesis"],
                        "conviction": card_meta["conviction"],
                        "domains": card_meta["domains"],
                        "facts": card_meta["facts"],
                    }
                    cards += 1
            except Exception as exc:
                doc["gaps"].append(f"analyst card: failed ({type(exc).__name__}: {exc})")
        out_games.append(doc)

    return {
        "generated_utc": now,
        "sport": sport,
        "week": wk,
        "season": sn,
        "update_architecture": "reasoning_first_prior_then_learned_cv_signals_then_L26_market_last_w0.05_cap0.08",
        "byes": [b for b in byes if b],
        "games_requested": len(games),
        "cards_emitted": cards,
        "games": out_games,
        "gaps": gaps,
        "note": "every game reasoned first from causal fundamentals + learned-weight signals; market enters LAST at w=0.05 (cap <= 0.08)",
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sport", default="football/nfl")
    ap.add_argument("--date", default="", help="YYYYMMDD slate date param for ESPN (one day only)")
    ap.add_argument("--week", type=int, default=12, help="NFL week number (default: 12)")
    ap.add_argument("--season", type=int, default=2026, help="NFL season (default: 2026)")
    ap.add_argument("--emit-cards", action="store_true", help="Also write markdown analyst cards to disk")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    if args.date:
        query = f"?dates={args.date}"
    elif args.week:
        query = f"?week={args.week}&seasontype=2"
    else:
        query = ""

    board = run_slate(
        args.sport,
        query,
        week=args.week,
        season=args.season,
        write_cards_to_disk=bool(args.emit_cards),
    )
    out_path = args.out or str(HERE / "traces" / f"slate-board-{datetime.now(timezone.utc).date().isoformat()}.json")
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(board, f, indent=1, default=str)

    ranked = sum(1 for g in board["games"] if (g.get("ranked_board") or {}).get("candidates"))
    posterior = sum(1 for g in board["games"] if (g.get("ranked_board") or {}).get("bayes_updates"))
    print(f"games: {board['games_requested']} | boards: {ranked} | cards: {board.get('cards_emitted', 0)} | posteriors: {posterior} -> {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
