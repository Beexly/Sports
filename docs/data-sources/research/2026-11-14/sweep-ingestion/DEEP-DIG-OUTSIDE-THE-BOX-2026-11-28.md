# Deep Dig Wave 3: Outside the Box - Programming, Computer Science, Data Science, Psychology

Date: 2026-11-28. Scope: Garrett's library, non-sports shelves only, mined for transferable method-grade material the sports passes under-leverage.
Sources: EQUATIONS-MASTER.jsonl (940,102 rows) and SITUATIONAL-MASTER.jsonl (102,082 rows) at /home/hatch/workspace/extraction-mandate-2026-11-10/extraction-output/, plus full book texts at /home/hatch/workspace/full-library-2026-11-12/text/ (218 texts in 5 lanes).
Count method: every count below is `grep -ciF "<term>"` on the named master (case-insensitive fixed string, one count per row containing the term). Counts marked POLLUTED were sample-checked and found dominated by substring noise; the note says what the real signal is.

## 1. Shelf inventory: what actually exists

### Programming / computer science shelf (lane books-c-systems, 35 texts; plus CS titles in books-must-have)
- Arpaci-Dusseau, Operating Systems: Three Easy Pieces (2018); Cox/Kaashoek/Morris, xv6 book rev11 (2018); Hailperin, Operating Systems and Middleware (2019); McKenney, Is Parallel Programming Hard? (2025); Downey, The Little Book of Semaphores (2016); Downey, Think Complexity 2e (2018).
- Barroso/Holzle/Ranganathan, The Datacenter as a Computer 3e (2018); Burns, Designing Distributed Systems (2018); Aspnes, Notes on Theory of Distributed Systems (2025); Bailis, Coordination Avoidance in Distributed Databases (thesis, 2015); Bailis/Hellerstein/Stonebraker, Readings in Database Systems 5e (2015); Hellerstein/Stonebraker/Hamilton, Architecture of a Database System (2007); Rogov, PostgreSQL 14 Internals (2023).
- Kleppmann, Making Sense of Stream Processing (2016); Kreps, I Heart Logs (2014); Narkhede/Shapira/Palino, Kafka: The Definitive Guide 1e (2017); Stopford, Designing Event-Driven Systems (2018); Betts et al., Exploring CQRS and Event Sourcing (2012); Microsoft, .NET Microservices Architecture eBook (2023).
- Peterson/Davie, Computer Networks: A Systems Approach v6.1 (2024); Dordal, An Introduction to Computer Networks 2e (2023); Hall, Beej's Guide to Network Programming.
- Robinson/Webber/Eifrem, Graph Databases 2e (2015); Hamilton, Graph Representation Learning (2020).
- Blum/Hopcroft/Kannan, Foundations of Data Science (2020) - Chapter 6 is streaming, sketching, and sampling for massive data.
- Easley/Kleinberg, Networks, Crowds, and Markets (2010) - the crowd-wisdom and cascade anchor (see Psychology).
- Kochenderfer/Wheeler/Wray, Algorithms for Decision Making (2022) - decision-making under uncertainty, POMDPs (258 POMDP mentions in text), multi-armed bandits (15 mentions).
- Majors/Fong-Jones/Miranda, Observability Engineering 2e (2026).
- van der Aalst/Carmona, Process Mining Handbook (2022).
- Saltzer/Kaashoek, Principles of Computer System Design Part II (2009); Lampson, Hints and Principles for Computer System Design (2021); Beekmans/Dubbs, Linux From Scratch 12.4 (2025); Xiao/Zhu, Foundations of Large Language Models (2025).
- In books-must-have: Arora/Barak, Computational Complexity (2009); Hopcroft/Ullman, Automata Theory (1979); Williamson/Shmoys, The Design of Approximation Algorithms (2011); Spielman, Spectral and Algebraic Graph Theory (2023).

