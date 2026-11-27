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
LOOKBACK, SIGMA_WIN, VEL_WIN = 1800, 600, 20      # seconds


def series(db, market, lookback=LOOKBACK):
    rows = db.execute("""SELECT ts, bid, ask FROM tape WHERE market=? AND bid IS NOT NULL AND ask IS NOT NULL
                         ORDER BY ts""", (market,)).fetchall()
    if not rows:
        return []
    t0 = rows[-1][0]
    return [(t, (b + a) / 2, a - b) for t, b, a in rows if t > t0 - lookback]


def events(db, z_thr, vel_thr, sigma_floor, cooldown=90, max_markets=400):
    out = []
    mkts = [r[0] for r in db.execute(
        "SELECT market FROM tape WHERE bid IS NOT NULL AND ask IS NOT NULL GROUP BY market "
        "ORDER BY COUNT(*) DESC LIMIT ?", (max_markets,))]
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
            if len(hist) < 3:                       # short tape: fall back to everything behind the window
                hist = [x[1] for x in s[: i - vw]]
            if len(hist) < 3:
                continue
            sigma = max(statistics.pstdev(hist), floor, 0.002)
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


def calibrate(db, ft_min=25):
    """Sweep z and velocity; label reality by follow-through, so precision/recall are measurable on unlabelled tape.

    A fired move counts as real when the price continues in its direction by >= ft_min bps within 60 s.
    Truth set = the union of hits from the loosest cell, so recall is relative to everything detectable.
    """
    grid, truth = [], set()
    cells = [(z, v) for z in (1.5, 2.0, 2.5, 3.0, 4.0, 5.0) for v in (0.5, 1, 2, 4, 8, 12)]
    for z, v in cells:
        evs = events(db, z, v, 0.8)
        for e in evs:
            e["ft60"] = follow_through(db, e, 60)
        if z == 1.5 and v == 0.5:
            truth = {(e["market"], e["ts"]) for e in evs if (e["ft60"] or 0) >= ft_min}
        grid.append({"z": z, "vel": v, "events": evs})
    out = []
    for g in grid:
        evs = g["events"]
        hits = [e for e in evs if (e["ft60"] or 0) >= ft_min]
        fired = len(evs)
        tp = len(hits)
        fp = fired - tp
        fn = max(0, len(truth) - tp)
        prec = tp / fired if fired else 0.0
        rec = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
        fts = [e["ft60"] for e in evs if e["ft60"] is not None]
        out.append({"z": g["z"], "vel": g["vel"], "fired": fired, "tp": tp, "fp": fp,
                    "precision": round(prec, 3), "recall": round(rec, 3), "f1": round(f1, 3),
                    "fp_rate": round(fp / fired, 3) if fired else None,
                    "mean_ft30": round(statistics.mean([follow_through(db, e, 30) or 0 for e in evs[:200]]), 1) if evs else None,
                    "mean_ft60": round(statistics.mean(fts), 1) if fts else None,
                    "hit_rate": round(sum(1 for f in fts if f > 0) / len(fts), 3) if fts else None})
    out.sort(key=lambda r: -r["f1"])
    return out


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
        import csv
        with open("calibration_grid.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(grid[0]))
            w.writeheader(); w.writerows(grid)
        print(f"{'z':>4} {'vel':>4} {'fired':>6} {'tp':>4} {'prec':>6} {'rec':>6} {'f1':>6} {'ft60':>7}")
        for g in grid[:12]:
            print(f"{g['z']:>4} {g['vel']:>4} {g['fired']:>6} {g['tp']:>4} {g['precision']:>6} {g['recall']:>6} {g['f1']:>6} {str(g['mean_ft60']):>7}")
        print(f"\n{len(grid)} cells -> calibration_grid.csv")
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
