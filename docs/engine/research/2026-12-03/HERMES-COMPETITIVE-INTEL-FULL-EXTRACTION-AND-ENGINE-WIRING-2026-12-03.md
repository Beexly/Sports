# Hermes 3-Wave Competitive Intelligence Extraction & Full GSE Engine Wiring (2026-12-03)

**Scope:** Complete clean-room extraction and code integration of the 3-wave product architecture, canonical schemas, public data connectors, statistical algorithms, DFS optimizer rule DSL, explainable draft model, and settled-only calibration ledger into `Beexly/Sports`.

---

## 1. Honest Pre-Wiring Gap Audit

Prior to this commit, `git grep` across `intelligence/`, `packages/`, `scripts/`, and `apps/web/` showed **0** integrations of:
- `pyvinecopulib` D-vine conditional prop quantiles
- Exact 6-factor composite prop rating + +/-0.20 clamped isotonic probability + quarter-Kelly sizing
- Logarithmic alternate-line scaling and cross-book consensus outlier detection
- Declarative DFS Rule-DSL optimizer presets (`dk/nfl/classic`, `dk/nfl/showdown`, `fd/nfl/full-roster`, etc.), 10 generate methods, and post-lock contest field re-simulation
- Canonical 22-table DuckDB / PostgreSQL warehouse schema & Next Gen Stats / Open-Meteo / Sleeper / FantasyFootballers public connectors
- Explainable Draft WAR Recommender (continuous team-need curves + asymmetric trade calculator)
- Wilson confidence-interval settled-only calibration rollups and multi-sport market taxonomy

Only `POT` Sinkhorn logic (inline numpy reimplementation) and partial Next Gen Stats scripts existed beforehand.

---

## 2. Newly Wired Modules (Zero-Bloat, Clean-Room, CI-Portable)

| Subsystem | Module Path | Capabilities Wired |
|---|---|---|
| Canonical Warehouse & Lakehouse | `intelligence/warehouse/gse_canonical_lakehouse.py` | 22-table DuckDB/PostgreSQL DDL (`dim_team`, `dim_player`, `player_id_xref`, `fact_schedule`, `fact_weather`, `fact_team_stats`, `fact_player_stats`, `fact_ngs_metrics`, `prop_market`, `prop_rating`, `hit_rate_profile`, `dfs_slate`, `dfs_salary`, `dfs_rule_config`, `lineup_batch`, `lineup`, `draft_prospect`, `draft_factor`, `ledger_seal`, `calibration_check`, `contest_registry`, `narrative_prediction`), zero-copy views over local nflverse parquets, `>=95 pct` crosswalk checks, L5/L10/L20/season/vs-team hit-rate SQL queries. |
| Public Data Feeds Spine | `intelligence/data_sources/public_feeds_spine.py` | Polite dashboard `Referer`-header NFL Next Gen Stats statboard connector (`passing`, `receiving`, `rushing`, `leaders`) joining via `gsis_id`, zero-key Open-Meteo stadium weather, Sleeper trending adds, FantasyFootballers public WP-REST UDK tier ladders/projections & search dimension, ESPN public scoreboard, plus env-gated CFBD/Odds API config checks. |
| Composite Prop Rating & V2 Edge | `intelligence/props/gse_prop_composite_and_edge_engine.py` | Exact 6-factor composite prop rating (`0.15*GT + 0.20*MU + 0.20*L5HR + 0.15*SHR + 0.10*SA + 0.20*L5A`) with criteria waterfall, Power (`k=1.053`) & Shin de-vig, +/-0.20 market-clamped `IsotonicClampedCalibrator`, quarter-Kelly staking (`0` on non-positive edge), log alternate-line adjustments, cross-book consensus outlier flagging, normalized projection contract, and teammate role-cascade impacts. |
| TypeScript Web Parity Engine | `packages/prediction-engine/src/props/composite-prop-rating-and-edge.ts` | Zero-dependency TS mirror (`gameEnvironmentScore`, `defensiveMatchupScore`, `computeCompositePropRating`, `powerDevig`, `clampProbabilityToMarket`, `quarterKellyUnits`, `alternateLineLogAdjustment`, `detectConsensusLineOutliers`) + Vitest suite. |
| D-Vine Copula & POT Engine | `intelligence/models/vine_copula_and_ot_engine.py` | `DVinePropDistributionModel` (`pyvinecopulib.Vinecop` + `rosenblatt` / `inverse_rosenblatt` conditional Floor/q25/Median/q75/Ceiling & P(over), with Gaussian-copula NumPy fallback), `joint_sgp_tail_probability` correlated SGP copula sampler, `QuantileGBMPropModel` (LightGBM quantile + non-crossing repair), `extract_nflfastr_canonical_features`, and `ot.sinkhorn` (`POT 0.9.7`) injured-role mass conservation. |
| Rule-DSL DFS Optimizer & Field Sim | `intelligence/optimizer/gse_dfs_rule_dsl_optimizer.py` | Five site roster presets, all 10 objective functions, `SciPy HiGHS` MILP solver (with deterministic greedy fallback) enforcing salary cap, flex, `maxPerTeam`, `minTeams`, `qb-stack`, `game-stack`, `avoid-opp`, locks, exclusions, exposure caps, SHA-256 `params_hash`, DK CSV export, rule-based player alerts, and `simulate_contest_field` post-lock payout simulator. |
| Explainable Draft WAR & Trade Lab | `intelligence/fantasy/gse_draft_war_and_trade_engine.py` | Continuous `[1.00, 1.24]` team-need curve, monotonic pick-value trade chart (`1: 3000 -> 262`), per-pick factor decomposition (`board_value`, `need_value`, `pos_value`, `qb_grade_adj`, `warp_expected`), asymmetric buy/sell player valuations, and `0.80` / `0.65` future discounting. |
| Settled Ledger & Narratives | `intelligence/audit/gse_calibration_ledger_and_narratives.py` | 29-market multi-sport taxonomy, immutable SHA-256 `seal_prediction_payload`, strict settled-only decile calibration & ROI bands with 95 pct Wilson intervals, and pure-ASCII deterministic 11-block narrative composer. |
| End-to-End Orchestrator & Week 13 Hook | `scripts/ops/run_gse_intelligence_platform_pipeline.py` & `scripts/ops/run_week13_tnf_kc_la_5stage_jev.py` | Full integrated execution receipt + additive `hermes_extracted_enrichment` hook on Week 13 TNF runner without altering Stage 1-5 decisions. |
