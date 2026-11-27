"""
AST Equation Deduplicator & Multi-Season (2023-2026) Walk-Forward Orthogonal Ablation.

Exposes and fixes the "Factor Zoo" inflation in GSE's equation registries:
1. Auditing exact unique mathematical AST shapes after stripping /* LaTeX */ comments and
   normalizing numeric constants (`21,419` JSONL rows -> `271` unique AST shapes;
   `12,304` catalog rows -> `180` unique AST shapes copied ~80x each).
2. Evaluating representative distinct mechanisms strictly out-of-sample (train <= s-1,
   eval on settled 2023-2026 regular-season NFL games vs real closing spreads) under the
   Harvey-Liu-Zhu (2016) multiple-testing hurdle (`hlz_t_stat >= 3.0`), Brier-delta gate
   (`oos_brier_delta < -0.0005`), sample gate (`oos_n >= 200`), and orthogonalization
   ceiling (`max_corr_with_promoted < 0.70`).
3. Quarantine (`effective_weight = 0.0`) for every unverified or redundant shape so live
   storefront prediction never suffers collinear variance blowup.
"""
from __future__ import annotations

import argparse
import collections
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import re
import sys
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from intelligence.audit.multi_season_walkforward_harness import norm_team  # noqa: E402
from intelligence.models.ocr_extracted_physics_and_trench_equations import (  # noqa: E402
    aerodynamic_drag_and_weather_suppression,
    short_week_prony_fatigue_decay,
)

DEFAULT_ABLATION_OUT_PATH = (
    REPO_ROOT / "data" / "calibration" / "orthogonal_271_equation_oos_ablation_2026.json"
)
_COMMENT_RE = re.compile(r"/\*.*?\*/", flags=re.S)
_NUM_RE = re.compile(r"\d+\.\d+|\d+")
_ABLATION_CACHE: Dict[str, Tuple[int, int, Dict[str, Any]]] = {}


def _normalize_ast_shape(expr: str) -> str:
    no_comment = _COMMENT_RE.sub("", str(expr or "")).strip()
    return _NUM_RE.sub("N", no_comment)


