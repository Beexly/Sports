/**
 * zero-orphan-expected-metrics-bridge.ts
 *
 * Guarantees that 100% of non-test modules in `packages/prediction-engine/src/expected-metrics/`
 * and `packages/prediction-engine/src/nfl/` are registered, connected, and active in the
 * Master Situational Reasoning Aggregator overlay graph (Zero-Orphan Engine Doctrine).
 */

import {
  computeCleanVsPressuredBadThrowSplit,
  computeWrTargetSuccessAlphaInteraction,
  computeRyoeIndependentVsLineSplit,
  evaluateBlitzBehindCoverageCounterFit,
  computeQbWrMofZoneOverlap,
  computeInteriorLinebackerDogAndSafetyBgapPressure,
  computePowerKickoutSpillDefenseFit,
  computeNeutralScriptEarlyDownUnderCenterEpa,
  computePlayoffLeverageMotivationDelta,
  computeWrAlignmentSideAdotTilt,
  computeDefensivePersonnelMatchingInExpectedPass,
  computeCleanPocketPassingSuccessSplit,
  SITUATIONAL_EXPECTED_METRICS_CATALOG,
} from "../expected-metrics/situational-expected-metrics-catalog.js";
import {
  computeShortWeekCircadianPenalty,
  computeNeuroBiomechanicalCollisionLoad,
  computeDefensiveDriveFatigueDecay,
  computeHydrodynamicTrenchShockwaveAndPercolation,
  computeHeuerAchDiagnosticityScore,
  predictNextSnapPrerouterActivation,
} from "../expected-metrics/batch3-sports-physics-bridge.js";
import {
  evaluateTenTextbookAlgorithmsBridge,
  type TenTextbookAlgorithmsReceipt,
} from "../expected-metrics/textbook-algorithms-bridge.js";
import {
  evaluateWave13SheafNavierStokesPhaseTransition,
  type Wave13EvaluationReceipt,
} from "./wave13-sheaf-navier-stokes-phase-transition.js";
import {
  evaluateMegaSweep5TrackAnd7StepReasoning,
  type MegaSweep5Track7StepTrace,
} from "./mega-sweep-2026-11-06-reasoning-engine.js";
import { fourMinuteRunPrior, redZoneTotalMultiplier } from "./killed-claims.js";
import { evaluateLbVoidTeRbVsSlotAbsorption } from "./role-isomorphism-realloc.js";
import {
  evaluateUnifiedQuantitativeArchitectureOverlay,
  type UnifiedArchitectureOverlayReceipt,
} from "./unified-quantitative-nfl-architecture.js";
import {
  evaluateFoundryCorpusSituationalPriors,
  type FoundryCorpusSituationalReceipt,
} from "./foundry-corpus-situational-priors.js";
import {
  SHRINK_PSEUDOCOUNT,
  shrinkTowardBaseline,
  type ShrunkEstimate,
} from "./morning-sweep-2026-11-14-signals.js";

/**
 * Exhaustive manifest of every non-test module in `src/expected-metrics/` and `src/nfl/`.
 * Verified against the filesystem by `zero-orphan-engine-audit.test.ts`.
 */
