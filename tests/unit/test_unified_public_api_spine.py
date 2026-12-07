"""TDD unit tests for the unified lawful multi-sport public API spine."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import pytest

from intelligence.data_sources.unified_public_api_spine import (
    ADAPTER_SPECS,
    LAWFUL_PUBLIC_ADAPTER_IDS,
    PolicyError,
    TransportResponse,
    UnifiedPublicApiSpine,
)


EXPECTED_ADAPTER_IDS = (
    "espn_nfl_scoreboard_summary",
    "espn_multi_sport_scoreboard",
    "nflverse_github_releases",
    "pinnacle_arcadia_guest",
    "draftkings_nash_public",
    "prizepicks_partner_projections",
    "underdog_v2_over_under",
    "open_meteo_stadium_weather",
    "nws_api_weather_gov",
    "nhl_web_api_v1",
    "mlb_statsapi_v1",
    "nba_cdn_live_data",
    "polymarket_gamma_readonly_research",
)


class FakeClock:
    def __init__(self, initial: float = 1000.0) -> None:
        self.now = initial

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> float:
        self.now += seconds
        return self.now


class RecordingTransport:
    def __init__(self, handler: Any) -> None:
        self.handler = handler
        self.calls: list[dict[str, Any]] = []

    def __call__(self, url: str, headers: dict[str, str], timeout: float) -> TransportResponse:
        self.calls.append({"url": url, "headers": dict(headers), "timeout": timeout})
        return self.handler(url, headers, timeout)


def _sample_payload_for_url(url: str) -> Any:
    if "site.api.espn.com" in url:
        if "/summary" in url:
            return {"header": {"id": "401"}, "boxscore": {"teams": []}}
        return {"events": [{"id": "401", "name": "DAL @ SEA"}]}
    if "api.github.com/repos/nflverse/nflverse-data" in url:
        return {"tag_name": "pbp", "assets": [{"name": "play_by_play_2026.parquet"}]}
    if "guest.api.arcadia.pinnacle.com" in url:
        return [{"matchupId": 123, "type": "spread", "prices": []}]
    if "sportsbook-nash.draftkings.com" in url:
        return {"events": [{"id": "dk-1", "name": "DAL @ SEA"}]}
    if "partner-api.prizepicks.com" in url:
        return {"data": [{"id": "pp-1"}], "included": []}
    if "api.underdogfantasy.com" in url:
        return {"over_under_lines": [{"id": "ud-1"}], "players": []}
    if "api.open-meteo.com" in url:
        return {"hourly": {"time": ["2026-12-07T18:00"], "temperature_2m": [48.0]}}
    if "api.weather.gov/points/" in url:
        return {
            "properties": {
                "forecastHourly": "https://api.weather.gov/gridpoints/SEW/124,67/forecast/hourly",
            }
        }
    if "api.weather.gov/gridpoints/" in url:
        return {"properties": {"periods": [{"temperature": 49, "windSpeed": "8 mph"}]}}
    if "api-web.nhle.com" in url:
        return {"games": [{"id": 2026020100, "gameState": "FUT"}]}
    if "statsapi.mlb.com" in url:
        return {"dates": [{"games": [{"gamePk": 745001}]}]}
    if "cdn.nba.com" in url:
        return {"scoreboard": {"games": [{"gameId": "0022600100"}]}}
    if "gamma-api.polymarket.com" in url:
        return [{"id": "poly-1", "question": "Test research market"}]
    return {"ok": True}


def test_all_13_lawful_zero_key_adapters_registered_and_fetch_cleanly() -> None:
    assert tuple(LAWFUL_PUBLIC_ADAPTER_IDS) == EXPECTED_ADAPTER_IDS
    assert set(ADAPTER_SPECS.keys()) == set(EXPECTED_ADAPTER_IDS)

    transport = RecordingTransport(
        lambda url, _headers, _timeout: TransportResponse(
            status_code=200,
            headers={"content-type": "application/json"},
            body="{}",
            payload=_sample_payload_for_url(url),
        )
    )
    spine = UnifiedPublicApiSpine(transport=transport, clock=FakeClock())

    for adapter_id in EXPECTED_ADAPTER_IDS:
        spec = spine.get_spec(adapter_id)
        assert spec.requires_api_key is False
        assert spec.waf_bypass_permitted is False
        assert spec.execution_enabled is False
        assert spec.base_url.startswith("https://")

        res = spine.fetch(adapter_id, sport="nfl", use_cache=False)
        assert res.ok is True, f"{adapter_id} failed: {res}"
        assert res.status == "ok"
        assert res.http_status == 200
        assert res.blocked is False
        assert res.bypass_attempted is False
        assert res.data is not None

    # nws_api_weather_gov performs points -> forecastHourly two-step lookup cleanly
    assert any("api.weather.gov/points/" in c["url"] for c in transport.calls)
    assert any("api.weather.gov/gridpoints/" in c["url"] for c in transport.calls)


def test_espn_multi_sport_scoreboard_supports_major_leagues() -> None:
    transport = RecordingTransport(
        lambda url, _headers, _timeout: TransportResponse(
            status_code=200,
            headers={},
            body="{}",
            payload={"events": [{"url": url}]},
        )
    )
    spine = UnifiedPublicApiSpine(transport=transport, clock=FakeClock())

    for sport, expected_fragment in (
        ("nfl", "/football/nfl/scoreboard"),
        ("ncaaf", "/football/college-football/scoreboard"),
        ("nba", "/basketball/nba/scoreboard"),
        ("ncaab", "/basketball/mens-college-basketball/scoreboard"),
        ("mlb", "/baseball/mlb/scoreboard"),
        ("nhl", "/hockey/nhl/scoreboard"),
        ("mls", "/soccer/usa.1/scoreboard"),
    ):
        res = spine.fetch("espn_multi_sport_scoreboard", sport=sport, use_cache=False)
        assert res.ok is True
        assert expected_fragment in res.url


def test_polymarket_read_only_research_lock_and_policy_enforcement() -> None:
    transport = RecordingTransport(
        lambda _url, _headers, _timeout: TransportResponse(
            status_code=200,
            headers={},
            body="[]",
            payload=[{"id": "m1"}],
        )
    )
    spine = UnifiedPublicApiSpine(transport=transport, clock=FakeClock())
    poly_spec = spine.get_spec("polymarket_gamma_readonly_research")

    assert poly_spec.read_only_research is True
    assert poly_spec.cleared_for_storefront is False
    assert poly_spec.execution_enabled is False

    # Read-only research fetch is allowed
    ok_res = spine.fetch("polymarket_gamma_readonly_research", intent="research")
    assert ok_res.ok is True
    assert len(transport.calls) == 1

    # Any trade, order, execution, signing, POST, or storefront intent MUST fail closed before network
    forbidden_calls = [
        {"intent": "storefront"},
        {"purpose": "storefront"},
        {"storefront": True},
        {"action": "trade"},
        {"action": "order"},
        {"action": "execute"},
        {"method": "POST"},
        {"intent": "commercial_display"},
    ]
    for kwargs in forbidden_calls:
        with pytest.raises((PolicyError, PermissionError)):
            spine.fetch("polymarket_gamma_readonly_research", **kwargs)

    with pytest.raises((PolicyError, PermissionError)):
        spine.execute_polymarket_order(market_id="m1", side="YES", size=10.0)

    with pytest.raises((PolicyError, PermissionError)):
        spine.publish_polymarket_to_storefront(market_id="m1")

    # Zero network calls occurred during rejected policy checks
    assert len(transport.calls) == 1


def test_nflverse_carve_out_blocks_restricted_pfr_advstats() -> None:
    transport = RecordingTransport(
        lambda _url, _headers, _timeout: TransportResponse(
            status_code=200,
            headers={},
            body="{}",
            payload={"ok": True},
        )
    )
    spine = UnifiedPublicApiSpine(transport=transport, clock=FakeClock())

    with pytest.raises((PolicyError, PermissionError)):
        spine.fetch("nflverse_github_releases", release_tag="pfr_advstats")

    with pytest.raises((PolicyError, PermissionError)):
        spine.fetch("nflverse_github_releases", asset="advstats_week_def_2026.csv")

    assert len(transport.calls) == 0


def test_ttl_cache_hit_and_expiry() -> None:
    clock = FakeClock(5000.0)
    counter = {"n": 0}

    def handler(_url: str, _headers: dict[str, str], _timeout: float) -> TransportResponse:
        counter["n"] += 1
        return TransportResponse(
            status_code=200,
            headers={},
            body="{}",
            payload={"seq": counter["n"]},
        )

    transport = RecordingTransport(handler)
    spine = UnifiedPublicApiSpine(transport=transport, clock=clock)

    first = spine.fetch("open_meteo_stadium_weather", ttl_sec=60)
    assert first.ok is True
    assert first.from_cache is False
    assert first.data == {"seq": 1}
    assert len(transport.calls) == 1

    # Within TTL -> cache hit, zero extra transport calls
    clock.advance(59.0)
    second = spine.fetch("open_meteo_stadium_weather", ttl_sec=60)
    assert second.ok is True
    assert second.from_cache is True
    assert second.status == "cached"
    assert second.data == {"seq": 1}
    assert len(transport.calls) == 1

    # Past TTL -> cache expired, transport called again
    clock.advance(2.0)
    third = spine.fetch("open_meteo_stadium_weather", ttl_sec=60)
    assert third.ok is True
    assert third.from_cache is False
    assert third.data == {"seq": 2}
    assert len(transport.calls) == 2


def test_circuit_breaker_opens_short_circuits_and_recovers_on_half_open_probe() -> None:
    clock = FakeClock(100.0)
    mode = {"fail": True}

    def handler(_url: str, _headers: dict[str, str], _timeout: float) -> TransportResponse:
        if mode["fail"]:
            return TransportResponse(
                status_code=503,
                headers={},
                body="upstream unavailable",
                payload=None,
            )
        return TransportResponse(
            status_code=200,
            headers={},
            body="{}",
            payload={"recovered": True},
        )

    transport = RecordingTransport(handler)
    spine = UnifiedPublicApiSpine(
        transport=transport,
        clock=clock,
        failure_threshold=3,
        recovery_timeout_sec=30.0,
    )

    for expected_calls in (1, 2, 3):
        r = spine.fetch("nhl_web_api_v1", use_cache=False)
        assert r.ok is False
        assert r.short_circuited is False
        assert len(transport.calls) == expected_calls

    assert spine.circuit_state("nhl_web_api_v1") == "open"

    # While open and before recovery timeout -> short-circuits with zero transport call
    clock.advance(10.0)
    short = spine.fetch("nhl_web_api_v1", use_cache=False)
    assert short.ok is False
    assert short.status == "circuit_open"
    assert short.short_circuited is True
    assert short.circuit_state == "open"
    assert len(transport.calls) == 3

    # Advance past recovery timeout -> half-open probe succeeds and closes circuit
    clock.advance(25.0)
    assert spine.circuit_state("nhl_web_api_v1") == "half_open"
    mode["fail"] = False
    probe = spine.fetch("nhl_web_api_v1", use_cache=False)
    assert probe.ok is True
    assert probe.short_circuited is False
    assert probe.circuit_state == "closed"
    assert probe.data == {"recovered": True}
    assert len(transport.calls) == 4


@pytest.mark.parametrize(
    ("status_code", "headers", "body", "expected_status"),
    [
        (403, {"cf-mitigated": "challenge"}, "Attention Required! Cloudflare", "blocked_waf"),
        (429, {"Retry-After": "120"}, "Too Many Requests", "rate_limited"),
        (200, {}, "<html>Please solve this reCAPTCHA challenge</html>", "blocked_waf"),
    ],
)
def test_zero_waf_captcha_bypass_rejects_cleanly_without_spoofing(
    status_code: int,
    headers: Mapping[str, str],
    body: str,
    expected_status: str,
) -> None:
    transport = RecordingTransport(
        lambda _url, _headers, _timeout: TransportResponse(
            status_code=status_code,
            headers=dict(headers),
            body=body,
            payload=None,
        )
    )
    spine = UnifiedPublicApiSpine(transport=transport, clock=FakeClock())

    res = spine.fetch("draftkings_nash_public", use_cache=False)
    assert res.ok is False
    assert res.blocked is True
    assert res.bypass_attempted is False
    assert res.status == expected_status
    # Exactly 1 transport call: never retries with spoofed headers or CAPTCHA bypass
    assert len(transport.calls) == 1

    sent_headers = {k.lower(): v for k, v in transport.calls[0]["headers"].items()}
    assert "x-forwarded-for" not in sent_headers
    assert "x-real-ip" not in sent_headers
    assert "galaxysportsedge" in sent_headers.get("user-agent", "").lower()


def test_public_feeds_spine_existing_exports_preserved() -> None:
    from intelligence.data_sources import public_feeds_spine

    expected_exports = (
        "normalize_ngs_statboard_rows",
        "fetch_ngs_statboard",
        "fetch_open_meteo_stadium_weather",
        "fetch_sleeper_trending",
        "load_ffb_udk_consensus",
        "fetch_espn_public_scoreboard",
        "get_cfbd_config",
        "get_odds_api_config",
    )
    for name in expected_exports:
        assert callable(getattr(public_feeds_spine, name))

