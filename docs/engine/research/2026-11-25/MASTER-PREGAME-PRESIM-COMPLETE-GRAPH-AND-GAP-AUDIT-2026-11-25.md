# GSE MASTER PRE-GAME & PRE-SIMULATION COMPLETE GRAPH, EQUATION INVENTORY & GAP AUDIT (2026-11-25)

- **Generated (UTC):** `2026-11-26T09:26:53.017936+00:00`
- **Sovereign Kernels Indexed:** `BK-01 .. BK-604` (`274` distinct BK tags on disk; includes **V62 `BK-557..562`**, **V63 `BK-563..570`**, **V64 `BK-571..578`**, **V66 `BK-579..586`**)
- **Equation Matrices:** Python `12304` (`equation_executable_catalog_12304.json`) + TS `10414` (`8242` load-bearing across `288`-bit router)
- **Live Situational Radar & Rules:** `37` signals (`9` families, Py+TS 1:1 parity) + `81` anti-misleading-stat rules (`x-situational-80-rules.ts`) + `35` TS Aggregator Streams (`15A..15P`) + `26` Reasoning Layers (`L01..L26`)
- **Data Lake (`data/*`):** `54` top-level directories across `38452` files (`3081.18 MB`)

---

## 1. Architecture Graphs & Diagrams (4 Views)

### Diagram 1.1: End-to-End Pre-Game & Pre-Simulation Execution DAG (`Stage 0` -> `Stage 5` -> Storefront)

```mermaid
flowchart TD
  WX["Open-Meteo 48h Weather, Referees & Live Injuries (current_nfl_context_snapshot.json)"] --> S0
  S0["Stage 0: Live ESPN Scoreboard, Injuries, Transactions & PBP Starter Truth (enforce_stage0_roster_and_board_allowlist)"] --> R37["37-Signal 9-Family Live Situational Radar (Py + TS Parity)"]
  S0 --> S1A["Stage 1A: 38+ Coaching, PROE, Trench, Scheme & BDB2025 Layers"]
  S0 --> S1B["Stage 1B: 12,304-Eq Python Gate + 288-Bit TS MCP Router (8,242 Load-Bearing)"]
  R37 --> S2C["Stage 2 Compiler: 6-Family Cholesky, 80+7 Stat Rules & Corpus Integrator"]
  S1A --> S2C
  S1B --> S2C
  L01["Layers L01-L25 Pure Coach-First Stack (layer_registry.py)"] --> V63
  JEV["JEV 150+ Snap Full-Game Spine (~typesafe/jev-latest)"] --> V63
  BRG["Causal Bridge (15q, 15r, 15s, 15t, 15z, bk449 IRL, bk322 SCOP, bk52 EYI, bk275 Animus)"] --> V63
  S2C --> V63["Sovereign V63/V64/V66 Pre-Sim Bridge (BK-563..586): Kahn DAG, Crupi-Tentori, EVPI, Dixon-Coles, Davidson BT, UKF-IMM, Venn-Abers/FWL"]
  V63 --> V61["Stage 2/3 Sovereign V61 Zero-Book Simulator (10,000 Worlds x Full Clock, RK4 Aerodynamics, EWMA=0.65, RZ/SWDR/REDEPE)"]
  V61 --> S34["Stage 3/4 Conserved Allocation (Dirichlet-Multinomial + 2-Band Receiving + KKT)"]
  S34 --> S5["Stage 5 Books-Last Conjunction Gate, V62 TAN+PSI, V66 Venn-Abers, Compile Official Card v2 & Dossier Guard"]
  S5 --> WEB["Storefront stage5-gate (Accepts Canonical Underscore & Dot Sovereign Receipts)"]
```

### Diagram 1.2: Situational, Context, Weather, `L01-L26` Reasoning Layers & 37-Signal Radar

```mermaid
flowchart LR
  subgraph RADAR["37-Signal 9-Family Live Situational Radar"]
    F1["QB Availability (5 signals)"]
    F2["Coaching & Locker Room (6 signals)"]
    F3["Discipline & Off-Field (4 signals)"]
    F4["Skill & Trench Shocks (6 signals)"]
    F5["Positive Activations (3 signals)"]
    F6["Special Teams (2 signals)"]
    F7["Schedule, Travel & Fatigue (5 signals)"]
    F8["Narrative & Contract Stakes (4 signals)"]
    F9["Weather & Atmosphere (2 signals)"]
  end
  subgraph CHOL["6 Orthogonalized Situational Families (James-Stein Cap <= 0.35 Log-Odds)"]
    C1["pressure"]
    C2["weather"]
    C3["restFatigue"]
    C4["coveragePersonnel"]
    C5["qbSkillScript"]
    C6["marketMicrostructure (Stage 5 Only)"]
  end
  RADAR --> MSRA["TS Streams 15A..15Q + X-80 Rules + L01..L25 Layers"] --> CHOL
```

### Diagram 1.3: Complete Equation & Sovereign Kernel Matrix (`BK-01 .. BK-586`)

```mermaid
flowchart TB
  PY["Python Equation Catalog (12,304 Eq across 6 Domains)"] --> S1B["Stage 1B + MCP Cognitive Router (288 Signal Bits)"]
  TS["TS Matrix (10,414 Eq / 8,242 Load-Bearing, Categories A..G)"] --> S1B
  BK["Sovereign Kernel Spine (BK-01..BK-586 across Kernel Files)"] --> S2["V61 + V63 + V64 + V66 Simulation & Decision DAG"]
  EM["TS Expected Metrics (68 Modules) + NFL Modules (84 Modules)"] --> S2
  S1B --> S2
```

### Diagram 1.4: Autonomous 7-Source Frontier Research Harvester & Fail-Closed Quarantine

```mermaid
flowchart LR
  G1["GitHub API + Deep AST Inspector"] --> QF["Fail-Closed Offensive Quarantine + SPDX Classifier"]
  G2["OpenAlex API"] --> QF
  G3["arXiv Atom + alphaXiv"] --> QF
  G4["Semantic Scholar API"] --> QF
  G5["HuggingFace Hub API"] --> QF
  G6["Kaggle Local Zone1 + Manifest"] --> QF
  G7["katana.exe Allow-Listed Crawler"] --> QF
  QF --> |QUARANTINED = 0 Bytes| REJ["Quarantine Audit Log"]
  QF --> |APPROVED CLEAN-ROOM MATH| FEED["brain/feeds/2026-11-25/autonomous_frontier_research_harvest.jsonl"]
```

---

## 2. Ordered Stage-by-Stage Pre-Game & Pre-Simulation Execution Checklist

| Order | Stage ID | Module / Entrypoint | Exact Responsibility & Fail-Closed Invariant |
|---|---|---|---|
| 1 | `Stage 0.1` | `scripts/ops/gse_live_context_autosync.py` | Fetch ESPN live scoreboard, injuries, transactions, Open-Meteo 48h stadium forecast & referee crews -> `data/live/current_nfl_context_snapshot.json` + `current_breaking_news_turbulence.json` + GCS sync. |
| 2 | `Stage 0.2` | `scripts/ops/enforce_stage0_roster_and_board_allowlist.py` | Build fail-closed active `confirmed_qb1` & `excluded_players` truth (`Out`/`IR`/`PUP`/`Suspended`/midweek released); block inactive players zero-tolerance. |
| 3 | `Stage 0.3` | `intelligence/kernels/breaking_news_and_locker_room_turbulence.py` | Evaluate 37 signals across 9 families (including `QB1_RELEASED_OR_CUT_MIDWEEK`, `COACHING_LOCKER_ROOM_TURBULENCE`, weather, rest, reinstated stars). Zero lexical week sort bugs. |
| 4 | `Stage 1.1` | `scripts/ops/gse_connected_game_workflow.py` (`run_stage1a_all_38_coaching_and_scheme_layers`) | Compute 38+ non-market coaching, PROE, blitz/pressure, red-zone, tempo & script elasticity layers (`w11_w12_live/` first). |
| 5 | `Stage 1.2` | `intelligence/reasoning/equation_gate.py` & `packages/mcp-equations-server/src/mcp-cognitive-router.ts` | Gate all 12,304 Python equations & 10,414 TS equations (288-bit mask -> Spectral Orthogonalization -> James-Stein Shrinkage capped <= 0.35 log-odds). |
| 6 | `Stage 1.3` | `intelligence/reasoning/layers/layer_registry.py` (`L01..L25`) + `workflow_runner.py` | Execute non-market reasoning layers `L01..L25` & 5-track synthesis (`OL -> scheme -> QB -> trust`) while excluding `L26` market check until Stage 5. |
| 7 | `Stage 1.4` | `scripts/ops/run_live_game_ts_overlay_and_grounding.ts` & `master-situational-reasoning-aggregator.ts` | Run TS Streams `corpus`, `8` (80 rules), `12B..14E`, `15A..15P` (`zeroOrphan`, `liveRadar`, `V63`, `V64` ALL pre-shrinkage) -> Cholesky 6-family orthogonalizer. |
| 8 | `Stage 2.1` | `scripts/ops/run_jev_full_game_spine.py` (`~typesafe/jev-latest`) | Execute full-game Snap 1..150+ sequential play-by-play JEV spine conditioned on situational priors. |
| 9 | `Stage 2.2` | `sovereign_v63` (`BK-563..568`) + `sovereign_v64` (`BK-573..577`) + `_collect_coach_safe_legacy_causal_and_kernel_priors` | Execute Kahn Decision DAG halt check, Crupi-Tentori news shrinkage, EVPI planner, non-transitive preference, Dixon-Coles TD grid, Davidson BT, UKF-IMM regime filter, Media/Janus cross-exam, `15q/15r/15s/15t/15z`, `bk449` IRL, `bk322` SCOP -> verified zero-bookmaker `coach_safe_upstream_bridge`. |
| 10 | `Stage 2/3` | `intelligence/kernels/sovereign_v61_true_coach_first_zero_book_sim_engine.py` | Run 10,000-world pure coach-first full-clock simulation (RK4 weather aerodynamics, DPI, dynamic kickoff wind, `rz_td`, `swdr`, `redepe`). Zero Gaussian shortcuts, zero market inputs. |
| 11 | `Stage 3/4` | `run_stage3_and_4_conserved_post_sim_projections` + `apply_stage4_conformal_and_calibration` | Dirichlet-Multinomial conserved target/carry reallocation + 2-band receiving + Barber weighted conformal calibration & OOS calibration heads. |
| 12 | `Stage 5` | `run_stage5_360_conjunction_gate` + `L26_market_price_check_last` + `apps/web/lib/packages/stage5-gate.ts` | Books enter LAST: goto de-vig (`bk51`), V62 TAN + PSI drift firewall, `prop_family_calibration_heads` quarantine, V63 GMO pool (`bk569`), V64 Survival (`bk571`), Murphy (`bk572`), CVaR Kelly (`bk576`), `top_15_antigrift_enforced`, cryptographic receipt verification. |
| 13 | `Stage 5.2` | `scripts/ops/compile_official_confidence_card.py` + `scripts/guardrails/connected-workflow-dossier-guard.py` | Compile deterministic v2 official cards (`antigrift_passed && sniper_stage5_eligible`, `<=1.50u` cluster cap, `GAME_ENV` parlay anchors only, `compiler_card_sha256`), verified fail-closed before commit/publish. |
| 14 | `Cadence` | `scripts/ops/run_gameday_cadence_pipeline.py` + `scripts/ops/audit_structure_and_consistency.py` | Execute T-85m fail-closed window chain (`Stage 0 -> Workflow -> Compile Card -> Guardrail`) + cross-system manifest/quarantine/engine consistency audit. |

---

## 3. Complete Sovereign Kernel File Inventory (`BK-01 .. BK-604`, All `54` Files)

