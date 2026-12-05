#!/usr/bin/env python3
"""nightlab - the overnight capture/settle/fit loop.

Every cycle it captures Pinnacle player props (sharp fair, real limits, no paywall), appends them to a timestamped
snapshot table so line movement accumulates, grades any fixture that has finished against ESPN box scores, and refits
the calibrator on everything settled so far. Each cycle appends one row to calibration_log.csv and rewrites
docs/NIGHTLAB.md.

  python3 nightlab.py --hours 8 --cycle-min 25
"""
import argparse, csv, os, sqlite3, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
DBS = os.path.join(HERE, "pin_snaps.db")


def sh(cmd, timeout=600):
    r = subprocess.run(cmd, shell=True, cwd=HERE, capture_output=True, text=True, timeout=timeout)
    return (r.returncode, (r.stdout or "") + (r.stderr or ""))


def snapshots():
    """Copy the latest capture into a timestamped table - the only way prop line movement becomes measurable."""
    db = sqlite3.connect(DBS, timeout=30)
    db.execute("PRAGMA busy_timeout=20000")
    db.execute("""CREATE TABLE IF NOT EXISTS pin_props_snap (
        ts INTEGER, sport TEXT, date TEXT, away TEXT, home TEXT, player TEXT, market TEXT, period INTEGER,
        line REAL, side TEXT, price INTEGER, fair REAL, limit_amount REAL,
        PRIMARY KEY (ts, sport, date, player, market, line, side))""")
    path = os.path.join(HERE, "pin_live.csv")
    if not os.path.exists(path):
        return 0, "no capture file"
    ts = int(time.time())
    rows = list(csv.DictReader(open(path)))
    n = 0
    for r in rows:
        try:
            db.execute("INSERT OR REPLACE INTO pin_props_snap VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                       (ts, r["sport"], r.get("date", ""), r.get("away", ""), r.get("home", ""),
                        r["player"], r["market"], int(float(r["period"] or 0)), float(r["line"] or 0),
                        r["side"], int(float(r["price"] or 0)), float(r["fair"] or 0), float(r["limit"] or 0)))
            n += 1
        except (ValueError, KeyError):
            continue
    db.commit()
    total = db.execute("SELECT count(*) FROM pin_props_snap").fetchone()[0]
    db.close()
    return n, f"{n} rows this snap, {total} total, {len({r['date'] for r in rows})} fixture dates"


def cycle(n):
    log = []
    rc, out = sh("python3 pinnacle_props.py --sports nhl nba nfl --max 60 --out pin_live.csv", 900)
    log.append(f"capture rc={rc} {out.strip().splitlines()[-1] if out.strip() else ''}")
    n_rows, snap_msg = snapshots()
    log.append(f"snapshot {snap_msg}")

    rc, out = sh("python3 pin_settle.py --snaps pin_snaps.db --out props.db", 900)
    tail = [x for x in out.strip().splitlines() if x][-1:] or [""]
    log.append(f"settle rc={rc} {tail[0]}")

    for lg in ("nhl", "nba", "nfl"):
        rc, out = sh(f"python3 prop_fit.py --league {lg} --min-n 60 --db props.db", 600)
        fits = [x for x in out.strip().splitlines() if x.startswith("POOLED")]
        log.append(f"fit {lg}: {fits[0] if fits else out.strip().splitlines()[-1] if out.strip() else 'no data'}")
    return log


def write_status(cycles, stop_at, notes):
    path = os.path.join(HERE, "..", "docs", "NIGHTLAB.md")
    lines = ["# Nightlab — capture, settle, refit", "",
             f"Started {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime(start))}, "
             f"freeze {time.strftime('%H:%M UTC', time.gmtime(stop_at))}, cycles so far **{cycles}**.", "",
             "Every cycle: Pinnacle player props (sharp fair, real limits) -> timestamped snapshot -> ESPN box-score"
             " settlement -> refit of `p_cal = sigmoid(a + b*logit(p_fair))`.", "",
             "Nothing here is a pick. It is the sample the calibrator needs, growing.", "",
             "## Last cycle", ""]
    lines += [f"- {n}" for n in notes]
    lines += ["", "## Cumulative", "", f"- snapshots: {snap_count()}", "",
              "See `calibration_log.csv` for the per-cycle series."]
    open(path, "w").write("\n".join(lines) + "\n")


def snap_count():
    try:
        db = sqlite3.connect(DBS, timeout=20)
        n = db.execute("SELECT count(*) FROM pin_props_snap").fetchone()[0]
        s = db.execute("SELECT count(*) FROM pin_settled").fetchone()[0] if _has(db, "pin_settled") else 0
        db.close()
        return f"{n} price rows, {s} settled"
    except sqlite3.Error:
        return "0"


def _has(db, table):
    return db.execute("SELECT count(*) FROM sqlite_master WHERE name=?", (table,)).fetchone()[0] > 0


def main():
    global start
    ap = argparse.ArgumentParser()
    ap.add_argument("--hours", type=float, default=8.0)
    ap.add_argument("--cycle-min", type=float, default=25.0)
    ap.add_argument("--once", action="store_true")
    a = ap.parse_args()
    start = time.time()
    stop_at = start + a.hours * 3600
    csv_path = os.path.join(HERE, "calibration_log.csv")
    new = not os.path.exists(csv_path)
    fh = open(csv_path, "a", newline="")
    w = csv.writer(fh)
    if new:
        w.writerow(["ts", "cycles", "capture", "snapshot", "settle", "nhl_fit", "nba_fit", "nfl_fit"])
    cycles = 0
    while True:
        cycles += 1
        notes = cycle(cycles)
        w.writerow([int(time.time()), cycles] + [n.split(" ", 2)[-1][:160] for n in notes[:5]])
        fh.flush()
        write_status(cycles, stop_at, notes)
        print(f"[{time.strftime('%H:%M:%S')}] cycle {cycles}")
        for n in notes:
            print("   ", n)
        if a.once or time.time() + a.cycle_min * 60 > stop_at:
            break
        time.sleep(a.cycle_min * 60)
    print(f"nightlab done: {cycles} cycles")


if __name__ == "__main__":
    main()
