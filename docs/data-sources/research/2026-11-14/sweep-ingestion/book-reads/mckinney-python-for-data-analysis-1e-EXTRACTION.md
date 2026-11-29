# Extraction: Wes McKinney, Python for Data Analysis, 1st edition

## Bibliographic identity

- Author: Wes McKinney (creator of pandas; MIT mathematics 2007, formerly quantitative finance at AQR Capital Management, per About the Author).
- Title: Python for Data Analysis: Data Wrangling with Pandas, NumPy, and IPython.
- Publisher: O'Reilly Media, Inc., Sebastopol, CA.
- Copyright page (verified in text): Copyright 2013 Wes McKinney; October 2012: First Edition; Revision History for the First Edition, 2012-10-05: First release.
- ISBN from copyright page: ISBN 978-1-449-31979-3 (errata URL carries isbn=9781449319793).
- PDF pages: 470 (per intake record). Text extraction: 948,568 chars per intake record; local file measures 945,470 chars by Python len (counting convention difference only).
- Completeness verdict: COMPLETE 1st edition. Full text runs from Preface (p. xi) through Chapters 1-12, the Appendix Python Language Essentials (p. 385), Index (to p. 452), About the Author and Colophon.
- Edition warning, stated plainly: this is the 1st edition (October 2012), a Python 2 era book written against pandas roughly 0.7 to 0.10. It is NOT the needed 3rd edition (2022) and not even the 2nd edition (2017). It documents the founding pandas model faithfully, but its API surface cannot be used as a current reference.

## Chapter map

- Chapter 1. Preliminaries (p. 1): Why Python for data analysis, Python as glue, the two-language problem, the essential libraries (NumPy, pandas, matplotlib, IPython, SciPy), installation on Windows, OS X and Linux, Python 2 and Python 3 notes, IDEs, import conventions and jargon.
- Chapter 2. Introductory Examples (p. 17): Three end-to-end wrangles: 1.usa.gov bit.ly click data (counting time zones in pure Python, then in pandas), the MovieLens 1M ratings data (pivots, rating disagreement by gender), and US Baby Names 1880-2010 (naming trends, diversity, last-letter revolution).
- Chapter 3. IPython (p. 45): Tab completion, introspection, %run, clipboard execution, magic commands, command history, shell integration, the interactive debugger, %time/%timeit timing, %prun profiling, line-by-line profiling, the IPython HTML Notebook, and code design tips.
- Chapter 4. NumPy Basics (p. 79): The ndarray, dtypes, array-scalar operations, indexing and slicing, boolean and fancy indexing, transposition, universal functions, conditional logic as array operations, math and stats methods, sorting, set logic, file IO, linear algebra, random number generation, and a random walks example including simulating many walks at once.
- Chapter 5. Getting Started with pandas (p. 111): Series, DataFrame and Index objects, reindexing, dropping, selection and filtering, arithmetic with alignment, function application, sorting and ranking, duplicate index labels, descriptive statistics, correlation and covariance, value counts, missing data handling, hierarchical indexing, and (obsolete) Panel data.
- Chapter 6. Data Loading, Storage, and File Formats (p. 155): read_csv and text parsing in chunks, writing text, the csv module, JSON, XML and HTML scraping, binary formats, HDF5, Excel, web APIs, SQL databases, and MongoDB.
- Chapter 7. Data Wrangling (p. 177): Database-style merges, merging on index, concatenation, combine_first for overlapping data, reshaping with hierarchical indexes, pivoting long to wide, duplicates, mapping and replacing values, renaming, discretization and binning, outlier filtering, permutation and sampling, dummy variables, string methods and regular expressions, and a USDA Food Database example.
- Chapter 8. Plotting and Visualization (p. 219): The matplotlib API, figures and subplots, colors and markers, ticks, labels and legends, annotations, saving figures, pandas plotting (line, bar, histogram, density, scatter), a Haiti earthquake mapping example, and the 2012 visualization ecosystem (Chaco, mayavi).
- Chapter 9. Data Aggregation and Group Operations (p. 251): GroupBy mechanics, iterating groups, grouping by dicts, Series, functions and index levels, aggregation including multiple functions at once, group transforms, the general apply (split-apply-combine), quantile and bucket analysis, worked examples (group-specific missing value fills, group weighted average and correlation, group-wise linear regression), pivot tables and crosstabs, and a full 2012 Federal Election Commission donations analysis.
- Chapter 10. Time Series (p. 289): datetime types and string conversion, time series indexing and duplicate indexes, date ranges, frequencies and date offsets, shifting (leading and lagging), time zone localization and conversion, Periods and period arithmetic, resampling (downsampling, upsampling, interpolation, with Periods), time series plotting, and moving window functions (rolling, exponentially weighted, binary windows, user-defined windows), closing with performance and memory notes.
- Chapter 11. Financial and Economic Data Applications (p. 329): Time series and cross-section alignment, mixing frequencies, as-of selection, splicing data sources, return indexes and cumulative returns, group transforms, group factor exposures, decile and quartile analysis, signal frontier analysis, futures contract rolling, and rolling correlation and linear regression.
- Chapter 12. Advanced NumPy (p. 353): ndarray internals and the dtype hierarchy, C vs Fortran order, tile and repeat, take and put, broadcasting in depth, ufunc instance methods and custom ufuncs, structured and record arrays, indirect sorts (argsort, lexsort), searchsorted, the (now removed) matrix class, memory-mapped files, HDF5 storage, and performance tips including contiguous memory, Cython and f2py.
- Appendix. Python Language Essentials (p. 385): The Python 2 language reference of the era (semantics, types, control flow, functions, and idioms), included because the book assumes readers new to Python.

