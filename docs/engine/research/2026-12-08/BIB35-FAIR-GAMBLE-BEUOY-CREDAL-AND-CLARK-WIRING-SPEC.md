# Engine Spec: Fair-Gamble Regret Certificates, Beuoy Sequential Kelly Consensus, Credal Abstention & Clark DFS Wiring

Date: 2026-12-08 (UTC)
Core Python Module: `intelligence/calibration/fair_gamble_kelly_credal_evaluator.py`
TypeScript Fixes & Catalog: `packages/data-ingestion/src/2609-07617v1-score-model.ts`, `packages/mcp-equations-server/src/bib35-verified-bibliography.ts`
Wired Production Seams: `scripts/ops/gse_sniper_card.py`, `scripts/ops/dfs_stochastic_milp_optimizer.py`, `intelligence/dfs/dfs_and_fantasy_accuracy_engine.py`, `scripts/ops/verify_and_wire_all_layers_before_sim.py`

## Kernel & Live Gate Summary

| Component | Source Citation | Mathematical Law & Runtime Guard |
|---|---|---|
| `evaluate_fair_gamble_regret_and_calibration` | `arXiv:2401.14483v4` (Derr & Williamson 2025) | Computes bin calibration gamble capital and shift swap-regret capital (`clairvoyant_zero_profit` invariant); feeds `QUARANTINE_FAIR_GAMBLE_REGRET` in `gse_sniper_card.py` |
| `evaluate_beuoy_bayesian_kelly_consensus` | `arXiv:2602.09982v1` (Beuoy 2026) | Solves Formulas `(1)-(3)`: market consensus `mp = sum(p_i*b_i)/(1 - sum(p_i*w_i))`, pre-settlement credibility `c_i = b_i + mp*w_i`, and exact unit-wealth conservation (`sum b_i = 1`, `sum w_i = 0`) |
| `score_mciver_tournament_matchup_and_bracket` | `arXiv:2503.21790v1` (McIver et al. 2025) | Anti-symmetric feature-difference logit predictor (`f(-x) = 1 - f(x)`) and Spearman rank correlation across bracket rounds |
| `compute_trace_conjugate_shrinkage` & TS Markov model | `arXiv:2609.07617v1` (Xie & Muppidi 2026) | Conjugate beta-binomial update `(n*r_live + kappa*pi)/(n + kappa)` + exact Markov deuce `q^2/(q^2+(1-q)^2)` & set recursion |
| `evaluate_credal_ambiguity_and_compendium_gate` | `2505.22332v2`, `2503.16395v4`, `galaxy-sports-edge-2026` | Reuses relative-likelihood credal sets to enforce `QUARANTINE_CREDAL_AMBIGUITY` when lower credible probability crosses vig, plus Week >= 11 gated `gse_master_compendium_2026_loader` context |
| `evaluate_dfs_portfolio_clark_and_overlay` | `2112.07002v1`, `2211.02417v3`, `2604.13796v1` | Reuses `bk375` exact Clark `E[max(L1, L2)]` over simulated scenario points and `bk379` urgency overlay ranker inside DFS portfolio generation |
