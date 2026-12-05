"""Google WeatherNext PARDIG-NRT (CC BY 4.0) open-access GCS reader.

Targets public GCS bucket `gs://pardig_1/NRT/...` via `obstore.store.GCSStore` +
`zarr.storage.ObjectStore` + `xarray`. Never stubbed as access-gated.

Because PARDIG-NRT runs with a 2-8 hour real-time lag, this module enforces a hard
`PardigLeakageError` assertion preventing PARDIG-NRT from ever entering pre-kickoff
forecast pipelines.
"""

from __future__ import annotations

import math
import re
from datetime import UTC, datetime, timedelta
from typing import Any

PARDIG_BUCKET = "pardig_1"
PARDIG_BACKTEST_PREFIX = "NRT/zarr_rechunked_as_timeseries/2016_to_2025/predictions.zarr"
PARDIG_BACKTEST_URI = f"gs://{PARDIG_BUCKET}/{PARDIG_BACKTEST_PREFIX}"
_RUN_STAMP_RE = re.compile(r"^\d{8}T\d{6}$")


class PardigLeakageError(RuntimeError):
    """Raised if PARDIG-NRT is requested in a pre-kickoff forecast context."""


def pardig_live_nrt_prefix(run_stamp: str) -> str:
    """Build the 2026+ PARDIG NRT Zarr object prefix for a `YYYYMMDDTHHMMSS` timestamp."""
    if not _RUN_STAMP_RE.match(run_stamp):
        raise ValueError(f"Expected run_stamp YYYYMMDDTHHMMSS, got {run_stamp!r}")
    return f"NRT/zarr/2026_to_present/{run_stamp}/predictions.zarr"


def pardig_live_nrt_uri(run_stamp: str) -> str:
    """Build the full `gs://pardig_1/...` URI for a 2026+ NRT snapshot."""
    return f"gs://{PARDIG_BUCKET}/{pardig_live_nrt_prefix(run_stamp)}"


def pardig_precip_to_mm_h(precipitation: float) -> float:
    """Convert PARDIG precipitation (meters/hour) to millimeters/hour (`* 1000.0`)."""
    if not math.isfinite(precipitation):
        return math.nan
    return max(0.0, float(precipitation)) * 1000.0


def normalize_lon_360(lon: float) -> float:
    """Convert longitude in `[-180, 180]` to PARDIG `[0, 360)` grid convention (`lon % 360`)."""
    if not math.isfinite(lon):
        raise ValueError(f"normalize_lon_360 requires finite lon, got {lon}")
    return float(lon) % 360.0


def assert_pardig_post_game_only(
    *,
    pipeline_mode: str,
    kickoff_utc: datetime | None,
    as_of_utc: datetime | None,
) -> None:
    """Hard wall preventing 2-8 hr lagged PARDIG-NRT from entering pre-kickoff forecasts."""
    if pipeline_mode == "pre_kickoff":
        raise PardigLeakageError(
            "PARDIG-NRT (2-8 hr lag) is strictly prohibited in pre_kickoff forecast pipelines."
        )
    if pipeline_mode not in {"backtest", "post_game_replay"}:
        raise PardigLeakageError(f"Invalid PARDIG pipeline_mode={pipeline_mode!r}")
    if kickoff_utc is None or as_of_utc is None:
        raise PardigLeakageError("Both kickoff_utc and as_of_utc are required for PARDIG reads.")

    k_utc = kickoff_utc if kickoff_utc.tzinfo else kickoff_utc.replace(tzinfo=UTC)
    a_utc = as_of_utc if as_of_utc.tzinfo else as_of_utc.replace(tzinfo=UTC)
    if a_utc < k_utc + timedelta(hours=2):
        raise PardigLeakageError(
            f"PARDIG-NRT requires as_of_utc >= kickoff_utc + 2h (as_of={a_utc.isoformat()}, kickoff={k_utc.isoformat()})."
        )


def open_pardig_nrt_dataset(
    *,
    pipeline_mode: str,
    kickoff_utc: datetime,
    as_of_utc: datetime,
    run_stamp: str | None = None,
    obstore_mod: Any | None = None,
    zarr_storage_mod: Any | None = None,
    xarray_mod: Any | None = None,
) -> Any:
    """Open public Google WeatherNext PARDIG-NRT Zarr via GCSStore + ObjectStore + xarray."""
    assert_pardig_post_game_only(
        pipeline_mode=pipeline_mode,
        kickoff_utc=kickoff_utc,
        as_of_utc=as_of_utc,
    )
    prefix = PARDIG_BACKTEST_PREFIX if run_stamp is None else pardig_live_nrt_prefix(run_stamp)

    if obstore_mod is None:
        from obstore import store as obstore_mod  # type: ignore[no-redef]
    if zarr_storage_mod is None:
        from zarr import storage as zarr_storage_mod  # type: ignore[no-redef]
    if xarray_mod is None:
        import xarray as xarray_mod  # type: ignore[no-redef]

    gcs = obstore_mod.GCSStore(bucket=PARDIG_BUCKET, prefix=prefix, skip_signature=True)
    zstore = zarr_storage_mod.ObjectStore(gcs)
    return xarray_mod.open_zarr(zstore, consolidated=True)
