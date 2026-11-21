/**
 * PIT (point-in-time) bridge admitting as-of game weather observations into @sports/feature-store.
 *
 * Enforces strict bitemporal invariants:
 *   1. decisionAsOfUtc <= kickoffUtc (game freeze cutoff)
 *   2. For outdoor venues with available weather, forecastIssuedUtc <= decisionAsOfUtc (no lookahead)
 *   3. Honest unavailable: missing outdoor weather emits zero FeatureWrites (never fabricates 0)
 *   4. Commercial rights discipline: Open-Meteo hosted CC-BY carries rights_hold / publicApiEligible=false
 */

import {
  isAsOfOnOrBefore,
  parseAsOfMs,
  validateFeatureWrite,
  type PitClock,
  type PitCode,
} from "./pit-validate.js";
import { asEntityId, asFeatureId, type FeatureWrite, type SourceRights } from "./types.js";

export type WeatherUpstreamSource = "nws-public-domain" | "open-meteo-cc-by" | "indoor-neutral";

export interface AsOfWeatherObservationInput {
  readonly gameId: string;
  readonly kickoffUtc: string;
  readonly decisionAsOfUtc: string;
  readonly forecastIssuedUtc: string | null;
  readonly available: boolean;
  readonly indoor: boolean;
  readonly upstream: WeatherUpstreamSource;
  readonly windMph: number | null;
  readonly windGustMph: number | null;
  readonly tempF: number | null;
  readonly precipInch: number | null;
  readonly precipProbPct: number | null;
  readonly modelVersion?: string | null;
  readonly calibrationCohort?: string | null;
  readonly provenanceHash?: string | null;
}

export interface WeatherPitAdmissionResult {
  readonly ok: boolean;
  readonly code: PitCode;
  readonly rejectedReason: string | null;
  readonly skippedReason: string | null;
  readonly writes: readonly FeatureWrite[];
}

function sourceRightsForUpstream(upstream: WeatherUpstreamSource): SourceRights {
  if (upstream === "open-meteo-cc-by") return "rights_hold";
  if (upstream === "nws-public-domain") return "free_legal";
  return "internal_synthetic";
}

/**
 * Convert an as-of weather observation into PIT-validated FeatureWrites.
 */
export function admitAsOfWeatherFeatureWrites(
  input: AsOfWeatherObservationInput,
  opts?: { readonly clock?: PitClock; readonly futureSkewMs?: number },
): WeatherPitAdmissionResult {
  if (!input.gameId?.trim()) {
    return {
      ok: false,
      code: "entity_missing",
      rejectedReason: "gameId required",
      skippedReason: null,
      writes: [],
    };
  }

  const kickoffParsed = parseAsOfMs(input.kickoffUtc);
  const decisionParsed = parseAsOfMs(input.decisionAsOfUtc);
  if (!kickoffParsed.ok || !decisionParsed.ok) {
    return {
      ok: false,
      code: "asof_invalid",
      rejectedReason: "kickoffUtc and decisionAsOfUtc must be valid ISO-8601 datetimes",
      skippedReason: null,
      writes: [],
    };
  }

  if (decisionParsed.asOfMs > kickoffParsed.asOfMs) {
    return {
      ok: false,
      code: "future_leak",
      rejectedReason: "decision_after_kickoff",
      skippedReason: null,
      writes: [],
    };
  }

  let stampIso = decisionParsed.asOfIso;
  if (!input.indoor) {
    if (!input.available) {
      return {
        ok: true,
        code: "ok",
        rejectedReason: null,
        skippedReason: "weather_unavailable",
        writes: [],
      };
    }
    const issuedParsed = parseAsOfMs(input.forecastIssuedUtc);
    if (!issuedParsed.ok) {
      return {
        ok: false,
        code: "asof_missing",
        rejectedReason: "forecastIssuedUtc required for outdoor weather admission",
        skippedReason: null,
        writes: [],
      };
    }
    if (!isAsOfOnOrBefore(issuedParsed.asOfIso, decisionParsed.asOfIso)) {
      return {
        ok: false,
        code: "future_leak",
        rejectedReason: "forecast_issued_after_decision_asof",
        skippedReason: null,
        writes: [],
      };
    }
    stampIso = issuedParsed.asOfIso;
  }

  const sourceRights = sourceRightsForUpstream(input.upstream);
  const entityId = asEntityId(input.gameId);
  const entries: Array<[string, number | boolean | null]> = input.indoor
    ? [
        ["wx.is_indoor", true],
        ["wx.wind_mph", 0],
        ["wx.wind_gust_mph", 0],
        ["wx.temp_f", 70],
        ["wx.precip_inch", 0],
        ["wx.precip_prob_pct", 0],
      ]
    : [
        ["wx.is_indoor", false],
        ["wx.wind_mph", input.windMph],
        ["wx.wind_gust_mph", input.windGustMph],
        ["wx.temp_f", input.tempF],
        ["wx.precip_inch", input.precipInch],
        ["wx.precip_prob_pct", input.precipProbPct],
      ];

  const writes: FeatureWrite[] = [];
  for (const [featureName, value] of entries) {
    if (value === null || (typeof value === "number" && !Number.isFinite(value))) {
      continue;
    }
    const candidate: FeatureWrite = {
      featureId: asFeatureId(featureName),
      entityId,
      asOf: stampIso,
      value,
      sourceRights,
      pitCorrect: true,
      publicApiEligible: false,
      calibrationCohort: input.calibrationCohort ?? null,
      modelVersion: input.modelVersion ?? null,
      provenanceHash: input.provenanceHash ?? null,
    };
    const v = validateFeatureWrite(
      {
        featureId: String(candidate.featureId),
        entityId: String(candidate.entityId),
        asOf: candidate.asOf,
        pitCorrect: candidate.pitCorrect,
        publicApiEligible: candidate.publicApiEligible,
        sourceRights: candidate.sourceRights,
      },
      opts,
    );
    if (!v.ok) {
      return {
        ok: false,
        code: v.code,
        rejectedReason: v.error,
        skippedReason: null,
        writes: [],
      };
    }
    writes.push(candidate);
  }

  return {
    ok: true,
    code: "ok",
    rejectedReason: null,
    skippedReason: null,
    writes,
  };
}
