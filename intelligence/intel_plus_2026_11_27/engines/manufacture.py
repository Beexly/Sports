#!/usr/bin/env python3
"""manufacture — reconstruct how a line is actually built, and measure our reproduction against the books.

The process, in the order it happens:

  1. fair number      sharp book (Pinnacle) quotes first; its de-vigged price *is* the fair probability
  2. hold             each book adds its margin: 5.0 % ML / 4.7 % spread at Pinnacle, less at the soft books
  3. skew             the number is shaded toward the side the liability is on (money, not tickets)
  4. period derivation a half line is not modelled separately — it is the full-game line × 0.500 (measured
                      median 0.500, p10 0.481, p90 0.508 over 181 NBA games), then held and skewed again
  5. limits           max payout rules cap how far the skew can run before the number is pulled

This engine fits step 3 on captured data and reports mean absolute error against the real posted line.

  python3 manufacture.py --fit            # skew coefficient per market
  python3 manufacture.py --reproduce      # our posted line vs the book's, MAE in points
"""
import argparse, sqlite3, statistics, sys
import pinnacle as P

HALF_RATIO = 0.5


def pin_map(sports):
    """mascot-pair -> pinnacle event id, for joining our capture to the sharp price."""
    out = {}
    for sport in sports:
        try:
            for m in P.matchups(sport):
                a = (m.get("away") or m.get("awayName") or "").split()[-1].lower()
                h = (m.get("home") or m.get("homeName") or "").split()[-1].lower()
                if a and h:
                    out[(sport, f"{a} at {h}")] = m["id"]
        except Exception:
            continue
    return out


def rows(db, sports, market=None):
    """join splits -> pinnacle fair line and probability, per side."""
    q = """SELECT s.sport, s.event, s.market, s.side, AVG(s.line), AVG(s.odds), AVG(s.money_pct),
                  AVG(s.ticket_pct), COUNT(*)
           FROM splits s GROUP BY s.sport, s.event, s.market, s.side"""
    out = []
    for sport, event, market_, side, line, odds, money, ticket, n in db.execute(q):
        if sport not in sports or money is None or ticket is None or (market and market != market_):
            continue
        out.append({"sport": sport, "event": event, "market": market_, "side": side, "line": line,
                    "odds": odds, "gap": money - ticket, "books": n})
    return out


def fair_for(db, pid, market, side):
    m = {"moneyline": "moneyline", "spread": "spread", "total": "total"}[market]
    d = {"home": "home", "away": "away", "over": "over", "under": "under"}[side]
    r = db.execute("""SELECT line, fair FROM pin_periods WHERE event=? AND period='event' AND market=? AND side=?""",
                   (pid, m, d)).fetchone()
    return r if r else (None, None)


def fit_ols_ci(xs, ys):
    """OLS slope, intercept, and 95% confidence interval [ci_low, ci_high] on slope."""
    n = len(xs)
    if n < 3:
        return 0.0, 0.0, 0.0, 0.0, 0.0
    mx, my = statistics.mean(xs), statistics.mean(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx <= 0:
        return 0.0, my, 0.0, 0.0, 0.0
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    icpt = my - slope * mx
    sse = sum((y - (icpt + slope * x)) ** 2 for x, y in zip(xs, ys))
    se = (sse / max(1, n - 2) / sxx) ** 0.5
    z95 = 1.96
    return slope, icpt, se, slope - z95 * se, slope + z95 * se


def fit(db, sports, market):
    """regress (book line - fair line) on public money gap, with 95% CI."""
    pm = pin_map(sports)
    xs, ys = [], []
    for r in rows(db, sports, market):
        pid = pm.get((r["sport"], r["event"].lower()))
        if not pid:
            continue
        line, fair = fair_for(db, pid, r["market"], r["side"])
        if line is None:
            continue
        xs.append(r["gap"])
        ys.append(r["line"] - line)
    if len(xs) < 8:
        print(f"[{market}] only {len(xs)} joinable rows")
        return 0.0, 0.0
    slope, icpt, se, ci_lo, ci_hi = fit_ols_ci(xs, ys)
    print(f"[{market}] n={len(xs)}  slope={slope:.4f} (95% CI [{ci_lo:.4f}, {ci_hi:.4f}], SE={se:.4f})  intercept={icpt:.3f}")
    print("read: a 10-point money-over-ticket gap moves the posted line ~"
          f"{abs(slope) * 10:.2f} pts away from fair")
    return slope, icpt


def reproduce(db, sports, market, slope, icpt):
    pm = pin_map(sports)
    err = []
    for r in rows(db, sports, market):
        pid = pm.get((r["sport"], r["event"].lower()))
        if not pid:
            continue
        line, fair = fair_for(db, pid, r["market"], r["side"])
        if line is None:
            continue
        ours = line + slope * r["gap"] + icpt
        err.append(abs(ours - r["line"]))
    if not err:
        sys.exit("no joinable rows")
    print(f"[{market}] n={len(err)}  MAE {statistics.mean(err):.3f} pts  median {statistics.median(err):.3f}")
    for q in (0.5, 0.9):
        print(f"p{int(q*100)} {sorted(err)[min(len(err)-1, int(q*len(err)))]:.3f}")


def imp(a):
    return 100 / (a + 100) if a > 0 else -a / (-a + 100)


def prob_reproduce(db, sports, market):
    """prob-space comparison: our posted prob vs the book's raw implied, per side."""
    pm = pin_map(sports)
    err, ours_v, book_v, ys = [], [], [], []
    for r in rows(db, sports, market):
        pid = pm.get((r["sport"], r["event"].lower()))
        if not pid or r["odds"] is None:
            continue
        _, fair = fair_for(db, pid, r["market"], r["side"])
        if fair is None:
            continue
        shift = -0.0015 * r["gap"]        # 10 gap pts ~ 1.5 prob pts of skew
        ours = min(0.99, max(0.01, fair + shift))
        book = imp(r["odds"])
        err.append(abs(ours - book))
        ours_v.append(ours); book_v.append(book)
    if not err:
        print(f"[{market}] no joinable rows for probability repro")
        return
    print(f"[{market}] n={len(err)}  mean|our-book| {statistics.mean(err)*100:.2f} prob pts  "
          f"book mean {statistics.mean(book_v)*100:.1f}%  ours mean {statistics.mean(ours_v)*100:.1f}%")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sports", nargs="+", default=["nba", "nfl", "nhl"])
    ap.add_argument("--fit", action="store_true")
    ap.add_argument("--reproduce", action="store_true")
    a = ap.parse_args()
    db = sqlite3.connect("odds.db")
    for market in ("moneyline", "spread", "total"):
        slope, icpt = fit(db, a.sports, market)
        if a.reproduce and slope:
            reproduce(db, a.sports, market, slope, icpt)
        if a.reproduce:
            prob_reproduce(db, a.sports, market)


if __name__ == "__main__":
    main()
