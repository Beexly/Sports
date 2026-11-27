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
from typing import Deque, Iterable, Sequence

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
    vel_fire: float = 12.0         # bps/s to fire (same sign as z)
    imb_fire: float = 0.25         # |imbalance| floor
    severity_fire: float = 70.0    # 0-100
    cooldown_s: float = 90.0       # per (market, direction)
    severity_override: float = 25.0
    esc_min_gap_s: float = 15.0    # escalation cannot fire closer than this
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
            # informed flow: bids stack under buyers, offers thin out
            lean = 0.0
            if active:
                lean = 0.55 if pull > 0 else -0.55
            bsz = max(1.0, rng.gauss(60.0 + 40.0 * lean, 18.0))
            asz = max(1.0, rng.gauss(60.0 - 40.0 * lean, 18.0))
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
    last_fire: dict[tuple[str, str], tuple[float, float, float]] = {}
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
        # Bid-heavy book = buyers stacking under a rising price.
        side_agree = (z > 0 and imb > cfg.imb_fire) or (z < 0 and imb < -cfg.imb_fire)

        if not (abs(z) >= cfg.z_fire and abs(vel_bps) >= cfg.vel_fire and agree
                and side_agree and sev >= cfg.severity_fire):
            if emit_all and abs(z) >= cfg.z_fire:
                events.append(Event(ts, market, direction, mid, mid, z, vel_bps, imb,
                                    sev, reasons + ["below-threshold"]))
            continue

        key = (market, direction)
        prev = last_fire.get(key)
        if prev is not None and ts - prev[0] < cfg.cooldown_s:
            # Severity saturates near 100, so escalation also tests displacement
            # growth: a move that doubles after a pause is news, two prints
            # three seconds apart are not.
            grown = ts - prev[0] >= cfg.esc_min_gap_s and abs(z) >= 1.6 * prev[2]
            if sev < prev[1] + cfg.severity_override and not grown:
                continue
            reasons.append("escalated")

        last_fire[key] = (ts, sev, abs(z))
        fired.setdefault(market, []).append(ts)
        events.append(Event(ts, market, direction, mid, mid, z, vel_bps, imb, sev, reasons))

    return events


# --------------------------------------------------------------------------
# Scoring against known injections
# --------------------------------------------------------------------------

def score(events: Iterable[Event], injected: Iterable[Injected],
          slack_s: float = 12.0) -> dict[str, float]:
    """TP/FP/FN against labelled injections.  An event counts if it lands in the
    injection window +-slack and points the right way."""
    evs = list(events)
    inj = list(injected)
    matched: set[int] = set()
    tp = 0
    for e in evs:
        for i, j in enumerate(inj):
            if i in matched or j.market != e.market or j.direction != e.direction:
                continue
            if j.start_ts - slack_s <= e.ts <= j.end_ts + slack_s:
                matched.add(i)
                tp += 1
                break
    fp = len(evs) - tp
    fn = len(inj) - len(matched)
    prec = tp / len(evs) if evs else 0.0
    rec = tp / len(inj) if inj else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return {"injected": len(inj), "fired": len(evs), "tp": tp, "fp": fp, "fn": fn,
            "precision": round(prec, 3), "recall": round(rec, 3), "f1": round(f1, 3)}


def mid_series(con: sqlite3.Connection, cfg: Config = Config()) -> dict[str, tuple[list[float], list[float]]]:
    """Replay the tape into (timestamps, mids) per market for cheap lookups."""
    out: dict[str, list[tuple[float, float]]] = {}
    books: dict[str, Book] = {}
    for ts, market, side, price, size in con.execute(
            "SELECT ts, market, side, price, size FROM quotes ORDER BY ts, market"):
        bk = books.setdefault(market, Book())
        if side == "bid":
            bk.bid, bk.bid_size, bk.bid_ts = float(price), float(size), ts
        else:
            bk.ask, bk.ask_size, bk.ask_ts = float(price), float(size), ts
        got = bk.mid(ts, cfg)
        if got is not None:
            out.setdefault(market, []).append((ts, got[0]))
    return {m: ([t for t, _ in v], [p for _, p in v]) for m, v in out.items()}


def _price_after(series, ts: float) -> float | None:
    import bisect
    tss, ps = series
    i = bisect.bisect_left(tss, ts)
    return ps[i] if i < len(ps) else None


def follow_through(con: sqlite3.Connection, events: Sequence[Event],
                   horizon: float = 60.0) -> dict[str, float]:
    """Did price keep going the way the event claimed?

    Signed bps move from the fire price to ``horizon`` seconds later.  This is
    the check that separates a detector from a description: an event that fires
    and then reverses is noise with a label.
    """
    series = mid_series(con)
    moves = []
    for e in events:
        later = _price_after(series.get(e.market, ([], [])), e.ts + horizon)
        if later is None:
            continue
        sign = 1.0 if e.direction == "up" else -1.0
        moves.append(sign * (later - e.mid) / e.mid * 1e4)
    if not moves:
        return {"n": 0, "mean_bps": 0.0, "hit_rate": 0.0}
    return {"n": len(moves), "mean_bps": round(sum(moves) / len(moves), 1),
            "hit_rate": round(sum(1 for m in moves if m > 0) / len(moves), 3)}


