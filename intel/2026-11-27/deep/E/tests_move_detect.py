#!/usr/bin/env python3
"""tests_move_detect.py -- unit tests for the movement detector.

    python3 -m pytest -q tests_move_detect.py
    python3 tests_move_detect.py

Tapes here are built by hand at 1 Hz so every expected number is countable.
"""
from __future__ import annotations

import os
import sqlite3
import sys
import tempfile
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import move_detect as md


def tape(steps: list[tuple[float, float]], seconds: float = 110.0, start: float = 1000.0,
         market: str = "MKT", base: float = 50.0, lean: float = 0.0,
         ramp: float = 6.0) -> tuple[sqlite3.Connection, str]:
    """1 Hz quotes around ``base``; ``steps`` = (ts, delta) ramped over ``ramp`` s.

    ``lean`` > 0 quotes bid-heavy size (informed buying); a ramp longer than one
    tick is what makes a move look like a real one rather than a single print.
    """
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    con = sqlite3.connect(path)
    con.executescript(md.SCHEMA)
    price = base
    rows = []
    for i in range(int(seconds)):
        t = start + i
        for at, delta in steps:
            if at <= t < at + ramp:
                price += delta / ramp
        half = 0.01
        rows.append((t, market, "bid", round(price - half, 4), 60.0 + 40.0 * lean))
        rows.append((t, market, "ask", round(price + half, 4), 60.0 - 40.0 * lean))
    con.executemany("INSERT INTO quotes (ts, market, side, price, size) VALUES (?,?,?,?,?)", rows)
    con.commit()
    return con, path


def approx(a: float, b: float, places: int = 6) -> None:
    if round(a, places) != round(b, places):
        raise AssertionError(f"{a!r} != {b!r}")


def raises(exc, fn, *a, **k) -> None:
    try:
        fn(*a, **k)
    except exc:
        return
    raise AssertionError("did not raise")


# --------------------------------------------------------------------------

def test_slope_exact() -> None:
    samples = [(0.0, 10.0), (10.0, 20.0), (20.0, 30.0)]
    approx(md._slope(samples), 1.0, 9)


def test_slope_flat_and_short() -> None:
    approx(md._slope([(0.0, 5.0), (5.0, 5.0), (9.0, 5.0)]), 0.0, 12)
    assert md._slope([(0.0, 1.0)]) == 0.0


def test_book_mid_and_spread() -> None:
    cfg = md.Config()
    b = md.Book(bid=10.00, ask=10.04, bid_ts=100.0, ask_ts=100.0)
    mid, spread = b.mid(100.0, cfg)  # type: ignore[misc]
    approx(mid, 10.02, 9)
    approx(spread, 0.04, 9)


def test_book_rejects_stale_and_crossed() -> None:
    cfg = md.Config(stale_s=5.0)
    stale = md.Book(bid=10.0, ask=10.1, bid_ts=90.0, ask_ts=100.0)
    assert stale.mid(100.0, cfg) is None
    crossed = md.Book(bid=10.2, ask=10.1, bid_ts=100.0, ask_ts=100.0)
    assert crossed.mid(100.0, cfg) is None
    missing = md.Book(bid=10.0, bid_ts=100.0)
    assert missing.mid(100.0, cfg) is None


def test_imbalance_bounds_and_sign() -> None:
    b = md.Book(bid=1.0, ask=1.0, bid_size=90.0, ask_size=10.0)
    approx(b.imbalance(), 0.8, 9)          # bid-heavy = buying pressure
    approx(md.Book(bid_size=10.0, ask_size=30.0).imbalance(), -0.5, 9)
    approx(md.Book().imbalance(), 0.0, 9)


def test_severity_monotone_in_z() -> None:
    low, _ = md.severity_of(1.0, 0.0, 0.0, 1.0, 0)
    mid, _ = md.severity_of(3.0, 0.0, 0.0, 1.0, 0)
    high, _ = md.severity_of(9.0, 0.0, 0.0, 1.0, 0)
    assert low < mid < high <= 100.0


def test_severity_clipped_at_100() -> None:
    s, _ = md.severity_of(99.0, 999.0, 1.0, 99.0, 9)
    assert s == 100.0


def test_severity_reports_reasons() -> None:
    _, reasons = md.severity_of(5.0, 5.0, -0.5, 2.0, 4)
    assert any("ask-heavy" in r for r in reasons)
    assert any("burst" in r for r in reasons)


def test_detects_a_single_up_move() -> None:
    con, path = tape([(1060.0, 3.0)], lean=0.55)
    try:
        evs = md.detect(con)
    finally:
        con.close()
        os.unlink(path)
    assert len(evs) == 1
    e = evs[0]
    assert e.direction == "up"
    assert 1060.0 <= e.ts <= 1075.0
    assert e.z > 4.0 and e.vel_bps > 0 and e.imbalance > 0