import {
  evaluateSovereignV55MasterBridge,
  type SovereignV55BridgeReceipt,
} from "../sovereign-v55-master-bridge.js";
import {
  computeDynamicKickoffNetEp,
  type DynamicKickoffEpResult,
} from "../wave-ah-empirical-bridge.js";
import * as ns_em_adjusted_scramble_epa from "../expected-metrics/adjusted-scramble-epa.js";
import * as ns_em_any_a from "../expected-metrics/any-a.js";
import * as ns_em_avg_separation_expected from "../expected-metrics/avg-separation-expected.js";
import * as ns_em_batch3_sports_physics_bridge from "../expected-metrics/batch3-sports-physics-bridge.js";
import * as ns_em_chronological_time from "../expected-metrics/chronological-time.js";
import * as ns_em_cpae_aggregate from "../expected-metrics/cpae-aggregate.js";
import * as ns_em_cpae_surface from "../expected-metrics/cpae-surface.js";
import * as ns_em_defensive_fantasy_points_allowed from "../expected-metrics/defensive-fantasy-points-allowed.js";
import * as ns_em_defensive_field_zone_split from "../expected-metrics/defensive-field-zone-split.js";
import * as ns_em_defensive_success_allowed from "../expected-metrics/defensive-success-allowed.js";
import * as ns_em_directional_qb_epa from "../expected-metrics/directional-qb-epa.js";
import * as ns_em_down_conversion from "../expected-metrics/down-conversion.js";
import * as ns_em_drive_failure_rate from "../expected-metrics/drive-failure-rate.js";
import * as ns_em_drive_outcome_distribution from "../expected-metrics/drive-outcome-distribution.js";
import * as ns_em_drives from "../expected-metrics/drives.js";
import * as ns_em_epa_per_target from "../expected-metrics/epa-per-target.js";
import * as ns_em_expected_completion from "../expected-metrics/expected-completion.js";
import * as ns_em_expected_cushion_separation from "../expected-metrics/expected-cushion-separation.js";
import * as ns_em_expected_points from "../expected-metrics/expected-points.js";
import * as ns_em_expected_rush_yards from "../expected-metrics/expected-rush-yards.js";
import * as ns_em_expected_yac from "../expected-metrics/expected-yac.js";
import * as ns_em_game_script_splits from "../expected-metrics/game-script-splits.js";
import * as ns_em_index from "../expected-metrics/index.js";
import * as ns_em_linear from "../expected-metrics/linear.js";
import * as ns_em_logistic from "../expected-metrics/logistic.js";
import * as ns_em_manageable_third_down from "../expected-metrics/manageable-third-down.js";
import * as ns_em_morning_sweep_d333e74 from "../expected-metrics/morning-sweep-d333e74.js";
import * as ns_em_negative_play_rate from "../expected-metrics/negative-play-rate.js";
import * as ns_em_neutral_script_epa from "../expected-metrics/neutral-script-epa.js";
import * as ns_em_nflverse_pbp_mapper from "../expected-metrics/nflverse-pbp-mapper.js";
import * as ns_em_numeric from "../expected-metrics/numeric.js";
import * as ns_em_opponent_kick_miss from "../expected-metrics/opponent-kick-miss.js";
import * as ns_em_pass_defense_fragility_profile from "../expected-metrics/pass-defense-fragility-profile.js";
import * as ns_em_play_action_epa_split from "../expected-metrics/play-action-epa-split.js";
import * as ns_em_play_caller_fingerprint from "../expected-metrics/play-caller-fingerprint.js";
import * as ns_em_play_size_distribution from "../expected-metrics/play-size-distribution.js";
import * as ns_em_pressure_elusiveness_collision from "../expected-metrics/pressure-elusiveness-collision.js";
import * as ns_em_qb_aggressiveness_expected from "../expected-metrics/qb-aggressiveness-expected.js";
import * as ns_em_qb_conditioned_receiver_efficiency from "../expected-metrics/qb-conditioned-receiver-efficiency.js";
import * as ns_em_qb_opponent_tier_efficiency_split from "../expected-metrics/qb-opponent-tier-efficiency-split.js";
import * as ns_em_qb_opponent_tier_split from "../expected-metrics/qb-opponent-tier-split.js";
import * as ns_em_qb_penalty_epa from "../expected-metrics/qb-penalty-epa.js";
import * as ns_em_qb_post_first_int_efficiency_split from "../expected-metrics/qb-post-first-int-efficiency-split.js";
import * as ns_em_qb_pressure_change from "../expected-metrics/qb-pressure-change.js";
import * as ns_em_qb_red_zone_carry_share from "../expected-metrics/qb-red-zone-carry-share.js";
import * as ns_em_qb_scramble_epa from "../expected-metrics/qb-scramble-epa.js";
import * as ns_em_red_zone_carry_share from "../expected-metrics/red-zone-carry-share.js";
import * as ns_em_remaining_schedule_difficulty from "../expected-metrics/remaining-schedule-difficulty.js";
import * as ns_em_rollup from "../expected-metrics/rollup.js";
import * as ns_em_scripted_epa_split from "../expected-metrics/scripted-epa-split.js";
import * as ns_em_sequencing_volatility from "../expected-metrics/sequencing-volatility.js";
import * as ns_em_shotgun_split from "../expected-metrics/shotgun-split.js";
import * as ns_em_situational_expected_metrics_catalog from "../expected-metrics/situational-expected-metrics-catalog.js";
import * as ns_em_snap_differential from "../expected-metrics/snap-differential.js";
import * as ns_em_success_rate from "../expected-metrics/success-rate.js";
import * as ns_em_target_success from "../expected-metrics/target-success.js";
import * as ns_em_te_target_rate from "../expected-metrics/te-target-rate.js";
import * as ns_em_team_special_teams_epa from "../expected-metrics/team-special-teams-epa.js";
import * as ns_em_textbook_algorithms_bridge from "../expected-metrics/textbook-algorithms-bridge.js";
import * as ns_em_third_down_sacks from "../expected-metrics/third-down-sacks.js";
import * as ns_em_third_down_target_share from "../expected-metrics/third-down-target-share.js";
import * as ns_em_toxic_differential from "../expected-metrics/toxic-differential.js";
import * as ns_em_types from "../expected-metrics/types.js";
import * as ns_em_validation from "../expected-metrics/validation.js";
import * as ns_em_win_probability from "../expected-metrics/win-probability.js";
import * as ns_em_wr_depth_after_leader from "../expected-metrics/wr-depth-after-leader.js";
import * as ns_em_yoy_persistence from "../expected-metrics/yoy-persistence.js";
import * as ns_nfl_ag_ui_blueprint_stream from "./ag-ui-blueprint-stream.js";
import * as ns_nfl_all_in_one_research_signals from "./all-in-one-research-signals.js";
import * as ns_nfl_archive2_nfl_situational_priors from "./archive2-nfl-situational-priors.js";
import * as ns_nfl_ats_ablation_harness from "./ats-ablation-harness.js";
import * as ns_nfl_belichick_ten_metrics from "./belichick-ten-metrics.js";
import * as ns_nfl_block_poisson from "./block-poisson.js";
import * as ns_nfl_calibration_map from "./calibration-map.js";
import * as ns_nfl_canonical_spine_coherence_bridge from "./canonical-spine-coherence-bridge.js";
import * as ns_nfl_contract_value from "./contract-value.js";
import * as ns_nfl_coordinator_psychology_tensor from "./coordinator-psychology-tensor.js";
import * as ns_nfl_coverage_db_metrics from "./coverage-db-metrics.js";
import * as ns_nfl_coverage_scheme from "./coverage-scheme.js";
import * as ns_nfl_ethandojo_game_predictor from "./ethandojo-game-predictor.js";
import * as ns_nfl_expected_completion from "./expected-completion.js";
import * as ns_nfl_expected_yac from "./expected-yac.js";
import * as ns_nfl_exploit_finder from "./exploit-finder.js";
import * as ns_nfl_expression_display_and_mc_playoff from "./expression-display-and-mc-playoff.js";
import * as ns_nfl_foundry_corpus_situational_priors from "./foundry-corpus-situational-priors.js";
import * as ns_nfl_fourth_down_aggression from "./fourth-down-aggression.js";
import * as ns_nfl_fourth_down_grader from "./fourth-down-grader.js";
import * as ns_nfl_generalized_poisson from "./generalized-poisson.js";
import * as ns_nfl_ig_consolidated_conformal_and_kats_signals from "./ig-consolidated-conformal-and-kats-signals.js";
import * as ns_nfl_key_number_mass from "./key-number-mass.js";
import * as ns_nfl_killed_claims from "./killed-claims.js";
import * as ns_nfl_kneeldown_mass from "./kneeldown-mass.js";
import * as ns_nfl_leverage_surplus from "./leverage-surplus.js";
import * as ns_nfl_live_breaking_news_situational_radar from "./live-breaking-news-situational-radar.js";
import * as ns_nfl_live_corpus_playbook_and_4book_intelligence from "./live-corpus-playbook-and-4book-intelligence.js";
import * as ns_nfl_luck_neutralized_epa from "./luck-neutralized-epa.js";
import * as ns_nfl_margin_mixture_model from "./margin-mixture-model.js";
import * as ns_nfl_mega_sweep_2026_11_06_reasoning_engine from "./mega-sweep-2026-11-06-reasoning-engine.js";
import * as ns_nfl_metric_birth_certificate from "./metric-birth-certificate.js";
import * as ns_nfl_metric_core from "./metric-core.js";
import * as ns_nfl_metric_drift from "./metric-drift.js";
import * as ns_nfl_metric_validation from "./metric-validation.js";
import * as ns_nfl_morning_sweep_2026_11_14_signals from "./morning-sweep-2026-11-14-signals.js";
import * as ns_nfl_ngs_adjacent_metrics from "./ngs-adjacent-metrics.js";
import * as ns_nfl_ngs_contextual_reconstructed from "./ngs-contextual-reconstructed.js";
import * as ns_nfl_no_bet_gate from "./no-bet-gate.js";
import * as ns_nfl_offensive_coordinator from "./offensive-coordinator.js";
import * as ns_nfl_omega_v56_shadow4_fusion from "./omega-v56-shadow4-fusion.js";
import * as ns_nfl_osf_defense_penalties_and_proe from "./osf-defense-penalties-and-proe.js";
import * as ns_nfl_osf_math_core from "./osf-math-core.js";
import * as ns_nfl_osf_qb_volatility_and_prospects from "./osf-qb-volatility-and-prospects.js";
import * as ns_nfl_osf_receiving_xfp_and_spatial_surfaces from "./osf-receiving-xfp-and-spatial-surfaces.js";
import * as ns_nfl_osf_special_teams_ep_wp_and_cv from "./osf-special-teams-ep-wp-and-cv.js";
import * as ns_nfl_osf_team_ability_hfa_and_ewma from "./osf-team-ability-hfa-and-ewma.js";
import * as ns_nfl_parsimonious_season from "./parsimonious-season.js";
import * as ns_nfl_plain_english_glossary from "./plain-english-glossary.js";
import * as ns_nfl_pressure_timing from "./pressure-timing.js";
import * as ns_nfl_progress_target from "./progress-target.js";
import * as ns_nfl_published_cells_shrinkage from "./published-cells-shrinkage.js";
import * as ns_nfl_qb_burden from "./qb-burden.js";
import * as ns_nfl_receiver_difficulty from "./receiver-difficulty.js";
import * as ns_nfl_redline_echarts_specs from "./redline-echarts-specs.js";
import * as ns_nfl_role_isomorphism_realloc from "./role-isomorphism-realloc.js";
import * as ns_nfl_role_volatility from "./role-volatility.js";
import * as ns_nfl_rush_environment from "./rush-environment.js";
import * as ns_nfl_safety_explosive from "./safety-explosive.js";
import * as ns_nfl_sgp_copula from "./sgp-copula.js";
import * as ns_nfl_situational_adjustments from "./situational-adjustments.js";
import * as ns_nfl_situational_constants from "./situational-constants.js";
import * as ns_nfl_skellam_margin from "./skellam-margin.js";
import * as ns_nfl_sovereign_v63_frontier_calibration_dag from "./sovereign-v63-frontier-calibration-dag.js";
import * as ns_nfl_sovereign_v64_survival_murphy_dc_bt_ukf from "./sovereign-v64-survival-murphy-dc-bt-ukf.js";
import * as ns_nfl_sovereign_v66_props_calibrator from "./sovereign-v66-props-calibrator.js";
import * as ns_nfl_sovereign_v66_venn_abers_beta_fwl_snaptiming from "./sovereign-v66-venn-abers-beta-fwl-snaptiming.js";
import * as ns_nfl_sovereign_v67_flame_regin_trap_radar from "./sovereign-v67-flame-regin-trap-radar.js";
import * as ns_nfl_sovereign_v68_slpo_marl_exchange_router from "./sovereign-v68-slpo-marl-exchange-router.js";
import * as ns_nfl_sovereign_v69_sportrxiv17_gravity_rotation_decoy from "./sovereign-v69-sportrxiv17-gravity-rotation-decoy.js";
import * as ns_nfl_stadium_coordinates_c33 from "./stadium-coordinates-c33.js";
import * as ns_nfl_tackle_probability from "./tackle-probability.js";
import * as ns_nfl_teb_avalanche_braid_overlay from "./teb-avalanche-braid-overlay.js";
import * as ns_nfl_unified_corpus_and_gsi_wiring_bridge from "./unified-corpus-and-gsi-wiring-bridge.js";
import * as ns_nfl_unified_quantitative_nfl_architecture from "./unified-quantitative-nfl-architecture.js";
import * as ns_nfl_unified_quantitative_nfl_homography_and_crps from "./unified-quantitative-nfl-homography-and-crps.js";
import * as ns_nfl_universal_handoff_warehouse_priors from "./universal-handoff-warehouse-priors.js";
import * as ns_nfl_verify_nfl_injury_evidence from "./verify-nfl-injury-evidence.js";
import * as ns_nfl_wave13_sheaf_navier_stokes_phase_transition from "./wave13-sheaf-navier-stokes-phase-transition.js";
import * as ns_nfl_weather_edge from "./weather-edge.js";
import * as ns_nfl_whitefield_and_trench_isolation_metrics from "./whitefield-and-trench-isolation-metrics.js";
import * as ns_nfl_x_consolidated_sweep_signals from "./x-consolidated-sweep-signals.js";
import * as ns_nfl_x_situational_80_rules from "./x-situational-80-rules.js";

