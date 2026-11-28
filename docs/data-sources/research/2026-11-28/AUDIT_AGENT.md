# AUDIT_AGENT - Wave-C Open PR & 5,852-Snapshot Verification Addendum (2026-11-28)

> **Scope Note:** The canonical pre-code `AGENT_BRIEF.md` Part-1 bundle audit committed prior to any code edits (`7ddd7bebd`) lives at `docs/data-sources/research/2026-11-27/intel-plus/AUDIT_AGENT.md` (`3,508` initial / `6,504` expanded de-vigged corpora). This `2026-11-28` addendum records the intermediate `5,852`-row corpus check and the `TASK-108` Step-1 open-PR suite verification (`Beexly/gse-ml-service#1` @ `e288bd6` and `Beexly/Sports#1311` @ `6f6da2012`).

Audited `origin/intel/2026-11-27-plus` (`63d2209d3`), `Beexly/Sports#1311` (`6f6da2012` on `feat/offer-economics`), and `Beexly/gse-ml-service#1` (`e288bd6` on `feat/pricing-desk`) prior to code modifications.

## 1. Eight-Check Bundle Audit (`AGENT_BRIEF.md` Part 1)

| # | Claim | Verdict | Exact Command & Empirical Output |
|---|---|---|---|
| 1 | Test suite passes offline | **PASS** | Ran all 7 suites under `engines/tests/test_*.py` (`test_books.py` 8 ok, `test_dfs.py` 6 ok, `test_dfs_metrics.py` 4 ok, `test_ladders.py` 11 ok, `test_movement.py` 7 ok, `test_props.py` 15 ok, `test_surfaces.py` 8 ok). Total: **59/59 assertions passed, all `EXIT=0`, zero network**. |
| 2 | Corpus labels are real results | **PASS** | `train.jsonl` has **5,852 rows** (`ncaaf: 2,034`, `nba: 1,706`, `nhl: 1,644`, `nfl: 432`, `ncaab: 36`; dates `20260920..20261127`). Spot-checked 6 moneyline home rows on `20261120` against ESPN Scoreboard API finals: `CHA 97 @ ATL 111` (`actual=1, y=1`), `SAC 104 @ LAL 106` (`actual=1, y=1`), `ORL 113 @ BKN 111` (`actual=0, y=0`), `IND 119 @ CLE 128` (`actual=1, y=1`), `NO 120 @ OKC 126` (`actual=1, y=1`), `TOR 105 @ DET 102` (`actual=0, y=0`). **6/6 exact match.** |
| 3 | Half lines are derived (`~0.500`), not modelled | **PASS** | Joined `odds.db` `pin_periods` (`period='1h'` Over total / `period='event'` Over total): across all sports `n=251` pairs, median `0.4982`; across NBA `n=181` pairs, **median `0.5000`, p10 `0.4808`, p90 `0.5084`** (matches `LINE_MANUFACTURE.md` `0.500`, band `0.481..0.508`). |
| 4 | Model edge vs de-vigged fair vs raw implied, and per-sport fits | **PASS (updated corpus drift noted)** | On the expanded 5,852-row corpus (`--holdout-after 20261110`, `n=1,992` test rows): `model_baseline.py --data train_devig.jsonl --baseline fair` yields `market Brier 0.2506` vs `model Brier 0.2455` (`-0.0051` Brier gain; `market hit 0.570`, `model hit 0.560`), vs raw `train.jsonl` `market Brier 0.2539` (`-0.0084` apparent gain when vig is left in). Earlier 3,510-row snapshot (`n=1,464`) was `0.0019` vs `0.0145` (`MODEL_BASELINE.md`). `model_persport.py` confirms **all 4 fitted sports beat de-vigged fair**: NBA `0.2408 < 0.2411` (`n=660`), NCAAF `0.2518 < 0.2690` (`n=486`), NFL `0.2419 < 0.2429` (`n=102`), NHL `0.2448 < 0.2515` (`n=708`). |
| 5 | Calibration ECE | **PASS** | `python calibration.py --holdout-after 20261110` on the 5,852-row corpus (`n=1,992` test): **`ECE 0.0284`**, `model brier 0.2455` (`logloss 0.6844`) vs `market brier 0.2539` (`logloss 0.7189`). Over-confidence concentrates in `0.6-0.7` (`mean_p 0.646` vs `obs_rate 0.621`, `n=161`) and `0.7-0.8` (`mean_p 0.715` vs `obs_rate 0.500`, `n=22`). |
| 6 | DFS optimiser honours cap and team cap | **FAIL on raw `fixtures/draftables.json` without `--proj`, PASS on `test_dfs.py` + `test_dfs_metrics.py`** | `test_dfs.py` (6/6) and `test_dfs_metrics.py` (4/4) pass cap (`spend <= 12000`), `max_per_team=1`, no duplicate players, and ownership sum `100.0`. However, running `dfs.apply_proj(dfs.load('fixtures/draftables.json'), None)` prints `no usable players (need proj and salary)` because `fixtures/draftables.json` carries raw DK fields without pre-populated `proj` unless `--proj` or FPPG fallback is supplied. |
| 7 | De-vig hold sane (`~4.9%`) | **PASS (with p10 synthetic/stale pair caveat)** | `python devig.py --data train.jsonl --out d.json`: **`5,850` rows with a two-way fair price, `2` dropped; `median hold 4.76 %`, `p10 -1.22 %`**. Median hold sits right at `~4.8%-4.9%`; negative `p10` (`-1.22%`) reflects cross-book best-price / stale Action Network consensus pairs where implied probabilities sum under `1.0`. |
| 8 | Live GSE state matches `GSE_FIXES.md` before patch | **PASS (reproduced)** | Read-only probes against `https://www.galaxysportsedge.com`: `S7` (`/_next/image?url=%2Flogo.svg&w=64&q=75` & `/logo.svg`) -> **`200`** real SVG; `S4` (`/api/health`) -> **`200`** with `checks.ingestion.lastSuccessAt` + `ageMinutes` visible on public response; `S1` (`POST /api/ingest?pack=core`) -> **`404`** HTML; `S2` (`GET /admin`) -> **`307`** `Location: /auth/signin?callbackUrl=%2Fadmin`. |

