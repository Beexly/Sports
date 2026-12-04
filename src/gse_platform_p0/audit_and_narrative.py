"""Phase P5 settled-only audit metrics, NWS weather parsing, and plain-English cards."""

from __future__ import annotations

import math
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Literal

from .quantiles import PropQuantileResult
from .scoring import CompositeRatingBreakdown, EdgeStakingResult

WeatherImpact = Literal["DOME", "CALM", "BREEZY", "HIGH_WIND_OR_WET"]
_UNSIGNED_NUM_RE = re.compile(r"\d+(?:\.\d+)?")
_Z_95 = 1.959964


def _require_finite(val: float, name: str) -> float:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise ValueError(f"{name} must be numeric, not bool")
    f = float(val)
    if not math.isfinite(f):
        raise ValueError(f"{name} must be finite (got {val!r})")
    return f


def _parse_iso_timestamp(ts: str) -> datetime:
    normalized = ts.strip()
    if not normalized:
        raise ValueError("settled_at timestamp cannot be blank")
    if normalized.endswith(("Z", "z")):
        normalized = normalized[:-1] + "+00:00"
    return datetime.fromisoformat(normalized)


@dataclass(frozen=True)
class SettledPickRecord:
    """Sealed pick record with validated settlement status and binary outcome."""

    seal_id: str
    player_id: str
    market: str
    side: Literal["over", "under"]
    model_prob: float
    outcome: int | None
    unit_pnl: float
    settled_at: str | None = None

    def __post_init__(self) -> None:
        """Validate identifiers, probability bounds, binary outcome, and timestamp."""
        if not self.seal_id.strip() or not self.player_id.strip():
            raise ValueError("seal_id and player_id must be non-empty")
        if self.side not in ("over", "under"):
            raise ValueError(f"Unsupported side: {self.side!r}")
        prob = _require_finite(self.model_prob, "model_prob")
        if prob < 0.0 or prob > 1.0:
            raise ValueError(f"model_prob must lie in [0.0, 1.0] (got {prob})")
        _require_finite(self.unit_pnl, "unit_pnl")
        if self.outcome is not None and (
            isinstance(self.outcome, bool) or self.outcome not in (0, 1)
        ):
            raise ValueError(f"outcome must be None, 0, or 1 (got {self.outcome!r})")
        if self.settled_at is not None and self.settled_at != "":
            _parse_iso_timestamp(self.settled_at)


@dataclass(frozen=True)
class AccuracyReport:
    """Audit accuracy metrics strictly excluding all unsettled picks."""

    settled_count: int
    excluded_unsettled_count: int
    wins: int
    losses: int
    hit_rate: float
    wilson_low_95: float
    wilson_high_95: float
    brier_score: float
    total_units: float
    roi_pct: float


@dataclass(frozen=True)
class WeatherSnapshot:
    """Normalized stadium weather conditions parsed from NWS hourly forecast JSON."""

    is_indoor_dome: bool
    temperature_f: float | None
    wind_mph: float | None
    precip_prob_pct: float | None
    short_forecast: str
    impact_label: WeatherImpact


def compute_settled_accuracy(records: Sequence[SettledPickRecord]) -> AccuracyReport:
    """Compute Wilson 95% confidence bounds and Brier score over settled seals only."""
    settled: list[SettledPickRecord] = []
    excluded = 0
    for rec in records:
        has_stamp = rec.settled_at is not None and bool(rec.settled_at.strip())
        if has_stamp and rec.outcome in (0, 1):
            settled.append(rec)
        else:
            excluded += 1

    if not settled:
        return AccuracyReport(
            settled_count=0,
            excluded_unsettled_count=excluded,
            wins=0,
            losses=0,
            hit_rate=0.0,
            wilson_low_95=0.0,
            wilson_high_95=0.0,
            brier_score=0.0,
            total_units=0.0,
            roi_pct=0.0,
        )

    n = float(len(settled))
    wins = sum(1 for r in settled if r.outcome == 1)
    losses = len(settled) - wins
    p_hat = wins / n

    z2 = _Z_95 * _Z_95
    denom = 1.0 + z2 / n
    center = (p_hat + z2 / (2.0 * n)) / denom
    half_width = (_Z_95 * math.sqrt((p_hat * (1.0 - p_hat) + z2 / (4.0 * n)) / n)) / denom
    wilson_low = round(max(0.0, center - half_width), 4)
    wilson_high = round(min(1.0, center + half_width), 4)

    brier = sum((r.model_prob - float(r.outcome or 0)) ** 2 for r in settled) / n
    total_units = sum(r.unit_pnl for r in settled)
    roi_pct = (total_units / n) * 100.0

    return AccuracyReport(
        settled_count=len(settled),
        excluded_unsettled_count=excluded,
        wins=wins,
        losses=losses,
        hit_rate=round(p_hat, 4),
        wilson_low_95=wilson_low,
        wilson_high_95=wilson_high,
        brier_score=round(brier, 4),
        total_units=round(total_units, 4),
        roi_pct=round(roi_pct, 2),
    )


def _extract_max_mph(raw_wind: Any) -> float | None:
    if raw_wind is None:
        return None
    if isinstance(raw_wind, (int, float)) and not isinstance(raw_wind, bool):
        val = float(raw_wind)
        return val if math.isfinite(val) and val >= 0.0 else None
    text = str(raw_wind).strip()
    if text.startswith("-"):
        return None
    matches = _UNSIGNED_NUM_RE.findall(text)
    vals = [float(tok) for tok in matches if math.isfinite(float(tok)) and float(tok) >= 0.0]
    return max(vals) if vals else None


