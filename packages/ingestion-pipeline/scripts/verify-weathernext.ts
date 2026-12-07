/**
 * WeatherNext end-to-end verification against a historic game.
 *
 * Game: Cincinnati at Cleveland, NFL Week 13, Sunday Dec 6 2026, kickoff
 * 18:00 UTC, Huntington Bank Field (open air). ERA5 reanalysis shows what
 * actually happened: winds 12.0 -> 23.0 mph across the game window with rain
 * every hour — a genuinely windy, wet game. The WeatherNext ensemble signal
 * for that window must NOT come back calm; the sanity checks below enforce it.
 *
 * What runs:
 *  1. WeatherNext 2 ensemble members for the venue/window via the
 *     Open-Meteo source (the granted WeatherNext Gen BigQuery dataset needs
 *     Garrett's allowlisted credential, which this environment does not
 *     hold — step 3 reports that blocker explicitly).
 *  2. The repo aggregation + signal code, evaluated as of 17:00 UTC
 *     (one hour pre-kickoff, as the engine would have seen it).
 *  3. A BigQuery-source attempt, so the credential blocker is printed from
 *     the code path itself, not asserted.
 *  4. Observed weather (ERA5 via Open-Meteo archive) for the same window,
 *     printed side by side with the forecast signal.
 *
 * Run:  npx tsx packages/ingestion-pipeline/scripts/verify-weathernext.ts
 * Exit code is non-zero if any sanity check fails.
 *
 * Licensing: WeatherNext experimental data — historic CC BY 4.0
 * (Google DeepMind), real-time under the GDM Real-Time Terms of Use.
 * Experimental — not an official warning source.
 */

import { performance } from "node:perf_hooks";

import { aggregateEnsembleWindow } from "../src/weathernext/aggregate.js";
import { buildWeatherNextSignal } from "../src/weathernext/signal.js";
import {
  BigQueryWeatherNextSource,
  OpenMeteoWeatherNextSource,
  weatherNext2InitBoundary,
} from "../src/weathernext/sources.js";
import { venueForTeam } from "../src/weathernext/venues.js";

const GAME = {
  gameId: "2026-w13-cin-at-cle",
  homeTeam: "CLE",
  awayTeam: "CIN",
  kickoffUtc: "2026-12-06T18:00:00.000Z",
};
const AS_OF_UTC = "2026-12-06T17:00:00.000Z"; // one hour pre-kickoff

interface Observed {
  meanWindMph: number;
  maxWindMph: number;
  totalPrecipMm: number;
  meanTempF: number;
  hours: number;
}

async function fetchObserved(lat: number, lon: number): Promise<Observed> {
  const url =
    `https://archive-api.open-meteo.com/v1/archive?latitude=${lat}&longitude=${lon}` +
    `&start_date=2026-12-06&end_date=2026-12-06&hourly=wind_speed_10m,temperature_2m,precipitation` +
    `&wind_speed_unit=mph&temperature_unit=fahrenheit&timezone=UTC`;
  const res = await fetch(url);
  if (!res.ok) throw new Error(`ERA5 archive HTTP ${res.status}`);
  const body = (await res.json()) as {
    hourly: {
      time: string[];
      wind_speed_10m: number[];
      temperature_2m: number[];
      precipitation: number[];
    };
  };
  const kickoffMs = new Date(GAME.kickoffUtc).getTime();
  const idx = body.hourly.time
    .map((t, i) => ({ t, i }))
    .filter(({ t }) => {
      const ms = new Date(t).getTime();
      return ms >= kickoffMs && ms < kickoffMs + 4 * 3_600_000;
    })
    .map(({ i }) => i);
  const pick = (arr: number[]): number[] => idx.map((i) => arr[i] as number);
  const winds = pick(body.hourly.wind_speed_10m);
  const temps = pick(body.hourly.temperature_2m);
  const precips = pick(body.hourly.precipitation);
  return {
    meanWindMph: winds.reduce((a, b) => a + b, 0) / winds.length,
    maxWindMph: Math.max(...winds),
    totalPrecipMm: precips.reduce((a, b) => a + b, 0),
    meanTempF: temps.reduce((a, b) => a + b, 0) / temps.length,
    hours: winds.length,
  };
}

