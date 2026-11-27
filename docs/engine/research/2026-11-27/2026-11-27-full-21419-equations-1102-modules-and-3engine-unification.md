# Full 21,419-Equation Accountability, 1,106-Module Registry & 3-Engine Canonical Spine Unification

**Date:** 2026-11-27  
**Branch:** `main` (Worktree `og-receipt-fix-2026-11-26`)  
**Policy:** Zero deletions, 100.0% accounting across every equation and every Python intelligence module, and fail-closed 14-invariant pre-game gating.

---

## 1. 100% Accounting of All `21,419` Equations (`271` Canonical AST Shapes)

- **Artifact 1:** [full_21419_equation_canonical_map_2026.json](file:///C:/Users/Garrett/Sports-worktrees/og-receipt-fix-2026-11-26/data/calibration/full_21419_equation_canonical_map_2026.json)
- **Artifact 2:** [all_271_ast_shapes_real_ftn_ngs_oos_eval_2026.json](file:///C:/Users/Garrett/Sports-worktrees/og-receipt-fix-2026-11-26/data/calibration/all_271_ast_shapes_real_ftn_ngs_oos_eval_2026.json)
- **Total rows mapped:** **`21,419 / 21,419` (`100.0%`)**, including `21,236` unique `equation_id` + `183` colliding duplicate-ID rows (previously silently overwritten before key-disambiguation fix).
- **Runtime deduplication:** `21,419` rows collapse to **`271` canonical AST shapes (`79.04x` compression)** across **5 functional domains (`0` unclassified):**

| Functional Domain | Canonical Shapes | Registry Rows | Execution Role |
|---|---:|---:|---|
| `DOMAIN_A_PREGAME_TEAM_MATCHUP_NFL` | `212` | — | Compiled via `compile_formula_spec_ast` & walk-forward OOS evaluated across ATS, Totals, Moneyline (`2023-2026`) |
| `DOMAIN_B_MARKET_MICROSTRUCTURE_AND_COPULA` | `3` | — | Routed through Shin de-vig, Kalshi taker fees & Student-$t$ copula (`hurdle_yardage_and_sgp_copula.py`, `nb2_prop_pricing_and_steam_detector.py`) |
| `DOMAIN_C_CONFORMAL_CALIBRATION_AND_TRANSPORT` | `32` | — | Barber conformal calibration, ESS abstention & Sinkhorn/Wasserstein transport |
| `DOMAIN_D_TRACKING_KINEMATICS_AND_NGS_BIOMECH` | `8` | — | Tracking kinematics, route spacing & defensive closing velocity layer |
| `DOMAIN_E_INJURY_HAZARD_LANE_B_AND_THEORY` | `16` | — | GSI biomechanics (`LANE_B_MEDICAL_SPORTS_SPINE_WEIGHT = 0.0`) & continuum theory |

### Real FTN/NGS/Schedule 3-Market OOS Evaluation (`2023-2026`, train `< eval_season`)
- Joined real `schedules_2026.csv` (`2022-2026`), lagged `coaching_ftn_ngs_team_week_2022_2026.parquet` (`2,586` team-weeks), lagged `stats_team_week`, and OL injuries (`injuries_2024..2026.csv`):
  - **`212 / 212` Domain-A shapes evaluated (`209` non-constant on real NFL inputs)** across `941` ATS games, `961` Totals games, and `966` Moneyline games.
  - **`promoted_count = 0`** clearing strict Harvey-Liu-Zhu `hlz_t_stat >= 3.0` over Vegas closing lines.
  - **`10` `WATCH_SITUATIONAL_OVERLAY` shapes (`1.5 <= t < 3.0`) on Moneyline vs Shin close (`0.210531` Brier):** led by `SHAPE_096` (`EQ_01117`, `66` clones, defensive EPA x away sack rate x home pressure rate, `ml_t = +2.1771`) and `SHAPE_145` (`EQ_01132`, `61` clones, away motion rate x home def EPA x man coverage, `ml_t = +2.1050`).
  - **Greedy-Orthogonalized 35-Shape Ridge Meta-Ensemble (`|r| < 0.75`):** ATS `0.256418` vs `0.250000` (`t = -3.28`), Totals `0.254764` vs `0.250000` (`t = -2.06`), ML `0.210727` vs `0.210531` (`t = -0.21`). Confirms Rule 102 anti-overfit quarantine (`weight = 0.0` until OOS `t >= 3.0`).

---

## 2. 100% Accounting of All `1,106` `intelligence/*.py` Modules & Stranded Package Bridge

- **Ledger:** [master_1102_module_accountability_ledger_2026.json](file:///C:/Users/Garrett/Sports-worktrees/og-receipt-fix-2026-11-26/data/engine/master_1102_module_accountability_ledger_2026.json) (`SHA-256: 26643d3be3db8e665ec7e3ad6946fcafd92d99bb43321c4e926eec7608df0c9f`)
- **Totals:** **`1,106 / 1,106` (`100.0%`)**, `unclassified_modules = 0`, `syntax_errors_count = 0`.
- **Dynamic Bridge (`stranded_modules_dynamic_bridge.py`):** Rescued **`30` stranded modules (`0` import errors)** across `intelligence/trust-signals`, `intelligence/qb-behavior/src`, `intelligence/ratings`, `intelligence/newregime`, and `intelligence/coaching/causal_*`.
- **Six-Lane Reachability Jump:** `build_week12_sunday_sniper_card.py` + `canonical_unified_engine.py` static AST reachability jumped from **`33` (`3.0%`) -> `203` (`18.4%`)**:
  - `LANE_1_LIVE_SPINE_ACTIVE`: **`203`**
  - `LANE_2_CONNECTED_WORKFLOW_AND_JEV_SIM`: **`67`** (within `250` Connected Workflow AST total)
  - `LANE_4_BRIDGED_SIGNAL_MODULES`: **`347`**
  - `LANE_5_OFFLINE_VISION_INGESTION_WAREHOUSE`: **`139`**
  - `LANE_6_TESTS_AUDITS_AND_HISTORICAL_LINEAGE`: **`350`**

---

## 3. Three-Engine Unification & 14-Invariant Gate

- Unified Engine 1 ([build_week12_sunday_sniper_card.py](file:///C:/Users/Garrett/Sports-worktrees/og-receipt-fix-2026-11-26/scripts/ops/build_week12_sunday_sniper_card.py)), Engine 2 ([gse_connected_game_workflow.py](file:///C:/Users/Garrett/Sports-worktrees/og-receipt-fix-2026-11-26/scripts/ops/gse_connected_game_workflow.py)), and Engine 3 ([canonical-spine-coherence-bridge.ts](file:///C:/Users/Garrett/Sports-worktrees/og-receipt-fix-2026-11-26/packages/prediction-engine/src/nfl/canonical-spine-coherence-bridge.ts)) through [canonical_unified_engine.py](file:///C:/Users/Garrett/Sports-worktrees/og-receipt-fix-2026-11-26/intelligence/engine/canonical_unified_engine.py).
- Upgraded [run_pregame_consistency_gate.py](file:///C:/Users/Garrett/Sports-worktrees/og-receipt-fix-2026-11-26/scripts/ops/run_pregame_consistency_gate.py) to **14 invariants** (`inv_11` dual-entrypoint AST check, `inv_12` 271/Hurdle OOS check, `inv_13` `21,419/21,419` equation accountability, `inv_14` `1,106/1,106` module accountability + 0 syntax errors) and MCP server to **`140` tools**.

---

## 4. Remaining Open Work (Explicit Zero-Trust Disclosure)
1. Sealed Week 12 Sunday Merkle bundle (`0bb37e67...`) remains preserved immutable on disk until authorized re-seal.
2. Live Windows Task Scheduler registration (`register_gameday_cadence_tasks.ps1 -Execute`) and Neon `intel` PG load remain pending environment execution.
3. Hermes PR #1310 hygiene blockers (`ud_cookies.txt`, `tape.db-journal`) must be stripped before PR #1310 merges to `main`.
4. Real archived sportsbook closing prop odds (`>= 1,000` legs), `21`-day Action Network OOS follow-through, and `>= 1M`-row mixed steam tape recalibration remain queued before removing R&D gates on those three streams.
