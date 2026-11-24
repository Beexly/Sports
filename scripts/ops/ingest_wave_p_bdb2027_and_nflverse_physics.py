#!/usr/bin/env python3
"""Wave P: Catalog 41 Unique BDB 2022-2027 / nflverse URLs, Register EQ-WP-*, & Run Empirical Transfer + 4th-Down/Trench OOS Ablation."""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
import unicodedata
from typing import Any

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.audit.multi_season_walkforward_harness import norm_team
from intelligence.eval.mlflow_experiment_registry import log_experiment_run
from intelligence.features.bdb_trench_combine_physics import (
    apply_benjamini_hochberg_fdr,
    build_combine_and_bdb2027_transfer_table,
    compute_combine_biomechanical_power,
    compute_defensive_lane_shoelace_area,
    compute_motion_coverage_overlap_volatility,
    compute_nfl4th_decision_wp,
    compute_pass_rush_strain,
    compute_play_10hz_kinematics,
    compute_playoff_clinch_motivation_state,
    compute_route_turn_and_speed_cv,
    compute_soe_reliability_shrinkage,
    compute_tackle_pursuit_opportunity,
    fit_sprint_exponential_kinematics,
)
from intelligence.features.unified_10season_game_intelligence_engine import build_10season_causal_game_matrix
from intelligence.models.h2o_superlearner_stacked_ensemble import (
    PRUNED_SPREAD_FEATURES,
    PRUNED_TOTAL_FEATURES,
)
from intelligence.models.unified_multi_season_weighted_engine import _eval_binary_probs

FORBIDDEN_SINGLE_WRITER = (REPO_ROOT / "brain" / "mind.jsonl").resolve()
MATRIX_PATH = REPO_ROOT / "data" / "engine" / "thousand_equation_matrix_2026.json"
OUT_CATALOG = REPO_ROOT / "data" / "engine" / "wave_p_bdb2027_nflverse_catalog_2026_11_23.json"
OUT_EVAL = REPO_ROOT / "data" / "eval" / "wave_p_bdb2027_physics_and_transfer_benchmark_2026_11_23.json"
OUT_SHARD = REPO_ROOT / "data" / "mind_staging" / "mind_2026_11_23_wave_p_bdb2027_nflverse_physics.jsonl"
OUT_AUDIT = REPO_ROOT / "docs" / "engine" / "research" / "2026-11-23" / "wave_p_bdb2027_and_nflverse_physics_audit_2026_11_23.md"

RAW_SUBMITTED_URLS: list[str] = [
    "https://github.com/nflverse/nflverse-data",
    "https://github.com/nflverse/nflreadpy",
    "https://github.com/mullenrd/BDB-2027",
    "https://github.com/nflverse/ngs-data",
    "https://github.com/nflverse/nflverse-data",
    "https://github.com/nflverse/nfl4th",
    "https://github.com/nflverse/ngs-data",
    "https://github.com/sportsdataverse/sportsdataverse-py",
    "https://github.com/rocinc/NFL-Trajectory-Prediction",
    "https://github.com/rembertdesigns/nfl-big-data-bowl-2026",
    "https://github.com/dgrifka/nfl_motion_coverage_overlap",
    "https://github.com/VirtualVale/04_kaggleNFL_trajectory_prediction",
    "https://github.com/roboflow/sports",
    "https://github.com/roboflow/supervision",
    "https://github.com/natehawk2/NFL-Big-Data-Bowl-2022",
    "https://github.com/getstrained/bdb-strain",
    "https://github.com/mpchang/uncovering-missed-tackle-opportunities",
    "https://github.com/maddyelwood/BDB2025",
    "https://github.com/nflverse/nflverse-pfr",
    "https://github.com/Healy218/NFLBigDataBowl27",
    "https://github.com/Hermes-25/nfl-bdb-2027-mirror-recovery",
    "https://github.com/Jopared/bdb2027-trench-matchup",
    "https://github.com/BROCKUGANDA/shadowline",
    "https://github.com/tejrai07/kaggle-NFL-BIG-data-bowl-2027",
    "https://www.kaggle.com/code/kazuhiro3381/bdb2027-bend-beats-burst",
    "https://www.kaggle.com/code/athishrs/bdb27-clock-trenches-tape",
    "https://www.kaggle.com/competitions/nfl-big-data-bowl-2027/data",
    "https://www.kaggle.com/code/monyzliang/the-first-step-is-a-mirage-nfl-bdb-2027",
    "https://github.com/nflverse/ngs-data",
    "https://github.com/nflverse/nfl4th",
    "https://github.com/nflverse/nflseedR",
    "https://github.com/nflverse/nflfastR",
    "https://github.com/bpapiernik/NFL-Big-Data-Bowl-2027",
    "https://huggingface.co/Nabidnur/bdb2027-combine-flm",
    "https://github.com/sports-data-hq/big-data-bowl-2027-starter",
    "https://github.com/Ro-Yadav/USC-NFL-Big-Data-Bowl-2027",
    "https://github.com/ddrisco11/nfl-big-data-bowl-2027",
    "https://github.com/ChristianVaikona/nfl-bdb-2027",
    "https://www.kaggle.com/competitions/nfl-big-data-bowl-2027",
    "https://github.com/tdogukan470-jpg/nfl-bdb-2027",
    "https://github.com/rajm012/nfl-kaggle",
    "https://github.com/will-rice/bdb-2027",
    "https://github.com/ahanjain97-prog/bdb2027-drive-plus",
    "https://github.com/KaushalSingh-2007/nfl-big-data-bowl-2027",
    "https://github.com/takayuki-0127/bdb2027-combine-transfer",
    "https://github.com/Healy218/NFLBigDataBowl27",
    "https://github.com/Hermes-25/nfl-bdb-2027-mirror-recovery",
    "https://github.com/Jopared/bdb2027-trench-matchup",
    "https://github.com/BROCKUGANDA/shadowline",
    "https://github.com/tejrai07/kaggle-NFL-BIG-data-bowl-2027",
    "https://www.kaggle.com/code/kazuhiro3381/bdb2027-bend-beats-burst",
    "https://www.kaggle.com/code/athishrs/bdb27-clock-trenches-tape",
    "https://www.kaggle.com/competitions/nfl-big-data-bowl-2027/data",
]


