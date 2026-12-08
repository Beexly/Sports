"""Unit tests for auto-dispatch mode, T-85m windows, CT rollover, and GCP/GHA parity."""

from __future__ import annotations

import json
from pathlib import Path
import re

import pytest

from scripts.ops.run_nfl_nba_hands_off_automation import (
    REPO_ROOT,
    execute_automation_mode,
    main,
    parse_utc_timestamp,
    select_auto_dispatch_modes,
)

T85M_CRONS = {
    "45 23 * * 1,4",
    "35 16 * * 0",
    "35 19 * * 0",
    "45 23 * * 0",
    "35 16 * * 6",
}


def test_sleep_window_blocks_auto_dispatch_fail_closed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    for ts in ("2026-12-07T08:30:00Z", "2026-12-07T10:15:00Z", "2026-12-07T12:29:00Z"):
        assert select_auto_dispatch_modes(parse_utc_timestamp(ts)) == []

    assert select_auto_dispatch_modes(parse_utc_timestamp("2026-12-07T12:30:00Z")) == [
        "nba-postgame-settle",
        "nfl-postgame-settle",
    ]

    called = {"count": 0}

    def _boom(_url: str) -> dict:
        called["count"] += 1
        return {}

    for ts in ("2026-12-07T08:30:00Z", "2026-12-07T10:00:00Z", "2026-12-07T12:29:00Z"):
        res = execute_automation_mode(
            mode="auto-dispatch",
            now_utc=ts,
            output_dir=tmp_path,
            feeds_root=tmp_path / "feeds",
            fetch_json=_boom,
        )
        assert res["status"] == "SKIPPED_NEON_SLEEP_WINDOW"
        assert res["mode"] == "auto-dispatch"
        assert res["odds_api_credits_used"] == 0
        assert res["release_flags_mutated"] is False

    assert called["count"] == 0
    assert list(tmp_path.iterdir()) == []

    rc = main(
        [
            "--mode",
            "auto-dispatch",
            "--now-utc",
            "2026-12-07T09:45:00Z",
            "--output-dir",
            str(tmp_path),
        ]
    )
    assert rc == 0
    printed = json.loads(capsys.readouterr().out.strip())
    assert printed["status"] == "SKIPPED_NEON_SLEEP_WINDOW"


@pytest.mark.parametrize(
    ("date_str", "expected"),
    [
        ("2026-12-07", ["nba-postgame-settle", "nfl-postgame-settle"]),  # Mon
        ("2026-12-08", ["nba-postgame-settle", "nfl-postgame-settle"]),  # Tue
        ("2026-12-09", ["nba-postgame-settle"]),  # Wed
        ("2026-12-10", ["nba-postgame-settle"]),  # Thu
        ("2026-12-11", ["nba-postgame-settle", "nfl-postgame-settle"]),  # Fri
        ("2026-12-12", ["nba-postgame-settle"]),  # Sat
        ("2026-12-13", ["nba-postgame-settle", "nfl-postgame-settle"]),  # Sun
    ],
)
def test_postgame_settle_window_weekday_coverage(date_str: str, expected: list[str]) -> None:
    for hhmm in ("12:30:00Z", "13:00:00Z", "13:44:00Z"):
        modes = select_auto_dispatch_modes(parse_utc_timestamp(f"{date_str}T{hhmm}"))
        assert modes == expected


