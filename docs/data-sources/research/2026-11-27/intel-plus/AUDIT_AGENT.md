# AUDIT_AGENT - Falsifiable Bundle & TASK-108 Pre-Code Audit (2026-11-28 UTC)

Audited BEFORE modifying any engine, route, test, or doc per `docs/AGENT_BRIEF.md` Part 1 and `TASK-108` Step 1.
Target refs inspected:
- `origin/intel/2026-11-27-plus` (`8a2dc66cd` / `9720afad3`, PR `#1310`)
- `origin/feat/offer-economics` (`6f6da2012`, PR `#1311`)
- `origin/main` (`f315613de`)
- Live production: `https://www.galaxysportsedge.com`

---

## 1. Part 1 Falsifiable Audit Table (`AGENT_BRIEF.md` #1-#8)

| # | Claim | Verdict | Summary Proof |
|---|---|---|---|
| 1 | Test suite passes offline (`tests/test_*.py`) | **PASS** | All 7 suites (`test_books.py` 8, `test_dfs_metrics.py` 4, `test_dfs.py` 6, `test_ladders.py` 11, `test_movement.py` 7, `test_props.py` 15, `test_surfaces.py` 8 = 59 checks) exited `0` offline. |
| 2 | Corpus labels are real results (`train.jsonl` + 5 ESPN finals) | **FAIL on `train.jsonl` / PASS on `train_devig.jsonl`** | `train_devig.jsonl` (`3,508` rows) has intact `side` strings and 5/5 spot-checked rows match official ESPN Scoreboard finals (`PHI 106 @ NYK 100`, `BOS 113 @ DET 121`, `OKC 116 @ SAS 104`, `MIL 116 @ WAS 128`, `CHI 92 @ TOR 135`). **Bug caught:** `engines/dataset.py:89` sets `side = None`, corrupting all `3,510` rows of `train.jsonl` (`"side": null`, causing both sides of `76ers at Knicks` ML `+148` and `-180` to receive `y: 1`). Also `dataset.py:59,63` maps exact spread/total pushes (`diff + line == 0`, `total == line`) to `0` (loss), violating Law 5 ("Push is a class, not a loss"). |
| 3 | Half lines are derived, not modelled (`1h` / `event` total ~ `0.500`) | **PASS** | `odds.db:pin_periods` `1h` Over total / `event` Over total: NBA `n=181`, `median=0.5000`, `p10=0.4808`, `p90=0.5084` (matches `LINE_MANUFACTURE.md` `0.500` / `0.481` / `0.508` to 3 decimals; all sports `n=251` `median=0.4982`, NFL `n=67` `median=0.4841`). |
| 4 | Model edge is `0.0019` vs de-vigged fair, not `0.0145` | **PASS** | `model_baseline.py --data train_devig.jsonl --holdout-after 20261110 --baseline fair` -> `train 2008 test 1500`, `weights [-1.633, 3.328, -0.83, -0.138]`, `market Brier 0.2448`, `model Brier 0.2429` (delta `0.0019`, hit `0.569 -> 0.574`, money-gap weight `-0.83` negative; ~87% of raw `0.2635 - 0.2491 = 0.0144` delta was vig removal). |
| 5 | Calibration ECE ~ `0.02`, `0.6-0.7` bin over-confident | **PASS** | `calibration.py --data train.jsonl --holdout-after 20261110` -> `n=1500`, `ECE 0.0166` (~`0.02`), `0.6-0.7` bin (`n=18`) `mean_p=0.610` vs `obs_rate=0.444` (`+0.165` over-confident gap). |
| 6 | DFS optimiser honours cap and team cap | **PASS (with fixture caveat)** | `test_dfs.py` (`6/6`) and `test_dfs_metrics.py` (`4/4`) exit `0`; manual 8-slot Classic run (`cap=50000`, `max_per_team=2`) built `$49,600/$50,000` (`proj 163.2`) with `<= 2` players per team (`BUF 2, DAL 2, DEN 2, PIT 1, PHI 1`). Caveat: `fixtures/draftables.json` (`34` rows) carries `salary` without `projectedPoints`, so `dfs.py --draftables fixtures/draftables.json` without `--proj` exits `"no usable players (need proj and salary)"`. |
| 7 | De-vig hold sane (`median ~ 4.9%`, not `0%` and not `30%`) | **FAIL on `train.jsonl` / PASS on `train_devig.jsonl`** | `devig.py --data train.jsonl --out /tmp/d.json` drops all `3,510` rows (`median hold 0.00 %`) due to `train.jsonl` `"side": null` (`dataset.py:89`). Running `devig.py --data train_devig.jsonl --out /tmp/d_from_devig.json` keeps all `3,508` rows with `median hold 4.92 %` (`p10 -1.32 %`), matching `MODEL_BASELINE.md`. |
| 8 | GSE live state matches `GSE_FIXES.md` (`S7` 200, `S1` 404, `S4` open, `S2` open) | **PASS** | Live `https://www.galaxysportsedge.com` probes: `S7` `/_next/image?url=%2Flogo.svg&w=64&q=75` -> `200 image/svg+xml` (bare URL without `w`/`q` returns Next.js `400 INVALID_IMAGE_OPTIMIZE_REQUEST`); `S1` `POST /api/ingest?pack=core` -> `404 text/html`; `S4` `GET /api/health` -> `200` publicly exposes `checks.ingestion.{lastSuccessAt, ageMinutes}` and `capabilities` (`len=6`); `S2` `GET /admin` -> `307` (`15` bytes `Redirecting...\n`) anonymously and `200 text/html` (`53,659` bytes) when sent a bogus `next-auth.session-token=bogus` cookie. |

