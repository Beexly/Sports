# Wave AB Corpus Synthesis & NFL Benchmarks: 26 alphaXiv / arXiv Papers (2026-11-24)

- **Resolved Chat ID**: `?chatId=01a20c93-ad1d-7c9d-97d6-d2fcc3936cc6` is an alphaXiv UI query parameter (sign-in gated); all `26/26` underlying arXiv papers were ingested at full source equation depth.
- **Additive LanceDB Mind Index**: `20297` docs (`native_lancedb=True`)
- **Equation Matrix Sync**: `10067` equations (`EQ-WAB-001`..`EQ-WAB-010`, `matrix_sha256=2f942bf439ffdd32...`)
- **Live Production Wiring**:
  - `intelligence/features/wave_ab_hmm_trench_movement_and_sdr_kernels.py` (12 classes/functions across 15 papers)
  - `intelligence/models/wave_ab_credal_aggregation_coherence_and_scoring.py` (10 functions across 11 papers)
  - `intelligence/models/wave_aa_gse_omega_v3_foundry_engine.py` (`predict_matchup_with_credal_and_bregman`)
  - `intelligence/models/wave_z_gse_omega_v3_autoresearch_engine.py` (`run_locally_weighted_aci` export)

## 1. Benchmark A: 10-Season NFL Spine (`2016-2025`, `n=2,751`, Zero Market Lines)
- **Multi-Lag Elo SIR/SDR (`2606.24171`)**: scalar Elo Brier `0.22167` (`acc=0.6358`) vs SDR Brier `0.22146` (`acc=0.6405`, `DM z=-1.078`).
- **Multi-Rate Adaptive Online Bayes (`2607.20239`)**: `Brier=0.21824`, `LogLoss=0.62563`, `acc=0.6492` (vs best single family OIH Brier `0.21804`).
- **Joint Disagreement Aggregation (`2607.08744` / `2606.31020`)**: `Brier=0.21807`, `acc=0.6470`, `cox_slope=0.98305`.
- **Proper Scoring Suite (`2608.28482` & `2606.03332`)**: Spherical loss `0.25076`, Beta(0.5,0.5) loss `0.25272`, IPW-Tailored Bregman loss `4.14876`.
- **Credal Selective Gate (`2505.22332`) & Polytope Coherence (`2412.02777`)**: Full slate `acc=0.6492` (`Brier=0.21824`) vs non-straddling high-certainty subset (`n=1599`): **`acc=0.7192`, `Brier=0.19808`**, mean Binary-KL incoherence `0.000000`.
- **Locally-Weighted Margin ACI (`2106.00170`)**: 90% target -> `0.9004` realized (`min_local_cov=0.8829`).

## 2. Benchmark B: Real 2026 W1-W10 PBP (Train <= W5, Blind OOS >= W6)
- **Play-Call Sticky Covariate HMM (`2003.10791`, `2611.08445`, `2303.17863`, `2308.02414`)**: `8676` OOS plays across `1493` drives -> HMM Brier `0.20750` (`LogLoss=0.60364`) vs static logistic `0.20914` (`LogLoss=0.60777`, `DM z=-5.643`).
- **Catalytic-Prior 7-Class EP (`2409.04889`)**: Overall OOS LogLoss catalytic `1.39422` vs unsmoothed `1.37146`; sparse 4th-down/backed-up LogLoss `1.01936` vs `1.01099`.
- **Opponent-Adjusted Pass Rush/Block Ridge BT (`2604.01491`)**: Fit over `10600` 2026 pass plays; top pass-rush front `MIN` (`0.645`); Fast Resistance Laplacian (`2609.23668`, `n=8 < p=32`) Fiedler connectivity `0.01464`.