### Data science shelf (lane books-d-models, 53 texts; plus stats titles in books-must-have)
- Hernan/Robins, Causal Inference: What If (2020); Peters/Janzing/Scholkopf, Elements of Causal Inference (2017).
- Lattimore/Szepesvari, Bandit Algorithms (2020); Slivkins, Introduction to Multi-Armed Bandits (2019, must-have); Shalev-Shwartz, Online Learning and Online Convex Optimization (2012); Hazan, Introduction to Online Convex Optimization (2022, must-have).
- Gelman et al., Bayesian Data Analysis 3e (2013); Murphy, Probabilistic Machine Learning: Advanced Topics (2023); Bishop, Pattern Recognition and Machine Learning (2006); Hastie/Tibshirani/Friedman, Elements of Statistical Learning (2009); Mohri/Rostamizadeh/Talwalkar, Foundations of Machine Learning 2e (2018); Shalev-Shwartz/Ben-David, Understanding Machine Learning (2014); Bach, Learning Theory from First Principles (2024); Vershynin, High-Dimensional Probability (2026); Blum/Hopcroft/Kannan, Foundations of Data Science (2020).
- Diebold, Forecasting (2024); Shumway/Stoffer, Time Series Analysis and Its Applications 4e (2017, must-have).
- Garnett, Bayesian Optimization (2023); Settles, Active Learning (2012); Hutter/Kotthoff/Vanschoren, Automated Machine Learning (2019); Brazdil et al., Metalearning (2022).
- Sutton/Barto, Reinforcement Learning 2e (2018); Bertsekas, A Course in Reinforcement Learning 2e (2026) and Rollout, Policy Iteration, and Distributed RL (2020); Szepesvari, Algorithms for Reinforcement Learning (2010); Albrecht et al., Multi-Agent Reinforcement Learning (2024); Moerland et al., Model-Based RL survey (2023).
- Rasmussen/Williams, Gaussian Processes for Machine Learning (2006); Boyd/Vandenberghe, Convex Optimization (2004); Bubeck, Convex Optimization (2015, must-have); Kochenderfer/Wheeler, Algorithms for Optimization 2e (2026, must-have).
- NLP shelf inside d-models: Jurafsky/Martin, Speech and Language Processing 3e draft (2026); Eisenstein, Introduction to NLP draft (2019); Goldberg, Neural Network Methods for NLP primer draft (2017).
- MacKay, Information Theory, Inference, and Learning Algorithms (2003); Polyanskiy/Wu, Information Theory: From Coding to Learning (2025, must-have); Csiszar/Shields, Information Theory and Statistics tutorial (2004); Anderson/Guionnet/Zeitouni, Introduction to Random Matrices (2010, must-have); Tropp, Matrix Concentration Inequalities (2015, must-have); Taleb, Statistical Consequences of Fat Tails (2020, must-have).

### Psychology shelf: THERE IS NO MODERN PSYCHOLOGY SHELF (a finding, not a failure)
What exists is historical and adjacent material, all in books-must-have:
- James, The Principles of Psychology Vol. 1 and Vol. 2 (1890); Pavlov, Conditioned Reflexes (1927); Hull, Principles of Behavior (1943); Skinner, Science and Human Behavior (1953); Tolman, Purposive Behavior in Animals and Men (1932).
- Wiener, The Human Use of Human Beings (1950); Ashby, An Introduction to Cybernetics (1956).
- Keynes, A Treatise on Probability (1921); Knight, Risk, Uncertainty and Profit (1921) - uncertainty and judgment under uncertainty, pre-behavioral-economics.
- Armstrong (Ed.), Principles of Forecasting (2001) - the applied forecasting-science anchor: judgmental forecasting, bias, decomposition, bootstrapping (see Find P1).
- Easley/Kleinberg, Networks, Crowds, and Markets (2010) - information cascades, prediction markets, crowd aggregation (see Find P2).
- ABSENT: no Kahneman, no Tversky, no Tetlock, no Kahneman/Tversky heuristics-and-biases primary text, no judgment-and-decision-making textbook at all. Kahneman appears in the masters only as a cited name inside papers (EQ=92 rows, 90 of them with no library book attribution). Any Tetlock-style program must be built from Armstrong plus the paper layer, not from a shelf book.

### Out of scope but noted
books-a-sports (35 texts) skipped per the task. books-b-medical (33 texts) is a TBI/concussion clinical shelf (NASEM, NICE, VA/DoD guidelines); it carries return-to-play timelines as clinical guidance, not as survival models - see the survival negative in section 4.

## 2. Finds: programming / computer science

### Find C1 - Streaming and sketching for massive data (TRANSFER)
- What: sublinear-space streaming algorithms: reservoir sampling, frequency moments, distinct counting, and sketch data structures, with the streaming model formalized (read-once input, memory far smaller than the stream).
- Citation: Blum/Hopcroft/Kannan, Foundations of Data Science (2020), Chapter 6, "Algorithms for Massive Data Problems: Streaming, Sketching, and Sampling" (full text at text/books-c-systems/Blum-Hopcroft-Kannan-2020-FoundationsOfDataScience.pdf.txt, ch. 6 opens at text line 8820). Masters support: "Bloom filter" EQ=443, SIT=2 (book-attributed SIT row: Bailis thesis, p. 101, sec. 5.4.4); "reservoir sampling" EQ=14, SIT=1; "approximate counting" EQ=48, SIT=0.
- GSE use: the sweep/research pipeline and live sim monitoring process play-by-play and feed streams that are re-scanned repeatedly today. Sketches give always-on approximate answers (distinct players/props touched, heavy-hitter frequencies, quantiles) in fixed memory, so the pipeline can maintain live leaderboards and anomaly flags without storing or re-reading full streams. Concrete first use: a reservoir sample plus frequency sketch over incoming sweep items for dedup and topic-mix monitoring.
- Why under-leveraged: a sports pass reads this shelf as "database books." The sketching chapter is the cheapest scalability upgrade available to a pipeline that currently re-reads 1M-row masters with grep.