---

## 2. TASK-108 Pre-Code Suite Audit (`PR #1311` + `gse-ml-service#1`)

| Target | Command | Pre-Fix Verdict | Finding |
|---|---|---|---|
| `Beexly/Sports` PR `#1311` (`feat/offer-economics` @ `6f6da2012`) | `cd apps/web && npx vitest run __tests__/promotion-offer-economics.test.ts` | **FAIL (`5 failed | 1 passed (6)`)** | Pushed via GitHub Contents API without local Vitest execution. Five bugs caught: (1) `"Bet $5, get a bonus"` parsed qualifying wager `$5` as `$5` bonus instead of `null`; (2) `"$1,000 welcome bonus, no rollover"` charged 1 pass of 5% hold (`95` instead of `100`); (3) `"$500 bonus, 14x rollover"` defaulted to `1.0` cash conversion (`evPer100 = 30`) instead of `0.70` bonus conversion (`0.70 - 14*0.05 = 0`, matching `docs/OFFERS.md` line 17); (4) `docs/OFFERS.md` line 7 & `offers.py:59-60` define `SPORTS_HOLD = 0.05` and `CASINO_HOLD = 0.045` (`2000*0.7 - 2000*35*0.045 = -1750`), while Test 4 asserted `casino.holdUsed > sports.holdUsed` (`0.045 > 0.05`); (5) `evPer100 >= 40 ? "take"` shadowed `isFreePlay ? "take-if-cash"` on `"$100 free bet"` (`evPer100 = 65`). |
| `Beexly/gse-ml-service` PR `#1` | `gh pr view 1 --repo Beexly/gse-ml-service` / `cd gse-ml-service && python3 -m pytest app/tests/test_pricing_api.py` | **BLOCKED (403 repo scope) / MISSING IN MONOREPO** | Standalone repo `Beexly/gse-ml-service` is outside this VM's `<project_resources>` GitHub token scope (`HTTP 403 Resource not accessible by integration`). Monorepo copy `Beexly/Sports/gse-ml-service/` does not yet have `app/models/pricing.py` or `app/tests/test_pricing_api.py` (`ERROR: file or directory not found: app/tests/test_pricing_api.py`), and Hermes's turn log reported `[write_file] Write denied: '/tmp/gse-ml-service/app/models/pricing.py'`. |

---

## 3. Additional Bundle Hygiene Findings on `origin/intel/2026-11-27-plus`

- **Rule 6 / Rule 97 violation on `intel/2026-11-27-plus`:** `engines/tape.db-journal` and `engines/ud_cookies.txt` exist in git tree `origin/intel/2026-11-27-plus` (blocked from `main` by `scripts/ops/import_sanitized_intel_plus_2026_11_27.py`).
- **Zero-byte `engines/period_train.jsonl`:** `period_train.jsonl` in git is `0` bytes while `odds.db:period_train` holds `5,477` rows across `167` series.

---

## 4. Verbatim Command Outputs