async function main(): Promise<void> {
  const venue = venueForTeam(GAME.homeTeam);
  if (!venue) throw new Error(`no venue for ${GAME.homeTeam}`);
  console.log(`GAME       ${GAME.awayTeam} @ ${GAME.homeTeam} — ${venue.stadium} (${venue.roof})`);
  console.log(`KICKOFF    ${GAME.kickoffUtc}   evaluated as of ${AS_OF_UTC}`);

  // 1) WeatherNext ensemble pull (Open-Meteo WN2 feed, past-days archive).
  const source = new OpenMeteoWeatherNextSource({ pastDays: 3 });
  const initTimeUtc = weatherNext2InitBoundary(AS_OF_UTC);
  const window = {
    startUtc: GAME.kickoffUtc,
    endUtc: new Date(new Date(GAME.kickoffUtc).getTime() + 3 * 3_600_000).toISOString(),
  };
  const t0 = performance.now();
  const forecasts = await source.fetchBatch(initTimeUtc, [venue], window);
  const pullMs = performance.now() - t0;
  const forecast = forecasts.get(GAME.homeTeam);
  if (!forecast) throw new Error("source returned no forecast for CLE");
  console.log(
    `FORECAST   source=${forecast.sourceId} init=${forecast.initTimeUtc} (approximate=${forecast.initTimeApproximate}) members=${forecast.memberCount} pull=${pullMs.toFixed(0)}ms`,
  );

  // 2) Aggregate + signal through the production code path.
  const t1 = performance.now();
  const agg = aggregateEnsembleWindow(forecast, GAME.kickoffUtc);
  const signal = buildWeatherNextSignal({
    game: GAME,
    venue,
    forecast,
    nowUtc: AS_OF_UTC,
  });
  const aggMs = performance.now() - t1;
  console.log(`AGGREGATE  ${aggMs.toFixed(1)}ms over ${agg.memberCount} members x 4 window hours`);
  if (signal.status !== "ok" || !signal.windMph) {
    throw new Error(`signal not ok: ${signal.status} — ${signal.reason}`);
  }

  // 3) BigQuery (WeatherNext Gen, the granted dataset): report the blocker.
  try {
    const bq = new BigQueryWeatherNextSource();
    const latest = await bq.latestInitTime(new Date().toISOString());
    console.log(`BIGQUERY   WeatherNext Gen reachable — latest init ${latest}`);
  } catch (err) {
    console.log(`BIGQUERY   blocked: ${err instanceof Error ? err.message : String(err)}`);
  }

  // 4) Observed (ERA5) and the side-by-side.
  const obs = await fetchObserved(venue.lat, venue.lon);
  const f = (x: number | null | undefined, digits = 1): string =>
    x === null || x === undefined ? "n/a" : x.toFixed(digits);
  console.log("");
  console.log("FORECAST SIGNAL vs OBSERVED (ERA5), game window 18:00-21:00 UTC");
  console.log(`  wind mean        forecast ${f(signal.windMph.mean)} mph (p10 ${f(signal.windMph.p10)}, p50 ${f(signal.windMph.p50)}, p90 ${f(signal.windMph.p90)}, spread ${f(signal.windMph.spread)})   observed mean ${f(obs.meanWindMph)} mph, max ${f(obs.maxWindMph)} mph`);
  console.log(`  P(wind >= 15)    forecast ${f(signal.probWindGe15, 2)}`);
  console.log(`  P(wind >= 20)    forecast ${f(signal.probWindGe20, 2)}`);
  console.log(`  precipitation    forecast P(precip) ${f(signal.probPrecip, 2)}, mean accum ${f(signal.precipAccumMeanMm, 2)} mm   observed total ${f(obs.totalPrecipMm, 2)} mm over ${obs.hours}h`);
  console.log(`  temperature      forecast mean ${f(signal.tempMeanF)} F (range ${f(signal.tempMinF)}-${f(signal.tempMaxF)})   observed mean ${f(obs.meanTempF)} F`);
  console.log(`  humidity         forecast mean ${f(signal.humidityMeanPct, 0)}%`);
  console.log(`  confidence       ${signal.confidence}   roofGate=${signal.roofGate}`);

  // Sanity checks: a windy, wet game must not come back calm or dry.
  const checks: { name: string; pass: boolean }[] = [
    { name: "forecast wind p50 >= 12 mph (not calm)", pass: signal.windMph.p50 >= 12 },
    { name: "P(wind >= 15) >= 0.40", pass: (signal.probWindGe15 ?? 0) >= 0.4 },
    {
      name: "forecast wind mean within 8 mph of observed mean",
      pass: Math.abs(signal.windMph.mean - obs.meanWindMph) <= 8,
    },
    { name: "P(precip) >= 0.50 (observed rain every window hour)", pass: (signal.probPrecip ?? 0) >= 0.5 },
  ];
  console.log("");
  let failed = 0;
  for (const c of checks) {
    console.log(`  [${c.pass ? "PASS" : "FAIL"}] ${c.name}`);
    if (!c.pass) failed += 1;
  }
  if (failed > 0) {
    console.error(`\n${failed} sanity check(s) failed`);
    process.exit(1);
  }
  console.log("\nAll sanity checks passed.");
}

main().catch((err: unknown) => {
  console.error(`verification failed: ${err instanceof Error ? err.message : String(err)}`);
  process.exit(1);
});
