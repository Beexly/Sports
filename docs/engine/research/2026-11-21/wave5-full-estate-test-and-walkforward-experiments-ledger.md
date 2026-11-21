# Wave 5 Full-Estate Test & Purged Walk-Forward Experiments Ledger (2026-11-21)

- **Branch / Worktree:** `feat/overnight-goal-2026-11-21`
- **Date:** 2026-11-21
- **Experiment Receipt SHA-256:** `bde360bcde078c1222d9648ca008176ca6261924af38d961758cc616f62ee9b3`
- **Primary Experiment Artifacts:**
  - `scripts/calibration/run_referee_and_rest_walkforward_experiments.py`
  - `tests/test_referee_and_rest_walkforward_experiments.py`
  - `data/engine/wave5_referee_rest_weather_walkforward_2026_11_21.json`
  - `brain/feeds/2026-11-21/wave5_walkforward_experiments_and_test_matrix_feed.jsonl`

---

## 1. Purged Walk-Forward Empirical Experiments (`2019-2023` Train -> `2024-2026 W10` OOS)

All evaluations executed against `schedules_games_through_2026_w10.parquet` (`n_total_reg_games = 2021`, `spread_line_vs_result_corr = 0.458259`), using strict prior-season training windows (`2019-2023`) and out-of-sample evaluation (`2024-2026 W10`) with Rademacher sign-flip significance tests and Empirical-Bernstein paired Brier lower confidence bounds (`paired_brier_eb_lcb`):

| Experiment | Scope & Sample (`train / test`) | Fit & Key Signals | MAE (`market -> model`, delta) | Brier (`market -> model`, EB LCB) | Rademacher `p` | Verdict |
|---|---|---|---:|---:|---:|---|
| `E1_referee_crew_totals` | `1215 / 694` (`691` non-push) | `beta_ref = -0.312228`, `rmse = 12.91776 -> 12.907224`, `oos_r2_residual = -0.007806` | `10.131844 -> 10.125219` (`-0.006625`) | `0.25 -> 0.249808` (`-0.025567`) | `0.256774` | `TESTED_NULL_HOLD` |
| `E2a_rest_linear` | `1327 / 694` (`683` non-push) | `beta_rest_linear = -0.080639`; raw OLS slope `+0.255799` pts/rest-day -> FWL residual `+0.074608` (-70.8% shrinkage) | `9.644813 -> 9.647345` (`+0.002533`) | `0.25 -> 0.250078` (`-0.025956`) | `0.626837` | `TESTED_NULL_HOLD` |
| `E2b_rest_nonlinear` | `1327 / 694` (`683` non-push) | `beta_short_away_disadvantage = 0.797332`, `beta_home_post_bye = -0.105309`, `beta_away_post_bye = 1.649533` | `9.644813 -> 9.648635` (`+0.003823`) | `0.25 -> 0.250126` (`-0.026529`) | `0.609639` | `TESTED_NULL_HOLD` |
| `E3_outdoor_wind_cold_totals` (all outdoor OOS) | `1177 / 625` (`622` non-push) | `beta_wind_over_15 = -0.125954`, `beta_cold_below_32 = -0.091143` | `10.136 -> 10.134507` (`-0.001493`) | `0.25 -> 0.249976` (`-0.028356`) | `0.420858` | `TESTED_NULL_HOLD` |
| `E3_outdoor_wind_cold_totals` (`wind >= 15` subset) | `n_high_wind_oos = 34` | `realized_under_rate_non_push = 0.470588` | `9.426471 -> 9.447283` (`+0.020812`) | `0.25 -> 0.250751` (`-0.52761`) | `0.631237` | `TESTED_NULL_HOLD` |

**Empirical Takeaways:**
1. Closing markets already price nearly three-quarters of raw rest-differential effects (`+0.255799 -> +0.074608` FWL residual pts/day). Simple closing-line linear or bucketed rest adjustments (`E2a`, `E2b`), full-game referee crew adjustments (`E1`), and naive `wind >= 15` / `cold < 32F` game-total adjustments (`E3`, where high-wind games actually landed Under only `47.06%`) all fail Rademacher permutation significance against closing totals/spreads and are held at `TESTED_NULL_HOLD`.
2. This reinforces GSE's structural edge thesis: edge against efficient closing numbers cannot rely on simple linear closing-line overlays and instead concentrates in opening-to-closing line movement timing, cross-asset/prop correlation mispricing, and unpriced player/situational shock regimes.

