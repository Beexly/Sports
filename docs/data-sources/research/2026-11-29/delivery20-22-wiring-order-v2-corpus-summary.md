# Delivery 20-23 Wiring Order V2 Corpus Ingestion & Needed-Books Summary (2026-11-29 V2)

- **Governing Contract:** `continuous-corpus-ingestion-and-wiring-loop` (`INGEST-AND-LEARN` Doctrine)
- **Source Branch:** `motif/sweep-ingestion-2026-11-14` (`docs/data-sources/research/2026-11-14/sweep-ingestion/book-reads/`)
- **Authoritative Acquisition Record:** `NEEDED-BOOKS-UPDATED-2026-11-29.md` (V2, Delivery 23 - **30 open items**)
- **Machine-Readable Registry:** `docs/data-sources/research/2026-11-29/delivery20-book-corpus-and-needed-books-registry.json`

## 1. Rights, Redistribution & Provenance Guards (`INGEST-AND-LEARN`)

Every copyrighted textbook, handbook preview, journal article, and dissertation indexed across Deliveries 20-23 carries explicit machine-enforced flags:

- `COMMERCIAL_USE_BLOCKED = true`
- `LEARN_AND_REASON_ONLY = true`
- Zero copyrighted prose, figures, or publisher tables are redistributed onto public GSE surfaces; only clean-room mathematical kernels (`intelligence/`) and internal audit gates are compiled.
- All **30 open items** in `NEEDED-BOOKS-UPDATED-2026-11-29.md` V2 carry `UNTESTED - QUEUED FOR EVALUATION`.
- **Hard Non-Acquisition & Edition Guards (NEVER cite as read):**
  - **Wong, *Sharp Sports Betting*:** `UNACQUIRED_SUMMARY_OR_REVIEW_ONLY` (only a Bookey summary arrived; all tables absent).
  - **Peta, *Trading Bases*:** `UNACQUIRED_SUMMARY_OR_REVIEW_ONLY` (only a SoBrief summary + promo page arrived).
  - **Winston, Nestler & Pelechrinis, *Mathletics* 2e:** `UNACQUIRED_SUMMARY_OR_REVIEW_ONLY` (only a 2-page Technometrics review arrived; full priority open).
  - **Brumback, *Fundamentals of Causal Inference with R*:** Book body **NOT CLOSED** (the Tsinghua link labeled Brumback served Peng Ding instead; only front matter + course slides held).
  - **McKinney 3e & VanderPlas 2e:** Only 1st editions (`2012` / `2016`) were acquired; `3e` and `2e` remain open (never cite 1e as current).
  - **Pinnacle Drive-Dump Notebook:** Quarantined as `DO_NOT_INGEST_SEO_JUNK` (zero method).

## 2. Closed Zero-Dollar Full-Text Corpus (Deliveries 20-23)