| Kernel Module (`intelligence/kernels/`) | BK Range (Count) | Tier | Key Exported Functions |
|---|---|---|---|
| `book_synthesized_alpha_kernels_v2.py` | `BK-8..BK-13` (6) | `RECEIPT_OR_OFFLINE_ONLY` | `TeamKalmanState`, `KalmanNFLStateSpaceFilter`, `BenterLogitModel`, `benter_two_stage_conditional_logit_fit`, `benter_combine_market_and_fundamental` |
| `corpus_deep_alpha_kernels_v3.py` | `BK-14..BK-20` (7) | `RECEIPT_OR_OFFLINE_ONLY` | `wheatcroft_cumulative_outcome_deviation`, `fit_schedule_adjusted_epa_ridge`, `qb_kneeldown_rush_haircut`, `nfl_sgp_clayton_joint_prob`, `fast_pressure_sack_weight` |
| `corpus_deep_alpha_kernels_v4.py` | `BK-21..BK-24` (4) | `RECEIPT_OR_OFFLINE_ONLY` | `american_to_implied_prob`, `bk21_power_devig_favorite_longshot`, `bk22_heteroscedastic_quantile_over_prob`, `bk23_regularized_bradley_terry_ratings`, `bk24_referee_crew_empirical_bayes_bias` |
| `spatial_opportunity_alpha_kernels_v5.py` | `BK-25..BK-27` (3) | `RECEIPT_OR_OFFLINE_ONLY` | `bk25_unravelsports_spatial_separation_control`, `bk26_ff_opportunity_regression_alpha`, `bk27_sportsdataverse_multisport_context_adapter` |
| `deep_calibration_and_game_kernels_v6.py` | `BK-28..BK-31` (4) | `RECEIPT_OR_OFFLINE_ONLY` | `bk28_fit_beta_calibration`, `bk28_apply_beta_calibration`, `bk29_turnover_rz_luck_regression`, `bk30_skewed_gamma_over_prob`, `bk31_coach_rz_kicker_fg_expected` |
| `role_transition_and_conformal_kernels_v7.py` | `BK-14..BK-35` (9) | `RECEIPT_OR_OFFLINE_ONLY` | `bk32_causal_role_transition_override`, `bk33_fit_conformal_and_catalyst_weights`, `bk33_score_conformal_margin`, `bk34_score_10_game_catalysts`, `bk35_com_poisson_over_prob` |
| `live_ingame_and_bdb2027_kernels_v8.py` | `BK-31..BK-39` (5) | `RECEIPT_OR_OFFLINE_ONLY` | `bk36_live_ingame_sticky_prior_arb`, `bk37_live_coverage_funnel_reallocation`, `bk38_rz_stall_clock_burn_correlation`, `bk39_bdb2027_spatial_trench_coverage_physics` |
| `bdb2027_kinematics_and_ultrasniper_v9.py` | `BK-40..BK-42` (3) | `RECEIPT_OR_OFFLINE_ONLY` | `bk40_ot_vs_edge_getoff_trench_kinematics`, `bk41_wr_route_kinetics_and_db_hip_transition`, `load_player_kinematic_and_qbr_tables`, `bk42_select_80pct_ultrasniper_card` |
| `cross_repo_and_gdrive_synthesis_v10.py` | `BK-43..BK-46` (4) | `RECEIPT_OR_OFFLINE_ONLY` | `bk43_hazan_hedge_online_ensemble_update`, `bk44_eprocess_martingale_and_brier_skill`, `bk45_ghost_density_hmm_coverage_and_ev`, `bk46_nfl_farm_and_scheme_shift_modifiers` |
| `osf_and_eyi_alpha_kernels_v11.py` | `BK-49..BK-49` (1) | `RECEIPT_OR_OFFLINE_ONLY` | `osf_student_t_multilevel_team_epa`, `osf_team_specific_random_slope_hfa`, `osf_selective_penalty_epa_decomposition`, `osf_qb_volatility_gini_and_voloe`, `osf_wr1_split_defense_epa` |
| `venn_abers_goto_and_eyifootball_v12.py` | `BK-50..BK-52` (3) | `ACTIVE_STAGE0_5` | `VennABERSCalibrator`, `bk51_american_to_implied`, `bk51_goto_conversion_devig`, `bk51_pickem_flex_ev`, `bk52_eyi_football_physics_composite` |
| `osf10_and_drive_books_alpha_kernels_v13.py` | `BK-55..BK-60` (6) | `RECEIPT_OR_OFFLINE_ONLY` | `bk55_availability_confound_diagnostic`, `bk55_week_ahead_soft_tissue_hazard`, `bk56_confidence_filtered_ensemble_vote`, `bk57_american_to_raw_prob`, `bk57_reverse_engineer_alt_ladder_kernel` |
| `interception_smartfootball_taleb_v14.py` | `BK-61..BK-64` (4) | `RECEIPT_OR_OFFLINE_ONLY` | `bk61_student_t_upper_tail_dependence`, `bk61_interception_sgp_extreme_script`, `bk61_interception_coach_deviation_and_kneel_guard`, `bk62_smart_football_scheme_matchup_matrix`, `bk63_taleb_fat_tail_pareto_ceiling` |
| `drive_150k_vault_alpha_kernels_v15.py` | `BK-65..BK-72` (8) | `RECEIPT_OR_OFFLINE_ONLY` | `bk65_murphy_bocpd_regime_changepoint`, `bk66_polyanskiy_kl_info_gain_gate`, `bk67_bertsekas_rollout_and_voi_stopping`, `bk68_lattimore_exp3_klucb_allocator`, `bk69_vershynin_mp_spectral_cov_denoise` |
| `all_leverage_300k_equations_v16.py` | `BK-57..BK-92` (21) | `RECEIPT_OR_OFFLINE_ONLY` | `bk73_hawkes_steam_and_kyle_lambda`, `bk74_variance_reduced_mc_prop_sim`, `bk75_bdb_presnap_kinematics_separation`, `bk76_passing_graph_entropy_and_fiedler`, `bk77_behavioral_prospect_and_recency_debias` |
| `biomech_trench_rk4_and_spatial_ghosts_v22.py` | `BK-127..BK-132` (6) | `ACTIVE_V61` | `bk127_k14_biomech_rtp_decay_and_early_exit_hazard`, `bk128_k08_cox_weibull_shared_frailty_trench`, `bk129_k16_rk4_prolate_aerodynamics_and_q4_metabolic_decay`, `bk130_nfl_context_re_ghost_hmm_spatial_suite`, `bk131_k04_sinkhorn_vmls_12cell_sutva_reallocator` |
| `alphaxiv_aggregation_credal_abol_aci_v34.py` | `BK-200..BK-205` (6) | `RECEIPT_OR_OFFLINE_ONLY` | `bk200_prior_agnostic_log_odds_aggregator`, `bk201_projective_substitutes_extremizer`, `bk202_blackwell_calibrated_maxmin_lp_aggregator`, `bk203_curvature_matched_proper_scoring_and_dual_head`, `bk204_abol_adaptive_bayesian_conformal_inference` |
| `alphaxiv_live_discovery_ghosts_tmle_snaptiming_v36.py` | `BK-214..BK-218` (5) | `RECEIPT_OR_OFFLINE_ONLY` | `bk214_yurko_5d_rfcde_ghost_defender_yac_value`, `bk215_factorized_coverage_disguise_and_nhmm_motion_scheme`, `bk216_tmle_kicker_parr_and_combine_hurdle_decay`, `bk217_nguyen_yurko_gamma_snap_timing_and_supermimic_world_rollout`, `run_phase78_v36_master_retraining` |
| `google_research_dopamine_fedjax_vizier_tbr_ortools_v39.py` | `BK-237..BK-243` (7) | `RECEIPT_OR_OFFLINE_ONLY` | `bk237_google_tbr1_and_trimmed_match_causal_regime`, `bk238_dopamine_c51_projection_and_iqn_cvar_distortion`, `bk239_fedjax_32team_fedprox_scaffold_shrinkage`, `bk240_vizier_matern52_gp_ei_ucb_ehvi_optimizer`, `bk241_ortools_min_cost_flow_injury_target_reallocator` |
| `nflverse_reference_4th_seed_ngsclean_ftn_pfr_v41.py` | `BK-249..BK-258` (10) | `RECEIPT_OR_OFFLINE_ONLY` | `bk249_nfl4th_exact_wp_decision_engine`, `rank_full_nfl_season_nflseedr`, `bk250_nflseedr_exact_tiebreaker_and_2026_sim`, `attach_causal_ftn_pfr_to_panel`, `bk251_build_causal_ftn_pfr_advstats_team_features` |
| `spearman_epv_cqr_qrf_bytetrack_statsbomb_v41.py` | `BK-254..BK-259` (6) | `RECEIPT_OR_OFFLINE_ONLY` | `default_spearman_pitch_control_params`, `calculate_spearman_pitch_control_at_target`, `bk254_laurie_spearman_ode_pitch_control_and_metrica_epv`, `bk255_angelopoulos_split_conformal_cqr_and_aci`, `qrf_quantiles_to_key_number_margin_pmf` |
| `nflverse_20table_crosswalk_contracts_openmeteo_v43.py` | `BK-265..BK-269` (5) | `RECEIPT_OR_OFFLINE_ONLY` | `bk265_nfl4th_500play_2024_golden_parity_audit`, `bk266_inventory_20_nflverse_tables_and_67_sources_head_audit`, `safe_crosswalk_join`, `bk267_gsis_id_canonical_entity_crosswalk`, `bk268_contracts_oos_epa_per_dollar_combine_reliability` |
| `revenge_narrative_coordinator_animus_v43.py` | `BK-274..BK-277` (4) | `ACTIVE_STAGE0_5` | `bk274_21season_stratified_revenge_empirical_study`, `bk275_vocal_public_animus_commitment_and_izof_arousal_kernel`, `bk276_dirichlet_zero_sum_revenge_target_allocator`, `bk277_amon_ra_st_brown_vs_ben_johnson_chi_det_w12_showcase` |
| `coupled_equilibrium_multisport_bayes_and_orphan_unpark_v44.py` | `BK-251..BK-283` (11) | `RECEIPT_OR_OFFLINE_ONLY` | `bk278_kalman_deconfounded_active_lineup_innovation_kdali`, `evaluate_coupled_game_player_system`, `bk279_closed_loop_coupled_equation_equilibrium_jacobian`, `devig_three_methods`, `required_bets_for_power` |
| `deep_nflverse_snaps_penalties_participation_draft_v45.py` | `BK-291..BK-295` (5) | `RECEIPT_OR_OFFLINE_ONLY` | `bk295_build_coaching_ftn_ngs_team_week_enrichment`, `bk292_crew_4channel_penalty_flag_physics_cref4`, `compute_causal_phase97_features_dataframe`, `run_phase97_deep_nflverse_spine_suite` |
| `coordinator_asymmetry_nflfarm35_multisurface_coupling_v45.py` | `BK-36..BK-301` (16) | `RECEIPT_OR_OFFLINE_ONLY` | `bk300_cleanroom_21_contextual_equations_parity`, `bk296_nflfarm_36cycle_and_21context_cleanroom_ledger`, `bk297_coordinator_counter_insider_asymmetry_ccia`, `evaluate_five_surface_coupled_equilibrium`, `bk298_five_surface_coupled_equilibrium_propagator_mcei` |
| `universal_260_sports_metrics_encyclopedia_v46.py` | `BK-117..BK-308` (21) | `RECEIPT_OR_OFFLINE_ONLY` | `evaluate_universal_sport_metric`, `run_phase100_universal_260_metrics_encyclopedia` |
| `omega_v4_reconciliation_and_harvey_naci_v47.py` | `BK-317..BK-321` (5) | `RECEIPT_OR_OFFLINE_ONLY` | `bk318_verify_pre_slate_tnf_standings_leak_subtraction`, `compute_causal_phase103_omega_v4_dataframe`, `bk320_harvey_multiplicative_heteroskedastic_naci_ngs_receiving`, `bk321_alphaxiv_distributional_soccer_and_schervish_proper_scoring`, `run_phase103_omega_v4_and_harvey_naci_suite` |
| `linefree_k01_k07_fwl_mp_lowdin_pid_v47.py` | `BK-322..BK-325` (4) | `ACTIVE_STAGE0_5` | `bk322_k01_linefree_scop_survival_density`, `fit_k07_linefree_fwl_mp_lowdin_transform`, `apply_k07_linefree_transform`, `bk325_williams_beer_nonnegative_pid`, `compute_causal_phase104_whitened_dataframe` |
| `closed_loop_rgi_ortools_izof_familiarity_jacobian_v47.py` | `BK-326..BK-329` (4) | `RECEIPT_OR_OFFLINE_ONLY` | `bk326_min_cost_flow_target_conservation`, `bk327_hanin_izof_over_arousal_damping`, `bk328_asymmetric_ex_coordinator_familiarity_decay`, `evaluate_closed_loop_5surface_state`, `bk329_closed_loop_16x12_equilibrium_jacobian` |
| `rams_dime_blitz_counter_sumer_matchup_v49.py` | `BK-347..BK-351` (5) | `ACTIVE_V61` | `bk347_rams_dime_and_protection_robber_counter_kernel`, `bk348_sumersports_clock_sticks_tackling_coupled_audit`, `build_causal_phase110_game_panel`, `bk350_wr_redzone_target_share_and_conversion_separator`, `bk351_week12_conditional_playoff_leverage_and_kalshi_audit` |
| `alphaxiv_85paper_universe_copula_hvz_blownlead_v51.py` | `BK-385..BK-389` (5) | `RECEIPT_OR_OFFLINE_ONLY` | `bk385_build_causal_universe_circadian_shortweek_panel`, `clark_expected_max_two_gaussians`, `bk386_hvz_clark_gpp_ceiling_vs_chalk_trap`, `bk387_real2026_nfl_blom_copula_and_whitrow_sgp_vig_firewall`, `bk388_real2026_pbp_pep_fractional_tackles_ehcp_and_nflwar` |
| `sweep60day_ep_net_kickoff_robustdfs_leap_covshift_v52.py` | `BK-397..BK-402` (6) | `RECEIPT_OR_OFFLINE_ONLY` | `dixon_coles_tau_td_pmf`, `karlis_ntzoufras_bivariate_poisson_pmf`, `bk397_real2026_net_next_possession_scoring_ep_and_hierarchical_fg`, `dirichlet_vacancy_renormalize`, `bk398_real2026_marcel_negbin_dirichlet_icc_and_onoff_vacancy` |
| `bdb_2019_2027_zoo_strain_ghosts_entmax_cutforce_v55.py` | `BK-433..BK-439` (7) | `ACTIVE_V61` | `zoo_symmetric_relational_pool`, `compute_199bin_crps`, `bk433_bdb2020_zoo_199bin_crps_and_relational_pooling`, `who_blocks_whom_and_strain`, `bk434_bdb2023_strain_who_blocks_whom_and_bdb2025_silent_count_cadence` |
| `real_pbp_maxent_irl_sys13_17_and_real_combining_v56.py` | `BK-449..BK-452` (4) | `ACTIVE_STAGE0_5` | `bk449_fit_real_nfl_maxent_irl_coaching_rewards`, `bk450_evaluate_sys13_sys14_sys15_sys17_on_real_nfl_data`, `bk451_452_real_20pillar_combining_rgax_and_conditioning_audit`, `run_phase125_real_irl_lanes_and_combining_suite` |
| `sovereign_solutions_mrsc_ioshmm_smcr_kintda_cdim_v57.py` | `BK-475..BK-482` (8) | `ACTIVE_V61` | `bk475_gse_mrsc_ascm_quarter_tensor_synthetic_control`, `bk476_gse_io_shmm_covariate_sticky_drive_regimes`, `bk477_gse_smcr_decoy_4state_injury_workload`, `compute_kinematic_ellipsoid_passing_saddle`, `bk478_benchmark_kinematic_ellipsoid_vs_isotropic_vr` |
| `cmsac_cmu_statthink_nlp_conformal_v58.py` | `BK-494..BK-504` (11) | `ACTIVE_V61` | `compute_hierarchical_batted_pass_rate`, `bk494_fit_real_nfl_hierarchical_batted_passes`, `compute_shannon_surprisal_disruption_weight`, `bk495_fit_real_2026_swdr_surprisal_pass_rush`, `compute_qb_progression_target_entropy` |
| `out_of_box_dpi_kickoff_fatigue_trade_killline_v59.py` | `BK-517..BK-522` (6) | `ACTIVE_V61` | `compute_dpi_spot_foul_cannibalization`, `compute_midseason_trade_acclimation`, `compute_cumulative_contact_load_and_ot_fatigue`, `compute_dynamic_kickoff_wind_field_position`, `compute_late_season_elimination_and_clinch_adjustment` |
| `multisport_pickem_dp_nba_nhl_cfb_v59.py` | `BK-523..BK-528` (6) | `ACTIVE_STAGE0_5` | `devig_shin_two_way`, `compute_exact_pickem_multinomial_slip_ev`, `compute_scale_aware_prop_prob_and_push`, `evaluate_pair_correlation_and_cannibalization`, `compute_nba_situational_prop_adjustment` |
| `x_sweep_nov25_am_bayesian_qb_wowy_pgwe_fg55_v60.py` | `BK-541..BK-546` (6) | `ACTIVE_V61` | `compute_bayesian_qb_posterior`, `compute_bayesian_qb_starter_mixture`, `compute_wowy_hapm_stability_blend`, `compute_pgwe_single_game_prob`, `reproduce_2026_pgwe_32team_fraud_table` |
| `sovereign_v61_true_coach_first_zero_book_sim_engine.py` | `BK-127..BK-556` (19) | `ACTIVE_V61` | `BookmakerContaminationError`, `assert_zero_bookmaker_contamination_pre_stage5`, `load_causal_2026_coach_and_roster_features`, `compile_holistic_coach_psych_nutrition_and_sovereign_tensor`, `simulate_pure_coach_first_matchup` |
| `sovereign_v62_tan_ids_second_opinion_and_drift_firewall.py` | `BK-557..BK-562` (6) | `ACTIVE_STAGE0_5` | `CleanRoomTANModel`, `fit_equal_frequency_quantile_edges`, `discretize_with_edges`, `bk557_fit_tan_cmi_bayesian_network`, `bk557_score_tan_posteriors_and_trap_logodds` |
| `sovereign_v63_frontier_calibration_preference_and_dag.py` | `BK-563..BK-570` (8) | `ACTIVE_STAGE0_5` | `bk563_execute_fail_closed_decision_dag_and_cascade`, `bk564_crupi_tentori_z_and_logodds_news_shrinkage`, `fit_optimal_logodds_news_scale`, `bk565_evpi_pre_decision_evidence_planner`, `bk566_saerens_em_label_shift_and_mondrian_conformal` |
| `sovereign_v63_openjev2_gpm_firth_glicko2_imm_cascade_survival.py` | `BK-563..BK-575` (13) | `ACTIVE_V61` | `bk563_openjev2_dual_channel_calibration_and_dag`, `bk564_context_skew_symmetric_general_preference`, `bk565_firth_jeffreys_bt_and_symmetric_davidson_tie`, `bk566_glicko2_volatility_bye_inflation_and_shock`, `bk567_imm_nis_adaptive_kalman_and_matern_rest` |
| `sovereign_v64_survival_murphy_dc_bt_ukf_and_podcast.py` | `BK-571..BK-578` (8) | `ACTIVE_STAGE0_5` | `bk571_survival_calibration_ipcw_ibs_and_cindex`, `bk572_murphy_brier_decomposition_and_adaptive_ece`, `bk573_dixon_coles_low_score_rho_and_time_decay_mle`, `bk574_davidson_covariate_bayesian_bradley_terry`, `bk575_ukf_imm_regime_state_filter` |
| `sovereign_v66_props_fwl_venn_abers_bivariate_engine.py` | `BK-579..BK-586` (8) | `ACTIVE_STAGE0_5` | `raw_quantile50_gaussian_over_prob`, `bk581_props_fit_predict_4block_fwl_ridge`, `bk582_props_swap_antisymmetric_interactions`, `bk584_props_snap_timing_volume_modifier`, `bk585_props_dynamic_bivariate_poisson_and_ewma_bt` |
| `sovereign_v66_venn_abers_beta_fwl_smoothece_snaptiming.py` | `BK-579..BK-586` (8) | `ACTIVE_STAGE0_5` | `pava_isotonic_non_decreasing`, `bk579_inductive_and_cross_venn_abers_calibrate`, `bk580_fit_predict_monotone_beta_calibration`, `pool_venn_abers_and_beta_log_linear`, `bk581_fit_predict_fwl_block_ridge_logistic` |
| `sovereign_v67_flame_regin_yara_trap_radar_engine.py` | `BK-587..BK-592` (6) | `ACTIVE_STAGE0_5` | `bk587_flame_incremental_cholesky_ridge_updater`, `bk588_wsd_seasonal_schedule`, `bk588_fla_gated_delta_rule_regime_memory`, `bk589_yara_ast_bookmaker_trap_radar`, `bk590_regin_treenav_antiskip_and_rounds_to_done` |
| `sovereign_v67_hodgerank_blacklitterman_shin_tweedie_copula_frechet.py` | `BK-587..BK-592` (6) | `RECEIPT_OR_OFFLINE_ONLY` | `bk587_hodgerank_pairwise_intransitivity`, `bk588_black_litterman_stack_posterior`, `bk589_shin_insider_devig`, `bk590_tweedie_empirical_bayes_selection_debias`, `bk591_frechet_hoeffding_clayton_sgp_bounds` |
| `sovereign_v68_techrxiv15_slpo_marl_synergy_exchange_engine.py` | `BK-599..BK-604` (6) | `ACTIVE_STAGE0_5` | `bk599_no_free_money_pinsker_vig_friction_gate`, `bk600_slpo_ternary_reference_abstain_calibrator`, `bk601_coma_marl_off_def_shell_counterfactual_advantage`, `bk602_nmf_kinematic_muscular_synergy_asymmetry`, `bk603_purged_walkforward_oof_fold_simplex_and_entropy_search` |
| `book_synthesized_alpha_kernels.py` | None | `RECEIPT_OR_OFFLINE_ONLY` | `estimate_eb_prior_strength`, `empirical_bayes_hierarchical_shrink`, `market_anchored_logodds_shrink`, `market_anchored_mean_blend`, `dixon_coles_time_decay_weights` |
| `breaking_news_and_locker_room_turbulence.py` | None | `ACTIVE_STAGE0_5` | `is_short_week_kickoff`, `compute_team_schedule_context`, `score_team_turbulence_signals`, `evaluate_team_breaking_news_and_turbulence`, `evaluate_matchup_breaking_news_and_turbulence` |
| `recent_snap_role_trap_firewall.py` | None | `ACTIVE_STAGE0_5` | `audit_prop_candidate_traps`, `audit_board_tan_second_opinion_and_psi_drift`, `load_player_snap_and_stat_context`, `load_bulk_snap_and_stat_context` |
| `three.py` | None | `ORPHAN_QUEUE` | `KernelGap`, `kernel_01_market_strength`, `kernel_02_form`, `kernel_03_shell` |

