/**
 * WeatherNext signal construction — roof gating, staleness, failure contract.
 *
 * Rules (hard requirements, Dec 7 2026):
 *  - A failed, incomplete, or stale pull yields status "missing"/"stale" and
 *    NO numbers. The engine degrades to no-weather-signal; old numbers are
 *    never silently reused.
 *  - Dome venues are zeroed: outdoor weather does not apply, and the signal
 *    says so instead of carrying stadium weather that will not happen.
 *  - Retractable roofs are flagged `roofReportPending` until a roof report
 *    confirms open/closed; the numbers are carried but confidence drops.
 *  - The forecast init time is attached to every signal, ok or not.
 *
 * Licensing: see types.ts — experimental data, CC BY 4.0 (historic) /
 * GDM Real-Time Terms of Use (real-time). Not a warning source.
 */

import { aggregateEnsembleWindow, CoverageError } from "./aggregate.js";
import {
  WEATHERNEXT_ATTRIBUTION,
  type DistributionStats,
  type EnsembleForecast,
  type WeatherGameRequest,
  type WeatherNextSignal,
} from "./types.js";
import type { NflVenueInfo } from "./venues.js";

/**
 * A forecast older than this at signal-build time is stale for pregame use.
 * WeatherNext cycles run at least every 6 hours (Gen) / 12 hours (WN2), so
 * 12 hours means at least one full cycle was missed.
 */
export const DEFAULT_MAX_INIT_AGE_HOURS = 12;

export interface BuildSignalInput {
  readonly game: WeatherGameRequest;
  readonly venue: NflVenueInfo | null;
  readonly forecast: EnsembleForecast | null;
  /** Set when the source pull failed; becomes the missing reason. */
  readonly failureReason?: string | null;
  readonly nowUtc: string;
  readonly maxInitAgeHours?: number;
}

type Confidence = "high" | "moderate" | "low";

function downgrade(c: Confidence): Confidence {
  return c === "high" ? "moderate" : "low";
}

function confidenceFromSpread(spreadMph: number, memberCount: number): Confidence {
  let c: Confidence = spreadMph <= 6 ? "high" : spreadMph <= 11 ? "moderate" : "low";
  if (memberCount < 30) c = downgrade(c);
  return c;
}

const ZERO_DIST: DistributionStats = {
  mean: 0,
  p10: 0,
  p25: 0,
  p50: 0,
  p75: 0,
  p90: 0,
  spread: 0,
};

