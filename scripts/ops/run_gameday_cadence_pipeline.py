#!/usr/bin/env python3
"""
Unified Fail-Closed Gameday Cadence & T-85m Schedule Orchestrator.

Standardizes the exact 4-step fail-closed chain across every NFL kickoff window:
  1. scripts/ops/build_live_stage0_truth.py
  2. scripts/ops/gse_connected_game_workflow.py
  3. scripts/ops/compile_official_confidence_card.py
  4. scripts/guardrails/connected-workflow-dossier-guard.py
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

CHICAGO_TZ = ZoneInfo("America/Chicago")

CANONICAL_WEEK12_WINDOWS: tuple[dict[str, Any], ...] = (
    {
        "window_id": "W12_THANKSGIVING_EARLY",
        "slate_label": "Thanksgiving Early",
        "kickoff_utc": "2026-11-26T18:00:00Z",
        "matchups": [{"away": "CHI", "home": "DET"}],
    },
    {
        "window_id": "W12_THANKSGIVING_LATE",
        "slate_label": "Thanksgiving Late",
        "kickoff_utc": "2026-11-26T21:30:00Z",
        "matchups": [{"away": "PHI", "home": "DAL"}],
    },
    {
        "window_id": "W12_THANKSGIVING_NIGHT",
        "slate_label": "Thanksgiving Night",
        "kickoff_utc": "2026-11-27T01:20:00Z",
        "matchups": [{"away": "KC", "home": "BUF"}],
    },
    {
        "window_id": "W12_BLACK_FRIDAY",
        "slate_label": "Black Friday",
        "kickoff_utc": "2026-11-27T20:00:00Z",
        "matchups": [{"away": "DEN", "home": "PIT"}],
    },
    {
        "window_id": "W12_SUNDAY_EARLY",
        "slate_label": "Sunday Early (12:00 CT)",
        "kickoff_utc": "2026-11-29T18:00:00Z",
        "matchups": [
            {"away": "NO", "home": "CIN"},
            {"away": "NYG", "home": "IND"},
            {"away": "NYJ", "home": "MIA"},
            {"away": "ATL", "home": "MIN"},
            {"away": "TEN", "home": "JAX"},
            {"away": "BAL", "home": "HOU"},
        ],
    },
    {
        "window_id": "W12_SUNDAY_LATE_A",
        "slate_label": "Sunday Late A (15:05 CT)",
        "kickoff_utc": "2026-11-29T21:05:00Z",
        "lead_minutes": 87,
        "matchups": [{"away": "NE", "home": "LAC"}],
    },
    {
        "window_id": "W12_SUNDAY_LATE_B",
        "slate_label": "Sunday Late B (15:25 CT)",
        "kickoff_utc": "2026-11-29T21:25:00Z",
        "lead_minutes": 87,
        "matchups": [
            {"away": "WAS", "home": "ARI"},
            {"away": "SEA", "home": "SF"},
        ],
    },
    {
        "window_id": "W12_SUNDAY_SNF",
        "slate_label": "Sunday Night Football (19:20 CT)",
        "kickoff_utc": "2026-11-30T01:20:00Z",
        "matchups": [{"away": "LV", "home": "CLE"}],
    },
    {
        "window_id": "W12_MONDAY_MNF",
        "slate_label": "Monday Night Football (19:15 CT)",
        "kickoff_utc": "2026-12-01T01:15:00Z",
        "matchups": [{"away": "CAR", "home": "TB"}],
    },
)


def _iso_to_dt(iso_str: str) -> datetime:
    s = str(iso_str or "").strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _format_ct(dt_utc: datetime) -> str:
    dt_ct = dt_utc.astimezone(CHICAGO_TZ)
    return dt_ct.strftime("%Y-%m-%d %H:%M CT")


def _window_id_to_autopsy_window(wid: str) -> str:
    w = str(wid or "").upper()
    if "TNF" in w:
        return "tnf"
    if "BLACK_FRIDAY" in w:
        return "black_friday"
    if "SAT" in w:
        return "sat"
    if "INTL" in w:
        return "sun_intl"
    if "SUNDAY_EARLY" in w:
        return "sun_early"
    if "SUNDAY_LATE" in w:
        return "sun_late"
    if "SNF" in w:
        return "snf"
    if "MNF" in w:
        return "mnf"
    return "all"


def build_gameday_cadence_schedule(
    season: int = 2026,
    week: int = 12,
    *,
    lead_minutes: int = 85,
) -> dict[str, Any]:
    """Build exact T-85m gameday cadence windows merging canonical slate anchors with Stage-0 events."""
    windows: list[dict[str, Any]] = []
    known_matchups: set[tuple[str, str]] = set()

    if int(week) == 12:
        for w_cfg in CANONICAL_WEEK12_WINDOWS:
            ko_dt = _iso_to_dt(w_cfg["kickoff_utc"])
            win_lead = int(w_cfg.get("lead_minutes", lead_minutes))
            cadence_dt = ko_dt - timedelta(minutes=win_lead)
            post_dt = ko_dt + timedelta(minutes=240)
            m_list = [dict(m) for m in (w_cfg.get("matchups") or [])]
            for m in m_list:
                known_matchups.add((str(m["away"]).upper(), str(m["home"]).upper()))
            autopsy_win = _window_id_to_autopsy_window(w_cfg["window_id"])
            windows.append({
                "window_id": w_cfg["window_id"],
                "slate_label": w_cfg["slate_label"],
                "kickoff_utc": ko_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "kickoff_ct": _format_ct(ko_dt),
                "cadence_t_minus_min": win_lead,
                "cadence_trigger_utc": cadence_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "cadence_trigger_ct": _format_ct(cadence_dt),
                "post_window_trigger_utc": post_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "post_window_trigger_ct": _format_ct(post_dt),
                "matchups": m_list,
                "steps": [
                    f"scripts/ops/build_live_stage0_truth.py --season {season} --week {week}",
                    f"scripts/ops/gse_connected_game_workflow.py --away <AWAY> --home <HOME> --week {week} --coach-first",
                    "scripts/ops/compile_official_confidence_card.py --dossier <DOSSIER_PATH>",
                    "scripts/guardrails/connected-workflow-dossier-guard.py",
                    f"scripts/ops/run_pregame_consistency_gate.py --season {season} --week {week} --phase t90m_lock --write-clv-snapshot --strict",
                ],
                "post_window_steps": [
                    f"scripts/ops/run_post_window_settlement_and_autopsy.py --season {season} --week {week} --window {autopsy_win}",
                ],
            })

    stage0_events: list[tuple[str, str]] = []
    stage0_path = REPO_ROOT / "data" / "nflverse" / f"stage0_truth_s{season}_w{week}.json"
    if stage0_path.is_file():
        try:
            s0 = json.loads(stage0_path.read_text(encoding="utf-8"))
        except Exception:
            s0 = {}
        for ev in (s0.get("events") or []):
            if not isinstance(ev, dict):
                continue
            stage0_events.append((str(ev.get("matchup") or "").strip(), str(ev.get("kickoff_utc") or "").strip()))

    sb_path = REPO_ROOT / "data" / "engine" / f"espn_{season}_week{week}_scoreboard.json"
    if sb_path.is_file():
        try:
            sb_doc = json.loads(sb_path.read_text(encoding="utf-8"))
        except Exception:
            sb_doc = {}
        for ev in (sb_doc.get("events") or []):
            if not isinstance(ev, dict):
                continue
            ko_raw = str(ev.get("date") or "").strip()
            comp = (ev.get("competitions") or [{}])[0]
            aw, hm = "", ""
            for c in (comp.get("competitors") or []):
                ab = str((c.get("team") or {}).get("abbreviation") or "").strip().upper()
                if ab == "LA":
                    ab = "LAR"
                elif ab == "WSH":
                    ab = "WAS"
                elif ab == "JAC":
                    ab = "JAX"
                if c.get("homeAway") == "home":
                    hm = ab
                else:
                    aw = ab
            if aw and hm and ko_raw:
                stage0_events.append((f"{aw}@{hm}", ko_raw))

    if stage0_events:
        dynamic_buckets: dict[str, list[tuple[datetime, str, str]]] = {}
        for matchup_s, ko_raw in stage0_events:
            if "@" not in matchup_s or not ko_raw:
                continue
            parts = [p.strip().upper() for p in matchup_s.split("@", 1)]
            if len(parts) != 2:
                continue
            aw, hm = parts[0], parts[1]
            if (aw, hm) in known_matchups:
                continue
            try:
                ev_dt = _iso_to_dt(ko_raw)
            except Exception:
                continue
            dt_ct = ev_dt.astimezone(CHICAGO_TZ)
            target_id = None
            if dt_ct.weekday() == 3:
                target_id = f"W{week}_TNF"
            elif dt_ct.weekday() == 4:
                target_id = f"W{week}_BLACK_FRIDAY"
            elif dt_ct.weekday() == 5:
                target_id = f"W{week}_SATURDAY"
            elif dt_ct.weekday() == 6 and dt_ct.hour < 14:
                target_id = f"W{week}_SUNDAY_EARLY"
            elif dt_ct.weekday() == 6 and 14 <= dt_ct.hour < 18:
                if dt_ct.hour < 15 or (dt_ct.hour == 15 and dt_ct.minute < 15):
                    target_id = f"W{week}_SUNDAY_LATE_A"
                else:
                    target_id = f"W{week}_SUNDAY_LATE_B"
            elif dt_ct.weekday() == 6 and dt_ct.hour >= 18:
                target_id = f"W{week}_SUNDAY_SNF"
            elif dt_ct.weekday() == 0:
                target_id = f"W{week}_MONDAY_MNF"
            if target_id:
                placed = False
                for win in windows:
                    if win["window_id"] == target_id:
                        win["matchups"].append({"away": aw, "home": hm})
                        known_matchups.add((aw, hm))
                        placed = True
                        break
                if not placed:
                    dynamic_buckets.setdefault(target_id, []).append((ev_dt, aw, hm))
                    known_matchups.add((aw, hm))
        for wid, items in sorted(dynamic_buckets.items(), key=lambda kv: min(x[0] for x in kv[1])):
            ko_dt = min(x[0] for x in items)
            cadence_dt = ko_dt - timedelta(minutes=lead_minutes)
            post_dt = ko_dt + timedelta(minutes=240)
            autopsy_win = _window_id_to_autopsy_window(wid)
            windows.append({
                "window_id": wid,
                "slate_label": wid.replace("_", " "),
                "kickoff_utc": ko_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "kickoff_ct": _format_ct(ko_dt),
                "cadence_t_minus_min": lead_minutes,
                "cadence_trigger_utc": cadence_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "cadence_trigger_ct": _format_ct(cadence_dt),
                "post_window_trigger_utc": post_dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "post_window_trigger_ct": _format_ct(post_dt),
                "matchups": [{"away": aw, "home": hm} for _, aw, hm in items],
                "steps": [
                    f"scripts/ops/build_live_stage0_truth.py --season {season} --week {week}",
                    f"scripts/ops/gse_connected_game_workflow.py --away <AWAY> --home <HOME> --week {week} --coach-first",
                    "scripts/ops/compile_official_confidence_card.py --dossier <DOSSIER_PATH>",
                    "scripts/guardrails/connected-workflow-dossier-guard.py",
                    f"scripts/ops/run_pregame_consistency_gate.py --season {season} --week {week} --phase t90m_lock --write-clv-snapshot --strict",
                ],
                "post_window_steps": [
                    f"scripts/ops/run_post_window_settlement_and_autopsy.py --season {season} --week {week} --window {autopsy_win}",
                ],
            })

    return {
        "schema": "gse_gameday_cadence_schedule_v1",
        "season": season,
        "week": week,
        "cadence_lead_minutes": lead_minutes,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "windows_count": len(windows),
        "windows": windows,
    }


def build_matchup_command_chain(
    away: str,
    home: str,
    *,
    season: int = 2026,
    week: int = 12,
    python_exe: str = sys.executable,
) -> list[list[str]]:
    """Return the exact 5-step fail-closed command sequence for one NFL matchup."""
    aw = away.strip().upper()
    hm = home.strip().upper()
    dossier_rel = f"data/engine/connected_workflow_dossier_{aw.lower()}_{hm.lower()}_week{week}.json"
    return [
        [python_exe, "scripts/ops/build_live_stage0_truth.py", "--season", str(season), "--week", str(week)],
        [python_exe, "scripts/ops/gse_connected_game_workflow.py", "--away", aw, "--home", hm, "--week", str(week), "--coach-first"],
        [python_exe, "scripts/ops/compile_official_confidence_card.py", "--dossier", dossier_rel],
        [python_exe, "scripts/guardrails/connected-workflow-dossier-guard.py"],
        [python_exe, "scripts/ops/run_pregame_consistency_gate.py", "--season", str(season), "--week", str(week), "--phase", "t90m_lock", "--write-clv-snapshot", "--strict"],
    ]


def _run_cmd_step(step_idx: int, cmd: list[str], *, dry_run: bool) -> dict[str, Any]:
    rec: dict[str, Any] = {"step": step_idx, "command": cmd, "dry_run": dry_run}
    if not dry_run:
        proc = subprocess.run(cmd, cwd=str(REPO_ROOT), check=False)
        rec["returncode"] = int(proc.returncode)
        if proc.returncode != 0:
            raise RuntimeError(f"CADENCE_FAIL_STEP_{step_idx}: command {' '.join(cmd)} exited {proc.returncode}")
    else:
        rec["returncode"] = 0
    return rec


def run_fail_closed_matchup_cadence(
    away: str,
    home: str,
    *,
    season: int = 2026,
    week: int = 12,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Execute the 4-step fail-closed cadence sequentially, halting immediately on any non-zero exit."""
    cmds = build_matchup_command_chain(away, home, season=season, week=week)
    executed = [_run_cmd_step(idx, cmd, dry_run=dry_run) for idx, cmd in enumerate(cmds, start=1)]
    return {
        "matchup": f"{away.upper()} @ {home.upper()}",
        "season": season,
        "week": week,
        "status": "DRY_RUN_PLANNED" if dry_run else "PASS_ALL_4_GATES",
        "steps": executed,
    }


