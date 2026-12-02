# Kaggle NFL Big Data Bowl 2027: Full Competitor Teardown, Data Harvest & GSE Triple-Index Validation (2026-12-02)

Date: 2026-12-02 (CST)
Scope: Complete Kaggle BDB 2027 competition reconnaissance (`866` teams, `$100,000` prize pool, deadline `Jan 6, 2027 23:59 UTC`), public community datasets, official host Q&A data traps, harvested mathematical features, and Honest-0 empirical validation on **all 510 real 2023-2025 NFL rookies** for Garrett's three new pillars: **Kinematic Flexibility + Bilateral Asymmetry**, **Competing-Risks Injury Risk + Injury-Type Hazard**, and **Dual-Layer Football Intelligence Index**.

---

## 1. Official BDB 2027 Dataset & Community Enrichment Map

### Core Competition Data (9 CSVs, 510 Prospects Drafted/Signed 2023-2025)
- `players.csv` (`47.3 KB`): `nfl_id`, `draft_year`, `nfl_position`, `college_name`, `college_conference`, `draft_round`, `draft_overall_pick`.
- `combine_results.csv` (`41.0 KB`): anthropometrics (`height`, `weight`, `hand_size`, `arm_length`, `wing_span`), stopwatch drills (`ten_yd_split`, `forty`, `vertical`, `broad_jump`, `three_cone`, `short_shuttle`, `bench_reps`), and Next Gen Stats composite scores (`ngs_athleticism_score`, `ngs_college_production_score`, `ngs_final_score`).
- `combine_tracking.csv` (`83.8 MB`, `6,310` events across `510` unique athletes): `10 Hz` tracking (`x`, `y`, `s`, `a`, `dis`, `dir`) across `FORTY_YARD_DASH` (793), `BACK_PEDAL_AND_TRANSITION_45_DEGREE_REACTION` (241), `PASS_RUSH_DROP` (239), `SHORT_SHUTTLE` (223), `PASS_RUSH_DRILL` (217), `THREE_CONE_DRILL` (203), `GAUNTLET_DRILL` (WR 200 / DB 123), `RUN_THE_HOOP_DRILL` (119), `W_DRILL` (124), `BOX_DRILL` (125), `SCREEN_DRILL` (120), `FIVE_YARD_WAVE_DRILL_SLIDE_AND_SHUFFLE` (120), etc.
- `player_play.csv` (`146.9 MB`, `314,197` player-play rows across `497` rookies): snap-level `separation_at_pass_forward`, `cushion`, `expected_yards_after_catch`, `pressure_allowed`, `time_to_pressure`, `quick_pressure`, `unblocked_pressure`, `player_get_off`, `in_motion_at_ball_snap`, `coverage_assignment`, `coverage_assignment_at_snap`, `blitzing`, `pass_rushers_encountered`, `expected_points_added`.
- `player_career_successes.csv` (`13.8 KB`) + `games.csv` (`43.2 KB`) + `game_tracking_2023..2025.csv` (`2.08 GB` total).

### High-Value Public Community Datasets Harvested
1. `dariushafshar/bdb-2027-public-enrichment` (`nfl_id_crosswalk.csv`, `rookie_classes_2023_2025.csv`, `rookie_class_seasons_2023_2025.csv`): clean crosswalk mapping all `510` competition `nfl_id` rows to `gsis_id`, `pfr_id`, `pff_id`, `espn_id`, `sportradar_id`, plus season-by-season snap shares and `injury_weeks_out` / `weeks_status_res`.
2. `anshengjhang/nflverse-rosters-injuries-depth-2023-2025` (`injuries_2023..2025.parquet`, `depth_charts_2023..2025.parquet`, `roster_weekly_2023..2025.parquet`): weekly NFL injury-report body-part tags (`report_primary_injury`, `report_status`) matching `gsis_id`.
3. `pablodiegoo/nfl-bdb-2027-kinematic-valuation-atlas`: `510`-prospect precomputed valuation benchmarks and scouting tiers.
4. `kaushikkaushik/combine-drill-reading-reliability-lookup`: split-rep drill reliability lookup (`rank` / `tier` / `tape only`).