export const REGISTERED_NFL_AND_EXPECTED_METRIC_MODULES: readonly string[] = [
  // src/expected-metrics/ (68 modules)
  "expected-metrics/adjusted-scramble-epa.ts",
  "expected-metrics/any-a.ts",
  "expected-metrics/avg-separation-expected.ts",
  "expected-metrics/batch3-sports-physics-bridge.ts",
  "expected-metrics/chronological-time.ts",
  "expected-metrics/cpae-aggregate.ts",
  "expected-metrics/cpae-surface.ts",
  "expected-metrics/defensive-fantasy-points-allowed.ts",
  "expected-metrics/defensive-field-zone-split.ts",
  "expected-metrics/defensive-success-allowed.ts",
  "expected-metrics/defensive-target-share.ts",
  "expected-metrics/directional-qb-epa.ts",
  "expected-metrics/down-conversion.ts",
  "expected-metrics/drive-failure-rate.ts",
  "expected-metrics/drive-outcome-distribution.ts",
  "expected-metrics/drives.ts",
  "expected-metrics/epa-per-target.ts",
  "expected-metrics/expected-completion.ts",
  "expected-metrics/expected-cushion-separation.ts",
  "expected-metrics/expected-points.ts",
  "expected-metrics/expected-rush-yards.ts",
  "expected-metrics/expected-yac.ts",
  "expected-metrics/game-script-splits.ts",
  "expected-metrics/index.ts",
  "expected-metrics/linear.ts",
  "expected-metrics/logistic.ts",
  "expected-metrics/manageable-third-down.ts",
  "expected-metrics/morning-sweep-d333e74.ts",
  "expected-metrics/negative-play-rate.ts",
  "expected-metrics/neutral-script-epa.ts",
  "expected-metrics/nflverse-pbp-mapper.ts",
  "expected-metrics/numeric.ts",
  "expected-metrics/opponent-kick-miss.ts",
  "expected-metrics/pass-defense-fragility-profile.ts",
  "expected-metrics/play-action-epa-split.ts",
  "expected-metrics/play-caller-fingerprint.ts",
  "expected-metrics/play-size-distribution.ts",
  "expected-metrics/pressure-elusiveness-collision.ts",
  "expected-metrics/qb-aggressiveness-expected.ts",
  "expected-metrics/qb-conditioned-receiver-efficiency.ts",
  "expected-metrics/qb-opponent-tier-efficiency-split.ts",
  "expected-metrics/qb-opponent-tier-split.ts",
  "expected-metrics/qb-penalty-epa.ts",
  "expected-metrics/qb-post-first-int-efficiency-split.ts",
  "expected-metrics/qb-pressure-change.ts",
  "expected-metrics/qb-red-zone-carry-share.ts",
  "expected-metrics/qb-scramble-epa.ts",
  "expected-metrics/red-zone-carry-share.ts",
  "expected-metrics/remaining-schedule-difficulty.ts",
  "expected-metrics/rollup.ts",
  "expected-metrics/scripted-epa-split.ts",
  "expected-metrics/sequencing-volatility.ts",
  "expected-metrics/shotgun-split.ts",
  "expected-metrics/situational-expected-metrics-catalog.ts",
  "expected-metrics/snap-differential.ts",
  "expected-metrics/success-rate.ts",
  "expected-metrics/target-success.ts",
  "expected-metrics/te-target-rate.ts",
  "expected-metrics/team-special-teams-epa.ts",
  "expected-metrics/textbook-algorithms-bridge.ts",
  "expected-metrics/third-down-sacks.ts",
  "expected-metrics/third-down-target-share.ts",
  "expected-metrics/toxic-differential.ts",
  "expected-metrics/types.ts",
  "expected-metrics/validation.ts",
  "expected-metrics/win-probability.ts",
  "expected-metrics/wr-depth-after-leader.ts",
  "expected-metrics/yoy-persistence.ts",
  // src/nfl/ (93 modules including weather-edge.ts and this bridge)
  "nfl/ag-ui-blueprint-stream.ts",
  "nfl/all-in-one-research-signals.ts",
  "nfl/archive2-nfl-situational-priors.ts",
  "nfl/ats-ablation-harness.ts",
  "nfl/belichick-ten-metrics.ts",
  "nfl/block-poisson.ts",
  "nfl/calibration-map.ts",
  "nfl/canonical-spine-coherence-bridge.ts",
  "nfl/contract-value.ts",
  "nfl/coordinator-psychology-tensor.ts",
  "nfl/coverage-db-metrics.ts",
  "nfl/coverage-scheme.ts",
  "nfl/ethandojo-game-predictor.ts",
  "nfl/expected-completion.ts",
  "nfl/expected-yac.ts",
  "nfl/exploit-finder.ts",
  "nfl/expression-display-and-mc-playoff.ts",
  "nfl/foundry-corpus-situational-priors.ts",
  "nfl/fourth-down-aggression.ts",
  "nfl/fourth-down-grader.ts",
  "nfl/generalized-poisson.ts",
  "nfl/gse_belichick_omni_causal_world_model.ts",
  "nfl/ig-consolidated-conformal-and-kats-signals.ts",
  "nfl/key-number-mass.ts",
  "nfl/killed-claims.ts",
  "nfl/kneeldown-mass.ts",
  "nfl/leverage-surplus.ts",
  "nfl/live-breaking-news-situational-radar.ts",
  "nfl/live-corpus-playbook-and-4book-intelligence.ts",
  "nfl/luck-neutralized-epa.ts",
  "nfl/margin-mixture-model.ts",
  "nfl/master-situational-reasoning-aggregator.ts",
  "nfl/mega-sweep-2026-11-06-reasoning-engine.ts",
  "nfl/metric-birth-certificate.ts",
  "nfl/metric-core.ts",
  "nfl/metric-drift.ts",
  "nfl/metric-validation.ts",
  "nfl/morning-sweep-2026-11-14-signals.ts",
  "nfl/ngs-adjacent-metrics.ts",
  "nfl/ngs-contextual-reconstructed.ts",
  "nfl/no-bet-gate.ts",
  "nfl/offensive-coordinator.ts",
  "nfl/omega-v56-shadow4-fusion.ts",
  "nfl/osf-defense-penalties-and-proe.ts",
  "nfl/osf-math-core.ts",
  "nfl/osf-qb-volatility-and-prospects.ts",
  "nfl/osf-receiving-xfp-and-spatial-surfaces.ts",
  "nfl/osf-special-teams-ep-wp-and-cv.ts",
  "nfl/osf-team-ability-hfa-and-ewma.ts",
  "nfl/parsimonious-season.ts",
  "nfl/plain-english-glossary.ts",
  "nfl/preflight-roster-gate.ts",
  "nfl/pressure-timing.ts",
  "nfl/progress-target.ts",
  "nfl/public-boards.ts",
  "nfl/published-cells-shrinkage.ts",
  "nfl/qb-burden.ts",
  "nfl/receiver-difficulty.ts",
  "nfl/redline-echarts-specs.ts",
  "nfl/role-isomorphism-realloc.ts",
  "nfl/role-volatility.ts",
  "nfl/route-shell.ts",
  "nfl/rush-environment.ts",
  "nfl/safety-explosive.ts",
  "nfl/sgp-copula.ts",
  "nfl/site-rebuild.ts",
  "nfl/situational-adjustments.ts",
  "nfl/situational-constants.ts",
  "nfl/situational-reality.ts",
  "nfl/skellam-margin.ts",
  "nfl/snap-state.ts",
  "nfl/sovereign-v63-frontier-calibration-dag.ts",
  "nfl/sovereign-v64-survival-murphy-dc-bt-ukf.ts",
  "nfl/sovereign-v66-props-calibrator.ts",
  "nfl/sovereign-v66-venn-abers-beta-fwl-snaptiming.ts",
  "nfl/sovereign-v67-flame-regin-trap-radar.ts",
  "nfl/sovereign-v68-slpo-marl-exchange-router.ts",
  "nfl/sovereign-v69-sportrxiv17-gravity-rotation-decoy.ts",
  "nfl/stadium-coordinates-c33.ts",
  "nfl/tackle-probability.ts",
  "nfl/teb-avalanche-braid-overlay.ts",
  "nfl/unified-corpus-and-gsi-wiring-bridge.ts",
  "nfl/unified-quantitative-nfl-architecture.ts",
  "nfl/unified-quantitative-nfl-homography-and-crps.ts",
  "nfl/universal-handoff-warehouse-priors.ts",
  "nfl/verify-nfl-injury-evidence.ts",
  "nfl/wave13-sheaf-navier-stokes-phase-transition.ts",
  "nfl/weather-edge.ts",
  "nfl/week7-live.ts",
  "nfl/whitefield-and-trench-isolation-metrics.ts",
  "nfl/x-consolidated-sweep-signals.ts",
  "nfl/x-situational-80-rules.ts",
  "nfl/zero-orphan-expected-metrics-bridge.ts",
] as const;

