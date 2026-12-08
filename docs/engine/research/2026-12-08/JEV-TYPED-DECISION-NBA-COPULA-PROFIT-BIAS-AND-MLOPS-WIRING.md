# JEV Typed Decision, NBA Copula, Profit-Bias & MLOps Wiring Spec (Bib87 / Bib122)

Date: 2026-12-08 (UTC)
Pre-Sim Gate Integration: [verify_and_wire_all_layers_before_sim.py](file:///home/antigravity/Beexly/Sports/scripts/ops/verify_and_wire_all_layers_before_sim.py) (`verify_layer_4_equations_and_operators`)
Cross-Language Parity Tests: [test_bib87_jev_nba_markets_mlops_and_ts_parity.py](file:///home/antigravity/Beexly/Sports/tests/unit/test_bib87_jev_nba_markets_mlops_and_ts_parity.py)

---

## 1. Python Pillar Modules & Live Engine Hooks

1. **Pillar A - [jev_typed_decision_and_escalation_gate.py](file:///home/antigravity/Beexly/Sports/intelligence/jev/jev_typed_decision_and_escalation_gate.py)**
   - Implements `restricted_readout_probabilities` (`2612.07552v1` conditional renormalization vs full-vocabulary leakage `1 - Z`), `audit_jev_calibration_vs_discrimination` (catching `CORRECTNESS_REWARD_COLLAPSE` when `ECE <= max_ece` yet `AUROC < min_auroc`), `brier_proper_rl_reward`, `evaluate_jev_accept_or_escalate` (`2609.26550v6` two-order cascade), `compute_overreasoning_calibration_penalty` (`2508.15050v1`), and `audit_forecaster_arbitrage_consistency` (`2412.18544v2`).
   - Wired backward-compatibly into `SniperCandidate` / `evaluate_sniper_candidate` in [gse_sniper_card.py](file:///home/antigravity/Beexly/Sports/scripts/ops/gse_sniper_card.py): optional JEV confidence threshold escalation (`ESCALATE_JEV_LOW_CONFIDENCE`), forecaster arbitrage violation quarantine (`QUARANTINE_FORECASTER_ARBITRAGE`), and ungrounded over-reasoning CI tightening added to `cross_layer_ci_penalty`.
   - Four clinical papers (`2611.31875v1`, `2610.24692v1`, `2610.35721v1`, `2612.09244v1`) remain strictly ring-fenced (`GSI_CLINICAL_SEPARATED`, zero execution paths).

2. **Pillar B - [nba_role_vacancy_and_boxscore_copula.py](file:///home/antigravity/Beexly/Sports/intelligence/nba/nba_role_vacancy_and_boxscore_copula.py)**
   - Implements `redistribute_vacated_minutes_by_role_similarity` (`2611.34688v1` `(3PA/min, AST/min, REB/min)` cosine tilt bounded by `min(p90, 40)` headroom, keeping `team_margin_signal_active = False` per negative `p = 0.070` team-margin result), `fit_and_sample_boxscore_gaussian_copula` (`2611.10152v2` causal `t >= 21` history guard, mid-rank normal scores, spectral nearest-PD unit-diagonal correlation matrix, deterministic Monte Carlo quantile exceedance), and `decompose_between_vs_within_player_injury_load` (`2608.11228v6`).
   - Re-exported cleanly from [nba_sgp_and_portfolio_kelly.py](file:///home/antigravity/Beexly/Sports/intelligence/nba/nba_sgp_and_portfolio_kelly.py).

3. **Pillar C - [prediction_market_profit_bias_and_parlay_gate.py](file:///home/antigravity/Beexly/Sports/intelligence/calibration/prediction_market_profit_bias_and_parlay_gate.py)**
   - Implements `compute_dmochowski_profit_bias_decomposition` (`2609.06739v1` Proposition 1 identity verified to `< 1e-12`), `evaluate_kalshi_tte_and_parlay_overpricing` (`2607.14430v1` TTE Platt scaling + Prelec near-expiry flag + geometric parlay drag `C_hat(p)`), and `leap_tempered_likelihood_aggregation` (`2609.01337v1` log-odds update + LOO deltas).

4. **Pillar D - [mlops_drift_lineage_memory_hub.py](file:///home/antigravity/Beexly/Sports/intelligence/ops/mlops_drift_lineage_memory_hub.py)**
   - Extends Phase 28 MLOps hub with `evaluate_multiobjective_drift_retrain_agent` (`2611.10313v1` DARE Eq. 3 reward restricted to `{defer, fine_tune}` under locked LinUCB policy) and `emit_traces_embedded_provenance_record` (`2610.39981v1` canonical SHA-256 DAG hashing).

---

## 2. TypeScript Paper Repairs & Unified MCP Registration

Every symbol indexed in `packages/prediction-engine/src/engine/inventory.json` is preserved, legacy header non-ASCII characters are replaced with 7-bit ASCII, and real paper algorithms + tests are wired across:
- [2609-06739v1-market-feed.ts](file:///home/antigravity/Beexly/Sports/packages/data-ingestion/src/2609-06739v1-market-feed.ts) (`dmochowskiProfitBiasDecomposition`)
- [2602-16830v1-injury-risk.ts](file:///home/antigravity/Beexly/Sports/packages/data-ingestion/src/2602-16830v1-injury-risk.ts) (`dmlPartiallingOutEffect`, `dmlPlaceboRefutationCheck`)
- [2605-16066v1-calibration.ts](file:///home/antigravity/Beexly/Sports/packages/data-ingestion/src/2605-16066v1-calibration.ts) (`weibullAftGoalSurvival`, `fitMarketInitialisedTeamStrengths`)
- [2609-01337v1-calibration.ts](file:///home/antigravity/Beexly/Sports/packages/data-ingestion/src/2609-01337v1-calibration.ts) (`leapLikelihoodAggregate`)
- [2508-15956v1-market-feed.ts](file:///home/antigravity/Beexly/Sports/packages/data-ingestion/src/2508-15956v1-market-feed.ts) (`fitDynamicOddsGraphRatings`, `detectOddsGraphLineAnomaly`)
- [index.ts](file:///home/antigravity/Beexly/Sports/packages/mcp-equations-server/src/index.ts): registers `query_bib122_bibliography` uniting `BIB35_ENTRIES` and `BIB87_EXPANSION_ENTRIES`.