---

## 4. Complete Equation & Expected-Metrics Catalog

### 4.1 Python Equation Catalog (`data/equations/equation_executable_catalog_12304.json`)

- **Total Equations:** `12304`
- **Domain Breakdown:** `coveragePersonnel`: 2029, `marketMicrostructure`: 2028, `pressure`: 2073, `qbSkillScript`: 2028, `restFatigue`: 2073, `weather`: 2073
- **Gate Statuses:** `VALIDATED`: 12304
- **Top Formula Types:** `linear_logit`: 1368, `bilinear_interaction`: 1367, `rational_pade`: 1367, `exponential_survival`: 1367, `bellman_advantage`: 1367, `copula_tail`: 1367, `conformal_quantile`: 1367, `sheaf_laplacian`: 1367, `python_callable`: 1367

### 4.2 TypeScript Matrix (`data/engine/thousand_equation_matrix_2026.json`) & Cognitive Router

- **Total Equations:** `10414` (`8242` load-bearing) mapped onto **`288`-bit context mask** (`SIGNAL_FAMILIES = 288`).
- **Categories (`A..G`):** `A`: 2160, `B`: 558, `C`: 358, `D`: 651, `E`: 475, `F`: 5348, `G`: 864
- **Top Clusters:** `market_microstructure` (2809), `shard_b_weather_aerodynamics` (2055), `sweep_market_microstructure` (1731), `sports_analytics_metrics` (557), `shard_b_market_microstructure` (363), `shard_b_biomechanical_rest_fatigue` (236), `workload_and_injuries` (235), `sweep_qb_skill_script` (208), `shard_b_coverage_personnel` (179), `situational_execution` (164), `sweep_coverage_personnel` (126), `shard_b_trench_pressure` (117)

### 4.3 TS Expected-Metrics & Athlete Physics Modules (`packages/prediction-engine/src/expected-metrics/`, all 68)

`adjusted-scramble-epa.ts`, `any-a.ts`, `avg-separation-expected.ts`, `batch3-sports-physics-bridge.ts`, `chronological-time.ts`, `cpae-aggregate.ts`, `cpae-surface.ts`, `defensive-fantasy-points-allowed.ts`, `defensive-field-zone-split.ts`, `defensive-success-allowed.ts`, `defensive-target-share.ts`, `directional-qb-epa.ts`, `down-conversion.ts`, `drive-failure-rate.ts`, `drive-outcome-distribution.ts`, `drives.ts`, `epa-per-target.ts`, `expected-completion.ts`, `expected-cushion-separation.ts`, `expected-points.ts`, `expected-rush-yards.ts`, `expected-yac.ts`, `game-script-splits.ts`, `index.ts`, `linear.ts`, `logistic.ts`, `manageable-third-down.ts`, `morning-sweep-d333e74.ts`, `negative-play-rate.ts`, `neutral-script-epa.ts`, `nflverse-pbp-mapper.ts`, `numeric.ts`, `opponent-kick-miss.ts`, `pass-defense-fragility-profile.ts`, `play-action-epa-split.ts`, `play-caller-fingerprint.ts`, `play-size-distribution.ts`, `pressure-elusiveness-collision.ts`, `qb-aggressiveness-expected.ts`, `qb-conditioned-receiver-efficiency.ts`, `qb-opponent-tier-efficiency-split.ts`, `qb-opponent-tier-split.ts`, `qb-penalty-epa.ts`, `qb-post-first-int-efficiency-split.ts`, `qb-pressure-change.ts`, `qb-red-zone-carry-share.ts`, `qb-scramble-epa.ts`, `red-zone-carry-share.ts`, `remaining-schedule-difficulty.ts`, `rollup.ts`, `scripted-epa-split.ts`, `sequencing-volatility.ts`, `shotgun-split.ts`, `situational-expected-metrics-catalog.ts`, `snap-differential.ts`, `success-rate.ts`, `target-success.ts`, `te-target-rate.ts`, `team-special-teams-epa.ts`, `textbook-algorithms-bridge.ts`, `third-down-sacks.ts`, `third-down-target-share.ts`, `toxic-differential.ts`, `types.ts`, `validation.ts`, `win-probability.ts`, `wr-depth-after-leader.ts`, `yoy-persistence.ts`

---

## 5. Complete 26-Layer Reasoning Stack (`intelligence/reasoning/layers/`, All `26` Layers)

| # | Layer File ID | Family | Execution Stage | Layer Purpose |
|---|---|---|---|---|
| `L01` | `L01_schedule_and_kickoff.py` | `schedule` | `STAGE_1_2_PRE_SIM_ZERO_BOOK` | Schedule, Kickoff Window, Broadcast Slot & Week Context |
| `L02` | `L02_totals_and_pace_prior.py` | `pace` | `STAGE_1_2_PRE_SIM_ZERO_BOOK` | Totals & Implied Scoring Environment Prior |
| `L03` | `L03_team_efficiency_baseline.py` | `epa` | `STAGE_1_2_PRE_SIM_ZERO_BOOK` | Team Offensive/Defensive Efficiency Baselines (EPA/Play, Success Rate) |
| `L04` | `L04_divisional_and_historical.py` | `historical` | `STAGE_1_2_PRE_SIM_ZERO_BOOK` | Divisional & Historical Matchup Priors |
| `L05` | `L05_standings_and_incentives.py` | `incentives` | `STAGE_1_2_PRE_SIM_ZERO_BOOK` | Standings, Playoff Leverage & Contract/Milestone Incentives |
| `L06` | `L06_venue_surface_and_weather.py` | `weather` | `STAGE_1_2_PRE_SIM_ZERO_BOOK` | Venue, Surface, Altitude, Dome/Outdoor & Live Weather |
| `L07` | `L07_officials_and_referee_crew.py` | `referee` | `STAGE_1_2_PRE_SIM_ZERO_BOOK` | Officials & Referee Crew Assignment (Penalty Rates, Pace Impact) |
| `L08` | `L08_rest_travel_and_circadian.py` | `fatigue` | `STAGE_1_2_PRE_SIM_ZERO_BOOK` | Rest, Travel, Circadian Shift & Short-Week Fatigue |
| `L09` | `L09_injuries_and_availability.py` | `injury` | `STAGE_1_2_PRE_SIM_ZERO_BOOK` | Injuries, Active Availability (DNP/LP/FP) & Cluster Depletion |
| `L10` | `L10_biomechanics_and_return_to_play.py` | `biomechanics` | `STAGE_1_2_PRE_SIM_ZERO_BOOK` | Biomechanical & Trauma Return-to-Play Degradation Curves (GSI) |
| `L11` | `L11_coaching_minds_and_playcallers.py` | `coaching` | `STAGE_1_2_PRE_SIM_ZERO_BOOK` | Coaching Minds: HC/OC/DC Tendencies, 4th-Down, Motion & Play-Action |
| `L12` | `L12_trench_matchup_ol_vs_dl.py` | `trench` | `STAGE_1_2_PRE_SIM_ZERO_BOOK` | Trench Matchup: OL Pass Protection (2-Jet/3-Jet) vs DL Pass-Rush Win Rates |
| `L13` | `L13_scheme_vs_scheme.py` | `scheme` | `STAGE_1_2_PRE_SIM_ZERO_BOOK` | Scheme vs Scheme: Offensive System vs Defensive Front/Shell |
| `L14` | `L14_player_vs_player.py` | `route` | `STAGE_1_2_PRE_SIM_ZERO_BOOK` | Player vs Player: WR/CB Shadow, OL/DL 1-on-1 & TE/S Matchups |
| `L15` | `L15_coach_vs_coach.py` | `coaching` | `STAGE_1_2_PRE_SIM_ZERO_BOOK` | Coach vs Coach: Playcaller vs Defensive Coordinator Chess Match |
| `L16` | `L16_coach_vs_player.py` | `coverage` | `STAGE_1_2_PRE_SIM_ZERO_BOOK` | Coach vs Player: Coordinator Bracket/Isolation Rules on Focal Players |
| `L17` | `L17_player_vs_scheme.py` | `coverage` | `STAGE_1_2_PRE_SIM_ZERO_BOOK` | Player vs Scheme: Route Concepts vs Man/Zone & Cover 1/2/3/4 Shells |
| `L18` | `L18_scheme_vs_team.py` | `scheme` | `STAGE_1_2_PRE_SIM_ZERO_BOOK` | Scheme vs Team: Personnel & Discipline vs RPO, Play-Action & Screens |
| `L19` | `L19_pace_and_game_state_clock.py` | `tempo` | `STAGE_1_2_PRE_SIM_ZERO_BOOK` | Pace, Play-Clock Behavior, No-Huddle & Game-State Script Transitions |
| `L20` | `L20_usage_snap_route_shares.py` | `usage` | `STAGE_1_2_PRE_SIM_ZERO_BOOK` | Usage: Snap Share, Route Participation, Target/Air-Yard/Carry Share |
| `L21` | `L21_qb_processing_and_pressure.py` | `qb` | `STAGE_1_2_PRE_SIM_ZERO_BOOK` | QB Processing: Time-to-Throw, Pressure-to-Sack & Clean vs Pressured Grade |
| `L22` | `L22_receiving_separation_and_yac.py` | `route` | `STAGE_1_2_PRE_SIM_ZERO_BOOK` | Receiving & Route Separation: Cushion, Break Separation & YACOE |
| `L23` | `L23_red_zone_and_goal_line.py` | `red_zone` | `STAGE_1_2_PRE_SIM_ZERO_BOOK` | Red-Zone & Goal-Line Conversion Mechanics |
| `L24` | `L24_special_teams_and_field_position.py` | `special_teams` | `STAGE_1_2_PRE_SIM_ZERO_BOOK` | Special Teams: Kicker Range/Weather, Punt Net & Kickoff Landing Zone |
| `L25` | `L25_cross_layer_interaction_terms.py` | `conformal` | `STAGE_1_2_PRE_SIM_ZERO_BOOK` | Cross-Layer Non-Linear Interaction Terms (Trench x Wind x QB Mobility) |
| `L26` | `L26_market_price_check_last.py` | `market` | `STAGE_5_PRICE_CHECK_LAST` | Market Price Check (Entered LAST, Weighted SMALLEST <= 0.08) |

