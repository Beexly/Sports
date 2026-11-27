# STATUS — 2026-11-28 01:45Z (T+4:55 of 10h)

Honest position, written before the freeze so nothing is silent.

## Done and pushed

- Phase 0 audit (`AUDIT_PLUS.md`), scored from measured counts.
- Phase 1: Pinnacle added as a venue (guest API, public key), Action Network splits collector, `ladder_cdf`
  completed with P5/P95 and `--export csv`, `docs/IMPLIED_DISTRIBUTION.md` with two live CDFs.
- Phase 2: `move_detect_v2 --calibrate` produced a real 36-cell grid on real tape and
  `docs/CALIBRATION_DECISION.md` with an explicit overfit warning. `steam.py` persists;
  `steam.db` holds 83 events, 44 with follow-through. `docs/LEADLAG.md` records the zero honestly.
- Phase 3: `props_model_v2` market-calibration and `fit-sd` modes; `docs/PROPS_HOLDOUT.md` states the model
  loses to the market and why. `corr_model` fit (φ +0.369 pass/rush). `news_impact` live on PIT/DEN inactives.
  `promo_arb` corrected and a $2,306 portfolio priced.
- Phase 4: `features.csv`, `hold.csv` (19k quotes), `rules.db` 154, `docs/RULES.md`, `TAX.md`, `PAYMENTS.md`,
  `surfaces.csv` 462, `divergence_matrix.csv`.
- Phase 9: five surfaces built — public-betting divergence, settlement gameability, travel/rest, referee,
  weather — each with a doc.
- Neon mirror live: `intel.splits` 111,954, `intel.rule` 154, `intel.ladder` 228,677 (snapshot), `pg_load.py`,
  `docs/POSTGRES.md`.

## In flight

- `tape.db` 813,449 rows and climbing (~470/s burst, ~45/s sustained). 10 M will not be reached in 10 h at this
  rate; ~2 M is the realistic landing and the shortfall will be stated with the rate.
- `ladders.db` 285,252 — the sweep is running; 1 M is plausible only if it holds ~2.8 k/min for four hours.
- DEN@PIT is at halftime (PIT 24-5). The live grade writes the moment ESPN posts a final.

## Blocked / not done

- **LEADLAG has no cross-venue pairs.** Kalshi and Polymarket were never collected on a shared fixture list in
  one window, and Pinnacle's Football sport id is majority NCAAF. Engine tested, join unfinished.
- **ads.db, influencers.csv, communities.csv, seo.csv, latency.csv, gse_surfaces.csv, gse_quality.csv** — not
  built. `ahrefs_mcp` and `sentry_mcp`/`vercel_mcp` are connected and are the route.
- **rules 154 vs 3,000.** Terms pages are JS-rendered; the crawl hit a wall and only 10 rows came from it.
- **Props holdout is one week, not 2023-2025.** Splits are crc32; the date split arms itself when older
  settlements exist.

## Test state

51 tests in four suites (`test_ladders`, `test_books`, `test_movement`, `test_props`, `test_surfaces`) pass, no
network required. No suite is red.
