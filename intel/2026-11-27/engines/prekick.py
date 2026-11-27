#!/usr/bin/env python3
"""prekick - freeze the market an hour before a game so the picks can be scored later.

Writes one row per side to a timestamped sqlite file, plus a CLV row for every pick that clears the
threshold. After the game the close is the only honest scoreboard: a pick that beat the close is a
good pick even when it lost, and a pick that did not was luck.

Usage:
  python3 prekick.py --event "Denver Broncos at Pittsburgh Steelers" --kalshi KXNFLGAME-26NOV27DENPIT \
      --slug nfl-den-pit-2026-11-27
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import subprocess
import sys
import time

import kalshi_engine as K
import line_model as L
import polymarket_engine as P


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--event", required=True)
    ap.add_argument("--kalshi", required=True, help="event ticker, e.g. KXNFLGAME-26NOV27DENPIT")
    ap.add_argument("--slug", required=True, help="polymarket event slug")
    ap.add_argument("--db", default="prekick.db")
    a = ap.parse_args()

    db = sqlite3.connect(a.db)
    db.executescript("""
      CREATE TABLE IF NOT EXISTS snapshot(
        ts INTEGER, event TEXT, side TEXT, venue TEXT, bid REAL, ask REAL, mid REAL,
        bid_depth REAL, ask_depth REAL);
      CREATE TABLE IF NOT EXISTS picks(
        ts INTEGER, event TEXT, side TEXT, line REAL, fair REAL, posted REAL, edge_pct REAL,
        market_key TEXT);
    """)
    ts = int(time.time())

    ev = K.get(f"/events/{a.kalshi}", with_nested_markets="true")
    for m in ev.get("event", {}).get("markets", []):
        b = K.normalise_book(K.get(f"/markets/{m['ticker']}/orderbook", depth=10)["orderbook_fp"], 10)
        db.execute("INSERT INTO snapshot VALUES(?,?,?,?,?,?,?,?,?)",
                   (ts, a.event, m.get("yes_sub_title"), "kalshi", b["yes_bid"], b["yes_ask"],
                    b["mid"], b["bid_depth"], b["ask_depth"]))

    evj = P.get(f"{P.GAMMA}/events?slug={a.slug}")
    for m in (evj[0].get("markets") if evj else []):
        q = m.get("question") or ""
        if "vs." not in q or "Spread" in q:
            continue
        tokens = json.loads(m.get("clobTokenIds") or "[]")
        if not tokens:
            continue
        b = P.book(tokens[0])
        db.execute("INSERT INTO snapshot VALUES(?,?,?,?,?,?,?,?,?)",
                   (ts, a.event, q, "polymarket", b["bid"], b["ask"], b["mid"],
                    b["bid_depth"], b["ask_depth"]))

    db.commit()
    rows = db.execute("SELECT venue, side, mid FROM snapshot WHERE ts=?", (ts,)).fetchall()
    print(f"snapshot {ts}: " + ", ".join(f"{v}/{s}={m}" for v, s, m in rows))

    out = subprocess.run([sys.executable, "hunt.py", "--book", "czr_tab.json",
                          "--covers", "covers.json", "--min-edge", "0.02"],
                         capture_output=True, text=True).stdout
    home = a.event.split(" at ")[1].split()[0].lower()
    import re
    pat = re.compile(r"^(spread|total)\s+(.+?)\s+([+-]?\d+\.\d)\s+([\d.]+)\s+([\d.]+)\s+([+-][\d.]+)\s+(.+)$")
    picks = []
    for line in out.splitlines():
        m = pat.match(line)
        if m and home in line.lower():
            picks.append((m.group(2).strip("| "), float(m.group(3)), float(m.group(4)) / 100,
                          float(m.group(5)) / 100, float(m.group(6))))
            key = f"{m.group(1)}|{m.group(2).strip('| ')}|{m.group(3)}"
            db.execute("INSERT INTO picks VALUES(?,?,?,?,?,?,?,?)",
                       (ts, a.event, m.group(2).strip("| "), float(m.group(3)),
                        float(m.group(4)) / 100, float(m.group(5)) / 100, float(m.group(6)), key))
    db.commit()
    for name, ln, fair, posted, edge in picks:
        print(f"PICK {name} {ln:+} fair {fair*100:.2f} posted {posted*100:.2f} edge {edge:+.2f}%")
    return 0


if __name__ == "__main__":
    sys.exit(main())