### Find C2 - Hybrid retrieval with reciprocal rank fusion closes the flagged dense-retrieval gap (IMPLEMENTATION)
- What: hybrid search that runs BM25 and dense (embedding) retrieval in parallel and fuses rankings with Reciprocal Rank Fusion: RRF_score(d) = sum over retrievers m of 1 / (k_rrf + rank_m(d)), k_rrf = 60.
- Citation: EQUATIONS-MASTER row EQ-W8BOOK-109-EQ-HYBRID-RRF, sourced from "Towards AI RAG, Ch. 05 - Building Hybrid RAG and Tool-Augmented Reasoning Pipelines" (lane-a genuine candidates). Masters support: "BM25" EQ=98, SIT=88; "learning to rank" EQ=464, SIT=9. Note the terminology trap: the literal string "dense retrieval" is EQ=0, SIT=0 in both masters - the earlier math map flagged KG dense retrieval as a corpus gap. The gap is in the index vocabulary, not the substance: the hybrid formula and its BM25 half are present and citable.
- GSE use: retrieval over Garrett's own corpus (the 1M-row masters, sweep dossiers, book texts) for the research pipeline and for AGY feeds. Today retrieval is grep. A BM25-plus-dense RRF layer is the standard, cheap fix and directly upgrades every future book dig.
- Why under-leveraged: the RAG source entered the masters through a football-books wave and was never connected to the retrieval problem it solves.

### Find C3 - Entity extraction exists in text, is nearly invisible in the masters (TRANSFER)
- What: named entity recognition and entity extraction as a pipeline stage (sequence labeling over tokens, gazetteers, structured output).
- Citation: Jurafsky/Martin, Speech and Language Processing 3e draft (2026), full text carries 76 mentions of "named entity" (text/books-d-models/JurafskyMartin-2026-SpeechAndLanguageProcessing-3edDraft.pdf.txt). Masters are thin: "named entity" EQ=7, SIT=4; "entity extraction" EQ=0, SIT=1.
- GSE use: the sweep pipeline's recurring loss is items captured without identifiers (player names, repo names, status IDs). An NER pass over captured post text would extract player/team/tool entities at capture time and attach them to records, attacking the CODE-NOT-RECOVERED loss class mechanically instead of by discipline.
- Why under-leveraged: the masters under-represent the NLP shelf (draft texts extract poorly), so a masters-only pass concludes entity extraction is absent. It is not; it is unindexed.

### Find C4 - Observability engineering and process mining for the agent fleet (TRANSFER)
- What: (a) observability practice for distributed systems - high-cardinality telemetry, structured events, debugging from outputs rather than dashboards; (b) process mining - reconstructing actual process flows from event logs and checking conformance against the intended process.
- Citation: Majors/Fong-Jones/Miranda, Observability Engineering 2e (2026), in library; masters "observability" EQ=237, SIT=462. van der Aalst/Carmona (Eds.), Process Mining Handbook (2022), in library; masters "process mining" EQ=526, SIT=369.
- GSE use: the fleet's known failure mode is agents finishing a step and sitting idle awaiting a wakeup that never comes (both AGY sessions, 2026-11-28). Process mining over fleet event logs would reconstruct where runs actually stall versus where the plan says they go; observability practice gives the telemetry shape to make stalls self-reporting instead of discovered by Garrett.
- Why under-leveraged: these sit on the systems shelf as "ops books." For a multi-agent operation, they are the management-science shelf.

### Find C5 - Decision-making under uncertainty: POMDPs and bandit allocation for fleet operations (TRANSFER)
- What: the Kochenderfer framework: belief-state planning, POMDP solvers, and bandit-style explore/exploit allocation for sequential decisions with noisy feedback.
- Citation: Kochenderfer/Wheeler/Wray, Algorithms for Decision Making (MIT Press, 2022), full text: 258 POMDP mentions, 15 multi-armed bandit mentions (text/books-c-systems/Kochenderfer-Wheeler-Wray-2022-AlgorithmsForDecisionMaking.pdf.txt). Masters support under the bandit counts in Find D2.
- GSE use: fleet task allocation (which agent takes which job, when to retry versus reassign, when a stalled worker is dead versus slow) is a sequential decision problem currently run on vibes and restarts. Even the simple bandit layer (track per-agent success rates per task class, allocate with UCB) is a direct upgrade; the POMDP framing is the honest model of "worker state is partially observable."
- Why under-leveraged: the book is shelved as an aerospace/decision text; nobody mapped it onto agent orchestration.

## 3. Finds: data science

