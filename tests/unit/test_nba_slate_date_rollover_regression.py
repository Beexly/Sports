import pytest

from intelligence.nba.nba_stage0_roster_and_lineup_gate import build_and_write_stage0_truth
import scripts.ops.nba_connected_game_workflow as wf_mod
from scripts.ops.nba_connected_game_workflow import run_nba_connected_game_workflow


def test_run_nba_connected_game_workflow_always_passes_explicit_espn_date(
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """
    Regression test for morning rollover bug (run 47344244992 / 47349672378):
    when slate_date=None, fetch_espn_scoreboard must still receive the resolved
    ET YYYYMMDD string so ESPN does not serve yesterday's completed scoreboard.
    """
    captured_calls: list[dict[str, object]] = []

    monkeypatch.setattr(wf_mod, "_default_slate_date", lambda _now=None: "2026-12-04")

    scoreboard_fix = {
        "events": [
            {
                "event_id": "401909450",
                "away_team": "PHI",
                "home_team": "ATL",
                "date": "2026-12-05T00:00:00Z",
                "status_state": "pre",
            }
        ]
    }
    official_fix = {"ok": True, "players": []}
    pinnacle_fix = {
        "source": "pinnacle_arcadia_487_fixture",
        "fetched_at_utc": "2026-12-04T14:00:00Z",
        "markets": [
            {
                "away_team": "PHI",
                "home_team": "ATL",
                "period": 0,
                "market_type": "spread",
                "side_a": "home",
                "side_b": "away",
                "points_a": -2.5,
                "points_b": 2.5,
                "price_a": -105,
                "price_b": -105,
                "is_alternate": False,
                "cutoff_at": "2026-12-05T00:00:00Z",
            }
        ],
        "player_props": [],
    }

    def _fake_fetch_scoreboard(date_yyyymmdd=None, use_cache=True):
        captured_calls.append({"date_yyyymmdd": date_yyyymmdd, "use_cache": use_cache})
        assert date_yyyymmdd == "20261204", f"Expected explicit YYYYMMDD, got {date_yyyymmdd!r}"
        return scoreboard_fix

    monkeypatch.setattr(wf_mod, "fetch_espn_scoreboard", _fake_fetch_scoreboard)
    monkeypatch.setattr(
        wf_mod,
        "build_and_write_stage0_truth",
        lambda **kwargs: build_and_write_stage0_truth(
            slate_date=str(kwargs["slate_date"]),
            use_cache=True,
            offline=True,
            official_injury_report=official_fix,
            espn_scoreboard=scoreboard_fix,
            espn_injuries=[],
            espn_summaries={},
            prizepicks_lines=[],
            underdog_lines=[],
            write_files=False,
        ),
    )

    result = run_nba_connected_game_workflow(
        slate_date=None,
        as_of_utc="2026-12-04T14:00:00Z",
        n_worlds=100,
        seed=20261204,
        use_cache=False,
        scoreboard_data=None,
        stage0_truth=None,
        pinnacle_data=pinnacle_fix,
        n_bootstrap=40,
        bca_max_rows=40,
        write_outputs=False,
        engine_out_dir=tmp_path / "engine",
        docs_root_dir=tmp_path / "docs",
        feeds_root_dir=tmp_path / "feeds",
        stage0_out_dir=tmp_path / "stage0",
    )

    assert captured_calls == [{"date_yyyymmdd": "20261204", "use_cache": False}]
    assert result["summary"]["games_total_count"] == 1
    assert result["summary"]["games_completed_count"] == 1


def test_post_tipoff_auto_rolls_over_to_next_day_pre_tipoff_slate(
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """When all of today's games have already started ('in'/'post') and slate_date=None,
    auto roll over to tomorrow's upcoming 'pre' NBA slate instead of raising RuntimeError."""
    from pathlib import Path
    import scripts.ops.publish_nba_slate_to_neon as pub_mod

    _ = pub_mod
    monkeypatch.setattr(wf_mod, "_default_slate_date", lambda _now=None: "2026-12-07")

    today_started_sb = {
        "events": [
            {
                "event_id": "401937103",
                "away_team": "MIA",
                "home_team": "IND",
                "date": "2026-12-08T00:00:00Z",
                "status_state": "in",
            }
        ]
    }
    tomorrow_pre_sb = {
        "events": [
            {
                "event_id": "401937110",
                "away_team": "LAL",
                "home_team": "BOS",
                "date": "2026-12-09T00:30:00Z",
                "status_state": "pre",
            }
        ]
    }

    fetched_dates: list[str] = []

    def _fake_fetch(date_yyyymmdd=None, use_cache=True):
        fetched_dates.append(str(date_yyyymmdd))
        if date_yyyymmdd == "20261207":
            return today_started_sb
        if date_yyyymmdd == "20261208":
            return tomorrow_pre_sb
        return {"events": []}

    monkeypatch.setattr(wf_mod, "fetch_espn_scoreboard", _fake_fetch)
    monkeypatch.setattr(
        wf_mod,
        "build_and_write_stage0_truth",
        lambda **kwargs: build_and_write_stage0_truth(
            slate_date=str(kwargs["slate_date"]),
            use_cache=True,
            offline=True,
            official_injury_report={"ok": True, "players": []},
            espn_scoreboard=tomorrow_pre_sb,
            espn_injuries=[],
            espn_summaries={},
            prizepicks_lines=[],
            underdog_lines=[],
            write_files=False,
        ),
    )

    result = run_nba_connected_game_workflow(
        slate_date=None,
        as_of_utc="2026-12-08T02:35:00Z",
        n_worlds=100,
        seed=20261208,
        use_cache=False,
        scoreboard_data=None,
        stage0_truth=None,
        pinnacle_data={"source": "fixture", "markets": [], "player_props": []},
        n_bootstrap=20,
        bca_max_rows=20,
        write_outputs=False,
        engine_out_dir=Path(tmp_path) / "engine",
        docs_root_dir=Path(tmp_path) / "docs",
        feeds_root_dir=Path(tmp_path) / "feeds",
        stage0_out_dir=Path(tmp_path) / "stage0",
    )

    assert fetched_dates == ["20261207", "20261208"]
    assert result["summary"]["slate_date"] == "2026-12-08"
    assert result["summary"]["games_total_count"] == 1


def test_publish_slate_packet_blocks_stale_checked_in_summary(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Fail closed before Neon connect if resolved summary slate_date lags today ET by >1 day."""
    from datetime import datetime, timezone
    import scripts.ops.publish_nba_slate_to_neon as pub_mod

    monkeypatch.setattr(
        pub_mod,
        "_read_json_optional",
        lambda p: {"slate_date": "2026-12-02"} if "summary" in str(p) else None,
    )

    def _boom(*_a, **_kw):
        raise AssertionError("_connect_neon must not be called for stale slate_date")

    monkeypatch.setattr(pub_mod, "_connect_neon", _boom)

    res = pub_mod.publish_slate_packet(
        refresh_local=False,
        dry_run=False,
        now_utc=datetime(2026, 12, 8, 2, 35, tzinfo=timezone.utc),
    )
    assert res["ok"] is False
    assert res["persisted"] is False
    assert str(res["skipped_reason"]).startswith("STALE_SLATE_DATE_GUARD:2026-12-02<")

