# Bib87 Corpus Expansion & Unified Bib122 Synthesis (JEV, NBA, Markets, MLOps)

Date: 2026-12-08 (UTC)
Source Tool: `literature-search-arxiv` + official arXiv Atom metadata (`87/87` unique expansion entries, `0` retracted/missing; full PyMuPDF PDF extraction & SHA-256 verification across `51/87` expansion works + `240` prior core pages)
Machine Receipt: [bib87_expansion_verified_receipt.json](bib87_expansion_verified_receipt.json)
Trainer Feed: [bib87_jev_nba_markets_mlops_2026_12_08.jsonl](../../../brain/feeds/2026-12-08/bib87_jev_nba_markets_mlops_2026_12_08.jsonl)
Unified MCP Catalog: [bib87-corpus-expansion.ts](../../../packages/mcp-equations-server/src/bib87-corpus-expansion.ts)

---

## 1. Corpus Closure Overview

Combining the prior `35`-entry core ([bib35-verified-bibliography.ts](../../../packages/mcp-equations-server/src/bib35-verified-bibliography.ts)) with the `87` newly reconciled arXiv works yields a unified **`122`-entry** bibliography (`123` submitted BibTeX blocks minus `1` dual-citekey work `2603.17866`, with both `nguyen-nfl-step-turn-2026` and `nguyen2026bayesianmultilevelstepandturnmodels` resolved via `aliasBibtexKeys`). Every entry carries canonical NFKD-ASCII BibTeX keys (with Unicode accent-folding query lookup), canonical `https://arxiv.org/abs/<id>` URLs, full mathematical mechanism summaries (`0` truncated ellipses), and honest wiring status:

