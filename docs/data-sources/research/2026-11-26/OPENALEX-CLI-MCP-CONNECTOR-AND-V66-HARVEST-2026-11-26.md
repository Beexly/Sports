# OpenAlex Official CLI, Streamable HTTP MCP Connector & Sovereign V66 Resolve-First Harvest (2026-11-26)

## 1. Executive Summary & Credential Hygiene

- **Generated UTC**: `2026-11-26T07:10:41Z`
- **Skill & Terms Provenance**: Executed under `literature-search-openalex` rules (`resolve -> filter`, compact `select`, zero fabricated IDs/DOIs). OpenAlex metadata is CC0 (`https://help.openalex.org/`); individual retrieved paper licenses must always be checked before any full-text redistribution (`COMMERCIAL_USE_BLOCKED` / `LEARN_AND_REASON_ONLY` for restricted publisher PDFs).
- **Credential Security**: Scrubbed all 5 legacy hardcoded API key occurrences from tracked scripts/docs and migrated authentication exclusively to untracked `$OPENALEX_API_KEY` (`0600` `.env.local` / `~/.env`).
- **Official CLI**: `openalex, version 0.3.2` (`pip install openalex-official`) verified live (`pre-run remaining: 9144`, `post-run remaining: 9092` out of `$1.00/day` = `10,000` daily credits).
- **Official Streamable HTTP MCP**: Registered `https://mcp.openalex.org/mcp` in `.mcp.json` (`configured=True`, `17` tools: `12` read + `5` author curation).
- **CLI Parallel Checkpointed Download Proof**: Downloaded `10/10` canonical `W*.json` work records (`exit_code=0`): `W1480768621, W1588819017, W2172229041, W2232432533, W2773235741, W2787615756, W2922110817, W2943913950, W3034151283, W4361012985`.
- **Agent Markdown Twin Probe (`Accept: text/markdown`)**: `ok=True` on `https://openalex.org/works/W2172229041` (`has_api_link_header=True`).
- **Harvest Totals**: `67` unique high-impact works (`63` net-new vs Oct 28 corpus, `60` reconstructed abstracts).

---

## 2. Foundational Sovereign V66 / V66-Props Citations Verified via DOI Resolution

| Kernel Anchor | Reference | OpenAlex ID | Year | Citations | OA | URL |
|---|---|---|---:|---:|---|---|
| `BK-579 / BK-579P` | Vovk & Petej (2012/2014) - Venn-Abers Predictors | `W2232432533` | 2012 | 92 | `True` | https://openalex.org/W2232432533 |
| `BK-580 / BK-580P` | Kull, Silva Filho & Flach (2017) - Beta Calibration | `W2773235741` | 2017 | 181 | `True` | https://openalex.org/W2773235741 |
| `BK-585 / BK-585P` | Karlis & Ntzoufras (2003) - Bivariate Poisson Sports Models | `W2172229041` | 2003 | 508 | `False` | https://openalex.org/W2172229041 |
| `BK-585 / BK-585P` | Cattelan, Varin & Firth (2013) - Dynamic Bradley-Terry Tournaments | `W1588819017` | 2012 | 171 | `True` | https://openalex.org/W1588819017 |
| `BK-585P` | Koopman & Lit (2015) - Dynamic Bivariate Poisson Match Forecasting | `W1480768621` | 2013 | 173 | `True` | https://openalex.org/W1480768621 |
| `Stage-2 / nflWAR` | Yurko, Ventura & Horowitz (2019) - nflWAR Play-by-Play Valuation | `W2787615756` | 2019 | 78 | `True` | https://openalex.org/W2787615756 |

---

## 3. Resolve-First (`resolve -> filter`) Pillar Queries & Reproducible OQL

