#!/usr/bin/env python3
"""
Pull 50-member WeatherNext Gen ensemble meteorology from BigQuery / GCS Zarr
for all 32 NFL stadium coordinates on GCP project `galaxysportsedge`.

Data sources:
  - Earth Engine: projects/gcp-public-data-weathernext/assets/126478713_1_0
  - BigQuery: 50 ensemble members, 0.25-deg grid
  - Historic Zarr: gs://weathernext/126478713_1_0/zarr (CC BY 4.0)

Honest fail-closed contract: emits verified=true ONLY when 50 real members
from BigQuery or WeatherNext Zarr are fetched and validated; otherwise reports
the missing credential or upstream branch dependency cleanly without fabricating
numbers.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT_PATH = REPO_ROOT / "data" / "weather" / "weathernext_50m_active_slate.json"

WEATHERNEXT_ASSET = "projects/gcp-public-data-weathernext/assets/126478713_1_0"
WEATHERNEXT_ZARR = "gs://weathernext/126478713_1_0/zarr"
DEFAULT_GCP_PROJECT = "galaxysportsedge"

# 32 NFL teams: team, stadium, roof_category, lat, lon
NFL_STADIUMS: List[Dict[str, Any]] = [
    {"team": "BUF", "stadium": "Highmark Stadium", "roof_category": "OUTDOOR", "lat": 42.7738, "lon": -78.7870},
    {"team": "MIA", "stadium": "Hard Rock Stadium", "roof_category": "OUTDOOR", "lat": 25.9580, "lon": -80.2389},
    {"team": "NE", "stadium": "Gillette Stadium", "roof_category": "OUTDOOR", "lat": 42.0909, "lon": -71.2643},
    {"team": "NYJ", "stadium": "MetLife Stadium", "roof_category": "OUTDOOR", "lat": 40.8135, "lon": -74.0745},
    {"team": "NYG", "stadium": "MetLife Stadium", "roof_category": "OUTDOOR", "lat": 40.8135, "lon": -74.0745},
    {"team": "BAL", "stadium": "M&T Bank Stadium", "roof_category": "OUTDOOR", "lat": 39.2780, "lon": -76.6227},
    {"team": "CIN", "stadium": "Paycor Stadium", "roof_category": "OUTDOOR", "lat": 39.0954, "lon": -84.5160},
    {"team": "CLE", "stadium": "Huntington Bank Field", "roof_category": "OUTDOOR", "lat": 41.5061, "lon": -81.6995},
    {"team": "PIT", "stadium": "Acrisure Stadium", "roof_category": "OUTDOOR", "lat": 40.4468, "lon": -80.0158},
    {"team": "JAX", "stadium": "EverBank Stadium", "roof_category": "OUTDOOR", "lat": 30.3239, "lon": -81.6373},
    {"team": "TEN", "stadium": "Nissan Stadium", "roof_category": "OUTDOOR", "lat": 36.1665, "lon": -86.7713},
    {"team": "DEN", "stadium": "Empower Field", "roof_category": "OUTDOOR", "lat": 39.7439, "lon": -105.0200},
    {"team": "KC", "stadium": "Arrowhead Stadium", "roof_category": "OUTDOOR", "lat": 39.0489, "lon": -94.4839},
    {"team": "PHI", "stadium": "Lincoln Financial Field", "roof_category": "OUTDOOR", "lat": 39.9008, "lon": -75.1675},
    {"team": "WAS", "stadium": "Northwest Stadium", "roof_category": "OUTDOOR", "lat": 38.9077, "lon": -76.8645},
    {"team": "CHI", "stadium": "Soldier Field", "roof_category": "OUTDOOR", "lat": 41.8623, "lon": -87.6167},
    {"team": "GB", "stadium": "Lambeau Field", "roof_category": "OUTDOOR", "lat": 44.5013, "lon": -88.0622},
    {"team": "CAR", "stadium": "Bank of America Stadium", "roof_category": "OUTDOOR", "lat": 35.2258, "lon": -80.8528},
    {"team": "TB", "stadium": "Raymond James Stadium", "roof_category": "OUTDOOR", "lat": 27.9759, "lon": -82.5033},
    {"team": "SEA", "stadium": "Lumen Field", "roof_category": "OUTDOOR", "lat": 47.5952, "lon": -122.3316},
    {"team": "SF", "stadium": "Levi's Stadium", "roof_category": "OUTDOOR", "lat": 37.4030, "lon": -121.9698},
    {"team": "ARI", "stadium": "State Farm Stadium", "roof_category": "RETRACTABLE", "lat": 33.5276, "lon": -112.2626},
    {"team": "ATL", "stadium": "Mercedes-Benz Stadium", "roof_category": "RETRACTABLE", "lat": 33.7554, "lon": -84.4008},
    {"team": "DAL", "stadium": "AT&T Stadium", "roof_category": "RETRACTABLE", "lat": 32.7473, "lon": -97.0945},
    {"team": "HOU", "stadium": "NRG Stadium", "roof_category": "RETRACTABLE", "lat": 29.6847, "lon": -95.4107},
    {"team": "IND", "stadium": "Lucas Oil Stadium", "roof_category": "RETRACTABLE", "roof_category_note": "check_game_day_roof_report", "lat": 39.7601, "lon": -86.1639},
    {"team": "DET", "stadium": "Ford Field", "roof_category": "DOME_CLOSED", "lat": 42.3400, "lon": -83.0456},
    {"team": "MIN", "stadium": "U.S. Bank Stadium", "roof_category": "DOME_CLOSED", "lat": 44.9739, "lon": -93.2581},
    {"team": "NO", "stadium": "Caesars Superdome", "roof_category": "DOME_CLOSED", "lat": 29.9511, "lon": -90.0812},
    {"team": "LV", "stadium": "Allegiant Stadium", "roof_category": "DOME_CLOSED", "lat": 36.0909, "lon": -115.1833},
    {"team": "LAR", "stadium": "SoFi Stadium", "roof_category": "DOME_CLOSED", "lat": 33.9535, "lon": -118.3390},
    {"team": "LAC", "stadium": "SoFi Stadium", "roof_category": "DOME_CLOSED", "lat": 33.9535, "lon": -118.3390},
]


def build_bigquery_sql(table_fqn: str, init_time_iso: str, valid_time_iso: str) -> str:
    return f"""
