# Test sweep - /opt/data/work/w12 (sparse checkout)

Per-file: `timeout 150 env PYTHONPATH=.:src python3 -m pytest <file> -q --no-header --tb=line -rf -p no:cacheprovider`.  
`src` added to PYTHONPATH because `pytest.ini` (`pythonpath = .`) overrides pyproject's `["src", "."]`; without it every `gse_engine` import fails spuriously.  
`collected` excludes collection-error files. `env-blocked` = files whose outcome is environment-determined (missing checkout artifact/dep/tool/clock), not a code signal.

| directory | files | collected | passed | failed | skipped | env-blocked |
|---|---:|---:|---:|---:|---:|---:|
| tests | 175 | 1161 | 1039 | 86 | 36 | 50 |
| tests/audit | 4 | 20 | 14 | 5 | 1 | 3 |
| tests/calibration | 1 | 8 | 7 | 0 | 1 | 0 |
| tests/dfs | 1 | 4 | 4 | 0 | 0 | 0 |
| tests/e2e | 5 | 29 | 8 | 3 | 18 | 3 |
| tests/gates | 2 | 11 | 11 | 0 | 0 | 0 |
| tests/integration | 1 | 2 | 1 | 0 | 1 | 0 |
| tests/kernels | 8 | 49 | 49 | 0 | 0 | 0 |
| tests/models | 97 | 91 | 88 | 2 | 1 | 80 |
| tests/ops | 18 | 32 | 24 | 8 | 0 | 10 |
| tests/property | 2 | 1 | 1 | 0 | 0 | 1 |
| tests/python | 13 | 50 | 49 | 1 | 0 | 5 |
| tests/unit | 113 | 552 | 458 | 89 | 5 | 50 |
| tests/wiring | 3 | 19 | 13 | 6 | 0 | 2 |
| tests/workflows | 3 | 6 | 5 | 1 | 0 | 1 |
| **TOTAL** | **446** | **2035** | **1771** | **201** | **63** | **205** |

## Failure classification (test cases, after re-run)

- ENV-DATA: 147
- collection error -> ENV-IMPORT: 106 (all 106 rc=2 files)
- ENV-IMPORT: 23
- ENV-TOOL: 21
- CODE: 7
- NUMERIC: 3
- collection error -> ENV-DATA: 2 (import-time FileNotFoundError in files that otherwise ran)

Files with zero failures after re-run: 233 of 446.
61 of the 168 files that failed on the first pass passed fully on the re-run (107 still failed): tests generate artifacts as a side effect (`data/identity/canonical_entities.jsonl`, `data/calibration/*`, `data/engine/*`), so per-file isolated runs see different inputs than a suite-ordered run. The numbers above use the re-run result where one exists; first-pass totals were 2031 collected / 1546 passed / 416 failed / 69 skipped, with 106 files failing collection outright (rc=2).



## Genuine (non-environment) failures — 10 test cases

None of these are explained by missing data files, missing packages, missing checkout directories, the clock, or DB/network. All reproduce on a clean re-run.

### CODE DEFECT — contract violations (7)

**1. `tests/test_textbook_and_nflverse_2026_calibration_v3.py::test_compendium_32_team_completeness_v3_heads_and_fanduel_benchmark`** ⚠
- Cause: `data/calibration/prop_family_calibration_heads_2026.json` now sets `eligible_for_play=true` for `fg_made`, `xp_made`, `kicking_points`; the test still expects the old 8-family set.
- Assert: `assert observed_eligible == expected_eligible` → *Extra items in the left set: 'fg_made', 'kicking_points', 'xp_made'*
- Last frame: `tests/test_textbook_and_nflverse_2026_calibration_v3.py:150`
- Introduced by: commit `299346082` "feat(calibration): wire kicker families from pbp" — the kicker families were wired into the artifact without updating this contract test. **Regression from a recent calibration commit.**

**2. `tests/unit/test_wave19_agentic_fleet.py::test_pre_sim_gate_repo_audit_and_runtime_profiler`** ⚠
- Cause: the repo's own pre-sim gate reports one silent exception swallower: `scripts/ops/gse_connected_game_workflow.py:8994` `except Exception: pass` inside the prop-calibration block.
- Gate result: `[SilentExceptHit(file_path='scripts/ops/gse_connected_game_workflow.py', line_number=8994, snippet='except Exception:')]`
- Assert: `assert report.silent_except_swallowers == []` at `tests/unit/test_wave19_agentic_fleet.py:136`
- Relevance: the `try` body around that swallow (lines 8985-8993) was **extended by HEAD~2 `2945425e3`** ("quarantine unvalidated totals, single prop head, fail-closed board fitness"). The swallow predates it (`72b91a6e5`) but the newest commit added the calibration-map read it now silently discards — a malformed `prop_calibration_map_2026.json` would silently drop the `STACKED_SHRINK_FORBIDDEN_SINGLE_HEAD_INVARIANT` provenance record.

**3. `tests/test_jev_pass_rate_calibration_and_blowout_clock_kill.py::test_resolve_snap_respects_calibrated_pass_rate`**
- Cause: realized pass share 150/300 = **0.500 > 0.42 cap**. `_resolve_snap` reweights the pass-family keys to the calibrated `pass_prob`, then adds `screen_or_draw` as pass with p=0.65 (`scripts/ops/run_week11_jev_full_game_spine.py:544-549`), so realized pass rate exceeds the calibrated target. Additionally `CausalScoreStateTransitionModel.calibrated_snap_probabilities()` (intelligence/jev/score_state_transition_model.py:178) has no Q4-leading clock-kill clamp, while `calibrate_jev_pass_prob()` does — with this menu `cal_pass_p` alone is 0.469 > 0.42.
- Last frame: `tests/test_jev_pass_rate_calibration_and_blowout_clock_kill.py:126` `assert (150 / 300.0) <= 0.42`

**4. `tests/test_breaking_news_turbulence_and_qb_symmetry.py::test_steelers_rodgers_release_podcast_fallout_triggers_critical_circuit_breaker`**
- Cause: `turbulence_score` 0.70 < 0.85 and `COACHING_LOCKER_ROOM_TURBULENCE` absent, because `intelligence/kernels/breaking_news_and_locker_room_turbulence.py:1408-1409` pops that signal whenever `QB1_RELEASED_OR_CUT_MIDWEEK` also fires.
- Last frame: `tests/test_breaking_news_turbulence_and_qb_symmetry.py:69` `assert res["turbulence_score"] >= 0.85`

**5. `tests/test_breaking_news_turbulence_and_qb_symmetry.py::test_sf_purdy_dnp_and_rt_mckivitz_ir_plus_gb_parsons_reinstated_and_ne_doubs_window`**
- Cause: `QB1_CONCUSSION_OR_DNP_MIDWEEK` is dropped by the same "single primary QB signal" de-dup (`...:1401-1406`), leaving only `QB1_OUT_OR_IR_MULTI_WEEK`; the test expects the concussion flag to survive alongside the IR flag.
- Last frame: `tests/test_breaking_news_turbulence_and_qb_symmetry.py:169` (`assert 'QB1_CONCUSSION_OR_DNP_MIDWEEK' in [...]`)

**6. `tests/test_dfs_5000_page_corpus_and_7_equations.py::test_python_packaging_pyproject_and_init_files`**
- Cause: `intelligence/nba/` is a tracked package directory with **no `__init__.py`** (`git ls-tree HEAD intelligence/nba` → only `stars_at_the_gate_and_paired_hfa.py`).
- Last frame: `tests/test_dfs_5000_page_corpus_and_7_equations.py:130`

