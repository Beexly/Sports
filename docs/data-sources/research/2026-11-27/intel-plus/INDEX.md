# Index - every artefact, what it is, and whether it runs

Complete map of the bundle. Status column is honest: **RUNS** = executes here today, **ARTEFACT** = captured
output or reference text, **BLOCKED** = cannot run from this box and the reason is documented.

## Documents

| doc | what it establishes | status |
|---|---|---|
| `LINE_MANUFACTURE.md` | how lines are built: fair -> hold -> skew -> limit; measured constants, 0.500 half derivation, movement base rate | ARTEFACT |
| `ENGINES_PATENTS.md` | DK simulation-based SGP pricing (claim text), capture-device live pipeline | ARTEFACT |
| `WORKFLOW.md` | the 8-stage pipeline with a pass condition per stage | ARTEFACT |
| `DATA_TRAINING.md` | corpus sources, label provenance, leakage rules, gaps | ARTEFACT |
| `MODEL_BASELINE.md` | first model numbers and the negative money-gap finding | ARTEFACT |
| `DFS.md` | DFS API surface, optimiser, ownership inference | ARTEFACT |
| `GSE_FIXES.md` | live GSE findings + patches (S7 fixed, S1/S2/S4 patched on `feat/offer-economics` PR `#1311`) | ARTEFACT |
| `ENDPOINTS.md` | per-book endpoints, headers, cookies, rate limits | ARTEFACT |
| `UNDERDOG_BREAK.md` | the pick-em session break and `/v1/over_under_lines` | ARTEFACT |
| `PROPS.md`, `PROPS_HOLDOUT.md` | prop pricing, holdouts, market-beating result | ARTEFACT |
| `LEADLAG.md` | nine approaches, 0 pairs, named fixes | ARTEFACT |
| `SETTLEMENT.md`, `SETTLEMENT_GAMEABILITY.md` | 560-series settlement audit and gameability ranking | ARTEFACT |
| `PUBLIC_BETTING.md` | ticket-minus-money gap distribution over 42 dates | ARTEFACT |
| `STEAM.md`, `TRAVEL_REST.md`, `REFEREE.md`, `WEATHER.md`, `NEWS_IMPACT.md` | movement, rest, officiating, weather, news | ARTEFACT |
| `RULES.md`, `TAX.md`, `PAYMENTS.md`, `MONEY.md`, `REVENUE.md`, `PROMO_ARB.md`, `CASHOUT` | regulation, take, money movement, promo EV | ARTEFACT |
| `SEO.md`, `COMMUNITIES.md`, `ADS.md`, `NON_SPORTS.md`, `POSTGRES.md` | acquisition surface, non-sport markets, mirror schema | ARTEFACT |
| `CALIBRATION_DECISION.md` | 6x6 sweep, best 0.889/1.000/0.941, overfit warning | ARTEFACT |
| `AUDIT_AGENT.md` | Part 1 falsifiable audit + TASK-108 pre-code suite findings + Part 2/3 verification | ARTEFACT |
| `patents/*.txt` | verbatim claim and description text | ARTEFACT |

## Engines

| engine | purpose | status |
|---|---|---|
| `pinnacle.py`, `pinnacle_periods.py`, `pinnacle_snapshot_loop.py` | sharp book prices, de-vigged fair, period capture, 60 s `>=6`-snapshot movement loop | RUNS |
| `ladders.py`, `ladder_cdf.py` | Kalshi/Polymarket depth -> CDF | RUNS |
| `tape.py` | 5 s poller into `tape.db` | RUNS |
| `manufacture.py` | reproduce fair -> hold -> skew (`n >= 200` + 95% CI), report error | RUNS |
| `dataset.py` | labelled corpus builder (result labels, `"push"` class, leakage rules) | RUNS |
| `kalshi_periods.py` | settled period/prop labels (`1H`, `1Q-4Q`, `1I`, `F5`) + price paths | RUNS |
| `parlay_corr.py` | realised joint vs independence per leg pair | RUNS |
| `model_baseline.py` | logistic baseline scored against de-vigged market (`0.0019` Brier delta) | RUNS |
| `dfs.py`, `dfs_metrics.py`, `dk_draftables.py`, `dk_ownership.py` | unblocked DK pool fetch (`www.draftkings.com`), DFS optimiser, tournament portfolio, post-lock ownership CSV parser | RUNS |
| `move_detect_v2.py` | steam detection + calibration | RUNS |
| `arb.py`, `caesars_break.py`, `lip_optimize.py`, `poly_rebate_optimize.py` | edge scanners | RUNS |
| `waf_bypass.py` | per-book working invocation | RUNS |
| `actionnetwork.py`, `an_periods.py` | public splits capture (pro + FBS/D1 college + soccer) | RUNS |
| `betus.py`, `underdog_pickem.py` | server-rendered and session books | RUNS |
| `props_holdout.py`, `props_model_v2.py` | prop holdout and model | RUNS |
| `rules_expand.py`, `settlement_audit.py`, `public_betting_divergence.py`, `travel_rest.py`, `referee_bias.py`, `news_impact.py`, `weather_impact.py`, `corr_model.py`, `steam.py`, `ext_sources.py`, `promo_arb.py`, `non_sports_ladders.py`, `settlement_source_gameability.py` | analysis engines | RUNS |
| `surface_scan.py`/`surfaces_scan.py`, `seo_scan.py`, `pg_load.py` | surface and mirror tooling | RUNS |

## Data

| table / file | rows | note |
|---|---|---|
| `odds.db:splits` | 151,105+ (`112,799` initial snapshot) | 42+ dates, 12 books (`nfl`, `ncaaf`, `nba`, `ncaab`, `nhl`, `soccer`) |
| `odds.db:pin_periods` / `pin_hist` | 7,618+ / 57,090+ (`53,556` initial + `3,534` clean main-line loop) | sharp fair + `pin_movement_summary.json` (`574` series `>= 6` snapshots) |
| `odds.db:period_train` / `period_train_summary.json` | 6,491 (`191` series; all `6,491` rows in `period_train.jsonl`) | settled period/prop labels (`1H`, `1Q-4Q`, `1I`/`F5`) with non-null `close_ts` |
| `odds.db:underdog_props` | 11,935 | priced lines |
| `ladders.db:ladder` | 286,010 | depth, both venues |
| `tape.db:tape` | 2.29 M | 5 s capture |
| `train_devig.jsonl` (`train.jsonl`) | 3,508 (`8a2dc66cd`) -> 6,504 (`origin/intel/2026-11-27-plus`) | two-way de-vigged fair (`4.92%` initial / `4.78%` expanded median hold) |
| `crossbook_edges.csv` | 534 | Law-1 US soft-book prices vs Pinnacle (`book_id='15'`) fair (`<= 12%` pregame bound) |
| `fixtures/draftables_20261128.json` | 399 | live NFL Week 12 (`DraftGroupId 157066`) active pool (`81` `OUT`/`IR` excluded) |
| `hold.csv`, `surfaces.csv`, `parlay_corr.csv`, `periods_pin.csv`, `skew_fit_summary.json` | - | derived tables & OLS CI summary |

## Tests

`tests/test_{books,brief_audit,dataset_and_periods,dfs,dfs_metrics,dk_and_snapshot,ladders,leadlag_fixed,movement,props,surfaces}.py` - all 11 suites pass offline, no network required.
