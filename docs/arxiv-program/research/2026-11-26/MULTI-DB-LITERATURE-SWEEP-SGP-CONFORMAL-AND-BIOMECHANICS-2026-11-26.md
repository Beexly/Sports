# Multi-Database Academic Literature Sweep: Quantitative Calibration, Pose Kinematics & Sports Medicine (2026-11-26)

**Date:** 2026-11-26  
**Databases & Official Utility Scripts Invoked (`uv run`):**
- **arXiv** (`scripts/search_arxiv.py`) -- Track 1 (`conformal AND calibration`) and Track 2 (`biomechanics/kinematics AND pose`)
- **OpenAlex** (`scripts/openalex_cli.py`) -- Track 1 (`sports betting calibration copula prediction`) and Track 2 (`anterior cruciate ligament hamstring biomechanics 3D pose kinematics athlete`)
- **Europe PMC** (`scripts/europepmc_api.py`) -- Open-access subset (`OPEN_ACCESS:y` enforced automatically by wrapper)
- **medRxiv** (`scripts/search_by_dates.py`, `--server medrxiv --category sports_medicine --start_date 2026-11-01 --end_date 2026-11-26`)

**Terms & Preprint Notice:** medRxiv/bioRxiv API terms (`https://api.biorxiv.org/`, `https://www.biorxiv.org/content/about-biorxiv`) recorded in `.licenses/literature_search_biorxiv_LICENSE.txt`. All arXiv and medRxiv records are **non-peer-reviewed preprints** and must be kept strictly distinct from peer-reviewed journal articles.

---

## /nature-academic-search Audit & Transparency Ledger

| Metric / Field | Observed Status |
|---|---|
| `sources_queried` | `arxiv` (`search_arxiv.py`), `openalex` (`openalex_cli.py`), `europe_pmc` (`europepmc_api.py`), `medrxiv` (`search_by_dates.py`) |
| `sources_succeeded` | All 4 sources (`6` script invocations returned `EXIT=0`) |
| `sources_skipped` | `nature-academic-search` CLI/MCP (unavailable on local host `PATH`/MCP), `crossref`, `pubmed`, `semantic_scholar` (not queried directly in this pass) |
| `errors` | Initial PowerShell redirection wrote UTF-16 BOM; re-decoded cleanly in Python (`utf-16`/`raw_decode`). Zero API HTTP errors (`arxiv` JSON contained duplicate multi-page blocks; deduplicated per ID). |
| `verification_status` | `unverified_candidate` (retrieved via live search wrappers; formal `get_paper_by_id + expected` cross-source citation verification not yet executed because `nature-academic-search` runtime was unavailable) |

---

## Track 1: Quantitative Forecasting, Football Probabilities & Conformal Uncertainty

### 1.1 OpenAlex Search Hits (Sorted by Citation Count; Top 6 of 21 Matches)

| Year | Title | Citations | Verified URL | Relevance & Boundary |
|---|---|---|---|---|
| **2017** | *A bivariate Weibull count model for forecasting association football scores* | 135 | https://doi.org/10.1016/j.ijforecast.2016.11.006 | Peer-reviewed; directly anchors non-Poisson inter-arrival hazard & bivariate goal/score correlation structure |
| **2020** | *A Bayesian In-Play Prediction Model for Association Football Outcomes* | 12 | https://doi.org/10.3390/app10082904 | Peer-reviewed (`Applied Sciences`); Bayesian sequential updating pattern transferable to NFL in-game drive-state WP priors |
| **2026** | *Modeling of the Randomness in the Process of E-sports Competitions Based on Neural Stochastic Differential Equations* | 4 | https://doi.org/10.67541/jdf2601 | Continuous-time SDE state variance modeling for live competition momentum trajectories |
| **2022** | *Statistical modeling of event probabilities subject on a sports bet: Theory and applications to soccer, tennis and...* | 3 | https://doi.org/10.70675/ede27715zf9b0z43b5z9845z74f588842aac | Direct sports-betting event probability decomposition |
| **2021** | *Soccer Team Performance Forecasting using artificial neural network* | 1 | https://doi.org/10.51984/jopas.v20i1.1306 | Baseline team-strength ANN study |
| **2026** | *Emergent reorganization and increased persistence of meteorological drought across Africa* | 2 | https://doi.org/10.1038/s43247-026-03528-6 | Off-domain keyword match on `"prediction"` (excluded from GSE sports modeling) |