## 3. Complete 26-Paper Implementation Roster
1. `arXiv:2303.17863v2` (Javier Calvo, Carmen Armero, Luigi Spezia) -> `CovariateDrivenStickyHMM.stationary_and_sojourn_metrics` | `P_i(x) = [[p^{CC}, p^{CH}], [p^{HC}, p^{HH}]]; E[sojourn_H] = 1/(1 - p^{HH}); pi = pi*Gamma`
2. `arXiv:2308.02414v3` (Samuel Duffield, Samuel Power, Lorenzo Rimella) -> `CovariateDrivenStickyHMM.forward_filter_and_smooth` | `Predict_{k+1|k} = int K(x_{k+1}|x_k) Filter_k dx_k; Smooth_{k|K} backward recursion`
3. `arXiv:2611.08445v1` (Angel Daruna, Michael Cogswell, Caixia Shan) -> `CovariateDrivenStickyHMM.predict_masked_action_probs` | `P_eta(z'|z,x) propto exp(kappa*I[z'=z] + eta_{z'}^T x); p_theta(a|x,z) masked over feasible actions`
4. `arXiv:2603.17866v3` (Quang Nguyen, Ronald Yurko) -> `evaluate_step_and_turn_von_mises` | `S ~ N(X*beta_SL, sig^2); Theta ~ vonMises(2*arctan(alpha + X*beta_TA), kappa)`
5. `arXiv:2003.10791v1` (Marius Otting) -> `CovariateDrivenStickyHMM` | `L(theta) = delta * P(y_1) * Gamma^{(2)} * P(y_2) * ... * P(y_T) * 1`
6. `arXiv:2002.01193v2` (Marius Otting, Roland Langrock, Antonello Maruotti) -> `compute_gaussian_copula_hmm_emission` | `c_rho(u_1,u_2) = (1-rho^2)^{-1/2} exp(-(rho^2(z_1^2+z_2^2) - 2*rho*z_1*z_2)/(2*(1-rho^2)))`
7. `arXiv:2601.00748v1` (Harry Groom, Tingwei Wang, Francesco Belo) -> `compute_defensive_convergence_and_gca` | `GCA_{tj} = min_{g} sum_k P(a_{tk}|ghost_g) - sum_k P(a_{tk}|actual); v_conv = (v_a-v_d).(p_d-p_a)/||p_d-p_a||`
8. `arXiv:2607.01722v2` (Linh Nguyen, Bao Tran) -> `adaptive_glicko2_shock_update` | `RD' = sqrt(RD^2 + sig^2 + gamma_shock*shock); ordered-logit draw probability with tie cutpoint`
9. `arXiv:2606.24171v1` (Mohsen Rezaei, Morteza Samadi) -> `fit_transform_elo_history_sdr` | `SIR: Y _|_ X | B^T X via eigendecomposition of Sigma_Z^{-1} sum_h p_h m_h m_h^T`
10. `arXiv:2609.23668v2` (Oskar Kjellson, Claudio Altafini, Emma Tegling) -> `estimate_fast_resistance_graph_laplacian` | `R_hat_{ij} = (S_{ii} + S_{jj} - 2*S_{ij})^gamma; non-iterative W_{ij} = 1/(R_hat_{ij} + eps) for n < p`
11. `arXiv:2606.03332v1` (Victor Plaud, Alexandre Perez-Lebel, Marin Saillenfest) -> `compute_tailored_bregman_scoring_loss` | `L_w(p, y) = int_p^y (y - u) * w(u) du with w_{IPW}(u) = 1/(u^2 (1-u)^2)`
12. `arXiv:2604.24517v2` (Yiling Chen, Binghui Peng, Bo Tang) -> `aggregate_prior_agnostic_minimax` | `p_minimax minimizes worst-case prior regret over calibrated expert hull [min p_i, max p_i]`
13. `arXiv:2604.01491v2` (Fabian Pipping-Gamon, Dominik Gebauer, Hyunwoo Lee) -> `fit_ridge_bradley_terry_pass_block` | `logit(p_k) = alpha + r_{i(k)} - (1/m_k)*sum_{j in J_k} b_j + delta*I[m_k>=2]; w_c = beta_c / beta_sack`
14. `arXiv:2607.08744v1` (Yuhang Tang, Tianyi Zhang) -> `recalibrate_joint_expert_contingency` | `Joint self-calibrated expert aggregation f_hat(p_1,...,p_m) maintaining global ECE calibration`
15. `arXiv:2606.31020v1` (Yuxuan Guo, Yingying Li, Xiaowei Mu) -> `recalibrate_joint_expert_contingency` | `Joint disagreement contingency table over expert quantiles & spread outperforming Optimal-in-Hindsight`
16. `arXiv:2607.20239v1` (Sung Hyun Jun, Ilsang Ohn) -> `run_adaptive_bayesian_online_expert_grid` | `w_{t+1}^{(m)}(eta) propto w_t^{(m)}(eta) exp(-eta * loss_t^{(m)}); meta-pool across learning-rate grid`
17. `arXiv:2111.03153v2` (Eric Neyman, Tim Roughgarden) -> `aggregate_substitutable_extremized` | `logit(p_agg) = logit(p_0) + d(m, gamma) * (mean(logit(p_i)) - logit(p_0))`
18. `arXiv:2608.28482v2` (Ben Turtel, Mateusz Wilczewski, Johan Skotheim) -> `evaluate_proper_scoring_rule_family` | `Spherical(p,y) = 1 - (y*p+(1-y)*(1-p))/sqrt(p^2+(1-p)^2); Beta w(u) = u^{a-1}(1-u)^{b-1}`
19. `arXiv:2106.00170v3` (Isaac Gibbs, Emmanuel Candes) -> `run_locally_weighted_aci` | `q_t = WeightedQuantile_{1-alpha_t}(r_{<t}, w_{<t}); alpha_{t+1} = alpha_t + gamma*(alpha - err_t)`
20. `arXiv:2412.02777v1` (Tobias Hess, Seth Levine) -> `project_beliefs_to_coherent_polytope` | `L*(q) = min_{p in C(E)} sum_i D_{Bregman}(p_i, q_i) onto monotone implication polytope`
21. `arXiv:2505.22332v2` (Tobias Lohr, Paul Hofman, Felix Mohr) -> `compute_relative_likelihood_credal_set` | `C(x) = {p : L(p)/L(p_ML) >= alpha_cut}; Credal Efficiency = 1 - (p_upper - p_lower)`
22. `arXiv:2503.16395v4` (Shubham Singh, Siu Lun Chau, Krikamol Muandet) -> `score_imprecise_credal_forecast` | `Savage credal score s([lo, hi], y) = kappa*min_ext S(ext,y) + (1-kappa)*S(mid,y)`
23. `arXiv:2501.05873v1` (Tiago Mendes-Neves, Youssef Baghoussi, Rui Meireles) -> `simulate_quantity_quality_match_outcomes` | `Points = N_opp(Elo) * Q_opp(Elo) simulated jointly via independent opportunity quantity & quality`
24. `arXiv:2409.04889v1` (Ryan S. Brill, Ryan Yee, Sameer K. Deshpande) -> `fit_catalytic_prior_multinomial_ep` | `Drive weights 1/N_drive + catalytic pseudo-data mass tau weighted multinomial 7-class NFL EP`
25. `arXiv:2508.05891v1` (Roberto Macri-Demartino, Leonardo Egidi, Nicola Torelli) -> `dynamic_commensurate_bivariate_poisson_probs` | `Bivariate Poisson P(X,Y) with commensurate period-weighted intensity theta_t = (tau/(tau+1))*theta_{t-1} + signal/(tau+1)`
26. `arXiv:2109.07570v1` (Mehdi Shokrollahi, Seyed Ali Rohani, Ali Nobakhti) -> `encode_fuzzy_spatial_formation` | `Permutation-invariant normalized Gaussian spatial & velocity fuzzy zone membership matrix`
