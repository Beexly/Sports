#!/usr/bin/env python3
"""final - pull the final score from ESPN, then grade the frozen picks with settle.py.

Runs end to end so the post-game scoring is one command instead of five. Refuses to grade until the
game is actually final, so it can be polled.

Usage: python3 final.py --event-id 401873083 --event "Denver Broncos at Pittsburgh Steelers" [--wait]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import urllib.request

URL = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/summary?event={}"


def score(event_id: str) -> tuple[str, int | None, int | None]:
    d = json.load(urllib.request.urlopen(URL.format(event_id), timeout=25))
    comp = (d.get("header", {}).get("competitions") or [{}])[0]
    state = comp.get("status", {}).get("type", {})
    home = away = None
    for c in comp.get("competitors", []):
        if c.get("score") is None:
            continue
        if c.get("homeAway") == "home":
            home = int(c["score"])
        else:
            away = int(c["score"])
    return state.get("description", "?"), home, away


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--event-id", required=True)
    ap.add_argument("--event", required=True)
    ap.add_argument("--wait", action="store_true")
    ap.add_argument("--every", type=int, default=120)
    a = ap.parse_args()

    while True:
        desc, home, away = score(a.event_id)
        print(f"{desc}  home {home} away {away}", flush=True)
        if desc.lower().startswith("final") and home is not None and away is not None:
            break
        if not a.wait:
            return 0
        time.sleep(a.every)

    return subprocess.run([sys.executable, "settle.py", "--event", a.event,
                           "--home", str(home), "--away", str(away)]).returncode


if __name__ == "__main__":
    sys.exit(main())