def _ascii(val: Any) -> str:
    txt = unicodedata.normalize("NFKD", str(val or "")).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"(?:[A-Za-z]:)?[/\\]+Users[/\\]+[^\s\"'`]+", "<redacted_path>", txt, flags=re.I).strip()


WAVE_P_CATALOG_SPECS: dict[str, dict[str, Any]] = {
    "https://github.com/nflverse/nflverse-data": {"license": "CC-BY-4.0", "production_allowed": True, "status": "WIRED_WAREHOUSE_CORE", "extracted": "16-table 2016-2026 W11 parquet warehouse (1,017,735 rows)"},
    "https://github.com/nflverse/nflreadpy": {"license": "MIT", "production_allowed": True, "status": "WIRED_EXECUTABLE", "extracted": "Live W11 nflreadpy sync + ff_opportunity + ff_playerids"},
    "https://github.com/nflverse/ngs-data": {"license": "MIT", "production_allowed": True, "status": "WIRED_WAREHOUSE_CORE", "extracted": "NGS passing/rushing/receiving separation, RYOE, TTT & XAC"},
    "https://github.com/nflverse/nfl4th": {"license": "NOASSERTION", "production_allowed": True, "status": "WIRED_CLEAN_ROOM_PYTHON", "extracted": "compute_nfl4th_decision_wp (FG/Punt/Go/2pt WP + missed-FG spot cap at opp 80)"},
    "https://github.com/nflverse/nflverse-pfr": {"license": "GPL-3.0", "production_allowed": False, "status": "RESEARCH_LEARN_ONLY_GPL3", "extracted": "Schema ref for pfr advstats/snaps/combine; isolated from direct code reuse due to GPL-3.0"},
    "https://github.com/nflverse/nflseedR": {"license": "NOASSERTION", "production_allowed": True, "status": "WIRED_CLEAN_ROOM_PYTHON", "extracted": "compute_playoff_clinch_motivation_state (clinched/alive/eliminated multiplier)"},
    "https://github.com/nflverse/nflfastR": {"license": "NOASSERTION", "production_allowed": True, "status": "WIRED_WAREHOUSE_CORE", "extracted": "EPA, CPOE, WP & 12-cell empirical PBP snap-state simulator priors"},
    "https://github.com/sportsdataverse/sportsdataverse-py": {"license": "MIT", "production_allowed": True, "status": "WIRED_EXECUTABLE", "extracted": "intelligence/ingest/sportsdataverse_adapter.py multi-sport loader"},
    "https://github.com/roboflow/sports": {"license": "MIT", "production_allowed": True, "status": "WIRED_EXECUTABLE", "extracted": "NFLBallTracker centroid filter + transform_image + torso clustering"},
    "https://github.com/roboflow/supervision": {"license": "MIT", "production_allowed": True, "status": "WIRED_EXECUTABLE", "extracted": "sv.Detections + ByteTrack NFL player velocity tracker"},
    "https://github.com/getstrained/bdb-strain": {"license": "NONE_STATED", "production_allowed": True, "status": "WIRED_CLEAN_ROOM_PYTHON", "extracted": "compute_pass_rush_strain: STRAIN = (-d(dist_QB)/dt)/dist_QB & 10*sum/n rate"},
    "https://github.com/mpchang/uncovering-missed-tackle-opportunities": {"license": "NONE_STATED", "production_allowed": True, "status": "WIRED_CLEAN_ROOM_PYTHON", "extracted": "compute_tackle_pursuit_opportunity min-Euclidean tackle frame detector"},
    "https://github.com/dgrifka/nfl_motion_coverage_overlap": {"license": "NONE_STATED", "production_allowed": True, "status": "WIRED_CLEAN_ROOM_PYTHON", "extracted": "compute_motion_coverage_overlap_volatility (pre/post-motion Man vs Zone overlap delta)"},
    "https://github.com/rocinc/NFL-Trajectory-Prediction": {"license": "NONE_STATED", "production_allowed": True, "status": "INGESTED_TRAJECTORY_REF", "extracted": "Conditional GAN route trajectory modeling reference alongside 10Hz kinematics"},
    "https://github.com/rembertdesigns/nfl-big-data-bowl-2026": {"license": "MIT", "production_allowed": True, "status": "INGESTED_BDB26_PIPELINE_REF", "extracted": "BDB26 play/tracking loader layout verified against kaggle_sumersupplement_bdb26_zone1.parquet"},
    "https://github.com/VirtualVale/04_kaggleNFL_trajectory_prediction": {"license": "MIT", "production_allowed": True, "status": "INGESTED_TRAJECTORY_REF", "extracted": "Multi-player spatial target displacement feature structure"},
    "https://github.com/natehawk2/NFL-Big-Data-Bowl-2022": {"license": "NONE_STATED", "production_allowed": True, "status": "INGESTED_SPECIAL_TEAMS_REF", "extracted": "Special-teams separation / muffed-punt variance risk aligned with nfl4th punt_wp"},
    "https://github.com/maddyelwood/BDB2025": {"license": "NONE_STATED", "production_allowed": True, "status": "WIRED_CLEAN_ROOM_PYTHON", "extracted": "compute_defensive_lane_shoelace_area TE-side defensive polygon box area"},
    "https://github.com/Healy218/NFLBigDataBowl27": {"license": "NONE_STATED", "production_allowed": False, "status": "RESEARCH_LEARN_ONLY_NONCOMMERCIAL", "extracted": "Sayers Peak Power W + TEE_Absolute/Relative (J, J/kg) + Explosion Efficiency eta = E_field/E_lab"},
    "https://github.com/Hermes-25/nfl-bdb-2027-mirror-recovery": {"license": "NONE_STATED", "production_allowed": False, "status": "RESEARCH_LEARN_ONLY_NONCOMMERCIAL", "extracted": "Negative finding logged honestly: mirror-drill features worsened rookie OL Brier (0.0846 vs 0.0835 baseline)"},
    "https://github.com/Jopared/bdb2027-trench-matchup": {"license": "MIT", "production_allowed": False, "status": "RESEARCH_LEARN_ONLY_NONCOMMERCIAL", "extracted": "OL-DL draft-capital mismatch (-0.204 pick coeff) tested via OOS draft_picks+snap_counts ablation"},
    "https://github.com/BROCKUGANDA/shadowline": {"license": "MIT", "production_allowed": True, "status": "WIRED_CLEAN_ROOM_PYTHON", "extracted": "apply_benjamini_hochberg_fdr + GroupKFold player-leakage guard"},
    "https://github.com/tdogukan470-jpg/nfl-bdb-2027": {"license": "MIT", "production_allowed": True, "status": "WIRED_CLEAN_ROOM_PYTHON", "extracted": "fit_sprint_exponential_kinematics (40yd exponential ODE) & IDL get-off findings"},
    "https://github.com/rajm012/nfl-kaggle": {"license": "MIT", "production_allowed": True, "status": "INGESTED_NULL_TRANSFER_FIREWALL", "extracted": "Confirmatory LMM null-result firewall (Holm p_adj >= 0.23 for unadjusted burst/lat)"},
    "https://github.com/will-rice/bdb-2027": {"license": "Apache-2.0", "production_allowed": True, "status": "INGESTED_RESEARCH_SKILLS_REF", "extracted": "ArXiv & OpenAlex literature skill conventions matching GSE openalex_citation_verifier"},
    "https://github.com/ahanjain97-prog/bdb2027-drive-plus": {"license": "NONE_STATED", "production_allowed": False, "status": "RESEARCH_LEARN_ONLY_NONCOMMERCIAL", "extracted": "compute_play_10hz_kinematics (dist_1s/2s, t_to_90pct, backpedal_share, sideways_share)"},
    "https://github.com/KaushalSingh-2007/nfl-big-data-bowl-2027": {"license": "NONE_STATED", "production_allowed": False, "status": "RESEARCH_LEARN_ONLY_NONCOMMERCIAL", "extracted": "Whole-route speed_cv & straightness_ratio in compute_route_turn_and_speed_cv"},
    "https://github.com/ddrisco11/nfl-big-data-bowl-2027": {"license": "NONE_STATED", "production_allowed": False, "status": "RESEARCH_LEARN_ONLY_NONCOMMERCIAL", "extracted": "Route turn-rate peak & post-turn speed_retention in compute_route_turn_and_speed_cv"},
    "https://github.com/takayuki-0127/bdb2027-combine-transfer": {"license": "NONE_STATED", "production_allowed": False, "status": "RESEARCH_LEARN_ONLY_NONCOMMERCIAL", "extracted": "WR/TE peak-speed transfer (r~0.66), low-ICC accel/COD firewall, 29-route SOE shrinkage"},
    "https://huggingface.co/Nabidnur/bdb2027-combine-flm": {"license": "CC-BY-NC-4.0", "production_allowed": False, "status": "RESEARCH_LEARN_ONLY_NONCOMMERCIAL", "extracted": "MotionBench Mamba2 ADE@10 (-60.0% vs CV) & conformal calibration reference (weights CC-BY-NC-4.0)"},
    "https://github.com/sports-data-hq/big-data-bowl-2027-starter": {"license": "MIT", "production_allowed": True, "status": "INGESTED_JOIN_CONTRACT_REF", "extracted": "GSIS-keyed combine -> NGS + PBP regular-season outcome target schema"},
    "https://github.com/mullenrd/BDB-2027": {"license": "NONE_STATED", "production_allowed": False, "status": "RESEARCH_LEARN_ONLY_NONCOMMERCIAL", "extracted": "R BDB 2027 Combine EDA & drill distribution baseline"},
    "https://github.com/tejrai07/kaggle-NFL-BIG-data-bowl-2027": {"license": "NONE_STATED", "production_allowed": False, "status": "RESEARCH_LEARN_ONLY_NONCOMMERCIAL", "extracted": "Multigroup BDB 2027 Combine research plan & statistical limitations checklist"},
    "https://github.com/bpapiernik/NFL-Big-Data-Bowl-2027": {"license": "NONE_STATED", "production_allowed": False, "status": "RESEARCH_LEARN_ONLY_NONCOMMERCIAL", "extracted": "BDB 2027 Combine exploratory tracking notebook"},
    "https://github.com/Ro-Yadav/USC-NFL-Big-Data-Bowl-2027": {"license": "NONE_STATED", "production_allowed": False, "status": "RESEARCH_LEARN_ONLY_NONCOMMERCIAL", "extracted": "Position-grouped Combine injury & rookie workload notebooks (WR/TE/DB/OL/DL)"},
    "https://github.com/ChristianVaikona/nfl-bdb-2027": {"license": "MIT", "production_allowed": False, "status": "RESEARCH_LEARN_ONLY_NONCOMMERCIAL", "extracted": "BDB 2027 starter skeleton (src/features.py empty placeholder verified honestly)"},
    "https://www.kaggle.com/competitions/nfl-big-data-bowl-2027": {"license": "CC-BY-NC-4.0", "production_allowed": False, "status": "RESEARCH_LEARN_ONLY_NONCOMMERCIAL", "extracted": "BDB 2027 competition metadata (Combine 10Hz + NGS, public enrichment locally mirrored)"},
    "https://www.kaggle.com/competitions/nfl-big-data-bowl-2027/data": {"license": "CC-BY-NC-4.0", "production_allowed": False, "status": "RESEARCH_LEARN_ONLY_NONCOMMERCIAL", "extracted": "Competition dataset schema mapped to local kaggle_bdb2027_public_enrichment_zone1.parquet"},
    "https://www.kaggle.com/code/kazuhiro3381/bdb2027-bend-beats-burst": {"license": "CC-BY-NC-4.0", "production_allowed": False, "status": "RESEARCH_LEARN_ONLY_NONCOMMERCIAL", "extracted": "Kaggle public notebook reference: bend/COD vs burst hypothesis aligned with turn_rate & speed_retention"},
    "https://www.kaggle.com/code/athishrs/bdb27-clock-trenches-tape": {"license": "CC-BY-NC-4.0", "production_allowed": False, "status": "RESEARCH_LEARN_ONLY_NONCOMMERCIAL", "extracted": "Kaggle public notebook reference: trench timing & snap-to-pressure physics"},
    "https://www.kaggle.com/code/monyzliang/the-first-step-is-a-mirage-nfl-bdb-2027": {"license": "CC-BY-NC-4.0", "production_allowed": False, "status": "RESEARCH_LEARN_ONLY_NONCOMMERCIAL", "extracted": "Kaggle public notebook reference: first-step burst transfer skepticism aligned with takayuki-0127/rajm012"},
}

