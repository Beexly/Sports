#!/usr/bin/env python3
"""Pytest collection entrypoint for intelligence/markets/ (props_model + move_detect)."""
from __future__ import annotations

import sqlite3
from pathlib import Path

from intelligence.markets import move_detect as md
from intelligence.markets.tests_props import *  # noqa: F401, F403


def test_move_detect_book_mid_and_imbalance() -> None:
    cfg = md.Config()
    bk = md.Book(bid=49.5, ask=50.5, bid_size=120.0, ask_size=40.0, bid_ts=100.0, ask_ts=100.0)
    got = bk.mid(105.0, cfg)
    assert got is not None
    mid, spread = got
    assert round(mid, 6) == 50.0
    assert round(spread, 6) == 1.0
    assert round(bk.imbalance(), 6) == 0.5


def test_move_detect_rejects_stale_and_wide_books() -> None:
    cfg = md.Config(stale_s=10.0, max_spread_bps=400.0)
    stale = md.Book(bid=0.49, ask=0.51, bid_ts=10.0, ask_ts=95.0)
    assert stale.mid(100.0, cfg) is None
    wide = md.Book(bid=0.40, ask=0.60, bid_ts=100.0, ask_ts=100.0)
    assert wide.mid(100.0, cfg) is None


def test_move_detect_slope_and_severity_bounds() -> None:
    assert md._slope([(0.0, 10.0), (1.0, 12.0), (2.0, 14.0)]) == 2.0
    assert md._slope([(1.0, 10.0), (1.0, 12.0), (1.0, 14.0)]) == 0.0
    sev, reasons = md.severity_of(z=10.0, vel_bps=10.0, imbalance=-1.0, size_ratio=10.0, burst=4)
    assert sev == 100.0
    assert "ask-heavy" in reasons
    assert "burst 4mkts" in reasons


def test_move_detect_generate_detect_and_score(tmp_path: Path) -> None:
    db = str(tmp_path / "tape.db")
    n_rows, inj = md.generate(db, markets=6, minutes=20.0, seed=7)
    assert n_rows > 0 and len(inj) >= 6
    con = sqlite3.connect(db)
    try:
        evs = md.detect(con, md.Config())
    finally:
        con.close()
    res = md.score(evs, inj)
    assert res["fired"] >= 1
    assert res["tp"] >= 1


def test_move_detect_selftest() -> None:
    res = md.selftest()
    assert res["tp"] >= 1
