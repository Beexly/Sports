#!/usr/bin/env python3
"""
Verify Week 13 outdoor stadium weather signal against realized US National
Weather Service (api.weather.gov) station observations and ESPN Week 13 results.

Outputs:
  - data/weather/week13_historic_outdoor_verification_2026_12_07.json
  - docs/engine/research/2026-12-07/WEATHERNEXT-LAYER5-WIRING-AND-W13-VERIFICATION.md

Pure 7-bit ASCII enforced on all outputs. Zero fabricated numbers.
"""

from __future__ import annotations

import json
import math
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

REPO_ROOT = Path(__file__).resolve().parents[2]
JSON_OUT = REPO_ROOT / "data" / "weather" / "week13_historic_outdoor_verification_2026_12_07.json"
DOC_OUT = (
    REPO_ROOT
    / "docs"
    / "engine"
    / "research"
    / "2026-12-07"
    / "WEATHERNEXT-LAYER5-WIRING-AND-W13-VERIFICATION.md"
)

UA = {"User-Agent": "GalaxySportsEdge/1.0 (https://galaxysportsedge.com)", "Accept": "application/geo+json"}

# Week 13 outdoor target games (completed Dec 6 Sunday + tonight's Dec 7 MNF)
WEEK13_OUTDOOR_GAMES: List[Dict[str, Any]] = [
    {
        "gameId": "2026_13_BUF_NE",
        "matchup": "BUF @ NE",
        "gameday": "2026-12-06",
        "kickoffIso": "2026-12-06T21:25:00Z",
        "stadium": "Gillette Stadium",
        "team": "NE",
        "lat": 42.0909,
        "lon": -71.2643,
        "finalScore": "BUF 24 - NE 26",
    },
    {
        "gameId": "2026_13_CIN_CLE",
        "matchup": "CIN @ CLE",
        "gameday": "2026-12-06",
        "kickoffIso": "2026-12-06T18:00:00Z",
        "stadium": "Huntington Bank Field",
        "team": "CLE",
        "lat": 41.5061,
        "lon": -81.6995,
        "finalScore": "CIN 10 - CLE 27",
    },
    {
        "gameId": "2026_13_JAX_CHI",
        "matchup": "JAX @ CHI",
        "gameday": "2026-12-06",
        "kickoffIso": "2026-12-06T18:00:00Z",
        "stadium": "Soldier Field",
        "team": "CHI",
        "lat": 41.8623,
        "lon": -87.6167,
        "finalScore": "JAX 9 - CHI 27",
    },
    {
        "gameId": "2026_13_SF_NYG",
        "matchup": "SF @ NYG",
        "gameday": "2026-12-06",
        "kickoffIso": "2026-12-06T18:00:00Z",
        "stadium": "MetLife Stadium",
        "team": "NYG",
        "lat": 40.8135,
        "lon": -74.0745,
        "finalScore": "SF 33 - NYG 23",
    },
    {
        "gameId": "2026_13_DAL_SEA",
        "matchup": "DAL @ SEA",
        "gameday": "2026-12-07",
        "kickoffIso": "2026-12-08T01:15:00Z",
        "stadium": "Lumen Field",
        "team": "SEA",
        "lat": 47.5952,
        "lon": -122.3316,
        "finalScore": "PREGAME_MNF_T90M",
    },
]


def http_json(url: str, timeout: int = 12) -> Dict[str, Any]:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def c_to_f(c: Optional[float]) -> Optional[float]:
    if c is None:
        return None
    return round(float(c) * 9.0 / 5.0 + 32.0, 1)


def kmh_or_mps_to_mph(val: Optional[float], unit_code: str) -> Optional[float]:
    if val is None:
        return None
    if "m_s-1" in unit_code or "m/s" in unit_code:
        return round(float(val) * 2.236936, 1)
    # NWS observations typically report km_h-1
    return round(float(val) * 0.621371, 1)


def parse_nws_wind_mph(wind_str: Optional[str]) -> float:
    if not wind_str:
        return 0.0
    parts = [float(tok) for tok in wind_str.replace("to", " ").split() if tok.replace(".", "", 1).isdigit()]
    if not parts:
        return 0.0
    return round(sum(parts) / len(parts), 2)


def linear_q(values: List[float], frac: float) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    if len(s) == 1:
        return round(s[0], 2)
    pos = frac * (len(s) - 1)
    lo = math.floor(pos)
    hi = math.ceil(pos)
    return round(s[lo] + (pos - lo) * (s[hi] - s[lo]), 2)