### Find D1 - Anytime-valid inference: e-processes and confidence sequences (IMPLEMENTATION) - strongest find of this wave
- What: game-theoretic statistics that stay valid at arbitrary stopping times. An e-process E_t is a nonnegative process with E[E_t] bounded under the null at every t, so evidence can be monitored continuously and acted on the moment it crosses a threshold, with no peeking penalty. Empirical-Bernstein confidence sequences give anytime-valid, variance-adaptive confidence intervals for means. Self-normalized process theory (de la Pena/Lai/Shao) supplies the concentration machinery.
- Citation: EQUATIONS-MASTER lane-a candidate BK-25: "Self-Normalized Processes and Anytime-Valid Martingale e-Processes (de la Pena, Lai and Shao (2009) / Ramdas et al. (2023))", including the row: P(S_n / sqrt(V_n^2 + tau^2) >= x) <= exp(-x^2 / 2); E_t = prod_{i=1}^t (1 + lambda_i X_i). Paper layer in the masters, by title: "Time-sensitive anytime-valid testing" (755 EQ rows under its title string), "Testing mean and variance by e-processes" (518), "Reference-Null Calibrated Thresholds for E-Processes with Applications to Conformal Martingales" (755), "Multi-Armed Sequential Hypothesis Testing by Betting" (51), "E-values for Adaptive Clinical Trials: Anytime-Valid Monitoring in Practice" (28), "Anytime-Valid Distribution Shift Detection via Predictive Rank Martingales" (673). Raw counts: "anytime-valid" EQ=9411, SIT=21 (inflated by repeated candidate rows per paper, but title-verified as genuine); "e-process" EQ=1742, SIT=67.
- GSE use, three concrete homes. (1) Signal evaluation: when a new signal is wired, the engine team watches its performance accumulate game by game; classical fixed-horizon tests punish exactly that monitoring. An e-process on per-game signal edge lets the fleet promote or kill a signal the day the evidence crosses, validly. (2) Drift detection: the predictive-rank-martingale paper is a ready-made anytime-valid distribution-shift detector for input feeds (odds, tracking data) - it fires when the world changes, not at a scheduled re-check. (3) Slate board: confidence sequences on calibration error give a live, always-valid calibration band instead of a post-hoc weekly Brier audit.
- Why under-leveraged: this material entered the masters through an equations lane as formula candidates and was never read as a methodology. Every other agent pass treats sequential testing as absent (see the alpha-spending negative, section 4); the modern replacement for alpha spending is sitting in the corpus at scale.

### Find D2 - Bandit algorithms with citable UCB and Thompson machinery (IMPLEMENTATION)
- What: stochastic bandits with regret-optimal allocation: UCB (optimism under uncertainty) and Thompson sampling, with full regret theory.
- Citation: Lattimore/Szepesvari, Bandit Algorithms (Cambridge, 2020): EQUATIONS-MASTER book rows at p. 115, sec. 7.1 "The Optimism Principle" (UCB1 analysis), and SIT rows at p. 470. Slivkins, Introduction to Multi-Armed Bandits (2019), p. 16, sec. 1.3.3 "Optimism under uncertainty" (EQ and SIT rows). Szepesvari, Algorithms for Reinforcement Learning (2010), p. 48, sec. 4.2.1 (bandit UCB row). Counts: "multi-armed bandit" EQ=257, SIT=31; "Thompson sampling" EQ=69, SIT=50; "upper confidence bound" EQ=65, SIT=22.
- GSE use: (a) content operation: allocate posting slots and formats across X content types with Thompson sampling on engagement feedback instead of fixed rotation; (b) engine: allocate simulation budget across games/props by expected information gain; (c) sweep pipeline: allocate deep-read effort across accounts. All three are explore/exploit problems currently run as fixed schedules.
- Why under-leveraged: shelved as RL theory. The regret bounds are the difference between "we rotate content" and "we run an allocation policy with a guarantee."

### Find D3 - Causal inference stack: IV, synthetic control, and the diff-in-diff hole (IMPLEMENTATION / TRANSFER)
- What: (a) instrumental variables with the full identification conditions; (b) synthetic control with the classical factor model Y_{i,t} = delta_t + theta_t Z_i + lambda_t mu_i + eps_{i,t}, plus a time-aware state-space extension; (c) a worked sports IV application.
- Citation: Hernan/Robins, Causal Inference: What If (2020): 48 "instrumental variable" mentions and 101 "hazard" mentions in full text; masters "instrumental variable" EQ=127, SIT=65. Worked example in masters: arXiv:2409.03940, "Causal effect of the infield shift in the MLB," sec. 4.3 "Instrumental variables" (EQ rows). Synthetic control: masters "synthetic control" EQ=275, SIT=15, including the sports-research doc "Time-Aware Synthetic Control" (arXiv:2601.03099v1), sec. 4, equations (1)-(3) as above. Peters/Janzing/Scholkopf, Elements of Causal Inference (2017), in library.
- GSE use: evaluating the wiring order's own changes. When a signal is added or a builder default is killed, the honest question is causal: did performance change because of the change, or because the slate changed? Synthetic control (build a counterfactual slate from untreated games) and IV thinking (find variation that moves the signal but not the outcome directly) are the tools that keep the engine from fooling itself. The MLB shift paper is the template: a rule/context change as instrument, a performance outcome, a defensible estimate.
- Why under-leveraged: the causal shelf is read as epidemiology. Its actual GSE job is change evaluation for the engine itself, the one evaluation problem the operation runs every week.