- **Canon & Statistical Foundations:** Efron & Hastie (*CASI*, 493 pp.), Muthukrishnan (*Data Streams*, 2005 monograph + survey dedupe), James et al. (*ISLR 2e*), Pearl (*Causality* 2e, 487 pp.), Montgomery (*Design and Analysis of Experiments* 8e, 757 pp.), Wasserman (*All of Statistics*, 442 pp.), Kahneman (*Thinking, Fast and Slow*, 533 pp.), Wickham et al. (*R for Data Science* 2e), Casella & Berger (*Statistical Inference* 2e full OCR; Ch. 9 cdf pivoting), Nelsen (*An Introduction to Copulas* 2e; Kendall tau inversion & tail dependence), Peng Ding (*A First Course in Causal Inference*), Shalizi (*ADAEPoV*, 905 pp.), Rizzo (*Statistical Computing with R* 2e; antithetic & control variates), Stark & Woods 4e, Shalev-Shwartz & Ben-David (*Understanding ML*), Krippendorff (*Content Analysis* 2e; `alpha >= 0.800` standard, `0.667` floor), VanderPlas 1e (1st ed only), McKinney 1e (1st ed only).
- **Betting & Calibration Shelf:** Walsh & Joshi (`2303.06021v4`: calibration-selected `+34.69%` ROI vs accuracy-selected `-35.17%` ROI + bin-occupancy gate), Skiena (*Calculated Bets*), Yao (*Weighing the Odds* - prose complete; 27 EPUB image tables tracked as open task #30), Miller & Davidow (*The Logic of Sports Betting*), Buchdahl (*Squares and Sharps*, `+0.08%` over 66,954 closing bets), Mack (*Statistical Sports Models in Excel*), Mlodinow (*The Drunkard's Walk*).
- **DFS & Sports Analytics Shelf:** Bergman et al. (`2112.07002v1` expected maximum Showdown covariance), Newell 2017 (`MMIP` tiered DFS), Beal et al. IJCSS, 2019 NN+MILP DFS preprint (optimiser's curse), Aurori (`DFL-Opt` Captain Mode), Liu-Liu-Teo (*Picking Winners*, 2023), Schumaker-Solieman-Chen (*Sports Data Mining* full manuscript), O'Donoghue & Holmes (*Data Analysis in Sport*), Papageorgiou 2022 (NBA dissertation), Rappleye 2019 (Duke NFL WP, Brier `0.133` vs `0.155`), Dotan 2020 (UCLA NBA betting), Krautmann & Berri 2007 (concessions pricing; NOT SAGE 2012 Ch. 29), Alamar (2013), Martin (2016), Bunker (2025), Xu et al. (`2505.03991v3`), Filipe (2019), Giacomazzo (11 repos).

## 3. Five Enforced Squeeze Overclaims & Screened-Out Specimens

1. **Overclaim #1 (Baker & McHale 2013):** Only market-free Model 1 (`MAD 7.9913`) is permitted as an analytic exact-score benchmark (Model 2 is market-informed).
2. **Overclaim #2 (CASI Ch. 6.2 / Muthukrishnan Missing-Species):** Locked `role = diagnostic_only_never_gate` in `muthukrishnan_stream_integrity_and_intake_gates.py`.
3. **Overclaim #3 (Bunker 2025 Pub. 7 Tennis Bogeys):** Individual-sport ATP bogey rates (`3/18,241` Elo; `0/18,241` odds) illustrate rarity only and never transfer as NFL/NBA numerical priors.
4. **Overclaim #4 (Berri-Schmidt-Brook 2004 Road Draw):** Locked `road_draw_status = UNMEASURED_REQUIRES_GAME_LEVEL_ESTIMATION` in `stars_at_the_gate_and_paired_hfa.py` and `NBA-BUILD-PLAN.md`.
5. **Overclaim #5 (Kvam & Sokol 2004 Paired HFA):** Quarantined unreported-`N` `21.3`/`10.7` curve against fixed import and re-estimated natively on `pair_sample_n = 206` modern paired games (`8.6608` paired intercept / `4.3304` single-venue HFA).
- **Screened Out:** Shuguang Wei (2024) quarantined (`SCREENED_OUT_DEGENERATE_AND_LEAKED`) for 5 post-match IPL outcome leaks.

## 4. Exact 30 Open Items (`NEEDED-BOOKS-UPDATED-2026-11-29.md` V2 - All `UNTESTED - QUEUED FOR EVALUATION`)

1. Wong, *Sharp Sports Betting* (`UNACQUIRED_SUMMARY_OR_REVIEW_ONLY`)
2. Peta, *Trading Bases* (`UNACQUIRED_SUMMARY_OR_REVIEW_ONLY`)
3. Winston, Nestler & Pelechrinis, *Mathletics* 2e (`UNACQUIRED_SUMMARY_OR_REVIEW_ONLY`, full priority)
4. McKinney, *Python for Data Analysis* 3e (only 1e held)
5. VanderPlas, *Python Data Science Handbook* 2e (only 1e held)
6. Brumback, *Fundamentals of Causal Inference with R* (book body open; Tsinghua link served Peng Ding)
7. Shadish, Cook & Campbell, Chapters 2-14 (Ch. 1 held)
8. Montgomery, *Introduction to Statistical Quality Control*
9. Efron & Tibshirani, *An Introduction to the Bootstrap* (BCa & studentized chapters)
10. Hampel et al., *Robust Statistics*
11. Coles, *Statistical Modeling of Extreme Values* (supplement; Smith & Weissman 184 pp. held)
12. Severini, *Analytic Methods in Sports* 2e (full book; Chs. 1-2 preview held)
13. Schwob et al., *Exercises in Statistical Reasoning* (CRC 2025, full book)
14. Cormen et al., *Introduction to Algorithms (CLRS)* 4e
15. Ramalho, *Fluent Python* 2e
16. Kleppmann, *Designing Data-Intensive Applications*
17. Reis & Housley, *Fundamentals of Data Engineering* (Bookey summary only)
18. Kimball & Ross, *The Data Warehouse Toolkit* 3e
19. Tetlock & Gardner, *Superforecasting*
20. Kahneman, Sibony & Sunstein, *Noise*
21. Kahneman, Slovic & Tversky (eds.), *Judgment Under Uncertainty* (debiasing chapters)
22. *Handbook of Statistical Methods and Analyses in Sports* (CRC 2017, full book - top priority)
23. *Statistical Thinking in Sports* (Albert & Koning, full book)
24. Miller, *Sports Analytics and Data Science* (full book - mid priority)
25. *SAGE Handbook of Sports Economics* (2012 ed., Ch. 29 NFL by Berri, Schmidt & Brook)
26. *SAGE Handbook of Sports Economics* (2019 ed., full book; NFL Ch. 29 is Blemmings)
27. Tabor & Williams, *Statistical Reasoning in Sports*
28. Springer NFL chapters (Sriraman handbook chapter + Husowitz, Mixer & Morrow 2026)
29. Verma, *Statistical Methods for Sports and Physical Education* (low priority)
30. Yao, *Weighing the Odds* - 27 EPUB image-only tables text extraction task
