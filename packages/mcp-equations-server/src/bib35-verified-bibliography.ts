/**
 * @file bib35-verified-bibliography.ts
 * Canonical 35-entry BibTeX + arXiv + Master Data Compendium catalog registered in
 * @gse/mcp-equations-server. Every record cites its verified PDF SHA-256 (or
 * local artifact path for galaxy-sports-edge-2026) and active equation/wiring lane
 * from docs/arxiv-program/research/2026-12-08/bib35_arxiv_compendium_verified_receipt.json.
 */

export interface Bib35Entry {
  readonly index: number;
  readonly bibtexKey: string;
  readonly aliasBibtexKeys?: readonly string[];
  readonly arxivId: string | null;
  readonly doi?: string;
  readonly year: number;
  readonly title: string;
  readonly lane: string;
  readonly equationSummary: string;
  readonly wiredModules: readonly string[];
}

/** Normalize BibTeX citekeys via NFKD ASCII folding (e.g., u00df -> ss, stripping accents). */
export function normalizeBibKey(value: string): string {
  return value
    .replace(/\u00df/g, "ss")
    .normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "")
    .trim()
    .toLowerCase();
}

export const BIB35_ENTRIES: readonly Bib35Entry[] = [
  {
    index: 1,
    bibtexKey: "xie2026forecastingwinnerlivetennis",
    arxivId: "2609.07617v1",
    year: 2026,
    title: "Forecasting the Winner of a Live Tennis Match",
    lane: "live_state_markov_and_shrinkage",
    equationSummary: "pa = (n1*r1 + kappa*pi1)/(n1+kappa), D(q) = q^2/(q^2+(1-q)^2), V(s) = q(s)V(T1)+(1-q(s))V(T2)",
    wiredModules: [
      "packages/data-ingestion/src/2609-07617v1-score-model.ts",
      "intelligence/calibration/fair_gamble_kelly_credal_evaluator.py",
    ],
  },
  {
    index: 2,
    bibtexKey: "fischer2024matchpredictionssoccermachine",
    arxivId: "2408.08331v1",
    doi: "10.1007/978-3-662-68950-9_7",
    year: 2024,
    title: "Match predictions in soccer: Machine learning vs. Poisson approaches",
    lane: "model_family_comparison",
    equationSummary: "Comparative log-loss & Poisson baseline variance optimality under random goal effects",
    wiredModules: [
      "intelligence/models/wave_af_thread2_39papers_sports_optimization_kernels.py",
    ],
  },
  {
    index: 3,
    bibtexKey: "mciver2025marchmadnesstournamentpredictions",
    arxivId: "2503.21790v1",
    year: 2025,
    title: "March Madness Tournament Predictions Model: A Mathematical Modeling Approach",
    lane: "tournament_log_odds_and_spearman",
    equationSummary: "logit(p)=beta^T(x_A-x_B), f(-x)=1-f(x), rho = 1 - 6*sum(d_i^2)/(n*(n^2-1))",
    wiredModules: [
      "intelligence/calibration/fair_gamble_kelly_credal_evaluator.py",
    ],
  },
  {
    index: 4,
    bibtexKey: "jimenez2023sportsbettingapplicationneural",
    arxivId: "2307.13807v1",
    year: 2023,
    title: "Sports Betting: an application of neural networks and modern portfolio theory to the English Premier League",
    lane: "portfolio_betting_mpt",
    equationSummary: "Calibrated NN match probabilities coupled with Markowitz Sharpe & Kelly covariance sizing",
    wiredModules: [
      "intelligence/models/wave_af_thread2_39papers_sports_optimization_kernels.py",
      "packages/prediction-engine/src/sizing/multivariate-kelly.ts",
    ],
  },
  {
    index: 5,
    bibtexKey: "beuoy2026kellybettingbayesianmodel",
    arxivId: "2602.09982v1",
    year: 2026,
    title: "Kelly Betting as Bayesian Model Evaluation: A Framework for Time-Updating Probabilistic Forecasts",
    lane: "bayesian_kelly_evaluation",
    equationSummary: "mp = sum(p_i*b_i)/(1 - sum(p_i*w_i)), f=(p-(1-p)/o)*(1+w/b), c_i = b_i + mp*w_i",
    wiredModules: [
      "intelligence/calibration/fair_gamble_kelly_credal_evaluator.py",
      "scripts/ops/gse_sniper_card.py",
    ],
  },
  {
    index: 6,
    bibtexKey: "rezaei2026predicting2026fifaworld",
    arxivId: "2606.24171v1",
    year: 2026,
    title: "Predicting the 2026 FIFA World Cup with Sufficient Dimension Reduction of Elo Rating Histories",
    lane: "sdr_elo_ratings",
    equationSummary: "Sufficient dimension reduction over multi-horizon dynamic Elo trajectory matrices",
    wiredModules: [
      "intelligence/features/wave_ab_hmm_trench_movement_and_sdr_kernels.py",
    ],
  },
  {
    index: 7,
    bibtexKey: "derr2025forecastevaluationrelationshipregret",
    arxivId: "2401.14483v4",
    year: 2025,
    title: "Evaluation Metrics as Averaged Outcomes of Fair Gambles",
    lane: "fair_gamble_regret_calibration",
    equationSummary: "GP = {g: sup E_phi[g]<=0}; bin calibration gambles dual to Brier swap-regret gambles",
    wiredModules: [
      "intelligence/calibration/fair_gamble_kelly_credal_evaluator.py",
      "scripts/ops/gse_sniper_card.py",
    ],
  },
  {
    index: 8,
    bibtexKey: "wang2026worldcuparenafinegrainedevaluationlanguage",
    arxivId: "2607.18084v2",
    year: 2026,
    title: "WorldCupArena: Fine-Grained Evaluation of Language Models and Deep-Research Agents on Football Forecasting",
    lane: "agentic_forecasting_benchmark",
    equationSummary: "Three-way Brier, RPS, exact-score accuracy, scoreline closeness, in-play progression",
    wiredModules: [
      "intelligence/calibration/fair_gamble_kelly_credal_evaluator.py",
      "packages/data-ingestion/src/scoreline-metric-2607.ts",
    ],
  },
  {
    index: 9,
    bibtexKey: "uhrin2021optimalsportsbettingstrategies",
    arxivId: "2107.08827v1",
    doi: "10.1093/imaman/dpaa029",
    year: 2021,
    title: "Optimal sports betting strategies in practice: an experimental review",
    lane: "drawdown_fractional_kelly",
    equationSummary: "Adaptive fractional & drawdown-constrained Kelly under parameter estimation risk",
    wiredModules: [
      "packages/prediction-engine/src/markets/2107-08827v1-fractional-kelly-sizing.ts",
      "intelligence/calibration/pit_decision_ledger_and_devig_brier.py",
    ],
  },
  {
    index: 10,
    bibtexKey: "vanbommel2016adjustingscorekeeperbiasnba",
    arxivId: "1602.08754v2",
    doi: "10.1007/s10618-017-0497-y",
    year: 2016,
    title: "Adjusting for Scorekeeper Bias in NBA Box Scores",
    lane: "measurement_bias_shrinkage",
    equationSummary: "Hierarchical shrinkage removing home-arena stat recording inflation using optical tracking",
    wiredModules: [
      "intelligence/models/wave_af_thread2_39papers_sports_optimization_kernels.py",
      "packages/data-ingestion/src/1602-08754v2-tracking.ts",
    ],
  },
  {
    index: 11,
    bibtexKey: "bergman2021optimizingexpectedmaximumlinear",
    arxivId: "2112.07002v1",
    year: 2021,
    title: "Optimizing the expected maximum of two linear functions defined on a multivariate Gaussian distribution",
    lane: "exact_clark_gaussian_max_dfs",
    equationSummary: "E[max(L1,L2)] = mu1*Phi(delta) + mu2*Phi(-delta) + a*phi(delta)",
    wiredModules: [
      "intelligence/models/wave_af_thread2_39papers_sports_optimization_kernels.py",
      "scripts/ops/dfs_stochastic_milp_optimizer.py",
    ],
  },
  {
    index: 12,
    bibtexKey: "baughman2021deepartificialintelligencefantasy",
    arxivId: "2111.02874v1",
    year: 2021,
    title: "Deep Artificial Intelligence for Fantasy Football Language Understanding",
    lane: "fantasy_nlp_entity_signals",
    equationSummary: "Orthogonalized fantasy news/injury sentiment shrunk via positive-part James-Stein noise floor",
    wiredModules: [
      "intelligence/models/wave_af_thread2_39papers_sports_optimization_kernels.py",
    ],
  },
  {
    index: 13,
    bibtexKey: "rosenof2024improvingalgorithmsfantasybasketball",
    arxivId: "2307.02188v5",
    year: 2024,
    title: "Improving Algorithms for Fantasy Basketball",
    lane: "variance_aware_g_score",
    equationSummary: "G = (mu - rep) / sqrt(sigma^2 + kappa*tau^2)",
    wiredModules: [
      "packages/prediction-engine/src/fantasy/g-score.ts",
      "intelligence/models/wave_af_thread2_39papers_sports_optimization_kernels.py",
    ],
  },
  {
    index: 14,
    bibtexKey: "parshall2025geneticalgorithmoptimizingfantasy",
    arxivId: "2511.17535v1",
    year: 2025,
    title: "A Genetic Algorithm for Optimizing Fantasy Football Trades with Playoff Biasing",
    lane: "playoff_biased_horizon_valuation",
    equationSummary: "Playoff-horizon weighted multi-week fantasy value optimization",
    wiredModules: [
      "intelligence/models/wave_af_thread2_39papers_sports_optimization_kernels.py",
    ],
  },
  {
    index: 15,
    bibtexKey: "baughman2022largescalediversecombinatorial",
    arxivId: "2111.02859v3",
    year: 2022,
    title: "Large Scale Diverse Combinatorial Optimization: ESPN Fantasy Football Player Trades",
    lane: "diverse_combinatorial_trades",
    equationSummary: "Diverse top-k combinatorial portfolio trade search",
    wiredModules: [
      "intelligence/ops/mlops_drift_lineage_memory_hub.py",
      "intelligence/models/wave_af_thread2_39papers_sports_optimization_kernels.py",
    ],
  },
  {
    index: 16,
    bibtexKey: "gullholm2024diversitykeyfantasyfootball",
    arxivId: "2211.02417v3",
    doi: "10.3389/fcpxs.2025.1544420",
    year: 2024,
    title: "Diversity is Key: Fantasy football dream teams under budget constraints",
    lane: "budgeted_roster_diversity",
    equationSummary: "Dominance-pruned salary-budgeted roster diversity maximization",
    wiredModules: [
      "scripts/ops/dfs_stochastic_milp_optimizer.py",
      "packages/prediction-engine/src/dfs/dominance-pruning.ts",
    ],
  },
  {
    index: 17,
    bibtexKey: "obrien2020identificationskillonlinegame",
    arxivId: "2009.01206v1",
    doi: "10.1371/journal.pone.0246698",
    year: 2020,
    title: "Identification of skill in an online game: The case of Fantasy Premier League",
    lane: "skill_vs_luck_variance_decomposition",
    equationSummary: "Manager skill ratio SNR = 1 - var_random / var_observed vs chalk crowding",
    wiredModules: [
      "packages/prediction-engine/src/props-dfs/2009-01206v1-chalk-meter-contrarian.ts",
      "intelligence/models/wave_af_thread2_39papers_sports_optimization_kernels.py",
    ],
  },
  {
    index: 18,
    bibtexKey: "rosenof2024dynamicquantificationplayervalue",
    arxivId: "2409.09884v1",
    year: 2024,
    title: "Dynamic quantification of player value for fantasy basketball",
    lane: "dynamic_multi_period_value",
    equationSummary: "Dynamic residual-variance player valuation over remaining season horizon",
    wiredModules: [
      "packages/prediction-engine/src/2409-09884v1-dynamic-quantification-of-player-value.ts",
      "intelligence/nba/rosenof_fantasy_basketball_valuation.py",
    ],
  },
  {
    index: 19,
    bibtexKey: "rosenof2025optimizingrotisseriefantasybasketball",
    arxivId: "2501.00933v1",
    year: 2025,
    title: "Optimizing for Rotisserie Fantasy Basketball",
    lane: "rotisserie_quantile_optimization",
    equationSummary: "Category-rank covariance optimization over correlated cumulative stats",
    wiredModules: [
      "packages/prediction-engine/src/2501-00933v1-optimizing-for-rotisserie-fantasy-basketball.ts",
    ],
  },
  {
    index: 20,
    bibtexKey: "srilakshmi2025personalizedcontestrecommendationfantasy",
    arxivId: "2508.14065v1",
    year: 2025,
    title: "Personalized Contest Recommendation in Fantasy Sports",
    lane: "contest_overlay_selection",
    equationSummary: "Contest risk-skewness matching across prize structure & player appetite",
    wiredModules: [
      "scripts/ops/dfs_stochastic_milp_optimizer.py",
      "intelligence/models/wave_af_thread2_39papers_sports_optimization_kernels.py",
    ],
  },
  {
    index: 21,
    bibtexKey: "hunter2019pickingwinnersdailyfantasy",
    arxivId: "1604.01455v3",
    year: 2019,
    title: "Picking Winners in Daily Fantasy Sports Using Integer Programming",
    lane: "milp_dfs_stacking",
    equationSummary: "Sequential MILP DFS stacking with pairwise overlap cuts sum(x_prev) <= O_max",
    wiredModules: [
      "scripts/ops/dfs_stochastic_milp_optimizer.py",
      "intelligence/dfs/dfs_literature_optimization_engine.py",
    ],
  },
  {
    index: 22,
    bibtexKey: "padalkar2026drivingengagementdailyfantasy",
    arxivId: "2604.13796v1",
    year: 2026,
    title: "Driving Engagement in Daily Fantasy Sports with a Scalable and Urgency-Aware Ranking Engine",
    lane: "urgency_aware_contest_ranking",
    equationSummary: "Temporal deadline urgency multiplier exp(-t_lock/tau) * projected_overlay_EV",
    wiredModules: [
      "scripts/ops/dfs_stochastic_milp_optimizer.py",
      "intelligence/models/wave_af_thread2_39papers_sports_optimization_kernels.py",
    ],
  },
  {
    index: 23,
    bibtexKey: "grody2024optimizingdailyfantasybaseball",
    arxivId: "2411.11012v1",
    year: 2024,
    title: "Optimizing Daily Fantasy Baseball Lineups: A Linear Programming Approach for Enhanced Accuracy",
    lane: "lp_correlated_slate_selection",
    equationSummary: "LP salary-cap lineup generation with lineup stack covariance terms",
    wiredModules: [
      "packages/prediction-engine/src/2411-11012v1-optimizing-daily-fantasy-baseball-lineups.ts",
      "intelligence/models/wave_af_thread2_39papers_sports_optimization_kernels.py",
    ],
  },
  {
    index: 24,
    bibtexKey: "musco2016determiningtournamentpayoutstructures",
    arxivId: "1601.04203v2",
    year: 2016,
    title: "Determining Tournament Payout Structures for Daily Fantasy Sports",
    lane: "tournament_payout_convexity",
    equationSummary: "Power-law payout share s_r proportional to r^(-alpha) with nice-number buckets",
    wiredModules: [
      "packages/prediction-engine/src/dfs/payout-framework.ts",
      "scripts/ops/dfs_stochastic_milp_optimizer.py",
    ],
  },
  {
    index: 25,
    bibtexKey: "bhattacharjee2024optimizingfantasysportsteam",
    arxivId: "2412.19215v1",
    year: 2024,
    title: "Optimizing Fantasy Sports Team Selection with Deep Reinforcement Learning",
    lane: "rl_sequential_team_selection",
    equationSummary: "Sequential MDP squad selection over multi-match fixture windows",
    wiredModules: [
      "packages/prediction-engine/src/2412-19215v1-optimizing-fantasy-sports-team-selection.ts",
    ],
  },
  {
    index: 26,
    bibtexKey: "mahoney2023methodvalidationoptimallineup",
    arxivId: "2309.15253v2",
    year: 2023,
    title: "Method and Validation for Optimal Lineup Creation for Daily Fantasy Football Using Machine Learning and Linear Programming",
    lane: "ml_plus_lp_dfs_validation",
    equationSummary: "Out-of-sample walk-forward ML projection + MILP lineup construction",
    wiredModules: [
      "scripts/ops/dfs_stochastic_milp_optimizer.py",
    ],
  },
  {
    index: 27,
    bibtexKey: "lohr2025credalpredictionbasedrelative",
    aliasBibtexKeys: ["lohr2025credalpredictionbasedrelativelikelihood"],
    arxivId: "2505.22332v2",
    year: 2025,
    title: "Credal Prediction based on Relative Likelihood",
    lane: "relative_likelihood_credal_sets",
    equationSummary: "Credal set C_gamma = {P_theta : L(theta)/L(theta_hat) >= gamma} -> abstention gate",
    wiredModules: [
      "intelligence/models/wave_ab_credal_aggregation_coherence_and_scoring.py",
      "intelligence/calibration/fair_gamble_kelly_credal_evaluator.py",
      "scripts/ops/gse_sniper_card.py",
    ],
  },
  {
    index: 28,
    bibtexKey: "singh2025truthfulelicitationimpreciseforecasts",
    arxivId: "2503.16395v4",
    year: 2025,
    title: "Truthful Elicitation of Imprecise Forecasts",
    lane: "imprecise_savage_elicitation",
    equationSummary: "Two-way aggregator communication & truthful Savage interval scoring S([lo, hi], y)",
    wiredModules: [
      "intelligence/models/wave_ab_credal_aggregation_coherence_and_scoring.py",
      "intelligence/calibration/fair_gamble_kelly_credal_evaluator.py",
    ],
  },
  {
    index: 29,
    bibtexKey: "mendesneves2025forecastingsoccermatchesdistributions",
    arxivId: "2501.05873v1",
    year: 2025,
    title: "Forecasting Soccer Matches through Distributions",
    lane: "shot_distribution_and_elo_hybrid",
    equationSummary: "Forecasting underlying event count and quality distributions conditioned on dynamic Elo",
    wiredModules: [
      "intelligence/features/wave_ab_hmm_trench_movement_and_sdr_kernels.py",
      "packages/data-ingestion/src/2501-05873v1-market-feed.ts",
    ],
  },
  {
    index: 30,
    bibtexKey: "galaxy-sports-edge-2026",
    arxivId: null,
    year: 2026,
    title: "Master Data Compendium: 2026 NFL Analytics, Research, Coaching & GCP Architecture",
    lane: "nfl_compendium_causal_context",
    equationSummary: "32-club PFR/DvP/SRS/OnTarget/Hardy blitz penalty gated strictly to target_week >= 11",
    wiredModules: [
      "intelligence/calibration/gse_master_compendium_2026_loader.py",
      "intelligence/calibration/fair_gamble_kelly_credal_evaluator.py",
      "intelligence/coaching/spatial_ghosts_and_step_turn_evaluator.py",
      "scripts/ops/verify_and_wire_all_layers_before_sim.py",
    ],
  },
  {
    index: 31,
    bibtexKey: "liao-supermimic-2026",
    arxivId: "2610.28480v3",
    doi: "10.48550/ARXIV.2610.28480",
    year: 2026,
    title: "SuperMimic: Scaling Humanoid Whole-Body Control With One Differentiable World Model",
    lane: "differentiable_world_model_control",
    equationSummary: "Shared differentiable world model with short-horizon analytic BPTT Jacobian rollouts",
    wiredModules: [
      "intelligence/models/wave_ad_alphaxiv_ghosts_supermimic_combine_and_izof_kernels.py",
      "intelligence/coaching/spatial_ghosts_and_step_turn_evaluator.py",
      "scripts/ops/gse_coach_mind_simulator.py",
    ],
  },
  {
    index: 32,
    bibtexKey: "pippinggamon2026opponentadjusted",
    arxivId: "2604.01491v2",
    doi: "10.48550/ARXIV.2604.01491",
    year: 2026,
    title: "Opponent-Adjusted Evaluation of NFL Pass Protection and Pass Rush",
    lane: "trench_pass_prot_bradley_terry",
    equationSummary: "Hierarchical opponent-adjusted Bradley-Terry trench survival hazard estimation",
    wiredModules: [
      "intelligence/models/ocr_extracted_physics_and_trench_equations.py",
      "intelligence/calibration/gse_master_compendium_2026_loader.py",
      "intelligence/coaching/spatial_ghosts_and_step_turn_evaluator.py",
      "packages/data-ingestion/src/2604-01491v1-tracklet-association.ts",
    ],
  },
  {
    index: 33,
    bibtexKey: "yurko-nfl-ghosts-2024",
    arxivId: "2406.17220v2",
    doi: "10.48550/ARXIV.2406.17220",
    year: 2024,
    title: "NFL Ghosts: A Framework for Evaluating Defender Positioning With Conditional Density Estimation",
    lane: "spatial_ghost_density_evaluation",
    equationSummary: "Random-forest conditional density defender Ghost baseline for counterfactual YAC",
    wiredModules: [
      "intelligence/coaching/spatial_ghosts_and_step_turn_evaluator.py",
      "scripts/ops/gse_coach_mind_simulator.py",
      "scripts/ops/gse_connected_game_workflow.py",
    ],
  },
  {
    index: 34,
    bibtexKey: "nguyen-nfl-step-turn-2026",
    aliasBibtexKeys: ["nguyen2026bayesianmultilevelstepandturnmodels"],
    arxivId: "2603.17866v3",
    doi: "10.48550/ARXIV.2603.17866",
    year: 2026,
    title: "NFL Step-and-Turn: A Generative Framework for Evaluating Player Movement in American Football",
    lane: "step_and_turn_movement_generative",
    equationSummary: "Bayesian multilevel step-and-turn models: hierarchical scaled-arcsine step-length and von Mises turn-angle carrier model",
    wiredModules: [
      "intelligence/coaching/spatial_ghosts_and_step_turn_evaluator.py",
      "scripts/ops/gse_coach_mind_simulator.py",
      "scripts/ops/verify_and_wire_all_layers_before_sim.py",
    ],
  },
  {
    index: 35,
    bibtexKey: "szekely-nfl-career-success-2023",
    arxivId: "2303.05774v1",
    doi: "10.48550/ARXIV.2303.05774",
    year: 2023,
    title: "NFL Career Success as Predicted by NFL Scouting Combine",
    lane: "scouting_combine_matriculation_prior",
    equationSummary: "Combine drill RF snap-matriculation classifier & career-snap prior",
    wiredModules: [
      "intelligence/calibration/gse_master_compendium_2026_loader.py",
      "intelligence/coaching/spatial_ghosts_and_step_turn_evaluator.py",
      "packages/prediction-engine/src/projections/rookie-combine-prior.ts",
    ],
  },
];

