# Phase 0 - audit of `intel/2026-11-27-plus` as it actually stands

Scored from the branch and from disk at 2026-11-27 20:55Z. Numbers are `SELECT COUNT(*)`, `ls`, and test
runs - not impressions.

## Measured state

| artefact | actual | target | verdict |
|---|---|---|---|
| `engines/ladders.db` | 116,922 rows, Kalshi only, NFL/NBA/NHL, no MLB fixtures (off-season) | 1,000,000+ | **12 % - one bounded run** |
| `engines/tape.db` | 8,212 rows, 400 markets, 4-5 s, single venue at a time | 10,000,000+ | **0.08 % - poller only just started** |
| `engines/odds.db` | 254 rows, BetUS only | 100,000+ | **0.25 %** |
| `engines/rules.db` | 144 rules, 6 books | 3,000+ | **4.8 %** |
| engines on disk | 22 | 18 required + 5 Phase 9 | count met, coverage not |
| test suites | 4, 51 tests, all pass | test per engine | partial |
| documents | 12 (AUDIT, FINDINGS, BACKLOG, ENDPOINTS, SETTLEMENT, PROPS, FUNNELS, UX, cashout, sources, README, EXECUTIVE_SUMMARY) | 12 named | AUDIT_PLUS, RULES, CALIBRATION_DECISION, LEADLAG, TAX, PAYMENTS, STATUS missing |
| data tables missing entirely | steam.db, ads.db, surfaces.csv, features.csv, hold.csv (as target), influencers.csv, communities.csv, seo.csv, latency.csv, gse_surfaces.csv, gse_quality.csv | - | 11 of 20 absent |
| live grade | **not written** - DEN@PIT in progress, PIT 14-2 at 20:52Z | required | open |
| repro output | committed 20:10Z, 2 fixed / 5 present | re-run each run | done, needs a fresh run |
| PR | #1310 open, 65 files verified | - | open |

## Scores (0-10)

| area | completeness | verification | actionability |
|---|---|---|---|
| ladders | 3 | 8 | 7 |
| tape | 1 | 6 | 5 |
| odds/books | 2 | 7 | 6 |
| detectors | 5 | 3 (synthetic only) | 5 |
| props | 4 | 8 (real Brier) | 6 |
| rules | 2 | 8 | 7 |
| dossiers | 3 | 7 | 6 |
| docs | 6 | 7 | 7 |

Floor: **4.6/10**. Nothing is fabricated; almost everything is under-scaled.

## Missing items, per artefact

**ladders** - Polymarket collection is capped by the tag/date window; Pinnacle is not ingested at all though its guest API returns 57 MB; MLB has no fixtures; `ladder_cdf` lacks `--export csv` and P5/P95.
**tape** - needs two concurrent venue pollers, a market set an order of magnitude larger, and a written tape log for any restart.
**detectors** - `--calibrate` exists, no grid has ever been produced from real tape; `steam.db` does not exist; `leadlag` has no cross-venue overlap to correlate.
**props** - the base-rate model is fitted but the prompt asks for a normal-yardage refit on a 2023-2025 ESPN holdout with a seasonal split.
**rules** - 144 of 3,000; `RULES.md` absent; state matrix has 3 states.
**Phase 9** - zero of five surfaces built.

## Gate

Committed before any Phase 1 work. Live grade is queued for the moment ESPN posts a final; it is the only
item on this list that cannot be worked early.