### Find D4 - Survival and hazard machinery for injury-return timelines (TRANSFER)
- What: hazard functions and hazard ratios as the language of time-to-event: model time until return-to-play the way survival analysis models time until an event, with censoring (players who have not returned yet are data, not missing).
- Citation: Hernan/Robins, Causal Inference: What If (2020), hazard treatment in full text (101 "hazard" mentions; masters carry HernanRobins hazard-ratio equation rows, e.g., the associational hazard ratio at time 2 defined via Pr[Y2=1 | A=1, Y1=0]). Masters counts: "survival analysis" EQ=144, SIT=44; "hazard function" EQ=98, SIT=15; "hazard ratio" EQ=9, SIT=1.
- GSE use: the health layer currently ingests injury news as status labels (OUT / week-to-week). A hazard model over historical return timelines by injury type and position converts "week-to-week" into a return-probability curve by week, which is what availability weighting in the sims actually needs (the engine already carries a QB1 start probability and an IR ramp; this gives both a defensible shape).
- Why under-leveraged: survival analysis is filed under biostatistics. Its GSE object - time until a player returns - is a textbook survival problem, and the censoring point alone (not-yet-returned players bias naive averages downward) is worth the transfer.

### Find D5 - Concept drift detection and regime switching (IMPLEMENTATION)
- What: (a) drift detection: formal separation of concept drift from data drift, with retraining triggers; (b) regime switching: hidden Markov / switching autoregression models where the data-generating process itself changes state.
- Citation: (a) arXiv:2410.09190, "Time to Retrain? Detecting Concept Drifts in Machine Learning Systems," sec. II-A "Concept Drift and Data Drift" (EQ rows in masters); masters "concept drift" EQ=1441, SIT=46; "change point" EQ=125, SIT=20; plus a sports-native SIT source: arXiv:2206.11578, "Doubly-online changepoint detection for monitoring health status during sports activities." (b) Shumway/Stoffer, Time Series Analysis and Its Applications 4e (2017), sec. 6.9 "Hidden Markov Models and Switching Autoregression" (p. 334) and sec. 6.10 "Dynamic Linear Models with Switching" (p. 345); masters "regime switching" EQ=39, SIT=6. Diebold, Forecasting (2024), in library, is the forecasting-side companion.
- GSE use: teams change identity mid-season (scheme changes, QB changes, trade deadlines). A drift detector on team-level residuals tells the reasoning layer when priors built on early-season data have expired; regime switching is the model form for "this team is two different teams." The health-status changepoint paper is the same machinery pointed at player availability.
- Why under-leveraged: drift is treated as an MLOps buzzword. In the masters it is a 1,441-row vein with a sports-health application already attached.

### Find D6 - Partial pooling lives under "hierarchical," not its own name (TRANSFER)
- What: hierarchical Bayesian partial pooling: group-level estimates shrunk toward population means by an amount the data itself sets, the standard cure for small-sample player and team splits.
- Citation: Gelman et al., Bayesian Data Analysis 3e (2013), sec. 5.2 "Exchangeability and hierarchical models" (EQ row, p. 115: p(omega|phi) = prod_j p(omega_j|phi)); SIT row at p. 63. Terminology trap, verified: the literal string "partial pooling" is EQ=2, SIT=14 in the masters - the earlier math map counted it as near-absent. The substance is present under hierarchical-model and shrinkage vocabulary: combined pooling term set (partial pooling / shrinkage estimator / hierarchical model) totals 663 EQ rows, 44 of them book-attributed to Bayesian Data Analysis 3e; Polyanskiy/Wu (2025), sec. 30.4, carries the James-Stein shrinkage bound row (p. 617).
- GSE use: player props and matchup splits are small-sample by construction. Partial pooling across positions, teams, and weeks is how the engine stops overreacting to a 3-game split while still letting real breakouts separate. Directly relevant to participation-gated props and QB/WR split features.
- Why under-leveraged: a name-based search says "2 rows." A concept-based search says the canonical textbook treatment is on the shelf with page numbers.

### Find D7 - Multiple comparisons: the FDR machinery is paper-sourced, book-thin (TRANSFER, with a warning)
- What: false discovery rate control when many hypotheses are tested at once - the engine's exact situation when dozens of candidate signals are screened on the same historical data.
- Citation: masters "false discovery rate" EQ=70, SIT=3. The citable worked treatment in the corpus is a paper, not a book: arXiv:2405.19146, "I Bet You Did Not Mean That: Testing Semantic Importance via Betting," sec. 3.6 "Controlling False Discovery Rate when Testing Multiple Concepts" (EQ rows). Note the same paper is an e-value/betting paper, which ties D7 back to D1: the modern route is FDR control via e-values, valid under arbitrary dependence and optional stopping.
- GSE use: every sweep-to-signal promotion decision is one of many simultaneous tests. Without FDR discipline, the test queue manufactures false signals at a predictable rate. This is the statistical seatbelt for the whole finding-to-math pipeline.
- Why under-leveraged: signal screening feels like research, not multiple testing. It is multiple testing, and the corpus's FDR material arrives disguised inside a semantic-importance paper nobody would open for this purpose.

