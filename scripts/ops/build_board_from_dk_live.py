#!/usr/bin/env python3
"""Build an engine-valid board from the LIVE DraftKings snapshot.

The board the workflow was reading (`week12_*_dk_full_board_2026_11_06.json`) is
a three-week-old line snapshot with `has_price: false` on every row. That is why
props came back UNPRICED and why the evaluated lines were stale. DK's live
snapshot (`refresh_live_dk_odds_and_props.py`) carries current lines AND two
sided prices for 39 market families, including 1Q/2Q/3Q/4Q, 1H, team totals,
kickers and IDP.

This converts one live event into the `gse_slate_full_board_v2` shape that
Stage 5 consumes.

Usage:
  python scripts/ops/build_board_from_dk_live.py --away LV --home CLE --week 12
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DK_LIVE = REPO_ROOT / "data" / "engine" / "live_dk_odds_and_props_latest.json"

MARKET_MAP = {
    "Rushing Yards": "Total Rushing Yards (incl. overtime)",
    "Rushing Attempts": "Total Carries (incl. overtime)",
    "Receiving Yards": "Total Receiving Yards (incl. overtime)",
    "Receptions": "Total Receptions (incl. overtime)",
    "Passing Yards": "Total Passing Yards (incl. overtime)",
    "Pass Completions": "Total Pass Completions (incl. overtime)",
    "Passing TDs": "Total Passing Touchdowns (incl. overtime)",
    "Rush + Rec Yards": "Total Rushing Plus Receiving Yards (incl. overtime)",
    "Total Passing Attempts (incl. overtime)": "Total Passing Attempts (incl. overtime)",
    "Total Passing Interceptions (incl. overtime)": "Total Passing Interceptions (incl. overtime)",
    "Total Field Goals Made (incl. overtime)": "Total Field Goals Made (incl. overtime)",
    "Total Extra Points Made (incl. overtime)": "Total Extra Points Made (incl. overtime)",
    "Total Kicking Points (incl. overtime)": "Total Kicking Points (incl. overtime)",
    "Total Tackles (incl. overtime)": "Total Tackles (incl. overtime)",
    "Total Assists (incl. overtime)": "Total Assists (incl. overtime)",
    "Total Tackles Plus Assists (incl. overtime)": "Total Tackles Plus Assists (incl. overtime)",
    "Total Sacks (incl. overtime)": "Total Sacks (incl. overtime)",
    "Longest Reception (incl. overtime)": "Longest Reception (incl. overtime)",
    "Longest Rush (incl. overtime)": "Longest Rush (incl. overtime)",
    "Longest Passing Completion (incl. overtime)": "Longest Passing Completion (incl. overtime)",
    "1st Half Total Passing Yards": "1st Half Total Passing Yards",
    "1st Half Total Receiving Yards": "1st Half Total Receiving Yards",
    "1st Half Total Rushing Yards": "1st Half Total Rushing Yards",
    "1st Quarter Total Passing Yards": "1st Quarter Total Passing Yards",
    "1st Quarter Total Receiving Yards": "1st Quarter Total Receiving Yards",
    "1st Quarter Total Rushing Yards": "1st Quarter Total Rushing Yards",
}


def to_odds(raw) -> int | None:
    if raw is None or raw == "":
        return None
    try:
        return int(round(float(raw)))
    except (TypeError, ValueError):
        return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--away", required=True)
    ap.add_argument("--home", required=True)
    ap.add_argument("--week", type=int, default=12)
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    doc = json.loads(DK_LIVE.read_text(encoding="utf-8"))
    ev = None
    for e in doc.get("events") or []:
        if e.get("away_abbr") == args.away and e.get("home_abbr") == args.home:
            ev = e
            break
    if ev is None:
        print(f"[dk-board] {args.away}@{args.home} not in {DK_LIVE.name}")
        return 1

    props = []
    unpriced = 0
    for p in ev.get("props") or []:
        over, under = to_odds(p.get("over_odds")), to_odds(p.get("under_odds"))
        if over is None or under is None:
            unpriced += 1
            continue
        market = MARKET_MAP.get(p.get("market"), p.get("market"))
        props.append({
            "athlete": p.get("player_name"),
            "athlete_id": p.get("player_id"),
            "position": p.get("position"),
            "team": args.away if p.get("player_name") else None,
            "market": market,
            "line": p.get("line"),
            "open_line": p.get("open_line"),
            "over_american": over,
            "under_american": under,
            "has_price": True,
            "last_updated": p.get("last_updated"),
        })

    board = {
        "schema": "gse_slate_full_board_v2",
        "fetched_at_utc": doc.get("fetched_at_utc") or datetime.now(timezone.utc).isoformat(),
        "event": {
            "matchup": f"{args.away} @ {args.home}",
            "away": args.away,
            "home": args.home,
            "week": args.week,
            "kickoff_utc": ev.get("date_utc"),
        },
        "game_lines": {
            "provider": "DraftKings",
            "details": ev.get("details"),
            "spread": ev.get("spread"),
            "over_under": ev.get("over_under"),
        },
        "props_count": len(props),
        "two_sided_priced_count": len(props),
        "props": props,
        "price_provenance": {"source": str(DK_LIVE.relative_to(REPO_ROOT)), "unpriced_rows_dropped": unpriced},
    }
    out = Path(args.out) if args.out else REPO_ROOT / "data" / "engine" / f"week{args.week}_{args.away.lower()}_{args.home.lower()}_dk_live_board.json"
    out.write_text(json.dumps(board, indent=1), encoding="utf-8")
    print(f"[dk-board] {args.away}@{args.home}: {len(props)} priced props, {unpriced} unpriced rows dropped")
    print(f"[dk-board] lines: {ev.get('details')} | O/U {ev.get('over_under')}")
    print(f"[dk-board] wrote {out.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