---

## 2. Existing Python Calibration Gates & Stream Ablations (`Step 2`)

- `python tests/verify_out_of_sample_calibration.py --enforce-gate` -> **exit `0`**
  - `eager_split_pass_epa_and_poisson_td` (`n=172`): LogLoss `0.72181 -> 0.66737`, Brier `0.25053 -> 0.23735`, ECE `0.11624 -> 0.03002`, RMSE `0.34997 -> 0.31912`, status `APPROVED`.
  - `veroulis_eager_weak_link_oline_sack_rate` (`n=153`): LogLoss `0.86324 -> 0.69446`, Brier `0.28084 -> 0.24846`, ECE `0.22230 -> 0.14266`, status `APPROVED`.
  - `congelio_per_carry_ryoe_deconfounding` (`n=211`): LogLoss `0.99582 -> 0.67339`, Brier `0.33016 -> 0.23712`, ECE `0.27023 -> 0.07550`, status `APPROVED`.
  - `davidson_pilon_empirical_bayes_receiving_props` (`n=761`): LogLoss `1.01280 -> 0.69062`, Brier `0.34999 -> 0.24884`, ECE `0.26312 -> 0.02714`, `paired_brier_eb_lcb = 0.04994`, RMSE `35.8704 -> 33.0118`, status `APPROVED`.
  - `alam_crosswind_drag_outdoor_15mph_plus` (`n=66`): LogLoss `0.87953 -> 0.68841`, Brier `0.30194 -> 0.24087`, ECE `0.29699 -> 0.20672`, status `APPROVED`.
  - `quarantined_pinn_navier_stokes_and_ocular_proxy` (`n=761`): LogLoss `0.69062 -> 0.73235`, Brier `0.24884 -> 0.26527`, `paired_brier_eb_lcb = -0.053198`, status `REJECTED`.
  - `research_gated_zero_weight_invariant`: `4` quarantined modules locked at `production_weight = 0.0` (`kelly_market_maker_overlay`, `weather_load_circadian_overlay`, `rapm_spatial_ep_overlay`, `coaching_graph_4th_down_humility`).
- `run_frozen_ablation_ladder.run_all_ablations(write_receipt=False)` -> **exit `0`** (`5` slices evaluated across `7` ladder configs).
- `python scripts/calibration/evaluate_streams_15p_to_15x_joint_ablation.py` -> **exit `0`** (`14` streams `15P..16D`, `n_total_w4_w10 = 102`, `n_decided_w4_w10 = 101`, `n_oos_eval_w5_w10 = 85`):
  - `coin_flip_050`: Brier `0.250000`, LogLoss `0.693147`, ECE `0.088235`
  - `equal_weight_z_stack`: Brier `0.225548`, LogLoss `0.643622`, ECE `0.173547`
  - `ridge_orthogonal_stack`: Brier `0.225468`, LogLoss `0.640881`, ECE `0.131483` (`ridge_beats_equal_weight_brier = true`)
  - `closing_market_devig`: Brier `0.199401`, LogLoss `0.588434`, ECE `0.144701`
  - `market_85_plus_ridge_15`: Brier `0.200956`, LogLoss `0.590589`, ECE `0.108147`
  - `baker_mchale_kelly_vs_close`: `bets_placed = 36`, `total_staked = 0.032`, `net_pnl = 0.0259`
- `python -m pytest tests/test_referee_and_rest_walkforward_experiments.py -q` -> **`2 passed in 9.44s`**, exit `0`.

---

## 3. Full-Estate Test Execution Matrix

