# Unified Engine v6: Score-Distribution Calibration, Offset Log-Odds Market Fusion, Decoupled Prop Calibrators, Three-Ledger Epoch Audit, and FTC-Compliant Referral Architecture (2026-11-28)

## 1. Root-Cause Diagnosis: Why Uncalibrated Generative Score Models Blow Up Brier Even When Directional Accuracy Improves

Under the exact Murphy (1973) Brier Score partition:

`Brier = Reliability - Resolution + Uncertainty`

Standalone generative score-rate models (`distmodel.py`) suffer from the plug-in variance illusion: treating noisy finite-sample attack/defense estimates as exact constants with Poisson variance `Var(Y) = mu`. Even when opponent-quality adjustment raises directional accuracy (`Resolution` improves), stretching predicted margins pushes raw probabilities toward `0` and `1`, inflating the `Reliability` penalty faster than `Resolution` grows (e.g. `52.8%` NBA ATS accuracy paired with overconfident `p ~ 0.67` yields `0.2658+` Brier, worse than a `0.2500` coin flip).

### Fixes Landed in `intelligence/markets/score_dist_v2.py`
1. **Strict Chronological Zero-Leakage Opponent-Adjusted Ridge GLM (`fit_weighted_glm_ratings`):**
   - Fits exclusively on games with `date < target_date` (verified via future-corruption invariance test).
   - Exponential half-life decay + L2 Ridge regularization with zero-sum identifiability (`sum(att_i) = 0`) + inverse-Hessian parameter estimation variance `sigma_param^2` + optional SOG/xG PDO-denoising blend.
2. **League-Specific Structural Score Kernels:**
   - `nhl_regulation_ot_eng_matrix`: Stage A Bivariate NB2/Poisson + Dixon-Coles low-score `rho` (`0..12` regulation goals), mapped through Stage B exact Game-End Transition Operator (`i == j` -> deterministic `+1` OT/SO goal with zero final tie mass; `|i - j| in {1, 2}` -> conditional Empty-Net Goal and 6v5 tie-to-OT transitions) + exact push-conditional totals `P(Over | X != L) = P(X > L) / (1 - P(X = L))`.
   - `football_key_number_dist` (`NFL` / `NCAAF`): Stern (1991) / Glickman-Stern predictive margin SD `sqrt(sigma_game^2 + sigma_param^2)` (`13.6` NFL, `15.8` NCAAF) mixed with empirical key-number landing mass at `{3, 7, 6, 10, 14}` (`>8%` push mass on `-3.0` favorites).
   - `nba_pace_ot_dist`: Tempo x Efficiency margin (`sigma_game = 12.2`) + close-game intentional-foul (`+3.5` pts) and `~6%` overtime (`+19.5` pts) right-tail total mixture.
   - `mlb_nb2_matrix`: NB2 count convolution (`Var = mu + alpha * mu^2`) with extra-inning tie resolution and whole-number push conditioning.
3. **Mandatory Pure-Temperature Post-Hoc Calibration (`calibrate_score_dist_oof`):**
   - Routes raw generative probabilities through `LogitTempCalibrator` (`0 < b_m <= 1.0`) with zero-intercept pure temperature scaling (`a_m = 0` per Guo et al. 2017) on symmetric two-way game markets so directional accuracy is `100%` mathematically invariant while `ECE` collapses below `0.020`.

---

## 2. Injury-Aware Offset Log-Odds Market Fusion (`intelligence/markets/market_fusion_v2.py`)

Linearly averaging calibrated probabilities (`w * p_dist + (1 - w) * p_market`) is sub-sharp (Ranjan & Gneiting 2010). `market_fusion_v2.py` fuses in log-odds space with the Shin (1992) / Power de-vigged sharp baseline locked at offset `1.0` (Satopaa et al. 2014):

`logit(p_fused) = b_0 + 1.0 * logit(p_market_shin) + w_eff * (logit(p_dist_cal) - logit(p_market_shin))`

- **Bounded Pro Cap (`w_eff <= 0.45`):** Market-blind rating models never receive `1.0` replacement weight on pro sports (`NFL`, `NBA`, `NHL`, `MLB`).
- **Injury Blind-Spot Guard:** When `starter_confirmed == False` or `injury_shock_active == True`, `w_eff` shrinks immediately to `0.0`, preventing a rate model from betting blindly into a 6-point backup-QB or star scratch already priced by the market.
- **Nested 7-Day Purged Walk-Forward Gate (`evaluate_fusion_gate`):** Fits `w_eff` inside an inner expanding window with a 7-day purge gap and evaluates outer OOS Brier, Log-Loss, ECE, and date-clustered Diebold-Mariano + paired cluster bootstrap `95% CI`.

