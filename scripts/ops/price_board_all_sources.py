#!/usr/bin/env python3
"""Price a DK board from every available source: live DK snapshot, then Pinnacle.

The board that Stage 5 consumes (`week{week}_{away}_{home}_dk_full_board_*.json`)
carries lines but no odds, which is why the engine reported
`STAGE_5_CIRCUIT_BREAKER_HALT_0_TWO_SIDED_PRICES` and why most props came back
`PASS_UNPRICED_MARKET`. The prices exist elsewhere in the repo:

  data/engine/live_dk_odds_and_props_latest.json   (scripts/ops/refresh_live_dk_odds_and_props.py,
                                                    149 two-sided DK props for LV@CLE alone)
  data/engine/week12_sunday_pinnacle_360_pricecheck_*.json
                                                    (Pinnacle guest API, two-sided)

This merges both, DK first (the book members actually bet), Pinnacle as backfill,
and records provenance and coverage.

Usage:
  python scripts/ops/price_board_all_sources.py --board data/engine/week12_lv_cle_dk_full_board_2026_11_06.json \
      --matchup LV@CLE [--dk data/engine/live_dk_odds_and_props_latest.json]
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
PINNACLE = REPO_ROOT / "data" / "engine" / "week12_sunday_pinnacle_360_pricecheck_fresh_2026_11_30.json"
DK_LIVE = REPO_ROOT / "data" / "engine" / "live_dk_odds_and_props_latest.json"

_SUFFIX = re.compile(r"\b(jr|sr|ii|iii|iv|v)\b\.?", re.I)


def norm_name(name: str) -> str:
    s = _SUFFIX.sub("", str(name or "").lower())
    return re.sub(r"[^a-z ]", "", s).strip()


def norm_market(market: str) -> str:
    s = str(market or "").lower()
    s = s.replace("(incl. overtime)", "").replace("incl overtime", "")
    s = re.sub(r"[^a-z ]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


MARKET_ALIASES = {
    "total rushing yards": "rush_yds",
    "rushing yards": "rush_yds",
    "total rushing attempts": "rush_att",
    "total carries": "rush_att",
    "rushing attempts": "rush_att",
    "total receiving yards": "rec_yds",
    "receiving yards": "rec_yds",
    "total receptions": "receptions",
    "receptions": "receptions",
    "total passing yards": "pass_yds",
    "passing yards": "pass_yds",
    "total passing attempts": "pass_att",
    "passing attempts": "pass_att",
    "total pass completions": "pass_comp",
    "pass completions": "pass_comp",
    "total passing touchdowns": "pass_tds",
    "passing touchdowns": "pass_tds",
    "total passing interceptions": "ints",
    "interceptions thrown": "ints",
    "total field goals made": "fg_made",
    "field goals made": "fg_made",
    "anytime touchdown scorer": "anytime_td",
    "anytime td": "anytime_td",
}


def canon(market: str) -> str:
    return MARKET_ALIASES.get(norm_market(market), norm_market(market))


def load_dk(matchup: str) -> dict[tuple[str, str], dict]:
    if not DK_LIVE.is_file():
        return {}
    doc = json.loads(DK_LIVE.read_text(encoding="utf-8"))
    away, home = matchup.split("@")
    for ev in doc.get("events") or []:
        if ev.get("away_abbr") == away and ev.get("home_abbr") == home:
            out = {}
            for p in ev.get("props") or []:
                key = (norm_name(p.get("player_name")), canon(p.get("market")))
                try:
                    over = float(p["over_odds"]) if p.get("over_odds") is not None else None
                    under = float(p["under_odds"]) if p.get("under_odds") is not None else None
                except (TypeError, ValueError):
                    continue
                if over is None or under is None:
                    continue
                prev = out.get(key)
                if prev is None or abs(float(p.get("line") or 0) - float(prev.get("line") or 0)) >= 0:
                    out[key] = {"line": p.get("line"), "over": over, "under": under, "src": "draftkings"}
            return out
    return {}


def load_pinnacle(matchup: str) -> dict[tuple[str, str], dict]:
    if not PINNACLE.is_file():
        return {}
    doc = json.loads(PINNACLE.read_text(encoding="utf-8"))
    game = (doc.get("games") or {}).get(matchup)
    if not game:
        return {}
    out = {}
    for p in game.get("player_props") or []:
        over, under = p.get("over_odds"), p.get("under_odds")
        if over is None or under is None:
            continue
        out[(norm_name(p.get("player")), canon(p.get("market")))] = {
            "line": p.get("line"), "over": float(over), "under": float(under), "src": "pinnacle",
        }
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--board", required=True)
    ap.add_argument("--matchup", required=True)
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    board_path = REPO_ROOT / args.board
    board = json.loads(board_path.read_text(encoding="utf-8"))
    dk = load_dk(args.matchup)
    pin = load_pinnacle(args.matchup)

    by_dk = by_pin = 0
    unpriced = 0
    for prop in board.get("props") or []:
        key = (norm_name(prop.get("athlete")), canon(prop.get("market")))
        hit = dk.get(key)
        src = None
        if hit and (hit["line"] is None or abs(float(hit["line"]) - float(prop.get("line") or 0)) < 1e-9):
            src = "draftkings"
        elif hit:
            src = "draftkings_line_mismatch"
            hit = None
        if hit is None:
            ph = pin.get(key)
            if ph and (ph["line"] is None or abs(float(ph["line"]) - float(prop.get("line") or 0)) < 1e-9):
                hit, src = ph, "pinnacle"
            elif ph:
                src = "pinnacle_line_mismatch"
        if not hit:
            unpriced += 1
            prop["has_price"] = False
            continue
        prop["over_american"] = int(round(hit["over"]))
        prop["under_american"] = int(round(hit["under"]))
        prop["has_price"] = True
        prop["price_source"] = src
        if src == "draftkings":
            by_dk += 1
        else:
            by_pin += 1

    board["price_provenance"] = {
        "draftkings": by_dk, "pinnacle": by_pin, "unpriced": unpriced,
        "dk_source": str(DK_LIVE.relative_to(REPO_ROOT)) if DK_LIVE.is_file() else None,
        "pinnacle_source": str(PINNACLE.relative_to(REPO_ROOT)) if PINNACLE.is_file() else None,
    }
    out = Path(args.out) if args.out else board_path.with_name(board_path.stem + "_priced.json")
    out.write_text(json.dumps(board, indent=1), encoding="utf-8")
    total = len(board.get("props") or [])
    print(f"[price] {args.matchup}: {by_dk} DK + {by_pin} Pinnacle = {by_dk + by_pin}/{total} priced, {unpriced} with no matching line")
    print(f"[price] wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