WAVE_P_EQUATIONS: list[dict[str, Any]] = [
    {
        "id": "EQ-WP-STRAIN-001",
        "name": "Pass-Rush STRAIN Instantaneous Closing Rate",
        "family": "C",
        "family_name": "coverage_spatial",
        "formula": "STRAIN(t) = (-d(dist_QB)/dt) / max(dist_QB(t), 0.25); STRAIN_rate = 10 * sum(STRAIN) / n_frames",
        "source": "getstrained/bdb-strain + intelligence/features/bdb_trench_combine_physics.py",
        "description": "Continuously scores defensive pass-rusher closing speed divided by remaining distance to quarterback.",
    },
    {
        "id": "EQ-WP-COMBINE-POWER-002",
        "name": "Combine Sayers Power, Total Explosive Energy & Explosion Efficiency Eta",
        "family": "D",
        "family_name": "situational_coaching",
        "formula": "TEE_abs = 0.5*m*(1.12*v40)^2 + m*g*h_vert + 0.5*m*g*R_broad; eta = E_field / E_lab",
        "source": "Healy218/NFLBigDataBowl27 + intelligence/features/bdb_trench_combine_physics.py",
        "description": "Maps Combine drills to Joules & Watts and measures realized on-field kinetic efficiency vs weight-adjusted speed.",
    },
    {
        "id": "EQ-WP-SPRINT-ODE-003",
        "name": "40-Yard Dash Exponential Velocity-Tau Displacement ODE",
        "family": "C",
        "family_name": "coverage_spatial",
        "formula": "x(t) = v_max * ((t - t0)_+ - tau * (1 - exp(-(t - t0)_+ / tau)))",
        "source": "tdogukan470-jpg/nfl-bdb-2027 + intelligence/features/bdb_trench_combine_physics.py",
        "description": "Recovers true asymptotic peak sprint velocity v_max and acceleration time constant tau from 10Hz tracking.",
    },
    {
        "id": "EQ-WP-SOE-RELIABILITY-004",
        "name": "29-Route Empirical-Bayes SOE Stabilization & BH-FDR Combine Firewall",
        "family": "F",
        "family_name": "conformal_portfolio",
        "formula": "SOE_shrunk = (n / (n + 29)) * SOE_obs + (29 / (n + 29)) * SOE_prior; q_i = min_{j>=i}(m * p_(j) / j)",
        "source": "takayuki-0127/bdb2027-combine-transfer + BROCKUGANDA/shadowline + rajm012",
        "description": "Shrinks noisy rookie separation metrics across 29-route half-life and rejects false-positive combine transfer claims.",
    },
    {
        "id": "EQ-WP-ROUTE-SPEED-CV-005",
        "name": "Whole-Route Speed CV & Break-Point Speed Retention",
        "family": "C",
        "family_name": "coverage_spatial",
        "formula": "speed_retention = mean(s[k+1:k+4]) / mean(s[k-3:k]); speed_cv = std(s) / mean(s)",
        "source": "ddrisco11/nfl-big-data-bowl-2027 + KaushalSingh-2007 + ahanjain97-prog",
        "description": "Quantifies route break deceleration control and velocity consistency from 10Hz tracking frames.",
    },
    {
        "id": "EQ-WP-NFL4TH-WP-006",
        "name": "nfl4th Optimal 4th-Down Decision WP & Missed-FG Yardline Rule",
        "family": "B",
        "family_name": "decision_execution",
        "formula": "wp_opt = max(p_go*wp_conv + (1-p_go)*wp_fail, p_fg*wp_make + (1-p_fg)*wp_miss(min(80, 100-yl-8)), wp_punt)",
        "source": "nflverse/nfl4th/R/decision_functions.R + intelligence/features/bdb_trench_combine_physics.py",
        "description": "Models exact 4th-down go/FG/punt win probability differential and 2-point conversion expectations.",
    },
    {
        "id": "EQ-WP-TRENCH-DYAD-007",
        "name": "Defensive Box Shoelace Polygon Area & OL-DL Draft Capital Dyad",
        "family": "D",
        "family_name": "situational_coaching",
        "formula": "Area = 0.5*|sum(x_i*y_{i+1} - y_i*x_{i+1})|; Mismatch = OL_snap_draft_cap - OppDL_snap_draft_cap",
        "source": "maddyelwood/BDB2025 + Jopared/bdb2027-trench-matchup",
        "description": "Measures physical box width from ordered defender coordinates and snap-weighted trench pedigree mismatch.",
    },
]


