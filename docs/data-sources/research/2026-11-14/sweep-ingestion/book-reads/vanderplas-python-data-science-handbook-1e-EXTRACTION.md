# Extraction: Jake VanderPlas, Python Data Science Handbook, 1st edition

## Bibliographic identity

- Author: Jake VanderPlas (single author; University of Washington research director per About the Author).
- Title: Python Data Science Handbook: Essential Tools for Working with Data.
- Publisher: O'Reilly Media, Inc., Sebastopol, CA.
- Copyright page (verified in text): Copyright 2017 Jake VanderPlas; December 2016: First Edition; Revision History for the First Edition, 2016-11-17: First Release.
- ISBN from copyright page: 978-1-491-91205-8 (errata URL carries isbn=9781491912058).
- PDF pages: 548 (per intake record). Text extraction: 999,752 chars per intake record; local file measures 994,317 chars by Python len (difference is extraction counting convention, not missing content).
- Completeness verdict: COMPLETE 1st edition. Full text runs from Preface (p. xi) through all 5 chapters, the In Depth sections of Chapter 5, Index (to p. 529), About the Author and Colophon. This is the 1st edition (2016), NOT the 2023 2nd edition. It closes the earlier TOC-only-sample gap only at 1e: any claim needing 2e content (newer library APIs, revised chapters) is still open.
- Staleness marker inside the text itself: code imports train_test_split from sklearn.cross_validation, the pre-0.18 scikit-learn layout, and the Seattle bicycle example is dated as of summer 2016.

## Chapter map

- Preface (p. xi): Data science defined via Drew Conway's September 2010 Venn diagram (statistics, computer science, domain expertise); audience is technically minded readers who want Python as a data tool.
- Chapter 1. IPython: Beyond Normal Python (p. 1): Shell vs Jupyter Notebook, ? and ?? help, tab completion, magic commands (%paste, %run, %timeit, %lsmagic), In/Out history, shell commands from IPython, %xmode and debugging, profiling with %prun, %lprun, %memit, %mprun.
- Chapter 2. Introduction to NumPy (p. 33): Python object overhead vs fixed-type arrays, dtypes, indexing, slicing, reshaping, concatenation, ufuncs, aggregations, broadcasting rules, comparisons and masks, fancy indexing, partial sorts and a k-nearest neighbors example, structured and record arrays.
- Chapter 3. Data Manipulation with Pandas (p. 97): Series, DataFrame and Index objects, selection (.loc/.iloc style access of the era), ufunc index preservation and alignment, missing data, MultiIndex, concat, merge and join (relational algebra, join categories), groupby split-apply-combine, pivot tables, vectorized strings, time series (frequencies, offsets, resampling, shifting, windowing), Seattle Fremont Bridge bicycle counts example, high-performance eval() and query().
- Chapter 4. Visualization with Matplotlib (p. 217): Two interfaces (MATLAB-style and object-oriented), line and scatter plots, errorbars, density and contour plots, histograms, legends, colorbars, subplots and GridSpec, text and annotation, ticks, rcParams and stylesheets, 3D plotting, Basemap geographic plots, Seaborn including a marathon finishing times example.
- Chapter 5. Machine Learning (p. 331): What machine learning is, supervised vs unsupervised, scikit-learn data representation and the Estimator API, handwritten digits exploration, hyperparameters and model validation (holdout, cross-validation, learning curves, grid search), feature engineering (categorical, text, image, derived features, imputation, pipelines), then eight In Depth studies: Naive Bayes (p. 382), Linear Regression with basis functions and regularization plus a bicycle traffic prediction example (p. 390), Support Vector Machines with a face recognition example (p. 405), Decision Trees and Random Forests (p. 421), Principal Component Analysis with eigenfaces (p. 433), Manifold Learning (MDS, LLE, Isomap) (p. 445), k-Means Clustering via expectation-maximization (p. 462), Gaussian Mixture Models (p. 476), Kernel Density Estimation (p. 491), and a capstone face detection pipeline using HOG features (p. 506).

