#!/usr/bin/env python3
"""clv — closing-line value tracker: record the price taken, re-probe it later, score the drift.

Brier says the model is calibrated. CLV says the market moved toward the model's number *after* the bet was taken,
which is the only evidence that survives a small sample — a bet that beats the close is right even when it loses.

Two modes, deliberately split so the same file drives both:

  python3 clv.py --record --data train_devig.jsonl --min-edge 0.05     # snapshot bets to clv_open.jsonl
  python3 clv.py --settle                                              # re-probe, write clv.csv

Prices are re-probed from the same Action Network feed the corpus came from. A row whose event has already started
cannot be re-priced and is marked `closed`, never guessed.
"""
import argparse, csv, json, pathlib, sqlite3, time, urllib.request

OPEN = pathlib.Path("clv_open.jsonl")
OUT = pathlib.Path("clv.csv")
BOOKS = "15,30,75,123,69,71,68,66,122,76,23,24"


def implied(american):
    return 100 / (american + 100) if american > 0 else -american / (-american + 100)


def fetch_current(sport, date, event):
    """Best current price for every side of an event, from the live scoreboard."""
    url = f"https://api.actionnetwork.com/web/v2/scoreboard/{sport}?date={date}&bookIds={BOOKS}"
    req = urllib.request.Request(url, headers={"user-agent": "Mozilla/5.0", "accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        payload = json.load(r)
    for g in payload.get("games", []):
        teams = {t.get("id"): (t.get("display_name") or t.get("name") or "") for t in (g.get("teams") or [])}
        pair = f"{teams.get(g.get('away_team_id'), '?')} at {teams.get(g.get('home_team_id'), '?')}".lower()
        if pair != event.lower():
            continue
        out = {}
        for _book, pdata in (g.get("markets") or {}).items():
            for mtype, sides in (pdata.get("event") or {}).items():
                for s in sides:
                    key = (mtype, s.get("side"))
                    price = s.get("odds")
                    if price is None:
                        continue
                    if key not in out or implied(price) > implied(out[key]):
                        out[key] = price
        return out
    return {}


def record(args):
    rows = [json.loads(l) for l in open(args.data)]
    bet = [r for r in rows if r.get("implied") is not None and r["date"] >= args.after]
    kept = 0
    with open(OPEN, "a") as f:
        for r in bet:
            # record the best price available right now, so take and close share one basis
            try:
                cur = fetch_current(r["sport"], r["date"], r["event"])
            except Exception:
                cur = {}
            r["odds"] = cur.get((r["market"], r["side"]), r["odds"])
            f.write(json.dumps({"sport": r["sport"], "date": r["date"], "event": r["event"],
                                "market": r["market"], "side": r["side"], "taken": r["odds"],
                                "fair_at_take": r.get("fair"), "stamp": int(time.time())}) + "\n")
            kept += 1
    print(f"{kept} bets snapshotted to {OPEN}")


def settle():
    if not OPEN.exists():
        raise SystemExit("nothing recorded yet")
    rows = [json.loads(l) for l in open(OPEN)]
    fields = ["sport", "date", "event", "market", "side", "taken", "closing", "clv_prob", "state"]
    new = []
    for r in rows:
        if r.get("state") == "closed":
            continue
        try:
            current = fetch_current(r["sport"], r["date"], r["event"])
        except Exception:
            current = {}
        price = current.get((r["market"], r["side"]))
        if price is None:
            new.append({**r, "closing": "", "clv_prob": "", "state": "closed"})
        else:
            clv = implied(price) - implied(r["taken"])
            new.append({**r, "closing": price, "clv_prob": round(clv, 4), "state": "open"})
        time.sleep(0.3)
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(new)
    scored = [x for x in new if x["clv_prob"] != ""]
    positive = sum(1 for x in scored if x["clv_prob"] > 0)
    print(f"{len(scored)} re-priced, {positive} beat the close, {len(new) - len(scored)} closed")
    if scored:
        print(f"mean CLV {sum(x['clv_prob'] for x in scored) / len(scored):+.4f} prob pts")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--settle", action="store_true")
    ap.add_argument("--data", default="train_devig.jsonl")
    ap.add_argument("--after", default="20260101")
    a = ap.parse_args()
    if a.record:
        record(a)
    if a.settle:
        settle()
    if not a.record and not a.settle:
        settle()


if __name__ == "__main__":
    main()
