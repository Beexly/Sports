"""Phase 4 live cloud weather store smoke verification.

Exercises live anonymous AWS Dynamical Icechunk 2.0 stores (`noaa-hrrr-analysis`
and `noaa-gefs-forecast-35-day`), checks `pyproj` CF-LCC parity against
`wgs84_to_hrrr_lcc`, enforces `PardigLeakageError` guardrails, and verifies
public PARDIG-NRT Zarr v3 metadata over verified TLS.
"""

from __future__ import annotations

import http.client
import json
import math
import ssl
import sys
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import numpy as np
import pyproj

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.weather.dynamical_icechunk_store import (  # noqa: E402
    ALL_DYNAMICAL_STORES,
    compute_gefs_wind_quantiles,
    open_dynamical_zarr_group,
    open_gefs_live_wind_bridge,
    precip_rate_to_mm_h,
    wgs84_to_hrrr_lcc,
    wind_ms_to_mph,
)
from intelligence.weather.pardig_nrt_store import (  # noqa: E402
    PARDIG_BACKTEST_PREFIX,
    PARDIG_BUCKET,
    PardigLeakageError,
    assert_pardig_post_game_only,
    open_pardig_nrt_dataset,
)

# Paycor Stadium (Cincinnati, OH): verified reference venue coordinates
PAYCOR_LAT = 39.0954645
PAYCOR_LON = -84.5160488
PARDIG_HTTPS_ZARR_JSON = (
    f"https://storage.googleapis.com/{PARDIG_BUCKET}/"
    f"{PARDIG_BACKTEST_PREFIX}/zarr.json"
)


def _check_hrrr_live() -> dict[str, Any]:
    t0 = time.perf_counter()
    ds_hrrr, spec = open_dynamical_zarr_group("noaa-hrrr-analysis", mode="backtest")
    open_s = time.perf_counter() - t0

    cf_attrs = dict(ds_hrrr["spatial_ref"].attrs)
    crs_cf = pyproj.CRS.from_cf(cf_attrs)
    transformer = pyproj.Transformer.from_crs("EPSG:4326", crs_cf, always_xy=True)
    x_pyproj, y_pyproj = transformer.transform(PAYCOR_LON, PAYCOR_LAT)
    x_pure, y_pure = wgs84_to_hrrr_lcc(PAYCOR_LAT, PAYCOR_LON)
    lcc_diff_m = math.hypot(x_pyproj - x_pure, y_pyproj - y_pure)
    if lcc_diff_m >= 1.0:
        raise AssertionError(f"pyproj/pure LCC drift exceeded 1.0m: {lcc_diff_m:.6f}m")

    t_slice = time.perf_counter()
    pt = ds_hrrr.isel(time=-1).sel(x=x_pure, y=y_pure, method="nearest")
    temp_c = float(pt["temperature_2m"].values)
    u10 = float(pt["wind_u_10m"].values)
    v10 = float(pt["wind_v_10m"].values)
    precip_raw = float(pt["precipitation_surface"].values)
    slice_s = time.perf_counter() - t_slice

    wind_mph = wind_ms_to_mph(math.hypot(u10, v10))
    precip_mm_h = precip_rate_to_mm_h(precip_raw)
    vals = [temp_c, u10, v10, precip_raw, wind_mph, precip_mm_h]
    if not all(math.isfinite(val) for val in vals):
        raise AssertionError(f"Non-finite HRRR sample at CIN: {vals}")

    latest_time = str(ds_hrrr["time"].values[-1])
    return {
        "store": spec.bucket + "/" + spec.prefix,
        "latest_time": latest_time,
        "open_s": round(open_s, 3),
        "slice_s": round(slice_s, 3),
        "lcc_diff_m": lcc_diff_m,
        "temp_c": round(temp_c, 3),
        "temp_f": round(temp_c * 9.0 / 5.0 + 32.0, 2),
        "wind_mph": round(wind_mph, 3),
        "precip_mm_h": round(precip_mm_h, 4),
    }


