#!/usr/bin/env python3
"""leadlag — which venue moves first, by cross-correlation at 0–300 s lags.

If venue A leads venue B by 30 s, B's price at t is A's price at t-30. This is the tradeable form of the
"one venue is behind" claim: correlation peaks at a lag and the sign tells you who is late.

  python3 leadlag.py --max-lag 120
  python3 leadlag.py --json
"""
import argparse, bisect, json, pathlib, sqlite3, statistics

DB = pathlib.Path(__file__).with_name("tape.db")


def pairs(db, mtype_filter=None):
    """Yield (fixture, market_type, strike, venue_a, venue_b) that share a rung across venues."""
    q = """SELECT a.fixture, a.market_type, a.strike, a.venue, b.venue
             FROM lad.ladder a JOIN lad.ladder b
               ON a.fixture=b.fixture AND a.market_type=b.market_type AND a.strike=b.strike
              AND a.venue<b.venue AND a.fixture IS NOT NULL AND a.strike IS NOT NULL
            GROUP BY 1,2,3,4,5"""
    for r in db.execute(q):
        if mtype_filter and r[1] != mtype_filter:
            continue
        yield r


def series(db, fixture, mtype, strike, venue, limit=600):
    rows = db.execute("""SELECT t.ts, (t.bid+t.ask)/2 FROM tape t JOIN lad.ladder l
                          ON l.event_id=t.event AND l.strike=? AND l.market_type=? AND l.fixture=?
                         WHERE t.venue=? AND t.bid IS NOT NULL AND t.ask IS NOT NULL
                         ORDER BY t.ts LIMIT ?""", (strike, mtype, fixture, venue, limit)).fetchall()
    return rows


def _locf_lookup(ts_sorted, vals_sorted, target_t, max_staleness_s):
    idx = bisect.bisect_right(ts_sorted, target_t) - 1
    if idx < 0:
        return None
    if (target_t - ts_sorted[idx]) > max_staleness_s:
        return None
    return vals_sorted[idx]


def xcorr(a, b, max_lag, max_staleness_s=15.0):
    """Causal asynchronous cross-correlation comparing a(t) vs LOCF b(t + lag).

    Positive lag > 0 implies venue `a` leads venue `b` by `lag` seconds;
    negative lag < 0 implies venue `b` leads venue `a`.
    """
    if len(a) < 6 or len(b) < 6:
        return []
    a_sorted = sorted((float(t), float(v)) for t, v in a)
    b_sorted = sorted((float(t), float(v)) for t, v in b)
    tb_ts = [t for t, _ in b_sorted]
    tb_vals = [v for _, v in b_sorted]
    out = []
    for lag in range(-int(max_lag), int(max_lag) + 1):
        xs, ys = [], []
        for t, pa in a_sorted:
            pb = _locf_lookup(tb_ts, tb_vals, t + lag, float(max_staleness_s))
            if pb is None:
                continue
            xs.append(pa)
            ys.append(pb)
        if len(xs) < 5:
            continue
        ma, mb = statistics.mean(xs), statistics.mean(ys)
        num = sum((x - ma) * (y - mb) for x, y in zip(xs, ys))
        da = sum((x - ma) ** 2 for x in xs) ** 0.5
        db_ = sum((y - mb) ** 2 for y in ys) ** 0.5
        out.append((lag, num / (da * db_) if da and db_ else 0.0, len(xs)))
    return out


def main():
    ap = argparse.ArgumentParser(description="venue lead/lag by cross-correlation")
    ap.add_argument("--max-lag", type=int, default=120)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    db = sqlite3.connect(DB)
    db.execute(f"ATTACH DATABASE '{DB.with_name('ladders.db')}' AS lad")
    res = []
    for fx, mt, st, va, vb in list(pairs(db))[:40]:
        sa, sb = series(db, fx, mt, st, va), series(db, fx, mt, st, vb)
        for lag, r, n in xcorr(sa, sb, a.max_lag):
            if abs(r) >= 0.5:
                res.append({"fixture": fx, "type": mt, "strike": st, "a": va, "b": vb,
                            "lag_s": lag, "r": round(r, 3), "n": n})
    res.sort(key=lambda x: -abs(x["r"]))
    if a.json:
        print(json.dumps(res[:60], indent=1))
        return
    print(f"{len(res)} correlated lags (|r|>=0.5)")
    for r in res[:12]:
        lead = r["a"] if r["lag_s"] > 0 and r["r"] > 0 else r["b"]
        print(f"  {r['fixture']:22} {r['type']:6} {r['strike']:>6} lag {r['lag_s']:3}s r {r['r']:+.2f} -> {lead} leads")


if __name__ == "__main__":
    main()