def audit_equation_registry_deduplication(repo_root: Path = REPO_ROOT) -> Dict[str, Any]:
    """Audit raw counts vs true unique AST mathematical shapes across GSE equation stores."""
    reg_p = repo_root / "data" / "equations" / "equation_execution_registry.jsonl"
    cat_p = repo_root / "data" / "equations" / "equation_executable_catalog_12304.json"
    mat_p = repo_root / "data" / "engine" / "thousand_equation_matrix_2026.json"

    reg_total = 0
    reg_code_strings: set[str] = set()
    reg_shapes: collections.Counter[str] = collections.Counter()
    reg_sub_threshold = 0
    if reg_p.is_file():
        with reg_p.open("r", encoding="utf-8") as fh:
            for ln in fh:
                s = ln.strip()
                if not s:
                    continue
                obj = json.loads(s)
                reg_total += 1
                raw_spec = str(obj.get("formula_spec") or "")
                code_only = _COMMENT_RE.sub("", raw_spec).strip()
                if code_only:
                    reg_code_strings.add(code_only)
                    reg_shapes[_normalize_ast_shape(raw_spec)] += 1
                n_s = float(obj.get("sample_size_n") or 0.0)
                min_s = float(obj.get("min_sample_size") or 0.0)
                if n_s < min_s:
                    reg_sub_threshold += 1

    cat_total = 0
    cat_shapes: collections.Counter[str] = collections.Counter()
    if cat_p.is_file():
        cat_doc = json.loads(cat_p.read_text(encoding="utf-8"))
        items = cat_doc if isinstance(cat_doc, list) else cat_doc.get("equations", cat_doc.get("items", []))
        cat_total = len(items)
        for item in items:
            if isinstance(item, dict):
                expr = str(item.get("formula_expression") or item.get("formula_spec") or "")
                if expr.strip():
                    cat_shapes[_normalize_ast_shape(expr)] += 1

    mat_total = 0
    mat_unique_latex = 0
    mat_unique_deltas = 0
    mat_load_bearing = 0
    mat_vstatus: Dict[str, int] = {}
    if mat_p.is_file():
        mat_doc = json.loads(mat_p.read_text(encoding="utf-8"))
        eqs = mat_doc if isinstance(mat_doc, list) else mat_doc.get("equations", [])
        mat_total = len(eqs)
        mat_unique_latex = len({str(e.get("equationLatex") or "").strip() for e in eqs if isinstance(e, dict) and e.get("equationLatex")})
        mat_unique_deltas = len({round(float(e.get("rawLogOddsDelta") or 0.0), 6) for e in eqs if isinstance(e, dict)})
        mat_load_bearing = sum(1 for e in eqs if isinstance(e, dict) and e.get("load_bearing") is True)
        vs_c = collections.Counter(str(e.get("verificationStatus") or "MISSING") for e in eqs if isinstance(e, dict))
        mat_vstatus = dict(sorted(vs_c.items()))

    unique_reg_shapes = len(reg_shapes)
    unique_cat_shapes = len(cat_shapes)
    return {
        "schema": "gse.equation_ast_dedup_audit.v1",
        "registry_jsonl_rows": reg_total,
        "registry_unique_code_strings": len(reg_code_strings),
        "registry_unique_ast_shapes": unique_reg_shapes,
        "registry_sub_threshold_zeroed": reg_sub_threshold,
        "registry_inflation_factor": round(reg_total / max(1, unique_reg_shapes), 2),
        "registry_top_repeated_shapes": [
            {"shape": sh[:120], "count": int(cnt)} for sh, cnt in reg_shapes.most_common(5)
        ],
        "catalog_12304_rows": cat_total,
        "catalog_12304_unique_ast_shapes": unique_cat_shapes,
        "catalog_12304_inflation_factor": round(cat_total / max(1, unique_cat_shapes), 2),
        "matrix_10414_rows": mat_total,
        "matrix_10414_unique_latex": mat_unique_latex,
        "matrix_10414_unique_raw_log_odds_deltas": mat_unique_deltas,
        "matrix_10414_load_bearing_rows": mat_load_bearing,
        "matrix_10414_verification_status": mat_vstatus,
    }