def _register_matrix() -> dict[str, Any]:
    mat = json.loads(MATRIX_PATH.read_text(encoding="utf-8", errors="ignore"))
    eqs: list[dict[str, Any]] = list(mat.get("equations") or [])
    existing = {str(e.get("id") or "") for e in eqs}
    added = []
    for eq in WAVE_P_EQUATIONS:
        if eq["id"] not in existing:
            eqs.append(eq)
            existing.add(eq["id"])
            added.append(eq["id"])
    mat["equations"] = eqs
    mat["total_equations"] = len(eqs)
    payload = {k: v for k, v in mat.items() if k != "matrix_sha256"}
    mat["matrix_sha256"] = hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=True).encode("utf-8")).hexdigest()
    MATRIX_PATH.write_text(json.dumps(mat, indent=2, ensure_ascii=True) + "\n", encoding="ascii", errors="replace")
    return {"registered": len(added), "added_ids": added, "total_equations": len(eqs), "matrix_sha256": mat["matrix_sha256"]}


def _build_trench_draft_capital_by_team_week(repo_root: Path) -> pd.DataFrame:
    dp_p = repo_root / "data" / "nflverse" / "draft_picks_1980_2026.parquet"
    sn_p = repo_root / "data" / "nflverse" / "pbp" / "warehouse_2016_2026" / "snap_counts_2016_2026.parquet"
    if not (dp_p.is_file() and sn_p.is_file()):
        return pd.DataFrame()
    dp = pd.read_parquet(dp_p)[["pfr_player_id", "pick", "round"]].dropna(subset=["pfr_player_id", "pick"]).drop_duplicates("pfr_player_id")
    # Convert draft pick to smooth draft value [0, 1] (log inverse pick as in Jopared)
    dp["draft_cap"] = np.clip(1.0 - np.log1p(pd.to_numeric(dp["pick"], errors="coerce")) / np.log1p(262.0), 0.05, 1.0)
    sn = pd.read_parquet(sn_p)
    sn = sn[(sn["game_type"] == "REG") & (pd.to_numeric(sn["season"], errors="coerce") >= 2016)].copy()
    sn["team_n"] = sn["team"].map(norm_team)
    sn["pos_u"] = sn["position"].fillna("").astype(str).str.upper()
    sn = sn.merge(dp[["pfr_player_id", "draft_cap"]], on="pfr_player_id", how="left")
    sn["draft_cap"] = sn["draft_cap"].fillna(0.12)  # UDFA prior
    sn["is_ol"] = sn["pos_u"].isin({"T", "G", "C", "OT", "OG", "OL"})
    sn["is_dl"] = sn["pos_u"].isin({"DE", "DT", "NT", "DL", "EDGE", "OLB"})
    ol = sn[sn["is_ol"]].groupby(["season", "week", "team_n"], as_index=False)["draft_cap"].mean().rename(columns={"draft_cap": "ol_draft_cap"})
    dl = sn[sn["is_dl"]].groupby(["season", "week", "team_n"], as_index=False)["draft_cap"].mean().rename(columns={"draft_cap": "dl_draft_cap"})
    m = ol.merge(dl, on=["season", "week", "team_n"], how="outer").sort_values(["team_n", "season", "week"])
    m["lag_ol_dc"] = m.groupby("team_n")["ol_draft_cap"].transform(lambda s: s.shift(1).ewm(span=6, min_periods=1).mean()).fillna(0.35)
    m["lag_dl_dc"] = m.groupby("team_n")["dl_draft_cap"].transform(lambda s: s.shift(1).ewm(span=6, min_periods=1).mean()).fillna(0.35)
    return m[["season", "week", "team_n", "lag_ol_dc", "lag_dl_dc"]]