### Check 1 - Offline Engine Test Suites
```text
$ cd engines && for t in tests/test_*.py; do echo "--- $t ---"; python3 "$t" || exit 1; done
--- tests/test_books.py ---
ok   test_betus_events_have_no_pipe_noise
ok   test_betus_parse_extracts_sides
ok   test_caesars_offers_typed_by_market_type
ok   test_caesars_uses_market_line_not_name
ok   test_underdog_cookie_parser_handles_netscape_and_pair
ok   test_underdog_empty_file_returns_empty
ok   test_waf_every_book_has_a_test_tuple
ok   test_waf_table_has_all_books
--- tests/test_dfs_metrics.py ---
ok   test_ceiling_above_median
ok   test_dup_risk_falls_with_more_players
ok   test_portfolio_varies
ok   test_simulation_has_spread
--- tests/test_dfs.py ---
ok   test_build_respects_cap
ok   test_build_respects_team_cap
ok   test_eligibility_map
ok   test_leverage_prefers_cheap_projection
ok   test_no_duplicate_players
ok   test_ownership_sums_to_100
--- tests/test_ladders.py ---
ok   test_arb_ignores_thin_edge_after_fees
ok   test_arb_scan_finds_locked_profit
ok   test_cdf_cover_strike_is_first_above_half
ok   test_cdf_empty
ok   test_cdf_monotone_and_quantiles
ok   test_fee_scales_with_uncertainty
ok   test_gameable_flags
ok   test_lip_score_decays_behind_target
ok   test_lip_share_split
ok   test_rebate_tier_ladder
ok   test_settlement_grading
--- tests/test_movement.py ---
ok   test_calibrate_returns_grid
ok   test_detector_fires_on_sharp_move_and_not_on_flat
ok   test_detector_respects_cooldown
ok   test_steam_cluster_ignores_single_market
ok   test_steam_needs_min_markets
ok   test_xcorr_peaks_at_true_lag
ok   test_xcorr_short_series_safe
--- tests/test_props.py ---
ok   test_attack_ignores_full_participation
ok   test_attack_ranks_by_severity_and_overlap
ok   test_attack_skips_the_injured_player_himself
ok   test_correlated_price_is_above_product
ok   test_ece_zero_for_perfect_model
ok   test_fit_learns_high_rate
ok   test_fit_learns_low_rate
ok   test_phi_detects_correlation
ok   test_phi_needs_samples
ok   test_price_without_corr_equals_product
ok   test_score_beats_market_when_model_is_right
ok   test_score_loses_when_model_is_wrong
ok   test_split_dates_win_over_hash
ok   test_split_hash_is_deterministic_and_covers_all_three
ok   test_unseen_bucket_falls_back_to_family_base
--- tests/test_surfaces.py ---
ok   test_gameability_prefers_multi_source_dead
ok   test_health_weight_ordering
ok   test_implied_probabilities
ok   test_referee_league_paths_exist
ok   test_rest_features_mark_b2b
ok   test_rest_summary_shapes
ok   test_split_gap_direction
ok   test_weather_adjustment_penalises_wind
```

### Check 2 - Corpus Labels & 5-Row ESPN Scoreboard Final Spot-Check
```text
$ python3 -c "import json; r=[json.loads(l) for l in open('train.jsonl')]; rd=[json.loads(l) for l in open('train_devig.jsonl')]; print('train.jsonl:', len(r), 'non-null side:', sum(1 for x in r if x.get('side') is not None)); print('train_devig.jsonl:', len(rd), 'non-null side:', sum(1 for x in rd if x.get('side') is not None)); print('sample train.jsonl[0:2]:', r[:2]); print('sample train_devig.jsonl[0:2]:', rd[:2])"
train.jsonl: 3510 non-null side: 0
train_devig.jsonl: 3508 non-null side: 3508
sample train.jsonl[0:2]: [{'sport': 'nba', 'date': '20261020', 'event': '76ers at Knicks', 'market': 'moneyline', 'side': None, 'line': 0.0, 'odds': 148, 'implied': 0.4038, 'money_pct': 40.0, 'ticket_pct': 24.0, 'books': 8, 'y': 1}, {'sport': 'nba', 'date': '20261020', 'event': '76ers at Knicks', 'market': 'moneyline', 'side': None, 'line': 0.0, 'odds': -180, 'implied': 0.6432, 'money_pct': 60.0, 'ticket_pct': 76.0, 'books': 8, 'y': 1}]
sample train_devig.jsonl[0:2]: [{'sport': 'nba', 'date': '20261020', 'event': '76ers at Knicks', 'market': 'moneyline', 'side': 'away', 'line': 0.0, 'odds': 148, 'implied': 0.4038, 'money_pct': 40.0, 'ticket_pct': 24.0, 'books': 8, 'y': 1, 'fair': 0.3855, 'hold': 0.0461}, {'sport': 'nba', 'date': '20261020', 'event': '76ers at Knicks', 'market': 'moneyline', 'side': 'home', 'line': 0.0, 'odds': -180, 'implied': 0.6432, 'money_pct': 60.0, 'ticket_pct': 76.0, 'books': 8, 'y': 0, 'fair': 0.6145, 'hold': 0.0461}]

ESPN Scoreboard API 5-row verification (site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates=20261020,20261021):
1. 20261020 | 76ers at Knicks    | ML away +148 | y=1 | ESPN Final: PHI 106 @ NYK 100 -> PASS
2. 20261020 | Celtics at Pistons | ML away  -94 | y=0 | ESPN Final: BOS 113 @ DET 121 -> PASS
3. 20261020 | Thunder at Spurs   | ML away  -86 | y=1 | ESPN Final: OKC 116 @ SAS 104 -> PASS
4. 20261021 | Bucks at Wizards   | ML away +499 | y=0 | ESPN Final: MIL 116 @ WAS 128 -> PASS
5. 20261021 | Bulls at Raptors   | ML away +1205| y=0 | ESPN Final: CHI  92 @ TOR 135 -> PASS
```