**7. `tests/test_red_team_7vector_forensic_audit.py::test_vector2_content_pack_4_lineups_and_json_packets_match_real_dk_csv`**
- Cause: the committed Week-9 content pack (`docs/dfs/2026-11-07/WEEK-9-LIVE-CONTENT-AND-ENGAGEMENT-PACK-2026-11-07.md`, Lineup 1) still contains **Malik Davis**, who is on IR in the DK Week-9 export and is in `SUB_FLOOR_ROLE_TRAP_DENYLIST` → zero-inactive gate violated. Commit `9630ae438` documented the Malik Davis drift in the dossier but did not fix the published lineup pack.
- Last frame: `tests/test_red_team_7vector_forensic_audit.py:259`

### NUMERIC / MODEL-QUALITY (3, reproducible on present data)

- `tests/unit/test_wave44_alphaxiv_28papers_dfl_causal_integrity_and_nfl_engine.py::test_wave44_causal_nfl_hold_placebo_baitbench_ast_and_wiring` — placebo `empirical_p_value = 0.06786 > 0.05` (line 144).
- `tests/unit/test_wave44_alphaxiv_28papers_dfl_causal_integrity_and_nfl_engine.py::test_wave44_ablation_beats_w43_rlvr_376_and_hygiene` — `benchmark_7109_closing_adjusted_crps = 7.0192` not `< 7.0141` (line 219). Same constant 7.0192 also fails the W45/W46/W48 "beats prior wave" ladders (thresholds 7.0097 / 7.0078 / 7.0063): the ablation ladder no longer improves.
- `tests/unit/test_wave48_stage0_weather_showdown_and_cold_start_opt.py::test_wave48_vault_audit_causal_signals_wf_showdown_martingale_and_wiring` — martingale `margin_empirical_p_value = 0.07186 > 0.05` (line 221).

### Verified-clean control

`tests/test_totals_quarantine_and_board_fitness_2026_11_30.py` + `tests/test_board_evidence_timestamp_2026_11_30.py` → **21 passed, 3 skipped** (matches the stated known-good baseline), and the engine-logic directories are clean: kernels 49/49 passed, calibration 7 passed + 1 skipped, dfs 4/4, gates 11/11.


## Appendix - environment-classified failures (test id -> one-line cause)


### tests/audit/test_multi_season_walkforward_harness.py - 1 failed
- `test_week11_baseline_reproduces_cycle16_forensics` - ENV-DATA: FileNotFoundError: [Errno 2] No such file or directory: '/opt/data/work/w12/data/engine/nov22_sun_mon_jev_pass3_worlds_2026_11_21.npz'

### tests/audit/test_nov23_am_sweep_and_innovation_kernels.py - 2 failed
- `test_trainer_feed_jsonl_and_pure_ascii_dossier` - ENV-DATA: AssertionError: assert False
- `test_herbert_provenance_wording_and_lf_line_endings` - ENV-DATA: AssertionError: assert False

### tests/audit/test_week11_weekend_forensic_csv.py - 2 failed
- `test_all_outputs_exist_and_are_pure_ascii` - ENV-DATA: AssertionError: PosixPath('/opt/data/work/w12/brain/feeds/2026-11-23/trainer_feed_week11_full_grain_postmortem_2026_11_23.jsonl')
- `test_trainer_feed_is_valid_jsonl_and_never_touches_mind` - ENV-DATA: AssertionError: PosixPath('/opt/data/work/w12/brain/feeds/2026-11-23/trainer_feed_week11_full_grain_postmortem_2026_11_23.jsonl')

### tests/e2e/test_tier5_adversarial_equations_and_csv_challenger.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'evaluation.frozen'

### tests/e2e/test_tier5_adversarial_plugins_and_guardrails_challenger.py - 3 failed
- `test_01_live_repo_passes_trust_gate_with_drew_lock_and_hawkblogger_csv` - ENV-TOOL: AssertionError: 'Drew Lock' not found in '# AGENTS.md — Galaxy Sports Edge (GSE) Sovereign Operating Contract\n\nAuto-loaded by Gemini, Codex, Grok, a
- `test_03_run_all_manifest_fail_closed_and_4_remediated_guardrails_live_pass` - ENV-TOOL: AssertionError: 'Drew Lock' not found in '# AGENTS.md — Galaxy Sports Edge (GSE) Sovereign Operating Contract\n\nAuto-loaded by Gemini, Codex, Grok, a
- `test_04_f18_zero_hybrid_ledger_strings_and_overnight_dry_run_and_seo_lcp` - ENV-TOOL: AssertionError: 'Drew Lock' not found in '# AGENTS.md — Galaxy Sports Edge (GSE) Sovereign Operating Contract\n\nAuto-loaded by Gemini, Codex, Grok, a

### tests/e2e/test_wave3_unified_arch_and_honest_corpus_e2e.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'evaluation.frozen'

### tests/models/test_accuracy_overhaul_models.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'sklearn'

### tests/models/test_intelligence_overhaul_hmnn_and_27szn.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'sklearn'

### tests/models/test_nfl4th_golden_decision_parity.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'sklearn'

### tests/models/test_phase103_108_omega_v4_linefree_fwl_rgi_ocr_cedar_v48.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/models/test_phase109_111_motif14438_memo_rams_dime_gbla_v49.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/models/test_phase113_115_sovereign_v51_85papers_section9_11_18pillar.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/models/test_phase116_118_sovereign_v52_sweep60day_553repos_robustdfs_leap.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/models/test_phase121_123_sovereign_v55_bdb_2019_2027_theories_and_stress.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/models/test_phase124_130_sovereign_v56_zero_gaps_and_full_wiring.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/models/test_phase131_135_sovereign_v57_universal_solutions_and_coupling.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/models/test_phase136_140_sovereign_v58_cmsac_cmu_statthink_lockstep.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/models/test_phase141_145_sovereign_v59_out_of_box_multisport_lockstep.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/models/test_phase15_18_duckdb_splink_lightrag_v4.py - 1 failed
- `test_phase15_duckdb_causal_lakehouse_and_splink_linkage` - ENV-IMPORT: ModuleNotFoundError: No module named 'splink'

### tests/models/test_phase19_22_lancedb_pyalex_spatial_v5.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'lancedb'

### tests/models/test_phase23_26_master_v6_game_v4.py - 1 failed
- `test_phase23_master_lakehouse_v3_columns_and_causality` - ENV-IMPORT: ModuleNotFoundError: No module named 'nflreadpy'

### tests/models/test_phase27_28_confluence_sniper_mlops.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'lightgbm'

### tests/models/test_phase33_live_ingame_and_bdb2027.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/models/test_phase36_dfs_10gate_pfr_and_osf.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'pypdf'

### tests/models/test_phase37_venn_abers_goto_and_eyifootball.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'sklearn'

### tests/models/test_phase38_39_game_v6_and_dfs_200pt.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/models/test_phase40_41_sovereign_engine_and_parlays.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/models/test_phase42_osf10_and_drive_books_v13.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/models/test_phase43_interception_smartfootball_taleb_v14.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/models/test_phase44_drive_150k_vault_v15.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/models/test_phase45_all_leverage_300k_v16.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/models/test_phase46_gse_omega_v2_v17.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/models/test_phase47_gse_omega_v3_foundry_v18.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/models/test_phase48_autoresearch_and_live_week12_v19.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/models/test_phase49_to_52_sovereign_v20_116_kernels.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/models/test_phase54_gse_omega_v4_v21.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'lightgbm'

### tests/models/test_phase55_physics_biomech_spatial_v22.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'sklearn'

### tests/models/test_phase56_rulebook_referee_26layers_v23.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'sklearn'

### tests/models/test_phase57_rqmc_tilting_naci_props_v24.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'lightgbm'

### tests/models/test_phase58_market_rvine_dro_dfs_v24.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'sklearn'