| Pillar | Resolved Topic | Total in OpenAlex | Sampled | Canonical OQL |
|---|---|---:|---:|---|
| `P1_CONFORMAL_AND_VENN_ABERS_CALIBRATION` | `T12072` (Machine Learning and Algorithms) | 1,084 | 14 | `works where topics.id = T12072 and publication_year:>2019 and is_retracted:false and title_and_abstract.search:calibration|conformal sort by cited_by_count desc` |
| `P2_SPORTS_ANALYTICS_AND_NFL_TRACKING` | `T11674` (Sports Analytics and Performance) | 10,018 | 15 | `works where topics.id = T11674 and publication_year:>2019 and is_retracted:false and title_and_abstract.search:NFL|football|quarterback|tracking sort by cited_by_count desc` |
| `P3_HIGH_DIMENSIONAL_SHRINKAGE_AND_FWL_RIDGE` | `T10136` (Statistical Methods and Inference) | 4,805 | 12 | `works where topics.id = T10136 and publication_year:>2019 and is_retracted:false and title_and_abstract.search:ridge|shrinkage|conformal|collinearity sort by cited_by_count desc` |
| `P4_COUNT_REGRESSION_AND_BIVARIATE_POISSON_BT` | `T11674` (Sports Analytics and Performance) | 678 | 12 | `works where topics.id = T11674 and publication_year:>2014 and is_retracted:false and title_and_abstract.search:Poisson|Bradley-Terry|Skellam|bivariate sort by cited_by_count desc` |
| `P5_SPORTS_INJURY_SURVIVAL_AND_WORKLOAD` | `T11246` (Sports injuries and prevention) | 10,261 | 12 | `works where topics.id = T11246 and publication_year:>2020 and is_retracted:false and title_and_abstract.search:workload|hamstring|concussion|turf|survival sort by cited_by_count desc` |

---

## 4. Official OpenAlex MCP Connector Tool Catalog (`https://mcp.openalex.org/mcp`)

| Tool | Mode | Purpose |
|---|---|---|
| `search_works` | `read` | Keyword/Boolean, semantic, or direct OQL work search with canonical OQL echo |
| `get_work` | `read` | Free ($0.00) singleton lookup by OpenAlex ID, DOI, PMID, or PMCID |
| `read_reviews` | `read` | Fetch linked open peer-review texts as third-party data |
| `resolve_references` | `read` | Audit up to 25 citations/DOIs/free-text refs per call for hallucination/DOI check |
| `list_citations` | `read` | List citing works, referenced works, or related works |
| `search_entities` | `read` | Search authors, institutions, sources, topics, funders, and publishers |
| `get_entity` | `read` | Free ($0.00) full profile for an author, institution, source, topic, funder, or publisher |
| `group_works` | `read` | Faceted aggregation by year, topic, OA status, top-1%/10% cited, institution, or source |
| `analyze_works` | `read` | One-call bibliometric profile (volume, OA share, top-10% cited, trends, collaborations) |
| `find_keywords` | `read` | Discover canonical OpenAlex keywords and work counts for a topic |
| `keyword_search` | `read` | Systematic multi-part search combining phrase + semantic OpenAlex keywords with samples |
| `read_docs` | `read` | Read bundled canonical OpenAlex documentation (OQL, API quick ref, curation API) |
| `get_my_account` | `account_curation` | Inspect connected account, active budget key, and claimed author profile |
| `claim_author_profile` | `account_curation` | Claim author profile via verified institutional email or verification link |
| `find_candidate_works` | `account_curation` | Find missing works matching author bylines, ORCID, or duplicate profiles |
| `submit_curations` | `account_curation` | Submit recorded, reversible author profile curations |
| `list_my_curations` | `account_curation` | Check status of submitted curations (pending, applied, superseded, not applied) |

---

## 5. Complete Paper Source URL Provenance (`literature-search-openalex` Core Rule #1)