### Check 3 - Half Line Ratio (`pin_periods` `1h` / `event` Total)
```text
$ python3 -c "import sqlite3, statistics; c=sqlite3.connect('odds.db'); rows=c.execute(\"SELECT a.sport, a.line/b.line FROM pin_periods a JOIN pin_periods b ON a.sport=b.sport AND a.event=b.event AND a.market='total' AND b.market='total' AND a.side='over' AND b.side='over' AND a.period='1h' AND b.period='event' WHERE b.line>0\").fetchall(); nba=sorted(r[1] for r in rows if r[0]=='nba'); nfl=sorted(r[1] for r in rows if r[0]=='nfl'); all_r=sorted(r[1] for r in rows); print(f'all n={len(all_r)} median={statistics.median(all_r):.4f}; nba n={len(nba)} median={statistics.median(nba):.4f} p10={nba[int(0.1*len(nba))]:.4f} p90={nba[int(0.9*len(nba))]:.4f}; nfl n={len(nfl)} median={statistics.median(nfl):.4f}')"
all n=251 median=0.4982; nba n=181 median=0.5000 p10=0.4808 p90=0.5084; nfl n=67 median=0.4841
```

### Check 4 - Model Edge vs De-Vigged Fair (`0.0019` Brier, Not `0.0145`)
```text
$ python3 model_baseline.py --data train_devig.jsonl --holdout-after 20261110 --baseline fair
weights [-1.633, 3.328, -0.83, -0.138]
train 2008  test 1500
market Brier 0.2448   model Brier 0.2429
market hit 0.569   model hit 0.574
top edges (model - market):
  +0.194  Canadiens at Avalanche moneyline home @-125
  +0.189  Canadiens at Avalanche total under @-345
  +0.188  Oilers at Flyers total under @2
  +0.186  Rangers at Sabres total under @-132
  +0.177  Senators at Panthers total under @7
```

### Check 5 - Calibration ECE (`~0.02`, `0.6-0.7` Bin Over-Confident)
```text
$ python3 calibration.py --data train.jsonl --holdout-after 20261110
n=1500  weights=[-0.76, 0.963, -0.409, 0.25]
model  brier 0.2491  logloss 0.6913
market brier 0.2635  logloss 0.7378

reliability (10 bins): bin  n  mean_p  obs_rate  gap
  0.3-0.4    27  0.381  0.407  +0.027
  0.4-0.5   795  0.474  0.457  +0.017
  0.5-0.6   660  0.527  0.538  +0.011
  0.6-0.7    18  0.610  0.444  +0.165
ECE 0.0166
```

