# Galaxy Sports Edge (GSE) — Unified Architecture, 100% Accountability & Zero-Theater Multi-Agent Contract

**Status:** Canonical Operating Contract (`main`, enforced via 14-Invariant Pre-Game Gate)  
**Zero-Deletion Doctrine:** Zero equations and zero `intelligence/*.py` modules are silently discarded. Every item has an explicit owner lane, verified AST/runtime bridge, and honest out-of-sample epistemic tier.

---

## 1. The Three Live Prediction Surfaces & Their Single Canonical Spine

| Surface | Entrypoint | Primary Calibration Role | Shared Canonical Spine Modules |
|---|---|---|---|
| **Engine 1 (Live Storefront Card)** | `scripts/ops/build_week12_sunday_sniper_card.py` | Calibrated walk-forward `LogisticRegression` + 15-feature `HMNN` + `alpha_env=45.0` hierarchical shrinkage + Live JEV | `canonical_unified_engine`, `full_21419_equation_accountability_engine`, `orthogonal_equation_pruner`, `stranded_modules_dynamic_bridge`, `hurdle_yardage_and_sgp_copula`, `nb2_prop_pricing_and_steam_detector`, `cross_venue_ladder_join` |
| **Engine 2 (Per-Game Coach-First 10k Sim)** | `scripts/ops/gse_connected_game_workflow.py` | Stage 0-5 JEV snap simulation + 38 coaching modules + SGP / 360 full-board evaluation | `reconcile_three_engine_verdicts`, `canonicalize_fixture_key`, `hurdle_yardage_and_sgp_copula`, `nb2_prop_pricing_and_steam_detector`, `gse_unified_sovereign_engine` |
| **Engine 3 (Web Cron Signal Board)** | `packages/ingestion-pipeline/src/generate-signal-slate.ts` | Independent fair-value signal blend (Kalshi/FPI/ClubElo/Poisson/Dixon-Coles/Elo, **un-recalibrated per AGENTS.md**) | `packages/prediction-engine/src/nfl/canonical-spine-coherence-bridge.ts` (`evaluateCrossEngineSignalCoherence`, `parsePreGameGateReceipt`) |

**Three-Engine Arbiter Rule (`reconcile_three_engine_verdicts`):**
- Engine 1 supplies the calibrated probability anchor.
- When Engine 2 (auto-loaded from `connected_workflow_dossier_<away>_<home>_week<W>.json`) or Engine 3 disagrees across `0.50` by `>= 6.0 pp` (`disagreement_veto_pp = 0.06`), `arbiter_verdict` flips fail-closed to **`CROSS_ENGINE_DISAGREEMENT_PASS`**.

---

## 2. 100% Accounting of All `21,419` Equations (`271` Canonical AST Shapes)

- **Raw Store Decomposition:**
  - `data/equations/equation_execution_registry.jsonl`: **`21,419` rows** (`21,236` unique `equation_id` + `183` duplicate-ID rows) collapse after comment/constant normalization to **`271` unique AST shapes** (`79.04x` compression, zero equation IDs lost).
  - `data/equations/equation_executable_catalog_12304.json`: **`12,304` rows** collapse to **`180` unique AST shapes** (`68.36x` parametric clones).
  - `data/engine/thousand_equation_matrix_2026.json`: **`10,414` rows** (`7,729` unique LaTeX, `154` distinct `rawLogOddsDelta` scalars).
- **Five Functional Domains (`0` Unclassified):**
  1. `DOMAIN_A_PREGAME_TEAM_MATCHUP_NFL` (`212` shapes) -> Compiled via `compile_formula_spec_ast` and walk-forward OOS evaluated (`2023-2026`, train `< eval_season`) across ATS (`941` games), Totals (`961` games), and Shin-devigged Moneyline (`966` games).
  2. `DOMAIN_B_MARKET_MICROSTRUCTURE_AND_COPULA` (`3` shapes) -> Shin de-vig, flow imbalance, Student-$t$ copula (`hurdle_yardage_and_sgp_copula.py` & `nb2_prop_pricing_and_steam_detector.py`).
  3. `DOMAIN_C_CONFORMAL_CALIBRATION_AND_TRANSPORT` (`32` shapes) -> Barber weights, conformal ESS, Wasserstein drift, Sinkhorn transport.
  4. `DOMAIN_D_TRACKING_KINEMATICS_AND_NGS_BIOMECH` (`8` shapes) -> Step-and-turn, separation, closing burst tracking layer.
  5. `DOMAIN_E_INJURY_HAZARD_LANE_B_AND_THEORY` (`16` shapes) -> Medical/GSI kinematics (`LANE_B_MEDICAL_SPORTS_SPINE_WEIGHT = 0.0` preserved) and continuum theory.
