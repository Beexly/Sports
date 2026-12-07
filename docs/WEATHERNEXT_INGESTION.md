# WeatherNext Ingestion — GSE Engine Weather Layer

**Status:** landed Dec 7, 2026 on `feat/weathernext-ingestion-2026-12-07`.
Module: `packages/ingestion-pipeline/src/weathernext/`
Engine wiring: `packages/ingestion-pipeline/src/evidence-loaders/weathernext.ts`
Scripts: `packages/ingestion-pipeline/scripts/run-weathernext.ts` (job),
`packages/ingestion-pipeline/scripts/verify-weathernext.ts` (verification).

## What this is

Google DeepMind **WeatherNext** ensemble forecasts, ingested as a typed
weather signal for the engine's reasoning — weekly cycle **layer 5
(venues / weather / refs)**. The signal informs reasoning about totals,
passing, and kicking. It is an input to reasoning, **never a standalone
pick generator**, and in the evidence bundle it enters as an
INGEST-EVERYTHING extended layer at emission weight 0, beside NGS and the
premise catalog.

Garrett's WeatherNext data access was **accepted Dec 7, 2026** (WeatherNext
team email, 4:17 PM CT) for the email address on the data access request
form. Access is tied to that Google account.

## Data sources

| Source | Dataset | Members | Role |
|---|---|---|---|
| BigQuery | WeatherNext **Gen** published tables (grant-gated) | 50 | **Primary** |
| Earth Engine | `projects/gcp-public-data-weathernext/assets/126478713_1_0` | 50 | Drop-in alternate |
| GCS (raw) | `gs://weathernext/126478713_1_0/zarr` (2020–present) | 50 | Archive of record |
| Open-Meteo | WeatherNext **2** ensemble (`google_weathernext2_ensemble`) | 64 | Interim feed + verification |

One interface (`WeatherNextSource`), three implementations in
`sources.ts`. `createDefaultSource()` picks BigQuery when
`WEATHERNEXT_BQ_TABLE` is set, Earth Engine when `WEATHERNEXT_EE_PROXY_URL`
is set, otherwise Open-Meteo. **Every signal records its `sourceId`**, so a
WeatherNext 2 signal is never mistaken for a Gen signal downstream.

Real-time vs historic: forecasts initialized ≤48h ago are *real-time* data;
older initializations are *historic*.

## Licensing (read before any external use)

- **Historic** WeatherNext experimental data: **CC BY 4.0**. Attribution
  required — every signal carries the attribution string
  (`WEATHERNEXT_ATTRIBUTION` in `types.ts`).
- **Real-time** experimental data: **GDM Real-Time Weather Forecasting
  Experimental Data Terms of Use**.
- WeatherNext is **experimental research data. It is never an official
  weather warning source** and must never be presented as one, in any
  surface, internal or public.

## The signal

`WeatherNextSignal` (types.ts), built per game from the ensemble over the
**game window** (kickoff hour + 3 hours):

- **Wind**: full distribution across members of each member's
  hour-weighted window mean — mean, p10/p25/p50/p75/p90, spread (p90−p10) —
  plus the peak-wind distribution, **P(wind ≥ 15 mph)** and
  **P(wind ≥ 20 mph)** read directly off the members.
- **Precipitation**: P(precip) = share of members accumulating ≥ 0.25 mm in
  the window; ensemble-mean and p90 accumulation.
- **Temperature** mean/min/max, **humidity** mean (null when the source
  does not carry it — e.g. Open-Meteo's derived humidity is absent from
  archived WN2 runs; null, never substituted).
- **Uncertainty is explicit**: percentiles + spread + member count +
  a confidence grade derived from the wind spread (≤6 mph high, ≤11
  moderate, else low; small ensembles and pending roof reports downgrade).
- **Hour weighting**: kickoff hour weighs most — weights
  `[1.0, 0.85, 0.7, 0.55]` across the window.

### Roof gating

- **Dome** (DET, LV, MIN, NO, LAC, LAR): outdoor fields zeroed, temperature
  nulled (climate-controlled is not a measurement), `roofGate:
  "zeroed_dome"`.
