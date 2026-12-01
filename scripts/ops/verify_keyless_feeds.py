#!/usr/bin/env python3
"""Verify keyless production fallback routes and free LLM endpoint liveness (read-only)."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

ROUTES = [
    ("sleeper_nfl_state", "https://api.sleeper.app/v1/state/nfl", "model"),
    ("kambi_betrivers_nfl", "https://eu-offering-api.kambicdn.com/offering/v2018/rsiusil/listView/american_football/nfl.json?lang=en_US&market=US", "ev_only"),
    ("pinnacle_guest_nfl", "https://guest.api.arcadia.pinnacle.com/0.1/leagues/889/matchups", "ev_only"),
    ("espn_scoreboard", "https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard", "model"),
    ("open_meteo_tampa", "https://api.open-meteo.com/v1/forecast?latitude=27.9759&longitude=-82.5033&hourly=temperature_2m,wind_speed_10m", "model"),
    ("openweathermap_tampa", "https://api.openweathermap.org/data/2.5/weather?q=Tampa,US", "model"),
    ("freellm_models", "https://freellm.net/v1/models", "ai_gateway"),
]


def probe_routes(timeout: int = 10) -> list[dict]:
    results = []
    owm_key = os.getenv("OPENWEATHERMAP_API_KEY", "")
    for name, url, lane in ROUTES:
        target = f"{url}&appid={owm_key}" if name == "openweathermap_tampa" and owm_key else url
        try:
            req = urllib.request.Request(target, headers={"User-Agent": "curl/8.0"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                results.append({"route": name, "lane": lane, "http_status": resp.status, "ok": resp.status == 200})
        except urllib.error.HTTPError as exc:
            results.append({"route": name, "lane": lane, "http_status": exc.code, "ok": False})
        except Exception as exc:
            results.append({"route": name, "lane": lane, "http_status": None, "ok": False, "error": str(exc)})
    return results


if __name__ == "__main__":
    print(json.dumps(probe_routes(), indent=2))