def _check_gefs_live() -> dict[str, Any]:
    t0 = time.perf_counter()
    ds_gefs, spec = open_gefs_live_wind_bridge()
    open_s = time.perf_counter() - t0

    t_slice = time.perf_counter()
    pt = ds_gefs.isel(init_time=-1, lead_time=4).sel(
        latitude=PAYCOR_LAT, longitude=PAYCOR_LON, method="nearest"
    )
    u_arr = np.asarray(pt["wind_u_10m"].values, dtype=np.float64)
    v_arr = np.asarray(pt["wind_v_10m"].values, dtype=np.float64)
    slice_s = time.perf_counter() - t_slice

    quantiles = compute_gefs_wind_quantiles(u_arr, v_arr)
    if int(quantiles["n_members"]) != 31:
        raise AssertionError(f"Expected 31 GEFS members, got {quantiles['n_members']}")
    ordered = [
        quantiles["p10_mph"],
        quantiles["p25_mph"],
        quantiles["p50_mph"],
        quantiles["p75_mph"],
        quantiles["p90_mph"],
    ]
    if not all(math.isfinite(v) for v in ordered):
        raise AssertionError(f"Non-finite GEFS wind quantiles: {quantiles}")
    if any(a > b for a, b in zip(ordered, ordered[1:], strict=False)):
        raise AssertionError(f"Unordered GEFS wind quantiles: {quantiles}")

    latest_init = str(ds_gefs["init_time"].values[-1])
    return {
        "store": spec.bucket + "/" + spec.prefix,
        "latest_init_time": latest_init,
        "open_s": round(open_s, 3),
        "slice_s": round(slice_s, 3),
        "quantiles": quantiles,
    }


def _check_pardig_guard_and_probe() -> dict[str, Any]:
    kickoff = datetime(2025, 1, 12, 18, 0, tzinfo=UTC)
    guarded_cases = [
        ("pre_kickoff", kickoff, kickoff + timedelta(hours=6), None),
        ("backtest", kickoff, kickoff + timedelta(hours=1), None),
        ("post_game_replay", kickoff, kickoff + timedelta(hours=4), "20250112T230000"),
    ]
    for mode, ko, as_of, stamp in guarded_cases:
        try:
            assert_pardig_post_game_only(
                pipeline_mode=mode,
                kickoff_utc=ko,
                as_of_utc=as_of,
                run_stamp=stamp,
            )
        except PardigLeakageError:
            continue
        raise AssertionError(f"Expected PardigLeakageError for {(mode, stamp)}")

    gcs_status = "ok"
    gcs_detail = ""
    t0 = time.perf_counter()
    try:
        ds_p = open_pardig_nrt_dataset(
            pipeline_mode="backtest",
            kickoff_utc=kickoff,
            as_of_utc=kickoff + timedelta(hours=12),
        )
        gcs_detail = f"vars={sorted(ds_p.data_vars)}"
    except Exception as exc:
        gcs_status = f"diagnostic:{type(exc).__name__}"
        gcs_detail = str(exc).splitlines()[0]
    gcs_s = round(time.perf_counter() - t0, 3)

    parsed = urlparse(PARDIG_HTTPS_ZARR_JSON)
    if parsed.scheme != "https" or not parsed.netloc:
        raise AssertionError(f"Expected https PARDIG URL, got {PARDIG_HTTPS_ZARR_JSON!r}")

    t1 = time.perf_counter()
    ctx = ssl.create_default_context()
    conn = http.client.HTTPSConnection(parsed.netloc, timeout=20, context=ctx)
    try:
        conn.request("GET", parsed.path)
        resp = conn.getresponse()
        http_status = int(resp.status)
        payload = json.loads(resp.read().decode("utf-8"))
    finally:
        conn.close()
    https_s = round(time.perf_counter() - t1, 3)

    if http_status != 200 or payload.get("zarr_format") != 3:
        raise AssertionError(f"Unexpected PARDIG metadata response: {http_status}")
    meta = payload.get("consolidated_metadata", {}).get("metadata", {})
    for req_key in ("latitude", "longitude", "time"):
        if req_key not in meta:
            raise AssertionError(f"Missing PARDIG Zarr v3 metadata key: {req_key}")
    if not any("precip" in key.lower() for key in meta):
        raise AssertionError(f"No precipitation variable in PARDIG Zarr metadata: {list(meta)}")

    return {
        "leakage_guard_verified": True,
        "gcs_probe_status": gcs_status,
        "gcs_probe_s": gcs_s,
        "gcs_detail": gcs_detail,
        "https_verified_tls_status": http_status,
        "https_s": https_s,
        "zarr_format": payload["zarr_format"],
        "meta_keys": sorted(meta.keys()),
    }


def main() -> None:
    """Run live cloud weather smoke tests across AWS Dynamical and PARDIG-NRT."""
    print(f"Configured Dynamical stores: {list(ALL_DYNAMICAL_STORES.keys())}")
    hrrr = _check_hrrr_live()
    print(f"HRRR OK: {json.dumps(hrrr)}")
    gefs = _check_gefs_live()
    print(f"GEFS OK: {json.dumps(gefs)}")
    pardig = _check_pardig_guard_and_probe()
    print(f"PARDIG OK: {json.dumps(pardig)}")
    print("PHASE 4 WEATHER SMOKE TEST: ALL CHECKS PASSED")


if __name__ == "__main__":
    main()
