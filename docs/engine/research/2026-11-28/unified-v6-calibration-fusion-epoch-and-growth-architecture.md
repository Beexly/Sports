# Unified Engine v6: Score-Distribution Calibration, Offset Log-Odds Market Fusion, Decoupled Prop Calibrators, Three-Ledger Epoch Audit, and FTC-Compliant Referral Architecture (2026-11-28)

## 1. Root-Cause Diagnosis: Why Uncalibrated Generative Score Models Blow Up Brier Even When Directional Accuracy Improves

Under the exact Murphy (1973) Brier Score partition:

`Brier = Reliability - Resolution + Uncertainty`

Standalone generative score-rate models suffer from the plug-in variance illusion: treating noisy finite-sample attack/defense estimates as exact constants with Poisson variance `Var(Y) = mu`. Even when opponent-quality adjustment raises directional accuracy (`Resolution` improves), stretching predicted margins pushes raw probabilities toward `0` and `1`, inflating the `Reliability` penalty faster than `Resolution` grows (e.g. `53%` NBA ATS accuracy paired with overconfident `p ~ 0.71` yields `0.265+` Brier, worse than a `0.2500` coin flip).

### Fixes Landed in `intelligence/markets/score_dist_v2.py`
1. **Strict Chronological Zero-Leakage Opponent-Adjusted Ridge GLM (`fit_weighted_glm_ratings`):**
   - Fits exclusively on games with `date_iso < as_of_date` (verified via future-corruption invariance test).
   - Exponential half-life decay + L2 Ridge regularization with zero-sum identifiability (`sum(attack_i) = 0`) + inverse-Hessian parameter estimation variance `team_param_se` + optional SOG/xG PDO-denoising blend.
2. **League-Specific Structural Score Kernels:**
   - `nhl_regulation_ot_eng_matrix`: Stage A Bivariate NB2/Poisson + Dixon-Coles low-score `rho` (`0..12` regulation goals), mapped through Stage B exact Game-End Transition Operator (`i == j` -> deterministic `+1` OT/SO goal with zero final tie mass; `|i - j| in {1, 2}` -> conditional Empty-Net Goal and 6v5 tie-to-OT transitions) + exact push-conditional totals `P(Over | X != L) = P(X > L) / (1 - P(X = L))`.
   - `football_key_number_dist` (`NFL` / `NCAAF`): Stern (1991) / Glickman-Stern predictive margin SD `sqrt(sigma_game^2 + sigma_param^2)` (`13.6` NFL, `15.8` NCAAF) mixed with empirical key-number landing mass at `{3, 7, 6, 10, 14}` (`>5%` push mass on `-3.0` spreads).
   - `nba_pace_ot_dist`: Tempo x Efficiency margin (`sigma_game = 12.2`) + close-game intentional-foul (`+1.8` pts) and `~6%` overtime (`+14.5` pts) right-tail total mixture evaluated on an offset `100..340` integer grid (`grid_offset = 100`).
   - `mlb_nb2_dist`: NB2 count convolution (`Var = mu + alpha * mu^2`) with extra-inning tie resolution and whole-number push conditioning.
3. **Mandatory Purged OOF Logit-Temperature Calibration (`calibrate_score_dist_oof`):**
   - Routes raw generative probabilities through `LogitTempCalibrator` with purged chronological cross-validation and shrinkage toward `(a_0 = 0.0, b_0 = 0.78)` so directional ordering is preserved while `ECE` collapses below `0.025`.

---

## 2. Injury-Aware Offset Log-Odds Market Fusion (`intelligence/markets/market_fusion_v2.py`)

Linearly averaging calibrated probabilities (`w * p_dist + (1 - w) * p_market`) is sub-sharp (Ranjan & Gneiting 2010). `market_fusion_v2.py` (`offset_logit_fuse`) fuses in log-odds space with the Shin (1992) / Power de-vigged sharp baseline locked at offset `1.0` (Satopaa et al. 2014):

`logit(p_fused) = intercept + 1.0 * logit(p_market_shin) + w_eff * (logit(p_dist_cal) - logit(p_market_shin))`

