# Dissection: The SuperMarioGiacomazzo GitHub Repositories (11 repos)

Read-only dissection, 2026-11-29. Method: full local clones where size allowed (SAIL, STOR 155, the three research repos, NFL-2018-I, Python-Data-Science), GitHub API metadata and full recursive file trees for all 11, plus README, index, and sample-file fetches for the four large website/data repos (STOR 538, STOR 320, STOR 305, nflscrapR-data). No contact with the author or anyone behind the repos. No repo carries a license file (GitHub API reports license: none for all 11; the only LICENSE files anywhere are vendored reveal.js font licenses inside the SAIL site's rendered output), so everything here is all-rights-reserved by default: read and learn, do not copy code or text into GSE artifacts.

## Who this is, as the repos themselves state it

One author's complete academic footprint. Mario Giacomazzo: PhD work at Arizona State University (the research repos carry "D:/Mario Documents/Graduate School/Ph.D Dissertation" paths and an ASU co-author, Yiannis Kamarianakis), now faculty in the Department of Statistics and Operations Research (STOR) at UNC Chapel Hill. He teaches STOR 155 (intro statistics), STOR 305 (decision analytics), STOR 320 (data science), and STOR 538 (sports analytics), and directs SAIL, the Sports Analytics Intelligence Lab in the same department. The 11 repos sort into four families: one lab website (SAIL), four course websites (155, 305, 320, 538), two NFL data drops (nflscrapR-data, NFL-2018-I), one book drop (Python-Data-Science), and three time-series research repos from the dissertation era (BAYESIAN_SUBSET_TAR, RegularizationMethodsForSubsetARMASelection, BayesianForecastIntervals).

## 1. sports-analytics-intelligence-laboratory (SAIL)

- What it is: the Quarto website source (plus rendered output in docs/) for SAIL, a UNC STOR research lab founded Fall 2022 that puts undergraduate Sports Analysts on projects for UNC athletic programs. Description on the repo: "Website for SAIL at UNC."
- Structure and content: six .qmd pages (index, projects, team, events, apply, contact), images, and a projects/ folder of student PDFs. There is no analysis code in the repo at all; the single notebook is the lab's 2026 student application form. The substance is the project showcase: predicting college basketball spreads with schedule-adjusted and context-aware features; regularized adjusted plus-minus for college basketball player impact; a probabilistic ranking model for large-scale athletic performance; pickleball rating-system validation; a baseball swing-mechanics deviation study (logistic regression: 26.4 percent increase in unintended-swing likelihood per additional swing in an inning, p under 0.001); an NBA coach-impact metric (BPM Over Expected, built on age-curve-adjusted expected BPM); and an NFLPA 2024 case competition write-up.
- Activity: created 2024-11-25, last push 2026-09-06, 0 stars, 2 forks, about 74 MB. Actively maintained as a website.
- GSE relevance: the engine takes nothing. The organizational model is the transfer: a university lab that routes trained undergraduates onto real athletic-program questions is a working template for Galaxy Sports Institute as an institution (TRANSFER, institutional, not technical). The project topics are survey-level versions of things GSE already does at production depth (RAPM, ranking models, spread features).

## 2. STOR155_WEBSITE

- What it is: course site for STOR 155, Introduction to Data Models and Inference, UNC's introductory statistics course. Description: "Intro Stats for UNC."
- Structure and content: an R Markdown site (index.Rmd) plus a Lectures/ tree of 20-plus lecture folders, each holding Beamer LaTeX source (.tex), the compiled PDF, sync files, images, and occasional Excel data; a Textbooks/ folder with the course's own textbook in 2017, 2018, and 2019 editions; Syllabi/. Content is standard first-course statistics organized by textbook section (Section 1.1 through the inference chapters): data, probability, distributions, estimation, testing.
- Activity: created 2025-08-14, last push 2026-07-17, 0 stars, about 96 MB.
- GSE relevance: none for the engine. Competent undergraduate teaching material that GSE's library already exceeds on every topic it touches.

## 3. STOR305_WEBSITE

- What it is: course site for STOR 305, UNC's spreadsheet-based decision analytics course. The repo description is "Welcome to the 305!!" and the index states the course "studies operations research decision-making techniques and data analysis using spreadsheets."
- Structure and content: the largest repo in the set (about 1.5 GB) because it is a file cabinet, not a codebase: 31 lecture folders (180 files of .pptx/.pdf/.xlsx), an Excel Files folder (38), Homework (13), Syllabi, and a Textbook folder. Topics per the index: optimization (break-even analysis, linear, integer, nonlinear, and goal programming) and data analysis (descriptive statistics, visualization, correlation and percentile functions, linear regression), all executed in Excel workbooks.
- Activity: created 2020-01-05, last push 2024-09-07, 1 star.
- GSE relevance: none. The optimization topic list (LP/IP formulations) is the undergraduate Excel version of machinery GSE's lineup and portfolio work already implements in real solvers; the workbooks are teaching artifacts.

## 4. STOR320_WEBSITE

- What it is: course site for STOR 320, Introduction to Data Science at UNC, taught in R. The most-used repo in the set: 14 stars, 9 forks.
- Structure and content: 548 files. Lecture/ holds about 35 topic folders in the tidyverse sequence (Data Import, Data Transformation 1-4, Joins, Factors, Data Visualization, EDA, Modeling 1-10, Programming 1-3, APIs, A/B Testing, Data Ethics, Communication), Lab/ holds 37 lab files, Supplement/ 224 files of supporting material, plus Homework, Mini Project, and Final Project folders. Full textbook PDFs are hosted in the repo (An Introduction to Statistical Learning; R for Data Science). 68 R Markdown sources and 31 R scripts: real, runnable teaching code at introductory level.
- Activity: created 2020-05-23, last push 2026-04-17, about 446 MB.
- GSE relevance: none for the engine; it is a well-organized R for Data Science-style curriculum. Noted only because tonight's book program independently identified ISLR as a needed text: the copy hosted here is the same first-edition PDF already ingested tonight, not the second edition (and the repo has no license, so its hosted textbook PDFs are not a legitimate acquisition route in any case).

## 5. STOR538_WEBSITE (the course behind tonight's Lecture 4 slides)

- What it is: the course site for STOR 538, Sports Analytics, a 500-level research-focused UNC course. The index describes a survey of "the application of statistics and mathematics to the sports industry," organized by sport, taught in R, built around two group research projects "that could potentially get you an internship or job in sports analytics." The README is a two-line stub ("STOR390_WEBSITE - Welcome to the Show"): the course previously ran as STOR 390.
- Structure and content: 474 files, about 465 MB. Three substantive collections:
  - Slides/ (133 files): lecture decks in PDF and PPTX organized by sport and topic: Baseball 1-7, Basketball 1-6, Football 1-6, Gambling 1-3, Hockey 1-2, Research Week, and Sports Analytics 1-4. The Sports Analytics 4 folder holds Sports_Analytics_4_Lecture.pdf (548,425 bytes), the same deck Garrett supplied tonight from the author's GitHub Pages site (supermariogiacomazzo.github.io/STOR538_WEBSITE), which is rendered from this repo. The connection is exact: tonight's separately-dossiered Lecture 4 slides are this repo's Slides/Sports Analytics 4/ deck, the fourth of the general-analytics lectures that open the course before the by-sport sequences.
  - Articles/ (74 files): a curated reading library by sport, heavy on the canonical literature: Glickman and Stern, Massey and Thaler, Romer, Pelechrinis (three papers), Goldner, Coleman, Keefer, plus an honors thesis and a PhD dissertation (Silva). Much of this canon is already in GSE's library or was dossiered tonight (Pelechrinis's opponent-adjusted EP appears in tonight's Baumer survey dossier).
  - MathleticsFiles/ (182 files): Wayne Winston's Mathletics chapter workbooks by sport (Baseball 73, Football 43, Basketball 41, Gambling 20), Excel models for ratings, betting, and decision problems, organized by book chapter.
  - Plus Syllabi/, Group Assignments/, Playoff and Championship folders, Practice problems, and the same two hosted textbook PDFs as STOR 320.
- Activity: created 2020-07-05, last push 2026-07-17, 3 stars, 7 forks. The most substantive course repo in the set.
- GSE relevance: light TRANSFER, no ingestion. The by-sport course architecture and the Gambling 1-3 sequence are a clean curriculum map of the field's standard topics, useful as a checklist against GSE's own coverage (and it confirms the coverage is already deep: the Articles canon overlaps tonight's dossiers almost item for item). The Mathletics workbooks are Excel teaching versions of ratings and market models GSE implements properly. The one genuine use: this repo is the provenance and full context for the STOR 538 lecture series Garrett is pulling from, so the remaining decks (Football 1-6, Gambling 1-3, Sports Analytics 1-3) are all sitting in one known place if he wants them read.

## 6. nflscrapR-data

- What it is: a mirror of the ryurko/nflscrapR-data repository (the README credits the original directly): play-by-play, game, and roster data scraped from NFL.com with nflscrapR, together with the expected-points and win-probability outputs of the nflscrapR models (arXiv:1802.00998).
- Inventory (verified from the full file tree and a header fetch): CSV throughout.
  - play_by_play_data/: regular, pre, and post season files, reg_pbp_2009.csv through reg_pbp_2018.csv at about 70 MB per season. Standard nflscrapR schema: play_id, game_id, teams, posteam/defteam, yardline_100, clock fields, down, ydstogo, desc, play_type, yards_gained, shotgun, no_huddle, qb_dropback, air_yards, yards_after_catch, run location/gap, field goal result, and the model columns (EPA and WP family) further along the header.
  - games_data/: reg_games_2009.csv through reg_games_2018.csv (about 29 KB each: game ids, teams, scores, URLs), same three season types.
  - roster_data/: reg_roster_2009.csv through reg_roster_2018.csv (about 26 KB each).
  - legacy_data/ (168 files): older-format extracts including war_stats (86 files), season and playoff play-by-play, team and player stats at game and season level.
  - R/ (36 files): example analysis scripts (markov_model.R, wp_chart_examples.R, fourth-down data init, a Fitzpatrick-Winston comparison), and workshop/ with a starter/complete R workshop pair and its PDF.
- Activity: created 2019-08-16, content frozen in 2019 (last push 2019-08-07 per the API), 0 stars, about 506 MB.
- GSE relevance: none to ingest. nflscrapR is deprecated and its data ends at 2018; GSE works from nflverse, which is the maintained successor with the same schema extended to the present. This repo's only residual value is as a frozen 2009-2018 cross-check snapshot, and GSE already holds that era through nflverse. GSE exceeds it.

## 7. NFL-2018-I

- What it is: a small standalone dataset: "NFL Team Data from Season2018Week1."
- Content: 21 weekly CSVs (Season2018Week01 through Week21, including playoffs; one file is misnamed "Seasone2018Week20"), each a team-game table of roughly 300 rows with 33 columns: identifiers (Seq, GameSeq, DimDateKey, DimTeamKey, HomeAway), outcomes (SU_Win_Flag, ATS_Win_Flag, TeamScore), team rates (Off_Pass, Off_Run, Def_Pass, Def_Run, interception and fumble rates, penalty rate), yardage and ranks including last-10 and season-to-date yards-per-game ranks. It reads as a weekly-refreshed team-tendencies table from a 2018 modeling project.
- Activity: February to August 2019, 0 stars, 409 KB total.
- GSE relevance: none. One season of team-level aggregates with ATS flags is a curiosity; GSE's play-level data and market records subsume it entirely.

## 8. Python-Data-Science

- What it is: a single-file repo created and pushed on one day (2021-01-31): it contains only the O'Reilly PDF of Jake VanderPlas, Python Data Science Handbook (2016). Repo description: "Learn Data Science Using Python." No code, no notebooks, no README.
- Activity: dormant since the day it was created, 0 stars, about 19 MB.
- GSE relevance: none. The handbook is a fine text GSE's library already covers in depth (and wave 4 of tonight's book program found the Python shelf's real gaps elsewhere: McKinney, VanderPlas's own later work is not among them). A bare book drop with no license is not an acquisition route.

## The research cluster (deepest read)

The three 2018 repos are the author's dissertation-era methods research (Arizona State, with Kamarianakis), all in R, all without licenses, all archival: hard-coded Windows paths ("D:/Mario Documents/...") inside the scripts mean none of them runs out of the box today. They are one connected research program: how to choose a parsimonious subset of lags/regimes in autoregressive models, Bayesianly, and what that does to forecasts.

## 9. RegularizationMethodsForSubsetARMASelection

- What it is: the complete code for Giacomazzo and Kamarianakis, "Regularization Methods for Subset ARMA Selection" (2018; the main script header names the paper, the authors, and ASU). 18 files: CSDA_Paper_Code.R (the paper's pipeline), subsetARMACode.R (the function library), simulation suites (AdaptLassoFullSimulation1-3, ADENETSIM result files as .Rdata), cross-validation plots, and two CO2 (Mauna Loa) worked examples.
- The method: fit a long Bayesian AR approximation to an ARMA process, then select a subset of lags by competing shrinkage routes: adaptive lasso and adaptive elastic net (glmnet), Bayesian horseshoe and horseshoe+ (bayesreg), with the winner chosen by projection predictive model selection in the Piironen and Vehtari (2015) sense: project the full model's posterior predictions onto each candidate subset and take the smallest subset whose projected predictive loss (KL) is close to the full model's. Model comparison by AIC/BIC runs alongside.
- Runnability: the closest to runnable of the three. The scripts are self-contained R with named package dependencies (glmnet, MCMCpack, bayesreg, forecast, doParallel/foreach) and bundled simulation outputs; paths are relative in the files inspected. A competent R user could reproduce the CO2 example in an afternoon.
- GSE relevance: TRANSFER, and the strongest single idea in all 11 repos. Projection predictive selection is a principled answer to a question GSE faces every cycle: which of the many candidate signals and lags earn their place in a forecasting model, decided by predictive loss against the full model rather than by in-sample significance. It rhymes with two results from tonight's book program: the (k/2) log n parameter-cost law in the Csiszar and Shields dossier, and the anytime-valid promotion gates in the wave digs. The method is worth one line in GSE's model-selection doctrine and a future prototype; the code itself is read-only reference (no license), and GSE would implement from the paper, not from these scripts.

## 10. BAYESIAN_SUBSET_TAR

- What it is: code for the author's paper submitted to the Journal of Applied Statistics (repo description; script paths confirm "Research/JAS"), extending the subset-selection program from ARMA to threshold autoregressive (TAR) models. 57 files in two halves: Simulation Experiments/ (SimTar1/1b/2/2b generators and EvalTar evaluators for one- and two-threshold DGPs, with coefficient plots) and Traffic Analysis/ (the real-data application: internet traffic series, horizons 1, 3, and 5, plus seasonal analysis).
- The method: a TAR model is expanded into a large grouped design matrix (lags crossed with candidate threshold regimes, thresholds taken at quantiles of the delay variable between the 15th and 85th percentiles), a horseshoe prior (the horseshoe package) shrinks the whole expansion, MCMC runs in parallel (foreach/doParallel, Slurm cluster arguments at the top of the simulation scripts, coda diagnostics), and projection predictive selection (the same regime.proj machinery as the ARMA paper) picks the surviving lag-by-regime subset. The traffic scripts add runjags and bayesreg variants and seasonal differencing.
- Runnability: not runnable as shipped. Scripts open with setwd() calls to the author's Windows D: drive and source() files by absolute path; data files for the traffic application are not all in the repo. This is a lab archive of a finished project, not a package: no README, no license, no session info.
- GSE relevance: TRANSFER at the concept level, below the ARMA repo. Regime-switching autoregression with shrinkage-based regime selection is the formal version of a question GSE's situational work asks constantly (does this effect switch on only in a state: late-and-close, divisional games, post-bye), and the grouped-expansion-plus-horseshoe construction is a legitimate way to let the data choose the regimes instead of hand-cutting them. But there is no sports application in the repo, the code cannot be lifted (license and paths), and the transfer is one methodological paragraph, not an implementation.

## 11. BayesianForecastIntervals

- What it is: a study sketch, not a finished artifact: one 65-line R Markdown file (plus its rendered HTML and an RPubs deployment record) titled "Bayesian Forecast Intervals," dated February 6, 2018, described as "Study Exploring the Process of Obtaining Forecast Intervals Under the Bayesian Framework."
- Content: a motivation section that stops mid-sentence, one simulated AR(1) example (T = 500, bayesreg posterior for the parameter vector), and leftover R Markdown template boilerplate (the default "Including Plots" pressure-dataset section was never removed). The core simulation script for the interval study itself is an empty code chunk.
- Activity: created and last pushed the same day, 2018-02-06, 1 star, 1 fork, 51 KB.
- GSE relevance: none. The topic (honest Bayesian forecast intervals) is squarely in GSE's calibration lane, and tonight's Diebold chapter find covers it at textbook depth; this repo is an abandoned first draft of the idea with nothing to take.

## Overall verdict

Eleven repos, one teaching-and-research career, and exactly one idea GSE should carry away: projection predictive subset selection (repo 9, with repo 10 as its regime-switching extension) as a candidate doctrine for signal and lag selection, tagged TRANSFER. Everything else is either a course website whose content GSE's library and engine already exceed (155, 305, 320, 538, SAIL), a superseded or trivial data drop (nflscrapR-data, NFL-2018-I), a bare book PDF (Python-Data-Science), or an unfinished sketch (BayesianForecastIntervals). The STOR 538 repo's durable value to tonight's work is provenance: it is the source and full context of the Lecture 4 slides Garrett supplied, and it holds the rest of that lecture series (Football 1-6, Gambling 1-3, Sports Analytics 1-3) in one place if he wants them read next.
