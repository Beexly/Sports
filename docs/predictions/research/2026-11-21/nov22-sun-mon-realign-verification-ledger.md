# Week 11 (Nov 22-23, 2026) Sun-Mon REALIGN Cycle 1 Verification Ledger

- **Session:** `2026-11-21` Overnight REALIGN (`feat/overnight-goal-2026-11-21`)
- **Slate Window:** Sunday, Nov 22 - Monday, Nov 23, 2026 (canonical ESPN Week 11; 12 Sun-Mon games; `ATL, CLE, GB, LAR, NE, SEA` on bye; TNF `IND@HOU` `STATUS_FINAL`)
- **Primary Outputs (Private / Paywalled):**
  - `data/dfs/garrett_personal_nov22_sun_mon_optimal_dk_upload_2026_11_21.csv`
  - `data/dfs/nov22_sun_mon_jev_exhaustive_personal_plays_2026_11_21.json`
  - `docs/dfs/research/2026-11-21/NOV22-SUN-MON-JEV-EXHAUSTIVE-PERSONAL-PLAYS.md`

## 1. Layer 1-7 Data Refresh & Freshness Audit

Source manifest: `data/audits/nov22_sun_mon_data_freshness_manifest_2026_11_21.json` via `scripts/ops/refresh_nov22_sun_mon_all_layers.py`.

| Layer / Surface | Verified Status | Measured Metric / Scope |
|---|---|---|
| Layer 1: PBP & Nov 21 Analytics Sweep | `FRESH` | `26,246` PBP parquet rows (`Weeks 1-10`); `20` Nov 21 sweep CSVs wired (`137` players indexed via `intelligence/ingestion/nov21_analytics_sweep_loader.py`) |
| Layer 2: Active Pool & Live Injuries | `FRESH` | DraftKings `dg=156776` (`Sun-Mon`): `630` total rows, `543` active pool, `87` excluded (`OUT`/`IR`/`D`); ESPN live injuries: `120` |
| Layer 3: Coaching & Compendium | `FRESH` | `24` FTN teams loaded; `24` compendium teams loaded |
| Layer 4: Standing Roster Rulings | `ENFORCED` | `Geno Smith` = `NYJ` QB1 (`$4,900` ACTIVE); `Mike Evans` = `SF` WR (`$6,000` `Q`); `Kenneth Walker III` = `KC` RB (`$9,000` `OUT`); `Josh Johnson` (`ARI`), `Jacoby Brissett` (`BAL`), `Joe Milton III` (`PHI`), `J.J. McCarthy` (`NYG`), `Kirk Cousins` (`MIN`) active |
| Layer 5: Venue & Altitude Context | `VERIFIED` | Mexico City (`MIN@SF`): `7,218 ft`; Denver (`LV@DEN`): `5,280 ft` |
| Layer 6: Referee Assignments | `HONEST_EMPTY_UNPOSTED_PREGAME` | Unposted pregame; marked honest-empty rather than simulated |
| Layer 7: Odds / Props Price-Check Last | `PRICE_CHECK_ONLY` | `used_in_simulation_features: false`; `19,242` prop items fetched; `0` two-sided over/under odds priced (`total_two_sided_priced: 0`); game-level ML/spread/totals 100% live two-sided |

## 2. Multi-Pass Full-Slate JEV Simulation (`~typesafe/jev-latest`)

Executed sequentially snap-by-snap via `scripts/ops/run_nov22_sun_mon_jev_full_slate_sim.py` (`Pass 1 snaps = 1,719` across 12 games), deepened in Pass 2 with Nov 21 sweep + `7,218 ft` / `5,280 ft` altitude + `Q`-contingency JEV overlays, and refined with Empirical-Bayes (`gp / (gp + 4.0)`) usage shrinkage across `10,000 x 543` worlds:

