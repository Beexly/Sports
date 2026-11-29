# DEEP DIG WAVE 5: THE ABSTRACT BOOKS (2026-11-28)

Garrett's order: find more from the abstract books and make true impact. Two hunts. Hunt A: method families sitting heavy in the extraction masters that no engine lineage, packet, board, or wiring order item has ever called. Hunt B: books owned but never mined, computed, not assumed.

Companion evidence: ENGINE-SIGNAL-REALITY.md, SIGNAL-COVERAGE-MAP-2026-11-28.md, WIRING-ORDER-2026-11-28.md (all in this folder). Engine verdicts below cite those files; nothing here re-audits the code.

## Method, count conventions, and an attribution correction

Masters: EQUATIONS-MASTER.jsonl (940,102 rows), SITUATIONAL-MASTER.jsonl (102,082 rows), at /home/hatch/workspace/extraction-mandate-2026-11-10/extraction-output/.

Two count types appear below and are never mixed silently:

- **Raw grep counts**: `grep -ciF "<term>"` over the whole JSONL line. These are the numbers a spot check reproduces. They are inflated where a term lives in paper titles and section headers repeated across thousands of arXiv rows.
- **Content counts**: rows where the term appears in the content fields only (equation + description + section for EQ; statement + situation for SIT), computed by parsing every row. Cleaner, smaller, and the basis for ranking.

Attribution method (Hunt B and every "book rows" figure): the masters merge at least five extraction schemas. Book rows identify their source in one of `file` (category path, books-a schema), `source_file` (bare filename or full path, books-b/d and reassembly schemas), or `file_rel`. I normalized every row to a basename stem from whichever field exists and matched it against the 218 library text files (210 unique stems) under /home/hatch/workspace/full-library-2026-11-12/text/. Result: 219,051 of 940,102 EQ rows and 57,908 of 102,082 SIT rows attribute to a library book stem. The rest are arXiv papers, repo code, and research docs, which is correct and expected.

**Correction this method forces:** a first pass over only the books-a schema (`book` + `file` fields) reports 127 of 218 library texts as zero-row. That is wrong. It misses every row extracted under the other schemas. Schema-complete attribution cuts the true zero-row set to 19 files, classified in Hunt B. Any earlier "owned but unmined" claim built on one schema should be discarded.

Attribution limits, stated once: (1) bare-filename rows cannot distinguish duplicate copies of the same stem in different category folders (8 stems exist in two folders); counts are per stem, not per physical copy. (2) Row `md5` values cannot be joined to the library, whose extraction-index.json carries sha256 instead. (3) Rows sourced from /home/hatch/workspace/research-library/mega-sweep-2026-11-06/ paths are the same books under a second library root; basename matching treats them as the same book, which is the honest reading.

## HUNT A: extracted, heavy, never called

Ranked by (row mass x engine absence x implementation readiness). "Engine absence" is judged against ENGINE-SIGNAL-REALITY.md's four production lineages (A slate board, B reasoning/Bayes, C 26-layer packets, D sovereign sims) plus the sealed lineage E, and against the six items of WIRING-ORDER-2026-11-28.md. A family the wiring order already claims is excluded or marked.

### A1. Anytime-valid inference: e-processes and test martingales