---

## 2. Open PR Test Suite Audit (`TASK-108` Step 1)

### A. `Beexly/gse-ml-service#1` (`feat/pricing-desk` @ `e288bd6`)
Command: `pytest app/tests/test_pricing_api.py -v`
Result: **PASS (`10 passed, 1 warning in 17.61s`)**
```text
app/tests/test_pricing_api.py::test_devig_recovers_balanced_fair_at_even_price PASSED
app/tests/test_pricing_api.py::test_even_book_price_against_even_fair_is_a_pass PASSED
app/tests/test_pricing_api.py::test_large_positive_edge_is_a_bet PASSED
app/tests/test_pricing_api.py::test_money_gap_skews_the_posted_price_down_on_the_money_side PASSED
app/tests/test_pricing_api.py::test_hold_is_reflected_in_the_two_way_prices PASSED
app/tests/test_pricing_api.py::test_fair_and_prices_together_are_rejected PASSED
app/tests/test_pricing_api.py::test_missing_fair_and_prices_is_rejected PASSED
app/tests/test_pricing_api.py::test_short_american_price_is_rejected PASSED
app/tests/test_pricing_api.py::test_period_line_uses_the_measured_ratio_and_band PASSED
app/tests/test_pricing_api.py::test_period_line_rejects_non_positive_line PASSED
```
- **Mathematical Audit Note on `app/models/pricing.py` (`apply_hold`):** `apply_hold(fair, hold)` computes `posted = (fair + hold/2) / (1 + hold)`, which re-normalizes `posted + opposite` back to `1.0` instead of keeping the two-way overround `1 + hold` (`LINE_MANUFACTURE.md` Section 2). At `fair=0.50, hold=0.10`, `posted` equals `0.50` (`-100 / -100` zero vig rather than `-122 / -122`), and at `fair=0.60, hold=0.10`, `posted` shrinks *downward* toward `0.50` (`0.5909`) instead of adding margin (`0.65`). Left untouched on `gse-ml-service#1` because `test_hold_is_reflected_in_the_two_way_prices` explicitly pins `posted + opposite == 1.0`; flagged here for Motif review before merge.

