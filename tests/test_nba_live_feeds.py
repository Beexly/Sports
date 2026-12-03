#!/usr/bin/env python3
"""
Tests for intelligence/nba/nba_live_feeds.py (w1-s02).

Covers:
- Pure 7-bit ASCII enforcement and zero cdn.nba.com / stats.nba.com hard deps.
- Team and player normalization (including 'Last, First', diacritics, suffixes).
- Two-sided Pinnacle Shin and multiplicative devig (zero -110/-110 fallback).
- Parsers on real/saved payloads for all NBA sources.
- TTL disk cache + retry/backoff + Underdog v2 query params + BBR graceful fallback.
- Live health check receipt verification.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List

import pymupdf
import pytest

from intelligence.nba import nba_live_feeds as nlf


REPO_ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = REPO_ROOT / "intelligence" / "nba" / "nba_live_feeds.py"
TEST_PATH = Path(__file__).resolve()


def _assert_pure_ascii(path: Path) -> None:
    raw = path.read_bytes()
    non_ascii = [(idx, b) for idx, b in enumerate(raw) if b >= 128]
    assert not non_ascii, f"{path.name} has non-ASCII bytes: {non_ascii[:5]}"


# ---------------------------------------------------------------------------
# 1. Policy, ASCII, and Zero Forbidden URL Checks
# ---------------------------------------------------------------------------


def test_pure_ascii_and_policy_constants() -> None:
    _assert_pure_ascii(MODULE_PATH)
    _assert_pure_ascii(TEST_PATH)
    assert nlf.ODDS_API_REQUIRED is False

    src = MODULE_PATH.read_text(encoding="utf-8")
    # Ensure no active URL references cdn.nba.com or stats.nba.com.
    for line in src.splitlines():
        stripped = line.strip()
        if stripped.startswith("#") or stripped.startswith('"') or stripped.startswith("-"):
            continue
        assert "https://cdn.nba.com" not in stripped
        assert "http://cdn.nba.com" not in stripped
        assert "https://stats.nba.com" not in stripped
        assert "http://stats.nba.com" not in stripped


# ---------------------------------------------------------------------------
# 2. Normalization Tests
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Boston Celtics", "BOS"),
        ("BRK", "BKN"),
        ("Brooklyn Nets", "BKN"),
        ("PHO", "PHX"),
        ("Phoenix Suns", "PHX"),
        ("CHO", "CHA"),
        ("GS", "GSW"),
        ("Golden State", "GSW"),
        ("NY", "NYK"),
        ("SA", "SAS"),
        ("NO", "NOP"),
        ("UTAH", "UTA"),
        ("WSH", "WAS"),
        ("LA Clippers", "LAC"),
        ("Los Angeles Clippers", "LAC"),
        ("LA Lakers", "LAL"),
        ("Los Angeles Lakers", "LAL"),
        ("Philadelphia 76ers", "PHI"),
        ("Portland Trail Blazers", "POR"),
    ],
)
def test_normalize_nba_team(raw: str, expected: str) -> None:
    assert nlf.normalize_nba_team(raw) == expected


def test_normalize_player_name() -> None:
    assert nlf.normalize_player_name("Nikola Jokic") == "nikola jokic"
    assert nlf.normalize_player_name("Nikola Joki\u0107") == "nikola jokic"
    assert nlf.normalize_player_name("Luka Don\u010di\u0107") == "luka doncic"
    assert nlf.normalize_player_name("Braun, Christian") == "christian braun"
    assert nlf.normalize_player_name("Holmes II, DaRon") == "daron holmes"
    assert nlf.normalize_player_name("Gary Trent Jr.") == "gary trent"
    assert nlf.normalize_player_name("Michael Porter, Jr.") == "michael porter"
    assert nlf.normalize_player_name("A.J. Green") == "aj green"
    assert nlf.normalize_player_name("") == ""


# ---------------------------------------------------------------------------
# 3. Two-Sided Pinnacle Devig (No -110/-110 Fallback)
# ---------------------------------------------------------------------------


def test_devig_two_way_american_shin_and_multiplicative() -> None:
    even = nlf.devig_two_way_american(-110, -110, method="shin")
    assert math.isclose(even["fair_prob_a"], 0.5, abs_tol=1e-6)
    assert math.isclose(even["fair_prob_b"], 0.5, abs_tol=1e-6)
    assert math.isclose(even["overround"], 0.047619, abs_tol=1e-5)

    skewed = nlf.devig_two_way_american(-281, 243, method="shin")
    assert math.isclose(skewed["fair_prob_a"] + skewed["fair_prob_b"], 1.0, abs_tol=1e-6)
    assert skewed["fair_prob_a"] > skewed["fair_prob_b"]
    assert skewed["shin_z"] > 0.0
    # Shin corrects favourite-longshot bias relative to naive multiplicative.
    assert skewed["shin_prob_a"] != skewed["mult_prob_a"]

    with pytest.raises(ValueError):
        nlf.devig_two_way_american(None, -110)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        nlf.devig_two_way_american(0, -110)


def test_parse_pinnacle_nba_payload_skips_one_sided_no_synthetic_fallback() -> None:
    matchups = [
        {
            "id": 1001,
            "type": "matchup",
            "participants": [
                {"id": 1, "alignment": "home", "name": "Milwaukee Bucks"},
                {"id": 2, "alignment": "away", "name": "New York Knicks"},
            ],
        },
        {
            "id": 2002,
            "type": "special",
            "special": {"category": "Player Props", "description": "Miles Bridges Total Points"},
            "participants": [
                {"id": 21, "name": "Over"},
                {"id": 22, "name": "Under"},
            ],
        },
    ]
    markets = [
        {
            "matchupId": 1001,
            "type": "moneyline",
            "period": 0,
            "isAlternate": False,
            "cutoffAt": "2026-12-03T01:00:00+00:00",
            "prices": [
                {"designation": "home", "price": 243},
                {"designation": "away", "price": -281},
            ],
        },
        {
            "matchupId": 1001,
            "type": "spread",
            "period": 0,
            "isAlternate": False,
            "prices": [{"designation": "home", "points": 7.5, "price": -108}],  # one-sided
        },
        {
            "matchupId": 2002,
            "type": "total",
            "period": 0,
            "cutoffAt": "2026-12-03T00:30:00+00:00",
            "prices": [
                {"participantId": 21, "points": 14.5, "price": -116},
                {"participantId": 22, "points": 14.5, "price": -114},
            ],
        },
    ]
    parsed = nlf.parse_pinnacle_nba_payload(matchups, markets)
    assert parsed["skipped_one_sided"] == 1
    assert len(parsed["markets"]) == 1
    assert parsed["markets"][0]["home_team"] == "MIL"
    assert parsed["markets"][0]["away_team"] == "NYK"
    assert math.isclose(parsed["markets"][0]["fair_prob_a"] + parsed["markets"][0]["fair_prob_b"], 1.0, abs_tol=1e-5)

    assert len(parsed["player_props"]) == 1
    prop = parsed["player_props"][0]
    assert prop["description"] == "Miles Bridges Total Points"
    assert prop["side_a"] == "Over"
    assert prop["side_b"] == "Under"
    assert prop["points_a"] == 14.5
    assert math.isclose(prop["fair_prob_a"] + prop["fair_prob_b"], 1.0, abs_tol=1e-5)


# ---------------------------------------------------------------------------
# 4. Parser Tests on Saved / Synthetic Representative Payloads
# ---------------------------------------------------------------------------


def test_parse_referee_assignments_html() -> None:
    html = """
    <html><body>
      <p><strong>Replay Center:</strong>
        <span class="officials-links">
          <a href="https://example.com/1.pdf">Brent Haskill</a>,
          <a href="https://example.com/2.pdf">Dannica Baroody</a>,
          <a href="https://example.com/3.pdf">Tony Brothers</a>
        </span>
      </p>
      <table>
        <thead><tr><th>Game</th><th>Crew Chief</th><th>Referee</th><th>Umpire</th><th>Alternate</th></tr></thead>
        <tbody>
          <tr>
            <td>Memphis @ Detroit</td>
            <td>Scott Foster (#48)</td>
            <td>Ray Acosta (#54)</td>
            <td>Nate Cearley (#84)</td>
            <td></td>
          </tr>
        </tbody>
      </table>
      <h3>G League</h3>
      <table>
        <thead><tr><th>Game</th><th>Crew Chief</th><th>Referee</th><th>Umpire</th><th>Alternate</th></tr></thead>
        <tbody>
          <tr><td>Maine @ College Park</td><td>Biniam Maru (#45)</td><td>Evan Singletary (#65)</td><td>Ashley Birch (#16)</td><td></td></tr>
        </tbody>
      </table>
    </body></html>
    """
    rows = nlf.parse_referee_assignments_html(html)
    assert len(rows) == 1
    assert rows[0]["away_team"] == "MEM"
    assert rows[0]["home_team"] == "DET"
    assert rows[0]["crew_chief"] == "Scott Foster (#48)"
    assert rows[0]["replay_center"] == ["Brent Haskill", "Dannica Baroody", "Tony Brothers"]


def test_extract_latest_injury_pdf_url_and_parse_pdf() -> None:
    html = """
    <a href="https://ak-static.cms.nba.com/referee/injury/Injury-Report_2026-12-02_01_00PM.pdf">1 PM</a>
    <a href="https://ak-static.cms.nba.com/referee/injury/Injury-Report_2026-12-02_02_30PM.pdf">2:30 PM</a>
    <a href="https://ak-static.cms.nba.com/referee/injury/Injury-Report_2026-12-02_11_30AM.pdf">11:30 AM</a>
    """
    latest = nlf.extract_latest_injury_pdf_url(html)
    assert latest == "https://ak-static.cms.nba.com/referee/injury/Injury-Report_2026-12-02_02_30PM.pdf"

    # Build a coordinate-faithful NBA Injury Report PDF using PyMuPDF.
    doc = pymupdf.open()
    page = doc.new_page(width=842, height=595)
    page.insert_text((289, 45), "Injury Report: 12/02/26 02:30 PM")
    page.insert_text((23, 110), "Game Date")
    page.insert_text((120, 110), "Game Time")
    page.insert_text((200, 110), "Matchup")
    page.insert_text((264, 110), "Team")
    page.insert_text((425, 110), "Player Name")
    page.insert_text((585, 110), "Current Status")
    page.insert_text((666, 110), "Reason")

    page.insert_text((24, 132), "12/02/2026")
    page.insert_text((121, 132), "07:00 (ET)")
    page.insert_text((201, 132), "DEN@PHI")
    page.insert_text((265, 132), "Denver Nuggets")
    page.insert_text((426, 132), "Braun, Christian")
    page.insert_text((587, 132), "Questionable")
    page.insert_text((667, 132), "Injury/Illness - Illness")

    page.insert_text((265, 154), "Philadelphia 76ers")
    page.insert_text((426, 154), "Embiid, Joel")
    page.insert_text((587, 154), "Out")
    page.insert_text((667, 154), "Injury/Illness - Right Foot Plantar")
    page.insert_text((667, 168), "Fascia Injury Management")

    page.insert_text((265, 190), "Phoenix Suns")
    page.insert_text((667, 190), "NOT YET SUBMITTED")

    pdf_bytes = doc.tobytes()
    doc.close()

    parsed = nlf.parse_injury_report_pdf_bytes(pdf_bytes)
    recs = parsed["records"]
    assert len(recs) == 2
    assert recs[0]["player"] == "Christian Braun"
    assert recs[0]["norm_player"] == "christian braun"
    assert recs[0]["norm_team"] == "DEN"
    assert recs[0]["status"] == "QUESTIONABLE"
    assert recs[1]["player"] == "Joel Embiid"
    assert recs[1]["norm_team"] == "PHI"
    assert recs[1]["status"] == "OUT"
    assert "Fascia Injury Management" in recs[1]["reason"]
    assert len(parsed["not_yet_submitted"]) == 1
    assert parsed["not_yet_submitted"][0]["norm_team"] == "PHX"


def test_parse_prizepicks_underdog_dk_bbr() -> None:
    pp_payload = {
        "data": [
            {
                "id": "17752804",
                "type": "projection",
                "attributes": {
                    "line_score": 26.5,
                    "odds_type": "standard",
                    "adjusted_odds": False,
                    "is_live": False,
                    "start_time": "2026-12-02T19:30:00-05:00",
                    "status": "pre_game",
                    "game_id": "NBA_game_1",
                },
                "relationships": {
                    "new_player": {"data": {"type": "new_player", "id": "p1"}},
                    "stat_type": {"data": {"type": "stat_type", "id": "s1"}},
                    "game": {"data": {"type": "game", "id": "g1"}},
                    "duration": {"data": {"type": "duration", "id": "d1"}},
                },
            }
        ],
        "included": [
            {"type": "new_player", "id": "p1", "attributes": {"display_name": "Nikola Joki\u0107", "team": "DEN", "position": "C", "combo": False}},
            {"type": "stat_type", "id": "s1", "attributes": {"name": "Points"}},
            {"type": "game", "id": "g1", "attributes": {"external_game_id": "NBA_game_1"}},
            {"type": "duration", "id": "d1", "attributes": {"name": "Full"}},
        ],
    }
    pp_rows = nlf.parse_prizepicks_nba_payload(pp_payload)
    assert len(pp_rows) == 1
    assert pp_rows[0]["player"] == "Nikola Jokic"
    assert pp_rows[0]["norm_player"] == "nikola jokic"
    assert pp_rows[0]["team"] == "DEN"
    assert pp_rows[0]["stat_type"] == "Points"
    assert pp_rows[0]["line_score"] == 26.5

    ud_payload = {
        "players": [
            {"id": "pl1", "first_name": "Jayson", "last_name": "Tatum", "position_name": "PF", "team_id": "t_bos"}
        ],
        "appearances": [
            {"id": "app1", "player_id": "pl1", "match_id": 212205, "team_id": "t_bos"}
        ],
        "games": [
            {"id": 212205, "abbreviated_title": "CHA @ BOS", "home_team_id": "t_bos", "away_team_id": "t_cha", "scheduled_at": "2026-12-03T00:30:00Z"}
        ],
        "over_under_lines": [
            {
                "id": "line1",
                "over_under_id": "ou1",
                "stat_value": "25.5",
                "line_type": "balanced",
                "status": "active",
                "live_event": False,
                "over_under": {
                    "title": "Jayson Tatum Points O/U",
                    "appearance_stat": {
                        "appearance_id": "app1",
                        "display_stat": "Points",
                        "match_id": 212205,
                    },
                },
                "options": [
                    {"appearance_id": None, "choice": "higher", "american_price": "-112", "selection_header": "Jayson Tatum"},
                    {"appearance_id": None, "choice": "lower", "american_price": "-110", "selection_header": "Jayson Tatum"},
                ],
            }
        ],
    }
    ud_rows = nlf.parse_underdog_nba_payload(ud_payload)
    assert len(ud_rows) == 1
    assert ud_rows[0]["player"] == "Jayson Tatum"
    assert ud_rows[0]["norm_player"] == "jayson tatum"
    assert ud_rows[0]["team"] == "BOS"
    assert ud_rows[0]["over_american_price"] == "-112"
    assert ud_rows[0]["under_american_price"] == "-110"

    dk_payload = {
        "Contests": [{"id": 999, "n": "NBA $300K Special", "dg": 157582, "a": 5, "po": 300000.0, "m": 71343, "nt": 1200, "mec": 150, "sdstring": "Wed 7:00PM", "attr": {"IsGuaranteed": "true"}}],
        "DraftGroups": [{"DraftGroupId": 157582, "Sport": "NBA", "GameCount": 9, "ContestTypeId": 70, "StartDate": "2026-12-03T00:00:00Z", "StartDateEst": "2026-12-02T19:00:00", "DraftGroupTag": "Featured"}],
    }
    dk_parsed = nlf.parse_dk_nba_contests_payload(dk_payload)
    assert dk_parsed["contests_count"] == 1
    assert dk_parsed["draft_groups_count"] == 1
    assert dk_parsed["contests"][0]["is_guaranteed"] is True

    bbr_html = """
    <table id="per_game_stats">
      <tbody>
        <tr class="thead"><th>Rk</th><th data-stat="name_display">Player</th></tr>
        <tr>
          <td data-stat="name_display">Shai Gilgeous-Alexander</td>
          <td data-stat="team_name_abbr">OKC</td>
          <td data-stat="pos">PG</td>
          <td data-stat="games">20</td>
          <td data-stat="pts_per_g">31.4</td>
        </tr>
      </tbody>
    </table>
    """
    bbr_rows = nlf.parse_bbr_per_game_html(bbr_html)
    assert len(bbr_rows) == 1
    assert bbr_rows[0]["norm_player"] == "shai gilgeousalexander"
    assert bbr_rows[0]["team"] == "OKC"
    assert bbr_rows[0]["pts_per_g"] == 31.4


def test_parse_espn_core_odds_payload() -> None:
    payload = {
        "count": 1,
        "items": [
            {
                "provider": {"id": "100", "name": "DraftKings"},
                "details": "DET -3.5",
                "overUnder": 214.5,
                "spread": -3.5,
                "overOdds": -113.0,
                "underOdds": -107.0,
                "awayTeamOdds": {
                    "moneyLine": 141,
                    "spreadOdds": -103.0,
                    "open": {
                        "pointSpread": {"american": "+7.5"},
                        "spread": {"american": "-114"},
                        "moneyLine": {"american": "+212"},
                    },
                    "current": {
                        "pointSpread": {"american": "+3.5"},
                        "moneyLine": {"american": "+141"},
                    },
                },
                "homeTeamOdds": {
                    "moneyLine": -168,
                    "spreadOdds": -117.0,
                    "open": {
                        "pointSpread": {"american": "-7.5"},
                        "spread": {"american": "-106"},
                        "moneyLine": {"american": "-258"},
                    },
                    "current": {
                        "pointSpread": {"american": "-3.5"},
                        "moneyLine": {"american": "-168"},
                    },
                },
                "open": {
                    "total": {"american": "217.5"},
                    "over": {"american": "-110"},
                    "under": {"american": "-110"},
                },
                "current": {
                    "total": {"american": "214.5"},
                    "over": {"american": "-113"},
                    "under": {"american": "-107"},
                },
            }
        ],
    }
    parsed = nlf.parse_espn_core_odds_payload(payload, "401910076")
    assert parsed["source"] == "espn_core_odds"
    assert parsed["count"] == 1
    assert len(parsed["odds"]) == 1
    row = parsed["odds"][0]
    assert row["provider_name"] == "DraftKings"
    assert row["spread"] == -3.5
    assert row["over_under"] == 214.5
    assert row["home_moneyline"] == -168.0
    assert row["away_moneyline"] == 141.0
    assert row["open_spread_home"] == -7.5
    assert row["open_total"] == 217.5
    assert row["current_total"] == 214.5


# ---------------------------------------------------------------------------
# 5. Cache, Retry, Underdog Query Params, and BBR Fallback Tests
# ---------------------------------------------------------------------------


def test_disk_cache_retry_and_underdog_params(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(nlf, "CACHE_DIR", tmp_path / "cache")

    nlf.write_disk_cache("unit_test_key", {"ok": True}, meta={"http_status": 200})
    hit, payload, _ = nlf.read_disk_cache("unit_test_key", ttl_seconds=60)
    assert hit is True
    assert payload == {"ok": True}

    miss, _, _ = nlf.read_disk_cache("unit_test_key", ttl_seconds=-1)
    assert miss is False
    stale_hit, stale_payload, _ = nlf.read_disk_cache("unit_test_key", ttl_seconds=-1, allow_expired=True)
    assert stale_hit is True
    assert stale_payload == {"ok": True}

    # Verify Underdog strictly passes product=fantasy and sport_id=NBA.
    captured_calls: List[Dict[str, Any]] = []

    class _FakeResp:
        def __init__(self, status_code: int, data: Any) -> None:
            self.status_code = status_code
            self._data = data
            self.text = json.dumps(data) if isinstance(data, (dict, list)) else str(data)
            self.content = self.text.encode("utf-8")

        def json(self) -> Any:
            return self._data

    def _fake_get(url: str, params: Any = None, headers: Any = None, timeout: int = 20) -> _FakeResp:
        captured_calls.append({"url": url, "params": params})
        if "underdogfantasy.com" in url:
            if len(captured_calls) == 1:
                return _FakeResp(429, {})
            return _FakeResp(200, {"players": [], "appearances": [], "games": [], "over_under_lines": []})
        if "basketball-reference.com" in url:
            return _FakeResp(403, "cloudflare")
        return _FakeResp(404, {})

    monkeypatch.setattr(nlf.requests, "get", _fake_get)
    monkeypatch.setattr(nlf.time, "sleep", lambda _s: None)

    ud_rows = nlf.fetch_underdog_nba(use_cache=False)
    assert ud_rows == []
    assert len(captured_calls) == 2
    assert captured_calls[0]["params"] == {"product": "fantasy", "sport_id": "NBA"}

    # BBR graceful fallback when both requests and curl hit 403/429.
    monkeypatch.setattr(nlf, "_curl_get_text", lambda url, headers, timeout=25: (403, None, 5.0, "HTTP 403 (curl)"))
    bbr_uncached = nlf.fetch_bbr_per_game(season_year=2027, use_cache=False)
    assert bbr_uncached == []
    assert nlf._LAST_FETCH_STATUS["bbr_per_game"]["status"] == "rate_limited_or_blocked"

    nlf.write_disk_cache("bbr_per_game_2027", [{"player": "Test", "team": "BOS"}], meta={"http_status": 200})
    bbr_stale = nlf.fetch_bbr_per_game(season_year=2027, use_cache=False)
    assert len(bbr_stale) == 1
    assert bbr_stale[0]["player"] == "Test"

    # BBR curl HTTP/2 recovery path when requests gets 403.
    bbr_sample_html = (
        '<table id="per_game_stats"><tbody>'
        '<tr><td data-stat="name_display">Jayson Tatum</td>'
        '<td data-stat="team_name_abbr">BOS</td>'
        '<td data-stat="pts_per_g">27.2</td></tr>'
        "</tbody></table>"
    )
    monkeypatch.setattr(nlf, "_curl_get_text", lambda url, headers, timeout=25: (200, bbr_sample_html, 12.0, None))
    bbr_recovered = nlf.fetch_bbr_per_game(season_year=2027, use_cache=False)
    assert len(bbr_recovered) == 1
    assert bbr_recovered[0]["norm_player"] == "jayson tatum"
    assert nlf._LAST_FETCH_STATUS["bbr_per_game"]["http_status"] == 200


# ---------------------------------------------------------------------------
# 6. Live Health Check Integration Test
# ---------------------------------------------------------------------------


# Motif Group A (2026-12-03): stats.nba.com live feeds are IP-blocked on shared CI runners
@pytest.mark.host_only
def test_live_feeds_health_check_and_receipt() -> None:
    receipt = nlf.run_live_feeds_health_check(write_receipt=True, use_cache=False)
    assert receipt["oddsApiRequired"] is False
    assert receipt["zero_cdn_or_stats_nba_hard_deps"] is True
    assert nlf.HEALTH_RECEIPT_PATH.exists()
    _assert_pure_ascii(nlf.HEALTH_RECEIPT_PATH)

    saved = json.loads(nlf.HEALTH_RECEIPT_PATH.read_text(encoding="utf-8"))
    assert saved["zero_cdn_or_stats_nba_hard_deps"] is True

    # Honest reporting: sources_http_200 must equal exact count of 200s in sources.
    exact_200s = sum(1 for v in saved["sources"].values() if v.get("http_status") == 200)
    assert saved["sources_http_200"] == exact_200s
    assert saved["source_families_total"] == 10
    assert len(saved["source_families"]) == 10

    # Assert ESPN Core Odds returns HTTP 200 and >= 1 provider odds row.
    assert saved["sources"]["espn_core_odds"]["http_status"] == 200
    assert saved["summary_counts"]["espn_core_odds_rows"] >= 1

    # Assert explicit BBR status: either HTTP 200 with real rows or documented Cloudflare/rate-limit status.
    bbr_entry = saved["sources"]["bbr_per_game"]
    if bbr_entry["http_status"] == 200:
        assert bbr_entry["row_count"] > 0
        assert saved["summary_counts"]["bbr_per_game"] > 0
    else:
        assert bbr_entry["status"] in ("rate_limited_or_blocked", "rate_limited_stale_cache_fallback")
        assert bbr_entry.get("block_reason")

    assert saved["summary_counts"]["pbpstats_players"] > 0
    assert saved["summary_counts"]["official_referees"] > 0
    assert saved["summary_counts"]["official_injury_pdf_records"] > 0
    assert saved["summary_counts"]["espn_scoreboard_events"] > 0
    assert saved["summary_counts"]["espn_injuries"] > 0
    assert saved["summary_counts"]["pinnacle_game_markets"] > 0
    assert saved["summary_counts"]["prizepicks_projections"] > 0
    assert saved["summary_counts"]["underdog_lines"] > 0
    assert saved["summary_counts"]["dk_contests"] > 0
    assert saved["summary_counts"]["sdv_player_boxscore_rows"] > 0


def test_stdlib_html_parser_fallback_when_bs4_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(nlf, "BeautifulSoup", None)
    ref_html = (
        "<strong>Replay Center: Zach Zarba, Tony Brothers</strong>"
        "<table>"
        "<tr><th>Game</th><th>Crew Chief</th><th>Referee</th><th>Umpire</th></tr>"
        "<tr><td>MEM @ DET</td><td>Scott Foster (#48)</td><td>James Capers (#19)</td><td>Ben Taylor (#46)</td></tr>"
        "</table>"
    )
    refs = nlf.parse_referee_assignments_html(ref_html)
    assert len(refs) == 1
    assert refs[0]["away_team"] == "MEM"
    assert refs[0]["home_team"] == "DET"
    assert refs[0]["crew_chief"] == "Scott Foster (#48)"
    assert refs[0]["replay_center"] == ["Zach Zarba", "Tony Brothers"]

    bbr_html = (
        '<table id="per_game_stats"><tbody>'
        '<tr><th data-stat="name_display">Nikola Jokic</th>'
        '<td data-stat="team_name_abbr">DEN</td>'
        '<td data-stat="pts_per_g">29.5</td></tr>'
        "</tbody></table>"
    )
    bbr_rows = nlf.parse_bbr_per_game_html(bbr_html)
    assert len(bbr_rows) == 1
    assert bbr_rows[0]["player"] == "Nikola Jokic"
    assert bbr_rows[0]["team"] == "DEN"
    assert bbr_rows[0]["pts_per_g"] == 29.5


def test_curl_rejects_non_https_or_option_urls() -> None:
    for bad in ("file:///etc/passwd", "http://example.com", "--config=/tmp/x", "-K/tmp/x", ""):
        with pytest.raises(ValueError, match="Only https:// URLs are allowed"):
            nlf._curl_get_text(bad, {})
