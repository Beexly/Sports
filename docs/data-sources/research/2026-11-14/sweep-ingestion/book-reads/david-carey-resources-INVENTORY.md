# David Carey Resources Page - Full Inventory and Cross-Check

- Source: https://david-carey.github.io/resources/ (David L. Carey, sports analytics / statistics / data science resource collection)
- Dissected: 2026-11-28
- Method: page read entire (3,291 lines of rendered text, outbound link markers numbered to about 1066, with duplicates on the page itself). Every book-length resource (book, draft, thesis, handbook, substantial notes) is enumerated individually in Parts A and B with its cross-check status. The remaining sections are paper collections, courses, datasets, and code, enumerated at section level in Part C with their named headliner systems; their individual papers are LISTED-ONLY (no fetch) per the standing rule for minor items.
- Cross-check sets: the 218-book library (~/workspace/full-library-2026-11-12/text), the dossiers in ~/workspace/book-reads-2026-11-28/ (Mixtape, Muthukrishnan writeup, Grinstead and Snell, Galton, Montgomery ASPE, Csiszar and Shields), and Garrett's in-flight link batches (Wager, Brumback, CausalML book, Hernan and Robins What If 2jan25, Korb and Nicholson, Shadish Cook Campbell, UCLA primer, Bielefeld dissertation, plus the supplied papers).
- Statuses: ALREADY HAVE = full text verified in the 218-book library. ALREADY READING = in Garrett's in-flight batches or already dossiered. NEWLY INGESTED = downloaded and dossiered in this run. LISTED-ONLY = not fetched, one-line note and recommendation.

## Counts

