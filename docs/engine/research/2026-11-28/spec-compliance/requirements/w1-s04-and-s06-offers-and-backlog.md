# Per-Requirement Spec Compliance: w1-s04 & w1-s06 (OFFERS.md, TASK-108 Step 2 & AGENT_BRIEF.md Part 3 #1-#5 Capture Backlog)

Canonical combined contract view for `w1-s04` (`requirements/w1-s04-offer-economics.md`) and `w1-s06` (`requirements/w1-s06-capture-backlog.md`).

---

## Part A - w1-s04 (OFFERS.md, TASK-108 Step 2 & Python Parity)

Specs:
- `docs/data-sources/research/2026-11-27/intel-plus/OFFERS.md`
- `/home/antigravity/Beexly/agent-bus/inbox/from-hermes/TASK-108-verify-intel-bundle-and-land-pricing-desk.md` (`TASK-108` Step 2)

Code & Evidence Read:
- `apps/web/lib/promotions/economics.ts:1-134`
- `apps/web/lib/promotions/public-payload.ts:1-111`
- `intelligence/markets/pinnacle_prop_limits_and_offer_ev.py:1-326` (`SPORTS_HOLD..CASH_CONVERSION` at `20-23`, regexes at `83-109`, `estimate_offer_ev_py` at `257-325`)
- `intelligence/intel_plus_2026_11_27/engines/offers.py:1-95`
- `apps/web/__tests__/promotion-offer-economics.test.ts:1-227`
- `tests/test_rules_113_115_pinnacle_limits_devig_and_offer_ev.py:82-122`

Searches Run:
- `rg -n "estimateOfferEv|estimate_offer_ev_py|ROLLOVER_BEFORE" apps/web intelligence tests`

### Requirement Verdicts - w1-s04 (8 Total: 7 `implemented`, 1 `stronger-than-spec`)

1. **REQ-S04-01 (`SPORTS_HOLD = 0.05`, `CASINO_HOLD = 0.045`, `FREE_PLAY_CONVERSION / BONUS_CONVERSION = 0.70`, `CASH_CONVERSION = 1.0`):** `implemented`
   - Verified in `economics.ts:27-30` and `pinnacle_prop_limits_and_offer_ev.py:20-23`.
2. **REQ-S04-02 (Omit `offerEconomics` when no bonus dollar amount is stated or promo is compliance-dropped):** `implemented`
   - Verified in `economics.ts:90-91`, `public-payload.ts:61-88`, and `promotion-offer-economics.test.ts:9-12,170-226`.
3. **REQ-S04-03 (Explicit no-rollover / `0x` rollover = `0` effective rolls; unstated rollover = `1` roll; any unquantified rollover clause - including mixed `no deposit rollover, wagering requirements apply to bonus` - returns `null`):** `implemented`
   - Verified via `unquantifiedRemainder` stripping in `economics.ts:93-105`, `pinnacle_prop_limits_and_offer_ev.py:271-285`, `promotion-offer-economics.test.ts:159-167`, and `test_rules_113_115_pinnacle_limits_devig_and_offer_ev.py:84-86`.
4. **REQ-S04-04 (Bidirectional, decimal, plural, multi-clause max, and adjective-qualified rollovers e.g. `rollover 35x`, `wager 35x`, `35x casino rollover`, `deposit 0x rollover, 20x bonus rollover` -> `20`):** `implemented`
   - Verified in `economics.ts:37-49,66-78`, `pinnacle_prop_limits_and_offer_ev.py:92-109,277-284`, and `promotion-offer-economics.test.ts:76-143`.
5. **REQ-S04-05 (Free-play conversion `0.70` and `take-if-cash` verdict preserved even when `"winnings paid in cash"` appears alongside `"free bet"`):** `implemented`
   - Verified in `economics.ts:109-111`, `pinnacle_prop_limits_and_offer_ev.py:289-292`, and `promotion-offer-economics.test.ts:144-150`.
6. **REQ-S04-06 (Prefix, suffix, and compound-range qualifying stake/deposit exclusion e.g. `Deposit between $10 and $1,000 to get a $100 bonus` -> `100`):** `stronger-than-spec`
   - Verified in `economics.ts:32-35,53-64`, `pinnacle_prop_limits_and_offer_ev.py:84-91,259-269`, and `promotion-offer-economics.test.ts:55-74,154-157`.
7. **REQ-S04-07 (`OFFERS.md` benchmark ladder parity: `$1,000` no-rollover -> `+100` / `take`, `$1,500` `14x` sports -> `0` / `avoid`, `$2,000` `35x` casino -> `-87.5` per `$100` / `avoid`):** `implemented`
   - Verified in `promotion-offer-economics.test.ts:14-39` and `test_dataset_and_periods.py:58-60`.
8. **REQ-S04-08 (Exact TS `estimateOfferEv` <-> Python `estimate_offer_ev_py` parity including JS `Math.round` half-up arithmetic and `note` string):** `implemented`
   - Verified in `pinnacle_prop_limits_and_offer_ev.py:293-325` and `test_rules_113_115_pinnacle_limits_devig_and_offer_ev.py:82-117`.