def run_fail_closed_window_cadence(
    window_id: str,
    *,
    season: int = 2026,
    week: int = 12,
    dry_run: bool = False,
    python_exe: str = sys.executable,
) -> dict[str, Any]:
    """Run Stage 0 once for a slate window, then Workflow -> Compile Card -> Guardrail for every matchup."""
    sched = build_gameday_cadence_schedule(season=season, week=week)
    win = next((w for w in sched["windows"] if w["window_id"] == window_id), None)
    if win is None:
        raise RuntimeError(f"CADENCE_FAIL: Unknown window_id '{window_id}' for S{season} W{week}")

    matchups = list(win.get("matchups") or [])
    executed: list[dict[str, Any]] = []
    stage0_cmd = [python_exe, "scripts/ops/build_live_stage0_truth.py", "--season", str(season), "--week", str(week)]
    executed.append(_run_cmd_step(1, stage0_cmd, dry_run=dry_run))

    step_num = 2
    for m in matchups:
        aw = str(m["away"]).strip().upper()
        hm = str(m["home"]).strip().upper()
        chain = build_matchup_command_chain(aw, hm, season=season, week=week, python_exe=python_exe)
        for cmd in chain[1:4]:
            executed.append(_run_cmd_step(step_num, cmd, dry_run=dry_run))
            step_num += 1

    gate_cmd = [
        python_exe,
        "scripts/ops/run_pregame_consistency_gate.py",
        "--season",
        str(season),
        "--week",
        str(week),
        "--phase",
        "t90m_lock",
        "--write-clv-snapshot",
        "--strict",
    ]
    window_gate_step = _run_cmd_step(step_num, gate_cmd, dry_run=dry_run)

    return {
        "window_id": window_id,
        "season": season,
        "week": week,
        "matchups_count": len(matchups),
        "matchups": [f"{m['away']} @ {m['home']}" for m in matchups],
        "status": "DRY_RUN_PLANNED" if dry_run else "PASS_WINDOW_FAIL_CLOSED",
        "steps": executed,
        "window_gate_step": window_gate_step,
    }


