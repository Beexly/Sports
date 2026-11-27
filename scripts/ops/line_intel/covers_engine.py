#!/usr/bin/env python3
"""covers_engine - public betting consensus, spread and total per NFL game.

Covers server-renders the matchup board: every gamebox carries the spread, the total and the
betting-split percentage for each side. That split is the one number a sportsbook never shows -
it is what the public is on, hence what the book is exposed to, hence where a fade or a
steam-follow actually pays.

Also exposed on the same page: a SignalR hub (scoreboards-ws.covers.com/live/scores-hub) for live
scores, and /sports/game/<id> per game.

Usage:
  python3 covers_engine.py --sport nfl            # csv to stdout
  python3 covers_engine.py --sport nfl --json     # json to stdout
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import urllib.request

BASE = "https://www.covers.com"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36")

GAMEBOX = re.compile(r'<article id="(?P<sport>[a-z]+)-(?P<gid>\d+)"(?P<attrs>.*?)>(?P<body>.*?)</article>', re.S)
ATTR = re.compile(r'data-([a-z-]+)=(?:"([^"]*)"|([^\s>]*\s?(?=[a-z0-9-]+=)|[^>]*))')

TAG = re.compile(r"<[^>]+>")


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"user-agent": UA, "accept": "text/html"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def parse(html: str) -> list[dict]:
    out = []
    for m in GAMEBOX.finditer(html):
        blob = m.group("attrs")
        def attr(key):
            hit = re.search(r"data-%s=(.*?)\s+data-" % re.escape(key), blob + " data-x=")
            return (hit.group(1).strip().strip('"') if hit else None)
        attrs = {"away_short": attr("away-team-shortname"), "home_short": attr("home-team-shortname"),
                 "away-team-fullname": attr("away-team-fullname"),
                 "home-team-fullname": attr("home-team-fullname"),
                 "away-team-shortname": attr("away-team-shortname"),
                 "home-team-shortname": attr("home-team-shortname")}
        if "away-team-shortname" not in attrs:
            continue
        text = re.sub(r"\s+", " ", TAG.sub(" ", m.group("body"))).replace("&#x2B;", "+")
        pcts = re.findall(r"(\d{1,3})%", text)
        spreads = re.findall(r"(?<![\d.])([+-]\d{1,2}(?:\.\d)?)(?!%)", text)
        total = re.search(r"o/u\s*(\d{2,3}(?:\.\d)?)", text, re.I)
        out.append({
            "game_id": m.group("gid"),
            "sport": m.group("sport"),
            "away": attrs.get("away-team-fullname"), "away_code": attrs.get("away_short"),
            "home_code": attrs.get("home_short"),
            "home": attrs.get("home-team-fullname"),
            "home_consensus_pct": int(pcts[0]) if len(pcts) > 0 else None,
            "away_consensus_pct": int(pcts[1]) if len(pcts) > 1 else None,
            "away_spread": spreads[0] if len(spreads) > 0 else None,
            "home_spread": spreads[1] if len(spreads) > 1 else None,
            "total": total.group(1) if total else None,
            "url": BASE + "/sports/game/" + m.group("gid"),
        })
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sport", default="nfl")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    rows = parse(fetch(f"{BASE}/sports/{a.sport}/matchups"))
    if a.json:
        print(json.dumps(rows, indent=1))
        return 0
    w = csv.DictWriter(sys.stdout, fieldnames=list(rows[0].keys()) if rows else ["game_id"])
    w.writeheader()
    w.writerows(rows)
    sides = [r for r in rows if r["home_consensus_pct"] is not None]
    if sides:
        top = max(sides, key=lambda r: abs((r["home_consensus_pct"] or 50) - 50))
        print(f"# {len(rows)} games; most lopsided public side: {top['away']} @ {top['home']} "
              f"{top['home_consensus_pct']}% home", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