def _parse_temperature_f(period: Mapping[str, Any]) -> float | None:
    raw_temp = period.get("temperature")
    if isinstance(raw_temp, Mapping):
        val = raw_temp.get("value")
        unit_code = str(raw_temp.get("unitCode") or "").lower()
        if isinstance(val, (int, float)) and not isinstance(val, bool):
            num = _require_finite(val, "temperature.value")
            if "degc" in unit_code or unit_code.endswith(":c"):
                return round((num * 9.0 / 5.0) + 32.0, 2)
            return num
        return None
    if isinstance(raw_temp, (int, float)) and not isinstance(raw_temp, bool):
        num = _require_finite(raw_temp, "temperature")
        unit = str(period.get("temperatureUnit") or "F").strip().upper()
        if unit == "C":
            return round((num * 9.0 / 5.0) + 32.0, 2)
        return num
    return None


def parse_nws_hourly_forecast(
    nws_payload: Mapping[str, Any],
    *,
    is_indoor_dome: bool = False,
) -> WeatherSnapshot:
    """Extract clean stadium temperature, wind, and precipitation metrics from NWS JSON."""
    if is_indoor_dome:
        return WeatherSnapshot(
            is_indoor_dome=True,
            temperature_f=None,
            wind_mph=None,
            precip_prob_pct=0.0,
            short_forecast="Indoor stadium - weather controlled",
            impact_label="DOME",
        )

    props = nws_payload.get("properties")
    if not isinstance(props, Mapping):
        raise ValueError("NWS payload missing 'properties' mapping")
    periods = props.get("periods")
    if not isinstance(periods, Sequence) or isinstance(periods, (str, bytes)) or not periods:
        raise ValueError("NWS payload missing non-empty 'periods' sequence")
    period = periods[0]
    if not isinstance(period, Mapping):
        raise ValueError("NWS forecast period must be a mapping")

    temp_f = _parse_temperature_f(period)
    wind_mph = _extract_max_mph(period.get("windSpeed"))

    precip_obj = period.get("probabilityOfPrecipitation")
    precip_pct: float | None = None
    if isinstance(precip_obj, Mapping) and precip_obj.get("value") is not None:
        raw_p = _require_finite(precip_obj["value"], "probabilityOfPrecipitation.value")
        precip_pct = round(max(0.0, min(100.0, raw_p)), 1)

    short_fc = str(period.get("shortForecast") or "Forecast available").strip()

    if (wind_mph is not None and wind_mph >= 15.0) or (
        precip_pct is not None and precip_pct >= 40.0
    ):
        impact: WeatherImpact = "HIGH_WIND_OR_WET"
    elif (wind_mph is not None and wind_mph >= 10.0) or (
        precip_pct is not None and precip_pct >= 20.0
    ):
        impact = "BREEZY"
    else:
        impact = "CALM"

    return WeatherSnapshot(
        is_indoor_dome=False,
        temperature_f=temp_f,
        wind_mph=wind_mph,
        precip_prob_pct=precip_pct,
        short_forecast=short_fc,
        impact_label=impact,
    )


def build_plain_english_prop_card(
    *,
    player_name: str,
    market_label: str,
    line: float,
    side: Literal["over", "under"],
    breakdown: CompositeRatingBreakdown,
    quantiles: PropQuantileResult,
    edge_result: EdgeStakingResult,
    weather: WeatherSnapshot | None = None,
) -> str:
    """Render an everyday-English player prop card without internal model jargon."""
    if side not in ("over", "under"):
        raise ValueError(f"Unsupported side: {side!r}")
    if side != breakdown.side:
        raise ValueError(
            f"Requested side {side!r} does not match breakdown.side {breakdown.side!r}"
        )

    clean_player = player_name.strip()
    clean_market = market_label.strip()
    if not clean_player or not clean_market:
        raise ValueError("player_name and market_label must be non-empty")
    line_f = _require_finite(line, "line")

    score_100 = max(0, min(100, int(round(breakdown.composite_score))))
    direction_word = "Over" if side == "over" else "Under"
    spread_label = quantiles.confidence_band.lower()

    parts = [
        f"{clean_player} - {direction_word} {line_f:g} {clean_market} (Rating: {score_100}/100).",
        (
            f"Typical game range runs from {quantiles.floor_q10:g} to "
            f"{quantiles.ceiling_q90:g} with a midpoint of {quantiles.median_q50:g} "
            f"({spread_label} range)."
        ),
    ]

    if edge_result.edge > 0.0:
        parts.append("Current market price is better than fair sportsbook odds.")
    elif edge_result.edge < -0.02:
        parts.append("Current market price is less favorable than fair sportsbook odds.")
    else:
        parts.append("Current market price is right around fair sportsbook odds.")

    if weather is not None:
        if weather.is_indoor_dome:
            parts.append("Played indoors in controlled conditions.")
        else:
            temp_note = (
                f"{weather.temperature_f:g}F"
                if weather.temperature_f is not None
                else "temperature unavailable"
            )
            wind_note = f", {weather.wind_mph:g} mph wind" if weather.wind_mph is not None else ""
            parts.append(f"Game weather: {weather.short_forecast} ({temp_note}{wind_note}).")

    return " ".join(parts)
