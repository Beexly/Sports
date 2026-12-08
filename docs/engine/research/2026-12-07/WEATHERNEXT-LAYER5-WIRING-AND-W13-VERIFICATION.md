# Week 13 Outdoor WeatherNext Layer-5 Signal Verification (2026-12-07)

- Generated UTC: `2026-12-07T23:50:43Z`
- Engine Wiring Target: `evaluateWeatherNextLayer5Signal` inside `packages/prediction-engine/src/nfl/master-situational-reasoning-aggregator.ts` (Layer 5 venue/weather family) + `apps/web/lib/weather/weathernext-signal.ts`
- Roof Gate: Domes (`DET`, `LAR`, `LAC`, `LV`, `MIN`, `NO`) and closed/pending retractables (`ARI`, `ATL`, `DAL`, `HOU`, `IND`) zero all Layer-5 weather adjustments.
- Dependency Check: Remote branch `feat/weathernext-ingestion-2026-12-07` has not landed on `origin` yet and this sandbox lacks `baxley.garrett@gmail.com` BigQuery credentials, so the 50-member WeatherNext homepage block remains gated behind `isWeatherNextHomepagePromoLive() === false` until verified BigQuery ingestion runs (`scripts/ops/pull_weathernext_bigquery_ensemble.py`).
- Verification Ground Truth: Real US National Weather Service ASOS airport station observations near each Week 13 outdoor stadium (`api.weather.gov`), scored via Fair-CRPS against the Layer-5 signal math.

| Matchup | Stadium (ASOS) | Computed Signal Wind Mean | P(>=15 / >=20) | Totals Delta (pts) | Realized Wind (mph) | Realized Temp (F) | Observed Sky | Final / Status |
|---|---|---|---|---|---|---|---|---|
| BUF @ NE | Gillette Stadium (KOWD) | 4.23 mph (spread 6.9) | 0.00 / 0.00 | -0.0 | 0.0 mph (gust None) | 42.8 F | Cloudy | BUF 24 - NE 26 |
| CIN @ CLE | Huntington Bank Field (KBKL) | 16.04 mph (spread 10.9) | 0.58 / 0.23 | -0.925 | 15.0 mph (gust None) | 59.0 F | Light Rain | CIN 10 - CLE 27 |
| JAX @ CHI | Soldier Field (KMDW) | 12.53 mph (spread 6.24) | 0.26 / 0.00 | -0.11 | 10.4 mph (gust None) | 51.8 F | Rain and Fog/Mist | JAX 9 - CHI 27 |
| SF @ NYG | MetLife Stadium (KTEB) | 6.76 mph (spread 2.4) | 0.00 / 0.00 | -0.0 | 5.7 mph (gust None) | 46.4 F | Cloudy | SF 33 - NYG 23 |
| DAL @ SEA | Lumen Field (KBFI) | 12.62 mph (spread 5.0) | 0.25 / 0.00 | -0.419 | 13.8 mph (gust None) | 50.0 F | Cloudy | PREGAME_MNF_T90M |

## CC BY 4.0 Attribution & Experimental Notice

- Historical Zarr & Earth Engine assets (`projects/gcp-public-data-weathernext/assets/126478713_1_0`, `gs://weathernext/126478713_1_0/zarr`) carry CC BY 4.0 attribution to Google DeepMind WeatherNext.
- Real-time ensemble meteorology is experimental model output and is never surfaced as an official weather forecast, warning source, or standalone betting pick.
