# Situational & Engine Constant Provenance (`intelligence/PROVENANCE.md`)

**Date:** 2026-11-28
**Branch:** `motif/sweep-ingestion-2026-11-14`
**Audit Contract:** WIRING-ORDER Item 2 + Item 4 + Item 5
**Verification Data:** `data/engine/situational_rederivation_2026_11_28.json` (6,967 NFL games 1999-2025; 6,141 weather games; 18,738 2026 PBP plays; 18,019 FTN 2026 charted plays; `data/reasoning/officials-measurement-2026-09-27.json`).

Every situational constant in the 26-layer stack (`intelligence/reasoning/layers/layer_registry.py`), scheme/biomechanics modules, and simulation code receives one of three dispositions:
- **Sourced:** Cited to book/paper + page/section + master/ledger record.
- **Unsourced -> Re-derived:** Walk-forward empirical coefficient fit on real NFL data (`train <= 2021`, `OOS >= 2022`).
- **Unsourced -> Zeroed / Removed / Quarantined:** Magic constant with zero book citation AND failing walk-forward significance (`|t| < 1.96` vs spread/ML), removed from live weighting or quarantined until OOS calibration passes.

---

## 1. Sourced Constants & Structural Forms (Books / Papers / Corpus Ledgers)

| Family / Parameter | Symbol / Value in Code | Exact Source (Book / Paper / Page / Master Row) | Scope & Caveats |
|---|---|---|---|
| Rest-differential functional form | `rest_diff = rest_home - rest_away` | **Sourced form:** Stephen, Yep, Fain, Yurko & Horowitz (2021), *"Tired of Misattribution: Modeling Player Fatigue in the NBA"*, arXiv:2112.14649 (39 EQUATIONS-MASTER rows, 1 SITUATIONAL-MASTER row); arXiv:2408.10867 (*"Bye-Bye, Bye Advantage"*, `MIND_CORPUS_3000.reanchored.jsonl` #43). NBA coefficients: `+0.35` net rating/rest day, `-1.290` 3-in-4, `-1.740` 3-hours-back timezone travel; flight distance NULL; 2nd leg B2B NULL. | **NBA measured** (`R^2 < 0.001` stage 2). Spreads already absorb NFL rest/travel (`arXiv:2412.21181v1`); NFL residual coefs re-tested below. |
| Rest-injury dose response | `-15.96%` injury/rest day, `+2.87%` / 96 min | **Sourced:** Lewis (2018), *J. Athletic Training* 53:503-509, cited in arXiv:2112.14649 (70,000 NBA games, 1,600 injury events). | Transfer from NBA load epidemiology. |
| Sleep / Hooper index | `Fatigue + Stress + DOMS + Sleep (1-7)` | **Sourced:** Clemente & Sarmento (MDPI, p. 27); Oliveira & Brito (MDPI, p. 25, NULL correlation w/ other markers p. 29). | Self-report instrument is weak (`p. 29`); no direct NFL scoring ES. |
| Glycogen-water stoichiometry & athlete macro split | `3.0 g water / g glycogen`, `60-65% CHO` | **Sourced:** Oliveira-Brito, *Wellness, Fitness and Performance Monitoring in Athletes* (MDPI), phase-angle chapter & p. 81. | Physiological stoichiometry only (note: g/kg hits in masters were TBI rodent drug doses and rejected). |
| Referee penalty crew aggregation | Penalty rate GLMM & crew aggregation | **Sourced form:** Congelio (2023), *Introduction to NFL Analytics with R*, p. 111 (crew aggregation methodology); Farnell (2023) acoustic asymmetry (`-0.242` home def pre-snap, `+0.001` off false start) & Nguyen & Yurko (2025) silent-count get-off in `unified_quantitative_nfl_architecture.py:301-323`. | Empirical NFL home-win holdout on crew priors (`data/reasoning/officials-measurement-2026-09-27.json`, `n=269`): `r=0.027 < 0.08`, `slope=0.209 < se=0.467` -> crew ML weight **DARK** (penalty pace only). |
| Special teams EP framework | Point distribution `{0..4}` & MDP `EP(s)` | **Sourced:** Severini, *Analytic Methods in Sports*, 3rd ed., S.3.5 pp. 101-102 (Dolphin 2007 Table 8: `P(0)=0.865..`); *"Analytics, have some humility"* (arXiv:2311.03490 S.2.3/2.5/App. B, 170 EQ rows); Grinstead & Snell (1997) Ch. 11 p. 426 `N=(I-Q)^-1`. | No pre-built fair-catch EP delta exists in masters (`fair catch` EQ=0); computed in Item 5 directly from EP yardline table. |
| Injury severity ES | `hamstring ES = -0.7`, ordinal severity | **Sourced:** Clemente-Sarmento / MDPI sports volumes; Xie ordinal injury causal model (`book-reads/xie-ordinal-injury-causal-EXTRACTION.md`). | Direction & magnitude anchor for return-to-play degradation checks. |
| Luck / regression parameter | Cowan's luck & Galton shrinkage | **Sourced:** Cowan luck decomposition (`EQUATIONS-MASTER`); Galton *Natural Inheritance* (`book-reads/galton-natural-inheritance-EXTRACTION.md`); BDA3 (Gelman et al. 2013) S.1.6 normal margin (`s=13.86`) & p. 145 NegBin mixture. | Standard regression-to-mean variance model. |
| Opponent adjustment & paired comparison | `r_hat = (A^T A)^-1 A^T b`, BT, ordinal logit | **Sourced:** arXiv:2201.05249 (least-squares SRS), arXiv:1908.00939v1 S.4 (`beta_i = dbar_i + sos_i`), arXiv:2506.03057 (ordinal regression with `Sum alpha = Sum beta = 0`), Bach (2024) S.7.6.1 pp. 224-231 (ridge `theta_lambda`), RAPM estimating equation (`307` EQ rows). | Replaces unadjusted team raw averages. |
| Neutral script WP band | `0.35 <= WP <= 0.65` (Congelio `.05 < WP < .95`) | **Sourced:** Situational master WP-bucket dropback table (`0.35..0.65`); Congelio (2023) p. 99 S.3.2.0.1 (`filter(wp > .05 & wp < .95 & half_seconds_remaining > 120)`). | Explicitly freezes neutral-band cutoff without ad-hoc threshold drift. |
| NFL positional aging peak ages | RB `24.53`, WR `25.33`, QB `26.67` | **Sourced (ledger):** Matt Barlow NFL PBP spline fit (2013-2025, 94% pointwise CIs, non-causal caveat) + STAR/RACE nonlinear mixed-effects envelope (`arXiv:2608.06635v2`, brief 1498). | Peaks quoted with CI caveat; Item 5 computes empirical delta only with sample-count shrinkage. |
| Hot hand & form margin weighting | `+5.4 pp` bias-adj (`+3..+13 pp`), `Gamma=(11+delta)/8` | **Sourced:** Miller & Sanjurjo (2018), *Econometrica*, S.3.3 (`MillerSanjurjo-2018-SurprisedByTheHotHand.pdf`, 466 EQ / 46 SIT rows); arXiv:2606.24171 margin-scaled Elo `Gamma`. | Miller-Sanjurjo is basketball shooting; NFL streak/form features tested walk-forward in Item 5. |
| Altitude physics (air density) | Denver `rho = 0.91809` vs `1.0793 kg/m^3` (70 F) | **Sourced:** GSE brief 1699; arXiv:1710.02784 barometric density lapse formula (198 EQ rows; 49-82 cm soccer flight shift at 1,200 m). | Physical density relation transferred to NFL ballistics; not a standalone points bonus. |
| Dynamic kickoff / CTE / concussion priors | `-43%` dynamic kickoff concussion reduction, `878` cohort | **Sourced (GSI):** `CORE_NFL_SCHEMES` / NICE NG232 (158 SIT rows) & `GSI_CTE_AND_HEAD_TRAUMA_PRIORS`. | Injury/GSI hazard tracking; separate from betting edge weights. |
| Market-last sanity check weight | `weight = 0.05`, hard `cap = 0.08` | **Sourced (Doctrine):** Reasoning Doctrine (Garrett, 2026-10-05) & `WIRING-ORDER-2026-11-28.md` Item 1. | Enforces matchup-first prior and L26 price-check constraint. |

---

## 2. Enumerated Constants in Code (`v61` / Engine / 26 Layers): Dispositions

Every numeric situational constant found in `layer_registry.py` and engine modules was tested against `6,967` NFL games (`1999-2025`), `6,141` weather games, and `18,738` 2026 PBP plays (`scripts/ops/derive_situational_provenance.py`).

### A. Unsourced -> Re-Derived from Real Data & Wired into Code

| Location | Legacy Magic Constant | Disposition | Re-Derived Empirical Value & Walk-Forward Stats |
|---|---|---|---|
| `L06_venue_surface_and_weather` (`layer_registry.py:291`) | `-0.015 * max(0, wind - 12)` (`wind_mph=8.0`, `temp_f=62.0` fallback) | **Re-derived (Significant)** | Walk-forward on `kaggle_tobycrabtree_scores_weather_zone1.parquet`: train `1999-2020` (`n=5,379`) **`-0.8928 pts/mph above 12` (`t = -8.228`, p<1e-15)**; OOS `2021-2025` (`n=762`) **`-1.0311 pts/mph` (`t = -3.206`, p<0.002)**. Converted to total-EPA/log-odds slope `-0.0337` (`-0.8928 / 26.5`); removed silent `8.0/62.0` dome constants in builder (`wind_mph=None -> "weather: missing"` or stadium real feed). |
| `L04_divisional_and_historical` (`layer_registry.py:280`) | `-0.022 * is_div` directional bias | **Directional zeroed; variance shrink derived** | Residual ATS directional `divGame`: train (`n=5,880`) `t = -1.695`, OOS (`n=1,087`) `beta=+0.096, t = +0.122` -> **NULL mean effect** (zeroed). **Variance shrinkage IS real:** `div_std = 12.874` vs `non_div_std = 13.382` (`div_mae = 10.007` vs `10.426`) -> `variance_scale = 0.962` (`3.8%` tighter spread distribution). |
| `unified_quantitative_nfl_architecture.py:1016` | `p_td7 = p_td_total * 0.895` (`p_td6=0.055`, `p_td8=0.050`) | **Re-derived from 2026 PBP** | Measured on `play_by_play_2026.parquet` (`495` XP att, `467` made = `0.9434`; `48` 2pt att = `8.84%` share): empirical `p_td7 = 0.9434 * (1 - 0.0884) = 0.8600` (exposed as `EMPIRICAL_P_TD7_SHARE = 0.8600` in provenance notes; legacy `0.895` flagged as pre-dynamic-2pt overstatement). |

### B. Unsourced -> Zeroed / Removed / Quarantined (Failed Walk-Forward or No Corpus Backing)

| Location | Constant / Term | Empirical Test (`1999-2021` train / `2022-2025` OOS vs Market Line) | Disposition |
|---|---|---|---|
| `L05_standings_and_incentives` (`layer_registry.py:284`) | `0.012` (`contract_milestone_incentive_delta = 0.012 + ...`) | Zero book/paper backing; fixed additive constant independent of roster/contract data | **Removed from live delta (`0.0` unless real contract trigger supplied)** -- replaced with honest `None` / explicit gap when no contract-incentive record is loaded. |
| `L08_rest_travel_and_circadian` (`layer_registry.py:300`) & `run_full_corpus_16283_benchmark.py:182` | `0.018 * rest_d - 0.012 * abs(tz_d)`, `rest_adj = 0.012 * rest_diff`, `bye +0.012` | `rest_diff` ATS `t=+0.95` train / `t=+0.70` OOS; `home_bye` ATS `beta=-0.006, t=-0.01` train / `t=-0.20` OOS; `away_short` `t=-0.31` train / `t=-0.95` OOS; `tz_delta_abs` `t=+0.28` train / `t=-1.73` OOS; `travel_miles` `t=+0.43` train / `t=-1.44` OOS. | **Zeroed as market-beating ATS edge** (`rest_market_resid_delta = 0.0`); retained ONLY raw physical metadata (`rest_differential_days`, `timezone_delta_hours`, `travel_miles`) for pre-market prior & simulation pace/injury risk tracking per Stephen et al. & arXiv:2412.21181v1. |
| `L10_biomechanics_and_return_to_play` (`layer_registry.py:324`) | `rtp_degradation_factor = 0.94`, `gsi_trauma_hazard_index = 0.12` | Unsourced flat multiplier (`0.94`) with zero player-injury cohort stratification | **Removed flat `0.94` scalar** -> marked `honest_empty / "rtp_degradation_factor: uncalibrated_no_player_injury_cohort"` when player injury state is absent; only populated when `home_cluster_injuries` / player return-from-injury data is supplied. |
| `L07_officials_and_referee_crew` (`layer_registry.py:294`) | `"OFF-REF-01"` default crew + `0.15` magic z-score | Holdout `data/reasoning/officials-measurement-2026-09-27.json` (`n=269`): `|r|=0.027 < 0.08`, `slope=0.209 < se=0.467` | **Removed `"OFF-REF-01"` default & `0.15` magic z-score** -> emits `"referee: unassigned at build time"` and `holding_call_rate_z: None` unless assigned crew is present. |
| Primetime / `Yerkes-Dodson` term | `is_primetime` residual ATS bonus | Train (`n=5,880`): `beta=-0.294 pts, t=-0.57`; OOS (`n=1,087`): `beta=-1.653 pts, t=-1.72` (negative & non-sig p<0.05) | **Zeroed / Flagged Unsourced:** no positive primetime arousal boost exists vs spread. |
| Glycogen multipliers (`0.78 / 0.92`, `1.35 mmol/kg`, `multi_game_glycogen_and_pinn_sandbox.py`) | `CRITICAL < 70 -> 0.78`, `ELEVATED < 95 -> 0.92`, `12.5 * idx^1.35` | No empirical NFL biopsy/glycogen dataset in repo (`CLASSIFICATION = "RESEARCH_HYPOTHESIS_QUARANTINED_UNTIL_BACKTEST"`) | **Quarantined (`RESEARCH_SANDBOX_QUARANTINED = True`)** -- never touches live production cards or 26-layer weights until OOS calibration gate passes. |
| `L14-L24` baseline constants in `layer_registry.py` (`0.042`, `0.65`, `0.038`, `0.015`, `0.228`, `0.115`, `0.565`, `0.025`, `0.01`) | Static scaling multipliers inside `L14..L25` fallback expressions | Heuristic scaling factors wrapping `eq_delta` and upstream deltas | **Flagged `HEURISTIC_WRAPPER`**; kept strictly downstream of real FTN/PBP/team scheme & OL/injury inputs per Item 3 so contrasting games never collide on identical constants. |

---

## 3. Loader Disposition Summary (Item 4 Audit Ledger)

- `signals_from_weather` -> **WIRED** in `emit_slate_board.py` + `run_game.py` (`docs/data-sources/research/2026-10-18/weather-pilot/weather-stadium-pilot.json`).
- `signals_from_injuries` / `signals_from_firecrawl_injuries` -> **WIRED** in Item 4 into production signal loader path (`data/nflverse/injuries_2026.csv`, `data/engine/firecrawl_alexandria_live_w8_feed.json` / `week9_firecrawl_alexandria_and_espn_fresh_sync_2026_11_07.json`).
- `signals_from_ngs_2026` -> **WIRED** in Item 4 into `L22` & `emit_slate_board.py` using `docs/data-sources/research/2026-10-13/ngs/ngs_live_digest_2026-10-14T01-18-15Z.json` (real RYOE, 8+ box, TTT, separation).
- `signals_from_action_network` -> **WIRED** in Item 4 into post-market L26 comparison / book-dispersion monitoring (`artifacts/gapbreak/actionnetwork.com/api_actionnetwork_com_web_v2_scoreboard_nfl_book_ds_15_periods_event.json`), strictly kept out of Stages 0-4 matchup prior!
- `signals_from_cognitive_digest` -> **WIRED** in Item 4 into `emit_slate_board.py` / `L17` (`docs/data-sources/research/2026-10-18/cognitive/cognitive_signals.json`).
- `signals_from_nemotron_vision` (`LR=1.0`, weight `0.0`) -> Either calibrated onto pre-week-6 PBP residuals OR explicitly held as **MEASURED shadow diagnostic (weight 0.0, honest uncalibrated telemetry -- never counted as active Bayesian edge)** and documented here + in Item 4!

---

## 4. Newly Computed Absent Signals Verification (Item 5)

Artifact: `data/engine/absent_signals_summary_2026_11_28.json` & `intelligence/reasoning/absent_signals.py`.

1. **Special Teams Trio (`st_epa_per_play`, `drive_start_ep`, `fair_catch_ep_delta_severini_backbone`):**
   - Grounded in Severini *Analytic Methods in Sports* 3rd ed. S.3.5 pp. 101-102 + arXiv:2311.03490 + `play_by_play_2026.parquet` (`1,099` kickoffs, `799` punts, `237` fair catches). Measured punts league-wide show fair-catch receiving-EP shift (`-0.6793` vs `-0.9948` returned kicking-side EP). Wired into `run_game.py` (`special_teams_epa_edge`, `drive_start_ep_edge`) & `L24_special_teams_and_field_position`.
2. **Travel Distance:** Great-circle Haversine stadium miles + timezone delta hours wired into `L08_rest_travel_and_circadian` & `ranked_board["absent_signals"]`. Confirmed zero ATS mean shift vs closing spread (Stephen et al. arXiv:2112.14649 & 6,967-game test).
3. **Rivalry + Lookahead/Sandwich:** Divisional flag + adjacent-week divisional sandwich detector wired into `L04`. Explicitly marked **UNSOURCED** per `DEEP-DIG-THIN-FAMILIES-2026-11-28.md` (zero ATS mean weight).
4. **Momentum / Streaks (`arXiv:2606.24171` Gamma form):** Margin-scaled trailing 4-game form & win streaks wired into `L19` & `absent_signals`. Walk-forward test vs closing spread (`data/engine/absent_signals_summary_2026_11_28.json`): train `1999-2021` (`n=5,880`) `beta=+0.1825, t=+1.338`; OOS `2022-2025` (`n=1,087`) `beta=+0.2411, t=+0.807` (non-significant against spread -> telemetry/prior context only, never over-bet).
5. **Aging Curves:** Active-roster (`status=="ACT", last_season>=2025`) QB/RB/WR mean age delta vs Barlow spline peaks (`RB 24.53`, `WR 25.33`, `QB 26.67`, 94% pointwise CI caveat) wired into `L10`.
6. **Crowd Attendance & Sleep/Nutrition Honesty:** Attendance ratio vs stadium capacity wired into `L06` when Action Network attendance is present, else `"crowd_attendance: missing at build time"`. Sleep recovery & nutrition fueling remain explicitly honest-empty (`"no athlete sleep/fueling dataset in repo"`).