| Surface / Package | Command Scope | Files | Passed | Failed | Skipped | Exit Code | Notes |
|---|---|---:|---:|---:|---:|---:|---|
| Python CI `epistemic_gate.yml` (`tests`) | `pytest tests -q` (workflow ignores + `-k` exclusions) | - | 1,542 | 37 | 42 (+14 desel) | 1 | `15` subtests passed in `2913.16s` (`0:48:33`); see Section 4 |
| Python Wave 5 experiments | `pytest tests/test_referee_and_rest_walkforward_experiments.py -q` | 1 | 2 | 0 | 0 | 0 | Verified `9.44s` |
| Python `gse-ml-service` | `pytest -q` | - | 358 | 0 | 3 | 0 | `1 warning` in `144.54s` |
| `packages/ai-council` | Vitest | 1 | 7 | 0 | 0 | 0 | Clean pass |
| `packages/competitive-intel` | Vitest | 1 | 8 | 0 | 0 | 0 | Clean pass |
| `packages/compliance` | Vitest | 1 | 15 | 0 | 0 | 0 | Clean pass |
| `packages/crypto` | Vitest | 2 | 48 | 0 | 0 | 0 | Clean pass |
| `packages/db` | Vitest | 2 | 38 | 0 | 0 | 0 | Clean pass |
| `packages/epistemic-twin` | Vitest | 4 | 141 | 0 | 0 | 0 | Clean pass |
| `packages/feature-store` | Vitest | 47 | 279 | 0 | 0 | 0 | Clean pass |
| `packages/genesis-kernel` | Vitest | 3 | 26 | 0 | 0 | 0 | Clean pass |
| `packages/governed` | Vitest | 6 | 24 | 0 | 0 | 0 | Clean pass |
| `packages/ingestion-pipeline` | Vitest | 121 | 1,692 | 0 | 6 (1 file) | 0 | `120 passed \| 1 skipped` files |
| `packages/mcp-equations-server` | Vitest | 9 | 91 | 0 | 0 | 0 | Clean pass |
| `packages/ops` | Vitest | 2 | 8 | 0 | 0 | 0 | Clean pass |
| `packages/partner-stack` | Vitest | 2 | 14 | 0 | 0 | 0 | Clean pass |
| `packages/phase-c` | Vitest | 1 | 6 | 0 | 0 | 0 | Clean pass |
| `packages/quote-plane` | Vitest | 12 | 99 | 0 | 0 | 0 | Clean pass |
| `packages/ranking` | Vitest | 1 | 6 | 0 | 0 | 0 | Clean pass |
| `packages/stats-api` | Vitest | 15 | 100 | 0 | 0 | 0 | Clean pass |
| `packages/stealth-skeleton-provider` | Test runner | - | 15 | 0 | 0 | 0 | Clean pass |
| `packages/types` | Vitest | 5 | 123 | 0 | 0 | 0 | Clean pass |
| `packages/util` | Vitest | 2 | 26 | 0 | 0 | 0 | Clean pass |
| `packages/verifier` | Vitest | 9 | 110 | 0 | 0 | 0 | Clean pass |
| `packages/data-ingestion` | Vitest | 493 | 2,581 | 0 | 0 | 0 | Clean pass |
| `packages/prediction-engine` shard `1/3` | `vitest run --shard=1/3` (cwd) | 120 | 1,169 | 0 | 0 | 0 | Clean pass |
| `packages/prediction-engine` shard `2/3` | `vitest run --shard=2/3` (cwd) | 120 | 1,355 | 2 | 0 | 1 | Only `causal-engine.mutation-v3.spec.ts` failed due to cancelled-task `// MUTANT` leftover |
| `packages/prediction-engine` isolated fix check | `vitest run test/causal-engine.mutation-v3.spec.ts` | 1 | 28 | 0 | 0 | 0 | Clean pass (`200.57s`) after restoring `periodic-timeseries-id.ts` |
| `packages/prediction-engine` shard `3/3` | `vitest run --shard=3/3` (cwd) | 119 | 2,032 | 0 | 0 | 0 | Clean pass |
| `apps/web` shard `1/4` | `vitest run --shard=1/4` (cwd) | 344 | 3,429 | 1 | 18 (4 files) | 1 | Timeout in `affiliate-structural-separation-guard.test.ts` (passed isolated) |
| `apps/web` shard `2/4` | `vitest run --shard=2/4` (cwd) | 344 | 3,564 | 1 | 38 (4 files) | 1 | Timeout in `ai-control-plane-sealing-guard.test.ts` (passed isolated) |
| `apps/web` isolated timeout re-check | Both timed-out guards | 2 | 17 | 0 | 0 | 0 | Both passed isolated (`7.98s` & `19.33s`) |
| `apps/web` shard `3/4` | `vitest run --shard=3/4` (cwd) | 344 | 3,341 | 0 | 5 (1 file) | 0 | Clean pass |
| `apps/web` shard `4/4` | `vitest run --shard=4/4` (cwd) | 344 | 7,887 | 1 | 37 (4 files) | 1 | Failed `hermes-plugin-universe-suite.test.ts` (home skill version drift) |
| `apps/mobile` lint | `node apps/mobile/scripts/lint-rules.js` | 48 | 48 | 0 | 0 | 0 | `20` type tokens, `22` colour tokens, `0` violations |
| `apps/mobile` JS tests | `npm --prefix apps/mobile test` | 7 | 0 | 7 | 0 | 1 | Missing POSIX `/tmp/gsebuild/` compiled artifacts |
| `workers/content-publishing` | Vitest | 1 | 5 | 0 | 0 | 0 | Clean pass |
| `workers/data-refresh` | Vitest | 1 | 16 | 0 | 0 | 0 | Clean pass |
| `workers/immortal-orchestrator` | `tsx --test` | 1 | 4 | 0 | 0 | 0 | Clean pass |
| `workers/twitter-bot` | `node --test` | - | 61 | 0 | 0 | 0 | Clean pass |
| `tools/gse-weather-edge` | `tsc && node --test` | - | 8 | 0 | 0 | 0 | Clean pass |
| `tools/galaxy-proof-mcp` | `tsc --noEmit` | - | 0 | - | - | 2 | Missing `@modelcontextprotocol/sdk` in local `node_modules` |
| `scripts/**/*.test.mjs` | `node --test` | - | 434 | 0 | 3 | 0 | `437` total tests |

