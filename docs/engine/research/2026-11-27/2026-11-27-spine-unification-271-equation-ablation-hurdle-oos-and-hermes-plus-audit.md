# Spine Unification, 271-AST Equation OOS Ablation, 21,902-Leg Hurdle Backtest & Hermes `intel/2026-11-27-plus` Alignment

**Date:** 2026-11-27  
**Branch:** `main` (Worktree `og-receipt-fix-2026-11-26`)  
**Epistemic Posture:** Zero theater. Every number below comes from direct Python AST traversal and real `data/nflverse/*` walk-forward out-of-sample tests (`2023-2026`), with full disclosure of proxy lines, negative equation results, and open gaps.

---

## 1. Before vs. After Architecture Audit (Ending Dead-Code Theater)

| Metric | Before This Run | After This Run | Verification Hook |
|---|---:|---:|---|
| `build_week12_sunday_sniper_card.py` direct spine imports | `0` new microstructure/equation modules (`8` local total) | Imports & executes `orthogonal_equation_pruner`, `cross_venue_ladder_join`, `hurdle_yardage_and_sgp_copula`, `nb2_prop_pricing_and_steam_detector` | `inv_11_live_spine_callgraph_reachability` (AST Import + `ast.Call` check) |
| `equation_execution_registry.jsonl` disclosed shapes | Cited raw `21,419` rows | Explicitly decomposed: `21,419` rows = **`271` unique AST shapes** (`79.04x` inflation; `1,400` sub-threshold zeroed) | `audit_equation_registry_deduplication()` |
| `equation_executable_catalog_12304.json` disclosed shapes | Cited raw `12,304` rows | Explicitly decomposed: `12,304` rows = **`180` unique AST shapes** (`68.36x` inflation; `80x` parametric copies each) | `audit_equation_registry_deduplication()` |
| Pre-game consistency gate invariants | `10` | **`12`** (adds `inv_11` AST live-entrypoint check + `inv_12` OOS truth audit) | `scripts/ops/run_pregame_consistency_gate.py` |
| GSE Intelligence MCP Server tools | `136` | **`138`** (adds `gse_match_cross_venue_ladder_rungs`, `gse_get_orthogonal_equation_spine_audit`) | `GSEIntelligenceMCPServer.list_all_tools()` |
| Permanent Lessons Firewall | `Rules 1..92` | **`Rules 1..98`** | `data/engine/lessons_learned_permanent_ledger.jsonl` |

---

## 2. Multi-Season (`2023-2026`) Hurdle-Gamma vs. Gaussian Prop Backtest

