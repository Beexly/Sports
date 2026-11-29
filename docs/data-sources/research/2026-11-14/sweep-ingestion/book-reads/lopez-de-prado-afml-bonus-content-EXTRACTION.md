BONUS EXHIBIT COMPANION, NOT THE BOOK'S PROSE - and far more than "bonus content" usually means. This Wiley bonus PDF reproduces, at the book's own production quality (printer slug JWBT2318, January 2018 page proofs), the complete exhibit apparatus of Advances in Financial Machine Learning: every numbered table, figure, equation and code snippet for all 22 chapters, plus the full text of a handful of sections and the Chapter 16 appendices. What it does not contain is the chapters' narrative prose: the arguments, introductions, worked-example discussions, exercises and bibliography that connect the exhibits. The book's code and math are in hand; the book's reasoning voice is not. Exact coverage is stated below.

# Extraction Dossier: Lopez de Prado, Advances in Financial Machine Learning (BONUS EXHIBIT PDF)

## Bibliographic identity

- Book: Advances in Financial Machine Learning, Marcos Lopez de Prado, Wiley, 2018.
- This file: the publisher's bonus-content PDF, hosted on a Gildan Media S3 bucket (gildan-bonus-content.s3.amazonaws.com, path GIL2476_AdvancesFinancial). Internal production slugs read "JWBT2318-Marcos" with January 2018 proof dates and 6in x 9in trim - these are the book's own typeset pages, restricted to exhibit-bearing content.
- Source: downloaded 2026-11-29 (first attempt truncated mid-transfer; recovered complete on the alternate fetch).
- Local files: links-2026-11-28/lopez-de-prado-afml-bonus-content.pdf (13,265,301 bytes, 218 PDF pages); text/lopez-de-prado-afml-bonus-content.txt (9,319 lines, 428,719 chars).
- Structure: an exhibit index (printed pp. 11-25) listing every exhibit in the book by type and page, followed by the exhibits themselves in book order, ending at Figure 22.10 on printed p. 218.

## Completeness audit: exactly what is and is not covered

Covered, complete:
- Every numbered equation in the book, Equations 1-98, in typeset form.
- Every numbered table (Table 1.1 through Table 17.1) and every numbered figure (Figure 2.1 through Figure 22.10), with captions.
- Every numbered code snippet (roughly 100 of them, Snippet 2.1 through Snippet 21.7 and the Chapter 20-21 sequences), as complete runnable Python code.
- The full text of selected sections that are themselves exhibit-like: Sections 4.7, 5.4, 12.4.1, 12.5, 16.4.1, 17.3, 18.2, 19.5.1, 19.5.2, and the Chapter 16 appendices (from printed p. 150).
Not covered:
- The chapters' prose: introductions, motivation, the narrative around each method, discussions of results, and conclusions. Where an exhibit needs a paragraph of explanation, that paragraph is generally absent (the notable exception is Section 12.5, reproduced in full below in this audit because it carries its own prose).
- Exercises, the bibliography, and the index.
So: of the book's content, the bonus file carries 100 percent of its formal apparatus (math, code, tables, figures) and a small minority of its prose. A reader can implement every method in the book from this file; a reader cannot learn from this file alone why Lopez de Prado orders the methods as he does or what he warns against in the text around them.

## The code apparatus, chapter by chapter (the file's real payload)

- Ch. 2, financial data structures: PCA portfolio weights (pcaWeights); the futures-roll pipeline - getRolledSeries and rollGaps build a rolled futures series and compute roll gaps from raw contract files.
- Ch. 3, labeling: getTEvents implements the CUSUM filter for event sampling; getDailyVol computes daily volatility as an EWMA of daily returns (span 100); applyPtSlOnT1 walks each event to its profit-taking or stop-loss barrier; getEvents assembles the full triple-barrier event set with vertical barriers; getBins converts events to labels and returns; a second getEvents/getBins pair adds the side argument for meta-labeling.
- Ch. 4, sample weights: dropLabels prunes rare labels; mpNumCoEvents counts concurrent events; mpSampleTW computes time-decay sample weights; getIndMatrix builds the label indicator matrix; getAvgUniqueness and seqBootstrap implement average uniqueness and sequential bootstrapping for bagging on overlapping labels.
- Ch. 5, fractional differentiation: fracDiff (standard, expanding window) and fracDiff_FFD (fixed-width window), with the weight-threshold logic that makes the series stationary while preserving memory.
- Ch. 7, cross-validation: the PurgedKFold class in full (train purged of observations whose label intervals overlap the test set, plus embargo), with usage snippets showing purged and embargoed CV in a classifier pipeline.
- Chs. 8-9, feature importance and related exhibits; Ch. 10, bet sizing exhibits.
- Ch. 11-12, backtest overfitting: Figure 11.2 (probability of backtest overfitting from the distribution of logits); Section 12.4.1 and 12.5 in full prose - the walk-forward critique quantified (Equation 38: with warm-up t0 of T observations, half of walk-forward decisions are made on an average of (3T + t0)/4 datapoints), combinatorial splits (Equation 39: the number of train/test splits is the binomial coefficient), the CPCV path count (Equation 40: phi[N, k] = (k/N) x C(N, N-k) paths), and the false-discovery argument (Equations 41-43: the expected maximum of I standard normals, the expected best-of-I Sharpe under a true Sharpe of zero, and the CPCV variance reduction sigma^2[mu_i] = phi^-1 sigma_i^2 (1 + (phi - 1) rho-bar_i), which is below the single-path variance whenever the average path correlation rho-bar_i is below 1).
- Chs. 13-22 exhibits: backtest statistics and the deflated Sharpe topic (the book's own topic map, Table 1.2, assigns the deflated Sharpe ratio to the evaluation part), asset allocation (Ch. 16 with appendices), machine learning asset allocation and structural breaks (Chs. 17-18 equations and snippets), high-performance computing (Chs. 20-21 code), and microstructure (Ch. 22 figures: VPIN and HHI on the May 6, 2010 Apple flash-crash data in Figure 22.7; HDF5 versus ASCII processing time, 603.98 seconds versus roughly 3.5 hours, in Figure 22.8; false-positive rates by futures class in Figure 22.9; a non-uniform FFT of natural gas prices showing daily, twice-daily and per-minute cycles in Figure 22.10).

## GSE relevance

- IMPLEMENTATION (labeling): the triple-barrier and meta-labeling code is here complete and runnable - getEvents, applyPtSlOnT1, getBins with the side argument. This is the labeling machinery GSE's signal evaluation has referenced all night; it no longer needs the book to be implemented.
- IMPLEMENTATION (validation): PurgedKFold and the CPCV path-count and variance equations are the exact apparatus behind the purged-CV gap the earlier waves flagged as absent from the library (Wiring Order V2 territory). The code and the math are both in this file.
- TRANSFER (overfitting arithmetic): Equations 41-43 give the closed-form reason single-path backtests manufacture false discoveries, and the CPCV variance formula states precisely when multiple paths help (rho-bar below 1). Directly citable in the evaluation constitution.
- Honest limit: everything above is finance-market machinery. Its transfer to sports is at the level of method (labeling, purging, path multiplicity), not of content, and the prose that argues for that transfer in the book is not in this file.

## Honest scope note

This is the highest-value partial in tonight's intake: the bonus file closes the "how" of Advances in Financial Machine Learning almost completely while leaving the "why" open. The book stays on the needed list, but its remaining value is now specifically its prose: the backtesting commandments and failure narratives in Chs. 10-14's text, the exercises, and the bibliography's pointers. If a full copy never arrives, nothing in the book's method set is blocked by its absence.