- Total listed on the page: about 1,066 outbound link instances across about 110 sections and subsections (the page's own link count, duplicates included).
- Book-length resources enumerated individually: 27 (Parts A and B).
- ALREADY HAVE: 7. ALREADY READING: 1 (the 2jan25 edition of an owned book). NEWLY INGESTED: 6. LISTED-ONLY book-length: 13.
- Everything else (roughly 1,039 link instances: papers, courses, talks, datasets, code) is LISTED-ONLY at section level in Part C.

## Part A - The page's Books section (5 items)

1. Applied Predictive Modeling - Max Kuhn and Kjell Johnson (Springer). LISTED-ONLY. Paywalled standard text on predictive modeling process and validation. Recommendation: skip - its validation and resampling doctrine is covered by ISLR Ch. 5 (ingested this run) and ESL (owned).
2. An Introduction to Statistical Learning (ISL/ISLR) - Gareth James, Daniela Witten, Trevor Hastie, Robert Tibshirani (Springer). NEWLY INGESTED with an edition caveat. The free PDF pulled from the book site (statlearning.com) is the 1st edition (2013, corrected 8th printing 2017, ISBN 978-1-4614-7137-0), 441 pages, downloaded as islr-james-et-al.pdf, text extracted; dossier: ~/workspace/book-reads-2026-11-28/islr-EXTRACTION.md (the dossier header proves the edition from the book itself). The 2nd edition (2021) PDF is also free (ISLRv2_website.pdf on the authors' Stanford hosts) but both Stanford hosts are behind the same bot wall as CASI and defeated automated download on 2026-11-28; the 2nd edition adds deep learning, survival analysis, and multiple testing chapters that the ingested 1st edition lacks. Recommendation: acquire the 2nd edition by manual browser download alongside CASI. Note: the library owns the advanced sibling ESL (2009) but not ISL itself.
3. Computer Age Statistical Inference (CASI) - Bradley Efron and Trevor Hastie (Cambridge, 2016). LISTED-ONLY, NEW. The authors post the full PDF free (web.stanford.edu/~hastie/CASI_files/PDF/casi.pdf) but the host is behind a bot wall that defeated two automated download attempts on 2026-11-28. Recommendation: acquire - highest-value single statistics book on the page not yet in the library (empirical Bayes, selective inference, large-scale testing); needs a manual browser download.
4. Artificial Intelligence and Machine Learning in Sports Science (Springer, edited volume). LISTED-ONLY. Paywalled. Recommendation: skip - covered by Fujii, Machine Learning in Sports (Springer 2025, owned) and the Decroos thesis (ingested this run).
5. Handbook of Statistical Methods and Analyses in Sports - Jim Albert, Mark Glickman, Tim Swartz, Ruud Koning eds. (Routledge). LISTED-ONLY. Paywalled. Recommendation: acquire - the only dedicated statistical-methods-in-sport handbook on the page; Swartz also appears in Garrett's in-flight batch (throw-ins paper).

## Part B - Book-length resources listed elsewhere on the page (22 items)

6. Gaussian Process
...[truncated 7899 chars]es for Machine Learning (GPML) - Carl Edward Rasmussen and Christopher K. I. Williams (MIT Press, 2006). ALREADY HAVE - two copies in the library (RasmussenWilliams-2006). Free PDF via gaussianprocess.org.
7. The Elements of Statistical Learning (ESL) - Trevor Hastie, Robert Tibshirani, Jerome Friedman (Springer, 2009). ALREADY HAVE - HastieTibshiraniFriedman-2009 in the library.
8. Bayesian Data Analysis, 3rd ed. - Andrew Gelman et al. (CRC, 2013). ALREADY HAVE - two copies in the library (GelmanEtAl-2013).
9. Causal Inference: What If - Miguel Hernan and James Robins (Chapman and Hall, 2020). ALREADY HAVE (2020 edition in the library, HernanRobins-2020) and ALREADY READING (the 2 Jan 2025 edition Garrett uploaded is in the in-flight batch 2 lane, with a version comparison owed).
10. Elements of Causal Inference - Jonas Peters, Dominik Janzing, Bernhard Scholkopf (MIT Press, 2017). ALREADY HAVE - PetersJanzingScholkopf-2017 in the library. Free PDF from MIT Press.
11. Introduction to NFL Analytics with R - Bradley Congelio (2023). ALREADY HAVE - Congelio-2023 in the library. The page's R-in-sport tutorials also point at this ecosystem.
12. Modelling Association Football Scores and Inefficiencies in the Football Betting Market - Mark Dixon and Stuart Coles (1997, JRSS A). ALREADY HAVE - full text in the library (books-d-models). The founding Dixon-Coles paper, listed in the match prediction section.
13. Decision Making Under Uncertainty: Theory and Application - Mykel J. Kochenderfer (MIT Press, 2015). NEWLY INGESTED. Free full PDF from Stanford SISL (web.stanford.edu/group/sisl/public/dmu.pdf), 349 pages, downloaded to this folder as dmu-kochenderfer.pdf, text extracted. Dossier: ~/workspace/book-reads-2026-11-28/dmu-kochenderfer-EXTRACTION.md. Distinct from the owned Algorithms for Decision Making (2022) by the same group - that is the successor text, not this book.
14. The Truth About Linear Regression - Cosma Rohilla Shalizi (CMU, book draft). NEWLY INGESTED. Free full draft PDF (stat.cmu.edu/~cshalizi/TALR/), 413 pages, downloaded as talr-shalizi.pdf, text extracted. Dossier: ~/workspace/book-reads-2026-11-28/talr-shalizi-EXTRACTION.md.
15. Soccer Analytics Meets Artificial Intelligence: Learning Value and Style from Soccer Event Stream Data - Tom Decroos (PhD thesis, KU Leuven). NEWLY INGESTED. Free PDF (tomdecroos.github.io), 194 pages, downloaded as decroos-thesis.pdf, text extracted. The VAEP thesis. Dossier: ~/workspace/book-reads-2026-11-28/decroos-thesis-EXTRACTION.md.
16. Assessing Player Performance in Australian Football Using Spatial Data - Karl Jackson (PhD thesis, Swinburne, 2016). NEWLY INGESTED via repository rendered copy (direct PDF download blocked by the Swinburne firewall; full text read through the browser fetcher). The field equity / Equity Ratings thesis behind the Official AFL Player Ratings. Dossier: ~/workspace/book-reads-2026-11-28/jackson-thesis-EXTRACTION.md.
17. Expected Possession Value: An Evaluation Framework for Decision-Making, Strategy, and Execution in Basketball - Ivan C. Jutamulia (MEng thesis, MIT, 2021). NEWLY INGESTED via repository rendered copy (direct PDF download blocked by the MIT DSpace firewall, 429; full text read through the browser fetcher). Dossier: ~/workspace/book-reads-2026-11-28/jutamulia-thesis-EXTRACTION.md.
18. Statistical Rethinking - Richard McElreath (CRC, 2nd ed. 2020). LISTED-ONLY. Book paywalled; the 2022 course (lectures, homework, R and Python code, github.com/rmcelreath/stat_rethinking_2022) is free. Recommendation: acquire the book - the library's Bayesian shelf is BDA (owned) with no applied Bayesian workflow text beside it; the free course is a partial substitute.
19. The Effect: An Introduction to Research Design and Causality - Nick Huntington-Klein (theeffectbook.net). LISTED-ONLY, NEW. Free online book (HTML, no single PDF located). Recommendation: skip for now - causal design ground is covered by the Mixtape dossier (done), What If (owned, 2jan25 in flight), and the Wager and Shadish Cook Campbell reads in flight.
20. Interpretable Machine Learning - Christoph Molnar (christophm.github.io/interpretable-ml-book). LISTED-ONLY, NEW. Free HTML, PDF is paid. Recommendation: skip - interpretability is a minor lane for the engine; revisit if explanation surfaces ship.
21. Bayesian Workflow (book draft site) - Aki Vehtari et al. (avehtari.github.io/Bayesian-Workflow). LISTED-ONLY, NEW. Free draft site, no single PDF. Recommendation: skip - BDA owned; the workflow paper version can be pulled if a Bayesian workflow audit is ever ordered.
22. Bayesian Modeling and Computation in Python - Osvaldo Martin, Ravin Kumar, Junpeng Lao (bayesiancomputationbook.com). LISTED-ONLY, NEW. Free online book (HTML). Recommendation: skip - cookbook level, covered by BDA plus PyMC docs.
23. Expanding the Statistical Toolkit of Sports Scientists - Tim Newans (PhD thesis, thesis.timnewans.com). LISTED-ONLY, NEW. Free bookdown HTML, no PDF located. Recommendation: skip - sports-science statistics (reliability, magnitude-based inference critique); adjacent to, not inside, the engine domains.
24. bmbstats book - Mladen Jovanovic (mladenjovanovic.github.io). LISTED-ONLY, NEW. Free bookdown book on sports-science statistics including a causal inference chapter. Recommendation: skip - same reasoning as item 23; the causal chapter is covered by stronger texts.
25. Soccer Analytics Handbook - Devin Pleuler (github.com/devinpleuler/analytics-handbook). LISTED-ONLY, NEW. Free GitHub handbook and code. Recommendation: skip as a read; it is a code resource, and the Decroos thesis (ingested) carries the same VAEP material at research depth.
26. Algorithms for Decision Making - Mykel Kochenderfer, Tim Wheeler, Kyle Wray (MIT Press, 2022). Not a separate page item from item 13 in most listings, noted here because the library owns it (Kochenderfer-Wheeler-Wray-2022) and it must not be confused with the ingested 2015 DMU text.
27. Dive Into Deep Learning, Sutton and Barto Reinforcement Learning, and similar free texts surfaced inside the Deep Learning and RL sections. LISTED-ONLY with library status: Sutton and Barto 2018 and Zhang et al. Dive Into Deep Learning are ALREADY in the library (verified in the cross-check listing); no action.

## Part C - Section-level rollup (all LISTED-ONLY unless a status is shown)

Sports analytics topics (the bulk of the page):
- Compilations and reviews (Albert et al. sports data mining review; Czuzoj-Shulman et al.): listed-only, background reading.
- Education, communication, evaluating analytics, working in sports analytics: listed-only, career and craft material.
- RL and AI in sport; strategy and simulation; forecasting crowds (Superforecasting-adjacent tournament material): listed-only. Note: the psychology and forecasting shelf gap was already proven in the wave 3 dig - no Kahneman, Tversky, or Tetlock book exists in the library; the page does not close that gap with a free full text either.
- Player performance forecasting: PECOTA, CARMELO, DARKO (ALREADY in Garrett's awareness; DARKO explainer listed), ZiPS, Steamer, Marcel: listed-only, projection-system references.
- Between-league forecasting, extreme values in sport, racing, drafting and talent ID, randomness and skill vs luck, meta-analytics: listed-only paper sets.
- In-game win probability and momentum by sport; match prediction and team rating models (Dixon-Coles paper ALREADY HAVE, item 12; Elo and Glicko references): listed-only.
- Causal inference in sport: listed-only papers; the book-length causal shelf is items 9, 10, 19 plus Garrett's in-flight batch.
- Player evaluation and rating: RAPM series (regularized adjusted plus-minus), shooting and xG, golf analytics, EPV / VAEP / xThreat (the research-depth treatments are the ingested Decroos and Jutamulia theses, items 15 and 17), action valuation, event stream analysis, passing networks, defensive valuation, tracking data, trajectory prediction and ghosting, game state, pose estimation, subjective ratings, coaching and scouting, e-sports: listed-only.
- Sport science: fitness-fatigue (Banister), training load, injuries, running and wearables, match demands: listed-only; adjacent to the engine's fatigue family, no book-length free text found.
- Open science, datasets and competitions (incl. NFL Big Data Bowl), data formatting standards, CV in sport open data, LLMs and sport data: listed-only.

Methods sections:
- Deep learning, reinforcement learning, graph neural networks, computer vision (incl. CV in sport): listed-only; library already holds the main free texts (Sutton and Barto, Dive Into Deep Learning, Prince Computer Vision draft, Szeliski draft - all verified in the cross-check listing).
- Sensors and signal processing (Kalman filter, functional data analysis): listed-only; Kalman ground is covered by Shumway and Stoffer and Astrom and Murray, both owned.
- Statistics and data science: modeling, uncertainty, distributions, significance, effect sizes and MBI, power and sample size, decision making, courses (many university course pages), causal inference (items 9, 10, 19), GAMs and GAMLSS, interpretable ML (item 20), Bayesian (items 8, 18, 21, 22), mixed models, time series, ordinal and zero-inflated models, proportions, Stein's paradox, Gaussian processes (item 6), clinical prediction models, data viz, latent variable models, dimensionality reduction, clustering, synthetic data, complex systems, statistical software: listed-only except where Part B marks otherwise.
- Conferences and presentations (SSAC, NESSIS, CMSAC and others): listed-only. Note NESSIS also appears in Garrett's in-flight batch (Ben-Jenkins paper).

## Acquisition recommendations (book-length, in priority order)

1. CASI (item 3) and the ISLR 2nd edition (item 2) - both free PDFs on the authors' Stanford hosts, both needing a manual browser download past the Stanford bot wall. Highest value per dollar (zero).
2. Handbook of Statistical Methods and Analyses in Sports (Part A item 5) - paywalled; the one sports-statistics handbook the library lacks.
3. Statistical Rethinking (item 18) - paywalled book; free course is a partial substitute.
4. Everything else NEW on the page is either ingested in this run or recommended skip with the reason stated at the item.
