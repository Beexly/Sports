# Per-Requirement Spec Compliance: w1-s07 & w1-s08 (Unified Engine v6 Workstreams A, B & C)

Canonical combined contract view for `w1-s07` (`requirements/w1-s07-v6-score-fusion.md`) and `w1-s08` (`requirements/w1-s08-v6-props-cadence-epoch.md`).

---

## Part A - w1-s07 (Unified Engine v6 Workstream A: score_dist_v2 & market_fusion_v2)

Spec: `docs/engine/research/2026-11-28/unified-v6-calibration-fusion-epoch-and-growth-architecture.md` (Sections 1-2).

Code & Evidence Read:
- `intelligence/markets/score_dist_v2.py:1-827`
- `intelligence/markets/market_fusion_v2.py:1-391`
- `intelligence/calibration/oof_logit_temp_calibration.py:1-240` (`LogitTempCalibrator.__init__` at `109-136`)
- `intelligence/markets/tests/test_score_dist_fusion_and_prop_cal_v2.py:1-761`

Searches Run:
- `rg -n "def fit_weighted_glm_ratings|def nhl_regulation_ot_eng_matrix|def football_key_number_dist|def nba_pace_ot_dist|def mlb_nb2_dist|def murphy_brier_decomposition|def calibrate_score_dist_oof" intelligence/markets/score_dist_v2.py`
- `rg -n "def offset_logit_fuse|def fit_nested_walkforward_fusion|def evaluate_fusion_promotion_gate" intelligence/markets/market_fusion_v2.py`

### Requirement Verdicts - w1-s07 (7 Total: 7 `implemented`)

1. **REQ-S07-01 (Strict chronological `date_iso < as_of_date` Ridge GLM with zero-sum identifiability and inverse-Hessian `team_param_se`):** `implemented`
   - Verified in `score_dist_v2.py:118-306` and `test_score_dist_fusion_and_prop_cal_v2.py:63-115`.
2. **REQ-S07-02 (NHL Stage-A NB2/Dixon-Coles + Stage-B OT/SO & 1/2-goal ENG transition operator with `math.isfinite` rate guards, `p_reg_home + p_reg_draw + p_reg_away == 1.0`, and zero final ties):** `implemented`
   - Verified in `score_dist_v2.py:341-484` and `test_score_dist_fusion_and_prop_cal_v2.py:159-198,563-573`.
3. **REQ-S07-03 (NFL/NCAAF Stern predictive margin SD `sqrt(sigma_game^2 + sigma_param^2)` + `{3, 7, 6, 10, 14}` key-number mass + `math.isfinite` guards):** `implemented`
   - Verified in `score_dist_v2.py:487-554`.
4. **REQ-S07-04 (NBA pace x efficiency + intentional-foul `+1.8` & `~6%` `+14.5` OT right-tail mixture on offset `100..340` integer grid + MLB NB2 kernel with `math.isfinite` guards):** `implemented`
   - Verified in `score_dist_v2.py:557-712` and `test_score_dist_fusion_and_prop_cal_v2.py:455-459,565-566`.
5. **REQ-S07-05 (Exact Murphy 1973 Brier decomposition `Brier = Reliability - Resolution + Uncertainty` & purged OOF `LogitTempCalibrator` with `math.isfinite` parameter guards on `a_0, b_0, b_min, b_max`):** `implemented`
   - Verified in `score_dist_v2.py:715-827`, `intelligence/calibration/oof_logit_temp_calibration.py:109-136`, and `test_score_dist_fusion_and_prop_cal_v2.py:117-157,559-562`.
6. **REQ-S07-06 (Offset log-odds fusion `offset_logit_fuse` with `1.0 * logit(p_market_shin)`, `w_eff <= 0.45` pro cap, and `math.isfinite` validation):** `implemented`
   - Verified in `market_fusion_v2.py:42-105` and `test_score_dist_fusion_and_prop_cal_v2.py:200-212,555-558`.
7. **REQ-S07-07 (Unconfirmed-starter Injury Shock Guard collapsing `w_eff -> 0.0` when `starter_confirmed == False` and `|delta_logit| >= 0.65`, plus purged nested walk-forward & 3-leg promotion gate):** `implemented`
   - Verified in `market_fusion_v2.py:76-391` and `test_score_dist_fusion_and_prop_cal_v2.py:213-253,478-494`.

