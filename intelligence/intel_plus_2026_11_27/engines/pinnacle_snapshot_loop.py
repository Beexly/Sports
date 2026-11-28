#!/usr/bin/env python3
"""pinnacle_snapshot_loop — capture >=6 60-second Pinnacle board snapshots into pin_hist
and recompute the empirical sharp movement base rate (AGENT_BRIEF Part 3 #1).

  python3 pinnacle_snapshot_loop.py --sports nba nfl nhl --snapshots 6 --interval 60 \
      --db /tmp/pin_loop.db --summary pin_movement_summary.json
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sqlite3
import statistics
import sys
import time
from typing import Any, Dict, List, Sequence, Tuple

ROOT = pathlib.Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pinnacle as P  # noqa: E402
import pinnacle_periods as PP  # noqa: E402


def init_db(db_path: str) -> sqlite3.Connection:
    con = sqlite3.connect(db_path, timeout=20.0)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA busy_timeout=20000")
    con.execute(
        """CREATE TABLE IF NOT EXISTS pin_hist (
            ts INTEGER,
            sport TEXT,
            event TEXT,
            period TEXT,
            market TEXT,
            side TEXT,
            line REAL,
            price INTEGER,
            fair REAL
        )"""
    )
    con.execute(
        "CREATE INDEX IF NOT EXISTS idx_pin_hist_series ON pin_hist(sport, event, period, market, side, ts)"
    )
    return con


def snapshot_once(con: sqlite3.Connection, sports: Sequence[str], max_matchups_per_sport: int = 25) -> int:
    ts = int(time.time())
    inserted = 0
    for sport in sports:
        try:
            ms = P.matchups(sport)[:max_matchups_per_sport]
        except Exception:
            continue
        for m in ms:
            mid = str(m.get("id") or "")
            if not mid:
                continue
            try:
                raw = P.get(f"/matchups/{mid}/markets/related/straight")
            except Exception:
                continue
            by_key: Dict[Tuple[str, str], List[Tuple[str, int, Any]]] = {}
            for mk in raw if isinstance(raw, list) else []:
                if mk.get("isAlternate"):
                    continue
                t = PP.norm_type(mk.get("type"))
                if not t:
                    continue
                if t == "teamtotal":
                    team_side = str(mk.get("team") or mk.get("side") or "").strip().lower()
                    if not team_side:
                        continue
                    t = f"teamtotal_{team_side}"
                per = PP.PERIOD.get(mk.get("period"), str(mk.get("period")))
                sides_here: List[Tuple[str, int, Any]] = []
                seen_desig: set[str] = set()
                for pr in mk.get("prices", []):
                    d, p = pr.get("designation"), pr.get("price")
                    if p is None or d is None:
                        continue
                    d_str = str(d)
                    if d_str in seen_desig:
                        continue
                    seen_desig.add(d_str)
                    sides_here.append((d_str, int(p), pr.get("points")))
                if len(sides_here) == 2 and (per, t) not in by_key:
                    by_key[(per, t)] = sides_here
            for (per, t), sides in by_key.items():
                fair = PP.devig([(d, p) for d, p, _ in sides])
                for d, p, pts in sides:
                    fv = fair.get(d)
                    if fv is None:
                        continue
                    con.execute(
                        "INSERT INTO pin_hist VALUES (?,?,?,?,?,?,?,?,?)",
                        (ts, sport, mid, per, t, d, pts, p, round(fv, 6)),
                    )
                    inserted += 1
        con.commit()
    return inserted


def compute_movement_base_rate(
    con: sqlite3.Connection,
    min_snapshots: int = 6,
) -> Dict[str, Any]:
    """Compute movement base rates across series with >= min_snapshots distinct timestamps."""
    rows = con.execute(
        """SELECT sport, event, period, market, side, ts, fair, line, price
           FROM pin_hist
           WHERE fair IS NOT NULL
           ORDER BY sport, event, period, market, side, ts ASC"""
    ).fetchall()

    by_series_ts: Dict[Tuple[str, str, str, str, str], Dict[int, Tuple[int, float, Any, int]]] = {}
    all_ts: set[int] = set()
    for sport, event, period, market, side, ts, fair, line, price in rows:
        ts_i = int(ts)
        all_ts.add(ts_i)
        s_map = by_series_ts.setdefault((sport, str(event), period, market, side), {})
        if ts_i not in s_map:
            s_map[ts_i] = (ts_i, float(fair), line, int(price))

    by_series: Dict[Tuple[str, str, str, str, str], List[Tuple[int, float, Any, int]]] = {
        k: [s_map[t] for t in sorted(s_map)] for k, s_map in by_series_ts.items()
    }
    qualifying = {k: v for k, v in by_series.items() if len(v) >= min_snapshots}
    net_abs_moves_pct: List[float] = []
    max_step_moves_pct: List[float] = []
    moved_ge_1pt = 0
    moved_ge_3pt = 0
    spans_sec: List[int] = []

    for series_obs in qualifying.values():
        fairs = [obs[1] * 100.0 for obs in series_obs]
        net_abs = abs(fairs[-1] - fairs[0])
        step_max = max((abs(fairs[i] - fairs[i - 1]) for i in range(1, len(fairs))), default=0.0)
        peak_move = max(net_abs, step_max)
        net_abs_moves_pct.append(net_abs)
        max_step_moves_pct.append(step_max)
        if peak_move >= 1.0:
            moved_ge_1pt += 1
        if peak_move >= 3.0:
            moved_ge_3pt += 1
        spans_sec.append(series_obs[-1][0] - series_obs[0][0])

    n_qual = len(qualifying)
    return {
        "total_rows": len(rows),
        "distinct_timestamps": len(all_ts),
        "min_snapshots_required": min_snapshots,
        "series_total": len(by_series),
        "series_ge_min_snapshots": n_qual,
        "window_span_median_sec": int(statistics.median(spans_sec)) if spans_sec else 0,
        "moved_ge_1_prob_pt": moved_ge_1pt,
        "moved_ge_3_prob_pt": moved_ge_3pt,
        "rate_ge_1_prob_pt": round(moved_ge_1pt / n_qual, 6) if n_qual else 0.0,
        "rate_ge_3_prob_pt": round(moved_ge_3pt / n_qual, 6) if n_qual else 0.0,
        "median_net_abs_move_prob_pts": round(statistics.median(net_abs_moves_pct), 4) if net_abs_moves_pct else 0.0,
        "p90_net_abs_move_prob_pts": (
            round(sorted(net_abs_moves_pct)[min(n_qual - 1, int(0.9 * n_qual))], 4)
            if net_abs_moves_pct
            else 0.0
        ),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="60-second Pinnacle board snapshot poller & movement base-rate calculator")
    ap.add_argument("--sports", nargs="+", default=["nba", "nfl", "nhl"])
    ap.add_argument("--snapshots", type=int, default=6)
    ap.add_argument("--interval", type=float, default=60.0)
    ap.add_argument("--max-matchups", type=int, default=25)
    ap.add_argument("--db", default="odds.db")
    ap.add_argument("--summary", default="pin_movement_summary.json")
    args = ap.parse_args()

    con = init_db(args.db)
    for idx in range(args.snapshots):
        t0 = time.monotonic()
        n = snapshot_once(con, args.sports, max_matchups_per_sport=args.max_matchups)
        elapsed = time.monotonic() - t0
        print(f"[snapshot {idx + 1}/{args.snapshots}] inserted={n} elapsed={elapsed:.1f}s", flush=True)
        if idx + 1 < args.snapshots:
            sleep_for = max(0.0, args.interval - elapsed)
            if sleep_for > 0:
                time.sleep(sleep_for)

    summary = compute_movement_base_rate(con, min_snapshots=args.snapshots)
    if args.summary:
        pathlib.Path(args.summary).write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
