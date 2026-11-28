# Per-Requirement Spec Compliance: w1-s07 (Unified Engine v6 Workstream A: score_dist_v2 & market_fusion_v2)

Spec: `docs/engine/research/2026-11-28/unified-v6-calibration-fusion-epoch-and-growth-architecture.md` (Sections 1-2).

Code & Evidence Read:
- `intelligence/markets/score_dist_v2.py:1-827`
- `intelligence/markets/market_fusion_v2.py:1-391`
- `intelligence/calibration/oof_logit_temp_calibration.py:1-240` (`LogitTempCalibrator.__init__` at `109-136`)
- `intelligence/markets/tests/test_score_dist_fusion_and_prop_cal_v2.py:1-761`

Searches Run:
- `rg -n "def fit_weighted_glm_ratings|def nhl_regulation_ot_eng_matrix|def football_key_number_dist|def nba_pace_ot_dist|def mlb_nb2_dist|def murphy_brier_decomposition|def calibrate_score_dist_oof" intelligence/markets/score_dist_v2.py`
- `rg -n "def offset_logit_fuse|def fit_nested_walkforward_fusion|def evaluate_fusion_promotion_gate" intelligence/markets/market_fusion_v2.py`

## Requirement Verdicts (7 Total: 7 `implemented`)

1. **REQ-S07-01 (Strict chronological `date_iso < as_of_date` Ridge GLM with zero-sum identifiability and inverse-Hessian `team_param_se`):** `implemented`
   - Verified in `score_dist_v2.py:118-306` and `test_score_dist_fusion_and_prop_cal_v2.py:63-115`.
2. **REQ-S07-02 (NHL Stage-A NB2/Dixon-Coles + Stage-B OT/SO & 1/2-goal ENG transition operator with `math.isfinite` rate guards, `p_reg_home + p_reg_draw + p_reg_away == 1.0`, and zero final ties):** `implemented`
   - Verified in `score_dist_v2.py:341-484` and `test_score_dist_fusion_and_prop_cal_v2.py:159-198,563-574`.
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