- **Mass:** content EQ 1,832 / SIT 55 for the term set (anytime-valid, e-process, test martingale, e-value). Raw grep for "anytime-valid" alone: EQ 9,411 / SIT 21; the gap between grep and content counts is title and section repetition in paper rows. Book-attributed content rows: 14. The family lives in papers (Ramdas and coauthors' line of work), not in any owned book.
- **The method:** an e-value is a nonnegative statistic with expectation at most 1 under the null; a test martingale is a sequence of e-values whose product stays a valid test at any stopping time. Inference stays valid under continuous monitoring and optional stopping, which fixed-horizon p-values do not.
- **Engine absence: total.** No sequential testing of any kind exists in any lineage. Signal promotion and kill decisions, feed health checks, and sim monitoring all run on fixed-sample judgments or nothing. The wiring order never mentions the family. Wave 3 proposed it; nothing consumed the proposal.
- **System it changes:** signal promotion (the gate that decides whether a signal earns weight in lineage B and the packets) and feed drift detection for the ingestion loaders.
- **Wired looks like:** every promoted signal in the shipped packet carries an `e_value` and `evidence_log` field next to its weight; a feed health artifact reports a running test-martingale value per loader, with an alarm threshold that is valid no matter how often anyone looks.

### A2. Conformal prediction, everywhere except the one sealed lineage

- **Mass:** content EQ 2,475 / SIT 334. Raw grep: EQ 15,776 / SIT 905 (the most inflated count in this dig; treat the content count as the mass). Book-attributed: 65 EQ / 13 SIT.
- **The method:** split conformal wraps any point predictor in a distribution-free prediction set with finite-sample coverage: calibrate residuals on a held-out set, take the (1 minus alpha) empirical quantile with the standard finite-sample correction, and the resulting band covers the realized outcome with at least the stated probability, no distributional assumptions.
- **Engine absence: partial, and the partiality is the find.** Lineage E already wires conformal residual bands on devigged totals (ENGINE-SIGNAL-REALITY.md section 3, lineage E). No other lineage uses it. The shipped board (A) formally refuses win probability and ships `probability_before_calibration: None`; the packets (C) emit point deltas with no coverage statement; the sims (D) report frequencies with no calibrated band.
- **System it changes:** the slate board and the 26-layer packets.
- **Wired looks like:** board candidates carry a `conformal_band` field (lower, upper, stated coverage) next to every model number, and the board stops shipping null probabilities where a calibrated band exists; packets print the band next to L-layer deltas.

### A3. Optimal transport: the Wasserstein distance is never computed

- **Mass:** content EQ 1,510 / SIT 114 for the term set (optimal transport, Wasserstein, Sinkhorn). Book-attributed: 364 EQ / 66 SIT, of which Peyre and Cuturi, *Computational Optimal Transport* (2019), supplies 344 EQ rows by itself. Raw grep: "optimal transport" EQ 2,933, "wasserstein" EQ 1,752, "sinkhorn" EQ 794.
- **The method:** the Wasserstein distance prices the cheapest way to morph one distribution into another under a ground cost. With yardage as the ground metric, W1 between a predicted and a realized play-outcome distribution is a calibration error measured in yards, not in abstract probability points. Entropic regularization (Sinkhorn iteration) makes it computable at sim scale.
- **Engine absence: the solver is wired, the distance is not.** Lineage E runs Sinkhorn as an injury-reallocation solver over a sealed cost matrix. No lineage computes a Wasserstein distance between any two distributions, for calibration, drift, or anything else. Calibration today is Brier-family only.
- **System it changes:** calibration reporting for the sovereign sims and drift detection between sim output distributions week over week.
- **Wired looks like:** the sim run artifact carries `wasserstein_w1_yards` fields comparing predicted vs realized EPA and yardage distributions per team, next to the existing Brier fields; a week-over-week drift report ranks distribution movement in yards.

### A4. Kalman filtering and state-space ratings

- **Mass:** content EQ 1,192 / SIT 93 (kalman filter, state-space, state space model). Book-attributed: 516 EQ / 37 SIT; top source Shumway and Stoffer, *Time Series Analysis and Its Applications* 4th ed., 254 EQ rows. Raw grep "kalman filter": EQ 847 / SIT 78.
- **The method:** a latent state (true team or player strength) evolves with process noise and is observed noisily each game; the Kalman recursions give the exact Gaussian posterior update, prediction step then measurement step, with the gain set by the ratio of state uncertainty to observation noise. Elo is the scalar special case of this update under a Bradley-Terry observation model, a grounding the FINDING-TO-MATH-MAP already recorded.
- **Engine absence: total.** Ratings in the audited paths are weekly snapshots: lineage D shrinks a QB posterior with a fixed empirical-Bayes weight, lineage E fits a static partial-pooling model. No lineage carries a latent state across weeks with a prediction step. Form, injuries returning, and aging all enter as static adjustments instead of state evolution.
- **System it changes:** the sovereign sims' team and player strength inputs (Stage 0 truth and the walk-forward path).
- **Wired looks like:** sim inputs include `state_mean` and `state_var` per team and per QB, updated by a committed Kalman pass over settled games; the sim artifact prints both, so a strength number arrives with its own uncertainty attached.

### A5. Online learning owns the signal weights; today they are constants

- **Mass:** content EQ 1,346 / SIT 160 (online convex, regret bound, online learning). Book-attributed: 674 EQ / 124 SIT, the largest book share of any family in this dig; Shalev-Shwartz, *Online Learning and Online Convex Optimization*, 245 EQ rows; Hazan, *Introduction to Online Convex Optimization*, 154.
- **The method:** online gradient descent and exponentiated-gradient (Hedge) updates maintain a weight vector over predictors, updated after every settled outcome, with regret bounds guaranteeing the mixture's cumulative loss stays within O(sqrt(T)) of the best fixed mixture in hindsight.
- **Engine absence: total, and precisely located.** Lineage B's entire football content is a table of hand-set likelihood ratios in signals.py, 1.06 to 1.16 (ENGINE-SIGNAL-REALITY.md section 2). Nothing learns them. They were chosen once and frozen.
- **System it changes:** lineage B `signals.py` and the Bayes update it feeds.
- **Wired looks like:** signals.py ships a `weights` artifact produced by a dated online-learning pass over settled games, with the regret bound and the training window printed in the artifact; the LR table in code becomes a fallback default, not the production value.

### A6. The drive is an absorbing Markov chain; the chain is never built

- **Mass:** the Markov chain family carries content EQ 2,177 / SIT 462. Levin, Peres and Wilmer, *Markov Chains and Mixing Times* 2nd ed., is the library's fifth-heaviest book by attributed rows (EQ 5,575 / SIT 446). But the named absorbing-chain objects are nearly absent from the masters: content rows for (fundamental matrix, absorbing chain, absorbing markov) total EQ 6 / SIT 16, and raw grep for "fundamental matrix" gives EQ 5 / SIT 9. The machinery is in the books; the extraction barely touched this corner of them. Grinstead and Snell's Chapter 11 treatment (fundamental matrix N = (I minus Q) inverse, absorption probabilities B = N R) was dossiered on 2026-11-28 in the book-reads lane.
- **The method:** model a drive as a chain over (down, distance, yardline) states with absorbing states (touchdown, field goal, punt, turnover, safety, end of half). The fundamental matrix N = (I minus Q) inverse gives expected visits to every transient state; expected points and full outcome distribution fall out of N and the absorption matrix, with variances, not just means.
- **Engine absence: total.** Expected points in every lineage are nflverse EPA regression values. No chain is constructed anywhere. The sims simulate play by play but never price a drive state from chain first principles, so there is no independent cross-check on the regression EP the whole system spends.
- **System it changes:** the sovereign sims (drive pricing cross-check) and the packets (EP by game state).
- **Wired looks like:** the sim artifact carries `ep_chain` next to `ep_regression` per drive-state bucket, with the disagreement between the two printed; a persistent large disagreement is itself a finding the reasoning layer must narrate.

### A7. Bandits: every allocation decision in the operation is static

- **Mass:** the parent books are among the heaviest in the library: Lattimore and Szepesvari, *Bandit Algorithms*, EQ 7,067 / SIT 1,290 attributed rows (the heaviest single book in books-d-models and books-must-have alike); Slivkins, *Introduction to Multi-Armed Bandits*, EQ 1,218 / SIT 181. Named-method content rows (thompson sampling, upper confidence bound, multi-armed bandit): EQ 161 / SIT 90, book-attributed 131 / 46.
- **The method:** Thompson sampling maintains a posterior per arm and allocates in proportion to the probability each arm is best; UCB allocates by an upper confidence bound. Both turn any repeated choose-and-observe loop into a self-tuning allocation with regret guarantees.
- **Engine absence: total.** No bandit exists in any lineage or in the operations around them. The sweep pipeline reads sources on a fixed rota; content allocation is editorial; DFS exploration across lineup archetypes is a static solve.
- **System it changes:** the sweep pipeline (which sources and accounts earn reading budget) first; DFS lineup exploration second.
- **Wired looks like:** the sweep run report carries per-source posterior means and allocation shares that move between runs in response to dossier yield; a source that stops producing loses budget automatically and the report shows it.

### A8. Graphical models and variational inference for correlated props

- **Mass:** graphical models content EQ 957 / SIT 90, book-attributed 465 / 73, top source Wainwright and Jordan, *Graphical Models, Exponential Families, and Variational Inference*, 237 EQ rows (book total EQ 1,919 / SIT 162). Variational inference content EQ 446 / SIT 80, book-attributed 129 / 59 (Murphy, *Probabilistic Machine Learning: Advanced Topics*, the library's heaviest book overall at EQ 9,286 / SIT 1,350, supplies 39). Raw grep "belief propagation": EQ 110 / SIT 14; the message-passing algorithmic core is thin in the masters even though the monograph is heavy.
- **The method:** a factor graph over player outcomes (QB yards, receiver yards, touchdowns) with factors for shared game script makes the joint distribution explicit; variational inference (mean-field or structured) approximates its posterior, yielding correlated prop distributions whose same-game-parlay price is a marginal of the joint, not a product of marginals.
- **Engine absence: total.** No audited path carries a correlation structure over player props. Doctrine already names SGP correlation mispricing (books holding 15 to 30 percent) as a top edge source; the engine has no object that could price it.
- **System it changes:** the DFS lineage and the packets' prop layer.
- **Wired looks like:** packet prop sections carry a `joint_source: factor_graph_v1` field and SGP prices computed from the joint; two props on the same QB print a correlation value sourced from the graph, not an independence assumption.

### A9. Causal evaluation of the engine's own changes (g-formula, IPW)

- **Mass:** content EQ 473 / SIT 55 for the term set (g-formula, inverse probability weight, target trial, marginal structural). Book-attributed: 336 EQ / 35 SIT, and the source is one book: Hernan and Robins, *Causal Inference: What If*, 285 of the 336 EQ rows (book total EQ 2,709 / SIT 676). Raw grep "difference-in-differences": EQ 1 / SIT 8; the Mixtape dossier (book-reads lane, 2026-11-28) covers the DiD machinery the masters lack.
- **The method:** the g-formula standardizes an outcome over the confounder distribution to estimate what a change would do; inverse probability weighting builds a pseudo-population where the change is unconfounded. Applied here: estimate the effect of a wiring change (a new signal, a new weight) on settled-game accuracy, adjusting for slate difficulty, instead of eyeballing before and after Brier scores.
- **Engine absence: total.** Nothing in the audited paths evaluates an engine change causally. Wiring Order items will land or not land on narrative evidence. Item 2's provenance pass re-derives constants from data with no causal design named.
- **System it changes:** the verification layer over the wiring order itself, and Lineage E's pre-seal evaluation.
- **Wired looks like:** every wiring-order completion report carries an `effect_estimate` block (g-formula or IPW estimate, confidence interval, confounders adjusted) for the change's impact on settled-game metrics; a change with no estimate does not get called an improvement.

### A10. Martingale concentration: sim outputs ship with no error bars

- **Mass:** Azuma and Hoeffding content EQ 341 / SIT 64, book-attributed 92 / 48. Optional stopping and Doob content EQ 286 / SIT 93, book-attributed 134 / 24 (Levin-Peres-Wilmer 68, Hajek 52). Hajek, *Random Processes for Engineers*, carries the martingale definition rows (book total EQ 5,706 / SIT 153). Raw grep "martingale": EQ 12,020 / SIT 400, heavily paper-inflated; the content count for the bare term is EQ 3,257 / SIT 293, book-attributed 556 / 72.
- **The method:** a play-by-play win-probability path is a martingale; Azuma's inequality bounds the deviation of a bounded-difference martingale, giving a distribution-free error bar on any Monte Carlo average built from bounded increments, valid at the sim's actual sample size.
- **Engine absence: total.** The sims run 10,000 worlds and report win frequencies and prop rates as bare numbers (Cycles reporting). No output field carries a bound or an interval derived from concentration.
- **System it changes:** the sovereign sims' output schema.
- **Wired looks like:** sim output fields print as estimate plus bound (for example a prop rate with its Azuma half-width at the run's world count); a prop whose bound crosses the market price is visibly marked as unresolved instead of silently ranked.

### A11. KL divergence: the board cannot say how much it disagrees with the market

- **Mass:** content EQ 1,114 / SIT 251 (kullback, kl divergence, mutual information). Book-attributed: 630 EQ / 234 SIT; Polyanskiy and Wu, *Information Theory: From Coding to Learning*, supplies 507 EQ rows (book total EQ 8,443 / SIT 615).
- **The method:** D(posterior || prior) in nats is the information the signals added. On the board, D(model || market) per candidate is a single comparable number for "how far our reasoning moved off the price," computable from quantities bayes.py already produces.
- **Engine absence: total in the shipped paths.** bayes.py computes posterior odds and stops. No divergence, mutual information, or information-gain field exists on any board or packet artifact.
- **System it changes:** the slate board (lineage A/B).
- **Wired looks like:** every board candidate carries a `kl_vs_market_nats` field; candidates the reasoning barely moves sort visibly below candidates it moves a lot, which is the board's actual product. This is the cheapest item in this entire dig: one function over existing outputs.

### A12. Hawkes processes: momentum has a model, sealed in the wrong lineage

- **Mass: thin, stated plainly.** Content EQ 102 / SIT 21 (hawkes), book-attributed 3 / 5. Raw grep: EQ 120 / SIT 33. This family fails the mass test that the rest of Hunt A passes; it is included because of the cross-lineage fact below, not its row count.
- **The method:** a self-exciting point process raises its own intensity after each event: scoring plays cluster. The excitation kernel's decay and branching ratio are estimable from play-by-play timestamps.
- **Engine absence: present but sealed.** Lineage E documents a Hawkes module (hawkes.R, ENGINE-SIGNAL-REALITY.md section 3). Momentum and streaks are ABSENT in lineages A, B, C, and D (reality doc section 1), and Wiring Order Item 5.4 orders momentum features built from rolling form with no model named. A fitted model already exists in the repo's sealed lineage while the live lineages have nothing.
- **System it changes:** the sovereign sims' in-game state and the momentum feature the wiring order already owes.
- **Wired looks like:** sim game-state carries a `hawkes_intensity` multiplier after scoring events, with kernel parameters fitted on PBP and cited in PROVENANCE.md; the momentum feature in packets is the branching ratio, not a win-streak count.

### A13. Copulas: paper mass only, no book, ranked last on readiness

- **Mass:** content EQ 300 / SIT 55. Book-attributed: 2 EQ / 1 SIT. Raw grep: EQ 690 / SIT 72. There is no copula text in the library; Nelsen's *An Introduction to Copulas* is already on the needed-books list from wave 4.
- **The method:** Sklar's theorem separates marginals from dependence; a Gaussian or vine copula over prop margins gives the joint tail behavior that same-game parlays actually price.
- **Engine absence: total** (shared with A8; A8's factor graph is the more ready route because its book is owned and mined).
- **System it changes:** DFS/SGP pricing, after A8 or after the Nelsen acquisition is read.
- **Wired looks like:** same artifact fields as A8, with `joint_source: copula_v1` and the copula family and parameter printed. Listed so the queue is complete, with its dependency named.

### A14. Devroye sampler discipline for the Monte Carlo layer

- **Mass:** Devroye, *Non-Uniform Random Variate Generation* (1986): EQ 1,532 / SIT 272 attributed rows. Named-method content rows (alias method, acceptance-rejection, random variate): EQ 82 / SIT 1, and all 82 EQ rows are book rows, 76 of them Devroye's. Wave 4 ranked this book the correctness canon for the sampling layer.
- **The method:** the alias method draws from an arbitrary discrete distribution in O(1) after O(n) setup; inversion and acceptance-rejection carry exactness guarantees that ad hoc cumulative-sum sampling with floating error does not document.
- **Engine absence: as provenance.** The sims draw play types, outcomes, and yardages millions of times per cycle. No sampler method is named in the audited code or in any provenance record. Whether the draws are correct is currently an assumption, not a citation.
- **System it changes:** the sovereign sims' sampling layer; disposition belongs in PROVENANCE.md under Wiring Order Item 2.
- **Wired looks like:** PROVENANCE.md carries a sampler entry per distribution drawn (method, Devroye chapter, implementation file), and the sim's discrete draws route through one audited alias-table implementation whose setup is visible in code.

### Hunt A honest negatives

- **Bradley-Terry is not a find.** Raw grep EQ 6,095 / SIT 199, but the model already runs in the ratings and equation-gate ecosystem and anchors the FINDING-TO-MATH-MAP. Wired enough to exclude.
- **Sinkhorn the solver is wired** (lineage E injury reallocation). Only the Wasserstein distance is uncalled (A3).
- **Conformal is wired in lineage E** (A2). The find is its absence from the four lineages that ship and run, not from the repo.
- **Extreme value theory fails the mass test.** Content EQ 100 / SIT 20 for the term set; book rows 12 / 7 (Taleb, *Statistical Consequences of Fat Tails*, book total EQ 1,040 by the books-a field). Tail questions matter for totals and prop tails, but the masters do not carry an EVT shelf; Coles is already on the needed-books list.
- **Survival and hazard machinery fails the mass test.** Content EQ 84 / SIT 26, book 16 / 9. The return-to-play constant (0.94 in lineage C) is a real defect, but its fix will come from data and from Hernan and Robins-style design (A9), not from a hazard shelf the library does not have.
- **Queueing is a proven absence, not a find.** Raw grep "little's law": EQ 2 / SIT 0 (wave 3 established this). Hajek carries the queueing rows that exist (13 in-family EQ rows by the books-a field).
- **Count-Min and HyperLogLog: raw grep 0 / 0 in both masters** (wave 4 established this; re-verified here). The sketch shelf stays open pending the published Muthukrishnan monograph.

## HUNT B: owned but never mined, computed

### The inventory

218 library text files, 210 unique stems. Zero attributed rows in both masters: **19 files**. Near-zero (1 to 50 combined rows): **6 files** (Berry 1921, 21 combined; Kreps, *I Heart Logs*, 23; Fujii 2025, 28; Benezet 1904, 29; Camp 1891, 47; Willaman 1928, 50). Everything else, 193 files, carries 51 or more attributed rows, and the abstract canon is at the heavy end: Murphy PML Advanced Topics 10,636 combined; Polyanskiy and Wu 9,058; Lattimore and Szepesvari 8,357; Boyd and Vandenberghe, *Convex Optimization*, 7,601; Shumway and Stoffer 7,503; Anderson, Guionnet and Zeitouni, *Introduction to Random Matrices*, 7,206.

The 19 zero-row files classify into exactly three groups:

**Group 1: extraction stubs (14 files).** The library's own extraction-index.json records extracted character counts. Fourteen files extracted under 20,000 characters, five of them flagged NO-TEXT-LAYER (scanned images, no OCR pass): Dixon and Coles 1997 (17 chars), Wiener, *The Human Use of Human Beings* (130), Halmos, *Measure Theory* (320), Hull, *Principles of Behavior* (428), Tolman, *Purposive Behavior* (495). The other nine are front-matter-only text-layer extractions of 3,099 to 3,755 chars: Galton, *Natural Inheritance* (3,316), Knight, *Risk, Uncertainty and Profit* (3,426), James, *Principles of Psychology* Vol. 2 (3,755), and six vintage football books (Camp 1900 and 1911, Daly 1921, Roper 1920, Yost 1905, Spalding 1915). These books were never mined because there was almost no text to mine. For three of them the full text already exists elsewhere in Garrett's own library: books-38 holds Galton (427,700 bytes; dossiered 2026-11-28), Halmos (516,270 bytes), and Knight (831,777 bytes). The five NO-TEXT-LAYER scans need an OCR pass over the PDFs in library/, which are on disk.

**Group 2: filename-variant duplicates (4 files). Not content gaps.** The same book was mined under a sibling filename: Blum, Hopcroft and Kannan, *Foundations of Data Science*, books-d-models copy (the books-c-systems copy carries 3,533 rows); Shalev-Shwartz and Ben-David, *Understanding Machine Learning*, long-name books-d-models copy (canonical stem carries 4,583); Xiao and Zhu, *Foundations of Large Language Models*, books-d-models copy (books-c-systems copy carries 1,056); Albrecht et al., *Multi-Agent Reinforcement Learning*, books-d-models copy (books-c-systems Albrecht, Christianos and Schaefer edition carries 1,375).

**Group 3: genuinely unmined full text (1 file).** Csiszar and Shields, *Information Theory and Statistics: A Tutorial* (2004), books-d-models: a complete 245,277-byte text and zero attributed rows in either master. After schema-complete attribution, this is the only abstract full text in the library that produced nothing. Deep-read below.

**The near-zero shelf** (real texts, token extraction): Kreps, *I Heart Logs*, EQ 2 / SIT 21; Kleppmann, *Making Sense of Stream Processing*, 106 combined; Stopford, *Designing Event-Driven Systems*, 112; Bailis, Hellerstein and Stonebraker, *Readings in Database Systems* 5e, EQ 0 / SIT 61; Hellerstein, Stonebraker and Hamilton, *Architecture of a Database System*, 97; Moerland et al., *Model-Based Reinforcement Learning* survey, 86; Settles, *Active Learning*, 110. The pattern is consistent: the systems shelf was extracted at a fraction of the depth of the models shelf (compare Kafka, *The Definitive Guide*, at 309 combined and Bailis's coordination-avoidance thesis at 424, SIT-heavy at 329, against Murphy at 10,636).

### Deep-reads

**B1. Halmos, *Measure Theory* (1950). Zero rows; library text is a 320-byte stub; full text read from books-38 (516,270 bytes).**
The strongest transferable object is the Radon-Nikodym theorem, section 31 (printed p. 128; the books-38 text states it at line 4132: the fundamental result concerning absolute continuity, giving the derivative of one measure with respect to another). That derivative is exactly what lineage B multiplies: a likelihood ratio is a Radon-Nikodym derivative, and signals.py's product of LRs is a change of measure performed without its conditions (absolute continuity, a common dominating measure) ever being stated. Sections 33 to 38 (Cartesian products, printed pp. 137 to 154) and section 49 (measures on product spaces, printed p. 211) construct the product measure that a joint distribution over correlated props is, which is the foundation A8's factor graph and A13's copula both stand on. System changed: lineage B's Bayesian update gains a stated validity condition, checked where signals are defined; artifact proof: signals.py docstring and packet fields name the dominating measure and the absolute-continuity assumption per signal.

**B2. Knight, *Risk, Uncertainty and Profit* (1921). Zero rows; library text is a 3,426-byte stub; full text read from books-38 (831,777 bytes).**
Chapter VII draws the classification the whole engine's honesty doctrine runs on: probabilities arrived at a priori (games of chance), statistically (empirical frequencies over homogeneous classes), and estimates, judgments about unique situations where no valid class exists (books-38 text, line 2599 onward). Knight's point is that the third kind is not a worse version of the second; it is a different object, and quoting it as a number is a category error. The board already behaves this way when it refuses a 0.5 win-probability stand-in and ships null (ENGINE-SIGNAL-REALITY.md section 1). Knight names why, and gives the rule for every future output: a number ships only where an a priori model or a statistical class backs it; everything else ships as labeled judgment or honest-empty. System changed: the output policy of the board and packets; artifact proof: each shipped field classifies itself (model, statistical, estimate) in the artifact's provenance block.

**B3. Csiszar and Shields, *Information Theory and Statistics: A Tutorial* (2004). Zero rows; full library text (245,277 bytes); the one genuine Group 3 find.**
Section 2.1 (printed pp. 429 to 433) proves Sanov's theorem via the method of types: Theorem 2.1 (printed pp. 431 to 432) states that the probability of the empirical distribution falling in a set Pi not containing the true distribution P decays with exponent D(Pi || P), the infimum KL divergence from Pi to P, with matching upper and lower bounds printed in the proof. In engine terms: when a split (a team's EPA in a spot, a player's rate over a stretch) deviates from its base distribution, Sanov prices how surprising that deviation is at the actual sample size, in nats, with no normal approximation. That is the missing mathematics under every "is this split real" judgment in signal evaluation, and it composes with A1: Sanov gives the exponent, e-processes give the sequential validity. System changed: signal evaluation and the provenance re-derivations in Wiring Order Item 2; artifact proof: candidate signals carry a `sanov_exponent_nats` and the implied sample-size-at-surprise figure next to their raw effect size.

**B4. Kreps, *I Heart Logs* (2014). EQ 2 / SIT 21; full library text (120,668 bytes).**
The chapter "Changelog 101: Tables and Events Are Dual" (printed p. 8) states the duality directly (text lines 493 to 505): a table is the accumulated state of a log of changes; tables support data at rest and logs support data in motion, and the log is the source of truth (line 1652). Wave 4 found the sweep corpus already is this design (append-only delta files, MANIFEST as projection) and named event sourcing as its doctrine. Kreps is that doctrine's primary systems text, and it sat at 23 rows while the corpus grew to 15,374 records on the strength of the design it describes. The transfer is operational: dedup as a defined projection over an immutable log, replay as the recovery mechanism, and log-first design for the fleet's own state (run journals, gate state) in place of mutable files whose history is unrecoverable. System changed: sweep pipeline and fleet operations state handling; artifact proof: the corpus MANIFEST documents its projection rule and a replay from deltas reproduces the corpus count exactly, a check the pipeline can run and print.

**B5. Settles, *Active Learning* (2012). 110 combined rows; full library text (160,060 bytes).**
The query-strategy chapters are a complete menu for spending scarce attention: section 3.1 Uncertainty Sampling (printed p. 12), section 3.3 Expected Model Change (p. 18), section 3.4 Expected Error Reduction (p. 19), with membership query synthesis at section 2.1 (p. 9). The operation spends scarce attention constantly: which games get deep packets, which sweep items get dossiers, which signals get human review, which batches get a refuter's full read. All of it is currently allocated by rota or by feel. Settles prices each option by expected information or expected error reduction. System changed: triage in the sweep pipeline and in review allocation across the fleet; artifact proof: run reports carry the query strategy name and the expected-error-reduction ranking that produced the work order, so an allocation can be audited after the fact.

## Implementation queue for AGY, ordered

Ordered by (impact x readiness) with artifact-level acceptance, per the wiring order's definition of wired.

1. **KL disagreement field on the board (A11).** One function over bayes.py's existing outputs. Acceptance: shipped board artifact shows `kl_vs_market_nats` per candidate.
2. **Re-extract the 14 stub files (Hunt B, Group 1).** OCR the five NO-TEXT-LAYER scans; re-extract the nine front-matter stubs from the library/ PDFs; fold in the books-38 full texts of Halmos, Knight, and Galton. Then mine Csiszar and Shields (Group 3) end to end. Acceptance: extraction-index chars for all 14 files above 100,000 or a stated reason; masters gain rows attributed to Csiszar and Shields, Halmos, and Knight stems.
3. **Anytime-valid monitoring (A1).** E-value tracking for signal promotion decisions and per-loader test martingales for feed drift. Acceptance: packet artifacts carry `e_value` fields; a feed health artifact exists with per-loader martingale values.
4. **Conformal bands on board and packets (A2).** Port lineage E's split-conformal machinery to lineages A and C. Acceptance: board candidates carry `conformal_band` with stated coverage; null probabilities replaced where a band exists.
5. **Wasserstein drift and calibration distance (A3).** Sinkhorn-based W1 in yards on EPA and yardage distributions, per sim run and week over week. Acceptance: sim artifacts carry `wasserstein_w1_yards` next to Brier fields.
6. **Online-learned signal weights (A5).** Hedge or online gradient descent over settled games producing the lineage B weight artifact; code LR table demoted to fallback. Acceptance: dated weights artifact with regret bound and training window printed.
7. **Kalman state-space ratings (A4).** Latent team and QB states with prediction and update steps over settled games, feeding sim Stage 0. Acceptance: sim inputs and artifacts print `state_mean` and `state_var` per team and QB.
8. **Absorbing-chain drive EP cross-check (A6).** Build the (down, distance, yardline) chain from PBP transition counts; N = (I minus Q) inverse; print `ep_chain` vs `ep_regression` per bucket in sim artifacts. Acceptance: the disagreement field exists and is narrated when large.
9. **Azuma error bounds on sim outputs (A10).** Acceptance: sim prop and win-rate fields print with concentration half-widths at the run's world count.
10. **Causal evaluation harness for engine changes (A9).** G-formula or IPW effect estimates required in wiring-order completion reports. Acceptance: the next completion report carries an `effect_estimate` block.
11. **Bandit allocation for the sweep rota (A7).** Thompson sampling over sources with dossier yield as reward. Acceptance: sweep run reports show per-source posterior means and moving allocation shares.
12. **Factor-graph correlated props (A8).** Joint over QB-linked props in the packets' prop layer; copula route (A13) only after the Nelsen text is acquired and read. Acceptance: SGP prices in packets cite the joint source and print pairwise correlations.
13. **Hawkes momentum port (A12).** Fit the excitation kernel on PBP; move the model from lineage E's sealed module into the sims' game state; satisfies Wiring Order Item 5.4 with a named model. Acceptance: sim artifacts carry fitted kernel parameters and the intensity multiplier appears in game-state output.
14. **Sampler provenance pass (A14).** Route the sims' discrete draws through one alias-table implementation; cite Devroye per distribution in PROVENANCE.md. Acceptance: PROVENANCE.md sampler entries exist and the alias implementation is the only discrete sampler in the sim path.

## What could not be attributed, and residual gaps

- 721,051 EQ rows and 44,174 SIT rows attribute to no library book stem. The bulk are arXiv paper extractions (361,622 EQ rows in a single arXiv schema), repo code, and research documents. That is expected composition, not loss, but it means book-attribution statements cover 23.3 percent of EQ rows and 56.7 percent of SIT rows, and family "book share" figures are shares of the attributed subset.
- Duplicate stems across category folders (8) cannot be split by copy from bare-filename rows; where a category path survives in the source field, the split is exact, and those rows show the extraction ran heaviest on books-must-have paths (108,131 EQ rows) with books-d-models next (25,251).
- The md5-to-library join is impossible with the shipped index (sha256 only). A future extraction pass that records both hashes would make attribution exact instead of basename-based.
- Hunt B deep-reads cite the books-38 full texts for Halmos and Knight because the library text/ copies are stubs; page cites for those two are printed-page numbers from the books' own tables of contents and section numbers, verified in the full texts. Csiszar and Shields, Kreps, and Settles cites are from the library texts themselves.
- The Dixon and Coles 1997 paper: the books-a-sports copy is a 17-char NO-TEXT-LAYER stub (zero rows under its filename). A same-titled text exists in books-38 (dixon-coles-1997.txt). Whether the Dixon-Coles rows cited in earlier waves came from that copy could not be confirmed from the masters' fields in this pass; the item belongs in queue step 2 either way.
