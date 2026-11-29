# GSE Intelligence Provenance & Weight Classification Ledger (2026-11-29)

Status: ACTIVE GOVERNANCE LEDGER (Wiring Order Item 2, V2 Standing Rules 1-4, Amendment Items L-AF)
Encoding: Pure 7-bit ASCII

Every situational multiplier, prior, threshold, and signal weight in `intelligence/` must be classified into one of four provenance classes:

1. `MEASURED_ON_DATA`: Estimated or computed directly from a versioned local dataset with a reproducible script and dated calibration artifact.
2. ` LEARNED_WALK_FORWARD_CV`: Fitted out-of-fold under time-ordered walk-forward cross-validation (ISLR 2e Ch. 5/6 1-SE rule), gated by Benjamini-Hochberg FDR (`q < 0.05`) or Liu et al. / Ville e-process.
3. `PUBLISHED_LITERATURE_PRIOR`: Imported from a named peer-reviewed equation or monograph with an explicit era/transfer stamp and scheduled empirical refit.
4. `SHADOW_UNPROMOTED` / `HONEST_EMPTY`: Evaluated and held at zero active weight (`LR = 1.0`, `promotion_status = "SHADOW_UNPROMOTED"`) after failing FDR/sample-support gates, or explicitly declared absent (`honest_empty: ...`). Hand-set `1.06-1.16` placeholder LRs and silent builder defaults are permanently banned.

---

## 1. Signal Loaders in `intelligence/reasoning/signals.py` & `bayes.py`

| Signal / Loader | Target Layer | Provenance Class | Source Artifact / Dataset | Refit Cadence | Notes |
| --- | --- | --- | --- | --- | --- |
| `ReasoningPrior` (`build_pre_market_reasoning_priors`) | Pre-L26 Prior | `MEASURED_ON_DATA` | `play_by_play_2026.parquet` (`epa_facets`), `NflverseOLProvider`, `motif_nov28_sweep_math_bridge.py` (`st_trio`), `games.parquet` | Weekly Tuesday | Pre-market football prior; replaces sportsbook line as starting prior. |
| `L26_market_price_check_last` (`reasoning_first_update`) | `L26` ONLY | `MEASURED_ON_DATA` | ESPN inline de-vigged ML / `games.parquet` pre-kickoff ML | Live pre-kickoff | Enters LAST at `market_weight = 0.05` (hard cap `<= 0.08`); `0.0` in `pure_coach_first`. |
| `signals_from_ngs_2026` (`ngs_ryoe_*`, `ngs_stacked_box_pct`, `ngs_time_to_throw_high`, `ngs_separation_elite`, `ngs_cushion_tight`) | `L21`, `L22`, Board | `LEARNED_WALK_FORWARD_CV` | `data/nflverse/ngs_{passing,receiving,rushing}_2025_2026_w1_w10.parquet` + `wiring_order_v2_learned_weights_2026_11_29.json` | Weekly Tuesday | Strictly causal (`week < before_week`); honors `Geno Smith -> NYJ` and `Mike Evans -> SF`. |
| `signals_from_firecrawl_injuries` (`consecutive_dnp_days`, `full_practice_return`) | `L09`, Board | `LEARNED_WALK_FORWARD_CV` | `data/nflverse/pbp/w11_w12_live/injuries_2026.parquet` + Alexandria JSON | Daily Wed-Sat | Tracks official NFL `Did Not Participate In Practice` and `Full Participation` designations. |
| `signals_from_injuries` (`dline_starters_out`, `key_starters_out`) | `L09`, Board | `LEARNED_WALK_FORWARD_CV` | `data/engine/espn_nfl_injuries_2026-11-25.json` + `stage0_truth_s2026_w*.json` | Pre-slate + 90m pre-kick | Supports both `injuries[]` and legacy `teams[]` schemas. |
| `signals_from_cognitive_digest` (`presser_sentiment`, `coach_speak_delta`, `game_context_flag`, `coach_emotional_deflection`) | `L11`, `L17`, Board | `LEARNED_WALK_FORWARD_CV` | `cognitive_signals.json` + `coach_speak_emotional_deflection_probe.py` | Weekly Thu/Fri | Deduplicated to newest observation per `(team, signal_type)` to prevent narrative double-counting. |
| `signals_from_action_network` (`book_spread_dispersion`, `sharp_retail_shade`) | `L26` ONLY | `LEARNED_WALK_FORWARD_CV` | `docs/data-sources/research/*/action-network/scoreboard_*.json` | Live pre-kickoff | Strictly barred from `L01..L25`; enters only in `L26` post-reasoning market check. |
| `signals_from_weather` (`air_density_kg_m3`, `wind_kmh`) | `L05`, `L06` | `LEARNED_WALK_FORWARD_CV` | Stadium weather pilot JSON + `games.parquet` | Pre-kickoff | Walk-forward 5-fold 1-SE L2-logistic weights replacing frozen `1.10`/`1.08`. |
| `signals_from_scouting_kinematics` (`scouting_peak_burst_speed`, `scouting_cod_efficiency`) | `L15` | `LEARNED_WALK_FORWARD_CV` | Combine 10Hz tracking + learned CV table | Annual post-Combine | Replaces frozen `1.12`/`1.10`. |
| `signals_from_nemotron_vision` (`vision_pocket_depth_mean_yd`, `vision_receiver_separation_mean_yd`, `vision_angular_rush_threat_mean`) | `SHADOW` | `SHADOW_UNPROMOTED` | `intelligence/vision/data/*.parquet` audited vs W7-W11 `stats_player_week_2026.parquet` | Held until sample >= 500 plays | Out-of-sample W7-W11 correlation `r = 0.0071, p = 0.9444` (`BH q = 0.9444 >> 0.05`); `family_features_week1_to_8` route-sep vs `play_epa` overlap `n = 0`. Explicitly marked `SHADOW_UNPROMOTED` (`LR = 1.0`, logged in `unapplied`). |

