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
