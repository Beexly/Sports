# Deep Dig Wave 4: CS-Deep, Python, Data Manipulation, Data Engineering, Statistics, Statistical Engineering, Probability

Date: 2026-11-28. Scope: Garrett's library, non-sports shelves, mined deeper than wave 3 for transferable method-grade material. Wave 3 (DEEP-DIG-OUTSIDE-THE-BOX-2026-11-28.md) is the baseline: its shelf inventory, finds (streaming/sketches, hybrid retrieval, anytime-valid inference, bandits, causal stack, partial pooling), and negatives are NOT repeated here except where wave 4 corrects or deepens them.
Sources: EQUATIONS-MASTER.jsonl (940,102 rows) and SITUATIONAL-MASTER.jsonl (102,082 rows) at /home/hatch/workspace/extraction-mandate-2026-11-10/extraction-output/, plus full book texts at /home/hatch/workspace/full-library-2026-11-12/text/.
Library structure, stated once: the extracted text corpus is 218 texts in 5 category folders: books-a-sports (35), books-b-medical (33), books-c-systems (35), books-d-models (53), books-must-have (62). This wave mined books-c-systems, books-d-models, and books-must-have in full for the seven shelves; books-a-sports was touched only for its two R/Python analytics texts; books-b-medical is out of scope. The mandate lanes (lane-a-equations, lane-b-books, lane-c-mind, lane-d-sports-research) hold reports only, no additional book texts.
Count method: every count is `grep -ciF "<term>"` on the named master (case-insensitive fixed string, rows containing the term). Book-attributed counts come from grouping those rows by the masters' book field. Counts marked POLLUTED or INFLATED were sample-checked and the note says why.

## Shelf 1: Computer science, deeper than wave 3

### Inventory verdict: REAL AND DEEP, with two named holes (no CLRS-type algorithms text, no testing book; both already flagged in wave 3 and re-verified here)
books-c-systems (35 texts): operating systems (Arpaci-Dusseau; Cox/Kaashoek/Morris xv6; Hailperin; McKenney on parallel programming; Downey semaphores), distributed systems and databases (Barroso/Holzle/Ranganathan; Burns; Aspnes theory notes; Bailis coordination-avoidance thesis; Bailis/Hellerstein/Stonebraker Readings in Database Systems 5e; Hellerstein/Stonebraker/Hamilton Architecture of a Database System; Rogov PostgreSQL 14 Internals), streaming and events (Kleppmann; Kreps; Kafka Definitive Guide; Stopford; Betts et al. CQRS), networks (Peterson/Davie; Dordal; Hall), graphs (Robinson/Webber/Eifrem Graph Databases 2e; Hamilton Graph Representation Learning), decision-making (Kochenderfer/Wheeler/Wray), observability (Majors/Fong-Jones/Miranda), process mining (van der Aalst/Carmona), Downey Think Complexity 2e, Shoham/Leyton-Brown Multiagent Systems, LaValle Planning Algorithms, Saltzer/Kaashoek, Lampson hints, Xiao/Zhu LLM foundations.
books-must-have adds the theory shelf: Arora/Barak Computational Complexity; Hopcroft/Ullman Automata Theory; Williamson/Shmoys The Design of Approximation Algorithms; Spielman Spectral and Algebraic Graph Theory; Aspnes-adjacent distributed theory sits in c-systems.

### Find CS1 - Approximation algorithms: provable guarantees for the engine's combinatorial problems (TRANSFER)
- What: the theory of algorithms for NP-hard problems with worst-case performance guarantees: greedy with a logarithmic bound for set cover, LP relaxation and rounding, primal-dual methods. The point is not optimality; it is a certificate: this solution is provably within a stated factor of the best possible.
- Citation: Williamson/Shmoys, The Design of Approximation Algorithms (Cambridge, 2011), in library (text/books-must-have). Masters: 2,520 book-attributed EQ rows under "approximation" for this title alone, including p. 16, sec. 1.2, the set-cover formulation (universe of elements, subsets Sj with weights wj). Term totals: "approximation algorithm" EQ=4216, SIT=364 (INFLATED by paper repetition; the book vein above is the citable core).
- GSE use: DFS lineup construction, slate portfolio selection, and coverage-style diversification (pick the set of lineups/props that covers the outcome space) are combinatorial optimization problems the operation currently solves by heuristic and hope. The greedy set-cover guarantee and LP-rounding machinery convert "we generated lineups" into "this portfolio is within a proven factor of optimal coverage for the budget." Even where the exact problems differ, the discipline transfers: state the objective, name the guarantee, or admit there is none.
- Why under-leveraged: shelved as theory. It is the only shelf in the library that can put a bound on the lineup optimizer's output quality.

### Find CS2 - Coordination avoidance and invariant confluence: the consistency test for the engine's data layer (TRANSFER)
- What: Bailis's result: a distributed system can safely skip coordination (locks, consensus, synchronous checks) exactly when the operations are invariant-confluent with respect to the application's invariants. If concurrent operations cannot violate the invariant even when merged in any order, coordination is unnecessary; if they can, no amount of eventual-consistency optimism saves you.
- Citation: Bailis, Coordination Avoidance in Distributed Databases (PhD thesis, UC Berkeley, 2015), in library (text/books-c-systems). Masters: "coordination avoidance" SIT=329 (paper-layer rows, thesis extracted through the paper lane); "eventual consistency" EQ=1, SIT=15 (thin as a phrase; the substance is the thesis text); "coordination" EQ=313, SIT=459.
- GSE use: the engine's data layer mixes data with very different consistency needs and currently treats them uniformly. Settled results, paid-vault contents, and published picks need strong consistency (a merged-in-any-order error is a customer-facing error). Feed ingestion, sweep items, and tracking data are naturally invariant-confluent (append-only, dedup by key) and can skip coordination entirely. Invariant confluence is the formal test that sorts each data class into the right bucket instead of arguing from habit. Same test applies to fleet state on the MCP bus: which shared state actually needs locking when five agents write at once.
- Why under-leveraged: a database thesis. Its theorem is the answer to a question the fleet asks weekly in operational language: what do we actually need to lock?

