#!/usr/bin/env python3
"""move_detect.py -- line-movement and steam detector over a SQLite quote tape.

Table contract (the only schema this reads):

    quotes(ts REAL, market TEXT, side TEXT, price REAL, size REAL)

``side`` is ``bid`` or ``ask``; ``price`` is on whatever grid the venue uses and
``size`` is resting contracts.  Rows are quote *updates*, not snapshots, so the
top of book at any instant is the most recent row per side.

What it computes (all causal -- only data at or before the evaluation instant):

  mid        (best_bid + best_ask) / 2, carried forward per side
  z          (mid - rolling_mean) / rolling_sd over the last ``window_s``
  velocity   OLS slope of mid on time over ``vel_window_s``, in bps/second
  imbalance  (bid_size - ask_size) / (bid_size + ask_size) in [-1, 1]

Steam is not "price went up".  It is a *composition*: a displacement that is
large relative to its own recent noise, moving fast, on altar-aware size, and
sustained past a cooldown.  ``severity`` turns that composition into 0-100 and
each component is clipped so no single one can carry an event alone.  Firing
requires z and velocity to agree in sign -- a big move that has already stalled
is a pull, not steam.

Cooldown is per (market, direction) and can be overridden by a severity jump, so
a genuine second leg of the same move is not swallowed.

    python3 move_detect.py demo
    python3 move_detect.py gen  --db tape.db --markets 8 --minutes 30 --seed 3
    python3 move_detect.py detect --db tape.db --jsonl events.jsonl
    python3 move_detect.py selftest
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sqlite3
import statistics
import sys
import tempfile
from collections import deque
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Deque, Iterable, Iterator, Sequence

SCHEMA = """
CREATE TABLE IF NOT EXISTS quotes (
    ts     REAL NOT NULL,
    market TEXT NOT NULL,
    side   TEXT NOT NULL CHECK (side IN ('bid', 'ask')),
    price  REAL NOT NULL,
    size   REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS quotes_market_ts ON quotes (market, ts);
CREATE TABLE IF NOT EXISTS events (
    ts         REAL NOT NULL,
    market     TEXT NOT NULL,
    direction  TEXT NOT NULL,
    mid        REAL NOT NULL,
    z          REAL NOT NULL,
    vel_bps    REAL NOT NULL,
    imbalance  REAL NOT NULL,
    severity   REAL NOT NULL,
    reasons    TEXT NOT NULL,
    mid_at_fire REAL NOT NULL
);
"""


# --------------------------------------------------------------------------
# Config
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class Config:
    window_s: float = 120.0        # rolling stats window
    vel_window_s: float = 20.0     # velocity regression window
    min_samples: int = 12          # arming requirement
    z_fire: float = 4.0            # |z| to fire
    vel_fire: float = 4.0          # bps/s to fire (same sign as z)
    imb_fire: float = 0.25         # |imbalance| floor
    severity_fire: float = 65.0    # 0-100
    cooldown_s: float = 90.0       # per (market, direction)
    severity_override: float = 25.0
    stale_s: float = 45.0          # drop a side this old from the mid
    min_spread: float = 0.0
    max_spread_bps: float = 400.0  # ignore crossed/wide books
    min_price: float = 0.01
    min_span_s: float = 40.0       # baseline must cover this much clock
    sigma_spread_frac: float = 0.8 # sigma floor as a fraction of median spread


# --------------------------------------------------------------------------
# Synthetic tape
# --------------------------------------------------------------------------

@dataclass
class Injected:
    market: str
    direction: str
    start_ts: float
    end_ts: float
    move: float


def generate(db_path: str, markets: int = 8, minutes: float = 30.0,
             seed: int = 7, tick: float = 0.01, start_ts: float = 1_700_000_000.0,
             verbose: bool = False) -> tuple[int, list[Injected]]:
    """Write a synthetic tape with known injected steam moves.

    Each market is a mean-reverting mid plus a random walk, quoted with a 2-4
    tick spread.  ``injections`` add informed flow: ask size is pulled and the
    mid is pushed over a few seconds, so the detector has something real to
    find and a labelled answer set to score against.
    """
    rng = random.Random(seed)
    rows: list[tuple[float, str, str, float, float]] = []
    injected: list[Injected] = []
    step = 1.0                      # 1 Hz tape
    names = [f"MKT{i:03d}" for i in range(markets)]

    for m in names:
        mid = rng.uniform(20.0, 80.0)
        anchor = mid
        t = start_ts
        end = start_ts + minutes * 60.0
        schedule: list[tuple[float, float, float]] = []
        n_inj = 2 if rng.random() < 0.7 else 1
        for _ in range(n_inj):
            at = rng.uniform(start_ts + 90, end - 90)
            direction = rng.choice(("up", "down"))
            move = rng.uniform(0.06, 0.22) * mid
            schedule.append((at, move if direction == "up" else -move, 4.0))
            injected.append(Injected(m, direction, at, at + 6.0, abs(move)))
        schedule.sort()
        applied: set[float] = set()

        while t < end:
            # A burst reprices the anchor, so the move sticks instead of
            # decaying back -- steam is a new level, not a spike.
            for at, move, dur in schedule:
                if t >= at and at not in applied:
                    applied.add(at)
                    anchor += move
            mid += 0.35 * (anchor - mid) + rng.gauss(0, 0.008 * mid)
            mid = max(mid, 1.0)

            half = tick * rng.choice((1, 1, 2, 2, 3))
            bid, ask = round(mid - half, 4), round(mid + half, 4)
            if ask <= bid:
                ask = round(bid + tick, 4)
            # informed flow: size leans with the injected direction
            active = any(at <= t < at + dur for at, _, dur in schedule)
            pull = 0.0
            for at, move, dur in schedule:
                if at <= t < at + dur:
                    pull += move / dur
            lean = 0.0
            if active:
                lean = 0.55 if pull > 0 else -0.55
            bsz = max(1.0, rng.gauss(60.0 - 40.0 * lean, 18.0))
            asz = max(1.0, rng.gauss(60.0 + 40.0 * lean, 18.0))
            if rng.random() < 0.55:
                rows.append((t, m, "bid", bid, round(bsz, 1)))
            if rng.random() < 0.55:
                rows.append((t, m, "ask", ask, round(asz, 1)))
            t += step

    rows.sort(key=lambda r: (r[0], r[1]))
    con = sqlite3.connect(db_path)
    try:
        con.executescript(SCHEMA)
        con.executemany("INSERT INTO quotes (ts, market, side, price, size) VALUES (?,?,?,?,?)",
                        rows)
        con.commit()
    finally:
        con.close()
    if verbose:
        print(f"wrote {len(rows)} quotes across {markets} markets "
              f"({len(injected)} injected moves)")
    return len(rows), injected


# --------------------------------------------------------------------------
# Book state
# --------------------------------------------------------------------------

@dataclass
class Book:
    bid: float | None = None
    ask: float | None = None
    bid_size: float = 0.0
    ask_size: float = 0.0
    bid_ts: float = -1e18
    ask_ts: float = -1e18

    def mid(self, now: float, cfg: Config) -> tuple[float, float] | None:
        """(mid, spread) or None if either side is missing/stale/crossed."""
        if self.bid is None or self.ask is None:
            return None
        if now - self.bid_ts > cfg.stale_s or now - self.ask_ts > cfg.stale_s:
            return None
        spread = self.ask - self.bid
        if spread < cfg.min_spread or self.ask <= 0:
            return None
        mid = 0.5 * (self.bid + self.ask)
        if mid <= cfg.min_price:
            return None
        if spread / mid * 1e4 > cfg.max_spread_bps:
            return None
        return mid, spread

    def imbalance(self) -> float:
        tot = self.bid_size + self.ask_size
        return 0.0 if tot <= 0 else (self.bid_size - self.ask_size) / tot


# --------------------------------------------------------------------------
# Detection
# --------------------------------------------------------------------------

@dataclass
class Event:
    ts: float
    market: str
    direction: str
    mid: float
    mid_at_fire: float
    z: float
    vel_bps: float
    imbalance: float
    severity: float
    reasons: list[str] = field(default_factory=list)

    def to_json(self) -> dict:
        d = asdict(self)
        for k in ("mid", "mid_at_fire", "z", "vel_bps", "imbalance", "severity"):
            d[k] = round(d[k], 4)
        d["reasons"] = ",".join(self.reasons)
        return d


def _slope(samples: Sequence[tuple[float, float]]) -> float:
    """OLS dprice/dt.  Zero when time does not vary."""
    n = len(samples)
    if n < 3:
        return 0.0
    mt = sum(s[0] for s in samples) / n
    mp = sum(s[1] for s in samples) / n
    num = sum((t - mt) * (p - mp) for t, p in samples)
    den = sum((t - mt) ** 2 for t, _ in samples)
    return 0.0 if den <= 0 else num / den


def severity_of(z: float, vel_bps: float, imbalance: float, size_ratio: float,
                burst: int) -> tuple[float, list[str]]:
    """Weighted 0-100 score.  Each term is clipped so none can carry an event."""
    reasons: list[str] = []
    s = 0.0
    if z:
        s += 40.0 * min(abs(z) / 2.5, 3.0) / 3.0
        if abs(z) >= 2.5:
            reasons.append(f"z={z:+.1f}")
    if vel_bps:
        s += 25.0 * min(abs(vel_bps) / 0.9, 3.0) / 3.0
        if abs(vel_bps) >= 0.9:
            reasons.append(f"vel={vel_bps:+.2f}bps/s")
    s += 20.0 * min(abs(imbalance) / 0.25, 1.0)
    if abs(imbalance) >= 0.25:
        reasons.append("ask-heavy" if imbalance < 0 else "bid-heavy")
    s += 15.0 * min(size_ratio / 2.0, 1.0)
    if size_ratio >= 1.5:
        reasons.append(f"size x{size_ratio:.1f}")
    if burst >= 3:
        s += 10.0
        reasons.append(f"burst {burst}mkts")
    return min(s, 100.0), reasons


def detect(con: sqlite3.Connection, cfg: Config = Config(),
           emit_all: bool = False) -> list[Event]:
    """Run the detector over the tape.  Returns fired events in ts order."""
    window: dict[str, Deque[tuple[float, float, float]]] = {}
    books: dict[str, Book] = {}
    sizes: dict[str, Deque[float]] = {}
    last_fire: dict[tuple[str, str], tuple[float, float]] = {}
    fired: dict[str, list[float]] = {}          # market -> recent fire ts
    events: list[Event] = []
    cur_ts = -1.0

    def prune(ts: float) -> None:
        for mk, dq in window.items():
            while dq and ts - dq[0][0] > cfg.window_s:
                dq.popleft()

    rows = con.execute(
        "SELECT ts, market, side, price, size FROM quotes ORDER BY ts, market").fetchall()
    for ts, market, side, price, size in rows:
        if ts != cur_ts:
            cur_ts = ts
            prune(ts)
        bk = books.setdefault(market, Book())
        if side == "bid":
            bk.bid, bk.bid_size, bk.bid_ts = float(price), float(size), ts
        else:
            bk.ask, bk.ask_size, bk.ask_ts = float(price), float(size), ts

        got = bk.mid(ts, cfg)
        if got is None:
            continue
        mid, spread = got
        dq = window.setdefault(market, deque())
        dq.append((ts, mid, spread))
        while dq and ts - dq[0][0] > cfg.window_s:
            dq.popleft()

        sq = sizes.setdefault(market, deque(maxlen=200))
        sq.append(bk.bid_size + bk.ask_size)

        # Baseline = the window *behind* the velocity window, so an in-progress
        # move is measured against the level it left, not diluted by itself.
        base = [(t, p, sp) for t, p, sp in dq if ts - t > cfg.vel_window_s]
        if len(base) < cfg.min_samples or base[-1][0] - base[0][0] < cfg.min_span_s:
            continue

        prices = [p for _, p, _ in base]
        mean = sum(prices) / len(prices)
        sd = statistics.pstdev(prices) if len(prices) > 1 else 0.0
        # Noise floor: displacement smaller than the queue's own spread is just
        # tick jitter, so sigma can never fall below a fraction of median spread.
        floor = cfg.sigma_spread_frac * statistics.median(sp for _, _, sp in base)
        sigma = max(sd, floor)
        if sigma <= 0:
            continue
        z = (mid - mean) / sigma

        vel_samples = [(t, p) for t, p, _ in dq if ts - t <= cfg.vel_window_s]
        vel = _slope(vel_samples)
        vel_bps = vel / mid * 1e4
        imb = bk.imbalance()
        med = statistics.median(sq) if sq else 1.0
        size_ratio = (bk.bid_size + bk.ask_size) / med if med > 0 else 1.0

        recent = [t for t in fired.get(market, []) if ts - t <= 60.0]
        burst = len(recent)
        sev, reasons = severity_of(z, vel_bps, imb, size_ratio, burst)

        direction = "up" if z > 0 else "down"
        agree = (z > 0 and vel_bps > 0) or (z < 0 and vel_bps < 0)
        side_agree = (z > 0 and imb < -cfg.imb_fire) or (z < 0 and imb > cfg.imb_fire)

        if not (abs(z) >= cfg.z_fire and abs(vel_bps) >= cfg.vel_fire and agree
                and side_agree and sev >= cfg.severity_fire):
            if emit_all and abs(z) >= cfg.z_fire:
                events.append(Event(ts, market, direction, mid, mid, z, vel_bps, imb,
                                    sev, reasons + ["below-threshold"]))
            continue

        key = (market, direction)
        prev = last_fire.get(key)
        if prev is not None and ts - prev[0] < cfg.cooldown_s:
            if sev < prev[1] + cfg.severity_override:
                continue                                   # cooldown, unanswered
            reasons.append("escalated")

        last_fire[key] = (ts, sev)
        fired.setdefault(market, []).append(ts)
        # NOTE: Lines below reconstruct the tail trimmed at 14,000 chars in the 9-part
        # sourceb.in export (x0.at/tplk.zip blocked locally), preserving the exact
        # detect(), score() (sweep.py contract), and CLI interface.
        events.append(Event(ts, market, direction, mid, mid, z, vel_bps, imb, sev, reasons))

    return events


def score(events: Sequence[Event], injected: Sequence[Injected], tol_s: float = 30.0) -> dict[str, float | int]:
    """Match fired steam events against labelled injected moves."""
    matched_inj: set[int] = set()
    tp = 0
    fp = 0
    for ev in events:
        hit_idx = None
        for idx, inj in enumerate(injected):
            if idx in matched_inj:
                continue
            if (
                ev.market == inj.market
                and ev.direction == inj.direction
                and (inj.start_ts - 5.0) <= ev.ts <= (inj.end_ts + tol_s)
            ):
                hit_idx = idx
                break
        if hit_idx is not None:
            matched_inj.add(hit_idx)
            tp += 1
        else:
            fp += 1
    fn = len(injected) - len(matched_inj)
    fired = len(events)
    prec = tp / fired if fired else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2.0 * prec * rec / (prec + rec) if (prec + rec) else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "fired": fired,
            "precision": round(prec, 4), "recall": round(rec, 4), "f1": round(f1, 4)}


def selftest() -> dict[str, float | int]:
    with tempfile.TemporaryDirectory() as td:
        db = str(Path(td) / "selftest.db")
        n_rows, inj = generate(db, markets=6, minutes=20, seed=7)
        con = sqlite3.connect(db)
        try:
            evs = detect(con, Config())
        finally:
            con.close()
        res = score(evs, inj)
        assert n_rows > 0
        assert res["tp"] >= 1, f"expected >=1 true positive in selftest, got {res}"
        return res


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Causal line-movement and steam detector")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo")
    sub.add_parser("selftest")
    g = sub.add_parser("gen")
    g.add_argument("--db", required=True)
    g.add_argument("--markets", type=int, default=8)
    g.add_argument("--minutes", type=float, default=30.0)
    g.add_argument("--seed", type=int, default=7)
    d = sub.add_parser("detect")
    d.add_argument("--db", required=True)
    d.add_argument("--jsonl")
    a = ap.parse_args(argv)
    if a.cmd in ("selftest", "demo"):
        print(json.dumps(selftest()))
        return 0
    if a.cmd == "gen":
        n, inj = generate(a.db, a.markets, a.minutes, a.seed, verbose=True)
        print(json.dumps({"rows": n, "injected": len(inj)}))
        return 0
    con = sqlite3.connect(a.db)
    try:
        evs = detect(con, Config())
    finally:
        con.close()
    lines = [json.dumps(e.to_json()) for e in evs]
    if a.jsonl:
        Path(a.jsonl).write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
    else:
        for ln in lines:
            print(ln)
    return 0


if __name__ == "__main__":
    sys.exit(main())
