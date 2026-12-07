/**
 * WeatherNext evidence loader — the engine weather layer's ensemble input.
 *
 * Sits beside ./weather.ts (the NWS loader) under the same contract: it
 * never throws into the bundle, never substitutes a default, and reports
 * MISSING with a reason whenever the ensemble could not be obtained fresh.
 * In buildBundle it enters as an INGEST-EVERYTHING extended layer at
 * emission weight 0 (weekly cycle layer 5: venues / weather / refs): it
 * informs the reasoning trace for totals / passing / kicking, and it is
 * never a standalone pick generator.
 *
 * Source selection: WEATHERNEXT_BQ_TABLE set -> WeatherNext Gen on BigQuery
 * (the granted dataset); else WEATHERNEXT_EE_PROXY_URL -> Earth Engine; else
 * the Open-Meteo WeatherNext 2 feed. Every signal records its source.
 *
 * Licensing: WeatherNext experimental data — historic CC BY 4.0
 * (Google DeepMind), real-time under the GDM Real-Time Terms of Use.
 * Experimental — not an official warning source.
 */

import type { Evidence } from "@sports/prediction-engine/src/evidence/types.js";
import { missing } from "@sports/prediction-engine/src/evidence/types.js";

import { InitTimeForecastCache } from "../weathernext/cache.js";
import { weatherNextEvidence } from "../weathernext/evidence.js";
import { runWeatherNextPipeline } from "../weathernext/pipeline.js";
import { createDefaultSource, type WeatherNextSource } from "../weathernext/sources.js";
import type { WeatherNextSignal } from "../weathernext/types.js";

const SOURCE = "weathernext";

export interface WeatherNextLoadOptions {
  readonly now?: Date;
  readonly source?: WeatherNextSource;
  readonly cache?: InitTimeForecastCache;
  readonly maxInitAgeHours?: number;
}

function errorMessage(err: unknown): string {
  return err instanceof Error ? err.message : String(err);
}

/**
 * Load the WeatherNext ensemble signal for one game. Never throws.
 */
export async function loadWeatherNextLayer(
  homeTeam: string,
  kickoffUtc: string,
  opts: WeatherNextLoadOptions = {},
): Promise<Evidence<WeatherNextSignal>> {
  const now = opts.now ?? new Date();
  try {
    const result = await runWeatherNextPipeline(
      [{ gameId: `${homeTeam}@${kickoffUtc}`, homeTeam, kickoffUtc }],
      {
        source: opts.source ?? createDefaultSource(),
        cache:
          opts.cache ??
          new InitTimeForecastCache(process.env.WEATHERNEXT_CACHE_DIR ?? null),
        nowUtc: now.toISOString(),
        ...(opts.maxInitAgeHours !== undefined
          ? { maxInitAgeHours: opts.maxInitAgeHours }
          : {}),
      },
    );
    const signal = result.signals.get(`${homeTeam}@${kickoffUtc}`);
    if (!signal) {
      return missing(`WeatherNext pipeline produced no signal for ${homeTeam}`, SOURCE, now.toISOString());
    }
    return weatherNextEvidence(signal);
  } catch (err) {
    return missing(
      `WeatherNext load failed for ${homeTeam}: ${errorMessage(err)}`,
      SOURCE,
      now.toISOString(),
    );
  }
}