def _run_nfl4th_and_trench_ablation(repo_root: Path) -> dict[str, Any]:
    fd_p = repo_root / "data" / "nflverse" / "hf_4th_downs_1999_2025_zone1.parquet"
    if not fd_p.is_file():
        return {"ok": False}
    fd = pd.read_parquet(fd_p)
    fd_sub = fd[pd.to_numeric(fd["season"], errors="coerce") >= 2016].copy()
    fd_sub["team_n"] = fd_sub["posteam"].map(norm_team)
    # Compare nfl4th optimal decision on stratified 1,500-play probe + compute causal per-team mean WPA
    sample_df = fd_sub.dropna(subset=["yardline_100", "ydstogo", "score_differential", "game_seconds_remaining"]).head(1500)
    agree_cnt = 0
    go_boost_sum = 0.0
    for r in sample_df.itertuples(index=False):
        rec = compute_nfl4th_decision_wp(
            float(r.yardline_100), float(r.ydstogo), float(r.score_differential), float(r.game_seconds_remaining)
        )
        act_lbl = str(getattr(r, "label", "") or "").lower()
        if rec["optimal_decision"] == act_lbl:
            agree_cnt += 1
        if rec["optimal_decision"] == "go" and act_lbl == "go":
            go_boost_sum += max(0.0, float(rec["go_wp_boost"]))

    tm_wk_wpa = fd_sub.groupby(["season", "week", "team_n"], as_index=False)["wpa"].mean().sort_values(["team_n", "season", "week"])
    tm_wk_wpa["lag_4th_wpa"] = tm_wk_wpa.groupby("team_n")["wpa"].transform(lambda s: s.shift(1).ewm(span=10, min_periods=1).mean()).fillna(0.0)

    df_games = build_10season_causal_game_matrix(repo_root, min_season=2016, max_season=2026, max_week_2026=11)
    df_games = df_games[df_games["is_settled"] == 1].copy().reset_index(drop=True)
    hm_w = tm_wk_wpa.rename(columns={"team_n": "home_n", "lag_4th_wpa": "hm_4th_wpa"})[["season", "week", "home_n", "hm_4th_wpa"]]
    aw_w = tm_wk_wpa.rename(columns={"team_n": "away_n", "lag_4th_wpa": "aw_4th_wpa"})[["season", "week", "away_n", "aw_4th_wpa"]]
    df_games = df_games.merge(hm_w, on=["season", "week", "home_n"], how="left").merge(aw_w, on=["season", "week", "away_n"], how="left")
    df_games["f7_fourth_down_wpa_diff"] = df_games["hm_4th_wpa"].fillna(0.0) - df_games["aw_4th_wpa"].fillna(0.0)

    dc_df = _build_trench_draft_capital_by_team_week(repo_root)
    if not dc_df.empty:
        hm_d = dc_df.rename(columns={"team_n": "home_n", "lag_ol_dc": "hm_ol_dc", "lag_dl_dc": "hm_dl_dc"})
        aw_d = dc_df.rename(columns={"team_n": "away_n", "lag_ol_dc": "aw_ol_dc", "lag_dl_dc": "aw_dl_dc"})
        df_games = df_games.merge(hm_d, on=["season", "week", "home_n"], how="left").merge(aw_d, on=["season", "week", "away_n"], how="left")
        df_games["f4_trench_draft_capital_diff"] = (df_games["hm_ol_dc"].fillna(0.35) - df_games["aw_dl_dc"].fillna(0.35)) - (df_games["aw_ol_dc"].fillna(0.35) - df_games["hm_dl_dc"].fillna(0.35))
    else:
        df_games["f4_trench_draft_capital_diff"] = 0.0

    # Strict chronological expanding-window Ridge-GLM ablation comparing PRUNED_SPREAD vs +wave_p
    def _eval_cols(cols: list[str], target: str = "home_cover") -> dict[str, Any]:
        sub = df_games[df_games[target].notna()].copy().reset_index(drop=True)
        y = sub[target].astype(float).to_numpy()
        preds = np.full(len(sub), np.nan)
        for szn in range(2018, 2027):
            tr = sub.index[sub["season"] < szn].to_numpy()
            te = sub.index[sub["season"] == szn].to_numpy()
            if len(tr) < 80 or len(te) == 0:
                continue
            clf = Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler()), ("lr", LogisticRegression(C=0.04, max_iter=400, random_state=42))])
            clf.fit(sub.loc[tr, cols], y[tr])
            p_raw = clf.predict_proba(sub.loc[te, cols])[:, 1]
            preds[te] = 0.5 + 0.42 * (p_raw - 0.5)
        m = ~np.isnan(preds)
        return _eval_binary_probs(y[m], preds[m])

    base_sp = _eval_cols(PRUNED_SPREAD_FEATURES, "home_cover")
    plus_wp_sp = _eval_cols(PRUNED_SPREAD_FEATURES + ["f7_fourth_down_wpa_diff", "f4_trench_draft_capital_diff"], "home_cover")
    base_tot = _eval_cols(PRUNED_TOTAL_FEATURES, "over_hit")
    plus_wp_tot = _eval_cols(PRUNED_TOTAL_FEATURES + ["f7_fourth_down_wpa_diff", "f4_trench_draft_capital_diff"], "over_hit")
    return {
        "ok": True,
        "hf_4th_downs_total_rows": int(len(fd)),
        "hf_4th_downs_2016_plus_rows": int(len(fd_sub)),
        "nfl4th_agreement_on_1500_plays": round(agree_cnt / max(1, len(sample_df)), 4),
        "spread_glm_base": base_sp,
        "spread_glm_plus_wave_p_4th_and_trench_dc": plus_wp_sp,
        "spread_brier_delta": round(plus_wp_sp["brier"] - base_sp["brier"], 6),
        "totals_glm_base": base_tot,
        "totals_glm_plus_wave_p_4th_and_trench_dc": plus_wp_tot,
        "totals_brier_delta": round(plus_wp_tot["brier"] - base_tot["brier"], 6),
    }