---

## Part B - w1-s08 (Unified Engine v6 Workstreams B & C: Props, Canonical Spine, Cadence, Epoch Audit)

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

### Requirement Verdicts - w1-s08 (6 Total: 6 `implemented`)

1. **REQ-S08-01 (`KalshiBinaryCalibrator` vs `SportsbookTwoWayPropCalibrator` strict `market_family` separation, `effective_b == 0.0` for `n < 1,000`, `p_over + p_under == 1.0` for all `n`, `scan_two_way_props`, and `RESEARCH_LEARN_ONLY_NO_COMMERCIAL_REDISTRIBUTION` softness map):** `implemented`
   - Verified in `prop_calibration_v2.py:122-541` and `test_score_dist_fusion_and_prop_cal_v2.py:255-312,460-477`.
2. **REQ-S08-02 (Signed Rule 113 `< 0.0409` Pinnacle prop hold floor veto & `$250` vs `$1,000` `limit_usd` Kelly cap, with `prop_limit_usd <= 0 -> 0.0`):** `implemented`
   - Verified in `unified_stack_orchestrator.py:584-597,650-656`, `test_rules_113_115_pinnacle_limits_devig_and_offer_ev.py:19-45,118-148`, and `test_score_dist_fusion_and_prop_cal_v2.py:665-685`.
3. **REQ-S08-03 (`canonical_unified_engine.py` exact `p_mean == p_fused_v6` + Stage-5 + Kelly coherence across all caller paths while fusing un-clamped v6 probabilities directly with `p_coach_sim` and preserving `CONFLICT_WIDENED_CI`):** `implemented`
   - Verified in `canonical_unified_engine.py:279-510` and strict `==` assertions in `test_score_dist_fusion_and_prop_cal_v2.py:574-725` (testing moderate `p_dist_raw=0.51`, extreme `p_dist_raw=0.92` Stage-5 quarantine, `p_coach_sim=0.41` conflict veto, un-clamped `p_coach_sim=0.72` + `p_dist_raw=0.92` quarantine, `prop_limit_usd=0.0`, situational-only passthrough, and unconfirmed-starter shock).
4. **REQ-S08-04 (`noon-window-guard.ts` `02:30-06:30 CT` Neon Sleep Window block across standard runs and automated overrides `GSE_ALLOW_OFF_CADENCE_MINT`/`?sealWindow=1`/`?forceWindow=true`/`?eventAlert=1`, preserving manual `?lockWindow=1` per `unlock-cookie.test.ts`, plus Saturday NCAAF & Sun/Mon openers + conjunction `eventAlert=1`):** `implemented`
   - Verified in `noon-window-guard.ts:82-148`, `noon-window-guard.test.ts:15-109`, and `unlock-cookie.test.ts:42-69`.
5. **REQ-S08-05 (`audit_epoch1_counterfactual_vs_v6.py` `1,255` deduplicated OOS game-markets from `2,386` dated sides, `|american_odds| >= 100`, frozen read-only Ledger 1, Law-5 pushes at `0.0u`, per-sport `non_prop_by_sport` OOF calibration, `95.13%` (`0.951289`) avoided-loss rate, `0.2430 -> 0.2425` Brier, and `0.2595 -> 0.2534` unpaired disclosure):** `implemented`
   - Verified in `audit_epoch1_counterfactual_vs_v6.py:108-569` (per-sport `non_prop_by_sport` OOF loop at `136-175`, deduplication & unpaired disclosure in `main()` at `442-565`), `epoch1_counterfactual_vs_v6_audit_2026_11_28.json`, and `unified-v6-calibration-fusion-epoch-and-growth-architecture.md:54-58`.
6. **REQ-S08-06 (Strict Rule 114 per-sport promotion gate evaluation `rule_114_no_cross_sport_pooling: true` + deterministic SHA-256 Merkle slate sealer `seal_epoch2_slate`):** `implemented`
   - Verified in `audit_epoch1_counterfactual_vs_v6.py:295-440` and `test_score_dist_fusion_and_prop_cal_v2.py:727-760`.
