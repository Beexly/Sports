# Garrett Book Drop Extraction & Verification Dossier (2026-11-29)

- **Manifest:** `data/mind/needed_books_acquisition_manifest_2026_11_29.json`
- **Trainer JSONL Feed:** `data/mind/feeds/books_needed_gap_closure_2026_11_29.jsonl` (61 verified texts)
- **Remote URLs Attempted / Verified PDF / Failed:** `31` / `25` / `6`
- **Local Downloads PDFs Verified:** `36` / `36` (unique SHA-256 total across both sets: `60`)

## 1. Remote Book URL Verification & Page-Cited Hits

| Key | Title | Status | Pages | Chars | Verified Hits (Page #) |
|---|---|---|---:|---:|---|
| `pearl_causality_2e` | Causality: Models, Reasoning, and Inference (2nd ed.) | `FETCH_FAILED` | 0 | 0 | URLError: <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unabl |
| `montgomery_doe_8e` | Design and Analysis of Experiments (8th ed.) | `VERIFIED_PDF` | 757 | 1817924 | factorial@p.5; blocking@p.12; ANOVA@p.85; response surface@p.5 |
| `montgomery_sqc` | Introduction to Statistical Quality Control | `VERIFIED_PDF` | 754 | 2000260 | CUSUM@p.14; EWMA@p.14; Shewhart@p.5; ARL@p.10 |
| `casella_berger_2e` | Statistical Inference (2nd ed.) | `PDF_LOW_TEXT` | 686 | 0 | -- |
| `wasserman_all_of_stats` | All of Statistics: A Concise Course in Statistical Inference | `VERIFIED_PDF` | 458 | 586032 | bootstrap@p.3; Hoeffding@p.83; causal@p.13; nonparametric@p.3 |
| `peng_ding_causal_inference` | A First Course in Causal Inference (Tsinghua link served Peng Ding; Brumback NOT_ACQUIRED) | `VERIFIED_PDF` | 428 | 678365 | potential outcomes@p.5; standardization@p.8; propensity@p.8; instrumental@p.11 |
| `nelsen_copulas_2e` | An Introduction to Copulas (2nd ed.) | `VERIFIED_PDF` | 275 | 517372 | Sklar@p.6; Clayton@p.124; Gumbel@p.33; Archimedean@p.10 |
| `mckinney_pda_3e` | Python for Data Analysis (3rd ed.) | `VERIFIED_PDF` | 582 | 947525 | DataFrame@p.7; groupby@p.2; resampling@p.10; rolling@p.216 |
| `ramalho_fluent_python_2e` | Fluent Python (2nd ed.) | `FETCH_FAILED` | 0 | 0 | HTTP_403 |
| `kleppmann_ddia` | Designing Data-Intensive Applications | `VERIFIED_PDF` | 491 | 1146329 | watermark@p.477; event time@p.475; exactly-once@p.373; log@p.3 |
| `kimball_dwh_3e` | The Data Warehouse Toolkit (3rd ed.) | `VERIFIED_PDF` | 601 | 1411183 | star schema@p.11; slowly changing dimension@p.13; fact table@p.11; grain@p.12 |
| `kahneman_thinking_fast_slow` | Thinking, Fast and Slow | `FETCH_FAILED` | 0 | 0 | HTTP_404 |
| `tetlock_superforecasting` | Superforecasting: The Art and Science of Prediction | `VERIFIED_PDF` | 6 | 16154 | -- |
| `kahneman_noise` | Noise: A Flaw in Human Judgment | `VERIFIED_PDF` | 6 | 13572 | level noise@p.3; pattern noise@p.3; system noise@p.2; decision hygiene@p.5 |
| `husowitz_springer_nfl_ch22` | NFL Data Analytics and Predictions Using Machine Learning (Ch. 22) | `FETCH_FAILED` | 0 | 0 | NON_PDF_RESPONSE (text/html; charset=utf-8; first_bytes=b'<!DOCTYPE html>\n<html lang="en" ') |
| `cormen_clrs_4e` | Introduction to Algorithms (4th ed.) | `VERIFIED_PDF` | 2 | 2149 | -- |
| `wickham_r4ds_2e` | R for Data Science (2nd ed.) | `FETCH_FAILED` | 0 | 0 | -- |
| `shadish_ch1` | Experimental and Quasi-Experimental Designs (Ch. 1) | `VERIFIED_PDF` | 33 | 101237 | external validity@p.21; construct validity@p.21; selection@p.15 |
| `efron_bootstrap_notes` | Bootstrap Lecture Notes (Stats 200 Lecture 19) | `VERIFIED_PDF` | 31 | 12048 | bootstrap@p.1; percentile@p.24; standard error@p.3 |
| `coles_evt_notes` | Statistical Modeling of Extreme Values (Course Notes) | `VERIFIED_PDF` | 184 | 388509 | GEV@p.3; Generalized Pareto@p.5; POT@p.21; threshold@p.3 |
| `lopez_prado_afml_bonus` | Advances in Financial Machine Learning (Bonus) | `VERIFIED_PDF` | 218 | 143574 | purged@p.12; embargo@p.12; deflated Sharpe@p.12 |
| `vanderplas_pdsh_sample` | Python Data Science Handbook 2e (Sample) | `VERIFIED_PDF` | 15 | 29879 | NumPy@p.6; pandas@p.7; broadcasting@p.6; scikit-learn@p.11 |
| `reis_housley_summary` | Fundamentals of Data Engineering (Summary) | `VERIFIED_PDF` | 153 | 105806 | ingestion@p.3; storage@p.3; transformation@p.3; serving@p.6 |
| `whittaker_google_tests_ch3` | How Google Tests Software (Sample Ch. 3) | `VERIFIED_PDF` | 13 | 28339 | test plan@p.2; coverage@p.5; automation@p.1 |
| `tversky_kahneman_1974` | Judgment Under Uncertainty: Heuristics and Biases | `VERIFIED_PDF` | 9 | 65649 | representativeness@p.2; availability@p.5; anchoring@p.6; insensitivity to sample size@p.3 |
| `albert_handbook_preview` | Handbook of Statistical Methods and Analyses in Sports (Preview) | `VERIFIED_PDF` | 53 | 117642 | NFL@p.8; Bayes@p.19 |
| `miller_sports_analytics_sample` | Sports Analytics and Data Science (Sample) | `VERIFIED_PDF` | 46 | 67053 | regression@p.5; simulation@p.10; prediction@p.6; market@p.3 |
| `sage_2019_sports_econ_preview` | SAGE Handbook of Sports Economics 2019 (Preview) | `VERIFIED_PDF` | 62 | 202594 | competitive balance@p.7; attendance@p.7; salary cap@p.36; revenue@p.10 |
| `berri_schmidt_brook_nfl_econ` | Economics and the NFL / Krautmann & Berri (JSE 2007) | `VERIFIED_PDF` | 10 | 25042 | NFL@p.2; economics@p.1; revenue@p.2; attendance@p.2 |
| `arxiv_1806_07366` | arXiv:1806.07366 Sports Analytics / Betting Paper | `VERIFIED_PDF` | 19 | 56491 | probability@p.4 |
| `arxiv_1901_03717` | arXiv:1901.03717 Sports Prediction Paper | `VERIFIED_PDF` | 14 | 40389 | prediction@p.3 |

## 2. Local Downloads PDFs (36 Unique SHA-256 Resolved)

| Filename | PDF Meta / Opening Text Identity | Pages | Chars | Verified Term Hits |
|---|---|---:|---:|---|
| `[4] [Maria L. Rizzo][2019] Statistical Computing  with R, Second Edition.pdf` | Statistical Computing with R, Second Edition | 491 | 822921 | NFL@p.277; EPA@p.3; Markov@p.6; bootstrap@p.8 |
| `be38edbbfc79330a.pdf` | Cognitive Behavior Therapy, Second Edition: Basics and Beyond | 414 | 786115 | NFL@p.25; EPA@p.6; EWMA@p.398; causal@p.294 |
| `3250text.pdf` | 0321920287.pdf | 557 | 1234704 | NFL@p.9; EPA@p.3; Markov@p.308; bootstrap@p.6 |
| `Statistical_Thinking_in_Sports.pdf` | p.1: www.statistical-thinking-in-sports.com | 12 | 30634 | NFL@p.6; EPA@p.4; Markov@p.10; regression@p.4 |
| `StatsRefSample.pdf` | Statistical Analysis Handbook 2024 update | 101 | 276823 | NFL@p.26; EPA@p.4; Markov@p.6; bootstrap@p.10 |
| `Chen_SportsDataMining_Book 2010.pdf` | Chapter | 176 | 339538 | NFL@p.9; EPA@p.26; Markov@p.83; regression@p.36 |
| `Advanced-Engineering-Statistics.pdf` | ((     )) | 2 | 2491 | regression@p.1 |
| `Advance_Engineering_Statistics_Simulatio.pdf` | -- | 1 | 0 | -- |
| `Georgios Papageorgiou Dissertation Data Mining in Sports.pdf` | p.1: Data Mining in Sports: | 82 | 144800 | NFL@p.14; EPA@p.3; regression@p.11; Bayes@p.18 |
| `Engineering-Statistics-by-Dr.-Salah-R.-Al-Zaidee.pdf` | p.1: University of Baghdad | 329 | 522928 | NFL@p.8; EPA@p.1; regression@p.2; Bayes@p.185 |
| `Sports Performance Measurement and Analytics.pdf` | Sports Performance Measurement and Analytics | 321 | 660248 | NFL@p.10; EPA@p.3; Markov@p.191; bootstrap@p.202 |
| `Sports_performance_measurement_and_analy.pdf` | p.2: Sports Performance | 48 | 82114 | NFL@p.10; EPA@p.3; Markov@p.39; bootstrap@p.35 |
| `kvam-sokol-2004-teaching-statistics-with-sports-examples.pdf` | Teaching Statistics with Sports Examples | 14 | 39497 | NFL@p.7; EPA@p.6; Markov@p.12; regression@p.2 |
| `Henry_Stark_John_W_Woods_Probability_Statistics_and_Random_Processes.pdf` | 0132832984.pdf | 859 | 1534852 | EPA@p.3; Markov@p.6; Monte Carlo@p.786; regression@p.262 |
| `Douglas C. Montgomery, George C. Runger - Applied Statistics and Probability for Engineers-Wiley (2018).pdf` | Applied Statistics and Probability for Engineers, 7th Edition | 710 | 2008159 | EPA@p.4; Markov@p.579; bootstrap@p.16; CUSUM@p.483 |
| `2301.04001v1.pdf` | p.1: Big Ideas in Sports Analytics and Statistical Tools | 26 | 90886 | NFL@p.5; EPA@p.20; Markov@p.6; Monte Carlo@p.16 |
| `1667725285ino.pdf` | Introduction to Statistics and Data Analysis, 4th Edition | 953 | 3135587 | NFL@p.3; EPA@p.4; Monte Carlo@p.126; regression@p.13 |
| `Qualitative-Data-Analysis.pdf` | Qualitative Data Analysis: A Methods Sourcebook | 341 | 933472 | NFL@p.8; EPA@p.8; regression@p.33; causal@p.10 |
| `[Duncan_Cramer,_Dennis_Laurence_Howitt]_The_SAGE_D(BookFi.org).pdf` | Sage Dictionary of Statistics : a Practical Resource for Students in the Social Scien | 199 | 603407 | NFL@p.13; EPA@p.14; bootstrap@p.28; EWMA@p.64 |
| `sports-12-00037.pdf` | Sporting Mind: The Interplay of Physical Activity and Psychological Health | 41 | 195237 | NFL@p.2; EPA@p.1; regression@p.33 |
| `The_Sage_Encyclopedia_of_Qualitative_Research_Methods.pdf` | The Sage Encyclopedia of Qualitative Research Methods | 1043 | 4572013 | NFL@p.7; EPA@p.19; regression@p.143; causal@p.97 |
| `flick-2009-an-introduction-to-qualitative-research-full-book.pdf` | p.1: AN INTRODUCTION TO | 518 | 1236571 | NFL@p.26; EPA@p.42; causal@p.31 |
| `Discovering-Statistics-Using-IBM-SPSS-Statistics-Andy-Field-www.Cochrana.ir_.pdf` | Discovering Statistics Using IBM SPSS Statistics. Fifth Edition | 1375 | 2445744 | NFL@p.28; EPA@p.52; bootstrap@p.19; EWMA@p.715 |
| `content_analysis-kippendorf-book.pdf` | Content Analysis: An Introduction to Its Methodology | 422 | 1189715 | NFL@p.15; EPA@p.5; Markov@p.22; bootstrap@p.248 |
| `Rappleye,_Robert.pdf` | p.1: Modeling Win Probability in NFL Games | 55 | 65353 | NFL@p.1; EPA@p.1; regression@p.19 |
| `Field_2012_Discovering-Statistics-Using-R.pdf` | Discovering Statistics Using R | 993 | 2775393 | NFL@p.10; EPA@p.11; bootstrap@p.9; EWMA@p.141 |
| `f5087fa30778ccd742790526c0d6be83.pdf` | p.3: Probability & Statistics | 813 | 1890248 | EPA@p.6; Markov@p.732; CUSUM@p.16; Monte Carlo@p.732 |
| `gaitlab_ref_31_DATA_Analysis_(Routledge_Studies_in_Sports_Performance_Analysis)_Peter_O'Donoghue,_Lucy_Holmes-Data_Analysis_in_Sport-Routledge_2014.pdf` | Data Analysis in Sport | 279 | 495221 | NFL@p.24; EPA@p.13; regression@p.27; ANOVA@p.24 |
| `Dissertation.pdf` | p.1: Statistical Inference for Stochastic Process | 161 | 344502 | NFL@p.13; EPA@p.7; Markov@p.8; bootstrap@p.31 |
| `SieverdingStatisticalReasoning.pdf` | p.1: Statistical Reasoning in Sports | 3 | 7521 | EPA@p.1 |
| `Sports Statistics.pdf` | p.1: Last Updated 1/25/19 | 2 | 4004 | NFL@p.2; EPA@p.2; regression@p.1 |
| `9780133886436.pdf` | Sports Analytics and Data Science: Winning the Game with Methods and Models | 46 | 67053 | NFL@p.10; EPA@p.3; Markov@p.43; bootstrap@p.10 |
| `pdf-225606-149226.pdf` | p.1: HUMAN MOVEMENT (ISSN 1899-1955) | 16 | 75116 | NFL@p.2; EPA@p.1; bootstrap@p.6; regression@p.1 |
| `Exercises_in_Statistical_Reasoning.pdf` | Exercises in Statistical Reasoning | 44 | 102961 | EPA@p.2; Markov@p.8; bootstrap@p.10; Copula@p.10 |
| `preview-9781000050905_A39584939.pdf` | Analytic Methods in Sports; Using Mathematics and Statistics to Understand Data from  | 38 | 63900 | NFL@p.9; EPA@p.5; regression@p.10 |
| `preview-9781498737371_A30123636.pdf` | Handbook of Statistical Methods and Analyses in Sports | 53 | 117642 | NFL@p.8; EPA@p.3; Markov@p.3; Monte Carlo@p.3 |

## 3. Borrow-Only & Unlocated Items (Not Bypassed)

- `NOT_ACQUIRED_URL_SERVED_PENG_DING`: **Fundamentals of Causal Inference with R** (Babette A. Brumback) -- https://ymsc.tsinghua.edu.cn/__local/5/1A/19/014EDF42E74FA6D61812495C349_B2B285C0_9AB58F.pdf
- `BORROW_ACCOUNT_REQUIRED`: **Robust Statistics** (Hampel, Ronchetti, Rousseeuw & Stahel) -- https://archive.org/details/robuststatistics0000unse
- `BORROW_ACCOUNT_REQUIRED`: **Statistical Methods for Sports and Physical Education** (Verma) -- https://archive.org/details/statisticalmetho0000verm
- `UNLOCATED_OPEN_COPY`: **Statistical Reasoning in Sports (2nd ed.)** (Tabor & Williams) -- no open URL
- `UNLOCATED_OPEN_COPY`: **SAGE Handbook of Sports Economics (2012, Ch. 29)** (Berri, Schmidt & Brook) -- no open URL
