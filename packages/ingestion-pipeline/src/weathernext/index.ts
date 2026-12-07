/**
 * WeatherNext ingestion for the GSE engine.
 *
 * Pipeline, sources, aggregation, signal construction, cache, and the
 * evidence-spine adapter. Entry points:
 *  - runWeatherNextPipeline (pipeline.ts) — the schedulable batch job
 *  - loadWeatherNextLayer (../evidence-loaders/weathernext.ts) — engine wiring
 *  - scripts/verify-weathernext.ts — historic end-to-end verification
 *
 * Docs: docs/WEATHERNEXT_INGESTION.md
 * Licensing: WeatherNext experimental data — historic CC BY 4.0
 * (Google DeepMind), real-time under the GDM Real-Time Weather Forecasting
 * Experimental Data Terms of Use. Not an official warning source.
 */

export * from "./venues.js";
export * from "./types.js";
export * from "./aggregate.js";
export * from "./signal.js";
export * from "./sources.js";
export * from "./cache.js";
export * from "./pipeline.js";
export * from "./evidence.js";