### Find D8 - Bayesian optimization and active learning: budget allocation for sims and labels (TRANSFER)
- What: (a) Bayesian optimization: surrogate-model-guided search over expensive black-box functions; (b) active learning: choosing which examples to label next to maximally improve the model.
- Citation: Garnett, Bayesian Optimization (2023), in library; masters "Bayesian optimization" EQ=1377, SIT=497. Settles, Active Learning (2012), in library; masters "active learning" EQ=1954, SIT=130.
- GSE use: (a) the weekly cycle runs 10,000-world sims per game; BO is the principled way to allocate a finite compute budget across parameter settings and games instead of uniform allocation. (b) The sweep pipeline human/agent-labels thousands of items; active learning ranks which unlabeled items would most change the classifier, cutting labeling cost per unit of quality.
- Why under-leveraged: both are shelved as AutoML topics. Their GSE jobs are budget problems the operation already has.

### Find D9 - Anomaly detection depth (TRANSFER)
- What: the masters carry a real anomaly-detection vein beyond a single method: masters "anomaly detection" EQ=540, SIT=21 (book-attributed rows are sparse; the vein is paper-heavy, e.g., via Foundations of Machine Learning 2e kernel methods, p. 159, sec. 6.6).
- GSE use: feed integrity. The corpus already contains a documented integrity flag class (the same game reported as both 50/50 and 78/22 by one simulator account). Anomaly detection over ingested metrics - impossible values, duplicated games with divergent numbers, sudden source behavior changes - is the automated version of the manual spot-checks Motif currently runs.
- Why under-leveraged: treated as a security topic. Here it is a data-quality instrument for the corpus itself.

## 4. Finds: psychology and forecasting science

### Find P1 - Armstrong's Principles of Forecasting is the forecasting-science shelf (IMPLEMENTATION)
- What: the 2001 handbook of evidence-based forecasting practice, including the judgment chapters a Tetlock program would start from: "Improving Judgment in Forecasting" (p. 59), "Improving Reliability of Judgmental Forecasts" (p. 81), "Decomposition for Judgmental Forecasting and Estimation" (p. 107), "Judgmental Bootstrapping" (ch. 6, p. 169; chapter at p. 171), "Rule-Based Forecasting" (p. 259). Full text carries 448 "bias" mentions and 98 "overconfidence" mentions.
- Citation: Armstrong (Ed.), Principles of Forecasting (Kluwer, 2001), full text at text/books-must-have/ArmstrongEd-2001-PrinciplesOfForecasting.pdf.txt (chapter pagination from its table of contents). Masters: SIT "overconfidence" rows include book-attributed rows to Principles Of Forecasting at p. 86; totals "overconfidence" EQ=45, SIT=22; "base rate" EQ=45, SIT=32.
- GSE use: decision hygiene for the reasoning process itself. Decomposition (break a game forecast into separately estimated components) is already the engine's layer doctrine; Armstrong supplies the evidence base and the failure catalog for each judgment step, plus judgmental bootstrapping - infer the expert's own rule from their past calls and apply it consistently - which is a concrete technique for making the reasoning layer's implicit weights explicit and auditable. Overconfidence measurement (calibration of stated confidence against hit rate) is the same machinery as the engine's calibration shelf, pointed at human-style judgments in packets.
- Why under-leveraged: it is shelved as a business forecasting handbook from 2001. It is the only book in the library that treats forecasting as a discipline with error evidence, and the sports passes never opened it because the cover says nothing about sports.

### Find P2 - Crowds, cascades, and prediction markets: the public as a signal with known failure modes (TRANSFER)
- What: (a) information cascades: agents who observe others' actions rationally ignore their own information, so public consensus can lock onto noise - the formal model of herding; (b) prediction-market aggregation: prices as weighted combinations of individual beliefs, with the aggregation equation in the masters; (c) sequential voting and its relation to cascades.
- Citation: Easley/Kleinberg, Networks, Crowds, and Markets (Cambridge, 2010): EQ row p. 719, sec. 22.4 "Prediction Markets and Stock Markets" (rho D = a1 f1 + ... + aN fN aggregation form); SIT row p. 780, sec. 23.10 "Sequential Voting and the Relation to Information Cascades"; full text carries 57 "information cascade" mentions. Masters counts: "wisdom of crowds" EQ=806, SIT=58; "prediction market" EQ=11253, SIT=156 (POLLUTED: dominated by sports-paper repetition; the book anchor above is the citable core); "information cascade" EQ=7, SIT=2 (masters thin, text rich - same indexing gap as Find C3).
- GSE use: doctrine says the market is one small input, never the headline Why. This book is the theory of when that input deserves even less weight: when a line move is a cascade (early money copied by later money) rather than independent information, its information content collapses. Cascade-awareness gives the reasoning layer a principled discount for one-sided public moves, and the aggregation equation frames what a price can and cannot contain.
- Why under-leveraged: shelved as a networks textbook. It is the library's only formal treatment of the exact object - crowd belief aggregation - that the engine is doctrinally required to keep in its place.