### Find CS3 - Agent-based modeling method: how to validate the sims themselves (TRANSFER)
- What: Downey's treatment of agent-based models (ABMs): models where heterogeneous agents with local rules generate macro behavior, plus the validation culture around them (parameter sweeps, sensitivity analysis, model docking against data).
- Citation: Downey, Think Complexity 2e (O'Reilly, 2018), in library (text/books-c-systems); the full text carries 24 "agent-based" mentions. Masters: "agent-based model" EQ=507, SIT=19; "cellular automata" EQ=33, SIT=2.
- GSE use: the 10,000-world game sims are agent/state simulations in everything but name. The ABM literature's standing warnings apply directly: macro outputs can be artifacts of arbitrary micro-rule choices, and the defense is systematic sensitivity analysis over the rules, not just the parameters. The operation already runs a 6-axis perturbation pass (AGY wave-2, 2026-11-28); Downey is the citable methodology shelf behind that practice and the source for extending it from parameters to structural rules (what if the drive-state transition rules themselves change).
- Why under-leveraged: shelved as a complexity-science intro. It is the library's only methodology text for the sim program's own validity.

### Find CS4 - Database architecture and internals: the corpus needs an index, and these are its manuals (TRANSFER)
- What: how a database system is actually built: query processing, indexing (B-tree family), storage, and transaction machinery, at textbook depth (Hellerstein/Stonebraker/Hamilton) and at implementation depth for the specific system the stack can run today (Rogov, PostgreSQL 14 Internals).
- Citation: Hellerstein/Stonebraker/Hamilton, Architecture of a Database System (2007), and Rogov, PostgreSQL 14 Internals (2023), both in library (text/books-c-systems). Masters are thin here and that thinness is itself recorded: "query optimization" EQ=0, SIT=3; "indexing" EQ=56, SIT=29; "B-tree" EQ=127, SIT=17. The texts are present; the masters barely extracted them.
- GSE use: every book dig, including this one, retrieves from 1M-row masters by full-file grep. Wave 3's hybrid-retrieval find (C2) fixes the ranking layer; this find is the storage layer underneath it: load the masters into PostgreSQL with real indexes and the retrieval layer gets a substrate that answers in milliseconds instead of re-scanning gigabytes per question. Rogov is the operations manual for exactly that move.
- Why under-leveraged: database internals read as backend plumbing. For an operation whose core asset is a 1M-row corpus queried by grep, they are the highest-leverage infrastructure texts on the shelf.

### Find CS5 - Graph representation learning: embeddings for the matchup and knowledge graphs (TRANSFER)
- What: learning low-dimensional vector representations of nodes and graphs (the GNN and embedding canon), so graph structure becomes features a model can consume.
- Citation: Hamilton, Graph Representation Learning (Morgan and Claypool, 2020), in library in BOTH c-systems and d-models (a duplicate the inventory should note). Companion: Robinson/Webber/Eifrem, Graph Databases 2e (2015), c-systems. Wave 3's related counts stand: "graph Laplacian" EQ=21, SIT=12 (Bubeck row, L = D - A, p. 117, via the IG alignment dig).
- GSE use: two graphs matter to the operation: the matchup graph (teams, players, coaches, schemes as nodes; meetings and tendencies as edges) and the corpus knowledge graph (findings, books, equations, signals). Node embeddings give both graphs a feature form: matchup similarity, coach-tree proximity, and finding-to-finding relatedness become computable quantities instead of hand-maintained lists. Pairs with wave 3 Find C2 (retrieval) as the structure layer under the ranking layer.
- Why under-leveraged: shelved twice and read zero times; the KG work to date is grep and folder structure.

### CS negatives (wave 4 additions to wave 3's list)
- "query optimization" EQ=0, SIT=3: the masters have effectively no database-internals extraction despite two internals texts on the shelf (extraction gap, not a shelf gap).
- No algorithms text of the CLRS type (wave 3, re-verified against the full file inventory): approximation and complexity are covered, the general algorithms canon is not.
- No software testing or verification book (wave 3, re-verified). The fleet writes tests constantly; the library cannot cite a testing method.
- "mechanism design" EQ=21, SIT=17: Shoham/Leyton-Brown Multiagent Systems is present in text, but the masters vein is thin; game-theoretic fleet coordination is a text-only resource today.

## Shelf 2: Python programming

### Inventory verdict: PROVEN ABSENT. This is a finding, not a failure of the search.
- Zero files with "python" in the name exist anywhere in the 218-text extracted corpus (verified by filename search over all five category folders).
- No Python language or Python tooling book exists in the library manifest, the extraction index, or the books-38 list (all three searched for python, McKinney, VanderPlas, Ramalho: zero hits).
- Masters term counts confirm mentions-only presence: "Python for Data Analysis" EQ=0, SIT=0; "Fluent Python" EQ=0, SIT=0; "NumPy" EQ=37, SIT=13; "Jupyter" EQ=3, SIT=5; "scikit-learn" EQ=5, SIT=5. Python appears in the masters as a word inside other people's papers, never as a subject with a text.
- Nearest programming texts, honestly labeled: Zhang et al., Dive Into Deep Learning (2023, d-models) is a Python-based textbook but its subject is deep learning, not the language or its data stack. Jurafsky/Martin (d-models) uses Python examples inside an NLP text. On the sports shelf, Eager and Erickson's Football Analytics with Python and R and Congelio's Introduction to NFL Analytics with R (both books-a-sports) are applied analytics texts that use Python; neither is a Python reference.
- Why this matters, stated plainly: the engine, the sweep pipeline, and this dig itself run on Python (the fleet's own test reports are pytest). The library backs the operation's mathematics with 100+ texts and its programming language with zero. Every idiom, performance pattern, and data-handling convention in the codebase is unbacked by any citable source in the corpus. See the needed-books section.

## Shelf 3: Data manipulation

### Inventory verdict: PROVEN ABSENT as a named discipline; the practice exists everywhere and is citable nowhere.
- Masters: "tidy data" EQ=0, SIT=0; "data wrangling" EQ=0, SIT=5; "data manipulation" EQ=0, SIT=1; "pandas" EQ=10, SIT=21; "dplyr" EQ=5, SIT=3. The pandas counts are mentions inside papers, not a text.
- No data-manipulation text exists in any category folder: no pandas book, no tidyverse book, no data-cleaning text. The manipulation layer of the operation (nflverse joins, feed normalization, delta construction, dedup) is the layer every other find depends on, and it is the only layer with no book behind it.
- The one adjacent resource: the sports shelf's R/Python analytics texts (Eager and Erickson; Congelio) demonstrate manipulation inside football examples. That is apprenticeship material, not a reference.
- This shelf and the Python shelf are the same hole seen from two sides, and the needed-books section closes them with the same two acquisitions.

## Shelf 4: Data engineering

### Inventory verdict: THIN AND UNNAMED. The streaming/event wing exists; the discipline's canon (Designing Data-Intensive Applications, a data-engineering text, a warehousing text) does not.
What exists (all c-systems): Kleppmann, Making Sense of Stream Processing (2016, a short report, 238,713-byte text); Kreps, I Heart Logs (2014); Narkhede/Shapira/Palino, Kafka: The Definitive Guide 1e (2017); Stopford, Designing Event-Driven Systems (2018); Betts et al., Exploring CQRS and Event Sourcing (2012); plus the database internals of Find CS4.
Masters: "data engineering" EQ=1, SIT=14; "data warehouse" EQ=1, SIT=3; "data pipeline" EQ=17, SIT=51; "schema evolution" EQ=1, SIT=3; "Apache Spark" EQ=0, SIT=2; "dbt" EQ=11, SIT=2; "airflow" EQ=17, SIT=7. ("ETL" EQ=944 is not cited: the fixed string matches inside unrelated words and names too often to trust.)

### Find DE1 - Event sourcing and CQRS: the sweep corpus already is an event log; this is its doctrine (IMPLEMENTATION)
- What: event sourcing stores the sequence of events (not current state) as the source of truth; current state is a projection that can be rebuilt by replay. CQRS separates the write model (commands/events) from read models (queries/projections).
- Citation: Betts et al., Exploring CQRS and Event Sourcing (Microsoft, 2012), in library (text/books-c-systems). Masters: "event sourcing" EQ=154, SIT=195.
- GSE use: the sweep corpus is already built this way without the name: append-only delta files are the event log, the MANIFEST total is a projection, and the corpus has already lived the failure modes the doctrine names (a double-landed record, dedup misses caught at landing). Adopting the doctrine explicitly buys three concrete things: (1) projections can be rebuilt and audited by replay instead of trusted; (2) the dedup set becomes a projection with a defined construction, which is the mechanical fix for the recurring prose-based dedup miss; (3) new read models (per-signal corpora, per-author corpora) cost a replay, not a re-mine. The fleet's MCP bus state is the second application: agent task history as an event log with rebuildable state would have made the 2026-11-28 stall diagnosis (who stopped, when, after what event) a query instead of an investigation.
- Why under-leveraged: shelved as enterprise architecture from 2012. It is the design pattern the operation's most valuable dataset already follows by accident.

### Find DE2 - Log-centric design: one append-only log as the integration backbone (TRANSFER)
- What: Kreps's argument that a unified, ordered, append-only log is the natural backbone for data integration: every producer appends, every consumer reads at its own offset, state is derived, and replay replaces reconciliation.
- Citation: Kreps, I Heart Logs (O'Reilly, 2014), in library (text/books-c-systems); companion implementation text: Narkhede/Shapira/Palino, Kafka: The Definitive Guide 1e (2017), same folder; Stopford, Designing Event-Driven Systems (2018), same folder.
- GSE use: the fleet already invented this badly: agent-bus folders, MCP bus, queued AGY messages, sweep deltas. A single log discipline for fleet events (task claimed, artifact landed, gate passed, worker stalled) with consumers reading at their own pace is the difference between the current folder archaeology and a system whose history is inspectable. This is DE1's doctrine at fleet scale.
- Why under-leveraged: read as Kafka marketing. It is a short, free, architectural argument that names the operation's actual integration problem.

### Find DE3 - Stream processing semantics: the one stream text owned does NOT cover the concepts the pipelines need (TRANSFER, partial, with the gap stated)
- What the pipelines need: event time versus processing time, watermarks (the mechanism that declares "data up to time T is complete"), windowing, and delivery semantics (at-least-once versus exactly-once) for live play-by-play and odds feeds.
- What the library actually has: Kleppmann's 2016 report is present and genuinely useful on stream processing's shape, but the full text contains 0 mentions of "watermark" and 1 of "window" (both grep-verified on the text file), and the masters extracted only about 8 book rows under "stream processing" for it. Masters: "exactly-once" EQ=0, SIT=1.
- Verdict: the concepts are a PROVEN GAP in the owned corpus. The wiring work on live feeds (practice reports, injury digests, odds) will make late-data and completeness decisions with no citable source behind them until the needed-books section closes this (the canonical closure is Kleppmann's own later book, Designing Data-Intensive Applications, which is absent).

### Data engineering negatives
- "data engineering" as a discipline phrase: EQ=1. There is no data-engineering textbook in the library.
- No warehousing text: "data warehouse" EQ=1, SIT=3.
- No batch-framework text: "Apache Spark" EQ=0, SIT=2; orchestration mentions only (airflow 17/7, dbt 11/2, all paper-layer).
- "data quality" EQ=42, SIT=55 exists as a paper vein (wave 3 Find D9 territory) but no data-quality or data-contracts text exists.

## Shelf 5: Statistics

### Inventory verdict: STRONG AT THE ENDS, MISSING THE MIDDLE. Foundations (Fisher, Galton, Pearson) and modern Bayesian/ML statistics (BDA, ESL, Bishop, Murphy) are present; the general frequentist inference canon (a Casella-and-Berger-class text) and robust statistics are absent.
Present: Fisher, Statistical Methods for Research Workers (1928, must-have, full 649,880-byte text, OCR-rough in places); Galton, Natural Inheritance (1889, must-have, but see Find PR6: the extracted copy is a stub); Pearson, The Grammar of Science (1892, must-have); Gelman et al., Bayesian Data Analysis 3e (d-models and must-have); Hastie/Tibshirani/Friedman, Elements of Statistical Learning (d-models); Bishop, Pattern Recognition and Machine Learning (d-models); Murphy, Probabilistic Machine Learning: Advanced Topics (d-models); Fisher's design legacy is discussed under statistical engineering below.

### Find ST1 - Randomization doctrine: the primary source is on the shelf, and the vocabulary split hides it (TRANSFER)
- What: Fisher's randomization principle: random assignment is what licenses causal interpretation of a comparison; without it, differences are associations wearing causal language.
- Citation: Fisher, Statistical Methods for Research Workers (1928), in library (text/books-must-have). Masters vocabulary split, verified: "randomization" EQ=1759, SIT=87 and "experimental design" EQ=362, SIT=27 carry the vein, while the statistical-engineering phrase "design of experiments" is EQ=0, SIT=0 (see Shelf 6). A search under the wrong phrase concludes the library has nothing; under the right phrases it has the founding text plus a paper vein.
- GSE use: the engine cannot randomize games, but its evaluation practice can randomize what it controls: which signals get shadow-tested on which slates, which content formats get which slots (with wave 3's bandits allocating), and how wiring changes roll out. Fisher is the citable root for why the rollout design, not the outcome table, is what makes a change evaluation mean anything. He pairs with wave 3 Find D3 (causal stack) as doctrine to its machinery.
- Why under-leveraged: a 1928 text with rough OCR is easy to walk past. It is the only statistics book in the library that argues from first principles about what a comparison is allowed to claim.

### Find ST2 - The bootstrap vein is paper-deep and book-absent (TRANSFER, with gap)
- What: bootstrap resampling for uncertainty quantification: confidence intervals and error bars computed by resampling the data itself, no distributional assumption required.
- Citation: masters "bootstrap" EQ=1091, SIT=269 (paper-layer vein; sample character is methods papers, not a text). No bootstrap book exists in the library inventory (no Efron title in any folder or manifest).
- GSE use: calibration numbers ship without uncertainty today (a Brier score on a slate is a point estimate). Bootstrap intervals over games are the standard, cheap way to attach error bars to Brier/calibration/record claims before they are published or used to promote a signal. The method is usable from the paper vein now; the canonical text is a needed-books entry because the fleet will keep reaching for it.
- Why under-leveraged: the vein is real but leaderless; every agent reinvents interval choices per task.

### Statistics negatives
- No general statistical-inference textbook: manifest and inventory searched for Casella, Berger, Wasserman, Rice: zero. Masters "statistical inference" EQ=114, SIT=23 is thin and paper-sourced. The library jumps from 1928 Fisher to Bayesian/ML texts; the frequentist middle (estimation theory, hypothesis testing as a unified treatment) has no book.
- Robust statistics absent by name: "robust statistics" EQ=0, SIT=5. No Hampel, no Huber text. For an operation whose inputs include books' lines and scraped feeds (outlier-prone by construction), the robust-estimation canon is missing.
- "maximum likelihood" EQ=1648, SIT=165 is present as a working method across texts (BDA, ESL, Bishop) and is NOT a gap; recorded so nobody lists it as one.

## Shelf 6: Statistical engineering

### Inventory verdict: PROVEN ABSENT AS A DISCIPLINE. This is the emptiest shelf in the wave, and the emptiness is total at the level of named concepts.
- Masters, all grep-verified: "statistical engineering" EQ=0, SIT=0; "design of experiments" EQ=0, SIT=0; "factorial design" EQ=0, SIT=0; "control chart" EQ=1, SIT=0; "response surface" EQ=3, SIT=1; "statistical process control" EQ=6, SIT=5; "quality control" EQ=40, SIT=12 (generic phrase, paper-layer). "Shewhart" returns 0 SIT rows; "Deming" effectively 0. No Montgomery, no Box/Hunter/Hunter, no statistical quality control text in any folder or manifest.
- What exists instead, honestly inventoried: (a) Fisher 1928 (Shelf 5) carries experimental design's founding ideas inside a general statistics text, under the vocabulary of randomization and experimental design, not the engineering discipline's terms. (b) The process-monitoring fragments live inside other fields: "CUSUM" EQ=72, SIT=10 and "EWMA" EQ=91, SIT=34 arrive via changepoint and drift papers (the same vein as wave 3 Find D5), not via any process-control text. (c) Astrom/Murray Feedback Systems (must-have) is control THEORY (engineering control of physical systems), a different discipline from statistical process control despite the shared word "control"; wave 2 already mined it for the IG alignment.

### Find SE1 - The missing discipline is the one that industrialized the operation's core monitoring question (the negative IS the find)
- What statistical engineering knows that nothing in the library states: how to run a process under statistical control: define the process, separate common-cause from special-cause variation (Shewhart), design experiments that identify which inputs move the output with minimum runs (factorial design, response surfaces), and hold the gains (control charts, CUSUM/EWMA with designed average-run-length properties).
- Why it is the operation's question, concretely: (1) Signal monitoring: is this signal's recent performance common-cause noise or a special cause (the signal died, the feed changed)? Wave 3's anytime-valid inference answers it with modern machinery; SPC is the classical, battle-tested form of the same question, with 90 years of practice on false-alarm budgeting that the e-process literature reinvented. (2) Wiring evaluation: every wiring change is a process change run on a handful of slates; factorial thinking (change one factor family at a time, in designed combinations, with replication where possible) is the difference between learning from a Sunday and telling stories about it. (3) Sim operations: 10,000-world runs are a production process whose output quality (calibration) should be charted like one.
- Evidence the gap is real and not a naming trick: the discipline's five load-bearing phrases return 0, 0, 0, 1, and 3 EQ rows respectively (above), its two founding names return nothing, and its canonical authors are absent from every manifest. The fragments that exist (CUSUM/EWMA via drift papers) prove the operation already needs the tools; it just has no text that teaches them as a system.
- Needed-books closure in the final section: Montgomery (experiments), Box/Hunter/Hunter (experimenters), Montgomery (quality control). This is the highest-value acquisition cluster in the wave because the gap is total and the use is weekly.

## Shelf 7: Probability

### Inventory verdict: THE DEEPEST SHELF IN THE LIBRARY, with three specific holes (copulas, extreme value, and an extraction failure on Galton).
Present (must-have unless noted): Kolmogorov, Foundations of the Theory of Probability (1933); Laplace, Philosophical Essay on Probabilities (1814); Keynes, A Treatise on Probability (1921); Halmos, Measure Theory (1950); Devroye, Non-Uniform Random Variate Generation (1986); Levin/Peres/Wilmer, Markov Chains and Mixing Times 2e (2017); Morters/Peres, Brownian Motion (2010); Grimmett, Probability on Graphs 2e (2018); Hajek, Random Processes for Engineers (2015); Anderson/Guionnet/Zeitouni, Introduction to Random Matrices (2010); Tropp, Matrix Concentration Inequalities (2015); Vershynin, High-Dimensional Probability (d-models, 2026); Taleb, Statistical Consequences of Fat Tails (2020); Peyre/Cuturi, Computational Optimal Transport (2019); Wainwright/Jordan, Graphical Models, Exponential Families, and Variational Inference (2008); Von Neumann/Morgenstern, Theory of Games and Economic Behavior (1944); Boole, Laws of Thought (1854).

### Find PR1 - Devroye: the correctness canon for the Monte Carlo sims themselves (IMPLEMENTATION)
- What: non-uniform random variate generation: how to sample exactly and efficiently from arbitrary distributions. The alias method gives O(1) sampling from any discrete distribution after O(n) setup; rejection sampling, composition, and ratio-of-uniforms cover continuous and awkward cases, all with correctness proofs rather than folklore.
- Citation: Devroye, Non-Uniform Random Variate Generation (Springer, 1986), in library (text/books-must-have). Masters: 958 book-attributed EQ rows under "random variate" for this title (term totals EQ=1532, SIT=273); the alias method appears 16 times in the full text; a representative masters row sits at p. 16, ch. 1. Companion vein: "variance reduction" EQ=200, SIT=21; "antithetic" EQ=10, SIT=2; "common random numbers" EQ=10, SIT=2; "quasi-Monte Carlo" EQ=374, SIT=1; "importance sampling" EQ=123, SIT=15; "Monte Carlo" EQ=1618, SIT=266.
- GSE use: every cycle runs 10,000 worlds per game, sampling player and drive outcomes from fitted distributions. That sampling layer has never had a citable reference: which sampler, why it is exact for the target distribution, and what variance reduction is legitimate. Devroye closes all three: alias tables for discrete outcome distributions (play results, drive outcomes), rejection/composition for fitted continuous props distributions, and the variance-reduction chapter logic (antithetic and common random numbers across compared scenarios is exactly how A/B sim comparisons should share randomness so differences reflect the change, not the seed). One honest sub-gap: "Latin hypercube" EQ=0, SIT=0; stratified sampling design for sim inputs is not in the corpus by that name.
- Why under-leveraged: a 1986 book with "variate" in the title reads as a curiosity. It is the operating manual for the machine the whole engine runs on.

### Find PR2 - Optimal transport and the Wasserstein metric: a geometry-aware distance for calibration and drift (IMPLEMENTATION)
- What: optimal transport computes the minimum cost of morphing one probability distribution into another; the Wasserstein distance W_p is that cost as a metric. Unlike per-bin scores, it respects the geometry of the outcome space: predicting 24 points when 27 happen is closer than predicting 10.
- Citation: Peyre/Cuturi, Computational Optimal Transport (2019), in library (text/books-must-have). Masters: 873 book-attributed EQ rows under "optimal transport" for this title, including p. 25, sec. 2.4 "Metric Properties of Optimal Transport," the row W_p(alpha, beta) = Ld_p(alpha, beta)^(1/p); 100 book rows under "Wasserstein." Term totals: "optimal transport" EQ=2933, SIT=214; "Wasserstein" EQ=1752, SIT=96. The same text supplies the coupling language used by the Markov-chain coupling method (8 book-attributed SIT rows under "coupling").
- GSE use: (1) Calibration with shape: compare the sim's predicted margin/total distributions against realized distributions with W_1 instead of only scoring point predictions; a model can win Brier and still have the wrong distribution shape, and OT sees the shape. (2) Drift: wave 3's drift detection (D5) gets a distribution-distance with units (points, yards) instead of a unitless divergence, which makes drift thresholds settable in football terms. (3) Fair line construction: the distance between the engine's distribution and the market-implied distribution, in points, is a cleaner "how far apart are we" number than a probability gap.
- Why under-leveraged: shelved as applied math for ML researchers. Its GSE job is measurement: it is the best ruler in the library for the engine's central object, a predicted distribution.

### Find PR3 - Martingales and mixing times: the foundations under the engine's two favorite machines (TRANSFER)
- What: (a) martingale theory: the formal definition E[X_{t+1} | X_{t1}...X_{tn}] = X_{tn} and the convergence/stopping machinery built on it; (b) mixing times: how many steps a Markov chain needs before its state is effectively independent of where it started, with coupling as the standard proof technique.
- Citation: Hajek, Random Processes for Engineers (Cambridge, 2015), in library (text/books-must-have): 171 book-attributed EQ rows under "martingale," including p. 125, sec. 4.3 "Processes with independent increments and martingales." Levin/Peres/Wilmer, Markov Chains and Mixing Times 2e (AMS, 2017), in library (same folder): 16 book-attributed SIT rows under "coupling," first at p. 64. Morters/Peres, Brownian Motion (2010): 50 book martingale rows. Grimmett, Probability on Graphs 2e (2018): 2,323 total EQ rows in the masters, the random-graphs vein. Term totals: "martingale" EQ=12020, SIT=400 (INFLATED by the anytime-valid paper repetition of wave 3 Find D1; the book rows above are the citable core); "mixing time" EQ=5578, SIT=454 (INFLATED the same way; book core is Levin/Peres/Wilmer).
- GSE use: (a) Wave 3's headline find, e-processes, IS martingale machinery (test martingales); Hajek is the shelf text that lets an engineer actually verify the e-process claims instead of trusting them, and the fair-game definition of a martingale is the formal version of the bookmaker question "is this price a fair game." (b) The engine's drive-chain and game-state Markov models (the absorbing-chain machinery earlier waves took from Grinstead and Snell, a text NOT in this library; see needed-books) need mixing-time thinking to know when early-game state stops mattering, and the hierarchical Bayesian models need it as MCMC convergence discipline: a chain that has not mixed has not produced a posterior, whatever the sampler printed.
- Why under-leveraged: probability foundations read as pure math. Two of the operation's load-bearing methods (e-process monitoring, Markov game models) are applications of exactly these two chapters.

### Find PR4 - Copulas: paper-rich, book-absent, and pointed at a named GSE edge (TRANSFER, with gap)
- What: copulas separate a joint distribution into its marginals and its dependence structure, which is the correct machinery for correlated outcomes: same-game props, correlated legs, joint tail events.
- Citation: masters "copula" EQ=690, SIT=72, but the book-attribution check is the finding: the top EQ sources are arXiv papers (2404.12499 with 289 rows, 1910.07325 with 164, 2002.01193 with 114) and NO copula textbook exists in the library inventory or manifests. The vein is real; the canon is absent.
- GSE use: Garrett's doctrine names SGP correlation mispricing as a structural edge (books hold 15-30% on SGPs because correlation is priced crudely). Pricing correlation correctly IS copula work: marginals from the player models, dependence from a copula, joint probabilities by construction instead of by independence assumption or by guess. The paper vein can start the work; the missing textbook (Nelsen, needed-books) is what makes it teachable and auditable.
- Why under-leveraged: dependence is the least visible part of a probability model, and the corpus mirrors that: hundreds of paper rows assuming a canon nobody owns.

### Find PR5 - Graphical models and variational inference: the engine's model-combination layer has a textbook (TRANSFER)
- What: probabilistic graphical models factor a joint distribution over structured variables; variational inference turns intractable posterior computation into optimization over a tractable family.
- Citation: Wainwright/Jordan, Graphical Models, Exponential Families, and Variational Inference (2008), in library (text/books-must-have): 1,174 book-attributed EQ rows under "variational inference" (term totals EQ=2303, SIT=205), with rows from p. 7, sec. 2.1 onward; BDA 3e adds 30 rows under the same term.
- GSE use: the reasoning engine combines many partial signals (usage, health, matchup, situation) into one posterior over game outcomes. That combination step is currently architecture by convention. Graphical models are the language for stating it exactly: which variables depend on which, where evidence enters, what is conditionally independent of what (the formal version of "the market is one small input, downstream of the game, not upstream of the reasoning"). Variational inference is the practical computation route when the graph gets too rich for exact methods.
- Why under-leveraged: a 2008 monograph with a forbidding title. It is the only text in the library that can state the engine's core architecture as mathematics.

### Find PR6 - Galton is owned but not in the corpus: an extraction gap, proven (the negative IS the find)
- What: regression to the mean is a weekly reasoning primitive for this operation (the letdown after a career game, the unsustainable split, the "due" narrative that is usually just Galton). Its primary source, Galton's Natural Inheritance (1889), is listed in books-must-have.
- The proof of the gap: the extracted text at text/books-must-have/Galton-1889-NaturalInheritance.pdf.txt is 3,316 bytes: a Google Books front-matter stub, not the book. The masters contain 0 EQ rows and 0 SIT rows attributed to Natural Inheritance. Masters "regression to the mean" EQ=4, SIT=3 (paper mentions only). A full 427,700-byte Galton text exists in the books-38 set (per books38-list.json) but was never ingested into the extracted corpus.
- Verdict: this is NOT an acquisition gap. The book is owned. The fix is extraction of the already-owned full text, after which the regression-to-the-mean doctrine gets its primary citation. Listed in needed-books as an ingestion action, not a purchase.

### Probability negatives
- Extreme value theory is thin: "extreme value" EQ=92, SIT=22, paper-sourced; Taleb's Fat Tails is the philosophical treatment, and no fitted-EVT text (no Coles) exists. Alt-line and margin-tail work has no citable EVT source.
- "concentration inequality" as a phrase is EQ=8, SIT=15, which understates the shelf: the substance is present as books (Vershynin; Tropp, whose title uses the singular "Inequalities" for matrix concentration) and is NOT a gap. Recorded to prevent a false needed-books entry.
- "stochastic process" as a bare phrase EQ=234, SIT=61 understates a shelf carried by Hajek, Morters/Peres, and Levin/Peres/Wilmer under their own vocabularies. Not a gap.
- Keynes (1921) and Laplace (1814) are philosophical/historical probability; valuable for the institute shelf, no method transfer claimed.

## Count proof table (grep -ciF, rows containing term; book rows grouped by the masters' book field)

| Term | EQ | SIT | Note |
|---|---|---|---|
| approximation algorithm | 4216 | 364 | INFLATED; book core: Williamson/Shmoys 2,520 EQ rows under "approximation" |
| coordination avoidance | (thesis via papers) | 329 | SIT paper-layer rows |
| eventual consistency | 1 | 15 | thin phrase, thesis text carries it |
| agent-based model | 507 | 19 | Downey text: 24 mentions |
| query optimization | 0 | 3 | negative (extraction gap) |
| indexing | 56 | 29 | |
| B-tree | 127 | 17 | |
| mechanism design | 21 | 17 | thin |
| Python for Data Analysis | 0 | 0 | negative, shelf absent |
| Fluent Python | 0 | 0 | negative, shelf absent |
| NumPy | 37 | 13 | mentions only |
| Jupyter | 3 | 5 | mentions only |
| scikit-learn | 5 | 5 | mentions only |
| pandas | 10 | 21 | mentions only, no text |
| tidy data | 0 | 0 | negative |
| data wrangling | 0 | 5 | negative |
| data manipulation | 0 | 1 | negative |
| data engineering | 1 | 14 | negative as discipline |
| data warehouse | 1 | 3 | negative |
| data pipeline | 17 | 51 | |
| event sourcing | 154 | 195 | Betts et al. text present |
| exactly-once | 0 | 1 | negative |
| schema evolution | 1 | 3 | negative |
| Apache Spark | 0 | 2 | negative |
| data quality | 42 | 55 | paper vein only |
| randomization | 1759 | 87 | Fisher vein |
| experimental design | 362 | 27 | statistics vocabulary |
| design of experiments | 0 | 0 | negative, engineering vocabulary |
| bootstrap | 1091 | 269 | paper vein, no book |
| statistical inference | 114 | 23 | thin, no textbook |
| robust statistics | 0 | 5 | negative |
| maximum likelihood | 1648 | 165 | present, not a gap |
| statistical engineering | 0 | 0 | negative, discipline absent |
| statistical process control | 6 | 5 | negative |
| control chart | 1 | 0 | negative |
| CUSUM | 72 | 10 | via drift papers |
| EWMA | 91 | 34 | via drift papers |
| response surface | 3 | 1 | negative |
| factorial design | 0 | 0 | negative |
| quality control | 40 | 12 | generic phrase |
| random variate | 1532 | 273 | book core: Devroye 958 EQ rows |
| variance reduction | 200 | 21 | |
| antithetic | 10 | 2 | |
| common random numbers | 10 | 2 | |
| quasi-Monte Carlo | 374 | 1 | |
| Latin hypercube | 0 | 0 | negative |
| optimal transport | 2933 | 214 | book core: Peyre/Cuturi 873 EQ rows |
| Wasserstein | 1752 | 96 | book core: Peyre/Cuturi 100 EQ rows |
| martingale | 12020 | 400 | INFLATED; book core: Hajek 171 EQ rows |
| mixing time | 5578 | 454 | INFLATED; book core: Levin/Peres/Wilmer |
| copula | 690 | 72 | paper-only, no textbook |
| extreme value | 92 | 22 | thin, no EVT text |
| graphical model | 2402 | 215 | |
| variational inference | 2303 | 205 | book core: Wainwright/Jordan 1,174 EQ rows |
| regression to the mean | 4 | 3 | Galton: 0 book rows, stub text |
| concentration inequality | 8 | 15 | phrase-thin, books present (not a gap) |
| Brownian motion | 5543 | 692 | Morters/Peres present |
| stochastic process | 234 | 61 | phrase-thin, shelf present |

## Needed books: proven gaps only, canonical closures

Every entry below is tied to a count or an inventory check in this file. Only real, widely-known canonical texts are named. One entry is an ingestion action, not a purchase, and is labeled as such.

### A. Statistical engineering (gap: total; "statistical engineering" 0/0, "design of experiments" 0/0, "factorial design" 0/0, "control chart" 1/0, no Montgomery or Box in any manifest)
1. Douglas C. Montgomery, Design and Analysis of Experiments (Wiley, 10th ed. 2019). The discipline's standard text: factorial and fractional factorial designs, response surfaces, the works. Closes the DOE hole for wiring-change evaluation.
2. George E. P. Box, J. Stuart Hunter, and William G. Hunter, Statistics for Experimenters: Design, Innovation, and Discovery (Wiley, 2nd ed. 2005). The experimenter-side companion: sequential experimentation and evolutionary operation, the closest classical relative of the operation's iterate-weekly cycle.
3. Douglas C. Montgomery, Introduction to Statistical Quality Control (Wiley, 8th ed. 2019). Shewhart charts, CUSUM and EWMA with designed run-length properties, process capability. Closes the process-control hole for signal and sim monitoring.

### B. Python programming (gap: total; zero Python texts in 218, "Python for Data Analysis" 0/0, "Fluent Python" 0/0)
4. Wes McKinney, Python for Data Analysis (O'Reilly, 3rd ed. 2022). The pandas/NumPy reference by pandas' creator. Closes the Python shelf and half the data-manipulation shelf with one book.
5. Jake VanderPlas, Python Data Science Handbook (O'Reilly, 2nd ed. 2023). NumPy, pandas, matplotlib, and scikit-learn as one working reference for the pipeline layer.
6. Luciano Ramalho, Fluent Python (O'Reilly, 2nd ed. 2022). The language-depth text: data model, concurrency, and idiom for the engineers and agents writing the engine itself.

### C. Data manipulation (gap: total as a discipline; "tidy data" 0/0, "data wrangling" 0/5, "pandas" mentions-only 10/21)
7. Hadley Wickham, Mine Cetinkaya-Rundel, and Garrett Grolemund, R for Data Science (O'Reilly, 2nd ed. 2023). The tidy-data doctrine in its canonical form. The operation's R-side analytics (the sports shelf already runs on R texts) and its normalization discipline both cite from here. (The pandas half of this gap closes with entry 4.)

### D. Data engineering (gap: the canon absent; "data engineering" 1/14, "data warehouse" 1/3, "exactly-once" 0/1, Kleppmann's DDIA not in any manifest)
8. Martin Kleppmann, Designing Data-Intensive Applications (O'Reilly, 2017). The field's canonical text, by the author of the one stream report the library does own: storage, replication, partitioning, consistency, stream processing with the watermark/windowing depth Find DE3 proved missing.
9. Joe Reis and Matt Housley, Fundamentals of Data Engineering (O'Reilly, 2022). The discipline named and systematized: lifecycle, architecture choices, and the operational practices the pipeline layer currently improvises.
10. Ralph Kimball and Margy Ross, The Data Warehouse Toolkit (Wiley, 3rd ed. 2013). Dimensional modeling canon. The corpus's long-term storage shape (deltas in, projections out, per Find DE1) is a warehousing decision and this is its reference.

### E. Statistics, the missing middle (gap: no inference textbook; "statistical inference" 114/23 paper-thin; "robust statistics" 0/5; bootstrap book-absent despite a 1091/269 paper vein)
11. George Casella and Roger L. Berger, Statistical Inference (Cengage, 2nd ed. 2002). The standard graduate inference text: estimation, testing, and the theory that connects Fisher 1928 to the modern texts the library already has.
12. Larry Wasserman, All of Statistics: A Concise Course in Statistical Inference (Springer, 2004). The one-volume bridge: inference, bootstrap, and nonparametric methods at working depth, the fastest single closure for this shelf.
13. Bradley Efron and Robert J. Tibshirani, An Introduction to the Bootstrap (Chapman and Hall, 1993). The bootstrap canon, closing Find ST2's leaderless vein.
14. Frank R. Hampel, Elvezio M. Ronchetti, Peter J. Rousseeuw, and Werner A. Stahel, Robust Statistics: The Approach Based on Influence Functions (Wiley, 1986). The robust-estimation canon for outlier-prone inputs (lines, scraped feeds).

### F. Probability, the three holes (copula textbook absent with a 690-row paper vein; EVT thin at 92/22 with no text; the Markov-chain sports staple absent from every manifest)
15. Roger B. Nelsen, An Introduction to Copulas (Springer, 2nd ed. 2006). The copula canon. Directly behind the SGP correlation work of Find PR4.
16. Stuart Coles, An Introduction to Statistical Modeling of Extreme Values (Springer, 2001). The EVT canon: return levels, threshold exceedances, tail models for margin and alt-line work.
17. Charles M. Grinstead and J. Laurie Snell, Introduction to Probability (American Mathematical Society, 1997). The Markov-chain text earlier waves already cite from outside the library (absorbing chains, N = (I - Q)^-1). Free from the AMS; acquiring it aligns the shelf with the citations the operation already makes.

### G. Computer science (gap: no general algorithms text, no testing text; both re-verified against the full inventory this wave)
18. Thomas H. Cormen, Charles E. Leiserson, Ronald L. Rivest, and Clifford Stein, Introduction to Algorithms (MIT Press, 4th ed. 2022). The general algorithms canon (CLRS). Approximation and complexity are covered on the shelf; the common core is not.
19. James A. Whittaker, Jason Arbon, and Jeff Carollo, How Google Tests Software (Addison-Wesley, 2012). The engineering-testing reference. The fleet's verification culture (gates, refuters, spot-checks) is a testing discipline with no citable text today.

### H. Ingestion action, NOT a purchase
20. Galton, Natural Inheritance (1889): already owned. A full 427,700-byte text sits in the books-38 set while the extracted corpus carries a 3,316-byte stub and zero masters rows (Find PR6). Action: ingest and extract the owned full text. No acquisition needed or advised.

### Explicitly NOT listed (searched, substance present, would be false gaps)
- Concentration inequalities: Vershynin and Tropp are on the shelf; the bare phrase count (8/15) is a vocabulary artifact.
- Stochastic processes: Hajek, Morters/Peres, and Levin/Peres/Wilmer carry the shelf under their own titles.
- Maximum likelihood, Monte Carlo method generally, Bayesian computation: present across BDA/ESL/Bishop/Murphy.
- Sequential testing: classical SPRT/alpha-spending texts are absent, but wave 3 Find D1 documents the e-process substitution at scale; listing a classical text here would contradict that finding. (If Garrett wants the classical canon anyway, that is a preference purchase, not a proven gap.)