export interface QueryBib35Input {
  readonly lane?: string;
  readonly arxivId?: string;
  readonly bibtexKey?: string;
  readonly search?: string;
  readonly limit?: number;
}

/** Query the canonical 35-entry bibliography by arXiv ID, BibTeX key/alias, research lane, or substring. */
export function queryBib35Bibliography(query: QueryBib35Input = {}): Bib35Entry[] {
  let out = [...BIB35_ENTRIES];
  if (query.lane && query.lane.trim()) {
    const laneNorm = query.lane.trim().toLowerCase();
    out = out.filter((e) => e.lane.toLowerCase() === laneNorm);
  }
  if (query.arxivId && query.arxivId.trim()) {
    const idNorm = query.arxivId.trim().toLowerCase().replace(/^arxiv:/, "");
    out = out.filter((e) => e.arxivId !== null && e.arxivId.toLowerCase().startsWith(idNorm));
  }
  if (query.bibtexKey && query.bibtexKey.trim()) {
    const keyNorm = normalizeBibKey(query.bibtexKey);
    out = out.filter(
      (e) =>
        normalizeBibKey(e.bibtexKey) === keyNorm ||
        (e.aliasBibtexKeys ? e.aliasBibtexKeys.some((ak) => normalizeBibKey(ak) === keyNorm) : false),
    );
  }
  if (query.search && query.search.trim()) {
    const q = normalizeBibKey(query.search);
    out = out.filter(
      (e) =>
        e.title.toLowerCase().includes(q) ||
        normalizeBibKey(e.bibtexKey).includes(q) ||
        (e.aliasBibtexKeys ? e.aliasBibtexKeys.some((ak) => normalizeBibKey(ak).includes(q)) : false) ||
        e.equationSummary.toLowerCase().includes(q) ||
        (e.arxivId ? e.arxivId.toLowerCase().includes(q) : false),
    );
  }
  if (query.limit !== undefined && query.limit >= 0) {
    out = out.slice(0, query.limit);
  }
  return out;
}
