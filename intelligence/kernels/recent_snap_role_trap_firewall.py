"""Recent snap-count, role-log, calibrated confidence & line-move trap firewall.

Enforces the exact 2026-11-25 post-mortem protections:
  1. Never recommend OVER on a WR/TE running < 35% offensive snaps (Tutu Atwell rule).
  2. Never treat a blocking 13-personnel TE with high snaps and < 18.0 avg L2 rec yds
     as a receiving volume OVER (Colby Parkinson rule).
  3. Never recommend UNDER on a co-starter RB (>= 45% snaps) beating the line in >= 3
     of last 4 games (Blake Corum rush yards rule).
  4. Never publish raw unshrunk probabilities > 78/100 (88/100 leak rule).
  5. Warn/block when sportsbook open -> current line already moved >= 1.0 against the lean
     (Brandon McManus PAT 2.5 -> 1.5 rule).
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Mapping, Sequence


def audit_prop_candidate_traps(
    candidate: Mapping[str, Any],
    recent_logs: Sequence[Mapping[str, Any]],
    latest_snap_pct: float | None,
) -> dict[str, Any]:
    """Audit a single prop candidate against actual recent snap share, logs, confidence, and line moves."""
    traps: list[str] = []
    pos = str(candidate.get("position") or "").strip().upper()
    market = str(candidate.get("stat_key") or candidate.get("market") or "").strip().lower()
    lean = str(candidate.get("lean") or candidate.get("model_lean") or "").strip().upper()
    line = float(candidate.get("line") or 0.0)
    open_line = candidate.get("open_line")

    conf_raw = candidate.get("confidence_score") or candidate.get("confidence") or ""
    conf_int: int | None = None
    if isinstance(conf_raw, (int, float)):
        conf_int = int(round(float(conf_raw)))
    elif isinstance(conf_raw, str) and "/" in conf_raw:
        try:
            conf_int = int(conf_raw.split("/", 1)[0].strip())
        except ValueError:
            conf_int = None

    snap_norm: float | None = None
    if latest_snap_pct is not None:
        snap_val = float(latest_snap_pct)
        snap_norm = snap_val / 100.0 if snap_val > 1.0 else snap_val

    if pos in ("WR", "TE") and lean == "OVER" and snap_norm is not None and snap_norm < 0.35:
        traps.append("TRAP_LOW_SNAP_WR_OVER")

    recent_rec_yds = [float(r.get("receiving_yards") or 0.0) for r in recent_logs]
    if (
        pos == "TE"
        and market in ("rec_yds", "receptions", "total receiving yards (incl. overtime)", "total receptions (incl. overtime)")
        and lean == "OVER"
        and snap_norm is not None
        and snap_norm >= 0.55
        and len(recent_rec_yds) >= 2
        and (sum(recent_rec_yds[-2:]) / 2.0) < 18.0
    ):
        traps.append("TRAP_BLOCKING_TE_13P_OVER")

    recent_rush_yds = [float(r.get("rushing_yards") or 0.0) for r in recent_logs]
    if (
        pos == "RB"
        and market in ("rush_yds", "total rushing yards (incl. overtime)")
        and lean == "UNDER"
        and snap_norm is not None
        and snap_norm >= 0.45
        and len(recent_rush_yds) >= 4
        and sum(1 for y in recent_rush_yds[-4:] if y > line) >= 3
    ):
        traps.append("TRAP_CO_STARTER_RB_UNDER")

    if conf_int is not None and (conf_int > 78 or (candidate.get("antigrift_passed") is False and conf_int > 75)):
        traps.append("TRAP_UNSHRUNK_RAW_CONFIDENCE")

    if open_line is not None:
        open_f = float(open_line)
        move = line - open_f
        if (lean == "UNDER" and move <= -1.0) or (lean == "OVER" and move >= 1.0):
            traps.append("TRAP_STALE_LINE_MOVED_PAST_EDGE")

    return {
        "passed": len(traps) == 0,
        "traps": traps,
        "provenance": {
            "latest_snap_pct": snap_norm,
            "recent_weeks_checked": len(recent_logs),
            "confidence_int": conf_int,
        },
        "recent_summary": {
            "last2_avg_rec_yds": round(sum(recent_rec_yds[-2:]) / 2.0, 2) if len(recent_rec_yds) >= 2 else None,
            "last4_rush_overs": sum(1 for y in recent_rush_yds[-4:] if y > line) if len(recent_rush_yds) >= 4 else None,
        },
    }


def load_player_snap_and_stat_context(
    player_name: str,
    snap_parquet: Path,
    stats_parquet: Path,
    max_week: int = 10,
) -> tuple[float | None, list[dict[str, Any]]]:
    """Load latest snap share and recent weekly logs directly from nflverse parquets via DuckDB."""
    import duckdb

    con = duckdb.connect()
    latest_snap: float | None = None
    if snap_parquet.is_file():
        row = con.execute(
            "SELECT offense_pct FROM read_parquet(?) WHERE player = ? AND week <= ? ORDER BY week DESC LIMIT 1",
            [str(snap_parquet), player_name, int(max_week)],
        ).fetchone()
        if row and row[0] is not None:
            latest_snap = float(row[0])

    logs: list[dict[str, Any]] = []
    if stats_parquet.is_file():
        rows = con.execute(
            "SELECT week, rushing_yards, receiving_yards, receptions FROM read_parquet(?) WHERE player_display_name = ? AND week <= ? ORDER BY week ASC",
            [str(stats_parquet), player_name, int(max_week)],
        ).fetchall()
        for wk, ry, recy, rec in rows:
            logs.append(
                {
                    "week": int(wk),
                    "rushing_yards": float(ry or 0.0),
                    "receiving_yards": float(recy or 0.0),
                    "receptions": float(rec or 0.0),
                }
            )
    return latest_snap, logs


def load_bulk_snap_and_stat_context(
    snap_parquet: Path,
    stats_parquet: Path,
    max_week: int = 10,
) -> tuple[dict[str, float], dict[str, list[dict[str, Any]]]]:
    """Load latest snap share and weekly stat logs for all players in a single DuckDB pass."""
    import duckdb

    snaps_by_name: dict[str, float] = {}
    logs_by_name: dict[str, list[dict[str, Any]]] = {}
    con = duckdb.connect()
    try:
        if snap_parquet.is_file():
            rows = con.execute(
                "SELECT player, week, offense_pct FROM read_parquet(?) WHERE week <= ? AND offense_pct IS NOT NULL ORDER BY week ASC",
                [str(snap_parquet), int(max_week)],
            ).fetchall()
            for nm, _wk, pct in rows:
                k = str(nm or "").strip().lower()
                if k and pct is not None:
                    snaps_by_name[k] = float(pct)

        if stats_parquet.is_file():
            rows = con.execute(
                "SELECT player_display_name, week, rushing_yards, receiving_yards, receptions FROM read_parquet(?) WHERE week <= ? ORDER BY week ASC",
                [str(stats_parquet), int(max_week)],
            ).fetchall()
            for nm, wk, ry, recy, rec in rows:
                k = str(nm or "").strip().lower()
                if not k:
                    continue
                logs_by_name.setdefault(k, []).append(
                    {
                        "week": int(wk),
                        "rushing_yards": float(ry or 0.0),
                        "receiving_yards": float(recy or 0.0),
                        "receptions": float(rec or 0.0),
                    }
                )
    finally:
        con.close()
    return snaps_by_name, logs_by_name
