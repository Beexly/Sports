# WAVE 7 DEEP DIG - COMPUTER SCIENCE, ENGINEERING, FORECASTING, DATA MANIPULATION, DFS

Date: 2026-11-28. Scope per Garrett's order: again, computer science and engineering and forecasting and data manipulation and engineering and DFS. Five hunts, dug deeper than waves 3 and 4, cross-checked against ENGINE-SIGNAL-REALITY.md and SIGNAL-COVERAGE-MAP-2026-11-28.md.

## Method and count integrity (read first)

- Masters: EQUATIONS-MASTER.jsonl (940,102 rows) and SITUATIONAL-MASTER.jsonl (102,082 rows). The masters merge 5 or more extraction schemas. Every count in this file is labeled RAW (whole-line grep, inflated by title, path, and substring matches) or CONTENT (parsed JSON, matched on content fields only: EQ equation+description+section; SIT statement+situation+section). Where they disagree, CONTENT governs.
- Wave 7's sharpest methodological find: raw-grep counts on these masters are unsafe for any term that can appear in a title or field name. Wave 3 reported "Bloom filter EQ=443"; the content count is EQ 0 / SIT 2 - the 443 was one arXiv paper ("Adversary Resilient Learned Bloom Filters") whose equation fields are single symbols. Same pattern: GiST raw 6,854 vs content 570; BRIN raw 800 vs content 77; ETL raw 944 vs content 133 (substring matches "beetle"); forecast combination raw 7,058 vs content 873. Every earlier wave's raw counts for field-name-like terms should be re-based on content counts before reuse.
- Library: 218 texts under ~/workspace/full-library-2026-11-12/text. Sweep corpus: feed and work JSONL parsed at 17,106 to 17,108 concatenated rows (delta files overlap); the deduplicated corpus is 15,374 records per the MANIFEST, 15,339 unique item_keys in the feed/work files this dig parsed.
- Two premise corrections, verified by directory listing: "Football Analytics with Python and R" is NOT among the 218 library texts (books-a-sports holds Congelio's R book only; the Python-and-R book was cited from extraction sources in an earlier packet, not from the library). Rogel-Salazar, Data Science and Analytics with Python, is also not in the library. There is no SQL textbook and no Python text at all in the 218.

---

# HUNT 1 - COMPUTER SCIENCE, FULL-TEXT DEPTH

Shelf: books-c-systems = 35 texts, inventoried entire (OSTEP, Aspnes distributed systems notes, Bailis thesis and Readings in Database Systems 5e, Barroso datacenter, Blum/Hopcroft/Kannan Foundations of Data Science, Burns distributed systems, Dordal networks, Downey semaphores and Think Complexity, Easley/Kleinberg, Hellerstein/Stonebraker/Hamilton database architecture, Kleppmann 2016 stream processing report - NOT Designing Data-Intensive Applications, which is not owned - Kochenderfer Algorithms for Decision Making, Kreps I Heart Logs, Lampson system design hints, Majors et al. Observability Engineering 2e, Narkhede Kafka guide, Peterson/Davie networks, Robinson graph databases, Rogov PostgreSQL 14 Internals, Saltzer/Kaashoek principles part II, Shoham/Leyton-Brown multiagent systems, Stopford event-driven systems, van der Aalst process mining handbook, and OS/networking texts). Every find below is engine status ABSENT per ENGINE-SIGNAL-REALITY: no lineage cites or uses any of it.

## Find CS-1 - The owned sketch canon is Flajolet-Martin, Misra-Gries, AMS, and Broder. Not Count-Min, not HyperLogLog.
- Source: Blum/Hopcroft/Kannan, Foundations of Data Science, Ch. 6: Flajolet-Martin distinct counting (sec. 6.2.1), Misra-Gries frequent items / majority (sec. 6.2.3, Thm 6.2), AMS second-moment sketch (sec. 6.2.4), Broder document sketches with shingling, resemblance and containment (sec. 6.4).
- Masters content: Flajolet 0/0, frequency moment 0/0, shingle 0/0, Misra-Gries 11/3. Count-Min and HyperLogLog appear in owned texts only as one-sentence name-drops (Readings in Database Systems 5e; Observability Engineering 2e, which also names t-digest; masters content for t-digest 0/0).
- System changed: sweep ingestion dedup (Broder shingling is the near-duplicate detector the corpus pipeline reinvents with exact item keys); sim and feed monitoring (AMS/Misra-Gries for streaming frequency and moment estimates over play and feed streams).

## Find CS-2 - A full database-internals shelf, extracted at near zero.
- Rogov, PostgreSQL 14 Internals: GIN 331 text lines, GiST 154, BRIN 85, bloom index 34, hash join 70, plus GiST/SP-GiST/BRIN chapters. Hellerstein/Stonebraker/Hamilton: Selinger-style query optimization (Selinger 7 lines, query optimization 13).
- Masters content: GIN index 0/0, cardinality estimation 0/0, Selinger 0/0, query optimization 0/3, inverted index 2/0.
- System changed: the retrieval/KG layer. The masters themselves (1.04M rows) are still searched by grep; the owned texts specify exactly the index zoo and cost-based optimization a Postgres-backed masters store would use.

## Find CS-3 - Aspnes: a complete distributed-consensus theory text, unextracted, next to the fleet's real coordination problem.
- Aspnes, Notes on Theory of Distributed Systems: consensus 469 lines, wait-free 156, quorum 103, Paxos (Ch. 12.1) 47, Byzantine quorums (sec. 14.5), atomic snapshots (Ch. 20), vector clocks.
- Masters content: Paxos 1/16, vector clock 0/8, snapshot isolation 0/7, MVCC 0/1, invariant confluence 0/70, CRDT 0/1 (invariant confluence and CRDT substance lives in the Bailis thesis and Readings, also near-zero extracted).
- System changed: the fleet MCP bus and agent coordination layer (snapshots, causal ordering, coordination avoidance), not the sims. The fleet has a live coordination substrate and a shelf that theorizes it; the two have never met.

## Find CS-4 - Consistent hashing is owned with its theorem; power of two choices is proven absent.
- Burns, Designing Distributed Systems, "Consistent Hashing Functions" (p. 68): resize remaps only K divided by number of shards. Masters content 0/3. "Power of two choices": every text hit is an arithmetic false positive; the nearest owned substitute is Aspnes sec. 25.5, randomized splitters for load balancing.
- System changed: sharded sweep/corpus stores, fleet task spreading.

## Find CS-5 - Scheduling and queueing well beyond Little's law.
- OSTEP Ch. 7 (SJF/STCF optimality), Ch. 8 (MLFQ), Ch. 9 (lottery/stride proportional share). Peterson/Davie Ch. 6.1: Power = Throughput/Delay on M/M/1, and Jain's fairness index with formula. Dordal: weighted fair queueing 21 lines, token bucket 63, deficit round robin 7.
- Masters content: fair queueing 0/0, MLFQ 0/4, token bucket 5/2, Little's law 2/0 (the one queueing result earlier waves mapped).
- System changed: sim-cycle scheduling (which games/worlds get compute first), feed rate limiting, slate-board priority queues.

## Find CS-6 - Exactly-once, taught honestly.
- Kafka Definitive Guide, "Exactly-once delivery": at-least-once plus idempotent writes, or single-transaction offset-plus-result commits; the texts name the limit instead of promising magic. Stopford: idempotent 14 lines. Kleppmann report: CDC 35 mentions, log compaction 11. Masters content: exactly-once 0/1.
- System changed: sweep ingestion and feed processing. This is the mechanical fix class for the documented corpus defect (one @IGN NO-ID record double-landed Nov 14/16): idempotent writes keyed on item identity, not pipeline hope.

## Find CS-7 - Kochenderfer beyond the POMDP counts.
- Algorithms for Decision Making Ch. 9 (sparse sampling and MCTS, 43 text lines), sec. 10.4 (Cross Entropy Method), Ch. 19 (particle filters, 39 lines, with particle injection).
- Masters content: MCTS 0/29, cross entropy method 0/0 (a proven masters absence despite a named owned section), particle filter 7/12.
- System changed: sim search and lineup/portfolio optimization (CEM is a direct portfolio-search method, see Hunt 5); particle-filter availability tracking for the built-but-never-called injury loaders named in the coverage map.

## Find CS-8 - Observability and process mining at conformance depth.
- Majors et al., Observability Engineering 2e: structured events 91 lines, wide events 37, high cardinality 12. Van der Aalst, Process Mining Handbook: conformance 315 lines, process discovery 239, alignments 162, alpha algorithm 32. Masters content: conformance checking 1/4, high cardinality 0/2.
- System changed: fleet and sim operations - stall detection (both AGY sessions sat idle-stalled on 2026-11-28 awaiting wakeups that never came) and conformance checking of the actual weekly cycle (usage, health, matchups, situations, venues, books-last) against the intended one. The doctrine cycle is a process; the owned handbook is how you prove the process ran.

## CS proven absences (texts and masters both searched)
Count-Min as an algorithm (name-only in text, 0/0 content); HyperLogLog as an algorithm (0/0); the Muthukrishnan streams monograph and any writeup (the name appears only as a citation inside Tropp); LSM trees (0/0; OSTEP's log-structured material is the LFS file system); vector index / ANN internals (no text; HNSW content 4/0, paper-only; the owned root is Blum sec. 2.7, the Johnson-Lindenstrauss lemma); power of two choices; event-time and watermark semantics (Kleppmann's owned report: watermark 0, event time 0 - the stream book does not cover the stream semantics); queueing beyond M/M/1 (no Kingman, Pollaczek-Khinchine, or M/G/1 treatment; processor sharing content 0/0); CRDTs as a developed topic (0/1).
- Numerical methods split verdict: the systems shelf carries none (quadrature, Newton's method, root finding, LU all 0 across the 35 texts), and "Runge-Kutta/RK4" is 0 everywhere searched despite sovereign_v61 integrating with RK4. The family exists on other shelves (masters content: quadrature 30/13, Cholesky 56/16) - the engine's own integrator is uncited by any owned text, a provenance item for Wiring Order Item 2.

---

# HUNT 2 - ENGINEERING METHOD IN THE WIDER CORPUS

Statistical engineering as books was proven absent in wave 4; the one real addition since is Montgomery, Applied Statistics and Probability for Engineers 6e (found in Drive, dossiered 2026-11-28; it sits OUTSIDE the 218 and outside the masters). Per-family verdicts:

## Family 1 - Reliability engineering: FOUND in systems form, PROVEN ABSENT in classical form.
- Saltzer/Kaashoek, Principles of Computer System Design, Ch. 8 is a full dependability chapter: bathtub curve (Figure 8.1), reliability functions, redundancy (89 lines). Reddi et al., Machine Learning Systems Vol. 2 carries an ML-fleet reliability chapter (MTBF 172 lines, bathtub Figure 7.6).
- Masters content: MTBF EQ 27 / SIT 63; MTTF EQ 23 / SIT 72; bathtub EQ 0 / SIT 12; Weibull EQ 122 / SIT 20 - distribution only (Devroye sampling, BDA); nobody in the corpus fits a Weibull to anything. Fault tree 0/0 in masters (the library's 7 hits are a forecasting-checklist metaphor in Armstrong). Reliability block diagrams: 0 everywhere.
- System changed: feed monitoring and engine ops - the feeds and loaders are components with failure rates, and the corpus's reliability doctrine is systems-shaped, ready to apply to loader fleets rather than hardware.

## Family 2 - Failure-mode thinking: THIN, split four ways.
- Failure mode as practice: FOUND. Masters content EQ 175 / SIT 148; Reddi Vol. 1+2 carry 162 text lines; Observability Engineering 22. Fault injection: FOUND in one text (Reddi Vol. 2, sec. 7.14, 29 text hits; masters EQ 21 / SIT 6). Chaos engineering: THIN (library 8 hits in 2 files; EQ 1 / SIT 7; chaos monkey 0/0).
- FMEA: PROVEN ABSENT. The masters' 3 raw hits are F-measure false positives; the library's 1 hit is OCR garble in a 1916 football book. Blameless postmortem as a method: PROVEN ABSENT (masters 0/0); postmortems exist only as case literature inside Reddi (GitLab/Meta incidents). Pre-mortem, dug deeper than wave 3: masters EQ 2 / SIT 1 plus premortem SIT 2 confirmed, and the library's only genuine method hit is ONE checklist line in Reddi Vol. 1.
- System changed: slate board release process and sim QA - the operation has failure-mode practice for ML systems and no failure-mode formalism for its own release path.

## Family 3 - Tolerance and margin design: PROVEN ABSENT.
- Tolerance stack-up 0/0 (library: 1 passing hit). Safety factor 0/0 in masters; factor of safety 0; root sum square 0/0 and 0 in the library; margin of safety EQ 1 / SIT 2. The library's "worst-case" (785 hits, 70 files) is algorithmic complexity, not tolerancing.
- Substrate only: Montgomery ASPE eq. 5-26, variance propagation (the RSS computation, unnamed), and the process capability ratio PCRk as margin expressed in noise units (Family 6).
- System changed: none available from the corpus. The engine has no margin doctrine - no rule for how much edge, in noise units, a play or a release must clear - and the corpus cannot supply one. Clean acquisition gap (subjects: tolerance analysis, safety factor design, margin policy).

## Family 4 - Control engineering beyond the Astrom basics: FOUND, and the headline is an extraction gap.
- Astrom and Murray's own text holds the "beyond basics" material the masters barely extracted: gain margin 18 text hits vs masters EQ 2; phase margin 46 vs EQ 7; anti-windup 11 (worked, Ch. 10, Figs. 10.10-10.11) vs EQ 1; feedforward 81; state observers 134 - against SIT 0 across the board for the margin family.
- Model predictive control: FOUND at textbook depth. Bertsekas 2020, Ch. 3.1 (52 text hits, plus multiagent MPC) and a 2026 course text (40); Kochenderfer sec. 9.9 carries deterministic AND robust MPC (12). Masters phrase: EQ raw 462 / content 164, SIT 41/35 (my independent raw count: 462/41 - matches). Smith predictor: THIN (Astrom 3, masters 0/0). Cascade control: PROVEN ABSENT (0/0; Astrom's single "cascade" is systems in series). Disturbance observers: one arXiv paper (EQ 68).
- System changed: engine ops. MPC-as-rollout is the corpus-backed shape for any engine self-tuning (simulate candidate adjustments forward, apply the first step, re-plan) - the same rollout shape the sims already compute, pointed at the engine itself.

## Family 5 - Measurement system analysis: PROVEN ABSENT.
- Gage R&R: 0/0 in both masters and 0 library files (my independent count agrees: 0/0). MSA phrase 0/0; instrument calibration 0/0; metrology EQ 0 / SIT 2. The masters' large calibration counts (EQ content 3,698) are probability calibration, sample-checked - never instruments.
- Measurement ERROR modeling is THIN but real via Hernan and Robins (57 library hits) - a different discipline (bias modeling, not instrument qualification).
- System changed: feed monitoring and sim QA. The feeds are the operation's instruments, and no owned source qualifies an instrument: no feed has an error budget, a repeatability figure, or a drift tolerance. That absence is why feed failures surface as bad outputs instead of instrument alarms.

## Family 6 - Quality engineering beyond Montgomery ASPE: THIN, exactly one chapter deep.
- Everything beyond wave 4's zero is ASPE Ch. 15: process capability 53 hits in that text vs 0/0 in masters and 0 library files (my independent count: 0/0); PCR and PCRk at eqs. 15-20/15-21. Acceptance sampling: PROVEN ABSENT everywhere, including ASPE's full text (0 hits). DMAIC: 0 everywhere. Six Sigma: masters 0/0, library 4 passing hits. Library "Cpk" hits are creatine phosphokinase false positives from the medical shelf.
- System changed: sim QA and the release gate. PCRk is the corpus's only margin discipline: a release index in noise units, directly usable as the ship/no-ship statistic for board and package releases.

## Family 7 - Safety engineering and human factors: PROVEN ABSENT.
- Safety engineering EQ 0 / SIT 0, library 1 hit. HAZOP 0 everywhere. Situation awareness 0 library files. Human factors: 29 library hits across 14 files at passing-mention density (top file 7). No Reason, Dekker, Norman, or STPA anywhere in the corpus.
- Clean acquisition gap, named as such; nothing in the current operation depends on it, and the file does not pretend otherwise.

---

# HUNT 3 - FORECASTING, FULL-TEXT DEPTH

Anchors, read entire in their relevant chapters: Armstrong (Ed.), Principles of Forecasting (2001), books-must-have; Diebold, Forecasting (2024), books-d-models. No Hyndman, Makridakis, or Chatfield standalone text exists in the 218 (Chatfield survives only as Armstrong Ch. 15). Masters integrity item for this whole hunt: Armstrong/Diebold-attributable CONTENT in the masters is 0 for every method below (exceptions: 1 row each for asymmetric-loss SIT and naive-benchmark SIT). Diebold's 1,342 EQ raw rows are verbatim fragments with empty section fields; Armstrong's 150 SIT rows are front-matter noise on spot-read. The evaluation canon was never extracted into the masters in usable form; the full texts are the only usable source.

## Find F-1 - Forecast combination (Bates-Granger): fully owned, never practiced.
- Diebold Ch. 12 gives the exact optimal weight: uncorrelated errors, lambda-star = sigma_b squared / (sigma_a squared + sigma_b squared); correlated and N-forecast matrix forms in text. The equal-weights puzzle is quantified (lambda-star stays 0.30 to 0.65 for phi 0.75 to 1.45; equal weights have "no variance"), and shrinkage toward equality is prescribed (gamma-blend, sec. 12.3.3).
- Armstrong Ch. 13 (pp. 417-439): across 30 comparisons, equal-weight combining cut ex ante error 12.5% on average (range 3 to 24%); combination beat best-model selection on 77% of forecasts (Meade and Islam); trimmed-mean combination is Armstrong-only (Diebold trimmed/winsorized: 0 hits).
- Masters: combination EQ raw 7,058 / content 873, SIT 67/12; trimmed EQ 12/12.
- Engine gap: ABSENT. GSE runs at least five combinable forecast lineages (sovereign sims, reasoning engine, context packets, pre-seal baseline, the market) and never combines any of them under any formal rule, nor scores a combination against its components. The board ships one lineage's posterior, which the coverage audit showed equals the market prior.

## Find F-2 - Diebold-Mariano, encompassing, Mincer-Zarnowitz: the tests that would grade every claim the operation makes.
- Exact forms from Diebold Ch. 10.2.5: loss differential d12t = L(e1t) - L(e2t); DM = mean differential divided by its HAC standard error, N(0,1) under the null. Ch. 12.1: the encompassing regression; the owned worked example (OverSea) shows neither forecast encompassing the other, with the judgmental forecast receiving MORE weight than the quantitative despite higher RMSE.
- Masters: DM EQ raw 31 / content 30, SIT 6/3 (my independent raw count: 31/6 - matches). Encompassing plus Mincer-Zarnowitz: EQ 67/67.
- Engine gap: ABSENT, and the sharpest in this hunt. Every cycle-over-cycle improvement claim (overall prop Brier 0.0306 in Cycle 3 to 0.01546 in Cycle 16) is untested - no DM statistic, no significance statement, on different slates compared as if paired. An encompassing regression of outcomes on sim probability vs market probability would mechanically expose whether the shipped board adds anything to the market prior; the coverage audit says the posterior equals the prior, so the test would currently return the honest answer nobody has run.

## Find F-3 - Judgmental adjustment: the evidence base for GSE's own reasoning layer, at zero in the masters.
- Armstrong Ch. 13 (Sanders and Ritzman, pp. 405-415): adjustment helps with specific domain knowledge (Mathews and Diamantopoulos; Huss), hurts without it (Willemain 1991; Carbone 1983 on M-series), and is explicitly "the least effective way to combine statistical and judgmental forecasts" - mechanical combination is preferred.
- Masters: EQ 0 / SIT 0, total absence, against 57 hits inside the Armstrong text itself.
- Engine gap: ABSENT and load-bearing. The reasoning layer is, functionally, an unlogged judgmental-adjustment machine applied over sim outputs - in several places over builder defaults (rest differential 0.0, default schemes), which is the documented harm condition in the owned evidence. No cycle separates sim-only scores from sim-plus-reasoning scores, so the adjustment's value has never been measured in either direction.

## Find F-4 - Asymmetric and payoff loss: the engine is scored on the wrong loss.
- Diebold Ch. 2.8: linlin loss L(e) = a|e| or b|e| by sign; the optimal forecast under asymmetric loss is the conditional quantile at d = b/(a+b); "under asymmetric loss optimal forecasts are biased." Sec. 2.8.3, state-dependent loss L(y, y-hat), is the owned bridge to betting and DFS payoff loss.
- Masters: asymmetric-loss family EQ raw 18 / content 16, SIT 32/25 - a rounding error next to quantile at raw 7,395.
- Engine gap: ABSENT and inverted. A maximally asymmetric payoff product (a pick pays or it does not; a GPP lineup pays top-heavy or nothing) is scored only on symmetric Brier. Fix implied by the text: dual-score every cycle on realized payoff loss (primary, DM-tested) and Brier (secondary), and report decision prop numbers at the price-implied loss-optimal quantile rather than the median.

## Find F-5 - M-competition lessons: Armstrong-only, and the discipline is missing.
- Diebold carries none of it (M-Competition, M3, M4, Makridakis: 0 hits in Diebold - proven). Armstrong carries: combining gains grow with horizon (2 forecasts -10.1%, 5 forecasts -24.2% MAPE at horizon 18, M1 monthly); simplicity wins; Box-Jenkins median error 17% WORSE than naive in real-time M2; seasonal adjustment cut MAPE 23.0 to 17.7; fit-vs-forecast rank correlation negative (Pant and Starbuck); M2/M3 replicated M1 consistently.
- Masters: M-family EQ content 0, SIT content 2.
- Engine gap: ABSENT. No M-style pre-registered all-methods competition, no naive column in any cycle report, and complexity (26 layers, five lineages) never has to win out of sample to stay in the stack.

## Find F-6 - Prediction intervals: construction partial, coverage testing absent.
- Chatfield in Armstrong (pp. 475-494): model-based intervals are systematically too narrow (out-of-sample SD about 2x in-sample); the sqrt(h) interval formula is condemned; empirical and resampling intervals preferred; 90/80% intervals over 95%.
- Diebold Ch. 11: the Christoffersen hit sequence must be iid Bernoulli(1-alpha) - unconditional vs conditional coverage are separate tests; PIT must be iid U(0,1) for densities; point calibration (Mincer-Zarnowitz) and interval calibration are independent properties needing separate tests.
- Masters: prediction interval EQ raw 1,572 / content 570, SIT 92/72.
- Engine gap: construction PARTIAL (pre-seal lineage conformal bands only - the wave 5 connection), coverage testing ABSENT everywhere, and the shipped board ships probability_before_calibration: None.

## Find F-7 - Forecastability and naive benchmarks: Brier reported absolutely, never as skill.
- Diebold Ch. 10.2.3-10.2.4: predictive R-squared, Theil's U against no-change, and forecastability P(L, Omega, j, k) = 1 - E[L(short)] / E[L(long)], indexed by horizon and loss. Armstrong: winsorized MdRAE/GMRAE reliability about 0.5 vs RMSE about 0.2 (one cell -0.13); explicit do-not-use rules for R-squared, RMSE, and within-sample fit.
- Masters: MASE family EQ content 32, SIT 8.
- Engine gap: ABSENT. Brier is never expressed as skill against the market, a trailing baseline, or climatology; prop families that are unforecastable at current information are never identified or labeled as such.

## Find F-8 - Rolling-origin evaluation: plumbing partial, protocol absent.
- The owned protocol is Armstrong's "successive updating / rolling horizon / moving origin" with his dependence warning (errors across origins are not independent; naive significance is "of little value") - which pairs exactly with Diebold's HAC-based DM. Diebold has no rolling-origin protocol (rolling appears once, for combination weights).
- Masters: rolling family EQ content 17, SIT content 147 (mostly trading/ML senses).
- Engine gap: the v61 walk-forward path does pass real settled values (sovereign_v61.py:2775), but cycles remain single-origin productions compared across different slates as if independent. Protocol ABSENT.

## Forecasting proven absences
- MASE and "seasonal naive": 0 in Armstrong AND 0 in Diebold. The discipline exists via RAE and Theil U; the MASE formula and the seasonal-naive benchmark cannot be cited to owned texts. GSE's analogue must be constructed: trailing player median plus the book line as the two standing benchmarks.
- M4: 0 in both owned texts; no M4 findings (hybrid dominance, pure-ML underperformance) are owned-corpus sourced.
- Armstrong: Diebold-Mariano 0, Mincer-Zarnowitz 0, linex/check/quantile loss 0, the Bates-Granger formula absent (citation only), judgmental-adjustment SIZE thresholds absent (the 2001 text gives directional discipline only; the quantitative small-vs-large split is later Fildes-era work).
- Diebold: trimmed-mean combination 0, judgmental adjustment as a topic 0, linex only as an index entry with no worked form, "check loss" naming 0 (substance present as the linlin-quantile equivalence).
- Net engine ledger (against ENGINE-SIGNAL-REALITY and the coverage map, which contains zero forecast-evaluation content): DM, encompassing, Mincer-Zarnowitz, formal combination, adjustment logging, payoff-loss evaluation, interval coverage testing, skill scores, forecastability, and rolling-origin protocol are ALL absent from the engine's evaluation practice. The only verifiable evaluation outputs are sim-cycle Brier and raw error magnitudes, plus pre-seal conformal bands.

---

# HUNT 4 - DATA MANIPULATION, THE PRACTICE LAYER

Wave 4's verdict stands for books as a discipline (tidy data 0/0, data wrangling EQ 0, pandas mentions-only, zero Python texts - all re-confirmed below). The practice layer, dug this wave, lives in exactly four places: two texts, one stream-doctrine shelf, and a thin sweep layer.

## Sweep corpus (75 files; 15,339 unique item_keys)
Per-theme unique records, real substance vs total: wrangling 2/2; ETL named 1/1; DuckDB 2/2; pandas 11 records / 0 deep (five are cheat-sheet images); data cleaning 7/2; preprocessing 4/1; entity resolution 2/2; Parquet 3/3; SQL 18/2. Zero: dbt, fuzzy matching, Great Expectations/Pandera/Soda, upsert/CDC/idempotency as named practice, window functions as a method (five "rolling window" hits are rolling-statistics usage, never the operation). Polars: 1 raw hit, a false positive. Data validation: phrase count 0 ("validat-" 79 hits, all model or identity validation). Dedup-as-method: 33 unique records but only about 3 real - most are the sweep's own duplicate bookkeeping (93 records contain "duplicate" in that bookkeeping sense). Counting trap, flagged for every future sweep dig: grep "schema" returns all 15,339 records, because every record carries the schema field itself.
- The corpus's real join practice is implicit: 695 records cite nflverse/nflreadr and consume pre-joined tidy data without ever dossiering the joining.

Top sweep dossiers:
- DocETL (@mdancho84, item 2121280701878165598, TEST): UC Berkeley, MIT-licensed, declarative LLM ETL over documents with a resolve operator (entity resolution as a pipeline primitive). The only ETL find in the corpus. Joins: extraction pipeline and sweep ingestion.
- 100 Data Science Exercises / 100knocks-preprocess (@hayatasuuu, item 2126436603878928700, TEST): joins, missing values, aggregation, dates and strings in Python/SQL/R, with answers. The only manipulation curriculum captured; its best use is as a preprocessing eval set for fleet agents doing engine data prep.
- sports-leader-mcp (@WalrusQuant, items 2116541247326441768 and 2122727570982465876, TEST): nightly Parquet history queried through DuckDB. The only DuckDB/Parquet practice in the corpus, and a working pattern for GSE's historical store.
- Adjacent, exhausting the corpus's contract-shaped content: NVIDIA Auto Ontology (a certified semantic layer over schemas) and Skillware (typed JSON input contracts); @thedelost's graph-engineering blueprint is the only other identity-resolution method.

## Masters (content counts; EQ / SIT)
Data validation 1/1 and 10/7. Schema 120/118 and 173/136 - wrong sense (cognitive and paper schemas; book-attributed only to Multiagent Systems). Deduplication 5/5 and 11/10 (Reddi sec. 9.3.2; Rogov in the B-tree sense); dedup SIT raw 158 vs content 16 - 142 hits are arXiv-dossier dedup-list metadata. Record linkage 5/5 and 3/3, all BDA sec. 1.7. Entity resolution EQ raw 2 / content 0, SIT 10/7. Window function EQ 0/0, SIT 1/1. Reshape EQ 118 (80 are tensor-reassembly rows, polluted). Pivot EQ 213/112 (linear-algebra and game senses, polluted). Data quality 42/42 and 55/53 (diffuse and unattributed; the only structured source is Reddi). ETL 944 raw / 133 content, substring-polluted. Incremental 366/197 (the learning sense). Idempotent 10 EQ (math sense), SIT 23/22. Data contract EQ 2 (both one data-lakes paper, arXiv 2606.08266), SIT 1 (Reddi, real). Fuzzy matching 0/0 both. Data cleaning 6/6 and 6/2. Data wrangling EQ 0, SIT 5/5. Tidy data 0/0. Pandas 10/7 and 21/18 (wave 4's counts re-confirmed exactly). Polars 0; DuckDB EQ 0, SIT raw 1 / content 0; dbt 11/2, all false positives; Great Expectations 1 EQ + 1 SIT, both real (the data-lakes paper; Reddi Listing 4.1); upsert 1+1; CDC EQ 0, SIT 2.
- Schema finding: manipulation substance in the masters lives in the non-book schemas (paper rows; arXiv program dossiers - including a real Data-Juicer 2.0 dossier, arXiv 2501.14755v3, lane ADAPT, proposing operator fusion for data pipelines) or in exactly two books (Reddi; BDA).
- Proved extraction misses (in the texts, absent from the masters): Congelio "tidy" x116 in text vs tidy data 0/0 in masters; Kleppmann's full CDC chapter vs CDC EQ 0; Rogov's window functions vs window function EQ 0.

## Full texts, per-text verdicts
- Congelio 2023, Introduction to NFL Analytics with R (books-a-sports): REAL. Ch. 2, "Wrangling NFL Data in the tidyverse" - the six dplyr verbs (filter, select, arrange, summarize, mutate, group_by) plus player_name vs player_id hygiene; Ch. 3 nflverse loaders; Ch. 4 cleaning-to-visualization. Text counts: tidy 116, group_by 117, filter( 251, left_join 62. No pivot_longer/wider, no validation, no dedup.
- Reddi et al. 2026, Machine Learning Systems Vol. 1 (books-d-models): REAL AND DEEP - the library's strongest data-practice text, missed by wave 4's shelf pass. Ch. 4 entire: sec. 4.5 Ingestion and Validation, sec. 4.5.4 Data quality as code (with a Great Expectations Listing 4.1), sec. 4.8.2 data versioning, sec. 4.12 data debt and drift; sec. 9.3.2 Data deduplication; Listing 14.3 schema validation, framed against silent data-contract inference. Vol. 2 is thinner but real (sec. 4.7 Versioned Data and Commit Boundaries; sec. 12.4 feature store ops; sec. 12.4.7 data quality operations).
- Kreps 2014, I Heart Logs: REAL as doctrine. Ch. 7, "Changelog 101: Tables and Events Are Dual"; log compaction as dedup-by-key; Ch. 2, Data Integration. No code practice. (Wave 5 deep-read this same chapter for the corpus's event-log shape; the manipulation reading agrees and adds compaction-as-dedup.)
- Kleppmann 2016, Making Sense of Stream Processing: REAL as doctrine. Ch. 3 on CDC (pp. 79-100, including Bottled Water/PostgreSQL); materialized view x65, CDC x35 in text, against CDC EQ 0 in the masters.
- Rogov 2023, PostgreSQL 14 Internals: REAL at the internals level. WindowAgg executing row_number() OVER (PARTITION BY ...) (sec. 23.2 area); B-tree deduplication (Ch. 25); join x576 as execution. It answers how the database executes manipulation, not how to author it.
- The stream shelf as a whole (Kafka Definitive Guide: stream joins, exactly-once x14; Stopford: idempotent x14, dedup x14; Betts CQRS: idempotent x37; Hellerstein/Stonebraker/Hamilton sec. 4.6.3 Materialized Views) is a coherent stream-manipulation doctrine - none of it tabular.
- Zhang et al. 2023, Dive into Deep Learning: REAL but minimal. Sec. 2.1 "Data Manipulation" is tensors; sec. 2.2 Data Preprocessing is the library's only pandas teaching (CSV read, missing values, conversion) and self-disclaims as "no substitute for a proper pandas tutorial."
- Modeling only: ESL (missing data and imputation inside model fitting); BDA (except sec. 1.7, record linkage as a Bayesian mixture model - the library's only record-linkage content, and it is a model of linkage, not a method - plus missing-data-as-inference, imputation x98); Brazdil et al. Metalearning/AutoML (a named area, wrangling x16 at sec. 14.3, preprocessing x60, no operations taught); Blum/Hopcroft/Kannan; Murphy PML; Fujii ML in Sports.
- Synthesis: tabular practice exists in exactly two places (Congelio; Zhang sec. 2.2). Pipeline discipline exists in Reddi. Incremental doctrine exists in the stream shelf. Fuzzy matching, validation frameworks, and data contracts are triple-confirmed absent outside Reddi's listings and one paper.

---

# HUNT 5 - DFS, ALL SOURCES (the money hunt)

## Counts per source class, honestly

### Books: ZERO.
0 of 218 library texts mention daily fantasy, DraftKings, or FanDuel. Raw "DFS" hits in books are all depth-first-search false positives (Downey, Aspnes, Blum/Hopcroft/Kannan, Levin/Peres/Wilmer, Keynes). Fourteen books mention "fantasy" at all; the one substantive item is Congelio (the WOPR fantasy-value material, text lines 4028-4105) in season-long context, not DFS construction. The masters cite Kissell, "Optimal Sports Math, Statistics, and Fantasy" (10 EQ rows) - that book is NOT in the library. Optimization substrate is owned (Boyd convex optimization; Kochenderfer optimization; Blum knapsack; Shoham and Leyton-Brown game theory) with no sports or roster example in any of it.

### Masters: the papers lane is where the DFS shelf actually lives.
- "Daily fantasy" content: 591 EQ rows (575 of them papers-lane, arXiv full text; my independent raw count: 591 EQ / 43 SIT - the raw and content figures converge here because the phrase is distinctive) and about 65 DFS-titled SIT rows.
- Deep extractions: arXiv 1604.01455, integer programming lineup construction (348 EQ rows); arXiv 1601.04203, tournament payout structures (181); arXiv 2407.13438, multi-entry portfolio theory (about 1,150 rows across both masters); arXiv 2505.02170, FPL integer programming plus projection estimation (166); arXiv 2508.14065, contest recommendation (135); arXiv 2412.19215, deep RL selection (78); arXiv 2604.13796, operator-side ranking engine (46). Thin: arXiv 2411.11012, baseball LP (9); arXiv 2309.15253, NFL neural projections plus MILP (15 rows, but they carry the verbatim DraftKings $50,000 MILP).
- Internal GSE rows also live in the masters (mind, sports-research-doc, drive-books, registry lanes) and are labeled CLAIMS throughout this hunt, per the wired-means-verified rule: a contest-aware doctrine backtest directive, FantasyAlarm ownership snapshots, a preference-guided diverse-portfolio note, DK/FanDuel scraping notes, and registry specs for a "dfs/gpp_architecture" module and a "2407-13438-ems-gpp-portfolio" production model. ENGINE-SIGNAL-REALITY verifies only that a DFS ingestion lineage exists (intelligence/ingestion/dfs/ingest_dfs.py, 55 KB, salaries and ownership, plus LineStar usage ingestion). The coverage audit never traced the DFS solver path - how sim outputs become the sold lineups, with what objective and constraints, is NOT verified in either coverage doc. Current-state statements below rest on the operating record (10,000-world cycles, exact lineup solves at gap 0.0) plus the ingestion row, and say so.

### Sweeps: about 420 DFS-touching records; about 60 to 80 are real method.
Raw over the concatenation: "DFS" 296 lines, DraftKings 28, FanDuel 4, "fantasy points" 347 (mostly box-score content), ownership 45, stacking 29, GPP 7, salary cap 4, lineup optim- 2, "daily fantasy" 0, "late swap" 0. The 291-record strong-pattern set is inflated by STATYX (@statyxio 111 records, @ghatz_28 108): a general analytics chart engine, not a DFS tool; those records are efficiency charts and do NOT count as DFS method. The method-term intersection (ownership, leverage, correlation, construction, exposure, stack, ceiling, floor, simulation, chalk, contrarian, duplication) is 102 records; the realistic method core is the 60 to 80 dominated by @cmain7 and @rufusjonz. The remaining 240-plus DFS-touching records are picks, promos, cheat-sheet images, and contest marketing. Picks content does not count as method.

## What the operation does today (verified against the coverage docs)
Sovereign sims run 10,000-world cycles with exact lineup solves at gap 0.0 (Cycles 4-16, full slate). DFS ingestion supplies salaries and ownership. GSE sells DFS packages at /fantasy/dfs. NOT shown anywhere in either coverage doc: an ownership-projection model (as opposed to ingested ownership), a late-swap mechanism, a contest-selection or rake model, a bankroll/Kelly layer for entries, a documented exposure-cap policy, or stacking/correlation constraints inside the shipped solve.

## Top 10 finds, dossier-grade

### DFS-1 - Integer programming lineup construction (Hunter, Vielma, Zaman)
Source: masters papers lane, arXiv 1604.01455, 348 EQ rows. Sections: 2 Problem Formulation, 2.1 Dependent Events, 2.2 Multivariate Gaussian Random Variables, 2.3 Picking Winners with Constrained Resources, 2.4 Sequential Integer Programming, 4.1 Feasibility Constraints, 4.2 Stacking Lineups Using Structural Correlations, 4.3 Overlap Constraints, 4.4 Complete Sequential IP Approach, 5.5 Lineup Points vs Profit Margin.
Method: binary player variables; maximize expected points or a mean-variance objective under salary cap and roster feasibility; stacking constraints built from structural correlations (hockey line stacks in the paper; QB-WR/TE is the direct NFL translation); player points as a multivariate Gaussian so lineup variance and covariance are computable; sequential IP generates a portfolio one lineup at a time with an overlap cap binding each new solve.
Today: exact solves exist; neither coverage doc documents stacking constraints, an overlap cap, or a covariance-aware objective in the shipped solve.
Delta: the solve becomes portfolio construction - forced stack structures, capped pairwise overlap, and an objective that can be tilted (ceiling for GPP, floor for cash) instead of raw mean maximization.

### DFS-2 - Tournament payout structure math
Source: arXiv 1601.04203, 181 EQ rows. Sections: 2 Payout Structure Requirements, 3.1-3.2 construction, 4 Integer Linear Program, 5 Heuristic Algorithm, Appendices A (DP) and B (IP).
Method: given entries, fee, rake, and guaranteed pool, solve an ILP (DP and heuristic fallbacks) for a payout vector satisfying operator requirements. Written operator-side; inverted, it is contest evaluation - given a posted payout vector, field size, and rake, compute the finish distribution a portfolio must beat.
Today: no contest-selection model in either coverage doc; contests are taken as given.
Delta: a contest-scoring function for the DFS operation, and a principled payout table for any GSE-run pool product.

### DFS-3 - Multi-entry portfolio theory (expected maximum score)
Source: arXiv 2407.13438, "The Madness of Multiple Entries in March Madness," about 1,150 rows across both masters. Sections include Win Probability Matrices, Estimating the EMS, Sample Average Approximation, Exact and Sequential Algorithms, Multi-entry Strategies with Deterministic Guarantees.
Method: with many entries, the objective is the expected maximum score across the portfolio (EMS), computed against an estimated outcome-probability matrix; exact DP, sequential greedy, and proportion algorithms build entry sets maximizing the max. Brackets are the test bed; the math is contest-agnostic and maps directly onto multi-entry GPP portfolios.
Today: an internal registry row already names a production model "2407-13438-ems-gpp-portfolio" (exports expectedMax2, emaxPortfolioGreedy, orderStatFeatures, unanimityShortlist) - a registry CLAIM, not verified in a shipped artifact.
Delta: portfolio generation optimizes the best lineup's finish instead of the average lineup's score - the correct objective under top-heavy GPP payouts, and the formal basis for deliberate low-overlap diversity.

### DFS-4 - NFL DFS end to end: neural projections plus MILP, validated in real contests
Source: arXiv 2309.15253, 15 EQ rows (thin extraction, complete formulation). Sections: 2.3 Lineup generation, 2.4 Statistical methods, 3.2 Comparison to random lineups, 3.3 Comparison to real-world DFS contests.
Method: projections from a neural model feed a verbatim DraftKings MILP (binary x, salary at or under $50,000, exactly 1 QB, flex-dependent position counts 2/3/2, 3/3/1, or 2/4/1); the paper benchmarks lineups against real contest results, not only backtests.
Today: projections come from the sovereign sims; no real-contest validation harness for the sold lineups is documented.
Delta: sec. 3.3's methodology is the missing product scoreboard - grade the DFS package weekly against actual winning scores and cash lines, the way cycles grade props by Brier.

### DFS-5 - Projection estimation as a first-class problem
Source: arXiv 2505.02170 (FPL), 166 EQ rows. Sections: 5 Estimating cost vectors - 5.1 averaging-based, 5.2 simulation-based, 5.3 ARIMA, 5.4 linear regression on time trend, 5.5 hybrid (ridge plus realized points), 5.6 alternative objective surrogates.
Method: the IP is standard; the contribution is treating the projection vector itself as an estimation problem, with five estimator families compared and surrogate objectives when projected points are not the true objective. The transfer/bench machinery does not transfer from season-long FPL; the estimator comparison does, directly.
Today: projections are sim outputs with no documented bake-off of sources (sim mean vs median vs market-implied vs blended) per position.
Delta: a standing estimator comparison for the DFS projection vector instead of one default feed into the solver.

### DFS-6 - Deep RL team selection
Source: arXiv 2412.19215, 78 EQ rows.
Method: team selection as sequential decision-making under a budget, a learned policy instead of a one-shot IP solve. Most valuable where decisions are sequential - in DFS, late swap and in-week re-optimization, not the initial build.
Today: no sequential re-optimization layer documented anywhere.
Delta: a research path (not a quick win) for the late-swap blank (see absences).

### DFS-7 - Contest recommendation from the player side
Source: arXiv 2508.14065, 135 EQ rows.
Method: recommend contests from user features (skill, history, bankroll proxies) and contest features (size, fee, payout shape). Operator-side in the paper; inverted, a contest-selection model.
Today: no contest-selection layer documented.
Delta: paired with DFS-2's payout math, a defensible enter/skip function instead of entering whatever is on the slate.

### DFS-8 - Showdown construction empirics and the only ownership calibration data anywhere (@cmain7)
Source: sweep corpus, @cmain7, 105 records, about 37 method-grade with CSV-grade numbers. Items include FLEX utilization in CPT WR showdown lineups, Top-1% 5-1 showdown construction, average showdown dupes by salary remaining, showdown ownership through Week 10, QB CPT plus same-team WR/TE counts (field vs top 1%).
Method (empirical): measured construction splits of the field vs the top 1% of finishers. CPT WR lineups are 41.8% of top-1% vs 34.2% of the field and pair their QB 85.6% of the time; 5-1 builds are 13.5% of the field but 23.0% of top-1%; duplicate counts by salary left run 37.8 dupes at $0-500 left vs 10.2 at $2,600+ left - a quantified uniqueness-vs-spend curve; ownership projection bias by band: the 50%+ projected band comes in +1.7% high, the 10-25% band -0.5%, TEs underprojected 1.1%, DST overprojected 2.1%.
Today: the DFS package sells main-slate lineups; no showdown construction dataset and no ownership-bias calibration appears in the coverage docs.
Delta: three upgrades - showdown construction rules fitted to what actually finishes top-1%; a duplication model with salary-left as a quantified uniqueness lever; and the only ownership-projection calibration table found in ANY source in this hunt, usable to correct ingested ownership before it feeds leverage decisions.

### DFS-9 - Chalk, leverage, and winning-lineup autopsies (@rufusjonz; Stokastic sims items)
Source: @rufusjonz, 35 records, 12 method-grade (Good Chalk/Bad Chalk Week 10; DK Milly winner lineup review; a Milly winner inside a 5,924-lineup self-built batch at 272.62; hidden-gem lineups, 3 of 5 would have cashed). @JakeHari quoting Stokastic Sims, 4 records (Week 9 cheat sheet, 13 games at 10,000 sims; TD Price Check).
Method: post-hoc structural review of actual Milly Maker winning lineups and large self-built batches - what the winner held that the field did not, chalk that held vs chalk that busted. The Stokastic items prove 10,000-sim-per-slate lineup products are the commercial state of the art - the same sim count GSE already runs.
Today: GSE runs the sims; no documented winning-lineup review loop for its own DFS product.
Delta: a weekly winner-autopsy habit (winning structure vs GSE portfolio structure), cheap and compounding; and the competitive conclusion - differentiation cannot come from sim count, only from the construction and portfolio layers (DFS-1, DFS-3, DFS-8).

### DFS-10 - GSE's own internal DFS research, already inside the masters (claims, labeled)
Source: SIT rows from the mind and sports-research-doc lanes; registry rows sourced to the internal equation execution registry.
Content: (a) a directive to formalize and backtest the contest-aware doctrine - ceiling-optimized lineups for GPPs, floor/median-optimized for flat contests - on DraftKings NFL 2023-2024 data (the GPP-vs-cash distinction exists ONLY here, as internal doctrine with a backtest plan); (b) numeric ownership snapshots (Burrow/Chase about 30% owned on DK and FD via FantasyAlarm; Herbert 21%+ FD / 14% DK) with the caveat that numeric ownership tools are paywalled and the free-consensus method has blind spots; (c) a preference-guided diverse-portfolio note (Pref-MH over the optimizer's lineup distribution, LLM-as-judge preference prompts for stacks and contrarian ownership); (d) a registry spec for module dfs/gpp_architecture mapping to simulate_slate, simulate_dirichlet_multinomial_field, optimize_gpp_portfolio, grade_portfolio - the Dirichlet-multinomial field simulation is the only field-modeling artifact found anywhere in this hunt; (e) an honest internal limitation note on one DFS agent: "no ownership/duplicate modeling (fatal for GPP - agent maximizes expected score, not top-finish probability); no salary-cap constraint; no late-break handling."
Today: unknown beyond the registry claims; the coverage audit verifies ingest_dfs.py exists and nothing downstream of it.
Delta: none of this needs acquiring; it needs verifying. If the doctrine, the EMS model, and the field sim exist as running code, they cover hunt items 3, 4, and 8 between them. The limitation note (e) says at least one internal DFS agent does not run them.

## Hunt items 1-9, verdicts
1. Lineup optimization as IP/set cover/knapsack: COVERED, papers only (DFS-1, DFS-4, DFS-5). Set-cover as a named framing: not found in any DFS source; the papers use covering-type roster constraints without the label.
2. Stacking and correlation: COVERED in one place deeply (DFS-1 sec. 4.2, 22 EQ rows, on the sec. 2.1-2.2 dependent-events and multivariate-Gaussian machinery). Bring-backs: NOT named in any extracted source. Game stacks as a term: not found. Prop correlation matrices specifically: no paper; the multivariate Gaussian is the nearest artifact. Showdown pairing empirics: DFS-8.
3. Ownership projection and tournament game theory: PARTIAL, the weakest covered item. No ownership-forecasting method paper exists in the masters (DFS-context ownership: 25 SIT rows, mostly the internal snapshots). Empirical calibration: DFS-8's bias-by-band table. Game theory substrate is general (Nash raw 825 EQ rows; Shoham and Leyton-Brown owned); Nash/equilibrium field modeling as a named DFS method: NOT found.
4. GPP vs cash construction: INTERNAL ONLY (DFS-10a). External literature naming the distinction: none found ("cash game" raw 3 EQ / 1 SIT, none DFS-construction; GPP 14 EQ / 35 SIT, mostly internal or poker ICM transfers - the ICM papers, arXiv 0911.3100 and 2608.09586, are tournament risk-aversion math that transfers in spirit).
5. Late swap: ABSENT EVERYWHERE. Content count zero in EQ, zero in SIT, zero sweep records. The only adjacent machinery is DFS-6.
6. Bankroll and Kelly for DFS: GENERAL KELLY ONLY, DFS APPLICATION ABSENT. Kelly papers owned in the masters include risk-constrained Kelly (arXiv 1603.06183), variable-payoff Kelly (1411.3615), Kelly limitations (1710.01787), conformal Kelly (2608.01494), Kelly-optimal portfolio analysis (0712.2771). "Bankroll" SIT: 127 rows; bankroll in DFS/contest context: exactly 1 row. Nobody in any source sizes DFS entries by Kelly or any other rule.
7. Salary-cap value models: EFFECTIVELY ABSENT AS A FORMAL MODEL. Points-per-dollar phrasing: 2 EQ rows, 3 SIT rows. Value enters the literature only implicitly, as the IP objective against the cap constraint. Closest commercial analog in sweeps: Stokastic TD Price Check.
8. Sim-based generation and portfolio diversity/exposure: COVERED. Sim generation is current practice (10,000 worlds; DFS-9 confirms the commercial pattern). Diversity: DFS-1 sec. 4.3 overlap constraints, DFS-3 EMS, DFS-10c preference-guided diversity. "Max exposure cap" as a named phrase: 7 EQ / 1 SIT - the concept lives as overlap constraints, rarely as named caps.
9. Contest selection: COVERED ON PAYOUT MATH, THIN ON SELECTION (DFS-2, DFS-7). "Rake" raw 63 EQ / 166 SIT, but rake in fantasy/contest context: 2 rows. Field-size effects on construction: only via DFS-3 entry-count math and DFS-8's duplication curve.

## DFS proven absences (verified zero, not unsearched)
Books on DFS: zero (above). Late swap: zero in books, masters, and sweeps - a complete blank. Ownership projection as a method (a forecasting model, not a snapshot): absent from all external sources. Bankroll/Kelly applied to DFS entries: absent (1 SIT row). GPP-vs-cash construction in external literature: absent. Points-per-dollar value models as a formal artifact: absent. Bring-back and game-stack structures as named methods: absent. Contest rake analysis for DFS: absent beyond DFS-2's operator-side requirements. And the audit gap: the DFS lineage's solver path in the current operation is unverified by the coverage audit that verified everything else.

## DFS acquisition subjects (subjects only; no titles invented, per the hunt rule)
Lineup optimization under a salary cap (IP/MIP formulations, roster/position/flex constraints); stacking and correlation in lineup construction (correlated outcomes, multivariate outcome models, covariance-aware objectives); portfolio construction for multi-entry contests (expected-maximum objectives, overlap and diversity constraints, exposure management); ownership forecasting (predicting field ownership, calibration of ownership projections, duplication and uniqueness modeling); tournament game theory for DFS (leverage, contrarian construction, equilibrium and field-aware selection, chalk evaluation); contest-type construction differences (GPP vs cash: head-to-head, 50/50, double-ups; ceiling vs floor objectives); showdown and single-game construction (captain mechanics, winning-lineup construction splits); projection modeling for DFS (estimator comparison, ceiling/floor and percentile projections, simulation-based outcome distributions); salary-cap value theory (points per dollar, value relative to replacement, price sensitivity of optimal lineups); contest selection and payout analysis (rake, field size, payout structure evaluation, entry EV by contest type); bankroll management for contest play (Kelly and fractional Kelly for entries, variance and drawdown); late swap and in-slate re-optimization (sequential decisions after lock, news-driven revision); winning-lineup and field autopsy methods; DFS data engineering (salary and ownership feeds, contest results archives, historical-contest backtesting).

---

# CROSS-CUTTING FINDINGS (all five hunts)

1. The extraction gap is now the dominant gap. Wave 7 found owned, unextracted substance in every hunt: Astrom's second half (margins, anti-windup, feedforward, observers at SIT 0), Aspnes entire (consensus 469 text lines, masters near zero), Rogov's index zoo (masters 0/0 on its core terms), Armstrong and Diebold's evaluation canon (book-attributable masters content 0 for every method), Congelio's tidyverse chapter (tidy x116 in text, 0/0 in masters), Kleppmann's CDC chapter (CDC EQ 0), Blum's sketch chapter (Flajolet 0/0). The library is richer than the masters say it is; several earlier "corpus silence" verdicts (including some in waves 3-5) are extraction silences, and this file has flagged each one it caught.
2. Raw-grep counting on the merged masters is retired as evidence. Content-field counts only, from this wave forward (see Method, above).
3. The DFS shelf is papers, not books - and the operation's own DFS research is already inside the masters as unverified claims. The cheapest DFS progress is verification and wiring of what is already extracted (DFS-1, DFS-3, DFS-10), not acquisition.
4. Two disciplines are absent in every source class searched and cannot be mined into existence: margin/tolerance design (Hunt 2, Family 3) and measurement system analysis (Family 5). Both map to live operational holes (no release margin rule; no feed error budgets). They are acquisition subjects, named in the queue below as doctrine to write, not books to find.

---

# IMPLEMENTATION QUEUE FOR AGY (DFS and forecasting impact first; each step carries its artifact-level acceptance check)

Step 1 - DFS portfolio construction wire (DFS-1 + DFS-3). Rebuild the shipped lineup solve as sequential IP: multivariate-Gaussian player outcomes from the sim worlds, structural-correlation stacking constraints (QB-WR/TE), pairwise overlap cap across the generated portfolio, and an EMS objective for GPP entries with a ceiling/floor tilt by contest type. Acceptance: the shipped DFS artifact (the lineup file the /fantasy/dfs package serves) contains, per lineup, its stack structure and pairwise-overlap values, and the portfolio report contains an EMS figure; a solve with the overlap cap removed produces a measurably different portfolio (the cap demonstrably binds).

Step 2 - Verify or kill the internal DFS claims (DFS-10 + DFS-3 registry spec). Locate dfs/gpp_architecture, the Dirichlet-multinomial field sim, and the 2407-13438-ems-gpp-portfolio model in the repo; run each; record which exist as running code. Acceptance: a verification note in the DFS package directory naming each module, its entry point, and a run output artifact - or its confirmed absence. No registry row counts as evidence.

Step 3 - Ownership calibration and duplication model (DFS-8). Apply the @cmain7 bias-by-band table as a correction layer over ingested ownership, and add the salary-left duplication curve to portfolio construction. Acceptance: the DFS artifact carries corrected ownership per player (raw and corrected values side by side) and a predicted-duplication figure per lineup.

Step 4 - DFS product scoreboard (DFS-4 sec. 3.3). Grade every sold DFS slate against actual winning scores and cash lines, weekly, stored next to the prop Brier record. Acceptance: the first graded slate report exists with GSE portfolio finish percentiles vs the actual cash line and winning score, computed from contest results, not estimates.

Step 5 - Contest selection function (DFS-2 + DFS-7). Score each entered contest by payout shape, rake, and field size against the portfolio's simulated finish distribution; log enter/skip decisions. Acceptance: a contest log artifact with, per contest, the computed score, the decision, and the inputs (payout vector, rake, field size) it was computed from.

Step 6 - Forecast evaluation harness (F-2 + F-4 + F-7). Dual-score every sim cycle: realized payoff loss (primary) and Brier (secondary); Diebold-Mariano tests (HAC) for cycle-over-cycle and lineage-vs-lineage comparisons on matched slates; encompassing regression of outcomes on sim vs market probability; skill scores against the market and against trailing-player-median and climatology baselines. Acceptance: the cycle report gains DM statistics with p-values for the headline Brier change, an encompassing coefficient pair, and skill-score columns - and any cycle claim of improvement without a DM result is labeled untested in the report itself.

Step 7 - Combination layer (F-1). Equal-weight and gamma-shrunk Bates-Granger combinations of the combinable lineages (sims, pre-seal, market; reasoning output once Step 8 lands), scored against every component under Step 6. Acceptance: the cycle report contains combination rows beside component rows, with the combination's weights artifact persisted per slate.

Step 8 - Judgmental-adjustment ledger (F-3). Log every reasoning-layer delta over sim output (field, before, after, stated basis), and score sim-only vs sim-plus-reasoning under Step 6 each cycle. Acceptance: the adjustment ledger artifact exists per slate, and the cycle report carries both scores; an adjustment family whose deltas rest on builder defaults (rest 0.0 class) is flagged in the ledger until the defaults die under Wiring Order Item 3.

Step 9 - Interval coverage testing (F-6). Christoffersen unconditional and conditional coverage tests plus PIT histograms for the pre-seal conformal bands and any shipped interval; Chatfield's empirical-interval preference as the construction rule where model-based intervals fail coverage. Acceptance: coverage test results (hit-sequence statistics, PIT summary) in the cycle report; the shipped board's probability_before_calibration: None is replaced by a calibrated probability or an explicit Knight-class estimate label (wave 5).

Step 10 - Rolling-origin protocol and the naive column (F-5 + F-8). Pre-register the cycle evaluation: fixed origins, matched slates for comparisons, a standing naive column (trailing player median; book line) in every report, and a periodic all-methods run in the M-competition shape. Acceptance: the pre-registration artifact exists before the next cycle, and the next cycle report contains the naive column with the engine's margin over it, DM-tested.

Step 11 - DFS projection estimator bake-off (DFS-5). Compare projection sources for the DFS vector (sim mean, sim median, sim upper quantile, market-implied, blends) per position, on realized points and on Step 4's contest outcomes. Acceptance: a bake-off report naming the winning source per position, and the solver's input artifact citing the bake-off as its source.

Step 12 - Ingestion idempotency and dedup upgrade (CS-6 + CS-1 + Hunt 4). Idempotent writes keyed on item identity across sweep and feed ingestion; Broder shingling near-duplicate detection as a second pass; Congelio's player_id hygiene rule and Reddi Ch. 4 validation (data quality as code, Great Expectations listing as the template) applied at the engine data-prep boundary; DocETL's resolve operator evaluated for the extraction pipeline. Acceptance: re-running a landed delta produces zero new records (idempotency proof in the run log), the shingling pass reports its near-duplicate clusters, and the data-prep boundary emits a validation report per slate.

Step 13 - Masters into an indexed store (CS-2). Move masters querying from grep to Postgres with the Rogov/Hellerstein index and optimization doctrine (GIN/GiST/BRIN where the access patterns fit), with content-field counting as the only supported count mode. Acceptance: a count query that previously required a full-file grep returns from the indexed store with identical content-count results on a spot-checked term set (including Bloom filter EQ 0 / SIT 2 and forecast combination content 873).

Step 14 - Ops doctrine from the engineering shelf (Hunt 2, Families 1, 2, 4, 6). Saltzer Ch. 8 and Reddi Vol. 2 reliability practice applied to the loader fleet (per-loader failure budgets, fault-injection runs per Reddi sec. 7.14); PCRk adopted as the release index for board and package releases; Astrom's margins and anti-windup re-extracted into the masters (extraction fix, not new wiring); MPC-as-rollout scoped as the self-tuning architecture in a design note. Acceptance: a loader reliability table artifact (per-loader MTBF-class figures from run logs), a release record carrying a PCRk value, and the Astrom re-extraction rows present in the masters with section fields populated.

Step 15 - Process conformance for the weekly cycle (CS-8). Instrument the cycle as wide structured events (Majors) and run van der Aalst conformance checking of the executed cycle against the doctrine order (usage, health, matchups, situations, venues/weather/refs, books last), with stall detection on every agent step. Acceptance: a conformance report per cycle naming every deviation from the doctrine order and every step that sat idle past its threshold - the 2026-11-28 stall class becomes a detected event, not a discovery.

Step 16 - Doctrine to write, not mine (Hunt 2, Families 3 and 5; DFS items 5 and 6). Two short internal doctrines, authored from the named gaps: (a) a margin rule for plays and releases, stated in noise units (PCRk as the starting statistic), since tolerance and margin design are proven absent from every source; (b) feed error budgets (each feed gets a stated error tolerance and a drift alarm), since measurement system analysis is proven absent. Plus the DFS blanks: a late-swap procedure (DFS-6 as the research path) and a fractional-Kelly entry-sizing rule for contest entries (the general Kelly papers are owned; the DFS application exists nowhere and must be derived, then backtested under Step 4). Acceptance: the two doctrine files exist in the engine docs, each rule is referenced by the artifact it governs (release record cites the margin rule; feed monitor config cites the error budget; DFS entry log cites the sizing rule and the late-swap checklist).

---

## Gap audit (what this dig did NOT do, per standing rule)
- Full-text reads were chapter/section-level for the named anchor texts (Armstrong and Diebold forecasting chapters read entire; Congelio Ch. 2-4; Reddi Ch. 4 and cited sections; Blum Ch. 6; Astrom Ch. 10 and margin sections). Other texts were grep-mined to the section and located for follow-on dossiers - Saltzer Ch. 8 and Reddi Vol. 2's reliability chapter are the two largest located-but-not-dossiered veins.
- The DFS solver path in the live repo was NOT traced by this dig (the coverage audit's gap stands); Step 2 of the queue is the attack, and every current-state DFS claim here is labeled with its evidence class.
- Hunt 2's ASPE counts come from the Drive copy's extracted text; ASPE Ch. 16's body is absent from that copy (known defect, carried from the dossier).
- Sweep counts are over the feed/work files as they sit tonight; the IG PM Nov 28 delta is held (not landed), so sweep DFS figures exclude it.
