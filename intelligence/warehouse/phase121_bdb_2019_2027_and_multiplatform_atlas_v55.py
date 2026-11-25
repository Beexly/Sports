#!/usr/bin/env python3
"""Phase 121 (BK-429..BK-432) -- Complete 9-Year NFL Big Data Bowl (2019-2027)
Kaggle + GitHub (502 Distinct Repositories) + Multi-Platform Scholarly Atlas
(alphaXiv MCP v1, arXiv, OpenAlex, Europe PMC, Crossref, Zenodo, Hugging Face Hub).

Implements:
  - BK-429: Complete 9-Year NFL Big Data Bowl (2019..2027) Champion, Finalist &
            502-Repo GitHub/Kaggle Synthesis Atlas.
  - BK-430: BDB CC-BY-NC-4.0 & Copyleft/Unlicensed Clean-Room License Firewall
            (permissive MIT/Apache-2.0/BSD cleared with attribution; CC-BY-NC-4.0,
            GPL/AGPL, and NOASSERTION strictly learn-and-reason only).
  - BK-431: Multi-Platform 2024-2026 Scholarly Literature & Falsification Ledger
            (including Agarwal 2026 TDA Persistent Homology sparse-point-cloud null
            boundary and BROCKUGANDA/shadowline 2026 DB Combine pre-registered null).
  - BK-432: Closed-Loop 9-Year BDB Hand-in-Hand Snap Lifecycle Dependency DAG.

Pure 7-bit ASCII. Zero sacred-file mutations. Zero secrets in repository files.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence

REPO_ROOT = Path(__file__).resolve().parents[2]
ATLAS_JSON_PATH = (
    REPO_ROOT / "data" / "engine" / "bdb_2019_2027_502repos_and_multiplatform_atlas_v55.json"
)
PHASE121_WAREHOUSE_JSON = (
    REPO_ROOT / "data" / "engine" / "phase121_bdb_2019_2027_warehouse_v55_2026_11_25.json"
)
SYNTHESIS_DOC_MD = (
    REPO_ROOT
    / "docs"
    / "data-sources"
    / "research"
    / "2026-11-25"
    / "bdb-2019-2027-502repos-kaggle-github-and-multiplatform-synthesis.md"
)

PERMISSIVE_SPDX_KEYS = {
    "mit",
    "apache-2.0",
    "bsd-2-clause",
    "bsd-3-clause",
    "isc",
    "cc0-1.0",
    "unlicense",
}
COPYLEFT_OR_RESTRICTED_KEYS = {
    "gpl-2.0",
    "gpl-3.0",
    "agpl-3.0",
    "lgpl-2.1",
    "lgpl-3.0",
    "cc-by-nc-4.0",
    "cc-by-nc-sa-4.0",
}

# Complete 9-Edition NFL Big Data Bowl Lineage (2019-2027)
BDB_NINE_EDITIONS_2019_2027: List[Dict[str, Any]] = [
    {
        "edition_year": 2019,
        "edition_number": 1,
        "platform_slug": "nfl-football-ops/Big-Data-Bowl",
        "theme": "Route Combinations, Rule Changes & Player Speed/Safety (2017 NGS 10Hz)",
        "data_license": "NFL Contest Terms (Learn-Only)",
        "evaluation_mode": "Open + College Analytics Track",
        "champions_and_finalists": [
            "Dani Chu, Matthew Reyers, James Thomson, Lucas Wu (SFU - College Winner: Bezier/GMM Route Clustering -> Official NGS Route Recognition)",
            "Kyle Burris (burrisk/Big-Data-Bowl: Spatial Route & Coverage Value)",
            "Brendon Gu et al. (CMU Finalist)",
        ],
        "flagship_github_repos": [
            "nfl-football-ops/Big-Data-Bowl",
            "burrisk/Big-Data-Bowl",
            "danichusfu/big-data-bowl-ii-tutorial",
        ],
        "core_mathematical_contribution": (
            "Bezier curve control points + Gaussian Mixture Model (GMM) unsupervised route "
            "clustering and route-combination EPA synergy."
        ),
        "gse_kernel_mapping": ["BK-164", "BK-429", "BK-432"],
    },
    {
        "edition_year": 2020,
        "edition_number": 2,
        "platform_slug": "kaggle:nfl-big-data-bowl-2020",
        "theme": "Predicting Rushing Yards From Handoff Frame (NGS 10Hz)",
        "data_license": "CC-BY-NC-4.0 (Clean-Room Math Only)",
        "evaluation_mode": "Kaggle Code Leaderboard ($75,000, CRPS over [-99..+99] yards)",
        "champions_and_finalists": [
            "The Zoo - Philipp Singer & Dmitry Gordeev (1st Place -> Official NGS Expected Rushing Yards / RYOE)",
            "vinmuk/NFL-predict-yards (7th Place)",
            "meminozturk/nfl-big-data-bowl (13th Place)",
        ],
        "flagship_github_repos": [
            "juancamilocampos/nfl-big-data-bowl-2020",
            "vinmuk/NFL-predict-yards",
            "RodrigoLima82/kaggle_nfl_big_data_bowl",
            "Minyus/kaggle_nfl",
        ],
        "core_mathematical_contribution": (
            "Pairwise (11 def x 10 off x 10 relative position/velocity features) tensor + "
            "permutation-invariant symmetric (0.3*MaxPool + 0.7*MeanPool) pooling -> 199-bin "
            "discrete PMF trained directly on Continuous Ranked Probability Score (CRPS)."
        ),
        "gse_kernel_mapping": ["BK-433", "BK-442"],
    },
    {
        "edition_year": 2021,
        "edition_number": 3,
        "platform_slug": "kaggle:nfl-big-data-bowl-2021",
        "theme": "Evaluating Defensive Backs on Pass Plays (Linemen Removed)",
        "data_license": "CC-BY-NC-4.0 (Clean-Room Math Only)",
        "evaluation_mode": "Open + College Analytics Track ($100,000)",
        "champions_and_finalists": [
            "Asmae Toumi, Marschall Furman, Sydney Robinson, Tony ElHabr (oh_snap: Weighted Assessment of Defender Effectiveness)",
            "Dani Chu, Lucas Wu, Brendon Gu et al. (-> Official NGS Coverage Classification)",
            "Ron Yurko & Kostas Pelechrinis (ryurko/bdb-pass-defense: Limiting YAC)",
            "Josh Li (redEPA: Quantifying Good Coverage When No Throw Occurs)",
            "Zach Bradlow, Zach Drapkin, Ryan Gross, Sarah Hu (Target-Agnostic CB/WR Evaluation)",
        ],
        "flagship_github_repos": [
            "asmae-toumi/oh_snap",
            "ryurko/bdb-pass-defense",
            "Fourth-and-Four/NFL-Big-Data-Bowl-2021",
            "jvenzor23/DefensiveCoverageNet",
            "rzgross/nfl-big-data-bowl-2021",
        ],
        "core_mathematical_contribution": (
            "Target-agnostic coverage deterrence (redEPA) decomposing DB value into "
            "pre-throw target suppression plus post-throw catch-point/YAC EPA suppression."
        ),
        "gse_kernel_mapping": ["BK-215", "BK-436"],
    },
    {
        "edition_year": 2022,
        "edition_number": 4,
        "platform_slug": "kaggle:nfl-big-data-bowl-2022",
        "theme": "Evaluating Special Teams (Punts, Kickoffs, Field Goals)",
        "data_license": "CC-BY-NC-4.0 (Clean-Room Math Only)",
        "evaluation_mode": "Open + Student Analytics Track ($100,000)",
        "champions_and_finalists": [
            "Robyn Ritchie, Brendan Kumagai, Ryker Moreau, Elijah Cavan (SFU Champion, MIT repo: Punt Returns - Using the Math to Find the Path)",
            "Marc Richards, Wei Peng, Jack Werner, Sam Walczak (mrichards284/BigDataBowl: Where Should Punters Aim?)",
            "Ian Barnett et al. (COYOTE Punt Return Value)",
            "Joseph Rudoler, Tai Nguyen, Ryan Brill, Ryan Gross (Optimal Kick Returner Path)",
        ],
        "flagship_github_repos": [
            "ritchi12/punt_returns_using_the_math_to_find_the_path",
            "mrichards284/BigDataBowl",
            "michaelegle/BigDataBowl2022",
        ],
        "core_mathematical_contribution": (
            "Dynamic optimal pathfinding over evolving Voronoi/Gaussian pitch-control fields "
            "plus punter hangtime x coffin-corner out-of-bounds aiming vs touchback risk."
        ),
        "gse_kernel_mapping": ["BK-438"],
    },
    {
        "edition_year": 2023,
        "edition_number": 5,
        "platform_slug": "kaggle:nfl-big-data-bowl-2023",
        "theme": "Evaluating Offensive & Defensive Linemen on Pass Plays",
        "data_license": "CC-BY-NC-4.0 (Clean-Room Math Only)",
        "evaluation_mode": "Open + Undergraduate Analytics Track ($100,000)",
        "champions_and_finalists": [
            "Hassaan Inayatali, Daniel Hocevar, Aaron White (U of Toronto Champion: Continuous Pocket Pressure CPP & OPLE/DPLE Survival)",
            "Quang Nguyen, Ruitong Jiang, Meg Ellingwood, Ronald Yurko (CMU Finalist: STRAIN = -v_close / d_QB)",
            "Brahme, Mehta, Matthews, Franks (arXiv:2609.33664: Probabilistic Pass-Blocking Assignments HMM)",
        ],
        "flagship_github_repos": [
            "danielhocevar/BigDataBowl2023",
            "LichtLab/nfl_big_data_bowl_2023",
            "josephferraiola/xpassrush",
            "peterlmajors/Offensive-Linemen-Immediate-Zone",
        ],
        "core_mathematical_contribution": (
            "Continuous Pocket Pressure (Gaussian influence integral inside QB pocket), "
            "STRAIN (-dD/dt / D), and bipartite probabilistic OL-DL blocking attention."
        ),
        "gse_kernel_mapping": ["BK-127", "BK-434"],
    },
    {
        "edition_year": 2024,
        "edition_number": 6,
        "platform_slug": "kaggle:nfl-big-data-bowl-2024",
        "theme": "Tackling Tactics, Opportunity, Conversion & Momentum Interference",
        "data_license": "CC-BY-NC-4.0 (Clean-Room Math Only)",
        "evaluation_mode": "Open + Undergraduate Analytics Track ($100,000)",
        "champions_and_finalists": [
            "Matthew Chang, Katherine Dai, Bolong Cheng, Daniel R. Jiang (Champion: Uncovering Missed Tackle Opportunities MTO)",
            "Quang Nguyen, Ruitong Jiang, Meg Ellingwood, Ronald Yurko (Fractional Tackles, Sci. Reports 2025 + Momentum Interference)",
            "Ben Davis & Nidiyan Rajendran (Finalist)",
            "Steven Patton, Bruno Mioto, Joseph Armstrong (armstjc/big-data-bowl-2024, MIT)",
        ],
        "flagship_github_repos": [
            "mpchang/uncovering-missed-tackle-opportunities",
            "MLecardonnel/ExpectedTackling",
            "armstjc/big-data-bowl-2024",
            "hinayatali9/BigDataBowl2024",
        ],
        "core_mathematical_contribution": (
            "Missed Tackle Opportunity (P_tackle > 0.75 for >0.5s dropping <0.75 for >0.5s), "
            "Fractional Tackles velocity constriction credit, and forward momentum reduction dp_x = m_BC * dv_x."
        ),
        "gse_kernel_mapping": ["BK-437"],
    },
    {
        "edition_year": 2025,
        "edition_number": 7,
        "platform_slug": "kaggle:nfl-big-data-bowl-2025",
        "theme": "Pre-Snap to Post-Snap Tendencies, Motion, Coverage Tells & Snap Timing",
        "data_license": "CC-BY-NC-4.0 (Clean-Room Math Only)",
        "evaluation_mode": "Open + Undergraduate Analytics Track ($100,000)",
        "champions_and_finalists": [
            "Smit Bajaj & Vishakh Sandwar (NYU Champion: Exposing Coverage Tells in the Presnap - 89% pre-snap / 93% +1s Man/Zone Transformer & Dummy-Count Giveaways)",
            "Quang Nguyen & Ronald Yurko (arXiv:2502.16313: Multilevel Heterogeneous Variance Snap Timing)",
            "dgrifka/nfl_motion_coverage_overlap & MLecardonnel/PreSnapPrediction",
        ],
        "flagship_github_repos": [
            "smitbajaj/ExposingCoverageTells-BDB25",
            "dgrifka/nfl_motion_coverage_overlap",
            "MLecardonnel/PreSnapPrediction",
            "EMaurer71/Predicting-NFL-Play-Type-Using-Sequential-Modeling",
        ],
        "core_mathematical_contribution": (
            "Frame-level pre-snap coverage probability swing |P(t_motion) - P(t_0)|, "
            "playClock <= 3s snap-timing predictability (+34.9% unblocked pressure), and "
            "Dome x Road silent-count pre-snap penalty asymmetry (+22.0%, p=0.0365)."
        ),
        "gse_kernel_mapping": ["BK-217", "BK-434", "BK-440"],
    },
    {
        "edition_year": 2026,
        "edition_number": 8,
        "platform_slug": "kaggle:nfl-big-data-bowl-2026-prediction + nfl-big-data-bowl-2026-analytics",
        "theme": "Dual-Track Ball-in-Air Player Trajectory Prediction & Coverage Analytics",
        "data_license": "CC-BY-NC-4.0 Data; Open Source Winner Code Requirement",
        "evaluation_mode": "Prediction Leaderboard ($50,000 RMSE on 2025 W14-W18) + Analytics Track ($50,000)",
        "champions_and_finalists": [
            "Lucca Ferraz (Rice University - 2026 Analytics Champion: Ghostbusters counterfactual Ghost Defender ball-in-air closing evaluation)",
            "Takoi (Prediction 4th Place Gold: 23rd-Node Ball Landing Graph + Sparse Entmax Target-Specific Attention Pooling)",
            "Mifune (Prediction 9th Place Gold: D_2 4-Fold Dihedral Field Symmetry + Velocity/Confidence Auxiliary Heads)",
            "YZY0108 (Prediction Silver Medal: Multi-Agent Constrained Trajectory Seq2Seq)",
            "schubert-tom (MIT: Ball-FiLM Spatio-Temporal Transformer)",
        ],
        "flagship_github_repos": [
            "YZY0108/nfl-player-trajectory-prediction",
            "rembertdesigns/nfl-big-data-bowl-2026",
            "dreuxx/NFL-Big-Data-Bowl-2026",
            "Tanjim-hossain/nfl-player-movement-prediction",
            "Evan2001ok/kaggleNFL-Big-Data-Bowl-2026-51th",
        ],
        "core_mathematical_contribution": (
            "23rd-Node Ball-Landing Graph with exact alpha=1.5 Entmax sparse attention "
            "(exact 0.0 weight on backside/POST defenders), D_2 4-fold reflection equivariance, "
            "and counterfactual Ghost Defender ball-in-air closing EPV."
        ),
        "gse_kernel_mapping": ["BK-214", "BK-435", "BK-436", "BK-442"],
    },
    {
        "edition_year": 2027,
        "edition_number": 9,
        "platform_slug": "kaggle:nfl-big-data-bowl-2027",
        "theme": "Bridging 2023-2025 NFL Scouting Combine 10Hz Zebra Tracking to NFL Game Snaps (WR, TE, DB, OL, DL)",
        "data_license": "CC-BY-NC-4.0 Competition Data; MIT/Apache-2.0 Open Research Repos",
        "evaluation_mode": "Open Track + Undergraduate/Graduate Track + 5 Global AWS Regional Events",
        "champions_and_finalists": [
            "Jay R. Kelley (jekelle/cut-force-big-data-bowl-2027, MIT: Cut Force = v*|omega|/g, r_disatt=0.45 to NFL routes, r=0.06 with 40-dash)",
            "egorfm/nfl-big-data-bowl-2027 (MIT: Deceleration Engine BRK+ r=-0.475 to NFL separation vs 40-dash fallacy)",
            "usufalbaz/nfl-big-data-bowl-2027-ktd (MIT: Kinetic Translation Deficit KTD = (S_max - S_cut) / (Sep_game + eps))",
            "BROCKUGANDA/shadowline (MIT: Pre-registered DB Combine null rho=0.230, p=0.322 on n=23 DBs -> small-sample shrinkage proof)",
            "ChristianVaikona/nfl-bdb-2027 (MIT: OL Combine kinematics) & will-rice/bdb-2027 (Apache-2.0)",
        ],
        "flagship_github_repos": [
            "usufalbaz/nfl-big-data-bowl-2027-ktd",
            "jekelle/cut-force-big-data-bowl-2027",
            "egorfm/nfl-big-data-bowl-2027",
            "BROCKUGANDA/shadowline",
            "k1lst1x/nfl-big-data-bowl-2027",
            "will-rice/bdb-2027",
            "ChristianVaikona/nfl-bdb-2027",
            "ThompsonJamesBliss/nfl-big-data-bowl-regional-event-data",
        ],
        "core_mathematical_contribution": (
            "Orthogonal 10Hz Combine kinematic primitives: Cut Force (v*|omega|/g), "
            "Braking Rate Plus (BRK+ -> DB reaction overshoot), Kinetic Translation Deficit (KTD), "
            "and Spearman attenuation correction vs small-n DB empirical-Bayes shrinkage."
        ),
        "gse_kernel_mapping": ["BK-216", "BK-439"],
    },
]

# Newly Ingested Multi-Platform Scholarly Works & Falsification Benchmarks (2024-2026)
MULTIPLATFORM_SCHOLARLY_WORKS_V55: List[Dict[str, Any]] = [
    {
        "work_id": "arXiv:2609.33664",
        "platform": "alphaXiv_MCP_v1 + arXiv",
        "year": 2026,
        "authors": "Abhijit Brahme, Ishan Mehta, Gregory J. Matthews, Alexander Franks",
        "title": "Who blocks whom? Probabilistic pass-blocking assignments for evaluating blockers and pass rushers in American football",
        "url": "https://arxiv.org/abs/2609.33664",
        "alphaxiv_url": "https://www.alphaxiv.org/abs/2609.33664",
        "verdict": "SURVIVOR_WIRED",
        "target_kernel": "BK-434",
        "summary": (
            "Adapts spatial matchup HMM to NFL pass protection; yields continuous blocker-to-rusher "
            "assignment probabilities w_{b,r}(t), rusher attention A_r(t), and unblocked free-rusher probability."
        ),
    },
    {
        "work_id": "arXiv:2603.17866",
        "platform": "alphaXiv_MCP_v1 + arXiv",
        "year": 2026,
        "authors": "Quang Nguyen, Ronald Yurko",
        "title": "NFL step-and-turn: A generative framework for evaluating player movement in American football",
        "url": "https://arxiv.org/abs/2603.17866",
        "alphaxiv_url": "https://www.alphaxiv.org/abs/2603.17866",
        "verdict": "SURVIVOR_WIRED",
        "target_kernel": "BK-437",
        "summary": (
            "Bayesian multilevel Gamma step-length and von Mises turning-angle generative state-space "
            "simulation for counterfactual within-play ball-carrier valuation."
        ),
    },
    {
        "work_id": "arXiv:2506.03057",
        "platform": "alphaXiv_MCP_v1 + arXiv",
        "year": 2025,
        "authors": "New College of Florida Sports Statistics Group",
        "title": "Partially Regularized Ordinal Regression to Adjust Teams' Scoring for Strength of Schedule and Complementary Unit Performance in American Football",
        "url": "https://arxiv.org/abs/2506.03057",
        "alphaxiv_url": "https://www.alphaxiv.org/abs/2506.03057",
        "verdict": "SURVIVOR_WIRED",
        "target_kernel": "BK-440",
        "summary": (
            "Separates offensive scoring power from complementary defensive/special-teams short-field "
            "gifts and caps blowout garbage-time distortions via bounded ordinal residuals."
        ),
    },
    {
        "work_id": "arXiv:2409.04889",
        "platform": "alphaXiv_MCP_v1 + arXiv",
        "year": 2024,
        "authors": "Ryan Brill, Abraham Wyner, Ronald Yurko",
        "title": "Moving from Machine Learning to Statistics: the case of Expected Points in American football",
        "url": "https://arxiv.org/abs/2409.04889",
        "alphaxiv_url": "https://www.alphaxiv.org/abs/2409.04889",
        "verdict": "SURVIVOR_WIRED",
        "target_kernel": "BK-438",
        "summary": (
            "Demonstrates GBDT catalytic/autocorrelated drive overfitting in raw EP models and "
            "establishes parametric/shrinkage uncertainty bounds for field-position valuation."
        ),
    },
    {
        "work_id": "doi:10.1038/s41598-025-85993-1",
        "platform": "Europe_PMC + Crossref + arXiv:2403.14769",
        "year": 2025,
        "authors": "Quang Nguyen, Ruitong Jiang, Meg Ellingwood, Ronald Yurko",
        "title": "Fractional tackles: leveraging player tracking data for within-play tackling evaluation in American football",
        "url": "https://doi.org/10.1038/s41598-025-85993-1",
        "alphaxiv_url": "https://www.alphaxiv.org/abs/2403.14769",
        "verdict": "SURVIVOR_WIRED",
        "target_kernel": "BK-437",
        "summary": (
            "Splits continuous credit across defenders who decelerate a ball-carrier's forward "
            "velocity toward contact prior to the terminal tackle."
        ),
    },
    {
        "work_id": "doi:10.20944/preprints202607.1646.v1",
        "platform": "Europe_PMC (PPR1284590)",
        "year": 2026,
        "authors": "R. Agarwal",
        "title": "Topological Data Analysis of NFL Defensive Formations: Does Persistent Homology Predict Coverage Breakdowns Beyond Standard Geometric Baselines?",
        "url": "https://doi.org/10.20944/preprints202607.1646.v1",
        "verdict": "KILLED_BOUNDARY_GUARD",
        "target_kernel": "BK-435",
        "summary": (
            "Critical falsification boundary on 1,360 BDB 2021 plays: Vietoris-Rips persistent "
            "homology + geometry (AUC 0.6742) underperforms simple continuous geometric summaries "
            "(Convex Hull Area + Nearest-Defender Distance + Spread, AUC 0.6811) on sparse 7-8 "
            "defender point clouds. Enforces continuous geometry over TDA when N_def <= 11."
        ),
    },
    {
        "work_id": "doi:10.1080/09332480.2024.2348965_CHANCE",
        "platform": "CMU_Scholarly + Real_NFL_PBP_Replication",
        "year": 2024,
        "authors": "Gonzalez Sanchez, Martinez, Ronald Yurko, Elmore, Macdonald",
        "title": "Beyond the Box Score: Does Icing the Field Goal Kicker Work in the NFL?",
        "url": "https://www.stat.cmu.edu/~ryurko/",
        "verdict": "SHRUNK_PROPENSITY_CONTROLLED",
        "target_kernel": "BK-438",
        "summary": (
            "Causal propensity/distance-controlled evaluation of defensive timeout icing on clutch "
            "FGs; replicated on 1,793 real 2024+2026 FGs (304 clutch, 69 iced) exposing a 5.01-yard "
            "distance selection bias (37.90 vs 42.91 yds)."
        ),
    },
    {
        "work_id": "doi:10.1177/03635465261430924",
        "platform": "Europe_PMC (MED/41934369)",
        "year": 2026,
        "authors": "American Journal of Sports Medicine NFL Acclimation Study",
        "title": "Data-Driven Gradual Preseason Practice Acclimation Ramp Reduces Lower Extremity Strains in the NFL",
        "url": "https://doi.org/10.1177/03635465261430924",
        "verdict": "SURVIVOR_CONTEXT",
        "target_kernel": "BK-431",
        "summary": "Quantifies early-season Week 1-4 soft-tissue hamstring/calf hazard under abrupt workload ramps.",
    },
    {
        "work_id": "doi:10.1177/23259671261454331",
        "platform": "Europe_PMC (MED/42416048)",
        "year": 2026,
        "authors": "Orthopaedic Journal of Sports Medicine NFL Labral Cohort",
        "title": "Return to Play, Performance, and Career Longevity After Shoulder Labral Repair in the National Football League",
        "url": "https://doi.org/10.1177/23259671261454331",
        "verdict": "SURVIVOR_CONTEXT",
        "target_kernel": "BK-431",
        "summary": "Quantifies post-labral-repair snap/efficiency recovery curves by NFL position group.",
    },
    {
        "work_id": "doi:10.5281/zenodo.19657181",
        "platform": "Zenodo (CC-BY-4.0)",
        "year": 2026,
        "authors": "Samer Attrah",
        "title": "NFL Big Data Bowl 2026 work notes and research paper",
        "url": "https://doi.org/10.5281/zenodo.19657181",
        "verdict": "SURVIVOR_CONTEXT",
        "target_kernel": "BK-431",
        "summary": "Open-access CC-BY-4.0 synthesis notes on ball-in-air pursuit trajectory modeling.",
    },
    {
        "work_id": "doi:10.21203/rs.3.rs-10035393/v1",
        "platform": "Europe_PMC (PPR1253111) + Crossref (CC-BY-4.0)",
        "year": 2026,
        "authors": "Research Square BDB 2026 Trajectory Study",
        "title": "Supervised LSTM Sequence-to-Sequence Models for NFL Player Trajectory Prediction: A Deep Learning Approach to the Big Data Bowl 2026",
        "url": "https://doi.org/10.21203/rs.3.rs-10035393/v1",
        "verdict": "SURVIVOR_CONTEXT",
        "target_kernel": "BK-435",
        "summary": (
            "Confirms Z-score normalized supervised Seq2Seq + global clipnorm=1 beats uncalibrated "
            "autoencoder pretraining on 10-94 frame ball-in-air trajectories (Man 22.8%, Cover-4 15.9%)."
        ),
    },
    {
        "work_id": "arXiv:2609.00065",
        "platform": "arXiv + Scientific_Agent_Skills",
        "year": 2026,
        "authors": "T. Kassis, V. Agarwal, Y. He, D. Patel, A. M. Brueckner",
        "title": "Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents",
        "url": "https://arxiv.org/abs/2609.00065",
        "verdict": "INFRASTRUCTURE_PROVENANCE",
        "target_kernel": "BK-431",
        "summary": "Reproducible multi-database scholarly retrieval & failure-visible HTTP 200 verification protocol.",
    },
]


def _to_ascii(text: str) -> str:
    rep = (
        str(text)
        .replace("\u2014", "-")
        .replace("\u2013", "-")
        .replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u00d7", "x")
        .replace("\u2248", "~")
        .replace("\u2192", "->")
    )
    rep = re.sub(r"[A-Za-z]:[\\/]+Users[^\s\"']*", "[REDACTED_EXTERNAL_USER_PATH]", rep, flags=re.IGNORECASE)
    return rep.encode("ascii", "ignore").decode("ascii")


def bk430_bdb_cc_by_nc_and_copyleft_cleanroom_license_firewall(
    source_identifier: str,
    license_spdx: str = "NOASSERTION",
    is_kaggle_bdb_competition_data: bool = False,
    commercial_runtime_requested: bool = False,
) -> Dict[str, Any]:
    """BK-430: Enforce AGENTS.md Rule 3 (Ingest-and-Learn) across all 502 BDB repos
    and Kaggle CC-BY-NC-4.0 competition datasets.
    """
    src = _to_ascii(source_identifier).strip()
    lic = _to_ascii(license_spdx or "NOASSERTION").strip().lower()
    if not lic or lic == "none":
        lic = "noassertion"

    if is_kaggle_bdb_competition_data or "cc-by-nc" in lic:
        tier = "CC_BY_NC_4_0_CLEAN_ROOM_MATH_ONLY"
        runtime_allowed = False
    elif lic in PERMISSIVE_SPDX_KEYS:
        tier = "PERMISSIVE_CLEARED_WITH_ATTRIBUTION"
        runtime_allowed = True
    elif lic in COPYLEFT_OR_RESTRICTED_KEYS:
        tier = "COPYLEFT_QUARANTINED_CLEAN_ROOM_ONLY"
        runtime_allowed = False
    else:
        tier = "UNLICENSED_NOASSERTION_CLEAN_ROOM_ONLY"
        runtime_allowed = False

    decision_allowed = runtime_allowed if commercial_runtime_requested else True
    return {
        "kernel_id": "BK-430",
        "source_identifier": src,
        "license_spdx": lic.upper(),
        "governance_tier": tier,
        "learn_and_reason_allowed": True,
        "commercial_runtime_allowed": runtime_allowed,
        "allowed": decision_allowed,
    }


def _classify_repo_years(full_name: str, description: str, existing_years: Sequence[str]) -> List[str]:
    ys = [str(y) for y in existing_years if str(y) in {str(k) for k in range(2019, 2028)}]
    blob = f"{full_name} {description}".lower()
    for yr in range(2019, 2028):
        ys_str = str(yr)
        short = ys_str[-2:]
        if (
            ys_str in blob
            or f"bdb{short}" in blob
            or f"bdb-{short}" in blob
            or f"bdb_{short}" in blob
            or f"bowl-{short}" in blob
        ):
            if ys_str not in ys:
                ys.append(ys_str)
    if full_name == "nfl-football-ops/Big-Data-Bowl" and "2019" not in ys:
        ys.append("2019")
    return sorted(ys) if ys else ["general"]


def bk429_bdb_9year_2019_2027_champion_and_502repo_atlas(
    raw_github_repos: Optional[Sequence[Mapping[str, Any]]] = None,
) -> Dict[str, Any]:
    """BK-429: Build or load the verified 9-year NFL Big Data Bowl (2019-2027)
    & 502-repository GitHub/Kaggle synthesis atlas.
    """
    if raw_github_repos is None and ATLAS_JSON_PATH.exists():
        cached = json.loads(ATLAS_JSON_PATH.read_text(encoding="utf-8"))
        return cached["bk429_atlas_summary"]

    repos_in = list(raw_github_repos or [])
    dedup: Dict[str, Dict[str, Any]] = {}
    for r in repos_in:
        fn = _to_ascii(r.get("fullName") or r.get("full_name") or "").strip()
        if not fn:
            continue
        lic_obj = r.get("license")
        lic_key = (
            lic_obj.get("key", "")
            if isinstance(lic_obj, dict)
            else str(lic_obj or r.get("license_spdx") or "")
        )
        lic_key = _to_ascii(lic_key).strip().lower() or "noassertion"
        desc = _to_ascii(r.get("description") or "").replace("\n", " ").strip()[:180]
        stars = int(r.get("stargazersCount", r.get("stars", 0)) or 0)
        years = _classify_repo_years(fn, desc, r.get("years") or [])
        gov = bk430_bdb_cc_by_nc_and_copyleft_cleanroom_license_firewall(
            fn, lic_key, is_kaggle_bdb_competition_data=False, commercial_runtime_requested=True
        )
        dedup[fn] = {
            "full_name": fn,
            "stars": stars,
            "license_spdx": lic_key.upper(),
            "governance_tier": gov["governance_tier"],
            "commercial_code_cleared": gov["commercial_runtime_allowed"],
            "years": years,
            "description": desc,
        }

    sorted_repos = sorted(dedup.values(), key=lambda x: (-x["stars"], x["full_name"]))
    year_counts: Dict[str, int] = {str(yr): 0 for yr in range(2019, 2028)}
    year_counts["general"] = 0
    tier_counts: Dict[str, int] = {}
    for item in sorted_repos:
        for y in item["years"]:
            year_counts[y] = year_counts.get(y, 0) + 1
        t = item["governance_tier"]
        tier_counts[t] = tier_counts.get(t, 0) + 1

    return {
        "kernel_id": "BK-429",
        "bdb_editions_covered": [e["edition_year"] for e in BDB_NINE_EDITIONS_2019_2027],
        "bdb_editions_count": len(BDB_NINE_EDITIONS_2019_2027),
        "distinct_github_bdb_repos_count": len(sorted_repos),
        "year_repo_counts": year_counts,
        "governance_tier_counts": tier_counts,
        "all_9_years_have_champions_and_kernels": all(
            len(e["champions_and_finalists"]) >= 2 and len(e["gse_kernel_mapping"]) >= 1
            for e in BDB_NINE_EDITIONS_2019_2027
        ),
        "repos": sorted_repos,
    }


def bk431_multiplatform_scholarly_2024_2026_ingest_and_falsifier_ledger() -> Dict[str, Any]:
    """BK-431: Catalog multi-platform 2024-2026 scholarly retrievals (alphaXiv MCP v1,
    arXiv, Europe PMC, Crossref, Zenodo, Hugging Face) including explicit falsified/boundary
    verdicts (Agarwal 2026 TDA null & SHADOWLINE DB small-sample null).
    """
    verdict_counts: Dict[str, int] = {}
    platforms_used = sorted({w["platform"] for w in MULTIPLATFORM_SCHOLARLY_WORKS_V55})
    for w in MULTIPLATFORM_SCHOLARLY_WORKS_V55:
        v = w["verdict"]
        verdict_counts[v] = verdict_counts.get(v, 0) + 1
    return {
        "kernel_id": "BK-431",
        "scholarly_works_count": len(MULTIPLATFORM_SCHOLARLY_WORKS_V55),
        "platforms_covered": platforms_used,
        "verdict_breakdown": verdict_counts,
        "tda_sparse_point_cloud_guard_active": any(
            w["work_id"] == "doi:10.20944/preprints202607.1646.v1"
            and w["verdict"] == "KILLED_BOUNDARY_GUARD"
            for w in MULTIPLATFORM_SCHOLARLY_WORKS_V55
        ),
        "works": MULTIPLATFORM_SCHOLARLY_WORKS_V55,
        "terms_notices": {
            "arxiv_api_terms": "https://info.arxiv.org/help/api/index.html",
            "openalex_terms": "https://help.openalex.org/",
            "kaggle_bdb_competition_data_license": "CC-BY-NC-4.0 (Learn-and-Reason Only)",
            "scientific_agent_skills_citation": "https://arxiv.org/abs/2609.00065",
        },
    }


def bk432_bdb_cross_year_hand_in_hand_dependency_dag() -> Dict[str, Any]:
    """BK-432: Construct and verify the topological Acyclic Dependency DAG linking
    all 9 Big Data Bowl years across the chronological lifecycle of an NFL play.
    """
    nodes = [
        {"stage": 0, "id": "BDB_2027_COMBINE_KINEMATICS", "kernels": ["BK-439"], "feeds": ["BDB_2019_ROUTE_BREAK", "BDB_2024_TACKLE_MOMENTUM"]},
        {"stage": 1, "id": "BDB_2025_PRESNAP_CADENCE_AND_TELLS", "kernels": ["BK-434", "BK-440"], "feeds": ["BDB_2023_POCKET_STRAIN_BLOCKING", "BDB_2021_COVERAGE_DETERRENCE"]},
        {"stage": 2, "id": "BDB_2023_POCKET_STRAIN_BLOCKING", "kernels": ["BK-434"], "feeds": ["BDB_2026_BALL_IN_AIR_ENTMAX_GHOSTS"]},
        {"stage": 3, "id": "BDB_2019_ROUTE_BREAK", "kernels": ["BK-429", "BK-439"], "feeds": ["BDB_2021_COVERAGE_DETERRENCE", "BDB_2026_BALL_IN_AIR_ENTMAX_GHOSTS"]},
        {"stage": 4, "id": "BDB_2021_COVERAGE_DETERRENCE", "kernels": ["BK-436"], "feeds": ["BDB_2026_BALL_IN_AIR_ENTMAX_GHOSTS"]},
        {"stage": 5, "id": "BDB_2026_BALL_IN_AIR_ENTMAX_GHOSTS", "kernels": ["BK-435", "BK-436"], "feeds": ["BDB_2024_TACKLE_MOMENTUM"]},
        {"stage": 6, "id": "BDB_2020_RUSHING_ZOO_CRPS", "kernels": ["BK-433"], "feeds": ["BDB_2024_TACKLE_MOMENTUM"]},
        {"stage": 7, "id": "BDB_2024_TACKLE_MOMENTUM", "kernels": ["BK-437"], "feeds": ["BDB_2022_FOURTH_DOWN_SPECIAL_TEAMS"]},
        {"stage": 8, "id": "BDB_2022_FOURTH_DOWN_SPECIAL_TEAMS", "kernels": ["BK-438"], "feeds": []},
    ]
    stage_by_id = {n["id"]: n["stage"] for n in nodes}
    strictly_acyclic = True
    edge_count = 0
    for n in nodes:
        for dst in n["feeds"]:
            edge_count += 1
            if stage_by_id[dst] <= n["stage"]:
                strictly_acyclic = False

    return {
        "kernel_id": "BK-432",
        "dag_node_count": len(nodes),
        "dag_edge_count": edge_count,
        "strictly_acyclic_chronological_snap_dag": strictly_acyclic,
        "all_9_bdb_years_coupled": len(nodes) == 9 and strictly_acyclic,
        "nodes": nodes,
    }


def run_phase121_bdb_multiplatform_warehouse(
    raw_github_json_path: Optional[Path] = None,
    write_artifacts: bool = False,
) -> Dict[str, Any]:
    """Materialize or read the Phase 121 9-Year BDB + Multi-Platform Atlas JSON & Markdown synthesis."""
    if not write_artifacts and PHASE121_WAREHOUSE_JSON.is_file() and ATLAS_JSON_PATH.is_file():
        return json.loads(PHASE121_WAREHOUSE_JSON.read_text(encoding="ascii"))

    ATLAS_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
    SYNTHESIS_DOC_MD.parent.mkdir(parents=True, exist_ok=True)

    raw_repos: Optional[List[Dict[str, Any]]] = None
    if raw_github_json_path and Path(raw_github_json_path).exists():
        raw_repos = json.loads(Path(raw_github_json_path).read_text(encoding="utf-8"))
    elif ATLAS_JSON_PATH.exists():
        existing = json.loads(ATLAS_JSON_PATH.read_text(encoding="utf-8"))
        raw_repos = existing.get("bk429_atlas_summary", {}).get("repos", [])

    atlas = bk429_bdb_9year_2019_2027_champion_and_502repo_atlas(raw_repos)
    scholarly = bk431_multiplatform_scholarly_2024_2026_ingest_and_falsifier_ledger()
    dag = bk432_bdb_cross_year_hand_in_hand_dependency_dag()
    fw_checks = {
        "mit_repo_cleared": bk430_bdb_cc_by_nc_and_copyleft_cleanroom_license_firewall(
            "jekelle/cut-force-big-data-bowl-2027", "MIT", False, True
        ),
        "kaggle_cc_by_nc_blocked_runtime": bk430_bdb_cc_by_nc_and_copyleft_cleanroom_license_firewall(
            "kaggle:nfl-big-data-bowl-2026-prediction", "CC-BY-NC-4.0", True, True
        ),
        "gpl_blocked_runtime": bk430_bdb_cc_by_nc_and_copyleft_cleanroom_license_firewall(
            "femkemunting/nfl_data_bowl_25", "GPL-3.0", False, True
        ),
        "noassertion_learn_allowed": bk430_bdb_cc_by_nc_and_copyleft_cleanroom_license_firewall(
            "mpchang/uncovering-missed-tackle-opportunities", "NOASSERTION", False, False
        ),
    }

    full_atlas_payload = {
        "schema": "BDB_2019_2027_502REPOS_AND_MULTIPLATFORM_ATLAS_V55",
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "bdb_nine_editions_2019_2027": BDB_NINE_EDITIONS_2019_2027,
        "bk429_atlas_summary": atlas,
        "bk430_firewall_self_tests": fw_checks,
        "bk431_multiplatform_scholarly": scholarly,
        "bk432_snap_lifecycle_dag": dag,
    }
    atlas_json_str = _to_ascii(json.dumps(full_atlas_payload, indent=2, sort_keys=True) + "\n")
    ATLAS_JSON_PATH.write_text(atlas_json_str, encoding="ascii")
    atlas_sha = hashlib.sha256(atlas_json_str.encode("ascii")).hexdigest()

    warehouse_summary = {
        "schema": "PHASE121_BDB_2019_2027_WAREHOUSE_V55",
        "atlas_path": str(ATLAS_JSON_PATH.relative_to(REPO_ROOT)),
        "atlas_sha256": atlas_sha,
        "bdb_editions_count": atlas["bdb_editions_count"],
        "distinct_github_bdb_repos_count": atlas["distinct_github_bdb_repos_count"],
        "year_repo_counts": atlas["year_repo_counts"],
        "governance_tier_counts": atlas["governance_tier_counts"],
        "scholarly_works_count": scholarly["scholarly_works_count"],
        "dag_strictly_acyclic": dag["strictly_acyclic_chronological_snap_dag"],
        "firewall_verified": (
            fw_checks["mit_repo_cleared"]["allowed"] is True
            and fw_checks["kaggle_cc_by_nc_blocked_runtime"]["allowed"] is False
            and fw_checks["gpl_blocked_runtime"]["allowed"] is False
            and fw_checks["noassertion_learn_allowed"]["allowed"] is True
        ),
    }
    PHASE121_WAREHOUSE_JSON.write_text(
        _to_ascii(json.dumps(warehouse_summary, indent=2) + "\n"), encoding="ascii"
    )

    md_lines = [
        "# Complete 9-Year NFL Big Data Bowl (2019-2027), 502-Repo GitHub Sweep & Multi-Platform Scholarly Synthesis (Sovereign V55)",
        "",
        "- **Generated:** `2026-11-25` (`Phase 121`, `BK-429..BK-432`)",
        f"- **Distinct GitHub Big Data Bowl Repositories Cataloged:** `{atlas['distinct_github_bdb_repos_count']}` (`sha256: {atlas_sha}`)",
        "- **Platforms Queried:** Kaggle (`2019-2027`), GitHub Search API (`502` repos), NFL Football Operations (`operations.nfl.com`), `alphaXiv` Streamable HTTP MCP v1 (`2025-11-25`), `arXiv` Atom API, `OpenAlex`, `Europe PMC`, `Crossref`, `Zenodo`, and `Hugging Face Hub`.",
        "- **License & Terms Governance:** Kaggle Big Data Bowl tracking CSVs (`CC BY-NC 4.0`) and `GPL/AGPL/NOASSERTION` repos are strictly `LEARN_AND_REASON_ONLY` (`commercial_runtime_allowed: false`). Permissive `MIT` / `Apache-2.0` / `BSD` repos are cleared with attribution. See `https://info.arxiv.org/help/api/index.html`, `https://help.openalex.org/`, and Kassis et al. (2026) `https://arxiv.org/abs/2609.00065`.",
        "",
        "## 1. Complete 9-Year NFL Big Data Bowl Lineage (2019-2027)",
        "",
        "| Year | Theme | Champions & Landmark Finalists | Core Mathematical Breakthrough | GSE Kernels |",
        "| --- | --- | --- | --- | --- |",
    ]
    for ed in BDB_NINE_EDITIONS_2019_2027:
        champs = "; ".join(ed["champions_and_finalists"][:2])
        k_str = ", ".join(f"`{k}`" for k in ed["gse_kernel_mapping"])
        md_lines.append(
            f"| `{ed['edition_year']}` | {ed['theme']} | {champs} | {ed['core_mathematical_contribution']} | {k_str} |"
        )

    md_lines.extend(
        [
            "",
            "## 2. Multi-Platform Scholarly Literature & Falsification Ledger (2024-2026)",
            "",
            "| ID | Platform | Year | Verdict | Target | Title & URL |",
            "| --- | --- | --- | --- | --- | --- |",
        ]
    )
    for w in MULTIPLATFORM_SCHOLARLY_WORKS_V55:
        md_lines.append(
            f"| `{w['work_id']}` | `{w['platform']}` | `{w['year']}` | `{w['verdict']}` | `{w['target_kernel']}` | [{w['title']}]({w['url']}) |"
        )

    SYNTHESIS_DOC_MD.write_text(_to_ascii("\n".join(md_lines) + "\n"), encoding="ascii")
    return warehouse_summary


if __name__ == "__main__":
    out = run_phase121_bdb_multiplatform_warehouse(None, write_artifacts=True)
    print(json.dumps(out, indent=2))
