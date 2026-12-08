#!/usr/bin/env python3
"""Hands-off NFL + NBA zero-cost automation orchestrator.

Modes:
  - nfl-pregame-sync: Free ESPN NFL scoreboard + injuries + Open-Meteo weather (0 Odds API credits)
  - nfl-postgame-settle: Free ESPN NFL completed finals -> trainer-ready JSONL feed (never touches brain/mind.jsonl)
  - nba-pretip-sync: Free ESPN NBA scoreboard + injuries/rest/B2B snapshot (0 Odds API credits)
  - nba-postgame-settle: Free ESPN NBA completed finals -> trainer-ready JSONL feed (never touches brain/mind.jsonl)
  - health-audit: Verify CRON_MATRIX parity, cron hygiene, and release-flag immutability
  - auto-dispatch: Deterministic UTC/CT window router dispatching active modes outside 08:30-12:30 UTC sleep window

Safety invariants:
  - Enforces Neon sleep window 08:30-12:30 UTC (02:30-06:30 America/Chicago) fail-closed.
  - Zero Odds API paid credits consumed during automated free sweeps.
  - Fails closed with quality_tier="TIER_B" on any upstream HTTP error.
  - Never writes to sacred brain/mind.jsonl or flips public release flags.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Mapping
from urllib.error import URLError
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

REPO_ROOT = Path(__file__).resolve().parents[2]
for _p in (str(REPO_ROOT / "src"), str(REPO_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from scripts.ops.runtime_kill_switch import RuntimeGovernanceGuard  # noqa: E402

ESPN_NFL_SCOREBOARD_URL = (
    "https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard"
)
ESPN_NFL_INJURIES_URL = (
    "https://site.api.espn.com/apis/site/v2/sports/football/nfl/injuries"
)
ESPN_NBA_SCOREBOARD_URL = (
    "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard"
)


def _nba_scoreboard_url(now_dt: datetime) -> str:
    slate_ymd = now_dt.astimezone(ZoneInfo("America/New_York")).strftime("%Y%m%d")
    return f"{ESPN_NBA_SCOREBOARD_URL}?dates={slate_ymd}"
ESPN_NBA_INJURIES_URL = (
    "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/injuries"
)
OPEN_METEO_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

CT_TIMEZONE = ZoneInfo("America/Chicago")

AUTOMATION_MODES: tuple[str, ...] = (
    "nfl-pregame-sync",
    "nfl-postgame-settle",
    "nba-pretip-sync",
    "nba-postgame-settle",
    "health-audit",
    "auto-dispatch",
)

DEFAULT_NFL_STADIUM_COORDS: dict[str, tuple[float, float]] = {
    "PIT": (40.4468, -80.0158),
    "SEA": (47.5952, -122.3316),
    "BUF": (42.7738, -78.7870),
    "KC": (39.0489, -94.4839),
    "GB": (44.5013, -88.0622),
}

PROTECTED_RELEASE_FLAGS: tuple[str, ...] = (
    "LIVE_BOARD",
    "PUBLISH_LEDGER",
    "PUBLIC_PICKS_ENABLED",
    "PERFORMANCE_STATS",
)


def parse_utc_timestamp(now_utc: str | None) -> datetime:
    """Parse ISO UTC timestamp or return current UTC clock."""
    if not now_utc:
        return datetime.now(timezone.utc)
    cleaned = now_utc.strip()
    if cleaned.endswith("Z"):
        cleaned = cleaned[:-1] + "+00:00"
    dt = datetime.fromisoformat(cleaned)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def is_in_neon_sleep_window(now_dt: datetime) -> bool:
    """Return True during the sacred 08:30-12:30 UTC (02:30-06:30 CT) Neon sleep window."""
    utc_dt = now_dt.astimezone(timezone.utc)
    hhmm = utc_dt.hour * 100 + utc_dt.minute
    return 830 <= hhmm < 1230


def _default_fetch_json(url: str, timeout_sec: float = 15.0) -> dict[str, Any]:
    req = Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "GalaxySportsEdge-Automation/1.0",
        },
    )
    with urlopen(req, timeout=timeout_sec) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _write_json_lf(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=2, ensure_ascii=True, sort_keys=True) + "\n"
    path.write_bytes(text.replace("\r\n", "\n").encode("ascii"))


def _write_jsonl_lf(path: Path, records: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(r, ensure_ascii=True, sort_keys=True) for r in records]
    content = ("\n".join(lines) + "\n") if lines else ""
    path.write_bytes(content.replace("\r\n", "\n").encode("ascii"))


def _extract_events(scoreboard: Mapping[str, Any]) -> list[dict[str, Any]]:
    raw_events = scoreboard.get("events")
    if not isinstance(raw_events, list):
        return []
    out: list[dict[str, Any]] = []
    for ev in raw_events:
        if not isinstance(ev, dict):
            continue
        comps = ev.get("competitions") or []
        comp = comps[0] if isinstance(comps, list) and comps else {}
        competitors = comp.get("competitors") or []
        home = next((c for c in competitors if c.get("homeAway") == "home"), {})
        away = next((c for c in competitors if c.get("homeAway") == "away"), {})
        status_obj = ev.get("status") or {}
        status_type = status_obj.get("type") or {}
        state = str(status_type.get("state") or "pre")
        completed = bool(status_type.get("completed", False))
        home_team = str(((home.get("team") or {}).get("abbreviation") or "")).upper()
        away_team = str(((away.get("team") or {}).get("abbreviation") or "")).upper()
        out.append(
            {
                "event_id": str(ev.get("id") or ""),
                "name": str(ev.get("shortName") or ev.get("name") or ""),
                "date_utc": str(ev.get("date") or ""),
                "state": state,
                "completed": completed,
                "home_team": home_team,
                "away_team": away_team,
                "home_score": str(home.get("score") or ""),
                "away_score": str(away.get("score") or ""),
            }
        )
    return out


def _count_injury_entries(injuries_payload: Mapping[str, Any]) -> int:
    teams = injuries_payload.get("injuries") or injuries_payload.get("items") or []
    if not isinstance(teams, list):
        return 0
    total = 0
    for block in teams:
        if isinstance(block, dict) and isinstance(block.get("injuries"), list):
            total += len(block["injuries"])
        elif isinstance(block, dict):
            total += 1
    return total


def _run_nfl_pregame_sync(
    *,
    now_dt: datetime,
    output_dir: Path,
    dry_run: bool,
    fetch_json: Callable[[str], dict[str, Any]],
) -> dict[str, Any]:
    degraded_reasons: list[str] = []
    events: list[dict[str, Any]] = []
    injury_count = 0
    weather_samples: dict[str, dict[str, Any]] = {}

    if not dry_run:
        try:
            sb = fetch_json(ESPN_NFL_SCOREBOARD_URL)
            events = _extract_events(sb)
        except (URLError, TimeoutError, OSError, ValueError) as exc:
            degraded_reasons.append(f"espn_nfl_scoreboard_error:{type(exc).__name__}")
        try:
            inj = fetch_json(ESPN_NFL_INJURIES_URL)
            injury_count = _count_injury_entries(inj)
        except (URLError, TimeoutError, OSError, ValueError) as exc:
            degraded_reasons.append(f"espn_nfl_injuries_error:{type(exc).__name__}")
        for abbr, (lat, lon) in sorted(DEFAULT_NFL_STADIUM_COORDS.items())[:3]:
            wx_url = (
                f"{OPEN_METEO_FORECAST_URL}?latitude={lat}&longitude={lon}"
                "&current=temperature_2m,wind_speed_10m,precipitation"
                "&temperature_unit=fahrenheit&wind_speed_unit=mph"
            )
            try:
                wx = fetch_json(wx_url)
                weather_samples[abbr] = wx.get("current") or {}
            except (URLError, TimeoutError, OSError, ValueError) as exc:
                degraded_reasons.append(f"open_meteo_{abbr}:{type(exc).__name__}")

    quality_tier = "TIER_B" if degraded_reasons else "TIER_A"
    out_path = output_dir / "nfl_pregame_latest.json"
    receipt: dict[str, Any] = {
        "schema": "gse.automation.nfl_pregame.v1",
        "mode": "nfl-pregame-sync",
        "status": "DRY_RUN_OK" if dry_run else ("DEGRADED_TIER_B" if degraded_reasons else "OK"),
        "quality_tier": quality_tier,
        "odds_api_credits_used": 0,
        "release_flags_mutated": False,
        "generated_at_utc": now_dt.isoformat(),
        "games_count": len(events),
        "injury_entries_count": injury_count,
        "weather_teams_sampled": sorted(weather_samples.keys()),
        "weather_samples": weather_samples,
        "events": events,
        "degraded_reasons": degraded_reasons,
        "artifact_path": str(out_path),
    }
    _write_json_lf(out_path, receipt)
    return receipt


def _run_nba_pretip_sync(
    *,
    now_dt: datetime,
    output_dir: Path,
    dry_run: bool,
    fetch_json: Callable[[str], dict[str, Any]],
) -> dict[str, Any]:
    degraded_reasons: list[str] = []
    events: list[dict[str, Any]] = []
    injury_count = 0

    if not dry_run:
        try:
            sb = fetch_json(_nba_scoreboard_url(now_dt))
            events = _extract_events(sb)
        except (URLError, TimeoutError, OSError, ValueError) as exc:
            degraded_reasons.append(f"espn_nba_scoreboard_error:{type(exc).__name__}")
        try:
            inj = fetch_json(ESPN_NBA_INJURIES_URL)
            injury_count = _count_injury_entries(inj)
        except (URLError, TimeoutError, OSError, ValueError) as exc:
            degraded_reasons.append(f"espn_nba_injuries_error:{type(exc).__name__}")

    quality_tier = "TIER_B" if degraded_reasons else "TIER_A"
    out_path = output_dir / "nba_pretip_latest.json"
    receipt: dict[str, Any] = {
        "schema": "gse.automation.nba_pretip.v1",
        "mode": "nba-pretip-sync",
        "status": "DRY_RUN_OK" if dry_run else ("DEGRADED_TIER_B" if degraded_reasons else "OK"),
        "quality_tier": quality_tier,
        "odds_api_credits_used": 0,
        "release_flags_mutated": False,
        "generated_at_utc": now_dt.isoformat(),
        "games_count": len(events),
        "injury_entries_count": injury_count,
        "events": events,
        "degraded_reasons": degraded_reasons,
        "artifact_path": str(out_path),
    }
    _write_json_lf(out_path, receipt)
    return receipt


def _run_postgame_settle(
    *,
    sport: str,
    mode: str,
    scoreboard_url: str,
    now_dt: datetime,
    output_dir: Path,
    feeds_root: Path,
    dry_run: bool,
    fetch_json: Callable[[str], dict[str, Any]],
) -> dict[str, Any]:
    degraded_reasons: list[str] = []
    events: list[dict[str, Any]] = []
    if not dry_run:
        try:
            sb = fetch_json(scoreboard_url)
            events = _extract_events(sb)
        except (URLError, TimeoutError, OSError, ValueError) as exc:
            degraded_reasons.append(f"espn_{sport}_scoreboard_error:{type(exc).__name__}")

    completed_events = [ev for ev in events if ev.get("completed")]
    date_tag = now_dt.strftime("%Y-%m-%d")
    date_slug = now_dt.strftime("%Y_%m_%d")
    feed_path = feeds_root / date_tag / f"{sport}_auto_settlement_{date_slug}.jsonl"
    jsonl_records = [
        {
            "schema": f"gse.trainer_feed.{sport}_settlement.v1",
            "sport": sport.upper(),
            "settled_at_utc": now_dt.isoformat(),
            "event_id": ev["event_id"],
            "matchup": f"{ev['away_team']} @ {ev['home_team']}",
            "away_score": ev["away_score"],
            "home_score": ev["home_score"],
            "source": "espn_public_free",
        }
        for ev in completed_events
    ]
    if jsonl_records or not dry_run:
        _write_jsonl_lf(feed_path, jsonl_records)

    quality_tier = "TIER_B" if degraded_reasons else "TIER_A"
    out_path = output_dir / f"{sport}_postgame_settlement_latest.json"
    receipt: dict[str, Any] = {
        "schema": f"gse.automation.{sport}_postgame.v1",
        "mode": mode,
        "status": "DRY_RUN_OK" if dry_run else ("DEGRADED_TIER_B" if degraded_reasons else "OK"),
        "quality_tier": quality_tier,
        "odds_api_credits_used": 0,
        "mind_jsonl_untouched": True,
        "release_flags_mutated": False,
        "generated_at_utc": now_dt.isoformat(),
        "completed_games_count": len(completed_events),
        "feed_path": str(feed_path),
        "degraded_reasons": degraded_reasons,
        "artifact_path": str(out_path),
    }
    _write_json_lf(out_path, receipt)
    return receipt


def _run_health_audit(
    *,
    now_dt: datetime,
    output_dir: Path,
    allow_missing_ml_service: bool,
) -> dict[str, Any]:
    from scripts.ops.audit_cron_and_ml_service_hygiene import run_hygiene_audit

    hygiene = run_hygiene_audit(allow_missing_ml_service=allow_missing_ml_service)
    cron_check = subprocess.run(
        ["node", "scripts/ops/cron-matrix-from-vercel.mjs", "--check"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    cron_matrix_ok = cron_check.returncode == 0
    errors = list(hygiene.get("errors") or [])
    if not cron_matrix_ok:
        errors.append(
            f"CRON_MATRIX check failed: {(cron_check.stderr or cron_check.stdout).strip()}"
        )

    ok = bool(hygiene.get("ok")) and cron_matrix_ok
    out_path = output_dir / "automation_health_latest.json"
    receipt: dict[str, Any] = {
        "schema": "gse.automation.health_audit.v1",
        "mode": "health-audit",
        "status": "OK" if ok else "FAIL",
        "quality_tier": "TIER_A" if ok else "TIER_B",
        "odds_api_credits_used": 0,
        "protected_release_flags": list(PROTECTED_RELEASE_FLAGS),
        "release_flags_mutated": False,
        "cron_count": hygiene.get("cron_count"),
        "max_vercel_crons": hygiene.get("max_vercel_crons"),
        "cron_matrix_ok": cron_matrix_ok,
        "hygiene_ok": bool(hygiene.get("ok")),
        "errors": errors,
        "generated_at_utc": now_dt.isoformat(),
        "artifact_path": str(out_path),
    }
    _write_json_lf(out_path, receipt)
    return receipt


def select_auto_dispatch_modes(now_dt: datetime) -> list[str]:
    """Deterministically select active automation modes for the given UTC timestamp.

    Strictly returns [] during the 08:30-12:30 UTC Neon sleep window.
    Uses America/Chicago weekday for 21:30-23:59 UTC and 00:00-00:30 UTC so
    post-midnight UTC primetime checks (e.g. Tue 00:15 UTC = Mon 18:15 CT)
    preserve the active Mon/Thu/Sat/Sun CT gameday weekday.
    """
    utc_dt = now_dt.astimezone(timezone.utc)
    if is_in_neon_sleep_window(utc_dt):
        return []

    utc_minutes = utc_dt.hour * 60 + utc_dt.minute
    utc_weekday = utc_dt.weekday()
    ct_weekday = utc_dt.astimezone(CT_TIMEZONE).weekday()

    if 12 * 60 + 30 <= utc_minutes < 13 * 60 + 45:
        modes = ["nba-postgame-settle"]
        if utc_weekday in {0, 1, 4, 6}:
            modes.append("nfl-postgame-settle")
        return modes

    if 13 * 60 + 45 <= utc_minutes < 15 * 60:
        return ["health-audit"]

    if 15 * 60 + 30 <= utc_minutes < 17 * 60 + 30:
        modes = ["nba-pretip-sync"]
        if utc_weekday in {5, 6}:
            modes.append("nfl-pregame-sync")
        return modes

    if 19 * 60 <= utc_minutes < 21 * 60:
        return ["nfl-pregame-sync"]

    if (21 * 60 + 30 <= utc_minutes < 24 * 60) or (0 <= utc_minutes < 30):
        modes = ["nba-pretip-sync"]
        if ct_weekday in {0, 3, 5, 6}:
            modes.append("nfl-pregame-sync")
        return modes

    return []


def _run_single_mode(
    *,
    mode: str,
    now_dt: datetime,
    out_dir: Path,
    f_root: Path,
    dry_run: bool,
    allow_missing_ml_service: bool,
    fetcher: Callable[[str], dict[str, Any]],
) -> dict[str, Any]:
    if mode == "nfl-pregame-sync":
        return _run_nfl_pregame_sync(
            now_dt=now_dt, output_dir=out_dir, dry_run=dry_run, fetch_json=fetcher
        )
    if mode == "nfl-postgame-settle":
        return _run_postgame_settle(
            sport="nfl",
            mode=mode,
            scoreboard_url=ESPN_NFL_SCOREBOARD_URL,
            now_dt=now_dt,
            output_dir=out_dir,
            feeds_root=f_root,
            dry_run=dry_run,
            fetch_json=fetcher,
        )
    if mode == "nba-pretip-sync":
        return _run_nba_pretip_sync(
            now_dt=now_dt, output_dir=out_dir, dry_run=dry_run, fetch_json=fetcher
        )
    if mode == "nba-postgame-settle":
        return _run_postgame_settle(
            sport="nba",
            mode=mode,
            scoreboard_url=_nba_scoreboard_url(now_dt),
            now_dt=now_dt,
            output_dir=out_dir,
            feeds_root=f_root,
            dry_run=dry_run,
            fetch_json=fetcher,
        )
    if mode == "health-audit":
        return _run_health_audit(
            now_dt=now_dt,
            output_dir=out_dir,
            allow_missing_ml_service=allow_missing_ml_service,
        )
    raise ValueError(f"Unsupported automation mode: {mode!r}")


def _run_auto_dispatch(
    *,
    now_dt: datetime,
    output_dir: Path,
    feeds_root: Path,
    dry_run: bool,
    allow_missing_ml_service: bool,
    fetch_json: Callable[[str], dict[str, Any]],
) -> dict[str, Any]:
    utc_dt = now_dt.astimezone(timezone.utc)
    ct_dt = utc_dt.astimezone(CT_TIMEZONE)
    dispatched_modes = select_auto_dispatch_modes(utc_dt)
    out_path = output_dir / "auto_dispatch_latest.json"

    if not dispatched_modes:
        receipt: dict[str, Any] = {
            "schema": "gse.automation.auto_dispatch.v1",
            "mode": "auto-dispatch",
            "status": "SKIPPED_NO_ACTIVE_WINDOW",
            "quality_tier": "TIER_A",
            "dispatched_modes": [],
            "results": [],
            "odds_api_credits_used": 0,
            "release_flags_mutated": False,
            "generated_at_utc": now_dt.isoformat(),
            "utc_weekday": utc_dt.weekday(),
            "ct_weekday": ct_dt.weekday(),
            "artifact_path": str(out_path),
        }
        _write_json_lf(out_path, receipt)
        return receipt

    results = [
        _run_single_mode(
            mode=sub_mode,
            now_dt=now_dt,
            out_dir=output_dir,
            f_root=feeds_root,
            dry_run=dry_run,
            allow_missing_ml_service=allow_missing_ml_service,
            fetcher=fetch_json,
        )
        for sub_mode in dispatched_modes
    ]

    statuses = [str(r.get("status") or "") for r in results]
    if "FAIL" in statuses:
        overall_status = "FAIL"
        overall_tier = "TIER_B"
    elif "DEGRADED_TIER_B" in statuses or any(
        r.get("quality_tier") == "TIER_B" for r in results
    ):
        overall_status = "DEGRADED_TIER_B"
        overall_tier = "TIER_B"
    elif dry_run and "DRY_RUN_OK" in statuses:
        overall_status = "DRY_RUN_OK"
        overall_tier = "TIER_A"
    else:
        overall_status = "OK"
        overall_tier = "TIER_A"

    receipt = {
        "schema": "gse.automation.auto_dispatch.v1",
        "mode": "auto-dispatch",
        "status": overall_status,
        "quality_tier": overall_tier,
        "dispatched_modes": dispatched_modes,
        "results": results,
        "odds_api_credits_used": sum(int(r.get("odds_api_credits_used", 0)) for r in results),
        "release_flags_mutated": any(bool(r.get("release_flags_mutated", False)) for r in results),
        "generated_at_utc": now_dt.isoformat(),
        "utc_weekday": utc_dt.weekday(),
        "ct_weekday": ct_dt.weekday(),
        "artifact_path": str(out_path),
    }
    _write_json_lf(out_path, receipt)
    return receipt


def execute_automation_mode(
    *,
    mode: str,
    now_utc: str | None = None,
    dry_run: bool = False,
    output_dir: Path | None = None,
    feeds_root: Path | None = None,
    allow_missing_ml_service: bool = False,
    fetch_json: Callable[[str], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Execute one hands-off automation mode with strict sleep-window & safety guards."""
    now_dt = parse_utc_timestamp(now_utc)
    guard = RuntimeGovernanceGuard(
        "nfl_nba_hands_off_automation",
        max_cost_usd=0.0,
        max_turns=20,
        timeout_seconds=480.0,
    )
    if guard.is_killed():
        return {
            "schema": "gse.automation.kill_switch_skip.v1",
            "mode": mode,
            "status": "SKIPPED_KILL_SWITCH",
            "reason": guard.kill_reason(),
            "generated_at_utc": now_dt.isoformat(),
            "odds_api_credits_used": 0,
            "release_flags_mutated": False,
        }
    guard.record_turn(cost_usd=0.0, turns=1)

    if is_in_neon_sleep_window(now_dt):
        return {
            "schema": "gse.automation.sleep_skip.v1",
            "mode": mode,
            "status": "SKIPPED_NEON_SLEEP_WINDOW",
            "generated_at_utc": now_dt.isoformat(),
            "odds_api_credits_used": 0,
            "release_flags_mutated": False,
        }

    out_dir = output_dir or (REPO_ROOT / "data" / "engine" / "automation")
    f_root = feeds_root or (REPO_ROOT / "brain" / "feeds")
    fetcher = fetch_json or _default_fetch_json

    if mode == "auto-dispatch":
        return _run_auto_dispatch(
            now_dt=now_dt,
            output_dir=out_dir,
            feeds_root=f_root,
            dry_run=dry_run,
            allow_missing_ml_service=allow_missing_ml_service,
            fetch_json=fetcher,
        )
    return _run_single_mode(
        mode=mode,
        now_dt=now_dt,
        out_dir=out_dir,
        f_root=f_root,
        dry_run=dry_run,
        allow_missing_ml_service=allow_missing_ml_service,
        fetcher=fetcher,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run Galaxy Sports Edge NFL + NBA hands-off automation mode."
    )
    parser.add_argument(
        "--mode",
        required=True,
        choices=AUTOMATION_MODES,
    )
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--now-utc", default=None)
    parser.add_argument("--output-dir", default=None)
    parser.add_argument("--allow-missing-ml-service", action="store_true")
    args = parser.parse_args(argv)

    out_dir = Path(args.output_dir) if args.output_dir else None
    result = execute_automation_mode(
        mode=args.mode,
        now_utc=args.now_utc,
        dry_run=args.dry_run,
        output_dir=out_dir,
        allow_missing_ml_service=args.allow_missing_ml_service,
    )
    print(json.dumps(result, ensure_ascii=True))
    if args.mode in {"health-audit", "auto-dispatch"} and result.get("status") == "FAIL":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