def test_detects_down_move_symmetrically() -> None:
    # lean is signed: positive quotes bid-heavy, so sellers need the negative.
    con, path = tape([(1060.0, -3.0)], lean=-0.55)
    try:
        evs = md.detect(con)
    finally:
        con.close()
        os.unlink(path)
    assert len(evs) == 1 and evs[0].direction == "down"


def test_flat_tape_is_quiet() -> None:
    con, path = tape([], seconds=200.0)
    try:
        evs = md.detect(con)
    finally:
        con.close()
        os.unlink(path)
    assert evs == []


def test_startup_has_no_events_before_min_span() -> None:
    con, path = tape([], seconds=60.0)
    try:
        evs = md.detect(con, md.Config(min_span_s=40.0))
    finally:
        con.close()
        os.unlink(path)
    assert evs == []


def test_cooldown_suppresses_second_leg() -> None:
    # two equal steps 8s apart: one event, the second is inside the cooldown
    con, path = tape([(1060.0, 3.0), (1068.0, 1.0)], lean=0.55)
    try:
        evs = md.detect(con)
    finally:
        con.close()
        os.unlink(path)
    assert len(evs) == 1


def test_severity_escalation_overrides_cooldown() -> None:
    cfg = md.Config(severity_override=5.0)
    con, path = tape([(1060.0, 2.0), (1070.0, 6.0)], lean=0.55)
    try:
        evs = md.detect(con, cfg)
    finally:
        con.close()
        os.unlink(path)
    assert len(evs) >= 1
    assert any("escalated" in e.reasons for e in evs)


def test_thresholds_are_respected() -> None:
    con, path = tape([(1060.0, 3.0)], lean=0.55)
    try:
        strict = md.detect(con, md.Config(z_fire=500.0))
    finally:
        con.close()
        os.unlink(path)
    assert strict == []


def test_score_counts_tp_fp_fn() -> None:
    mk = lambda ts, m, d: md.Event(ts, m, d, 10.0, 10.0, 5.0, 5.0, -0.5, 90.0, [])
    inj = [md.Injected("A", "up", 100.0, 106.0, 1.0), md.Injected("B", "down", 300.0, 306.0, 1.0)]
    s = md.score([mk(102.0, "A", "up"), mk(250.0, "A", "up")], inj)
    assert (s["tp"], s["fp"], s["fn"]) == (1, 1, 1)
    approx(s["precision"], 0.5, 6)
    approx(s["recall"], 0.5, 6)


def test_score_wrong_direction_is_a_miss() -> None:
    mk = md.Event(102.0, "A", "down", 10.0, 10.0, 5.0, 5.0, 0.5, 90.0, [])
    s = md.score([mk], [md.Injected("A", "up", 100.0, 106.0, 1.0)])
    assert s["tp"] == 0 and s["fp"] == 1 and s["fn"] == 1


def test_follow_through_signed_and_bounded() -> None:
    # A slow ramp keeps the fire mid-move, so there is drift left to measure.
    con, path = tape([(1060.0, 4.0)], lean=0.55, ramp=15.0)
    try:
        evs = md.detect(con)
        ft = md.follow_through(con, evs, horizon=30.0)
    finally:
        con.close()
        os.unlink(path)
    assert ft["n"] == 1
    assert ft["mean_bps"] > 50.0
    approx(ft["hit_rate"], 1.0, 6)


def test_generator_is_deterministic() -> None:
    d = tempfile.mkdtemp()
    a, b = f"{d}/a.db", f"{d}/b.db"
    n1, i1 = md.generate(a, markets=3, minutes=5, seed=42)
    n2, i2 = md.generate(b, markets=3, minutes=5, seed=42)
    assert n1 == n2 and [(x.market, x.start_ts) for x in i1] == \
        [(x.market, x.start_ts) for x in i2]
    for p in (a, b):
        os.unlink(p)


def test_schema_is_idempotent() -> None:
    d = tempfile.mkdtemp()
    p = f"{d}/x.db"
    con = sqlite3.connect(p)
    con.executescript(md.SCHEMA)
    con.executescript(md.SCHEMA)
    con.close()
    os.unlink(p)


def test_side_check_constraint() -> None:
    d = tempfile.mkdtemp()
    p = f"{d}/y.db"
    con = sqlite3.connect(p)
    con.executescript(md.SCHEMA)
    raises(sqlite3.IntegrityError, con.execute,
           "INSERT INTO quotes VALUES (1,'M','mid',10,1)")
    con.close()
    os.unlink(p)


def main() -> int:
    tests = [(n, f) for n, f in sorted(globals().items())
             if n.startswith("test_") and callable(f)]
    failed = []
    for name, fn in tests:
        try:
            fn()
        except Exception:
            failed.append((name, traceback.format_exc()))
            print(f"FAIL {name}")
        else:
            print(f"ok   {name}")
    print(f"\n{len(tests) - len(failed)} passed, {len(failed)} failed, {len(tests)} total")
    for name, tb in failed:
        print(f"\n--- {name} ---\n{tb}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