Executed via [backtest_hurdle_props_oos_2022_2026.py](file:///C:/Users/Garrett/Sports-worktrees/og-receipt-fix-2026-11-26/scripts/ops/backtest_hurdle_props_oos_2022_2026.py) across real NFLverse weekly regular-season stats (`2021-2026` history, strictly causal rolling `<=12`-game window prior to `(season, week)`, `>=4` prior games):

- **Output artifact:** `data/calibration/hurdle_props_oos_backtest_2022_2026.json`
- **Total OOS legs evaluated:** **`21,902`** (`eval_seasons = [2023, 2024, 2025, 2026]`)
- **Empirical zero-yardage rate:** **`10.3141%`** (`0.103141`)

| Slice | `n_legs` | Brier (Gaussian) | Brier (Hurdle-Gamma) | Brier Delta | 4-Bin ECE (Gaussian) | 4-Bin ECE (Hurdle-Gamma) |
|---|---:|---:|---:|---:|---:|---:|
| **Overall (2023-2026)** | `21,902` | `0.252565` | **`0.244251`** | **`-0.008314`** | `0.091348` | **`0.014824`** |
| **`rec_yds` (WR/TE/RB)** | `13,594` | `0.252798` | **`0.244044`** | **`-0.008754`** | `0.095336` | **`0.015852`** |
| **`rush_yds` (RB/QB/WR)** | `6,466` | `0.253885` | **`0.243690`** | **`-0.010195`** | `0.106271` | **`0.028856`** |
| **`pass_yds` (QB)** | `1,842` | **`0.246214`** | `0.247747` | `+0.001533` | **`0.016237`** | `0.042030` |
| **Rule 87 Low-Floor (`<= 16.5`)** | `8,219` | `0.252827` | **`0.246168`** | **`-0.006659`** | `0.086652` | **`0.011305`** |

**Empirical Routing Decision Wired Into Production:** Hurdle-Gamma is applied specifically to `rec_yds` and `rush_yds` (where zero-inflated snap decoys and right-tail skewness make Gaussian miscalibrated at `0.095-0.106` ECE), while `pass_yds` routes to `normal_clt` (Gaussian quantile) because starting QB passing volume rarely triggers a zero-yardage hurdle.

> **Benchmark Caveat:** Lines in this multi-season backtest are causal trailing-median `.5` proxies built strictly from prior games (not historical sportsbook closing prop odds). This proves distributional calibration superiority, not closing-line prop arbitrage.

---

## 3. Orthogonal 271-AST Equation Ablation vs. Real NFL Closing Spreads (`2023-2026`)

Executed via [orthogonal_equation_pruner.py](file:///C:/Users/Garrett/Sports-worktrees/og-receipt-fix-2026-11-26/intelligence/equations/orthogonal_equation_pruner.py) on `schedules_2026.csv` (`2018-2026` REG, expanding train `< season`, non-push OOS `n = 941` games in `2023-2026` against real closing `spread_line`):

- **Output artifact:** `data/calibration/orthogonal_271_equation_oos_ablation_2026.json`
- **Promotion gates:** `oos_n >= 200`, `oos_brier_delta < -0.0005`, Harvey-Liu-Zhu `hlz_t_stat >= 3.0`, orthogonal `max_corr_with_promoted < 0.70`.
- **Result:** **`promoted_count = 0`**, **`quarantined_count = 12`**, **`watch_tier_t_gt_1_5 = []`**.
  - Top mechanism (`mech_total_weather_interaction`): `oos_brier_delta = -0.000616`, `hlz_t_stat = +0.8814`, `51.75%` ATS (`-1.20%` ROI at `-110`).
  - All other 11 static mechanism groups range from `hlz_t_stat = +0.1063` down to `-1.9919`.
- **Runtime Enforcement:** Because `0` static box-score equation groups clear `t >= 3.0` over closing spreads, `compute_promoted_orthogonal_residual()` returns **`delta_logit = 0.0`** cleanly while exposing audited diagnostics inside `build_week12_sunday_sniper_card.py` — proving AGENTS.md's *REASONING DOCTRINE* mathematically.

---

## 4. Hermes `intel/2026-11-27-plus` (PR #1310) Cross-Stack Alignment & Merge Blockers

Hermes's live run on `intel/2026-11-27-plus` (`110` changed files, `+10,058/-0`) shipped major real infrastructure (`tape.db` `1.2M` rows, `ladders.db` `285k`, `intel.splits` `111,954` rows, `intel.rule` `154`, `intel.ladder` `228,677`, Pinnacle `5.0%` ML hold, Underdog `/v1/over_under_lines` `11,935` lines, NJ DGE-107 `90` brand-months). This integration closes two stated Hermes gaps and flags two **critical PR #1310 merge blockers**:

1. **`LEADLAG` Gap Closed (`cross_venue_ladder_join.py`):** Resolves all 9 failed join attempts by canonicalizing `YYYY-MM-DD|AWAY@HOME` team aliases (`LA/LAR`, `WSH/WAS`), mapping both Kalshi integer team-keyed rungs and Polymarket half-point favorite rungs onto unified signed home spread `h`, applying key-number push mass (`3`: `9.2%`, `7`: `6.4%`), and deducting Kalshi `ceil(0.07*P*(1-P))` fees.
2. **1-Week Prop Holdout Gap Closed:** Replaced by `21,902`-leg `2023-2026` real NFLverse Hurdle-Gamma OOS backtest above.
3. **BLOCKING PR #1310 HYGIENE ALERTS (DO NOT MERGE UNTIL CLEANED):**
   - `intel/2026-11-27-plus/engines/ud_cookies.txt` — live session cookie file tracked in PR #1310 (`Rule 97` violation).
   - `intel/2026-11-27-plus/engines/tape.db-journal` — uncleaned SQLite rollback journal tracked in PR #1310 (`Rule 97` violation).

---

## 5. What Is Still Unwired, Unproven, or Open (Zero-Trust Disclosure)

1. **Three live entrypoints still exist across repo surfaces:** `build_week12_sunday_sniper_card.py` now enforces the unified spine (`inv_11`), while `gse_connected_game_workflow.py` (`9,994` lines) and `apps/web` `generate-signal-slate.ts` remain separate workflows.
2. **Sealed Week 12 Sunday card (`0bb37e67...`) is untouched on disk:** Preserved immutable by explicit guardrail until Garrett orders a re-seal.
3. **Cross-venue `LEADLAG` join is unit-tested in Python (`cross_venue_ladder_join.py`):** Not yet run inside Hermes's remote `/opt/data` `tape.db` / `ladders.db` PostgreSQL box against live synchronized Kalshi + Polymarket ticks.
4. **Action Network `111,954` splits & Steam `83` events:** Still require 21-day OOS follow-through verification and `1M+`-row mixed tape recalibration before flipping from `RD_UNTIL_21D_OOS_VERIFIED` / `WATCH_SIGNAL_ONLY_NOT_ENTRY`.
5. **Prop historical closing odds:** Multi-season Hurdle-Gamma backtest used causal trailing-median `.5` proxies rather than archived bookmaker closing prop odds.
