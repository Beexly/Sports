#!/usr/bin/env python3
"""Attach two-sided Pinnacle prices to an existing board's unpriced prop rows.

ESPN's feed carries prop lines with no prices, so a board built from it is entirely
`has_price: false`. Pinnacle's pricecheck does carry both sides for its subset. Matching
is on athlete + market + exact line, so a stale Pinnacle line never overwrites a fresher
board line - the price is only attached when the line already agrees.

Usage: python scripts/ops/merge_pinnacle_prices_into_board.py --board data/engine/week12_car_tb_dk_live_board.json --pinnacle data/engine/week12_sunday_pinnacle_360_pricecheck_fresh_2026_11_30.json
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

ABBREV_TO_MARKET = {
    "pass_yds": "Total Passing Yards (incl. overtime)",
    "pass_tds": "Total Passing Touchdowns (incl. overtime)",
    "pass_comp": "Total Pass Completions (incl. overtime)",
    "pass_att": "Total Passing Attempts (incl. overtime)",
    "ints": "Total Passing Interceptions (incl. overtime)",
    "rush_yds": "Total Rushing Yards (incl. overtime)",
    "rush_att": "Total Carries (incl. overtime)",
    "rec_yds": "Total Receiving Yards (incl. overtime)",
    "receptions": "Total Receptions (incl. overtime)",
    "anytime_td": "Anytime Touchdown Scorer",
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--board", required=True)
    ap.add_argument("--pinnacle", required=True)
    ap.add_argument("--tag", default="CAR@TB")
    ap.add_argument("--drop-unpriced", action="store_true",
                    help="after merging, drop rows still unpriced so coverage is over priceable markets")
    args = ap.parse_args()

    board_p = Path(args.board) if Path(args.board).is_absolute() else REPO_ROOT / args.board
    pin_p = Path(args.pinnacle) if Path(args.pinnacle).is_absolute() else REPO_ROOT / args.pinnacle
    board = json.loads(board_p.read_text(encoding="utf-8"))
    pin = (json.loads(pin_p.read_text(encoding="utf-8")).get("games" or {}) or {}).get(args.tag) or {}

    index: dict[tuple[str, str, float], dict] = {}
    for r in pin.get("player_props") or []:
        market = ABBREV_TO_MARKET.get(str(r.get("market") or ""))
        if not market or r.get("over_odds") is None or r.get("under_odds") is None:
            continue
        try:
            key = (str(r.get("player") or "").strip().lower(), market, round(float(r.get("line")), 2))
        except (TypeError, ValueError):
            continue
        index[key] = r

    attached = 0
    for p in board.get("props") or []:
        key = (str(p.get("athlete") or "").strip().lower(), str(p.get("market") or ""), round(float(p.get("line") or -999), 2))
        hit = index.get(key)
        if not hit:
            continue
        p["over_american"] = int(hit["over_odds"])
        p["under_american"] = int(hit["under_odds"])
        p["has_price"] = True
        p["price_source"] = "pinnacle"
        attached += 1

    if args.drop_unpriced:
        before = len(board.get("props") or [])
        board["props"] = [p for p in (board.get("props") or []) if p.get("has_price")]
        board.setdefault("price_provenance", {})["unpriced_dropped"] = before - len(board["props"])
    board["props_count"] = len(board.get("props") or [])
    board["two_sided_priced_count"] = sum(1 for p in board.get("props") or [] if p.get("has_price"))
    prov = board.setdefault("price_provenance", {})
    prov["pinnacle_attached"] = attached
    prov["pinnacle_source"] = pin_p.name
    board_p.write_text(json.dumps(board, indent=1), encoding="utf-8")
    print(f"[merge] attached {attached} pinnacle prices ({board['two_sided_priced_count']}/{board['props_count']} priced)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