**Important Toolchain Caveat on Windows Worktrees:** Invoking `npx --prefix <pkg> vitest run` from the repo root causes Vitest to ignore the sub-package `vitest.config.ts` and scan the whole monorepo root. Changing working directory first (`Set-Location packages/prediction-engine` or `Set-Location apps/web`) or using `npm --prefix <pkg> test` ensures package-local scoping.

---

## 4. Honest Verbatim Triage of Observed Failures

No sacred floors, historical regression tests, operator home skills, or unrelated repo modules were weakened or altered to manufacture green numbers.

### 4A. `apps/web`, `packages/prediction-engine`, `apps/mobile`, `tools`
1. **CPU-Contention Timeouts Resolved in Isolation (`2` files, passed `17/17` isolated):**
   - `apps/web/__tests__/affiliate-structural-separation-guard.test.ts` (`60000ms` timeout during shard `1/4` -> passed `7.98s` isolated).
   - `apps/web/__tests__/ai-control-plane-sealing-guard.test.ts` (`180000ms` timeout during shard `2/4` -> passed `19.33s` isolated).
2. **Killed-Task Mid-Mutation Artifact Resolved in Isolation (`1` file, `28/28` passed isolated):**
   - `packages/prediction-engine/test/causal-engine.mutation-v3.spec.ts` (`2 failed` in shard `2/3` under `T11b` periodic-ID sweep because cancelling an earlier unscoped background Vitest task interrupted `reconciliation/_mutation_sweep_periodic_id.mjs` mid-run and left `if (false) { // MUTANT: an uncovered query is answered anyway }` in `src/causal/periodic-timeseries-id.ts`). After reverting `periodic-timeseries-id.ts`, isolated re-run passed `28/28`.
3. **Local Workstation Drift in `apps/web` (`1` failure):**
   - `apps/web/__tests__/hermes-plugin-universe-suite.test.ts`: when local operator `.hermes/skills` and `.agents/skills` directories exist on disk, asserts legacy install text `hermes skills install NVIDIA/skills/skills/tao-setup` and `86.12/100` in local `tao-setup/SKILL.md`, whereas on this workstation those external home skills were upgraded to `version: "5.5.0-gse"`.