## Full-depth extraction

### What still transfers: the pandas model

- The durable core of this book is not syntax, it is a data model: labeled axes (Index), alignment on labels during arithmetic, and missing data as a first-class state (NaN semantics, automatic exclusion in statistics). That model survived every later pandas release unchanged in spirit.
- The name itself is glossed in Chapter 1: pandas derives from panel data, the econometrics term for multidimensional structured data sets, and from Python data analysis.
- TRANSFER: Alignment-on-labels is the correctness backbone for joining usage, injury, matchup, and market tables in the GSE engine: join on (game_id, team, player) labels and let mismatches surface as NaN, never join positionally. IMPLEMENTATION: Treat any positional merge in engine code as a defect; require key-based merges with an explicit NaN audit afterward.

### GroupBy: split-apply-combine (Chapter 9)

- The book credits Hadley Wickham with the term split-apply-combine and defines the three stages exactly: split the object into groups by keys, apply a function per group, combine results into a new object (Chapter 9, GroupBy Mechanics).
- Aggregation vs transformation is distinguished operationally: aggregations reduce each group to a scalar per column; transforms return group-shaped output (for example filling missing values with group-specific values, pp. 270-271); apply is the general escape hatch (p. 266).
- Worked analyses kept in full: quantile and bucket analysis (p. 268), group weighted average and correlation (p. 273), group-wise linear regression (p. 274), and the FEC 2012 donations study, which buckets donation amounts and aggregates by occupation, employer, and state (pp. 278-285).
- TRANSFER: This is the weekly-cycle computation pattern: split by matchup, apply a rating or form function, combine into the slate table; bucket analysis is prop-tier and decile analysis. IMPLEMENTATION: Prefer built-in aggregations and transforms over apply for speed and auditability; reserve apply for genuinely custom per-group models such as group-wise regression.

### Time series machinery (Chapters 10 and 11)

- Frequencies and offsets are a typed algebra (business days, weeks, quarters), shifting implements leading and lagging explicitly, and resampling separates downsampling (aggregate) from upsampling (interpolate) (pp. 297-318).
- Moving windows are presented in their 2012 functional form: pd.rolling_mean(close_px.AAPL, 250) draws a 250-day moving average of Apple prices, and pd.rolling_std(..., 250, min_periods=10) shows the min_periods contract, with early values NaN until 10 observations exist (printed values include 0.077496, 0.074760, 0.112368 for January 2003 dates) (pp. 320-322). The functions are obsolete as spelled; the semantics (window, min_periods, NaN warmup) are identical in the modern .rolling() API.
- Chapter 11 is the most sports-transferable chapter in the book despite its finance framing: as-of selection (use the latest value known at a time, p. 334), splicing sources with different histories (p. 336), cumulative return indexes (p. 338), group factor exposures (p. 342), decile/quartile analysis (p. 343), and rolling correlation and regression (p. 350).
- TRANSFER: As-of selection is the anti-leakage rule for sports data: a pregame feature may only use information published before kickoff, joined as-of, never the final box score. Rolling windows are form and pace features; decile analysis is player-tier construction. IMPLEMENTATION: Implement every pregame feature table with an as-of timestamp join and a leakage test that fails if any feature timestamp is at or after game start.

