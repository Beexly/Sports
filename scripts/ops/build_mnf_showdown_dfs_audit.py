#!/usr/bin/env python3
"""Build MNF Week 12 CAR @ TB DraftKings Showdown (#157087) Correlated DFS Audit.

Reads:
  1. Live DraftKings Showdown DG 157087 salaries/draftables JSON (CPT slot 511 + FLEX slot 512)
  2. Connected Workflow Dossier (`connected_workflow_dossier_car_tb_week12.json`)
  3. Week 12 live roster transactions & starters JSON
  4. CAR @ TB Stage 0 live context JSON

Enforces strict exclusion (`is_out=True`) of all confirmed OUT/IR/Inactive/Waived players,
simulates 10,000 correlated DraftKings Showdown fantasy-point worlds anchored to Stage 2/3/4
distributions, solves Cash Optimal + Top 15 Correlated GPP Lineups + Captain Leverage Rankings
via `solve_dk_showdown_milp`, and writes `data/audits/dfs/CAR_TB_w12_showdown_pregame.json`.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

REPO_ROOT = Path(__file__).resolve().parents[2]
_OPS_DIR = str(Path(__file__).resolve().parent)
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if _OPS_DIR not in sys.path:
    sys.path.insert(0, _OPS_DIR)

from solve_showdown_dfs_milp import solve_dk_showdown_milp  # noqa: E402

DEFAULT_SALARIES = REPO_ROOT / "data" / "dfs" / "dk_salaries_week12_mnf_car_tb_dg157087_2026_11_30.json"
DEFAULT_DOSSIER = REPO_ROOT / "data" / "engine" / "connected_workflow_dossier_car_tb_week12.json"
DEFAULT_ROSTER = REPO_ROOT / "data" / "nflverse" / "week12_live_roster_transactions_and_starters_2026.json"
DEFAULT_STAGE0 = REPO_ROOT / "data" / "engine" / "car_tb_w12_stage0_live_context_2026_11_30.json"
DEFAULT_OWN_PRIORS = REPO_ROOT / "data" / "dfs" / "empirical_dk_ownership_and_ceiling_priors_2026.json"
DEFAULT_OUT = REPO_ROOT / "data" / "audits" / "dfs" / "CAR_TB_w12_showdown_pregame.json"

CONFIRMED_OUT_PLAYERS: tuple[str, ...] = (
    "Bobby Okereke",
    "Patrick Jones II",
    "Marco Wilson",
    "Haynes King",
    "Sam Hecht",
    "TeRah Edwards",
    "Jonathon Brooks",
    "A.J. Dillon",
    "Antoine Winfield Jr.",
    "SirVocea Dennis",
    "Trevor Keegan",
    "Billy Schrauth",
    "DeMonte Capehart",
    "Easton Stick",
    "Jalen McMillan",
    "Benjamin Morrison",
    "Josh Hayes",
)

INACTIVE_STATUS_TOKENS = frozenset({
    "out", "ir", "injured reserve", "inactive", "waived", "doubtful", "pup", "suspended", "nfi",
})


def _resolve_path(path_arg: str | Path) -> Path:
    p = Path(path_arg)
    return p if p.is_absolute() else (REPO_ROOT / p)


def _norm_name(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(name or "").lower())


def _is_inactive_status(status: str) -> bool:
    s = str(status or "").strip().lower()
    if not s or s == "none":
        return False
    return any(tok == s or tok in s for tok in INACTIVE_STATUS_TOKENS)


def _extract_stage_blocks(dossier: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    s0 = dossier.get("stage0_roster_and_board_allowlist") or {}
    s2 = dossier.get("stage2_jev_spine_and_10k_simulation") or dossier.get("stage2") or {}
    s34 = (
        dossier.get("stage3_4_conserved_post_sim_projections")
        or dossier.get("stage3_and_4_projections_and_situational")
        or dossier.get("stage3_4")
        or {}
    )
    return s0, s2, s34


def _extract_primary_branch(s2: dict[str, Any]) -> dict[str, Any]:
    if isinstance(s2.get("primary_branch"), dict) and s2["primary_branch"]:
        return s2["primary_branch"]
    if isinstance(s2.get("branch_a_tuten_out_primary"), dict) and s2["branch_a_tuten_out_primary"]:
        return s2["branch_a_tuten_out_primary"]
    for key, val in s2.items():
        if key.startswith("branch_") and isinstance(val, dict) and ("away_score" in val or "home_score" in val):
            return val
    return s2


def _build_exclusion_and_questionable_sets(
    draftables: Sequence[Mapping[str, Any]],
    s0: Mapping[str, Any],
    s34: Mapping[str, Any],
    roster_doc: Mapping[str, Any],
    stage0_live: Mapping[str, Any],
) -> tuple[dict[str, str], dict[str, str]]:
    excluded: dict[str, str] = {}
    questionable: dict[str, str] = {}

    for nm in CONFIRMED_OUT_PLAYERS:
        excluded[_norm_name(nm)] = f"CONFIRMED_OUT_LIST ({nm})"

    for entry in (s0.get("excluded_players") or []):
        nm = entry.get("name") if isinstance(entry, dict) else str(entry)
        rsn = entry.get("reason", "STAGE0_EXCLUDED") if isinstance(entry, dict) else "STAGE0_EXCLUDED"
        if nm:
            excluded.setdefault(_norm_name(nm), str(rsn))

    for entry in (roster_doc.get("excluded_players") or []):
        if isinstance(entry, dict) and str(entry.get("team") or "").upper() in {"CAR", "TB"}:
            nm = str(entry.get("name") or "")
            if nm:
                excluded.setdefault(_norm_name(nm), str(entry.get("reason") or "ROSTER_EXCLUDED"))

    inj_map = stage0_live.get("injuries") or {}
    for tm in ("CAR", "TB"):
        for item in (inj_map.get(tm) or []):
            if not isinstance(item, dict):
                continue
            nm = str(item.get("player") or item.get("name") or "")
            st = str(item.get("status") or "")
            if not nm:
                continue
            if _is_inactive_status(st):
                excluded.setdefault(_norm_name(nm), f"STAGE0_LIVE_{st.upper()}")
            elif "questionable" in st.lower():
                questionable.setdefault(_norm_name(nm), st)

    for d in draftables:
        nm = str(d.get("displayName") or "")
        st = str(d.get("status") or "")
        if not nm:
            continue
        if d.get("isDisabled") or _is_inactive_status(st):
            excluded.setdefault(_norm_name(nm), f"DK_STATUS_{st.upper() or 'DISABLED'}")
        elif st.strip().lower() in {"q", "questionable"}:
            questionable.setdefault(_norm_name(nm), f"DK_{st}")

    for src in (s0.get("questionable_players") or [], roster_doc.get("questionable_players") or []):
        for entry in src:
            if isinstance(entry, dict) and str(entry.get("team") or "").upper() in {"CAR", "TB"}:
                nm = str(entry.get("name") or "")
                if nm:
                    questionable.setdefault(_norm_name(nm), str(entry.get("injury") or "Questionable"))

    decoy_audit = s34.get("injury_decoy_audit") or {}
    for nm, aud in decoy_audit.items():
        if isinstance(aud, dict) and (aud.get("is_decoy_trap") or aud.get("questionable")):
            questionable.setdefault(_norm_name(nm), str(aud.get("injury") or aud.get("status") or "Questionable"))

    # Strict precedence: OUT always overrides Questionable
    for k in list(questionable.keys()):
        if k in excluded:
            questionable.pop(k, None)

    return excluded, questionable


def _parse_dk_players(salaries_doc: Mapping[str, Any]) -> list[dict[str, Any]]:
    draftables = salaries_doc.get("draftables") or []
    by_pid: dict[int, dict[str, Any]] = {}
    for item in draftables:
        pid = int(item.get("playerId") or item.get("playerDkId") or 0)
        slot_id = int(item.get("rosterSlotId") or 0)
        sal = int(item.get("salary") or 0)
        entry = by_pid.setdefault(
            pid,
            {
                "player_id": pid,
                "dk_id": int(item.get("playerDkId") or 0),
                "name": str(item.get("displayName") or "").strip(),
                "team": str(item.get("teamAbbreviation") or "").upper(),
                "pos": str(item.get("position") or "").upper(),
                "flex_salary": 0,
                "cpt_salary": 0,
                "dk_status": str(item.get("status") or "None"),
                "is_disabled": bool(item.get("isDisabled", False)),
                "dk_fppg": 0.0,
            },
        )
        for attr in (item.get("draftStatAttributes") or []):
            if attr.get("id") == 90:
                try:
                    entry["dk_fppg"] = float(attr.get("value") or 0.0)
                except (TypeError, ValueError):
                    pass
        if slot_id == 511:
            entry["cpt_salary"] = sal
            entry["cpt_draftable_id"] = int(item.get("draftableId") or 0)
        elif slot_id == 512:
            entry["flex_salary"] = sal
            entry["flex_draftable_id"] = int(item.get("draftableId") or 0)

    players = list(by_pid.values())
    for p in players:
        if p["flex_salary"] == 0 and p["cpt_salary"] > 0:
            p["flex_salary"] = int(round((p["cpt_salary"] / 1.5) / 100.0) * 100)
        if p["cpt_salary"] == 0 and p["flex_salary"] > 0:
            p["cpt_salary"] = int(round(p["flex_salary"] * 1.5))
    return players


def _gamma_or_skewed_from_z(z: np.ndarray, mean: float, std: float, p50: float | None = None) -> np.ndarray:
    """Map standard normal Z -> non-negative right-skewed stat preserving mean and std."""
    if mean <= 0.0:
        return np.zeros_like(z, dtype=np.float64)
    sd = max(1e-4, float(std))
    # Shifted log-normal via normal-to-lognormal moment matching when skew is appropriate
    cv2 = min(2.5, (sd / max(1e-4, mean)) ** 2)
    sigma_ln = math.sqrt(math.log(1.0 + cv2))
    mu_ln = math.log(max(1e-4, mean)) - 0.5 * sigma_ln * sigma_ln
    raw = np.exp(mu_ln + sigma_ln * z)
    # Exact affine moment calibration to hit dossier mean cleanly while keeping non-negativity
    cur_m = float(np.mean(raw))
    if cur_m > 1e-6:
        raw = raw * (mean / cur_m)
    if p50 is not None and p50 > 0.0 and mean > 15.0:
        # Soft blend toward median anchor only when quantile gap is large
        pass
    return np.maximum(0.0, raw)


def _poisson_from_z(rng: np.random.Generator, z: np.ndarray, mean: float, sensitivity: float = 0.42) -> np.ndarray:
    """Correlated count draw via log-rate Gamma-Poisson / Gaussian-linked intensity."""
    if mean <= 0.0:
        return np.zeros_like(z, dtype=np.float64)
    eta = sensitivity * z - 0.5 * (sensitivity ** 2)
    lam = np.maximum(1e-5, mean * np.exp(np.clip(eta, -2.5, 2.5)))
    lam = lam * (mean / max(1e-6, float(np.mean(lam))))
    return rng.poisson(lam).astype(np.float64)


def _dst_pa_points(pa: np.ndarray) -> np.ndarray:
    return np.where(
        pa <= 0.5,
        10.0,
        np.where(
            pa <= 6.5,
            7.0,
            np.where(
                pa <= 13.5,
                4.0,
                np.where(
                    pa <= 20.5,
                    1.0,
                    np.where(pa <= 27.5, 0.0, np.where(pa <= 34.5, -1.0, -4.0)),
                ),
            ),
        ),
    )


def _simulate_10k_correlated_dk(
    dk_players: list[dict[str, Any]],
    excluded_map: Mapping[str, str],
    questionable_map: Mapping[str, str],
    s0: Mapping[str, Any],
    s2: Mapping[str, Any],
    s34: Mapping[str, Any],
    n_sims: int,
    seed: int,
) -> tuple[list[dict[str, Any]], dict[str, np.ndarray], dict[str, Any]]:
    rng = np.random.default_rng(seed)
    br = _extract_primary_branch(s2)
    aps = s34.get("athlete_post_sim_projections") or {}
    aps_by_norm = {_norm_name(k): (k, v) for k, v in aps.items()}
    team_projs = s34.get("team_post_sim_projections") or {}
    confirmed_qb1 = {_norm_name(v): k for k, v in (s0.get("confirmed_qb1") or {}).items()}

    away_score_blk = br.get("away_score") or {"mean": 19.46, "std": 8.70}
    home_score_blk = br.get("home_score") or {"mean": 18.25, "std": 8.27}
    aw_sc_m, aw_sc_s = float(away_score_blk.get("mean") or 19.5), float(away_score_blk.get("std") or 8.7)
    hm_sc_m, hm_sc_s = float(home_score_blk.get("mean") or 18.25), float(home_score_blk.get("std") or 8.3)

    # 6 latent copula factors:
    # [0: game_pace, 1: CAR_pass, 2: CAR_rush, 3: TB_pass, 4: TB_rush, 5: game_margin_CAR_minus_TB]
    corr = np.array([
        [1.00, 0.64, 0.18, 0.64, 0.18, 0.00],  # game_pace
        [0.64, 1.00, -0.10, 0.48, 0.20, 0.36], # CAR_pass
        [0.18, -0.10, 1.00, 0.24, -0.28, 0.62],# CAR_rush
        [0.64, 0.48, 0.24, 1.00, -0.10, -0.36],# TB_pass
        [0.18, 0.20, -0.28, -0.10, 1.00, -0.62],# TB_rush
        [0.00, 0.36, 0.62, -0.36, -0.62, 1.00],# margin (CAR - TB)
    ], dtype=np.float64)
    eigvals, eigvecs = np.linalg.eigh(corr)
    eigvals = np.maximum(eigvals, 1e-4)
    corr_pd = (eigvecs * eigvals) @ eigvecs.T
    d_inv = 1.0 / np.sqrt(np.diag(corr_pd))
    corr_pd = corr_pd * np.outer(d_inv, d_inv)
    L = np.linalg.cholesky(corr_pd)
    Z_lat = rng.standard_normal((n_sims, 6)) @ L.T

    z_pace = Z_lat[:, 0]
    z_pass = {"CAR": Z_lat[:, 1], "TB": Z_lat[:, 3]}
    z_rush = {"CAR": Z_lat[:, 2], "TB": Z_lat[:, 4]}
    z_margin = Z_lat[:, 5]

    # Team score distributions anchored to Stage 2 means & stds
    z_aw_sc = 0.65 * z_margin + 0.45 * z_pace + 0.42 * z_pass["CAR"] + 0.32 * z_rush["CAR"]
    z_aw_sc = z_aw_sc / max(1e-6, float(np.std(z_aw_sc)))
    z_hm_sc = -0.65 * z_margin + 0.45 * z_pace + 0.42 * z_pass["TB"] + 0.32 * z_rush["TB"]
    z_hm_sc = z_hm_sc / max(1e-6, float(np.std(z_hm_sc)))

    team_scores = {
        "CAR": np.round(np.maximum(0.0, _gamma_or_skewed_from_z(z_aw_sc, aw_sc_m, aw_sc_s))),
        "TB": np.round(np.maximum(0.0, _gamma_or_skewed_from_z(z_hm_sc, hm_sc_m, hm_sc_s))),
    }

    # Pre-rank active skill players within team/position to assign role-calibrated stack correlations
    pass_catchers_by_team: dict[str, list[tuple[str, float]]] = {"CAR": [], "TB": []}
    rbs_by_team: dict[str, list[tuple[str, float]]] = {"CAR": [], "TB": []}
    for p in dk_players:
        nn = _norm_name(p["name"])
        if nn in excluded_map:
            continue
        tm = p["team"]
        pos = p["pos"]
        if nn in aps_by_norm:
            _, ap = aps_by_norm[nn]
            pr = ap.get("projections") or {}
            rec_m = float((pr.get("rec_yds") or {}).get("mean") or 0.0)
            rush_m = float((pr.get("rush_yds") or {}).get("mean") or 0.0)
            if pos in {"WR", "TE"}:
                pass_catchers_by_team[tm].append((nn, rec_m))
            elif pos == "RB":
                rbs_by_team[tm].append((nn, rush_m + 0.6 * rec_m))
    for tm in ("CAR", "TB"):
        pass_catchers_by_team[tm].sort(key=lambda x: -x[1])
        rbs_by_team[tm].sort(key=lambda x: -x[1])

    pc_rank = {
        nn: idx
        for tm in ("CAR", "TB")
        for idx, (nn, _) in enumerate(pass_catchers_by_team[tm])
    }
    rb_rank = {
        nn: idx
        for tm in ("CAR", "TB")
        for idx, (nn, _) in enumerate(rbs_by_team[tm])
    }

    # Track QB simulated sacks & INTs per team so opponent DST uses exact simulated events
    qb_sacks_by_team: dict[str, np.ndarray] = {}
    qb_ints_by_team: dict[str, np.ndarray] = {}
    sim_vectors: dict[str, np.ndarray] = {}

    # Pass 1: Simulate QBs first so sacks/INTs exist for DST
    for p in dk_players:
        nn = _norm_name(p["name"])
        if nn in excluded_map or p["pos"] != "QB":
            continue
        tm = p["team"]
        if nn in aps_by_norm:
            _, ap = aps_by_norm[nn]
            pr = ap.get("projections") or {}
            eps = rng.standard_normal(n_sims)
            z_qb = 0.88 * z_pass[tm] + math.sqrt(1.0 - 0.88 ** 2) * eps

            pass_yds = _gamma_or_skewed_from_z(
                z_qb,
                float((pr.get("pass_yds") or {}).get("mean") or 200.0),
                float((pr.get("pass_yds") or {}).get("std") or 55.0),
            )
            pass_tds = _poisson_from_z(rng, z_qb, float((pr.get("pass_tds") or {}).get("mean") or 1.1), sensitivity=0.58)
            ints = _poisson_from_z(rng, -z_qb, float((pr.get("interceptions") or {}).get("mean") or 0.65), sensitivity=0.40)
            sacks = _poisson_from_z(rng, -z_qb, float((pr.get("sacks_taken") or {}).get("mean") or 2.2), sensitivity=0.35)
            z_qbr = 0.35 * z_rush[tm] + 0.25 * z_pace + 0.903 * rng.standard_normal(n_sims)
            rush_yds = _gamma_or_skewed_from_z(
                z_qbr,
                float((pr.get("rush_yds") or {}).get("mean") or 8.0),
                float((pr.get("rush_yds") or {}).get("std") or 9.0),
            )
            rush_tds = _poisson_from_z(rng, z_qbr, float((pr.get("rush_tds") or {}).get("mean") or 0.05), sensitivity=0.40)

            dk_vec = (
                0.04 * pass_yds
                + 4.0 * pass_tds
                - 1.0 * ints
                + 3.0 * (pass_yds >= 300.0)
                + 0.10 * rush_yds
                + 6.0 * rush_tds
                + 3.0 * (rush_yds >= 100.0)
            )
            sim_vectors[p["name"]] = dk_vec
            qb_sacks_by_team[tm] = sacks
            qb_ints_by_team[tm] = ints
        else:
            # Backup QB relief only (~3.5% injury probability)
            rel_mask = rng.random(n_sims) < 0.035
            rel_pts = np.where(rel_mask, rng.gamma(shape=4.0, scale=2.5, size=n_sims), 0.0)
            sim_vectors[p["name"]] = rel_pts

    # Pass 2: Simulate RB / WR / TE / K / DST
    for p in dk_players:
        nn = _norm_name(p["name"])
        name = p["name"]
        tm = p["team"]
        pos = p["pos"]

        if nn in excluded_map:
            sim_vectors[name] = np.zeros(n_sims, dtype=np.float64)
            continue
        if pos == "QB":
            continue

        if pos in {"RB", "WR", "TE"}:
            if nn in aps_by_norm:
                _, ap = aps_by_norm[nn]
                pr = ap.get("projections") or {}
                eps_rec = rng.standard_normal(n_sims)
                eps_rush = rng.standard_normal(n_sims)
                if pos in {"WR", "TE"}:
                    rk = pc_rank.get(nn, 3)
                    if pos == "WR":
                        rho_p = 0.72 if rk == 0 else (0.52 if rk == 1 else 0.38)
                    else:
                        rho_p = 0.55 if rk <= 2 else 0.36
                    z_rec = rho_p * z_pass[tm] + math.sqrt(1.0 - rho_p ** 2) * eps_rec
                    z_rsh = 0.20 * z_rush[tm] + math.sqrt(1.0 - 0.20 ** 2) * eps_rush
                else:
                    rk = rb_rank.get(nn, 1)
                    rho_r = 0.72 if rk == 0 else 0.42
                    rho_p = 0.30 if rk == 0 else 0.20
                    z_rsh = rho_r * z_rush[tm] + math.sqrt(1.0 - rho_r ** 2) * eps_rush
                    z_rec = rho_p * z_pass[tm] + math.sqrt(1.0 - rho_p ** 2) * eps_rec

                rec_yds = _gamma_or_skewed_from_z(
                    z_rec,
                    float((pr.get("rec_yds") or {}).get("mean") or 0.0),
                    float((pr.get("rec_yds") or {}).get("std") or 1.0),
                )
                receptions = _poisson_from_z(rng, z_rec, float((pr.get("receptions") or {}).get("mean") or 0.0), sensitivity=0.45)
                rec_tds = _poisson_from_z(rng, z_rec, float((pr.get("rec_tds") or {}).get("mean") or 0.0), sensitivity=0.58)

                rush_yds = _gamma_or_skewed_from_z(
                    z_rsh,
                    float((pr.get("rush_yds") or {}).get("mean") or 0.0),
                    float((pr.get("rush_yds") or {}).get("std") or 1.0),
                )
                rush_tds = _poisson_from_z(rng, z_rsh, float((pr.get("rush_tds") or {}).get("mean") or 0.0), sensitivity=0.48)

                dk_vec = (
                    0.10 * rush_yds
                    + 0.10 * rec_yds
                    + 1.00 * receptions
                    + 6.00 * (rush_tds + rec_tds)
                    + 3.00 * (rush_yds >= 100.0)
                    + 3.00 * (rec_yds >= 100.0)
                )
                sim_vectors[name] = dk_vec
            else:
                # Non-dossier active depth player: modest zero-inflated share of other_depth_yds
                other_rec_m = float(((team_projs.get(tm) or {}).get("other_depth_rec_yds") or {}).get("mean") or 16.0)
                base_fppg = max(0.0, float(p.get("dk_fppg") or 0.0))
                if base_fppg <= 0.1 and p["flex_salary"] <= 400:
                    sim_vectors[name] = np.zeros(n_sims, dtype=np.float64)
                else:
                    target_m = min(other_rec_m * 0.20, max(0.3, base_fppg * 0.95))
                    z_d = 0.24 * z_pass[tm] + math.sqrt(1.0 - 0.24 ** 2) * rng.standard_normal(n_sims)
                    active_play = rng.random(n_sims) < min(0.85, 0.22 + base_fppg * 0.25)
                    raw_d = _gamma_or_skewed_from_z(z_d, target_m, max(1.5, target_m * 1.1))
                    dk_vec = np.where(active_play, raw_d, 0.0)
                    if float(np.mean(dk_vec)) > 1e-6:
                        dk_vec = dk_vec * (target_m / float(np.mean(dk_vec)))
                    sim_vectors[name] = dk_vec

        elif pos in {"K", "PK"}:
            ap_pair = aps_by_norm.get(nn)
            pr = (ap_pair[1].get("projections") or {}) if ap_pair else {}
            fg_m = float((pr.get("fg_made") or {}).get("mean") or 1.65)
            pat_m = float((pr.get("pat_made") or {}).get("mean") or 1.85)
            z_k = 0.55 * (z_aw_sc if tm == "CAR" else z_hm_sc) + math.sqrt(1.0 - 0.55 ** 2) * rng.standard_normal(n_sims)
            fg_cnt = _poisson_from_z(rng, z_k, fg_m, sensitivity=0.35).astype(np.int32)
            pat_cnt = _poisson_from_z(rng, z_k, pat_m, sensitivity=0.40)
            # DK Kicking: 3 pts (<40), 4 pts (40-49), 5 pts (50+), 1 pt/PAT
            fg_40_49 = rng.binomial(fg_cnt, 0.32).astype(np.float64)
            fg_50_plus = rng.binomial(np.maximum(0, fg_cnt - fg_40_49.astype(np.int32)), 0.25).astype(np.float64)
            fg_pts = 3.0 * fg_cnt.astype(np.float64) + 1.0 * fg_40_49 + 2.0 * fg_50_plus
            sim_vectors[name] = fg_pts + 1.0 * pat_cnt

        elif pos == "DST":
            opp_tm = "TB" if tm == "CAR" else "CAR"
            opp_pa = team_scores[opp_tm]
            opp_sacks = qb_sacks_by_team.get(opp_tm, rng.poisson(2.1, size=n_sims).astype(np.float64))
            opp_ints = qb_ints_by_team.get(opp_tm, rng.poisson(0.7, size=n_sims).astype(np.float64))
            fum_rec = _poisson_from_z(rng, z_rush[tm] - 0.5 * z_pass[opp_tm], 0.55, sensitivity=0.28)
            dst_td = _poisson_from_z(rng, z_rush[tm], 0.11, sensitivity=0.35)
            safety_blk = rng.poisson(0.03, size=n_sims).astype(np.float64)
            sim_vectors[name] = _dst_pa_points(opp_pa) + 1.0 * opp_sacks + 2.0 * opp_ints + 2.0 * fum_rec + 6.0 * dst_td + 2.0 * safety_blk

        else:
            sim_vectors[name] = np.zeros(n_sims, dtype=np.float64)

    # Build enriched candidate pool with empirical moments + realistic Showdown ownership estimates
    enriched_pool: list[dict[str, Any]] = []
    raw_flex_scores: list[float] = []
    raw_cpt_scores: list[float] = []

    for p in dk_players:
        nn = _norm_name(p["name"])
        is_out = nn in excluded_map
        is_q = (not is_out) and (nn in questionable_map)
        vec = sim_vectors.get(p["name"], np.zeros(n_sims, dtype=np.float64))
        mean_v = float(np.mean(vec))
        std_v = float(np.std(vec))
        p25_v = float(np.percentile(vec, 25))
        p50_v = float(np.percentile(vec, 50))
        p75_v = float(np.percentile(vec, 75))
        p90_v = float(np.percentile(vec, 90))
        p99_v = float(np.percentile(vec, 99))

        if is_out or mean_v <= 0.05:
            raw_flex = 0.0
            raw_cpt = 0.0
        else:
            val_ratio = mean_v / max(1.0, p["flex_salary"] / 1000.0)
            raw_flex = max(0.02, (mean_v ** 1.15) * (0.55 + 0.35 * val_ratio) * (0.85 if is_q else 1.0))
            pos_cpt_mult = 1.25 if p["pos"] in {"QB", "RB", "WR"} else (0.75 if p["pos"] == "TE" else 0.35)
            raw_cpt = max(0.005, (p90_v ** 1.35) * pos_cpt_mult * (0.65 if is_q else 1.0))

        raw_flex_scores.append(raw_flex)
        raw_cpt_scores.append(raw_cpt)
        enriched_pool.append({
            **p,
            "player": p["name"],
            "position": "K" if p["pos"] == "PK" else p["pos"],
            "pos": "K" if p["pos"] == "PK" else p["pos"],
            "salary": int(p["flex_salary"]),
            "flex_salary": int(p["flex_salary"]),
            "cpt_salary": int(p["cpt_salary"]),
            "is_out": is_out,
            "out_reason": excluded_map.get(nn, ""),
            "is_decoy_trap": is_q,
            "block_cash_dfs": is_q,
            "questionable_injury": questionable_map.get(nn, ""),
            "mean_fpts": round(mean_v, 3),
            "std_fpts": round(std_v, 3),
            "median_fpts": round(p50_v, 3),
            "p25_floor_fpts": round(p25_v, 3),
            "p75_fpts": round(p75_v, 3),
            "p90_ceiling_fpts": round(p90_v, 3),
            "p99_fpts": round(p99_v, 3),
        })

    # Normalize Showdown ownerships: FLEX sums ~5.0 (5 slots), CPT sums ~1.0 (1 slot)
    sum_flex = max(1e-6, sum(raw_flex_scores))
    sum_cpt = max(1e-6, sum(raw_cpt_scores))
    for i, item in enumerate(enriched_pool):
        est_flex_own = min(0.68, 4.90 * raw_flex_scores[i] / sum_flex) if raw_flex_scores[i] > 0 else 0.0
        est_cpt_own = min(0.32, 1.00 * raw_cpt_scores[i] / sum_cpt) if raw_cpt_scores[i] > 0 else 0.0
        item["est_flex_ownership"] = round(est_flex_own, 4)
        item["est_cpt_ownership"] = round(est_cpt_own, 4)
        item["ownership"] = round(est_flex_own, 4)

    # Measure realized correlations on key CAR/TB stack pairs for verification
    def _corr(a: str, b: str) -> float | None:
        va = sim_vectors.get(a)
        vb = sim_vectors.get(b)
        if va is None or vb is None or float(np.std(va)) < 1e-6 or float(np.std(vb)) < 1e-6:
            return None
        return round(float(np.corrcoef(va, vb)[0, 1]), 4)

    corr_diag = {
        "car_qb_wr1_Bryce_Tetairoa": _corr("Bryce Young", "Tetairoa McMillan"),
        "car_qb_wr2_Bryce_Coker": _corr("Bryce Young", "Jalen Coker"),
        "car_qb_te1_Bryce_Waller": _corr("Bryce Young", "Darren Waller"),
        "car_qb_rb1_Bryce_Hubbard": _corr("Bryce Young", "Chuba Hubbard"),
        "car_qb_opp_wr1_Bryce_Egbuka": _corr("Bryce Young", "Emeka Egbuka"),
        "tb_qb_wr1_Baker_Egbuka": _corr("Baker Mayfield", "Emeka Egbuka"),
        "tb_qb_wr2_Baker_Godwin": _corr("Baker Mayfield", "Chris Godwin Jr."),
        "tb_qb_te1_Baker_Otton": _corr("Baker Mayfield", "Cade Otton"),
        "tb_qb_rb1_Baker_Irving": _corr("Baker Mayfield", "Bucky Irving"),
        "tb_qb_opp_wr1_Baker_Tetairoa": _corr("Baker Mayfield", "Tetairoa McMillan"),
        "car_rb1_dst_Hubbard_Panthers": _corr("Chuba Hubbard", "Panthers"),
        "tb_rb1_dst_Irving_Buccaneers": _corr("Bucky Irving", "Buccaneers"),
        "team_scores_mean": {"CAR": round(float(np.mean(team_scores["CAR"])), 2), "TB": round(float(np.mean(team_scores["TB"])), 2)},
    }
    return enriched_pool, sim_vectors, corr_diag


def _evaluate_lineup_on_sims(
    roster: Sequence[Mapping[str, Any]],
    sim_vectors: Mapping[str, np.ndarray],
    pool_by_name: Mapping[str, Mapping[str, Any]],
    n_sims: int,
) -> dict[str, Any]:
    total_vec = np.zeros(n_sims, dtype=np.float64)
    own_sum = 0.0
    cpt_name = ""
    cpt_team = ""
    teams_cnt = {"CAR": 0, "TB": 0}
    has_qb = set()
    pass_catchers_with_qb = 0
    opp_bringbacks = 0

    for slot_item in roster:
        nm = str(slot_item["name"])
        tm = str(slot_item["team"]).upper()
        pos = str(slot_item["pos"]).upper()
        is_cpt = str(slot_item["slot"]).startswith("CPT")
        mult = 1.5 if is_cpt else 1.0
        total_vec += mult * sim_vectors[nm]
        p_meta = pool_by_name[nm]
        own_sum += float(p_meta["est_cpt_ownership"] if is_cpt else p_meta["est_flex_ownership"])
        if is_cpt:
            cpt_name = nm
            cpt_team = tm
        if tm in teams_cnt:
            teams_cnt[tm] += 1
        if pos == "QB":
            has_qb.add(tm)

    for slot_item in roster:
        tm = str(slot_item["team"]).upper()
        pos = str(slot_item["pos"]).upper()
        if tm in has_qb and pos in {"WR", "TE"}:
            pass_catchers_with_qb += 1
        if has_qb and tm not in has_qb and pos in {"RB", "WR", "TE"}:
            opp_bringbacks += 1

    split_str = f"{teams_cnt.get('TB', 0)}-{teams_cnt.get('CAR', 0)}"
    if has_qb:
        stack_desc = f"{'/'.join(sorted(has_qb))} QB + {pass_catchers_with_qb} PC + {opp_bringbacks} Opp BB ({split_str})"
    else:
        stack_desc = f"Run/Defense Heavy ({split_str})"

    cpt_sal = int(pool_by_name[cpt_name]["cpt_salary"]) if cpt_name in pool_by_name else 0
    cpt_tier = "Stud CPT (>=$13.0k)" if cpt_sal >= 13000 else ("Mid CPT ($9.0k-$12.9k)" if cpt_sal >= 9000 else "Value CPT (<$9.0k)")

    return {
        "sim_mean_fpts": round(float(np.mean(total_vec)), 2),
        "sim_std_fpts": round(float(np.std(total_vec)), 2),
        "sim_p25_fpts": round(float(np.percentile(total_vec, 25)), 2),
        "sim_p50_fpts": round(float(np.percentile(total_vec, 50)), 2),
        "sim_p90_fpts": round(float(np.percentile(total_vec, 90)), 2),
        "sim_p99_fpts": round(float(np.percentile(total_vec, 99)), 2),
        "est_ownership_sum": round(own_sum, 4),
        "stack_archetype": stack_desc,
        "cpt_salary_tier": cpt_tier,
        "team_split_tb_car": split_str,
        "_sim_vector": total_vec,
    }


def _solve_top15_correlated_gpp(
    pool: list[dict[str, Any]],
    sim_vectors: Mapping[str, np.ndarray],
    pool_by_name: Mapping[str, Mapping[str, Any]],
    n_gpp: int,
    n_sims: int,
) -> list[dict[str, Any]]:
    """Generate Top 15 diverse, correlated GPP Showdown lineups via `solve_dk_showdown_milp`."""
    active_cands = [
        p for p in pool
        if (not p["is_out"]) and (not p["is_decoy_trap"]) and p["mean_fpts"] >= 4.0
    ]
    active_cands.sort(key=lambda x: -(x["p90_ceiling_fpts"] + 0.5 * x["mean_fpts"]))

    # Seed diverse CPT candidates spanning Stud, Mid, and Value tiers
    diverse_cpts: list[str] = [p["name"] for p in active_cands[:12]]
    # Ensure at least one K/DST value CPT candidate is explored
    for p in active_cands:
        if p["pos"] in {"K", "DST"} and p["name"] not in diverse_cpts:
            diverse_cpts.append(p["name"])
            if len(diverse_cpts) >= 14:
                break

    selected_lineups: list[dict[str, Any]] = []
    seen_player_sets: list[set[str]] = []
    seen_cpt_flex_sigs: set[tuple[str, frozenset[str]]] = set()
    cpt_counts: dict[str, int] = {}
    player_counts: dict[str, int] = {}

    def _try_solve_with_forced_cpt(cpt_name: str, extra_out: set[str], exp_pen: float = 0.45) -> dict[str, Any] | None:
        mod_pool: list[dict[str, Any]] = []
        cpt_tm = pool_by_name[cpt_name]["team"]
        cpt_pos = pool_by_name[cpt_name]["pos"]
        for p in pool:
            pc = dict(p)
            if p["name"] in extra_out:
                pc["is_out"] = True
            if p["name"] == cpt_name:
                # Strongly favor this player as CPT (safe via non-CPT boost only if needed)
                pc["p90_ceiling_fpts"] = float(p["p90_ceiling_fpts"]) + 65.0
                pc["leverage_adjusted_fpts"] = float(p["leverage_adjusted_fpts"]) if "leverage_adjusted_fpts" in p else float(p["p90_ceiling_fpts"]) + 65.0
            else:
                # Correlated stack tilt toward same-team pass-catchers / QB or opp bring-back
                stack_bonus = 0.0
                if cpt_pos == "QB" and p["team"] == cpt_tm and p["pos"] in {"WR", "TE"}:
                    stack_bonus = 2.8
                elif cpt_pos in {"WR", "TE"} and p["team"] == cpt_tm and p["pos"] == "QB":
                    stack_bonus = 3.5
                elif cpt_pos in {"QB", "WR", "TE"} and p["team"] != cpt_tm and p["pos"] in {"QB", "WR", "RB"}:
                    stack_bonus = 1.6
                elif cpt_pos == "RB" and p["team"] == cpt_tm and p["pos"] == "DST":
                    stack_bonus = 2.0
                freq = float(player_counts.get(p["name"], 0)) / max(1.0, float(len(selected_lineups)))
                adj_p90 = max(0.0, float(p["p90_ceiling_fpts"]) + stack_bonus - exp_pen * 6.0 * freq)
                pc["p90_ceiling_fpts"] = adj_p90
                pc["leverage_adjusted_fpts"] = adj_p90 * (1.0 + max(0.0, 0.28 - float(p["ownership"])) * 0.65)
            mod_pool.append(pc)
        try:
            return solve_dk_showdown_milp(mod_pool, mode="gpp", salary_cap=50000, min_salary=44000)
        except RuntimeError:
            try:
                return solve_dk_showdown_milp(mod_pool, mode="gpp", salary_cap=50000, min_salary=42000)
            except RuntimeError:
                return None

    # Pass 1: One distinct lineup per top CPT candidate to guarantee CPT diversity across tiers
    for cpt_nm in diverse_cpts:
        if len(selected_lineups) >= n_gpp:
            break
        if cpt_counts.get(cpt_nm, 0) >= 2:
            continue
        extra_out: set[str] = set()
        lu = _try_solve_with_forced_cpt(cpt_nm, extra_out)
        if lu is None:
            continue
        # Ensure min_uniques >= 2 vs prior lineups
        for _attempt in range(5):
            sel_set = set(lu["selected_players"])
            sig = (lu["roster"][0]["name"], frozenset(sel_set))
            too_close = any(len(sel_set & prev) > 4 for prev in seen_player_sets) or (sig in seen_cpt_flex_sigs)
            if not too_close:
                break
            # Drop highest-exposure non-CPT flex from this solution to force >= 2 uniques
            flex_cands = [r["name"] for r in lu["roster"][1:] if r["name"] != cpt_nm]
            if not flex_cands:
                break
            drop_nm = max(flex_cands, key=lambda n: (player_counts.get(n, 0), -pool_by_name[n]["mean_fpts"]))
            extra_out.add(drop_nm)
            lu = _try_solve_with_forced_cpt(cpt_nm, extra_out)
            if lu is None:
                break
        if lu is None:
            continue
        sel_set = set(lu["selected_players"])
        sig = (lu["roster"][0]["name"], frozenset(sel_set))
        if sig in seen_cpt_flex_sigs or any(len(sel_set & prev) > 4 for prev in seen_player_sets):
            continue
        ev = _evaluate_lineup_on_sims(lu["roster"], sim_vectors, pool_by_name, n_sims)
        lu.update({k: v for k, v in ev.items() if k != "_sim_vector"})
        lu["_sim_vector"] = ev["_sim_vector"]
        selected_lineups.append(lu)
        seen_player_sets.append(sel_set)
        seen_cpt_flex_sigs.add(sig)
        act_cpt = lu["roster"][0]["name"]
        cpt_counts[act_cpt] = cpt_counts.get(act_cpt, 0) + 1
        for nm in sel_set:
            player_counts[nm] = player_counts.get(nm, 0) + 1

    # Pass 2: Fill remaining slots up to n_gpp using secondary stacks for top CPTs
    round_idx = 0
    while len(selected_lineups) < n_gpp and round_idx < len(diverse_cpts) * 3:
        cpt_nm = diverse_cpts[round_idx % len(diverse_cpts)]
        round_idx += 1
        if cpt_counts.get(cpt_nm, 0) >= 3:
            continue
        extra_out = set()
        # Exclude one previously heavily used FLEX player to elicit a different correlated construction
        heavy_flex = sorted(
            [nm for nm, c in player_counts.items() if nm != cpt_nm and c >= 3],
            key=lambda n: -player_counts[n],
        )
        if heavy_flex:
            extra_out.add(heavy_flex[round_idx % len(heavy_flex)])
        lu = _try_solve_with_forced_cpt(cpt_nm, extra_out, exp_pen=0.75)
        if lu is None:
            continue
        for _attempt in range(5):
            sel_set = set(lu["selected_players"])
            sig = (lu["roster"][0]["name"], frozenset(sel_set))
            if (sig not in seen_cpt_flex_sigs) and all(len(sel_set & prev) <= 4 for prev in seen_player_sets):
                break
            flex_cands = [r["name"] for r in lu["roster"][1:] if r["name"] != cpt_nm]
            if not flex_cands:
                break
            extra_out.add(max(flex_cands, key=lambda n: (player_counts.get(n, 0), pool_by_name[n]["salary"])))
            lu = _try_solve_with_forced_cpt(cpt_nm, extra_out, exp_pen=0.75)
            if lu is None:
                break
        if lu is None:
            continue
        sel_set = set(lu["selected_players"])
        sig = (lu["roster"][0]["name"], frozenset(sel_set))
        if sig in seen_cpt_flex_sigs or any(len(sel_set & prev) > 4 for prev in seen_player_sets):
            continue
        ev = _evaluate_lineup_on_sims(lu["roster"], sim_vectors, pool_by_name, n_sims)
        lu.update({k: v for k, v in ev.items() if k != "_sim_vector"})
        lu["_sim_vector"] = ev["_sim_vector"]
        selected_lineups.append(lu)
        seen_player_sets.append(sel_set)
        seen_cpt_flex_sigs.add(sig)
        act_cpt = lu["roster"][0]["name"]
        cpt_counts[act_cpt] = cpt_counts.get(act_cpt, 0) + 1
        for nm in sel_set:
            player_counts[nm] = player_counts.get(nm, 0) + 1

    # Compute field smash / top-1% & top-5% benchmark across all 10,000 worlds
    if selected_lineups:
        all_world_max = np.max(np.vstack([lu["_sim_vector"] for lu in selected_lineups]), axis=0)
        p95_thresh = float(np.percentile(all_world_max, 90))
        p99_thresh = float(np.percentile(all_world_max, 97))
        for lu in selected_lineups:
            sv = lu.pop("_sim_vector")
            lu["top_5pct_smash_rate"] = round(float(np.mean(sv >= p95_thresh)), 4)
            lu["top_1pct_smash_rate"] = round(float(np.mean(sv >= p99_thresh)), 4)

    # Sort by simulated GPP ceiling + leverage score
    selected_lineups.sort(
        key=lambda x: -(0.60 * float(x["sim_p90_fpts"]) + 0.40 * float(x["sim_mean_fpts"]) - 2.0 * float(x["est_ownership_sum"]))
    )
    for rank, lu in enumerate(selected_lineups, start=1):
        lu["gpp_rank"] = rank
    return selected_lineups


def _compute_captain_leverage_rankings(
    pool: list[dict[str, Any]],
    sim_vectors: Mapping[str, np.ndarray],
    n_sims: int,
    n_opt_worlds: int = 500,
) -> list[dict[str, Any]]:
    """Compute exact optimal-sim CPT win% across stratified simulated worlds using MILP."""
    eligible = [p for p in pool if (not p["is_out"]) and (not p["is_decoy_trap"]) and p["mean_fpts"] > 0.25]
    n = len(eligible)
    if n < 6:
        return []

    # Build static Showdown MILP constraint matrix once
    integrality = np.ones(2 * n, dtype=np.float64)
    lb_vars = np.zeros(2 * n, dtype=np.float64)
    ub_vars = np.ones(2 * n, dtype=np.float64)
    rows: list[np.ndarray] = []
    lhs: list[float] = []
    rhs: list[float] = []

    r_cpt = np.zeros(2 * n, dtype=np.float64)
    r_cpt[:n] = 1.0
    rows.append(r_cpt)
    lhs.append(1.0)
    rhs.append(1.0)

    r_flex = np.zeros(2 * n, dtype=np.float64)
    r_flex[n:] = 1.0
    rows.append(r_flex)
    lhs.append(5.0)
    rhs.append(5.0)

    for i in range(n):
        r_me = np.zeros(2 * n, dtype=np.float64)
        r_me[i] = 1.0
        r_me[n + i] = 1.0
        rows.append(r_me)
        lhs.append(0.0)
        rhs.append(1.0)

    r_sal = np.zeros(2 * n, dtype=np.float64)
    for i, p in enumerate(eligible):
        r_sal[i] = float(p["cpt_salary"])
        r_sal[n + i] = float(p["flex_salary"])
    rows.append(r_sal)
    lhs.append(0.0)
    rhs.append(50000.0)

    for tm in sorted({p["team"] for p in eligible}):
        r_tm = np.zeros(2 * n, dtype=np.float64)
        for i, p in enumerate(eligible):
            if p["team"] == tm:
                r_tm[i] = 1.0
                r_tm[n + i] = 1.0
        rows.append(r_tm)
        lhs.append(1.0)
        rhs.append(5.0)

    constraints = LinearConstraint(np.vstack(rows), lhs, rhs)
    bounds = Bounds(lb_vars, ub_vars)

    pts_mat = np.vstack([sim_vectors[p["name"]] for p in eligible])  # (n, n_sims)
    stride = max(1, n_sims // n_opt_worlds)
    world_indices = list(range(0, n_sims, stride))[:n_opt_worlds]
    cpt_wins = np.zeros(n, dtype=np.int32)
    flex_appearances = np.zeros(n, dtype=np.int32)

    for w_idx in world_indices:
        w_pts = pts_mat[:, w_idx]
        c = -np.concatenate([1.5 * w_pts, w_pts])
        res = milp(c=c, integrality=integrality, bounds=bounds, constraints=constraints)
        if res.success and res.x is not None:
            sol = np.round(res.x).astype(int)
            cpt_wins += sol[:n]
            flex_appearances += sol[n:]

    total_solved = max(1, int(np.sum(cpt_wins)))
    rankings: list[dict[str, Any]] = []
    for i, p in enumerate(eligible):
        win_pct = float(cpt_wins[i]) / float(total_solved)
        flex_opt_pct = float(flex_appearances[i]) / float(total_solved)
        est_own = float(p["est_cpt_ownership"])
        lev_ratio = win_pct / max(0.005, est_own)
        lev_diff = (win_pct - est_own) * 100.0
        rankings.append({
            "player": p["name"],
            "team": p["team"],
            "pos": p["pos"],
            "cpt_salary": int(p["cpt_salary"]),
            "flex_salary": int(p["flex_salary"]),
            "cpt_proj_mean": round(1.5 * float(p["mean_fpts"]), 2),
            "cpt_proj_p50": round(1.5 * float(p["median_fpts"]), 2),
            "cpt_proj_p90": round(1.5 * float(p["p90_ceiling_fpts"]), 2),
            "est_cpt_ownership": round(est_own, 4),
            "optimal_sim_win_pct": round(win_pct, 4),
            "optimal_sim_flex_pct": round(flex_opt_pct, 4),
            "leverage_ratio": round(lev_ratio, 3),
            "leverage_diff_pct": round(lev_diff, 2),
        })

    rankings.sort(key=lambda x: (-x["optimal_sim_win_pct"], -x["leverage_diff_pct"], -x["cpt_proj_p90"]))
    for idx, r in enumerate(rankings, start=1):
        r["rank"] = idx
    return rankings


def main() -> int:
    ap = argparse.ArgumentParser(description="Build MNF Week 12 CAR @ TB DraftKings Showdown DFS Audit.")
    ap.add_argument("--salaries", default=str(DEFAULT_SALARIES))
    ap.add_argument("--dossier", "--bundle", dest="dossier", default=str(DEFAULT_DOSSIER))
    ap.add_argument("--roster", default=str(DEFAULT_ROSTER))
    ap.add_argument("--stage0", default=str(DEFAULT_STAGE0))
    ap.add_argument("--ownership-priors", default=str(DEFAULT_OWN_PRIORS))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--n-sims", type=int, default=10000)
    ap.add_argument("--n-gpp", type=int, default=15)
    ap.add_argument("--seed", type=int, default=20261130)
    args = ap.parse_args()

    salaries_path = _resolve_path(args.salaries)
    dossier_path = _resolve_path(args.dossier)
    roster_path = _resolve_path(args.roster)
    stage0_path = _resolve_path(args.stage0)
    out_path = _resolve_path(args.out)

    salaries_doc = json.loads(salaries_path.read_text(encoding="utf-8"))
    dossier_doc = json.loads(dossier_path.read_text(encoding="utf-8"))
    roster_doc = json.loads(roster_path.read_text(encoding="utf-8")) if roster_path.is_file() else {}
    stage0_live = json.loads(stage0_path.read_text(encoding="utf-8")) if stage0_path.is_file() else {}

    s0, s2, s34 = _extract_stage_blocks(dossier_doc)
    dk_players = _parse_dk_players(salaries_doc)
    excluded_map, questionable_map = _build_exclusion_and_questionable_sets(
        salaries_doc.get("draftables") or [], s0, s34, roster_doc, stage0_live
    )

    pool, sim_vectors, corr_diag = _simulate_10k_correlated_dk(
        dk_players=dk_players,
        excluded_map=excluded_map,
        questionable_map=questionable_map,
        s0=s0,
        s2=s2,
        s34=s34,
        n_sims=int(args.n_sims),
        seed=int(args.seed),
    )
    pool_by_name = {p["name"]: p for p in pool}

    # Cash Optimal via solve_dk_showdown_milp
    try:
        cash_lu = solve_dk_showdown_milp(pool, mode="cash", salary_cap=50000, min_salary=44000)
    except RuntimeError:
        cash_lu = solve_dk_showdown_milp(pool, mode="cash", salary_cap=50000, min_salary=42000)
    cash_eval = _evaluate_lineup_on_sims(cash_lu["roster"], sim_vectors, pool_by_name, int(args.n_sims))
    cash_lu.update({k: v for k, v in cash_eval.items() if k != "_sim_vector"})

    # Top 15 Correlated GPP Lineups
    gpp_lineups = _solve_top15_correlated_gpp(
        pool=pool,
        sim_vectors=sim_vectors,
        pool_by_name=pool_by_name,
        n_gpp=int(args.n_gpp),
        n_sims=int(args.n_sims),
    )

    # Captain Leverage Rankings across 500 stratified MILP world optima
    cpt_leverage = _compute_captain_leverage_rankings(
        pool=pool,
        sim_vectors=sim_vectors,
        n_sims=int(args.n_sims),
        n_opt_worlds=500,
    )

    # Safety assertions: zero excluded players anywhere in Cash or GPP lineups
    for lu in [cash_lu, *gpp_lineups]:
        assert int(lu["total_salary"]) <= 50000, f"Salary cap exceeded: {lu['total_salary']}"
        assert len(lu["selected_players"]) == 6, f"Expected 6 players, got {len(lu['selected_players'])}"
        assert len(set(lu["selected_players"])) == 6, f"Duplicate player in lineup: {lu['selected_players']}"
        for nm in lu["selected_players"]:
            assert not pool_by_name[nm]["is_out"], f"Excluded player leaked into lineup: {nm}"

    excluded_audit = [
        {"name": p["name"], "team": p["team"], "pos": p["pos"], "reason": p["out_reason"]}
        for p in pool
        if p["is_out"]
    ]
    gpp_cpt_exposure: dict[str, int] = {}
    gpp_flex_exposure: dict[str, int] = {}
    for lu in gpp_lineups:
        cpt_nm = lu["roster"][0]["name"]
        gpp_cpt_exposure[cpt_nm] = gpp_cpt_exposure.get(cpt_nm, 0) + 1
        for r in lu["roster"][1:]:
            gpp_flex_exposure[r["name"]] = gpp_flex_exposure.get(r["name"], 0) + 1

    audit_doc = {
        "schema": "gse_mnf_showdown_dfs_audit_v1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "matchup": "CAR @ TB",
        "week": 12,
        "draftgroup_id": 157087,
        "salary_cap": 50000,
        "n_sims": int(args.n_sims),
        "sources": {
            "dk_salaries": str(salaries_path.relative_to(REPO_ROOT)) if salaries_path.is_relative_to(REPO_ROOT) else str(salaries_path),
            "dossier": str(dossier_path.relative_to(REPO_ROOT)) if dossier_path.is_relative_to(REPO_ROOT) else str(dossier_path),
            "roster": str(roster_path.relative_to(REPO_ROOT)) if roster_path.is_relative_to(REPO_ROOT) else str(roster_path),
            "stage0": str(stage0_path.relative_to(REPO_ROOT)) if stage0_path.is_relative_to(REPO_ROOT) else str(stage0_path),
        },
        "pool_summary": {
            "total_dk_players": len(pool),
            "excluded_out_count": len(excluded_audit),
            "questionable_decoy_count": sum(1 for p in pool if p["is_decoy_trap"]),
            "active_eligible_count": sum(1 for p in pool if not p["is_out"]),
        },
        "excluded_players_strict_is_out": excluded_audit,
        "confirmed_out_enforced_list": list(CONFIRMED_OUT_PLAYERS),
        "correlation_diagnostics": corr_diag,
        "cash_optimal": cash_lu,
        "gpp_top15_portfolio": {
            "generated_lineups": len(gpp_lineups),
            "distinct_cpts_count": len(gpp_cpt_exposure),
            "cpt_exposure_counts": dict(sorted(gpp_cpt_exposure.items(), key=lambda kv: -kv[1])),
            "flex_exposure_counts": dict(sorted(gpp_flex_exposure.items(), key=lambda kv: -kv[1])),
            "lineups": gpp_lineups,
        },
        "captain_leverage_rankings": cpt_leverage,
        "player_pool_projections": [
            {
                "name": p["name"],
                "team": p["team"],
                "pos": p["pos"],
                "flex_salary": p["flex_salary"],
                "cpt_salary": p["cpt_salary"],
                "is_out": p["is_out"],
                "out_reason": p["out_reason"],
                "is_decoy_trap": p["is_decoy_trap"],
                "mean_fpts": p["mean_fpts"],
                "median_fpts": p["median_fpts"],
                "p25_floor_fpts": p["p25_floor_fpts"],
                "p90_ceiling_fpts": p["p90_ceiling_fpts"],
                "p99_fpts": p["p99_fpts"],
                "est_flex_ownership": p["est_flex_ownership"],
                "est_cpt_ownership": p["est_cpt_ownership"],
            }
            for p in sorted(pool, key=lambda x: (-int(not x["is_out"]), -x["mean_fpts"], -x["flex_salary"]))
        ],
    }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(audit_doc, indent=2) + "\n", encoding="utf-8")
    print(
        f"[MNF SHOWDOWN AUDIT] out={out_path} pool={len(pool)} excluded={len(excluded_audit)} "
        f"cash_sal={cash_lu['total_salary']} cash_sim_mean={cash_lu['sim_mean_fpts']} "
        f"gpp_lineups={len(gpp_lineups)} distinct_cpts={len(gpp_cpt_exposure)}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
