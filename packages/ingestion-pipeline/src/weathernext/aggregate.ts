/**
 * WeatherNext ensemble aggregation — pure math, no I/O.
 *
 * Method (one pass over members × window hours):
 *  1. Each member is first reduced over the game window: an hour-weighted
 *     mean wind / temperature / humidity (the kickoff hour weighs most —
 *     early-game conditions drive play-calling and kicking decisions), the
 *     member's peak hourly wind, and its total precipitation accumulation.
 *  2. The signal is then the DISTRIBUTION of those per-member values across
 *     the ensemble: mean, percentiles, and threshold exceedance shares.
 *     Threshold probabilities are read off the members themselves, never
 *     fitted to a parametric curve.
 *
 * Licensing: see types.ts — WeatherNext experimental data, CC BY 4.0
 * (historic) / GDM Real-Time Terms of Use (real-time). Not a warning source.
 */

import type {
  DistributionStats,
  EnsembleForecast,
  EnsembleHour,
} from "./types.js";

/** Game window: kickoff hour plus the next three hours. */
export const GAME_WINDOW_HOURS = 4;

/**
 * Hour weights inside the game window, by offset from kickoff. The kickoff
 * hour matters most; later hours decay linearly.
 */
export const HOUR_WEIGHTS: readonly number[] = [1.0, 0.85, 0.7, 0.55];

export function hourWeight(offsetHours: number): number {
  return HOUR_WEIGHTS[offsetHours] ?? 0;
}

/** Precipitation accumulation at/above this many mm counts a member as "wet". */
export const PRECIP_MEMBER_THRESHOLD_MM = 0.25;

export class CoverageError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "CoverageError";
  }
}

function linearQuantile(sorted: readonly number[], q: number): number {
  if (sorted.length === 1) return sorted[0] ?? 0;
  const pos = q * (sorted.length - 1);
  const lo = Math.floor(pos);
  const hi = Math.ceil(pos);
  const loVal = sorted[lo] ?? 0;
  const hiVal = sorted[hi] ?? loVal;
  return loVal + (pos - lo) * (hiVal - loVal);
}

export function distribution(values: readonly number[]): DistributionStats {
  if (values.length === 0) {
    throw new Error("distribution() requires at least one value");
  }
  const sorted = [...values].sort((a, b) => a - b);
  const mean = sorted.reduce((a, b) => a + b, 0) / sorted.length;
  const p10 = linearQuantile(sorted, 0.1);
  const p90 = linearQuantile(sorted, 0.9);
  return {
    mean,
    p10,
    p25: linearQuantile(sorted, 0.25),
    p50: linearQuantile(sorted, 0.5),
    p75: linearQuantile(sorted, 0.75),
    p90,
    spread: p90 - p10,
  };
}

function shareAtLeast(values: readonly number[], threshold: number): number {
  if (values.length === 0) return 0;
  let n = 0;
  for (const v of values) if (v >= threshold) n += 1;
  return n / values.length;
}

export interface WindowAggregate {
  readonly windMph: DistributionStats;
  readonly peakWindMph: DistributionStats;
  readonly probWindGe15: number;
  readonly probWindGe20: number;
  readonly probPrecip: number;
  readonly precipAccumMeanMm: number;
  readonly precipAccumP90Mm: number;
  readonly tempMeanF: number;
  readonly tempMinF: number;
  readonly tempMaxF: number;
  readonly humidityMeanPct: number | null;
  readonly memberCount: number;
  /** Per-member window values, exposed for verification and debugging. */
  readonly memberWindowWindMph: readonly number[];
  readonly memberWindowPrecipMm: readonly number[];
}

function hourKey(isoUtc: string): string {
  // Normalize to the hour: "2026-12-06T18:00:00.000Z" -> "2026-12-06T18"
  return isoUtc.slice(0, 13);
}

/**
 * Aggregate one venue's ensemble over the game window starting at kickoff.
 * Throws CoverageError when the forecast does not cover every window hour —
 * the caller turns that into a MISSING signal rather than a partial number.
 */