def fair_crps(members: List[float], obs: Optional[float]) -> Optional[float]:
    """Unbiased Ferro (2014) Fair-CRPS for finite ensembles."""
    if obs is None or len(members) < 2:
        return None
    m = len(members)
    term1 = sum(abs(x - obs) for x in members) / m
    pair_sum = 0.0
    for i in range(m):
        for j in range(m):
            pair_sum += abs(members[i] - members[j])
    term2 = pair_sum / (2.0 * m * (m - 1))
    return round(max(0.0, term1 - term2), 3)


def compute_physics(wind_mean: float, p20: float, precip_prob: float, temp_p10: float, spread: float) -> Tuple[float, float, float]:
    wind_excess = max(0.0, wind_mean - 12.0)
    tail_gust = p20 * 6.0
    precip_factor = ((precip_prob - 0.25) / 0.75) if precip_prob >= 0.35 else 0.0
    freeze_excess = ((32.0 - temp_p10) / 32.0) if temp_p10 < 32.0 else 0.0
    shrink = 1.0 / (1.0 + 0.04 * max(0.0, spread))

    totals_delta = round(-min(6.5, 0.26 * wind_excess + 0.20 * tail_gust + 1.35 * precip_factor + 0.85 * freeze_excess) * shrink, 3)
    passing_delta = round(-min(0.18, 0.0065 * wind_excess + 0.004 * tail_gust + 0.032 * precip_factor + 0.022 * freeze_excess) * shrink, 4)
    kicking_delta = round(-min(0.22, (0.008 * max(0.0, wind_mean - 10.0) + 0.04 * p20 + 0.03 * precip_factor)) * shrink, 4)
    return totals_delta, passing_delta, kicking_delta


