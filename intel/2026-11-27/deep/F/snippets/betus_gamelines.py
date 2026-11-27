#!/usr/bin/env python3
"""BetUS game lines -> rows.  PROVEN 2026-11-27 (HTTP 200, 22 NBA games parsed).

BetUS has no public JSON odds API. The sb-client-api host only serves
/api/v1/menu/* and /api/v1/content/*; the odds themselves are server-rendered
ASP.NET WebForms HTML. This script fetches that HTML with browser headers and
parses the __doPostBack bet links.

usage: python3 betus_gamelines.py [nba|nfl|mlb|nhl] [--json]
"""
import re
import sys

from curl_cffi import requests

BASE = "https://www.betus.com.pa"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36")
HEADERS = {
    "user-agent": UA,
    "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "accept-language": "en-US,en;q=0.9",
    "sec-ch-ua": '"Chromium";v="158", "Google Chrome";v="158", "Not.A/Brand";v="24"',
    "sec-ch-ua-platform": '"macOS"',
    "sec-fetch-dest": "document",
    "sec-fetch-mode": "navigate",
    "sec-fetch-site": "none",
    "upgrade-insecure-requests": "1",
}

ROW = re.compile(r"href='/sportsbook/")
TEAM = re.compile(r'lnkTeamName(Visitor|Home)"[^>]*>([^<]+)<')
PRICE = re.compile(r'lnkBet(Visitor|Home)(MoneyLine|Spread|Total)"[^>]*>([^<]*)<')
TOTAL = re.compile(r'lnkBet(Over|Under)"[^>]*>\s*[OU]&nbsp;\s*<span>([\d.½]+)&nbsp;</span>\s*([-+]\d+)')
SLUG = re.compile(r"^href='(/sportsbook/[^']+)'")
EVENT_ID = re.compile(r"/matchup/(\d+)/")


def _rows(html):
    """Per-fixture row segments. A row starts at its `link-markets` href and runs to the next one."""
    marks = [m.start() for m in ROW.finditer(html)]
    return [html[p:(marks[i + 1] if i + 1 < len(marks) else len(html))] for i, p in enumerate(marks)]


def league_menu():
    """League ids accepted by the site (JSON, open from curl)."""
    r = requests.get(f"{BASE}/../sb-client-api/api/v1/menu/horizontal", impersonate="chrome",
                     timeout=20) if False else requests.get(
        "https://sb-client-api.betus.com.pa/api/v1/menu/horizontal", impersonate="chrome", timeout=20)
    r.raise_for_status()
    return [(s["id"], s["label"], s["url"].strip("/").split("/")[-1]) for s in r.json()]


def gamelines(league="nba"):
    r = requests.get(f"{BASE}/sportsbook/{league}/", headers=HEADERS, impersonate="chrome", timeout=30)
    r.raise_for_status()
    html = r.text
    out = []
    for block in _rows(html):
        teams = dict((side, name.strip()) for side, name in TEAM.findall(block))
        prices = {(side, mkt): val.strip() for side, mkt, val in PRICE.findall(block)}
        totals = {side: (num, price) for side, num, price in TOTAL.findall(block)}
        slug = SLUG.search(block)
        eid = EVENT_ID.search(block)
        if not teams.get("Home") or not prices.get(("Home", "MoneyLine")):
            continue
        out.append({
            "league": league,
            "event_id": eid.group(1) if eid else None,
            "slug": slug.group(1) if slug else None,
            "visitor": teams.get("Visitor"),
            "home": teams["Home"],
            "ml_visitor": prices.get(("Visitor", "MoneyLine")),
            "ml_home": prices.get(("Home", "MoneyLine")),
            "spread_visitor": prices.get(("Visitor", "Spread")),
            "spread_home": prices.get(("Home", "Spread")),
            "total_over": (totals.get("Over") or (None, None))[0],
            "total_under": (totals.get("Under") or (None, None))[0],
            "total_over_price": (totals.get("Over") or (None, None))[1],
            "total_under_price": (totals.get("Under") or (None, None))[1],
        })
    return out


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    lg = args[0] if args else "nba"
    rows = gamelines(lg)
    if "--json" in sys.argv:
        import json
        print(json.dumps(rows, indent=1))
    else:
        for r in rows:
            f = lambda v: (v or "-")
            print(f"{r['visitor']:>24} @ {r['home']:<24} "
                  f"ML {f(r['ml_visitor']):>6}/{f(r['ml_home']):<6} "
                  f"SP {f(r['spread_visitor']):>8}/{f(r['spread_home']):<8} "
                  f"T {f(r['total_over'])} {f(r['total_over_price'])}/{f(r['total_under'])} {f(r['total_under_price'])}")
    print(f"\n{len(rows)} events, {lg}", file=sys.stderr)
