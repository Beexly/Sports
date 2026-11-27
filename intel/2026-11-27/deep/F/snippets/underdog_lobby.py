#!/usr/bin/env python3
"""Underdog public lobby: slates + draft pools + tournaments.  PROVEN 2026-11-27 (200, 109 KB).

Open from curl, no auth, no cookies, no Cloudflare cookie. Only the *app* host
(app.underdogsports.com) is firewall-gated; the API host is not.

Scope: lobby metadata only (sport, slate title, kickoff, entry counts). Undog's
prices/over-unders are behind /login on the web app — every /pick-em/* route
redirects to /login?next=..., and /v1/over_unders* + /v1/slates* return
404 without a session. An account is required for actual lines.

usage: python3 underdog_lobby.py [--sport NFL] [--json]
"""
import argparse
import json

import sys

import requests

API = "https://api.underdogfantasy.com"
HEADERS = {"accept": "application/json", "origin": "https://app.underdogsports.com",
           "referer": "https://app.underdogsports.com/",
           "user-agent": ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                          "(KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36")}


def lobby():
    r = requests.get(f"{API}/v1/lobby", headers=HEADERS, timeout=30)
    r.raise_for_status()
    return r.json()["lobby"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sport")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    lb = lobby()
    slates = lb.get("slates", [])
    if a.sport:
        slates = [s for s in slates if s.get("sport_id", "").upper() == a.sport.upper()]

    if a.json:
        print(json.dumps({"slates": slates, "draft_pools": lb.get("draft_pools", []),
                          "tournaments": lb.get("tournaments", [])}, indent=1))
    else:
        for s in slates:
            print(f"{s.get('sport_id',''):<4} {s.get('start_at',''):<21} {s.get('title',''):<24} "
                  f"games={s.get('game_count')} slate={s['id']}")

    counts = {p.get("entry_style", {}).get("name") if isinstance(p.get("entry_style"), dict)
              else None for p in lb.get("draft_pools", [])}
    print(f"\n{len(slates)} slates, {len(lb.get('draft_pools', []))} draft pools, "
          f"{len(lb.get('tournaments', []))} tournaments", file=sys.stderr)


if __name__ == "__main__":
    main()
