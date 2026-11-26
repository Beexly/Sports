# Sovereign V68 Synthesis: Forecast Verification, Conformal Seasonal Pools, SportRxiv 1087 Travel & Method Selection

Date: 2026-11-26
Scope: 16 local research artifacts + SportRxiv preprint `10.51224/SportRxiv.1087` -> Clean-Room Sovereign V68 Engine (`BK-593..BK-598`)
Status: Pure 7-bit ASCII clean-room synthesis (`LEARN_AND_REASON_ONLY` on copyrighted textbooks/preprints; zero verbatim text copied).

---

## 1. Intake Triage, SHA-256 Deduplication & Hard Quarantine Audit

Total submitted inputs: **17** (`16` local Downloads paths + `1` live SportRxiv preprint URL).
Unique valid scholarly/internal inputs: **12**. Exact SHA-256 duplicates evicted: **3**. Hard-quarantined offensive artifact: **1** (`0` bytes copied).

| Item | Size (Bytes) | SHA-256 (16-hex) | Disposition | Role / Disposition Note |
|---|---:|---|---|---|
| `https://sportrxiv.org/index.php/server/preprint/view/1087` | Live | `10.51224/SportRxiv.1087` | **INGESTED (Preprint Notice)** | Dude, Halliday & Depner (2026) NFL Melbourne/London travel strategies -> `BK-597` |
| `2605.03789v1.pdf` | 474,243 | `ecfecf3f433100f5` | **INGESTED (arXiv Preprint)** | Valery Manokhin (May 2026) Conformal Seasonal Pools -> `BK-596` |
| `revision2 (1).pdf` | 326,630 | `9123296581ef98d2` | **INGESTED (Journal)** | Stefan Siegert (QJRMS) generalized score decomposition -> `BK-593` |
| `revision2.pdf` | 326,630 | `9123296581ef98d2` | **DEDUP_EVICTED** | Exact SHA-256 duplicate of `revision2 (1).pdf` |
| `rbrier.pdf` | 179,353 | `699f225b538fb6c2` | **INGESTED (Docs/Math)** | Stata `rbrier` Yates, Sanders & Spiegelhalter formulas -> `BK-594` |
| `proper.pdf` | 1,383,571 | `471b5a701443b6fd` | **INGESTED (Paper)** | Merkle & Flores log-score GLM & Vuong comparison -> `BK-595` |
| `Poster-2016-Ruiz.pdf` | 836,724 | `45784066bc10a448` | **INGESTED (Poster)** | Ruiz, Loew & Corliss (2016) regime-switching forecast intervals -> `BK-596` |
| `ForecastVerification.pdf` | 2,653,109 | `72d29ea1bbbb27d1` | **LEARN_AND_REASON_ONLY** | Jolliffe & Stephenson (2nd ed.) Forecast Verification -> `BK-598` |
| `statistical-methods-in-the-atmospheric-sciences-0127519661.pdf` | 7,280,411 | `33920669a2acd08b` | **LEARN_AND_REASON_ONLY** | Wilks *Statistical Methods in the Atmospheric Sciences* -> `BK-598` |
| `2001-armstrong-principlesforecasting (1).pdf` | 13,182,742 | `f907b3fadbeb79e2` | **LEARN_AND_REASON_ONLY** | Armstrong (2001) *Principles of Forecasting* -> `BK-598` |
| `2001-armstrong-principlesforecasting.pdf` | 13,182,742 | `f907b3fadbeb79e2` | **DEDUP_EVICTED** | Exact SHA-256 duplicate of `2001-armstrong-principlesforecasting (1).pdf` |
| `2001-armstrong-principlesforecasting (2).pdf` | 13,182,742 | `f907b3fadbeb79e2` | **DEDUP_EVICTED** | Exact SHA-256 duplicate of `2001-armstrong-principlesforecasting (1).pdf` |
| `PoF_Selecting_Forecasting_Methods.pdf` | 125,279 | `d5f0642ae6816b94` | **LEARN_AND_REASON_ONLY** | Armstrong (2001/2009) Method Selection flowchart -> `BK-598` |
| `GSE_Sovereign_V66_Props_Walkforward_Lab.html` | 12,969 | `9502743d3ae2a8d6` | **INTERNAL_LAB_AUDITED** | Cross-verified V66-Props (`4,693` OOS props, `n=352` Pinnacle 360) |
| `GSE Pre-Game & Pre-Simulation Master Atlas (Sovereign V64).pdf` | 401,058 | `c040056dca869d77` | **INTERNAL_BASELINE_DIFF** | Baseline V64 (`583` kernels) -> superseded by V67/V68 (`625` kernels) |
| `GSE_PreGame_PreSim_Master_Atlas.html` | 97,265 | `ae705cfcb500b956` | **INTERNAL_BASELINE_DIFF** | HTML twin of V64 Master Atlas (`10,414` equations) |
| `GH_SWEEP_REPORT.md` | 18,768 | `0998b7028166f135` | **HARD_QUARANTINED** | Offensive credential-stealer / brute-force / OSINT / paywall-bypass sweep. Zero bytes copied; zero personal identifiers persisted. Defensive tool signatures added to `intelligence/governance/research_governance.py`. |

