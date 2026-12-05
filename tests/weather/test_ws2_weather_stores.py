"""WS2 unit tests: Dynamical.org Icechunk 2.0 and Google PARDIG-NRT open-access GCS stores."""

from __future__ import annotations

import math
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from intelligence.weather import (
    BACKTEST_MATERIALIZED_STORES,
    DYNAMICAL_RETRY_SETTINGS,
    DYNAMICAL_TIMEOUT_SETTINGS,
    LIVE_VIRTUAL_STORES,
    PARDIG_BACKTEST_PREFIX,
    PARDIG_BACKTEST_URI,
    PARDIG_BUCKET,
    PardigLeakageError,
    build_dynamical_s3_storage,
    mask_gefs_anomalies,
    normalize_lon_360,
    open_dynamical_zarr_group,
    open_pardig_nrt_dataset,
    pardig_live_nrt_uri,
    pardig_precip_to_mm_h,
    precip_rate_to_mm_h,
    wgs84_to_hrrr_lcc,
    wind_ms_to_mph,
)


def test_no_deprecated_dynamical_urls_in_weather_modules() -> None:
    """Ensure active weather modules contain zero retired data.dynamical.org URLs or stubs."""
    weather_dir = Path(__file__).resolve().parents[2] / "intelligence" / "weather"
    for py_file in weather_dir.glob("*.py"):
        src = py_file.read_text(encoding="utf-8")
        assert "http_storage(" not in src
        assert "blocked on access form" not in src.lower()


def test_dynamical_s3_storage_timeouts_retries_and_mode_separation() -> None:
    """Verify anonymous s3_storage config and materialized vs virtual store isolation."""
    calls: dict[str, object] = {}

    class _FakeRepo:
        @staticmethod
        def open(**kwargs: object) -> SimpleNamespace:
            calls["repo_open"] = kwargs
            return SimpleNamespace(readonly_session=lambda branch: SimpleNamespace(store="fake_zarr_store", branch=branch))

    fake_icechunk = SimpleNamespace(
        StorageTimeoutSettings=lambda **kw: ("timeout", kw),
        StorageRetriesSettings=lambda **kw: ("retry", kw),
        StorageSettings=lambda **kw: ("settings", kw),
        RepositoryConfig=lambda **kw: ("config", kw),
        s3_storage=lambda **kw: calls.setdefault("s3_storage", kw),
        Repository=_FakeRepo,
    )
    fake_xarray = SimpleNamespace(open_zarr=lambda store, consolidated=False: {"store": store, "consolidated": consolidated})

    _, _, spec = build_dynamical_s3_storage("noaa-hrrr-analysis", mode="backtest", icechunk_mod=fake_icechunk)
    assert spec.is_virtual is False
    s3_kw = calls["s3_storage"]
    assert isinstance(s3_kw, dict)
    assert s3_kw["anonymous"] is True
    assert s3_kw["network_stream_timeout_seconds"] == 90
    assert DYNAMICAL_TIMEOUT_SETTINGS == {
        "connect_timeout_ms": 120_000,
        "read_timeout_ms": 300_000,
        "operation_timeout_ms": 900_000,
        "operation_attempt_timeout_ms": 300_000,
    }
    assert DYNAMICAL_RETRY_SETTINGS == {
        "max_tries": 6,
        "initial_backoff_ms": 200,
        "max_backoff_ms": 60_000,
    }

    ds, live_spec = open_dynamical_zarr_group(
        "noaa-hrrr-forecast-18-hour-virtual",
        mode="live",
        icechunk_mod=fake_icechunk,
        xarray_mod=fake_xarray,
    )
    assert live_spec.is_virtual is True
    assert ds["consolidated"] is False

    # Reject deprecated URL & mode cross-contamination
    with pytest.raises(ValueError):
        build_dynamical_s3_storage("https://data.dynamical.org/noaa/hrrr.zarr", icechunk_mod=fake_icechunk)
    with pytest.raises(ValueError):
        build_dynamical_s3_storage("noaa-hrrr-forecast-18-hour-virtual", mode="backtest", icechunk_mod=fake_icechunk)
    with pytest.raises(ValueError):
        build_dynamical_s3_storage("noaa-gefs-forecast-35-day", mode="live", icechunk_mod=fake_icechunk)

    assert set(BACKTEST_MATERIALIZED_STORES) == {"noaa-hrrr-analysis", "noaa-gefs-forecast-35-day"}
    assert set(LIVE_VIRTUAL_STORES) == {
        "noaa-hrrr-forecast-18-hour-virtual",
        "noaa-gefs-forecast-10-day-0-25-degree-virtual",
    }


