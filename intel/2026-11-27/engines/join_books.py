#!/usr/bin/env python3
"""join_books - build one row per side from Kalshi mids, Caesars prices and Covers consensus.

Three sources, three different keys (Kalshi ticker, Covers team name, Caesars selection name), so the
joiner normalises on the city/nickname stem and refuses anything it cannot match on both sides.

Usage: python3 join_books.py --czr czr_tab.json --covers covers.json --out joint.json
"""
import argparse
import json
import re

ABBR = {"den": "denver", "pit": "pittsburgh", "bal": "baltimore", "hou": "houston", "atl": "atlanta",
        "min": "minnesota", "nyj": "new york jets", "mia": "miami", "ten": "tennessee",
        "jac": "jacksonville", "ind": "indianapolis", "cin": "cincinnati", "was": "washington",
        "ari": "arizona", "sea": "seattle", "sf": "san francisco", "lar": "los angeles rams",
        "lac": "los angeles chargers", "cle": "cleveland", "lv": "las vegas", "tb": "tampa bay",
        "no": "new orleans", "car": "carolina", "phi": "philadelphia", "dal": "dallas",
        "gb": "green bay", "chi": "chicago", "det": "detroit", "kc": "kansas city", "buf": "buffalo",
        "ne": "new england", "nyg": "new york giants", "pgh": "pittsburgh"}


def key(name: str) -> str:
    n = name.lower().strip().lstrip("|").rstrip("|")
    n = re.sub(r"\b(broncos|steelers|ravens|texans|falcons|vikings|jets|dolphins|titans|jaguars|"
               r"colts|bengals|commanders|cardinals|seahawks|49ers|rams|chargers|browns|raiders|"
               r"buccaneers|saints|panthers|eagles|cowboys|packers|bears|lions|chiefs|bills|"
               r"patriots|giants)\b", "", n)
    return re.sub(r"\s+", " ", n).strip()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--czr", required=True)
    ap.add_argument("--covers", required=True)
    ap.add_argument("--kalshi", required=True, help="json list of {event, sides:[{side, mid}]}")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    # key on the (away, home) pair: two games can share a home team across weeks
    covers = {(key(g["away"]), key(g["home"])): g for g in json.load(open(a.covers))}
    kalshi = {}
    for g in json.load(open(a.kalshi)):
        parts = re.split(r" (?:at|vs\.?|v) ", g["event"])
        if len(parts) == 2:
            kalshi[(key(parts[0]), key(parts[1]))] = g
    out = []
    for comp in json.load(open(a.czr))["competitions"]:
        for ev in comp["events"]:
            pair = (key(ev["name"].split(" at ")[0]), key(ev["name"].split(" at ")[-1]))
            cg, kg = covers.get(pair), kalshi.get(pair)
            if not cg or not kg:
                continue
            ml = next((m for g in ev["keyMarketGroups"] for m in g["markets"]
                       if "Money Line" in m["name"]), None)
            if not ml:
                continue
            mids = {key(s["side"]): s["mid"] for s in kg["sides"]}
            sides = []
            for s in ml["selections"]:
                k = key(s["name"])
                if k not in mids:
                    continue
                sides.append({
                    "side": s["name"].strip("|"),
                    "decimal_odds": s["price"]["d"],
                    "kalshi_mid": mids[k],
                    "kalshi_fee_paid": 0.0,
                    "public_pct": (cg["home_consensus_pct"]
                                   if key(s["name"]) == key(cg["home"]) else cg["away_consensus_pct"]),
                })
            if len(sides) == 2:
                out.append({"event": ev["name"], "sides": sides})
    json.dump(out, open(a.out, "w"), indent=1)
    print(f"{len(out)} games joined of {len(covers)} board games")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