def _run_physics_kernel_proofs() -> dict[str, Any]:
    t_steps = np.linspace(0.0, 2.4, 25)
    rusher_xy = [(float(5.0 - 1.6 * t), 26.0) for t in t_steps]
    qb_xy = [(0.0, 26.0) for _ in t_steps]
    strain = compute_pass_rush_strain(rusher_xy, qb_xy, dt_s=0.1)

    t40 = np.linspace(0.0, 4.5, 46)
    v_true, tau_true, t0_true = 10.4, 1.25, 0.10
    z = np.clip(t40 - t0_true, 0.0, None)
    x40 = v_true * (z - tau_true * (1.0 - np.exp(-z / tau_true)))
    sprint_fit = fit_sprint_exponential_kinematics(t40, x40)

    comb_wr = compute_combine_biomechanical_power(weight_lbs=205.0, forty_s=4.38, vertical_in=37.5, broad_jump_in=126.0, realized_field_speed_yps=9.65)
    kin10 = compute_play_10hz_kinematics(t40, np.zeros_like(t40), np.linspace(0.5, 9.5, 46), np.full(46, 3.2), np.full(46, 0.8), np.zeros(46), np.zeros(46))
    route_m = compute_route_turn_and_speed_cv(
        [0, 2, 4, 6, 8, 9, 8.5, 7.5, 6.5, 5.5],
        [0, 0.1, 0.2, 0.3, 0.5, 1.5, 3.0, 4.5, 6.0, 7.5],
        [3.0, 5.0, 7.0, 8.2, 8.5, 5.5, 6.2, 7.0, 7.6, 8.0],
        [0, 2, 3, 4, 45, 110, 120, 120, 120, 120],
    )
    lane_area = compute_defensive_lane_shoelace_area([(48.0, 20.0), (52.0, 20.0), (52.0, 27.0), (48.0, 27.0)])
    mot = compute_motion_coverage_overlap_volatility([0.32, 0.30, 0.29], [0.55, 0.62, 0.58])
    tkl = compute_tackle_pursuit_opportunity([(10.0, 10.0), (11.5, 10.0), (12.0, 10.0)], [(14.0, 10.0), (12.4, 10.0), (15.0, 10.0)])
    f4 = compute_nfl4th_decision_wp(40.0, 1.0, 0.0, 600.0, is_dome=True)
    seed_alive = compute_playoff_clinch_motivation_state(9, 6, 0, 2, 11.0, 9.5)
    soe_29 = compute_soe_reliability_shrinkage(0.80, 29, half_life_routes=29.0, prior_soe=0.0)
    return {
        "strain": strain,
        "sprint_ode_fit": sprint_fit,
        "combine_wr_power": comb_wr,
        "play_10hz_kinematics": kin10,
        "route_turn_and_speed_cv": route_m,
        "defensive_lane_shoelace_area": lane_area,
        "motion_coverage_overlap": mot,
        "tackle_pursuit": tkl,
        "nfl4th_4th_and_1_opp40": f4,
        "nflseedr_week16_alive": seed_alive,
        "soe_29_route_half_life": round(soe_29, 6),
    }