---

## 2. 26-Layer Context Stack (`context_packet_builder.py` & `layer_registry.py`)

| Layer | Active Inputs & Equations | Deleted Silent Defaults | Provenance & Honest-Empty Rules |
| --- | --- | --- | --- |
| `L01_schedule_and_kickoff` | `games.parquet` `weekday`, `gametime` -> `window_slot`, `week` | Hardcoded Week 9 kickoff pin on Week 12 games | `MEASURED_ON_DATA`; enforces `as_of < kickoff_utc` (`TemporalLeakageError`). |
| `L02_totals_and_pace_prior` | Causal `neutral_pace_sec_per_snap` + `home_epa_prior` + `away_epa_prior` | Unconditioned 45.5 constant | `MEASURED_ON_DATA` from `play_by_play_2026.parquet` (`week <= W-1`). |
| `L03_team_efficiency_baseline` | Causal offensive/defensive EPA/play differential | Hardcoded `+0.04` / `+0.01` team fallbacks | `MEASURED_ON_DATA` (`play_by_play_2026.parquet`). |
| `L04_divisional_and_historical` | `is_divisional`, `rivalry_flag`, `lookahead_spot_flag`, `sandwich_spot_flag`, `home_rolling_3wk_margin`, `away_rolling_3wk_margin` | Missing schedule-spot flags | `MEASURED_ON_DATA` from `games.parquet` (`W-1`, `W`, `W+1` opponent win% & division structure). |
| `L05_standings_and_incentives` | Wave 5 incentive equations + playoff leverage | None | `LEARNED_WALK_FORWARD_CV` equation family batch. |
| `L06_venue_surface_and_weather` | `STADIUM_ELEV_AND_LAT_LON` `altitude_ft`, `acoustic_venue_tier`, live forecast `temp_f`/`wind_mph` | Deleted fake `70.0`/`0.0` & `55.0`/`9.5` unposted weather defaults | Emits `"attendance_data": "honest_empty: game-level attendance data absent"` and `"weather_observation_status": "honest_empty: forecast unposted at build time"` when forecast is absent. |
| `L07_officials_and_referee_crew` | Live referee crew + historical `referee_crew_tendency` (`games.parquet` 2023-2026) | Deleted `"OFF-REF-01"` silent official fallback | Emits `"referee_crew": "referee: unassigned at build time"` when crew is unposted. |
| `L08_rest_travel_and_circadian` | Exact Haversine `travel_miles` (`STADIUM_ELEV_AND_LAT_LON`), `timezone_delta_hours`, `rest_differential_days` | Missing travel distance | `MEASURED_ON_DATA`; emits `"player_sleep_data": "honest_empty: no player-level sleep source"`. |
| `L09_injuries_and_availability` | `stage0_truth_s2026_w*.json`, `injuries_2026.parquet` DNP, `espn_nfl_injuries_2026-11-25.json` | Deleted `home_cluster_injuries = 1` default | `MEASURED_ON_DATA`; emits `"player_nutrition_data": "honest_empty: no player-level nutrition source"`. |
| `L10_biomechanics_and_return_to_play` | `survival_return_and_streak_engine.py` KM + Efron Cox PH (`rtp_degradation_factor`, `c_index_comparable_pairs = 0.6195`) | Deleted hardcoded `rtp_degradation_factor = 0.94` | `MEASURED_ON_DATA` (`n = 542` spells, `324` events, `218` right-censored; immortal-time audit passed). |
| `L11, L12, L13, L17, L18` | Both `home_off_scheme`, `away_off_scheme`, `home_def_shell`, `away_def_shell` from FTN + PBP; `coach_change_recency`; `cognitive_digest` | Deleted `_TEAM_OFF_SCHEME`, `_TEAM_DEF_SHELL_DEFAULT`, `"SHANAHAN_WIDE_ZONE"`, `"COVER_4_QUARTERS"` fallbacks | `MEASURED_ON_DATA` (`ftn_charting_2026.parquet` motion, play-action, RPO, multi-back, blitz, box counts). |
| `L14, L20` | Usage Herfindahl + `players_master.parquet` (`birth_date`) position aging curves (`home_roster_age_curve_delta`, `away_roster_age_curve_delta`) | Unaged usage shares | `MEASURED_ON_DATA` (`players_master.parquet` joined to `stats_player_week_2026.parquet`). |
| `L15, L16, L19, L23, L25` | PROE 4th-down edge, blitz mismatch, neutral pace elasticity, red-zone TD prior, QB x wind interaction | None | `MEASURED_ON_DATA` + Wave 5 equation family batches. |
| `L21_qb_processing_and_pressure` | `L12 -> L13 -> L21` chain + 2026 NGS `avg_time_to_throw`, `cpoe`, `team_ryoe_per_att` | Unconditioned pocket projection | `MEASURED_ON_DATA` (`ngs_passing_2025_2026_w1_w10.parquet`, `ngs_rushing_2025_2026_w1_w10.parquet`). |
| `L22_receiving_separation_and_yac` | Real 2026 NGS `team_avg_separation_yd`, `top_separator_yd`, `team_yac_over_expected` | Deleted `0.115 + 0.35 * epa_per_play` synthetic formula | `MEASURED_ON_DATA` (`ngs_receiving_2025_2026_w1_w10.parquet`). |
| `L24_special_teams_and_field_position` | `compute_special_teams_and_field_position_trilogy` (`st_epa_per_play`, `fg_pat_st_epa_per_play`, `avg_drive_start_own_yl`) | Deleted `0.025` and `29.4` hardcoded constants | `MEASURED_ON_DATA` (`play_by_play_2026.parquet` special-teams & kickoff trilogy). |
| `L26_market_price_check_last` | `signals_from_action_network` + `reasoning_first_update` (`kl_vs_market_nats`, `conformal_band_90`) | Market entering before L26 | Enters strictly after all 25 football layers (`applied_market_weight = 0.05 <= 0.08`; `0.0` in `pure_coach_first`). |