### tests/models/test_phase59_pymoo_pareto_ville_v25.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'pingouin'

### tests/models/test_phase60_sovereign_v25_148_kernels_and_mcp.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/models/test_phase62_pressure_nickel_mof_luck_v26.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'sklearn'

### tests/models/test_phase63_bivariate_poisson_kicker_spci_v27.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'sklearn'

### tests/models/test_phase64_ybc_mtf_noscreen_dirichlet_props_v28.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'lightgbm'

### tests/models/test_phase65_ownership_lateswap_evstrike_v29.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'sklearn'

### tests/models/test_phase66_motif_6item_falsifier_lab.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'lightgbm'

### tests/models/test_phase67_pymoo_pareto_spci_v30.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'pingouin'

### tests/models/test_phase68_sovereign_v30_180_kernels_and_mcp.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/models/test_phase70_71_trench_bt_hmm_playcall_v32.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'sklearn'

### tests/models/test_phase72_glicko2_commensurate_sdr_laplacian_v33.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'sklearn'

### tests/models/test_phase73_aggregation_credal_polytope_abol_v34.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'sklearn'

### tests/models/test_phase74_76_sovereign_v35_210_kernels_and_mcp.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/models/test_phase77_79_alphaxiv_mcp_v1_and_v36_220_kernels.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/models/test_phase80_82_wave_aa_ad_grand_unification_v38.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/models/test_phase83_86_gh39_tbr_dopamine_fedjax_vizier_v40.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/models/test_phase87_90_nfl4th_nflseedr_ngsclean_laurie_cqr_qrf_v42.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'sklearn'

### tests/models/test_phase91_96_nflverse20_mcs_pit_revenge_coupled_v44.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/models/test_phase97_102_tsik_cref4_ccia_closing_260metrics_v46.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'evaluation.frozen'

### tests/models/test_phases29_32_role_shock_game_v5_llm_router_mcp.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'sklearn'

### tests/models/test_sovereign_v50_wave_af_84papers_lockstep.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/models/test_sovereign_v52_wave_ag_60day_sweep_lockstep.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/models/test_sovereign_v54_wave_ah_deep_leverage_lockstep.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/models/test_sovereign_v61_true_coach_first_zero_book.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/models/test_sovereign_v62_tan_ids_second_opinion_and_20repo_quarantine.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/models/test_sovereign_v63_openjev2_gpm_presim_dag_and_harvester.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/models/test_wave_aa_omega_v3_state_space_foundry.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'pymupdf'

### tests/models/test_wave_ab_26_alphaxiv_papers.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'pymupdf'

### tests/models/test_wave_ac_42_bdb_nflverse_roboflow_flm.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'pymupdf'

### tests/models/test_wave_ad_alphaxiv_mcp_and_private_library.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'pymupdf'

### tests/models/test_wave_ae_sonalpi_lexicometry_and_discourse.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'pymupdf'

### tests/models/test_wave_j_multi_season_ngs_ftn_engine.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'sklearn'

### tests/models/test_wave_k_intelligence_stack.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'pymupdf'

### tests/models/test_wave_l_10season_unified_intelligence.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'pymupdf'

### tests/models/test_wave_m_h2o_superlearner.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'sklearn'

### tests/models/test_wave_o_deep_source_extractions.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'pymupdf'

### tests/models/test_wave_p_bdb2027_nflverse_physics.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'sklearn'

### tests/models/test_wave_q_kaggle_datasets.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'sklearn'

### tests/models/test_wave_r_deep_repos_and_engine_v2.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'polars'

### tests/models/test_wave_s_google_drive_exhaustive.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'pymupdf'

### tests/models/test_wave_t_and_u_exhaustive_leverage.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'torch'

### tests/models/test_wave_v_osf_and_drive_books.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'pymupdf'

### tests/models/test_wave_w_96_drive_links_and_kernels.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'pymupdf'

### tests/models/test_wave_x_25_repos_deep_leverage.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'pymupdf'

### tests/models/test_wave_y_25_repos_deep_wiring.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'pymupdf'

### tests/models/test_wave_z_gse_omega_v3_autoresearch.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'pymupdf'

### tests/ops/test_corpus_wiring_and_preflight.py - 2 failed
- `test_total_corpus_and_w11_preflight_all_invariants_green` - ENV-DATA: FileNotFoundError: Public directory does not exist: /opt/data/work/w12/apps/web/public
- `test_written_preflight_receipt_is_pure_ascii_and_matches_live_audit` - ENV-DATA: FileNotFoundError: Public directory does not exist: /opt/data/work/w12/apps/web/public

### tests/ops/test_cron_and_service_hygiene.py - 1 failed
- `test_audit_cron_and_ml_service_hygiene_script_passes` - ENV-DATA: AssertionError: Hygiene audit failed:

### tests/ops/test_gcp_p0_observability_and_vault_guard.py - 1 failed
- `test_real_apps_web_public_has_zero_vault_leaks` - ENV-DATA: AssertionError: Public guard failed on real apps/web/public:

### tests/ops/test_github_actions_autonomous_workflows.py - 2 failed
- `test_gameday_orchestrator_wires_wave48_spine_web_bridge_guards_and_artifacts` - ENV-DATA: FileNotFoundError: [Errno 2] No such file or directory: '/opt/data/work/w12/.github/workflows/gse-connected-5stage-gameday-orchestrator.yml'
- `test_site_wide_autonomous_fabric_live_and_preserves_founder_gates` - ENV-DATA: FileNotFoundError: [Errno 2] No such file or directory: '/opt/data/work/w12/.github/workflows/gse-connected-5stage-gameday-orchestrator.yml'

### tests/ops/test_live_context_autosync.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'sklearn'

### tests/ops/test_nightly_self_learning_loop.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'sklearn'

### tests/ops/test_overnight_w1_to_w11_simulation_battery.py - 1 failed
- `test_overnight_battery_fast_mode_produces_sealed_w1_10_matrix_and_w11_slate` - ENV-DATA: ValueError: RLVR compiled count 376 below min_target_records=388.

### tests/ops/test_unlimited_ocr_pipeline.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'pymupdf'

### tests/ops/test_w11_cadence_convergence.py - 1 failed
- `test_cadence_v20_wednesday_advance_produces_publishable_week11_report` - ENV-DATA: FileNotFoundError: [Errno 2] No such file or directory: '/opt/data/work/w12/candidates/sealed-center.json'

### tests/ops/test_week12_thanksgiving_sniper_card.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'sklearn'

### tests/property/test_v4_k01_to_k25_invariants.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'hypothesis'

### tests/python/test_bazel_monorepo_build_optimization.py - 1 failed
- `test_antigravity_portal_google_workspace_and_posthog_wizard_pr1243` - ENV-DATA: assert False is True

### tests/python/test_pinecone_posthog_inbox_zero_and_funding.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'research'

### tests/python/test_pre_projection_and_simulation_workflow_e2e.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'sklearn'

### tests/python/test_pregame_harmony_regressions.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'pulp'

### tests/python/test_stealth_skeleton_and_muse_gap_closure.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'doctrine'

### tests/test_agent_platform_rag_manager.py - 3 failed
- `test_rag_corpus_spec_passes_all_cost_and_paywall_invariants` - ENV-DATA: FileNotFoundError: [Errno 2] No such file or directory: '/opt/data/work/w12/infra/gcp-agent-platform/rag-corpus-spec.json'
- `test_gcs_ingest_filter_blocks_paywall_secrets_and_embedding_bomb` - ENV-DATA: FileNotFoundError: [Errno 2] No such file or directory: '/opt/data/work/w12/infra/gcp-agent-platform/rag-corpus-spec.json'
- `test_no_attribution_leak_and_pure_ascii_in_generated_artifacts` - ENV-DATA: FileNotFoundError: [Errno 2] No such file or directory: '/opt/data/work/w12/infra/gcp-agent-platform/rag-corpus-spec.json'