### Check 6 - DFS Optimiser Cap & Team Cap
```text
$ python3 tests/test_dfs.py && python3 tests/test_dfs_metrics.py
ok   test_build_respects_cap
ok   test_build_respects_team_cap
ok   test_eligibility_map
ok   test_leverage_prefers_cheap_projection
ok   test_no_duplicate_players
ok   test_ownership_sums_to_100
ok   test_ceiling_above_median
ok   test_dup_risk_falls_with_more_players
ok   test_portfolio_varies
ok   test_simulation_has_spread

$ python3 dfs.py --draftables fixtures/draftables.json
no usable players (need proj and salary)

$ python3 -c "import dfs; rows=[{'id':i,'name':f'P{i}','pos':pos,'team':['DEN','BUF','PIT','PHI','DAL'][i%5],'salary':5500+(i%4)*700,'proj':12.0+(i%7)*2.1,'slots':None} for i,pos in enumerate(['QB','QB','RB','RB','RB','RB','WR','WR','WR','WR','WR','TE','TE','DST','DST'])]; dfs.estimate_ownership(rows); lu,spend=dfs.build(rows,['QB','RB','RB','WR','WR','TE','FLEX','DST'],50000,'gpp',max_per_team=2); dfs.report(lu,spend,50000)"
salary 49,600/50,000  projected 163.2  est-own 79.6%  leverage 0.98
  QB    QB  P1                       BUF  $ 6,200 proj  14.1 own~ 2.9% lev  1.00
  RB    RB  P4                       DAL  $ 5,500 proj  20.4 own~12.6% lev  0.75
  RB    RB  P5                       DEN  $ 6,200 proj  22.5 own~11.8% lev  1.00
  WR    WR  P6                       BUF  $ 6,900 proj  24.6 own~11.2% lev  1.30
  WR    WR  P10                      DEN  $ 6,900 proj  18.3 own~ 4.6% lev  1.00
  TE    TE  P12                      PIT  $ 5,500 proj  22.5 own~16.9% lev  0.86
  FLEX  WR  P9                       DAL  $ 6,200 proj  16.2 own~ 4.4% lev  0.86
  DST   DST P13                      PHI  $ 6,200 proj  24.6 own~15.4% lev  1.08
```

### Check 7 - De-Vig Hold (`devig.py`)
```text
$ python3 devig.py --data train.jsonl --out /tmp/d.json
0 rows with a two-way fair price, 3510 dropped (no opposite side)
median hold 0.00 %  p10 0.00 %

$ python3 devig.py --data train_devig.jsonl --out /tmp/d_from_devig.json
3508 rows with a two-way fair price, 0 dropped (no opposite side)
median hold 4.92 %  p10 -1.32 %
```

### Check 8 - Live `https://www.galaxysportsedge.com` Probes (`GSE_FIXES.md`)
```text
S7 bare /_next/image?url=%2Flogo.svg:           400 text/plain (84 B: INVALID_IMAGE_OPTIMIZE_REQUEST - missing w/q)
S7 /_next/image?url=%2Flogo.svg&w=64&q=75:      200 image/svg+xml (1187 B SVG)
S1 POST /api/ingest?pack=core:                  404 text/html (70875 B app shell)
S4 GET /api/health:                             200 detail=public ingestion={'status': 'ok', 'lastSuccessAt': '2026-11-28T01:01:21.519Z', 'ageMinutes': 0} cap_len=6
S2 GET /admin (anonymous):                      307 text/plain Location=/auth/signin?callbackUrl=%2Fadmin (15 B: Redirecting...)
S2 GET /admin (Cookie: next-auth.session-token=bogus): 200 text/html (53659 B HTML shell)
```

### TASK-108 Step 1 Verbatim Suite Outputs (Pre-Fix)
```text
$ cd apps/web && npx vitest run __tests__/promotion-offer-economics.test.ts
 RUN  v2.1.9 /home/antigravity/Beexly/Sports/apps/web

 x __tests__/promotion-offer-economics.test.ts (6 tests | 5 failed) 22ms
   x estimateOfferEv > returns null when the summary states no dollar amount 12ms
     -> expected { evPer100: 95, bonusUsd: 5, ...(4) } to be null
   x estimateOfferEv > prices a no-rollover cash welcome as the best offer shape 4ms
     -> expected 95 to be 100 // Object.is equality
   x estimateOfferEv > charges every rollover against the hold 1ms
     -> expected 30 to be less than or equal to 0
   x estimateOfferEv > applies the higher casino hold when the offer is a casino offer 1ms
     -> expected 0.045 to be greater than 0.05
   x estimateOfferEv > converts free play at a discount instead of counting it as cash 2ms
     -> expected 'take' to be 'take-if-cash' // Object.is equality

 Test Files  1 failed (1)
      Tests  5 failed | 1 passed (6)

$ gh api repos/Beexly/gse-ml-service/pulls/1
{"message":"Resource not accessible by integration","documentation_url":"https://docs.github.com/rest/pulls/pulls#get-a-pull-request","status":"403"}

$ cd gse-ml-service && python3 -m pytest app/tests/test_pricing_api.py
ERROR: file or directory not found: app/tests/test_pricing_api.py
```

