"""Throwaway sweep 2: real detect() runs, 3 seeds, threshold grid."""
import sqlite3, tempfile, itertools
from pathlib import Path
import move_detect as md

tapes = []
for seed in range(1, 4):
    db = str(Path(tempfile.mkdtemp()) / f"s{seed}.db")
    _, inj = md.generate(db, markets=10, minutes=25, seed=seed)
    tapes.append((sqlite3.connect(db), inj))

rows = []
for zf, vf, sf in itertools.product((3.5, 4.0, 4.5, 5.0, 6.0), (4.0, 8.0, 12.0), (65.0, 70.0, 75.0)):
    tp = fp = fn = fired = 0
    for con, inj in tapes:
        s = md.score(md.detect(con, md.Config(z_fire=zf, vel_fire=vf, severity_fire=sf)), inj)
        tp += s["tp"]; fp += s["fp"]; fn += s["fn"]; fired += s["fired"]
    prec = tp / fired if fired else 0
    rec = tp / (tp + fn) if tp + fn else 0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0
    rows.append((round(f1, 3), round(prec, 3), round(rec, 3), zf, vf, sf, fired))

rows.sort(reverse=True)
print(f"{'f1':>5} {'prec':>5} {'rec':>5} {'zf':>4} {'vf':>4} {'sf':>4} {'fired':>5}")
for r in rows[:12]:
    print(f"{r[0]:>5} {r[1]:>5} {r[2]:>5} {r[3]:>4} {r[4]:>4} {r[5]:>4} {r[6]:>5}")