---

## Part B - w1-s06 (AGENT_BRIEF.md Part 3 #1-#5 Capture Backlog)

Spec: `docs/data-sources/research/2026-11-27/intel-plus/AGENT_BRIEF.md` (Part 3 `#1-#5`, lines `43-50`).

Code & Evidence Read:
- `intelligence/intel_plus_2026_11_27/engines/pinnacle_snapshot_loop.py:1-200`
- `intelligence/intel_plus_2026_11_27/engines/pinnacle_periods.py:1-105`
- `intelligence/intel_plus_2026_11_27/engines/pin_movement_summary.json`
- `intelligence/intel_plus_2026_11_27/engines/pinnacle.py:1-140` (`matchups` `by_align` at `48-68`)
- `intelligence/intel_plus_2026_11_27/engines/manufacture.py:1-223` (`rows` `WHERE s.book_id != '15'` at `66-80`, `fit_ols_ci` at `96-110`)
- `intelligence/intel_plus_2026_11_27/engines/skew_fit_summary.json`
- `intelligence/intel_plus_2026_11_27/engines/kalshi_periods.py:1-167`
- `intelligence/intel_plus_2026_11_27/engines/period_train_summary.json`
- `intelligence/intel_plus_2026_11_27/engines/dk_draftables.py:1-154`
- `intelligence/intel_plus_2026_11_27/engines/dfs.py:1-157`
- `intelligence/intel_plus_2026_11_27/engines/dk_ownership.py:1-245`
- `intelligence/intel_plus_2026_11_27/engines/ownership_labels.json`
- `intelligence/intel_plus_2026_11_27/engines/tests/test_dk_and_snapshot.py:1-395`
- `intelligence/intel_plus_2026_11_27/engines/tests/test_dataset_and_periods.py:43-56`

Searches Run:
- `rg -n "teamtotal_home|book_id != '15'|by_align|calibrate_rank_curve_exponent" intelligence/intel_plus_2026_11_27/engines`

### Requirement Verdicts - w1-s06 (5 Total: 4 `implemented`, 1 `partial`)

1. **REQ-S06-01 (Part 3 `#1`: `pinnacle_snapshot_loop.py` + `pinnacle_periods.py` separating `teamtotal_home` vs `teamtotal_away`; `pin_movement_summary.json` `3,534` rows / `574` series `>= 6` snapshots):** `implemented`
   - Verified in `pinnacle_periods.py:31-93`, `pinnacle_snapshot_loop.py:50-170`, and `test_dk_and_snapshot.py:118-215,308-352`.
2. **REQ-S06-02 (Part 3 `#2`: `pinnacle.py` `by_align` `home`/`away` participant alignment + `manufacture.py` `WHERE s.book_id != '15'` sharp-book exclusion + `n = 238..244` OLS `95%` CIs):** `implemented`
   - Verified in `pinnacle.py:58-68`, `manufacture.py:66-147`, `skew_fit_summary.json`, `test_dataset_and_periods.py:43-50`, and revert-proof offline unit tests in `test_dk_and_snapshot.py:217-284` (testing both `book_id='15'` outlier exclusion and `P_mod.matchups` `by_align` `away`/`home` mapping).
3. **REQ-S06-03 (Part 3 `#3`: `kalshi_periods.py` `6,491` settled period rows across `1H`, `1Q-4Q`, `1I`, `F5` with non-zero `close_ts`):** `implemented`
   - Verified in `kalshi_periods.py:56-165`, `period_train_summary.json`, `test_dataset_and_periods.py:52-56`, and `test_dk_and_snapshot.py:355-368`.
4. **REQ-S06-04 (Part 3 `#4`: `dk_draftables.py` `399` active W12 players + `dfs.py` DST salary reservation so `8/8` slots fill under `$50,000`):** `implemented`
   - Verified in `dk_draftables.py:54-120`, `dfs.py:73-127`, and `test_dk_and_snapshot.py:21-86`.
5. **REQ-S06-05 (Part 3 `#5`: `"Ownership: post-lock contest standings -> real ownership labels"` in `AGENT_BRIEF.md:49`):** `partial`
   - `dk_ownership.py:42-245` implements full post-lock contest standings CSV parsing (`parse_standings_csv` supporting both explicit `%Drafted` columns and lineup-string reconstruction), authenticated live fetch (`fetch_standings_csv_with_cookie` via `--contest-id` + `--cookie-file`), and rank-curve calibration (`calibrate_rank_curve_exponent`, `evaluate_against_proxy`), verified in `test_dk_and_snapshot.py:88-116,286-307`. However, because DraftKings' `exportfullstandingscsv` endpoint returns HTTP `401` to unauthenticated headless requests (recorded in `ownership_labels.json:3`), the tracked `ownership_labels.json:1-49` artifact is currently populated from the 6-row `cmain7-tnf-ownership-proj-vs-actual.csv` benchmark table rather than a full multi-contest post-lock standings export, making end-to-end artifact coverage `partial` until an operator-authenticated post-lock contest CSV is ingested.
