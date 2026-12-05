#!/usr/bin/env python3
"""bettingpros — parse BettingPros model projections (an independent model, not a book).

Their projection pages render a table per sport with the open line, the best available price, the model's own
projection, a cover probability and a projection EV. That is a second opinion with a stated number, which is what a
training feature needs — a book price only tells you what the market thinks, this tells you what someone's model
thinks.

The pages are behind Akamai for plain curl and render client-side, so the text is captured in a browser context and
saved; this parser turns that text into rows.

  python3 bettingpros.py --text bp_totals.txt --sport nfl --market total --out bp.csv
"""
import argparse, csv, re

TEAM = re.compile(r"^[A-Z]{2,4}$")
REC = re.compile(r"^\(\d+-\d+(-\d+)?\)$")
LINE = re.compile(r"^(O|U|[A-Z]{2,4})\s*(-?\d+(?:\.\d+)?)?$")
ODDS = re.compile(r"^\(([+-]\d{3,4})\)$")
DATE = re.compile(r"^(\d{2}/\d{2}/\d{2})")


def parse(text, sport, market):
    lines = [l.strip() for l in text.splitlines()]
    rows, i, pending = [], 0, None
    while i < len(lines):
        if TEAM.match(lines[i]) and i + 1 < len(lines) and REC.match(lines[i + 1]):
            team, rec = lines[i], lines[i + 1]
            vals = lines[i + 2:i + 12]
            open_side = open_odds = best_side = best_odds = proj = cover = ev = pick = None
            k = 0
            while k < len(vals) and vals[k]:
                m = LINE.match(vals[k])
                if m and open_side is None:
                    open_side = vals[k]
                    if k + 1 < len(vals) and ODDS.match(vals[k + 1]):
                        open_odds = ODDS.match(vals[k + 1]).group(1); k += 1
                    elif m.group(2):
                        proj = m.group(2)
                elif m and best_side is None:
                    best_side = vals[k]
                    if k + 1 < len(vals) and ODDS.match(vals[k + 1]):
                        best_odds = ODDS.match(vals[k + 1]).group(1); k += 1
                elif re.match(r"^\d{1,3}%$", vals[k]):
                    cover = vals[k]
                elif re.match(r"^[+-]?\d+\.?\d*%$", vals[k]) and ev is None:
                    ev = vals[k]
                elif re.match(r"^(O|U|HOME|AWAY|[A-Z]{2,4})$", vals[k]) and pick is None:
                    pick = vals[k]
                k += 1
            row = {"sport": sport, "market": market, "team": team, "record": rec,
                   "open": open_side, "open_odds": open_odds, "best": best_side, "best_odds": best_odds,
                   "projection": proj, "cover_prob": cover, "projection_ev": ev, "pick": pick,
                   "date": "", "opponent": ""}
            if pending:
                pending["opponent"] = team
                pending = None
            else:
                pending = row
                rows.append(row)
            # the date sits a few lines below the pair
            for j in range(i, min(i + 14, len(lines))):
                m = DATE.match(lines[j])
                if m:
                    row["date"] = m.group(1)
                    break
            i += 2
            continue
        i += 1
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", required=True)
    ap.add_argument("--sport", default="nfl")
    ap.add_argument("--market", default="total")
    ap.add_argument("--out", default="bp.csv")
    a = ap.parse_args()
    rows = parse(open(a.text).read(), a.sport, a.market)
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ["team"])
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} rows -> {a.out}")
    for r in rows[:3]:
        print(f"  {r['team']} v {r['opponent']} open {r['open']} best {r['best']} proj {r['projection']} "
              f"cover {r['cover_prob']} ev {r['projection_ev']}")


if __name__ == "__main__":
    main()