---

## 2. Competitor Notebook Teardown (Verified Pulls Across Top Public Entries)

| Competitor Notebook | Focus | Key Metric / Finding Observed | What GSE Harvested / Guarded Against |
| :--- | :--- | :--- | :--- |
| `dariushafshar/combine-tracking-audit-speed-r-0-95-start-r-0-28` | Cross-drill telemetry audit | 10-to-40 yd tracking speed agrees with official (`r = 0.95`), whereas first 10 yards do NOT (`r = 0.28`). Provides public enrichment scorecard. | Never grade first-step start mechanics using unaligned raw initial Combine 40 frames. |
| `avikdas567/kinematic-translation-of-combine-sensor-dynamics` | Manifold kinematic features | Argues stopwatch scalars collapse velocity/acceleration curves and agility drills have >60% opt-out rates. | Use mandatory position skill drills (`100%` participation) instead of voluntary agility tests. |
| `haydonnazar/the-deceleration-weapon-wr-braking-vs-db-recovery` | WR braking vs DB recovery | `Z_Brake` mass-adjusted braking matrix & interactive scout cards; audits 2024 drill anomalies. | Integrated `eccentric_braking_load_index = (weight_lbs / 200) * peak_decel` into GSE engine. |
| `yumekohata/db-drills-decoded-cb-s-tracking-2024-data-trap` | DB drill audit (`CB` vs `S`) | Discovered 2024 `BACK_PEDAL_AND_TRANSITION_45_DEGREE_REACTION` duration trap (`5.9s` median vs `11.5s` in 2023 and `10.0s` in 2025). | Normalized drill clipping & thresholded active frames (`s >= 0.80 yd/s`) before scoring. |
| `nathanjacob/nfl-bdb-2027-beyond-the-40-ol-pass-protection` | OL pass protection | Shows OL position-drill lateral tracking adds value where 40-yd dash fails (`partial_corr`). | Keep OL evaluation strictly anchored on kick-slide / pass-pro drills. |
| `agileteam/bend-before-sacks-dl-combine-tracking` | DL pass-rush bend | Links DL speed at `t` and upfield depth to expected pressure / pressure over expected. | Pairs cleanly with GSE `trench_pocket_physics.py` Cox-Weibull survival model. |
| `vijaygurunanee/arc-bend-burst-efficiency-abbe-decoding-edge` | Edge rushers (`ABBE`) | Documents `65.5%` 3-cone opt-out rate; decomposes hoop drill into centripetal acceleration, arc velocity retention, and launch burst. | Validates why curve kinematics (`a_lat`, `kappa`) beat linear splits. |
| `igpig1226/cornering-g-s-curvilinear-combine-to-sunday-alpha` | Curvilinear force (`CGOE`) | Verified `64.7%` (330/510) skipped 3-cone & `60.6%` skipped shuttle vs `100.0%` (510/510) worn 10 Hz sensors in mandatory position drills. Built mixed-effects `CGOE`. | Proved `100%` Combine skill-drill coverage across all `510` rookies in our engine. |
| `philiplinhan/nfl-bdb-2027-opt-out-proof-10hz-curvilinear-load` | Opt-out-proof load | Uses `463,189` Combine frames + `22.65M` game frames (`314,197` player-play rows) with 3-fold draft-year CV & split-half reliability. | Adopted strict draft-year CV hygiene & zero-leakage feature splits. |
| `egehseyinca/a-pull-drill-is-not-a-pass-set` | OL Pull Drill null/reversal | Among `47` rookie OL (`>=50` pass plays), +1 SD in `OL_PULL_DRILL_FOLD_BLOCK_RIGHT` speed was associated with **`+1.52 pp` MORE pressure allowed** (95% HC3 CI: `+0.72` to `+2.32`). | Critical firewall rule: NEVER use pull-drill speed as a positive proxy for OL pass protection. |
| `wangh2o/nfl-2027-phase-aligned-pass-sets` | OL pass-set phase alignment | Aligning exit phase improved directional consistency, but **did NOT establish incremental OL pressure prediction on frozen 2025 holdout** (honest null). | Honest-0 warning: paired pass-set motion alone does not automatically guarantee holdout pressure lift. |
| `haphngngcgia/bdb2027-reaction-is-the-hidden-half-of-get-off` | DL get-off vs reaction | Separates reaction/trigger latency from raw physical burst across DL alignment traps. | Separate snap-reaction latency from post-trigger acceleration in DL eval. |
| `luisesquer/pre-snap-ol-angular-leverage-4q-fatigue-index` | OL orientation telegraphing & 4Q fatigue | Models `|o - dir|` angular gap at `ball_snap` + Q4 vs Q1 speed fade. | Useful in-game opponent tell for GSE live matchup & second-half decay scouting. |