- `WIRED_LIVE`: `19` expansion works directly gated in live Python modules & Layer-4 pre-sim smoke verification (`verify_and_wire_all_layers_before_sim.py` / `gse_sniper_card.py`).
- `WIRED_TS_REPAIRED`: `7` expansion works whose `packages/data-ingestion/src/*.ts` modules were upgraded from template stubs to PDF-grounded paper math while preserving all legacy exports (`2609-06739v1`, `2602-16830v1`, `2605-16066v1`, `2609-01337v1`, `2508-15956v1`, `2602-19513v1`, `2502-02785v2`; plus `2607-14430v1` `WIRED_LIVE`).
- `EXISTING_PYTHON_OR_TS_WIRED`: `39` expansion works compiled into `intelligence/` Python or `packages/` TypeScript modules (`65/87` expansion works wired; `100/122` unified `Bib122` works wired; all `Bib87` rows kept at `productionWeight: 0.0` pending walk-forward promotion gate).
- `GSI_CLINICAL_SEPARATED`: `4` clinical/EEG papers strictly ring-fenced (`productionWeight: 0.0`, `wiredModules: []`, zero consumer GSE usage per `AGENTS.md` Doctrine #7).
- `UNTESTED - QUEUED FOR EVALUATION`: `18` remaining survey/benchmark/domain-transfer works indexed under `LEARN_AND_REASON_ONLY` with `production_weight: 0.0`.

---

## 2. Four-Pillar Synthesis & Verified Mathematical Kernels

### Pillar A - JEV Typed Decision Models, Calibration, Escalation & Forecaster Consistency (`22` papers)
Primary extracted works:
- Sifa et al. (`2612.07552v1`, `https://arxiv.org/abs/2612.07552v1`): Restricted readout `q_j = p_{t_j} / Z = softmax(z_S / T)` separates declared decision mass `Z` from vocabulary leakage `1 - Z`. Demonstrates why correctness-only RL collapses discrimination AUROC even after temperature scaling lowers ECE, requiring strictly proper Brier reward `r_Brier = 1 - sum_k (q_k - 1[k == y])^2`.
- Li et al. (`2609.26550v6`, `https://arxiv.org/abs/2609.26550v6`): JEV-as-a-Judge selective cascade (`ACCEPT_JEV` if symmetric `q_max >= tau`, else `ESCALATE_FRONTIER` to stronger judge or for derived math/code/adversarial inputs).
- Lacombe et al. (`2508.15050v1`, `https://arxiv.org/abs/2508.15050v1`): Extended ungrounded reasoning worsens calibration via overconfidence; guarded by adaptive logit temperature inflation beyond baseline thinking budgets.
- Paleka et al. (`2412.18544v2` & `2506.00723v1`): No-arbitrage consistency checks across complementarity, Frechet-Hoeffding conjunction bounds, Bayes product, and Law of Total Probability, plus forecaster backtest temporal/logical resolution leakage & retrieval lookahead audit (`audit_forecaster_evaluation_pitfalls`).
- Rao & Callison-Burch (`2609.29769v3`) & Jiang et al. (`2609.23986v1`, `Jev-Mem`): Joint correlated judge failure overlap (`compute_judge_correlated_error_overlap`) and System-1 exponential retrieval-budget allocation & sufficiency stopping control (`allocate_jev_mem_system1_retrieval_control`).
- Policy/calibration kernels in [jev_policy_and_consistency_kernels.py](../../../intelligence/calibration/jev_policy_and_consistency_kernels.py) (`2610.02267v1`, `2609.37647v2`, `2611.11480v1`, `2609.30186v2`, `2611.37474v1`, `2610.17309v2`), gated in [jev_typed_decision_and_escalation_gate.py](../../../intelligence/jev/jev_typed_decision_and_escalation_gate.py) and optional `SniperCandidate` gates in [gse_sniper_card.py](../../../scripts/ops/gse_sniper_card.py).

**GSI Clinical Ring-Fence (`4` papers - `GSI_CLINICAL_SEPARATED`):**
- `2611.31875v1` (`https://arxiv.org/abs/2611.31875v1`) - *EEG-Jev: A Unified Single-Pass Decision Model for EEG*
- `2610.24692v1` (`https://arxiv.org/abs/2610.24692v1`) - *Native Probability Outputs for Clinical Triage*
- `2610.35721v1` (`https://arxiv.org/abs/2610.35721v1`) - *Can JEV Support Clinical Trial Criteria Assessment?*
- `2612.09244v1` (`https://arxiv.org/abs/2612.09244v1`) - *System One Decision Models Match or Outperform LLMs in Physician-Validated Rubric Grading*

Remaining Pillar A `UNTESTED - QUEUED FOR EVALUATION` IDs (`5` survey/benchmark/domain-transfer works): `https://arxiv.org/abs/2609.30216v1`, `https://arxiv.org/abs/2611.17167v1`, `https://arxiv.org/abs/2609.23136v2`, `https://arxiv.org/abs/2610.11978v1`, `https://arxiv.org/abs/2611.03371v1`.

### Pillar B - NBA Vacated Minutes, Box-Score Gaussian Copula, Hierarchical EPAA & Concave Aging (`11` papers)
Primary extracted works:
- Guan & Zhou (`2611.34688v1`, `https://arxiv.org/abs/2611.34688v1`): Cosine role similarity over standardized `(3PA/min, AST/min, REB/min)` shifts teammate minutes by `+0.63` min per within-case SD (`0.58`) holding `min(p90, 40)` headroom caps, while team role-output / final-margin effects failed significance (`p = 0.070`, enforced via `team_margin_signal_active = False`).
- Watts (`2611.10152v2`, `https://arxiv.org/abs/2611.10152v2`): Strictly causal (`>= 20` prior games) Gaussian copula over mid-rank pseudo-observations `u = r/(n+1)`, normal scores `z = Phi^{-1}(u)`, nearest-PD unit-diagonal `R_hat`, and seeded Monte Carlo quantile mapping for joint `(PTS, REB, AST)` exceedance.
- Williams et al. (`2405.10453v2`) & Brahme & Franks (`2609.33752v2`): `K=7` court-region Multinomial-Dirichlet(`alpha=5`) + Binomial-Beta(`1,1`) Expected Points Above Average (`compute_bayesian_hierarchical_epaa`) and HSGP double-integrated concave aging curves with Gompertz exit-risk hazard (`project_concave_process_aging_curve`).
- `2608.11228v6` (`https://arxiv.org/abs/2608.11228v6`), `2612.03168v1`, `2611.33820v1`, `2611.40744v2`, `2406.08749v2` wired in [nba_role_copula_and_tactics.py](../../../intelligence/nba/nba_role_copula_and_tactics.py), [nba_role_vacancy_and_boxscore_copula.py](../../../intelligence/nba/nba_role_vacancy_and_boxscore_copula.py), and [nba_sgp_and_portfolio_kelly.py](../../../intelligence/nba/nba_sgp_and_portfolio_kelly.py).
- Remaining NBA `EXISTING_PYTHON_OR_TS_WIRED` (`2608.19454v2`, `2605.24056v1`, `2610.35473v1`; zero queued NBA works remain uncompiled).

### Pillar C - Prediction Markets, Profit-Bias Identity, Kalshi Parlay Drag, Tracking & Game Theory (`39` papers)
Primary extracted works:
- Dmochowski (`2609.06739v1`, `https://arxiv.org/abs/2609.06739v1`): Exact Proposition 1 decomposition of bookmaker profit `E[pi(s)] = (1-phi)/2 + 2*(1+phi)*(theta*lambda + F_m*Fbar_m*delta)` into balanced hold, price shading x public lean, and outcome-handle covariance.
- Moshrefi (`2607.14430v1`, `https://arxiv.org/abs/2607.14430v1`): Time-to-expiry Prelec step calibration distortion near settlement (`<= 10` min), geometric leg-count parlay markup `C_hat(p) = p - delta * p * (1 - p)`, and 2-5 leg price-ratio bias audit in [2607-14430v1-market-feed.ts](../../../packages/data-ingestion/src/2607-14430v1-market-feed.ts).
- Brownian T-process & STATS X (`2602.19513v2`), `2609.01337v1` (LEAP), and OpenSTARLab UIED/SAR join + dense delta-EPA shaping (`2502.02785v2`) repaired in [2602-19513v1-score-model.ts](../../../packages/data-ingestion/src/2602-19513v1-score-model.ts) and [2502-02785v2-tracklet-association.ts](../../../packages/data-ingestion/src/2502-02785v2-tracklet-association.ts), alongside `2609-06739v1`, `2602-16830v1`, `2605-16066v1`, `2609-01337v1`, and `2508-15956v1`.
- Spatio-temporal & strategic game-theoretic kernels (`2608.30227v2` ELASTIC Needleman-Wunsch alignment, `2610.36183v1` lower-quantile TTA & SUVAT 8 m/s^2 / 9 m/s teleport filter, `2609.14907v1` Strategic DFL Stackelberg utility, `2610.05961v2` MPE 3D successor-feature TD/AVI Q-values) wired in [spatial_ghosts_and_step_turn_evaluator.py](../../../intelligence/coaching/spatial_ghosts_and_step_turn_evaluator.py) and Layer-4 smoke checks.
- Wired Python market module: [prediction_market_profit_bias_and_parlay_gate.py](../../../intelligence/calibration/prediction_market_profit_bias_and_parlay_gate.py).
- Remaining `10` queued Pillar C generative/benchmark papers (`UNTESTED - QUEUED FOR EVALUATION`): `https://arxiv.org/abs/2604.11786v1`, `https://arxiv.org/abs/2609.04803v2`, `https://arxiv.org/abs/2604.18210v1`, `https://arxiv.org/abs/2609.11224v1`, `https://arxiv.org/abs/2606.06353v1`, `https://arxiv.org/abs/2602.12080v2`, `https://arxiv.org/abs/2511.18248v2`, `https://arxiv.org/abs/2610.11571v1`, `https://arxiv.org/abs/2607.17765v1`, `https://arxiv.org/abs/2609.12495v1`.

### Pillar D - Autonomous MLOps, Multi-Objective Drift Retraining & Embedded Provenance (`15` papers)
Primary extracted works:
- Valli & Ji (`2611.10313v1`, `https://arxiv.org/abs/2611.10313v1`), TRACES (`2610.39981v1`), VERSA (`2601.21981v1`), UnespDataLens-RM (`2609.08184v1`), MLOps-Bench (`2610.23506v1`), Sports Agent (`2611.33700v2`), Continual TTA (`2611.37206v1`), and Forward-Deployed MLOps (`2608.29615v2`) wired in [mlops_drift_lineage_memory_hub.py](../../../intelligence/ops/mlops_drift_lineage_memory_hub.py), [autonomous_mlops_reliability_guards.py](../../../intelligence/ops/autonomous_mlops_reliability_guards.py), and [forecast_artifact_contracts.py](../../../intelligence/ops/forecast_artifact_contracts.py) (+ [forecast-artifact-contracts.ts](../../../packages/types/src/forecast-artifact-contracts.ts)).
- Remaining `3` Pillar D survey/external-domain reviews queued as `UNTESTED - QUEUED FOR EVALUATION`: `https://arxiv.org/abs/2507.13892v2`, `https://arxiv.org/abs/2611.25884v1`, `https://arxiv.org/abs/2610.01282v1`.
