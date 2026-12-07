/**
 * WeatherNext pipeline CLI — the schedulable job entry point.
 *
 * Usage:
 *   npx tsx packages/ingestion-pipeline/scripts/run-weathernext.ts games.json
 *
 * games.json: [{ "gameId": "...", "homeTeam": "CLE", "kickoffUtc": "2026-12-13T18:00:00.000Z" }, ...]
 *
 * One run makes at most ONE batched source pull for the whole slate
 * (zero on a cache hit) and prints every game's signal as JSON on stdout.
 * Per-game failures are data (status "missing"/"stale"), not job failures:
 * the exit code is 0 whenever the run completed. Schedule it ahead of the
 * weekly cycle's layer-5 pass and again on game day; see
 * docs/WEATHERNEXT_INGESTION.md.
 *
 * Environment:
 *   WEATHERNEXT_BQ_TABLE          WeatherNext Gen BigQuery table (primary source)
 *   WEATHERNEXT_BQ_ACCESS_TOKEN   ...or GOOGLE_APPLICATION_CREDENTIALS (SA key file)
 *   WEATHERNEXT_GCP_PROJECT       default galaxysportsedge
 *   WEATHERNEXT_EE_PROXY_URL      Earth Engine proxy (alternate source)
 *   WEATHERNEXT_CACHE_DIR         init-keyed forecast cache directory
 *
 * Licensing: WeatherNext experimental data — historic CC BY 4.0
 * (Google DeepMind), real-time under the GDM Real-Time Terms of Use.
 * Experimental — not an official warning source.
 */

import { readFile } from "node:fs/promises";

import { InitTimeForecastCache } from "../src/weathernext/cache.js";
import { runWeatherNextPipeline } from "../src/weathernext/pipeline.js";
import { createDefaultSource } from "../src/weathernext/sources.js";
import type { WeatherGameRequest } from "../src/weathernext/types.js";

async function main(): Promise<void> {
  const path = process.argv[2];
  if (!path) {
    console.error("usage: run-weathernext.ts <games.json>");
    process.exit(2);
  }
  const games = JSON.parse(await readFile(path, "utf8")) as WeatherGameRequest[];
  const result = await runWeatherNextPipeline(games, {
    source: createDefaultSource(),
    cache: new InitTimeForecastCache(process.env.WEATHERNEXT_CACHE_DIR ?? null),
  });
  console.log(
    JSON.stringify(
      {
        sourceId: result.sourceId,
        initTimeUtc: result.initTimeUtc,
        cacheHit: result.cacheHit,
        batchPulls: result.batchPulls,
        signals: Object.fromEntries(result.signals),
      },
      null,
      2,
    ),
  );
}

main().catch((err: unknown) => {
  console.error(`pipeline run failed: ${err instanceof Error ? err.message : String(err)}`);
  process.exit(1);
});