def test_health_audit_window_and_execution(tmp_path: Path) -> None:
    for day in range(7, 14):
        for hhmm in ("13:45:00Z", "14:00:00Z", "14:59:00Z"):
            modes = select_auto_dispatch_modes(
                parse_utc_timestamp(f"2026-12-{day:02d}T{hhmm}")
            )
            assert modes == ["health-audit"]

    res = execute_automation_mode(
        mode="auto-dispatch",
        now_utc="2026-12-07T14:00:00Z",
        output_dir=tmp_path,
        allow_missing_ml_service=True,
    )
    assert res["status"] == "OK"
    assert res["dispatched_modes"] == ["health-audit"]
    assert res["release_flags_mutated"] is False
    assert len(res["results"]) == 1
    assert res["results"][0]["cron_matrix_ok"] is True
    assert res["results"][0]["hygiene_ok"] is True
    assert (tmp_path / "auto_dispatch_latest.json").is_file()
    assert (tmp_path / "automation_health_latest.json").is_file()

    rc = main(
        [
            "--mode",
            "auto-dispatch",
            "--now-utc",
            "2026-12-07T14:00:00Z",
            "--output-dir",
            str(tmp_path),
            "--allow-missing-ml-service",
        ]
    )
    assert rc == 0


@pytest.mark.parametrize(
    ("date_str", "expected"),
    [
        ("2026-12-07", ["nba-pretip-sync"]),  # Mon
        ("2026-12-08", ["nba-pretip-sync"]),  # Tue
        ("2026-12-09", ["nba-pretip-sync"]),  # Wed
        ("2026-12-10", ["nba-pretip-sync"]),  # Thu
        ("2026-12-11", ["nba-pretip-sync"]),  # Fri
        ("2026-12-12", ["nba-pretip-sync", "nfl-pregame-sync"]),  # Sat
        ("2026-12-13", ["nba-pretip-sync", "nfl-pregame-sync"]),  # Sun
    ],
)
def test_morning_pretip_and_weekend_t85m_window_coverage(
    date_str: str, expected: list[str]
) -> None:
    for hhmm in ("15:30:00Z", "16:00:00Z", "16:35:00Z", "17:29:00Z"):
        modes = select_auto_dispatch_modes(parse_utc_timestamp(f"{date_str}T{hhmm}"))
        assert modes == expected


def test_afternoon_nfl_window_covers_fri_injury_and_sun_late_t85m() -> None:
    for ts in (
        "2026-12-11T19:00:00Z",  # Fri start
        "2026-12-11T20:00:00Z",  # Fri 14:00 CT injury sweep
        "2026-12-13T19:35:00Z",  # Sun 13:35 CT afternoon T-85m inactives
        "2026-12-13T20:59:00Z",  # Sun end
    ):
        assert select_auto_dispatch_modes(parse_utc_timestamp(ts)) == ["nfl-pregame-sync"]


