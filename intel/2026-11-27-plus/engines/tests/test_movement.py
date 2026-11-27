"""Tests for Phase 3 movement engines on synthetic tape."""
import pathlib
import sqlite3
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import leadlag
import move_detect_v2
import steam


def tape_db(points):
    db = sqlite3.connect(":memory:")
    db.execute("""CREATE TABLE tape(ts INTEGER, venue TEXT, event TEXT, market TEXT, side TEXT,
                  bid REAL, ask REAL, bid_size REAL, ask_size REAL)""")
    for ts, mkt, px in points:
        db.execute("INSERT INTO tape VALUES(?,?,?,?,?,?,?,?,?)", (ts, "kalshi", mkt, mkt, "yes", px - .005, px + .005, 10, 10))
    return db


def test_detector_fires_on_sharp_move_and_not_on_flat():
    flat = [(t, "flat", 0.50 + (0.0005 if t % 2 else 0)) for t in range(0, 120, 5)]
    jump = [(t, "jump", 0.40) for t in range(0, 120, 5)] + [(t, "jump", 0.47) for t in range(120, 140, 5)]
    db = tape_db(flat + jump)
    evs = move_detect_v2.events(db, 4, 12, 0.8)
    markets = {e["market"] for e in evs}
    assert "jump" in markets
    assert "flat" not in markets


def test_detector_respects_cooldown():
    pts = [(t, "m", 0.40) for t in range(0, 100, 5)] + [(t, "m", 0.50) for t in range(100, 300, 5)]
    db = tape_db(pts)
    evs = move_detect_v2.events(db, 3, 5, 0.8)
    assert len(evs) <= 2


def test_calibrate_returns_grid():
    pts = [(t, "m", 0.4) for t in range(0, 60, 5)] + [(t, "m", 0.5) for t in range(60, 120, 5)]
    grid = move_detect_v2.calibrate(tape_db(pts))
    assert len(grid) == 36 and "mean_ft60" in grid[0]


def test_steam_needs_min_markets():
    db = tape_db([(10, "a", .50), (11, "b", .50), (12, "c", .50)])
    db.execute("INSERT INTO tape VALUES(20,'kalshi','a','a','yes',0.55,0.56,10,10)")
    db.execute("INSERT INTO tape VALUES(21,'kalshi','b','b','yes',0.55,0.56,10,10)")
    db.execute("INSERT INTO tape VALUES(22,'kalshi','c','c','yes',0.55,0.56,10,10)")
    mv = steam.moves(db)
    evs = steam.cluster(mv, 30, 3)
    assert evs and evs[0]["markets"] >= 3


def test_steam_cluster_ignores_single_market():
    db = tape_db([(10, "a", .50), (20, "a", .52)])
    assert steam.cluster(steam.moves(db), 30, 3) == []


def test_xcorr_peaks_at_true_lag():
    a = [(t, 0.4 + 0.01 * (t // 10 % 5)) for t in range(0, 300, 5)]
    b = [(t + 20, p) for t, p in a]          # b is a shifted by 20 s
    best = max(leadlag.xcorr(a, b, 40), key=lambda r: r[1])
    assert best[1] > 0.9


def test_xcorr_short_series_safe():
    assert leadlag.xcorr([(1, .5)], [(2, .5)], 10) == []


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok  ", name)
