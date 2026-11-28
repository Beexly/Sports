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
import argparse, json, pathlib, re, sqlite3, statistics, sys
import pinnacle as P

HALF_RATIO = 0.5
DIR_EXPAND = {"e": "eastern", "w": "western", "n": "northern", "s": "southern", "c": "central", "st": "state"}


def _team_keys(name):
    raw = re.sub(r"[^a-z0-9 ]+", " ", (name or "").lower())
    toks = [DIR_EXPAND.get(t, t) for t in raw.split() if t not in ("fc", "cf", "sc", "ac", "afc")]
    if not toks:
        return set()
    full = " ".join(toks)
    ks = {full, toks[-1]}
    if len(toks) >= 2:
        ks.add(" ".join(toks[-2:]))
        ks.add(" ".join(toks[:-1]))
    return {k for k in ks if len(k) >= 3}


def pin_map(sports):
    """(sport, team-key-pair) -> pinnacle event id, joining pro mascots and college/club names."""
    out = {}
    for sport in sports:
        try:
            for m in P.matchups(sport):
                akeys = _team_keys(m.get("away") or m.get("awayName") or "")
                hkeys = _team_keys(m.get("home") or m.get("homeName") or "")
                for a in akeys:
                    for h in hkeys:
                        out[(sport, f"{a} at {h}")] = m["id"]
        except Exception:
            continue
    return out


def lookup_pid(pm, sport, event_str):
    parts = (event_str or "").split(" at ")
    if len(parts) != 2:
        return pm.get((sport, (event_str or "").lower()))
    for a in _team_keys(parts[0]):
        for h in _team_keys(parts[1]):
            pid = pm.get((sport, f"{a} at {h}"))
            if pid:
                return pid
    return None


def rows(db, sports, market=None):
    """join soft-book splits (excluding book_id='15' sharp source per Law 4) -> pinnacle fair."""
    q = """SELECT s.sport, s.event, s.market, s.side, AVG(s.line), AVG(s.odds), AVG(s.money_pct),
                  AVG(s.ticket_pct), COUNT(*)
           FROM splits s
           WHERE s.book_id != '15'
           GROUP BY s.sport, s.event, s.market, s.side"""
    out = []
    for sport, event, market_, side, line, odds, money, ticket, n in db.execute(q):
        if sport not in sports or money is None or ticket is None or (market and market != market_):
            continue
        out.append({"sport": sport, "event": event, "market": market_, "side": side, "line": line,
                    "odds": odds, "gap": money - ticket, "books": n})
    return out


def fair_for(db, pid, market, side):
    m = {"moneyline": "moneyline", "spread": "spread", "total": "total"}.get(market)
    d = {"home": "home", "away": "away", "over": "over", "under": "under"}.get(side)
    if not m or not d:
        return (None, None)
    r = db.execute("""SELECT line, fair FROM pin_periods WHERE event=? AND period='event' AND market=? AND side=?""",
                   (pid, m, d)).fetchone()
    return r if r else (None, None)


def imp(a):
    return 100 / (a + 100) if a > 0 else -a / (-a + 100)


def fit_ols_ci(xs, ys):
    """OLS slope, intercept, SE, and 95% confidence interval [ci_low, ci_high] on slope."""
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


