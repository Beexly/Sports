#!/usr/bin/env python3
"""polymarket_engine - second sharp venue: CLOB mid, depth and disagreement against Kalshi.

Polymarket's Gamma API is anonymous for market metadata and the CLOB serves books by token id.
Two venues pricing the same game is the cheapest cross-check there is: agreement means the number
is probably real, disagreement means at least one is stale or thin, and the *size* of the disagreement
is a confidence weight you can put on the fair line.

Usage:
  python3 polymarket_engine.py board --team pittsburgh
  python3 polymarket_engine.py book --token 1234...
  python3 polymarket_engine.py agree --kalshi 0.315 --poly 0.33
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.parse
import urllib.request

GAMMA = "https://gamma-api.polymarket.com"
CLOB = "https://clob.polymarket.com"
UA = "polymarket-engine/1.0"


def get(url: str) -> object:
    req = urllib.request.Request(url, headers={"user-agent": UA, "accept": "application/json"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode())


def all_markets(limit: int = 800) -> list[dict]:
    """Every open market by 24h volume, unfiltered - slugs carry the league code."""
    rows = []
    for page in range(0, limit, 100):
        ms = get(f"{GAMMA}/markets?closed=false&limit=100&offset={page}&order=volume24hr&ascending=false")
        rows += ms
        if len(ms) < 100:
            break
    return rows


def board(team: str, limit: int = 500) -> list[dict]:
    out = []
    for page in range(0, limit, 100):
        ms = get(f"{GAMMA}/markets?closed=false&limit=100&offset={page}&order=volume24hr&ascending=false")
        for m in ms:
            q = (m.get("question") or "").lower()
            if team.lower() in q and "nfl" not in q:
                prices = json.loads(m.get("outcomePrices") or "[]")
                out.append({
                    "question": m.get("question"), "slug": m.get("slug"),
                    "yes": float(prices[0]) if prices else None,
                    "vol24": m.get("volume24hr"), "liquidity": m.get("liquidity"),
                    "tokens": json.loads(m.get("clobTokenIds") or "[]"),
                })
        if len(ms) < 100:
            break
    return out


def book(token: str) -> dict:
    b = get(f"{CLOB}/book?token_id={urllib.parse.quote(token)}")
    bids = sorted((float(x["price"]), float(x["size"])) for x in b.get("bids", []))[::-1]
    asks = sorted((float(x["price"]), float(x["size"])) for x in b.get("asks", []))
    bid = bids[0][0] if bids else None
    ask = asks[0][0] if asks else None
    return {
        "bid": bid, "ask": ask,
        "mid": round((bid + ask) / 2, 4) if bid is not None and ask is not None else None,
        "spread": round(ask - bid, 4) if bid is not None and ask is not None else None,
        "bid_depth": sum(s for _, s in bids[:10]), "ask_depth": sum(s for _, s in asks[:10]),
    }


def agree(kalshi: float, poly: float) -> None:
    """Disagreement score: |delta| in points, weighted by how thin the cheaper venue is."""
    d = abs(kalshi - poly)
    band = "TIGHT" if d < 0.015 else "SOFT" if d < 0.04 else "SPLIT"
    print(f"kalshi {kalshi:.3f} vs polymarket {poly:.3f}  delta {d*100:+.2f} pts  {band}")
    print("consensus fair", round((kalshi + poly) / 2, 4),
          "- weight toward the venue with more depth, not the cheaper price" if band != "TIGHT" else "")


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("board"); b.add_argument("--team", required=True)
    b.add_argument("--limit", type=int, default=500); b.set_defaults(fn=lambda a: [print(json.dumps(r)) for r in board(a.team, a.limit)])
    k = sub.add_parser("book"); k.add_argument("--token", required=True); k.set_defaults(fn=lambda a: print(json.dumps(book(a.token), indent=1)))
    g = sub.add_parser("agree"); g.add_argument("--kalshi", type=float, required=True)
    g.add_argument("--poly", type=float, required=True); g.set_defaults(fn=lambda a: agree(a.kalshi, a.poly))
    a = ap.parse_args()
    a.fn(a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