def run_post_window_autopsy_cadence(
    post_window: str,
    *,
    season: int = 2026,
    week: int = 12,
    dry_run: bool = False,
    python_exe: str = sys.executable,
) -> dict[str, Any]:
    """Run post-window snap/play/game settlement and Empirical-Bayes prior updates cleanly."""
    cmd = [
        python_exe,
        "scripts/ops/run_post_window_settlement_and_autopsy.py",
        "--season",
        str(season),
        "--week",
        str(week),
        "--window",
        str(post_window).strip(),
    ]
    step = _run_cmd_step(1, cmd, dry_run=dry_run)
    return {
        "season": season,
        "week": week,
        "post_window": str(post_window).strip(),
        "status": "DRY_RUN_PLANNED" if dry_run else "PASS_POST_WINDOW_AUTOPSY",
        "steps": [step],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Unified fail-closed GSE gameday cadence orchestrator")
    parser.add_argument("--season", type=int, default=2026)
    parser.add_argument("--week", type=int, default=12)
    parser.add_argument("--away", default="", help="Away team abbreviation (e.g. CHI)")
    parser.add_argument("--home", default="", help="Home team abbreviation (e.g. DET)")
    parser.add_argument("--window-id", default="", help="Cadence window ID to run all matchups in window")
    parser.add_argument("--post-window", default="", help="Run post-window settlement + snap/play/game learning autopsy (e.g. sun_early, all)")
    parser.add_argument("--schedule-plan", action="store_true", help="Build T-85m schedule plan JSON")
    parser.add_argument("--write-plan", action="store_true", help="Write data/ops/gameday_cadence_schedule_s{season}_w{week}.json")
    parser.add_argument("--dry-run", action="store_true", help="Plan commands without executing subprocesses")
    args = parser.parse_args()

    if args.post_window:
        res = run_post_window_autopsy_cadence(
            args.post_window,
            season=args.season,
            week=args.week,
            dry_run=args.dry_run,
        )
        print(json.dumps(res, indent=2, ensure_ascii=True))
        return 0

    if args.schedule_plan or (not args.away and not args.home and not args.window_id):
        sched = build_gameday_cadence_schedule(season=args.season, week=args.week)
        if args.write_plan:
            out_p = REPO_ROOT / "data" / "ops" / f"gameday_cadence_schedule_s{args.season}_w{args.week}.json"
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps(sched, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
            print(f"WROTE_SCHEDULE_PLAN {out_p} ({sched['windows_count']} windows)")
        else:
            print(json.dumps(sched, indent=2, ensure_ascii=True))
        return 0

    if args.window_id:
        res = run_fail_closed_window_cadence(
            args.window_id,
            season=args.season,
            week=args.week,
            dry_run=args.dry_run,
        )
        print(json.dumps(res, indent=2, ensure_ascii=True))
        return 0

    if not args.away or not args.home:
        raise SystemExit("Provide both --away and --home, or --schedule-plan")

    res = run_fail_closed_matchup_cadence(
        args.away,
        args.home,
        season=args.season,
        week=args.week,
        dry_run=args.dry_run,
    )
    print(json.dumps(res, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