---

## 3. Simulation Kernel Situational Constants (`sovereign_v61_true_coach_first_zero_book_sim_engine.py`)

Audited per Wiring Order Item 2 (Wave-2 integration target; cataloged here so zero constants remain undocumented):

| Constant / Mechanism in `sovereign_v61` | Current Value / Formula | Provenance Classification | Empirical / Literature Basis & Wave-2 Calibration Treatment |
| --- | --- | --- | --- |
| Base home-field advantage (`hfa_pts` / log-odds) | `~1.85-2.15 pts` (`0.0` neutral site) | `MEASURED_ON_DATA` | Modern NFL post-2020 HFA series (~2.0 pts, Brandon / `games.parquet`); cross-checked against re-estimated paired home-and-home logistic (`4.33` single-venue upper bound before rest/travel controls, `n=206` pairs). |
| Outdoor wind pass-efficiency damping | `-0.015` per mph above `12 mph` | `LEARNED_WALK_FORWARD_CV` | Calibrated on outdoor NFL `games.parquet` + `play_by_play_2026.parquet` completion/air-yard decay; zero effect inside domes. |
| Rest & short-week differential | `home_rest - away_rest` (`+/-0.018` log-odds/day, capped) | `LEARNED_WALK_FORWARD_CV` | Fitted via 5-fold walk-forward L2-logistic on `games.parquet` (`2019-2026`). |
| Circadian & Haversine travel fatigue | `-0.010 * |tz_delta| - 0.000012 * travel_miles` | `MEASURED_ON_DATA` | Exact stadium lat/lon Haversine miles (`STADIUM_ELEV_AND_LAT_LON`) + UTC offset delta. |
| Score-state script transitions (`leading_7plus`, `neutral_within_6`, `trailing_7plus`) | Empirical team pass-rate & pace matrices | `MEASURED_ON_DATA` | Point-in-time `play_by_play_2026.parquet` (`week < W`), coupled with Baker-McHale (2013) own-points hazard decay (`0.710` at 21 pts, `0.565` at 35 pts, `PUBLISHED_LITERATURE_PRIOR` refit on nflverse in Wave 2). |
| OL cluster depletion -> pressure & sack escalation | Per-starter out penalty on `pass_block_win_rate` (`-0.03` per OL out) | `MEASURED_ON_DATA` | Derived from `NflverseOLProvider` + `stage0_truth` + `injuries_2026.parquet`. |
| Return-to-play hazard & snap ceiling (`survival_return_and_streak_engine.py`) | Empirical KM `1 - 0.12 * S_out(2wk)` + Efron Cox PH | `MEASURED_ON_DATA` | `data/calibration/wiring_order_v2_health_survival_2026_11_29.json` (`n=542` spells, Harrell C-index `0.6195`). |
| Baker-McHale 10-state exact-score benchmark | Market-free Model 1 (`MAD = 7.9913`) | `PUBLISHED_LITERATURE_PRIOR` + `MEASURED_ON_DATA` | Squeeze Overclaim #1 enforced: only market-free Model 1 (never market-informed Model 2) serves as the analytic simulation bar. |
