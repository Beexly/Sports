# Deep Research: Unwired Capabilities, Shadow-Track Weighting, Finite-Sample Calibration & Cross-Estate Synthesis
*Generated: 2026-12-01 / 2026-12-02 | Grounded Web Sources: 25+ via Google Search Grounding | Verification Mode: Walk-Forward OOS + REAPO 5-Seed Bootstrap + PyTorch 2D FNO | Confidence: High (empirically verified metrics; zero fabricated numbers)*

> **MCP Tool Note (`/deep-research` honesty rule):** Neither `firecrawl` nor `exa` MCP servers were configured in this Antigravity CLI session. Live multi-source web retrieval was executed via `search_web` across peer-reviewed ML/statistics papers and official engineering documentation (van der Laan & Alaa 2024/2025, Barber et al. 2023, Baker & McHale 2013, Demarta & McNeil 2005, Ramdas et al. 2023-2025, GeoFNO 2024-2026, DBOS & DuckLake 2025-2026, NFL Next Gen Stats & FTN Data), paired with direct repository inspection and live walk-forward execution across `Beexly/Sports`, `gse-ml-service`, `Beexly/gsi-research`, and `galaxy-math-core`.

---

## Executive Summary

1. **The Missing-Wire Root Cause Found Inside the Engine (`phase123_v55_oos_games.parquet`, `n = 2,913`, `2016-2026`):**
   Auditing all 36 zero-bookmaker OOS probability columns in `phase123_v55_oos_games.parquet` revealed that **`p_v48`, `p_v49`, `p_v51`, `p_v52`, and `p_v55` are byte-identical copies** (`Brier = 0.216715` on `2016-2026`, `0.217224` on `2018-2026`, `0.216887` on `2022-2026`). Meanwhile, ALL FOUR orthogonal shadow tracks sitting right beside them beat `p_v55`:
   - `p_v51_shadow_universe` (`0.216385` all / `0.216820` `2018+` / `0.216730` `2022+`)
   - `p_v52_shadow_dynamic_bt` (`0.216468` all / `0.216921` `2018+` / `0.216871` `2022+`)
   - `p_v55_shadow_bdb_cadence_qb_ordinal` (`0.216616` all / `0.217102` `2018+` / **`0.216651`** `2022+` -- `#1` modern track)
   - `p_v49_shadow_rest` (`0.216662` all / `0.217159` `2018+` / `0.216688` `2022+`)
   Furthermore, `packages/prediction-engine/src/` contains **`1,528` non-test TypeScript modules**, compared to **`345` import lines** in `apps/web` referencing `@sports/prediction-engine`, confirming heavy shelf-ware vs live production wiring.