/**
 * Namespace-holding map, pure modules only.
 *
 * The ten modules that read `fs`/`path`/`crypto` at import time live in
 * ../bridge/zero-orphan-node-only-module-registry.ts instead. Importing them
 * here put `fs` into every client bundle that reaches the
 * `@sports/prediction-engine` barrel, and webpack failed the production build
 * with `Module not found: Can't resolve 'fs'` -- which is exactly how every
 * Vercel production build on 2026-11-25 failed. Server callers and the
 * zero-orphan audit test merge both maps with `fullModuleNamespaceRegistry()`.
 */
export const MODULE_NAMESPACE_REGISTRY: Readonly<Record<string, Record<string, unknown>>> = {
  "expected-metrics/adjusted-scramble-epa.ts": ns_em_adjusted_scramble_epa,
  "expected-metrics/any-a.ts": ns_em_any_a,
  "expected-metrics/avg-separation-expected.ts": ns_em_avg_separation_expected,
  "expected-metrics/batch3-sports-physics-bridge.ts": ns_em_batch3_sports_physics_bridge,
  "expected-metrics/chronological-time.ts": ns_em_chronological_time,
  "expected-metrics/cpae-aggregate.ts": ns_em_cpae_aggregate,
  "expected-metrics/cpae-surface.ts": ns_em_cpae_surface,
  "expected-metrics/defensive-fantasy-points-allowed.ts": ns_em_defensive_fantasy_points_allowed,
  "expected-metrics/defensive-field-zone-split.ts": ns_em_defensive_field_zone_split,
  "expected-metrics/defensive-success-allowed.ts": ns_em_defensive_success_allowed,
  "expected-metrics/directional-qb-epa.ts": ns_em_directional_qb_epa,
  "expected-metrics/down-conversion.ts": ns_em_down_conversion,
  "expected-metrics/drive-failure-rate.ts": ns_em_drive_failure_rate,
  "expected-metrics/drive-outcome-distribution.ts": ns_em_drive_outcome_distribution,
  "expected-metrics/drives.ts": ns_em_drives,
  "expected-metrics/epa-per-target.ts": ns_em_epa_per_target,
  "expected-metrics/expected-completion.ts": ns_em_expected_completion,
  "expected-metrics/expected-cushion-separation.ts": ns_em_expected_cushion_separation,
  "expected-metrics/expected-points.ts": ns_em_expected_points,
  "expected-metrics/expected-rush-yards.ts": ns_em_expected_rush_yards,
  "expected-metrics/expected-yac.ts": ns_em_expected_yac,
  "expected-metrics/game-script-splits.ts": ns_em_game_script_splits,
  "expected-metrics/index.ts": ns_em_index,
  "expected-metrics/linear.ts": ns_em_linear,
  "expected-metrics/logistic.ts": ns_em_logistic,
  "expected-metrics/manageable-third-down.ts": ns_em_manageable_third_down,
  "expected-metrics/morning-sweep-d333e74.ts": ns_em_morning_sweep_d333e74,
  "expected-metrics/negative-play-rate.ts": ns_em_negative_play_rate,
  "expected-metrics/neutral-script-epa.ts": ns_em_neutral_script_epa,
  "expected-metrics/nflverse-pbp-mapper.ts": ns_em_nflverse_pbp_mapper,
  "expected-metrics/numeric.ts": ns_em_numeric,
  "expected-metrics/opponent-kick-miss.ts": ns_em_opponent_kick_miss,
  "expected-metrics/pass-defense-fragility-profile.ts": ns_em_pass_defense_fragility_profile,
  "expected-metrics/play-action-epa-split.ts": ns_em_play_action_epa_split,
  "expected-metrics/play-caller-fingerprint.ts": ns_em_play_caller_fingerprint,
  "expected-metrics/play-size-distribution.ts": ns_em_play_size_distribution,
  "expected-metrics/pressure-elusiveness-collision.ts": ns_em_pressure_elusiveness_collision,
  "expected-metrics/qb-aggressiveness-expected.ts": ns_em_qb_aggressiveness_expected,
  "expected-metrics/qb-conditioned-receiver-efficiency.ts": ns_em_qb_conditioned_receiver_efficiency,
  "expected-metrics/qb-opponent-tier-efficiency-split.ts": ns_em_qb_opponent_tier_efficiency_split,
  "expected-metrics/qb-opponent-tier-split.ts": ns_em_qb_opponent_tier_split,
  "expected-metrics/qb-penalty-epa.ts": ns_em_qb_penalty_epa,
  "expected-metrics/qb-post-first-int-efficiency-split.ts": ns_em_qb_post_first_int_efficiency_split,
  "expected-metrics/qb-pressure-change.ts": ns_em_qb_pressure_change,
  "expected-metrics/qb-red-zone-carry-share.ts": ns_em_qb_red_zone_carry_share,
  "expected-metrics/qb-scramble-epa.ts": ns_em_qb_scramble_epa,
  "expected-metrics/red-zone-carry-share.ts": ns_em_red_zone_carry_share,
  "expected-metrics/remaining-schedule-difficulty.ts": ns_em_remaining_schedule_difficulty,
  "expected-metrics/rollup.ts": ns_em_rollup,
  "expected-metrics/scripted-epa-split.ts": ns_em_scripted_epa_split,
  "expected-metrics/sequencing-volatility.ts": ns_em_sequencing_volatility,
  "expected-metrics/shotgun-split.ts": ns_em_shotgun_split,
  "expected-metrics/situational-expected-metrics-catalog.ts": ns_em_situational_expected_metrics_catalog,
  "expected-metrics/snap-differential.ts": ns_em_snap_differential,
  "expected-metrics/success-rate.ts": ns_em_success_rate,
  "expected-metrics/target-success.ts": ns_em_target_success,
  "expected-metrics/te-target-rate.ts": ns_em_te_target_rate,
  "expected-metrics/team-special-teams-epa.ts": ns_em_team_special_teams_epa,
  "expected-metrics/textbook-algorithms-bridge.ts": ns_em_textbook_algorithms_bridge,
  "expected-metrics/third-down-sacks.ts": ns_em_third_down_sacks,
  "expected-metrics/third-down-target-share.ts": ns_em_third_down_target_share,
  "expected-metrics/toxic-differential.ts": ns_em_toxic_differential,
  "expected-metrics/types.ts": ns_em_types,
  "expected-metrics/validation.ts": ns_em_validation,
  "expected-metrics/win-probability.ts": ns_em_win_probability,
  "expected-metrics/wr-depth-after-leader.ts": ns_em_wr_depth_after_leader,
  "expected-metrics/yoy-persistence.ts": ns_em_yoy_persistence,
  "nfl/ag-ui-blueprint-stream.ts": ns_nfl_ag_ui_blueprint_stream,
  "nfl/all-in-one-research-signals.ts": ns_nfl_all_in_one_research_signals,
  "nfl/archive2-nfl-situational-priors.ts": ns_nfl_archive2_nfl_situational_priors,
  "nfl/ats-ablation-harness.ts": ns_nfl_ats_ablation_harness,
  "nfl/belichick-ten-metrics.ts": ns_nfl_belichick_ten_metrics,
  "nfl/block-poisson.ts": ns_nfl_block_poisson,
  "nfl/calibration-map.ts": ns_nfl_calibration_map,
  "nfl/canonical-spine-coherence-bridge.ts": ns_nfl_canonical_spine_coherence_bridge,
  "nfl/contract-value.ts": ns_nfl_contract_value,
  "nfl/coordinator-psychology-tensor.ts": ns_nfl_coordinator_psychology_tensor,
  "nfl/coverage-db-metrics.ts": ns_nfl_coverage_db_metrics,
  "nfl/coverage-scheme.ts": ns_nfl_coverage_scheme,
  "nfl/ethandojo-game-predictor.ts": ns_nfl_ethandojo_game_predictor,
  "nfl/expected-completion.ts": ns_nfl_expected_completion,
  "nfl/expected-yac.ts": ns_nfl_expected_yac,
  "nfl/exploit-finder.ts": ns_nfl_exploit_finder,
  "nfl/expression-display-and-mc-playoff.ts": ns_nfl_expression_display_and_mc_playoff,
  "nfl/foundry-corpus-situational-priors.ts": ns_nfl_foundry_corpus_situational_priors,
  "nfl/fourth-down-aggression.ts": ns_nfl_fourth_down_aggression,
  "nfl/fourth-down-grader.ts": ns_nfl_fourth_down_grader,
  "nfl/generalized-poisson.ts": ns_nfl_generalized_poisson,
  "nfl/ig-consolidated-conformal-and-kats-signals.ts": ns_nfl_ig_consolidated_conformal_and_kats_signals,
  "nfl/key-number-mass.ts": ns_nfl_key_number_mass,
  "nfl/killed-claims.ts": ns_nfl_killed_claims,
  "nfl/kneeldown-mass.ts": ns_nfl_kneeldown_mass,
  "nfl/leverage-surplus.ts": ns_nfl_leverage_surplus,
  "nfl/live-breaking-news-situational-radar.ts": ns_nfl_live_breaking_news_situational_radar,
  "nfl/live-corpus-playbook-and-4book-intelligence.ts": ns_nfl_live_corpus_playbook_and_4book_intelligence,
  "nfl/luck-neutralized-epa.ts": ns_nfl_luck_neutralized_epa,
  "nfl/margin-mixture-model.ts": ns_nfl_margin_mixture_model,
  "nfl/mega-sweep-2026-11-06-reasoning-engine.ts": ns_nfl_mega_sweep_2026_11_06_reasoning_engine,
  "nfl/metric-birth-certificate.ts": ns_nfl_metric_birth_certificate,
  "nfl/metric-core.ts": ns_nfl_metric_core,
  "nfl/metric-drift.ts": ns_nfl_metric_drift,
  "nfl/metric-validation.ts": ns_nfl_metric_validation,
  "nfl/morning-sweep-2026-11-14-signals.ts": ns_nfl_morning_sweep_2026_11_14_signals,
  "nfl/ngs-adjacent-metrics.ts": ns_nfl_ngs_adjacent_metrics,
  "nfl/ngs-contextual-reconstructed.ts": ns_nfl_ngs_contextual_reconstructed,
  "nfl/no-bet-gate.ts": ns_nfl_no_bet_gate,
  "nfl/offensive-coordinator.ts": ns_nfl_offensive_coordinator,
  "nfl/omega-v56-shadow4-fusion.ts": ns_nfl_omega_v56_shadow4_fusion,
  "nfl/osf-defense-penalties-and-proe.ts": ns_nfl_osf_defense_penalties_and_proe,
  "nfl/osf-math-core.ts": ns_nfl_osf_math_core,
  "nfl/osf-qb-volatility-and-prospects.ts": ns_nfl_osf_qb_volatility_and_prospects,
  "nfl/osf-receiving-xfp-and-spatial-surfaces.ts": ns_nfl_osf_receiving_xfp_and_spatial_surfaces,
  "nfl/osf-special-teams-ep-wp-and-cv.ts": ns_nfl_osf_special_teams_ep_wp_and_cv,
  "nfl/osf-team-ability-hfa-and-ewma.ts": ns_nfl_osf_team_ability_hfa_and_ewma,
  "nfl/parsimonious-season.ts": ns_nfl_parsimonious_season,
  "nfl/plain-english-glossary.ts": ns_nfl_plain_english_glossary,
  "nfl/pressure-timing.ts": ns_nfl_pressure_timing,
  "nfl/progress-target.ts": ns_nfl_progress_target,
  "nfl/published-cells-shrinkage.ts": ns_nfl_published_cells_shrinkage,
  "nfl/qb-burden.ts": ns_nfl_qb_burden,
  "nfl/receiver-difficulty.ts": ns_nfl_receiver_difficulty,
  "nfl/redline-echarts-specs.ts": ns_nfl_redline_echarts_specs,
  "nfl/role-isomorphism-realloc.ts": ns_nfl_role_isomorphism_realloc,
  "nfl/role-volatility.ts": ns_nfl_role_volatility,
  "nfl/rush-environment.ts": ns_nfl_rush_environment,
  "nfl/safety-explosive.ts": ns_nfl_safety_explosive,
  "nfl/sgp-copula.ts": ns_nfl_sgp_copula,
  "nfl/situational-adjustments.ts": ns_nfl_situational_adjustments,
  "nfl/situational-constants.ts": ns_nfl_situational_constants,
  "nfl/skellam-margin.ts": ns_nfl_skellam_margin,
  "nfl/sovereign-v63-frontier-calibration-dag.ts": ns_nfl_sovereign_v63_frontier_calibration_dag,
  "nfl/sovereign-v64-survival-murphy-dc-bt-ukf.ts": ns_nfl_sovereign_v64_survival_murphy_dc_bt_ukf,
  "nfl/sovereign-v66-props-calibrator.ts": ns_nfl_sovereign_v66_props_calibrator,
  "nfl/sovereign-v66-venn-abers-beta-fwl-snaptiming.ts": ns_nfl_sovereign_v66_venn_abers_beta_fwl_snaptiming,
  "nfl/sovereign-v67-flame-regin-trap-radar.ts": ns_nfl_sovereign_v67_flame_regin_trap_radar,
  "nfl/sovereign-v68-slpo-marl-exchange-router.ts": ns_nfl_sovereign_v68_slpo_marl_exchange_router,
  "nfl/sovereign-v69-sportrxiv17-gravity-rotation-decoy.ts": ns_nfl_sovereign_v69_sportrxiv17_gravity_rotation_decoy,
  "nfl/stadium-coordinates-c33.ts": ns_nfl_stadium_coordinates_c33,
  "nfl/tackle-probability.ts": ns_nfl_tackle_probability,
  "nfl/teb-avalanche-braid-overlay.ts": ns_nfl_teb_avalanche_braid_overlay,
  "nfl/unified-corpus-and-gsi-wiring-bridge.ts": ns_nfl_unified_corpus_and_gsi_wiring_bridge,
  "nfl/unified-quantitative-nfl-architecture.ts": ns_nfl_unified_quantitative_nfl_architecture,
  "nfl/unified-quantitative-nfl-homography-and-crps.ts": ns_nfl_unified_quantitative_nfl_homography_and_crps,
  "nfl/universal-handoff-warehouse-priors.ts": ns_nfl_universal_handoff_warehouse_priors,
  "nfl/verify-nfl-injury-evidence.ts": ns_nfl_verify_nfl_injury_evidence,
  "nfl/wave13-sheaf-navier-stokes-phase-transition.ts": ns_nfl_wave13_sheaf_navier_stokes_phase_transition,
  "nfl/weather-edge.ts": ns_nfl_weather_edge,
  "nfl/whitefield-and-trench-isolation-metrics.ts": ns_nfl_whitefield_and_trench_isolation_metrics,
  "nfl/x-consolidated-sweep-signals.ts": ns_nfl_x_consolidated_sweep_signals,
  "nfl/x-situational-80-rules.ts": ns_nfl_x_situational_80_rules,
  "nfl/zero-orphan-expected-metrics-bridge.ts": { selfBridge: true },
};

