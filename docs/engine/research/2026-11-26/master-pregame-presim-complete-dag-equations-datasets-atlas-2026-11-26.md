# GSE Sovereign V63 Master Pre-Game & Pre-Simulation Complete DAG, Equations, Datasets & Wiring Atlas (2026-11-26)

- **Engine Version:** `GSE_SOVEREIGN_MASTER_ENGINE_V66` (`BK-01..BK-586`, `26` Exposed Surfaces, `101+` MCP Tools)
- **Canonical Machine-Readable Manifest:** `data/engine/pregame_presim_master_dag_manifest_2026_11_26.json`
- **Structural & Consistency Audit:** `scripts/ops/audit_structure_and_consistency.py` -> `data/audits/structure_consistency_latest.json`
- **Zero-Bookmaker Pre-Stage-5 Law:** Enforced via `assert_zero_bookmaker_contamination_pre_stage5` (`SHA-256` seal) across Stages `-1, 0, 1A, 1B, 1C, 2, 3, 4`. Sportsbooks enter strictly LAST in `Stage 5`.

---

## 1. Complete Pre-Game & Pre-Simulation Directed Acyclic Graph (Mermaid)

```mermaid
flowchart TD
    S_M1["Stage -1: Omni Research Harvester + Katana v1.8.0 (9 Indexes, MITRE T1699 & SPDX Gate)"]
    S0["Stage 0: Live Multi-Source Roster, Snap, Injury (DNP/LP/FP), Schedule Rest/OT & Multifeed Weather"]
    S1A["Stage 1A: 77 Python Coaching Modules, Trees, PROE, Motion, PA/RPO, BK-347 Rams Dime & Referee DPI"]
    S1B["Stage 1B: 10,414-Eq Matrix (1,666 Active), 213 Athlete Eqs (17x12+9), 146 TS Modules, 87 Rules & L01..L25"]
    S1C["Stage 1C (V63): OpenJEV 2.0 Kahn DAG, Skew-Symmetric GPM Cycles, Glicko-2, IMM/Matern, RK4/WBGT & BK-561 Solar Glare"]
    S2["Stage 2: Score-State Conditioned Snap-by-Snap Full-Clock Zero-Book Simulation (Rule 4-3-2, 2026 OT, 35-yd KO)"]
    S34["Stage 3 & 4: Conserved 2-Band Concept Player Allocation, HurdleGamma + PCHIP CDF (BK-568) & Conformal CQR"]
    S5["Stage 5 (Books Enter Strictly Last): Full-Domain Shin Devig, W1..11 Snap Trap Firewall, TAN CMI, Risk Cascade & Sniper 5 Gate"]

    S_M1 -->|"Clean-room equations"| S1B
    S_M1 -->|"Sovereign BK-01..574"| S1C
    S0 -->|"Causal W1..11 PBP & QB1"| S1A
    S0 -->|"Verified athletes & W1..11 snaps"| S1B
    S0 -->|"Rest/OT, DNP/LP/FP, Weather"| S1C
    S1A -->|"6-concept & 5-shell priors, crew DPI"| S1C
    S1B -->|"Nonzero Jacobian EPA/YPA deltas"| S1C
    S1C -->|"SHA-256 Zero-Bookmaker Tensor"| S2
    S2 -->|"5k-10k conserved world vectors"| S34
    S1B -->|"cqr_interval_width_mult"| S34
    S34 -->|"Sealed distributions (board_lines={})"| S5
    S0 -->|"Unsequestered live 360 board"| S5
```

---

## 2. Eleven Forensic Pre-Sim Disconnects Uncovered & Wired End-to-End

