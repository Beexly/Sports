# Graph Report - calibration  (2026-11-29)

## Corpus Check
- 12 files · ~19,896 words
- Verdict: corpus is large enough that graph structure adds value.

## Summary
- 211 nodes · 438 edges · 10 communities (9 shown, 1 thin omitted)
- Extraction: 100% EXTRACTED · 0% INFERRED · 0% AMBIGUOUS · INFERRED: 2 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `887351cc`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- calibrate_360_prop_families_walkforward.py
- json
- evaluate_streams_15p_to_15x_joint_ablation.py
- numpy
- train_multisport_nhl_nba_walkforward.py
- first-100-settled-brier.mjs
- train_market_specific_calibration_heads.py
- run_referee_and_rest_walkforward_experiments.py
- pandas

## God Nodes (most connected - your core abstractions)
1. `_walkforward_family()` - 14 edges
2. `validate_on_real_fanduel_and_2026_vegas()` - 13 edges
3. `run_experiments()` - 13 edges
4. `main()` - 10 edges
5. `run_all_ablations()` - 10 edges
6. `run_chronos2_games_forecast()` - 9 edges
7. `run_walkforward_prop_calibration()` - 9 edges
8. `_extract_family_tables()` - 8 edges
9. `calibrate_prop_probability()` - 8 edges
10. `run_walkforward_nhl_and_nba_calibration()` - 8 edges

## Surprising Connections (you probably didn't know these)
- `_norm_cdf()` --calls--> `math`  [EXTRACTED]
  scripts/calibration/benchmark_chronos2_tabpfn_oos.py →   _Bridges community 3 → community 4_
- `build_causal_game_frame()` --calls--> `json`  [EXTRACTED]
  scripts/calibration/benchmark_chronos2_tabpfn_oos.py →   _Bridges community 3 → community 1_
- `build_causal_game_frame()` --calls--> `pandas`  [EXTRACTED]
  scripts/calibration/benchmark_chronos2_tabpfn_oos.py →   _Bridges community 3 → community 8_
- `_logit()` --calls--> `math`  [EXTRACTED]
  scripts/calibration/calibrate_360_prop_families_walkforward.py →   _Bridges community 0 → community 4_
- `_market_centered_bounds()` --calls--> `numpy`  [EXTRACTED]
  scripts/calibration/calibrate_360_prop_families_walkforward.py →   _Bridges community 0 → community 3_

## Import Cycles
- None detected.

## Communities (10 total, 1 thin omitted)

### Community 0 - "calibrate_360_prop_families_walkforward.py"
Cohesion: 0.11
Nodes (16): _american_to_implied(), _build_pregame_team_context(), calibrate_prop_probability(), canonicalize_prop_family(), _compute_textbook_family_prob(), _devig_fair_over(), _ewma(), _extract_family_tables() (+8 more)

### Community 1 - "json"
Cohesion: 0.11
Nodes (7): main(), build_kernel_registry(), evaluate_jev_score_state_oos(), run_ablation(), main(), main(), main()

### Community 2 - "evaluate_streams_15p_to_15x_joint_ablation.py"
Cohesion: 0.10
Nodes (5): _american_to_decimal(), _american_to_implied(), _devig_home_prob(), extract_causal_game_feature_matrix(), run_joint_ablation_and_collinearity_audit()

### Community 3 - "numpy"
Cohesion: 0.17
Nodes (10): _american_to_prob(), build_causal_game_frame(), _ece_10bin(), _eval_binary_metrics(), _logit(), main(), _norm_cdf(), run_chronos2_games_forecast() (+2 more)

### Community 4 - "train_multisport_nhl_nba_walkforward.py"
Cohesion: 0.14
Nodes (7): compute_nba_fatigue_adjustment_pts(), fetch_and_build_causal_nhl_chronological_games(), fetch_moneypuck_nhl_snapshot(), _logit(), run_walkforward_nhl_and_nba_calibration(), _sigmoid(), walkforward_evaluate_chronological_games()

### Community 5 - "first-100-settled-brier.mjs"
Cohesion: 0.10
Nodes (12): AS_JSON, fetchFirstScoredPicks(), fetchSettledPicks(), first, full, inputsHash, isInPlay(), LIMIT (+4 more)

### Community 6 - "train_market_specific_calibration_heads.py"
Cohesion: 0.11
Nodes (4): compute_brier_skill_score(), compute_pbo_cscv(), map_cover_prob_and_edge_to_confidence(), MarketCalibrationSuite

### Community 7 - "run_referee_and_rest_walkforward_experiments.py"
Cohesion: 0.23
Nodes (9): compute_strict_causal_referee_priors(), _evaluate_binary_residual_brier(), _load_clean_schedules(), _normal_cdf(), _ols_slope(), rademacher_sign_flip_pvalue(), _ridge_fit(), run_experiments() (+1 more)

### Community 8 - "pandas"
Cohesion: 0.33
Nodes (8): _build_all_6_position_w11_zero_synthetic_slices(), _build_nflverse_wr_te_walkforward_series(), _build_position_walkforward_series(), evaluate_slice_walkforward(), load_ablation_configs(), _load_jsonl_series(), _resolve_player_week_parquet(), run_all_ablations()

## Knowledge Gaps
- **1 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `run_walkforward_nhl_and_nba_calibration()` connect `train_multisport_nhl_nba_walkforward.py` to `json`?**
  _High betweenness centrality (0.025) - this node is a cross-community bridge._
- **Should `calibrate_360_prop_families_walkforward.py` be split into smaller, more focused modules?**
  _Cohesion score 0.11260504201680673 - nodes in this community are weakly interconnected._
- **Why does `validate_on_real_fanduel_and_2026_vegas()` connect `calibrate_360_prop_families_walkforward.py` to `pandas`, `json`, `numpy`?**
  _High betweenness centrality (0.023) - this node is a cross-community bridge._
- **Should `json` be split into smaller, more focused modules?**
  _Cohesion score 0.1111111111111111 - nodes in this community are weakly interconnected._
- **Should `evaluate_streams_15p_to_15x_joint_ablation.py` be split into smaller, more focused modules?**
  _Cohesion score 0.09666666666666666 - nodes in this community are weakly interconnected._
- **Should `train_multisport_nhl_nba_walkforward.py` be split into smaller, more focused modules?**
  _Cohesion score 0.1383399209486166 - nodes in this community are weakly interconnected._
- **Should `first-100-settled-brier.mjs` be split into smaller, more focused modules?**
  _Cohesion score 0.1038961038961039 - nodes in this community are weakly interconnected._