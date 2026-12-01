#!/usr/bin/env python3
"""Attach and upsert two-sided Pinnacle prices into a game board.

ESPN's feed carries prop lines with no prices, so a board built from it is entirely
`has_price: false`. Pinnacle's 360 pricecheck carries both sides across all two-way
markets. This script attaches Pinnacle two-sided prices to matching board rows,
upserts shifted or ESPN-missing active player props, excludes confirmed
OUT/IR/Inactive/Waived players, and resolves team/position from rosters_2026.csv.

Usage: python scripts/ops/merge_pinnacle_prices_into_board.py --board data/engine/week12_car_tb_dk_live_board.json --pinnacle data/engine/week12_sunday_pinnacle_360_pricecheck_fresh_2026_11_30.json
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
ROSTERS_CSV = REPO_ROOT / "data" / "nflverse" / "rosters_2026.csv"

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
    "rush_rec_yds": "Total Rushing Plus Receiving Yards (incl. overtime)",
    "pass_rush_yds": "Total Passing Plus Rushing Yards (incl. overtime)",
    "kicking_pts": "Total Kicking Points (incl. overtime)",
    "fg_made": "Total Field Goals Made (incl. overtime)",
    "longest_rec": "Longest Reception (incl. overtime)",
    "longest_rush": "Longest Rush (incl. overtime)",
    "longest_pass": "Longest Passing Completion (incl. overtime)",
}

# Confirmed OUT / IR / Inactive / Waived players excluded from live board pricing
EXCLUDED_PLAYERS_BY_MATCHUP: dict[str, set[str]] = {
    "CAR@TB": {
        # CAR Out / IR / Inactive / Waived
        "bobby okereke",
        "patrick jones ii",
        "marco wilson",
        "haynes king",
        "sam hecht",
        "terah edwards",
        "jonathon brooks",
        "a.j. dillon",
        "aj dillon",
        # TB Out / IR / Inactive
        "antoine winfield jr.",
        "antoine winfield jr",
        "sirvocea dennis",
        "trevor keegan",
        "billy schrauth",
        "demonte capehart",
        "easton stick",
        "jalen mcmillan",
        "benjamin morrison",
        "josh hayes",
    },
}


def _norm_name(name: object) -> str:
    return re.sub(r"\s+", " ", str(name or "").strip().lower())


def _is_excluded(name: object, excluded_names: set[str]) -> bool:
    norm = _norm_name(name)
    return norm in excluded_names or norm.rstrip(".") in {x.rstrip(".") for x in excluded_names}


def _load_roster_map(teams: set[str]) -> dict[str, tuple[str, str]]:
    """Map lowercase full_name -> (team, position) for active matchup teams."""
    if not ROSTERS_CSV.is_file():
        return {}
    by_name: dict[str, tuple[int, int, str, str]] = {}
    with ROSTERS_CSV.open("r", encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            team = str(row.get("team") or "").strip().upper()
            if teams and team not in teams:
                continue
            name = _norm_name(row.get("full_name"))
            if not name:
                continue
            try:
                week = int(float(row.get("week") or 0))
            except (TypeError, ValueError):
                week = 0
            is_act = 1 if str(row.get("status") or "").strip().upper() == "ACT" else 0
            pos = str(row.get("position") or "").strip().upper()
            prev = by_name.get(name)
            if prev is None or (week, is_act) >= (prev[0], prev[1]):
                by_name[name] = (week, is_act, team, pos)
    return {k: (v[2], v[3]) for k, v in by_name.items()}


def _sync_game_lines(board: dict, pin_game: dict) -> None:
    """Ensure game_lines carries complete live two-sided odds and both spread-odds aliases."""
    gl = board.setdefault("game_lines", {})
    if not isinstance(gl, dict):
        return
    fg = (pin_game.get("periods") or {}).get("full_game") or {}
    sp = fg.get("spread") or {}
    tot = fg.get("total") or {}
    ml = fg.get("moneyline") or {}

    if gl.get("spread") is None and sp.get("home_line") is not None:
        gl["spread"] = sp.get("home_line")
    if gl.get("away_spread_odds") is None and sp.get("away_odds") is not None:
        gl["away_spread_odds"] = sp.get("away_odds")
    if gl.get("home_spread_odds") is None and sp.get("home_odds") is not None:
        gl["home_spread_odds"] = sp.get("home_odds")
    if gl.get("away_spread_odds") is not None and gl.get("spread_away_odds") is None:
        gl["spread_away_odds"] = gl["away_spread_odds"]
    if gl.get("home_spread_odds") is not None and gl.get("spread_home_odds") is None:
        gl["spread_home_odds"] = gl["home_spread_odds"]

    if gl.get("over_under") is None and tot.get("line") is not None:
        gl["over_under"] = tot.get("line")
    if gl.get("over_odds") is None and tot.get("over_odds") is not None:
        gl["over_odds"] = tot.get("over_odds")
    if gl.get("under_odds") is None and tot.get("under_odds") is not None:
        gl["under_odds"] = tot.get("under_odds")

    if gl.get("away_ml") is None and ml.get("away_odds") is not None:
        gl["away_ml"] = ml.get("away_odds")
    if gl.get("home_ml") is None and ml.get("home_odds") is not None:
        gl["home_ml"] = ml.get("home_odds")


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
    pin_doc = json.loads(pin_p.read_text(encoding="utf-8"))
    pin = (pin_doc.get("games") or {}).get(args.tag) or {}

    teams = {t.strip().upper() for t in args.tag.split("@") if t.strip()}
    ev = board.get("event") or {}
    for tk in ("away", "home"):
        if ev.get(tk):
            teams.add(str(ev[tk]).strip().upper())

    excluded = EXCLUDED_PLAYERS_BY_MATCHUP.get(args.tag.upper(), set())
    roster_map = _load_roster_map(teams)
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    pin_ts = pin_doc.get("fetched_at_utc") or now_utc

    _sync_game_lines(board, pin)

    by_player_market: dict[tuple[str, str], dict] = {}
    for r in pin.get("player_props") or []:
        market = ABBREV_TO_MARKET.get(str(r.get("market") or ""))
        if not market or r.get("over_odds") is None or r.get("under_odds") is None:
            continue
        if _is_excluded(r.get("player"), excluded):
            continue
        try:
            float(r.get("line"))
        except (TypeError, ValueError):
            continue
        key = (_norm_name(r.get("player")), market)
        if key[0]:
            by_player_market[key] = r

    attached_exact = 0
    upserted_shifted = 0
    excluded_removed = 0
    matched_keys: set[tuple[str, str]] = set()
    kept_props: list[dict] = []

    for p in board.get("props") or []:
        if _is_excluded(p.get("athlete"), excluded):
            excluded_removed += 1
            continue
        ath_norm = _norm_name(p.get("athlete"))
        if ath_norm in roster_map:
            r_team, r_pos = roster_map[ath_norm]
            p["team"] = r_team
            if r_pos and not p.get("position"):
                p["position"] = r_pos
        mkt = str(p.get("market") or "")
        key = (ath_norm, mkt)
        hit = by_player_market.get(key)
        if hit:
            matched_keys.add(key)
            pin_line = float(hit["line"])
            try:
                old_line = float(p.get("line")) if p.get("line") is not None else -999.0
            except (TypeError, ValueError):
                old_line = -999.0
            if round(old_line, 2) == round(pin_line, 2):
                attached_exact += 1
            else:
                if p.get("open_line") is None and p.get("line") is not None:
                    p["open_line"] = p.get("line")
                p["line"] = pin_line
                upserted_shifted += 1
            over_am = int(hit["over_odds"])
            under_am = int(hit["under_odds"])
            p["over_american"] = over_am
            p["under_american"] = under_am
            p["market_over_american"] = over_am
            p["market_under_american"] = under_am
            p["has_price"] = True
            p["price_source"] = "pinnacle"
            p["last_updated"] = pin_ts
        kept_props.append(p)

    upserted_new = 0
    for key, hit in by_player_market.items():
        if key in matched_keys:
            continue
        ath_norm, market = key
        r_team, r_pos = roster_map.get(ath_norm, (None, ""))
        pin_line = float(hit["line"])
        over_am = int(hit["over_odds"])
        under_am = int(hit["under_odds"])
        kept_props.append({
            "athlete": str(hit.get("player") or "").strip(),
            "athlete_id": "",
            "position": r_pos,
            "team": r_team,
            "market": market,
            "line": pin_line,
            "open_line": pin_line,
            "over_american": over_am,
            "under_american": under_am,
            "market_over_american": over_am,
            "market_under_american": under_am,
            "has_price": True,
            "price_source": "pinnacle",
            "last_updated": pin_ts,
        })
        upserted_new += 1

    board["props"] = kept_props
    if args.drop_unpriced:
        before = len(board["props"])
        board["props"] = [p for p in board["props"] if p.get("has_price")]
        board.setdefault("price_provenance", {})["unpriced_dropped"] = before - len(board["props"])

    board["fetched_at_utc"] = now_utc
    board["props_count"] = len(board["props"])
    board["two_sided_priced_count"] = sum(1 for p in board["props"] if p.get("has_price"))
    prov = board.setdefault("price_provenance", {})
    prov["pinnacle_attached"] = attached_exact
    prov["pinnacle_upserted_shifted"] = upserted_shifted
    prov["pinnacle_upserted_new"] = upserted_new
    prov["excluded_inactive_removed"] = excluded_removed
    prov["pinnacle_source"] = pin_p.name
    board_p.write_text(json.dumps(board, indent=1), encoding="utf-8")
    print(
        f"[merge] exact={attached_exact} shifted={upserted_shifted} new={upserted_new} "
        f"excluded_removed={excluded_removed} ({board['two_sided_priced_count']}/{board['props_count']} priced)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