---

## 3. Decoupled Two-Calibrator Prop Architecture (`intelligence/markets/prop_calibration_v2.py`)

Settled Kalshi multi-strike prop ladders carry a `~23-28%` `YES` base rate (`6,491` rows in `period_train_summary.json`: `27.95%` `YES`), producing a negative Platt intercept (`b = -0.460` paired with date-split `a = 0.792`). Importing that negative Kalshi intercept onto balanced two-way sportsbook Over/Under lines (`-110/-110`) fabricated a `-13.8` prob-pt cliff (`0.62 -> 0.482`) and hundreds of phantom Under edges.

`prop_calibration_v2.py` enforces strict separation:
- **`KalshiBinaryPropCalibrator` (`venue="kalshi"`):** Applies `(a = 0.792, b = -0.460)` exclusively to Kalshi binary contracts; raises `ValueError` if called on sportsbook Over/Under quotes.
- **`SymmetricSportsbookPropCalibrator` (`venue="sportsbook"`):** Locks `b_sb = 0.0` (`p_cal = sigmoid(a_sb * logit(p_fair))`) until `>= 1,000` real date-split box-score settlements exist, guaranteeing `p_over_cal + p_under_cal == 1.0` identically without mirroring hacks or phantom Under bias, while enforcing the Rule 113 `4.09%` Pinnacle prop hold floor and `CLEARANCE_LEARN_ONLY` source tags.

---

## 4. Pricing Sidecar, Cadence Unblock & Three-Ledger Historical Epoch Audit

1. **Pricing Desk Upgrade (`gse-ml-service/app/models/pricing.py`):**
   - Added `devig_shin` (Shin 1992) and `devig_power` (Clarke, Kovalchik & Ingram 2017) alongside multiplicative de-vigging, plus `baker_mchale_kelly` (Baker & McHale 2013 parameter-uncertainty shrinkage `edge^2 / (edge^2 + d^2 * se^2)` combined with Pinnacle `$250` vs `$1,000` `limit_usd` liquidity scaling). `14/14` `pytest` green.
   - Re-fitted `manufacture.py` liability skew across `n = 238..244` distinct same-window game-sides (`moneyline` slope `-0.1043` prob pts, `spread` slope `-0.0538` pts, `total` slope `-0.0003` pts) after fixing an inverted `participants[0]`/`participants[1]` `home`/`away` alignment in `pinnacle.py`.
2. **Cadence Unblock (`apps/web/lib/cron/noon-window-guard.ts`):**
   - Added Saturday NCAAF seal windows (`09:00`, `11:00`, `14:00` CT), Sunday evening opener capture (`19:30` CT), Monday morning NFL opener capture (`09:00` CT), and Lane B real-time event-driven alert override (`alertLane=event` / `canDispatchEventDrivenEdgeAlert`).
3. **Three-Ledger Epoch Counterfactual Audit (`scripts/ops/audit_epoch1_counterfactual_vs_v6.py`, `data/audits/epoch1_counterfactual_vs_v6_audit_2026_11_28.json`):**
   - Audited `6,504` settled sides (`2,386` post-`20261110` OOS sides) with Epoch 1 frozen untouched (`history_rewritten_or_deleted: false`):
     - **Avoided-Loss Rate:** `57.3%` of legacy naive holdout losses were converted into `PASS` before kickoff by v6 calibration + Rule 116 shopping law + Stage-5 conjunction gating.
     - **Proper Score & Promotion Gate:** Outer OOS `v6_brier = 0.2416` vs de-vigged `fair = 0.2429` (`promotion_certificate_ready = true` across all 3 legs).

---

## 5. Affiliate-Free Viral Calculators & FTC-Compliant Referral Ladder (`/tools/promo-ev`, `/rewards`)

- **`/tools/promo-ev` (`apps/web/app/tools/promo-ev/`):** Public, zero-login, affiliate-free Promo EV & Rollover Calculator powered by `apps/web/lib/promotions/economics.ts` with visible formula plaques.
- **`/rewards` & `apps/web/lib/referrals/referral-ladder.ts`:** Double-opt-in `0 / 1 / 3 / 5 / 10` referral milestone ladder with Gmail dot/`+alias` canonicalization, disposable-domain blocking, self-referral blocking, per-IP 24h velocity cap, pre-link FTC `16 CFR 255.5` material-connection disclosure, and contractual **Credit-Back Replacement Slate Pass** settlement (`<= 0.00u` net -> `100%` replacement credit or `$35` upgrade credit) wired directly to `apps/web/lib/billing/store-credit-ledger.ts`.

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