export function aggregateEnsembleWindow(
  forecast: EnsembleForecast,
  kickoffUtc: string,
): WindowAggregate {
  const kickoff = new Date(kickoffUtc);
  if (Number.isNaN(kickoff.getTime())) {
    throw new CoverageError(`invalid kickoff time: ${kickoffUtc}`);
  }

  const byHour = new Map<string, EnsembleHour>();
  for (const h of forecast.hours) byHour.set(hourKey(h.validTimeUtc), h);

  const windowHours: EnsembleHour[] = [];
  for (let offset = 0; offset < GAME_WINDOW_HOURS; offset += 1) {
    const t = new Date(kickoff.getTime() + offset * 3_600_000);
    const hour = byHour.get(hourKey(t.toISOString()));
    if (!hour) {
      throw new CoverageError(
        `forecast from ${forecast.sourceId} (init ${forecast.initTimeUtc}) does not cover game-window hour ${t.toISOString()}`,
      );
    }
    windowHours.push(hour);
  }

  const memberCount = windowHours[0]?.members.length ?? 0;
  if (memberCount === 0) {
    throw new CoverageError("ensemble forecast carries zero members");
  }
  for (const h of windowHours) {
    if (h.members.length !== memberCount) {
      throw new CoverageError(
        `ensemble member count changes inside the window (${memberCount} -> ${h.members.length} at ${h.validTimeUtc})`,
      );
    }
  }

  const weightSum = HOUR_WEIGHTS.reduce((a, b) => a + b, 0);
  const memberHumiditySum: number[] = new Array(memberCount).fill(0);
  const memberHumidityWeight: number[] = new Array(memberCount).fill(0);
  const memberWind: number[] = new Array(memberCount).fill(0);
  const memberPeakWind: number[] = new Array(memberCount).fill(0);
  const memberPrecip: number[] = new Array(memberCount).fill(0);
  const memberTemp: number[] = new Array(memberCount).fill(0);
  let tempMin = Number.POSITIVE_INFINITY;
  let tempMax = Number.NEGATIVE_INFINITY;

  // One pass: members × window hours.
  for (let offset = 0; offset < GAME_WINDOW_HOURS; offset += 1) {
    const w = hourWeight(offset);
    const hour = windowHours[offset] as EnsembleHour;
    for (let m = 0; m < memberCount; m += 1) {
      const c = hour.members[m];
      if (!c) continue;
      memberWind[m] = (memberWind[m] ?? 0) + w * c.windMph;
      if (c.windMph > (memberPeakWind[m] ?? 0)) memberPeakWind[m] = c.windMph;
      memberPrecip[m] = (memberPrecip[m] ?? 0) + c.precipMmPerHour;
      memberTemp[m] = (memberTemp[m] ?? 0) + w * c.tempF;
      if (c.humidityPct !== null) {
        memberHumiditySum[m] = (memberHumiditySum[m] ?? 0) + w * c.humidityPct;
        memberHumidityWeight[m] = (memberHumidityWeight[m] ?? 0) + w;
      }
      if (c.tempF < tempMin) tempMin = c.tempF;
      if (c.tempF > tempMax) tempMax = c.tempF;
    }
  }

  const windowWind = memberWind.map((v) => v / weightSum);
  const windowTemp = memberTemp.map((v) => v / weightSum);
  const humidityMembers = memberHumiditySum
    .map((sum, m) => ({ sum, w: memberHumidityWeight[m] ?? 0 }))
    .filter((x) => x.w > 0)
    .map((x) => x.sum / x.w);
  const precipDist = distribution(memberPrecip);

  return {
    windMph: distribution(windowWind),
    peakWindMph: distribution(memberPeakWind),
    probWindGe15: shareAtLeast(windowWind, 15),
    probWindGe20: shareAtLeast(windowWind, 20),
    probPrecip: shareAtLeast(memberPrecip, PRECIP_MEMBER_THRESHOLD_MM),
    precipAccumMeanMm: precipDist.mean,
    precipAccumP90Mm: precipDist.p90,
    tempMeanF: windowTemp.reduce((a, b) => a + b, 0) / memberCount,
    tempMinF: tempMin,
    tempMaxF: tempMax,
    humidityMeanPct:
      humidityMembers.length > 0
        ? humidityMembers.reduce((a, b) => a + b, 0) / humidityMembers.length
        : null,
    memberCount,
    memberWindowWindMph: windowWind,
    memberWindowPrecipMm: memberPrecip,
  };
}