export function buildWeatherNextSignal(input: BuildSignalInput): WeatherNextSignal {
  const { game, venue, forecast } = input;
  const now = new Date(input.nowUtc);
  const maxAge = input.maxInitAgeHours ?? DEFAULT_MAX_INIT_AGE_HOURS;

  const base = {
    generatedAtUtc: now.toISOString(),
    team: game.homeTeam.toUpperCase(),
    stadium: venue?.stadium ?? "unknown venue",
    roof: venue?.roof ?? ("open" as const),
    kickoffUtc: game.kickoffUtc,
    attribution: WEATHERNEXT_ATTRIBUTION,
  };

  const empty = {
    windMph: null,
    peakWindMph: null,
    probWindGe15: null,
    probWindGe20: null,
    probPrecip: null,
    precipAccumMeanMm: null,
    precipAccumP90Mm: null,
    tempMeanF: null,
    tempMinF: null,
    tempMaxF: null,
    humidityMeanPct: null,
    memberCount: null,
    confidence: null,
  };

  if (!venue) {
    return {
      ...base,
      ...empty,
      status: "missing",
      reason: `no venue registered for team ${game.homeTeam}`,
      sourceId: forecast?.sourceId ?? null,
      forecastInitTimeUtc: forecast?.initTimeUtc ?? null,
      initTimeApproximate: forecast?.initTimeApproximate ?? false,
      forecastAgeHours: null,
      roofGate: "none",
      roofReportPending: false,
    };
  }

  if (!forecast) {
    return {
      ...base,
      ...empty,
      status: "missing",
      reason: input.failureReason ?? "no WeatherNext forecast available for this venue",
      sourceId: null,
      forecastInitTimeUtc: null,
      initTimeApproximate: false,
      forecastAgeHours: null,
      roofGate: venue.roof === "dome" ? "zeroed_dome" : venue.roof === "retractable" ? "retractable_unconfirmed" : "none",
      roofReportPending: venue.roof === "retractable",
    };
  }

  const init = new Date(forecast.initTimeUtc);
  const ageHours = (now.getTime() - init.getTime()) / 3_600_000;
  const provenance = {
    sourceId: forecast.sourceId,
    forecastInitTimeUtc: forecast.initTimeUtc,
    initTimeApproximate: forecast.initTimeApproximate,
    forecastAgeHours: Number(ageHours.toFixed(2)),
  };

  if (init.getTime() > new Date(game.kickoffUtc).getTime()) {
    return {
      ...base,
      ...empty,
      ...provenance,
      status: "stale",
      reason: `forecast init ${forecast.initTimeUtc} is after kickoff ${game.kickoffUtc} — not a pregame forecast`,
      roofGate: "none",
      roofReportPending: venue.roof === "retractable",
    };
  }

  if (ageHours > maxAge) {
    return {
      ...base,
      ...empty,
      ...provenance,
      status: "stale",
      reason: `forecast init ${forecast.initTimeUtc} is ${ageHours.toFixed(1)}h old at build time (limit ${maxAge}h) — refusing to reuse old numbers`,
      roofGate: "none",
      roofReportPending: venue.roof === "retractable",
    };
  }

  // Dome: outdoor weather genuinely does not apply. Zero the outdoor fields,
  // null the temperature (climate-controlled is not a measurement), and say so.
  if (venue.roof === "dome") {
    return {
      ...base,
      ...provenance,
      status: "ok",
      reason: null,
      roofGate: "zeroed_dome",
      roofReportPending: false,
      windMph: ZERO_DIST,
      peakWindMph: ZERO_DIST,
      probWindGe15: 0,
      probWindGe20: 0,
      probPrecip: 0,
      precipAccumMeanMm: 0,
      precipAccumP90Mm: 0,
      tempMeanF: null,
      tempMinF: null,
      tempMaxF: null,
      humidityMeanPct: null,
      memberCount: forecast.memberCount,
      confidence: "high",
    };
  }

  let agg;
  try {
    agg = aggregateEnsembleWindow(forecast, game.kickoffUtc);
  } catch (err) {
    if (err instanceof CoverageError) {
      return {
        ...base,
        ...empty,
        ...provenance,
        status: "missing",
        reason: err.message,
        roofGate: "none",
        roofReportPending: venue.roof === "retractable",
      };
    }
    throw err;
  }

  let confidence = confidenceFromSpread(agg.windMph.spread, agg.memberCount);
  const retractable = venue.roof === "retractable";
  if (retractable) confidence = downgrade(confidence);

  return {
    ...base,
    ...provenance,
    status: "ok",
    reason: null,
    roofGate: retractable ? "retractable_unconfirmed" : "none",
    roofReportPending: retractable,
    windMph: agg.windMph,
    peakWindMph: agg.peakWindMph,
    probWindGe15: agg.probWindGe15,
    probWindGe20: agg.probWindGe20,
    probPrecip: agg.probPrecip,
    precipAccumMeanMm: agg.precipAccumMeanMm,
    precipAccumP90Mm: agg.precipAccumP90Mm,
    tempMeanF: agg.tempMeanF,
    tempMinF: agg.tempMinF,
    tempMaxF: agg.tempMaxF,
    humidityMeanPct: agg.humidityMeanPct,
    memberCount: agg.memberCount,
    confidence,
  };
}