4. **POSIX / Standalone Build Assumptions (`8` failures / exit non-zero):**
   - `apps/mobile/tests/*.test.js` (`7/7` failed: `calibration.test.js`, `client.test.js`, `format-entitlements.test.js`, `offline-queue.test.js`, `purchases.test.js`, `trust.test.js`, `voice.test.js`): require POSIX `/tmp/gsebuild/*.js` emitted by `verify.sh`.
   - `tools/galaxy-proof-mcp` (`tsc --noEmit` exit `2`): standalone tool missing installed `@modelcontextprotocol/sdk` types.

### 4B. Full `epistemic_gate.yml` Python Suite (`37 failed` of `1,579` executed)
1. **Sacred Quality / Margin CRPS Floor `7.0193` (`6` failures, kept untouched):**
   - `tests/ops/test_overnight_w1_to_w11_simulation_battery.py::test_overnight_battery_fast_mode_produces_sealed_w1_10_matrix_and_w11_slate` (`7.0193 <= 7.0063`)
   - `tests/unit/test_wave43_alphaxiv_31papers_ebm_lf_wsp_arithmetic_and_nfl_engine.py::test_wave43_ablation_beats_w42_rlvr_364_and_hygiene` (`7.0193 < 7.0190`)
   - `tests/unit/test_wave44_alphaxiv_28papers_dfl_causal_integrity_and_nfl_engine.py::test_wave44_ablation_beats_w43_rlvr_376_and_hygiene` (`7.0193 < 7.0141`)
   - `tests/unit/test_wave45_alphaxiv_78papers_conformal_copula_and_picks_props_dfs_engine.py::test_wave45_ablation_beats_w44_rlvr_388_and_hygiene` (`7.0193 < 7.0097`)
   - `tests/unit/test_wave46_alphaxiv_66papers_memtx_ci_upa_ledger_picks_7props_dfs.py::test_wave46_ablation_beats_w45_rlvr_400_and_hygiene` (`7.0193 < 7.0078`)
   - `tests/unit/test_wave48_stage0_weather_showdown_and_cold_start_opt.py::test_wave48_ablation_beats_w46_rlvr_412_and_hygiene` (`7.0193 < 7.0063`)
2. **Sacred Permutation / Rademacher Placebo Gate `p <= 0.05` (`3` failures, kept untouched):**
   - `tests/unit/test_wave43_alphaxiv_31papers_ebm_lf_wsp_arithmetic_and_nfl_engine.py::test_wave43_nfl_causal_iwsp_ebm_placebo_quarantine_and_ast` (`beats_null_95pct is False`)
   - `tests/unit/test_wave44_alphaxiv_28papers_dfl_causal_integrity_and_nfl_engine.py::test_wave44_causal_nfl_hold_placebo_baitbench_ast_and_wiring` (`0.06786 <= 0.05`)
   - `tests/unit/test_wave48_stage0_weather_showdown_and_cold_start_opt.py::test_wave48_vault_audit_causal_signals_wf_showdown_martingale_and_wiring` (`0.07186 <= 0.05`)