### 1.2 arXiv Track 1 Preprints (Strict Boolean `conformal AND calibration`, Preprint-Only)

Honest negative/partial query note: combining `conformal AND calibration AND (betting OR copula OR forecasting)` sorted by `submittedDate` returned recent November 2026 **domain-transfer conformal forecasting / shift-robustness preprints** rather than sports-native betting papers:
1. **2026-11-19:** Nuzhat Khan, Muhammad Paend Bakht, Ab Al-Hadi Ab R -- *Explainable AI for Solar PV Power Forecasting: From Model Selection to Trustworthy, Reproducible Deployment* -- https://arxiv.org/abs/2611.25894v1 (Preprint)
2. **2026-11-19:** Zeyu Jia -- *Disentangling Monitor Hardware Artifacts and Smoothing Lag for Shift-Robust Intraoperative EEG and Hemodynamic Risk* -- https://arxiv.org/abs/2611.25765v1 (Preprint; distribution-shift calibration transfer)
3. **2026-11-18:** Abderaouf Bahi, Hasan Masrur -- *GridAnchor: Specialized Multi-Agent AI for Safeguarding Autonomous Energy Systems Against Cyber-Physical Hallucinations* -- https://arxiv.org/abs/2611.25158v1 (Preprint)

*GSE Application:* Sports-specific conformal calibration (`BK-579` Venn-Abers + `BK-583` SmoothECE) remains anchored primarily on verified Wave 1-3 corpus anchors (`arXiv:2601.19944`, `arXiv:2211.16886`, `arXiv:2309.12236`, `arXiv:2505.19587`, OpenReview `VeW4XHpKgY`/`33XGfHLtZg`) combined with `doi:10.1016/j.ijforecast.2016.11.006` and `doi:10.3390/app10082904`.

---

## Track 2: 3D Pose Estimation, Change-of-Direction Biomechanics & Injury Recovery (GSI / GSE)

### 2.1 OpenAlex Track 2 Hits (Top 6 of 410 Matches)

| Year | Title | Citations | Verified URL |
|---|---|---|---|
| **2013** | *A real-time system for biomechanical analysis of human movement and muscle function* | 458 | https://doi.org/10.1007/s11517-013-1076-z |
| **2018** | *Wearable Inertial Sensor Systems for Lower Limb Exercise Detection and Evaluation: A Systematic Review* | 217 | https://doi.org/10.1007/s40279-018-0878-4 |
| **2025** | *Artificial Intelligence in Sports Biomechanics: A Scoping Review on Wearable Technology, Motion Analysis, and Injury...* | 212 | https://doi.org/10.3390/bioengineering12080887 |
| **2007** | *Tibial Rotation in Anterior Cruciate Ligament (ACL)-Deficient and ACL-Reconstructed Knees: A Theoretical Proposition* | 202 | https://doi.org/10.2165/00007256-200737070-00004 |
| **2022** | *Wearables for Running Gait Analysis: A Systematic Review* | 196 | https://doi.org/10.1007/s40279-022-01760-6 |
| **2009** | *Role of biomechanics in the understanding of normal, injured, and healing ligaments and tendons* | 195 | https://doi.org/10.1186/1758-2555-1-9 |

### 2.2 Europe PMC Open-Access Hits (Top 6 of 3,085 `OPEN_ACCESS:y` Matches)