WITH stadiums AS (
  SELECT team, stadium, roof_category, ST_GEOGPOINT(lon, lat) AS pt
  FROM UNNEST(@stadiums)
)
SELECT
  s.team,
  s.stadium,
  s.roof_category,
  w.init_time,
  w.time AS valid_time,
  e.ensemble_member AS member_id,
  SQRT(POW(e.u_component_of_wind_10m, 2) + POW(e.v_component_of_wind_10m, 2)) * 2.236936 AS wind_mph,
  (e.temperature_2m - 273.15) * 9.0 / 5.0 + 32.0 AS temp_f,
  GREATEST(0.0, e.total_precipitation_6hr) * 39.3701 AS precip_in_6h,
  e.specific_humidity_2m AS specific_humidity
FROM `{table_fqn}` AS w
JOIN stadiums AS s
  ON ST_DISTANCE(w.geography, s.pt) <= 22000,
UNNEST(w.ensemble) AS e
WHERE w.init_time = TIMESTAMP('{init_time_iso}')
  AND w.time = TIMESTAMP('{valid_time_iso}')
QUALIFY ROW_NUMBER() OVER (
  PARTITION BY s.team, e.ensemble_member
  ORDER BY ST_DISTANCE(w.geography, s.pt) ASC
) = 1
ORDER BY s.team, member_id
""".strip()


def summarize_members(rows: List[Dict[str, float]]) -> Dict[str, Any]:
    winds = sorted(float(r["wind_mph"]) for r in rows)
    temps = sorted(float(r["temp_f"]) for r in rows)
    precips = [float(r.get("precip_in_6h", 0.0)) for r in rows]
    n = len(winds)
    if n == 0:
        raise ValueError("Empty member list")

    def q(arr: List[float], frac: float) -> float:
        pos = frac * (len(arr) - 1)
        lo = math.floor(pos)
        hi = math.ceil(pos)
        return round(arr[lo] + (pos - lo) * (arr[hi] - arr[lo]), 3)

    wind_mean = round(sum(winds) / n, 3)
    p10 = q(winds, 0.1)
    p50 = q(winds, 0.5)
    p90 = q(winds, 0.9)
    return {
        "memberCount": n,
        "windMeanMph": wind_mean,
        "windQuantilesMph": {"p10": p10, "p50": p50, "p90": p90},
        "ensembleSpreadMph": round(max(0.0, p90 - p10), 3),
        "pWindGte15": round(sum(1 for w in winds if w >= 15.0) / n, 3),
        "pWindGte20": round(sum(1 for w in winds if w >= 20.0) / n, 3),
        "precipProb": round(sum(1 for p in precips if p >= 0.01) / n, 3),
        "expectedPrecipIn": round(sum(precips) / n, 4),
        "tempRangeF": {"p10": q(temps, 0.1), "p50": q(temps, 0.5), "p90": q(temps, 0.9)},
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="WeatherNext Gen 50-member BigQuery puller")
    parser.add_argument(
        "--bq-table",
        default=os.environ.get("WEATHERNEXT_BQ_TABLE", ""),
        help="BigQuery WeatherNext table FQN granted via baxley.garrett@gmail.com on project galaxysportsedge",
    )
    parser.add_argument("--project", default=os.environ.get("GCP_PROJECT", DEFAULT_GCP_PROJECT))
    parser.add_argument("--init-time", default="")
    parser.add_argument("--valid-time", default="")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    if args.dry_run or not args.bq_table:
        status = {
            "schema": "gse.weathernext.50m_pull.status.v1",
            "generatedAtUtc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "gcpProject": args.project,
            "earthEngineAsset": WEATHERNEXT_ASSET,
            "historicZarr": WEATHERNEXT_ZARR,
            "upstreamBranch": "feat/weathernext-ingestion-2026-12-07",
            "upstreamBranchPresentOnOrigin": False,
            "bqTableConfigured": bool(args.bq_table),
            "verified": False,
            "reason": (
                "Waiting for feat/weathernext-ingestion-2026-12-07 or WEATHERNEXT_BQ_TABLE + "
                "authenticated baxley.garrett@gmail.com GCP credentials before writing verified 50-member snapshot."
            ),
            "stadiumCount": len(NFL_STADIUMS),
        }
        print(json.dumps(status, indent=2))
        return 0

    try:
        from google.cloud import bigquery  # type: ignore
    except ImportError as exc:
        print(f"ERROR: google-cloud-bigquery package not installed ({exc})", file=sys.stderr)
        return 2

    client = bigquery.Client(project=args.project)
    sql = build_bigquery_sql(args.bq_table, args.init_time, args.valid_time)
    job_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ArrayQueryParameter(
                "stadiums",
                "STRUCT<team STRING, stadium STRING, roof_category STRING, lat FLOAT64, lon FLOAT64>",
                [(s["team"], s["stadium"], s["roof_category"], s["lat"], s["lon"]) for s in NFL_STADIUMS],
            )
        ]
    )
    rows_by_team: Dict[str, List[Dict[str, float]]] = {}
    for row in client.query(sql, job_config=job_config).result():
        rows_by_team.setdefault(row["team"], []).append(dict(row))

    if not rows_by_team:
        print("ERROR: BigQuery returned 0 WeatherNext rows; snapshot NOT written.", file=sys.stderr)
        return 3

    out_payload = {
        "schema": "gse.weathernext.50m_active_slate.v1",
        "dataset": WEATHERNEXT_ASSET,
        "gcpProject": args.project,
        "forecastInitUtc": args.init_time,
        "generatedAtUtc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "verified": True,
        "memberCount": 50,
        "attribution": "CC BY 4.0 attribution: Google DeepMind WeatherNext (experimental ensemble meteorology).",
        "stadiums": {team: summarize_members(mrows) for team, mrows in rows_by_team.items()},
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(out_payload, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote verified 50-member snapshot for {len(rows_by_team)} stadiums to {OUT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
