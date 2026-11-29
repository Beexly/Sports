"""Amendment Item V: Survival Scoring (ISLR Ch. 11.7.1, 11.8.3; CASI Ch. 9.2, 9.4 Note 9).

Extends V2 Item E / Wave 3 Kaplan-Meier injury-return hazards with:
1. Harrell's C-index computed strictly over comparable pairs (earlier observed time uncensored)
   evaluated out-of-sample (2024-2025 train -> 2026 OOS test) AND full-sample.
2. ISLR Ch. 11.8.3 Call-Center censored churn/return-to-play discrete hazard template on
   injuries_2024..2026.csv with position-group hazard ratios.
3. CASI Ch. 9.2 spline logit hazard ratio curve (weekly knots [2, 4]) across DNP vs Limited/Full
   practice arms plus Efron (1977) partial-likelihood risk-set factorization audit on
   pbp_2026_slim_clean_checkout.csv.gz (week_bin, play_type, xpass_bin) and historical normalized
   PBP (down, yd_bin).
"""
from __future__ import annotations

import json
import math
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from intelligence.ops.wave3_4_bandit_cqrs_health import (
    DEFAULT_INJURIES_FILES,
    fit_injury_return_hazards,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PBP_2026_PATH = REPO_ROOT / "data" / "nflverse" / "pbp_2026_slim_clean_checkout.csv.gz"
DEFAULT_PBP_HIST_PATH = REPO_ROOT / "intelligence" / "data" / "warehouse" / "normalized" / "ds_nflverse_play_by_play_historical.parquet"
DEFAULT_OUT_PATH = REPO_ROOT / "data" / "calibration" / "amendment_v_survival_2026_11_29.json"

INJURY_BUCKETS = {
    "Hamstring": ["hamstring"],
    "Ankle": ["ankle"],
    "Knee": ["knee", "acl", "mcl"],
    "Concussion": ["concussion"],
    "Shoulder": ["shoulder"],
}

POS_GROUPS = {
    "SKILL": {"WR", "TE", "RB", "FB", "QB"},
    "TRENCH": {"T", "G", "C", "OT", "OG", "OL", "DE", "DT", "NT", "DL", "EDGE"},
    "BACK7": {"LB", "ILB", "OLB", "MLB", "CB", "S", "FS", "SS", "DB"},
}


def _pos_group(pos: Any) -> str:
    s = str(pos or "").strip().upper()
    for grp, members in POS_GROUPS.items():
        if s in members:
            return grp
    return "OTHER"


def extract_injury_spells(injury_paths: list[Path] | None = None) -> list[dict[str, Any]]:
    """Extract per-spell right-censored injury-return records without lookahead leakage."""
    paths = injury_paths or DEFAULT_INJURIES_FILES
    frames = [pd.read_csv(p, low_memory=False) for p in paths if p.is_file()]
    if not frames:
        return []
    full_df = pd.concat(frames, ignore_index=True)
    full_df["season"] = full_df["season"].astype(int)
    full_df["week"] = full_df["week"].astype(int)
    full_df["team"] = full_df["team"].astype(str)

    team_weeks = {k: sorted(v.unique().tolist()) for k, v in full_df.groupby(["season", "team"])["week"]}
    team_wk_idx = {k: {w: i for i, w in enumerate(wks)} for k, wks in team_weeks.items()}
    team_max_wk = {k: wks[-1] for k, wks in team_weeks.items()}

    df = full_df[full_df["gsis_id"].notna() & full_df["report_primary_injury"].notna()].copy()
    df["missed_proxy"] = df["report_status"].isin(["Out", "Doubtful"]).astype(int)
    df = df.sort_values(["season", "gsis_id", "week"]).reset_index(drop=True)

    missed_df = df[df["missed_proxy"] == 1].copy()
    records: list[dict[str, Any]] = []
    for (season_val, gsis_id), grp in missed_df.groupby(["season", "gsis_id"], sort=False):
        s_int = int(season_val)
        rows = list(
            zip(
                grp["week"].values,
                grp["team"].values,
                grp["position"].fillna("").values,
                grp["practice_status"].fillna("").values,
                [str(x).lower() for x in grp["report_primary_injury"].values],
            )
        )
        for cat, kws in INJURY_BUCKETS.items():
            matched = [(int(w), str(tm), str(pos), str(prac)) for w, tm, pos, prac, inj in rows if any(k in inj for k in kws)]
            if not matched:
                continue
            dedup: list[tuple[int, str, str, str]] = []
            for item in matched:
                if not dedup or dedup[-1][0] != item[0]:
                    dedup.append(item)
            spell_start_idx = 0
            for idx in range(1, len(dedup)):
                w_a, _tm_a, _, _ = dedup[idx - 1]
                w_b, tm_b, _, _ = dedup[idx]
                wks_idx = team_wk_idx.get((s_int, tm_b), {})
                ia = wks_idx.get(w_a)
                ib = wks_idx.get(w_b)
                is_consec = (w_b <= w_a + 1) or (ia is not None and ib is not None and ib == ia + 1)
                if not is_consec:
                    seg = dedup[spell_start_idx:idx]
                    dnp_share = sum(1 for _, _, _, pr in seg if "Did Not" in pr) / max(1, len(seg))
                    records.append(
                        {
                            "season": s_int,
                            "gsis_id": str(gsis_id),
                            "category": cat,
                            "pos_group": _pos_group(seg[0][2]),
                            "start_week": seg[0][0],
                            "duration_weeks": len(seg),
                            "event_returned": 1,
                            "initial_dnp": 1 if "Did Not" in seg[0][3] else 0,
                            "dnp_share": float(dnp_share),
                        }
                    )
                    spell_start_idx = idx
            seg = dedup[spell_start_idx:]
            last_w, last_tm, pos0, _ = seg[-1]
            tm_end = int(team_max_wk.get((s_int, last_tm), 18))
            returned = 1 if last_w < tm_end else 0
            dnp_share = sum(1 for _, _, _, pr in seg if "Did Not" in pr) / max(1, len(seg))
            records.append(
                {
                    "season": s_int,
                    "gsis_id": str(gsis_id),
                    "category": cat,
                    "pos_group": _pos_group(pos0),
                    "start_week": seg[0][0],
                    "duration_weeks": len(seg),
                    "event_returned": returned,
                    "initial_dnp": 1 if "Did Not" in seg[0][3] else 0,
                    "dnp_share": float(dnp_share),
                }
            )
    return records


def harrell_c_index_comparable_pairs(
    times: np.ndarray,
    events: np.ndarray,
    risk_scores: np.ndarray,
) -> dict[str, Any]:
    """Compute Harrell's C-index strictly over comparable pairs (ISLR Ch. 11.7.1).

    Higher ``risk_score`` predicts HIGHER hazard of return (shorter duration ``T``).
    A pair (i, j) is comparable iff the shorter observed duration min(T_i, T_j) is uncensored
    (or if T_i == T_j and exactly one had an event; double-uncensored exact ties are skipped
    to match standard Harrell concordance conventions cleanly).
    """
    t = np.asarray(times, dtype=np.float64)
    e = np.asarray(events, dtype=int)
    r = np.asarray(risk_scores, dtype=np.float64)
    n = len(t)
    concordant = 0.0
    comparable = 0
    excluded_censored = 0
    tied_score_pairs = 0

    for i in range(n):
        ti, ei, ri = t[i], e[i], r[i]
        # Vectorized j > i scan for fast exact execution
        if i + 1 >= n:
            continue
        tj = t[i + 1 :]
        ej = e[i + 1 :]
        rj = r[i + 1 :]

        case_i_earlier = (ti < tj) & (ei == 1)
        case_j_earlier = (tj < ti) & (ej == 1)
        case_tie_one = (ti == tj) & (ei != ej)

        comp_mask = case_i_earlier | case_j_earlier | case_tie_one
        n_comp = int(np.sum(comp_mask))
        n_tot = len(tj)
        comparable += n_comp
        excluded_censored += n_tot - n_comp

        if n_comp == 0:
            continue

        # i returned earlier => higher hazard r_i > r_j
        if np.any(case_i_earlier):
            rd = ri - rj[case_i_earlier]
            concordant += float(np.sum(rd > 1e-12)) + 0.5 * float(np.sum(np.abs(rd) <= 1e-12))
            tied_score_pairs += int(np.sum(np.abs(rd) <= 1e-12))

        if np.any(case_j_earlier):
            rd = rj[case_j_earlier] - ri
            concordant += float(np.sum(rd > 1e-12)) + 0.5 * float(np.sum(np.abs(rd) <= 1e-12))
            tied_score_pairs += int(np.sum(np.abs(rd) <= 1e-12))

        if np.any(case_tie_one):
            e_diff_i = ei > ej[case_tie_one]
            rd_vec = np.where(e_diff_i, ri - rj[case_tie_one], rj[case_tie_one] - ri)
            concordant += float(np.sum(rd_vec > 1e-12)) + 0.5 * float(np.sum(np.abs(rd_vec) <= 1e-12))
            tied_score_pairs += int(np.sum(np.abs(rd_vec) <= 1e-12))

    c_idx = (concordant / comparable) if comparable > 0 else None
    return {
        "c_index": round(float(c_idx), 6) if c_idx is not None else None,
        "comparable_pairs": comparable,
        "excluded_non_comparable_pairs": excluded_censored,
        "concordant_pairs_weighted": round(float(concordant), 2),
        "tied_score_pairs": tied_score_pairs,
    }


def _fit_discrete_spline_logit_hazard(records: list[dict[str, Any]], max_t: int = 6) -> dict[str, Any]:
    """Fit ISLR 11.8.3 / CASI Ch. 9.2 spline logit discrete-time return hazard on person-week panel."""
    # Expand spells to person-week hazard observations (no lookahead: uses week t and spell-start features)
    rows: list[tuple[int, float, int, int, int, int]] = []  # t, logit_feats -> label y
    X_list: list[list[float]] = []
    y_list: list[int] = []
    arm_list: list[int] = []
    t_list: list[int] = []

    cats = sorted(INJURY_BUCKETS.keys())
    pos_list = ["SKILL", "TRENCH", "BACK7", "OTHER"]
    for rec in records:
        d = min(max_t, int(rec["duration_weeks"]))
        ev = int(rec["event_returned"])
        arm_non_dnp = 1 - int(rec["initial_dnp"])  # Arm A: Limited/Full initial practice vs Arm B: initial DNP
        cat_oh = [1.0 if rec["category"] == c else 0.0 for c in cats[:-1]]
        pos_oh = [1.0 if rec["pos_group"] == p else 0.0 for p in pos_list[:-1]]
        for t in range(1, d + 1):
            y_t = 1 if (t == d and ev == 1) else 0
            # CASI Ch. 9.2 linear-spline basis with knots near where data thins (t=2, t=4)
            s_lin = float(t)
            s_k2 = float(max(0, t - 2))
            s_k4 = float(max(0, t - 4))
            X_list.append([1.0, s_lin, s_k2, s_k4, float(arm_non_dnp)] + cat_oh + pos_oh)
            y_list.append(y_t)
            arm_list.append(arm_non_dnp)
            t_list.append(t)

    X = np.asarray(X_list, dtype=np.float64)
    y = np.asarray(y_list, dtype=np.float64)
    beta = np.zeros(X.shape[1], dtype=np.float64)
    ridge = 1e-2 * np.eye(X.shape[1])
    ridge[0, 0] = 0.0
    for _ in range(25):
        z = np.clip(X @ beta, -12.0, 12.0)
        p = 1.0 / (1.0 + np.exp(-z))
        w = np.maximum(1e-6, p * (1.0 - p))
        grad = X.T @ (p - y) + ridge @ beta
        hess = (X.T * w) @ X + ridge
        step = np.linalg.solve(hess, grad)
        beta -= step
        if float(np.max(np.abs(step))) < 1e-7:
            break

    # Predicted spline logit hazard ratio over weeks 1..max_t (Arm A vs Arm B at baseline category)
    curve: list[dict[str, Any]] = []
    zeros_tail = [0.0] * (len(cats) - 1 + len(pos_list) - 1)
    for t in range(1, max_t + 1):
        base = [1.0, float(t), float(max(0, t - 2)), float(max(0, t - 4))]
        z_b = float(np.asarray(base + [0.0] + zeros_tail) @ beta)
        z_a = float(np.asarray(base + [1.0] + zeros_tail) @ beta)
        h_b = 1.0 / (1.0 + math.exp(-z_b))
        h_a = 1.0 / (1.0 + math.exp(-z_a))
        curve.append(
            {
                "week_t": t,
                "arm_dnp_hazard": round(h_b, 6),
                "arm_limited_or_full_hazard": round(h_a, 6),
                "hazard_ratio_arm_a_vs_b": round(h_a / max(1e-6, h_b), 4),
            }
        )

    # Risk score per spell for Harrell C-index = linear predictor X_spell @ beta (higher => higher return hazard => shorter return time)
    spell_scores: list[float] = []
    for rec in records:
        arm_non_dnp = 1 - int(rec["initial_dnp"])
        cat_oh = [1.0 if rec["category"] == c else 0.0 for c in cats[:-1]]
        pos_oh = [1.0 if rec["pos_group"] == p else 0.0 for p in pos_list[:-1]]
        # Evaluate time-invariant baseline log-hazard component at t=1 (strictly no lookahead into spell duration)
        vec = np.asarray([1.0, 1.0, 0.0, 0.0, float(arm_non_dnp)] + cat_oh + pos_oh, dtype=np.float64)
        spell_scores.append(float(vec @ beta))

    return {
        "beta": [round(float(v), 6) for v in beta],
        "spline_knots_weeks": [2, 4],
        "curve_by_week": curve,
        "spell_scores": spell_scores,
        "n_person_weeks": int(len(y)),
    }


def _pbp_partial_likelihood_risk_set_audit(pbp_path: Path, hist_path: Path | None = None) -> dict[str, Any]:
    """CASI Ch. 9.4 Note 9 / Efron (1977) risk-set partial-likelihood audit on PBP TD/score hazard.

    2026 slim PBP (`pbp_2026_slim_clean_checkout.csv.gz`) conditions risk sets on
    (`week_bin`, `play_type`, `xpass_bin`); historical normalized PBP conditions on
    (`down`, `yd_bin`) — strictly the risk-set columns present in each file.
    """
    df = pd.read_csv(
        pbp_path,
        usecols=["game_id", "play_type", "pass_touchdown", "rush_touchdown", "xpass", "epa"],
        low_memory=False,
    )
    scrim = df[df["play_type"].isin(["pass", "run"])].dropna(subset=["xpass"]).copy()
    scrim["week_bin"] = scrim["game_id"].astype(str).str.split("_").str[1].astype(int)
    scrim["xpass_bin"] = pd.cut(scrim["xpass"], bins=[-0.1, 0.35, 0.65, 1.1], labels=["run_heavy", "balanced", "pass_heavy"]).astype(str)
    scrim["play_type"] = scrim["play_type"].astype(str)
    scrim["event_td"] = ((scrim["pass_touchdown"].fillna(0) == 1) | (scrim["rush_touchdown"].fillna(0) == 1)).astype(int)

    # Risk sets conditioned strictly on (week_bin, play_type, xpass_bin)
    grp = scrim.groupby(["week_bin", "play_type", "xpass_bin"], observed=False).agg(
        at_risk=("event_td", "count"),
        td_events=("event_td", "sum"),
    ).reset_index()
    nonempty = grp[grp["td_events"] > 0].copy()
    ties_mult = float(nonempty["td_events"].mean()) if len(nonempty) else 0.0
    pass_td_rate = float(scrim[scrim["play_type"] == "pass"]["event_td"].mean())
    run_td_rate = float(scrim[scrim["play_type"] == "run"]["event_td"].mean())

    hist_strata = 0
    hist_plays = 0
    hfile = hist_path or DEFAULT_PBP_HIST_PATH
    if hfile.is_file():
        hdf = pd.read_parquet(hfile, columns=["down", "ydstogo", "epa"]).dropna(subset=["down", "ydstogo", "epa"])
        hdf["down"] = hdf["down"].astype(int)
        hdf["yd_bin"] = pd.cut(hdf["ydstogo"], bins=[0, 3, 7, 100], labels=["short_1_3", "med_4_7", "long_8p"]).astype(str)
        # Historical normalized PBP table stores capped EPA quantiles in [-0.96, 0.96]; use 75th-pct explosive threshold (>= 0.48)
        hdf["explosive_score_proxy"] = (hdf["epa"] >= 0.48).astype(int)
        hgrp = hdf.groupby(["down", "yd_bin"], observed=False)["explosive_score_proxy"].sum()
        hist_strata = int((hgrp > 0).sum())
        hist_plays = int(len(hdf))

    return {
        "citation": "Efron (1977) via CASI Ch. 9.4 Note 9 partial-likelihood risk-set factorization",
        "risk_set_strata_keys_2026": ["week_bin", "play_type", "xpass_bin"],
        "risk_set_strata_keys_historical": ["down", "yd_bin"],
        "scrimmage_plays_audited_2026": int(len(scrim)),
        "historical_pbp_plays_audited": hist_plays,
        "risk_sets_with_td_events_2026": int(len(nonempty)),
        "historical_risk_sets_with_events": hist_strata,
        "mean_tied_events_per_stratum": round(ties_mult, 2),
        "pass_vs_run_td_hazard_ratio": round(pass_td_rate / max(1e-6, run_td_rate), 4),
        "baseline_timing_factor_discarded": True,
    }


def run_amendment_v_survival_scoring(
    injury_paths: list[Path] | None = None,
    pbp_path: Path | None = None,
    out_path: Path | None = None,
    write_artifact: bool = True,
) -> dict[str, Any]:
    """Build and audit Item V survival scoring across injury-return churn and PBP risk sets."""
    km_base = fit_injury_return_hazards(injury_paths)
    spells = extract_injury_spells(injury_paths)
    train_spells = [s for s in spells if s["season"] <= 2025]
    test_spells = [s for s in spells if s["season"] >= 2026]

    fit_train = _fit_discrete_spline_logit_hazard(train_spells)
    # Score 2026 test spells using strictly parameters fitted on <=2025
    cats = sorted(INJURY_BUCKETS.keys())
    pos_list = ["SKILL", "TRENCH", "BACK7", "OTHER"]
    beta_tr = np.asarray(fit_train["beta"], dtype=np.float64)
    test_scores = []
    for rec in test_spells:
        arm_non_dnp = 1 - int(rec["initial_dnp"])
        cat_oh = [1.0 if rec["category"] == c else 0.0 for c in cats[:-1]]
        pos_oh = [1.0 if rec["pos_group"] == p else 0.0 for p in pos_list[:-1]]
        vec = np.asarray([1.0, 1.0, 0.0, 0.0, float(arm_non_dnp)] + cat_oh + pos_oh, dtype=np.float64)
        test_scores.append(float(vec @ beta_tr))

    full_fit = _fit_discrete_spline_logit_hazard(spells)

    c_test = harrell_c_index_comparable_pairs(
        np.asarray([s["duration_weeks"] for s in test_spells]),
        np.asarray([s["event_returned"] for s in test_spells]),
        np.asarray(test_scores),
    )
    c_full = harrell_c_index_comparable_pairs(
        np.asarray([s["duration_weeks"] for s in spells]),
        np.asarray([s["event_returned"] for s in spells]),
        np.asarray(full_fit["spell_scores"]),
    )

    pos_churn_summary: dict[str, Any] = {}
    for pgrp in sorted({s["pos_group"] for s in spells}):
        sub = [s for s in spells if s["pos_group"] == pgrp]
        pos_churn_summary[pgrp] = {
            "n_spells": len(sub),
            "uncensored_returns": sum(s["event_returned"] for s in sub),
            "mean_observed_weeks": round(float(np.mean([s["duration_weeks"] for s in sub])), 3),
        }

    pbp_file = pbp_path or DEFAULT_PBP_2026_PATH
    pbp_audit = _pbp_partial_likelihood_risk_set_audit(pbp_file) if pbp_file.is_file() else {"status": "NO_PBP_FILE"}

    curve = full_fit["curve_by_week"]
    peak_row = max(curve, key=lambda r: r["arm_dnp_hazard"]) if curve else {}

    payload = {
        "schema": "amendment_v_survival_scoring_v1",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "refit_cadence": "weekly_tuesday_post_injuries_csv_sync",
        "c_index_comparable_pairs": {
            "oos_2026": c_test,
            "full_2024_2026": c_full,
            "comparable_pairs_only_enforced": True,
            "citation": "ISLR Ch. 11.7.1 Survival AUC / Harrell C-index",
        },
        "call_center_churn_template_rtp": {
            "template_citation": "ISLR Ch. 11.8.3 Call Center censored churn template (time-to-return weeks)",
            "n_train_spells_2024_2025": len(train_spells),
            "n_oos_spells_2026": len(test_spells),
            "position_group_summary": pos_churn_summary,
            "base_km_categories": list((km_base.get("categories") or {}).keys()),
        },
        "hazard_ratio_curve_ref": {
            "citation": "CASI Ch. 9.2 spline logit discrete hazard (knots weeks 2, 4)",
            "spline_knots_weeks": full_fit["spline_knots_weeks"],
            "n_person_weeks": full_fit["n_person_weeks"],
            "peak_dnp_hazard_week": peak_row.get("week_t"),
            "curve_by_week": curve,
        },
        "pbp_partial_likelihood_risk_set_audit": pbp_audit,
    }
    if write_artifact:
        target = out_path or DEFAULT_OUT_PATH
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload


if __name__ == "__main__":
    res = run_amendment_v_survival_scoring(write_artifact=True)
    print(json.dumps({"c_index_oos_2026": res["c_index_comparable_pairs"]["oos_2026"]["c_index"], "n_2026": res["call_center_churn_template_rtp"]["n_oos_spells_2026"]}, indent=2))
