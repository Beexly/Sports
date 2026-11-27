"""Throwaway sweep: one detection pass per tape, then threshold filtering."""
import sqlite3, tempfile, itertools
from pathlib import Path
import move_detect as md

tapes = []
for seed in range(1, 6):
    db = str(Path(tempfile.mkdtemp()) / f"s{seed}.db")
    _, inj = md.generate(db, markets=10, minutes=25, seed=seed)
    con = sqlite3.connect(db)
    evs = md.detect(con, md.Config(z_fire=1.5, vel_fire=0.0, severity_fire=0.0,
                                   imb_fire=0.0), emit_all=False)
    # emit_all path bypasses the direction/imb agreement test; rebuild by hand
    tapes.append((evs, inj))
print("candidates", [len(e) for e, _ in tapes])


def apply(evs, zf, vf, sf, cd=90.0, ov=25.0):
    last = {}
    out = []
    for e in evs:
        if abs(e.z) < zf or abs(e.vel_bps) < vf or e.severity < sf:
            continue
        key = (e.market, e.direction)
        p = last.get(key)
        if p and e.ts - p[0] < cd and e.severity < p[1] + ov:
            continue
        last[key] = (e.ts, e.severity)
        out.append(e)
    return out


rows = []
for zf, vf, sf in itertools.product((2.5, 3.0, 3.5, 4.0, 5.0), (4.0, 8.0, 12.0, 16.0), (55.0, 60.0, 65.0, 70.0)):
    tp = fp = fn = fired = 0
    for evs, inj in tapes:
        kept = apply(evs, zf, vf, sf)
        s = md.score(kept, inj)
        tp += s["tp"]; fp += s["fp"]; fn += s["fn"]; fired += s["fired"]
    prec = tp / fired if fired else 0
    rec = tp / (tp + fn) if tp + fn else 0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0
    rows.append((round(f1, 3), round(prec, 3), round(rec, 3), zf, vf, sf, fired))

rows.sort(reverse=True)
print(f"{'f1':>5} {'prec':>5} {'rec':>5} {'zf':>4} {'vf':>4} {'sf':>4} {'fired':>5}")
for r in rows[:12]:
    print(f"{r[0]:>5} {r[1]:>5} {r[2]:>5} {r[3]:>4} {r[4]:>4} {r[5]:>4} {r[6]:>4}")
print("\nrecall-priority (prec>=0.6):")
for r in sorted([x for x in rows if x[1] >= 0.6], key=lambda x: -x[2])[:6]:
    print(r)