| Matchup | Pass 1 Total | Pass 2 Total | Delta | Pass 2 Spread | Stage 5 Conjunction Verdict |
|---|---:|---:|---:|---:|---|
| `ARI@KC` | 44.86 | 44.00 | -0.86 | +18.37 | `QUALIFIED_ML` |
| `BAL@CAR` | 43.29 | 43.09 | -0.20 | +5.29 | `QUALIFIED_ML` |
| `CIN@WAS` | 45.59 | 45.33 | -0.26 | -12.59 | `QUALIFIED_ML` |
| `JAX@NYG` | 46.93 | 46.96 | +0.03 | -13.06 | `QUALIFIED_ML` |
| `LV@DEN` | 44.48 | 42.60 | -1.88 | +6.99 | `PASS` (`publishAllowed: false`) |
| `MIA@BUF` | 42.51 | 43.31 | +0.80 | +19.18 | `QUALIFIED_ML` |
| `MIN@SF` | 50.61 | 51.37 | +0.76 | +11.75 | `QUALIFIED_ML` |
| `NO@CHI` | 41.88 | 43.27 | +1.39 | +10.85 | `QUALIFIED_ML` |
| `NYJ@LAC` | 40.65 | 39.24 | -1.41 | -2.45 | `QUALIFIED_ML` |
| `PIT@PHI` | 40.21 | 39.11 | -1.10 | -7.86 | `QUALIFIED_ML` |
| `TB@DET` | 43.49 | 41.94 | -1.55 | +10.76 | `QUALIFIED_ML` |
| `TEN@DAL` | 40.21 | 40.40 | +0.19 | +15.88 | `QUALIFIED_ML` |

## 3. Exhaustive HiGHS Combinatorial Optimization (`mip_rel_gap = 0.0`)

Executed via `scripts/ops/solve_nov22_sun_mon_exhaustive_personal_plays.py` over the full `543`-player active pool (`dg=156776`, `max_qb_exposure=4`, `max_skill_exposure=6` across GPP builds):

- **Unrestricted 9-man DraftKings combinations:** `315,170,836,692,096,000`
- **Exact salary `<= $50,000` feasible combinations:** `315,131,850,493,608,115`
- **Optimality proof:** Exact branch-and-cut (`mip_rel_gap = 0.0`, zero sampled subsets)
- **Solved portfolio:** `Cash = 3` (`PERSONAL-CASH-1` mean `144.63`, `CVaR20 110.03`), `GPP = 12` (`PERSONAL-GPP-1` mean `140.58`, `p99 211.09`; stacked across `Patrick Mahomes`, `Trevor Lawrence`, `Brock Purdy`), `GlobalTop = 10`, plus `10` `Mike Evans (Q)` SNF/MNF late-swap contingency pivots.

## 4. Customer Experience E2E & Connector Audit

Source audit: `data/audits/connector_and_customer_e2e_audit_2026_11_21.json` via `scripts/ops/audit_customer_e2e_and_connectors_2026_11_21.py`:

- **Storefront & Paywall (`storefront_ok=True`):** `/`, `/pricing`, `/packages`, `/fantasy/dfs`, `/record`, `/tools` all returned HTTP `200` with `leaked_terms=[]`; `/api/packages/checkout?action=status` HTTP `200`.
- **Fail-Closed Public Pick Gates:** `/api/picks` and `/api/picks/daily-slate` intentionally returned HTTP `503` while `PUBLIC_PICKS_ENABLED=false`; `apps_web_public_has_no_personal_plays=True`.
- **Connectors (HTTP `200`):** `espn_scoreboard`, `draftkings_dg156776`, `open_meteo`, `sx_bet`, `kalshi`, `pinnacle_guest`.
- **Open Security Follow-up:** `neon_api: local_database_url_rotation_owed: true`.
- **Mind Feed Pipe:** `brain/feeds/2026-11-21/nov21_analytics_sweep_and_jev_sun_mon_feed.jsonl` (`3` trainer-ready rows; single-writer rule honored).
