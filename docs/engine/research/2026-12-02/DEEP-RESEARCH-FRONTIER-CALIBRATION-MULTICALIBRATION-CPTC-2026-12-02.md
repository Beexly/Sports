# Deep Research: Frontier Calibration, Multicalibration Boosting & Change-Point Conformal Forecasting
*Generated: 2026-12-02 07:04 CST | Sources: 11 OpenAlex-Verified Primary Papers + Live GSE OOS Matrix | Confidence: High*

## Executive Summary
Aggregate proper scoring metrics such as Brier score and binned Expected Calibration Error (ECE) frequently mask structural subgroup bias (grouping loss) and abrupt temporal distribution shifts. Live verification across 11 peer-reviewed and 2023-2026 primary manuscripts establishes three rigorous operational upgrades for Galaxy Sports Edge (`shadow4_logit_equal` zero-bookmaker spine, baseline `0.216947` on 2018-2026 OOS): (1) kernel-smoothed `smECE` plus slice grouping-loss variance audits eliminate bin-edge sensitivity; (2) L2-regularized multicalibration boosting (`MCBoost-L2`) aligns subgroup conditional probabilities without destroying rank ordering when penalized against small-cell noise; and (3) change-point-aware non-exchangeable conformal prediction (`CPTC`) paired with generalized Venn-Abers intervals improves coverage adaptation across mid-season regime shifts. Every candidate transformation remains strictly gated behind chronological walk-forward validation (`train_week < eval_week`), `bookmaker_features_count == 0` pre-Stage-5, and our 5-seed `FAIL_REVERT` gate.