| Fix ID | Stage | Disconnect Identified | End-to-End Fix Wired |
| :--- | :--- | :--- | :--- |
| `FIX-01` | `Stage 1A/1B -> 2` | `pure_coach_first` (`week >= 12`) computed Stage 1A, Stage 1B, `coupled_out`, and `L01..L25` then discarded 100% of their numeric deltas before calling `sovereign_v61`. | Wired `stage1_prior_coupling` (combining Stage 1A/1B + `Sovereign V63` `BK-563/564/566/567` zero-bookmaker deltas) directly into `compile_holistic_coach_psych_nutrition_and_sovereign_tensor`. |
| `FIX-02` | `Stage 0 / 1A / 5` | Fresh W1..11 parquets in `data/nflverse/pbp/w11_w12_live/` were bypassed by Stage 0, Stage 1A, and Stage 5 (`max_week` capped at `10`). | Pointed Stage 0, Stage 1A, Stage 1B, and Stage 5 (`max_week=min(11, week-1)`) to `w11_w12_live/` with strict `week < W` bitemporal filtering. |
| `FIX-03` | `Stage 2` | `away_rest_days` and `home_rest_days` were hardcoded to `(7.0, 7.0)` for all matchups except `GB@LAR` W12 (missing `4.0`-day Thanksgiving short weeks `CHI@DET`, `PHI@DAL`, `KC@BUF`). | Resolved live `away_rest`, `home_rest`, `div_game`, `overtime`, and `surface` from `w11_w12_live/games.parquet`. |
| `FIX-04` | `Stage 0 -> 2` | `practice_status` (`DNP/LP/FP`) was stripped at `workflow:4455`, leaving `prob_qb1_starts` stuck at `1.0`. | Preserved `practice_status` from `injuries_2026.parquet` and wired `0.68` (`DNP`), `0.86` (`LP`), `0.94` (`FP`) starter probabilities into `BK-541` QB mixture & `BK-566` Glicko-2 shock. |
| `FIX-05` | `Stage 0` | `detect_book_pulled_stars` wrote alerts without propagating `BOOK_PULLED_LIKELY_OUT` into `excluded_players` or `enforce_stage0_roster_and_board_allowlist.py`. | Propagated `BOOK_PULLED_LIKELY_OUT` #1 starters into `excluded_players` and synthetic-board `excluded_lower`. |
| `FIX-06` | `Stage 2 / 3` | Legacy helpers (`calibrate_qb_rush_distribution`, `enforce_joint_qb_pass_coherence`, `allocate_conserved_receptions`) still blended `0.60x` / `0.55x` board lines if called with `core_lines`. | Added `pure_coach_first: bool = False` hard guards forcing all board line inputs to `None` in coach-first mode. |
| `FIX-07` | `Stage 1B -> 5` | `gse_213_equation_engine` athlete loop hardcoded `JAX`/`BAL` tendencies and omitted `snap_share` & `route_participation` from `athlete_213_features_summary`. | Wired dynamic opponent FTN/PBP coverage/pressure tendencies, empirical `snap_counts` `offense_pct`, and exported `snap_share` + `route_participation` to Stage 5. |
| `FIX-08` | `Stage 1B (TS)` | `evaluateZeroOrphanExpectedMetricsOverlay` ran after `orthogonalizeAndShrink` in `master-situational-reasoning-aggregator.ts`. | Evaluated `zeroOrphanPreResult` before `orthogonalizeAndShrink` and added its 4 `familyAdjustments` into `familyDeltas`. |
| `FIX-09` | `Stage 3 & 4` | Conformal `cqr_mult` scaled team intervals but player `_quantiles_from_vec` calls passed hardcoded `1.0`. | Replaced hardcoded `1.0` with `cqr_mult` across QB, WR/TE/RB, K, and IDP quantiles. |
| `FIX-10` | `Stage 1C / 2` | `BK-561` spherical stadium solar glare was uncalled in pre-sim tensor compilation. | Wired `bk561_spherical_stadium_solar_wind_glare_drift` west-axis glare penalty (`DAL` afternoon glass roof) into `base_comp_pct` and `base_int_rate`. |
| `FIX-11` | `Stage -1` | Research ingestion relied on manual link drops without an autonomous multi-index crawler. | Compiled `katana v1.8.0` and wired `gse_omni_research_harvester.py` (9 indexes + MITRE `T1699` / SPDX quarantine) into `gse_master_connector_orchestrator.py`. |

---

## 3. Complete Dataset & Column Atlas Wired Pre-Simulation