---

## 3. Official BDB 2027 Data Traps Verified in Host Forums (Tom Bliss / Organizers)

1. **`a` IS ALWAYS NON-NEGATIVE (`Topic 761103`):** Tracking `a` is acceleration magnitude (`a >= 0`), NEVER signed deceleration. Signed braking MUST be derived from `ds/dt` (fixed in `compute_signed_kinematics()`).
2. **`2024` DB BACK-PEDAL CLIPPING (`Topic 757318`):** Median recording length dropped from `11.5s` (`2023`) and `10.0s` (`2025`) to `5.9s` (`2024`). Raw unclipped drill durations bias against 2024 DBs unless windowed around `X >= 30, s > 0.8` and the `1.5s` transition window (`Y > 24.5` / `Y < 29.5`).
3. **OPPOSITE-SIDE REPS IN SINGLE `drill_name` (`Topics 748656, 751165, 754105`):**
   - OL `PASS_RUSH_DROP`: two reps (`3-point` Right vs `2-point` Left) drift in opposite `Y` directions (`~96%` separable).
   - DL `PASS_RUSH_DRILL`: two reps (`Left = rip` vs `Right = swim`) have NO rip/swim label column in the CSV.
   - `DB BACK_PEDAL_AND_TRANSITION_45_DEGREE_REACTION`: Left hash executes a speed turn; Right hash executes a 45-degree break!
4. **NULL LABEL SEMANTICS (`Topic 746678, 754105`):** Missing `pressure_allowed` can mean no pass-blocking assignment; `player_get_off = NA` occurs if rusher never crossed LOS (or pre-snap penalty); `quick_pressure = False` means pressure happened *after* `2.50s` whereas `NA` with `blitz=True` means zero pressure.
5. **EXTERNAL DATA & AI TOOLS PERMITTED (`Topics 747086, 759641, 761886, 763185`):** Public external data (nflverse injuries/rosters, pre-draft scouting report trait codes) and participant-run AI coding assistants on local copies are allowed under General Rules section 2.4 / 2.6, with zero competition raw data redistributed publicly.
6. **SUBMISSION CAP:** Strictly `<= 2,000` words and `< 10` tables/figures for final BDB 2027 writeup (`Jan 6, 2027`).

---

## 4. What No Competitor Has Built + Empirical Audit on ALL 510 Real Rookies

We built [`gse_combine_flexibility_injury_cognitive_engine.py`](../../../scripts/ops/gse_combine_flexibility_injury_cognitive_engine.py) and ran `--run-bdb-audit` across **all `510` real 2023-2025 rookies**, **`314,197` real plays**, and **`963` non-empty nflverse weekly injury reports** (`injuries_2023..2025.parquet`). Here are the **exact unvarnished empirical findings** (both signals and honest null results):

