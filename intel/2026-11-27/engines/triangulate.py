#!/usr/bin/env python3
"""triangulate - build a confidence-weighted fair line from two independent order books.

One venue can be stale, thin or manipulated. Two venues that agree to the point are almost certainly
right, and the size of their disagreement is exactly the uncertainty you should carry into any stake.

Inputs are three public surfaces, joined on the NFL team codes that Covers publishes:
  covers   -> the fixture list, the codes, the public split
  kalshi   -> event ticker contains <DDMonYY><AWAY><HOME>
  polymarket -> slug is nfl-<away>-<home>-<date>

Output: one row per side with both mids, the delta, a confidence band and the consensus fair (depth
weighted). `edge_engine.py scan` consumes this file directly.
"""
from __future__ import annotations

import argparse
import pathlib
import json
import sys

import kalshi_engine as K
import polymarket_engine as P

MON = {m: i for i, m in enumerate(
    ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"], 1)}


def kalshi_board(limit: int = 60) -> dict:
    out = {}
    ev = K.get("/events", series_ticker="KXNFLGAME", status="open", limit=limit, with_nested_markets="true")
    for e in ev.get("events", []):
        code = e["event_ticker"].split("-")[-1]          # e.g. 26NOV27DENPIT
        if len(code) < 13:
            continue
        pair = (code[7:10].lower(), code[10:13].lower())
        sides = {}
        for m in e["markets"]:
            b = K.normalise_book(K.get(f"/markets/{m['ticker']}/orderbook", depth=5)["orderbook_fp"], 5)
            team = (m.get("yes_sub_title") or "").lower()
            sides[team] = b
        out[pair] = sides
    return out


def poly_board() -> dict:
    out = {}
    for ms in (P.all_markets(800),):
        for m in ms:
            prices = json.loads(m.get("outcomePrices") or "[]")
            r = {"slug": m.get("slug"), "tokens": json.loads(m.get("clobTokenIds") or "[]"),
                 "yes": float(prices[0]) if prices else None}
            slug = r.get("slug") or ""
            if not slug.startswith("nfl-") or slug.count("-") < 4:
                continue
            parts = slug.split("-")
            if len(parts) < 5:
                continue
            pair = (parts[1], parts[2])
            if r.get("tokens"):
                try:
                    out.setdefault(pair, {})["poly"] = P.book(r["tokens"][0])
                except Exception:
                    pass
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--covers", default=str(pathlib.Path(__file__).parent / "fixtures" / "covers.json"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--min-agree", type=float, default=0.05, help="max delta before SPLIT")
    a = ap.parse_args()

    kalshi = kalshi_board()
    poly = poly_board()
    games = json.load(open(a.covers))
    out, stats = [], {"tight": 0, "soft": 0, "split": 0, "skipped": 0}

    for g in games:
        pair = ((g.get("away_code") or "").lower(), (g.get("home_code") or "").lower())
        ks, ps = kalshi.get(pair), poly.get(pair, {})
        if not ks or "poly" not in ps:
            stats["skipped"] += 1
            continue
        sides = []
        for side_name, team_word in ((g["away"], g["away_code"]), (g["home"], g["home_code"])):
            kb = ks.get(team_word.lower()) or {}
            # polymarket's first token is the away side, second is the home side
            pb = ps["poly"]
            kmid = kb.get("mid")
            # polymarket only exposes one mid per market here; derive the other by complement
            pmid = pb.get("mid") if team_word.lower() == pair[0] else (
                round(1 - pb["mid"], 4) if pb.get("mid") is not None else None)
            if kmid is None or pmid is None:
                continue
            d = abs(kmid - pmid)
            band = "TIGHT" if d < 0.015 else "SOFT" if d < a.min_agree else "SPLIT"
            stats[band.lower()] += 1
            w = ((kb.get("bid_depth") or 1) + (pb.get("bid_depth") or 1))
            consensus = (kmid * (kb.get("bid_depth") or 1) + pmid * (pb.get("bid_depth") or 1)) / w
            pub = (g["home_consensus_pct"] if team_word == g["home_code"] else g["away_consensus_pct"])
            sides.append({
                "side": side_name, "kalshi_mid": kmid, "poly_mid": pmid, "poly_delta": round(d, 4),
                "band": band, "kalshi_fee_paid": 0.0, "public_pct": pub,
                "consensus": round(consensus, 4),
            })
        if len(sides) == 2:
            out.append({"event": f"{g['away']} at {g['home']}", "sides": sides})

    json.dump(out, open(a.out, "w"), indent=1)
    print(f"{len(out)} games triangulated, {stats}", file=sys.stderr)
    print(f"# kalshi={len(kalshi)} poly={len(poly)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