| OpenAlex ID | Year | Cites | Pillar | Title | OpenAlex URL |
|---|---:|---:|---|---|---|
| `W4361012985` | 2023 | 3620 | `P1_CONFORMAL_AND_VENN_ABERS_CALIBRATION` | Conformal Prediction: A Gentle Introduction | https://openalex.org/W4361012985 |
| `W4380574892` | 2023 | 1556 | `P5_SPORTS_INJURY_SURVIVAL_AND_WORKLOAD` | Consensus statement on concussion in sport: the 6th International Conference on Concussion in Sport-Amsterdam, October 2022 | https://openalex.org/W4380574892 |
| `W3089065092` | 2020 | 1255 | `P3_HIGH_DIMENSIONAL_SHRINKAGE_AND_FWL_RIDGE` | Quasi-oracle estimation of heterogeneous treatment effects | https://openalex.org/W3089065092 |
| `W4380490520` | 2023 | 1099 | `P3_HIGH_DIMENSIONAL_SHRINKAGE_AND_FWL_RIDGE` | Conformal prediction beyond exchangeability | https://openalex.org/W4380490520 |
| `W3172668605` | 2021 | 891 | `P3_HIGH_DIMENSIONAL_SHRINKAGE_AND_FWL_RIDGE` | Adaptive Conformal Inference Under Distribution Shift | https://openalex.org/W3172668605 |
| `W2943913950` | 2021 | 774 | `P1_CONFORMAL_AND_VENN_ABERS_CALIBRATION` | Predictive inference with the jackknife+ | https://openalex.org/W2943913950 |
| `W3034151283` | 2020 | 772 | `P1_CONFORMAL_AND_VENN_ABERS_CALIBRATION` | Classification with Valid and Adaptive Coverage | https://openalex.org/W3034151283 |
| `W2622003161` | 2026 | 556 | `P3_HIGH_DIMENSIONAL_SHRINKAGE_AND_FWL_RIDGE` | Double/debiased machine learning for treatment and structural parameters | https://openalex.org/W2622003161 |
| `W2922110817` | 2020 | 544 | `P1_CONFORMAL_AND_VENN_ABERS_CALIBRATION` | The limits of distribution-free conditional predictive inference | https://openalex.org/W2922110817 |
| `W2797510035` | 2020 | 537 | `P3_HIGH_DIMENSIONAL_SHRINKAGE_AND_FWL_RIDGE` | The hardness of conditional independence testing and the generalised covariance measure | https://openalex.org/W2797510035 |
| `W4410803261` | 2025 | 515 | `P1_CONFORMAL_AND_VENN_ABERS_CALIBRATION` | Learn then test: Calibrating predictive algorithms to achieve risk control | https://openalex.org/W4410803261 |
| `W4311118041` | 2022 | 513 | `P5_SPORTS_INJURY_SURVIVAL_AND_WORKLOAD` | Hamstring injury rates have increased during recent seasons and now constitute 24% of all injuries in men's professional football: the UEFA Elite Club Injury Study from 2001/02 to 2021/22 | https://openalex.org/W4311118041 |
| `W2172229041` | 2003 | 508 | `FOUNDATIONAL_SOVEREIGN_SPINE` | Analysis of sports data by using bivariate Poisson models | https://openalex.org/W2172229041 |
| `W3170865782` | 2020 | 469 | `P1_CONFORMAL_AND_VENN_ABERS_CALIBRATION` | Environment Inference for Invariant Learning | https://openalex.org/W3170865782 |
| `W1517040319` | 2016 | 439 | `P4_COUNT_REGRESSION_AND_BIVARIATE_POISSON_BT` | Rank Centrality: Ranking from Pairwise Comparisons | https://openalex.org/W1517040319 |
| `W3025031475` | 2022 | 388 | `P3_HIGH_DIMENSIONAL_SHRINKAGE_AND_FWL_RIDGE` | Conformal prediction: A unified review of theory and new challenges | https://openalex.org/W3025031475 |
| `W4225602389` | 2022 | 386 | `P3_HIGH_DIMENSIONAL_SHRINKAGE_AND_FWL_RIDGE` | Adaptive Conformal Predictions for Time Series | https://openalex.org/W4225602389 |
| `W3206159334` | 2021 | 377 | `P3_HIGH_DIMENSIONAL_SHRINKAGE_AND_FWL_RIDGE` | Conformal Inference of Counterfactuals and Individual Treatment Effects | https://openalex.org/W3206159334 |
| `W4312294904` | 2022 | 368 | `P1_CONFORMAL_AND_VENN_ABERS_CALIBRATION` | Algorithmic Learning in a Random World | https://openalex.org/W4312294904 |
| `W4290055968` | 2024 | 354 | `P1_CONFORMAL_AND_VENN_ABERS_CALIBRATION` | Conformal Risk Control | https://openalex.org/W4290055968 |
| `W3016752259` | 2020 | 304 | `P2_SPORTS_ANALYTICS_AND_NFL_TRACKING` | Unlocking the potential of big data to support tactical performance analysis in professional soccer: A systematic review | https://openalex.org/W3016752259 |
| `W4404571268` | 2024 | 280 | `P1_CONFORMAL_AND_VENN_ABERS_CALIBRATION` | Theoretical Foundations of Conformal Prediction | https://openalex.org/W4404571268 |
| `W3049495902` | 2020 | 276 | `P2_SPORTS_ANALYTICS_AND_NFL_TRACKING` | Video assistant referees (VAR): The impact of technology on decision making in association football referees | https://openalex.org/W3049495902 |
| `W3093117831` | 2020 | 242 | `P2_SPORTS_ANALYTICS_AND_NFL_TRACKING` | Causal effects of an absent crowd on performances and refereeing decisions during Covid-19 | https://openalex.org/W3093117831 |
| `W4229443179` | 2022 | 240 | `P2_SPORTS_ANALYTICS_AND_NFL_TRACKING` | Impact of Match Type and Match Halves on Referees' Physical Performance and Decision-Making Distance in Chinese Football Super League | https://openalex.org/W4229443179 |
| `W3135116242` | 2021 | 229 | `P5_SPORTS_INJURY_SURVIVAL_AND_WORKLOAD` | Load Measures in Training/Match Monitoring in Soccer: A Systematic Review | https://openalex.org/W3135116242 |
| `W4380730255` | 2023 | 229 | `P5_SPORTS_INJURY_SURVIVAL_AND_WORKLOAD` | Rest and exercise early after sport-related concussion: a systematic review and meta-analysis | https://openalex.org/W4380730255 |
| `W4380574940` | 2023 | 227 | `P5_SPORTS_INJURY_SURVIVAL_AND_WORKLOAD` | Introducing the Sport Concussion Assessment Tool 6 (SCAT6) | https://openalex.org/W4380574940 |
| `W4380574860` | 2023 | 224 | `P5_SPORTS_INJURY_SURVIVAL_AND_WORKLOAD` | Clinical recovery from concussion-return to school and sport: a systematic review and meta-analysis | https://openalex.org/W4380574860 |
| `W3147122783` | 2021 | 220 | `P2_SPORTS_ANALYTICS_AND_NFL_TRACKING` | A Goal Scoring Probability Model for Shots Based on Synchronized Positional and Event Data in Football (Soccer) | https://openalex.org/W3147122783 |
| `W7133231721` | 2023 | 217 | `P1_CONFORMAL_AND_VENN_ABERS_CALIBRATION` | Class-Conditional Conformal Prediction with Many Classes | https://openalex.org/W7133231721 |
| `W3120532656` | 2021 | 216 | `P1_CONFORMAL_AND_VENN_ABERS_CALIBRATION` | Explainable Active Learning (XAL): Toward AI Explanations as Interfaces for Machine Teachers | https://openalex.org/W3120532656 |
| `W4220812551` | 2022 | 215 | `P5_SPORTS_INJURY_SURVIVAL_AND_WORKLOAD` | Running-Related Biomechanical Risk Factors for Overuse Injuries in Distance Runners: A Systematic Review Considering Injury Specificity and the Potentials for Future Research | https://openalex.org/W4220812551 |
| `W3027969853` | 2020 | 214 | `P2_SPORTS_ANALYTICS_AND_NFL_TRACKING` | Estimation of injury costs: financial damage of English Premier League teams' underachievement due to injuries | https://openalex.org/W3027969853 |
| `W4404849443` | 2024 | 214 | `P2_SPORTS_ANALYTICS_AND_NFL_TRACKING` | Machine learning approaches to injury risk prediction in sport: a scoping review with evidence synthesis | https://openalex.org/W4404849443 |
| `W3204617118` | 2021 | 213 | `P5_SPORTS_INJURY_SURVIVAL_AND_WORKLOAD` | Early targeted heart rate aerobic exercise versus placebo stretching for sport-related concussion in adolescents: a randomised controlled trial | https://openalex.org/W3204617118 |
| `W4413400699` | 2025 | 212 | `P5_SPORTS_INJURY_SURVIVAL_AND_WORKLOAD` | Artificial Intelligence in Sports Biomechanics: A Scoping Review on Wearable Technology, Motion Analysis, and Injury Prevention | https://openalex.org/W4413400699 |
| `W4392514192` | 2024 | 211 | `P2_SPORTS_ANALYTICS_AND_NFL_TRACKING` | Digital technologies in sports: Opportunities, challenges, and strategies for safeguarding athlete wellbeing and competitive integrity in the digital era | https://openalex.org/W4392514192 |
| `W3165069250` | 2021 | 209 | `P5_SPORTS_INJURY_SURVIVAL_AND_WORKLOAD` | Sex differences in injury rates in team-sport athletes: A systematic review and meta-regression analysis | https://openalex.org/W3165069250 |
| `W4380574905` | 2023 | 196 | `P5_SPORTS_INJURY_SURVIVAL_AND_WORKLOAD` | Prevention strategies and modifiable risk factors for sport-related concussions and head impacts: a systematic review and meta-analysis | https://openalex.org/W4380574905 |
| `W4392947498` | 2024 | 195 | `P2_SPORTS_ANALYTICS_AND_NFL_TRACKING` | TacticAI: an AI assistant for football tactics | https://openalex.org/W4392947498 |
| `W3200104287` | 2021 | 191 | `P5_SPORTS_INJURY_SURVIVAL_AND_WORKLOAD` | ACSM Expert Consensus Statement on Exertional Heat Illness: Recognition, Management, and Return to Activity | https://openalex.org/W3200104287 |
| `W3102441345` | 2021 | 186 | `P2_SPORTS_ANALYTICS_AND_NFL_TRACKING` | Game Plan: What AI can do for Football, and What Football can do for AI | https://openalex.org/W3102441345 |
| `W2773235741` | 2017 | 181 | `FOUNDATIONAL_SOVEREIGN_SPINE` | Beyond sigmoids: How to obtain well-calibrated probabilities from binary classifiers with beta calibration | https://openalex.org/W2773235741 |
| `W3180013315` | 2021 | 179 | `P2_SPORTS_ANALYTICS_AND_NFL_TRACKING` | Does Crowd Support Drive the Home Advantage in Professional Football? Evidence from German Ghost Games during the COVID-19 Pandemic | https://openalex.org/W3180013315 |
| `W1480768621` | 2013 | 173 | `FOUNDATIONAL_SOVEREIGN_SPINE` | A Dynamic Bivariate Poisson Model for Analysing and Forecasting Match Results in the English Premier League | https://openalex.org/W1480768621 |
| `W1588819017` | 2012 | 171 | `FOUNDATIONAL_SOVEREIGN_SPINE` | Dynamic Bradley-Terry Modelling of Sports Tournaments | https://openalex.org/W1588819017 |
| `W3041560869` | 2020 | 170 | `P1_CONFORMAL_AND_VENN_ABERS_CALIBRATION` | Knowing what you know: valid and validated confidence sets in multiclass and multilabel prediction | https://openalex.org/W3041560869 |
| `W3098081048` | 2021 | 170 | `P2_SPORTS_ANALYTICS_AND_NFL_TRACKING` | A framework for the fine-grained evaluation of the instantaneous expected value of soccer possessions | https://openalex.org/W3098081048 |
| `W3147165070` | 2021 | 166 | `P2_SPORTS_ANALYTICS_AND_NFL_TRACKING` | How does spectator presence affect football? Home advantage remains in European top-class football matches played without spectators during the COVID-19 pandemic | https://openalex.org/W3147165070 |
| `W3205172936` | 2022 | 163 | `P1_CONFORMAL_AND_VENN_ABERS_CALIBRATION` | Learning Optimal Conformal Classifiers | https://openalex.org/W3205172936 |
| `W4362602314` | 2023 | 159 | `P2_SPORTS_ANALYTICS_AND_NFL_TRACKING` | Expected goals in football: Improving model performance and demonstrating value | https://openalex.org/W4362602314 |
| `W4321177777` | 2023 | 154 | `P1_CONFORMAL_AND_VENN_ABERS_CALIBRATION` | Improved Online Conformal Prediction via Strongly Adaptive Online Learning | https://openalex.org/W4321177777 |
| `W3197269756` | 2021 | 149 | `P2_SPORTS_ANALYTICS_AND_NFL_TRACKING` | Dealing with small samples in football research | https://openalex.org/W3197269756 |
| `W2800863307` | 2018 | 141 | `P4_COUNT_REGRESSION_AND_BIVARIATE_POISSON_BT` | The relative age effect is larger in Italian soccer top-level youth categories and smaller in Serie A | https://openalex.org/W2800863307 |
| `W2763571936` | 2015 | 140 | `P4_COUNT_REGRESSION_AND_BIVARIATE_POISSON_BT` | Analysis of Corner Kick Success in Elite Football | https://openalex.org/W2763571936 |
| `W2966564146` | 2019 | 136 | `P4_COUNT_REGRESSION_AND_BIVARIATE_POISSON_BT` | Technical and physical match performance of teams in the 2018 FIFA World Cup: Effects of two different playing styles | https://openalex.org/W2966564146 |
| `W2574841627` | 2017 | 135 | `P4_COUNT_REGRESSION_AND_BIVARIATE_POISSON_BT` | A bivariate Weibull count model for forecasting association football scores | https://openalex.org/W2574841627 |
| `W1815702575` | 2016 | 118 | `P4_COUNT_REGRESSION_AND_BIVARIATE_POISSON_BT` | Stochastically Transitive Models for Pairwise Comparisons: Statistical and Computational Issues | https://openalex.org/W1815702575 |
| `W2472454666` | 2016 | 105 | `P4_COUNT_REGRESSION_AND_BIVARIATE_POISSON_BT` | When do soccer players peak? A note | https://openalex.org/W2472454666 |
| `W3117212949` | 2021 | 101 | `P4_COUNT_REGRESSION_AND_BIVARIATE_POISSON_BT` | Estimating the change in soccer's home advantage during the Covid-19 pandemic using bivariate Poisson regression | https://openalex.org/W3117212949 |
| `W2232432533` | 2012 | 92 | `FOUNDATIONAL_SOVEREIGN_SPINE` | Venn-Abers predictors | https://openalex.org/W2232432533 |
| `W2960685216` | 2019 | 91 | `P4_COUNT_REGRESSION_AND_BIVARIATE_POISSON_BT` | A hybrid random forest to predict soccer matches in international tournaments | https://openalex.org/W2960685216 |
| `W2954999263` | 2019 | 90 | `P4_COUNT_REGRESSION_AND_BIVARIATE_POISSON_BT` | The Beginning of Senior Career in Team Sport Is Affected by Relative Age Effect | https://openalex.org/W2954999263 |
| `W2787615756` | 2019 | 78 | `FOUNDATIONAL_SOVEREIGN_SPINE` | nflWAR: a reproducible method for offensive player evaluation in football | https://openalex.org/W2787615756 |
| `W2952986156` | 2019 | 77 | `P4_COUNT_REGRESSION_AND_BIVARIATE_POISSON_BT` | A new paradigm to understand success in professional football: analysis of match statistics in LaLiga for 8 complete seasons | https://openalex.org/W2952986156 |
| `W2509158745` | 2016 | 76 | `P4_COUNT_REGRESSION_AND_BIVARIATE_POISSON_BT` | Game injuries in relation to game schedules in the National Basketball Association | https://openalex.org/W2509158745 |
