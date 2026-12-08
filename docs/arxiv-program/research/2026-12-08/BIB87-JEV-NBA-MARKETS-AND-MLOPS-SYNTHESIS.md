# Bib87 Corpus Expansion & Unified Bib122 Synthesis (JEV, NBA, Markets, MLOps)

Date: 2026-12-08 (UTC)
Source Tool: `literature-search-arxiv` (Atom metadata for `87/87` unique expansion entries, `0` retracted/missing; full primary PDF text extracted across `8` core mathematical papers spanning `240` pages)
Machine Receipt: [bib87_expansion_verified_receipt.json](file:///home/antigravity/Beexly/Sports/docs/arxiv-program/research/2026-12-08/bib87_expansion_verified_receipt.json)
Trainer Feed: [bib87_jev_nba_markets_mlops_2026_12_08.jsonl](file:///home/antigravity/Beexly/Sports/brain/feeds/2026-12-08/bib87_jev_nba_markets_mlops_2026_12_08.jsonl)
Unified MCP Catalog: [bib87-corpus-expansion.ts](file:///home/antigravity/Beexly/Sports/packages/mcp-equations-server/src/bib87-corpus-expansion.ts)

---

## 1. Corpus Closure Overview

Combining the prior pushed `35`-entry core ([bib35-verified-bibliography.ts](file:///home/antigravity/Beexly/Sports/packages/mcp-equations-server/src/bib35-verified-bibliography.ts)) with the `87` newly verified arXiv works yields a unified **`122`-entry** bibliography (`123` submitted BibTeX entries minus `1` duplicate `2603.17866`). Every entry carries pure 7-bit ASCII NFKD author transliteration, canonical `https://arxiv.org/abs/<id>` URLs, verified PDF SHA-256 checksums for primary mathematical works, and honest wiring status:

- `WIRED_LIVE`: `10` core papers directly powering live Python & Layer-4/Sniper-5 gates.
- `WIRED_TS_REPAIRED`: `5` papers whose `packages/data-ingestion/src/*.ts` files were upgraded from template stubs to real paper math (preserving all `inventory.json` symbols).
- `EXISTING_PYTHON_OR_TS_WIRED`: `21` papers already referenced inside verified Python/TypeScript engine modules.
- `GSI_CLINICAL_SEPARATED`: `4` clinical/EEG papers strictly ring-fenced (`productionWeight: 0.0`, `wiredModules: []`, zero consumer GSE usage per `AGENTS.md` Doctrine #7).
- `UNTESTED - QUEUED FOR EVALUATION`: `47` remaining papers indexed under `LEARN_AND_REASON_ONLY` with `production_weight: 0.0`.

---

## 2. Four-Pillar Synthesis & Verified Mathematical Kernels

### Pillar A - JEV Typed Decision Models, Calibration, Escalation & Forecaster Consistency (`22` papers)
Primary extracted works:
- Sifa et al. (`2612.07552v1`, `https://arxiv.org/abs/2612.07552v1`): Restricted readout `q_j = p_{t_j} / Z = softmax(z_S / T)` separates declared decision mass `Z` from vocabulary leakage `1 - Z`. Demonstrates why correctness-only RL collapses discrimination AUROC even after temperature scaling lowers ECE, requiring strictly proper Brier reward `r_Brier = 1 - sum_k (q_k - 1[k == y])^2`.
- Li et al. (`2609.26550v6`, `https://arxiv.org/abs/2609.26550v6`): JEV-as-a-Judge selective cascade (`ACCEPT_JEV` if symmetric `q_max >= tau`, else `ESCALATE_FRONTIER` to stronger judge or for derived math/code/adversarial inputs).
- Lacombe et al. (`2508.15050v1`, `https://arxiv.org/abs/2508.15050v1`): Extended ungrounded reasoning worsens calibration via overconfidence; guarded by adaptive logit temperature inflation beyond baseline thinking budgets.
- `2412.18544v2` (`https://arxiv.org/abs/2412.18544v2`): No-arbitrage consistency checks across complementarity, Frechet-Hoeffding conjunction bounds, Bayes product, and Law of Total Probability.
- Wired module: [jev_typed_decision_and_escalation_gate.py](file:///home/antigravity/Beexly/Sports/intelligence/jev/jev_typed_decision_and_escalation_gate.py) and optional `SniperCandidate` gates in [gse_sniper_card.py](file:///home/antigravity/Beexly/Sports/scripts/ops/gse_sniper_card.py).

**GSI Clinical Ring-Fence (`4` papers - `GSI_CLINICAL_SEPARATED`):**
- `2611.31875v1` (`https://arxiv.org/abs/2611.31875v1`) - *EEG-Jev: A Unified Single-Pass Decision Model for EEG*
- `2610.24692v1` (`https://arxiv.org/abs/2610.24692v1`) - *Native Probability Outputs for Clinical Triage*
- `2610.35721v1` (`https://arxiv.org/abs/2610.35721v1`) - *Can JEV Support Clinical Trial Criteria Assessment?*
- `2612.09244v1` (`https://arxiv.org/abs/2612.09244v1`) - *System One Decision Models Match or Outperform LLMs in Physician-Validated Rubric Grading*

Remaining Pillar A `UNTESTED - QUEUED FOR EVALUATION` IDs (`14` papers): `https://arxiv.org/abs/2609.37647v2`, `https://arxiv.org/abs/2610.17309v2`, `https://arxiv.org/abs/2611.11480v1`, `https://arxiv.org/abs/2610.02267v1`, `https://arxiv.org/abs/2609.23986v1`, `https://arxiv.org/abs/2611.37474v1`, `https://arxiv.org/abs/2609.29769v3`, `https://arxiv.org/abs/2611.17167v1`, `https://arxiv.org/abs/2610.11978v1`, `https://arxiv.org/abs/2609.30216v1`, `https://arxiv.org/abs/2609.30186v2`, `https://arxiv.org/abs/2609.23136v2`, `https://arxiv.org/abs/2611.03371v1`, `https://arxiv.org/abs/2506.00723v1`.

### Pillar B - NBA Vacated Minutes, Box-Score Gaussian Copula & Player Impact (`11` papers)
Primary extracted works:
- Guan & Zhou (`2611.34688v1`, `https://arxiv.org/abs/2611.34688v1`): Cosine role similarity over standardized `(3PA/min, AST/min, REB/min)` shifts teammate minutes by `+0.63` min per within-case SD (`0.58`) holding `min(p90, 40)` headroom caps, while team role-output / final-margin effects failed significance (`p = 0.070`, enforced via `team_margin_signal_active = False`).
- Watts (`2611.10152v2`, `https://arxiv.org/abs/2611.10152v2`): Strictly causal (`>= 20` prior games) Gaussian copula over mid-rank pseudo-observations `u = r/(n+1)`, normal scores `z = Phi^{-1}(u)`, nearest-PD unit-diagonal `R_hat`, and seeded Monte Carlo quantile mapping for joint `(PTS, REB, AST)` exceedance.
- `2608.11228v6` (`https://arxiv.org/abs/2608.11228v6`) (`Pillar-C` / NBA injury crossover helper): Separates between-player baseline frailty from within-player acute workload spikes.
- Wired module: [nba_role_vacancy_and_boxscore_copula.py](file:///home/antigravity/Beexly/Sports/intelligence/nba/nba_role_vacancy_and_boxscore_copula.py) and re-exports in [nba_sgp_and_portfolio_kelly.py](file:///home/antigravity/Beexly/Sports/intelligence/nba/nba_sgp_and_portfolio_kelly.py).
- Remaining NBA entries (`2608.19454v2`, `2605.24056v1`, `2610.35473v1` existing JSON registries; `2612.03168v1`, `2611.33820v1`, `2609.33752v2`, `2405.10453v2`, `2406.08749v2`, `2611.40744v2` queued `UNTESTED - QUEUED FOR EVALUATION`). Canonical URLs: `https://arxiv.org/abs/2608.19454v2`, `https://arxiv.org/abs/2605.24056v1`, `https://arxiv.org/abs/2610.35473v1`, `https://arxiv.org/abs/2612.03168v1`, `https://arxiv.org/abs/2611.33820v1`, `https://arxiv.org/abs/2609.33752v2`, `https://arxiv.org/abs/2405.10453v2`, `https://arxiv.org/abs/2406.08749v2`, `https://arxiv.org/abs/2611.40744v2`.

### Pillar C - Prediction Markets, Profit-Bias Identity, Kalshi Parlay Drag & Sports Models (`39` papers)
Primary extracted works:
- Dmochowski (`2609.06739v1`, `https://arxiv.org/abs/2609.06739v1`): Exact Proposition 1 decomposition of bookmaker profit `E[pi(s)] = (1-phi)/2 + 2*(1+phi)*(theta*lambda + F_m*Fbar_m*delta)` into balanced hold, price shading x public lean, and outcome-handle covariance.
- Moshrefi (`2607.14430v1`, `https://arxiv.org/abs/2607.14430v1`): Time-to-expiry Prelec step calibration distortion near settlement (`<= 10` min) and geometric leg-count parlay markup `C_hat(p) = p - delta * p * (1 - p)`.
- `2609.01337v1` (`https://arxiv.org/abs/2609.01337v1`): LEAP closed-form tempered log-odds Bayesian update with per-item LOO audit deltas.
- Repaired TypeScript modules in `packages/data-ingestion/src/`: `2609-06739v1-market-feed.ts`, `2602-16830v1-injury-risk.ts`, `2605-16066v1-calibration.ts`, `2609-01337v1-calibration.ts`, `2508-15956v1-market-feed.ts`.
- Wired Python module: [prediction_market_profit_bias_and_parlay_gate.py](file:///home/antigravity/Beexly/Sports/intelligence/calibration/prediction_market_profit_bias_and_parlay_gate.py).
- Remaining canonical URLs in Pillar C: `https://arxiv.org/abs/2607.06166v3`, `https://arxiv.org/abs/2601.18774v4`, `https://arxiv.org/abs/2604.17194v1`, `https://arxiv.org/abs/2605.16066v2`, `https://arxiv.org/abs/2607.00164v1`, `https://arxiv.org/abs/2609.33257v1`, `https://arxiv.org/abs/2607.01722v2`, `https://arxiv.org/abs/2508.15956v1`, `https://arxiv.org/abs/2303.06021v4`, `https://arxiv.org/abs/2410.21484v1`, `https://arxiv.org/abs/2607.24573v1`, `https://arxiv.org/abs/2607.17765v1`, `https://arxiv.org/abs/2609.12495v1`, `https://arxiv.org/abs/2609.14907v1`, `https://arxiv.org/abs/2608.11228v6`, `https://arxiv.org/abs/2602.16830v1`, `https://arxiv.org/abs/2502.02785v2`, `https://arxiv.org/abs/2601.21981v1`, `https://arxiv.org/abs/2608.30227v2`, `https://arxiv.org/abs/2609.11224v1`, `https://arxiv.org/abs/2610.05961v2`, `https://arxiv.org/abs/2604.11786v1`, `https://arxiv.org/abs/2604.18210v1`, `https://arxiv.org/abs/2503.19809v1`, `https://arxiv.org/abs/2609.04803v2`, `https://arxiv.org/abs/2608.09887v1`, `https://arxiv.org/abs/2602.12080v2`, `https://arxiv.org/abs/2511.18248v2`, `https://arxiv.org/abs/2511.18730v1`, `https://arxiv.org/abs/2607.11548v1`, `https://arxiv.org/abs/2610.11571v1`, `https://arxiv.org/abs/2606.06353v1`, `https://arxiv.org/abs/2610.36183v1`, `https://arxiv.org/abs/2608.21530v1`, `https://arxiv.org/abs/2602.19513v2`, `https://arxiv.org/abs/2505.02170v4`.

### Pillar D - Autonomous MLOps, Multi-Objective Drift Retraining & Embedded Provenance (`15` papers)
Primary extracted works:
- Valli & Ji (`2611.10313v1`, `https://arxiv.org/abs/2611.10313v1`): DARE sequential drift-aware retraining restricted to `{defer, fine_tune}` under locked LinUCB policy and normalized cost/deferral reward Eq. (3).
- TRACES (`2610.39981v1`, `https://arxiv.org/abs/2610.39981v1`): Deterministic SHA-256 DAG provenance chaining payloads to sorted upstream hashes.
- Wired module: [mlops_drift_lineage_memory_hub.py](file:///home/antigravity/Beexly/Sports/intelligence/ops/mlops_drift_lineage_memory_hub.py).
- Remaining Pillar D canonical URLs (`2609.31191v1` existing TS reference; `12` queued `UNTESTED - QUEUED FOR EVALUATION`): `https://arxiv.org/abs/2609.35316v3`, `https://arxiv.org/abs/2609.31191v1`, `https://arxiv.org/abs/2610.23506v1`, `https://arxiv.org/abs/2611.37206v1`, `https://arxiv.org/abs/2611.33700v2`, `https://arxiv.org/abs/2609.21162v1`, `https://arxiv.org/abs/2608.17824v1`, `https://arxiv.org/abs/2610.01282v1`, `https://arxiv.org/abs/2507.13892v2`, `https://arxiv.org/abs/2611.25884v1`, `https://arxiv.org/abs/2604.01954v1`, `https://arxiv.org/abs/2608.29615v2`, `https://arxiv.org/abs/2609.08184v1`.