- **Bounded Pro Cap (`w_eff <= 0.45`):** Market-blind rating models never receive `1.0` replacement weight on pro sports (`NFL`, `NBA`, `NHL`, `MLB`).
- **Injury Blind-Spot Guard (`UNCONFIRMED_STARTER_INJURY_SHOCK_SHRINK_TO_MARKET`):** When `starter_confirmed == False` and `|logit(p_dist_cal) - logit(p_market_shin)| >= 0.65`, `w_eff` collapses immediately to `0.0` (`p_fused == p_market_shin`), and `canonical_unified_engine.py` / `unified_stack_orchestrator.py` emit a hard `RULE_118_UNCONFIRMED_STARTER_INJURY_SHOCK_SHRINK_TO_MARKET` veto.
- **Nested Purged Walk-Forward Gate (`fit_nested_walkforward_fusion` + `evaluate_fusion_promotion_gate`):** Enforces strict `< t_test_start` and `<= cutoff_dt` inner-fold boundaries, evaluating outer OOS Brier, Log-Loss, ECE, and date-clustered Diebold-Mariano + paired cluster bootstrap `95% CI` (`EXPERIMENTAL_SHADOW` until `>= 300` OOS samples pass all 3 legs).

---

## 3. Decoupled Two-Calibrator Prop Architecture (`intelligence/markets/prop_calibration_v2.py`)

Settled Kalshi multi-strike prop ladders carry a `~23-28%` `YES` base rate (`6,491` rows in `period_train_summary.json`: `27.95%` `YES`), producing a negative Platt intercept (`b = -0.461` paired with date-split `a = 0.792`). Importing that negative Kalshi intercept onto balanced two-way sportsbook Over/Under lines (`-110/-110`) fabricated a `-13.8` prob-pt cliff (`0.62 -> 0.482`) and phantom Under edges.

`prop_calibration_v2.py` enforces strict separation:
- **`KalshiBinaryCalibrator` (`market_family="KALSHI_BINARY"`):** Applies `(a = 0.792, b = -0.461)` exclusively to Kalshi binary contracts; raises `ValueError` if called on `SPORTSBOOK_TWO_WAY`.
- **`SportsbookTwoWayPropCalibrator` (`market_family="SPORTSBOOK_TWO_WAY"`):** Locks `effective_b = 0.0` (`SYMMETRIC_TEMP_ONLY`) in both prediction and OOF fitting (`fit_from_settled_boxscores`) until `>= 1,000` real date-split box-score settlements exist (`FULL_LOGIT_TEMP_INTERCEPT`), and defines `p_under_cal = 1.0 - p_over_cal` in `calibrate_two_way` so `p_over + p_under == 1.0` holds identically for all `(a, b)`, while enforcing the Rule 113 `4.09%` Pinnacle prop hold floor and `RESEARCH_LEARN_ONLY_NO_COMMERCIAL_REDISTRIBUTION` source tags across the 5-league softness map.

---

## 4. Pricing Sidecar, Cadence Unblock & Three-Ledger Historical Epoch Audit

1. **Pricing Desk Upgrade (`gse-ml-service/app/models/pricing.py` & `app/main.py`):**
   - Added `devig_shin` (Shin 1992) and `devig_power` (Clarke, Kovalchik & Ingram 2017) alongside multiplicative de-vigging, plus `baker_mchale_kelly` (Baker & McHale 2013 parameter-uncertainty shrinkage `edge^2 / (edge^2 + d^2 * se^2)` combined with Pinnacle `$250` vs `$1,000` `limit_usd` liquidity scaling and `limit_usd <= 0 -> 0.0`), `desks.pricing` health reporting on `GET /health`, and `422` rejection on conflicting `fair` + `two_way_prices`. `21/21` `pytest` green (`test_pricing_api.py`).
   - Re-fitted `manufacture.py` liability skew across `n = 238..244` distinct same-window game-sides (`moneyline` slope `-0.1043` prob pts, `spread` slope `-0.0538` pts, `total` slope `-0.0003` pts) after fixing an inverted `participants[0]`/`participants[1]` `home`/`away` alignment in `pinnacle.py`.
2. **Cadence Unblock (`apps/web/lib/cron/noon-window-guard.ts`):**
   - Added Saturday NCAAF seal windows (`09:00`, `11:00`, `14:00` CT), Sunday NCAAF opener capture (`18:30` CT), Monday morning NFL opener capture (`08:30` CT), `02:30-06:30` CT Neon Sleep Window protection across standard runs and automated overrides (`GSE_ALLOW_OFF_CADENCE_MINT`, `?sealWindow=1`, `?forceWindow=true`, `?eventAlert=1`, while preserving explicit manual `?lockWindow=1` / `?forceLockWindow=true` per `unlock-cookie.test.ts`), and conjunction-gated event-driven alert override requiring BOTH `GSE_ENABLE_EVENT_DRIVEN_ALERTS="true"` AND `?eventAlert=1`.