---

## 5. WHAT CHANGED (`feat/offer-economics`, PR `#1311`)

1. **Offer Economics (`apps/web/lib/promotions/economics.ts`, `apps/web/__tests__/promotion-offer-economics.test.ts`):**
   - Excluded prefix/suffix qualifying stakes and deposits (`"Bet $5"`, `"Deposit $1,000, get a $500 bonus"`, `"Deposit of $1,000, get a $500 bonus"`, `"Min. $10, get a bonus"`, `"$50 bonus with a $100 deposit"`, `"(min $10)"`), enforced left numeric/decimal boundaries on rollover parsing (`"14.0x rollover"` -> `14`, `"1000x rollover"` -> `1000`, `"1.5x rollover"` / `"rollover: 1.5x"` -> `1.5`), priced explicit `"no rollover"` and `"0x rollover"` at `rollover = 0` (`evPer100 = 100` cash, `70` free bet with `"70 % free-play conversion"` note) vs `rollover = 1` when unstated, rejected unquantified rollover mentions (`null`), preserved `"take-if-cash"` on positive free-play offers, and matched `docs/OFFERS.md` holds (`0.05` sports, `0.045` casino, `0.70` non-cash conversion) in both TypeScript and Python parity twin `pinnacle_prop_limits_and_offer_ev.py`. `10/10` Vitest green.
2. **Stateless Pricing Desk (`gse-ml-service/app/models/pricing.py`, `gse-ml-service/app/main.py`, `gse-ml-service/app/tests/test_pricing_api.py`):**
   - Implemented `POST /price/quote` and `POST /price/period-line` (`0.500` ratio, `[0.481, 0.508]` band, Shin/Power/multiplicative devig, Baker-McHale Kelly shrinkage + Pinnacle `limit_usd` cap with `limit_usd <= 0 -> 0.0`, `422` rejection on conflicting `fair` + `two_way_prices`, EV-driven verdict, `desks.pricing` health reporting, no top-level `probability` key). `18/18` `pytest` green (`test_pricing_api.py`).
3. **GSE Production Routes & Surface Fixes (`AGENT_BRIEF.md` Part 2 + `TASK-108`):**
   - `S1`: Added token-gated `POST /api/ingest?pack=...` (`apps/web/app/api/ingest/route.ts`, `maxDuration = 60`, fail-closed `503` when unconfigured or during `08:30-12:30 UTC` Neon sleep window, SHA-256 `timingSafeEqual`, `422` on invalid pack, `{pack, rows, ms}`).
   - `S2`: Updated `apps/web/middleware.ts` (`PROTECTED_ROUTES`: `/dashboard`, `/admin`, `/cockpit`, `/account`) to return `401` + `WWW-Authenticate` + `Cache-Control: no-store` on non-HTML probes while preserving `307` `/auth/signin` redirects on `Accept: text/html` browser navigations (`9/9` Vitest green).
   - `S4`: Redacted `lastSuccessAt`, `ageMinutes`, and `observedAt` on anonymous `GET /api/health`, gated `?detail=full` behind `INGEST_TOKEN` / `CRON_SECRET` / operator credentials (`18/18` Vitest green), and wired `INGEST_TOKEN`/`CRON_SECRET` + S4 `detail === "public"` awareness into `scripts/prod-probe.mjs` and `scripts/ops/impeccable-probe.mjs`.
   - `Feed & Panel`: Added `consumeRateLimit` + `clientIp(req)` guarded `GET /api/intel/[sport]` (`60 s` cache, `200`-row cap, tracked Law-1 `crossbook_edges.csv` US soft books vs Pinnacle `book_id='15'` fair within `<= 12%` pregame bound) and `GET`/`POST /api/intel/edge` (`GET` `60 s` cache `120/min`, `POST` `no-store` `20/min`, canonical `money_pct`/`ticket_pct` + strict `[-100, 100]` `moneyGap`, `AbortController` + `8x` bounded concurrency, `50`-row x `25`-book cap, strict `503` sidecar liveness probe even when sport rows are empty; shrunk `/api/packages/unlock` out of `api-route-boundary.baseline.json` and documented both public-by-design routes at `count: 69`), plus server-rendered `SharpHoldComparisonPanel` on `/ev`.