@pytest.mark.parametrize(
    ("utc_ts", "expected"),
    [
        # 21:30..23:59 UTC same CT weekday
        ("2026-12-07T21:30:00Z", ["nba-pretip-sync", "nfl-pregame-sync"]),  # Mon
        ("2026-12-07T22:00:00Z", ["nba-pretip-sync", "nfl-pregame-sync"]),  # Mon 16:00 CT
        ("2026-12-07T23:45:00Z", ["nba-pretip-sync", "nfl-pregame-sync"]),  # Mon T-85m
        ("2026-12-08T22:30:00Z", ["nba-pretip-sync"]),  # Tue
        ("2026-12-09T23:59:00Z", ["nba-pretip-sync"]),  # Wed
        ("2026-12-10T22:00:00Z", ["nba-pretip-sync", "nfl-pregame-sync"]),  # Thu 16:00 CT
        ("2026-12-10T23:45:00Z", ["nba-pretip-sync", "nfl-pregame-sync"]),  # Thu T-85m
        ("2026-12-11T22:30:00Z", ["nba-pretip-sync"]),  # Fri
        ("2026-12-12T22:30:00Z", ["nba-pretip-sync", "nfl-pregame-sync"]),  # Sat
        ("2026-12-13T23:45:00Z", ["nba-pretip-sync", "nfl-pregame-sync"]),  # Sun SNF T-85m
        # 00:00..00:30 UTC rolls back to previous America/Chicago weekday
        ("2026-12-08T00:00:00Z", ["nba-pretip-sync", "nfl-pregame-sync"]),  # Tue UTC = Mon CT
        ("2026-12-08T00:15:00Z", ["nba-pretip-sync", "nfl-pregame-sync"]),  # Tue UTC = Mon CT
        ("2026-12-09T00:15:00Z", ["nba-pretip-sync"]),  # Wed UTC = Tue CT
        ("2026-12-10T00:29:00Z", ["nba-pretip-sync"]),  # Thu UTC = Wed CT
        ("2026-12-11T00:15:00Z", ["nba-pretip-sync", "nfl-pregame-sync"]),  # Fri UTC = Thu CT
        ("2026-12-12T00:15:00Z", ["nba-pretip-sync"]),  # Sat UTC = Fri CT
        ("2026-12-13T00:15:00Z", ["nba-pretip-sync", "nfl-pregame-sync"]),  # Sun UTC = Sat CT
        ("2026-12-14T00:15:00Z", ["nba-pretip-sync", "nfl-pregame-sync"]),  # Mon UTC = Sun CT
        # CDT (UTC-5) rollover check
        ("2026-09-15T00:15:00Z", ["nba-pretip-sync", "nfl-pregame-sync"]),  # Tue UTC = Mon CDT
        ("2026-09-16T00:15:00Z", ["nba-pretip-sync"]),  # Wed UTC = Tue CDT
    ],
)
def test_primetime_and_t85m_window_ct_weekday_and_midnight_rollover(
    utc_ts: str, expected: list[str]
) -> None:
    assert select_auto_dispatch_modes(parse_utc_timestamp(utc_ts)) == expected


def test_out_of_window_idle_hours_skip_without_network(tmp_path: Path) -> None:
    called = {"count": 0}

    def _boom(_url: str) -> dict:
        called["count"] += 1
        return {}

    for ts in (
        "2026-12-08T00:30:00Z",
        "2026-12-08T03:00:00Z",
        "2026-12-08T08:29:00Z",
        "2026-12-08T15:00:00Z",
        "2026-12-08T17:30:00Z",
        "2026-12-08T18:59:00Z",
        "2026-12-08T21:00:00Z",
        "2026-12-08T21:29:00Z",
    ):
        assert select_auto_dispatch_modes(parse_utc_timestamp(ts)) == []
        res = execute_automation_mode(
            mode="auto-dispatch",
            now_utc=ts,
            output_dir=tmp_path,
            fetch_json=_boom,
        )
        assert res["status"] == "SKIPPED_NO_ACTIVE_WINDOW"
        assert res["dispatched_modes"] == []
        assert res["odds_api_credits_used"] == 0

    assert called["count"] == 0