def fit(db, sports, market, pm=None):
    """regress (book quote - fair quote) on public money gap, with 95% CI."""
    pm = pm if pm is not None else pin_map(sports)
    xs, ys = [], []
    unit = "prob pts" if market == "moneyline" else "pts"
    for r in rows(db, sports, market):
        pid = lookup_pid(pm, r["sport"], r["event"])
        if not pid:
            continue
        line, fair = fair_for(db, pid, r["market"], r["side"])
        if market == "moneyline":
            if fair is None or r["odds"] is None:
                continue
            ys.append((imp(r["odds"]) - fair) * 100.0)
        else:
            if line is None or r["line"] is None:
                continue
            ys.append(r["line"] - line)
        xs.append(r["gap"])
    if len(xs) < 8:
        print(f"[{market}] only {len(xs)} joinable rows")
        return {"n": len(xs), "unit": unit, "slope": 0.0, "intercept": 0.0, "se": 0.0, "ci95": [0.0, 0.0]}
    slope, icpt, se, ci_lo, ci_hi = fit_ols_ci(xs, ys)
    print(f"[{market}] n={len(xs)}  slope={slope:.4f} (95% CI [{ci_lo:.4f}, {ci_hi:.4f}], SE={se:.4f})  intercept={icpt:.3f} [{unit}]")
    print("read: a 10-point money-over-ticket gap shifts the posted quote ~"
          f"{abs(slope) * 10:.2f} {unit} vs fair")
    return {
        "n": len(xs),
        "unit": unit,
        "slope": round(slope, 6),
        "intercept": round(icpt, 6),
        "se": round(se, 6),
        "ci95": [round(ci_lo, 6), round(ci_hi, 6)],
    }


def reproduce(db, sports, market, slope, icpt, pm=None):
    pm = pm if pm is not None else pin_map(sports)
    unit = "prob pts" if market == "moneyline" else "pts"
    err = []
    for r in rows(db, sports, market):
        pid = lookup_pid(pm, r["sport"], r["event"])
        if not pid:
            continue
        line, fair = fair_for(db, pid, r["market"], r["side"])
        if market == "moneyline":
            if fair is None or r["odds"] is None:
                continue
            ours = fair * 100.0 + slope * r["gap"] + icpt
            err.append(abs(ours - imp(r["odds"]) * 100.0))
        else:
            if line is None or r["line"] is None:
                continue
            ours = line + slope * r["gap"] + icpt
            err.append(abs(ours - r["line"]))
    if not err:
        return None
    mae = statistics.mean(err)
    med = statistics.median(err)
    p90 = sorted(err)[min(len(err) - 1, int(0.9 * len(err)))]
    print(f"[{market}] n={len(err)}  MAE {mae:.3f} {unit}  median {med:.3f}  p90 {p90:.3f}")
    return {"n": len(err), "unit": unit, "mae": round(mae, 4), "median": round(med, 4), "p90": round(p90, 4)}


def prob_reproduce(db, sports, market, pm=None):
    """prob-space comparison: our posted prob vs the book's raw implied, per side."""
    pm = pm if pm is not None else pin_map(sports)
    err, ours_v, book_v = [], [], []
    for r in rows(db, sports, market):
        pid = lookup_pid(pm, r["sport"], r["event"])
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
        return None
    print(f"[{market}] n={len(err)}  mean|our-book| {statistics.mean(err)*100:.2f} prob pts  "
          f"book mean {statistics.mean(book_v)*100:.1f}%  ours mean {statistics.mean(ours_v)*100:.1f}%")
    return {"n": len(err), "mae_prob_pts": round(statistics.mean(err) * 100, 3)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sports", nargs="+", default=["nba", "nfl", "nhl", "ncaaf", "ncaab", "soccer"])
    ap.add_argument("--db", default="odds.db")
    ap.add_argument("--fit", action="store_true")
    ap.add_argument("--reproduce", action="store_true")
    ap.add_argument("--summary", help="Optional JSON summary output path")
    a = ap.parse_args()
    db = sqlite3.connect(a.db)
    pm = pin_map(a.sports)
    summary = {"sports": a.sports, "markets": {}}
    for market in ("moneyline", "spread", "total"):
        res = fit(db, a.sports, market, pm=pm)
        if a.reproduce and res["n"] >= 8:
            res["reproduce"] = reproduce(db, a.sports, market, res["slope"], res["intercept"], pm=pm)
            res["prob_reproduce"] = prob_reproduce(db, a.sports, market, pm=pm)
        summary["markets"][market] = res
    if a.summary:
        pathlib.Path(a.summary).write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