- **Retractable** (ARI, ATL, DAL, HOU, IND): numbers carried but flagged
  `roofGate: "retractable_unconfirmed"`, `roofReportPending: true`,
  confidence downgraded — until a roof report confirms open/closed, the
  signal says it does not know.
- **Open** (21 venues): `roofGate: "none"`.
Venue coordinates + roof types for all 32 stadiums: `venues.ts`
(coordinates agree with `packages/data-ingestion/src/nws-weather-client.ts`).

### Failure contract (hard rule)

A failed, incomplete, or stale pull produces a signal with
`status: "missing"` or `"stale"`, the reason, the forecast init time — and
**no numbers**. Stale = init older than 12h at build time (configurable) or
initialized after kickoff. The evidence adapter maps stale/missing to
`Evidence` MISSING, so the engine degrades to *no weather signal*. Old
numbers are never silently reused, and no neutral baseline is ever
substituted (the same rule the NWS loader enforces).

## The pipeline (operational)

`runWeatherNextPipeline` (pipeline.ts) is the repeatable job:

1. Ask the source for its latest init.
2. Serve the whole slate from the **init-keyed cache** if that cycle was
   already pulled (in-memory + optional JSON disk cache,
   `WEATHERNEXT_CACHE_DIR`); otherwise make **one batched pull** for every
   venue on the slate — BigQuery: a single query joining all venue grid
   cells; Open-Meteo: a single multi-location request.
3. Build one signal per game. The job never throws for a per-game problem.

Aggregation is a single pass over members × window hours (measured:
**1.5 ms** for 64 members × 4 hours).

**Scheduling:** run ahead of the weekly cycle's layer-5 pass and again on
game day, e.g. cron/systemd:

```
npx tsx packages/ingestion-pipeline/scripts/run-weathernext.ts slate-games.json
```

`slate-games.json`: `[{ "gameId", "homeTeam", "kickoffUtc" }, ...]`.
Signals print as JSON on stdout. Exit code is 0 whenever the run completed
— missing/stale signals are data, not job failures.

### Environment

| Variable | Purpose |
|---|---|
| `WEATHERNEXT_BQ_TABLE` | WeatherNext Gen BigQuery table (`project.dataset.table`) — enables the primary source |
| `WEATHERNEXT_BQ_ACCESS_TOKEN` | Bearer token for BigQuery, **or** |
| `GOOGLE_APPLICATION_CREDENTIALS` | Service-account key file (OAuth exchange implemented in `sources.ts`) |
| `WEATHERNEXT_GCP_PROJECT` | Billing/quota project, default `galaxysportsedge` |
| `WEATHERNEXT_BQ_COLUMNS` | JSON column-name overrides if the live table's schema differs from `DEFAULT_BQ_COLUMNS` |
| `WEATHERNEXT_BQ_MAX_BYTES_BILLED` | Query cost cap, default 1 GB |
| `WEATHERNEXT_EE_PROXY_URL` | Earth Engine proxy endpoint (alternate source) |
| `WEATHERNEXT_CACHE_DIR` | Disk forecast cache directory |

Credentials come from the environment only. Nothing is hardcoded; no
credential value is printed or logged.

### Data volume & cost (expected)

- **BigQuery**: one query per cycle, filtered to one init, the union game
  window, and ≤16 venue grid cells × 50 members × ≤8 native (6h) steps ≈
  **≤64k rows scanned per cycle** if the table is partitioned/clustered by
  init time (confirm at first credentialed run). `maximumBytesBilled`
  defaults to 1 GB ≈ **$0.006/cycle** at on-demand pricing — the cap, not
  an estimate of actual scan. Pass per-day slates: the query window is the
  union across the games given, so a whole week in one call widens the scan.
- **Open-Meteo**: one request per cycle for all venues (~0.1 MB per
  venue for a 3-day window; a 16-venue cycle is a few MB). Free for
  non-commercial use under Open-Meteo's terms — another reason production
  runs on the granted BigQuery dataset, not this feed.