def _build_causal_game_feature_table(repo_root: Path = REPO_ROOT) -> pd.DataFrame:
    """Build strictly leak-free 2018-2026 NFL regular-season game table with closing lines."""
    sched_p = repo_root / "data" / "nflverse" / "schedules_2026.csv"
    df = pd.read_csv(sched_p, low_memory=False)
    df = df[df["game_type"].astype(str).str.upper() == "REG"].copy()
    df["season"] = pd.to_numeric(df["season"], errors="coerce")
    df["week"] = pd.to_numeric(df["week"], errors="coerce")
    df = df[
        (df["season"] >= 2018)
        & df["home_score"].notna()
        & df["away_score"].notna()
        & df["spread_line"].notna()
        & df["total_line"].notna()
    ].copy()
    df["season"] = df["season"].astype(int)
    df["week"] = df["week"].astype(int)
    df = df.sort_values(["season", "week", "gameday", "game_id"], kind="mergesort").reset_index(drop=True)

    team_cur_season: Dict[str, int] = {}
    team_cur_stats: Dict[str, Dict[str, List[float]]] = {}
    team_prev_priors: Dict[str, Dict[str, float]] = {}

    def _reset_if_new_season(tm: str, season: int) -> None:
        if team_cur_season.get(tm) != season:
            prev_st = team_cur_stats.get(tm)
            if prev_st and prev_st["net"]:
                team_prev_priors[tm] = {
                    "net": float(np.mean(prev_st["net"])),
                    "pf": float(np.mean(prev_st["pf"])),
                    "pa": float(np.mean(prev_st["pa"])),
                    "ats": float(np.mean(prev_st["ats"])) if prev_st["ats"] else 0.5,
                }
            team_cur_season[tm] = season
            team_cur_stats[tm] = {"net": [], "pf": [], "pa": [], "ats": []}

    def _shrunk(tm: str) -> Dict[str, float]:
        cur = team_cur_stats.get(tm) or {"net": [], "pf": [], "pa": [], "ats": []}
        prv = team_prev_priors.get(tm) or {"net": 0.0, "pf": 22.0, "pa": 22.0, "ats": 0.5}
        n_g = len(cur["net"])
        k_prior = 5.0
        net = (sum(cur["net"]) + k_prior * 0.45 * prv["net"]) / (n_g + k_prior)
        pf = (sum(cur["pf"]) + k_prior * (0.5 * prv["pf"] + 0.5 * 22.0)) / (n_g + k_prior)
        pa = (sum(cur["pa"]) + k_prior * (0.5 * prv["pa"] + 0.5 * 22.0)) / (n_g + k_prior)
        n_ats = len(cur["ats"])
        ats = (sum(cur["ats"]) + 6.0 * 0.50) / (n_ats + 6.0)
        return {"net": net, "pf": pf, "pa": pa, "ats": ats}

    rows_out: List[Dict[str, Any]] = []
    for r in df.itertuples(index=False):
        ht = norm_team(str(r.home_team))
        at = norm_team(str(r.away_team))
        season = int(r.season)
        week = int(r.week)
        _reset_if_new_season(ht, season)
        _reset_if_new_season(at, season)

        hs = _shrunk(ht)
        as_ = _shrunk(at)

        hs_pts = float(r.home_score)
        as_pts = float(r.away_score)
        margin = hs_pts - as_pts
        spread = float(r.spread_line)  # positive => home team favored by `spread` pts
        total_line = float(r.total_line)
        roof = str(getattr(r, "roof", "outdoors") or "outdoors").strip().lower()
        is_dome = 1.0 if roof in ("dome", "closed") else 0.0
        temp_f = float(r.temp) if pd.notna(getattr(r, "temp", np.nan)) else (70.0 if is_dome else 55.0)
        wind_mph = float(r.wind) if pd.notna(getattr(r, "wind", np.nan)) else (0.0 if is_dome else 6.0)
        away_rest = float(r.away_rest) if pd.notna(getattr(r, "away_rest", np.nan)) else 7.0
        home_rest = float(r.home_rest) if pd.notna(getattr(r, "home_rest", np.nan)) else 7.0
        div_game = float(r.div_game) if pd.notna(getattr(r, "div_game", np.nan)) else 0.0

        wx = aerodynamic_drag_and_weather_suppression(temp_f=temp_f, wind_mph=wind_mph, roof=roof)
        prony = short_week_prony_fatigue_decay(home_rest, away_rest, bool(div_game))

        lagged_pt_diff_net = hs["net"] - as_["net"]
        market_vs_lagged_pt_residual = (spread / 14.0) - (lagged_pt_diff_net / 20.0)
        lagged_pf_diff = (hs["pf"] - as_["pf"]) / 10.0
        lagged_pa_diff = (as_["pa"] - hs["pa"]) / 10.0
        lagged_ats_momentum = hs["ats"] - as_["ats"]
        rest_diff = max(-7.0, min(7.0, home_rest - away_rest)) / 7.0
        key_num_prox = 1.0 if min(abs(abs(spread) - 3.0), abs(abs(spread) - 7.0)) <= 0.5 else 0.0
        div_home_dog = 1.0 if (div_game >= 1.0 and spread < 0.0) else 0.0
        home_dog_flag = 1.0 if spread < 0.0 else 0.0
        spread_mag = abs(spread) / 14.0
        total_norm = (total_line - 44.5) / 10.0
        weather_supp = float(wx["passing_suppression_index"])
        prony_edge = float(prony["rest_fatigue_edge"])
        total_weather_int = total_norm * weather_supp
        spread_net_int = (spread / 14.0) * (lagged_pt_diff_net / 20.0)

        is_push = abs(margin - spread) < 1e-6
        y_home_cover = None if is_push else (1 if margin > spread else 0)

        rows_out.append({
            "season": season,
            "week": week,
            "is_push": is_push,
            "y_home_cover": y_home_cover,
            "market_vs_lagged_pt_residual": market_vs_lagged_pt_residual,
            "lagged_pt_diff_net": lagged_pt_diff_net / 14.0,
            "lagged_pf_diff": lagged_pf_diff,
            "lagged_pa_diff": lagged_pa_diff,
            "lagged_ats_momentum": lagged_ats_momentum,
            "weather_suppression": weather_supp,
            "prony_rest_fatigue": prony_edge,
            "rest_diff": rest_diff,
            "div_home_dog": div_home_dog,
            "home_dog_flag": home_dog_flag,
            "is_dome": is_dome,
            "key_num_3_or_7_prox": key_num_prox,
            "spread_magnitude": spread_mag,
            "total_line_norm": total_norm,
            "total_weather_interaction": total_weather_int,
            "spread_net_interaction": spread_net_int,
        })

        # Update lagged stats AFTER recording pre-game features (zero leakage)
        team_cur_stats[ht]["net"].append(margin)
        team_cur_stats[ht]["pf"].append(hs_pts)
        team_cur_stats[ht]["pa"].append(as_pts)
        team_cur_stats[at]["net"].append(-margin)
        team_cur_stats[at]["pf"].append(as_pts)
        team_cur_stats[at]["pa"].append(hs_pts)
        if not is_push:
            h_cov = 1.0 if margin > spread else 0.0
            team_cur_stats[ht]["ats"].append(h_cov)
            team_cur_stats[at]["ats"].append(1.0 - h_cov)

    return pd.DataFrame(rows_out)