def render(events: Sequence[Event], limit: int = 25) -> str:
    out = [f"{'ts':>10} {'market':>7} {'dir':>4} {'mid':>8} {'z':>6} {'bps/s':>7} "
           f"{'imb':>6} {'sev':>5}  reasons"]
    for e in events[:limit]:
        out.append(f"{e.ts:>10.0f} {e.market:>7} {e.direction:>4} {e.mid:>8.3f} "
                   f"{e.z:>+6.2f} {e.vel_bps:>+7.2f} {e.imbalance:>+6.2f} "
                   f"{e.severity:>5.1f}  {','.join(e.reasons)}")
    if len(events) > limit:
        out.append(f"... {len(events) - limit} more")
    return "\n".join(out)


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def cmd_gen(a: argparse.Namespace) -> int:
    n, inj = generate(a.db, a.markets, a.minutes, a.seed, verbose=True)
    Path(a.db + ".labels.json").write_text(json.dumps([asdict(i) for i in inj], indent=2))
    return 0


def cmd_detect(a: argparse.Namespace) -> int:
    con = sqlite3.connect(a.db)
    try:
        con.executescript(SCHEMA)
        evs = detect(con, Config(), emit_all=a.all)
        if a.jsonl:
            with open(a.jsonl, "w", encoding="utf-8") as fh:
                for e in evs:
                    fh.write(json.dumps(e.to_json()) + "\n")
        print(render(evs, a.limit))
        print(f"\n{len(evs)} event(s)")
    finally:
        con.close()
    return 0


def cmd_selftest(a: argparse.Namespace) -> int:
    total = {"tp": 0, "fp": 0, "fn": 0, "injected": 0, "fired": 0}
    for seed in range(1, 6):
        db = str(Path(tempfile.mkdtemp()) / f"t{seed}.db")
        _, inj = generate(db, markets=10, minutes=25, seed=seed)
        con = sqlite3.connect(db)
        try:
            evs = detect(con, Config())
        finally:
            con.close()
        s = score(evs, inj)
        for k in total:
            total[k] += s[k]
        print(f"seed {seed}: injected={s['injected']} fired={s['fired']} "
              f"tp={s['tp']} fp={s['fp']} fn={s['fn']} P={s['precision']} R={s['recall']}")
    prec = total["tp"] / total["fired"] if total["fired"] else 0.0
    rec = total["tp"] / total["injected"] if total["injected"] else 0.0
    print(f"\naggregate over 5 seeds: precision={prec:.3f} recall={rec:.3f} "
          f"tp={total['tp']} fp={total['fp']} fn={total['fn']}")
    # Targets fixed before tuning: a monitoring tool can tolerate a duplicate
    # page, a silently missed move is the expensive failure.
    ok = rec >= 0.75 and prec >= 0.75
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


def cmd_demo(a: argparse.Namespace) -> int:
    db = str(Path(tempfile.mkdtemp()) / "tape.db")
    n, inj = generate(db, markets=8, minutes=28, seed=5)
    print(f"synthetic tape: {n} quotes, {len(inj)} injected moves, 8 markets, 28 min")
    con = sqlite3.connect(db)
    try:
        con.executescript(SCHEMA)
        evs = detect(con, Config())
        print(render(evs, 12))
        s = score(evs, inj)
        print(f"\nscored: {s}")
        ft = follow_through(con, evs, horizon=60.0)
        print(f"follow-through @60s: n={ft['n']} mean={ft['mean_bps']:+.1f}bps "
              f"hit_rate={ft['hit_rate']}")
    finally:
        con.close()
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="line-movement / steam detector")
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("demo")
    d.set_defaults(func=cmd_demo)
    g = sub.add_parser("gen")
    g.add_argument("--db", required=True)
    g.add_argument("--markets", type=int, default=8)
    g.add_argument("--minutes", type=float, default=30.0)
    g.add_argument("--seed", type=int, default=7)
    g.set_defaults(func=cmd_gen)
    t = sub.add_parser("detect")
    t.add_argument("--db", required=True)
    t.add_argument("--jsonl")
    t.add_argument("--all", action="store_true")
    t.add_argument("--limit", type=int, default=25)
    t.set_defaults(func=cmd_detect)
    s = sub.add_parser("selftest")
    s.set_defaults(func=cmd_selftest)
    return p


def main(argv: Sequence[str] | None = None) -> int:
    a = build_parser().parse_args(argv)
    return a.func(a)


if __name__ == "__main__":
    sys.exit(main())