- **Promotion Gate (Harvey-Liu-Zhu 2016):** No equation shape receives non-zero production weight without `oos_n >= 200`, `oos_brier_delta < -0.0005`, `hlz_t_stat >= 3.0`, and orthogonal `|corr| < 0.70`. Candidates at `hlz_t_stat >= 1.5` enter `WATCH_SITUATIONAL_OVERLAY`; all others stay `QUARANTINED_RESEARCH_SCHOOL_WEIGHT_0`.

---

## 3. 100% Accounting of All `intelligence/*.py` Modules (6 Non-Overlapping Lanes)

Generated dynamically by [master_module_accountability_registry.py](file:///C:/Users/Garrett/Sports-worktrees/og-receipt-fix-2026-11-26/intelligence/engine/master_module_accountability_registry.py) into `data/engine/master_1102_module_accountability_ledger_2026.json`:
1. `LANE_1_LIVE_SPINE_ACTIVE` — Directly imported & reachable from Engine 1 + Canonical Spine + 14-Invariant Gate.
2. `LANE_2_CONNECTED_WORKFLOW_AND_JEV_SIM` — Reachable from `gse_connected_game_workflow.py` + `gse_unified_sovereign_engine.py`.
3. `LANE_3_MCP_AND_SKILLS_TOOLING` — Exposed via `gse_intelligence_mcp_server.py` (`>= 140` tools).
4. `LANE_4_BRIDGED_SIGNAL_MODULES` — Including hyphenated modules rescued dynamically by `stranded_modules_dynamic_bridge.py` (`intelligence/trust-signals`, `intelligence/qb-behavior`, `intelligence/ratings`, `intelligence/newregime`, `intelligence/coaching/causal_*`).
5. `LANE_5_OFFLINE_VISION_INGESTION_WAREHOUSE` — Vision, ingestion, warehouse, LanceDB corpus, foundry bridges.
6. `LANE_6_TESTS_AUDITS_AND_HISTORICAL_LINEAGE` — Internal tests, `audit/`, `week10_engines_2026_11_13/`, historical phase emitters.

---

## 4. Non-Bypassable 14-Invariant Pre-Game Gate & Zero-Trust Verification Contract

Every agent shipping code MUST satisfy `python scripts/ops/run_pregame_consistency_gate.py --season 2026 --week 12 --phase pre_slate --offline`:
- `inv_01..inv_10`: Merkle Check-7, T-90 inactives freshness, Shin ML-vs-spread skew, Dome intercept clustering (`alpha_env=45.0`), 1-QB1 conservation, 5-layer stack, cross-surface dossiers, paywall/bundle leak scan, pre-kick CLV snapshot, weekly kill-switch.
- `inv_11_live_spine_callgraph_reachability`: AST-verifies BOTH `build_week12_sunday_sniper_card.py` and `gse_connected_game_workflow.py` actively call the unified spine (zero dead imports).
- `inv_12_equation_dedup_and_oos_truth_audit`: Verifies `orthogonal_271_equation_oos_ablation_2026.json` and `>= 1,000`-leg multi-season Hurdle proof (`21,902` legs).
- `inv_13_full_21419_equation_accountability`: Verifies `21,419 / 21,419` registry accountability (`0` unclassified) + `>= 100` Domain-A FTN/NGS OOS evaluations across `>= 500` games.
- `inv_14_full_1102_module_accountability_and_zero_syntax_errors`: Verifies `100%` module ledger accountability, `0` Python syntax errors across all `intelligence/*.py`, and `>= 15` rescued bridged modules loaded.

---

## 5. Remaining Open Execution Checklist (Zero-Spin Backlog)

1. **Re-seal Week 12 Sunday Card** (`build_week12_sunday_sniper_card.py --live` under `run_pregame_consistency_gate.py --strict`) once Garrett authorizes replacing the `0bb37e67...` bundle.
2. **Arm Local Windows Task Scheduler Cadence:** Run `scripts/ops/register_gameday_cadence_tasks.ps1 -Execute`.
3. **Sync Hermes PR #1310 Cleanly:** Scrub `ud_cookies.txt` & `tape.db-journal` before merging `intel/2026-11-27-plus`; wire live synchronized Kalshi/Polymarket ticks from `/opt/data` into `cross_venue_ladder_join.py`.
4. **OOS Closing-Line Calibration:** Collect `>= 1,000` archived sportsbook closing prop odds (replacing causal `.5` proxy lines), `>= 21` days of Action Network splits follow-through, and `>= 1M`-row mixed tape recalibration for `SqliteSteamDetector`.