def test_hrrr_reprojection_unit_conversions_and_gefs_nan_masks() -> None:
    """Validate HRRR LCC tangent center, precip*3600, wind*2.236936, and GEFS NaN masks."""
    x0, y0 = wgs84_to_hrrr_lcc(38.5, -97.5)
    assert math.isclose(x0, 0.0, abs_tol=1e-6)
    assert math.isclose(y0, 0.0, abs_tol=1e-6)

    # Buffalo NY is east (+) and north (+) of central KS HRRR tangent origin
    x_buf, y_buf = wgs84_to_hrrr_lcc(42.7730293, -78.7921925)
    assert x_buf > 1_000_000.0
    assert y_buf > 400_000.0

    assert math.isclose(precip_rate_to_mm_h(0.001), 3.6, rel_tol=1e-9)
    assert math.isclose(wind_ms_to_mph(10.0), 22.36936, rel_tol=1e-6)

    masked = mask_gefs_anomalies(
        {
            "percent_frozen_precipitation_surface": np.array([-0.15, -0.05, 50.0]),
            "geopotential_height_cloud_ceiling": np.array([1200.0, 19000.0, 19000.5]),
        }
    )
    assert math.isnan(masked["percent_frozen_precipitation_surface"][0])
    assert masked["percent_frozen_precipitation_surface"][1] == pytest.approx(-0.05)
    assert masked["geopotential_height_cloud_ceiling"][1] == pytest.approx(19000.0)
    assert math.isnan(masked["geopotential_height_cloud_ceiling"][2])


def test_pardig_nrt_gcs_store_and_pre_kickoff_leakage_wall() -> None:
    """Verify PARDIG GCSStore/ObjectStore wiring, precip*1000, lon%360, and pre-kickoff guard."""
    assert PARDIG_BACKTEST_URI == "gs://pardig_1/NRT/zarr_rechunked_as_timeseries/2016_to_2025/predictions.zarr"
    assert pardig_live_nrt_uri("20261129T120000") == "gs://pardig_1/NRT/zarr/2026_to_present/20261129T120000/predictions.zarr"
    assert math.isclose(pardig_precip_to_mm_h(0.0025), 2.5, rel_tol=1e-9)
    assert math.isclose(normalize_lon_360(-94.484), 265.516, rel_tol=1e-9)

    kickoff = datetime(2025, 11, 23, 18, 0, tzinfo=UTC)
    # Pre-kickoff mode fails closed
    with pytest.raises(PardigLeakageError):
        open_pardig_nrt_dataset(
            pipeline_mode="pre_kickoff",
            kickoff_utc=kickoff,
            as_of_utc=kickoff + timedelta(hours=4),
        )
    # Within 2-hour lag window also fails closed
    with pytest.raises(PardigLeakageError):
        open_pardig_nrt_dataset(
            pipeline_mode="post_game_replay",
            kickoff_utc=kickoff,
            as_of_utc=kickoff + timedelta(minutes=30),
        )

    captured: dict[str, object] = {}
    fake_obstore = SimpleNamespace(GCSStore=lambda **kw: captured.setdefault("gcs", kw))
    fake_zarr_storage = SimpleNamespace(ObjectStore=lambda store: ("objstore", store))
    fake_xarray = SimpleNamespace(open_zarr=lambda zs, consolidated=True: {"zs": zs, "consolidated": consolidated})

    ds = open_pardig_nrt_dataset(
        pipeline_mode="backtest",
        kickoff_utc=kickoff,
        as_of_utc=kickoff + timedelta(hours=3),
        obstore_mod=fake_obstore,
        zarr_storage_mod=fake_zarr_storage,
        xarray_mod=fake_xarray,
    )
    assert captured["gcs"] == {
        "bucket": PARDIG_BUCKET,
        "prefix": PARDIG_BACKTEST_PREFIX,
        "skip_signature": True,
    }
    assert ds["consolidated"] is True