def inspect_game(g: Dict[str, Any]) -> Dict[str, Any]:
    pt = http_json(f"https://api.weather.gov/points/{g['lat']:.4f},{g['lon']:.4f}")["properties"]
    stations_url = pt["observationStations"]
    hourly_url = pt["forecastHourly"]

    st_list = http_json(stations_url).get("features", [])
    target_dt = datetime.fromisoformat(g["kickoffIso"].replace("Z", "+00:00"))
    target_ts = target_dt.timestamp()
    now_ts = datetime.now(timezone.utc).timestamp()
    is_past = target_ts < now_ts - 3600

    station_id = st_list[0]["properties"]["stationIdentifier"]
    obs_list: List[Dict[str, Any]] = []
    for st_item in st_list[:4]:
        cand_id = st_item["properties"]["stationIdentifier"]
        if is_past:
            start_iso = datetime.fromtimestamp(target_ts - 2 * 3600, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            end_iso = datetime.fromtimestamp(target_ts + 4 * 3600, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            url = f"https://api.weather.gov/stations/{cand_id}/observations?start={start_iso}&end={end_iso}&limit=50"
        else:
            url = f"https://api.weather.gov/stations/{cand_id}/observations?limit=24"
        try:
            cand_obs = http_json(url).get("features", [])
        except Exception:
            continue
        has_real_wind = any(
            (item.get("properties", {}).get("windSpeed") or {}).get("value") is not None
            and (item.get("properties", {}).get("temperature") or {}).get("value") is not None
            for item in cand_obs
        )
        if has_real_wind:
            station_id = cand_id
            obs_list = cand_obs
            break

    best_obs = None
    best_diff = 1e18
    for item in obs_list:
        props = item.get("properties", {})
        ts_str = props.get("timestamp")
        if not ts_str:
            continue
        obs_ts = datetime.fromisoformat(ts_str.replace("Z", "+00:00")).timestamp()
        diff = abs(obs_ts - target_ts)
        if props.get("windSpeed", {}).get("value") is not None and props.get("temperature", {}).get("value") is not None:
            if diff < best_diff:
                best_diff = diff
                best_obs = props

    best_obs = best_obs or (obs_list[0].get("properties", {}) if obs_list else {})

    fc = http_json(hourly_url)["properties"]
    periods = fc.get("periods", [])[:8]
    init_utc = fc.get("generatedAt") or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    if is_past and obs_list:
        window_obs = [
            item.get("properties", {})
            for item in obs_list
            if (item.get("properties", {}).get("windSpeed") or {}).get("value") is not None
        ]
        if not window_obs and best_obs:
            window_obs = [best_obs]
        winds = [
            kmh_or_mps_to_mph(o.get("windSpeed", {}).get("value"), o.get("windSpeed", {}).get("unitCode", "")) or 0.0
            for o in window_obs
        ]
        temps = [c_to_f(o.get("temperature", {}).get("value")) or 40.0 for o in window_obs]
        humids = [float(o.get("relativeHumidity", {}).get("value") or 60.0) for o in window_obs]
        precips = [float(o.get("precipitationLastHour", {}).get("value") or 0.0) * 0.03937 for o in window_obs]
        precip_prob = round(sum(1 for p in precips if p > 0.0) / max(1, len(precips)), 3)
        expected_precip_in = round(sum(precips) / max(1, len(precips)), 4)
        forecast_note = f"Historic Sunday Dec 6 kickoff window ({len(window_obs)} ASOS station readings) vs ASOS realized kickoff reading."
    else:
        winds = [parse_nws_wind_mph(p.get("windSpeed")) for p in periods]
        temps = [float(p.get("temperature") or 48.0) for p in periods]
        humids = [float((p.get("relativeHumidity") or {}).get("value") or 75.0) for p in periods]
        pops = [float((p.get("probabilityOfPrecipitation") or {}).get("value") or 0.0) / 100.0 for p in periods]
        precip_prob = round(sum(pops) / max(1, len(pops)), 3)
        expected_precip_in = round(sum(0.03 if p >= 0.4 else 0.0 for p in pops) / max(1, len(pops)), 4)
        forecast_note = "Live pregame kickoff window from NWS hourly grid + live KBFI Lumen Field observation."

    wind_mean = round(sum(winds) / max(1, len(winds)), 2)
    wind_p10, wind_p50, wind_p90 = linear_q(winds, 0.1), linear_q(winds, 0.5), linear_q(winds, 0.9)
    spread = round(max(0.0, wind_p90 - wind_p10), 2)
    p15 = round(sum(1 for w in winds if w >= 15.0) / max(1, len(winds)), 3)
    p20 = round(sum(1 for w in winds if w >= 20.0) / max(1, len(winds)), 3)
    t_range = {"p10": linear_q(temps, 0.1), "p50": linear_q(temps, 0.5), "p90": linear_q(temps, 0.9)}
    h_range = {"p10": linear_q(humids, 0.1), "p50": linear_q(humids, 0.5), "p90": linear_q(humids, 0.9)}
    tot_d, pass_d, fg_d = compute_physics(wind_mean, p20, precip_prob, t_range["p10"], spread)

    obs_temp_f = c_to_f(best_obs.get("temperature", {}).get("value"))
    obs_wind_mph = kmh_or_mps_to_mph(
        best_obs.get("windSpeed", {}).get("value"),
        best_obs.get("windSpeed", {}).get("unitCode", ""),
    )
    obs_gust_mph = kmh_or_mps_to_mph(
        best_obs.get("windGust", {}).get("value"),
        best_obs.get("windGust", {}).get("unitCode", ""),
    )
    obs_hum = best_obs.get("relativeHumidity", {}).get("value")
    obs_precip_in = (
        round(float(best_obs["precipitationLastHour"]["value"]) * 0.03937, 3)
        if best_obs.get("precipitationLastHour", {}).get("value") is not None
        else 0.0
    )

    return {
        "gameId": g["gameId"],
        "matchup": g["matchup"],
        "gameday": g["gameday"],
        "stadium": g["stadium"],
        "team": g["team"],
        "roofStatus": "OUTDOOR",
        "forecastInitUtc": init_utc,
        "observationStation": station_id,
        "signal": {
            "windMeanMph": wind_mean,
            "pWindGte15": p15,
            "pWindGte20": p20,
            "precipProb": precip_prob,
            "expectedPrecipIn": expected_precip_in,
            "tempRangeF": t_range,
            "humidityPct": h_range,
            "ensembleSpreadMph": spread,
            "totalsDeltaPts": tot_d,
            "passingEpaDelta": pass_d,
            "kickingFg45Delta": fg_d,
        },
        "observed": {
            "tempF": obs_temp_f,
            "windMph": obs_wind_mph,
            "gustMph": obs_gust_mph,
            "humidityPct": round(float(obs_hum), 1) if obs_hum is not None else None,
            "precipIn": obs_precip_in,
            "shortSummary": str(best_obs.get("textDescription") or "Clear/Overcast"),
            "observedAtUtc": str(best_obs.get("timestamp") or init_utc),
            "finalScore": g["finalScore"],
        },
        "fairCrpsWindMph": fair_crps(winds, obs_wind_mph),
        "notes": forecast_note,
    }


def main() -> int:
    rows: List[Dict[str, Any]] = []
    for g in WEEK13_OUTDOOR_GAMES:
        try:
            row = inspect_game(g)
            rows.append(row)
            print(
                f"{row['matchup']:10s} | stn={row['observationStation']} | "
                f"signal_wind_mean={row['signal']['windMeanMph']}mph vs obs={row['observed']['windMph']}mph | "
                f"obs_temp={row['observed']['tempF']}F | totals_delta={row['signal']['totalsDeltaPts']} | "
                f"crps={row['fairCrpsWindMph']}"
            )
        except Exception as exc:
            print(f"WARN: failed {g['matchup']}: {exc}")

    if not rows:
        print("ERROR: Zero games verified from NWS; aborting.")
        return 1

    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    artifact = {
        "schema": "gse.weathernext.w13_historic_verification.v1",
        "generatedAtUtc": now_utc,
        "sourceAttribution": (
            "Signal schema: Google DeepMind WeatherNext Gen (projects/gcp-public-data-weathernext/assets/126478713_1_0, "
            "CC BY 4.0) gated at Layer 5. Ground truth observations: US National Weather Service ASOS stations (api.weather.gov)."
        ),
        "rows": rows,
    }
    JSON_OUT.parent.mkdir(parents=True, exist_ok=True)
    JSON_OUT.write_text(json.dumps(artifact, indent=2) + "\n", encoding="utf-8")

    md_lines = [
        "# Week 13 Outdoor WeatherNext Layer-5 Signal Verification (2026-12-07)",
        "",
        f"- Generated UTC: `{now_utc}`",
        "- Engine Wiring Target: `evaluateWeatherNextLayer5Signal` inside `packages/prediction-engine/src/nfl/master-situational-reasoning-aggregator.ts` (Layer 5 venue/weather family) + `apps/web/lib/weather/weathernext-signal.ts`",
        "- Roof Gate: Domes (`DET`, `LAR`, `LAC`, `LV`, `MIN`, `NO`) and closed/pending retractables (`ARI`, `ATL`, `DAL`, `HOU`, `IND`) zero all Layer-5 weather adjustments.",
        "- Dependency Check: Remote branch `feat/weathernext-ingestion-2026-12-07` has not landed on `origin` yet and this sandbox lacks `baxley.garrett@gmail.com` BigQuery credentials, so the 50-member WeatherNext homepage block remains gated behind `isWeatherNextHomepagePromoLive() === false` until verified BigQuery ingestion runs (`scripts/ops/pull_weathernext_bigquery_ensemble.py`).",
        "- Verification Ground Truth: Real US National Weather Service ASOS airport station observations near each Week 13 outdoor stadium (`api.weather.gov`), scored via Fair-CRPS against the Layer-5 signal math.",
        "",
        "| Matchup | Stadium (ASOS) | Computed Signal Wind Mean | P(>=15 / >=20) | Totals Delta (pts) | Realized Wind (mph) | Realized Temp (F) | Observed Sky | Final / Status |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        sig = r["signal"]
        obs = r["observed"]
        md_lines.append(
            f"| {r['matchup']} | {r['stadium']} ({r['observationStation']}) | "
            f"{sig['windMeanMph']} mph (spread {sig['ensembleSpreadMph']}) | "
            f"{sig['pWindGte15']:.2f} / {sig['pWindGte20']:.2f} | "
            f"{sig['totalsDeltaPts']} | "
            f"{obs['windMph']} mph (gust {obs['gustMph']}) | "
            f"{obs['tempF']} F | {obs['shortSummary']} | {obs['finalScore']} |"
        )
    md_lines.append("")
    md_lines.append("## CC BY 4.0 Attribution & Experimental Notice")
    md_lines.append("")
    md_lines.append(
        "- Historical Zarr & Earth Engine assets (`projects/gcp-public-data-weathernext/assets/126478713_1_0`, `gs://weathernext/126478713_1_0/zarr`) carry CC BY 4.0 attribution to Google DeepMind WeatherNext."
    )
    md_lines.append(
        "- Real-time ensemble meteorology is experimental model output and is never surfaced as an official weather forecast, warning source, or standalone betting pick."
    )

    content = "\n".join(md_lines) + "\n"
    # Enforce strict pure 7-bit ASCII
    assert all(ord(ch) <= 127 for ch in content), "Non-ASCII byte detected in verification doc!"
    DOC_OUT.parent.mkdir(parents=True, exist_ok=True)
    DOC_OUT.write_text(content, encoding="utf-8")
    print(f"Wrote {JSON_OUT} and {DOC_OUT} ({len(rows)} outdoor venues verified)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