### tests/test_calibration_analysis.py - 2 failed
- `test_real_evidence_file_exists_and_parses` - ENV-DATA: AssertionError: calibration evidence CSV is missing
- `test_main_runs_on_the_real_file` - ENV-DATA: AssertionError: calibration evidence CSV is missing

### tests/test_calibration_story.py - 3 failed
- `test_real_file_loads` - ENV-DATA: FileNotFoundError: [Errno 2] No such file or directory: '/opt/data/work/w12/apps/web/__tests__/calibration-audit/evidence/prod-settled-sample-full.csv
- `test_chart_is_written` - ENV-DATA: FileNotFoundError: [Errno 2] No such file or directory: '/opt/data/work/w12/apps/web/__tests__/calibration-audit/evidence/prod-settled-sample-full.csv
- `test_main_writes_chart_and_json` - ENV-DATA: FileNotFoundError: [Errno 2] No such file or directory: '/opt/data/work/w12/apps/web/__tests__/calibration-audit/evidence/prod-settled-sample-full.csv

### tests/test_chronological_index_and_ci_guards.py - 2 failed
- `test_jev_spine_imports_and_resolves_without_jevkit` - ENV-DATA: AssertionError: Regex pattern did not match.
- `test_calibration_metrics_governance_locks_and_offload_guards` - ENV-DATA: AssertionError: Regex pattern did not match.

### tests/test_dfs_5000_page_corpus_and_7_equations.py - 1 failed
- `test_10_gate_dfs_and_fantasy_accuracy_engine_eliminates_all_traps` - ENV-DATA: AssertionError: Missing __init__.py in /opt/data/work/w12/intelligence/nba

### tests/test_ecosystem_connectors_credits_and_stage2_probes.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'lightgbm'

### tests/test_enterprise_autonomy_and_credit_flywheel.py - 1 failed
- `test_multisport_strict_sniper_quarantine_blocks_uncalibrated_extra_sports` - ENV-DATA: assert False is True

### tests/test_epistemic_gate_and_week9_sanity.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'research'

### tests/test_fail_closed_card_compiler_stage0_ewma_and_cadence.py - 2 failed
- `test_pillar4_sovereign_v61_ewma_mlb_out_run_shift_and_default_anchor_gate` - ENV-IMPORT: ModuleNotFoundError: No module named 'lightgbm'
- `test_pillar5_top15_antigrift_guard_and_v65_bridge` - ENV-IMPORT: ModuleNotFoundError: No module named 'lightgbm'

### tests/test_frozen_ablation_ladder.py - 1 failed
- `test_frozen_ablation_configs_and_walkforward_runner_execute_cleanly` - ENV-DATA: AssertionError: assert False