| Dataset Path | Stage(s) | Rows | Cols | Primary Pre-Sim Columns Consumed |
| :--- | :--- | ---: | ---: | :--- |
| `data/nflverse/pbp/w11_w12_live/play_by_play_2026.parquet` | `0, 1A, 2` | `28,467` | `372` | `week, posteam, defteam, play_type, epa, wp, cpoe, air_yards, yards_after_catch, qb_scramble, sack, interception` |
| `data/nflverse/pbp/w11_w12_live/ftn_charting_2026.parquet` | `1A, 2` | `27,470` | `29` | `is_motion, is_play_action, is_rpo, is_screen_pass, n_blitzers, n_defense_box, is_qb_out_of_pocket, is_catchable_ball` |
| `data/nflverse/pbp/w11_w12_live/snap_counts_2026.parquet` | `0, 1B, 2, 5` | `15,217` | `16` | `week, player, position, team, offense_snaps, offense_pct, defense_snaps, defense_pct, st_pct` |
| `data/nflverse/pbp/w11_w12_live/stats_player_week_2026.parquet` | `2, 5` | `11,339` | `114` | `player_display_name, week, recent_team, attempts, passing_yards, carries, rushing_yards, targets, receptions, receiving_yards, target_share, wopr` |
| `data/nflverse/pbp/w11_w12_live/stats_team_week_2026.parquet` | `1A, 2` | `332` | `102` | `team, week, passing_epa, rushing_epa, sacks_suffered, def_sacks, fg_made, pat_made` |
| `data/nflverse/pbp/w11_w12_live/games.parquet` | `0, 2` | `7,263` | `46` | `season, week, away_team, home_team, away_rest, home_rest, div_game, overtime, roof, surface, referee` |
| `data/nflverse/pbp/w11_w12_live/injuries_2026.parquet` | `0, 2` | `3,907` | `16` | `week, team, full_name, position, report_status, practice_status, report_primary_injury` |
| `data/nflverse/officials_through_2026_w10.parquet` | `1A, 2` | `20,039` | `9` | `game_id, official_name, position, official_id, season, week` |
| `data/nflverse/ngs_passing.parquet` | `1B, 2` | `6,021` | `29` | `avg_time_to_throw, avg_intended_air_yards, aggressiveness, completion_percentage_above_expectation` |
| `data/nflverse/ngs_receiving.parquet` | `1B, 2` | `15,152` | `23` | `avg_cushion, avg_separation, percent_share_of_intended_air_yards, avg_yac_above_expectation` |
| `data/nflverse/ngs_rushing.parquet` | `1B, 2` | `6,189` | `22` | `efficiency, percent_attempts_gte_eight_defenders, rush_yards_over_expected_per_att` |
| `data/nflverse/pfr_pass_2026.parquet` | `1A, 2` | `412` | `24` | `passing_drops, passing_bad_throws, times_blitzed, times_pressured_pct` |

---

## 4. Sovereign V63 Clean-Room Kernel Specifications (`BK-563..BK-574`)

1. **`BK-563` (`OpenJEV Verdict 2.0 Dual-Channel Calibration & Kahn DecisionDAG`):** Separates Channel-1 Aleatoric temperature-scaled simplex probabilities $p_k$ from Channel-2 out-of-fold Epistemic `CorrectnessHead` on 7 simplex-geometry features $\phi(p, K, q)$ + Wilson 95% selective lower bound + out-of-simplex `PASS` + Kahn `DecisionDAG` parent-abstention short-circuit + `<= 78/100` integer conviction ceiling.
2. **`BK-564` (`Context-Conditioned Skew-Symmetric General Preference Matchup Operator`):** Models non-transitive coaching cycles (`Wide-Zone > Two-High > Sim-Blitz > Wide-Zone`) via $\tau_{ij}(x) = \sum_m \alpha_m(x)(u_{i,2m} u_{j,2m+1} - u_{i,2m+1} u_{j,2m})$ with exact antisymmetry $\tau_{ji}(x) = -\tau_{ij}(x)$.
3. **`BK-565` (`Firth Jeffreys Hat-Matrix Small-Sample BT + Symmetric Davidson Tie`):** Prevents $\pm\infty$ separation on unbeaten early-season teams via Firth hat-matrix bias correction and fixes the `bbtcomp` `bbt-full.stan:54` conditional non-tie denominator bug ($a/(a+b)$).
4. **`BK-566` (`Glicko-2 Illinois Volatility, Bye-Week RD Inflation & QB-Shock Boost`):** Tracks latent team rating deviation $\phi$, volatility $\sigma$ via Illinois root-finding, bye-week inactivity inflation, and $|Z|>1.96$ / QB-change shock boosts.
5. **`BK-567` (`Blom-Bar-Shalom 2-Mode IMM + NIS Adaptive-Q + Matern-1/2 Rest SDE`):** Runs parallel `stable` vs `regime_shift` Kalman modes with continuous-time $\exp(-\Delta t/\ell)$ rest decay and $\chi^2_1$ NIS surprise inflation.
6. **`BK-568` (`Safe-Gradient HurdleGamma Prop Survival + Finite-Sample Var + Monotone PCHIP CDF`):** Models zero-inflated continuous yardage props with $(1 + 1/\text{gp})$ variance inflation and Fritsch-Carlson monotone cubic Hermite interpolation.
7. **`BK-569` (`Composable Dixon-Coles Low-Score Tau + LumpedAdapter + Full-Domain Shin Devig`):** Enforces $\rho \le 0$ (fixing `Predicta` `+0.10` sign inversion), pools sparse entities via `LumpedAdapter`, and bisects $z \in (0, 1-10^{-12})$ for exact Shin devig on heavy odds-on favorites (`-310`).
8. **`BK-570` (`Closed-Form Brier-Optimal Layer-2 Warrant Shrinkage + Slope Guard`):** Analytically computes $\hat{\lambda}^*$ minimizing expected Brier loss with hard fallback to $\hat{\lambda}=0$ whenever `val_auc <= 0.52` or calibration slope $\le 0$.
9. **`BK-571` (`6-Feature Logistic Risk-Aware Decision Cascade + Exact Clopper-Pearson FWER Gate`):** Routes candidates across `FAST_CLEAR_ELIGIBLE`, `DEEP_AUDIT_REQUIRED`, and `PASS_HIGH_RISK_ABSTAIN`, paired with exact `betaincinv` Clopper-Pearson binomial lower bounds and 5-metric anti-regression checks.
10. **`BK-572` (`Convention-C Proper Score + Kumar Debiased ECE + O(S log S) Sorted-Rank CRPS`):** Fixes `superior-scoring-rules` `ceil(ST)` impropriety via continuous Convention-C breakeven weighting, computes Kumar debiased squared ECE, and evaluates exact ensemble CRPS in $O(S \log S)$ sorted-rank form.
11. **`BK-573` (`Sorted-Time Graf IPCW Right-Censored Brier Score`):** Explicitly sorts observed times ascending first (fixing `SurvMetrics` `Gt.R:660`) to evaluate blowout/injury snap right-censoring without survival bias.
12. **`BK-574` (`BoTorch Smooth Chebyshev MARS Scalarization + SGP Perturbation CVaR + Governance`):** Evaluates multi-objective Pareto shortfall via smooth Chebyshev log-sum-exp and worst-tail perturbation CVaR while enforcing the 51-repo + Batches 1-9 clean-room & offensive quarantine table.