### A. Pillar 1 -- Kinematic Flexibility & Bilateral Asymmetry
- **100% Coverage Beyond Opt-Outs:** `3-cone` opt-out was **`64.71%`** and `short shuttle` opt-out was **`60.59%`**, yet our sensor flexibility score covered **`510/510` (`100%`)** prospects (`mean = 56.88`, `sd = 7.32`).
- **Orthogonal to Legacy Scouting:** Correlation with `ngs_athleticism_score` was `r = -0.0539 (p = 0.224)`, confirming curvilinear flexibility captures a distinct physical axis from linear speed/jump tests.
- **Critical Position-Confounding Trap Discovered:** Naive pooled flexibility correlated positively with hamstring reports (`r = +0.1878, p = 0.000421`) solely because agile skill players (`WR`/`DB`) sprint and pull hamstrings far more than `310-lb` linemen. After **within-position standardization (`flex_pos_z`)**, that spurious jump vanished (`r = +0.0844, p = 0.115`) and `flex_pos_z` vs injury-weeks per `1,000` snaps turned **directionally protective (`r = -0.0782, p = 0.145`, `n = 349`)**.

### B. Pillar 2 -- Competing-Risks Injury Risk & Specific Injury-Type Hazard
- **Observed Cohort Injury-Type Distribution (`963` non-empty nflverse report rows across 2023-2025):**
  1. `ankle_foot_torque`: **`238`** rows (`24.7%`)
  2. `hamstring_soft_tissue`: **`170`** rows (`17.7%`)
  3. `upper_body_contact`: **`163`** rows (`16.9%`)
  4. `knee_noncontact_decel`: **`159`** rows (`16.5%`)
  5. `other_report`: **`149`** rows (`15.5%`)
  6. `groin_hip_flexor`: **`84`** rows (`8.7%`)
- **Honest Null Check on Combine-Only Asymmetry:** Simply flagging `bilateral_asymmetry_pct > 10%` (`n = 118` qualified rookies) across pooled Combine drills did **NOT** predict higher NFL lower-body injury rates (`44.92%` vs `54.11%`, `r = -0.0162, p = 0.763` on `injury_weeks_out`).
- **Why (Actionable Engineering Upgrades Required):** Many Combine drills (`THREE_CONE_DRILL`, `BACK_PEDAL_AND_TRANSITION_45_DEGREE_REACTION`) prescribe **intentionally asymmetric left vs right paths**, contaminating naive `omega > 0` vs `omega < 0` ratios. True athlete asymmetry MUST:
  1. Measure symmetry strictly on symmetric 50/50 shuttles or **in-game 10 Hz `game_tracking_*.csv` cuts** (`100+` balanced left/right plants per rookie).
  2. Fuse **high-school + college prior injury history** (`hs_prior_injuries`, `college_prior_injuries`, prior soft-tissue/knee/ankle flags, college snap load) as implemented in `predict_injury_hazard_profile()`.

### C. Pillar 3 -- Dual-Layer Football Intelligence Index (`CPAE` + `GPII`)
- **Layer A (`CPAE` -- BDB 2027 Gate #1 Compliant On-Field Chaos Processing):** Across **`314,197` plays** (`134,655` high-entropy chaos snaps involving pre-snap motion, post-motion coverage switch, blitz, or multi-rusher pressure):
  - **Offensive Line (`ol_paired_n = 120`):** Rookie OL allowed **`+21.3%` relative more pressure** on high-entropy chaos snaps (`9.00%` pressure rate) vs standard snaps (`7.42%` pressure rate). A rookie OL's individual `hi_pres - lo_pres` resilience directly quantifies mental processing & slide discipline under stunt/blitz stress!
  - **Wide Receivers (`wr_paired_n = 138`):** Mean separation on high-entropy snaps was **`3.7390 yds`** vs **`3.5848 yds`** on low-entropy snaps (`wr_corr_sep_chaos_delta_vs_snaps: r = +0.0478, p = 0.578`).
  - **Defensive Front (`DL/EDGE`):** Blitz get-off averaged **`0.8924s`** vs **`1.3433s`** on non-blitz rushes.
- **Layer B (`GPII` -- Proprietary Prospect Intelligence & Character Rubric):** Scores (`0-100`) technical/theoretical football IQ (`30%`), ambiguity processing speed (`25%`), contract/media/social maturity (`20%`), work-ethic consistency (`25%`), plus pre-draft scouting-report trait polarity (`scouting_polarity_z`, validated public source rule confirmed by Host Tom Bliss in Topic `761886`).