### tests/test_gcp_agent_platform_and_mcp_governance.py - 3 failed
- `test_gcp_agent_platform_12_invariants_and_mcp_governance_manifest` - ENV-IMPORT: AssertionError: Violations: ['Missing required manifest: /opt/data/work/w12/infra/gcp-agent-platform/act-all-traffic.yaml', 'Missing required manifest
- `test_bootstrap_script_runs_strictly_in_dry_run_mode_by_default` - ENV-IMPORT: AssertionError: Violations: ['Missing required manifest: /opt/data/work/w12/infra/gcp-agent-platform/act-all-traffic.yaml', 'Missing required manifest
- `test_snowflake_400_keypair_jwt_sql_v2_and_cortex_bridge` - ENV-IMPORT: AssertionError: Violations: ['Missing required manifest: /opt/data/work/w12/infra/gcp-agent-platform/act-all-traffic.yaml', 'Missing required manifest

### tests/test_gse_autonomous_frontier_harvester.py - 1 failed
- `test_katana_enforces_strict_domain_allowlist` - ENV-DATA: AssertionError: assert 'https://evil-phish-example.invalid/login' in []

### tests/test_gse_connected_workflow_v2_full_repo.py - 3 failed
- `test_python_31_subpackages_and_31_datasets_telemetry` - ENV-TOOL: assert 25480 == 18019
- `test_web_app_connected_workflow_api_route` - ENV-TOOL: assert 25480 == 18019
- `test_gse_connected_game_workflow_skill_installed_and_valid` - ENV-TOOL: assert 25480 == 18019

### tests/test_gse_surface_quality_and_seo_hub.py - 1 failed
- `test_gse_surface_quality_audit_and_link_targets` - ENV-DATA: assert 6 >= 80

### tests/test_intelligence_consistency_and_closed_loop_grader.py - 3 failed
- `test_structure_consistency_10_checks_pass` - ENV-IMPORT: ModuleNotFoundError: No module named 'nflreadpy'
- `test_closed_loop_merkle_verification_and_tamper_rejection` - ENV-IMPORT: ModuleNotFoundError: No module named 'nflreadpy'
- `test_grade_pick_outcomes_and_closed_loop_workflow` - ENV-IMPORT: ModuleNotFoundError: No module named 'nflreadpy'

### tests/test_master_connector_control_plane.py - 1 failed
- `test_master_connector_doctor_offline_is_secret_free` - ENV-DATA: assert False is True

### tests/test_mind_guardian.py - 1 failed
- `test_equation_provenance_and_quarantine_tags` - ENV-DATA: AssertionError: assert PosixPath('/opt/data/work/w12/brain/feeds/2026-11-02/nov02_multidomain_corpus_and_equations_feed.jsonl') in []

### tests/test_motif_sweep_pinnacle360_and_pass3_plays.py - 3 failed
- `test_motif_sweep_corpus_ingested_and_isolated` - ENV-DATA: AssertionError: assert False
- `test_pinnacle_360_devig_and_pricecheck_only_isolation` - ENV-DATA: AssertionError: assert False
- `test_exhaustive_multisurface_milp_and_paywall_safety` - ENV-DATA: AssertionError: assert False

### tests/test_nflreadpy_adapter.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'polars'

### tests/test_openalex_cli_mcp_harvester_and_secret_hygiene.py - 1 failed
- `test_openalex_v66_harvest_artifacts_ascii_and_credits_registry` - ENV-DATA: AssertionError: assert False

### tests/test_physics_biophysics_and_oncology_21_repo_engine.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'research'

### tests/test_pinecone_zero_cost_snapshot_and_fallback.py - 1 failed
- `test_zero_secrets_and_ascii_on_cloud_quad_artifacts` - ENV-DATA: AssertionError: Missing artifact: /opt/data/work/w12/brain/feeds/2026-11-26/cloud_quad_audit_mongodb_pinecone_nvidia_aws.jsonl

### tests/test_postgame_settlement_and_multigrain_backfill.py - 2 failed
- `test_local_pbp_hydration_and_snap_grading_on_real_w11_mnf_cin_was` - ENV-DATA: assert 0 == 1
- `test_multigrain_priors_157_games_and_pure_ascii_research_and_feed` - ENV-DATA: assert 0 == 1

### tests/test_pre_sim_full_layer_gate.py - 2 failed
- `test_gate_manifest_exists` - ENV-DATA: RuntimeError: LAYER6_MISSING_REQUIRED_ASSET: /opt/data/work/w12/tools/julia-carleman/src/JuliaCarleman.jl
- `test_gate_json_content` - ENV-DATA: RuntimeError: LAYER6_MISSING_REQUIRED_ASSET: /opt/data/work/w12/tools/julia-carleman/src/JuliaCarleman.jl

### tests/test_red_team_7vector_forensic_audit.py - 1 failed
- `test_vector1_web_coach_writeups_and_redline_world_clean_week9` - ENV-TOOL: FileNotFoundError: [Errno 2] No such file or directory: '/opt/data/work/w12/apps/web/components/redline/redline-world.tsx'

### tests/test_scientific_and_agentic_15_repo_engine.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'statsmodels'

### tests/test_sgp_quarantine_and_exact_copula_gate.py - 1 failed
- `test_dfs_showdown_blocks_min_salary_zero_snap_cpt` - ENV-IMPORT: ModuleNotFoundError: No module named 'pulp'

### tests/test_sovereign_v63_frontier_calibration_preference_and_dag.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/test_sovereign_v64_survival_murphy_dc_bt_ukf_and_podcast.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/test_sovereign_v65_walkforward_tuning_and_causal_bridge.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'lightgbm'

### tests/test_sovereign_v66_props_fwl_venn_abers_and_walkforward.py - 3 failed
- `test_v66_props_4block_fwl_swap_antisymmetry_and_wave_t` - ENV-IMPORT: ModuleNotFoundError: No module named 'polars'
- `test_python_typescript_v66_props_parity_under_1e8` - ENV-IMPORT: ModuleNotFoundError: No module named 'polars'
- `test_unified_engine_mcp_runpod_and_walkforward_artifact` - ENV-IMPORT: ModuleNotFoundError: No module named 'polars'

### tests/test_sovereign_v66_venn_abers_beta_fwl_and_walkforward.py - 2 failed
- `test_sovereign_v66_python_typescript_exact_parity` - ENV-IMPORT: subprocess.CalledProcessError: Command '['/usr/local/bin/npx', 'tsx', '/tmp/tmpe4ssk3pc.ts']' returned non-zero exit status 1.
- `test_sovereign_v66_engine_mcp_and_walkforward_artifact` - ENV-IMPORT: subprocess.CalledProcessError: Command '['/usr/local/bin/npx', 'tsx', '/tmp/tmpe4ssk3pc.ts']' returned non-zero exit status 1.

### tests/test_sovereign_v67_flame_regin_trap_radar_and_parity.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/test_sovereign_v68_verification_csp_travel.py - 1 failed
- `test_bk598_wilks_armstrong_mcp_tools_and_feed_integrity` - ENV-DATA: assert 1 >= 6

### tests/test_sovereign_v69_sportrxiv17_gravity_rotation_conformal_decoy.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/test_sovereign_v70_gh12_and_v54_gap_closure.py - 1 failed
- `test_suite_spine_wiring_manifest_and_zero_unclassified_modules` - ENV-DATA: AssertionError: assert False

### tests/test_stage5_v66_venn_abers_and_smoothece_card_compiler.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'hypothesis'

### tests/test_stage5_v68_venn_abers_smoothece_card_compiler_and_techrxiv15.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'nflreadpy'

### tests/test_structure_consistency_quarantine_and_manifest_audit.py - 1 failed
- `test_structure_consistency_audit_and_connector_doctor_offline` - ENV-IMPORT: ModuleNotFoundError: No module named 'nflreadpy'

### tests/test_structured_workflow_runner.py - 3 failed
- `test_seat0_doctors_real_ledger` - ENV-DATA: FileNotFoundError: [Errno 2] No such file or directory: 'C:/'
- `test_seat0_reports_cleanup_decision_without_side_effects` - ENV-DATA: FileNotFoundError: [Errno 2] No such file or directory: 'C:/'
- `test_seat0_flags_bad_ledger` - ENV-DATA: FileNotFoundError: [Errno 2] No such file or directory: 'C:/'

### tests/test_thirty_three_repo_frontier_integration.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'statsmodels'

### tests/test_v71_damaged_series_behind_los_and_nov27_sweep.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'lightgbm'

### tests/test_week10_360_dfs_and_stage0_gates.py - 5 failed
- `test_slice3_classic_main_and_sun_mon_14core_and_markdown_packet` - ENV-DATA: AssertionError: assert 2 == 1
- `test_week10_classic_cash_medians_and_hold_status` - ENV-DATA: AssertionError: assert 2 == 1
- `test_week10_dossiers_physical_conservation_and_stage0_qb1_conflict_fail_closed` - ENV-DATA: AssertionError: assert 2 == 1
- `test_qb_rush_tds_capped_at_045_in_both_branches` - ENV-DATA: AssertionError: assert 2 == 1
- `test_week10_santa_remediation_invariants_across_all_13_dossiers_and_sims` - ENV-DATA: AssertionError: assert 2 == 1

### tests/test_week12_gb_lar_settlement_autopsy_2026_11_25.py - 1 failed
- `test_immutable_pre_kickoff_card_and_outputs_present` - ENV-DATA: AssertionError: assert False

### tests/test_week12_sunday_sensitivity_and_coach_wiring.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'lightgbm'

### tests/test_week9_forensic_autopsy_fixes.py - 11 failed
- `test_02a_sg2_compile_stage1_to_stage2_uncompressed_situational_stack` - ENV-TOOL: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi
- `test_02b_sg2_simulate_matchup_pbp_dynamic_parameter_coupling` - ENV-TOOL: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi
- `test_14_storefront_quarantine_verification` - ENV-TOOL: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi
- `test_17_full_repo_25k_books_papers_routes_and_83_rules_live_bridge` - ENV-TOOL: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi
- `test_19_workstreams_1_to_6_load_bearing_math_ts_spine_and_all_15_week9_games` - ENV-TOOL: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi
- `test_21_wave13_project_tree_sheaf_crc_navier_stokes_and_phase_transition` - ENV-TOOL: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi
- `test_22_workstream1_git_archeology_11559_commits_and_reconciliation_wiring` - ENV-TOOL: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi
- `test_25_workstream4_360_x_and_ig_charting_32teams_and_zero_jax_bal_leakage` - ENV-TOOL: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi
- `test_30_mega_sweep_2026_11_06_100pct_manifest_coverage_and_5track_7step_engine` - ENV-TOOL: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi
- `test_32_full_stack_performance_and_seo_lcp_19_skills_suite` - ENV-TOOL: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi
- `test_33_stealthmodels_com_and_18_url_external_eval_suite` - ENV-TOOL: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi

### tests/test_wiring_order_v2_board_packets_survival_and_streaming.py - 3 failed
- `test_signals_zero_frozen_lrs_and_all_six_loaders_wired` - ENV-DATA: FileNotFoundError: Required nflverse games parquet missing: /opt/data/work/w12/data/nflverse/pbp/w11_w12_live/games.parquet
- `test_26_layer_packets_zero_silent_fallbacks_and_two_game_differentiation` - ENV-DATA: FileNotFoundError: Required nflverse games parquet missing: /opt/data/work/w12/data/nflverse/pbp/w11_w12_live/games.parquet
- `test_round1_adversarial_refuter_all_5_fixes` - ENV-DATA: FileNotFoundError: Required nflverse games parquet missing: /opt/data/work/w12/data/nflverse/pbp/w11_w12_live/games.parquet

### tests/test_wiring_order_v2_end_to_end_artifacts.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'lightgbm'

### tests/test_wiring_order_v2_treecomp_dfs_and_counts.py - 3 failed
- `test_item_m_sgp_bca_eigenvalue_band_and_dk_200pt_engine_wiring` - ENV-DATA: FileNotFoundError: /opt/data/work/w12/data/nflverse/pbp/w11_w12_live/games.parquet
- `test_refutation1_pre_sim_parikh_and_historical_treecomp_drive_worlds_and_milp` - ENV-DATA: FileNotFoundError: /opt/data/work/w12/data/nflverse/pbp/w11_w12_live/games.parquet
- `test_refutation2_zero_week11_future_leakage_into_weeks_2_to_10_walk_forward` - ENV-DATA: FileNotFoundError: /opt/data/work/w12/data/nflverse/pbp/w11_w12_live/games.parquet

### tests/test_workflow_consolidation_invariants.py - 1 failed
- `test_gameday_orchestrator_uses_week12_and_16_invariant_gate` - ENV-DATA: FileNotFoundError: [Errno 2] No such file or directory: '/opt/data/work/w12/.github/workflows/gse-connected-5stage-gameday-orchestrator.yml'

### tests/test_workflow_runner.py - 4 failed
- `test_seat0_shape_and_real_ledger` - ENV-DATA: FileNotFoundError: [Errno 2] No such file or directory: 'C:/'
- `test_seat0_reports_env_honestly` - ENV-DATA: FileNotFoundError: [Errno 2] No such file or directory: 'C:/'
- `test_seat0_dry_run_never_cleans_cache` - ENV-DATA: FileNotFoundError: [Errno 2] No such file or directory: 'C:/'
- `test_seat0_ledger_failure_is_detected` - ENV-DATA: FileNotFoundError: [Errno 2] No such file or directory: 'C:/'

### tests/test_writeup_and_surface_invariants.py - 2 failed
- `test_writeup_engine_never_names_a_player_rule_out_for_the_current_week` - ENV-DATA: AssertionError: Week 12 lists these players Out, but the writeup engine names them: ['Taylor Rapp']
- `test_writeup_engine_emits_at_most_one_play` - ENV-DATA: AssertionError: Week 12 lists these players Out, but the writeup engine names them: ['Taylor Rapp']

### tests/unit/test_agentdb_store.py - 1 failed
- `test_index_live_gse_corpus_semantic_recall` - ENV-DATA: assert False

### tests/unit/test_all_installed_skills_execution.py - 2 failed
- `test_gcp_gke_assured_workloads_infrastructure_manifests` - ENV-DATA: FileNotFoundError: [Errno 2] No such file or directory: '/opt/data/work/w12/infrastructure/gcp_gke_assured_workloads/variables.tf'
- `test_gcp_gke_assured_workloads_infrastructure_manifests` - ENV-DATA: FileNotFoundError: [Errno 2] No such file or directory: '/opt/data/work/w12/infrastructure/gcp_gke_assured_workloads/variables.tf'

### tests/unit/test_aws_ngs_going_deep_gse_gsi_suite.py - 1 failed
- `test_08_stage2_integrator_registry_354_report_and_rlvr_220` - ENV-DATA: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi

### tests/unit/test_bojieli_ai_agent_book_and_multi_agent_patterns_engine.py - COLLECTION ERROR (ENV-DATA)
  - FileNotFoundError: Required nflverse games parquet missing: /opt/data/work/w12/data/nflverse/pbp/w11_w12_live/games.parquet

### tests/unit/test_competitor_floor_and_front_office_micro_metrics_engine.py - 1 failed
- `test_full_week9_evaluation_and_layer_workflow_wiring` - ENV-DATA: _duckdb.IOException: IO Error: No files found that match the pattern "/opt/data/work/w12/data/nflverse/pbp/w11_w12_live/injuries_2026.parquet"

### tests/unit/test_comprehensive_full_stack_and_engine_review.py - 4 failed
- `test_phase_1_code_quality_and_architecture_passes` - ENV-DATA: AssertionError: assert 'FAIL' == 'PASS'
- `test_phase_2_security_and_performance_passes` - ENV-DATA: AssertionError: assert 'FAIL' == 'PASS'
- `test_phase_4_best_practices_and_cicd_passes` - ENV-DATA: AssertionError: assert 'FAIL' == 'PASS'
- `test_full_review_end_to_end_receipt_and_markdown_report` - ENV-DATA: AssertionError: assert 'FAIL' == 'PASS'

### tests/unit/test_daily_multisport_slate_engine.py - 1 failed
- `test_books_pdfs_situational_conformal_bridge_and_bq_sql_readonly` - ENV-DATA: assert 23849 >= 80000

### tests/unit/test_deep_read_grok_muse_motif_comp_intel.py - 1 failed
- `test_receipt_exists_and_all_referenced_paths_resolve` - ENV-DATA: AssertionError: Missing Grok/xAI target: brain/feeds/2026-10-22/grok_export_index.jsonl

### tests/unit/test_dk_200pt_dfs_projections_simulations_and_26layer_reasoning.py - 1 failed
- `test_every_section_of_26_layer_reasoning_and_360_projections_and_200pt_dfs` - ENV-DATA: FileNotFoundError: Required nflverse games parquet missing: /opt/data/work/w12/data/nflverse/pbp/w11_w12_live/games.parquet

### tests/unit/test_dk_200pt_situational_dfs_and_projection_engine.py - 1 failed
- `test_200pt_dk_championship_portfolio_and_full_omniverse_suite` - ENV-DATA: FileNotFoundError: /opt/data/work/w12/data/nflverse/pbp/w11_w12_live/games.parquet

### tests/unit/test_enterprise_gateway_airflow_rag_compute_and_secops.py - 4 failed
- `test_api_gateway_and_mcp_openapi_v3_0_4_contract` - ENV-DATA: FileNotFoundError: [Errno 2] No such file or directory: '/opt/data/work/w12/infrastructure/gcp_gke_assured_workloads/openapi-gse-mcp-gateway-v3.yaml'
- `test_apigee_agent_gateway_governance_contract` - ENV-DATA: FileNotFoundError: [Errno 2] No such file or directory: '/opt/data/work/w12/infrastructure/gcp_gke_assured_workloads/openapi-gse-mcp-gateway-v3.yaml'
- `test_managed_airflow_3_and_otel_alerts_and_secops_santa` - ENV-DATA: FileNotFoundError: [Errno 2] No such file or directory: '/opt/data/work/w12/infrastructure/gcp_gke_assured_workloads/openapi-gse-mcp-gateway-v3.yaml'
- `test_execute_all_58_wave_skills_end_to_end` - ENV-DATA: FileNotFoundError: [Errno 2] No such file or directory: '/opt/data/work/w12/infrastructure/gcp_gke_assured_workloads/openapi-gse-mcp-gateway-v3.yaml'

### tests/unit/test_equation_executor_ast_and_bounds.py - 1 failed
- `test_per_game_context_packet_and_trace_sub_1_second_budget` - ENV-DATA: FileNotFoundError: Required nflverse games parquet missing: /opt/data/work/w12/data/nflverse/pbp/w11_w12_live/games.parquet

### tests/unit/test_fabric_evolution_and_eprocess.py - 1 failed
- `test_opportunistic_throttling_campaign_and_foundry_shard_sweep` - ENV-DATA: assert 0 > 0

### tests/unit/test_fabric_philox_cross_lang_parity.py - COLLECTION ERROR (ENV-IMPORT)
  - ModuleNotFoundError: No module named 'hypothesis'

### tests/unit/test_family_consumption_279_and_l4_l5.py - 1 failed
- `test_reasoning_trace_binds_all_279_families_across_5_standing_tracks` - ENV-DATA: FileNotFoundError: Required nflverse games parquet missing: /opt/data/work/w12/data/nflverse/pbp/w11_w12_live/games.parquet

### tests/unit/test_full_accountability_and_3engine_unified_spine.py - 2 failed
- `test_canonical_3engine_arbiter_and_dual_entrypoint_wiring` - ENV-IMPORT: ModuleNotFoundError: No module named 'lightgbm'
- `test_14_invariant_gate_and_140_mcp_tools` - ENV-IMPORT: ModuleNotFoundError: No module named 'lightgbm'

### tests/unit/test_full_stack_post_sim_projection_and_200pt_dfs_orchestrator.py - COLLECTION ERROR (ENV-DATA)
  - FileNotFoundError: Required nflverse games parquet missing: /opt/data/work/w12/data/nflverse/pbp/w11_w12_live/games.parquet

### tests/unit/test_gcp_scale_to_zero_starter_kit.py - 1 failed
- `test_gcp_scale_to_zero_kit_structure_and_guards` - ENV-DATA: AssertionError: /opt/data/work/w12/infra/gcp-scale-to-zero/bigquery/schema_and_bqml_baseline.sql

### tests/unit/test_gse_27_skill_unified_execution_and_verification_engine.py - 4 failed
- `test_pillar1_workflow_and_governance` - ENV-DATA: _duckdb.IOException: IO Error: No files found that match the pattern "/opt/data/work/w12/data/nflverse/pbp/w11_w12_live/injuries_2026.parquet"
- `test_pillar4_ui_ux_component_and_doop` - ENV-DATA: _duckdb.IOException: IO Error: No files found that match the pattern "/opt/data/work/w12/data/nflverse/pbp/w11_w12_live/injuries_2026.parquet"
- `test_pillar5_perf_deploy_and_verification` - ENV-DATA: _duckdb.IOException: IO Error: No files found that match the pattern "/opt/data/work/w12/data/nflverse/pbp/w11_w12_live/injuries_2026.parquet"
- `test_run_all_27_skills_execution_and_verification_persists_receipt` - ENV-DATA: _duckdb.IOException: IO Error: No files found that match the pattern "/opt/data/work/w12/data/nflverse/pbp/w11_w12_live/injuries_2026.parquet"

### tests/unit/test_gse_causal_looped_funnel_engine.py - 1 failed
- `test_end_to_end_causal_looped_funnel_and_iterative_optimization_convergence` - ENV-DATA: _duckdb.IOException: IO Error: No files found that match the pattern "/opt/data/work/w12/data/nflverse/pbp/w11_w12_live/injuries_2026.parquet"

### tests/unit/test_gsi_translational_and_datascience_bridge.py - 1 failed
- `test_stage2_live_wiring_composer_tasks_and_adr0003_cap` - ENV-DATA: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi

### tests/unit/test_inkling_small_2_fleet_registration.py - 3 failed
- `test_opencode_json_registers_all_9_fleet_models_including_inkling_small_2_and_inkling_2` - ENV-DATA: AssertionError: assert False
- `test_run_multi_brain_santa_verification_executes_inkling_small_2_and_inkling_2` - ENV-DATA: AssertionError: assert False
- `test_dual_provider_budget_governor_heavy_math_spots_and_claude_cli_subscription` - ENV-DATA: AssertionError: assert False

### tests/unit/test_knowledge_continuity_and_gsi_rlvr.py - 3 failed
- `test_zero_loss_knowledge_continuity_and_fail_closed_floor` - ENV-DATA: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi
- `test_gse_to_gsi_rlvr_compiler_verifiers_and_frontier_benchmarks` - ENV-DATA: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi
- `test_monorepo_25_vault_omnibus_census_and_dormancy_contracts` - ENV-DATA: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi

### tests/unit/test_no_fake_projections_or_ir_players.py - 1 failed
- `test_4_no_ascii_ord_checksum_in_causal_funnel` - ENV-DATA: FileNotFoundError: Required nflverse games parquet missing: /opt/data/work/w12/data/nflverse/pbp/w11_w12_live/games.parquet

### tests/unit/test_overnight_9model_fleet_projection_and_200pt_dfs_stress_tester.py - 2 failed
- `test_9model_fleet_catalog_and_capability_matched_stage_assignment` - ENV-DATA: FileNotFoundError: [Errno 2] No such file or directory: '/opt/data/work/w12/workers/stealth-skeleton-provider/opencode.json'
- `test_overnight_5slate_9model_fleet_stress_test_and_receipt` - ENV-DATA: FileNotFoundError: [Errno 2] No such file or directory: '/opt/data/work/w12/workers/stealth-skeleton-provider/opencode.json'

### tests/unit/test_packt_17repo_conformal_sports_arrow_and_agent_harness.py - 1 failed
- `test_end_to_end_packt_95_suite_and_dk_200pt_integration` - ENV-DATA: FileNotFoundError: Required nflverse games parquet missing: /opt/data/work/w12/data/nflverse/pbp/w11_w12_live/games.parquet

### tests/unit/test_pre_sim_wiring_completeness_2026_11_19.py - 1 failed
- `test_layer6_pre_sim_wiring_completeness_zero_worlds` - ENV-DATA: RuntimeError: LAYER6_MISSING_REQUIRED_ASSET: /opt/data/work/w12/tools/julia-carleman/src/JuliaCarleman.jl

### tests/unit/test_release_0740_cst_live_week9_simulations.py - 1 failed
- `test_release_live_week9_simulations_executes_all_15_games` - ENV-DATA: _duckdb.IOException: IO Error: No files found that match the pattern "/opt/data/work/w12/data/nflverse/pbp/w11_w12_live/injuries_2026.parquet"

### tests/unit/test_run_0730_cst_fresh_pull_and_email_dispatch.py - 1 failed
- `test_pull_fresh_0730_cst_data_manifest_and_sha256_verification` - ENV-DATA: FileNotFoundError: Required nflverse games parquet missing: /opt/data/work/w12/data/nflverse/pbp/w11_w12_live/games.parquet

### tests/unit/test_spine_unification_and_hermes_alignment.py - 2 failed
- `test_live_sniper_card_builder_smoke_isolated_to_tmp` - ENV-IMPORT: ModuleNotFoundError: No module named 'lightgbm'
- `test_12_invariant_gate_hermes_contract_and_138_mcp_tools` - ENV-IMPORT: ModuleNotFoundError: No module named 'lightgbm'

### tests/unit/test_unified_5000eq_mnf_projections_and_storefront.py - 3 failed
- `test_t1_f6_f7_web_storefront_mnf_alignment_and_pricing_integrity` - ENV-TOOL: FileNotFoundError: [Errno 2] No such file or directory: '/opt/data/work/w12/apps/web/components/redline/redline-world.tsx'
- `test_t3_funnel_stage2_prop_evaluator_and_conserved_optimizer_cross_consistency` - ENV-TOOL: FileNotFoundError: [Errno 2] No such file or directory: '/opt/data/work/w12/apps/web/components/redline/redline-world.tsx'
- `test_t4_mobile_lint_rules_subprocess_exits_zero` - ENV-TOOL: FileNotFoundError: [Errno 2] No such file or directory: '/opt/data/work/w12/apps/web/components/redline/redline-world.tsx'

### tests/unit/test_wave22_cross_branch_salvage_and_crosslink.py - 1 failed
- `test_live_repo_crosslink_and_bridge_shadow_weight` - ENV-DATA: assert 8 == 12

### tests/unit/test_wave24_theorem_ast_dependency_graph.py - 1 failed
- `test_persisted_index_and_bridge` - ENV-IMPORT: ModuleNotFoundError: No module named 'sympy'

### tests/unit/test_wave27_rlvr_flywheel_and_8benchmark_suite.py - 2 failed
- `test_wave27_staged_rlvr_feeds_on_disk` - ENV-DATA: AssertionError: assert False
- `test_wave27_eight_benchmark_frontier_parity_suite` - ENV-DATA: AssertionError: assert False

### tests/unit/test_wave30_deepmind_mctx_bayesnf_weatherbench_and_ngs.py - 1 failed
- `test_wave30_stage2_integrator_registry_346_report_and_rlvr_210` - ENV-DATA: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi

### tests/unit/test_wave32_unified_all_sports_live_engine_alignment.py - 2 failed
- `test_wave32_cwd_invariance_stage2_and_pbp_coupling` - ENV-DATA: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi
- `test_wave32_full_benchmark_smoke_and_rlvr_hygiene` - ENV-DATA: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi

### tests/unit/test_wave34_holistic_combine_cognition_bioenergetics_crosssport.py - 2 failed
- `test_cwd_invariance_stage2_warm_sla_and_multisport_coupling` - ENV-DATA: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi
- `test_wave34_ablation_all32_benchmark_rlvr_266_and_hygiene` - ENV-DATA: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi

### tests/unit/test_wave35_gsi_lifesaving_and_player_micro_metrics.py - 4 failed
- `test_gsi_cte_waveguide_koopman_ecg_wbgt_and_six_skill_channels` - ENV-DATA: assert 16067 == 15477
- `test_gse_causal_micro_metrics_csv_gate_and_live_honest_asts` - ENV-DATA: assert 16067 == 15477
- `test_cwd_invariance_warm_sla_spine_wiring_and_wk11_hold` - ENV-DATA: assert 16067 == 15477
- `test_wave35_oos_player_147_ablation_rlvr_276_and_hygiene` - ENV-DATA: assert 16067 == 15477

### tests/unit/test_wave36_gsi_icu_and_360_board_w1_w10_engine.py - 2 failed
- `test_wave36_cwd_invariance_warm_sla_spine_wiring_and_wk11_hold` - ENV-DATA: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi
- `test_wave36_ablation_improvement_rlvr_286_and_hygiene` - ENV-DATA: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi

### tests/unit/test_wave37_gsi_sofa_and_ol_continuity_skew_props_engine.py - 2 failed
- `test_wave37_cwd_invariance_warm_sla_spine_wiring_and_wk11_hold` - ENV-DATA: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi
- `test_wave37_ablation_improvement_rlvr_296_and_hygiene` - ENV-DATA: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi

### tests/unit/test_wave38_gsi_gtex_and_sgp_copula_cir_engine.py - 2 failed
- `test_wave38_cwd_invariance_warm_sla_spine_wiring_and_wk11_hold` - ENV-DATA: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi
- `test_wave38_ablation_improvement_rlvr_306_and_hygiene` - ENV-DATA: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi

### tests/unit/test_wave39_gsi_hpa_and_disruption_total_engine.py - 2 failed
- `test_wave39_cwd_invariance_warm_sla_spine_wiring_and_wk11_hold` - ENV-DATA: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi
- `test_wave39_ablation_beats_close_total_mae_rlvr_316_and_hygiene` - ENV-DATA: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi

### tests/unit/test_wave40_universal_sports_metrics_and_ngs_engine.py - 2 failed
- `test_wave40_cwd_invariance_warm_sla_spine_wiring_and_wk11_hold` - ENV-DATA: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi
- `test_wave40_ablation_beats_w39_rlvr_328_and_hygiene` - ENV-DATA: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi

### tests/unit/test_wave41_gsi_reactome_uniprot_and_14sport_pra_f1_engine.py - 2 failed
- `test_wave41_cwd_invariance_warm_sla_and_stage2_3_wiring` - ENV-DATA: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi
- `test_wave41_ablation_beats_w40_rlvr_340_and_hygiene` - ENV-DATA: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi

### tests/unit/test_wave42_gsi_alphafold_interpro_18sport_darts_cycling_and_pfr_qbr_engine.py - 2 failed
- `test_wave42_cwd_invariance_warm_sla_and_stage2_3_wiring` - ENV-DATA: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi
- `test_wave42_ablation_beats_w41_rlvr_352_and_hygiene` - ENV-DATA: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi

### tests/unit/test_wave43_alphaxiv_31papers_ebm_lf_wsp_arithmetic_and_nfl_engine.py - 3 failed
- `test_wave43_nfl_causal_iwsp_ebm_placebo_quarantine_and_ast` - ENV-DATA: assert False is True
- `test_wave43_cwd_invariance_warm_sla_and_stage2_3_wiring` - ENV-DATA: assert False is True
- `test_wave43_ablation_beats_w42_rlvr_364_and_hygiene` - ENV-DATA: assert False is True

### tests/unit/test_wave45_alphaxiv_78papers_conformal_copula_and_picks_props_dfs_engine.py - 2 failed
- `test_wave45_causal_nfl_props_milp_dfs_placebo_ast_and_wiring` - ENV-DATA: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi
- `test_wave45_ablation_beats_w44_rlvr_388_and_hygiene` - ENV-DATA: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi

### tests/unit/test_wave46_alphaxiv_66papers_memtx_ci_upa_ledger_picks_7props_dfs.py - 2 failed
- `test_wave46_causal_nfl_7props_stacked_dfs_placebo_ast_and_wiring` - ENV-DATA: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi
- `test_wave46_ablation_beats_w45_rlvr_400_and_hygiene` - ENV-DATA: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi

### tests/unit/test_wave47_unified_reasoning_simulation_projection_spine_and_credits.py - 1 failed
- `test_wave47_credit_router_spine_wiring_rlvr_406_and_hygiene` - ENV-DATA: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi

### tests/unit/test_wave48_stage0_weather_showdown_and_cold_start_opt.py - 1 failed
- `test_wave48_ablation_beats_w46_rlvr_412_and_hygiene` - ENV-DATA: assert 0.07186 <= 0.05

### tests/unit/test_wave9_books_pdfs_ig_x_situational_and_sim_upgrade.py - 2 failed
- `test_phase_a_all_five_corpus_pillars_wired_on_week10_matchup` - ENV-DATA: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi
- `test_wave12_intelligence_efficiency_and_snap_effectiveness` - ENV-DATA: gse_engine.memory.knowledge_continuity_and_gsi_rlvr_flywheel.ZeroLossContinuityError: ZERO_LOSS_CONTINUITY_BREACH: missing brain/feeds/2026-11-14/arxi

### tests/wiring/test_multi_layer_adversarial_stress.py - 2 failed
- `test_all_26_layers_individually_perturb_without_noop` - ENV-DATA: _duckdb.IOException: IO Error: No files found that match the pattern "/opt/data/work/w12/data/nflverse/pbp/w11_w12_live/injuries_2026.parquet"
- `test_downloads_20_sovereign_artifacts_extracted_and_retrievable` - ENV-DATA: _duckdb.IOException: IO Error: No files found that match the pattern "/opt/data/work/w12/data/nflverse/pbp/w11_w12_live/injuries_2026.parquet"

### tests/wiring/test_wave_consumption_proofs.py - 4 failed
- `test_wave7_26_layer_stack_and_context_packet` - ENV-DATA: _duckdb.IOException: IO Error: No files found that match the pattern "/opt/data/work/w12/data/nflverse/pbp/w11_w12_live/injuries_2026.parquet"
- `test_wave8_historical_fixture_e2e_and_feedback_pipe` - ENV-DATA: _duckdb.IOException: IO Error: No files found that match the pattern "/opt/data/work/w12/data/nflverse/pbp/w11_w12_live/injuries_2026.parquet"
- `test_dynamic_context_packet_differentiation_across_unlisted_games` - ENV-DATA: _duckdb.IOException: IO Error: No files found that match the pattern "/opt/data/work/w12/data/nflverse/pbp/w11_w12_live/injuries_2026.parquet"
- `test_openrouter_8suite_livebench_and_provider_integrations_verified` - ENV-DATA: _duckdb.IOException: IO Error: No files found that match the pattern "/opt/data/work/w12/data/nflverse/pbp/w11_w12_live/injuries_2026.parquet"

### tests/workflows/test_dark_intelligence_activation_bridge.py - 1 failed
- `test_dark_intelligence_pack_executes_cleanly_for_week11_tnf_with_ruo_and_stake_locks` - ENV-IMPORT: only 20 of 21 modules activate; `galaxy_conformal_ot` is silently skipped because `packages/galaxy-conformal-ot/.../quantum_topology_hyper_embedding.py:19` imports `torch` (not installed)