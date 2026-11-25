# Sovereign V51 Deduplicated 85-Paper alphaXiv + MeMo Master Corpus Synthesis

- **84-Paper Lockstep Registry:** `config/alphaxiv_master_deduplicated_corpus_registry.json` (`Wave AF` `V50`)
- **85-Paper Metadata Superset Registry:** `config/alphaxiv_85_deduplicated_with_memo_v51.json` (`V51`)
- **Total Unique Deduplicated Papers:** **`85`** (`33` Thread-1 `01a20c93` + `51` Thread-2 `01a21022` + `1` PM Sweep `MeMo` `2605.15156`)
- **Duplicate IDs:** `0` | **Placeholder Titles Remaining:** `0` | **Unwired Papers Remaining:** `0`
- **arXiv API Terms Notice:** Metadata retrieved politely per `https://info.arxiv.org/help/api/index.html`; verify individual paper licenses prior to redistribution.

## 1. Repaired Input Hygiene Anomalies

- **Malformed Paste Concatenations Split (`2`):** `2604.17194 + 2408.08331, 2508.09992 + 2505.02170`
- **Title/ID Swaps Corrected (`1`):** `2608.28482 (How Proper Scoring Rules Shape LLM Forecasting) vs 2606.03332 (Tailoring Strictly Proper Scoring Rules for Downstream Tasks)`

## 2. Complete 85-Paper Deduplicated Table (`S1..S9` DAG & `V50/V51` `BK-*` Bindings)