### Find P3 - Biases as market signals: what is actually in the corpus (TRANSFER, partial)
- What exists: "hot hand" EQ=238, SIT=5 (paper-layer; the fallacy-versus-reality literature, relevant to momentum claims the engine must price carefully - and note the deep dig's Miller and Sanjurjo result that the hot hand is real after bias correction); "anchoring" EQ=7, SIT=13; "base rate" EQ=45, SIT=32; "Kahneman" EQ=92, SIT=80 (citations inside papers, no primary text).
- GSE use: the usable core is base rates plus the hot-hand correction. Base-rate discipline is reference-class thinking: before weighing this game's narrative, state the reference class frequency (division home dogs, post-bye teams, 3-in-4 spots). The corpus supports the practice through Armstrong (P1) and the base-rate rows; it does NOT support a full heuristics-and-biases program (see negatives).
- Why under-leveraged: the bias vocabulary lives scattered across papers and one 2001 handbook; nobody assembled it into the market-signal checklist it could be.

### Find P4 - Historical psychology shelf: conditioning and habit, honestly bounded (LEARN-ONLY)
- What: Pavlov (1927), Skinner (1953), Hull (1943), Tolman (1932), James (1890) - the behaviorist canon plus James on habit and attention.
- Citation: full texts in text/books-must-have/ (file list in section 1).
- GSE use: bounded and honest - the only defensible transfer is at the content operation's edge: conditioning and habit formation are the historical root of any serious thinking about posting cadence and audience habit. There is no quantified, modern, method-grade material here for the engine, and this dig does not manufacture one. James on habit is a primary source a content strategist can read with profit; it is not a citation for an effect size.
- Why under-leveraged: it is not under-leveraged; it is correctly ignored by sports passes, and flagged here so nobody later claims a psychology shelf exists.

## 5. Honest negatives per shelf (searched, came back empty or too thin)

### Programming / CS negatives
- Named sketches absent from masters: "Count-Min" EQ=0, SIT=0; "count sketch" EQ=0, SIT=0; "HyperLogLog" EQ=0, SIT=0; "min-hash" EQ=0, SIT=0; "locality-sensitive hashing" EQ=0, SIT=1. The streaming chapter exists in text (Find C1) but the specific sketch names were not extracted into the masters.
- "streaming algorithm" as a literal string: EQ=1, SIT=0 - the topic is present under "streaming model" vocabulary in text, near-absent as a masters phrase.
- No algorithms textbook of the CLRS type; no software testing or verification book (the verification material that exists is the observability/process-mining route, Find C4, plus formal-methods-adjacent titles: Hopcroft/Ullman automata, Arora/Barak complexity).
- "scheduling" EQ=504, SIT=285 exists but is diffuse (RL and systems papers), with no single citable scheduling text on the shelf.
- "dense retrieval" EQ=0, SIT=0 as a string (substance present via Find C2 - a vocabulary gap, recorded as such, not as absence of method).

### Data science negatives
- Difference-in-differences nearly absent: EQ=1, SIT=8. The causal shelf has IV and synthetic control but no real diff-in-diff treatment. Any diff-in-diff use must be sourced elsewhere or not at all.
- Classical sequential testing nearly absent: "alpha spending" EQ=0, SIT=0; "sequential probability ratio" EQ=1, SIT=2; "always valid" EQ=0, SIT=2. The gap is real but filled by the modern e-process route (Find D1) - recorded as a substitution, not a pure absence.
- Count pollution warning: "e-value" EQ=2308 is POLLUTED - sample-checked rows are eigenvalue substrings (random matrices; Shumway/Stoffer "largest e-value"). Do not cite 2308 for e-values. The genuine e-value material is under "e-process" (EQ=1742) and the BK-25 candidate.
- "prediction market" EQ=11253 is POLLUTED by sports-paper repetition; citable core is Easley/Kleinberg (Find P2).
- Survival analysis has no sports return-to-play text: masters survival rows are paper/biostatistics sourced; the medical shelf (books-b-medical) gives clinical return-to-play guidance for concussion/TBI, not fitted survival models. Find D4 is a transfer, not a found sports method.
- "competing risk" EQ=3, SIT=1 and "cure model" EQ=1, SIT=1: too thin to use.
- "regime change" as a string: EQ=1, SIT=22 (thin); the usable material is under "regime switching" and Shumway/Stoffer sec. 6.9-6.10 (Find D5).

### Psychology negatives
- No Kahneman, no Tversky, no Tetlock book in the library (verified by full text inventory, section 1). "Tetlock" EQ=2, SIT=0 - name only, in papers.
- "superforecasting" EQ=15, SIT=11: paper mentions only; no method-grade treatment, no GJP material.
- "narrative fallacy" EQ=0, SIT=0. "home bias" EQ=0, SIT=0. "recency bias" EQ=1, SIT=0. "gambler's fallacy" EQ=1, SIT=0. "delphi method" EQ=0, SIT=0.
- "availability heuristic" EQ=0, SIT=2; "pre-mortem" EQ=2, SIT=1; "judgmental forecasting" EQ=2, SIT=0 in masters (the Armstrong text itself is rich - another indexing gap, cf. Find C3); "expert judgment" EQ=2, SIT=4.
- "calibration curve" EQ=19, SIT=15 and "Brier score" EQ=196, SIT=82 exist but live mostly in the sports/ML paper layer already mined by earlier waves; no new psychology-side calibration text was found.
- Persuasion/attention: no persuasion textbook, no attention-economics text. Wiener (1950) and James (1890) are the nearest primary sources and carry no usable effect sizes.

## 6. Count proof table (grep -ciF, rows containing term)

| Term | EQ | SIT | Note |
|---|---|---|---|
| multi-armed bandit | 257 | 31 | |
| Thompson sampling | 69 | 50 | |
| upper confidence bound | 65 | 22 | |
| online convex optimization | 2276 | 369 | Hazan/Shalev-Shwartz vein |
| Bloom filter | 443 | 2 | |
| reservoir sampling | 14 | 1 | |
| approximate counting | 48 | 0 | |
| Count-Min | 0 | 0 | negative |
| HyperLogLog | 0 | 0 | negative |
| count sketch | 0 | 0 | negative |
| min-hash | 0 | 0 | negative |
| dense retrieval | 0 | 0 | vocabulary gap, see C2 |
| BM25 | 98 | 88 | |
| learning to rank | 464 | 9 | |
| named entity | 7 | 4 | text has 76 (Jurafsky/Martin) |
| entity extraction | 0 | 1 | |
| instrumental variable | 127 | 65 | |
| difference-in-differences | 1 | 8 | negative |
| synthetic control | 275 | 15 | |
| sequential test | 1929 | 12 | broad string, includes non-SPRT uses |
| sequential probability ratio | 1 | 2 | negative |
| alpha spending | 0 | 0 | negative |
| always valid | 0 | 2 | negative as string |
| anytime-valid | 9411 | 21 | genuine, row-inflated, title-verified |
| e-process | 1742 | 67 | genuine vein |
| e-value | 2308 | 54 | POLLUTED (eigenvalue substrings) |
| concept drift | 1441 | 46 | |
| change point | 125 | 20 | |
| regime switching | 39 | 6 | |
| regime change | 1 | 22 | thin |
| anomaly detection | 540 | 21 | |
| survival analysis | 144 | 44 | |
| hazard function | 98 | 15 | |
| hazard ratio | 9 | 1 | |
| competing risk | 3 | 1 | negative |
| partial pooling | 2 | 14 | name gap, see D6 |
| pooling term set (D6) | 663 | n/a | combined EQ only |
| false discovery rate | 70 | 3 | |
| scheduling | 504 | 285 | diffuse |
| observability | 237 | 462 | |
| process mining | 526 | 369 | |
| active learning | 1954 | 130 | |
| Bayesian optimization | 1377 | 497 | |
| reference class | 0 | 1 | negative as string |
| base rate | 45 | 32 | |
| overconfidence | 45 | 22 | book rows: Principles of Forecasting |
| pre-mortem | 2 | 1 | near-absent |
| availability heuristic | 0 | 2 | negative |
| narrative fallacy | 0 | 0 | negative |
| anchoring | 7 | 13 | thin |
| information cascade | 7 | 2 | masters thin, text rich (57) |
| wisdom of crowds | 806 | 58 | |
| prediction market | 11253 | 156 | POLLUTED, see P2 |
| superforecasting | 15 | 11 | papers only |
| Tetlock | 2 | 0 | negative |
| Kahneman | 92 | 80 | citations in papers, no book |
| recency bias | 1 | 0 | negative |
| home bias | 0 | 0 | negative |
| hot hand | 238 | 5 | |
| gambler's fallacy | 1 | 0 | negative |
| delphi method | 0 | 0 | negative |
| calibration curve | 19 | 15 | |
| Brier score | 196 | 82 | |

## 7. Proposed queue order for the builders (for AGY to sequence)

1. D1 anytime-valid monitoring for signal promotion/kill decisions and feed drift (highest leverage: it changes how every other change gets judged).
2. C2 hybrid RRF retrieval over the corpus (makes every future dig cheaper; closes the flagged KG retrieval gap in substance).
3. D3 synthetic-control change evaluation for wiring-order items, with the MLB shift IV paper as template.
4. D6 partial pooling for player/team splits (name the implementation "hierarchical pooling" so future searches find it).
5. D2 bandit allocation for content slots and sim budget.
6. D4 hazard-based return curves for the health layer.
7. C4 process mining over fleet logs to find stall points; C3 NER at sweep capture to cut the no-ID loss class.
8. P1/P2 as reasoning-layer reading: Armstrong decomposition and bootstrapping for packet judgments; cascade discount for one-sided market moves.