### License & Preprint Compliance Notice (`INGEST-AND-LEARN`)
- **SportRxiv 1087 (`https://sportrxiv.org/index.php/server/preprint/view/1087`, DOI `10.51224/SportRxiv.1087`):** **PREPRINT -- NOT PEER-REVIEWED.** Case study sample size is small (Melbourne SF vs LAR + historical London games), and authors explicitly caution against attributing outcomes solely to arrival timing. Accordingly, `bk597` always sets `causal_attribution_caution=True` and `case_study_small_n_warning=True` and caps EPA delta at `[-0.08, 0.0]`.
- **Manokhin (`arXiv:2605.03789`):** Non-peer-reviewed preprint; clean-room implementation (`bk596`) avoids claiming formal finite-sample split-conformal coverage guarantees under non-exchangeability, matching the paper's explicit conformal validity caveats.
- **Commercial Textbooks (`ForecastVerification.pdf`, `statistical-methods-in-the-atmospheric-sciences-0127519661.pdf`, `2001-armstrong-principlesforecasting`, `PoF_Selecting_Forecasting_Methods.pdf`):** Strictly `LEARN_AND_REASON_ONLY` under copyright doctrine -- zero copyrighted prose reproduced; standard statistical identities and methodological rules implemented cleanly in NumPy/stdlib.

---

## 2. Clean-Room Mathematical Kernels Added (`BK-593..BK-598`)

Module: `intelligence/kernels/sovereign_v68_verification_csp_yates_siegert_travel.py`

1. **`BK-593` (`bk593_siegert_generalized_score_decomposition`):** Generalized Siegert (`QJRMS`) decomposition `S = UNC - RES + REL` across Brier score, Logarithmic score, and ensemble Continuous Ranked Probability Score (`CRPS`), with quantile-binning and IRLS logistic recalibration for binary scores and affine location-scale recalibration for ensemble `CRPS`.
2. **`BK-594` (`bk594_yates_sanders_spiegelhalter_brier_audit`):** Exact Yates (1982) covariance partition (`B = Var(Y) + Var_min(F) + Var_excess(F) - 2*Cov(F,Y) + Rel_large`), Sanders (1963) grouped resolution and modified Brier score, Murphy resolution, Mann-Whitney ROC AUC, and Spiegelhalter (1986) `z`-statistic / two-sided calibration `p`-value.
3. **`BK-595` (`bk595_merkle_flores_logscore_model_comparison`):** Merkle & Flores logistic calibration GLM (`logit(P) = alpha + beta * logit(f)`), likelihood-ratio chi-square calibration test (`OVERCONFIDENT` / `UNDERCONFIDENT` / `WELL_SCALED`), AIC/BIC, and Vuong (1989) paired log-score `z`-test supporting missing/nested forecasts cleanly.
4. **`BK-596` (`bk596_manokhin_conformal_seasonal_pools`):** Training-free `CSP-Fixed` and `CSP-Adaptive` mixture sampler combining recency-weighted same-season empirical pools and signed recent calibration residual pools around a seasonal naive anchor (`w_h -> 0` automatically when seasonal cycles are absent or scarce).
5. **`BK-597` (`bk597_sportrxiv1087_intercontinental_travel_prior`):** Clean-room decomposition separating acute **journey fatigue** (flight duration x eastward/westward multiplier x exponential recovery-night decay) from **circadian desynchrony** (acclimation schedule, short-stay origin sleep retention, and nocturnal body-clock trough `23:00-07:00`).
6. **`BK-598` (`bk598_wilks_jolliffe_armstrong_verification_and_selector`):** Ranked Probability Score (`RPS`/`RPSS`), Peirce `PSS` & Heidke `HSS`, circular block-bootstrap `95%` BSS confidence intervals, PIT rank histogram chi-square uniformity diagnosis, and Armstrong (2001) forecasting-method selection & combination engine.

---

## 3. Cross-Check of Internal GSE HTML Labs & Baseline Atlas