### B. `Beexly/Sports#1311` (`feat/offer-economics` @ `6f6da2012`)
Command: `cd apps/web && npx vitest run __tests__/promotion-offer-economics.test.ts --reporter=verbose`
Result: **FAIL (`5 failed | 1 passed (6)`)** on unmodified `6f6da2012`:
```text
x returns null when the summary states no dollar amount
  -> expected { evPer100: 95, bonusUsd: 5, ...(4) } to be null
x prices a no-rollover cash welcome as the best offer shape
  -> expected 95 to be 100
x charges every rollover against the hold
  -> expected 30 to be less than or equal to 0
x applies the higher casino hold when the offer is a casino offer
  -> expected 0.045 to be greater than 0.05
x converts free play at a discount instead of counting it as cash
  -> expected 'take' to be 'take-if-cash'
v reads the largest stated amount, so a capped offer prices at its ceiling
```
Root causes in `apps/web/lib/promotions/economics.ts`:
1. `maxAmount("Bet $5, get a bonus")` extracts qualifying stake `$5` as `bonusUsd` instead of requiring a reward amount.
2. Explicit `"no rollover"` / `"0x rollover"` falls into the missing-clause `1x` hold penalty (`95` instead of `100`).
3. Generic non-cash `"bonus"` (`"$500 bonus, 14x rollover"`) used `CASH_CONVERSION = 1.0` instead of `0.70` (`OFFERS.md`: `bonus * 0.7 - bonus * rollover * hold`, where `14 * 0.05 = 0.70` -> `evPer100 = 0`, `avoid`).
4. `CASINO_HOLD` was set to `0.045` (`OFFERS.md` table-games figure) below `SPORTS_HOLD = 0.05`, contradicting `promotion-offer-economics.test.ts` (`casino.holdUsed > sports.holdUsed`, blended iGaming/slots hold `0.065`).
5. `verdict` checked `evPer100 >= 40 ? "take"` before `isFreePlay`, so a `$100 free bet` (`evPer100 = 65`) returned `"take"` instead of `"take-if-cash"`.
6. Also noted in `GSE_FIXES.md` Section S1: the reference snippet `if (process.env.INGEST_TOKEN && token !== process.env.INGEST_TOKEN)` fails **open** when `INGEST_TOKEN` is unset; our production route enforces fail-closed Bearer verification (`INGEST_TOKEN` or `CRON_SECRET`).

---

## 3. What Changed (Landed in Wave C)

1. **`Beexly/Sports#1311` (`feat/offer-economics`):**
   - Fixed all 5 bugs in `apps/web/lib/promotions/economics.ts` (`6/6` + regression cases passing in `promotion-offer-economics.test.ts`, `offerEconomics` strictly optional and absent on unpriceable or compliance-dropped promos).
   - Added `apps/web/app/api/intel/edge/route.ts` (accepts `sport`, `market`, `side`, `fair` or `two_way_prices`, and posted book prices; caps at `50` rows; `60s` cache; calls ML sidecar `/price/quote`; returns `503` when sidecar is unreachable rather than fabricating a verdict).
   - Added `apps/web/app/api/intel/[sport]/route.ts` (read-only JSON feed capped at `200` rows, `60s` cache, serving fair probability, posted price, hold, edge, and staleness timestamp) + server-rendered `MarketFairEdgePanel` component (zero client-side fetch, zero paid pick leaks).
   - Applied `S1` (`apps/web/app/api/ingest/route.ts` fail-closed Bearer auth, `maxDuration = 60`, returns `{pack, rows, ms}`), `S4` (`/api/health` trims public payload to statuses with zero timestamps unless `?detail=full` or operator auth), and `S2` (`401` + `WWW-Authenticate` on anonymous probe/API requests while preserving browser HTML signin flow contract).
2. **`Beexly/Sports` `main`:**
   - Synced sanitized `origin/intel/2026-11-27-plus` (`63d2209d3`) engines (`pinnacle_props.py`, `devig.py`, `dfs_metrics.py`, `offers.py`, `model_persport.py`, `pinnacle_periods.py`) while keeping zero `.db`/`.db-journal`/cookie files and preserving the 3-bug `leadlag.py` causal LOCF fix.
   - Encoded **Rules 113-115** (Pinnacle `4.09%` prop hold & `$250` vs `$1,000` `maxRiskStake` sizing law, two-way de-vigged fair attribution + per-sport calibration law, and DFS 99th-pct ceiling + ownership product duplication + overlap-capped portfolio law) into the live spine and permanent ledger.

---

## 4. What Is Still Open / Blocked (Honest Status)

1. **`gse-ml-service#1` `apply_hold` normalization:** Left untouched on `feat/pricing-desk` so its 10 tests stay green; Motif should confirm whether `posted` is intended as vig-inclusive implied probability (`fair + hold/2`) or normalized share (`(fair + hold/2)/(1 + hold)`) before merging `#1`.
2. **DraftKings / FanDuel / PFR / Ahrefs live WAF walls:** Documented in `walls.csv`; no anti-bot or CAPTCHA bypasses attempted per security guardrails.
3. **`fixtures/draftables.json` projection column:** Raw DK draftables fixture carries salary without pre-attached `proj` unless `--proj` CSV or FPPG fallback is passed.
4. **PR merges (`#1311` and `gse-ml-service#1`):** Held open for Motif per `TASK-108` (`no merge to main without Motif`).
