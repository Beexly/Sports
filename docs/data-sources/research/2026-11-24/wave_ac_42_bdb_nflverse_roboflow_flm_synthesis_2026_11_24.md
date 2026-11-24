# Wave AC Synthesis & Benchmarks: 42 BDB 2022-2027, nflverse, Roboflow, HuggingFace & Kaggle Sources (2026-11-24)

- **Exact Submitted URL Count**: `42` (`2` HTTP-404 paste artifacts cleanly documented as `nflverse/nflv` and `nflverse/nflreadpyerse-data`; `nflverse/nflverse-pfr` GPL-3.0, HuggingFace `CC-BY-NC-4.0`, and Kaggle `CC-BY-NC-4.0` quarantined to research/clean-room math only)
- **Additive LanceDB Mind Index**: `20350` docs (`native_lancedb=True`)
- **Equation Matrix Sync**: `10077` equations (`EQ-WAC-001`..`EQ-WAC-010`, `matrix_sha256=b6abca6f8dec5ae2...`)

## 1. Benchmark 1: Will Rice Frame-First Out-of-Class WR/TE Separation (Train Draft <= 2021, Test >= 2022)
- **REL-02 Fan-Out Guard**: `ratio=0.1985` (`total_matched=346`)
- **Model A (Frame-First Height/Weight/BMI)**: `n_oos=89`, `RMSE=0.49448`, `rho=0.62041`
- **Model B (40-yd + Draft Pick)**: `n_oos=65`, `RMSE=0.55797`, `rho=0.41366`
- **Model C (1-Rep Cone + Shuttle)**: `n_oos=20`, `RMSE=0.59749`, `rho=0.40000`

## 2. Benchmark 2: BDB 2025 Man vs Zone, Play-Action & Unblocked Pressure (`n=16,124` plays)
- **Man vs Zone EPA**: Man `-0.01205` (`n=4145`) vs Zone `-0.03770` (`n=10969`, `BH-q=0.072554`)
- **Play-Action Dropback EPA**: PA `0.09739` vs Non-PA `-0.04986` (`BH-q=0.0`)
- **Unblocked Pressure EPA**: `-0.57058` vs Blocked `0.03090` (`BH-q=0.0`)

## 3. Benchmark 3 & 4: 2026 Punts (`1,153`), Rookie Inactivity (`kaggle_bdb2027`) & Physics Proofs
- **2026 Backed-Up Punt EPA (`yl >= 65`)**: `0.02782` (`n=624`, inside-20 rate `0.1635`)
- **Rookie Season Availability (`>= 4` roster wks, `n=1540`)**: `0.5065` fraction with `>= 1` inactive/IR week
- **Kernel Proofs**: DLT Homography RMSE `0.0`, Bounded Voronoi Area `25.6859 sq_yds`, Edge Bend Lean `71.894 deg`, Route IU `0.793245`, Residual-CV FLM ADE `0.3`, T7 Lift `0.80556`.