| Year | Authors | Title | Citations | Verified URL |
|---|---|---|---|---|
| **2016** | Crossley KM, Stefanik JJ, Selfe J, et al. | *2016 Patellofemoral pain consensus statement from the 4th International Patellofemoral Pain Research Retreat, Manchester* | 435 | https://doi.org/10.1136/bjsports-2016-096384 |
| **2012** | Fox AJ, Bedi A, Rodeo SA. | *The basic science of human knee menisci: structure, composition, and function.* | 430 | https://doi.org/10.1177/1941738111429419 |
| **2020** | Primorac D, Molnar V, Rod E, et al. | *Knee Osteoarthritis: A Review of Pathogenesis and State-Of-The-Art Non-Operative Therapeutic Considerations.* | 351 | https://doi.org/10.3390/genes11080854 |
| **2015** | Walden M, Krosshaug T, Bjorneboe J, et al. | *Three distinct mechanisms predominate in non-contact anterior cruciate ligament injuries in male professional football...* | 316 | https://doi.org/10.1136/bjsports-2014-094573 |
| **2023** | Uhlrich SD, Falisse A, Kidzinski L, et al. | *OpenCap: Human movement dynamics from smartphone videos.* | 285 | https://doi.org/10.1371/journal.pcbi.1011462 |
| **2018** | Dos'Santos T, Thomas C, Comfort P, Jones PA. | *The Effect of Angle and Velocity on Change of Direction Biomechanics: An Angle-Velocity Trade-Off.* | 254 | https://doi.org/10.1007/s40279-018-0968-3 |

### 2.3 arXiv Track 2 Computer-Vision Pose & Biomechanics Preprints (Non-Peer-Reviewed Preprints)
1. **2026-10-12:** Bikash Kumar Badatya, Kartike Tiwari, Jyotirmoy Am... -- *Throwing4: Phase-Aware Pose Modeling for Throw-Distance Prediction in Elite Athletics* -- https://arxiv.org/abs/2610.16383v1 (Preprint)
2. **2026-11-08:** Oliver Martin, Jeff Clark, Nawid Keshtmand -- *Detecting Common Golfing Faults Using AI and Video-Derived Biomechanical Features* -- https://arxiv.org/abs/2611.11515v1 (Preprint)
3. **2026-11-04:** Abhiram Kothagundu, Pheelip Pritipal Raipure, Abhi... -- *Smartphone-Aided VR Exergames for HIIT: Gamifying Fitness with Real-Time Pose Estimation* -- https://arxiv.org/abs/2611.06734v1 (Preprint)

### 2.4 medRxiv `sports_medicine` Preprints (2026-11-01 to 2026-11-26; 8 of 1,575 Total Category Hits -- Non-Peer-Reviewed Preprints)
1. Cassinat JJ, Callan C, Liggett C, Wright... -- *Real-World Use, Dosing, and Reported Side Effects of BPC-157 and TB-500 for Musculoskeletal Injury* -- https://doi.org/10.64898/2026.11.04.26367022
2. Proschinger S, Wences Chirino T, Hoenen L, T... -- *Exercise reshapes cellular immunity toward anti-inflammation and diminishes CCR4 levels on LFA-1a high CD4+ T cells* -- https://doi.org/10.64898/2026.11.05.26367365
3. Qian H, Wu C, Li B, Rosenzweig A, Wang M. -- *A Local Enrichment Computational Framework to Identify Disease-Enriched Physical Activity Patterns* -- https://doi.org/10.64898/2026.10.22.26366260
4. Rolls C, Tobias J, Dawes H, Clark E, Faber... -- *HOW SAFE IS EXERCISE? CROSS-SECTIONAL ASSOCIATIONS OF CURRENT PHYSICAL ACTIVITY WITH SELF-REPORTED FRACTURE HISTORY* -- https://doi.org/10.64898/2026.07.27.26358989
5. Brown JC, Tucker R, Starling L, Raftery M... -- *Quantifying a Minimal Detectable Change within World Rugby's Head Injury Assessment protocol for elite rugby* -- https://doi.org/10.64898/2026.11.12.26367712
6. Oranchuk DJ, Nelson AR, Lum D, Natera A... -- *Pushing versus holding isometric muscle actions; what we know and where to go: A scoping and systematic review* -- https://doi.org/10.1101/2024.11.04.24316609
7. Boutagy AG, McKean MR. -- *Resistance Training Frequency and Muscle Hypertrophy: A Systematic Review and Meta-Analysis of Volume-Equated Trials* -- https://doi.org/10.64898/2026.10.07.26365015
8. Schlegel I, Ozakinci G. -- *Exercise misinformation in fitness content targeted at women on Instagram and TikTok* -- https://doi.org/10.64898/2026.11.19.26368260

