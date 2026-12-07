/**
 * WeatherNext pipeline — the schedulable job.
 *
 * One run = one forecast cycle:
 *   1. Ask the source for its latest initialization.
 *   2. Serve every game from the init-keyed cache if that cycle was already
 *      pulled; otherwise make ONE batched pull for every venue on the slate.
 *   3. Build one signal per game. Any failure — source down, venue missing,
 *      coverage short, forecast stale — becomes a signal that SAYS so
 *      (status missing/stale, no numbers). This function never throws for a
 *      per-game problem and never emits a number it did not just compute
 *      from the identified init.
 *
 * Scheduling: run it on a timer ahead of the weekly cycle's layer-5 pass
 * (venues/weather/refs) and on game day. See docs/WEATHERNEXT_INGESTION.md
 * and scripts/run-weathernext.ts for the CLI entry point.
 *
 * Licensing: see types.ts — experimental data, CC BY 4.0 (historic) /
 * GDM Real-Time Terms of Use (real-time). Not a warning source.
 */

import { GAME_WINDOW_HOURS } from "./aggregate.js";
import { InitTimeForecastCache } from "./cache.js";
import { buildWeatherNextSignal } from "./signal.js";
import type { WeatherNextSource } from "./sources.js";
import type { WeatherGameRequest, WeatherNextSignal } from "./types.js";
import { venueForTeam, type NflVenueInfo } from "./venues.js";

export interface PipelineOptions {
  readonly source: WeatherNextSource;
  readonly cache?: InitTimeForecastCache;
  /** Build-time clock. Override for historic verification runs. */
  readonly nowUtc?: string;
  readonly maxInitAgeHours?: number;
}

export interface PipelineResult {
  readonly sourceId: string;
  readonly initTimeUtc: string | null;
  readonly cacheHit: boolean;
  /** Number of batched source pulls this run performed (0 or 1 by design). */
  readonly batchPulls: number;
  readonly signals: ReadonlyMap<string, WeatherNextSignal>;
}

function errorMessage(err: unknown): string {
  return err instanceof Error ? err.message : String(err);
}

export async function runWeatherNextPipeline(
  games: readonly WeatherGameRequest[],
  opts: PipelineOptions,
): Promise<PipelineResult> {
  const nowUtc = opts.nowUtc ?? new Date().toISOString();
  const cache = opts.cache ?? new InitTimeForecastCache(null);
  const signals = new Map<string, WeatherNextSignal>();

  const buildFor = (
    game: WeatherGameRequest,
    venue: NflVenueInfo | null,
    forecast: Parameters<typeof buildWeatherNextSignal>[0]["forecast"],
    failureReason: string | null,
  ): void => {
    signals.set(
      game.gameId,
      buildWeatherNextSignal({
        game,
        venue,
        forecast,
        failureReason,
        nowUtc,
        ...(opts.maxInitAgeHours !== undefined
          ? { maxInitAgeHours: opts.maxInitAgeHours }
          : {}),
      }),
    );
  };

  // Step 1: latest init. If even this fails, every game degrades to MISSING
  // with the reason attached — the run still completes.
  let initTimeUtc: string;
  try {
    initTimeUtc = await opts.source.latestInitTime(nowUtc);
  } catch (err) {
    const reason = `WeatherNext source ${opts.source.id} could not report its latest init: ${errorMessage(err)}`;
    for (const game of games) {
      buildFor(game, venueForTeam(game.homeTeam), null, reason);
    }
    return { sourceId: opts.source.id, initTimeUtc: null, cacheHit: false, batchPulls: 0, signals };
  }

  // Unique venues across the slate.
  const venuesByTeam = new Map<string, NflVenueInfo>();
  for (const game of games) {
    const venue = venueForTeam(game.homeTeam);
    if (venue) venuesByTeam.set(venue.team, venue);
  }
  const venues = [...venuesByTeam.values()];

  // Union window across the slate: earliest kickoff to last game's final hour.
  const kickoffs = games.map((g) => new Date(g.kickoffUtc).getTime());
  const window = {
    startUtc: new Date(Math.min(...kickoffs)).toISOString(),
    endUtc: new Date(Math.max(...kickoffs) + (GAME_WINDOW_HOURS - 1) * 3_600_000).toISOString(),
  };

  // Step 2: cache, else ONE batched pull.
  let forecasts = await cache.get(opts.source.id, initTimeUtc);
  let cacheHit = forecasts !== null;
  let batchPulls = 0;
  let batchFailure: string | null = null;
  if (!forecasts) {
    batchPulls = 1;
    try {
      forecasts = await opts.source.fetchBatch(initTimeUtc, venues, window);
      await cache.put(opts.source.id, initTimeUtc, forecasts);
    } catch (err) {
      batchFailure = `WeatherNext pull failed (source ${opts.source.id}, init ${initTimeUtc}): ${errorMessage(err)}`;
      forecasts = null;
      cacheHit = false;
    }
  }

  // Step 3: per-game signals.
  for (const game of games) {
    const venue = venueForTeam(game.homeTeam);
    if (batchFailure) {
      buildFor(game, venue, null, batchFailure);
      continue;
    }
    const forecast = venue ? (forecasts?.get(venue.team) ?? null) : null;
    const failureReason =
      venue && !forecast
        ? `source ${opts.source.id} returned no forecast for venue ${venue.stadium} at init ${initTimeUtc}`
        : null;
    buildFor(game, venue, forecast, failureReason);
  }

  return { sourceId: opts.source.id, initTimeUtc, cacheHit, batchPulls, signals };
}