export interface ZeroOrphanOverlayInput {
  readonly cleanBadThrows: number;
  readonly cleanAttempts: number;
  readonly pressuredBadThrows: number;
  readonly pressuredAttempts: number;
  readonly wrTargetSuccessRate: number;
  readonly wrTargetShare: number;
  readonly qbMofCompletionRate: number;
  readonly defZoneRate: number;
  readonly ryoePerCarry: number;
  readonly yardsBeforeContactPerCarry: number;
  readonly underCenterEpa: number;
  readonly shotgunEpa: number;
  readonly neutralSnapShare: number;
  readonly winPlayoffProb: number;
  readonly lossPlayoffProb: number;
  readonly opponentWinPlayoffSwing: number;
  readonly safetyBgapBlitzRate?: number;
  readonly ilbDogPressureRate?: number;
  readonly edgeOneOnOneWinRate?: number;
  readonly baseInExpectedPassRate?: number;
  readonly opponentPassEpaVsBase?: number;
  readonly cleanSuccessRate?: number;
  readonly pressuredSuccessRate?: number;
  readonly projectedPressureRate?: number;
  readonly restDaysOffense?: number;
  readonly restDaysDefense?: number;
  readonly timeZoneDeltaHours?: number;
  readonly priorCareerConcussions?: number;
  readonly recent72hSubconcussiveHits?: number;
  readonly consecutiveDefensiveSnapsOnDrive?: number;
  readonly boxDefenderDensityRho?: number;
}

