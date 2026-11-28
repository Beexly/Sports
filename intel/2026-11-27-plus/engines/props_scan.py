#!/usr/bin/env python3
"""props_scan — prop edge list: best price against the calibrated cross-book fair.

Combines the multi-book feed with the calibration: de-vig across books for a fair, correct that fair for the measured
over-confidence, then rank every side whose best available price still beats it. The correction is what stops the list
filling with chalk.

  python3 props_scan.py --min-edge 0.04 --top 25
"""
import argparse, sqlite3, statistics
import prop_price


def imp(a):
    return 100 / (a + 100) if a > 0 else -a / (-a + 100)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="odds.db")
    ap.add_argument("--min-edge", type=float, default=0.04)
    ap.add_argument("--top", type=int, default=25)
    ap.add_argument("--raw", action="store_true", help="deprecated alias for --calibrator raw")
    ap.add_argument("--calibrator", choices=["raw", "book", "kalshi"], default="raw",
                    help="raw = no correction; book = temperature only (b=0); kalshi = the binary-market pair")
    ap.add_argument("--league", help="restrict to one league (NBA, NHL, CFB, CBB, NFL)")
    a = ap.parse_args()

    db = sqlite3.connect(a.db)
    where = "WHERE fair_over IS NOT NULL" + (f" AND upper(league)=upper('{a.league}')" if a.league else "")
    rows = db.execute(f"""SELECT player, team, stat, line, book, over, under, fair_over, minutes, b2b, injury
                          FROM book_props {where}""").fetchall()
    if not rows:
        raise SystemExit("no captured props with a fair price")

    best = {}
    for player, team, stat, line, book, over, under, fair, minutes, b2b, injury in rows:
        k = (player, stat, line)
        if fair is None:
            continue
        for side, price in (("over", over), ("under", under)):
            if price is None:
                continue
            # correct the over once and mirror it, so the two sides still sum to 1
            mode = "raw" if a.raw else a.calibrator
            slope, icpt = prop_price.PRESETS[mode]
            pc = prop_price.correct(fair, slope, icpt)
            p_corr = pc if side == "over" else 1 - pc
            edge = p_corr - imp(price)
            if edge > (best.get(k + (side,)) or (-9,))[0]:
                best[k + (side,)] = (edge, book, price, p_corr, minutes, b2b, injury, team)

    picks = [(v[0], k, v) for k, v in best.items() if v[0] >= a.min_edge]
    picks.sort(reverse=True)
    print(f"{len(picks)} sides clear {a.min_edge} against the {mode} fair")
    print(f"{'edge':>6}  {'player':22} {'stat':6} {'line':>6} {'side':5} {'book':12} {'price':>6} {'fair':>6}")
    for edge, (player, stat, line, side), (_, book, price, p_corr, minutes, b2b, injury, team) in picks[:a.top]:
        flag = " B2B" if b2b else ""
        inj = f" {injury}" if injury else ""
        print(f"{edge*100:5.1f}%  {player[:22]:22} {stat[:6]:6} {line:6} {side:5} {book:12} {price:6} "
              f"{p_corr:6.3f}{flag}{inj}")


if __name__ == "__main__":
    main()