| # | arXiv ID | Pub Date | Cat | V50 Kernel | V51 Kernel | DAG Stage | Verified Title |
|---:|:---|:---|:---|:---|:---|:---|:---|
| 1 | `2003.10791` | `2020-03-24` | `stat.AP` | `BK-189` | `BK-189` | `S4_UNIVERSE_PHYSICS_CIRCADIAN_BIOMECHANICS` | Predicting play calls in the National Football League using hidden Markov models |
| 2 | `2002.01193` | `2020-02-04` | `stat.AP` | `BK-192` | `BK-192` | `S2_SWITCHING_LDS_QB_AND_GRAPH_LAPLACIAN` | A copula-based multivariate hidden Markov model for modelling momentum in football |
| 3 | `2601.00748` | `2026-01-02` | `cs.LG` | `BK-186` | `BK-186` | `S4_UNIVERSE_PHYSICS_CIRCADIAN_BIOMECHANICS` | A Machine Learning Framework for Off Ball Defensive Role and Performance Evaluation in Football |
| 4 | `2303.17863` | `2023-03-31` | `stat.AP` | `BK-191` | `BK-191` | `S2_SWITCHING_LDS_QB_AND_GRAPH_LAPLACIAN` | Can the hot hand phenomenon be modelled? A Bayesian hidden Markov approach |
| 5 | `2308.02414` | `2023-08-04` | `stat.AP` | `BK-194` | `BK-194` | `S2_SWITCHING_LDS_QB_AND_GRAPH_LAPLACIAN` | A State-Space Perspective on Modelling and Inference for Online Skill Rating |
| 6 | `2109.07570` | `2021-09-13` | `cs.LG` | `BK-187` | `BK-187` | `S4_UNIVERSE_PHYSICS_CIRCADIAN_BIOMECHANICS` | Predicting the outcome of team movements -- Player time series analysis using fuzzy and deep methods for representation learning |
| 7 | `2611.08445` | `2026-11-05` | `cs.LG` | `BK-190` | `BK-190` | `S4_UNIVERSE_PHYSICS_CIRCADIAN_BIOMECHANICS` | A Hidden Markov Preference Model for Online Prediction of Adversary Actions |
| 8 | `2603.17866` | `2026-03-18` | `stat.AP` | `BK-184` | `BK-184` | `S4_UNIVERSE_PHYSICS_CIRCADIAN_BIOMECHANICS` | NFL step-and-turn: A generative framework for evaluating player movement in American football |
| 9 | `2409.04889` | `2024-09-07` | `stat.AP` | `BK-185` | `BK-185` | `S6_GBDT45_AND_COUPLED_EQUILIBRIUM_FUSION` | Moving from Machine Learning to Statistics: the case of Expected Points in American football |
| 10 | `2604.01491` | `2026-04-02` | `stat.AP` | `BK-183` | `BK-183` | `S2_SWITCHING_LDS_QB_AND_GRAPH_LAPLACIAN` | Opponent-Adjusted Evaluation of NFL Pass Protection and Pass Rush |
| 11 | `2607.01722` | `2026-07-02` | `stat.AP` | `BK-196` | `BK-196` | `S2_SWITCHING_LDS_QB_AND_GRAPH_LAPLACIAN` | An Adaptive Glicko-2 Rating Framework for Probabilistic Football Forecasting and Season Simulation |
| 12 | `2508.05891` | `2025-08-07` | `stat.ME` | `BK-195` | `BK-195` | `S2_SWITCHING_LDS_QB_AND_GRAPH_LAPLACIAN` | Bayesian weighted discrete-time dynamic models for association football prediction |
| 13 | `2606.24171` | `2026-06-23` | `stat.AP` | `BK-197` | `BK-197` | `S5_ZERO_BOOKMAKER_FWL_MP_LOWDIN_WHITENING` | Predicting the 2026 FIFA World Cup with Sufficient Dimension Reduction of Elo Rating Histories |
| 14 | `2609.23668` | `2026-09-20` | `eess.SP` | `BK-198` | `BK-198` | `S2_SWITCHING_LDS_QB_AND_GRAPH_LAPLACIAN` | Fast Graph Laplacian Estimation using Effective Resistance |
| 15 | `2607.08744` | `2026-07-09` | `cs.GT` | `BK-202a` | `BK-202a` | `S6_GBDT45_AND_COUPLED_EQUILIBRIUM_FUSION` | Algorithmic Expert Aggregation |
| 16 | `2606.31020` | `2026-06-30` | `econ.TH` | `BK-202b` | `BK-202b` | `S6_GBDT45_AND_COUPLED_EQUILIBRIUM_FUSION` | Robust Aggregation of Calibrated Forecasts |
| 17 | `2604.24517` | `2026-04-27` | `cs.LG` | `BK-200` | `BK-200` | `S6_GBDT45_AND_COUPLED_EQUILIBRIUM_FUSION` | Prior-Agnostic Robust Forecast Aggregation |
| 18 | `2111.03153` | `2021-11-04` | `cs.GT` | `BK-201` | `BK-201` | `S6_GBDT45_AND_COUPLED_EQUILIBRIUM_FUSION` | Are You Smarter Than a Random Expert? The Robust Aggregation of Substitutable Signals |
| 19 | `2607.20239` | `2026-07-22` | `stat.ML` | `BK-204a` | `BK-204a` | `S6_GBDT45_AND_COUPLED_EQUILIBRIUM_FUSION` | Adaptive Bayesian Online Learning via Expert Aggregation |
| 20 | `2608.28482` | `2026-08-28` | `cs.LG` | `BK-203a` | `BK-203a` | `S9_POSTGAME_MURPHY_HLN_MCS_SUPERMARTINGALE` | How Proper Scoring Rules Shape LLM Forecasting |
| 21 | `2606.03332` | `2026-06-02` | `cs.LG` | `BK-203b` | `BK-203b` | `S9_POSTGAME_MURPHY_HLN_MCS_SUPERMARTINGALE` | Tailoring Strictly Proper Scoring Rules for Downstream Tasks: An Application to Causal Inference |
| 22 | `2106.00170` | `2021-06-01` | `stat.ME` | `BK-204b` | `BK-204b` | `S8_HARVEY_HETEROSKEDASTIC_NACI_AND_ESS_ABSTAIN` | Adaptive Conformal Inference Under Distribution Shift |
| 23 | `2412.02777` | `2024-12-03` | `math.PR` | `BK-205a` | `BK-205a` | `S7_RQMC_TO_MIN_KL_KEY_NUMBER_TILTING` | How to quantify the coherence of a set of beliefs |
| 24 | `2505.22332` | `2025-05-28` | `stat.ML` | `BK-205b` | `BK-205b` | `S8_HARVEY_HETEROSKEDASTIC_NACI_AND_ESS_ABSTAIN` | Credal Prediction based on Relative Likelihood |
| 25 | `2503.16395` | `2025-03-20` | `cs.LG` | `BK-205c` | `BK-205c` | `S9_POSTGAME_MURPHY_HLN_MCS_SUPERMARTINGALE` | Truthful Elicitation of Imprecise Forecasts |
| 26 | `2501.05873` | `2025-01-10` | `stat.AP` | `BK-188` | `BK-188` | `S7_RQMC_TO_MIN_KL_KEY_NUMBER_TILTING` | Forecasting Soccer Matches through Distributions |
| 27 | `2406.17220` | `2024-06-25` | `stat.AP` | `BK-214` | `BK-214` | `S4_UNIVERSE_PHYSICS_CIRCADIAN_BIOMECHANICS` | NFL Ghosts: A framework for evaluating defender positioning with conditional density estimation |
| 28 | `2603.25901` | `2026-03-26` | `cs.LG` | `BK-215a` | `BK-215a` | `S4_UNIVERSE_PHYSICS_CIRCADIAN_BIOMECHANICS` | Decoding Defensive Coverage Responsibilities in American Football Using Factorized Attention Based Transformer Models |
| 29 | `2602.10784` | `2026-02-11` | `stat.AP` | `BK-215b` | `BK-215b` | `S4_UNIVERSE_PHYSICS_CIRCADIAN_BIOMECHANICS` | Integrating Unsupervised and Supervised Learning for the Prediction of Defensive Schemes in American football |
| 30 | `2602.23233` | `2026-02-26` | `stat.AP` | `BK-216a` | `BK-216a` | `S4_UNIVERSE_PHYSICS_CIRCADIAN_BIOMECHANICS` | The Counterfactual Combine: A Causal Framework for Player Evaluation |
| 31 | `2303.05774` | `2023-03-10` | `cs.LG` | `BK-216b` | `BK-216b` | `S4_UNIVERSE_PHYSICS_CIRCADIAN_BIOMECHANICS` | NFL Career Success as Predicted by NFL Scouting Combine |
| 32 | `2502.16313` | `2025-02-22` | `stat.AP` | `BK-217a` | `BK-217a` | `S4_UNIVERSE_PHYSICS_CIRCADIAN_BIOMECHANICS` | A multilevel model with heterogeneous variances for snap timing in the National Football League |
| 33 | `supermimic-2026` | `2026-01-01` | `stat.AP` | `BK-217b` | `BK-217b` | `S4_UNIVERSE_PHYSICS_CIRCADIAN_BIOMECHANICS` | SuperMimic Differentiable World Model |
| 34 | `1310.6998` | `2013-10-25` | `cs.SI` | `BK-380` | `BK-380` | `S1_ASOF_LEAK_GUARD_AND_POLARITY` | Predicting the NFL using Twitter |
| 35 | `1505.06918` | `2015-05-26` | `cs.LG` | `BK-378` | `BK-378` | `S6_GBDT45_AND_COUPLED_EQUILIBRIUM_FUSION` | Fantasy Football Prediction |
| 36 | `1601.04203` | `2016-01-16` | `cs.DS` | `BK-375` | `BK-375` | `S8_PORTFOLIO_VARIANCE_OVERLAP_MILP` | Determining Tournament Payout Structures for Daily Fantasy Sports |
| 37 | `1602.08754` | `2016-02-28` | `stat.AP` | `BK-376` | `BK-389` | `S1_ASOF_LEAK_GUARD_AND_POLARITY` | Adjusting for Scorekeeper Bias in NBA Box Scores |
| 38 | `1604.01455` | `2016-04-06` | `stat.OT` | `BK-367` | `BK-386` | `S8_PORTFOLIO_VARIANCE_OVERLAP_MILP` | Picking Winners in Daily Fantasy Sports Using Integer Programming |
| 39 | `1710.02824` | `2017-10-08` | `stat.AP` | `BK-372` | `BK-372` | `S9_POSTGAME_MURPHY_HLN_MCS_SUPERMARTINGALE` | Beating the bookies with their own numbers - and how the online sports betting market is rigged |
| 40 | `1802.00998` | `2018-02-03` | `stat.AP` | `BK-369` | `BK-388` | `S2_SWITCHING_LDS_QB_AND_GRAPH_LAPLACIAN` | nflWAR: A Reproducible Method for Offensive Player Evaluation in Football |
| 41 | `1906.01760` | `2019-06-05` | `stat.AP` | `BK-369` | `BK-388` | `S4_UNIVERSE_PHYSICS_CIRCADIAN_BIOMECHANICS` | Going Deep: Models for Continuous-Time Within-Play Valuation of Game Outcomes in American Football with Tracking Data |
| 42 | `1906.03339` | `2019-06-07` | `stat.AP` | `BK-374` | `BK-374` | `S4_UNIVERSE_PHYSICS_CIRCADIAN_BIOMECHANICS` | next-gen-scraPy: Extracting NFL Tracking Data from Images to Evaluate Quarterbacks and Pass Defenses |
| 43 | `1906.11373` | `2019-06-26` | `stat.AP` | `BK-374` | `BK-374` | `S4_UNIVERSE_PHYSICS_CIRCADIAN_BIOMECHANICS` | Unsupervised Methods for Identifying Pass Coverage Among Defensive Backs with NFL Player Tracking Data |
| 44 | `1909.12938` | `2019-09-19` | `cs.CY` | `BK-378` | `BK-378` | `S2_SWITCHING_LDS_QB_AND_GRAPH_LAPLACIAN` | Time Series Modeling for Dream Team in Fantasy Premier League |
| 45 | `1910.12337` | `2019-10-27` | `stat.AP` | `BK-374` | `BK-388` | `S4_UNIVERSE_PHYSICS_CIRCADIAN_BIOMECHANICS` | Expected Hypothetical Completion Probability |
| 46 | `2009.01206` | `2020-09-02` | `physics.soc-ph` | `BK-378` | `BK-378` | `S9_POSTGAME_MURPHY_HLN_MCS_SUPERMARTINGALE` | Identification of skill in an online game: The case of Fantasy Premier League |
| 47 | `2102.01846` | `2021-02-03` | `stat.AP` | `BK-371` | `BK-371` | `S6_GBDT45_AND_COUPLED_EQUILIBRIUM_FUSION` | Simulation-Based Decision Making in the NFL using NFLSimulatoR |
| 48 | `2111.02859` | `2021-11-04` | `cs.AI` | `BK-367` | `BK-386` | `S8_PORTFOLIO_VARIANCE_OVERLAP_MILP` | Large Scale Diverse Combinatorial Optimization: ESPN Fantasy Football Player Trades |
| 49 | `2111.02874` | `2021-11-04` | `cs.AI` | `BK-380` | `BK-380` | `S1_ASOF_LEAK_GUARD_AND_POLARITY` | Deep Artificial Intelligence for Fantasy Football Language Understanding |
| 50 | `2112.07002` | `2021-12-13` | `math.OC` | `BK-375` | `BK-386` | `S8_PORTFOLIO_VARIANCE_OVERLAP_MILP` | Optimizing the expected maximum of two linear functions defined on a multivariate Gaussian distribution |
| 51 | `2206.13222` | `2022-06-24` | `cs.LG` | `BK-370` | `BK-389` | `S4_UNIVERSE_PHYSICS_CIRCADIAN_BIOMECHANICS` | ML-Based Approach for NFL Defensive Pass Interference Prediction Using GPS Tracking Data |
| 52 | `2207.13747` | `2022-07-27` | `stat.ME` | `BK-371` | `BK-389` | `S6_GBDT45_AND_COUPLED_EQUILIBRIUM_FUSION` | Bayesian estimation of in-game home team win probability for Division-I FBS college football |
| 53 | `2211.02417` | `2022-11-04` | `physics.soc-ph` | `BK-375` | `BK-375` | `S8_PORTFOLIO_VARIANCE_OVERLAP_MILP` | Diversity is Key: Fantasy football dream teams under budget constraints |
| 54 | `2307.02188` | `2023-07-05` | `stat.ME` | `BK-378` | `BK-378` | `S6_GBDT45_AND_COUPLED_EQUILIBRIUM_FUSION` | Improving Algorithms for Fantasy Basketball |
| 55 | `2307.13807` | `2023-07-11` | `q-fin.PM` | `BK-375` | `BK-375` | `S8_HARVEY_HETEROSKEDASTIC_NACI_AND_ESS_ABSTAIN` | Sports Betting: an application of neural networks and modern portfolio theory to the English Premier League |
| 56 | `2309.15253` | `2023-09-26` | `cs.LG` | `BK-367` | `BK-386` | `S8_PORTFOLIO_VARIANCE_OVERLAP_MILP` | Method and Validation for Optimal Lineup Creation for Daily Fantasy Football Using Machine Learning and Linear Programming |
| 57 | `2311.03490` | `2023-11-06` | `stat.AP` | `BK-370` | `BK-389` | `S6_GBDT45_AND_COUPLED_EQUILIBRIUM_FUSION` | Analytics, have some humility: a statistical view of fourth-down decision making |
| 58 | `2403.03862` | `2024-03-06` | `stat.OT` | `BK-370` | `BK-389` | `S2_SWITCHING_LDS_QB_AND_GRAPH_LAPLACIAN` | An analysis of the NCAA college football playoff team selections using an Elo ratings model |
| 59 | `2403.14769` | `2024-03-21` | `stat.AP` | `BK-373` | `BK-388` | `S4_UNIVERSE_PHYSICS_CIRCADIAN_BIOMECHANICS` | Fractional Tackles: Leveraging Player Tracking Data for Within-Play Tackling Evaluation in American Football |
| 60 | `2403.16282` | `2024-03-24` | `cs.LG` | `BK-372` | `BK-372` | `S6_GBDT45_AND_COUPLED_EQUILIBRIUM_FUSION` | The Evolution of Football Betting- A Machine Learning Approach to Match Outcome Forecasting and Bookmaker Odds Estimation |
| 61 | `2406.12252` | `2024-06-18` | `cs.CL` | `BK-380` | `BK-380` | `S1_ASOF_LEAK_GUARD_AND_POLARITY` | Language and Multimodal Models in Sports: A Survey of Datasets and Applications |
| 62 | `2407.08508` | `2024-07-11` | `stat.AP` | `BK-373` | `BK-388` | `S4_UNIVERSE_PHYSICS_CIRCADIAN_BIOMECHANICS` | PEP: a tackle value measuring the prevention of expected points |
| 63 | `2408.08331` | `2024-08-14` | `stat.AP` | `BK-376` | `BK-376` | `S6_GBDT45_AND_COUPLED_EQUILIBRIUM_FUSION` | Match predictions in soccer: Machine learning vs. Poisson approaches |
| 64 | `2409.09884` | `2024-09-15` | `stat.ME` | `BK-378` | `BK-378` | `S2_SWITCHING_LDS_QB_AND_GRAPH_LAPLACIAN` | Dynamic quantification of player value for fantasy basketball |
| 65 | `2410.21484` | `2024-10-28` | `cs.LG` | `BK-370` | `BK-370` | `S9_POSTGAME_MURPHY_HLN_MCS_SUPERMARTINGALE` | A Systematic Review of Machine Learning in Sports Betting: Techniques, Challenges, and Future Directions |
| 66 | `2411.11012` | `2024-11-17` | `math.NA` | `BK-375` | `BK-375` | `S8_PORTFOLIO_VARIANCE_OVERLAP_MILP` | Optimizing Daily Fantasy Baseball Lineups: A Linear Programming Approach for Enhanced Accuracy |
| 67 | `2412.14144` | `2024-12-18` | `q-fin.PM` | `BK-372` | `BK-387` | `S9_POSTGAME_MURPHY_HLN_MCS_SUPERMARTINGALE` | Application of the Kelly Criterion to Prediction Markets |
| 68 | `2412.19215` | `2024-12-26` | `cs.AI` | `BK-378` | `BK-378` | `S8_PORTFOLIO_VARIANCE_OVERLAP_MILP` | Optimizing Fantasy Sports Team Selection with Deep Reinforcement Learning |
| 69 | `2501.00933` | `2025-01-01` | `stat.ME` | `BK-378` | `BK-378` | `S8_PORTFOLIO_VARIANCE_OVERLAP_MILP` | Optimizing for Rotisserie Fantasy Basketball |
| 70 | `2503.19809` | `2025-03-25` | `cs.AI` | `BK-374` | `BK-374` | `S4_UNIVERSE_PHYSICS_CIRCADIAN_BIOMECHANICS` | Simulating Tracking Data to Advance Sports Analytics Research |
| 71 | `2505.02170` | `2025-05-04` | `cs.CE` | `BK-367` | `BK-386` | `S8_PORTFOLIO_VARIANCE_OVERLAP_MILP` | A data-driven framework for team selection in Fantasy Premier League |
| 72 | `2505.21275` | `2025-05-27` | `econ.GN` | `BK-377` | `BK-377` | `S9_POSTGAME_MURPHY_HLN_MCS_SUPERMARTINGALE` | Do Betting Markets Sense a Goal Coming? Evidence from the German Bundesliga |
| 73 | `2506.03057` | `2025-06-03` | `stat.AP` | `BK-376` | `BK-389` | `S5_ZERO_BOOKMAKER_FWL_MP_LOWDIN_WHITENING` | Partially Regularized Ordinal Regression to Adjust Teams' Scoring for Strength of Schedule and Complementary Unit Performance in American Football |
| 74 | `2508.09992` | `2025-07-29` | `cs.LG` | `BK-378` | `BK-378` | `S8_PORTFOLIO_VARIANCE_OVERLAP_MILP` | OpenFPL: An open-source forecasting method rivaling state-of-the-art Fantasy Premier League services |
| 75 | `2508.14065` | `2025-08-11` | `cs.IR` | `BK-379` | `BK-379` | `S8_PORTFOLIO_VARIANCE_OVERLAP_MILP` | Personalized Contest Recommendation in Fantasy Sports |
| 76 | `2511.17535` | `2025-11-05` | `cs.NE` | `BK-378` | `BK-378` | `S8_PORTFOLIO_VARIANCE_OVERLAP_MILP` | A Genetic Algorithm for Optimizing Fantasy Football Trades with Playoff Biasing |
| 77 | `2511.18730` | `2025-11-24` | `cs.LG` | `BK-369` | `BK-389` | `S6_GBDT45_AND_COUPLED_EQUILIBRIUM_FUSION` | Large-Scale In-Game Outcome Forecasting for Match, Team and Players in Football using an Axial Transformer Neural Network |
| 78 | `2601.18774` | `2026-01-26` | `stat.AP` | `BK-371` | `BK-389` | `S9_POSTGAME_MURPHY_HLN_MCS_SUPERMARTINGALE` | The Blown Lead Paradox: A Pathwise Calibration Benchmark for Win Probability Forecasts |
| 79 | `2603.26620` | `2026-03-27` | `math.OC` | `BK-372` | `BK-387` | `S8_HARVEY_HETEROSKEDASTIC_NACI_AND_ESS_ABSTAIN` | Optimal Parlay Wagering and Whitrow Asymptotics: A State-Price and Implicit-Cash Treatment |
| 80 | `2604.13796` | `2026-04-15` | `cs.IR` | `BK-379` | `BK-379` | `S8_PORTFOLIO_VARIANCE_OVERLAP_MILP` | Driving Engagement in Daily Fantasy Sports with a Scalable and Urgency-Aware Ranking Engine |
| 81 | `2604.17194` | `2026-04-19` | `stat.ML` | `BK-372` | `BK-372` | `S9_POSTGAME_MURPHY_HLN_MCS_SUPERMARTINGALE` | Forecast Sports Outcomes under Efficient Market Hypothesis: Theoretical and Experimental Analysis of Odds-Only and Generalised Linear Models |
| 82 | `2605.16066` | `2026-05-15` | `stat.AP` | `BK-377` | `BK-389` | `S6_GBDT45_AND_COUPLED_EQUILIBRIUM_FUSION` | A market-initialised accelerated failure time model for in-play football forecasting |
| 83 | `2607.14430` | `2026-07-15` | `cs.SI` | `BK-372` | `BK-387` | `S8_HARVEY_HETEROSKEDASTIC_NACI_AND_ESS_ABSTAIN` | Prices, Probabilities, and Parlays: Systematic Bias in Sports Prediction Markets |
| 84 | `2611.10152` | `2026-11-06` | `stat.AP` | `BK-368` | `BK-387` | `S6_GBDT45_AND_COUPLED_EQUILIBRIUM_FUSION` | Modeling the Joint Distribution of Box Score Statistics: A Gaussian Copula Approach |
| 85 | `2605.15156` | `2026-05-14` | `cs.CL` | `BK-343` | `BK-381` | `S1_ASOF_LEAK_GUARD_AND_POLARITY` | MeMo: Memory as a Model |