---

## 6. Complete Situational, Context, 37-Signal Radar & 80-Rule Inventory

### 6.1 All `37` Live Breaking-News & Situational Radar Signals (`SIGNAL_CATALOG`, 9 Families)

| Signal ID | Family | Severity | Direction | Off EPA Delta | Def EPA Delta | CQR Mult |
|---|---|---|---|---:|---:|---:|
| `QB1_RELEASED_OR_CUT_MIDWEEK` | `QB_AVAILABILITY` | `CRITICAL` | `offense` | -0.0500 | +0.0000 | 1.14 |
| `QB1_OUT_OR_IR_MULTI_WEEK` | `QB_AVAILABILITY` | `CRITICAL` | `offense` | -0.0420 | +0.0000 | 1.11 |
| `QB1_BENCHED_TRANSITION` | `QB_AVAILABILITY` | `ELEVATED` | `offense` | -0.0280 | +0.0000 | 1.09 |
| `QB1_CONCUSSION_OR_DNP_MIDWEEK` | `QB_AVAILABILITY` | `ELEVATED` | `offense` | -0.0180 | +0.0000 | 1.08 |
| `QB1_RETURN_OR_DEBUT_TRANSITION` | `QB_AVAILABILITY` | `INFO` | `offense` | -0.0060 | +0.0000 | 1.06 |
| `HC_FIRED_OR_INTERIM_TAKEOVER` | `COACHING_LOCKER_ROOM` | `CRITICAL` | `both` | -0.0280 | +0.0250 | 1.14 |
| `OC_FIRED_OR_PLAYCALLER_STRIPPED` | `COACHING_LOCKER_ROOM` | `ELEVATED` | `offense` | -0.0320 | +0.0000 | 1.10 |
| `DC_FIRED_OR_INTERIM_DC_TAKEOVER` | `COACHING_LOCKER_ROOM` | `ELEVATED` | `defense` | +0.0000 | +0.0340 | 1.10 |
| `COACHING_LOCKER_ROOM_TURBULENCE` | `COACHING_LOCKER_ROOM` | `CRITICAL` | `both` | -0.0280 | +0.0140 | 1.10 |
| `SCHEME_SIMPLIFICATION_MIDWEEK` | `COACHING_LOCKER_ROOM` | `INFO` | `offense` | -0.0100 | +0.0000 | 1.04 |
| `COACHING_HOT_SEAT_OR_LOSING_SKID_SPIRAL` | `COACHING_LOCKER_ROOM` | `ELEVATED` | `both` | -0.0120 | +0.0120 | 1.05 |
| `CONDUCT_DETRIMENTAL_TEAM_SUSPENSION` | `DISCIPLINE_OFF_FIELD` | `ELEVATED` | `position_routed` | -0.0220 | +0.0080 | 1.09 |
| `LEAGUE_SUSPENSION_POLICY_VIOLATION` | `DISCIPLINE_OFF_FIELD` | `ELEVATED` | `position_routed` | -0.0160 | +0.0080 | 1.07 |
| `OFF_FIELD_LEGAL_OR_PERSONAL_DISTRACTION` | `DISCIPLINE_OFF_FIELD` | `ELEVATED` | `team_uncertainty` | -0.0080 | +0.0060 | 1.06 |
| `TRADE_REQUEST_HOLD_IN_OR_DISGRUNTLED_STAR` | `DISCIPLINE_OFF_FIELD` | `ELEVATED` | `position_routed` | -0.0120 | +0.0000 | 1.06 |
| `RB1_OUT_SUSPENDED_OR_CONCUSSION` | `SKILL_TRENCH_SHOCKS` | `ELEVATED` | `offense_rush` | -0.0160 | +0.0000 | 1.06 |
| `WR1_OR_TE1_OUT_OR_IR_MIDWEEK` | `SKILL_TRENCH_SHOCKS` | `ELEVATED` | `offense_pass` | -0.0220 | +0.0000 | 1.07 |
| `OL_STARTER_OUT_OR_IR_MIDWEEK` | `SKILL_TRENCH_SHOCKS` | `ELEVATED` | `offense_trench` | -0.0180 | +0.0000 | 1.06 |
| `DEF_FRONT_EDGE_DL_LB_OUT_OR_IR` | `SKILL_TRENCH_SHOCKS` | `ELEVATED` | `defense_front` | +0.0000 | +0.0200 | 1.05 |
| `DEF_SECONDARY_CB_S_OUT_OR_IR` | `SKILL_TRENCH_SHOCKS` | `ELEVATED` | `defense_secondary` | +0.0000 | +0.0220 | 1.06 |
| `STARTER_CLUSTER_INJURY_WAVE` | `SKILL_TRENCH_SHOCKS` | `ELEVATED` | `both` | -0.0160 | +0.0160 | 1.09 |
| `STARTER_REINSTATED_FROM_IR_PUP` | `POSITIVE_ACTIVATIONS` | `POSITIVE` | `position_routed` | +0.0140 | -0.0180 | 1.03 |
| `DESIGNATED_TO_RETURN_PRACTICE_WINDOW` | `POSITIVE_ACTIVATIONS` | `POSITIVE` | `informational` | +0.0000 | +0.0000 | 1.02 |
| `HIGH_PROFILE_MIDSEASON_ACQUISITION` | `POSITIVE_ACTIVATIONS` | `INFO` | `position_routed` | -0.0040 | +0.0000 | 1.04 |
| `KICKER_INJURED_OR_EMERGENCY_SIGNING` | `SPECIAL_TEAMS` | `ELEVATED` | `special_teams` | -0.0040 | +0.0000 | 1.04 |
| `PUNTER_OR_LONG_SNAPPER_DISRUPTION` | `SPECIAL_TEAMS` | `INFO` | `special_teams` | -0.0040 | +0.0040 | 1.03 |
| `SHORT_WEEK_COMPOUNDING` | `SCHEDULE_TRAVEL_FATIGUE` | `ELEVATED` | `fatigue_2h` | -0.0100 | +0.0100 | 1.05 |
| `THREE_GAMES_IN_11_DAYS_COMPRESSION` | `SCHEDULE_TRAVEL_FATIGUE` | `ELEVATED` | `fatigue_2h` | -0.0120 | +0.0140 | 1.05 |
| `POST_OVERTIME_SHORT_RECOVERY` | `SCHEDULE_TRAVEL_FATIGUE` | `INFO` | `fatigue_2h` | -0.0080 | +0.0120 | 1.04 |
| `CROSS_COUNTRY_CIRCADIAN_OR_ALTITUDE_SHOCK` | `SCHEDULE_TRAVEL_FATIGUE` | `INFO` | `travel_circadian` | -0.0120 | +0.0080 | 1.04 |
| `POST_BYE_PREPARATION_BOOST` | `SCHEDULE_TRAVEL_FATIGUE` | `POSITIVE` | `both` | +0.0120 | -0.0100 | 1.00 |
| `REVENGE_OR_DEPARTED_COORDINATOR_GRUDGE` | `NARRATIVE_STAKES_REGIME` | `POSITIVE` | `targeted_offense` | +0.0100 | +0.0000 | 1.05 |
| `DIVISIONAL_FIRST_PLACE_OR_MUST_WIN_STAKES` | `NARRATIVE_STAKES_REGIME` | `POSITIVE` | `stakes` | +0.0050 | -0.0050 | 1.00 |
| `ELIMINATED_TANK_OR_ROOKIE_WALL_REGIME` | `NARRATIVE_STAKES_REGIME` | `ELEVATED` | `late_season_effort` | -0.0140 | +0.0140 | 1.06 |
| `CONTRACT_INCENTIVE_OR_MILESTONE_WATCH` | `NARRATIVE_STAKES_REGIME` | `POSITIVE` | `player_prop_watch` | +0.0000 | +0.0000 | 1.02 |
| `SEVERE_WEATHER_WIND_COLD_PRECIP_SHOCK` | `WEATHER_ATMOSPHERE` | `ELEVATED` | `weather` | -0.0200 | +0.0000 | 1.07 |
| `HOME_PRIMETIME_ATMOSPHERE_SPOT` | `WEATHER_ATMOSPHERE` | `POSITIVE` | `home_atmosphere` | +0.0060 | -0.0060 | 1.00 |

### 6.2 TypeScript Situational Aggregator Named Streams (`35` Streams in `master-situational-reasoning-aggregator.ts`)

`corpus:applyCorpusGroundingToFamilyDeltas`, `13A:runNgsAwsCnnAttentionCoveragePipeline`, `13B:computeLeverageAdjustedEpa`, `13B:evaluateDecisionBranchWp`, `14B:computeTackleProbability`, `14B:computeClobMicroPrice`, `14C:filterKnownAt`, `12B:computeQbEpaGiniAndVolOe`, `12C:estimateMultilevelTeamEpaAbility`, `12D:evaluateDefenseAgainstWr1`, `14D:bayesianReverseTokenLogitUpdate`, `8:validateFeatureAgainstMisleadingStats`, `15A:evaluateBelichickTenMetrics`, `15B:computeCatchableBallAndPlacementEdge`, `15C:evaluateTargetFunnelMatchup`, `15D:computeRushConceptZoneGapMatchup`, `15E:evaluateConformalSelectiveAbstention`, `15F:computeBorghesiWeatherAndRosenQbBackupTransition`, `15G:detectKatsMarketCusumAndHarmonicRegime`, `0:stage0RosterGate`, `15H:computeTebAvalancheBraidOverlay`, `15I:evaluateZeroOrphanExpectedMetricsOverlay`, `15J:evaluateUniversalNfl360MetricAndSituationalDossier`, `15K:evaluateMegaSweep20261106Pipeline`, `15L:evaluateLiveCorpusPlaybookAnd4BookBundle`, `15M:evaluateWhitefieldTrenchIsolationBundle`, `15N:evaluateMatchupLiveSituationalDisruption`, `15L2:evaluateFoundryCorpusSituationalPriors`, `15O:evaluateSovereignV63FrontierCalibrationAndDag`, `15P:evaluateSovereignV64SurvivalMurphyDcBtUkf`, `15Q:evaluateSovereignV66VennAbersBetaFwlBundle`, `15R:evaluateSovereignV66PropsBundle`, `15S:evaluateSovereignV67Bundle`, `15T:evaluateSovereignV68Bundle`, `14E:emitMindFeedRecord`

### 6.3 All `81` X-Situational & Anti-Misleading-Stat Rules (`x-situational-80-rules.ts`)

