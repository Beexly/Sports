#!/usr/bin/env python3
"""watch_close - sample both venues every interval until kickoff, log every tick, freeze the last."""
from __future__ import annotations
import json, sqlite3, sys, time

import kalshi_engine as K
import polymarket_engine as P

EV = "Denver Broncos at Pittsburgh Steelers"
DB = "prekick.db"
POLY = "42864827561983521910481151530615174857809921277305366787672944862556307420923"
TICKS = []


def one(tag: str) -> dict:
    out = {"t": time.strftime("%H:%M:%SZ", time.gmtime()), "tag": tag}
    try:
        for side in ("DEN", "PIT"):
            b = K.normalise_book(K.get(f"/markets/KXNFLGAME-26NOV27DENPIT-{side}/orderbook",
                                       depth=5)["orderbook_fp"], 5)
            out[f"k_{side}"] = [b["yes_bid"], b["yes_ask"], b["book_imbalance"]]
    except Exception as e:
        out["k"] = str(e)[:40]
    try:
        p = P.book(POLY)
        out["p_den"] = [p["bid"], p["ask"], round(p["bid_depth"])]
    except Exception as e:
        out["p"] = str(e)[:40]
    return out


def main() -> int:
    deadline = time.time() + float(sys.argv[1] if len(sys.argv) > 1 else 540)
    db = sqlite3.connect(DB)
    last = one("open")
    print(json.dumps(last), flush=True)
    while time.time() < deadline:
        time.sleep(45)
        cur = one("tick")
        moved = json.dumps(cur.get("k_DEN")) != json.dumps(last.get("k_DEN")) or \
                json.dumps(cur.get("p_den")) != json.dumps(last.get("p_den"))
        print(json.dumps(cur), flush=True)
        if moved:
            print("*** MOVE", flush=True)
        last = cur
        if moved:
            db.execute("INSERT INTO snapshot VALUES(?,?,?,?,?,?,?,?,?)",
                       (int(time.time()), EV, "DEN", "watch",
                        (cur.get("k_DEN") or [None])[0], (cur.get("k_DEN") or [None, None])[1],
                        None, None, None))
            db.commit()
    db.execute("INSERT INTO snapshot VALUES(?,?,?,?,?,?,?,?,?)",
               (int(time.time()), EV, "DEN", "close",
                (last.get("k_DEN") or [None])[0], (last.get("k_DEN") or [None, None])[1],
                None, None, None))
    db.commit()
    print("FROZEN", json.dumps(last), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
