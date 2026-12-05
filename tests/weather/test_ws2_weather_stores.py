"""WS2 unit tests: Dynamical.org Icechunk 2.0, GEFS live p10-p90 bridge & PARDIG-NRT guard."""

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
    GEFS_LIVE_BRIDGE_STORE_KEY,
    LIVE_BRIDGE_STORES,
    LIVE_VIRTUAL_STORES,
    PARDIG_BACKTEST_PREFIX,
    PARDIG_BACKTEST_URI,
    PARDIG_BUCKET,
    PARDIG_LR_ARCHIVE_URI,
    PardigLeakageError,
    build_dynamical_s3_storage,
    compute_gefs_wind_quantiles,
    mask_gefs_anomalies,
    normalize_lon_360,
    open_dynamical_zarr_group,
    open_gefs_live_wind_bridge,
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


def test_dynamical_s3_storage_timeouts_gefs_live_bridge_and_mode_separation() -> None:
    """Verify 120s/300s/900s timeouts, 6 retries, GEFS 35-day live bridge, and HRRR archive lock."""
    calls: dict[str, object] = {}

    class _FakeRepo:
        @staticmethod
        def open(**kwargs: object) -> SimpleNamespace:
            calls["repo_open"] = kwargs
            return SimpleNamespace(
                readonly_session=lambda br: SimpleNamespace(store="fake_zarr_store", branch=br)
            )

    fake_icechunk = SimpleNamespace(
        StorageTimeoutSettings=lambda **kw: ("timeout", kw),
        StorageRetriesSettings=lambda **kw: ("retry", kw),
        StorageSettings=lambda **kw: ("settings", kw),
        RepositoryConfig=lambda **kw: ("config", kw),
        s3_storage=lambda **kw: calls.setdefault("s3_storage", kw),
        Repository=_FakeRepo,
    )
    fake_xarray = SimpleNamespace(
        open_zarr=lambda store, consolidated=False: {"store": store, "consolidated": consolidated}
    )

    _, _, spec = build_dynamical_s3_storage(
        "noaa-hrrr-analysis", mode="backtest", icechunk_mod=fake_icechunk
    )
    assert spec.is_virtual is False
    assert spec.prefix == "noaa-hrrr-analysis/v0.2.0.icechunk"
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

    # GEFS 35-day bridge is sanctioned for live p10-p90 wind bands until WeatherNext clears
    ds_gefs, gefs_spec = open_gefs_live_wind_bridge(
        icechunk_mod=fake_icechunk, xarray_mod=fake_xarray
    )
    assert gefs_spec.store_key == GEFS_LIVE_BRIDGE_STORE_KEY
    assert gefs_spec.live_bridge_allowed is True
    assert ds_gefs["consolidated"] is False
    _, _, gefs_live = build_dynamical_s3_storage(
        GEFS_LIVE_BRIDGE_STORE_KEY, mode="live", icechunk_mod=fake_icechunk
    )
    assert gefs_live.store_key == GEFS_LIVE_BRIDGE_STORE_KEY

    # Reject deprecated URL, virtual backtests, and raw HRRR archive in live mode
    with pytest.raises(ValueError):
        build_dynamical_s3_storage(
            "https://data.dynamical.org/noaa/hrrr.zarr", icechunk_mod=fake_icechunk
        )
    with pytest.raises(ValueError):
        build_dynamical_s3_storage(
            "noaa-hrrr-forecast-18-hour-virtual", mode="backtest", icechunk_mod=fake_icechunk
        )
    with pytest.raises(ValueError):
        build_dynamical_s3_storage("noaa-hrrr-analysis", mode="live", icechunk_mod=fake_icechunk)
    with pytest.raises(ValueError):
        build_dynamical_s3_storage(
            "noaa-hrrr-analysis", mode="live_bridge", icechunk_mod=fake_icechunk
        )

    assert set(BACKTEST_MATERIALIZED_STORES) == {"noaa-hrrr-analysis", GEFS_LIVE_BRIDGE_STORE_KEY}
    assert set(LIVE_BRIDGE_STORES) == {GEFS_LIVE_BRIDGE_STORE_KEY}
    assert set(LIVE_VIRTUAL_STORES) == {
        "noaa-hrrr-forecast-18-hour-virtual",
        "noaa-gefs-forecast-10-day-0-25-degree-virtual",
    }