## 4. Complete 42 Submitted URL Audit
1. `https://github.com/nflverse/nflverse-pfr` | `lic=GPL-3.0` | `prod=False` | `status=RESEARCH_LEARN_ONLY_GPL3` | Pro-Football-Reference advanced stats/snaps scraper schema; GPL-3.0 strictly isolated from commercial runtime.
2. `https://github.com/roboflow/sports` | `lic=MIT` | `prod=True` | `status=WIRED_CLEAN_ROOM_PYTHON` | Planar SVD Direct Linear Transform ViewTransformer homography projection to NFL field coordinates.
3. `https://github.com/roboflow/supervision` | `lic=MIT` | `prod=True` | `status=WIRED_EXECUTABLE` | Roboflow ByteTrack/Detections computer-vision player tracking velocity wrapper.
4. `https://github.com/natehawk2/NFL-Big-Data-Bowl-2022` | `lic=NONE_STATED` | `prod=False` | `status=RESEARCH_LEARN_ONLY_NONCOMMERCIAL` | Special-teams punt hang time, gunner separation & muffed-punt EPA/WPA risk baseline.
5. `https://github.com/getstrained/bdb-strain` | `lic=NONE_STATED` | `prod=False` | `status=RESEARCH_LEARN_ONLY_NONCOMMERCIAL` | Pass-rush STRAIN = -d(dist_QB)/dt / dist_QB continuous closing-rate metric.
6. `https://github.com/mpchang/uncovering-missed-tackle-opportunities` | `lic=NONE_STATED` | `prod=False` | `status=RESEARCH_LEARN_ONLY_NONCOMMERCIAL` | Boundary-reflected bounded Voronoi ball-carrier pitch control & pursuit window detector.
7. `https://github.com/maddyelwood/BDB2025` | `lic=NONE_STATED` | `prod=False` | `status=RESEARCH_LEARN_ONLY_NONCOMMERCIAL` | Tight-end pre-snap motion box lane Shoelace polygon area metric.
8. `https://github.com/dgrifka/nfl_motion_coverage_overlap` | `lic=NONE_STATED` | `prod=False` | `status=RESEARCH_LEARN_ONLY_NONCOMMERCIAL` | Pre/post-motion Man vs Zone spatial coverage overlap & volatility.
9. `https://github.com/rembertdesigns/nfl-big-data-bowl-2026` | `lic=MIT` | `prod=True` | `status=INGESTED_BDB26_PIPELINE_REF` | Pre-snap formation & play-outcome pipeline verified on kaggle_sumersupplement_bdb26_zone1.parquet.
10. `https://github.com/VirtualVale/04_kaggleNFL_trajectory_prediction` | `lic=MIT` | `prod=True` | `status=INGESTED_TRAJECTORY_REF` | Multi-player spatial target displacement feature engineering pattern.
11. `https://github.com/rocinc/NFL-Trajectory-Prediction` | `lic=NONE_STATED` | `prod=False` | `status=RESEARCH_LEARN_ONLY_NONCOMMERCIAL` | 30-frame masked seq2seq ADE/FDE & RMSE trajectory forecasting formulation.
12. `https://github.com/nflverse/ngs-data` | `lic=MIT` | `prod=True` | `status=WIRED_WAREHOUSE_CORE` | Official nflverse Next Gen Stats receiving/rushing/passing parquet warehouse feed.
13. `https://github.com/sportsdataverse/sportsdataverse-py` | `lic=MIT` | `prod=True` | `status=WIRED_EXECUTABLE` | Multi-sport tidy play-by-play, box score, and roster Python loader.
14. `https://github.com/nflverse/nfl4th` | `lic=MIT` | `prod=True` | `status=WIRED_CLEAN_ROOM_PYTHON` | 4th-down Go/FG/Punt/2pt Win Probability decision model (MIT verified in LICENSE.md).
15. `https://github.com/nflverse/nflseedR` | `lic=MIT` | `prod=True` | `status=WIRED_CLEAN_ROOM_PYTHON` | Season playoff clinching, elimination, and Week 16-18 motivation state model.
16. `https://github.com/nflverse/nflfastR` | `lic=MIT` | `prod=True` | `status=WIRED_WAREHOUSE_CORE` | EPA, CPOE, WP, xYAC, and xPass NFL play-by-play feature core.
17. `https://github.com/nflverse/nflv` | `lic=UNKNOWN_404_PASTE_ARTIFACT` | `prod=False` | `status=HTTP_404_PASTE_SPLIT_MAPPED_TO_NFLVERSE_DATA` | Prompt paste artifact split from nflverse/nflverse-data + nflverse/nflreadpy; verified HTTP 404 via GitHub API and mapped cleanly to canonical nflverse/nflverse-data.
18. `https://github.com/nflverse/nflreadpyerse-data` | `lic=UNKNOWN_404_PASTE_ARTIFACT` | `prod=False` | `status=HTTP_404_PASTE_INTERLEAVE_MAPPED` | Prompt paste interleave of nflreadpy + nflverse-data; verified HTTP 404 via GitHub API and mapped cleanly to canonical nflverse/nflreadpy + nflverse/nflverse-data.
19. `https://github.com/ChristianVaikona/nfl-bdb-2027` | `lic=MIT` | `prod=True` | `status=INGESTED_BDB27_STARTER_REF` | OL Combine BDB 2027 repo skeleton (verified src/features.py & src/models.py are empty placeholders).
20. `https://github.com/Hermes-25/nfl-bdb-2027-mirror-recovery` | `lic=NONE_STATED` | `prod=False` | `status=RESEARCH_LEARN_ONLY_NONCOMMERCIAL` | Rookie OL mirror-drill reversal-loss kinematics & honest null-result Brier guard (0.0846 vs 0.0837).
21. `https://github.com/ahanjain97-prog/bdb2027-drive-plus` | `lic=NONE_STATED` | `prod=False` | `status=RESEARCH_LEARN_ONLY_NONCOMMERCIAL` | Frozen DB Drive+ (100 + 10z) post-turn speed zone-match grade & split-half cosine fingerprint novelty.
22. `https://github.com/KaushalSingh-2007/nfl-big-data-bowl-2027` | `lic=NONE_STATED` | `prod=False` | `status=RESEARCH_LEARN_ONLY_NONCOMMERCIAL` | Whole-route speed CV & straightness ratio receiving transfer metrics.
23. `https://github.com/takayuki-0127/bdb2027-combine-transfer` | `lic=NONE_STATED` | `prod=False` | `status=RESEARCH_LEARN_ONLY_NONCOMMERCIAL` | WR peak-speed Combine-to-NFL transfer (r=0.66) vs unreliable 10Hz sensor start; 29-route SOE shrinkage.
24. `https://github.com/will-rice/bdb-2027` | `lic=Apache-2.0` | `prod=True` | `status=WIRED_CLEAN_ROOM_PYTHON` | Frame First out-of-class WR anthropometric (height/weight/BMI) separation model outperforming stopwatch & 1-rep drills.
25. `https://github.com/tdogukan470-jpg/nfl-bdb-2027` | `lic=MIT` | `prod=True` | `status=WIRED_CLEAN_ROOM_PYTHON` | Speed Travels 40yd exponential ODE kinematics & IDL top-speed pass-rush win-rate translation.
26. `https://github.com/rajm012/nfl-kaggle` | `lic=MIT` | `prod=True` | `status=WIRED_CLEAN_ROOM_FIREWALL` | Pre-registered Holm-adjusted LMM null-transfer firewall preventing overfitting to single-rep drill noise.
27. `https://github.com/ddrisco11/nfl-big-data-bowl-2027` | `lic=NONE_STATED` | `prod=False` | `status=RESEARCH_LEARN_ONLY_NONCOMMERCIAL` | Continuous time-integrated normalized Shannon entropy across 6 route families measuring deception.
28. `https://github.com/Abdelhaleem1/nfl-big-data-bowl-2027-docs` | `lic=NONE_STATED` | `prod=False` | `status=RESEARCH_LEARN_ONLY_NONCOMMERCIAL` | 9-table BDB 2027 relational data contract & REL-02 1:N tracking fan-out multiplication guard.
29. `https://github.com/Ro-Yadav/USC-NFL-Big-Data-Bowl-2027` | `lic=NONE_STATED` | `prod=False` | `status=RESEARCH_LEARN_ONLY_NONCOMMERCIAL` | Rookie injury projection (~1 in 4 rookies >=4 games) & Spearman-Brown 1-to-2 rep ICC (0.18-0.32) attenuation.
30. `https://github.com/sports-data-hq/big-data-bowl-2027-starter` | `lic=MIT` | `prod=True` | `status=INGESTED_JOIN_CONTRACT_REF` | GSIS-keyed regular-season NGS/PBP target ingestion contract for Combine prospect evaluation.
31. `https://huggingface.co/Nabidnur/bdb2027-combine-flm` | `lic=CC-BY-NC-4.0` | `prod=False` | `status=RESEARCH_LEARN_ONLY_NONCOMMERCIAL` | MotionBench Residual-on-CV forecasting & T7 conformal calibrated draft-rule net benefit math (weights quarantined).
32. `https://github.com/bpapiernik/NFL-Big-Data-Bowl-2027` | `lic=NONE_STATED` | `prod=False` | `status=RESEARCH_LEARN_ONLY_NONCOMMERCIAL` | BDB 2027 Combine exploratory distributions & career success schema reference.
33. `https://github.com/mullenrd/BDB-2027` | `lic=NONE_STATED` | `prod=False` | `status=RESEARCH_LEARN_ONLY_NONCOMMERCIAL` | R Combine tracking & multi-season 2023-2025 game_tracking exploration baseline.
34. `https://github.com/nflverse/nflreadpy` | `lic=MIT` | `prod=True` | `status=WIRED_EXECUTABLE` | Official Python nflverse parquet/CSV data loader.
35. `https://www.kaggle.com/competitions/nfl-big-data-bowl-2027` | `lic=CC-BY-NC-4.0` | `prod=False` | `status=RESEARCH_LEARN_ONLY_NONCOMMERCIAL` | Kaggle BDB 2027 competition overview (510 Combine prospects paired with 22.65M regular-season tracking frames).
36. `https://www.kaggle.com/competitions/nfl-big-data-bowl-2027/data` | `lic=CC-BY-NC-4.0` | `prod=False` | `status=RESEARCH_LEARN_ONLY_NONCOMMERCIAL` | 9-file BDB 2027 dataset schema audited against local kaggle_bdb2027_public_enrichment_zone1.parquet.
37. `https://www.kaggle.com/code/monyzliang/the-first-step-is-a-mirage-nfl-bdb-2027` | `lic=CC-BY-NC-4.0` | `prod=False` | `status=RESEARCH_LEARN_ONLY_NONCOMMERCIAL` | First-step onset tracking mirage due to 10Hz start-detection noise; modeled via Spearman-Brown attenuation.
38. `https://www.kaggle.com/code/athishrs/bdb27-clock-trenches-tape` | `lic=CC-BY-NC-4.0` | `prod=False` | `status=RESEARCH_LEARN_ONLY_NONCOMMERCIAL` | Internal trench clock & time-to-pressure curve aligned with snap-to-arc-apex timing.
39. `https://www.kaggle.com/code/kazuhiro3381/bdb2027-bend-beats-burst` | `lic=CC-BY-NC-4.0` | `prod=False` | `status=RESEARCH_LEARN_ONLY_NONCOMMERCIAL` | Edge rusher centripetal bend angle & curvature efficiency outperforming straight-line burst.
40. `https://github.com/tejrai07/kaggle-NFL-BIG-data-bowl-2027` | `lic=NONE_STATED` | `prod=False` | `status=RESEARCH_LEARN_ONLY_NONCOMMERCIAL` | Pre-registered audit quantifying Combine sprint top-speed ICC=0.96 vs tau=0.36 & 10yd split r=0.45.
41. `https://github.com/BROCKUGANDA/shadowline` | `lic=MIT` | `prod=True` | `status=WIRED_CLEAN_ROOM_PYTHON` | Shadowline DB DRR change-of-direction efficiency, Benjamini-Hochberg FDR, and GroupKFold isolation.
42. `https://github.com/Jopared/bdb2027-trench-matchup` | `lic=MIT` | `prod=False` | `status=RESEARCH_LEARN_ONLY_NONCOMMERCIAL` | Pre-registered 46,193-rep OL-DL engaged trench matchup GLM & draft-capital controls.
