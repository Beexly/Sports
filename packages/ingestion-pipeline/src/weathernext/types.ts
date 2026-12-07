/**
 * WeatherNext ensemble types.
 *
 * Licensing: historic WeatherNext experimental data is CC BY 4.0
 * (attribution: Google DeepMind WeatherNext); real-time experimental data is
 * under the GDM Real-Time Weather Forecasting Experimental Data Terms of
 * Use. Experimental data — never an official warning source. See
 * docs/WEATHERNEXT_INGESTION.md.
 */

import type { NflVenueInfo } from "./venues.js";

/** One ensemble member's conditions at one valid hour. Imperial units. */
export interface MemberHour {
  readonly windMph: number;
  /** Precipitation rate for this hour, mm/hour. */
  readonly precipMmPerHour: number;
  readonly tempF: number;
  /** Null when the source does not carry humidity for this member-hour
   *  (e.g. Open-Meteo's derived humidity is absent from archived WN2 runs).
   *  Null is the honest value; it is never substituted. */
  readonly humidityPct: number | null;
}

/** All members at one valid hour. members[i] is the same member across hours. */
export interface EnsembleHour {
  readonly validTimeUtc: string;
  readonly members: readonly MemberHour[];
}

/**
 * A full ensemble forecast for one venue from one initialization.
 * Sources must emit HOURLY member series; sources with coarser native steps
 * (WeatherNext Gen is 6-hourly on BigQuery) resample before returning this.
 */
export interface EnsembleForecast {
  readonly sourceId: string;
  /** ISO-8601 UTC instant the forecast was initialized (the model run). */
  readonly initTimeUtc: string;
  /** True when initTimeUtc is inferred (e.g. run-boundary estimate), not read from the dataset. */
  readonly initTimeApproximate: boolean;
  readonly venue: NflVenueInfo;
  readonly memberCount: number;
  readonly hours: readonly EnsembleHour[];
}

export type WeatherNextSignalStatus = "ok" | "stale" | "missing";

export type RoofGate = "none" | "zeroed_dome" | "retractable_unconfirmed";

export interface DistributionStats {
  readonly mean: number;
  readonly p10: number;
  readonly p25: number;
  readonly p50: number;
  readonly p75: number;
  readonly p90: number;
  /** p90 - p10. The ensemble's own statement of its uncertainty. */
  readonly spread: number;
}

/**
 * The weather signal that enters the engine's reasoning (weekly cycle
 * layer 5: venues / weather / refs). It is an INPUT to reasoning about
 * totals, passing and kicking — never a pick generator.
 *
 * Failure contract: when the pull fails, is incomplete, or is too old, the
 * signal says so in `status` and carries NO numbers (every measurement field
 * is null). The engine degrades to no-weather-signal; it never silently
 * consumes stale or invented numbers.
 */
export interface WeatherNextSignal {
  readonly status: WeatherNextSignalStatus;
  /** Why the signal is stale/missing. Null when status is "ok". */
  readonly reason: string | null;
  readonly sourceId: string | null;
  /** Forecast initialization the numbers came from. Always attached when known. */
  readonly forecastInitTimeUtc: string | null;
  readonly initTimeApproximate: boolean;
  /** Age of the forecast at signal-build time, hours. Null when unknown. */
  readonly forecastAgeHours: number | null;
  readonly generatedAtUtc: string;
  readonly team: string;
  readonly stadium: string;
  readonly roof: NflVenueInfo["roof"];
  readonly roofGate: RoofGate;
  /** True for retractable roofs until a roof report confirms open/closed. */
  readonly roofReportPending: boolean;
  readonly kickoffUtc: string;
  /** Game-window weighted wind distribution across members (mph). */
  readonly windMph: DistributionStats | null;
  /** Distribution of each member's peak hourly wind inside the window (mph). */
  readonly peakWindMph: DistributionStats | null;
  /** Share of members whose game-window weighted-mean wind is >= 15 mph. */
  readonly probWindGe15: number | null;
  /** Share of members whose game-window weighted-mean wind is >= 20 mph. */
  readonly probWindGe20: number | null;
  /** Share of members with >= 0.25 mm accumulated precipitation in the window. */
  readonly probPrecip: number | null;
  /** Ensemble-mean accumulated precipitation in the window, mm. */
  readonly precipAccumMeanMm: number | null;
  readonly precipAccumP90Mm: number | null;
  readonly tempMeanF: number | null;
  readonly tempMinF: number | null;
  readonly tempMaxF: number | null;
  readonly humidityMeanPct: number | null;
  readonly memberCount: number | null;
  /** Derived from ensemble wind spread (and roof state). Not a measured value. */
  readonly confidence: "high" | "moderate" | "low" | null;
  /** License line that must travel with the numbers. */
  readonly attribution: string;
}

export const WEATHERNEXT_ATTRIBUTION =
  "WeatherNext experimental forecast data © Google DeepMind. Historic data CC BY 4.0; real-time data under the GDM Real-Time Weather Forecasting Experimental Data Terms of Use. Experimental — not an official warning source.";

/** A game the pipeline needs a signal for. */
export interface WeatherGameRequest {
  readonly gameId: string;
  /** Home team code (venue is the home team's stadium). */
  readonly homeTeam: string;
  readonly kickoffUtc: string;
}