def test_hrrr_reprojection_gefs_p10_p90_wind_bands_and_nan_masks() -> None:
    """Validate HRRR LCC tangent center, precip*3600, wind*2.236936, GEFS p10-p90, and NaN masks."""
    x0, y0 = wgs84_to_hrrr_lcc(38.5, -97.5)
    assert math.isclose(x0, 0.0, abs_tol=1e-6)
    assert math.isclose(y0, 0.0, abs_tol=1e-6)

    x_buf, y_buf = wgs84_to_hrrr_lcc(42.7730293, -78.7921925)
    assert x_buf > 1_000_000.0
    assert y_buf > 400_000.0

    assert math.isclose(precip_rate_to_mm_h(0.001), 3.6, rel_tol=1e-9)
    assert math.isclose(wind_ms_to_mph(10.0), 22.36936, rel_tol=1e-6)

    # 31-member GEFS wind ensemble -> strictly monotone p10..p90 bands in mph
    rng = np.random.default_rng(20261205)
    u_members = rng.normal(loc=3.0, scale=1.4, size=31)
    v_members = rng.normal(loc=3.5, scale=1.4, size=31)
    q = compute_gefs_wind_quantiles(u_members, v_members)
    assert q["n_members"] == 31.0
    assert 0.0 <= q["p10_mph"] <= q["p25_mph"] <= q["p50_mph"] <= q["p75_mph"] <= q["p90_mph"]
    assert q["spread_p90_p10_mph"] > 0.0
    assert 0.0 <= q["wind_from_deg_mean"] < 360.0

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


def test_pardig_nrt_gcs_store_and_future_cutoff_leakage_wall() -> None:
    """Verify PARDIG GCSStore wiring, LR archive, and future run_stamp cutoff rejection."""
    assert PARDIG_BACKTEST_URI == "gs://pardig_1/NRT/zarr_rechunked_as_timeseries/2016_to_2025/predictions.zarr"
    assert PARDIG_LR_ARCHIVE_URI == "gs://pardig_1/LR/"
    assert pardig_live_nrt_uri("20261129T120000") == "gs://pardig_1/NRT/zarr/2026_to_present/20261129T120000/predictions.zarr"
    assert math.isclose(pardig_precip_to_mm_h(0.0025), 2.5, rel_tol=1e-9)
    assert math.isclose(normalize_lon_360(-94.484), 265.516, rel_tol=1e-9)

    kickoff = datetime(2026, 11, 29, 18, 0, tzinfo=UTC)
    with pytest.raises(PardigLeakageError):
        open_pardig_nrt_dataset(
            pipeline_mode="pre_kickoff",
            kickoff_utc=kickoff,
            as_of_utc=kickoff + timedelta(hours=4),
        )
    with pytest.raises(PardigLeakageError):
        open_pardig_nrt_dataset(
            pipeline_mode="post_game_replay",
            kickoff_utc=kickoff,
            as_of_utc=kickoff + timedelta(minutes=30),
        )
    # Reject future run_stamp > as_of_utc (Sourcery #1)
    with pytest.raises(PardigLeakageError, match="exceeds as_of_utc"):
        open_pardig_nrt_dataset(
            pipeline_mode="post_game_replay",
            kickoff_utc=kickoff,
            as_of_utc=kickoff + timedelta(hours=3),
            run_stamp="20261129T230000",
        )

    captured: dict[str, object] = {}

    class _FakeDataset:
        def __init__(self, zs: object, consolidated: bool) -> None:
            self.zs = zs
            self.consolidated = consolidated
            self.coords = {"time": [1, 2, 3]}
            self.selected_slice = None

        def sel(self, **kwargs: object) -> _FakeDataset:
            self.selected_slice = kwargs.get("time")
            return self

    fake_obstore = SimpleNamespace(GCSStore=lambda **kw: captured.setdefault("gcs", kw))
    fake_zarr_storage = SimpleNamespace(ObjectStore=lambda store: ("objstore", store))
    fake_xarray = SimpleNamespace(
        open_zarr=lambda zs, consolidated=True: _FakeDataset(zs, consolidated)
    )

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
    assert ds.consolidated is True
    assert ds.selected_slice == slice(None, datetime(2026, 11, 29, 21, 0))