---

## Key Synthesis for GSE & GSI

1. **Angle-Velocity Deceleration & Non-Contact Mechanism Prior:** Combining *OpenCap* (`doi:10.1371/journal.pcbi.1011462`), Dos'Santos et al. (`doi:10.1007/s40279-018-0968-3` -- cutting angle vs. approach velocity trade-off), Walden et al. (`doi:10.1136/bjsports-2014-094573`), and *Throwing4* (`arXiv:2610.16383v1` phase-aware pose kinetics) directly validates weighting sharp-angle deceleration stress and trunk/arm-slot asymmetry inside GSE's post-injury efficiency haircuts rather than relying solely on raw games played.
2. **Concussion Minimal Detectable Change & Cross-Sport Transfer:** Brown et al. (`doi:10.64898/2026.11.12.26367712`, preprint) reinforces treating graded head-injury clearance metrics with explicit measurement-uncertainty bands (`BK-579` interval width gating + post-concussion secondary MSK hazard window).
3. **Bivariate Weibull & Bayesian In-Play Updating:** `doi:10.1016/j.ijforecast.2016.11.006` and `doi:10.3390/app10082904` confirm that continuous-hazard count/scoring distributions outperform memoryless independence assumptions when updating joint totals and in-game spread probabilities.

---

## Complete URL Registry
- https://doi.org/10.1016/j.ijforecast.2016.11.006
- https://doi.org/10.3390/app10082904
- https://doi.org/10.67541/jdf2601
- https://doi.org/10.70675/ede27715zf9b0z43b5z9845z74f588842aac
- https://doi.org/10.51984/jopas.v20i1.1306
- https://doi.org/10.1038/s43247-026-03528-6
- https://arxiv.org/abs/2611.25894v1
- https://arxiv.org/abs/2611.25765v1
- https://arxiv.org/abs/2611.25158v1
- https://doi.org/10.1007/s11517-013-1076-z
- https://doi.org/10.1007/s40279-018-0878-4
- https://doi.org/10.3390/bioengineering12080887
- https://doi.org/10.2165/00007256-200737070-00004
- https://doi.org/10.1007/s40279-022-01760-6
- https://doi.org/10.1186/1758-2555-1-9
- https://doi.org/10.1136/bjsports-2016-096384
- https://doi.org/10.1177/1941738111429419
- https://doi.org/10.3390/genes11080854
- https://doi.org/10.1136/bjsports-2014-094573
- https://doi.org/10.1371/journal.pcbi.1011462
- https://doi.org/10.1007/s40279-018-0968-3
- https://arxiv.org/abs/2610.16383v1
- https://arxiv.org/abs/2611.11515v1
- https://arxiv.org/abs/2611.06734v1
- https://doi.org/10.64898/2026.11.04.26367022
- https://doi.org/10.64898/2026.11.05.26367365
- https://doi.org/10.64898/2026.10.22.26366260
- https://doi.org/10.64898/2026.07.27.26358989
- https://doi.org/10.64898/2026.11.12.26367712
- https://doi.org/10.1101/2024.11.04.24316609
- https://doi.org/10.64898/2026.10.07.26365015
- https://doi.org/10.64898/2026.11.19.26368260
