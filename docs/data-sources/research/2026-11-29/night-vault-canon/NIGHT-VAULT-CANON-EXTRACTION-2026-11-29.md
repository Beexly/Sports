# Night-Vault Lane C: Statistical Canon, Forecasting Verification, SPC/DOE, Causal & Copula Master Extraction & Gap-Closure Dossier

- **Date:** `2026-11-29`
- **Lane:** `Night-Vault Lane C (Drive Statistical Canon, Forecasting, SPC/DOE, Causal & Copula Books Extractor & Pre-Sim Kernel Builder)`
- **Machine-Readable Inventory:** `docs/data-sources/research/2026-11-29/night-vault-canon/manifest.json`
- **Wired Pre-Sim & OOS Kernel:** `intelligence/kernels/night_vault_statistical_canon_and_spc_doe.py`
- **Walk-Forward Calibration Artifact:** `data/calibration/night_vault_canon_spc_doe_calibration_2026_11_29.json` (`refit_cadence = "per_cycle_walk_forward"`)
- **Verification Test Suite:** `tests/test_night_vault_canon_spc_doe.py` (`9/9 passed`)

---

## 1. Executive Census & Byte-Verified Provenance

Every supplied Google Drive binary (`gdrive readonly download <ID>`) and every open direct HTTP PDF URL (`15s` timeout, zero CAPTCHA/anti-bot bypass attempts) was inspected at the byte, SHA-256, PDF page-tree, TOC, and first/last-page text levels before issuing any shelf-closure verdict:

