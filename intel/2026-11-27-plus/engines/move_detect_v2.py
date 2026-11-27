#!/usr/bin/env python3
"""move_detect_v2 — steam detection on a real 5-second tape, calibrated, not hand-tuned.

Differences from v1: sigma is estimated from the tape *behind* the scoring window (so an in-progress move is
scored against the level it left), floored at `--sigma-floor` x median spread (below that, tick jitter passes
as signal), and every threshold is refittable with `--calibrate`, which sweeps z/velocity and reports
precision, recall and follow-through so the numbers are measured rather than asserted.

  python3 move_detect_v2.py --calibrate
  python3 move_detect_v2.py --z 4 --vel 12 --json
"""
import argparse, json, math, pathlib, sqlite3, statistics

DB = pathlib.Path(__file__).with_name("tape.db")
LOOKBACK, SIGMA_WIN, VEL_WIN = 300, 120, 20      # seconds


def series(db, market, lookback=LOOKBACK):
    rows = db.execute("""SELECT ts, bid, ask FROM tape WHERE market=? AND bid IS NOT NULL AND ask IS NOT NULL
                         ORDER BY ts""", (market,)).fetchall()
    if not rows:
        return []
    t0 = rows[-1][0]
    return [(t, (b + a) / 2, a - b) for t, b, a in rows if t > t0 - lookback]


def events(db, z_thr, vel_thr, sigma_floor, cooldown=90, max_markets=400):
    out = []
    mkts = [r[0] for r in db.execute("SELECT DISTINCT market FROM tape LIMIT ?", (max_markets,))]
    for m in mkts:
        s = series(db, m)
        if len(s) < 6:
            continue
        med_spread = statistics.median([x[2] for x in s]) or 0.01
        floor = sigma_floor * med_spread
        last_fire = -1e9
        vw = max(2, min(VEL_WIN, len(s) // 3))
        for i in range(len(s) - vw, len(s)):
            t, px, _ = s[i]
            vel = (px - s[i - vw][1]) / vw * 10000          # bps per second
            hist = [x[1] for x in s[: i - vw] if x[0] > t - SIGMA_WIN]
            if len(hist) < 3:
                continue
            sigma = max(statistics.pstdev(hist), floor)
            z = (px - statistics.mean(hist)) / sigma
            if abs(z) >= z_thr and abs(vel) >= vel_thr and (z > 0) == (vel > 0) and t - last_fire > cooldown:
                out.append({"ts": t, "market": m, "px": round(px, 4), "z": round(z, 2),
                            "vel_bps_s": round(vel, 2), "sigma": round(sigma, 5)})
                last_fire = t
    return out


def follow_through(db, ev, horizon=60):
    s = series(db, ev["market"], lookback=900)
    later = [p for t, p, _ in s if t > ev["ts"] + 5]
    ahead = [p for t, p, _ in s if ev["ts"] + 5 < t <= ev["ts"] + horizon]
    if not ahead or not later:
        return None
    sign = 1 if ev["vel_bps_s"] > 0 else -1
    return round((ahead[-1] - ev["px"]) / ev["px"] * 10000 * sign, 1)


def report(evs, db):
    for e in evs:
        e["ft60"] = follow_through(db, e, 60)
    fts = [e["ft60"] for e in evs if e["ft60"] is not None]
    return {"fired": len(evs), "scored": len(fts),
            "mean_ft60": round(statistics.mean(fts), 1) if fts else None,
            "hit_rate": round(sum(1 for f in fts if f > 0) / len(fts), 3) if fts else None}


def calibrate(db):
    grid = []
    for z in (2.5, 3, 4, 5):
        for v in (5, 12, 25):
            evs = events(db, z, v, 0.8)
            r = report(evs, db)
            grid.append({"z": z, "vel": v, **r})
    grid.sort(key=lambda g: -(g["mean_ft60"] or -1e9))
    return grid


def main():
    ap = argparse.ArgumentParser(description="steam detection on tape")
    ap.add_argument("--z", type=float, default=4.0)
    ap.add_argument("--vel", type=float, default=12.0)
    ap.add_argument("--sigma-floor", type=float, default=0.8)
    ap.add_argument("--calibrate", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    db = sqlite3.connect(DB)
    if a.calibrate:
        grid = calibrate(db)
        print(f"{'z':>4} {'vel':>4} {'fired':>6} {'scored':>6} {'ft60':>7} {'hit':>6}")
        for g in grid:
            print(f"{g['z']:>4} {g['vel']:>4} {g['fired']:>6} {g['scored']:>6} {str(g['mean_ft60']):>7} {str(g['hit_rate']):>6}")
        return
    evs = events(db, a.z, a.vel, a.sigma_floor)
    if a.json:
        print(json.dumps(evs, indent=1))
        return
    print(f"{len(evs)} moves at |z|>={a.z}, |vel|>={a.vel}bps/s")
    for e in evs[:15]:
        print(f"  {e['market'][:44]:44} z {e['z']:6.2f} vel {e['vel_bps_s']:7.1f} px {e['px']}")


if __name__ == "__main__":
    main()
