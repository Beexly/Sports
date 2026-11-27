#!/usr/bin/env python3
"""FanDuel NBA board + prices.  PROVEN 2026-11-27 (cm-page 200/1.3 MB, prices 200).

Akamai gates both calls: you need the cookies from a warm browser tab plus an
X-Sportsbook-Region header that matches the smp.<state> host.  Without them:
cm-page -> 400, prices -> 403.

Warm-up (once, ~10 s):
  open https://sportsbook.fanduel.com/navigation/nba in a real browser, then
  export FD_COOKIE='<document.cookie>'   # includes _abck, ak_bmsc, X-Sportsbook-Region=ny

usage:
  FD_COOKIE='...' python3 fanduel_prices.py --state ny --page CUSTOM --custom nba
"""
import argparse
import json
import os
import sys

from curl_cffi import requests

AK = "FhMFpcPWXMeyZxOx"          # static app key, required on every content-managed-page URL
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36")


def session(state, cookie):
    s = requests.Session(impersonate="chrome")
    s.headers.update({"user-agent": UA, "cookie": cookie, "x-sportsbook-region": state,
                      "accept": "application/json", "origin": "https://sportsbook.fanduel.com",
                      "referer": "https://sportsbook.fanduel.com/"})
    return s


def board(s, page="CUSTOM", custom="nba", tz="America/New_York"):
    """Discovery: layout + attachments (events, markets, runners with names)."""
    q = f"page={page}&customPageId={custom}&pbHorizontal=false&_ak={AK}&timezone={tz.replace('/', '%2F')}"
    r = s.get(f"https://api.sportsbook.fanduel.com/sbapi/content-managed-page?{q}", timeout=30)
    r.raise_for_status()
    return r.json()


def prices(s, state, market_ids, history=1):
    """Prices. priceHistory=1 also returns previousWinRunnerOdds (line movement)."""
    r = s.post(
        f"https://smp.{state}.sportsbook.fanduel.com/api/sports/fixedodds/readonly/v1/getMarketPrices"
        f"?priceHistory={history}",
        json={"marketIds": market_ids}, timeout=30)
    r.raise_for_status()
    return r.json()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", default=os.environ.get("FD_STATE", "ny"))
    ap.add_argument("--page", default="CUSTOM")
    ap.add_argument("--custom", default="nba")
    ap.add_argument("--limit", type=int, default=40)
    ap.add_argument("--games-only", action="store_true",
                    help="drop futures/outrights (markets not attached to a real fixture)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    cookie = os.environ.get("FD_COOKIE")
    if not cookie:
        sys.exit("set FD_COOKIE (copy document.cookie from a warm sportsbook.fanduel.com tab)")

    s = session(a.state, cookie)
    b = board(s, a.page, a.custom)
    att = b.get("attachments", {})
    events = att.get("events", {})
    runners = {rid: r.get("runnerName") for rid, r in att.get("runners", {}).items()}

    mkt = {}
    for mid, m in list(att.get("markets", {}).items())[: a.limit]:
        ev_name = (events.get(str(m.get("eventId"))) or {}).get("name") or ""
        if a.games_only and " @ " not in ev_name:
            continue
        for rn in m.get("runners", []):
            runners.setdefault(rn.get("selectionId"), rn.get("runnerName"))
        mkt[mid] = {"event": (events.get(str(m.get("eventId"))) or {}).get("name") or "Outright/Futures",
                    "market": m.get("marketName"), "type": m.get("marketType")}

    out = []
    for row in prices(s, a.state, list(mkt)):
        base = mkt.get(row["marketId"], {})
        for rn in row.get("runnerDetails", []):
            out.append({"event": base.get("event"), "market": base.get("market"),
                        "runner": runners.get(rn.get("selectionId")) or rn.get("selectionId"),
                        "american": (rn["winRunnerOdds"]["americanDisplayOdds"]["americanOdds"]),
                        "prev_american": [(p["trueOdds"]["decimalOdds"]["decimalOdds"])
                                          for p in rn.get("previousWinRunnerOdds", [])][:1],
                        "inplay": row.get("inplay")})

    if a.json:
        print(json.dumps(out, indent=1))
    else:
        for o in out:
            print(f"{(o['event'] or '-')[:38]:<38} {(o['market'] or '-')[:26]:<26} {str(o['runner'] or '-')[:22]:<22}"
                  f" {o['american']:>7}")


if __name__ == "__main__":
    main()