def test_monday_primetime_and_t85m_auto_dispatch_executes_both_and_fails_closed(
    tmp_path: Path,
) -> None:
    def _mock_fetch(url: str) -> dict:
        if "football/nfl/scoreboard" in url:
            return {
                "events": [
                    {
                        "id": "401772999",
                        "shortName": "CIN @ DAL",
                        "date": "2026-12-08T01:15Z",
                        "status": {"type": {"state": "pre", "completed": False}},
                        "competitions": [
                            {
                                "competitors": [
                                    {"homeAway": "home", "team": {"abbreviation": "DAL"}, "score": ""},
                                    {"homeAway": "away", "team": {"abbreviation": "CIN"}, "score": ""},
                                ]
                            }
                        ],
                    }
                ]
            }
        if "basketball/nba/scoreboard" in url:
            return {"events": []}
        if "injuries" in url:
            return {"injuries": [{"injuries": [{"id": "1"}]}]}
        if "open-meteo" in url:
            return {"current": {"temperature_2m": 54.0, "wind_speed_10m": 4.0, "precipitation": 0.0}}
        raise AssertionError(f"Unexpected URL: {url}")

    for ts in ("2026-12-07T22:00:00Z", "2026-12-07T23:45:00Z"):
        res = execute_automation_mode(
            mode="auto-dispatch",
            now_utc=ts,
            output_dir=tmp_path,
            fetch_json=_mock_fetch,
        )
        assert res["status"] == "OK"
        assert res["quality_tier"] == "TIER_A"
        assert res["dispatched_modes"] == ["nba-pretip-sync", "nfl-pregame-sync"]
        assert res["odds_api_credits_used"] == 0
        assert res["release_flags_mutated"] is False
        assert len(res["results"]) == 2
        assert (tmp_path / "nba_pretip_latest.json").is_file()
        assert (tmp_path / "nfl_pregame_latest.json").is_file()
        assert (tmp_path / "auto_dispatch_latest.json").is_file()

    def _down(_url: str) -> dict:
        raise TimeoutError("upstream timeout")

    degraded = execute_automation_mode(
        mode="auto-dispatch",
        now_utc="2026-12-07T23:45:00Z",
        output_dir=tmp_path,
        fetch_json=_down,
    )
    assert degraded["status"] == "DEGRADED_TIER_B"
    assert degraded["quality_tier"] == "TIER_B"

    dry = execute_automation_mode(
        mode="auto-dispatch",
        now_utc="2026-12-07T23:45:00Z",
        dry_run=True,
        output_dir=tmp_path,
        fetch_json=_down,
    )
    assert dry["status"] == "DRY_RUN_OK"
    assert dry["dispatched_modes"] == ["nba-pretip-sync", "nfl-pregame-sync"]


def test_gcp_manifest_and_github_workflow_mirror_t85m_and_auto_dispatch() -> None:
    manifest_path = REPO_ROOT / "infra" / "gcp" / "cron-migration" / "jobs-manifest.json"
    workflow_path = REPO_ROOT / ".github" / "workflows" / "nfl-nba-hands-off-automation.yml"

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    job = next(j for j in manifest["jobs"] if j["id"] == "nfl-nba-hands-off-automation")
    assert job["command"] == [
        "python",
        "scripts/ops/run_nfl_nba_hands_off_automation.py",
        "--mode",
        "auto-dispatch",
        "--allow-missing-ml-service",
    ]
    for sch in job["schedules"]:
        assert "command_override" not in sch

    manifest_crons = {sch["cron"] for sch in job["schedules"]}
    assert T85M_CRONS.issubset(manifest_crons)

    wf_text = workflow_path.read_text(encoding="utf-8")
    wf_crons = set(re.findall(r'-\s+cron:\s+"([^"]+)"', wf_text))
    assert manifest_crons == wf_crons
    assert {"0 18 * * 2,3,4,5,6", "0 2 * * *"}.issubset(manifest_crons)
    assert "- auto-dispatch" in wf_text
    assert "github.event.inputs.mode == 'auto-dispatch'" in wf_text
    for cron_expr in T85M_CRONS:
        assert f"github.event.schedule == '{cron_expr}'" in wf_text


def test_new_midday_rollover_and_late_westcoast_dispatch_windows() -> None:
    # Tue-Sat 18:00..18:54 UTC dispatches both NFL rollover & NBA pretip sync; Sun/Mon skip
    assert select_auto_dispatch_modes(parse_utc_timestamp("2026-12-08T18:00:00Z")) == [
        "nfl-pregame-sync",
        "nba-pretip-sync",
    ]
    assert select_auto_dispatch_modes(parse_utc_timestamp("2026-12-12T18:50:00Z")) == [
        "nfl-pregame-sync",
        "nba-pretip-sync",
    ]
    assert select_auto_dispatch_modes(parse_utc_timestamp("2026-12-13T18:00:00Z")) == []

    # 02:00..02:54 UTC dispatches late West Coast NBA daily plus NFL on Mon/Thu/Sat/Sun CT evenings
    assert select_auto_dispatch_modes(parse_utc_timestamp("2026-12-08T02:00:00Z")) == [
        "nba-pretip-sync",
        "nfl-pregame-sync",
    ]  # Mon 20:00 CT
    assert select_auto_dispatch_modes(parse_utc_timestamp("2026-12-08T02:50:00Z")) == [
        "nba-pretip-sync",
        "nfl-pregame-sync",
    ]  # Mon 20:50 CT (handles GHA queue jitter while keeping 03:00Z idle)
    assert select_auto_dispatch_modes(parse_utc_timestamp("2026-12-09T02:00:00Z")) == [
        "nba-pretip-sync",
    ]  # Tue 20:00 CT