1. **Garrett Google Drive Statistical & Methods Harvest:**
   - **42 / 42** supplied Drive IDs downloaded cleanly (`rc = 0`, `100%` valid `%PDF-` magic headers).
   - **37 unique SHA-256 binaries** totaling **15,766 unique PDF pages** after deduplicating **5 byte-identical SHA-256 pairs**:
     - `1W_RV0UXTA6zUiI-USeh7bCQwsTNt0niW` == `1Xszu44Z5q3b0WvGfVzhdp0iKQ2dBy6mh` (`f907b3fadbeb79e2...`, `862 pp.`, Armstrong 2001 *Principles of Forecasting*)
     - `1tPWood_Yl56FwF35d7l24wql-P4C2b_o` == `10EjE704fRX4ZEj1e38ul8ZJ8cMswY8-T` (`9123296581ef98d2...`, `9 pp.`, Siegert 2017 *Simplifying and generalising Murphy's Brier score decomposition*)
     - `14q9qKDWXhl7WHF73SYSJ4EQKDK-lH1vi` == `1A4u6vVPL-jPt9tVCsYmxMeCtt-RH-c4z` (`9e118d510131f24a...`, `364 pp.`, Suthaharan 2016 *Machine Learning Models and Algorithms for Big Data Classification*)
     - `1WP_jQRwqm1ZdUQm960bOGtM75eZJWhLP` == `1DrLidbEWXSyqHo8UqWlSA0a3FRnExfs-` (`6bb50f7d32e451fd...`, `341 pp.`, Miles, Huberman & Saldana 2014 *Qualitative Data Analysis*, 3rd Ed.)
     - `19rm8pf0uG4ZSoaNd9AoawneFo5MiHci2` == `126KCpCoc26FWx3XRRkHfULt4OelX7hMi` (`35834c4dfd5c4b18...`, `199 pp.`, Cramer & Howitt 2004 *The SAGE Dictionary of Statistics*)
2. **Garrett Open Direct Canon PDF URLs (10 Primary Targets):**
   - **9 / 10** returned `HTTP 200` valid `%PDF-` documents totaling **4,060 pages** (including full textbooks for Pearl *Causality* 2e `487 pp.`, Montgomery *Design and Analysis of Experiments* 8e `757 pp.`, Montgomery *Introduction to Statistical Quality Control* 6e `754 pp.`, Casella & Berger *Statistical Inference* 2e `686 pp.`, Wasserman *All of Statistics* `458 pp.`, Peng Ding *A First Course in Causal Inference* `428 pp.`, Nelsen *An Introduction to Copulas* 2e `275 pp.`, Smith & Weissman *Extreme Values* `184 pp.`, and Stanford STATS 200 Bootstrap Lecture 19 `31 pp.`).
   - **1 / 10** (`https://wwwehde.com/wp-content/uploads/2022/09/Shadish-Cook-and-Campbell-Ch-1.pdf`) timed out (`HTTP 000` within `15s`) and is recorded honestly in `manifest.json` as `UNREACHABLE_TIMEOUT_HTTP_000`.
3. **Supplementary Open Direct URLs Checked (Systems, Judgment, & Gneiting-Raftery JASA):**
   - **Gneiting & Raftery (2007)** *Strictly Proper Scoring Rules, Prediction, and Estimation* (`JASA 102:359-378`, UW Raftery archive `HTTP 200`, `20 pp.`, `sha256: d31a0c5f0ae8fec1...`).
   - **Kleppmann (2017)** *Designing Data-Intensive Applications*, 1st Ed. (`HTTP 200`, `491 pp.`, `sha256: 35cbeb8cf400c390...`; complements Kleppmann 2016 *Making Sense of Stream Processing* on Drive).
   - **Kimball & Ross (2002)** *The Data Warehouse Toolkit*, 2nd Ed. (`HTTP 200`, `447 pp.`, `sha256: a2a5baa304fd42d1...`; 3rd Ed. URL timed out `HTTP 000`).
   - **Kahneman (2011)** *Thinking, Fast and Slow* (`HTTP 200`, `533 pp.`, `sha256: 0bb8c54da13e3b4f...`, plus `62 pp.` Penguin sample).
   - **Tetlock & Gardner (2015)** *Superforecasting: The Art and Science of Prediction* (`HTTP 200`, `224 pp.`, `sha256: 7f292049680982bb...`).
   - **Kahneman, Sibony & Sunstein (2021)** *Noise*: only 3-page Aldous Berkeley review and 6-page summary exist openly (`STILL_OPEN_FULL_BOOK_NEEDED`).

---

## 2. Wave-4 Empty Shelves & `NEEDED-BOOKS-UPDATED-2026-11-29.md` Gap-Closure Matrix

| Wave-4 Shelf / Domain | `NEEDED-BOOKS` Item(s) | Prior Status | New Verified Status (2026-11-29) | Exact Anchor Volumes & Forensic Notes |
|---|---|---|---|---|
| **Statistical Engineering: DOE & SPC** | `#4` Montgomery *DOE*, `#5` Montgomery *SQC* | `OPEN` (Empty Wave-4 Shelf) | **`#4` CLOSED; `#5` MATH WIRED (Open on Motif V2)** | Montgomery (2012) *Design and Analysis of Experiments* 8e (`757 pp.` KSU `.edu` archive) + Montgomery & Runger (2018) *Applied Statistics and Probability for Engineers* 7e (`710 pp.` Drive). Montgomery *SQC* 6e (`754 pp.`) is wired in `night_vault_statistical_canon_and_spc_doe.py` (`ARL_0 = 465.21` CUSUM + exact EWMA), while `#5` stays `OPEN` on Motif's `NEEDED-BOOKS-UPDATED-2026-11-29.md` V2 because only a non-institutional mirror exists. |
| **Causal Inference & Inter-Source Reliability** | `#3` Pearl *Causality* 2e, `#2` Brumback *FCI*, `#1` Shadish-Cook-Campbell | `#3` Preview only; `#2` Slides 1-2; `#1` `OPEN` | **`#3` CLOSED; Peng Ding 428pp Acquired (`#2` Brumback Body Unacquired); `#1` OPEN** | Pearl (2009) *Causality* 2e (`487 pp.` UvA ILLC archive) **CLOSES `#3`**. **Peng Ding (2023) *A First Course in Causal Inference*** (`428 pp.` Tsinghua `.edu` / `arXiv:2305.18793v1`) is the acquired complete causal text; Brumback's (2021) book body remains unacquired (`#2` holds Modules 1-2 slides only). `#1` Shadish-Cook-Campbell stays `OPEN` (`wwwehde.com` timeout). |
| **Copulas & Nonlinear Dependence** | `#10` Nelsen *Introduction to Copulas* 2e | `OPEN` (Empty Wave-4 Shelf) | **CLOSED_COMPLETE (Full Delivery 23 #2 Suite Wired)** | Nelsen (2006) *An Introduction to Copulas* 2e (`275 pp.` INRIA archive) **CLOSES `#10`** with full `tau`-inversion, Daniels/Durbin-Stuart bounds, Example 5.23 (`4.5.3`) dual-tail `(a, b)`, Deheuvels `C_n`, Makarov sum bounds, Darsow star product, and Kimberling multi-leg compatibility gate; paired with Rizzo (2019) 2e (`491 pp.` Drive). |
| **Extreme Value Theory (GEV / POT GPD)** | `#11` Coles *Extreme Values* | `OPEN` (Empty Wave-4 Shelf) | **CLOSED_MATH_SHELF (Author Disambiguated)** | UNC URL (`rls.sites.oasis.unc.edu`) serves **Richard L. Smith & Ishay Weissman (2023) *Extreme Values*** (`184 pp.` full UNC STOR 834 monograph covering GEV, POT Generalized Pareto, extremal index, and multivariate tail dependence). Stuart Coles (2001) Springer edition remains bibliographically distinct. |
| **Core Mathematical Statistics & Bootstrap** | `#6` Casella & Berger 2e, `#7` Wasserman *All of Statistics*, `#8` Efron & Tibshirani *Bootstrap* | `OPEN` | **CLOSED (`#6`, `#7` Full; `#8` Partial + Covered)** | Casella & Berger (2002) *Statistical Inference* 2e (`686 pp.` UW-Madison `.edu` image scan) **CLOSES `#6`**; Wasserman (2004) *All of Statistics* (`458 pp.`) **CLOSES `#7`**; Hogg, Tanis & Zimmerman 9e (`557 pp.` Drive) + Stark & Woods 4e (`859 pp.` Drive). `#8` holds Stanford STATS 200 Lec. 19 (`31 pp.`) while bootstrap/block-bootstrap theory is covered in Shalizi Chs. 6 & 23, Rizzo Chs. 8-9, and CASI (`CLOSED-01`). |
| **Python Data Manipulation & ML** | `#14` McKinney *Python for Data Analysis* (3e), `#15` VanderPlas *PDSH* (2e) | `OPEN` (Empty Wave-4 Shelf) | **1ST EDITIONS IN DRIVE (`3e` & `2e` Remain OPEN on Motif V2)** | Drive holds **1st Editions** only: McKinney (2012/2013 printing, `470 pp.`) and VanderPlas (2016, `548 pp.`), plus Bruce & Bruce (`562 pp.`), Raschka (`454 pp.`), and Shalev-Shwartz & Ben-David (`449 pp.`). Newer `3e` and `2e` editions remain `OPEN` on `NEEDED-BOOKS-UPDATED-2026-11-29.md` V2. |
| **Data Systems & Forecasting / Judgment** | `#18` Kleppmann *DDIA*, `#20` Kimball *DWT* 3e, `#22` Kahneman *TFAS*, `#23` Tetlock *Superforecasting*, `#25` *Noise*, `#31` Tabor & Williams | `OPEN` | **REMAIN OPEN ON MOTIF V2 (Non-Institutional Mirrors Only)** | Armstrong (2001) *Principles of Forecasting* (`862 pp.`) is owned on Drive. Kleppmann *DDIA* 1e (`491 pp.`), Kimball & Ross *DWT* 2e (`447 pp.`; `3e` URL timed out), Kahneman *TFAS* (`533 pp.` + `62 pp.` Penguin sample), and Tetlock *Superforecasting* (`224 pp.`) exist only on non-institutional mirrors and therefore remain `OPEN` on Motif's `NEEDED-BOOKS-UPDATED-2026-11-29.md` V2 alongside *Noise* (`#25`) and Tabor & Williams (`#31`). |

---

## 3. Forensic Disambiguations & Mandatory Sample Index Mining Audit

Strict adherence to Delivery 20's intake hygiene rules prevented **8 major bibliographic misclassifications** that would occur from filename-only cataloging:

1. **`proper.pdf` (`1WeH-vIEQ5pswUssmPbUtbagzySs5w5rC`, `26 pp.`) != Gneiting & Raftery (2007):**
   - Page 1 text proves `proper.pdf` is **Edgar C. Merkle & Ronald D. Flores (University of Missouri) - *"Forecaster evaluation as model comparison"*** (`26 pp.`), which frames proper scoring rule differences as Vuong (1989) non-nested likelihood-ratio statistics. To ensure zero gap on Gneiting & Raftery (2007), we also fetched and verified **Gneiting & Raftery (2007, JASA 102:359-378)** (`20 pp.`, `sha256: d31a0c5f0ae8fec1...`) directly from Raftery's University of Washington archive.
2. **`rbrier.pdf` (`1FD9t5RJt2E4Fe9CmrT8hihkcb-h2uskk`, `7 pp.`) & `revision2.pdf` (`1tPWood_Yl56FwF35d7l24wql-P4C2b_o`, `9 pp.`):**
   - `rbrier.pdf` is the **Stata Base Reference Manual `brier`** entry (`7 pp.`) detailing Yates, Sanders, and Murphy decompositions of the Brier probability score.
   - `revision2.pdf` (and exact duplicate `10EjE704fRX4ZEj1e38ul8ZJ8cMswY8-T`) is **Stefan Siegert (2017, Q. J. R. Meteorol. Soc.) - *"Simplifying and generalising Murphy's Brier score decomposition"*** (`9 pp.`), which establishes unbiased finite-sample / regression Brier decompositions alongside Ferro (2014) fair ensemble scoring.
3. **Opaque Textbook Filenames Identified (`3250text.pdf`, `Stat131aBook.pdf`, `M4-ML-theory-algorithms.pdf`, `machine learning and algo.pdf`):**
   - `1f3eWi1sbRivobjoeY36EroPckPrSV_el` (`3250text.pdf`, `557 pp.`) = **Hogg, Tanis & Zimmerman (2015), *Probability and Statistical Inference*, 9th Ed. (Pearson)**.
   - `1X4eUmT0hB4j2KIIKFjRMyssw7iPOJk6t` (`Stat131aBook.pdf`, `406 pp.`) = **Elizabeth Purdom (2023), *Statistical Methods for Data Science* (UC Berkeley Stat 131A book)**.
   - `1kgzeTOMNQSBQ5SEZEbmZaLyWcpKhQrS_` (`M4-ML-theory-algorithms.pdf`, `449 pp.`) = **Shalev-Shwartz & Ben-David (2014), *Understanding Machine Learning: From Theory to Algorithms* (CUP)**.
   - `14q9qKDWXhl7WHF73SYSJ4EQKDK-lH1vi` (`machine learning and algo.pdf`, `364 pp.`) = **Shan Suthaharan (2016), *Machine Learning Models and Algorithms for Big Data Classification* (Springer)**.
4. **Non-Book Fragments Quarantined Against Overclaim:**
   - `1SZ_qTfOgBe5TNkuzuwGAaBJ5ll93h2Ux` (`Advanced-Engineering-Statistics.pdf`) is a **2-page** Arabic university exam/course sheet.
   - `1lF2RdTNAMpONyGVl8sq8VkAuM42_x_qt` (`Advance_Engineering_Statistics_Simulatio.pdf`) is a **1-page** image flyer.
   - `1wwWEMoj8Iy5STPsKtbFusldRo4_Et-tP` (`SieverdingStatisticalReasoning.pdf`) is a **3-page** high-school syllabus (`Dubuque Schools`), NOT Tabor & Williams *Statistical Reasoning in Sports*.
   - `18W1tIfmFvxIaFQECtxLZxcSziojlZVEF` (`Statistics in python.pdf`, `19 pp.`) is a `Foxit Reader PDF Printer` vector-outlined tutorial (`1,679` vector paths on page 1, `0` font glyphs).
5. **URL Author Disambiguations (`brumback_fci` -> Peng Ding 2023; `coles_extreme_values` -> Smith & Weissman 2023):**
   - `ymsc.tsinghua.edu.cn/...9AB58F.pdf` (`428 pp.`) is **Peng Ding (2023), *A First Course in Causal Inference* (`arXiv:2305.18793v1` / CRC)**.
   - `rls.sites.oasis.unc.edu/s834-2023/ExtremeValues.pdf` (`184 pp.`) is **Richard L. Smith & Ishay Weissman (2023), *Extreme Values*** (UNC STOR 834 monograph, including sports record-value references in Bibliography `[215]`).
6. **Mandatory Sample Index Mining Rule Executed on `StatsRefSample.pdf` (`1PWdMVoXnxv_zadcj2RX-UeR39BOQtmjy`, `101 pp.`):**
   - Contains Chs. 1-2 (`pp. 11-101`) of Dr. Michael J. de Smith's *Statistical Analysis Handbook* (`2018-2024` update), plus the complete **18-chapter Table of Contents and Sec. 18.6 Tests Index (`pp. 4-10`, indexing through `p. 626`)**. Entry-by-entry mining identifies unacquired handbook sections covering Confounding (`Sec. 3.6, p. 125`), Runs & Markov Randomness Tests (`Secs. 8.4-8.6, pp. 247-258`), Gumbel & Extreme Value Distributions (`Sec. 10.2.8, p. 355`), Pareto Distribution (`Sec. 10.2.10, p. 363`), Friedman/Mood's Median Nonparametric ANOVA (`Sec. 15.4, pp. 487-488`), and Ridge/GLM Smoothing (`Secs. 16.2-16.5, pp. 501-520`) - all of which are now covered directly by our full-book acquisitions (Pearl, Montgomery, Nelsen, Smith & Weissman, Wasserman, Shalizi).

---

## 4. Complete 42-File Google Drive Inventory (SHA-256 Deduplicated)

| # | Drive ID | Pages | Bytes | SHA-256 (16-hex) | Verified Citation & Status |
|---:|---|---:|---:|---|---|
| 01 | `1cTxtsqxVNMGNidz8MV5VMhNJvMdwwaps` | 491 | 7,603,604 | `d683720f80a92367` | Rizzo (2019), *Statistical Computing with R*, 2nd Ed. (`FULL_BOOK`) |
| 02 | `1oHjSs1UKYbE-cUQr6NvHkSEteoJmz7fM` | 905 | 17,750,177 | `3c2de4acd57cd058` | Shalizi, *Advanced Data Analysis from an Elementary Point of View* (`FULL_BOOK`) |
| 03 | `1xmpfj2AcclurCHVUFq9mB-DHbaU5H2lH` | 710 | 20,942,387 | `0537063f938f5c70` | Montgomery & Runger (2018), *Applied Statistics and Probability for Engineers*, 7th Ed. (`FULL_BOOK`) |
| 04 | `1SZ_qTfOgBe5TNkuzuwGAaBJ5ll93h2Ux` | 2 | 135,407 | `feedecc36697494f` | Arabic Engineering Statistics 2-page sheet (`NON_BOOK_2PAGE_SHEET`) |
| 05 | `1lF2RdTNAMpONyGVl8sq8VkAuM42_x_qt` | 1 | 877,610 | `51958de9af9ba3c2` | 1-page scanned image sheet (`NON_BOOK_1PAGE_IMAGE`) |
| 06 | `1KsPATTUjEHdpmAE5VsobbOU5ncIhs5Oe` | 329 | 22,770,725 | `e64dbc27025ef3ff` | Al-Zaidee & Raoof (2018-2019), *Engineering Statistics* (`FULL_COURSE_BOOK`) |
| 07 | `1EqCKiWZIJfDFfocdYwt-RF2FshW4TnNw` | 859 | 8,621,683 | `ae1ea77dad5297c2` | Stark & Woods, *Probability, Statistics, and Random Processes for Engineers*, 4th Ed. (`FULL_BOOK`) |
| 08 | `1WeH-vIEQ5pswUssmPbUtbagzySs5w5rC` | 26 | 1,383,571 | `471b5a701443c882` | Merkle & Flores, *Forecaster Evaluation as Model Comparison* (`FULL_PAPER_26PP_DISAMBIGUATED`) |
| 09 | `1FD9t5RJt2E4Fe9CmrT8hihkcb-h2uskk` | 7 | 179,353 | `699f225b538fe052` | Stata Manual `brier` - Yates, Sanders, Murphy Brier Decompositions (`FULL_MANUAL_ENTRY_7PP`) |
| 10 | `1nOacZB2q4WdneoazcSIBojm4tBWSTHFW` | 247 | 2,653,109 | `72d29ea1bbbba07c` | Jolliffe & Stephenson eds. (2003), *Forecast Verification* (`FULL_BOOK`) |
| 11 | `1fxvUOVwJR4B7D0owTSDI8xcTUjzhp_9F` | 649 | 7,280,411 | `33920669a2ac386f` | Wilks (2006), *Statistical Methods in the Atmospheric Sciences*, 2nd Ed. (`FULL_BOOK`) |
| 12 | `1W_RV0UXTA6zUiI-USeh7bCQwsTNt0niW` | 862 | 13,182,742 | `f907b3fadbeb79e2` | Armstrong ed. (2001), *Principles of Forecasting* (`FULL_BOOK`) |
| 13 | `1Xszu44Z5q3b0WvGfVzhdp0iKQ2dBy6mh` | 862 | 13,182,742 | `f907b3fadbeb79e2` | Duplicate SHA-256 of `#12` (`DUPLICATE_FULL_BOOK`) |
| 14 | `1FhGpSqQQELvXsgkbdAgLVRI6JCidOQ9N` | 18 | 125,279 | `d5f0642ae6819874` | Armstrong (2001/2009), *Selecting Forecasting Methods* (`FULL_CHAPTER_18PP`) |
| 15 | `1tPWood_Yl56FwF35d7l24wql-P4C2b_o` | 9 | 326,630 | `9123296581ef98d2` | Siegert (2017), *Simplifying and generalising Murphy's Brier score decomposition* (`FULL_PAPER_9PP`) |
| 16 | `10EjE704fRX4ZEj1e38ul8ZJ8cMswY8-T` | 9 | 326,630 | `9123296581ef98d2` | Duplicate SHA-256 of `#15` (`DUPLICATE_FULL_PAPER`) |
| 17 | `1hNWTp5uxaY-E1tMhX93PHpooH7IzAkJ1` | 562 | 14,197,590 | `fb52ee7bcc41b02f` | Bruce & Bruce (2017), *Practical Statistics for Data Scientists*, 1st Ed. (`FULL_BOOK`) |
| 18 | `19RKePO7P2VfM4x-OBYYUeCd-F4yTLvh6` | 470 | 7,995,487 | `6cd52cc2c908a651` | McKinney (2013), *Python for Data Analysis*, 1st Ed. (`FULL_BOOK_1ST_ED`) |
| 19 | `12mh7zFuPTzG63WqARDxO-hAnGZGV920T` | 548 | 22,321,280 | `63a4997a643b8c04` | VanderPlas (2016), *Python Data Science Handbook*, 1st Ed. (`FULL_BOOK_1ST_ED`) |
| 20 | `1gf2_sCtbzUFl7rC04-hhu0AWowR8k86d` | 454 | 34,764,434 | `52145fd5dedfe923` | Raschka (2015), *Python Machine Learning*, 1st Ed. (`FULL_BOOK`) |
| 21 | `1yRv6e_otAgO26RIUIADa8Zf6ZSv9zc4w` | 12 | 888,732 | `39f9376dc4f92014` | Mark Graph (2017), *Cheat Sheet: The pandas DataFrame Object* (`CHEAT_SHEET_12PP`) |
| 22 | `1kgzeTOMNQSBQ5SEZEbmZaLyWcpKhQrS_` | 449 | 2,601,512 | `5ad0c69c922e72ab` | Shalev-Shwartz & Ben-David (2014), *Understanding Machine Learning* (`FULL_BOOK`) |
| 23 | `14q9qKDWXhl7WHF73SYSJ4EQKDK-lH1vi` | 364 | 9,759,554 | `9e118d510131f24a` | Suthaharan (2016), *ML Models and Algorithms for Big Data Classification* (`FULL_BOOK`) |
| 24 | `1A4u6vVPL-jPt9tVCsYmxMeCtt-RH-c4z` | 364 | 9,759,554 | `9e118d510131f24a` | Duplicate SHA-256 of `#23` (`DUPLICATE_FULL_BOOK`) |
| 25 | `18W1tIfmFvxIaFQECtxLZxcSziojlZVEF` | 19 | 5,271,424 | `e6fe5af5e959994a` | *Statistics in Python* vector-outlined notes (`VECTOR_OUTLINE_NOTES_19PP`) |
| 26 | `1WfkeZdz_bYnmVO176r0ZSA7BoNYzxVGY` | 288 | 2,029,554 | `266abffe61a8fd42` | Agrawal, Gans & Goldfarb (2018), *Prediction Machines* (`FULL_BOOK`) |
| 27 | `1X4eUmT0hB4j2KIIKFjRMyssw7iPOJk6t` | 406 | 18,847,624 | `5e965956596bd495` | Purdom (2023), *Statistical Methods for Data Science* (`FULL_COURSE_BOOK`) |
| 28 | `1f3eWi1sbRivobjoeY36EroPckPrSV_el` | 557 | 4,637,484 | `3681a093d5022c1b` | Hogg, Tanis & Zimmerman (2015), *Probability and Statistical Inference*, 9th Ed. (`FULL_BOOK`) |
| 29 | `1PWdMVoXnxv_zadcj2RX-UeR39BOQtmjy` | 101 | 1,678,782 | `3a44aa975bb94649` | de Smith (2018-2024), *Statistical Analysis Handbook* Sample (`SAMPLE_101PP_INDEX_MINED`) |
| 30 | `1aFqTa0lrMj4FwWlR4TSYWO4u8WTNu8RF` | 44 | 9,362,425 | `e1d27bf7ee8b7805` | Schwob, *Exercises in Statistical Reasoning* (`WORKBOOK_44PP`) |
| 31 | `1wwWEMoj8Iy5STPsKtbFusldRo4_Et-tP` | 3 | 136,058 | `e5951bf0e27e4b60` | Sieverding high-school syllabus (`SYLLABUS_3PP_NOT_TEXTBOOK`) |
| 32 | `199JZYsmRERy-4XaBz4TqvOv987R8mRKv` | 1117 | 10,055,330 | `5592d21d55a6083b` | Anderson, Sweeney & Williams, *Statistics for Business and Economics* (`FULL_BOOK`) |
| 33 | `1x7y2MLKK3jdM-z2wy8jPfue5vA96koLL` | 366 | 2,403,841 | `35424a6fc188b92e` | Caldwell (2010), *Statistics Unplugged*, 3rd Ed. (`FULL_BOOK`) |
| 34 | `1npwOS3omBGAtaMi_gj8qZxcK36-eb1Nv` | 993 | 21,572,402 | `f1dfb41ad5a68e23` | Field, Miles & Field (2012), *Discovering Statistics Using R* (`FULL_BOOK`) |
| 35 | `1S9uhrCVA0nYra6PUCb7n-iPM2Rv2QeD6` | 1375 | 62,768,148 | `6e4cc3d252c4445a` | Field, *Discovering Statistics Using IBM SPSS Statistics* (`FULL_BOOK`) |
| 36 | `1LLzp6hB9QrqhUSoc7FHhqwDiF6zX4S9j` | 422 | 12,053,043 | `868029a72f184742` | Krippendorff, *Content Analysis: An Introduction to Its Methodology* (`FULL_BOOK`) |
| 37 | `1WP_jQRwqm1ZdUQm960bOGtM75eZJWhLP` | 341 | 10,179,539 | `6bb50f7d32e451fd` | Miles, Huberman & Saldana (2014), *Qualitative Data Analysis*, 3rd Ed. (`FULL_BOOK`) |
| 38 | `1DrLidbEWXSyqHo8UqWlSA0a3FRnExfs-` | 341 | 10,179,539 | `6bb50f7d32e451fd` | Duplicate SHA-256 of `#37` (`DUPLICATE_FULL_BOOK`) |
| 39 | `1czMGCFTs3DGTQ8jdPj-9cpiqo1u7Eg9-` | 1043 | 18,890,376 | `ddc98a2394f4725a` | Given ed. (2008), *The SAGE Encyclopedia of Qualitative Research Methods* (`FULL_ENCYCLOPEDIA`) |
| 40 | `19rm8pf0uG4ZSoaNd9AoawneFo5MiHci2` | 199 | 1,170,576 | `35834c4dfd5c4b18` | Cramer & Howitt (2004), *The SAGE Dictionary of Statistics* (`FULL_DICTIONARY`) |
| 41 | `126KCpCoc26FWx3XRRkHfULt4OelX7hMi` | 199 | 1,170,576 | `35834c4dfd5c4b18` | Duplicate SHA-256 of `#40` (`DUPLICATE_FULL_DICTIONARY`) |
| 42 | `1F0J30N5KNTAmAdXWS6wpQK-FzvPzKV6b` | 518 | 8,557,682 | `00f83e8088fe16ef` | Flick (2009), *An Introduction to Qualitative Research*, 4th Ed. (`FULL_BOOK`) |

---

## 5. Mathematical Extractions & Real 2026 `nflverse` Walk-Forward Calibration

All seven canon families were implemented in clean-room vectorized NumPy/SciPy inside `intelligence/kernels/night_vault_statistical_canon_and_spc_doe.py` and calibrated walk-forward on real 2026 `nflverse` data (`26,246` plays, `150` W1-W10 games, `25,310` FTN-charted plays, `300` QB team-weeks, `213` QB-WR1 stack pairs), writing `data/calibration/night_vault_canon_spc_doe_calibration_2026_11_29.json`:

### 5.1 Montgomery Statistical Quality Control & Fractional Factorial DOE (`SQC 6e Ch. 9`, `DOE 8e Ch. 8`)
- **Tabular CUSUM (`PDF pp. 419-428`):** Two-sided recursions `C_t^+ = max(0, x_t - (mu_0 + K) + C_{t-1}^+)` and `C_t^- = max(0, (mu_0 - K) - x_t + C_{t-1}^-)` with reference `K = 0.5*sigma` and decision interval `H = 5.0*sigma`. Exact 110-state Brook-Evans Markov-chain `(I - R)^(-1) * 1` yields in-control **`ARL_0 = 465.21`** (Siegmund analytic `469.11`) and 1-sigma shift **`ARL_1 = 10.38`**.
  - *2026 NFL Weekly Calibration:* Weekly pre-sim Brier (`mu_0 = 0.2281` on W1-W4) stays clear of any upward degradation (`upper_alarm_indices = []`) and triggers a downward accuracy-improvement shift at Week 10 (`estimated_changepoint_index = 7` / Week 8, `post_shift_mean_estimate = 0.1713`). Weekly open-to-close total CLV (`in_control = true`) and weekly PBP loader play-count EWMA (`mu_0 = 174.30`, `in_control = true`) confirm clean feed stability.
- **EWMA Control Chart (`PDF pp. 433-441`):** `Z_t = lambda*x_t + (1 - lambda)*Z_{t-1}` (`lambda = 0.20, L = 2.962`) with exact finite-horizon limits `mu_0 +/- L*sigma*sqrt((lambda/(2-lambda))*(1 - (1-lambda)**(2*t)))`.
- **Fractional Factorial `2_IV^(8-4)` (16 runs) & 12-Run Plackett-Burman DOE (`PDF pp. 336-368`):** Minimum-aberration Resolution IV fold-over design (`orthogonality_max_abs_offdiag = 0.0`, all 15 defining words of length `>= 4`, `main_effects_clear_of_2way_interactions = true`) paired with Lenth's (1989) Pseudo Standard Error (`PSE = 0.0150`, `ME = 0.0387`, `SME = 0.0785`).
  - *2026 NFL Pre-Sim Screening:* Simultaneously isolates the three primary active game-total RMSE levers under `SME` - **`dome_roof_boost`** (`effect = -0.0985`, `t = 6.55`, `27.39%` SS), **`pass_epa_weight`** (`effect = -0.0967`, `t = 6.43`, `26.42%` SS), and **`empirical_bayes_retention`** (`effect = -0.0812`, `t = 5.39`, `18.60%` SS), plus **`rush_epa_weight`** (`t = 4.43`, active at individual `ME`) - while proving `extra_rest_slope` (`0.023%` SS), `wind_penalty_slope` (`0.721%` SS), and `no_huddle_pace_weight` (`0.768%` SS) are non-dominant second-order adjustments on totals.

### 5.2 Rizzo (2019) Energy Distance, `dCor`, & Ch. 6 Antithetic + Control Variate MC (`2e Chs. 6, 8, 10`)
- **Distance Correlation (`dCor`, Ch. 10 pp. 304-308):** Doubly centered Euclidean distance covariance `R_n^2(X, Y) in [0, 1]` (`R(X, Y) = 0 <=> X _|_ Y`) plus Szekely-Rizzo (2014) U-centered unbiased `dCor^2`.
  - *2026 NFL Audit:* On `air_yards` vs `yards_after_catch` (`n = 790` pass plays), `dCor = 0.3736` (`p = 0.005`) exceeds `|pearson_r| = 0.2520` by `+0.1216`. On signed `score_differential` vs `pass_oe^2` (`n = 1,286` plays), linear Pearson `r = -0.0266` misses the symmetric blowout/comeback regime shift that `dCor = 0.0902` (`p = 0.005`) detects cleanly.
- **Two-Sample Energy Statistic (`Ch. 10 pp. 298-303`):** `E_{n,m}(P_sim, P_real) = 21.89` (`p = 0.230` across `150` 2026 games), confirming zero statistically significant distributional mismatch on pre-sim totals.
- **Delivery 23 #3 - Antithetic + Control Variate MC (`compute_rizzo_antithetic_and_control_variate_mc`, Ch. 6 Secs. 6.2 & 6.4 pp. 157-171 + Ex. 8.8 p. 221):**
  - On `m = 5,000` total worlds (`2,500` antithetic pairs `(U_i, 1 - U_i)`) pricing 2026 NFL game-total alt-over payoff `max(0, T - 44.5)` with known mean `mu_f = 46.1533`:
    - `plain_mc_var = 0.017733` -> `antithetic_mc_var = 0.010715` (**`39.57%` reduction**),
    - `control_variate_mc_var = 0.002725` (**`84.63%` reduction** `= 100 * Corr(g, f)^2%`, `c_star = -0.6583`),
    - `combined_antithetic_cv_var = 0.000697` (**`96.07%` variance reduction**, `25.4x` effective world multiplier!),
    - Enforces Rizzo Ex. 8.8 guard `forbid_delete1_jackknife_on_quantiles = True` (`USE_BOOTSTRAP_OR_SMOOTH_BOOTSTRAP_NEVER_DELETE1_JACKKNIFE`).

### 5.3 Shalizi (`ADAfaEPoV`) Nonparametric Kernel Specification Test & Moving-Block Bootstrap (`Ch. 9 pp. 209-222`, `Ch. 23 pp. 546-548`)
- **Nonparametric Regression Specification Test:** Compares parametric GLM/OLS residuals against LOOCV Nadaraya-Watson kernel smoothing calibrated via Mammen two-point wild bootstrap or moving-block residual bootstrap.
  - *2026 NFL Audit:* Linear `air_yards -> cp` is **decisively rejected** (`p_spec = 0.005`, `n = 755`), proving curved nonparametric/logistic completion modeling is required; conversely, linear `spread_line -> home_margin` is **not rejected** (`p_spec = 0.280`, `n = 150`).
- **Overlapping Moving-Block Bootstrap:** On 2026 game Brier (`block_length = 8`), `se_moving_block = 0.01273` vs naive i.i.d. `0.01117` (`dependence_se_ratio = 1.1397`), capturing intra-week slate dependence.

### 5.4 Gneiting & Raftery (2007) + Wilks (2e) + Ferro (2014) / Siegert (`revision2.pdf`) CRPS & Fair Brier
- **CRPS:** Exact closed-form Gaussian CRPS (`6.8571` pts on 2026 margins) and exact `O(M log M)` order-statistic ensemble CRPS (`6.8535` empirical vs `6.7478` fair unbiased at `M = 64`, removing `+0.1056` pt finite-simulation penalty).
- **Fair Finite-Ensemble Debiased Brier & Murphy Identity:** `S_fair = BS - p_bar*(1 - p_bar)/(M - 1)` reduces raw 64-world Brier `0.212065` to unbiased **`0.208575`** (`-0.003491` finite-ensemble penalty), with exact Murphy + Siegert within-bin decomposition residual `0.0` (`REL = 0.00949`, `RES = 0.04861`, `UNC = 0.24929`, `BSS = +14.93%`).

### 5.5 Smith & Weissman POT Generalized Pareto (`GPD`) + Complete Nelsen (2006 2e) Delivery 23 #2 Copula Suite
- **Peaks-Over-Threshold GPD (`Smith & Weissman 2023 pp. 36, 53`):**
  - *2026 PBP Explosive Plays (`>= 20 yd`, `N_u = 1,055` / `12,573` positive gains):* **Heavy Pareto-Frechet right tail** (`xi = +0.0487`, `sigma_u = 10.67`, `p99 = 43.41 yd`, `p99.5 = 51.75 yd`).
  - *2026 WR/TE Weekly Receiving Yards (`N_u = 117` above `u = 83 yd`):* **Bounded Weibull game-clock ceiling** (`xi = -0.1591`, `sigma_u = 34.19`, `p99 = 152.29 yd` vs empirical `150.0 yd`, KS `p = 0.614`).
- **Delivery 23 #2 - Complete Nelsen (`An Introduction to Copulas`, 2e, 2006) Suite:**
  1. **`calibrate_nelsen_copula_by_tau_inversion` (Corollary 5.1.4, Theorems 5.1.10-5.1.11, Examples 5.18 & 5.23, Theorem 5.6.2):**
     - Computes Kendall `tau = 0.5346`, Spearman `rho = 0.7235`, Blomqvist `beta = 0.6150`, Gini `gamma = 0.5968`, and Schweizer-Wolff `sigma_C = 0.6966` (flagging circular/non-monotone dependence whenever `|tau| < 0.05` and `sigma_C > 0.15` per Example 5.18).
     - Enforces exact Daniels (`|3*tau - 2*rho| <= 1`) and Durbin-Stuart universal bounds (`[0.3019, 0.8917]` at `tau = 0.5346` -> `feasible = true`).
     - Closed-form / 1D-root `tau`-inversion across Clayton (`theta = 2.2973`), Gumbel-Hougaard (`theta = 2.1486`, `lambda_U = 0.6193`), Frank (`theta = 6.4032`), Gaussian (`rho = 0.7445`), plus **Example 5.23 (`4.5.3`) closed-form dual-tail inversion** `b = ln(2)/ln(2 - lambda_U*) = 1.9364`, `a = -ln(2 - lambda_U*)/ln(lambda_L*) = 0.6887` (recovering `lambda_U* = 0.569602` and `lambda_L* = 0.594679` to 6 decimal places), and Deheuvels `C_n(i/n, j/n)` corner-weighted L1 selection (`w = 1 + 3*(I(u>0.85,v>0.85) + I(u<0.15,v<0.15))`).
  2. **Makarov / Theorem 6.1.1 Sum Bounds (`compute_nelsen_makarov_sum_bounds`):** Exact assumption-free outer envelope `[sup_x max(F(x)+G(z-x)-1, 0), inf_x min(F(x)+G(z-x), 1)]` verified across 2026 Home+Away score totals (`all_empirical_within_makarov_bounds = true` at `37.5, 44.5, 51.5`).
  3. **Darsow-Nguyen-Olsen Star Product `C_st = C_su * C_ut` (`Sec. 6.4 Theorem 6.4.3`):** Across all `150` 2026 NFL `1H -> End-of-Q3 -> Final` game score-margin progressions (`tau_su = 0.6347`, `tau_ut = 0.6270`, `tau_st = 0.4668`), achieves **`star_product_sup_gap = 0.006611`** (`markov_copula_consistent = true`).
  4. **Kimberling Multi-Leg Compatibility Gate (`evaluate_nelsen_multileg_compatibility_gate`, Example 2.10, Sec. 3.5, Theorem 4.6.2 & Corollary 4.6.3):** Blocks `W^n` countermonotonicity for `n >= 3` (`W^3` volume `-0.50 < 0`), blocks negative-dependence Frank `theta <= 0` and non-completely-monotonic generators for `n >= 3` (enforcing `n <= 1 - 1/theta` when non-strict `m`-monotonic Clayton is queried), checks Gaussian PSD `lambda_min >= 0`, and flags single-generator Archimedean exchangeability (`PASS_WITH_EXCHANGEABILITY_WARNING`) when legs span heterogeneous positions (`["QB", "WR", "OPP_RB"]`).

### 5.6 Pearl Back-Door / Front-Door Adjustment, Peng Ding (2023) Standardization & Krippendorff's `alpha`
- **Pearl Back-Door (`Theorem 3.3.2`) & Peng Ding (2023) g-Formula Standardization (`10,209` 2026 FTN pass plays):** Adjusting for `(down, ydstogo_bin, score_state, box_heavy>=7)` across `62` common-support strata (`98.01%` positivity mass), naive Play-Action EPA lift (`+0.0527` EPA/play) rises to **`+0.0878` EPA/play** under nonparametric Pearl Back-Door stratification (`confounding_bias = -0.0351`, as defenses load `>=7` box defenders against Play-Action downs; `peng_ding_gformula_ate = +0.0567`, `aipw_doubly_robust_ate = +0.0545`; Brumback 2021 book body explicitly flagged unacquired). Front-Door adjustment (`Theorem 3.3.4`) through `air_yards` depth tier (`9,520` plays) isolates the depth-mediated pathway (`interventional_prob_mass_sum = 1.0`).
- **Krippendorff's `alpha` (`300` 2026 QB team-weeks across 3 feeds, `5.22%` missingness):** `alpha_interval = 0.7785` and `alpha_ordinal = 0.7412` (`TENTATIVE_ACCEPTABLE` band `0.667 <= alpha < 0.800`).

### 5.7 Armstrong (2001) *Principles of Forecasting* Combining Benchmark (`Ch. 13 pp. 417-439`)
- Evaluated strictly walk-forward across `102` OOS 2026 NFL games (`Weeks 4..10` after `Weeks 1..3` warm-up) over 5 market-free pre-sim margin models:
  - `equal_weight`: `MSE = 163.7535` (`MAE = 10.0190`)
  - `inverse_mse_walk_forward`: `MSE = 163.6303` (`MAE = 10.0149`, `-0.1232` MSE vs Equal-Weight)
  - `trimmed_mean` (drops extreme high/low): `MSE = 163.4133` (`-0.3402` MSE vs Equal-Weight)
  - `shrunk_to_equal_simplex_cv` (`lambda = 15.0` ridge toward `1/K`): **`MSE = 163.0705` (`MAE = 9.9757`, `-0.6830` MSE vs Equal-Weight)** -> `PROMOTE_SHRUNK_CV`.
