# Garrett Book Drop Wave 2 & 2026 Datasets Extraction Dossier (2026-11-29)

- **Manifest:** `data/mind/garrett_wave2_books_and_datasets_manifest_2026_11_29.json`
- **Trainer JSONL Feed:** `data/mind/feeds/books_and_datasets_wave2_2026_11_29.jsonl` (50 deduplicated records; never writes `brain/mind.jsonl`)
- **Local PDFs Audited:** `47` (`44` unique SHA-256 hashes; `39` net-new beyond Wave 1)
- **EPUB Ingested:** `Weighing the Odds in Sports Betting (King Yao) (z-library.sk, 1lib.sk, z-lib.sk).epub` (33 XHTML chapters, 392022 chars)
- **Notebook Audited (`SEO_JUNK_EXCLUDED_NO_METHOD`):** `Pinnacle Sports Betting 2026 How to Master Line Value {IrGFKI4} - f129b735a8dd460bb23f9ccb31689995.ipynb` (3 cells, 15952 chars; excluded from trainer feed)

## 1. Extracted Non-Hold Datasets vs Polymarket Compliance Hold

| Archive | Status | Destination | Members | Notes |
|---|---|---|---:|---|
| `archive.zip` | `EXTRACTED_WIRED` | `data/market/public_betting_splits_2026_11_27.csv` | 1 | Action Network 2026 NFL public betting & sharp money splits (364 games) |
| `archive (1).zip` | `EXTRACTED_STORED` | `data/nflverse/espn_rosters_2026_11_27.csv` | 1 | ESPN 2026 NFL full player roster & injury status snapshot (5,111 players) |
| `archive (2).zip` | `EXTRACTED_WIRED` | `data/situational/nfl_2026_situational_atlas/` | 49 | 49 CSV situational/clock/venue/loudness/turf/weather/referee tables |
| `archive (3).zip` | `COMPLIANCE_HOLD_POLYMARKET_NOT_WIRED_TO_LIVE_ENGINE` | `NONE_QUARANTINED` | 1 | kalshi-polymarket-price-gaps-nov2026.csv excluded from repo and live engine per polymarket-hold compliance rule |
| `archive (4).zip` | `EXTRACTED_WIRED` | `data/market/nfl_2026_odds_open_close.csv` | 1 | 2026 NFL open/close probabilities, spreads, totals, and ATS outcomes (162 games, 21 bookmakers) |
| `archive (5).zip` | `EXTRACTED_WIRED` | `data/calibration/vakyr_football_calibration_benchmark/` | 5 | VAKYR pre-match probability calibration benchmark across 38,241 matches |

## 2. Deduplicated PDF & EPUB Library (Needed-Books Closure + Sports Betting Microstructure)

