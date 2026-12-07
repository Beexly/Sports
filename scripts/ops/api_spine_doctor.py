#!/usr/bin/env python3
"""API Spine Doctor: offline verification (and optional live probes) for the 13 lawful adapters."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.data_sources.unified_public_api_spine import (  # noqa: E402
    ADAPTER_SPECS,
    LAWFUL_PUBLIC_ADAPTER_IDS,
    PolicyError,
    TransportResponse,
    UnifiedPublicApiSpine,
)


class _DoctorClock:
    def __init__(self, initial: float = 1000.0) -> None:
        self.now = initial

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> float:
        self.now += seconds
        return self.now


def _offline_mock_payload(url: str) -> Any:
    if "api.weather.gov/points/" in url:
        return {
            "properties": {
                "forecastHourly": "https://api.weather.gov/gridpoints/SEW/124,67/forecast/hourly",
            }
        }
    if "api.weather.gov/gridpoints/" in url:
        return {"properties": {"periods": [{"temperature": 50, "windSpeed": "5 mph"}]}}
    return {"offline_ok": True, "url": url}


def run_offline_doctor() -> dict[str, Any]:
    checks: list[dict[str, Any]] = []
    clock = _DoctorClock()
    call_counter = {"count": 0}

    def offline_transport(url: str, headers: dict[str, str], timeout: float) -> TransportResponse:
        del headers, timeout
        call_counter["count"] += 1
        return TransportResponse(
            status_code=200,
            headers={"content-type": "application/json"},
            body="{}",
            payload=_offline_mock_payload(url),
        )

    spine = UnifiedPublicApiSpine(
        transport=offline_transport,
        clock=clock,
        failure_threshold=2,
        recovery_timeout_sec=30.0,
    )

    # 1. Verify all 13 adapters exist, require zero API keys, and succeed offline
    adapter_results: list[dict[str, Any]] = []
    for aid in LAWFUL_PUBLIC_ADAPTER_IDS:
        spec = spine.get_spec(aid)
        res = spine.fetch(aid, sport="nfl", use_cache=False)
        passed = (
            spec.requires_api_key is False
            and spec.waf_bypass_permitted is False
            and spec.execution_enabled is False
            and res.ok is True
            and res.bypass_attempted is False
        )
        adapter_results.append(
            {
                "adapter_id": aid,
                "registry_source_id": spec.registry_source_id,
                "cleared_for_storefront": spec.cleared_for_storefront,
                "read_only_research": spec.read_only_research,
                "execution_enabled": spec.execution_enabled,
                "ok": passed,
            }
        )
    checks.append(
        {
            "check": "all_13_adapters",
            "ok": len(LAWFUL_PUBLIC_ADAPTER_IDS) == 13
            and len(ADAPTER_SPECS) == 13
            and all(item["ok"] for item in adapter_results),
            "count": len(adapter_results),
        }
    )

    # 2. Verify TTL cache hit + expiry
    before_calls = call_counter["count"]
    r1 = spine.fetch("open_meteo_stadium_weather", ttl_sec=60)
    r2 = spine.fetch("open_meteo_stadium_weather", ttl_sec=60)
    clock.advance(61.0)
    r3 = spine.fetch("open_meteo_stadium_weather", ttl_sec=60)
    ttl_ok = (
        r1.ok
        and not r1.from_cache
        and r2.ok
        and r2.from_cache
        and r3.ok
        and not r3.from_cache
        and (call_counter["count"] - before_calls) == 2
    )
    checks.append({"check": "ttl_cache_hit_and_expiry", "ok": ttl_ok})

    # 3. Verify circuit breaker open -> short-circuit -> half-open -> closed recovery
    cb_clock = _DoctorClock(2000.0)
    cb_state = {"fail": True, "calls": 0}

    def cb_transport(_url: str, _headers: dict[str, str], _timeout: float) -> TransportResponse:
        cb_state["calls"] += 1
        if cb_state["fail"]:
            return TransportResponse(status_code=503, headers={}, body="down")
        return TransportResponse(status_code=200, headers={}, body="{}", payload={"ok": True})

    cb_spine = UnifiedPublicApiSpine(
        transport=cb_transport,
        clock=cb_clock,
        failure_threshold=2,
        recovery_timeout_sec=30.0,
    )
    f1 = cb_spine.fetch("nhl_web_api_v1", use_cache=False)
    f2 = cb_spine.fetch("nhl_web_api_v1", use_cache=False)
    short = cb_spine.fetch("nhl_web_api_v1", use_cache=False)
    cb_clock.advance(31.0)
    cb_state["fail"] = False
    rec = cb_spine.fetch("nhl_web_api_v1", use_cache=False)
    cb_ok = (
        not f1.ok
        and not f2.ok
        and short.short_circuited
        and short.status == "circuit_open"
        and cb_state["calls"] == 3
        and rec.ok
        and rec.circuit_state == "closed"
    )
    checks.append({"check": "circuit_breaker_lifecycle", "ok": cb_ok})

    # 4. Verify zero WAF/CAPTCHA bypass on HTTP 403 & 429
    waf_calls = {"count": 0}

    def waf_transport(url: str, _headers: dict[str, str], _timeout: float) -> TransportResponse:
        waf_calls["count"] += 1
        code = 403 if "draftkings" in url else 429
        return TransportResponse(status_code=code, headers={}, body="blocked")

    waf_spine = UnifiedPublicApiSpine(transport=waf_transport, clock=_DoctorClock())
    dk_res = waf_spine.fetch("draftkings_nash_public", use_cache=False)
    pp_res = waf_spine.fetch("prizepicks_partner_projections", use_cache=False)
    waf_ok = (
        dk_res.blocked
        and not dk_res.bypass_attempted
        and dk_res.status == "blocked_waf"
        and pp_res.blocked
        and not pp_res.bypass_attempted
        and pp_res.status == "rate_limited"
        and waf_calls["count"] == 2
    )
    checks.append({"check": "zero_waf_captcha_bypass", "ok": waf_ok})

    # 5. Verify Polymarket read-only research lock
    poly_spec = spine.get_spec("polymarket_gamma_readonly_research")
    poly_blocked_storefront = False
    poly_blocked_trade = False
    try:
        spine.fetch("polymarket_gamma_readonly_research", storefront=True)
    except PolicyError:
        poly_blocked_storefront = True
    try:
        spine.execute_polymarket_order(market_id="m1", side="YES", size=1.0)
    except PolicyError:
        poly_blocked_trade = True

    poly_ok = (
        poly_spec.read_only_research is True
        and poly_spec.cleared_for_storefront is False
        and poly_spec.execution_enabled is False
        and poly_blocked_storefront
        and poly_blocked_trade
    )
    checks.append({"check": "polymarket_readonly_research_lock", "ok": poly_ok})

    # 6. Verify nflverse carve-out blocks pfr_advstats
    carveout_ok = False
    try:
        spine.fetch("nflverse_github_releases", release_tag="pfr_advstats")
    except PolicyError:
        carveout_ok = True
    checks.append({"check": "nflverse_pfr_advstats_carveout", "ok": carveout_ok})

    all_ok = all(c["ok"] for c in checks)
    return {
        "mode": "offline",
        "checked_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ok": all_ok,
        "adapter_count": len(adapter_results),
        "checks": checks,
        "adapters": adapter_results,
    }


def run_live_doctor() -> dict[str, Any]:
    spine = UnifiedPublicApiSpine(timeout_sec=8.0)
    results: list[dict[str, Any]] = []
    for aid in LAWFUL_PUBLIC_ADAPTER_IDS:
        res = spine.fetch(aid, sport="nfl", intent="research", use_cache=False)
        results.append(
            {
                "adapter_id": aid,
                "ok": res.ok,
                "status": res.status,
                "http_status": res.http_status,
                "blocked": res.blocked,
                "bypass_attempted": res.bypass_attempted,
                "error": res.error,
            }
        )
    return {
        "mode": "live",
        "checked_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ok": True,
        "adapter_count": len(results),
        "adapters": results,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Lawful Public API Spine Doctor")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--offline", action="store_true", help="Run zero-network deterministic verification")
    mode.add_argument("--live", action="store_true", help="Run optional live read-only adapter probes")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args(argv)

    report = run_live_doctor() if args.live else run_offline_doctor()
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(
            f"[api_spine_doctor] mode={report['mode']} ok={report['ok']} "
            f"adapters={report['adapter_count']}"
        )
        if report["mode"] == "offline":
            for chk in report["checks"]:
                flag = "PASS" if chk["ok"] else "FAIL"
                print(f"  - {flag} {chk['check']}")
        else:
            for item in report["adapters"]:
                print(
                    f"  - {item['adapter_id']}: status={item['status']} "
                    f"http={item['http_status']} blocked={item['blocked']}"
                )
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
