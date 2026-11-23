from __future__ import annotations

from scripts.ops.gse_live_context_autosync import (
    enrich_games_with_open_meteo,
    parse_espn_injuries,
    parse_espn_scoreboard,
)


def test_parse_espn_scoreboard_and_weather_short_circuit():
    mock_sb = {
        "season": {"year": 2026},
        "week": {"number": 12},
        "events": [
            {
                "id": "g_dome",
                "date": "2026-11-26T17:30Z",
                "competitions": [
                    {
                        "competitors": [
                            {"homeAway": "home", "team": {"abbreviation": "DET"}, "score": "0"},
                            {"homeAway": "away", "team": {"abbreviation": "CHI"}, "score": "0"},
                        ],
                        "status": {"type": {"name": "STATUS_SCHEDULED"}},
                        "venue": {"fullName": "Ford Field", "indoor": True},
                    }
                ],
            },
            {
                "id": "g_out",
                "date": "2026-11-26T21:30Z",
                "competitions": [
                    {
                        "competitors": [
                            {"homeAway": "home", "team": {"abbreviation": "BUF"}, "score": "24"},
                            {"homeAway": "away", "team": {"abbreviation": "KC"}, "score": "21"},
                        ],
                        "status": {"type": {"name": "STATUS_FINAL"}},
                        "venue": {"fullName": "Highmark Stadium", "indoor": False},
                    }
                ],
            },
        ],
    }

    parsed = parse_espn_scoreboard(mock_sb)
    assert parsed["week"] == 12
    assert parsed["game_count"] == 2
    assert parsed["status_counts"]["STATUS_FINAL"] == 1
    assert parsed["games"][0]["referee"]["status"] == "HONEST_EMPTY_UNPOSTED_PREGAME"

    called_urls = []

    def fake_wx(url: str):
        called_urls.append(url)
        return {
            "hourly": {
                "time": ["2026-11-26T21:00"],
                "temperature_2m": [28.0],
                "wind_speed_10m": [22.0],
                "precipitation": [2.54],
            }
        }

    enriched = enrich_games_with_open_meteo(parsed["games"], weather_fetcher=fake_wx)
    assert len(called_urls) == 1  # dome venue short-circuited without HTTP fetch
    assert enriched[0]["weather"]["indoor_neutral"] == 1.0
    assert enriched[1]["weather"]["passing_suppression_index"] > 0.35
    assert enriched[1]["weather"]["expected_total_drop_pts"] < -4.0


def test_parse_espn_injuries_filters_tracked_statuses():
    mock_inj = {
        "injuries": [
            {
                "displayName": "New England Patriots",
                "injuries": [
                    {
                        "status": "Out",
                        "shortComment": "Ruled out for Week 12",
                        "athlete": {"displayName": "Drake Maye", "position": {"abbreviation": "QB"}, "team": {"abbreviation": "NE"}},
                    },
                    {
                        "status": "Active",
                        "shortComment": "Full participant",
                        "athlete": {"displayName": "Backup Guard", "position": {"abbreviation": "OG"}, "team": {"abbreviation": "NE"}},
                    },
                ],
            }
        ]
    }
    parsed = parse_espn_injuries(mock_inj)
    assert parsed["teams_tracked"] == 1
    assert parsed["counts_by_status"]["Out"] == 1
    assert parsed["by_team"]["NE"][0]["player"] == "Drake Maye"
