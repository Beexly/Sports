# Per-Requirement Spec Compliance: w1-s07 & w1-s08 (Unified Engine v6 Workstreams A, B, C)

Spec: `docs/engine/research/2026-11-28/unified-v6-calibration-fusion-epoch-and-growth-architecture.md` (Sections 1-4) & `AGENTS.md` (Doctrines 2, 4, 6 & Stage-5 Release Law).

Code & Evidence Read:
- `intelligence/markets/score_dist_v2.py:1-665`
- `intelligence/markets/market_fusion_v2.py:1-345`
- `intelligence/markets/prop_calibration_v2.py:1-365`
- `intelligence/engine/canonical_unified_engine.py:265-412`
- `intelligence/engine/unified_stack_orchestrator.py:485-688`
- `apps/web/lib/cron/noon-window-guard.ts:1-165`
- `apps/web/lib/cron/__tests__/noon-window-guard.test.ts:1-110`
- `apps/web/lib/packages/__tests__/unlock-cookie.test.ts:1-75`
- `scripts/ops/audit_epoch1_counterfactual_vs_v6.py:1-455`
- `data/audits/epoch1_counterfactual_vs_v6_audit_2026_11_28.json`
- `intelligence/markets/tests/test_score_dist_fusion_and_prop_cal_v2.py:1-665`

Searches Run:
- `rg -n "evaluate_play_on_canonical_spine|evaluate_v6_calibrated_fusion_and_prop_guard" intelligence scripts tests`
- `rg -n "canMintSignalPicksNow|chicagoWallClock" apps/web`

## w1-s07 Requirement Verdicts (Workstream A: `score_dist_v2.py` & `market_fusion_v2.py`)

1. **REQ-S07-01 (Strict chronological `date_iso < as_of_date` Ridge GLM with zero-sum identifiability and `team_param_se`):** `implemented` (`score_dist_v2.py:88-215`, `test_score_dist_fusion_and_prop_cal_v2.py:38-88`).
2. **REQ-S07-02 (NHL Stage-A NB2/Dixon-Coles + Stage-B OT/SO & 1/2-goal ENG transition operator with `p_reg_home + p_reg_draw + p_reg_away == 1.0` and zero final ties):** `implemented` (`score_dist_v2.py:242-355`, `test_score_dist_fusion_and_prop_cal_v2.py:91-130,560-565`).
3. **REQ-S07-03 (NFL/NCAAF Stern predictive margin SD `sqrt(sigma_game^2 + sigma_param^2)` + `{3, 7, 6, 10, 14}` key-number mass):** `implemented` (`score_dist_v2.py:358-420`, `test_score_dist_fusion_and_prop_cal_v2.py:132-145`).
4. **REQ-S07-04 (NBA pace x efficiency + intentional-foul `+1.8` & `~6%` `+14.5` OT right-tail mixture on offset `100..340` integer grid):** `implemented` (`score_dist_v2.py:423-490`, `test_score_dist_fusion_and_prop_cal_v2.py:455-459`).
5. **REQ-S07-05 (Exact Murphy 1973 Brier decomposition `Brier = Reliability - Resolution + Uncertainty` & purged OOF `LogitTempCalibrator` with `math.isfinite` parameter guards):** `implemented` (`score_dist_v2.py:493-660`, `test_score_dist_fusion_and_prop_cal_v2.py:148-198`).
6. **REQ-S07-06 (Offset log-odds fusion `offset_logit_fuse` with `1.0 * logit(p_market_shin)`, `w_eff <= 0.45` pro cap, and `math.isfinite` validation):** `implemented` (`market_fusion_v2.py:48-120`, `test_score_dist_fusion_and_prop_cal_v2.py:200-212,555-559`).
7. **REQ-S07-07 (Unconfirmed-starter Injury Shock Guard collapsing `w_eff -> 0.0` when `starter_confirmed == False` and `|delta_logit| >= 0.65`, plus purged nested walk-forward & 3-leg promotion gate):** `implemented` (`market_fusion_v2.py:80-340`, `test_score_dist_fusion_and_prop_cal_v2.py:213-253,478-494`).

## w1-s08 Requirement Verdicts (Workstreams B & C: Props, Canonical Spine, Cadence, Epoch Audit)

1. **REQ-S08-01 (`KalshiBinaryCalibrator` vs `SportsbookTwoWayPropCalibrator` strict `market_family` separation, `effective_b == 0.0` for `n < 1,000`, `p_over + p_under == 1.0` for all `n`, and `RESEARCH_LEARN_ONLY_NO_COMMERCIAL_REDISTRIBUTION` softness map):** `implemented` (`prop_calibration_v2.py:40-360`, `test_score_dist_fusion_and_prop_cal_v2.py:255-312,460-477`).
2. **REQ-S08-02 (Signed Rule 113 `< 0.0409` Pinnacle prop hold floor veto & `$250` vs `$1,000` `limit_usd` Kelly cap):** `implemented` (`unified_stack_orchestrator.py:586-590,644-649`, `test_rules_113_115_pinnacle_limits_devig_and_offer_ev.py:19-45,104-114`).
3. **REQ-S08-03 (`canonical_unified_engine.py` pre-Stage-5 v6 fusion whenever `p_dist_raw`, prop calibrators, or unconfirmed starters apply, and `p_mean == p_fused_v6` coherence on situational-only calls):** `implemented` (`canonical_unified_engine.py:279-410`, `test_score_dist_fusion_and_prop_cal_v2.py:566-625`).
4. **REQ-S08-04 (`noon-window-guard.ts` `02:30-06:30 CT` Neon Sleep Window block across standard runs and automated overrides `GSE_ALLOW_OFF_CADENCE_MINT`/`?sealWindow=1`/`?forceWindow=true`/`?eventAlert=1`, preserving manual `?lockWindow=1` per `unlock-cookie.test.ts`, plus Saturday NCAAF & Sun/Mon openers + conjunction `eventAlert=1`):** `implemented` (`noon-window-guard.ts:75-160`, `noon-window-guard.test.ts:18-108`, `unlock-cookie.test.ts:60-67`).
5. **REQ-S08-05 (`audit_epoch1_counterfactual_vs_v6.py` `1,255` deduplicated OOS game-markets from `2,386` dated sides, `|american_odds| >= 100`, frozen read-only Ledger 1, Law-5 pushes at `0.0u`, `95.27%` avoided-loss rate, `0.2430 -> 0.2425` Brier, and `0.2595 -> 0.2534` unpaired disclosure):** `implemented` (`audit_epoch1_counterfactual_vs_v6.py:120-440`, `epoch1_counterfactual_vs_v6_audit_2026_11_28.json`, `unified-v6-calibration-fusion-epoch-and-growth-architecture.md:54-58`).
6. **REQ-S08-06 (Strict Rule 114 per-sport promotion gate evaluation `rule_114_no_cross_sport_pooling: true` + deterministic SHA-256 Merkle slate sealer `seal_epoch2_slate`):** `implemented` (`audit_epoch1_counterfactual_vs_v6.py:290-395`, `test_score_dist_fusion_and_prop_cal_v2.py:586-662`).