- **Earth Engine**: point reductions at ≤16 cells — negligible compute.

## Verification (ran Dec 7, 2026)

```
npx tsx packages/ingestion-pipeline/scripts/verify-weathernext.ts
```

Game: **Cincinnati @ Cleveland, Week 13, Dec 6 2026, 18:00 UTC**,
Huntington Bank Field. Signal evaluated as of 17:00 UTC (pregame), from
the WeatherNext 2 ensemble (64 members, init 2026-12-06 12:00 UTC,
approximate), observed = ERA5 reanalysis for the same window:

| Quantity | Forecast signal | Observed (ERA5) |
|---|---|---|
| Wind mean | 16.4 mph (p10 15.0 / p50 16.4 / p90 17.7, spread 2.7) | 18.6 mph, max 23.0 |
| P(wind ≥ 15) | 0.89 | — |
| P(wind ≥ 20) | 0.00 | — |
| Precipitation | P = 1.00, mean accum 4.75 mm | 3.30 mm over 4h (rain every hour) |
| Temperature | mean 60.0 °F (56.9–62.9) | mean 56.8 °F |
| Humidity | n/a (not carried in archived WN2 runs) | — |

Sanity checks — **all passed**: wind p50 ≥ 12 mph (a windy game did not
come back calm), P(wind ≥ 15) ≥ 0.40, forecast wind mean within 8 mph of
observed (actual gap 2.2 mph), P(precip) ≥ 0.50. Pull took 4.3 s (network);
aggregation 1.5 ms. Forecast ran ~3 °F warm and ~1.5 mm wet vs ERA5 — noted,
not hidden.

Pipeline CLI proof (same day, 3 demo games, Open-Meteo source): run 1 =
**1 batch pull**, all signals `ok`, DET correctly `zeroed_dome`; run 2 =
**cache hit, 0 pulls**.

Unit tests (`weathernext.test.ts`, 16 tests): hand-computed aggregation
fixture (means/percentiles/threshold shares to 3 decimals), coverage
refusal, dome zeroing, retractable flag + confidence downgrade, staleness
(21h-old init refused, init attached), failed-pull MISSING, init-after-
kickoff rejection, venue table (32 teams; 21 open / 6 dome / 5
retractable), 6h→1h resampling, pipeline batching (1 pull per cycle),
cache reuse, and failure degradation without throwing.

### The one open item: WeatherNext Gen on BigQuery

The verification above runs on WeatherNext **2** via Open-Meteo because
this build environment holds **no credential on the WeatherNext allowlist**
— the grant is tied to Garrett's Google account, and the GCS bucket denies
anonymous access (verified: HTTP 401 on `storage.objects.list`). The
BigQuery code path prints this blocker itself when run unconfigured.

To finish the Gen cutover (one credentialed session):
1. In BigQuery under the allowlisted account, locate the WeatherNext Gen
   table and confirm its name + column names against `DEFAULT_BQ_COLUMNS`.
2. Set `WEATHERNEXT_BQ_TABLE` (+ a credential per the table above) in the
   job environment; override columns via `WEATHERNEXT_BQ_COLUMNS` if needed.
3. Re-run the verification with the BigQuery source and compare against
   the WN2 numbers above.

## Integration into the engine

- `evidence-loaders/index.ts` (`buildBundle`): the WeatherNext layer is
  loaded with the other INGEST-EVERYTHING layers and lands in
  `bundle.extendedLayers.weathernext`; `buildReasoningTrace` lists it
  automatically (status REAL/DERIVED/MISSING, emission weight 0).
- The primary NWS `weather` evidence is unchanged. Promotion of the
  WeatherNext layer from the trace into probability inputs is a separate,
  gated decision — the same path every ingested layer takes.
- Known approximations: BigQuery/EE precipitation is a step accumulation
  spread evenly across the step's hours (totals preserved); Open-Meteo
  init times are run-boundary estimates (`initTimeApproximate: true`);
  grid-cell values are the venue's 0.25° cell, not a stadium micro-forecast.
