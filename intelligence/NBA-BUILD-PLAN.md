# NBA Engine Build Plan (`intelligence/NBA-BUILD-PLAN.md`)

**Date:** 2026-11-28
**Branch:** `motif/sweep-ingestion-2026-11-14`
**Status:** DESIGN & SCOPING ONLY -- **ZERO live NBA production models or settled picks claimed on this branch.**
**Doctrine:** Matchup-first reasoning prior -> ingested NBA signals -> market de-vig price-check LAST (`weight = 0.05`, hard `cap = 0.08`). Every gap stays honestly named until measured out-of-sample.

---

## 1. Honest Inventory: What Is Already in Stock vs Missing

### Already Validated / Transferable from Repo Spine
1. **Bayesian Update & Market-Last Price-Check (`intelligence/reasoning/bayes.py`, `signals.py`):**
   - `Signal` dataclass (`domain`, `metric`, `direction`, `hypothesis`, `likelihood_ratio`, `verification`), `MarketPrior(..., prior_origin="engine_matchup", market_devig_prob=..., market_weight=0.05)`, `correlated_update()`, and `market_price_check()` (`cap = 0.08`).
   - Reused verbatim for NBA spreads, totals, moneylines, and player props (PTS/REB/AST/PRA/3PM).
2. **Corpus-Grounded NBA-Native Equations Already Extracted:**
   - **Structural Fatigue & Travel (Stephen, Yep, Fain, Yurko & Horowitz 2021, arXiv:2112.14649, 39 EQ / 1 SIT rows):**
     - Rest differential: `+0.35` net rating per rest day advantage (significant; Stage 2 `R^2 < 0.001`).
     - `3-in-4` schedule density: `-1.290` net rating (significant).
     - `3-hours-back` eastward-to-westward travel: `-1.740` net rating (significant).
     - **Proven Nulls (do NOT re-derive or add weights for):** raw flight distance (insignificant) and second leg of a back-to-back (insignificant once controlling for 3-in-4 and rest differential).
   - **Injury Dose-Response (Lewis 2018, JAT 53:503-509, cited via arXiv:2112.14649, 70k NBA games / 1.6k events):**
     - `+2.87%` injury likelihood per 96 minutes played; `-15.96%` per rest day.
   - **Adjusted Plus-Minus / RAPM & Coordinate-Descent Ridge Solvers (307 EQ rows):**
     - Bach (2024) S.7.6.1 pp. 224-231 kernel ridge; Hastie-Tibshirani-Wainwright (2015) S.5.4 coordinate descent for sparse stint-level RAPM.
   - **Within-Game Shooting Form / Hot Hand (Miller & Sanjurjo 2018, Econometrica S.3.3):**
     - Bias-corrected NBA hot-hand estimates (`+5.4 pp` 76ers `p < 0.05`, `+3..+13 pp` range).
   - **Structural Schedule Burden (arXiv:2512.16968, 203 EQ rows):**
     - Conference/travel burden asymmetries (e.g., MIN `+15.8%`, MEM `+13.9%`, NO `+11.9%` above ideal).

### Missing / Required NBA-Native Data & Modules (To Build)
1. **Real NBA Play-by-Play & Stint Ingestion (`intelligence/nba/data/`):**
   - Season-to-date & historical (2018-2026) stint-level possession logs (`nba_api` / Basketball-Reference / pbpstats PBP), strictly point-in-time (`game_date < as_of`).
   - Current repo gap: no NBA PBP parquet, no NBA injury timeline CSV, and no NBA lineup stint table currently resides under `data/` on this branch.
2. **Stint-Level RAPM + Lineup/WOWY Estimator (`intelligence/nba/rapm.py`):**
   - Ridge-regularized 10-player on/off stint regression (`off_rapm`, `def_rapm`, shrinkage `lambda` selected strictly inside rolling-origin CV) + vacancy rotation redistribution (Dirichlet-multinomial minutes reallocation when a starter sits `OUT`).
3. **Schedule & Circadian Tracker (`intelligence/nba/schedule_fatigue.py`):**
   - Exact game-by-game rest days, `3-in-4` flags, `4-in-5` flags, timezone crossings (`3-hours-back` indicator), and cumulative 5-day / 7-day minutes load (no NFL stadium weather defaults; indoor arenas exclude outdoor wind!).
4. **NBA Player Prop Distributions & Usage Coupling (`intelligence/nba/props_distributions.py`):**
   - Pace (`possessions/48`) x minutes allocation x usage/rebound/assist shares -> Negative Binomial / Gamma-Poisson count posteriors for PTS, REB, AST, 3PM, and correlated SGP copula legs.
5. **Walk-Forward Calibration & Promotion Gate (`intelligence/nba/calibration_gate.py`):**
   - Minimum sample & OOS Brier / rBrier / ECE check across at least 2 historical NBA seasons before flipping any live NBA pick off `PASS` / `SHADOW`.

---

## 2. Explicit Reuse Boundary (NFL Spine vs NBA New Modules)

| Component | Reuse NFL Module As-Is | Build New NBA-Native |
|---|---|---|
| L4 Bayes + Signal Registry + Market-Last Check | **Reuse** (`bayes.py`, `signals.py` + `market_price_check(cap=0.08)`) | Add `nba_*` domain metrics (`nba_rapm_diff`, `nba_3in4_fatigue`, `nba_vacancy_usage`) |
| Slate Runner & Candidate Output Contract | **Reuse pattern** (`emit_slate_board.py` `"no signal edge -- market only"` contract) | Wire ESPN `basketball/nba` scoreboard inline de-vig price-check LAST |
| Context Schema (`schemas/v1/`) | **Reuse** `SchemaContractValidationError` + `TemporalLeakageError` | Replace NFL-only scheme/trench/weather layers with Basketball 5-man Lineup/Pace/Shot-Profile/Matchup layers |
| Calibration, Conformal & Walk-Forward Harness | **Reuse** (`ece_protocol`, purge/embargo walk-forward, PIT, DM test) | Fit separate `nba` sport x market calibration heads; **never** borrow NFL calibration slopes |

---

## 3. Ordered Phased Delivery & Verification Gates

1. **Phase N1 -- Point-in-Time Data Ingestor:** Land historical + current NBA game logs, stint possessions, injury reports, and referee assignments (`as_of < tipoff_utc` temporal guard). Gate: 0% missing team mapping across 30 NBA teams, zero future leakage.
2. **Phase N2 -- Regularized Stint RAPM + Structural Fatigue Priors:** Fit `off_rapm`/`def_rapm` + Stephen et al. (`+0.35` rest day, `-1.290` 3-in-4, `-1.740` 3h-back) priors **before** reading market prices. Gate: walk-forward OOS spread MAE <= baseline SRS/Elo prior.
3. **Phase N3 -- Injury Vacancy Minutes & Usage Reallocator + Slate Emitter:** Reallocate vacated minutes/usage cleanly via Dirichlet posterior when `Out`/`Questionable` statuses land; emit `basketball/nba` slate board with `signal_contributions` & market LAST (`<= 0.08`).
4. **Phase N4 -- Walk-Forward Calibration & Shadow Audit:** Run full 2022-2025 rolling-origin backtest (Brier, log-loss, Murphy Reliability, PIT uniformity, placebo shuffled-timestamp CLV check) + blind adversarial review before enabling live cards.