3. **Three-Ledger Epoch Counterfactual Audit (`scripts/ops/audit_epoch1_counterfactual_vs_v6.py`, `data/audits/epoch1_counterfactual_vs_v6_audit_2026_11_28.json`):**
   - Audited `1,255` deduplicated OOS game-market candidates (`one_candidate_per_game_market: true` selected from `2,386` raw dated two-way de-vigged holdout sides with `date > 20261110` in `intelligence/intel_plus_2026_11_27/engines/train_devig.jsonl` across `NCAAF`, `NHL`, `NBA`, `NFL`, `NCAAB` - zero synthetic `0.50` market fair or fabricated dates, sign-crossing averaged odds converted from implied probability so `|american_odds| >= 100`) with Ledger 1 frozen read-only (`status: "FROZEN_AND_ARCHIVED_READ_ONLY"`, `merged_into_live_record: false`), per-sport Rule 114 + Rule 117 purged OOF Logit-Temp calibration (`calibrate_score_dist_oof`) on non-prop markets, strict Rule 114 per-sport promotion gates (`rule_114_no_cross_sport_pooling: true`), and Law-5 pushes graded at `0.0u`:
     - **Avoided-Loss Rate (`avoided_loss_rate`):** `95.13%` (`0.951289`) of naive holdout losses were converted into `PASS` before kickoff by per-sport v6 calibration + Sniper-5 conjunction gating.
     - **Proper Score Improvement vs Sharp Fair:** OOS Brier improved vs de-vigged market fair from `market_fair_brier = 0.2430` to `v6_brier = 0.2425` (`epoch1_brier = 0.2423`), paired with deterministic SHA-256 Merkle slate sealing (`seal_epoch2_slate`) for Epoch 2 Tier-A slates (`NCAAF`, `NFL`, `NHL`). Unpaired legacy calibration records (`scripts/calibration-offline/data/real-all.jsonl`, `n = 2,662`, `0.2595 -> 0.2534`) are recorded separately with `promotion_eligible: false`.

---

## 5. Affiliate-Free Calculators & FTC-Compliant Referral Ladder (`/tools/promo-ev`, `/rewards`, `/api/referrals`)

- **`/tools/promo-ev` (`apps/web/app/tools/promo-ev/`):** Public, zero-login, affiliate-free Promo EV & Rollover Calculator (the 8th calculator on `/tools`) powered by `apps/web/lib/promotions/economics.ts` (`0x` explicit no-rollover display, decimal/bidirectional/plural rollover parsing with left numeric boundary, qualifying stake/deposit exclusion).
- **`/rewards`, `apps/web/app/api/referrals/route.ts`, & `apps/web/lib/referrals/referral-ladder.ts`:** Double-opt-in `0 / 1 / 3 / 5 / 10` referral milestone ladder with `?ref=` landing attribution, sanctioned `clientIp(req)` rate limiting, pending-invite client IP persistence across server-to-server `CRON_SECRET` confirmations, Gmail dot/`+alias` canonicalization, trailing DNS dot stripping, disposable-domain + subdomain blocking, self-referral blocking, backdate-proof per-IP 24h velocity cap, pre-link FTC `16 CFR 255.5` material-connection disclosure, and contractual **Credit-Back Replacement Slate Pass** settlement (`<= 0.00u` net -> `100%` replacement credit or `$35` upgrade credit) wired directly to `apps/web/lib/billing/store-credit-ledger.ts`.

## References
- Murphy, A. H. (1973). A New Vector Partition of the Probability Score. *Journal of Applied Meteorology*.
- Shin, H. S. (1992). Prices of State Contingent Claims with Insider Traders. *Economic Journal*.
- Dixon, M. J., & Coles, S. G. (1997). Modelling Association Football Scores and Inefficiencies in the Football Betting Market. *JRSS-C*.
- Stern, H. (1991) & Glickman, M. E., & Stern, H. S. (1998). A State-Space Model for National Football League Scores. *JASA*.
- Ranjan, R., & Gneiting, T. (2010). Combining Probability Forecasts. *JRSS-B*.
- Satopaa, V., Baron, J., Foster, D. P., Mellers, B. A., Tetlock, P. E., & Ungar, L. H. (2014). Combining Multiple Probability Predictions Using a Simple Logit Model. *International Journal of Forecasting*.
- Baker, R. D., & McHale, I. G. (2013). Optimal Betting Under Parameter Uncertainty: Improving the Kelly Criterion. *Decision Analysis*.
- Clarke, S., Kovalchik, S., & Ingram, M. (2017). Adjusting Bookmaker's Odds to Allow for Overround.
- Guo, C., Pleiss, G., Sun, Y., & Weinberger, K. Q. (2017). On Calibration of Modern Neural Networks. *ICML*.
- Kaunitz, L., Zhong, S., & Kreiner, J. (2017). Beating the Bookies with Their Own Numbers (`arXiv:1710.02824`).
