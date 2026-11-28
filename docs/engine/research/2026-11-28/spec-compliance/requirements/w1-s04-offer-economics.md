# Per-Requirement Spec Compliance: w1-s04 (OFFERS.md, TASK-108 Step 2 & Python Parity)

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

## Requirement Verdicts (8 Total: 7 `implemented`, 1 `stronger-than-spec`)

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