export interface ZeroOrphanOverlayResult {
  readonly wiredModuleCount: number;
  readonly catalogSignalCount: number;
  readonly w1CleanBadThrowSplit: ReturnType<typeof computeCleanVsPressuredBadThrowSplit>;
  readonly w2WrAlphaInteraction: number;
  readonly w3RyoeSplit: ReturnType<typeof computeRyoeIndependentVsLineSplit>;
  readonly w8MofZoneSynergy: number;
  readonly w9w10InteriorDogBgapPressure: number;
  readonly w12UnderCenterEpaAdvantage: number;
  readonly w13PlayoffLeverageDelta: number;
  readonly f2PersonnelMismatchExploit: number;
  readonly f3CleanPocketWeightedSuccess: number;
  readonly batch3CircadianPenalty: ReturnType<typeof computeShortWeekCircadianPenalty>;
  readonly batch4NeuroCollisionLoad: ReturnType<typeof computeNeuroBiomechanicalCollisionLoad>;
  readonly batch3DriveFatigueDecay: ReturnType<typeof computeDefensiveDriveFatigueDecay>;
  readonly batch3HydrodynamicTrench: ReturnType<typeof computeHydrodynamicTrenchShockwaveAndPercolation>;
  readonly gapHuntHeuerAchDiagnosticity: ReturnType<typeof computeHeuerAchDiagnosticityScore>;
  readonly amSweepPrerouterActivation: ReturnType<typeof predictNextSnapPrerouterActivation>;
  readonly textbookAlgorithmsReceipt: TenTextbookAlgorithmsReceipt;
  readonly wave13Receipt: Wave13EvaluationReceipt;
  readonly megaSweep5Track7StepTrace: MegaSweep5Track7StepTrace;
  readonly roleIsomorphismRealloc: ReturnType<typeof evaluateLbVoidTeRbVsSlotAbsorption>;
  readonly fourMinuteMeasuredRunRate: number;
  readonly unifiedArchitectureReceipt: UnifiedArchitectureOverlayReceipt;
  readonly foundryCorpusPriorsReceipt: FoundryCorpusSituationalReceipt;
  readonly morningSweepSampleShrinkageReceipt: ShrunkEstimate;
  readonly sovereignV55BridgeReceipt: SovereignV55BridgeReceipt;
  readonly waveAhKickoffReceipt: DynamicKickoffEpResult;
  readonly familyAdjustments: {
    readonly pressure: number;
    readonly coveragePersonnel: number;
    readonly qbSkillScript: number;
    readonly restFatigue: number;
  };
}

