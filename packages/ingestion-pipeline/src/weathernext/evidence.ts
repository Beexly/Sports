/**
 * WeatherNext → evidence-spine adapter.
 *
 * The engine's contract (packages/prediction-engine/src/evidence/types.ts):
 * a value that was not obtained is MISSING with a reason, never a default.
 * This adapter is the only door between WeatherNext signals and the engine:
 *  - status "ok"     -> DERIVED evidence (computed from a measured ensemble)
 *  - status "stale"  -> MISSING, with the init time in the reason
 *  - status "missing"-> MISSING, with the reason
 * So a stale or failed WeatherNext pull degrades the bundle to
 * no-weather-signal, exactly like the NWS loader's neutral-fallback rule.
 *
 * Licensing: see types.ts — experimental data, CC BY 4.0 (historic) /
 * GDM Real-Time Terms of Use (real-time). Not a warning source.
 */

import type { Evidence } from "@sports/prediction-engine/src/evidence/types.js";
import { derived, missing } from "@sports/prediction-engine/src/evidence/types.js";

import type { WeatherNextSignal } from "./types.js";

export function weatherNextEvidence(signal: WeatherNextSignal): Evidence<WeatherNextSignal> {
  const source = signal.sourceId ?? "weathernext";
  if (signal.status === "ok") {
    const note =
      signal.roofGate === "zeroed_dome"
        ? "dome venue: outdoor weather zeroed, climate-controlled"
        : signal.roofGate === "retractable_unconfirmed"
          ? `retractable roof, report pending; wind p50 ${signal.windMph?.p50.toFixed(1)} mph, spread ${signal.windMph?.spread.toFixed(1)} mph, confidence ${signal.confidence}`
          : `wind p50 ${signal.windMph?.p50.toFixed(1)} mph, spread ${signal.windMph?.spread.toFixed(1)} mph, P(wind>=15) ${signal.probWindGe15?.toFixed(2)}, confidence ${signal.confidence}; ${signal.attribution}`;
    return derived(signal, source, signal.forecastInitTimeUtc ?? signal.generatedAtUtc, note);
  }
  return missing(
    `WeatherNext ${signal.status}: ${signal.reason ?? "no reason recorded"}${
      signal.forecastInitTimeUtc ? ` (init ${signal.forecastInitTimeUtc})` : ""
    }`,
    source,
    signal.generatedAtUtc,
  );
}