### Wrangling patterns (Chapters 2, 6, 7)

- The three Chapter 2 examples are complete miniature pipelines: the bit.ly data counts time zones first in pure Python dicts, then in a few pandas lines, making the verbosity gap the argument; MovieLens 1M (ratings plus user demographics plus movie metadata from GroupLens) is pivoted to measure rating disagreement; Baby Names 1880-2010 tracks the rise in name diversity and the revolution in last letters of boys names.
- IO breadth: chunked text reading for files too large for memory (p. 160), HDF5 for fast binary frame storage (p. 171), SQL via a database connection (pp. 174-176), and JSON/web API ingestion (pp. 165, 173).
- Reshaping doctrine: long vs wide is a deliberate choice; stack/unstack move between hierarchical indexes and columns, pivot converts long records to a wide analysis table (pp. 189-193).
- TRANSFER: Chunked reading and HDF5-style columnar storage map to play-by-play and tracking data at slate scale. IMPLEMENTATION: Keep raw feeds in long form (one row per event), and generate wide matchup tables only as derived artifacts, so the reshape is reproducible.

### NumPy depth (Chapters 4 and 12)

- Chapter 12 goes below the API: ndarray memory layout, strides implied by C vs Fortran order, why contiguity decides speed, memory-mapped files for out-of-core arrays, and indirect sorting with argsort and lexsort for multi-key ordering without moving data (pp. 353-382).
- The random walks example vectorizes many simultaneous walks as a 2D array operation instead of a Python loop (pp. 108-110), the book's clearest simulation idiom.
- TRANSFER: Many-walks-at-once is the Monte Carlo pattern for game simulation: worlds as array axes, vectorized transitions, no per-world loop. IMPLEMENTATION: Lay out simulations as (worlds, games, players) arrays with contiguous memory on the reduction axis; use lexsort-style indirect ordering for lineup ranking.

### What is obsolete: flag list (do not copy from this book)

- Panel: the 3D Panel object (Chapter 5, p. 152) was deprecated and then removed from pandas; modern code uses MultiIndex DataFrames or xarray.
- .ix indexing: the hybrid label/position .ix indexer taught in this edition was removed in pandas 1.0; use .loc and .iloc.
- Top-level rolling functions: pd.rolling_mean, pd.rolling_std and pd.rolling_* helpers were removed; use Series/DataFrame .rolling(window).mean() and .ewm().
- Python 2 idioms throughout: print statements, xrange (indexed at p. 404-405), unicode as a distinct type, and the Appendix language reference describe Python 2, not Python 3.
- Library archaeology: the IPython HTML Notebook (pre-Jupyter naming), pylab mode, Chaco and mayavi as the visualization future, and the NumPy matrix class (Chapter 12) are all dead ends.
- Era data plumbing: MongoDB storage examples and 2012-era web scraping patterns predate modern APIs, authentication, and file formats (no parquet, no arrow).

## Honest scope

- This edition cannot serve as an API reference for any current code. Its value is conceptual and historical: it is the primary source for why pandas works the way it does, written by the library's creator while the design was fresh.
- The needed edition remains the 3rd edition (2022, Python 3 and modern pandas); the 2nd edition (2017) would already fix most of the flag list above. Acquiring either is still open; this dossier does not close that need.
- Statistics in the book are descriptive (means, correlations, regressions as computations). There is no inference framework, no machine learning beyond a pointer, no causal method, and no treatment of probability calibration.
- All datasets are 2012 public teaching sets (bit.ly clicks, MovieLens 1M, baby names, FEC 2012, USDA foods, Apple prices). Finance in Chapter 11 is equity time series, not wagering; every sports transfer above is our mapping, not the author's claim.
- Code as printed will frequently fail on a modern stack for the reasons in the flag list; read it as pseudocode with exact semantics, then translate.