def test_nba_pretip_run_downstream_uses_publish_slate_packet(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from unittest.mock import MagicMock
    import scripts.ops.publish_founder_command_brief_to_neon as brief_mod
    import scripts.ops.publish_nba_slate_to_neon as nba_mod
    from scripts.ops import run_nfl_nba_hands_off_automation as mod

    called_steps: list[str] = []
    mock_pub = MagicMock(return_value={"ok": True, "id": "nba_test_pkt"})
    mock_brief = MagicMock(return_value={"ok": True, "id": "founder_daily_command_brief_v1_latest"})

    def _fake_step(rel_script: str, args: tuple[str, ...] = ()) -> dict:
        called_steps.append(rel_script)
        return {"script": rel_script, "returncode": 0, "ok": True}

    monkeypatch.setattr(mod, "_run_bounded_py_step", _fake_step)
    monkeypatch.setattr(nba_mod, "publish_slate_packet", mock_pub)
    monkeypatch.setattr(brief_mod, "publish_founder_command_brief_to_neon", mock_brief)

    res = mod._run_nba_pretip_sync(
        now_dt=parse_utc_timestamp("2026-12-08T22:30:00Z"),
        output_dir=tmp_path,
        dry_run=False,
        fetch_json=lambda _u: {"events": [], "injuries": []},
        run_downstream=True,
    )
    assert called_steps == [
        "scripts/ops/nba_connected_game_workflow.py",
        "intelligence/nba/dfs/nba_dk_classic_and_showdown_optimizer.py",
    ]
    assert mock_pub.call_count == 1
    assert mock_brief.call_count == 1
    assert res["neon_nba_publish"]["ok"] is True
    assert res["founder_brief_publish"]["ok"] is True


def test_nba_pretip_run_downstream_skips_neon_when_workflow_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from unittest.mock import MagicMock
    import scripts.ops.publish_founder_command_brief_to_neon as brief_mod
    import scripts.ops.publish_nba_slate_to_neon as nba_mod
    from scripts.ops import run_nfl_nba_hands_off_automation as mod

    mock_pub = MagicMock(return_value={"ok": True, "id": "should_not_run"})
    mock_brief = MagicMock(return_value={"ok": True, "id": "founder_daily_command_brief_v1_latest"})

    def _fail_wf(rel_script: str, args: tuple[str, ...] = ()) -> dict:
        return {"script": rel_script, "returncode": 1, "ok": False}

    monkeypatch.setattr(mod, "_run_bounded_py_step", _fail_wf)
    monkeypatch.setattr(nba_mod, "publish_slate_packet", mock_pub)
    monkeypatch.setattr(brief_mod, "publish_founder_command_brief_to_neon", mock_brief)

    res = mod._run_nba_pretip_sync(
        now_dt=parse_utc_timestamp("2026-12-08T22:30:00Z"),
        output_dir=tmp_path,
        dry_run=False,
        fetch_json=lambda _u: {"events": [], "injuries": []},
        run_downstream=True,
    )
    assert mock_pub.call_count == 0
    assert res["neon_nba_publish"]["ok"] is False
    assert res["neon_nba_publish"]["skipped_reason"] == "UPSTREAM_NBA_WORKFLOW_FAILED"
    assert "nba_workflow_step_failed" in res["degraded_reasons"]