| File | Status | Pages/Ch | Chars | Dup? | Top Term Hits |
|---|---|---:|---:|---|---|
| `PickingWinners (1).pdf` | `VERIFIED_PDF` | 33 | 89601 | unique | Elo@p.2; fantasy@p.2 |
| `Georgios Papageorgiou Dissertation Data Mining in Sport` | `VERIFIED_PDF` | 82 | 144800 | wave1 | vig@p.66; Elo@p.3; fantasy@p.3 |
| `fantasy2019.pdf` | `VERIFIED_PDF` | 30 | 54220 | unique | Elo@p.1; fantasy@p.1 |
| `DFS_IJCSS.pdf` | `VERIFIED_PDF` | 15 | 40547 | unique | Elo@p.2; fantasy@p.1 |
| `DFL-Opt _ A Daily Fantasy Lineup Optimizer (1).pdf` | `VERIFIED_PDF` | 34 | 38028 | unique | Elo@p.4; fantasy@p.1 |
| `SarahNewell2017 (1).pdf` | `VERIFIED_PDF` | 64 | 102038 | unique | Kelly@p.63; Elo@p.3; fantasy@p.1 |
| `poster.pdf` | `VERIFIED_PDF` | 1 | 4296 | unique | fantasy@p.1 |
| `Strafford-OptimisingTheUseOfMachine(VoR).pdf` | `VERIFIED_PDF` | 13 | 41884 | unique | Elo@p.2 |
| `2303.06021v4 (1).pdf` | `VERIFIED_PDF` | 17 | 75576 | unique | Kelly@p.2; calibration@p.1; Elo@p.3 |
| `qt115957mb_noSplash_bea799008891e45db26fdfa13655589d.pd` | `VERIFIED_PDF` | 90 | 122627 | unique | Kelly@p.4; vig@p.3; vigorish@p.15 |
| `fpsyg-17-1802549.pdf` | `VERIFIED_PDF` | 9 | 54575 | unique | Kelly@p.1; Elo@p.1 |
| `Chen_SportsDataMining_Book 2010 (3).pdf` | `VERIFIED_PDF` | 176 | 339538 | wave1 | vig@p.79; Elo@p.17; fantasy@p.17 |
| `Machine Learning and Data Mining for Sports Performance` | `VERIFIED_PDF` | 299 | 796532 | unique | p-value@p.87; Kelly@p.190; vig@p.41 |
| `9780133886436 (3).pdf` | `VERIFIED_PDF` | 46 | 67053 | wave1 | p-value@p.45; Kelly@p.7; Elo@p.7 |
| `9789819614455 (1).pdf` | `VERIFIED_PDF` | 140 | 397693 | unique | vig@p.15; calibration@p.37; Elo@p.14 |
| `AI-PoweredSportsTrainingusingMachineLearningTechniques1` | `VERIFIED_PDF` | 13 | 41316 | unique | vig@p.7; Elo@p.1 |
| `Advanced-Engineering-Statistics.pdf` | `VERIFIED_PDF` | 2 | 2491 | wave1 | -- |
| `Advance_Engineering_Statistics_Simulatio.pdf` | `PDF_LOW_TEXT` | 1 | 0 | wave1 | -- |
| `Georgios Papageorgiou Dissertation Data Mining in Sport` | `VERIFIED_PDF` | 82 | 144800 | wave1 | vig@p.66; Elo@p.3; fantasy@p.3 |
| `9780133886436 (2).pdf` | `VERIFIED_PDF` | 46 | 67053 | wave1 | p-value@p.45; Kelly@p.7; Elo@p.7 |
| `Sharp Sports Betting PDF.pdf` | `VERIFIED_PDF` | 243 | 159623 | unique | key number@p.66; teaser@p.3; vig@p.23 |
| `Calculated Bets (Steven Skiena) (z-library.sk, 1lib.sk,` | `VERIFIED_PDF` | 250 | 460250 | unique | Elo@p.20; sharp@p.110 |
| `PDFDownload  Trading Bases_ How a Wall Street Trader Ma` | `VERIFIED_PDF` | 2 | 1215 | unique | Elo@p.2; fantasy@p.2 |
| `trading-bases.pdf` | `VERIFIED_PDF` | 22 | 28831 | unique | Kelly@p.8; calibration@p.13; Elo@p.12 |
| `MathleticsHowGamblersManagersandFansUseMathematicsinSpo` | `VERIFIED_PDF` | 3 | 13851 | unique | vig@p.3; Elo@p.3; fantasy@p.2 |
| `2012-silver-thesignalandthenoise-excerpts.pdf` | `VERIFIED_PDF` | 29 | 162455 | unique | vig@p.11; vigorish@p.11; calibration@p.2 |
| `2410.21484v1.pdf` | `VERIFIED_PDF` | 63 | 275762 | unique | Kelly@p.5; vig@p.39; calibration@p.5 |
| `_OceanofPDF.com_Statistical_Sports_Models_in_Excel_Volu` | `VERIFIED_PDF` | 168 | 216293 | unique | closing line@p.113; p-value@p.37; Kelly@p.66 |
| `_OceanofPDF.com_The_logic_of_sports_betting_-_Ed_Miller` | `VERIFIED_PDF` | 241 | 347761 | unique | key number@p.146; teaser@p.38; closing line@p.73 |
| `_OceanofPDF.com_Squares_n_Sharps_Suckers_n_Sharks_-_Jos` | `VERIFIED_PDF` | 390 | 851747 | unique | teaser@p.86; p-value@p.141; Kelly@p.86 |
| `_OceanofPDF.com_The_Drunkards_Walk_-_Leonard_Mlodinow.p` | `VERIFIED_PDF` | 253 | 509545 | unique | vig@p.133; Elo@p.6; Poisson@p.245 |
| `1710.02824v2.pdf` | `VERIFIED_PDF` | 30 | 63397 | unique | p-value@p.16; Elo@p.3; Poisson@p.3 |
| `pythondatasciencehandbook.pdf` | `VERIFIED_PDF` | 548 | 907743 | unique | vig@p.5; Elo@p.14 |
| `machine learning and algo.pdf` | `VERIFIED_PDF` | 364 | 653814 | unique | Elo@p.5; sharp@p.28 |
| `machine learning and algo-1.pdf` | `VERIFIED_PDF` | 364 | 653814 | wave2 | Elo@p.5; sharp@p.28 |
| `Statistics in python.pdf` | `PDF_LOW_TEXT` | 19 | 0 | unique | -- |
| `Statistics for Business and Economics.pdf` | `VERIFIED_PDF` | 1117 | 2673786 | unique | p-value@p.10; Kelly@p.463; vig@p.30 |
| `Statistics Unplugged.pdf` | `VERIFIED_PDF` | 366 | 771886 | unique | vig@p.17; Elo@p.18; sharp@p.80 |
| `Python for Data Analysis.pdf` | `VERIFIED_PDF` | 470 | 816855 | unique | Kelly@p.30; vig@p.5; Elo@p.5 |
| `Python_Machine_Learning_Sebastian_Raschka.pdf` | `VERIFIED_PDF` | 454 | 703153 | unique | vig@p.279; Elo@p.4; sharp@p.140 |
| `M4-ML-theory-algorithms.pdf` | `VERIFIED_PDF` | 449 | 887377 | unique | Kelly@p.331; Elo@p.20; sharp@p.92 |
| `Pandas DataFrame Notes.pdf` | `VERIFIED_PDF` | 12 | 43942 | unique | Elo@p.11 |
| `Practical Statistics for Data Scientists.pdf` | `VERIFIED_PDF` | 562 | 537841 | unique | p-value@p.154; vig@p.6; Elo@p.5 |
| `Prediction Machines-The Simple Economics of Artificial ` | `VERIFIED_PDF` | 288 | 472116 | unique | Kelly@p.3; vig@p.14; Elo@p.14 |
| `Stat131aBook.pdf` | `VERIFIED_PDF` | 406 | 553764 | unique | p-value@p.96; Elo@p.6; Poisson@p.43 |
| `ADAfaEPoV.pdf` | `VERIFIED_PDF` | 905 | 1774384 | unique | p-value@p.64; Kelly@p.553; vig@p.66 |
| `2112.07002v1.pdf` | `VERIFIED_PDF` | 29 | 80948 | unique | Elo@p.2; fantasy@p.1 |
| `Weighing the Odds in Sports Betting (King Yao) (z-libra` | `VERIFIED_EPUB` | 33ch | 392022 | unique | key number@ch.31; teaser@ch.5; closing line@ch.25 |

## 3. Curated Ecosystem, Methodology & Market Reference Taxonomy

- `src/bayes.json`: src/bayes.json does not exist in Beexly/Sports; canonical live Bayesian update module is intelligence/reasoning/bayes.py
- Sports data repos cataloged: `17`
- ML/OR/Rating libraries cataloged: `18`
- Kelly/Market microstructure references cataloged: `20`
