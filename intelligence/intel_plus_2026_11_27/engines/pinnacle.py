#!/usr/bin/env python3
"""pinnacle — the sharp book's guest API, wrapped.

Pinnacle publishes anonymous guest access: a public key, a matchups list, and one odds call per matchup at
`/0.1/matchups/{id}/markets/related/straight`. That is the closest thing to a fair-value source in this
bundle, and it is free.

  python3 pinnacle.py --sport nfl --matchups
  python3 pinnacle.py --sport nfl --depth --limit 5
"""
import argparse, json, sys, urllib.request

GUEST = "https://guest.api.arcadia.pinnacle.com/0.1"
KEY = "CmX2KcMrXuFmNg6YFbmTxE0y9CIrOi0R"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0 Safari/537.36"
SPORTS = {"nfl": 15, "ncaaf": 15, "nba": 4, "ncaab": 4, "nhl": 19, "mlb": 3, "soccer": 29}
LEAGUE_FILTERS = {
    "nfl": ("nfl",),
    "ncaaf": ("ncaa",),
    "nba": ("nba",),
    "ncaab": ("ncaa",),
    "nhl": ("nhl",),
    "mlb": ("mlb", "major league baseball"),
    "soccer": (
        "england - premier league",
        "england - championship",
        "spain - la liga",
        "italy - serie a",
        "germany - bundesliga",
        "france - ligue 1",
        "uefa - champions league",
        "uefa - europa",
        "usa - major league soccer",
        "netherlands - eredivisie",
        "portugal - primeira liga",
        "mexico - liga mx",
    ),
}
TYPES = {"moneyline": "ml", "spread": "spread", "total": "total"}


def get(path, timeout=25):
    req = urllib.request.Request(GUEST + path, headers={"x-api-key": KEY, "accept": "application/json", "user-agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read() or b"[]")


def matchups(sport):
    out = []
    allowed = LEAGUE_FILTERS.get(sport)
    for m in get(f"/sports/{SPORTS[sport]}/matchups"):
        if m.get("type") != "matchup" or not m.get("hasMarkets"):
            continue
        if allowed:
            lname = ((m.get("league") or {}).get("name") or "").strip().lower()
            if lname and not any(tok in lname for tok in allowed):
                continue
        by_align = {p.get("alignment"): p.get("name", "") for p in m.get("participants", []) if p.get("alignment")}
        parts = [p.get("name", "") for p in m.get("participants", [])]
        if len(parts) < 2:
            continue
        if any(tag in nm.lower() for nm in parts for tag in ("(bookings)", "(corners)", "total corners", "total bookings")):
            continue
        away = by_align.get("away") or parts[1]
        home = by_align.get("home") or parts[0]
        out.append({"id": m["id"], "start": m.get("startTime", ""), "away": away, "home": home,
                    "live": m.get("isLive", False)})
    return out


def markets(mid):
    """Straight markets with prices. `type` 2=spread 3=ml 4=total; period 0 is the full game."""
    out = []
    for m in get(f"/matchups/{mid}/markets/related/straight"):
        if m.get("period") not in (0, 1) or m.get("isAlternate"):
            continue
        mt = TYPES.get(m.get("type"))
        if not mt:
            continue
        for p in m.get("prices", []):
            if p.get("price") is None:
                continue
            dp = p.get("designation")  # home / away / over / under
            out.append({"market": mt, "line": p.get("points"), "price": p.get("price"), "designation": dp})
    return out


def american_to_prob(a):
    if a is None:
        return None
    return 100 / (a + 100) if a > 0 else -a / (-a + 100)


def book(mid, calc=False):
    """Best price per side plus the de-vigged fair for the market."""
    mk = markets(mid)
    out = []
    seen = {}
    for x in mk:
        seen.setdefault((x["market"], x["line"], x["designation"]), x)
    mk = list(seen.values())
    for mt in ("ml", "spread", "total"):
        rows = [x for x in mk if x["market"] == mt]
        groups = {}
        for x in rows:
            key = None if mt == "ml" else (abs(x["line"]) if mt == "spread" else x["line"])
            groups.setdefault(key, []).append(x)
        for line, sides in groups.items():
            probs = [american_to_prob(s["price"]) for s in sides]
            tot = sum(p for p in probs if p) or 1
            for s, p in zip(sides, probs):
                if p is None:
                    continue
                out.append({"market": mt, "line": line, "designation": s["designation"],
                            "american": s["price"], "implied": round(p, 4), "fair": round(p / tot, 4),
                            "hold": round(tot - 1, 4), "matchup": mid})
    return out


def main():
    ap = argparse.ArgumentParser(description="Pinnacle guest API")
    ap.add_argument("--sport", default="nfl", choices=list(SPORTS))
    ap.add_argument("--matchups", action="store_true")
    ap.add_argument("--depth", action="store_true")
    ap.add_argument("--limit", type=int, default=3)
    a = ap.parse_args()
    ms = matchups(a.sport)
    if a.matchups:
        print(f"{len(ms)} matchups")
        for m in ms[:a.limit]:
            print(f"  {m['id']} {m['start'][:16]} {m['away']} at {m['home']}")
        return
    for m in ms[:a.limit]:
        for row in book(m["id"]):
            print(f"  {m['away'][:14]:14} at {m['home'][:14]:14} {row['market']:6} {row['designation']:6} "
                  f"{row['line']} {row['american']:+d} fair {row['fair']:.3f} hold {row['hold']:.3f}")


if __name__ == "__main__":
    main()
