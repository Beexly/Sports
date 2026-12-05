"""Dynamical.org Icechunk 2.0 weather store client (AWS Open Data S3 anonymous).

Replaces retired data.dynamical.org direct Zarr HTTP endpoints (Sep 30, 2026).
Enforces Icechunk `s3_storage` with extended StorageTimeoutSettings (120s connect /
300s read / 900s operation) and StorageRetriesSettings (6 retries), materialized vs
virtual store isolation, live GEFS 35-day p10-p90 wind-band bridging, HRRR Lambert
Conformal Conic reprojection, physical unit conversions, and GEFS NaN anomaly masks.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np

DYNAMICAL_S3_BUCKET = "dynamical-noaa-hrrr"
DYNAMICAL_GEFS_S3_BUCKET = "dynamical-noaa-gefs"
DYNAMICAL_AWS_REGION = "us-west-2"
DEPRECATED_DYNAMICAL_HOST = "data.dynamical.org"
GEFS_LIVE_BRIDGE_STORE_KEY = "noaa-gefs-forecast-35-day"

DYNAMICAL_TIMEOUT_SETTINGS: dict[str, int] = {
    "connect_timeout_ms": 120_000,
    "read_timeout_ms": 300_000,
    "operation_timeout_ms": 900_000,
    "operation_attempt_timeout_ms": 300_000,
}

DYNAMICAL_RETRY_SETTINGS: dict[str, int] = {
    "max_tries": 6,
    "initial_backoff_ms": 200,
    "max_backoff_ms": 60_000,
}


@dataclass(frozen=True)
class DynamicalStoreSpec:
    """Metadata describing an Icechunk 2.0 store on AWS Open Data."""

    store_key: str
    bucket: str
    prefix: str
    region: str
    is_virtual: bool
    model_family: str
    live_bridge_allowed: bool = False


BACKTEST_MATERIALIZED_STORES: dict[str, DynamicalStoreSpec] = {
    "noaa-hrrr-analysis": DynamicalStoreSpec(
        store_key="noaa-hrrr-analysis",
        bucket="dynamical-noaa-hrrr",
        prefix="noaa-hrrr-analysis/v0.2.0.icechunk",
        region=DYNAMICAL_AWS_REGION,
        is_virtual=False,
        model_family="hrrr",
        live_bridge_allowed=False,
    ),
    GEFS_LIVE_BRIDGE_STORE_KEY: DynamicalStoreSpec(
        store_key=GEFS_LIVE_BRIDGE_STORE_KEY,
        bucket="dynamical-noaa-gefs",
        prefix="noaa-gefs-forecast-35-day/v0.2.0.icechunk",
        region=DYNAMICAL_AWS_REGION,
        is_virtual=False,
        model_family="gefs",
        live_bridge_allowed=True,
    ),
}

LIVE_VIRTUAL_STORES: dict[str, DynamicalStoreSpec] = {
    "noaa-hrrr-forecast-18-hour-virtual": DynamicalStoreSpec(
        store_key="noaa-hrrr-forecast-18-hour-virtual",
        bucket="dynamical-noaa-hrrr",
        prefix="noaa-hrrr-forecast-18-hour-virtual/v0.1.0.icechunk",
        region=DYNAMICAL_AWS_REGION,
        is_virtual=True,
        model_family="hrrr",
        live_bridge_allowed=False,
    ),
    "noaa-gefs-forecast-10-day-0-25-degree-virtual": DynamicalStoreSpec(
        store_key="noaa-gefs-forecast-10-day-0-25-degree-virtual",
        bucket="dynamical-noaa-gefs",
        prefix="noaa-gefs-forecast-10-day-0-25-degree-virtual/v0.2.0.icechunk",
        region=DYNAMICAL_AWS_REGION,
        is_virtual=True,
        model_family="gefs",
        live_bridge_allowed=False,
    ),
}

LIVE_BRIDGE_STORES: dict[str, DynamicalStoreSpec] = {
    GEFS_LIVE_BRIDGE_STORE_KEY: BACKTEST_MATERIALIZED_STORES[GEFS_LIVE_BRIDGE_STORE_KEY],
}

ALL_DYNAMICAL_STORES: dict[str, DynamicalStoreSpec] = {
    **BACKTEST_MATERIALIZED_STORES,
    **LIVE_VIRTUAL_STORES,
}


def resolve_store_spec(store_key: str, *, mode: str | None = None) -> DynamicalStoreSpec:
    """Resolve a Dynamical store spec and enforce backtest vs live/GEFS-bridge routing."""
    if DEPRECATED_DYNAMICAL_HOST in store_key.lower() or store_key.startswith("http"):
        raise ValueError(
            f"Deprecated data.dynamical.org HTTP Zarr URL rejected: {store_key}. "
            "Use Icechunk 2.0 s3_storage store keys."
        )
    if store_key not in ALL_DYNAMICAL_STORES:
        raise ValueError(f"Unknown Dynamical Icechunk store key: {store_key!r}")
    spec = ALL_DYNAMICAL_STORES[store_key]
    if mode == "backtest" and spec.is_virtual:
        raise ValueError(
            f"Store {store_key!r} is a live virtual feed and cannot run materialized backtests."
        )
    if mode == "live" and not spec.is_virtual and not spec.live_bridge_allowed:
        raise ValueError(
            f"Store {store_key!r} is an archive without live-bridge clearance; "
            "use LIVE_VIRTUAL_STORES or GEFS 35-day live bridge."
        )
    if mode == "live_bridge" and not spec.live_bridge_allowed:
        raise ValueError(
            f"Store {store_key!r} is not sanctioned as a live bridge "
            f"(expected {GEFS_LIVE_BRIDGE_STORE_KEY!r})."
        )
    return spec


def build_dynamical_s3_storage(
    store_key: str,
    *,
    mode: str | None = None,
    icechunk_mod: Any | None = None,
) -> tuple[Any, Any, DynamicalStoreSpec]:
    """Construct anonymous Icechunk S3 storage and config with extended 120s/300s/900s timeouts."""
    spec = resolve_store_spec(store_key, mode=mode)
    if icechunk_mod is None:
        try:
            import icechunk as icechunk_mod  # type: ignore[no-redef]
        except ImportError as exc:  # pragma: no cover - optional runtime dependency
            raise ImportError(
                "icechunk>=2.0 is required to connect to AWS Open Data Dynamical stores."
            ) from exc

    timeout_settings = icechunk_mod.StorageTimeoutSettings(**DYNAMICAL_TIMEOUT_SETTINGS)
    retry_settings = icechunk_mod.StorageRetriesSettings(**DYNAMICAL_RETRY_SETTINGS)
    storage_settings = icechunk_mod.StorageSettings(
        timeouts=timeout_settings,
        retries=retry_settings,
    )
    storage = icechunk_mod.s3_storage(
        bucket=spec.bucket,
        prefix=spec.prefix,
        region=spec.region,
        anonymous=True,
        network_stream_timeout_seconds=90,
    )
    config = icechunk_mod.RepositoryConfig(storage=storage_settings)
    return storage, config, spec


def open_dynamical_zarr_group(
    store_key: str,
    *,
    mode: str = "backtest",
    icechunk_mod: Any | None = None,
    xarray_mod: Any | None = None,
) -> tuple[Any, DynamicalStoreSpec]:
    """Open an Icechunk 2.0 readonly session and return `(dataset, store_spec)`."""
    if icechunk_mod is None:
        import icechunk as icechunk_mod  # type: ignore[no-redef]
    if xarray_mod is None:
        import xarray as xarray_mod  # type: ignore[no-redef]

    storage, config, spec = build_dynamical_s3_storage(
        store_key, mode=mode, icechunk_mod=icechunk_mod
    )
    repo = icechunk_mod.Repository.open(storage=storage, config=config)
    session = repo.readonly_session("main")
    ds = xarray_mod.open_zarr(session.store, consolidated=False)
    return ds, spec


def open_gefs_live_wind_bridge(
    *,
    icechunk_mod: Any | None = None,
    xarray_mod: Any | None = None,
) -> tuple[Any, DynamicalStoreSpec]:
    """Open the GEFS 35-day live ensemble bridge (`noaa-gefs-forecast-35-day`)."""
    return open_dynamical_zarr_group(
        GEFS_LIVE_BRIDGE_STORE_KEY,
        mode="live_bridge",
        icechunk_mod=icechunk_mod,
        xarray_mod=xarray_mod,
    )


def compute_gefs_wind_quantiles(
    u10_ms: Any,
    v10_ms: Any,
) -> dict[str, float]:
    """Compute real p10-p90 ensemble wind bands (mph) and mean direction across GEFS members."""
    u = np.asarray(u10_ms, dtype=np.float64).ravel()
    v = np.asarray(v10_ms, dtype=np.float64).ravel()
    if u.size == 0 or u.shape != v.shape:
        raise ValueError("u10_ms and v10_ms must be non-empty arrays of identical length")
    valid = np.isfinite(u) & np.isfinite(v)
    if not np.any(valid):
        raise ValueError("u10_ms and v10_ms contain zero finite ensemble members")
    u_v = u[valid]
    v_v = v[valid]
    speeds_mph = np.hypot(u_v, v_v) * 2.236936
    p10, p25, p50, p75, p90 = np.percentile(speeds_mph, [10.0, 25.0, 50.0, 75.0, 90.0])
    # Meteorological wind-from bearing (degrees clockwise from North): atan2(-u, -v)
    mean_u = float(np.mean(u_v))
    mean_v = float(np.mean(v_v))
    wind_from_deg = (math.degrees(math.atan2(-mean_u, -mean_v)) + 360.0) % 360.0
    return {
        "n_members": float(speeds_mph.size),
        "p10_mph": round(float(p10), 3),
        "p25_mph": round(float(p25), 3),
        "p50_mph": round(float(p50), 3),
        "p75_mph": round(float(p75), 3),
        "p90_mph": round(float(p90), 3),
        "spread_p90_p10_mph": round(float(p90 - p10), 3),
        "wind_from_deg_mean": round(float(wind_from_deg), 2),
    }


# NOAA HRRR spherical Lambert Conformal Conic projection parameters (meters)
_HRRR_SPHERE_R = 6_371_229.0
_HRRR_LAT1_RAD = math.radians(38.5)
_HRRR_LAT0_RAD = math.radians(38.5)
_HRRR_LON0_DEG = -97.5


def wgs84_to_hrrr_lcc(
    lat: float,
    lon: float,
    *,
    pyproj_mod: Any | None = None,
) -> tuple[float, float]:
    """Reproject WGS84 (lat, lon) coordinates to NOAA HRRR Lambert Conformal Conic (x, y) meters."""
    if not (math.isfinite(lat) and math.isfinite(lon)):
        raise ValueError(f"wgs84_to_hrrr_lcc requires finite coordinates, got ({lat}, {lon})")
    if pyproj_mod is not None:
        proj = pyproj_mod.Proj(
            proj="lcc",
            lat_1=38.5,
            lat_2=38.5,
            lat_0=38.5,
            lon_0=-97.5,
            R=_HRRR_SPHERE_R,
            units="m",
        )
        x_m, y_m = proj(lon, lat)
        return float(x_m), float(y_m)

    # Exact tangent-cone Lambert Conformal Conic on HRRR sphere (lat_1 == lat_2 == lat_0 = 38.5)
    n = math.sin(_HRRR_LAT1_RAD)
    tan_lat1_term = math.tan(math.pi / 4.0 + _HRRR_LAT1_RAD / 2.0)
    cap_f = (math.cos(_HRRR_LAT1_RAD) * (tan_lat1_term**n)) / n
    rho_0 = _HRRR_SPHERE_R * cap_f / (math.tan(math.pi / 4.0 + _HRRR_LAT0_RAD / 2.0) ** n)
    lat_rad = math.radians(lat)
    rho = _HRRR_SPHERE_R * cap_f / (math.tan(math.pi / 4.0 + lat_rad / 2.0) ** n)
    theta = n * math.radians(lon - _HRRR_LON0_DEG)
    x_m = rho * math.sin(theta)
    y_m = rho_0 - rho * math.cos(theta)
    return float(x_m), float(y_m)


def precip_rate_to_mm_h(precipitation_surface: float) -> float:
    """Convert Dynamical HRRR/GEFS surface precipitation flux (kg m^-2 s^-1) to mm/h."""
    if not math.isfinite(precipitation_surface):
        return math.nan
    return max(0.0, float(precipitation_surface)) * 3600.0


def wind_ms_to_mph(wind_m_s: float) -> float:
    """Convert wind speed from meters/second to miles/hour."""
    if not math.isfinite(wind_m_s):
        return math.nan
    return float(wind_m_s) * 2.236936


def _mask_array_or_scalar(val: Any, predicate: Any) -> Any:
    if isinstance(val, np.ndarray):
        arr = val.astype(float, copy=True)
        arr[predicate(arr)] = np.nan
        return arr
    fval = float(val)
    return math.nan if (not math.isfinite(fval) or bool(predicate(fval))) else fval


def mask_gefs_anomalies(record: dict[str, Any]) -> dict[str, Any]:
    """Mask invalid GEFS sentinel values as NaN without mutating the input dict."""
    out = dict(record)
    if "percent_frozen_precipitation_surface" in out:
        out["percent_frozen_precipitation_surface"] = _mask_array_or_scalar(
            out["percent_frozen_precipitation_surface"], lambda v: v < -0.1
        )
    if "geopotential_height_cloud_ceiling" in out:
        out["geopotential_height_cloud_ceiling"] = _mask_array_or_scalar(
            out["geopotential_height_cloud_ceiling"], lambda v: v > 19_000.0
        )
    return out
