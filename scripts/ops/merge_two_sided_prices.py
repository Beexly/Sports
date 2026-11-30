#!/usr/bin/env python3
"""Merge Pinnacle two-sided prices into a one-sided DK board.

WHY: Stage 5 refuses to publish anything it cannot price both ways
(`STAGE_5_CIRCUIT_BREAKER_HALT_0_TWO_SIDED_PRICES`). The DK/ESPN boards carry
`has_price: false` on every row, so the engine halts even when the model has a
real opinion. Pinnacle's price check has both sides plus the de-vigged fair
probabilities.

This writes a board copy with `has_price`, `over_american`, `under_american`
filled from Pinnacle, and a `game_lines` block from `periods.full_game`, so the
workflow can price what it projects.

Usage:
  python scripts/ops/merge_two_sided_prices.py --board data/engine/week12_lv_cle_dk_full_board_2026_11_06.json \
      --pinnacle data/engine/week12_sunday_pinnacle_360_pricecheck_2026_11_29.json --matchup LV@CLE
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

MARKET_MAP = {
    "rush_yds": "Total Rushing Yards (incl. overtime)",
    "rush_att": "Total Carries (incl. overtime)",
    "rec_yds": "Total Receiving Yards (incl. overtime)",
    "receptions": "Total Receptions (incl. overtime)",
    "pass_yds": "Total Passing Yards (incl. overtime)",
    "pass_comp": "Total Pass Completions (incl. overtime)",
    "pass_tds": "Total Passing Touchdowns (incl. overtime)",
    "pass_att": "Total Passing Attempts (incl. overtime)",
    "ints": "Total Passing Interceptions (incl. overtime)",
    "anytime_td": "Anytime Touchdown Scorer",
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--board", required=True)
    ap.add_argument("--pinnacle", required=True)
    ap.add_argument("--matchup", required=True)
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    board_path = REPO_ROOT / args.board
    board = json.loads(board_path.read_text(encoding="utf-8"))
    pin = json.loads((REPO_ROOT / args.pinnacle).read_text(encoding="utf-8"))
    game = (pin.get("games") or {}).get(args.matchup)
    if not game:
        print(f"[merge] {args.matchup} not in pinnacle file")
        return 1

    by_key = {}
    for p in game.get("player_props") or []:
        market = MARKET_MAP.get(str(p.get("market")))
        if not market:
            continue
        by_key[(str(p.get("player") or "").strip().lower(), market)] = p

    priced = 0
    for prop in board.get("props") or []:
        key = (str(prop.get("athlete") or "").strip().lower(), prop.get("market"))
        hit = by_key.get(key)
        if not hit:
            continue
        over, under = hit.get("over_odds"), hit.get("under_odds")
        if over is None or under is None:
            continue
        prop["over_american"] = int(over)
        prop["under_american"] = int(under)
        prop["has_price"] = True
        prop["pinnacle_fair_over_prob"] = hit.get("fair_over_prob")
        priced += 1

    fg = (game.get("periods") or {}).get("full_game") or {}
    gl = {"provider": "Pinnacle"}
    if "spread" in fg:
        gl["spread_home_line"] = fg["spread"].get("home_line")
        gl["spread_home_odds"] = fg["spread"].get("home_odds")
        gl["spread_away_odds"] = fg["spread"].get("away_odds")
    if "total" in fg:
        gl["total_line"] = fg["total"].get("line")
        gl["over_odds"] = fg["total"].get("over_odds")
        gl["under_odds"] = fg["total"].get("under_odds")
    if "moneyline" in fg:
        gl["home_ml"] = fg["moneyline"].get("home_odds")
        gl["away_ml"] = fg["moneyline"].get("away_odds")
        gl["fair_home_prob"] = fg["moneyline"].get("fair_home_prob")
    if "team_total_home" in fg:
        gl["team_total_home_line"] = fg["team_total_home"].get("line")
    if "team_total_away" in fg:
        gl["team_total_away_line"] = fg["team_total_away"].get("line")
    board["game_lines"] = gl
    board["price_provenance"] = {"source": args.pinnacle, "matchup": args.matchup, "priced_props": priced}

    out = Path(args.out) if args.out else board_path.with_name(board_path.stem + "_pinnacle_merged.json")
    out.write_text(json.dumps(board, indent=1), encoding="utf-8")
    print(f"[merge] props priced: {priced}/{len(board.get('props') or [])}")
    print(f"[merge] game lines: {json.dumps(gl)}")
    print(f"[merge] wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