MECHANISM_SPECS: Tuple[Tuple[str, Tuple[str, ...], str], ...] = (
    ("mech_spread_vs_lagged_eff_residual", ("market_vs_lagged_pt_residual",), "Closing spread vs shrunk lagged net margin residual"),
    ("mech_lagged_net_efficiency_diff", ("lagged_pt_diff_net",), "Shrunk lagged net point differential"),
    ("mech_lagged_off_def_split", ("lagged_pf_diff", "lagged_pa_diff"), "Lagged scoring offense vs defense differential"),
    ("mech_lagged_ats_mean_reversion", ("lagged_ats_momentum",), "Lagged home-vs-away ATS cover momentum"),
    ("mech_aerodynamic_weather_drag", ("weather_suppression",), "Alam aerodynamic drag + temp/wind passing suppression"),
    ("mech_prony_rest_fatigue_decay", ("prony_rest_fatigue", "rest_diff"), "3-mode Prony neuromuscular recovery asymmetry"),
    ("mech_divisional_home_underdog", ("div_home_dog", "home_dog_flag"), "Divisional + home underdog spread asymmetry"),
    ("mech_indoor_dome_regime", ("is_dome",), "Indoor dome/closed-roof home cover intercept"),
    ("mech_key_number_3_or_7_prox", ("key_num_3_or_7_prox",), "Closing line proximity to key NFL numbers 3 or 7"),
    ("mech_total_weather_interaction", ("total_line_norm", "total_weather_interaction"), "Market total x outdoor wind drag interaction"),
    ("mech_spread_magnitude_tail", ("spread_magnitude",), "Heavy favorite / underdog spread magnitude"),
    ("mech_spread_x_net_eff_interaction", ("spread_net_interaction",), "Nonlinear spread x lagged net efficiency coupling"),
)