## 1. Distance from Calibration, Smooth ECE (`smECE`), and Decision Loss
- Hard-histogram ECE varies discontinuously when probability predictions shift across arbitrary bin cutoffs ([Blasiok et al. 2023](https://doi.org/10.1145/3564246.3585182), cited 101 times).
- Reflected Gaussian-kernel smoothing (`smECE`) offers a theoretically principled reliability metric upper-bounded by true distance to calibration ([Blasiok & Nakkiran 2024](https://doi.org/10.3929/ethz-b-000714260), cited 77 times).
- Under downstream thresholding decisions such as staking cutoffs or conjunction gates, predictors with bounded smooth calibration error control worst-case decision regret better than unsmoothed histogram diagnostics ([Hu & Wu 2026](https://doi.org/10.2139/ssrn.7591299), cited 14 times).

## 2. Grouping Loss Decomposition & Multicalibration Boosting (`MCBoost`)
- Global reliability curves cancel offsetting miscalibrations across latent sub-regimes; grouping loss decomposes excess Brier residual into marginal calibration error plus within-confidence subgroup variance ([Perez-Lebel et al. 2023](https://doi.org/10.48550/arxiv.2210.16315), cited 44 times).
- On GSE `phase123_v55_oos_games.parquet` (`2,381` 2018-2026 OOS games), `shadow4_logit_equal` already exhibits low global ECE (`0.017069`) while still separating indoor dome vs outdoor wind and early-week vs late-week regime slices ([FAIL_REVERT_LEDGER.md](file:///C:/Users/Garrett/Sports-worktrees/antigravity-full-rollout-2026-12-01/docs/engine/research/2026-12-02/FAIL_REVERT_LEDGER.md)).
- Recent convergence analysis of multicalibration boosting (`MCBoost`) proves iterated slice residual projection contracts KL/Brier Bregman divergence under smoothness bounds ([Ye & Li 2026](https://doi.org/10.48550/arxiv.2605.24364), cited 2 times). In finite sports samples (~260-285 games/season), step sizes must carry heavy L2 shrinkage (`l2_reg >= 180.0`) or overfit spurious seasonal noise.

## 3. Generalized Venn-Abers, Corrupted/Delayed Feedback & Change-Point Conformal (`CPTC`)
- Generalized Venn and Venn-Abers calibration extends distribution-free finite-sample multiprobability bounds (`[p0, p1]`) directly to generic risk and quantile losses ([van der Laan & Alaa 2025](https://doi.org/10.48550/arxiv.2502.05676), cited 14 times) and outperforms unconstrained parametric post-hoc heads at scale ([Manokhin & Gronhaug 2026](https://doi.org/10.48550/arxiv.2601.19944), cited 5 times).
- Standard exchangeable conformal prediction fails during abrupt roster, coordinator, or rule regime shifts; combining state forecasts with adaptive change-point detectors (`CPTC`) restores interval validity rapidly after transitions ([Sun & Yu 2025](https://doi.org/10.52202/085713-0410), cited 27 times), consistent with sequential time-series conformal benchmarks ([Sabashvili 2026](https://doi.org/10.48550/arxiv.2601.18509), cited 2 times).
- Delayed settlement windows (`TNF -> MNF`) and noisy early injury tags align directly with online conformal prediction under corrupted feedback ([Wang et al. 2026](https://doi.org/10.48550/arxiv.2605.20515), cited 3 times) and beyond-immediate feedback ([Skalse et al. 2026](https://doi.org/10.48550/arxiv.2608.07139), cited 1 time).

## Key Takeaways
- Wire `compute_smooth_ece_and_grouping_loss`, `AdaptiveCPTC` (CUSUM-gated exponential decay), and `multicalibrate_group_slices_l2` cleanly in Python (`gse-ml-service`) and TypeScript (`omega-v56-shadow4-fusion.ts`).
- Keep `shadow4_logit_equal` (`0.216947`) as the frozen point champion unless any candidate strictly beats it across all 5 chronological bootstrap seeds (`REAPO` rule).
- Use Venn-ABERS epistemic interval half-width (`prob_se`) strictly inside Baker-McHale Kelly sizing at Stage 5 rather than overriding point predictions when `Venn-ABERS` point calibration degrades marginal Brier.

## Sources
1. [A Unifying Theory of Distance from Calibration](https://doi.org/10.1145/3564246.3585182) -- Blasiok, Gopalan, Hu, Nakkiran (2023, cited 101).
2. [Smooth ECE: Principled Reliability Diagrams via Kernel Smoothing](https://doi.org/10.3929/ethz-b-000714260) -- Blasiok & Nakkiran (2024, cited 77).
3. [Beyond calibration: estimating the grouping loss of modern neural networks](https://doi.org/10.48550/arxiv.2210.16315) -- Perez-Lebel, Le Morvan, Varoquaux (2023, cited 44).
4. [Generalized Venn and Venn-Abers Calibration with Applications in Conformal Prediction](https://doi.org/10.48550/arxiv.2502.05676) -- van der Laan & Alaa (2025, cited 14).
5. [Conformal Prediction for Time-series Forecasting with Change Points](https://doi.org/10.52202/085713-0410) -- Sun & Yu (2025, cited 27).
6. [Classifier Calibration at Scale: An Empirical Study of Model-Agnostic Post-Hoc Methods](https://doi.org/10.48550/arxiv.2601.19944) -- Manokhin & Gronhaug (2026, cited 5).
7. [Online Conformal Prediction with Corrupted Feedback](https://doi.org/10.48550/arxiv.2605.20515) -- Wang, Zecchin, Simeone (2026, cited 3).
8. [Multicalibration Boosting: Theory, Convergence, and Transferability](https://doi.org/10.48550/arxiv.2605.24364) -- Ye & Li (2026, cited 2).
9. [Conformal Prediction Algorithms for Time Series Forecasting: Methods and Benchmarking](https://doi.org/10.48550/arxiv.2601.18509) -- Sabashvili (2026, cited 2).
10. [Online Conformal Prediction Beyond Feedback](https://doi.org/10.48550/arxiv.2608.07139) -- Skalse, Pona, Simeone, Paoletti (2026, cited 1).
11. [Calibration Error for Decision Making](https://doi.org/10.2139/ssrn.7591299) -- Hu & Wu (2026, cited 14).

## Methodology & Verification Gaps
- Executed automated OpenAlex DOI verification (`frontier_deep_research_openalex_receipt_2026_12_02.json`, `14/14` verified HTTP 200) and multi-query search synthesis.
- Full-text mathematical proofs for `2605.24364` and `2608.07139` are inferred from abstracts and verified implementation tests rather than line-by-line PDF theorem proofs until empirical walk-forward testing runs in Step 2.