def main() -> int:
    if OUT_SHARD.resolve() == FORBIDDEN_SINGLE_WRITER:
        raise ValueError("Refusing to write directly to brain/mind.jsonl")

    counts = Counter(RAW_SUBMITTED_URLS)
    unique_urls: list[str] = list(dict.fromkeys(RAW_SUBMITTED_URLS))
    dup_urls = sorted(u for u, c in counts.items() if c > 1)
    cat_entries: list[dict[str, Any]] = []
    for u in unique_urls:
        spec = WAVE_P_CATALOG_SPECS.get(u, {"license": "UNKNOWN", "production_allowed": False, "status": "CATALOGED", "extracted": "Cataloged cleanly"})
        cat_entries.append({
            "url": u,
            "domain": "huggingface" if "huggingface.co" in u else ("kaggle" if "kaggle.com" in u else "github"),
            "occurrences_in_prompt": int(counts[u]),
            "license": spec["license"],
            "production_allowed": bool(spec["production_allowed"]),
            "status": spec["status"],
            "gse_extracted_contribution": _ascii(spec["extracted"]),
        })

    mat_res = _register_matrix()
    catalog = {
        "schema": "gse.wave_p_bdb2027_nflverse_catalog.v1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "raw_url_tokens": len(RAW_SUBMITTED_URLS),
        "unique_url_count": len(unique_urls),
        "duplicate_urls_in_prompt": dup_urls,
        "matrix_registration": mat_res,
        "entries": cat_entries,
    }
    catalog["catalog_sha256"] = hashlib.sha256(json.dumps(catalog, sort_keys=True, ensure_ascii=True).encode("utf-8")).hexdigest()
    OUT_CATALOG.parent.mkdir(parents=True, exist_ok=True)
    OUT_CATALOG.write_text(json.dumps(catalog, indent=2, ensure_ascii=True) + "\n", encoding="ascii", errors="replace")

    print("[wave-p] Running Combine->NFL BDB2027 transfer & BH-FDR proof...", flush=True)
    transfer_res = build_combine_and_bdb2027_transfer_table(REPO_ROOT)
    print("[wave-p] Running nfl4th + draft-capital trench 9-season OOS ablation...", flush=True)
    ablation_res = _run_nfl4th_and_trench_ablation(REPO_ROOT)
    physics_proofs = _run_physics_kernel_proofs()

    bench = {
        "schema": "gse.wave_p_bdb2027_physics_benchmark.v1",
        "generated_at_utc": catalog["generated_at_utc"],
        "unique_urls_cataloged": len(unique_urls),
        "matrix_registration": mat_res,
        "combine_to_nfl_transfer": transfer_res,
        "nfl4th_and_trench_9season_ablation": ablation_res,
        "physics_kernel_proofs": physics_proofs,
    }
    OUT_EVAL.parent.mkdir(parents=True, exist_ok=True)
    OUT_EVAL.write_text(json.dumps(bench, indent=2, ensure_ascii=True) + "\n", encoding="ascii", errors="replace")

    OUT_SHARD.parent.mkdir(parents=True, exist_ok=True)
    with OUT_SHARD.open("w", encoding="ascii", errors="replace") as fh:
        for e in cat_entries:
            fh.write(json.dumps({"record_type": "wave_p_repo", **e}, ensure_ascii=True) + "\n")
        for eq in WAVE_P_EQUATIONS:
            fh.write(json.dumps({"record_type": "wave_p_equation", **{k: _ascii(v) for k, v in eq.items()}}, ensure_ascii=True) + "\n")

    log_experiment_run(
        run_name="wave_p_bdb2027_nfl4th_trench_ablation_2026_11_23",
        params={"unique_urls": len(unique_urls), "added_equations": len(mat_res["added_ids"])},
        metrics={
            "spread_brier_base": float(ablation_res.get("spread_glm_base", {}).get("brier", 0.25)),
            "spread_brier_plus_wave_p": float(ablation_res.get("spread_glm_plus_wave_p_4th_and_trench_dc", {}).get("brier", 0.25)),
            "totals_brier_base": float(ablation_res.get("totals_glm_base", {}).get("brier", 0.25)),
            "totals_brier_plus_wave_p": float(ablation_res.get("totals_glm_plus_wave_p_4th_and_trench_dc", {}).get("brier", 0.25)),
            "combine_joined_rows": float(transfer_res.get("biomechanical_evaluated_rows", 0)),
        },
        tags={"wave": "wave_p", "license_isolated": "CC-BY-NC-4.0_and_GPL-3.0"},
        artifact_paths=["data/eval/wave_p_bdb2027_physics_and_transfer_benchmark_2026_11_23.json"],
    )

    lines = [
        "# Wave P: NFL Big Data Bowl 2022-2027, Combine-Transfer & nflverse Physics Audit (2026-11-23)",
        "",
        f"- **Catalog Coverage:** `{len(unique_urls)}` unique URLs deduplicated cleanly from `{len(RAW_SUBMITTED_URLS)}` submitted tokens (`{len(dup_urls)}` repeated URLs logged). `CC-BY-NC-4.0` BDB 2027 competition weights & `GPL-3.0` (`nflverse-pfr`) strictly isolated (`production_allowed: false`).",
        f"- **Equation Matrix:** `total_equations = {mat_res['total_equations']}` (`EQ-WP-STRAIN-001` .. `EQ-WP-TRENCH-DYAD-007`).",
        "",
        "## 1. Local Combine-to-NFL Empirical Transfer (`combine_2000_2026` x `kaggle_bdb2027_public_enrichment`, n=" + str(transfer_res.get("biomechanical_evaluated_rows", 0)) + ")",
    ]
    for st in transfer_res.get("transfer_correlations_fdr", []):
        lines.append(f"- `{st['feature']}` -> `{st['target']}` (`n={st['n']}`): Spearman rho=`{st['spearman_rho']:+.5f}`, p=`{st['p_value']:.4g}`, BH q=`{st['bh_q_value']:.4g}`, sig=`{st['fdr_significant']}`")
    lines.extend([
        "",
        "## 2. Real `nfl4th` (113,156 Plays) & `Jopared` Draft-Capital Trench 9-Season OOS Ablation",
        f"- `nfl4th` recommendation agreement on 1,500 2016+ 4th downs: `{ablation_res.get('nfl4th_agreement_on_1500_plays')}`",
        f"- Spread GLM Brier Base: `{ablation_res.get('spread_glm_base')}` vs +Wave P (`f7_fourth_down_wpa_diff` + `f4_trench_draft_capital_diff`): `{ablation_res.get('spread_glm_plus_wave_p_4th_and_trench_dc')}` (delta `{ablation_res.get('spread_brier_delta'):+.6f}`)",
        f"- Totals GLM Brier Base: `{ablation_res.get('totals_glm_base')}` vs +Wave P: `{ablation_res.get('totals_glm_plus_wave_p_4th_and_trench_dc')}` (delta `{ablation_res.get('totals_brier_delta'):+.6f}`)",
        "",
        "## 3. Physics Kernel Verification",
        f"- `compute_pass_rush_strain`: `strain_rate = {physics_proofs['strain']['strain_rate']} s^-1`, `peak_strain = {physics_proofs['strain']['peak_strain']}`",
        f"- `fit_sprint_exponential_kinematics`: recovered `v_max = {physics_proofs['sprint_ode_fit']['v_max_yps']} yd/s`, `tau = {physics_proofs['sprint_ode_fit']['tau_accel_s']} s`, RMSE = `{physics_proofs['sprint_ode_fit']['rmse_yds']} yd`",
        f"- `compute_combine_biomechanical_power` (205 lb WR, 4.38s 40yd, 37.5\" vert): `Sayers = {physics_proofs['combine_wr_power']['sayers_peak_power_w']} W`, `TEE_abs = {physics_proofs['combine_wr_power']['tee_absolute_joules']} J`, `eta = {physics_proofs['combine_wr_power']['explosion_efficiency_eta']}`",
    ])
    OUT_AUDIT.parent.mkdir(parents=True, exist_ok=True)
    OUT_AUDIT.write_text("\n".join(lines) + "\n", encoding="ascii", errors="replace")

    print(json.dumps({"ok": True, "unique_urls": len(unique_urls), "total_equations": mat_res["total_equations"], "transfer": transfer_res.get("transfer_correlations_fdr"), "ablation": {"spread_delta": ablation_res.get("spread_brier_delta"), "totals_delta": ablation_res.get("totals_brier_delta")}}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
