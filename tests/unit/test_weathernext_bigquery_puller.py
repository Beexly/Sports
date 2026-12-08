"""Unit tests for WeatherNext Gen & WeatherNext 3 BigQuery puller."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.ops.pull_weathernext_bigquery_ensemble import (  # noqa: E402
    WEATHERNEXT3_EE_0P05_ASSET,
    WEATHERNEXT3_EE_0P1_ASSET,
    WEATHERNEXT3_FULL_ZARR,
    WEATHERNEXT3_STATS_ZARR,
    WEATHERNEXT_ACCESS_APPROVED_DATE,
    WEATHERNEXT_DUAL_ATTRIBUTION,
    build_bigquery_sql,
    build_weathernext3_stats_sql,
    resolve_schema_mode,
    summarize_members,
    summarize_weathernext3_stats_row,
)


def test_resolve_schema_mode_detects_weathernext3_and_ensemble() -> None:
    assert resolve_schema_mode("galaxysportsedge.weathernext.weathernext_3_0_0_0p1deg") == "weathernext3_stats"
    assert resolve_schema_mode("galaxysportsedge.weathernext.weathernext_3_0_0_0p05deg") == "weathernext3_stats"
    assert resolve_schema_mode("galaxysportsedge.weathernext.weathernext_gen") == "ensemble"
    assert resolve_schema_mode("galaxysportsedge.weathernext.custom", "weathernext3_stats") == "weathernext3_stats"


def test_sql_builders_preserve_partition_and_spatial_cluster_filters() -> None:
    sql_ens = build_bigquery_sql(
        "galaxysportsedge.weathernext.weathernext_gen",
        "2026-12-07T18:00:00Z",
        "2026-12-08T01:00:00Z",
    )
    assert "UNNEST(w.ensemble) AS e" in sql_ens
    assert "w.init_time = TIMESTAMP('2026-12-07T18:00:00Z')" in sql_ens

    sql_wn3 = build_weathernext3_stats_sql(
        "galaxysportsedge.weathernext.weathernext_3_0_0_0p1deg",
        "2026-12-07T18:00:00Z",
        "2026-12-08T01:00:00Z",
    )
    assert "ST_DWITHIN(w.geography, s.pt, 22000)" in sql_wn3
    assert "UNNEST(w.forecast) AS f" in sql_wn3
    assert "f.wind_speed_10m_p90" in sql_wn3
    assert "w.init_time = TIMESTAMP('2026-12-07T18:00:00Z')" in sql_wn3
    assert "f.time = TIMESTAMP('2026-12-08T01:00:00Z')" in sql_wn3


def test_summarizers_convert_units_and_preserve_quantile_invariants() -> None:
    member_summary = summarize_members(
        [
            {"wind_mph": 10.0, "temp_f": 42.0, "precip_in_6h": 0.0},
            {"wind_mph": 15.0, "temp_f": 45.0, "precip_in_6h": 0.02},
            {"wind_mph": 20.0, "temp_f": 48.0, "precip_in_6h": 0.05},
        ]
    )
    assert member_summary["memberCount"] == 3
    assert member_summary["windQuantilesMph"]["p10"] <= member_summary["windQuantilesMph"]["p90"]
    assert member_summary["ensembleSpreadMph"] >= 0.0

    # 8.0 m/s -> ~17.895 mph; 283.15 K -> 50.0 F; 0.002 m -> ~0.0787 in
    wn3_summary = summarize_weathernext3_stats_row(
        {
            "wind_speed_10m_mean": 8.0,
            "wind_speed_10m_p10": 5.5,
            "wind_speed_10m_p50": 8.0,
            "wind_speed_10m_p90": 10.5,
            "temperature_2m_p10": 280.15,
            "temperature_2m_p50": 283.15,
            "temperature_2m_p90": 285.15,
            "total_precipitation_1hr_mean": 0.002,
            "total_precipitation_1hr_p50": 0.001,
            "total_precipitation_1hr_p90": 0.004,
        }
    )
    assert wn3_summary["memberCount"] == 64
    assert 17.8 <= wn3_summary["windMeanMph"] <= 18.0
    assert wn3_summary["windQuantilesMph"]["p10"] <= wn3_summary["windQuantilesMph"]["p50"]
    assert wn3_summary["windQuantilesMph"]["p50"] <= wn3_summary["windQuantilesMph"]["p90"]
    assert abs(wn3_summary["tempRangeF"]["p50"] - 50.0) < 0.01
    assert 0.0 <= wn3_summary["pWindGte15"] <= 1.0
    assert 0.0 <= wn3_summary["pWindGte20"] <= 1.0
    assert wn3_summary["pWindGte15"] >= wn3_summary["pWindGte20"]
    assert wn3_summary["expectedPrecipIn"] > 0.05


def test_dry_run_reports_approved_access_fail_closed_without_fabricating_snapshot() -> None:
    proc = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "scripts" / "ops" / "pull_weathernext_bigquery_ensemble.py"),
            "--dry-run",
        ],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=True,
    )
    payload = json.loads(proc.stdout)
    assert payload["accessApproved"] is True
    assert payload["accessApprovedDate"] == WEATHERNEXT_ACCESS_APPROVED_DATE
    assert payload["verified"] is False
    assert payload["stadiumCount"] == 32
    assert WEATHERNEXT3_EE_0P1_ASSET in payload["earthEngineAssets"]
    assert WEATHERNEXT3_EE_0P05_ASSET in payload["earthEngineAssets"]
    assert WEATHERNEXT3_FULL_ZARR in payload["gcsBuckets"]
    assert WEATHERNEXT3_STATS_ZARR in payload["gcsBuckets"]
    assert "CC BY 4.0" in WEATHERNEXT_DUAL_ATTRIBUTION
    assert "GDM Real-Time Weather Forecasting Experimental Data Terms of Use" in WEATHERNEXT_DUAL_ATTRIBUTION
