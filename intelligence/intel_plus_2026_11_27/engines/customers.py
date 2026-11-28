#!/usr/bin/env python3
"""customers — app-store rating counts as a customer-mass proxy, per brand.

Rating counts are the most honest public acquisition signal available: they only accrue from installs, they are
cumulative, and every operator's is visible in the same units. Ratings scale is not revenue, but the ratio between
two brands is a fair read on who is buying installs and how hard.

  python3 customers.py --out customers.csv
"""
import argparse, csv, json, urllib.parse, urllib.request

BRANDS = ["draftkings", "fanduel", "caesars sportsbook", "betmgm", "betus", "underdog fantasy",
          "prizepicks", "betr", "fanatics sportsbook", "bally bet", "sporttrade", "bet365"]
PLAY = {"draftkings sportsbook": "com.draftkings.sportsbook", "fanduel sportsbook": "com.fanduel.sportsbook",
        "underdog fantasy": "com.underdogsports.fantasy"}
UA = {"user-agent": "Mozilla/5.0 (Macintosh) Chrome/158", "accept": "application/json"}


def itunes(brand):
    q = urllib.parse.quote(brand + " sportsbook")
    url = f"https://itunes.apple.com/search?term={q}&entity=software&limit=5&country=us"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25) as r:
            res = json.load(r)["results"]
    except Exception:
        return []
    out = []
    for x in res:
        out.append({"brand": brand, "platform": "ios", "app": x["trackName"][:60],
                    "ratings": x.get("userRatingCount", 0), "score": round(x.get("averageUserRating", 0), 2),
                    "bundle": x.get("bundleId", "")})
    return out


def play(brand, pkg):
    url = f"https://play.google.com/store/apps/details?id={pkg}&hl=en_US"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"user-agent": UA["user-agent"]}), timeout=25) as r:
            body = r.read().decode("utf-8", "ignore")
    except Exception:
        return []
    import re
    m = re.search(r"([\d.,]+[KMB]?) *reviews", body)
    raw = m.group(1) if m else ""
    mult = {"K": 1e3, "M": 1e6, "B": 1e9}.get(raw[-1:], 1)
    n = int(float(raw.rstrip("KMB").replace(",", "")) * mult) if raw else 0
    return [{"brand": brand, "platform": "android", "app": brand, "ratings": n, "score": "", "bundle": pkg}]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="customers.csv")
    a = ap.parse_args()
    rows = []
    for b in BRANDS:
        rows += itunes(b)
        if b in PLAY:
            rows += play(b, PLAY[b])
    top = {}
    for r in rows:
        k = r["bundle"] or r["app"]
        if r["ratings"] > top.get(k, {}).get("ratings", 0):
            top[k] = r
    out = sorted(top.values(), key=lambda r: -r["ratings"])
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["brand", "platform", "app", "ratings", "score", "bundle"])
        w.writeheader(); w.writerows(out)
    total = sum(r["ratings"] for r in out) or 1
    print(f"{len(out)} apps -> {a.out}")
    for r in out[:10]:
        print(f"  {r['app'][:42]:42} {r['ratings']:>9,} {r['score']!s:>5}  {100*r['ratings']/total:4.1f} % of scale")


if __name__ == "__main__":
    main()