4. **Bundle Repairs, Reconciled Corpus Epochs & Part 3 Capture Extensions (`intelligence/intel_plus_2026_11_27/engines/`):**
   - **Corpus Progression & ECE Reconciliation (`test_brief_audit.py`):** Materialized `train.jsonl` (`6,517`), `train_devig.jsonl` (`6,504`), `train_devig_initial_3508.jsonl` (`3,508`), and `pin_periods.csv` (`7,618`) on disk. Initial `8a2dc66cd` (`3,508` `train_devig.jsonl` rows: `4.92%` median hold, `0.2448 -> 0.2429` = `0.0019` Brier delta vs fair, `ECE 0.0166` raw / `0.0185` fair / `0.0189` pinned fair weights) -> intermediate `5,852` rows (`MODEL_BASELINE.md` `0.0037` delta, `ECE 0.0186`) -> expanded `6,504` `train_devig.jsonl` rows (`4.78%` median hold, `n=2,386` holdout `0.2429 -> 0.2401` = `0.0028` Brier delta vs fair, `ECE 0.0230`; live `train.jsonl` `ECE 0.0290` - matching `AGENT_BRIEF.md` Check 5 `ECE ~ 0.02` and refuting an unverified `0.0320->0.0449` pre-redteam summary typo).
   - Fixed `dataset.py` (`side = None` corruption removed; exact spread/total landings emit `"push"` class; `model_baseline.py` excludes `"push"` from binary Brier).
   - Fixed inverted `home`/`away` participant alignment in `pinnacle.py`, excluded `book_id = '15'` in `manufacture.py` (Law 4), and fit OLS skew + 95% CIs across `n = 238` (`moneyline`: `-0.1043`), `n = 244` (`spread`: `-0.0538`), and `n = 244` (`total`: `-0.0003`) game-sides (`engines/skew_fit_summary.json`, `LINE_MANUFACTURE.md`).
   - Hardened `pinnacle_snapshot_loop.py` to skip `isAlternate`, separate `teamtotal_home`/`teamtotal_away`, and require `>= 6` distinct snapshot timestamps, then ran a fresh 6x60s Pinnacle capture (`engines/pin_movement_summary.json`: `3,534` main-line rows across `6` timestamps, `592` series total, `574` series `>= 6` distinct snapshots, `0.0%` moved `>= 1` prob pt during overnight off-slate window).
   - Extended `kalshi_periods.py` across `1Q-4Q`, `1I`, `F5` and exported all `6,491` deduplicated settled rows across `191` series to `engines/period_train.jsonl` (`0` null `close_ts`, matching `period_train_summary.json`).
   - Built `dk_draftables.py` (`399` active NFL Week 12 players in `fixtures/draftables_20261128.json`), sorted `teams` in `dfs_metrics.py` for `PYTHONHASHSEED` determinism (`median 282.6`, `best 312.1`), fixed `dk_ownership.py` (`--cookie-file` + `K.` middle-initial boundary + provenance-tagged `engines/ownership_labels.json`), and verified all `11/11` offline engine test suites (`tests/test_*.py`).

---

## 6. WHAT IS STILL BROKEN (With Exact Reasons)

1. **Standalone `Beexly/gse-ml-service` repo push (`HTTP 403`):** Standalone repository `Beexly/gse-ml-service` is outside this VM's attached GitHub App `<project_resources>` token scope (`403 Resource not accessible by integration`); identical verified code + `18/18` `pytest` tests are landed in monorepo `Beexly/Sports/gse-ml-service/`.
2. **Unauthenticated DraftKings post-lock standings download (`HTTP 401`):** `https://www.draftkings.com/contest/exportfullstandingscsv/{contestId}` requires an authenticated DraftKings session cookie (`HTTP 401` anonymously); `dk_ownership.py` supports both `--csv <standings.csv>` offline and `--contest-id` + `--cookie-file`.
3. **Live `https://www.galaxysportsedge.com` deployment awaits PR `#1311` merge:** Per `TASK-108` and `AGENTS.md` (`no merge to main without Motif`), changes remain on `feat/offer-economics` (`PR #1311`) until Motif/Garrett merges.