def run_walkforward_orthogonal_ablation(
    repo_root: Path = REPO_ROOT,
    *,
    eval_seasons: Tuple[int, ...] = (2023, 2024, 2025, 2026),
    write_path: Optional[Path] = DEFAULT_ABLATION_OUT_PATH,
) -> Dict[str, Any]:
    """Run expanding walk-forward OOS ablation over all distinct mathematical mechanism groups."""
    dedup = audit_equation_registry_deduplication(repo_root)
    df = _build_causal_game_feature_table(repo_root)
    df_nopush = df[~df["is_push"] & df["y_home_cover"].notna()].copy()
    df_nopush["y"] = df_nopush["y_home_cover"].astype(int)

    mechanism_results: List[Dict[str, Any]] = []
    oos_signal_vectors: Dict[str, np.ndarray] = {}

    for mech_id, cols, desc in MECHANISM_SPECS:
        preds: List[float] = []
        ys: List[int] = []
        raw_logits_oos: List[float] = []
        last_coef: List[float] = []
        last_mean: List[float] = []
        last_scale: List[float] = []
        last_intercept: float = 0.0

        for eval_s in eval_seasons:
            tr = df_nopush[df_nopush["season"] < int(eval_s)]
            te = df_nopush[df_nopush["season"] == int(eval_s)]
            if len(tr) < 100 or len(te) == 0:
                continue
            sc = StandardScaler()
            X_tr = sc.fit_transform(tr[list(cols)].to_numpy(dtype=np.float64))
            X_te = sc.transform(te[list(cols)].to_numpy(dtype=np.float64))
            y_tr = tr["y"].to_numpy(dtype=int)
            y_te = te["y"].to_numpy(dtype=int)

            clf = LogisticRegression(C=0.05, max_iter=500, solver="lbfgs")
            clf.fit(X_tr, y_tr)
            p_te = np.clip(clf.predict_proba(X_te)[:, 1], 0.35, 0.65)
            logits_te = np.log(p_te / (1.0 - p_te))
            preds.extend(p_te.tolist())
            ys.extend(y_te.tolist())
            raw_logits_oos.extend(logits_te.tolist())

            last_coef = [float(x) for x in clf.coef_[0]]
            last_mean = [float(x) for x in sc.mean_]
            last_scale = [float(x if x > 1e-9 else 1.0) for x in sc.scale_]
            last_intercept = float(clf.intercept_[0])

        p_arr = np.array(preds, dtype=np.float64)
        y_arr = np.array(ys, dtype=np.float64)
        n_oos = int(len(y_arr))
        brier_base_vec = (0.50 - y_arr) ** 2
        brier_mod_vec = (p_arr - y_arr) ** 2
        brier_base = float(np.mean(brier_base_vec)) if n_oos else 0.25
        brier_mod = float(np.mean(brier_mod_vec)) if n_oos else 0.25
        brier_delta = brier_mod - brier_base

        ll_base = -float(np.mean(y_arr * math.log(0.5) + (1.0 - y_arr) * math.log(0.5))) if n_oos else math.log(2.0)
        ll_mod = -float(np.mean(y_arr * np.log(p_arr) + (1.0 - y_arr) * np.log(1.0 - p_arr))) if n_oos else ll_base
        ll_delta = ll_mod - ll_base

        diff_vec = brier_base_vec - brier_mod_vec
        sd_diff = float(np.std(diff_vec, ddof=1)) if n_oos > 1 else 0.0
        hlz_t = (float(np.mean(diff_vec)) / (sd_diff / math.sqrt(n_oos))) if (n_oos > 1 and sd_diff > 1e-12) else 0.0

        pick_home = p_arr >= 0.50
        ats_wins = float(np.sum((pick_home & (y_arr == 1.0)) | ((~pick_home) & (y_arr == 0.0))))
        ats_win_rate = ats_wins / max(1, n_oos)
        # -110 standard payout: win +0.90909u, loss -1.0u
        roi_minus_110 = ((ats_wins * (100.0 / 110.0)) - (n_oos - ats_wins)) / max(1, n_oos)

        oos_signal_vectors[mech_id] = np.array(raw_logits_oos, dtype=np.float64)
        mechanism_results.append({
            "mechanism_id": mech_id,
            "features": list(cols),
            "description": desc,
            "oos_n": n_oos,
            "oos_brier_baseline": round(brier_base, 6),
            "oos_brier_model": round(brier_mod, 6),
            "oos_brier_delta": round(brier_delta, 6),
            "oos_logloss_delta": round(ll_delta, 6),
            "oos_ats_win_rate": round(ats_win_rate, 6),
            "oos_roi_minus_110": round(roi_minus_110, 6),
            "hlz_t_stat": round(float(hlz_t), 4),
            "scaler_mean": last_mean,
            "scaler_scale": last_scale,
            "l2_coef": last_coef,
            "l2_intercept": round(last_intercept, 6),
        })

    # Sequential Harvey-Liu-Zhu (t >= 3.0) + orthogonal correlation (< 0.70) promotion
    mechanism_results.sort(key=lambda r: r["hlz_t_stat"], reverse=True)
    promoted_ids: List[str] = []
    quarantined_ids: List[str] = []
    watch_tier_ids: List[str] = []

    for rec in mechanism_results:
        mid = rec["mechanism_id"]
        vec = oos_signal_vectors[mid]
        max_corr = 0.0
        for p_id in promoted_ids:
            pv = oos_signal_vectors[p_id]
            if len(pv) == len(vec) and np.std(pv) > 1e-12 and np.std(vec) > 1e-12:
                c = abs(float(np.corrcoef(pv, vec)[0, 1]))
                max_corr = max(max_corr, c)
        rec["max_corr_with_promoted"] = round(max_corr, 4)

        reasons: List[str] = []
        if rec["oos_n"] < 200:
            reasons.append("SAMPLE_BELOW_200")
        if rec["oos_brier_delta"] >= -0.0005:
            reasons.append("NO_OOS_BRIER_LIFT_VS_CLOSE")
        if rec["hlz_t_stat"] < 3.0:
            reasons.append("BELOW_HLZ_T3_HURDLE")
        if max_corr >= 0.70:
            reasons.append("COLLINEAR_WITH_PROMOTED_GE_0_70")

        if not reasons:
            rec["status"] = "PROMOTED_ORTHOGONAL_SPINE"
            rec["effective_weight"] = 1.0
            rec["quarantine_reasons"] = []
            promoted_ids.append(mid)
        else:
            rec["status"] = "RESEARCH_ONLY_QUARANTINED"
            rec["effective_weight"] = 0.0
            rec["quarantine_reasons"] = reasons
            quarantined_ids.append(mid)
            if rec["hlz_t_stat"] >= 1.5 and rec["oos_brier_delta"] < 0.0:
                watch_tier_ids.append(mid)

    report: Dict[str, Any] = {
        "schema": "gse.orthogonal_271_equation_oos_ablation.v1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "eval_seasons": [int(s) for s in eval_seasons],
        "dedup_audit": dedup,
        "promotion_gates": {
            "min_oos_n": 200,
            "max_oos_brier_delta": -0.0005,
            "min_hlz_t_stat": 3.0,
            "max_corr_with_promoted": 0.70,
        },
        "total_mechanisms_tested": len(mechanism_results),
        "promoted_count": len(promoted_ids),
        "quarantined_count": len(quarantined_ids),
        "promoted_ids": promoted_ids,
        "watch_tier_t_gt_1_5": watch_tier_ids,
        "mechanisms": mechanism_results,
    }

    if write_path is not None:
        write_path.parent.mkdir(parents=True, exist_ok=True)
        write_path.write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="ascii")
    return report