---

## 5. V65/V66 Calibration, Fail-Closed Stage-5 Card Compiler, T-85m Cadence & Unified Quarantine

1. **`Sovereign V65/V66 Walk-Forward & Venn-Abers (`BK-575..BK-586`):** Couples OOS walk-forward calibration (`v65_oos_calibrated_home_win_prob`) into Stage 2 alongside PAVA/Venn-Abers, Monotone Beta, FWL Block-Ridge Logistic, SmoothECE diagnostics, Multilevel Gamma Snap-Timing Variability, and Dynamic Bivariate EWMA Bradley-Terry (`data/calibration/sovereign_v66_walkforward_oos_calibration_2026.json`).
2. **Live Stage 0–3 Input Hardening:** `build_live_stage0_truth.py` ingests live ESPN game-day Out/Doubtful/Questionable inactives across all positions (including `LB`/`MLB`/`DL`), protects ESPN Out/Doubtful statuses from being restored by `guard_questionable_active_returners`, and pipes `questionable_players` through `enforce_stage0_roster_and_board_allowlist.py` into `injury_decoy_audit`. Sovereign V61 uses EWMA (`decay=0.65`) snap/player recency decay and couples `MLB` front-7 Outs into `eff_pass_rate`.
3. **Single Deterministic Stage-5 Card Compiler & Guardrail:** `scripts/ops/compile_official_confidence_card.py` emits tamper-evident `gse_official_tracked_confidence_card_v2` cards (`compiler_card_sha256`), accepting ONLY `antigrift_passed == True && sniper_stage5_eligible == True` rows, enforcing `<= 1.50u` team offensive-volume `OVER` cluster caps, `GAME_ENV`-only parlay anchors, and banning QB rushing micro-`UNDER <= 6.5` lines, while `gse_connected_game_workflow.py` enforces `top_15_antigrift_enforced`.
4. **Unified T-85m Gameday Cadence & Consistency Audit:** `scripts/ops/run_gameday_cadence_pipeline.py` and `scripts/ops/register_gameday_cadence_tasks.ps1` orchestrate `Stage 0 -> Workflow -> Compile Card -> Guardrail` across every kickoff window (`data/ops/gameday_cadence_schedule_s2026_w12.json`), and `scripts/ops/audit_structure_and_consistency.py` continuously verifies manifest/graph/quarantine/engine lockstep and unified harvester offensive-quarantine parity (`Hawkar-usls/Janus-Demiurge` and all Batches 1-9 offensive suites blocked at `0` bytes).
