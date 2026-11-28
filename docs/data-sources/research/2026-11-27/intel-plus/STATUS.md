# STATUS - 2026-11-28 00:30Z (T+3:38 of 10h)

Honest position, updated as phases land. Nothing here is silent.

## Done and pushed

- Phase 0 audit (`AUDIT_PLUS.md`) from measured counts, plus `client_matrix.csv` (six-client coverage per target)
  and `walls.csv` (nine walls, every attempt recorded, working technique where one exists).
- Phase 1: Pinnacle as a venue, Action Network splits, `ladder_cdf` with P5/P95 and CSV export,
  `docs/IMPLIED_DISTRIBUTION.md` with two live CDFs.
- Phase 2: 36-cell calibration grid on real tape, `docs/CALIBRATION_DECISION.md` with the overfit warning;
  `steam.db` 83 events (44 follow-through); `docs/LEADLAG.md` after nine approaches.
- Phase 3: `props_model_v2` market-calibration; `docs/PROPS_HOLDOUT.md` (model loses, 0.159 vs 0.0024);
  `corr_model` (phi +0.369); `news_impact` on live inactives; `promo_arb` corrected, $2,306 portfolio priced.
- Phase 4: `features.csv`, `hold.csv` (19 k quotes), `rules.db` 154, `RULES.md`, `TAX.md`, `PAYMENTS.md`,
  `surfaces.csv` 462, `divergence_matrix.csv`, `communities.csv` (r/sportsbook 634,573 verified),
  `influencers.csv`, `seo.csv` + `SEO.md` (GSE 210 sitemap URLs vs Caesars 3,667), `ADS.md`.
- Phase 9: five surfaces - public-betting divergence, settlement gameability, travel/rest, referee, weather.
- **Mobile teardown, Underdog:** APK pulled (111 MB), RN bundle strings -> `/v1/over_under_lines` **200 with
  11,935 priced lines**. Wall broken, documented in `docs/UNDERDOG_BREAK.md`, engine `underdog.py`.
- **Regulatory layer:** NJ DGE-107 returns parsed, 90 brand-months of per-skin gross revenue
  (DraftKings $225.6 m YTD), `docs/REVENUE.md`, engine `revenue.py`.
- Neon mirror live: `intel.splits` 111,954, `intel.rule` 154, `intel.ladder` 228,677, `pg_load.py`, `POSTGRES.md`.

## In flight

- `tape.db` 1.2 M rows (+149 k in 20 min under the lead-lag probe). 10 M is out of reach at this rate; the
  shortfall gets stated with the rate rather than hidden.
- `ladders.db` 285 k - the sweep is paused while probes run against Kalshi's 15-call limit.
- DEN@PIT end of Q3, PIT 24-5. The live grade writes on the final.

## Blocked / not done

- **LEADLAG still empty after nine approaches.** The venues do not quote the same rung values (Kalshi whole
  numbers keyed to the team, Polymarket halves keyed to the favourite), so an equality join finds nothing and a
  tolerance join needs both sides registered on the same fixture - the probe registers Polymarket and resolves
  Kalshi to zero. Fix is a shared fixture list plus a +/-0.5 tolerance, one hour.
- **ads.db, latency.csv, gse_quality.csv** - not built. Ad libraries need a session (`ADS.md`); latency needs a
  live scoring event; GSE quality needs a 100-point sample per surface.
- **rules 154 vs 3,000** - terms pages are JS-rendered; 10 rows came from the fetch pass, the rest is manual.
- **Mobile teardown covers Underdog only.** FanDuel, DraftKings, Caesars, BetUS APKs not pulled.
- **Props holdout is one week**, splits crc32, not the 2023-2025 seasonal split.

## Tests

55 tests in five suites, all passing, none needing network: `test_ladders`, `test_books`, `test_movement`,
`test_props`, `test_surfaces`. No suite red.
