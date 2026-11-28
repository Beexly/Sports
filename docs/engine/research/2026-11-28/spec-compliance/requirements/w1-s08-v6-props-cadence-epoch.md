# Per-Requirement Spec Compliance: w1-s08 (Unified Engine v6 Workstreams B & C: Props, Canonical Spine, Cadence, Epoch Audit)

Spec: `docs/engine/research/2026-11-28/unified-v6-calibration-fusion-epoch-and-growth-architecture.md` (Sections 3-4) & `AGENTS.md` (Doctrines 2, 4, 6 & Stage-5 Release Law).

Code & Evidence Read:
- `intelligence/markets/prop_calibration_v2.py:1-541`
- `intelligence/engine/canonical_unified_engine.py:256-511`
- `intelligence/engine/unified_stack_orchestrator.py:415-694`
- `apps/web/lib/cron/noon-window-guard.ts:1-148`
- `apps/web/lib/cron/__tests__/noon-window-guard.test.ts:1-109`
- `apps/web/lib/packages/__tests__/unlock-cookie.test.ts:1-69`
- `scripts/ops/audit_epoch1_counterfactual_vs_v6.py:1-569`
- `data/audits/epoch1_counterfactual_vs_v6_audit_2026_11_28.json`
- `intelligence/markets/tests/test_score_dist_fusion_and_prop_cal_v2.py:255-761`
- `tests/test_rules_113_115_pinnacle_limits_devig_and_offer_ev.py:1-151`

Searches Run:
- `rg -n "evaluate_play_on_canonical_spine|evaluate_v6_calibrated_fusion_and_prop_guard" intelligence scripts tests`
- `rg -n "canMintSignalPicksNow|chicagoWallClock" apps/web`

## Requirement Verdicts (6 Total: 6 `implemented`)

1. **REQ-S08-01 (`KalshiBinaryCalibrator` vs `SportsbookTwoWayPropCalibrator` strict `market_family` separation, `effective_b == 0.0` for `n < 1,000`, `p_over + p_under == 1.0` for all `n`, `scan_two_way_props`, and `RESEARCH_LEARN_ONLY_NO_COMMERCIAL_REDISTRIBUTION` softness map):** `implemented`
   - Verified in `prop_calibration_v2.py:122-541` and `test_score_dist_fusion_and_prop_cal_v2.py:255-312,460-477`.
2. **REQ-S08-02 (Signed Rule 113 `< 0.0409` Pinnacle prop hold floor veto & `$250` vs `$1,000` `limit_usd` Kelly cap, with `prop_limit_usd <= 0 -> 0.0`):** `implemented`
   - Verified in `unified_stack_orchestrator.py:584-597,650-656`, `test_rules_113_115_pinnacle_limits_devig_and_offer_ev.py:19-45,106-116`, and `test_score_dist_fusion_and_prop_cal_v2.py:665-685`.
3. **REQ-S08-03 (`canonical_unified_engine.py` exact `p_mean == p_fused_v6` + Stage-5 + Kelly coherence across all caller paths while fusing un-clamped v6 probabilities directly with `p_coach_sim` and preserving `CONFLICT_WIDENED_CI`):** `implemented`
   - Verified in `canonical_unified_engine.py:279-510` and strict `==` assertions in `test_score_dist_fusion_and_prop_cal_v2.py:574-725` (testing moderate `p_dist_raw=0.51`, extreme `p_dist_raw=0.92` Stage-5 quarantine, `p_coach_sim=0.41` conflict veto, un-clamped `p_coach_sim=0.72` + `p_dist_raw=0.92` quarantine, `prop_limit_usd=0.0`, situational-only passthrough, and unconfirmed-starter shock).
4. **REQ-S08-04 (`noon-window-guard.ts` `02:30-06:30 CT` Neon Sleep Window block across standard runs and automated overrides `GSE_ALLOW_OFF_CADENCE_MINT`/`?sealWindow=1`/`?forceWindow=true`/`?eventAlert=1`, preserving manual `?lockWindow=1` per `unlock-cookie.test.ts`, plus Saturday NCAAF & Sun/Mon openers + conjunction `eventAlert=1`):** `implemented`
   - Verified in `noon-window-guard.ts:82-148`, `noon-window-guard.test.ts:15-109`, and `unlock-cookie.test.ts:42-69`.
5. **REQ-S08-05 (`audit_epoch1_counterfactual_vs_v6.py` `1,255` deduplicated OOS game-markets from `2,386` dated sides, `|american_odds| >= 100`, frozen read-only Ledger 1, Law-5 pushes at `0.0u`, per-sport `non_prop_by_sport` OOF calibration, `95.13%` (`0.951289`) avoided-loss rate, `0.2430 -> 0.2425` Brier, and `0.2595 -> 0.2534` unpaired disclosure):** `implemented`
   - Verified in `audit_epoch1_counterfactual_vs_v6.py:108-569` (per-sport `non_prop_by_sport` OOF loop at `136-175`, deduplication & unpaired disclosure in `main()` at `442-565`), `epoch1_counterfactual_vs_v6_audit_2026_11_28.json`, and `unified-v6-calibration-fusion-epoch-and-growth-architecture.md:54-58`.
6. **REQ-S08-06 (Strict Rule 114 per-sport promotion gate evaluation `rule_114_no_cross_sport_pooling: true` + deterministic SHA-256 Merkle slate sealer `seal_epoch2_slate`):** `implemented`
   - Verified in `audit_epoch1_counterfactual_vs_v6.py:295-440` and `test_score_dist_fusion_and_prop_cal_v2.py:727-760`.