## Full-depth extraction

### The stack thesis

- The book's organizing claim: one Python stack (IPython, NumPy, pandas, Matplotlib, scikit-learn) covers the full path from interactive exploration to fitted models. Each chapter is one layer and later chapters assume the earlier layers verbatim.
- TRANSFER: This is exactly the GSE engine shape: ingest (pandas) to arrays (NumPy) to features to estimators, with visualization as the audit surface. IMPLEMENTATION: Keep the layer boundaries; a signal that cannot be shown as a DataFrame, an array operation, and a plot is not yet wired.

### NumPy core (Chapter 2)

- Core method: replace Python loops with vectorized ufuncs; the text motivates this with the slowness of loops (p. 50) and then catalogs arithmetic, comparison, and aggregation ufuncs, including reduce, accumulate, and outer products (pp. 56-58).
- Broadcasting: the three rules are stated explicitly (pad size-1 dimensions, stretch size-1 axes, error otherwise) and then used for centering arrays and building 2D functions from 1D inputs (pp. 63-69).
- Worked pattern: boolean masks from comparison ufuncs count events (the Counting Rainy Days example, p. 70), fancy indexing selects and mutates subsets, and np.partition gives a k-nearest neighbors demo without a full sort (pp. 85-91).
- Structured arrays and RecordArrays carry heterogeneous typed records in one buffer (pp. 92-96).
- TRANSFER: Broadcasting and masking are the simulation kernel idiom: one matchup matrix broadcast against a slate vector replaces per-game loops in a 10,000-world Monte Carlo. IMPLEMENTATION: Prefer partition over sort when only top-k lineups or top-k props are needed; prefer masks over row loops for prop filtering.

### Pandas core (Chapter 3)

- Index alignment is the signature behavior: ufuncs preserve indexes and align on labels across Series and DataFrames, so misaligned joins fail loudly instead of silently misaligning (pp. 115-118).
- GroupBy is presented in Hadley Wickham's split-apply-combine framing (the index credits Wickham, p. 161 area): split by keys, apply aggregation or transformation, combine. Pivot tables are then shown as grouped aggregation reshaped, first by hand and then with pivot_table syntax, with a birthrate example (pp. 170-176).
- Merge taxonomy: one-to-one, many-to-one, and many-to-many joins, with explicit merge-key specification, set arithmetic, and suffixes for overlapping columns; the worked example joins US states population, area, and abbreviation tables (pp. 146-157).
- Time series machinery: DatetimeIndex, frequencies and offsets, resampling, shifting, and rolling/expanding windows (pp. 188-201). The Fremont Bridge example loads hourly counts with pd.read_csv(..., index_col='Date', parse_dates=True); the first rows (2012-10-03) show West sidewalk counts 4.0, 4.0, 1.0, 2.0, 6.0 and East counts 9.0, 6.0, 1.0 for the first hours, then builds a Total column with data.eval('West + East') (p. 202 ff.).
- Performance escape hatch: pandas.eval(), DataFrame.eval(), and DataFrame.query() compile compound expressions to avoid temporary arrays; the text is explicit about when they pay off (large arrays, compound expressions) and when they do not (pp. 208-215).
- TRANSFER: Split-apply-combine is the per-game, per-team, per-player aggregation pattern for usage, health, and matchup layers; resample/shift is the rest-days, lookahead, and rolling-form feature pattern. IMPLEMENTATION: Build every weekly-cycle layer as a groupby with named keys (game, team, player, week) so layers compose; use eval/query only on the large play-by-play frames, not as a default style.

### Visualization (Chapter 4)

- Method: prefer the object-oriented interface (fig, ax) for anything composed; use stylesheets and rcParams for house style instead of per-plot hand tuning (pp. 282-289).
- Error visualization is first-class: basic errorbars and continuous error bands (pp. 237-240), plus density and contour plots for 2D distributions (pp. 241-244) and 2D histograms (pp. 247-249).
- TRANSFER: Calibration and simulation output need error bands and densities, not point-estimate line charts. IMPLEMENTATION: Any published distribution chart should carry a band or a density; a bare line implies a certainty the engine does not have.

