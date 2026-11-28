# Per-Requirement Spec Compliance: w1-s04 & w1-s06 (Offer Economics & Capture Backlog)

Specs:
- `docs/data-sources/research/2026-11-27/intel-plus/OFFERS.md`
- `Beexly/agent-bus/inbox/from-hermes/2026-11-28-task-108-pricing-and-offer-economics.md` (`TASK-108` Step 2)
- `docs/data-sources/research/2026-11-27/intel-plus/AGENT_BRIEF.md` (Part 3 `#1-#5`)

Code & Evidence Read:
- `apps/web/lib/promotions/economics.ts:1-130`
- `apps/web/lib/promotions/public-payload.ts:1-95`
- `intelligence/markets/pinnacle_prop_limits_and_offer_ev.py:83-109,255-321`
- `apps/web/__tests__/promotion-offer-economics.test.ts:1-225`
- `tests/test_rules_113_115_pinnacle_limits_devig_and_offer_ev.py:82-120`
- `intelligence/intel_plus_2026_11_27/engines/pinnacle_snapshot_loop.py:1-140`
- `intelligence/intel_plus_2026_11_27/engines/pinnacle_periods.py:1-120`
- `intelligence/intel_plus_2026_11_27/engines/pinnacle.py:1-110`
- `intelligence/intel_plus_2026_11_27/engines/manufacture.py:1-155`
- `intelligence/intel_plus_2026_11_27/engines/kalshi_periods.py:1-165`
- `intelligence/intel_plus_2026_11_27/engines/dk_draftables.py:1-130`
- `intelligence/intel_plus_2026_11_27/engines/dk_ownership.py:1-145`

Searches Run:
- `rg -n "estimateOfferEv|estimate_offer_ev_py|ROLLOVER_BEFORE" apps/web intelligence tests`
- `rg -n "teamtotal_home|book_id|fit_ols_ci|ownership_labels" intelligence/intel_plus_2026_11_27/engines`

## w1-s04 Requirement Verdicts (Offer Economics & Python Parity)

1. **REQ-S04-01 (`SPORTS_HOLD = 0.05`, `CASINO_HOLD = 0.045`, `FREE_PLAY_CONVERSION = 0.70`, `CASH_CONVERSION = 1.0`):** `implemented` (`economics.ts:27-30`, `pinnacle_prop_limits_and_offer_ev.py:29-32`).
2. **REQ-S04-02 (Omit `offerEconomics` when no bonus dollar amount is stated or promo is compliance-dropped):** `implemented` (`economics.ts:83-84`, `public-payload.ts:44-76`, `promotion-offer-economics.test.ts:141-220`).
3. **REQ-S04-03 (Explicit no-rollover / `0x` rollover = `0` effective rolls; unstated rollover = `1` roll; unquantified rollover mention -> `null`):** `implemented` (`economics.ts:86-100`, `pinnacle_prop_limits_and_offer_ev.py:279-295`).
4. **REQ-S04-04 (Bidirectional, decimal, plural, multi-clause max, and adjective-qualified rollovers e.g. `rollover 35x`, `wager 35x`, `35x casino rollover`, `deposit 0x rollover, 20x bonus rollover` -> `20`):** `implemented` (`economics.ts:37-49,66-78`, `pinnacle_prop_limits_and_offer_ev.py:92-109,269-278`).
5. **REQ-S04-05 (Free-play conversion `0.70` and `take-if-cash` verdict preserved even when `"winnings paid in cash"` appears alongside `"free bet"`):** `implemented` (`economics.ts:104-106`, `pinnacle_prop_limits_and_offer_ev.py:292-295`).
6. **REQ-S04-06 (Prefix, suffix, and compound-range qualifying stake/deposit exclusion e.g. `Deposit between $10 and $1,000 to get a $100 bonus` -> `100`):** `stronger-than-spec` (`economics.ts:32-35,53-64`, `pinnacle_prop_limits_and_offer_ev.py:84-91,259-267`).
7. **REQ-S04-07 (`OFFERS.md` benchmark ladder parity: `$1,000` no-rollover -> `+100` / `take`, `$1,500` `14x` sports -> `0` / `avoid`, `$2,000` `35x` casino -> `-87.5` per `$100` / `avoid`):** `implemented` (`promotion-offer-economics.test.ts:14-39`).
8. **REQ-S04-08 (Exact TS `estimateOfferEv` <-> Python `estimate_offer_ev_py` parity including JS `Math.round` half-up arithmetic and `note` string):** `implemented` (`pinnacle_prop_limits_and_offer_ev.py:296-321`, `test_rules_113_115_pinnacle_limits_devig_and_offer_ev.py:82-115`).

## w1-s06 Requirement Verdicts (AGENT_BRIEF Part 3 #1-#5 Capture Backlog)

1. **REQ-S06-01 (Part 3 `#1`: `pinnacle_snapshot_loop.py` + `pinnacle_periods.py` separating `teamtotal_home` vs `teamtotal_away`; `pin_movement_summary.json` `3,534` rows / `574` series `>= 6` snapshots):** `implemented` (`pinnacle_periods.py:42-78`, `pinnacle_snapshot_loop.py:1-135`, `test_dk_and_snapshot.py`).
2. **REQ-S06-02 (Part 3 `#2`: `pinnacle.py` `home`/`away` participant alignment + `manufacture.py` excluding Pinnacle `book_id='15'` with `n = 238..244` OLS `95%` CIs):** `implemented` (`pinnacle.py:48-82`, `manufacture.py:55-138`, `test_leadlag_fixed.py`, `test_dataset_and_periods.py:39-46`).
3. **REQ-S06-03 (Part 3 `#3`: `kalshi_periods.py` `6,491` settled period rows across `1H`, `1Q-4Q`, `1I`, `F5`):** `implemented` (`kalshi_periods.py:18-140`, `period_train_summary.json`).
4. **REQ-S06-04 (Part 3 `#4`: `dk_draftables.py` `399` active W12 players + `dfs.py` DST salary reservation so `8/8` slots always fill under `$50,000`):** `implemented` (`dk_draftables.py:1-120`, `dfs.py:92-155`, `test_dk_and_snapshot.py`).
5. **REQ-S06-05 (Part 3 `#5`: `dk_ownership.py` contest CSV parser -> `ownership_labels.json` empirical rank-curve calibration):** `implemented` (`dk_ownership.py:1-140`, `test_dk_and_snapshot.py`).
