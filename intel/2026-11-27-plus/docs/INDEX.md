# Index — every artefact, what it is, and whether it runs

Complete map of the bundle. Status column is honest: **RUNS** = executes here today, **ARTEFACT** = captured
output or reference text, **BLOCKED** = cannot run from this box and the reason is documented.

## Documents

| doc | what it establishes | status |
|---|---|---|
| `LINE_MANUFACTURE.md` | how lines are built: fair → hold → skew → limit; measured constants, 0.500 half derivation, movement base rate | ARTEFACT |
| `ENGINES_PATENTS.md` | DK simulation-based SGP pricing (claim text), capture-device live pipeline | ARTEFACT |
| `WORKFLOW.md` | the 8-stage pipeline with a pass condition per stage | ARTEFACT |
| `DATA_TRAINING.md` | corpus sources, label provenance, leakage rules, gaps | ARTEFACT |
| `MODEL_BASELINE.md` | first model numbers and the negative money-gap finding | ARTEFACT |
| `DFS.md` | DFS API surface, optimiser, ownership inference | ARTEFACT |
| `GSE_FIXES.md` | live GSE findings + patches (S7 fixed, S1/S2/S4 open) | ARTEFACT |
| `ENDPOINTS.md` | per-book endpoints, headers, cookies, rate limits | ARTEFACT |
| `UNDERDOG_BREAK.md` | the pick-em session break and `/v1/over_under_lines` | ARTEFACT |
| `PROPS.md`, `PROPS_HOLDOUT.md` | prop pricing, holdouts, market-beating result | ARTEFACT |
| `LEADLAG.md` | nine approaches, 0 pairs, named fixes | ARTEFACT |
| `SETTLEMENT.md`, `SETTLEMENT_GAMEABILITY.md` | 560-series settlement audit and gameability ranking | ARTEFACT |
| `PUBLIC_BETTING.md` | ticket-minus-money gap distribution over 42 dates | ARTEFACT |
| `STEAM.md`, `TRAVEL_REST.md`, `REFEREE.md`, `WEATHER.md`, `NEWS_IMPACT.md` | movement, rest, officiating, weather, news | ARTEFACT |
| `RULES.md`, `TAX.md`, `PAYMENTS.md`, `MONEY.md`, `REVENUE.md`, `PROMO_ARB.md`, `CASHOUT` | regulation, take, money movement, promo EV | ARTEFACT |
| `SEO.md`, `COMMUNITIES.md`, `ADS.md`, `NON_SPORTS.md`, `POSTGRES.md` | acquisition surface, non-sport markets, mirror schema | ARTEFACT |
| `CALIBRATION_DECISION.md` | 6×6 sweep, best 0.889/1.000/0.941, overfit warning | ARTEFACT |
| `patents/*.txt` | verbatim claim and description text | ARTEFACT |

## Engines

| engine | purpose | status |
|---|---|---|
| `pinnacle.py`, `pinnacle_periods.py` | sharp book prices, de-vigged fair, period capture | RUNS |
| `ladders.py`, `ladder_cdf.py` | Kalshi/Polymarket depth → CDF | RUNS |
| `tape.py` | 5 s poller into `tape.db` | RUNS |
| `manufacture.py` | reproduce fair → hold → skew, report error | RUNS |
| `dataset.py` | labelled corpus builder (result labels, leakage rules) | RUNS |
| `kalshi_periods.py` | settled period/prop labels + price paths | RUNS |
| `parlay_corr.py` | realised joint vs independence per leg pair | RUNS |
| `model_baseline.py` | logistic baseline scored against the market | RUNS |
| `dfs.py` | DFS optimiser, ranked leverage, exposure cap | RUNS |
| `dfs_metrics.py` | ceilings, duplication, portfolio spread | RUNS |
| `playerprops.py` | nine-book prop capture + per-book softness | RUNS |
| `props_scan.py` | calibrated prop edge list, any league | RUNS |
| `prop_calib.py` | prop reliability, ECE, Platt fit | RUNS |
| `prop_price.py` | apply the prop correction to a price | RUNS |
| `distmodel.py`, `games.py` | rate-based pricing from harvested scores | RUNS |
| `fuse.py` | per-sport model/market fusion, validated settings | RUNS |
| `model_v2.py`, `model_permarket.py`, `model_persport.py` | richer features, per-markets, per-sport | RUNS |
| `backtest.py`, `folds.py`, `staking.py`, `ruin.py` | money tests: ROI, stability, sizing, ruin | RUNS |
| `clv.py`, `clv_loop.py` | closing-line value, scheduled | RUNS |
| `pipeline.py` | one entry point, run manifest, per-stage exit codes | RUNS |
| `offers.py`, `customers.py`, `opens.py`, `bettingpros.py` | promos, install base, opens, external models | RUNS |
| `move_detect_v2.py` | steam detection + calibration | RUNS |
| `arb.py`, `caesars_break.py`, `lip_optimize.py`, `poly_rebate_optimize.py` | edge scanners | RUNS |
| `waf_bypass.py` | per-book working invocation | RUNS |
| `actionnetwork.py`, `an_periods.py` | public splits capture | RUNS |
| `betus.py`, `underdog_pickem.py` | server-rendered and session books | RUNS |
| `props_holdout.py`, `props_model_v2.py` | prop holdout and model | RUNS |
| `rules_expand.py`, `settlement_audit.py`, `public_betting_divergence.py`, `travel_rest.py`, `referee_bias.py`, `news_impact.py`, `weather_impact.py`, `corr_model.py`, `steam.py`, `ext_sources.py`, `promo_arb.py`, `non_sports_ladders.py`, `settlement_source_gameability.py` | analysis engines | RUNS |
| `surface_scan.py`/`surfaces_scan.py`, `seo_scan.py`, `pg_load.py` | surface and mirror tooling | RUNS |
| DK `draftables` listener | player pool via page state | BLOCKED (CORS to bare fetch) |

## Data

| table / file | rows | note |
|---|---|---|
| `odds.db:splits` | 111,954 | 42 dates, 12 books |
| `odds.db:pin_periods` / `pin_hist` | 7,618 / 53,556 | sharp fair, 250 snapshots |
| `odds.db:period_train` | growing | settled period/prop labels |
| `odds.db:underdog_props` | 11,935 | priced lines |
| `ladders.db:ladder` | 286,010 | depth, both venues |
| `tape.db:tape` | 2.29 M | 5 s capture |
| `train.jsonl` | 3,474 | labelled, balance reported |
| `hold.csv`, `surfaces.csv`, `parlay_corr.csv`, `periods_pin.csv` | — | derived tables |

## Tests

`tests/test_{books,dfs,ladders,movement,props,surfaces,fixtures}.py` — all pass, no network required.

- `SESSION_LOG_2026-11-27.md` — verbatim session transcript, raw evidence for every claim in this bundle.