### Machine learning (Chapter 5)

- Estimator API contract: choose the class, instantiate, fit(X, y), predict(X_new); the same four steps hold for transformers with fit/transform. The Iris walkthrough with GaussianNB and train_test_split (from sklearn.cross_validation, random_state=1) reports accuracy_score 0.97368421052631582, glossed in text as topping 97 percent (p. 351).
- Validation doctrine, with numbers: a single 50/50 holdout of a nearest-neighbor classifier on Iris (train_size=0.5, random_state=0) scores 0.90666666666666662, glossed as about 90 percent, and the text uses the gap between that and in-sample scores to motivate cross-validation, learning curves, and grid search (pp. 359-375).
- Naive Bayes: Gaussian (per-feature Gaussian likelihoods) and Multinomial (count features) variants, with an explicit when-to-use discussion favoring high-dimensional sparse counts (pp. 382-389).
- Linear models: basis function regression (polynomial and Gaussian bases) turns linear regression into a curve fitter; Ridge and Lasso regularization follow, then a bicycle traffic prediction example that combines calendar features with the Fremont counts (pp. 390-404).
- SVM: margin maximization, soft margins, and kernel SVM (RBF) for nonlinear boundaries; the face recognition example runs SVM on the Labeled Faces in the Wild data after PCA compression (pp. 405-420).
- Trees and forests: decision trees, then random forests as bagged ensembles of deep trees, used for both classification and regression, with a digits classification example (pp. 421-432).
- PCA: projection onto principal components as dimensionality reduction, denoising, and visualization; the eigenfaces example reuses Labeled Faces in the Wild with fetch_lfw_people(min_faces_per_person=60) (pp. 433-445).
- Manifold learning: MDS, locally linear embedding, and Isomap for nonlinear structure, with an Isomap-on-faces example and a digits structure visualization; the text is candid that these methods are slow and parameter-sensitive (pp. 445-461).
- Clustering and density: k-means presented as expectation-maximization (pp. 462-475), Gaussian mixture models as its soft probabilistic generalization and as a density estimator that can generate new samples (pp. 476-490), and kernel density estimation with bandwidth and kernel choice, ending in a Not-So-Naive Bayes classifier built from per-class KDEs (pp. 491-505).
- Capstone: a face detection pipeline using histogram of oriented gradients (HOG) features plus a classifier, with an explicit caveats section (pp. 506-513).
- TRANSFER: The validation chapter is the direct ancestor of GSE calibration discipline: holdout honesty, cross-validation over single splits, learning curves to separate bias from variance. KDE and GMM are the distribution engines for prop simulation (a player's outcome distribution, not a point projection). IMPLEMENTATION: Score every prop model on held-out data only; represent player outcomes as fitted densities (KDE or GMM) sampled by the simulator, never as single numbers with a hand-set spread.

## Honest scope

- Edition limit: this is the 2016 1st edition. It predates the modern scikit-learn module layout (sklearn.model_selection), modern pandas (no .loc/.iloc discipline as now taught, no nullable dtypes, no pyarrow), and the entire post-2016 ecosystem (no Plotly/Altair depth, no Dask, no deep learning beyond a mention). Do not cite it for current API signatures.
- It is a tools handbook, not a statistics text: probability, inference, and experimental design are used, not derived. There is no causal inference, no Bayesian inference machinery, and no time-series modeling beyond pandas resampling and windowing.
- Machine learning coverage is classical scikit-learn only: no gradient boosting library treatment, no neural network training, no NLP beyond bag-of-words style text features.
- Examples are teaching datasets (Iris, digits, faces, bicycle counts, presidents, planets). Nothing in the book addresses sports data, betting markets, leakage from future information in time-ordered data, or calibration of probabilities as a product requirement; those transfers above are our mapping, not the book's claims.