def _load_cached_ablation(repo_root: Path = REPO_ROOT) -> Dict[str, Any]:
    path = repo_root / "data" / "calibration" / "orthogonal_271_equation_oos_ablation_2026.json"
    if not path.is_file():
        return {}
    st = path.stat()
    key = str(path.resolve())
    cached = _ABLATION_CACHE.get(key)
    if cached and cached[0] == int(st.st_mtime_ns) and cached[1] == int(st.st_size):
        return cached[2]
    doc = json.loads(path.read_text(encoding="utf-8"))
    _ABLATION_CACHE[key] = (int(st.st_mtime_ns), int(st.st_size), doc)
    return doc


def compute_promoted_orthogonal_residual(
    features: Dict[str, float],
    ablation_doc: Optional[Dict[str, Any]] = None,
    *,
    repo_root: Path = REPO_ROOT,
) -> Dict[str, Any]:
    """Compute bounded orthogonal residual using strictly OOS-promoted mechanisms only (0.0 if none)."""
    doc = ablation_doc if ablation_doc is not None else _load_cached_ablation(repo_root)
    mechs = doc.get("mechanisms") or []
    promoted = [m for m in mechs if m.get("status") == "PROMOTED_ORTHOGONAL_SPINE" and float(m.get("effective_weight") or 0.0) > 0.0]

    raw_delta = 0.0
    active_ids: List[str] = []
    for m in promoted:
        cols = m.get("features") or []
        means = m.get("scaler_mean") or []
        scales = m.get("scaler_scale") or []
        coefs = m.get("l2_coef") or []
        intercept = float(m.get("l2_intercept") or 0.0)
        z = intercept
        for idx, col in enumerate(cols):
            val = float(features.get(col, 0.0) or 0.0)
            mu = float(means[idx]) if idx < len(means) else 0.0
            sd = float(scales[idx]) if idx < len(scales) and float(scales[idx]) > 1e-9 else 1.0
            w = float(coefs[idx]) if idx < len(coefs) else 0.0
            z += w * ((val - mu) / sd)
        raw_delta += float(m.get("effective_weight") or 0.0) * z
        active_ids.append(str(m.get("mechanism_id")))

    if promoted:
        # Positive-part James-Stein style damping averaged over promoted orthogonal winners, capped +/-0.06
        delta_logit = float(np.clip((raw_delta / len(promoted)) * 0.65, -0.06, 0.06))
    else:
        delta_logit = 0.0

    dedup = doc.get("dedup_audit") or {}
    return {
        "schema": "gse.orthogonal_residual.v1",
        "delta_logit": round(delta_logit, 6),
        "promoted_count": len(promoted),
        "quarantined_count": int(doc.get("quarantined_count") or max(0, len(mechs) - len(promoted))),
        "unique_ast_shapes": int(dedup.get("registry_unique_ast_shapes") or 0),
        "raw_registry_rows": int(dedup.get("registry_jsonl_rows") or 0),
        "active_mechanisms": active_ids,
    }