3. **Sacred Week 9-10 DFS, Stage0 & Dossier Audit Gates (`16` failures, kept untouched):**
   - `tests/test_red_team_7vector_forensic_audit.py`: `test_vector1_web_coach_writeups_and_redline_world_clean_week9` (`assert 28 == 14`), `test_vector2_content_pack_4_lineups_and_json_packets_match_real_dk_csv` (sub-floor trap `'Malik Davis'` in Lineup 1), `test_vector4_top_10_props_match_dossiers_on_disk` (`KeyError: 'Malik Davis'`)
   - `tests/test_week10_360_dfs_and_stage0_gates.py`: `test_slice3_classic_main_and_sun_mon_14core_and_markdown_packet` (`pos_counts['TE'] == 2` vs `1`), `test_week10_classic_cash_medians_and_hold_status` (`munich_ne_det invalid dk_scratch_json_provenance sha256`), `test_week10_dossiers_physical_conservation_and_stage0_qb1_conflict_fail_closed` (`KeyError: 'Tre Harris'`), `test_qb_rush_tds_capped_at_045_in_both_branches` (`0.1 == 2.7`), `test_week10_santa_remediation_invariants_across_all_13_dossiers_and_sims` (`publishAllowed True is False`)
   - `tests/test_week10_impeccable_dfs_hard_gate.py`: `test_week10_sunday_main_slate_artifact` (7 lineups violate late-swap FLEX ordering), `test_week10_sun_mon_expanded_artifact` (2 lineups violate late-swap FLEX ordering)
   - `tests/unit/test_no_fake_projections_or_ir_players.py::TestNoFakeProjectionsOrIRPlayers::test_5_tournament_lineups_obey_max_tes_1_and_honest_cvar` (`322.08` not `< 300.0`)
   - `tests/unit/test_dk_200pt_situational_dfs_and_projection_engine.py::test_200pt_dk_championship_portfolio_and_full_omniverse_suite` (`all_candidate_lineups_salary_cap_and_roster_valid False is True`)
   - `tests/unit/test_packt_17repo_conformal_sports_arrow_and_agent_harness.py::test_end_to_end_packt_95_suite_and_dk_200pt_integration` (`tail_se_reduction_ratio 1.05 > 1.5`)
   - `tests/unit/test_run_0730_cst_fresh_pull_and_email_dispatch.py`: `test_pull_fresh_0730_cst_data_manifest_and_sha256_verification` (`219 == 225`), `test_run_entire_process_from_scratch_on_fresh_data` (`bundle['status'] == 'FAIL'`), `test_compose_and_dispatch_0730_morning_email_and_receipt` (missing `'10/10 PASS'`)
4. **Workstation Skill Count, Retired Ledger Strings, Missing Local Corpus & Packaging (`12` failures):**
   - `tests/e2e/test_tier5_adversarial_plugins_and_guardrails_challenger.py::TestTier5AdversarialTrustGateAndM1Guardrails::test_01_live_repo_passes_trust_gate_with_drew_lock_and_hawkblogger_csv` (`trust-gate.mjs` subprocess 60s timeout during pytest load; verified via direct `node scripts/guardrails/run-all.mjs`)
   - `tests/e2e/test_tier5_adversarial_plugins_and_guardrails_challenger.py::TestTier5AdversarialM8GuardrailsAndPythonLedger::test_04_f18_zero_hybrid_ledger_strings_and_overnight_dry_run_and_seo_lcp` (`verified_47_19_1_present False is True`)
   - `tests/test_week9_forensic_autopsy_fixes.py::test_32_full_stack_performance_and_seo_lcp_19_skills_suite` (`'47-19-1 (+24.92u)'` removed in live ledger updates)
   - `tests/python/test_143_skills_and_agy_plugins.py::test_143_skills_catalog_and_zero_symlinks` & `Test143SkillsAndAgyPlugins::test_01_143_skills_catalog_and_zero_symlinks` (`agy_plugin_skills_total`: `386` on local machine vs hardcoded `383`)
   - `tests/test_dfs_5000_page_corpus_and_7_equations.py::test_python_packaging_pyproject_and_init_files` (`Missing __init__.py in scripts/data` alongside `extract_pfr_2026_player_and_team_xls.py`)
   - `tests/unit/test_deep_read_grok_muse_motif_comp_intel.py::test_receipt_exists_and_all_referenced_paths_resolve` (`Missing Grok/xAI target: data/corpus/research_records.jsonl`)
   - `tests/unit/test_bojieli_ai_agent_book_and_multi_agent_patterns_engine.py::test_end_to_end_two_wave_projections_and_200pt_dfs_workflow` (`full_engine_receipt['status'] == 'FAIL'`)
   - `tests/unit/test_comprehensive_full_stack_and_engine_review.py`: `test_phase_4_best_practices_and_cicd_passes` (`'FAIL' == 'PASS'`), `test_full_review_end_to_end_receipt_and_markdown_report` (`'FAIL' == 'PASS'`)
   - `tests/unit/test_gse_27_skill_unified_execution_and_verification_engine.py`: `test_pillar4_ui_ux_component_and_doop` (`web_component_verified=False, passed=False`), `test_run_all_27_skills_execution_and_verification_persists_receipt` (`all_27_skills_passed False is True`)