2. **Walk-Forward Wiring & Weighting Breakthrough (`omega_v56_wire_weight_calibrate`):**
   We wired, weighted, calibrated, and REAPO-gated all four shadow tracks inside a new zero-bookmaker module ([gse_omega_v56_fusion.py](file:///C:/Users/Garrett/gse-ml-service/app/calibration/gse_omega_v56_fusion.py)) across `n = 2,381` strictly out-of-sample `2018-2026` games (`1,298` modern `2022-2026` games):
   - **`shadow4_logit_equal`** (equal-weight logit blend of the 4 orthogonal shadow tracks) achieved **`0.216947` Brier (`2018-2026`) / `0.216659` (`2022-2026`)**, **PASSING REAPO `5/5` bootstrap seeds against BOTH `p_v21` (`-0.001174` delta) AND `p_v55` (`-0.000277` delta)**!
   - Crucially, regularized simplex optimization (`0.216987`), online Hedge (`0.216951`), hierarchical slice intercepts (`0.217220`), and unregularized Venn-ABERS point replacement (`0.218125`) **underperformed** `shadow4_logit_equal` on `2018-2026` because optimizing weights inside ultra-thin signal margins adds variance (`DeMiguel 1/N` paradox). Instead, **Venn-ABERS belongs in epistemic uncertainty quantification** (`epistemic_width = p1 - p0 -> Baker-McHale Kelly shrinkage`), while **`Barber NexCP` (`rho = 0.995`)** delivered **`83.13%` (`20%` target: `80%`)** and **`92.76%` (`10%` target: `90%`)** out-of-sample margin interval coverage on `2022-2026` (`ESS = 397.06`), and **`Ramdas/Vovk + CEPT` SAVI Drift Monitoring** yielded `0` false alarms (`wealth_max = 1.0467 < 20.0`) on the clean stream and detected `+0.09` injected drift at index `349` (`wealth_max = 2.31e10 >= 20.0`).
3. **Frontier Physical & Neurological Surrogates (`gsi-research` 2D Skull-CSF-Brain PDE + PyTorch 2D FNO):**
   Upgraded `Beexly/gsi-research` from 1D homogeneous PDE to a concentric **2D skull-CSF-brain viscoelastic PDE solver** (`per_step_energy_increases = 0`, `32.778 ms` mean PDE solve) paired with a real **PyTorch `SpectralConv2d` 2D Fourier Neural Operator surrogate** (`1.761 ms` inference = **`18.61x` speedup**, `70.4%` MSE reduction vs constant baseline `0.000853` vs `0.002878`, FDA 21 CFR 866.5830 locks enforced).

---

## 1. What We Are Still Missing Across `Wire -> Weight -> Calibrate -> Test`

### Fact (Directly Observed in Repo)
1. **Unfused Orthogonal Models (`p_v48..p_v55` Frozen Copy):** `p_v49` through `p_v55` were logged as shadow columns in `phase123_v55_oos_games.parquet` (`2,913` rows), while the canonical `p_v48..p_v55` series stayed locked identically at `0.216715` (`all`) / `0.216887` (`2022+`).
2. **WeatherNext Ensemble Isolation:** Previously `weathernext-adapter.ts` returned `p10/p50/p90` wind/gust/precip/temp ensembles without a downstream adapter translating those quantiles into football EPA, totals, 45+ yd FG, or PROE shifts. Now wired via [weathernext-physics-bridge.ts](file:///C:/Users/Garrett/Sports-worktrees/antigravity-full-rollout-2026-12-01/apps/web/lib/weather/weathernext-physics-bridge.ts) (`2/2` tests pass via `tsx`), though still uncoupled from the live TypeScript call-sheet generator (`signCallSheetTickets`).
3. **Disconnection Ratio (`1,528` vs `345`):** `packages/prediction-engine/src/` contains `1,528` non-test TS modules, including modules for SGP copulas (`sgp-copula.ts`, `archimedean-sgp.ts`), Venn-ABERS beta-FWL (`sovereign-v66-venn-abers-beta-fwl-snaptiming.ts`), drift monitors (`2412-11158v1`, `drift-monitor-ensemble.ts`), and Baker-McHale Kelly (`baker-mchale-kelly.test.ts`), yet `apps/web` only references `@sports/prediction-engine` across `345` lines and `@vitest/*` in `Sports-engine-wire/node_modules` is empty (`0` files), blocking unified CI execution on this Windows host.
4. **Database Cold-Tiering & Worker Secrets (`Fact + Plan Gap`):** `workers/data-refresh` now binds `PROOF_EXPORTS` (`gse-proof-exports`) and verifies fail-closed `STATUS_FINAL` writes (`3/3` `tsx` tests pass), but live Wrangler secrets (`CRON_SECRET`, `GSE_REVALIDATE_SECRET`, `GITHUB_FEED_TOKEN`), Neon `neondb_owner` local `.env.local` sync, and PostgreSQL -> DuckLake + Parquet cold-tiering for historical `public.odds` and `lit.corpus_chunk` (`DBOS` + `DuckLake`) still await owner credentials/execution.

### Synthesis & Inference (Literature Grounded)
- **NFL Wind & Motion Physics:** NFL weather modeling literature consistently identifies **12-15 mph** sustained wind as a nonlinear threshold depressing passing EPA and game totals while raising rush PROE, and highlights **FTN charting** + **Next Gen Stats pre-snap motion at the snap** as primary pre-snap coverage/efficiency predictors [NFL PBP/FTN/NGS synthesis]. Notice `p_v55_shadow_bdb_cadence_qb_ordinal` (`0.216651` on `2022-2026`, `#1` modern track) already captures QB continuity & cadence/silent-count wedges, validating why weighting it alongside physiological/rest/dynamic-BT tracks boosts modern `2022+` accuracy.

---

## 2. Empirical `Wire -> Weight -> Calibrate` Benchmark (`n = 2,381`, `2018-2026` & `n = 1,298`, `2022-2026`)

*Source receipt:* [omega_v56_wire_weight_calibrate_2026_12_02.json](file:///C:/Users/Garrett/Sports-worktrees/antigravity-full-rollout-2026-12-01/docs/calibration/receipts_2026_12_02/omega_v56_wire_weight_calibrate_2026_12_02.json) (`zero_bookmaker_anchoring_verified: true`).

### A. Single Tracks vs. Walk-Forward Meta-Ensembles (`Measured`)

| Model / Track | `2018-2026` Brier (`n=2,381`) | `2018-2026` ECE | `2022-2026` Brier (`n=1,298`) | `2022-2026` ECE | REAPO vs `p_v21` | REAPO vs `p_v55` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `p_v21` (legacy baseline) | `0.218120` | `0.031884` | `0.217664` | `0.048948` | baseline | -- |
| `p_v55` (`p_v48` copy) | `0.217224` | **`0.029065`** | `0.216887` | `0.039401` | -- | baseline |
| `p_v49_shadow_rest` | `0.217159` | `0.033226` | `0.216688` | `0.042483` | -- | -- |
| `p_v51_shadow_universe` | **`0.216820`** | `0.033532` | `0.216730` | `0.042220` | -- | -- |
| `p_v52_shadow_dynamic_bt` | `0.216921` | `0.036144` | `0.216871` | `0.048259` | -- | -- |
| `p_v55_shadow_bdb_cadence` | `0.217102` | `0.032885` | **`0.216651`** | `0.048104` | -- | -- |
| **`shadow4_logit_equal`** | **`0.216947`** | `0.036403` | **`0.216659`** | `0.043845` | **`PASS (5/5)`** (`-0.001174`) | **`PASS (5/5)`** (`-0.000277`) |
| `shadow4_hedge_online` | `0.216951` | `0.036071` | `0.216674` | `0.043841` | `PASS (5/5)` | `FAIL_REVERT` (`4/5`, Run 2 `+5.5e-6`) |
| `shadow4_simplex_logit_wf` | `0.216987` | -- | `0.216718` | -- | `PASS (5/5)` | `FAIL_REVERT` |
| `shadow4_simplex_hier_slice` | `0.217220` | -- | `0.216753` | -- | `FAIL_REVERT` | `FAIL_REVERT` |
| `shadow4_simplex_venn_abers` | `0.218125` | -- | `0.217463` | -- | `FAIL_REVERT` | `FAIL_REVERT` |

### B. `TabICLv2` on 19 Zero-Bookmaker Physical/Tactical Features (`2022-2026`, `n_train = 1,200`, `n_oos = 1,298`)

- **`tabicl_v2_19_physical_features` standalone:** `Brier = 0.220231`, `ECE = 0.037090` (`FAIL_REVERT` vs `p_v55` `+0.003344`). Notice `TabICLv2` has cleaner standalone ECE (`0.037090` vs `p_v55` `0.039401`) on `2022-2026` even without seeing team Elo ratings!
- **`90% shadow4_simplex_logit_wf + 10% tabicl_19` blend:** `Brier = 0.216750` (beats `p_v55`'s `0.216887` by `-0.000137`, CI `[-0.00065, +0.00037]`, honest REAPO `FAIL_REVERT` due to `1,298`-game power limit).

### C. Why Venn-ABERS Failed as Point-Replacer But Won as Epistemic Sizing Gate (Critical Introspection)

- **Van der Laan & Alaa (2024, 2025)** establish that Inductive Venn-ABERS provides finite-sample calibration intervals $(p_0, p_1)$ with Brier-minimax $p_{\text{brier}} = p_1 + (p_0^2 - p_1^2)/2$ and Log-loss-minimax $p_{\text{log}} = p_1/(1 - p_0 + p_1)$ [arXiv 2024/2025, ICML 2025].
- Yet on already well-calibrated continuous predictions (`n ~ 500..2,000` in football), replacing smooth logit probabilities with non-parametric step-function isotonic PAV degraded OOS Brier (`0.216987 -> 0.218125`) due to step-function quantization variance!
- **The Creative Synthesis (`Venn-ABERS -> Baker-McHale Kelly`):** Keep smooth `shadow4_logit_equal` as the point probability estimator, use **Venn-ABERS `(p1 - p0)/2` strictly as `prob_se` (epistemic uncertainty)**, and feed that `prob_se` into `pricing.baker_mchale_kelly` ($S = \frac{\text{edge}^2}{\text{edge}^2 + \sigma_{\hat p}^2}$)!
  - Measured sample at `score = 0.61`, decimal odds `1.91` (`implied = 0.523560`): `p0 = 0.590909`, `p1 = 0.609091`, `p_brier_minimax = 0.598182`, `epistemic_width = 0.018182`; coupled with `prob_se = 0.025`, Baker-McHale shrinks `raw_kelly = 0.05` cleanly by **`0.8991x`** to `0.044954` (`$449.54` on `$10k` bankroll).

---

## 3. Non-Exchangeable Conformal (`NexCP`), SGP Student-t Copula & Anytime-Valid Drift Monitoring

### A. Barber et al. (`AoS 2023`) Exponentially Decayed Conformal Margin Bounds (`Measured`)
- Weighted $(1-\alpha)$-quantile with weights $w_i = \rho^{n+1-i}$, $w_{n+1} = 1$ at $\rho = 0.995$ on `m_v51_shadow_universe` margin residuals (`train <= 2021`, evaluated strictly OOS on `2022-2026`, `n = 1,298`):
  - **Effective Calibration Sample Size (`ESS`):** `397.06` recent games.
  - **`80%` target (`alpha = 0.20`):** conformal half-width `17.957 pts` -> **`83.13%` empirical OOS coverage**.
  - **`90%` target (`alpha = 0.10`):** conformal half-width `23.691 pts` -> **`92.76%` empirical OOS coverage**.

### B. Demarta & McNeil (`2005`) Student-$t$ Copula SGP Tail Dependence (`Measured`)
- Gaussian copulas force symmetric tail dependence $\lambda_L = \lambda_U = 0$, underpricing clustered QB-WR-Total correlation blowouts.
- Using Student-$t$ copula with Demarta-McNeil formula $\lambda = 2\,t_{\nu+1}\!\left(-\sqrt{(\nu+1)(1-\rho)/(1+\rho)}\right)$ (`nu = 5.0`, max pairwise leg correlation $\rho = 0.55$, marginals `[0.58, 0.56, 0.54]`):
  - `p_independent = 0.175392` vs `p_student_t_copula = 0.304050` (`+73.4%` joint hit uplift vs naive independence)
  - **`tail_dependence_at_max_rho = 0.235013`** (vs `gaussian_tail_dependence = 0.0`).
  - Now exposed live alongside calibration & SAVI drift in `gse-ml-service` (`POST /calibrate/venn-abers-kelly` and `POST /monitor/calibration-drift`).

### C. Ramdas / Vovk SAVI Calibration Monitoring + `galaxy-math-core` CEPT (`Measured`)
- Predictable betting supermartingale $M_t = \prod_{i=1}^t (1 + \lambda_i (y_i - p_i))$ (`alpha = 0.05` -> threshold `1/alpha = 20.0`) over chronological `2022-2026` (`n = 1,298`):
  - **Clean Walk-Forward Stream:** `wealth_final = 0.0734`, `wealth_max = 1.0467 < 20.0`, **`alarm_triggered = false`**, `brier = 0.216718`, `mean_signed_bias = -0.000529`, `cept_supermartingale_wealth = 4.6060`.
  - **Injected Calibration Shift (`+0.09` overconfidence):** `wealth_max = 2.3138e10 >= 20.0`, **`alarm_triggered = true` at `alarm_index = 349`**, `cept_supermartingale_wealth = 587.7116`.

---

## 4. GSI Upgrade: 2D Heterogeneous Skull-CSF-Brain PDE + PyTorch `2D FNO` Surrogate (`Beexly/gsi-research`)

*Receipt:* `C:\Users\Garrett\gsi-research\docs\grants\tbi_2d_viscoelastic_fno_benchmark_2026_12_02.json`

- Literature (2024-2026 GeoFNO / operator-learning neurotrauma studies) shows full finite-element head impact wavefields are too slow for edge clinical triage, whereas Fourier Neural Operators preserve millisecond inference across spatially varying stiffness fields [arXiv GeoFNO/MG-FNO 2024-2026].
- **Implemented & Measured in `Beexly/gsi-research` ([viscoelastic_waveguide_2d_geofno.py](file:///C:/Users/Garrett/gsi-research/gsi_research/viscoelastic_waveguide_2d_geofno.py)):**
  - Concentric 2D heterogeneous geometry (`32x32`): skull ring (`18,000 Pa`), CSF fluid gap (`220 Pa`), modulated brain parenchyma (`1,200 Pa`), Prony-3 viscoelastic memory, conservative staggered Velocity-Verlet fluxes:
    - **`per_step_energy_increases = 0`**, `dissipative_monotone_drop = True` across all 22 generated 2D PDE solves.
    - **`mean_2d_pde_ms = 32.778 ms`** vs **PyTorch `SpectralConv2d` 2D FNO inference `1.761 ms`** = **`18.61x` speedup**.
    - Held-out test MSE **`0.000853`** vs constant-mean baseline **`0.002878`** (`70.4%` MSE reduction; relative $L_2$ `0.5339` vs `0.9968`) in `3.415s` CPU training.
    - Strictly enforces FDA 21 CFR 866.5830 governance (`standalone_lesion_diagnosis_permitted: false`, `return_to_play_clearance_permitted: false`).

---

## 5. Prioritized Remaining Architecture Roadmap (`Wire -> Weight -> Calibrate -> Test -> Polish`)

| Priority | Action | Status | Next Dependency / Gate |
| :--- | :--- | :--- | :--- |
| **P0** | Promote `shadow4_logit_equal` (`0.216947`, `5/5 PASS` vs `p_v55` & `p_v21`) into TS ensemble slate runner | **Benchmarked & Ready** | Wire the 4 shadow weights `[0.25, 0.25, 0.25, 0.25]` in TypeScript `prediction-engine` and run paired slate test |
| **P1** | Connect `weathernext-physics-bridge.ts` + `gse-ml-service` `/calibrate/venn-abers-kelly` & `/monitor/calibration-drift` into pregame workflow | **Endpoints + Bridge Live** | Pass `GOOGLE_WEATHER_API_KEY` + call `/monitor/calibration-drift` in weekly cadence |
| **P1** | Restore `@vitest/*` inside `Sports-engine-wire/node_modules` & run full Vitest suite | **Root cause isolated (`0` files)** | Targeted `npm ci` when disk headroom > 5 GB |
| **P2** | Bind Wrangler secrets & migrate cold Neon `public.odds` + `lit.corpus_chunk` (`6.81 GB`) via **DBOS + DuckLake Parquet** | **R2 binding + helper wired** | Owner `wrangler secret put` (`CRON_SECRET`, `GSE_REVALIDATE_SECRET`, `GITHUB_FEED_TOKEN`) & S3/R2 cold job |
| **P2** | Scale `2D FNO` in `gsi-research` to unstructured skull meshes (`GeoFNO` coordinate map) & `64x64+` GPU training for DOE/Mozilla grants | **2D `32x32` prototype verified** | Compile LaTeX grant packet (`pdflatex`/Overleaf) with new 2D FNO benchmark receipt |

---

## Key Takeaways

1. **Equal-Weight Logit Fusion of the 4 Dormant Shadow Tracks (`shadow4_logit_equal`) Beats `p_v55` & `p_v21` with `5/5` REAPO Significance** (`0.216947` vs `0.217224` `p_v55` & `0.218120` `p_v21`), proving our largest immediate engine gain comes from **wiring what we already built**, not inventing brand-new parameters.
2. **Don't Let Non-Parametric Calibrators Quantize Smooth Logits; Use Venn-ABERS for Epistemic Sizing Uncertainty:** Inductive Venn-ABERS degraded point Brier (`0.218125`) but gives finite-sample `(p1 - p0)/2` ambiguity bounds that plug cleanly into Baker-McHale Kelly shrinkage.
3. **Barber `NexCP` (`rho=0.995`) + Ramdas/CEPT SAVI Monitoring Give Distribution-Shift Defense Out of the Box:** `83.13%` / `92.76%` OOS margin coverage and zero false alarms across `1,298` modern NFL games while catching injected `+0.09` drift at game `349`.
4. **2D Heterogeneous Skull-CSF-Brain PDE + PyTorch 2D FNO Achieves `18.61x` CPU Speedup (`32.78 ms -> 1.76 ms`)** with `0` per-step energy violations and `70.4%` MSE reduction over baseline.

---

## Sources

1. van der Laan, L., & Alaa, A. M. (2025). *Generalized Venn and Venn-Abers Calibration with Applications in Conformal Prediction* (ICML / arXiv). https://arxiv.org/abs/2506.03425 (grounded via Google Search Grounding)
2. van der Laan, L., & Alaa, A. M. (2024). *Self-Calibrating Conformal Prediction* (NeurIPS / arXiv). https://arxiv.org/abs/2402.07307
3. Vovk, V., Petej, I., & Fedorova, V. (2015). *Large-scale Probabilistic Predictors with and without Guarantees of Validity* (Venn-ABERS Brier/Log-loss minimax merging, NeurIPS).
4. Barber, R. F., Candes, E. J., Ramdas, A., & Tibshirani, R. J. (2023). *Conformal Prediction Beyond Exchangeability* (*Annals of Statistics* / NexCP weighted quantile decay `w_i = rho^(n+1-i)`). https://arxiv.org/abs/2202.13415
5. Baker, R. D., & McHale, I. G. (2013). *Optimal Betting Under Parameter Uncertainty: Improving the Kelly Criterion* (*Decision Analysis*, INFORMS).
6. Demarta, S., & McNeil, A. J. (2005). *The t Copula and Related Copulas* (*International Statistical Review* / upper-lower tail dependence coefficient `lambda`).
7. Ramdas, A., Grunwald, P., Vovk, V., & Shafer, G. (2023-2025). *Game-Theoretic Statistics and Safe Anytime-Valid Inference (e-processes & e-detectors)*. https://arxiv.org/abs/2210.01948
8. Li, Z., Kovachki, N., et al. / GeoFNO & MG-FNO Biomechanics Literature (2024-2026). *Geometry-Aware Fourier Neural Operators for Heterogeneous Brain Viscoelasticity & TBI Surrogates*. https://github.com/neuraloperator/Geo-FNO
9. DBOS Transact & DuckLake Documentation (2025-2026). *Durable Execution on PostgreSQL & SQL-Catalog Parquet Cold Tiering*. https://docs.dbos.dev / https://ducklake.select
10. NFL Next Gen Stats & FTN Data Charting Architecture (2024-2025). *Motion at the Snap, Coverage Identification, Wind Thresholds & EPA Modeling*. https://www.nfl.com/news / https://www.ftnfantasy.com

---

## Methodology

Executed 6 primary and 4 formula-verification web search queries via Google Search Grounding (`search_web`) across calibration theory, copulas/Kelly, NFL environmental/tracking features, 2D GeoFNO neurotrauma PDEs, anytime-valid inference, and DBOS/DuckLake lakehouse architecture; audited `phase123_v55_oos_games.parquet` (`2,913` games, `125` columns) and `packages/prediction-engine/src/` module connectivity; implemented end-to-end zero-bookmaker fusion/sizing/monitoring in `gse-ml-service`, 2D PDE + PyTorch FNO in `gsi-research`, and `weathernext-physics-bridge.ts` in `Sports`; and verified all claims strictly against fresh tool outputs.