def get_orthogonal_spine_summary(repo_root: Path = REPO_ROOT) -> Dict[str, Any]:
    """Return compact auditable summary of equation deduplication & orthogonal OOS promotion."""
    doc = _load_cached_ablation(repo_root)
    if not doc:
        dedup = audit_equation_registry_deduplication(repo_root)
        return {
            "ablation_present": False,
            "dedup_audit": dedup,
            "promoted_count": 0,
            "quarantined_count": 0,
            "promoted_ids": [],
            "watch_tier_t_gt_1_5": [],
        }
    return {
        "ablation_present": True,
        "generated_at_utc": doc.get("generated_at_utc"),
        "eval_seasons": doc.get("eval_seasons"),
        "dedup_audit": doc.get("dedup_audit"),
        "total_mechanisms_tested": doc.get("total_mechanisms_tested"),
        "promoted_count": doc.get("promoted_count"),
        "quarantined_count": doc.get("quarantined_count"),
        "promoted_ids": doc.get("promoted_ids"),
        "watch_tier_t_gt_1_5": doc.get("watch_tier_t_gt_1_5"),
        "top_3_by_hlz_t": [
            {
                "mechanism_id": m["mechanism_id"],
                "oos_n": m["oos_n"],
                "oos_brier_delta": m["oos_brier_delta"],
                "hlz_t_stat": m["hlz_t_stat"],
                "status": m["status"],
            }
            for m in (doc.get("mechanisms") or [])[:3]
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Deduplicate AST equations & run 2023-2026 OOS orthogonal ablation")
    parser.add_argument("--out", default=str(DEFAULT_ABLATION_OUT_PATH))
    args = parser.parse_args()
    rep = run_walkforward_orthogonal_ablation(REPO_ROOT, write_path=Path(args.out))
    print(json.dumps({
        "dedup_audit": rep["dedup_audit"],
        "total_mechanisms_tested": rep["total_mechanisms_tested"],
        "promoted_count": rep["promoted_count"],
        "quarantined_count": rep["quarantined_count"],
        "promoted_ids": rep["promoted_ids"],
        "watch_tier_t_gt_1_5": rep["watch_tier_t_gt_1_5"],
        "mechanisms_summary": [
            {
                "mechanism_id": m["mechanism_id"],
                "oos_n": m["oos_n"],
                "oos_brier_delta": m["oos_brier_delta"],
                "hlz_t_stat": m["hlz_t_stat"],
                "oos_ats_win_rate": m["oos_ats_win_rate"],
                "status": m["status"],
            }
            for m in rep["mechanisms"]
        ],
    }, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