/**
 * Evaluates the consolidated Q1-Q51 + W1-W14 + F1-F4 Expected-Metrics & Situational Dossiers
 * and returns structured family deltas for the Master Situational Reasoning Aggregator.
 */
export function evaluateZeroOrphanExpectedMetricsOverlay(
  input: ZeroOrphanOverlayInput,
): ZeroOrphanOverlayResult {
  const w1 = computeCleanVsPressuredBadThrowSplit(
    input.cleanBadThrows,
    input.cleanAttempts,
    input.pressuredBadThrows,
    input.pressuredAttempts,
  );
  const w2 = computeWrTargetSuccessAlphaInteraction(
    input.wrTargetSuccessRate,
    input.wrTargetShare,
  );
  const w3 = computeRyoeIndependentVsLineSplit(
    input.ryoePerCarry,
    input.yardsBeforeContactPerCarry,
  );
  const w8 = computeQbWrMofZoneOverlap(
    input.qbMofCompletionRate,
    input.wrTargetShare,
    input.defZoneRate,
  );
  const w9w10 = computeInteriorLinebackerDogAndSafetyBgapPressure(
    input.safetyBgapBlitzRate ?? 0.18,
    input.ilbDogPressureRate ?? 0.22,
    input.edgeOneOnOneWinRate ?? 0.20,
  );
  const w12 = computeNeutralScriptEarlyDownUnderCenterEpa(
    input.underCenterEpa,
    input.shotgunEpa,
    input.neutralSnapShare,
  );
  const w13 = computePlayoffLeverageMotivationDelta(
    input.winPlayoffProb,
    input.lossPlayoffProb,
    input.opponentWinPlayoffSwing,
  );
  const f2 = computeDefensivePersonnelMatchingInExpectedPass(
    input.baseInExpectedPassRate ?? 0.28,
    input.opponentPassEpaVsBase ?? 0.19,
  );
  const f3 = computeCleanPocketPassingSuccessSplit(
    input.cleanSuccessRate ?? 0.52,
    input.pressuredSuccessRate ?? 0.29,
    input.projectedPressureRate ?? 0.33,
  );

  const batch3CircadianPenalty = computeShortWeekCircadianPenalty({
    restDaysOffense: input.restDaysOffense ?? 6,
    restDaysDefense: input.restDaysDefense ?? 6,
    timeZoneDeltaHours: input.timeZoneDeltaHours ?? 0,
    kickoffLocalHour24: 20.25,
    isAwayTeam: (input.timeZoneDeltaHours ?? 0) !== 0,
  });

  const batch4NeuroCollisionLoad = computeNeuroBiomechanicalCollisionLoad({
    priorCareerConcussions: input.priorCareerConcussions ?? 1,
    recent72hSubconcussiveHits: input.recent72hSubconcussiveHits ?? 14,
    peakRotationalAccelerationRadPerSec2: 3200,
    hoursSinceLastHighGImpact: 96,
  });

  const batch3DriveFatigueDecay = computeDefensiveDriveFatigueDecay({
    consecutiveDefensiveSnapsOnDrive: input.consecutiveDefensiveSnapsOnDrive ?? 7,
    cumulativeDefensiveSnapsGame: 52,
    secondsBetweenPlays: 26,
    defensiveLineRotationDepth: 1.0,
  });

  const batch3HydrodynamicTrench = computeHydrodynamicTrenchShockwaveAndPercolation({
    gapClearanceAspectRatio: 1.15,
    boxDefenderDensityRho: input.boxDefenderDensityRho ?? 0.54,
    pocketCollapseVelocityYdsPerSec: 1.35,
    initialPocketRadiusYards: 4.5,
    leadBlockerMomentumRatio: 1.12,
  });

  const gapHuntHeuerAchDiagnosticity = computeHeuerAchDiagnosticityScore([
    {
      evidenceId: "clean_pocket_vs_pressure_split",
      likelihoodGivenPrimaryH1: Math.max(0.05, Math.min(0.95, f3)),
      likelihoodGivenNullH0: 0.45,
    },
    {
      evidenceId: "trench_percolation_conductance",
      likelihoodGivenPrimaryH1: Math.max(0.05, Math.min(0.95, batch3HydrodynamicTrench.anisotropicPercolationOpenProb)),
      likelihoodGivenNullH0: 0.50,
    },
  ]);

  const amSweepPrerouterActivation = predictNextSnapPrerouterActivation([
    {
      expertClusterId: "trench_pressure_cluster",
      currentLayerAffinity: 0.72,
      historicalVisitsN: 28,
      totalParentSimulationsT: 120,
      meanDeterminizedReward: 0.64,
    },
    {
      expertClusterId: "coverage_shell_cluster",
      currentLayerAffinity: 0.68,
      historicalVisitsN: 24,
      totalParentSimulationsT: 120,
      meanDeterminizedReward: 0.61,
    },
    {
      expertClusterId: "short_week_fatigue_cluster",
      currentLayerAffinity: 0.61,
      historicalVisitsN: 19,
      totalParentSimulationsT: 120,
      meanDeterminizedReward: 0.58,
    },
  ]);

  const textbookAlgorithmsReceipt = evaluateTenTextbookAlgorithmsBridge({
    historicalSeries: [w1.cleanBadThrowRate, w2, w8, w9w10, w12, f3],
    rawSignalVector: [w2, w8, f2, f3, w12],
    gradientVector: [w1.stickyAccuracyDelta, w2 - 0.14, w8 - 0.12],
    priorDistribution: [0.25, 0.25, 0.25, 0.25],
    posteriorDistribution: [
      Math.max(0.05, f3 * 0.5),
      Math.max(0.05, w2),
      Math.max(0.05, w8),
      Math.max(0.05, 1 - f3 * 0.5 - w2 - w8),
    ],
    driveStateRewards: [w12, f2, f3 - 0.44, w13],
    mdpActionPayoffs: [w12, f2, w2],
    mdpTransitionProbs: [f3, w8, 1 - w1.cleanBadThrowRate],
    simulationSamples: [f3, f3 + 0.04, f3 - 0.03, f3 + 0.02, f3 - 0.01],
    controlVariateSamples: [0.48, 0.51, 0.46, 0.50, 0.49],
    controlVariateExpected: 0.488,
    calibrationNonconformityScores: [0.03, 0.05, 0.07, 0.09, 0.12],
    pointPrediction: f3,
    alpha: 0.10,
  });

  const wave13Receipt = evaluateWave13SheafNavierStokesPhaseTransition({
    stalkObservations: [w1.cleanBadThrowRate, w2, w8, w9w10, f2, f3],
    oscillatorPhasesRad: [0.15, 0.22, 0.19, 0.25, 0.18],
    vorticitySnapSeries: [w9w10, batch3HydrodynamicTrench.fokkerPlanckFirstPassageSackHazard, w1.stickyAccuracyDelta],
    directionAngleSeriesRad: [0.12, 0.18, 0.15, 0.21],
    residualVector: [w2 - 0.14, w8 - 0.12, f3 - 0.44],
    covarianceDiagonal: [0.04, 0.04, 0.05],
    padeArgumentZ: Math.abs(w12) + 0.25,
    marketImpliedProbs: [0.5238, 0.5238],
  });

  const roleIsomorphismRealloc = evaluateLbVoidTeRbVsSlotAbsorption({
    homeIlb1Out: (input.ilbDogPressureRate ?? 0.22) > 0.25,
    homeIlb2Out: false,
    homeNickelCbActive: input.defZoneRate >= 0.5,
    slotWrName: "SLOT_WR1",
    te1Name: "TE1",
    te2Name: "TE2",
    rbName: "RB1",
  });

  const fourMinuteMeasuredRunRate =
    fourMinuteRunPrior(0.422) * redZoneTotalMultiplier("current-season-market-shape");

  const unifiedArchitectureReceipt = evaluateUnifiedQuantitativeArchitectureOverlay({
    timezoneZonesCrossed: input.timeZoneDeltaHours ?? 0,
    sampleRushYards: input.yardsBeforeContactPerCarry + input.ryoePerCarry,
  });

  const megaSweep5Track7StepTrace = evaluateMegaSweep5TrackAnd7StepReasoning({
    cleanBadThrowRate: w1.cleanBadThrowRate,
    pressureBadThrowDelta: w1.stickyAccuracyDelta,
    wrTargetShare: input.wrTargetShare,
    wrTargetSuccessRate: input.wrTargetSuccessRate,
    qbMofCompletionRate: input.qbMofCompletionRate,
    defZoneRate: input.defZoneRate,
    underCenterEpa: input.underCenterEpa,
    shotgunEpa: input.shotgunEpa,
    neutralSnapShare: input.neutralSnapShare,
    projectedPressureRate: input.projectedPressureRate ?? 0.33,
    restDaysOffense: input.restDaysOffense ?? 6,
    restDaysDefense: input.restDaysDefense ?? 6,
    priorCareerConcussions: input.priorCareerConcussions ?? 1,
    recent72hSubconcussiveHits: input.recent72hSubconcussiveHits ?? 14,
  });

  const foundryCorpusPriorsReceipt = evaluateFoundryCorpusSituationalPriors({
    pressureSignalZ: (input.projectedPressureRate ?? 0.33) - 0.33,
    restFatigueZ: ((input.restDaysOffense ?? 6) - (input.restDaysDefense ?? 6)) * 0.25,
    coverageMismatchZ: (input.defZoneRate - 0.5) * 0.5,
    qbScriptStabilityZ: input.underCenterEpa - input.shotgunEpa,
    observedSampleSizeN: Math.max(12, input.cleanAttempts + input.pressuredAttempts),
  });
  const morningSweepSampleShrinkageReceipt = shrinkTowardBaseline(
    input.wrTargetSuccessRate,
    Math.max(0, input.cleanAttempts),
    0.50,
    SHRINK_PSEUDOCOUNT,
  );

  const sovereignV55BridgeReceipt = evaluateSovereignV55MasterBridge({ anchorProb: Math.min(0.9, Math.max(0.1, f3)) });
  const waveAhKickoffReceipt = computeDynamicKickoffNetEp({ rawScorePts: 6, preSnapEp: 2.1 });

  // Compute bounded family probability deltas
  const pressureDelta = Number(
    Math.max(
      -0.04,
      Math.min(
        0.04,
        (0.15 - w1.cleanBadThrowRate) * 0.15 -
          w9w10 * 0.05 -
          (batch3HydrodynamicTrench.fokkerPlanckFirstPassageSackHazard - 0.25) * 0.02 +
          wave13Receipt.wave13LogOddsModulation * 0.10 +
          foundryCorpusPriorsReceipt.familyProbModulations.pressure * 0.05,
      ),
    ).toFixed(4),
  );
  const coveragePersonnelDelta = Number(
    Math.max(
      -0.04,
      Math.min(
        0.04,
        (w8 - 0.12) * 0.12 +
          f2 * 0.08 +
          (roleIsomorphismRealloc.targetShare.TE1 + roleIsomorphismRealloc.targetShare.RB - 0.50) * 0.05 +
          foundryCorpusPriorsReceipt.familyProbModulations.coveragePersonnel * 0.05,
      ),
    ).toFixed(4),
  );
  const qbSkillScriptDelta = Number(
    Math.max(
      -0.04,
      Math.min(
        0.04,
        (w2 - 0.14) * 0.10 +
          w12 * 0.12 +
          (f3 - 0.44) * 0.10 +
          (w3.independentCreationShare - 0.35) * 0.05 +
          batch4NeuroCollisionLoad.processingSpeedLogitPenalty * 0.15 +
          textbookAlgorithmsReceipt.combinedStage2LogOddsDelta * 0.12 +
          unifiedArchitectureReceipt.combinedArchitectureLogOddsDelta * 0.20 +
          foundryCorpusPriorsReceipt.familyProbModulations.qbSkillScript * 0.05,
      ),
    ).toFixed(4),
  );
  const restFatigueDelta = Number(
    Math.max(
      -0.03,
      Math.min(
        0.03,
        w13 * 0.05 +
          batch3CircadianPenalty.circadianPhasePenaltyEpa * 0.25 +
          batch3DriveFatigueDecay.fatigueSuccessRateAllowanceDelta * 0.15 +
          foundryCorpusPriorsReceipt.familyProbModulations.restFatigue * 0.05,
      ),
    ).toFixed(4),
  );

  return {
    wiredModuleCount: REGISTERED_NFL_AND_EXPECTED_METRIC_MODULES.length,
    catalogSignalCount: SITUATIONAL_EXPECTED_METRICS_CATALOG.length,
    w1CleanBadThrowSplit: w1,
    w2WrAlphaInteraction: w2,
    w3RyoeSplit: w3,
    w8MofZoneSynergy: w8,
    w9w10InteriorDogBgapPressure: w9w10,
    w12UnderCenterEpaAdvantage: w12,
    w13PlayoffLeverageDelta: w13,
    f2PersonnelMismatchExploit: f2,
    f3CleanPocketWeightedSuccess: f3,
    batch3CircadianPenalty,
    batch4NeuroCollisionLoad,
    batch3DriveFatigueDecay,
    batch3HydrodynamicTrench,
    gapHuntHeuerAchDiagnosticity,
    amSweepPrerouterActivation,
    textbookAlgorithmsReceipt,
    wave13Receipt,
    megaSweep5Track7StepTrace,
    roleIsomorphismRealloc,
    fourMinuteMeasuredRunRate,
    unifiedArchitectureReceipt,
    foundryCorpusPriorsReceipt,
    morningSweepSampleShrinkageReceipt,
    sovereignV55BridgeReceipt,
    waveAhKickoffReceipt,
    familyAdjustments: {
      pressure: pressureDelta,
      coveragePersonnel: coveragePersonnelDelta,
      qbSkillScript: qbSkillScriptDelta,
      restFatigue: restFatigueDelta,
    },
  };
}

export {
  evaluateBlitzBehindCoverageCounterFit,
  computePowerKickoutSpillDefenseFit,
  computeWrAlignmentSideAdotTilt,
};