- **`GSE_Sovereign_V66_Props_Walkforward_Lab.html` (`4,693` OOS props Weeks 4..11, `352` W11 Pinnacle 360 lines):**
  - Pooled Brier improves `-112.23 bps` vs Quantile-50 (`0.243164 -> 0.231941`) and `-81.43 bps` vs Tri-Signal (`0.240084 -> 0.231941`).
  - SmoothECE drops `-68.99%` (`0.052962 -> 0.016421`); adaptive 8-bin ECE drops `-52.85%` (`0.054903 -> 0.025885`); W11 Pinnacle 360 Brier improves `-224.71 bps` (`0.283096 -> 0.260625`).
  - Market-level caveat highlighted in the lab: `pass_yds` (`n=177`, residual `SmoothECE = 0.073054`) remains heavily noisy, reinforcing Stage-5 quarantine selectivity relative to high-precision markets (`rush_att` SmoothECE `0.008881`, `sacks` Brier `0.196382`).
- **`GSE Pre-Game & Pre-Simulation Master Atlas (Sovereign V64)` -> Sovereign V68 delta:**
  - V64 documented `583` kernels across `8` DAG stages (`10,414` equations). With V66 (`+8`), V66-Props (`+8`), V67 (`+12`, split across Frontier + Trap Radar), and Wave 7 V68 (`+6`), Sovereign catalog reaches **625 active kernels** (`122` opt-in MCP tools).

### Verified Google Drive Provenance Map (14/14 Matched via `gdrive readonly info`)

All 14 shared Google Drive URLs resolved directly to exact byte-size twins of the local Downloads corpus (`0` new uninspected documents missed):

| Google Drive File ID | Verified Filename | MIME / Reported Bytes | Disposition |
|---|---|---:|---|
| `1HDAvV6MVxLE7HMvQXGIuqTWA3EKWJueA` | `GSE_Sovereign_V66_Props_Walkforward_Lab.html` | `12,969` (`text/html`) | **MATCHED (Internal Lab)** |
| `1FD9t5RJt2E4Fe9CmrT8hihkcb-h2uskk` | `rbrier.pdf` | `179,353` (`application/pdf`) | **MATCHED (`BK-594`)** |
| `1eGc01XC0Med6fiQJGvkx7BL0-T0XHEid` | `2001-armstrong-principlesforecasting.pdf` | `13,182,742` (`application/pdf`) | **DEDUP_EVICTED (Twin #1)** |
| `1W_RV0UXTA6zUiI-USeh7bCQwsTNt0niW` | `2001-armstrong-principlesforecasting (1).pdf` | `13,182,742` (`application/pdf`) | **MATCHED (`BK-598`, Learn-Only)** |
| `1tPWood_Yl56FwF35d7l24wql-P4C2b_o` | `revision2.pdf` | `326,630` (`application/pdf`) | **DEDUP_EVICTED (Twin of `revision2 (1).pdf`)** |
| `1WeH-vIEQ5pswUssmPbUtbagzySs5w5rC` | `proper.pdf` | `1,383,571` (`application/pdf`) | **MATCHED (`BK-595`)** |
| `10EjE704fRX4ZEj1e38ul8ZJ8cMswY8-T` | `revision2 (1).pdf` | `326,630` (`application/pdf`) | **MATCHED (`BK-593`)** |
| `1nOacZB2q4WdneoazcSIBojm4tBWSTHFW` | `ForecastVerification.pdf` | `2,653,109` (`application/pdf`) | **MATCHED (`BK-598`, Learn-Only)** |
| `1QKW6wI-XUSpyOiGxzkwbDEaZ4muODw1P` | `Poster-2016-Ruiz.pdf` | `836,724` (`application/pdf`) | **MATCHED (`BK-596`)** |
| `1NAEStd9VMaDLWzgaHo6bqMnOSez4F1p9` | `2605.03789v1.pdf` | `474,243` (`application/pdf`) | **MATCHED (`BK-596`)** |
| `1FhGpSqQQELvXsgkbdAgLVRI6JCidOQ9N` | `PoF_Selecting_Forecasting_Methods.pdf` | `125,279` (`application/pdf`) | **MATCHED (`BK-598`, Learn-Only)** |
| `1Xszu44Z5q3b0WvGfVzhdp0iKQ2dBy6mh` | `2001-armstrong-principlesforecasting (2).pdf` | `13,182,742` (`application/pdf`) | **DEDUP_EVICTED (Twin #2)** |
| `1fxvUOVwJR4B7D0owTSDI8xcTUjzhp_9F` | `statistical-methods-in-the-atmospheric-sciences-0127519661.pdf` | `7,280,411` (`application/pdf`) | **MATCHED (`BK-598`, Learn-Only)** |
| `1DI8oox1McTeLS1NpUitwDdcc5WR2nyjbsWPXysUSj4s` | `GH_SWEEP_REPORT.md` | `14,822` (`vnd.google-apps.document`) | **HARD_QUARANTINED (0 bytes exported)** |