| Rule ID | Theme | Source Tag | Evaluator | Principle / Firewall Rule |
|---|---|---|---|---|
| `1.1` | T1 | `@EaglesXsandOs` | `leverage` | Separate EPA (point value of the state change) from leverage/WPA (what the state change is worth in win probability). Weight plays by game state when the target is winning or team  |
| `1.2` | T1 | `@ScottKacsmar` | `leverage` | The price of a yard is set by down and distance. Never credit a play's yards without the state it started in; short-of-the-sticks gains late in a series are worth far more than the |
| `1.3` | T1 | `@zxcvbnmwill` | `leverage` | Value is the change in state, not the yardage. Any feature built on raw yards without the before/after state is measuring the wrong thing. |
| `1.4` | T1 | `@galenhall` | `leverage` | Near the goal lines, price the failure state, not just the conversion. Red-zone and backed-up states need their own baselines; a flat model mis-ranks both plays and decisions there |
| `1.5` | T1 | `@ArkansasQuant` | `leverage` | Evaluate decisions by the delta versus the alternative, never by the absolute success rate. Leverage is a gap, not a level. |
| `1.6` | T1 | `@BenjaminSolak` | `leverage` | Judge decisions by the ex-ante WP delta (+14.5%), not by the outcome that followed. Resulting is a training-data poison: a correct go that fails is still a correct go. |
| `1.7` | T1 | `@Timo_NFL` | `leverage` | Edge states (1 second left, kneel-out clocks, OT) are separate regimes, not the tail of the mid-game distribution. The same nominal choice is a different decision depending on whic |
| `1.9` | T1 | `@tejfbanalytics` | `leverage` | Track cumulative decision WPA. A coach/team decision tendency is a measurable, persistent quantity — small per-play leaks are a real signal, not noise. |
| `1.10` | T1 | `@nfl4thbot` | `leverage` | Do not treat early-game decisions as low-stakes by default. Price every 4th down in WP; the coach's conservative lean is not evidence the model is wrong. |
| `2.1` | T2 | `@dwainmcfarland` | `script` | Learn a team-specific offset from the script-conditioned expectation. Score changes the play call in a predictable direction, but the size of the shift is a team trait. |
| `2.2` | T2 | `@LateRoundQB` | `script` | Estimate pace, pass rate, and efficiency in close games first (margin within ~6, or WP roughly 20–80%). That is the team prior; extreme scripts are a separate state. |
| `2.3` | T2 | `@grok` | `script` | Train on residuals versus expected pass rate given score, down, and distance (PROE), not on raw attempt shares. (Provenance note: this post is from X's own AI account summarizing t |
| `2.4` | T2 | `@PurpyNFL` | `script` | Any feature built from attempt counts must be script-adjusted before it enters a model, or it encodes the schedule of scores the team happened to face. |
| `2.5` | T2 | `@PurpyNFL` | `script` | Exclude or reclassify kneel-downs, sacks, and scrambles before estimating script effects or team tendencies. |
| `2.6` | T2 | `@bjT98504` | `script` | Condition run-defense evaluation on score and leverage, or the ranking will track opponent script rather than defensive quality. |
| `2.7` | T2 | `@Moneylinehacks` | `script` | Do not treat rush or pass attempts as exogenous inputs when predicting points, spreads, or player yardage. Volume and team success are jointly determined by script. |
| `2.8` | T2 | `@LinkofSunshine` | `script` | Any pass-volume feature must carry the score state with it, or the model will learn the arrow of causality backwards. |
| `2.9` | T2 | `@hawkblogger` | `script` | Shrink extreme-script rates hard when a team rarely trails or rarely leads. Never pool trailing EPA with leading EPA. |
| `2.10` | T2 | `@NFLSnapIQ` | `script` | The neutral-script early-down split is the diagnostic view. Build it before drawing any conclusion about coaching philosophy. |
| `2.11` | T2 | `@BAI8app` | `script` | Do not average across states. Reweight to a common script distribution before ranking teams or feeding a predictive feature. |
| `2.12` | T2 | `@RoyRobi73192051` | `script` | Encode the base rule as the expectation; measure every team and game as a deviation from it. |
| `3.1` | T3 | `@SharpFootball` | `redzone` | Define the red zone as its own state (inside the 20, goal-to-go nested inside it) and score the drive outcome — TD vs FG vs nothing — separately from the yards earned getting there |
| `3.2` | T3 | `@GridironInfo_` | `redzone` | Keep red-zone EPA as a split feature for both offense and defense; never let full-field EPA stand in for it. |
| `3.3` | T3 | `@SharpFootball` | `redzone` | Within the red zone, split by down. An aggregate red-zone number can hide the exact down where the offense breaks. |
| `3.4` | T3 | `@TheJetPress` | `redzone` | Full-field explosiveness does not imply finishing ability. Model the red zone as a distinct regime with its own team ratings. |
| `3.5` | T3 | `@dmlr53` | `redzone` | Backed-up is a negative-EP state; value plays from it in EP/EPA, never raw yards, or the model overvalues empty yardage from bad field position. |
| `3.6` | T3 | `@officialctpod` | `redzone` | Fourth-down conversion priors must be era-current and distance-specific; stale priors systematically under-price going for it. |
| `3.8` | T3 | `@GridironInfo_` | `redzone` | The two-minute drill is its own efficiency regime. Condition on clock, timeouts, and score; do not borrow neutral-script play values into it. |
| `3.9` | T3 | `@YUNOsports_NFL` | `redzone` | Carry a clutch/two-minute conversion split for offense and defense separately from overall third-down rates. |
| `3.10` | T3 | `@RedlineFootball` | `redzone` | State the WP band any EPA feature was computed on (common operational garbage-time definitions: WP outside ~5–95% or ~10–90%, or 17+ down in Q4). Rankings without the filter defini |
| `3.12` | T3 | `@LordReebs` | `redzone` | Player efficiency features must be state-split. A QB's red-zone TD/INT profile is a separate quantity from his overall line and can diverge sharply. |
| `4.1` | T4 | `@RyanPaganetti` | `decision` | Price the full WP of go vs punt with branch values (WP after success ≈ 71%, after failure ≈ 29%), not conversion rate alone. A modest conversion chance still wins when the alternat |
| `4.2` | T4 | `@BenjaminSolak` | `decision` | Always price all three branches. In long-field-goal range late in a tie, the field goal can be dominated by both alternatives. |
| `4.3` | T4 | `@billbarnwell` | `decision` | Historical base rates in narrow state bins are strong priors. When a coach deviates from a near-unanimous bin, the burden of proof is on the deviation. |
| `4.4` | T4 | `@NextGenStats` | `decision` | No state is categorically off-limits to the EV computation. Compute the branches everywhere; let the numbers, not field-position folklore, draw the lines. |
| `4.6` | T4 | `@MikeReiss` | `decision` | Score margin interacts with the kick/go choice: a field goal that leaves you still trailing by two scores is worth less than its points. Model the margin after each branch, not jus |
| `4.8` | T4 | `@nfl4thbot` | `decision` | A coach's conservative lean is not automatically justified by information the model lacks. Several-point WP edges are rarely overturned by personnel adjustments (backup QB, kicker  |
| `5.1` | T5 | `@SharpFootball` | `personnel` | Personnel is a prior on the defensive response, not just an offensive label. Model the response (base vs nickel, box, shell) as part of the play's context. |
| `5.2` | T5 | `@Michael_Nania` | `personnel` | Expected production is team-by-package specific. A single team efficiency number that ignores personnel mix blends away the actual signal. |
| `5.3` | T5 | `@Bumi_mind` | `personnel` | Split run and pass expectations by package and encode the interaction. A personnel main effect without the run/pass interaction will be wrong in both directions. |
| `5.4` | T5 | `@sambruchhaus` | `personnel` | Condition on the receiving threat of TE2/FB (target rate, receiving grade), not just the personnel label. The label alone does not determine the defensive price. |
| `5.5` | T5 | `@JonnyPage9` | `personnel` | Expected rush value depends on personnel AND the box and width it creates. Include formation width (spread vs condensed) as a feature alongside personnel. |
| `5.6` | T5 | `@RyanPaganetti` | `personnel` | Coverage shell is part of the same tradeoff as personnel. Predict shell from personnel (and vice versa), then predict EPA conditional on the shell. |
| `5.7` | T5 | `@HoodBall_15` | `personnel` | The value of heavy personnel is partly the conflict it imposes, not the bodies themselves. Features should capture gap count and LB conflict, not only box count. |
| `5.8` | T5 | `@Kovb41` | `personnel` | Never use box count as a standalone feature. Its effect is an interaction with personnel and era; model it as such. |
| `5.9` | T5 | `@popofansports` | `personnel` | Credit for beating a heavy box should be adjusted for whether the offense forced that box or simply declared heavy and ran into the natural response. |
| `5.10` | T5 | `@CaseL731` | `personnel` | Usage is endogenous — defenses price tendencies in. Residual EPA after conditioning on personnel, down-and-distance, and defensive response is closer to skill than raw EPA by perso |
| `6.1` | T6 | `@SalVetriDFS` | `backup` | Condition skill-player volume and efficiency on the specific quarterback, game by game. A starter/backup flag is too coarse — the identity of the QB is the feature. |
| `6.2` | T6 | `@KyleM_FF` | `backup` | Do not apply a uniform backup-QB penalty. Target share and per-route efficiency can survive the QB change while TD rate does not; model the components separately, by player. |
| `6.3` | T6 | `@weatherqb` | `weather` | Apply player-specific weather interactions measured against each player's own baseline, never a single game-level weather penalty. |
| `6.4` | T6 | `@weatherqb` | `weather` | Wind speed (with a ~15 mph threshold) should directly cut QB/WR/kicker expectations. Do not transfer the lost passing value to running backs by assumption. |
| `6.5` | T6 | `@AlexCaruso` | `weather` | Model weather as an interaction with the player's own history and home environment, not as a main effect applied to everyone equally. |
| `6.6` | T6 | `@SharpFootball` | `attrition` | Days-of-rest difference and short-week indicators are material features. Flag extreme differentials (multiple days, repeated short weeks, opponents off byes) explicitly. |
| `6.7` | T6 | `@JusttheFoosball` | `attrition` | Treat OL availability as a first-class, graded feature: number of starters out, replacement quality (veteran vs rookie), and injury vs coach's-decision. It should shift expected QB |
| `6.8` | T6 | `@CynicalPublius` | `attrition` | Altitude is an acclimatization effect, asymmetric by team and by half. Model visitor performance decay at elevation venues rather than a flat venue penalty. |
| `6.10` | T6 | `@trenchpower2025` | `attrition` | Track injury context beyond the binary out/active label — practice participation, injury type, and playing-through-it status all change expected performance even when the player is |
| `7.1` | T7 | `@AdamKoffler` | `market` | Forecast wind speed and precipitation should directly lower expected points, especially outdoors. Weather hits totals more than spreads. |
| `7.2` | T7 | `@MrMathBet` | `market` | Confirmed QB absence is a first-order repricing event (team strength and scoring rate, immediately). Score injury clusters, not single absences. A move against the public ticket sp |
| `7.3` | T7 | `@offshoreinsider` | `market` | QB-to-IR is not a flag, it is a multi-point team-strength rewrite applied immediately. Moves of this size with a confirmed availability cause should be treated as information-compl |
| `7.4` | T7 | `@SBD` | `market` | Availability news propagates across markets at once. Cross-market consistency is a check on whether a move is news-driven or flow-driven. |
| `7.5` | T7 | `@BTBSportsIntel` | `market` | Unexplained moves are information. Do not assume every move has a fully observed public driver at the moment it happens; soft availability signals belong in the model before offici |
| `7.6` | T7 | `@kukluxkraut` | `market` | Weight moves by the numbers they cross. A move through 3 or 7 is stronger evidence than an equal move elsewhere, and overshoot past a key is a fade candidate once the news is alrea |
| `7.7` | T7 | `@fredwinss_` | `market` | Short-week and rest-differential indicators belong in the pre-move prior — the market applies them before any news arrives. |
| `7.8` | T7 | `@QcrackinBookies` | `market` | Context factors compound. Price weather and venue together; a total move can be the sum of two situational inputs, neither of which is team news. |
| `8.1` | T8 | `@statsowar` | `gate` | A yard is not a yard. Score plays against pre-snap expected points (down, distance, field position), not absolute yards. |
| `8.2` | T8 | `@ArifHasanNFL` | `gate` | Prefer per-play rates over totals for any quality judgment, and carry the script context with any volume feature. |
| `8.3` | T8 | `@ARKNDJL` | `gate` | Completion percentage is not accuracy. Condition on air yards/aDOT, designed YAC, and throw difficulty (CPOE or depth bins) before comparing passers. |
| `8.4` | T8 | `@AccidentalZen` | `gate` | Adjust defensive yardage for opponent run/pass mix and opponent quality, or use success-rate / adjusted metrics. Never rank a defense on raw yards allowed. |
| `8.5` | T8 | `@EaglesXsandOs` | `gate` | Stack the adjustments: state value (EPA) → leverage (WP context) → opponent quality. Each layer removes a different lie. (Same post as Record 1.1 — the lesson differs by theme.) |
| `8.6` | T8 | `@ScottKacsmar` | `gate` | Do not treat play EPA as player skill. Split air yards from YAC and be explicit about credit assignment before aggregating plays into player ratings. (Same post as Record 1.2.) |
| `8.7` | T8 | `@KenIngalls` | `gate` | Yards/play is a rough efficiency proxy, not the full read. The model should hunt the residual: the ~19% of EPA that down, distance, and state explain beyond yardage. |
| `8.8` | T8 | `@LordBenne` | `gate` | Pair yards per play with success rate, negative-play rate, and third-down conversion. Averages without the distribution are a different (worse) statistic. |
| `8.9` | T8 | `@Saint_FinX` | `gate` | Points beat empty yards. The target should be scoring value or EPA; raw yards are a feature, never the verdict. |
| `8.10` | T8 | `@PukaJimmer` | `gate` | Normalize by opportunity and starting state before any cross-team comparison of totals. |
| `7.9` | T7 | `GSE Emission Firewall` | `market` | Unpriced Prop Board Circuit Breaker: zero two-sided juice requires mandatory PASS. |
| `7.10` | T7 | `GSE Emission Firewall` | `market` | Immutable Pregame Direction Freeze (Rule H3 Anti-Flip): pregame direction cannot silently flip without new verified injury/weather. |
| `8.11` | T8 | `GSE Misleading-Stat Firewall` | `gate` | Play-Clock-at-Snap pooled without down stratification is a proven down confound (pooled t=-3.63 collapses to t=+0.02 within down). |
| `8.12` | T8 | `GSE Misleading-Stat Firewall` | `gate` | Disguise collapse hazard without pre-snap spatial width normalization is confounded by formation width. |
| `8.13` | T8 | `GSE Misleading-Stat Firewall` | `gate` | Cumulative season rushing yards are confounded by carry volume (R^2~0.99); de-confound to per-carry RYOE rate. |
| `8.14` | T8 | `GSE Misleading-Stat Firewall` | `gate` | Stunt/twist pressure rate without OL slide/chip protection context overstates pass-rush disruption. |
| `8.15` | T8 | `GSE Misleading-Stat Firewall` | `gate` | Right-censored career cohorts and relative-risk claims without base-rate denominators create spurious edges. |

---

## 7. Complete Datasets Inventory Across All `54` `data/*` Directories

| Directory | Files | Total MB | Stage Role | Representative Files |
|---|---:|---:|---|---|
| `data/arxiv_2026_11_alphaxiv` | 4 | 0.13 | `RESEARCH_OR_AUXILIARY` | `alphaxiv_28paper_dfl_causal_sports_integrity_and_rg_vault_2026.json`, `alphaxiv_31paper_frontier_and_arithmetic_audit_vault_2026.json`, `alphaxiv_66paper_persistent_memory_durable_ci_governance_and_spec_ledger_vault_2026.json`, `alphaxiv_78paper_conformal_copula_dfs_parlay_nfl_and_referee_vault_2026.json` |
| `data/audits` | 82 | 8.52 | `ACTIVE_PIPELINE` | `doctrine.cpython-312.pyc`, `adversarial_reaudit_2026_11_06.md`, `antigravity_portal_workspace_and_posthog_pr1243_receipt_2026_11_06.json`, `autonomous_frontier_harvester_latest.json` |
| `data/backtest` | 1 | 0.0 | `RESEARCH_OR_AUXILIARY` | `.gitignore` |
| `data/beex-picks` | 1 | 0.0 | `RESEARCH_OR_AUXILIARY` | `2026-09-18-texans-bengals-week2.md` |
| `data/bundles` | 1 | 0.23 | `RESEARCH_OR_AUXILIARY` | `2026-10-25-week7-sunday-master.json` |
| `data/calibration` | 8 | 0.06 | `ACTIVE_PIPELINE` | `market_calibration_heads_2026.json`, `multisport_walkforward_heads_2026.json`, `prop_family_calibration_heads_2026.json`, `sovereign_v65_walkforward_oos_calibration_2026.json` |
| `data/cards` | 3 | 0.01 | `RESEARCH_OR_AUXILIARY` | `multisport_daily_card_2026_11_16.md`, `ranked_plays_card_w10_lac_bal.md`, `ranked_plays_card_w11_ind_hou.md` |
| `data/coach-brain` | 5 | 32.5 | `RESEARCH_OR_AUXILIARY` | `clarusc64_8_coherence_suites_zone1.jsonl`, `coach-brain-train.jsonl`, `coach-brain-val.jsonl`, `hf_adamroch_play_normalization_zone1.jsonl` |
| `data/content-os` | 20 | 12.22 | `RESEARCH_OR_AUXILIARY` | `NOVA_SOUL.md`, `APPROVAL-DIGEST-2026-10-29.json`, `20261029-BOARD-01.json`, `20261029-DEBATE-01.json` |
| `data/context_packets` | 35 | 89.24 | `ACTIVE_PIPELINE` | `2024_10_CIN_BAL.json`, `2026_09_ARI_SEA.json`, `2026_09_BUF_MIN.json`, `2026_09_CIN_ATL.json` |
| `data/corpus` | 155 | 76.18 | `ACTIVE_PIPELINE` | `dfs_lineup_optimization_5000_page_corpus_2026_11_07.json`, `downloads_20_sovereign_artifacts_2026_11_07.jsonl`, `grading_feedback_records.jsonl`, `MANIFEST.md` |
| `data/corpus_parsed_full` | 3 | 1.28 | `RESEARCH_OR_AUXILIARY` | `extracted_theorems_lemmas_algorithms_2026_11_06.jsonl`, `page_by_page_zero_skip_audit_2026_11_06.json`, `parsed_877_papers_index.json` |
| `data/decision-time-prices` | 7 | 0.01 | `RESEARCH_OR_AUXILIARY` | `2026-10-21.jsonl`, `2026-10-22.jsonl`, `2026-10-25.jsonl`, `2026-11-02.jsonl` |
| `data/dfs` | 62 | 2.12 | `RESEARCH_OR_AUXILIARY` | `DKSalaries_week9_main_2026-11-08.csv`, `DKSalaries_week9_tnf_jax_bal_2026-11-05.csv`, `Dad_Top20_DK_Upload_FullSlate_Week9_2026_11_08.csv`, `Dad_Top20_DK_Upload_MainSlate_Week9_2026_11_08.csv` |
| `data/engine` | 809 | 258.87 | `ACTIVE_PIPELINE` | `2026-11-02-MNF-CHI-SEA-SETTLEMENT-AND-LEDGER.md`, `2026-11-09-WEEK9-SUNDAY-SETTLEMENT-AND-LEDGER.md`, `AUTONOMOUS-AUTHOR-GRAPH-HARVEST-2026-11-03.json`, `INGESTION-MANIFEST-2026-11-02.json` |
| `data/equations` | 2 | 63.18 | `ACTIVE_PIPELINE` | `equation_executable_catalog_12304.json`, `equation_execution_registry.jsonl` |
| `data/ev` | 1 | 0.0 | `RESEARCH_OR_AUXILIARY` | `live_ev_board.json` |
| `data/eval` | 52 | 1.62 | `RESEARCH_OR_AUXILIARY` | `cycle17_vs_cycle16_oos_nov22_comparison_2026_11_23.json`, `dark_intelligence_bakeoff_leaderboard_2026_11_18.json`, `intelligence_overhaul_ablation_2026_11_23.json`, `intelligence_v2_ablation_2026_11_23.json` |
| `data/external_benchmarks_2026_11_06` | 12 | 7.59 | `RESEARCH_OR_AUXILIARY` | `arc_challenge_test_50.json`, `forecastbench_2024_07_21_llm_questions.json`, `forecastbench_2024_07_21_resolutions.json`, `forecastbench_leaderboard_baseline.csv` |
| `data/external_verified_2026_11_06` | 11 | 6.11 | `RESEARCH_OR_AUXILIARY` | `firstandthirty_fanduel_pass_yds_history.csv`, `firstandthirty_fanduel_receptions_history.csv`, `firstandthirty_game_context.csv`, `firstandthirty_merged_props_with_context.csv` |
| `data/fantasy` | 2 | 0.05 | `RESEARCH_OR_AUXILIARY` | `sleeper_live_trending_waivers_2026_11_07.json`, `week9_unified_fantasy_and_dfs_rankings_2026_11_07.json` |
| `data/film_room_2026` | 36337 | 1652.25 | `RESEARCH_OR_AUXILIARY` | `blocking_frame_0001.jpg`, `blocking_frame_0002.jpg`, `blocking_frame_0003.jpg`, `blocking_frame_0004.jpg` |
| `data/frontier_ingestion` | 23 | 0.04 | `RESEARCH_OR_AUXILIARY` | `0805_3583_pure_logic.tex`, `0805_3583_summary.md`, `1601_03641_pure_logic.tex`, `1601_03641_summary.md` |
| `data/grok-export` | 1 | 0.0 | `RESEARCH_OR_AUXILIARY` | `.gitignore` |
| `data/gse-dataset` | 61 | 511.72 | `RESEARCH_OR_AUXILIARY` | `bridge-premises.jsonl`, `contracts.jsonl`, `DKSalaries-Week3-SunMon.csv`, `airwave-edges.jsonl` |
| `data/identity` | 2 | 3.53 | `RESEARCH_OR_AUXILIARY` | `canonical_entities.jsonl`, `player_tenure_map.jsonl` |
| `data/live` | 3 | 0.25 | `ACTIVE_PIPELINE` | `auto_daily_funnel_drafts.json`, `current_breaking_news_turbulence.json`, `current_nfl_context_snapshot.json` |
| `data/llm` | 2 | 8.94 | `RESEARCH_OR_AUXILIARY` | `gse-coach-brain-v1-sft.jsonl`, `gse_gsi_rlvr_220_curriculum_2026.jsonl` |
| `data/metrics` | 4 | 1.33 | `RESEARCH_OR_AUXILIARY` | `cfbd_opponent_adjusted_line_yards_2026_11_10.json`, `intel_loop_q52_q54_and_nov7_9_research_signals_2026_11_09.json`, `week9_book_equations_compiled_stats_2026.json`, `week9_competitor_floor_and_front_office_micro_metrics_2026.json` |
| `data/mimic_iv_demo` | 5 | 5.39 | `RESEARCH_OR_AUXILIARY` | `hosp_admissions.csv.gz`, `hosp_diagnoses_icd.csv.gz`, `icu_chartevents.csv.gz`, `icu_d_items.csv.gz` |
| `data/mind` | 18 | 14.29 | `RESEARCH_OR_AUXILIARY` | `book_domain_crosswalk_2026.json`, `complete_458_book_registry.json`, `equation_inventory_v2.json`, `equations.jsonl` |
| `data/mind_staging` | 52 | 11.62 | `RESEARCH_OR_AUXILIARY` | `2026_11_24_phase103_108_v48_closedloop_fwl.jsonl`, `2026_11_24_phase109_111_v49_motif14438_memo_gbla.jsonl`, `2026_11_24_phase113_115_v51_85papers_section9_11_18pillar.jsonl`, `2026_11_24_phase116_118_v52_sweep60day_553repos_19pillar.jsonl` |
| `data/multisport` | 2 | 0.82 | `RESEARCH_OR_AUXILIARY` | `nhl_moneypuck_2024_2026_games.json`, `universal_sports_baseline_stats_vault_2026.json` |
| `data/nflverse` | 207 | 253.74 | `ACTIVE_PIPELINE` | `.gitignore`, `advstats_season_def.parquet`, `advstats_season_pass.parquet`, `advstats_season_rec.parquet` |
| `data/nova` | 4 | 0.06 | `RESEARCH_OR_AUXILIARY` | `ai-capability-inventory-2026-07-21.json`, `ai-capability-inventory-additions-2026-07-21.json`, `capability-governance-2026-07-22.json`, `official-source-registry.json` |
| `data/ops` | 7 | 0.13 | `RESEARCH_OR_AUXILIARY` | `daily_multisport_audio_and_telegram_receipt_2026.json`, `decision_ontology_ledger.jsonl`, `enterprise_credit_and_autonomy_status_2026.json`, `funding_inventory_2026_11_06.json` |
| `data/outbox` | 1 | 0.02 | `RESEARCH_OR_AUXILIARY` | `morning_report_0730_cst_2026_11_08.eml` |
| `data/packages` | 2 | 0.12 | `RESEARCH_OR_AUXILIARY` | `2026-10-28-commercial-packages.json`, `live-slate-writeups.json` |
| `data/pfr` | 1 | 1.3 | `RESEARCH_OR_AUXILIARY` | `gse_2026_nfl_postgame_master_leak_cleaned_2026_11_24.json` |
| `data/projections` | 4 | 0.5 | `RESEARCH_OR_AUXILIARY` | `mnf_buf_min_conserved_stat_projections_2026_11_09.json`, `week10_unified_conserved_stat_projections_2026_11_10.json`, `week9_book_vs_gse_discrepancies_2026.json`, `week9_canonical_looped_funnel_projections_2026.json` |
| `data/props` | 1 | 0.92 | `RESEARCH_OR_AUXILIARY` | `week9_spatial_micro_metrics_prop_evaluations_2026.json` |
| `data/public_benchmarks` | 2 | 0.05 | `RESEARCH_OR_AUXILIARY` | `README.md`, `calibbench_adversarial_sample.json` |
| `data/published` | 1 | 0.0 | `ACTIVE_PIPELINE` | `active_sniper_card.json` |
| `data/reasoning` | 48 | 7.04 | `ACTIVE_PIPELINE` | `calibration-holdout-2025.json`, `dark-candidates.jsonl`, `feature-catalog.jsonl`, `grain-inventory.jsonl` |
| `data/research` | 25 | 29.7 | `RESEARCH_OR_AUXILIARY` | `arxiv_causal_2026_11_04.jsonl`, `arxiv_gap_2026_11_04.jsonl`, `arxiv_gap_retry_2026_11_04.jsonl`, `arxiv_nfl_2026_11_04.jsonl` |
| `data/science` | 4 | 0.05 | `RESEARCH_OR_AUXILIARY` | `alphafold_interpro_gsi_structural_disorder_atlas_2026.json`, `gtex_v10_human_tissue_transcriptomics_2026.json`, `hpa_human_protein_subcellular_atlas_2026.json`, `reactome_uniprot_gsi_pathway_and_mass_atlas_2026.json` |
| `data/simulations` | 50 | 2.64 | `RESEARCH_OR_AUXILIARY` | `2026_09_ARI_SEA.sim.json`, `2026_09_BUF_MIN.sim.json`, `2026_09_CIN_ATL.sim.json`, `2026_09_CLE_NO.sim.json` |
| `data/snapshots` | 208 | 8.43 | `RESEARCH_OR_AUXILIARY` | `GSE_HANDOFF_PACK_2026-10-10.md`, `dk_submap.json`, `espn_prop_bets_bills_rams_2026-10-12.json`, `30-NIGHTS-DELIVERED-2026-10-14.md` |
| `data/source-atlas` | 31 | 1.9 | `RESEARCH_OR_AUXILIARY` | `discovered_academic_sources.csv`, `discovered_blogs_newsletters.csv`, `discovered_experts.csv`, `discovered_github_repos.csv` |
| `data/sports_research_papers` | 1 | 0.26 | `RESEARCH_OR_AUXILIARY` | `manifest_877_pdfs.json` |
| `data/statking` | 55 | 2.55 | `RESEARCH_OR_AUXILIARY` | `active_metric_manifest.json`, `backtest_summary.json`, `competitive_landscape.yaml`, `coverage_report.json` |
| `data/step-n-market` | 11 | 1.52 | `RESEARCH_OR_AUXILIARY` | `hf_4th_downs_market_lines_step_n.parquet`, `hf_flybrain_nfl_polymarket_step_n.parquet`, `hf_footalytics_settled_predictions_step_n.parquet`, `hf_karmane_rest_market_step_n.parquet` |
| `data/tracking` | 2 | 0.04 | `RESEARCH_OR_AUXILIARY` | `neilball_172_games_index_2026_11_23.csv`, `neilball_172_verification_summary_2026_11_23.json` |
| `data/writeups` | 1 | 0.11 | `RESEARCH_OR_AUXILIARY` | `latest_slate_writeups.json` |

---

## 8. Python & TypeScript Module Coverage & Honest Gap Matrix

### 8.1 Python Package Summary (`intelligence/*`)

| Package | Total | ACTIVE_V61 | ACTIVE_STAGE0_5 | BRIDGED_STAGE2 | ACTIVE_REASONING_LAYER | STAGE5_MARKET_AUDIT_ONLY | LEGACY_PRE_W12 | RECEIPT_OR_OFFLINE_ONLY | ORPHAN_QUEUE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `intelligence.kernels` | 54 | 9 | 14 | 0 | 0 | 0 | 0 | 30 | 1 |
| `intelligence.coaching` | 81 | 5 | 10 | 18 | 0 | 1 | 10 | 16 | 21 |
| `intelligence.models` | 90 | 1 | 4 | 0 | 0 | 0 | 1 | 57 | 27 |
| `intelligence.reasoning` | 59 | 2 | 10 | 0 | 26 | 0 | 0 | 14 | 7 |

### 8.2 TypeScript Engine Summary (`packages/*`)

| Directory | Total Non-Test Files | ACTIVE_TS_RUNNER | REGISTERED_BRIDGE_ONLY | STANDALONE_OR_INTERNAL |
|---|---:|---:|---:|---:|
| `nfl` | 88 | 27 | 58 | 3 |
| `expected-metrics` | 68 | 2 | 66 | 0 |
| `engine` | 32 | 2 | 0 | 30 |
| `mcp-equations-server` | 12 | 3 | 0 | 9 |

### 8.3 Remaining Unwired Local Python Queue (`ORPHAN_QUEUE` Explicit Audit List)

- **`intelligence.kernels` (1):** `three.py`
- **`intelligence.coaching` (21):** `adjustments.py`, `base_data.py`, `behavior.py`, `build_pressure_answer.py`, `build_tables.py`, `coach_audit.py`, `coach_tenures.py`, `downloads_architecture_and_whitening_kernels.py`, `downloads_social_radio_and_dfs_signals.py`, `emit_last_game.py`, `fingerprint.py`, `identity_join.py`, `intent_beliefs.py`, `pre_kickoff_refit_tau.py`, `from_seed.py`, `refit_tau.py`, `sequencing.py`, `spatial_ghosts_and_step_turn_evaluator.py`, `tenures.py`, `walkforward_tau.py`, `x_sweep_production_signals.py`
- **`intelligence.models` (27):** `bk291_306_v45_omega_v4_universe_reconciliation.py`, `cross_repo_master_validation_v10.py`, `game_confluence_v5_zero_book_sniper.py`, `game_confluence_v6_80pct_sniper.py`, `phase101_v46_universal_coupled_master_retraining.py`, `phase128_v56_w11_oos_and_week12_16game_5surface_board.py`, `phase130_v56_master_promotion_and_feed_emitter.py`, `phase134_v57_hand_in_hand_jacobian_and_22pillar_retraining.py`, `phase135_v57_master_promotion_and_feed_emitter.py`, `phase139_v58_18x8_jacobian_and_23pillar_retraining.py`, `phase140_v58_master_promotion_and_feed_emitter.py`, `phase144_v59_stage0_w12_lancedb_22x8_jacobian_and_24pillar.py`, `phase145_v59_master_promotion_and_feed_emitter.py`, `phase42_osf10_and_drive_books_validation_v13.py`, `phase43_interception_smartfootball_taleb_validation_v14.py`, `phase44_drive_150k_vault_validation_v15.py`, `phase45_all_leverage_v16_unified_nfl_trainer.py`, `phase47_gse_omega_v3_foundry_causal_proof_v18.py`, `phase48_live_2026_week12_cards_v19.py`, `phase52_314k_complete_coverage_and_v20_master_blueprint.py`, `phase66_motif_6item_synthesis_falsifier_lab.py`, `phase74_75_v35_credal_blackwell_master_retraining.py`, `phase85_v40_google_research_tbr_fedjax_dopamine_retraining.py`, `phase89_v42_pfr_ftn_qrf_cqr_nflseedr_master_retraining.py`, `phase96_v44_coupled_equilibrium_master_retraining.py`, `player_linear_model.py`, `ultra_sniper_80pct_engine.py`
- **`intelligence.reasoning` (7):** `analyst.py`, `critique.py`, `engine_plan_recovered_equations.py`, `market_priors.py`, `mind_eq_recovered_functions.py`, `precedents.py`, `schemes.py`

---

## 9. Frontier Repository Audit & Quarantine Ledger (All Inspected + Quarantined Repos)

- **Source Audit:** `data/audits/frontier_repos_deep_inspection_2026_11_25.json` (`185` requested | `72` legitimate code-inspected | `113` offensive hard-quarantined at `0` bytes).

| Repository | Lang | Stars | SPDX & Disposition | Code Files (Inspected/Tree) | Novelty | Top Extracted Math/Code Symbols |
|---|---|---:|---|---:|---:|---|
| `Heman10x-NGU/openJev-verdict-2.0` | `Python` | 304 | `NOASSERTION` (`CLEAN_ROOM_MATH_ONLY`) | 18/67 | 0.684 | `DAGCycleError`, `DAGMissingDependencyError`, `DAGNode`, `resolve_query`, `DecisionDAG`, `add_node` |
| `jdev-02/gooseline-model-hq` | `Python` | 0 | `NONE` (`CLEAN_ROOM_MATH_ONLY`) | 17/74 | 0.706 | `build_park_factors`, `park_lookup`, `regression_report`, `assert_no_leakage`, `classification_report_test_only`, `brier_score` |
| `FinixLLC/stock-analysis-viewer` | `PureBasic` | 0 | `NONE` (`CLEAN_ROOM_MATH_ONLY`) | 1/1 | 0.569 | `http_get`, `cik_for_ticker`, `get_form4_accessions`, `parse_form4_xml`, `fetch_form4_xml`, `compute_signal` |
| `AmirhosseinHonardoust/Cognitivelens-AI-Human-Comparison` | `Python` | 21 | `MIT` (`PERMISSIVE_ADAPTABLE`) | 1/1 | 0.599 | `load_csv`, `make_model` |
| `CamDavidsonPilon/Probabilistic-Programming-and-Bayesian-Methods-for-Hackers` | `Jupyter Notebook` | 28213 | `MIT` (`PERMISSIVE_ADAPTABLE`) | 13/51 | 0.708 | `tied_rank`, `auc`, `calc_delta_r`, `calc_theta`, `convert_to_360`, `get_ref` |
| `rlabbe/Kalman-and-Bayesian-Filters-in-Python` | `Jupyter Notebook` | 19510 | `NOASSERTION` (`CLEAN_ROOM_MATH_ONLY`) | 11/111 | 0.678 | `update_belief`, `scaled_update`, `lh_hallway`, `perfect_predict`, `simulate`, `predict_move` |
| `pymc-devs/pymc` | `Python` | 9853 | `NOASSERTION` (`CLEAN_ROOM_MATH_ONLY`) | 17/270 | 0.631 | `get_data`, `GenTensorVariable`, `set_gen`, `set_default`, `clone`, `MinibatchIndexRV` |
| `pyro-ppl/pyro` | `Python` | 9081 | `Apache-2.0` (`PERMISSIVE_ADAPTABLE`) | 18/685 | 0.711 | `Predictive`, `call`, `forward`, `get_samples`, `get_vectorized_trace`, `WeighedPredictiveResults` |
| `bayesian-optimization/BayesianOptimization` | `Python` | 8739 | `MIT` (`PERMISSIVE_ADAPTABLE`) | 17/33 | 0.720 | `ensure_rng`, `ScreenLogger`, `verbose`, `is_constrained`, `log_optimization_start`, `log_optimization_step` |
| `meta-pytorch/botorch` | `Jupyter Notebook` | 3658 | `MIT` (`PERMISSIVE_ADAPTABLE`) | 18/541 | 0.725 | `AffineFidelityCostModel`, `forward`, `FixedCostModel`, `Model`, `posterior`, `batch_shape` |
| `MingchaoZhu/DeepLearning` | `Python` | 7820 | `MIT` (`PERMISSIVE_ADAPTABLE`) | 10/10 | 0.734 | `NaiveBayes`, `fit`, `predict`, `score`, `Sigmoid`, `LogisticRegression` |
| `Noisyxl/brier` | `HTML` | 110 | `MIT` (`PERMISSIVE_ADAPTABLE`) | 18/32 | 0.856 | `ResolverKind`, `ResolutionSpec`, `Question`, `Forecast`, `Settlement`, `Graded` |
| `UM-KevinHe/BRIER` | `R` | 0 | `NONE` (`CLEAN_ROOM_MATH_ONLY`) | 18/78 | 0.667 | `BRIERi`, `warning`, `single_eta_fit`, `BRIERi.eta`, `calcExtY`, `stacking_gaussian` |
| `Ruhallah93/superior-scoring-rules` | `Python` | 13 | `BSD-3-Clause` (`PERMISSIVE_ADAPTABLE`) | 18/24 | 0.829 | `pbs`, `pll`, `Transformer`, `transfer`, `data_shape`, `get_segments_a_decision_window` |
| `slavabars/decision-cascade` | `Python` | 24 | `Apache-2.0` (`PERMISSIVE_ADAPTABLE`) | 18/232 | 0.899 | `decision_distribution`, `decision_features`, `features_matrix`, `fit_logistic`, `gate_verdict`, `ErrorRiskModel` |
| `skyee1/SurvMetrics` | `R` | 13 | `NONE` (`CLEAN_ROOM_MATH_ONLY`) | 18/20 | 0.702 | `Brier`, `predictSurvProb2survreg`, `surv_fun`, `Gt`, `IBS`, `MAE` |
| `AmirhosseinHonardoust/Underwriting-Decision-Safety-Lab` | `Python` | 12 | `MIT` (`PERMISSIVE_ADAPTABLE`) | 15/26 | 0.764 | `DataSpec`, `infer_spec`, `load_csv`, `basic_quality_report`, `plot_confusion_matrix`, `plot_reliability_diagram` |
| `MoustafaMZaalouk/probability-calibration-lab` | `Python` | 0 | `MIT` (`PERMISSIVE_ADAPTABLE`) | 1/2 | 0.571 | `save`, `ece`, `run` |
| `Mavarun/model-eval-calibration` | `Python` | 0 | `NONE` (`CLEAN_ROOM_MATH_ONLY`) | 18/85 | 0.728 | `load_binary_classification`, `load_hard_binary_classification`, `bayes_threshold`, `decisions`, `expected_cost`, `tune_threshold` |
| `mverab/WorldCupBench` | `Python` | 15 | `NONE` (`CLEAN_ROOM_MATH_ONLY`) | 17/38 | 0.654 | `stage_from_match_id`, `normalize_stage`, `load_prompt`, `load_rationale_prompt`, `load_schema`, `load_tournament_data` |
| `edisonymy/forecast-scaffold` | `Python` | 1 | `NOASSERTION` (`CLEAN_ROOM_MATH_ONLY`) | 18/116 | 0.738 | `AlreadyResolved`, `load_config`, `ForecastRecord`, `resolve`, `annul`, `scorable` |
| `witt3rd/vbm-forecast` | `Lean` | 0 | `Apache-2.0` (`PERMISSIVE_ADAPTABLE`) | 1/1 | 0.747 | `cited`, `parse`, `check`, `main` |
| `seo-sangmin/rag-support-forecast` | `Python` | 1 | `NONE` (`CLEAN_ROOM_MATH_ONLY`) | 15/25 | 0.750 | `ResolvedQuestion`, `load_resolved_questions`, `audit_evidence_leakage`, `cache_namespace`, `JsonCache`, `get` |
| `pradnyaw25/ai-portfolio-manager` | `HTML` | 1 | `NONE` (`CLEAN_ROOM_MATH_ONLY`) | 18/180 | 0.729 | `load_portfolio`, `create_clients`, `mark_to_market_and_score_predictions`, `build_research_context`, `extract_prices`, `retrieve_memory_context` |
| `Intermountainh8ter/guardaudit` | `Rust` | 0 | `MIT` (`PERMISSIVE_ADAPTABLE`) | 6/6 | 0.827 | `brier`, `ece`, `precision_at`, `recall_at`, `bootstrap_ci`, `FixtureAudit` |
| `alexar76/signal-hunt` | `Python` | 0 | `MIT` (`PERMISSIVE_ADAPTABLE`) | 18/25 | 0.782 | `ApiError`, `clearSession`, `ensureSession`, `api`, `Locale`, `locales` |
| `smartmita/token-radar-01` | `TypeScript` | 0 | `NOASSERTION` (`CLEAN_ROOM_MATH_ONLY`) | 5/5 | 0.721 | `SnapshotProtocol`, `Snapshot`, `BoardRow`, `HoldoutMetrics`, `RadarPayload`, `parseSnapshot` |
| `quantran2k/token-radar` | `TypeScript` | 0 | `NOASSERTION` (`CLEAN_ROOM_MATH_ONLY`) | 4/4 | 0.679 | `SnapshotProtocol`, `Snapshot`, `ModelConstants`, `ValidationMetrics`, `UniverseParity`, `FarmStep` |
| `Torvaney/mezzala` | `Python` | 40 | `Apache-2.0` (`PERMISSIVE_ADAPTABLE`) | 15/15 | 0.805 | `ModelBlockABC`, `param_keys`, `constraints`, `home_terms`, `away_terms`, `BaseRate` |
| `scibrokes/dixon-coles1996` | `HTML` | 8 | `NONE` (`CLEAN_ROOM_MATH_ONLY`) | 6/6 | 0.318 | `scrapeEPL` |
| `huffyhenry/dixon-coles-worldcup` | `Python` | 7 | `NONE` (`CLEAN_ROOM_MATH_ONLY`) | 2/2 | 0.537 | `predict`, `wrangle`, `fit`, `tau`, `graph` |
| `Hicruben/world-cup-2026-prediction-model` | `JavaScript` | 94 | `MIT` (`PERMISSIVE_ADAPTABLE`) | 0/0 | 0.476 | - |
| `wlrwx/football-engine` | `HTML` | 26 | `NONE` (`CLEAN_ROOM_MATH_ONLY`) | 18/337 | 0.656 | `run_daily_pipeline`, `run_settlement`, `main`, `Finding`, `DoctorReport`, `add` |
| `isaacruedabiota/FOOTBALL-PREDICTOR` | `Python` | 1 | `MIT` (`PERMISSIVE_ADAPTABLE`) | 18/22 | 0.837 | `onehot_1x2`, `result_1x2`, `brier_multiclass`, `logloss`, `rps`, `brier_binary` |
| `rewired89/Predicta` | `Python` | 0 | `NOASSERTION` (`CLEAN_ROOM_MATH_ONLY`) | 18/163 | 0.709 | `predict_match`, `record_outcome`, `EloModel`, `get_rating`, `set_rating`, `win_probability` |
| `mwanzajerry14-bit/soccer-value-bets` | `HTML` | 0 | `NONE` (`CLEAN_ROOM_MATH_ONLY`) | 17/30 | 0.682 | `db_path`, `conn`, `log_run`, `log_quote`, `log_prediction`, `add_pick` |
| `alibeg-begow/football-bot` | `Python` | 4 | `MIT` (`PERMISSIVE_ADAPTABLE`) | 18/31 | 0.801 | `load_json`, `format_form`, `build_team_block`, `build_match_data`, `call_nvidia_nim`, `process_matches` |
| `holarissun/RewardModelingBeyondBradleyTerry` | `Python` | 74 | `MIT` (`PERMISSIVE_ADAPTABLE`) | 8/8 | 0.824 | `MLP`, `forward`, `forward_mlp`, `forward_siamese`, `train_model`, `save_model` |
| `general-preference/general-preference-model` | `Python` | 46 | `Apache-2.0` (`PERMISSIVE_ADAPTABLE`) | 13/55 | 0.845 | `SFTVanillaLoss`, `forward`, `SFTMeanLoss`, `SFTSumLoss`, `DPORefFreeLoss`, `GPTLMLoss` |
| `kpelechrinis/BT-model` | `Python` | 10 | `NONE` (`CLEAN_ROOM_MATH_ONLY`) | 1/1 | 0.431 | - |
| `jwainer/bbtcomp` | `TeX` | 6 | `NONE` (`CLEAN_ROOM_MATH_ONLY`) | 18/41 | 0.707 | `load_ll`, `BBTModel`, `mcmcbbt`, `get_pwin`, `toprob`, `aux_get_win1_rep` |
| `EllaKaye/BradleyTerryScalable` | `R` | 24 | `NONE` (`CLEAN_ROOM_MATH_ONLY`) | 18/21 | 0.756 | `btfit`, `graph_to_matrix`, `pairs_to_matrix`, `btdata`, `summary.btdata`, `as_df_btprob` |
| `hturner/BradleyTerry2` | `R` | 27 | `NONE` (`CLEAN_ROOM_MATH_ONLY`) | 18/52 | 0.775 | `predict.BTm`, `splitX`, `predict.BTglmmPQL`, `BTm`, `Diff`, `recode` |
| `wdm0006/elote` | `Python` | 35 | `MIT` (`PERMISSIVE_ADAPTABLE`) | 16/128 | 0.922 | `basic_bouts`, `snapshot`, `order_independence`, `matches_elo`, `arena_tournament`, `main` |
| `maziyarpanahi/localarena` | `Python` | 10 | `Apache-2.0` (`PERMISSIVE_ADAPTABLE`) | 18/43 | 0.913 | `SCHEMA_VERSION`, `Result`, `ResultValue`, `JsonPrimitive`, `JsonValue`, `Metadata` |
| `An0nym6/Bradley-TerryRankingTemplate` | `JavaScript` | 4 | `NONE` (`CLEAN_ROOM_MATH_ONLY`) | 8/8 | 0.762 | `Alert.prototype.close`, `Button.prototype.setState`, `Button.prototype.toggle`, `Carousel.prototype.keydown`, `Carousel.prototype.cycle`, `Carousel.prototype.getItemIndex` |
| `fallnlove/btl_recsys` | `Jupyter Notebook` | 7 | `MIT` (`PERMISSIVE_ADAPTABLE`) | 18/53 | 0.829 | `BaseModel`, `fit`, `predict`, `save_checkpoint`, `load_checkpoint`, `suggest_additional_params` |
| `seanhagen/bradleyterry` | `Go` | 12 | `BSD-3-Clause` (`PERMISSIVE_ADAPTABLE`) | 2/2 | 0.812 | `Model`, `getElements`, `TestGetElements`, `TestModel`, `BenchmarkModelSmallDataset`, `BenchmarkModelLargeDataset` |
| `bjlkeng/Bradley-Terry-Model` | `Python` | 21 | `NONE` (`CLEAN_ROOM_MATH_ONLY`) | 1/1 | 0.571 | `connect_sheet`, `extract_game_data`, `add_dummy_games`, `compute_rank_scores`, `upload_to_gsheets` |
| `KirHash/Bayesian-Network-based-Intrusion-Detection-System` | `Python` | 2 | `NONE` (`CLEAN_ROOM_MATH_ONLY`) | 18/102 | 0.608 | `risk_levels`, `fit_forest`, `attack_probability`, `confirm`, `best_confirmation_threshold`, `model_path` |
| `obra/Youtube2Webpage` | `JavaScript` | 1479 | `MIT` (`PERMISSIVE_ADAPTABLE`) | 9/9 | 0.562 | `downloadVideo`, `extractSubtitles`, `setupDownloader` |
| `dsx-ai-factory/nvke` | `Go` | 1256 | `Apache-2.0` (`PERMISSIVE_ADAPTABLE`) | 18/1876 | 0.735 | `die`, `lookup`, `truthy`, `resolve_ifs`, `render`, `unquote` |
| `K-Dense-AI/scientific-agent-skills` | `Python` | 58483 | `MIT` (`PERMISSIVE_ADAPTABLE`) | 18/773 | 0.712 | `UserInputError`, `bounded_int`, `validate_slug`, `validate_sha256`, `strict_json_loads`, `strict_json_dumps` |
| `bilawalsidhu/gods-eye-view` | `JavaScript` | 66858 | `NOASSERTION` (`CLEAN_ROOM_MATH_ONLY`) | 18/1589 | 0.597 | `FleetRgba`, `FleetModelSet`, `FleetCatalogModel`, `FleetTypes`, `FleetModelChoice`, `FleetModelSpec` |
| `gemini-cli-extensions/stitch` | `Unknown` | 488 | `Apache-2.0` (`PERMISSIVE_ADAPTABLE`) | 0/0 | 0.450 | - |
| `storytold/craft-anything` | `Rust` | 43585 | `Apache-2.0` (`PERMISSIVE_ADAPTABLE`) | 18/1111 | 0.723 | `run`, `targets`, `batches`, `every_target_root_is_listed_once_with_its_edition`, `batches_stay_under_the_limit_and_keep_editions_apart`, `png_size` |
| `qwertygc/SonalPi` | `JavaScript` | 1 | `GPL-3.0` (`COPYLEFT_ISOLATED_LEARN_ONLY`) | 18/36 | 0.550 | `CredentialsManager`, `RecentFilesManager`, `GitLabAPI`, `ServeurAPI`, `GitLabOAuth`, `reader.onload` |
| `qwertygc/qualcoder-org` | `Python` | 1 | `NONE` (`CLEAN_ROOM_MATH_ONLY`) | 4/4 | 0.642 | `Issue`, `os_relpath`, `split_front_matter`, `parse_front_matter`, `strip_code_blocks`, `strip_code_blocks_simple` |
| `vitest-dev/vitest` | `TypeScript` | 17459 | `MIT` (`PERMISSIVE_ADAPTABLE`) | 18/2456 | 0.750 | `getAuthToken`, `execHelloWorld`, `execImportAll`, `execDefault`, `mockedA`, `mockedB` |
| `tmrts/go-patterns` | `Go` | 28350 | `Apache-2.0` (`PERMISSIVE_ADAPTABLE`) | 4/4 | 0.711 | `main`, `Execute`, `NewTerminal`, `authorizeUser`, `sumFiles`, `MD5All` |
| `Exorust/TorchLeet` | `Jupyter Notebook` | 2654 | `MIT` (`PERMISSIVE_ADAPTABLE`) | 18/245 | 0.712 | `createServer`, `PROGRESS_UPDATE_EVENT`, `ProgressEntry`, `ProgressStore`, `MeterDifficulty`, `DifficultyStats` |
| `ConorWilliams/libfork` | `C++` | 903 | `MPL-2.0` (`CLEAN_ROOM_MATH_ONLY`) | 18/141 | 0.614 | `ref_test`, `anything`, `coro`, `promise_type`, `class`, `none` |
| `ashleve/lightning-hydra-template` | `Python` | 5396 | `NONE` (`CLEAN_ROOM_MATH_ONLY`) | 12/29 | 0.588 | `evaluate`, `main`, `train`, `extras`, `task_wrapper`, `wrap` |
| `labuladong/fucking-algorithm` | `Markdown` | 136100 | `NONE` (`CLEAN_ROOM_MATH_ONLY`) | 0/0 | 0.350 | - |
| `NooblePrime/bot-sleuth-bot_public` | `Python` | 17 | `MIT` (`PERMISSIVE_ADAPTABLE`) | 6/6 | 0.742 | `handleItem`, `mentionStream`, `submissionStream`, `bullshitStream`, `cacheCleanerLoop`, `databaseUpdater` |
| `C0nw0nk/Nginx-Lua-Anti-DDoS` | `Lua` | 1677 | `MIT` (`PERMISSIVE_ADAPTABLE`) | 0/0 | 0.431 | - |
| `ZupIT/horusec` | `Go` | 1343 | `Apache-2.0` (`PERMISSIVE_ADAPTABLE`) | 18/269 | 0.744 | `NewRuleManager`, `GetAllRules`, `GetAllExtensions`, `Rules`, `NewNoLogSensitiveInformation`, `NewHTTPRequestsConnectionsAndSessions` |
| `ThreatDefence/agentic-attack-detections` | `Python` | 710 | `MIT` (`PERMISSIVE_ADAPTABLE`) | 18/27 | 0.721 | `load`, `version`, `major`, `techniques`, `tactics`, `tactic_by_shortname` |
| `ory/hydra` | `Go` | 17677 | `Apache-2.0` (`PERMISSIVE_ADAPTABLE`) | 18/3668 | 0.737 | `ToMap`, `Update`, `Hash`, `Logf`, `Errorf`, `New` |
| `projectdiscovery/katana` | `Go` | 17899 | `MIT` (`PERMISSIVE_ADAPTABLE`) | 18/214 | 0.750 | `NewShared`, `Enqueue`, `ValidateScope`, `Output`, `isLogoutURL`, `DomainCounter` |
| `projectdiscovery/awesome-search-queries` | `Go` | 419 | `MIT` (`PERMISSIVE_ADAPTABLE`) | 5/5 | 0.738 | `read_yaml_files`, `normalize_query`, `map_query`, `map_publicwww_query`, `load_ignore_list`, `should_ignore_query` |
| `szl-holdings/szl-calibration` | `Python` | 0 | `Apache-2.0` (`PERMISSIVE_ADAPTABLE`) | 17/32 | 0.839 | `JevError`, `parse_json`, `canonical_bytes`, `validate_request`, `validate_response`, `request_summary` |

### Hard-Quarantined Offensive/Exploit Repos (`113` repos, `0` bytes fetched):

`morluto/rea`, `Pr0x13/iDict`, `dongyubin/Free-AppleId-Serve`, `IdevicePlaysGames-mir7/Cracktivat0r`, `luijait/INC-Icloud-Notes-Cracker`, `b3tt3rlynx/iCloudCracker`, `infinition/Bjorn`, `secretsquirrel/SigThief`, `Fadi002/unshackle`, `bitsadmin/fakelogonscreen`, `mategol/PySilon`, `deepzec/Bad-Pdf`, `LimerBoy/Adamantium-Thief`, `jcraig949jfi/Prometheus`, `ursulagarcia861/steal-an-egg-script`, `Kazukir16586/pet-simulator-99-script-keyless-auto-huges`, `luishuallpa1202-lab/LummaC2-Reverse-Engineering-Lab`, `Jeba-Coder-123/steal-an-egg-vault`, `Robertow001/steal-an-egg-script-keyless-2026`, `suraj1803/HyperDm`, `badchars/darknet-mcp-server`, `RamiBotAI/ramibot`, `philogicae/torrent-search-mcp`, `taielab/awesome-hacking-lists`, `borski/travel-hacking-toolkit`, `mrhlaingbwardev/agentic-hacking-skills`, `mushfiqur47/WormGPTmobile`, `opsdisk/pagodo`, `elementalsouls/Claude-OSINT`, `cipher387/Dorks-collections-list`, `devapromix/troll-hunter`, `fmfalgun/dork-runner`, `ajendras/dorking-scout`, `aathreynair22-bit/wifi-password-tester`, `Udinocraft/CrackLab`, `bee-san/Ciphey`, `byt3bl33d3r/CrackMapExec`, `k8gege/K8tools`, `GhostTroops/scan4all`, `YuHuanTin/IDM_Cracker`, `trustedsec/hate_crack`, `hashtopolis/server`, `shuhongfan/NavicatCracker`, `hashcat/hashcat-utils`, `zixun/GodEye`, `Y0oshi/Project-Eyes-On`, `trmxvibs/Tool-X`, `sherlock-project/sherlock`, `projectdiscovery/nuclei`, `HackTricks-wiki/hacktricks`, `jivoi/awesome-osint`, `Datalux/Osintgram`, `lockfale/OSINT-Framework`, `sinwindie/OSINT`, `laramies/theHarvester`, `s0md3v/Photon`, `DedSecInside/TorBot`, `shakilofficial0/Heroku-CyberTOR`, `OWASP/www-project-torbot`, `6abd/horus`, `aarsaputra/MasqOverflow-Suite`, `BaaRai/ARTEX`, `jiwoochris/artex-global`, `cskwork/scopeweaver`, `failsafe-security/artex`, `divinelabio/Argus`, `MatrixTM/MHDDoS`, `scito/extract_otp_secrets`, `ustayready/CredSniper`, `iNarrow12/Angler`, `cybertexpert03-rgb/aether`, `LoveHacker14377/LOVE-PHISH`, `Joshua-Wise/2F2Chrome`, `jojin1709/Phish-Kit`, `bisesdulal16/HackDome-Live-CTF`, `Realwaan/OTOG`, `martin0wong/pw-manager-2FA`, `WallisonWS/passvault-audit`, `CohenPlayz/Auth-Cracker`, `byt3n33dl3/.crackedauth`, `MagicMikeHoncho/OTP-CRACKED-2FA-BYPASS`, `KatrielMoses/MailAccess`, `BitterSecurity/Decepticon`, `dedsec1121fk/DedSec`, `hydralauncher/hydra`, `hydra-db/hydradb`, `vanhauser-thc/thc-hydra`, `openwall/john`, `sc0tfree/mentalist`, `openwall/johnny`, `digininja/RSMangler`, `khast3x/h8mail`, `Don-No7/Hack-SQL`, `owasp-amass/amass`, `OffcierCia/non-typical-OSINT-guide`, `smicallef/spiderfoot`, `projectdiscovery/naabu`, `projectdiscovery/uncover`, `projectdiscovery/proxify`, `projectdiscovery/dnsx`, `projectdiscovery/vulnx`, `projectdiscovery/shuffledns`, `projectdiscovery/nuclei-burp-plugin`, `projectdiscovery/asnmap`, `projectdiscovery/cloudlist`, `projectdiscovery/chaos-client`, `projectdiscovery/nuclei-ai-extension`, `kgretzky/evilginx2`, `Hackplayers/evil-winrm`, `evil-huawei/evil-huawei`, `7h30th3r0n3/Evil-M5Project`, `Krish848/Zphiser`, `Hawkar-usls/Janus-Demiurge`

---

## 10. Open Storefront Contradiction Flag (Unmutated Live File Notice)

- `data/published/active_sniper_card.json` currently marks `2026_12_GB_LA` `SPREAD` (`ACTIVE` / `isPublished: true` / `gatePassed: true`) without an embedded `execution_receipt`, whereas `apps/web/lib/slate/week12-sovereign-sealed-slate.json` marks `2026_12_GB_LAR_SPREAD` (`LAR -2.5`) as a **`DOCUMENTED PASS`** (`model_p: 0.4875`, `edge: -0.0125`). Flagged explicitly for owner decision.

---

## 11. Sovereign V65 Chronological Walk-Forward OOS Calibration & Causal Audit

- **Canonical Manifest Cross-Link:** `data/engine/pregame_presim_master_dag_manifest_2026_11_26.json` (present=`True`)
- **OOS Audit Artifact:** `data/calibration/sovereign_v65_walkforward_oos_calibration_2026.json` (`n_oos_games=115`, `eval_weeks=[4, 5, 6, 7, 8, 9, 10, 11]`, `winner=unconstrained_l2_logit`)

| Model / Baseline | N | Brier | BSS vs HFA | Log-Loss | Accuracy | Adaptive ECE |
|---|---:|---:|---:|---:|---:|---:|
| `coin_flip_0.50` | 115 | 0.247826 | +0.0264 | 0.693147 | 0.4783 | 0.156522 |
| `causal_hfa_base_rate` | 115 | 0.254549 | +0.0000 | 0.706633 | 0.4174 | 0.211058 |
| `unconstrained_l2_logit` | 115 | 0.225004 | +0.1161 | 0.645922 | 0.6174 | 0.105944 |
| `sign_consistent_nonneg_l2_logit` | 115 | 0.225415 | +0.1145 | 0.646711 | 0.6261 | 0.130867 |
| `rating_kernels_only_l2_logit` | 115 | 0.228594 | +0.1020 | 0.654183 | 0.6261 | 0.102734 |
| `bk570_shrunk_nonneg_cal_logit` | 115 | 0.231330 | +0.0912 | 0.659045 | 0.5739 | 0.082477 |

---

## 12. Sovereign V66 Deep Research PRISMA Synthesis & Chronological Walk-Forward Proof

- **OOS Audit Artifact:** `data/calibration/sovereign_v66_walkforward_oos_calibration_2026.json` (`n_oos_games=115`, `winner=v66_fwl_cross_venn_abers`)

| Model / Calibrator | N | Brier | BSS vs HFA | Log-Loss | Accuracy | Adaptive ECE | SmoothECE |
|---|---:|---:|---:|---:|---:|---:|---:|
| `causal_hfa_base_rate` | 115 | 0.254549 | +0.0000 | 0.706633 | 0.4174 | 0.211058 | 0.031360 |
| `v65_unconstrained_l2_logit` | 115 | 0.225004 | +0.1161 | 0.645923 | 0.6174 | 0.105944 | 0.035169 |
| `v65_sign_consistent_nonneg_l2_logit` | 115 | 0.225415 | +0.1145 | 0.646712 | 0.6261 | 0.130865 | 0.043775 |
| `v65_rating_kernels_only_l2_logit` | 115 | 0.228594 | +0.1020 | 0.654183 | 0.6261 | 0.102734 | 0.031997 |
| `v66_fwl_block_ridge_bll` | 115 | 0.222004 | +0.1279 | 0.639125 | 0.6435 | 0.091344 | 0.042991 |
| `v66_fwl_monotone_beta` | 115 | 0.223517 | +0.1219 | 0.642045 | 0.6261 | 0.095076 | 0.045969 |
| `v66_fwl_cross_venn_abers` | 115 | 0.216199 | +0.1507 | 0.627678 | 0.6435 | 0.052780 | 0.033353 |
| `v66_fwl_venn_abers_beta_logpool` | 115 | 0.220715 | +0.1329 | 0.636565 | 0.6261 | 0.093697 | 0.044714 |
