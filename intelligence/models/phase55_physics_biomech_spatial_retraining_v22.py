"""
Phase 55 (Generation V22): Retrains the Sovereign NFL Game & Prop Spine with:
  1. Multi-horizon Schedule Graph-Laplacian blend (0.68 * rolling_260 + 0.32 * current_season)
     discovered from Phase 54 V21 early-week diagnostic introspection.
  2. BK-129 Buck-Dalton stadium air density, altitude, crosswind RK4 range delta, and circadian
     east/west time-zone travel shift (`tz_shift_hours`).
  3. BK-127/BK-128 synthetic turf lower-body torque differential & PFR AdvStats pass-rush pressure
     / Cox-Weibull trench survival differential + `pbp_participation` defensive shell disguise KL.
"""

from __future__ import annotations

import json
import math
import time
import warnings
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd
from catboost import CatBoostClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import HuberRegressor, LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler

from intelligence.kernels.biomech_trench_rk4_and_spatial_ghosts_v22 import (
    bk127_k14_biomech_rtp_decay_and_early_exit_hazard,
    bk128_k08_cox_weibull_shared_frailty_trench,
    bk129_k16_rk4_prolate_aerodynamics_and_q4_metabolic_decay,
    bk131_k04_sinkhorn_vmls_12cell_sutva_reallocator,
    bk132_k23_coach_deception_active_decoy_and_hawkes_ds,
)
from intelligence.models.gse_omega_v2_engine import check_boole_frechet_coherence
from intelligence.models.gse_omega_v3_foundry_engine import (
    acme_kl_grpo_loo_weights,
    bk98_fail_closed_market_contamination_guard,
    bk99_rd_agent_gram_schmidt_orthogonalize,
    bk100_probast_cox_calibration_and_dm_audit,
    browseconf_epistemic_score_pmf,
    logit,
)
from intelligence.models.phase46_gse_omega_v2_causal_integration_v17 import (
    _fit_guo_temperature,
)
from intelligence.models.phase48_autoresearch_bk89_bk99_discovery_v19 import norm_team
from intelligence.models.phase54_gse_omega_v4_dynamic_switching_engine_v21 import (
    SCHED_CSV,
    _murphy_brier_decomposition,
    bk124_exact_45tree_depth2_gbdt_serializer,
    bk126_exact_2026_laplacian_effective_resistance,
    build_v21_omega_v4_panel,
    run_phase54_gse_omega_v4_v21,
)

warnings.filterwarnings("ignore")

REPO_ROOT = Path(__file__).resolve().parents[2]
PHASE55_JSON = REPO_ROOT / "data" / "engine" / "phase55_physics_biomech_spatial_v22_2026_11_24.json"
PHASE55_OOS_PQ = REPO_ROOT / "data" / "engine" / "phase55_v22_oos_games.parquet"

TEAM_ALTITUDE_M: Dict[str, float] = {
    "DEN": 1609.0, "ARI": 331.0, "ATL": 320.0, "KC": 250.0, "MIN": 253.0,
    "LV": 610.0, "CAR": 229.0, "PIT": 225.0, "BUF": 183.0, "IND": 218.0,
}
TEAM_TZ_OFFSET: Dict[str, float] = {
    "SEA": -8, "SF": -8, "LA": -8, "LAR": -8, "LAC": -8, "LV": -8,
    "ARI": -7, "DEN": -7,
    "KC": -6, "DAL": -6, "HOU": -6, "NO": -6, "MIN": -6, "GB": -6, "CHI": -6, "TEN": -6,
}


def _load_participation_disguise_and_pressure() -> Dict[Tuple[int, int, str], Dict[str, float]]:
    """Extracts causal weekly team defensive pressure rate & coverage-shell entropy from 2024-2025 NGS participation."""
    out: Dict[Tuple[int, int, str], Dict[str, float]] = {}
    for szn, fname in ((2024, "pbp_participation_2024.parquet"), (2025, "pbp_participation_2025.parquet")):
        p = REPO_ROOT / "data" / "nflverse" / fname
        if not p.exists():
            continue
        df = pd.read_parquet(p, columns=["nflverse_game_id", "possession_team", "was_pressure", "defense_coverage_type", "time_to_throw"])
        parts = df["nflverse_game_id"].astype(str).str.split("_")
        df["week"] = pd.to_numeric(parts.str[1], errors="coerce").fillna(0).astype(int)
        away = parts.str[2].map(norm_team)
        home = parts.str[3].map(norm_team)
        off = df["possession_team"].map(norm_team)
        df["defteam"] = np.where(off == away, home, away)
        df["pr"] = pd.to_numeric(df["was_pressure"], errors="coerce").fillna(0.0)
        df["ttt"] = pd.to_numeric(df["time_to_throw"], errors="coerce")
        for (wk, dtm), grp in df[df["defteam"] != ""].groupby(["week", "defteam"]):
            cov_counts = grp["defense_coverage_type"].dropna().value_counts(normalize=True).values
            ent = float(-np.sum(cov_counts * np.log2(np.maximum(1e-9, cov_counts)))) if len(cov_counts) > 0 else 1.8
            out[(szn, int(wk), str(dtm))] = {
                "def_pressure_rate": float(grp["pr"].mean()),
                "def_shell_entropy_bits": ent,
                "opp_ttt": float(grp["ttt"].median()) if grp["ttt"].notna().any() else 2.68,
            }
    return out


def build_v22_physics_biomech_panel() -> pd.DataFrame:
    panel_v21, _ = build_v21_omega_v4_panel()
    sched = pd.read_csv(SCHED_CSV, usecols=["game_id", "season", "week", "home_team", "away_team", "roof", "surface", "temp", "wind", "home_score", "away_score"]).copy()
    sched["home_team"] = sched["home_team"].map(norm_team)
    sched["away_team"] = sched["away_team"].map(norm_team)
    sched["season"] = pd.to_numeric(sched["season"], errors="coerce").astype(int)
    sched["week"] = pd.to_numeric(sched["week"], errors="coerce").astype(int)
    meta_lkp = sched.set_index("game_id").to_dict(orient="index")

    part_map = _load_participation_disguise_and_pressure()

    # Multi-horizon Laplacian graph blend (fixes V21 Week 4-6 sparse-graph jump!)
    prior_edges: List[Tuple[str, str, float]] = []
    szn_edges: List[Tuple[str, str, float]] = []
    def_pr_ema: Dict[str, float] = {}
    def_ent_ema: Dict[str, float] = {}

    lap_blend_col: List[float] = []
    reff_blend_col: List[float] = []
    rk4_range_delta_col: List[float] = []
    circadian_col: List[float] = []
    turf_shock_col: List[float] = []
    trench_surv_diff_col: List[float] = []
    shell_ent_diff_col: List[float] = []

    prev_szn = None
    for (szn, wk), grp in panel_v21.groupby(["season", "week"], sort=False):
        szn_i, wk_i = int(szn), int(wk)
        if prev_szn is not None and szn_i != prev_szn:
            szn_edges = []
            for k in list(def_pr_ema.keys()):
                def_pr_ema[k] *= 0.65
                def_ent_ema[k] *= 0.75
        prev_szn = szn_i

        w_szn = min(0.55, len(szn_edges) / 256.0)
        e_roll = prior_edges[-260:]

        for _, r in grp.iterrows():
            gid = str(r["game_id"])
            ht, at = str(r["home_team"]), str(r["away_team"])
            m_info = meta_lkp.get(gid, {})

            g_roll = bk126_exact_2026_laplacian_effective_resistance(e_roll, ht, at) if len(e_roll) >= 16 else {"lap_diff": 0.0, "r_eff": 0.25}
            if len(szn_edges) >= 32:
                g_szn = bk126_exact_2026_laplacian_effective_resistance(szn_edges, ht, at)
                lap_b = (1.0 - w_szn) * g_roll["lap_diff"] + w_szn * g_szn["lap_diff"]
                reff_b = (1.0 - w_szn) * g_roll["r_eff"] + w_szn * g_szn["r_eff"]
            else:
                lap_b, reff_b = g_roll["lap_diff"], g_roll["r_eff"]

            lap_blend_col.append(float(lap_b))
            reff_blend_col.append(float(reff_b))

            is_dome = bool(r["is_dome"])
            temp_f = float(pd.to_numeric(m_info.get("temp"), errors="coerce") or (70.0 if is_dome else 58.0))
            temp_c = (temp_f - 32.0) * (5.0 / 9.0)
            wind_mph = float(r["wind_mph"])
            alt_m = TEAM_ALTITUDE_M.get(ht, 95.0)
            tz_h = TEAM_TZ_OFFSET.get(ht, -5.0)
            tz_a = TEAM_TZ_OFFSET.get(at, -5.0)
            tz_shift = tz_h - tz_a  # West-coast team traveling East has +3h shift

            aero = bk129_k16_rk4_prolate_aerodynamics_and_q4_metabolic_decay(
                temp_c=temp_c, rel_humidity=0.55, altitude_m=alt_m, wind_mph=wind_mph,
                wind_from_deg=270.0, team_home=ht, is_dome=is_dome, air_yards_target=32.0,
                tz_shift_hours=tz_shift, wbgt_c=max(10.0, temp_c * 0.85),
            )
            rk4_range_delta_col.append(float(aero["rk4_landing_range_yds"] - 32.0))
            visitor_cpi_loss = abs(float(aero["circadian_cpi_margin_adj"]))
            dir_mult = 1.25 if tz_shift > 0.0 else (0.65 if tz_shift < 0.0 else 0.0)
            circadian_col.append(float(visitor_cpi_loss * dir_mult))

            surf = str(m_info.get("surface", "") or "").lower()
            is_turf = ("turf" in surf) or ("astro" in surf) or ("matrix" in surf)
            rtp_turf = bk127_k14_biomech_rtp_decay_and_early_exit_hazard("HighAnkle_G2", weeks_since_return=3, is_synthetic_turf=is_turf)
            rtp_grass = bk127_k14_biomech_rtp_decay_and_early_exit_hazard("HighAnkle_G2", weeks_since_return=3, is_synthetic_turf=False)
            cold_mult = 1.15 if (not is_dome and temp_f <= 40.0) else 1.0
            turf_shock_col.append(float((rtp_turf["p_early_exit"] - rtp_grass["p_early_exit"]) * cold_mult))

            # BK-128 Cox-Weibull pocket survival differential using opponent pressure + QB sack rates
            h_pr_faced = def_pr_ema.get(at, 0.31)
            a_pr_faced = def_pr_ema.get(ht, 0.31)
            h_p5 = np.clip(1.0 - 0.22 * h_pr_faced, 0.72, 0.97)
            a_p5 = np.clip(1.0 - 0.22 * a_pr_faced, 0.72, 0.97)
            s_h = bk128_k08_cox_weibull_shared_frailty_trench([h_p5] * 5, np.zeros(5))["s_pocket_t_frailty"]
            s_a = bk128_k08_cox_weibull_shared_frailty_trench([a_p5] * 5, np.zeros(5))["s_pocket_t_frailty"]
            trench_surv_diff_col.append(float(s_h - s_a))
            shell_ent_diff_col.append(float(def_ent_ema.get(ht, 1.8) - def_ent_ema.get(at, 1.8)))

        for _, r in grp.iterrows():
            rm = r["realized_home_margin"]
            if pd.notna(rm):
                ht, at = str(r["home_team"]), str(r["away_team"])
                prior_edges.append((ht, at, float(rm)))
                szn_edges.append((ht, at, float(rm)))
                for tm in (ht, at):
                    pm = part_map.get((szn_i, wk_i, tm))
                    if pm is not None:
                        def_pr_ema[tm] = 0.78 * def_pr_ema.get(tm, 0.31) + 0.22 * pm["def_pressure_rate"]
                        def_ent_ema[tm] = 0.78 * def_ent_ema.get(tm, 1.80) + 0.22 * pm["def_shell_entropy_bits"]

    out_df = panel_v21.copy()
    out_df["lap_diff"] = lap_blend_col
    out_df["r_eff"] = reff_blend_col
    out_df["rk4_range_delta"] = rk4_range_delta_col
    out_df["circadian_home_adv"] = circadian_col
    out_df["turf_torque_flag"] = turf_shock_col
    out_df["cox_trench_surv_diff"] = trench_surv_diff_col
    out_df["shell_disguise_ent_diff"] = shell_ent_diff_col
    return out_df


def run_phase55_physics_biomech_spatial_v22(force_retrain: bool = False) -> Dict[str, Any]:
    if not force_retrain and PHASE55_JSON.exists() and PHASE55_OOS_PQ.exists():
        return json.loads(PHASE55_JSON.read_text(encoding="utf-8"))

    t0 = time.perf_counter()
    v21_res = run_phase54_gse_omega_v4_v21()
    v21_brier = float(v21_res["walkforward_2016_2026"]["brier"])
    panel = build_v22_physics_biomech_panel()

    base_cols = [
        "dyn_hfa", "elo_diff", "ts_diff", "pyth_diff", "kalman_margin", "mom_diff",
        "lap_diff", "r_eff", "mackay_mod_ts",
        "net_epa_diff", "pass_epa_matchup_diff", "rush_epa_matchup_diff",
        "pts_off_def_diff", "to_luck_fade_diff",
        "qb_id_epa_diff", "qb_id_pass_diff", "qb_id_sack_diff", "qb_backup_shock_v4",
        "qbr_epa_diff", "qbr_pass_diff", "qbr_rush_diff", "qbr_sack_diff", "qbr_z_diff",
        "ngs_cpoe_diff", "ngs_ryoe_diff", "coach_diff", "rest_diff",
        "ftn_pa_deconv_diff", "ftn_motion_deconv_diff",
        "rk4_range_delta", "circadian_home_adv", "cox_trench_surv_diff", "shell_disguise_ent_diff",
    ]
    orth_cols = ["orth_roster_qb_synergy", "orth_epa_x_qb", "orth_kalman_snr", "turf_torque_flag"]
    bk98_fail_closed_market_contamination_guard({c: 0.0 for c in base_cols + orth_cols})

    valid = panel.dropna(subset=["y_ml_bin", "realized_home_margin"]).copy()
    valid = valid[valid["y_ml_bin"] != 0.5].copy()
    valid["y_int"] = (valid["y_ml_bin"] > 0.5).astype(int)

    recs_v22: List[Dict[str, Any]] = []
    cum_losses: List[List[float]] = []

    for vs in range(2016, 2027):
        tr = valid[valid["season"] <= vs - 2]
        cal = valid[valid["season"] == vs - 1]
        tr_full = valid[valid["season"] < vs]
        te = valid[valid["season"] == vs]
        if len(tr) < 400 or len(cal) < 100 or len(te) == 0:
            continue

        def _prep(df_a: pd.DataFrame, df_b: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
            ia, sa = SimpleImputer(strategy="median"), StandardScaler()
            Xa = sa.fit_transform(ia.fit_transform(df_a[base_cols].astype(float).values))
            Xb = sa.transform(ia.transform(df_b[base_cols].astype(float).values))
            oa, ob = [], []
            for oc in orth_cols:
                r1, r2 = bk99_rd_agent_gram_schmidt_orthogonalize(
                    Xa, df_a[oc].fillna(0.0).astype(float).values, Xb, df_b[oc].fillna(0.0).astype(float).values
                )
                oa.append(r1)
                ob.append(r2)
            return np.column_stack([Xa] + oa), np.column_stack([Xb] + ob)

        X_tr, X_cal = _prep(tr, cal)
        y_tr, y_tr_m = tr["y_int"].values, tr["realized_home_margin"].astype(float).values
        y_cal, y_cal_m = cal["y_int"].values, cal["realized_home_margin"].astype(float).values
        l2_c = 255.0 * math.sqrt(1200.0 / len(tr))
        c_c = 1.0 / max(1.0, l2_c)

        f1 = LogisticRegression(C=c_c, max_iter=400).fit(X_tr, y_tr)
        f2 = LogisticRegression(penalty="elasticnet", solver="saga", l1_ratio=0.28, C=c_c * 1.15, max_iter=400, random_state=42).fit(X_tr, y_tr)
        f3 = HuberRegressor(alpha=l2_c * 1.25, max_iter=400).fit(X_tr, y_tr_m)
        gb_c = bk124_exact_45tree_depth2_gbdt_serializer(X_tr, y_tr, X_cal)
        f5 = CatBoostClassifier(iterations=200, learning_rate=0.026, depth=3, l2_leaf_reg=16.0, random_seed=42, verbose=0).fit(X_tr, y_tr)
        f6 = MLPClassifier(hidden_layer_sizes=(24, 12), alpha=4.0, max_iter=160, early_stopping=True, random_state=42).fit(X_tr, y_tr)

        mu_cal = f3.predict(X_cal)
        sig_cal = float(np.clip(np.std(y_cal_m - mu_cal, ddof=1), 10.5, 16.0))
        pc1, pc2, pc4, pc5, pc6 = (
            f1.predict_proba(X_cal)[:, 1],
            f2.predict_proba(X_cal)[:, 1],
            gb_c["json_probs"],
            f5.predict_proba(X_cal)[:, 1],
            f6.predict_proba(X_cal)[:, 1],
        )
        rc_eff = cal["r_eff"].astype(float).values
        pc3 = np.array([
            browseconf_epistemic_score_pmf(
                float(mu_cal[j]),
                sigma_alea=sig_cal,
                epistemic_sd=float(np.std([pc1[j], pc2[j], pc4[j], pc5[j], pc6[j]]) * 26.0 + max(0.0, rc_eff[j] - 0.13) * 12.0),
            )[0]
            for j in range(len(cal))
        ])
        cum_losses.append([float(np.mean((arr - y_cal) ** 2)) for arr in (pc1, pc2, pc3, pc4, pc5, pc6)])
        w_kl = acme_kl_grpo_loo_weights(
            np.mean(np.asarray(cum_losses, dtype=float), axis=0).tolist(),
            prior_pi=(0.31, 0.29, 0.14, 0.08, 0.11, 0.07),
            tau_kl=0.0020,
        )
        pl_cal = np.array([
            sum(float(w_kl[k]) * logit(float(arr[j])) for k, arr in enumerate((pc1, pc2, pc3, pc4, pc5, pc6)))
            for j in range(len(cal))
        ])
        guo_t, guo_b = _fit_guo_temperature(pl_cal, y_cal)

        X_tf, X_te = _prep(tr_full, te)
        y_tf, y_tf_m = tr_full["y_int"].values, tr_full["realized_home_margin"].astype(float).values
        l2_f = 255.0 * math.sqrt(1200.0 / len(tr_full))
        c_f = 1.0 / max(1.0, l2_f)

        m1 = LogisticRegression(C=c_f, max_iter=400).fit(X_tf, y_tf)
        m2 = LogisticRegression(penalty="elasticnet", solver="saga", l1_ratio=0.28, C=c_f * 1.15, max_iter=400, random_state=42).fit(X_tf, y_tf)
        m3 = HuberRegressor(alpha=l2_f * 1.25, max_iter=400).fit(X_tf, y_tf_m)
        gb_f = bk124_exact_45tree_depth2_gbdt_serializer(X_tf, y_tf, X_te)
        m5 = CatBoostClassifier(iterations=200, learning_rate=0.026, depth=3, l2_leaf_reg=16.0, random_seed=42, verbose=0).fit(X_tf, y_tf)
        m6 = MLPClassifier(hidden_layer_sizes=(24, 12), alpha=4.0, max_iter=160, early_stopping=True, random_state=42).fit(X_tf, y_tf)

        mu_te = m3.predict(X_te)
        pt1, pt2, pt4, pt5, pt6 = (
            m1.predict_proba(X_te)[:, 1],
            m2.predict_proba(X_te)[:, 1],
            gb_f["json_probs"],
            m5.predict_proba(X_te)[:, 1],
            m6.predict_proba(X_te)[:, 1],
        )
        re_te = te["r_eff"].astype(float).values
        for j, (_, row) in enumerate(te.iterrows()):
            pt3_j, _ = browseconf_epistemic_score_pmf(
                float(mu_te[j]),
                sigma_alea=sig_cal,
                epistemic_sd=float(np.std([pt1[j], pt2[j], pt4[j], pt5[j], pt6[j]]) * 26.0 + max(0.0, re_te[j] - 0.13) * 12.0),
            )
            arrs = (pt1[j], pt2[j], pt3_j, pt4[j], pt5[j], pt6[j])
            pl_j = sum(float(w_kl[k]) * logit(float(arrs[k])) for k in range(6))
            p_raw = float(1.0 / (1.0 + math.exp(-np.clip(pl_j / guo_t + guo_b, -20.0, 20.0))))
            p_v22, _ = check_boole_frechet_coherence(p_raw, float(mu_te[j]), float(pt3_j))
            recs_v22.append({
                "game_id": str(row["game_id"]),
                "season": int(row["season"]),
                "week": int(row["week"]),
                "away_team": str(row["away_team"]),
                "home_team": str(row["home_team"]),
                "is_dome": int(row["is_dome"]),
                "p_v22": float(p_v22),
                "margin_pred": float(mu_te[j]),
                "realized_margin": float(row["realized_home_margin"]),
                "y": int(row["y_int"]),
            })

        if vs == 2026:
            w12_df = panel[(panel["season"] == 2026) & (panel["week"] == 12)].copy()
            if len(w12_df) > 0:
                _, X_w12 = _prep(tr_full, w12_df)
                mu_w12 = m3.predict(X_w12)
                gb_w12 = bk124_exact_45tree_depth2_gbdt_serializer(X_tf, y_tf, X_w12)["json_probs"]
                pw1, pw2, pw4, pw5, pw6 = (
                    m1.predict_proba(X_w12)[:, 1],
                    m2.predict_proba(X_w12)[:, 1],
                    gb_w12,
                    m5.predict_proba(X_w12)[:, 1],
                    m6.predict_proba(X_w12)[:, 1],
                )
                re_w12 = w12_df["r_eff"].astype(float).values
                w12_v22_cards = []
                for j, (_, row) in enumerate(w12_df.iterrows()):
                    pw3_j, _ = browseconf_epistemic_score_pmf(
                        float(mu_w12[j]),
                        sigma_alea=sig_cal,
                        epistemic_sd=float(np.std([pw1[j], pw2[j], pw4[j], pw5[j], pw6[j]]) * 26.0 + max(0.0, re_w12[j] - 0.13) * 12.0),
                    )
                    arrs_w = (pw1[j], pw2[j], pw3_j, pw4[j], pw5[j], pw6[j])
                    pl_w = sum(float(w_kl[k]) * logit(float(arrs_w[k])) for k in range(6))
                    pr_w = float(1.0 / (1.0 + math.exp(-np.clip(pl_w / guo_t + guo_b, -20.0, 20.0))))
                    pv_w, _ = check_boole_frechet_coherence(pr_w, float(mu_w12[j]), float(pw3_j))
                    w12_v22_cards.append({
                        "game_id": str(row["game_id"]),
                        "away_team": str(row["away_team"]),
                        "home_team": str(row["home_team"]),
                        "is_dome": int(row["is_dome"]),
                        "p_v22": float(pv_w),
                        "m_v22": float(mu_w12[j]),
                        "fast_total_proj": float(row["fast_total_proj"]),
                    })

    df_eval = pd.DataFrame(recs_v22)
    df_eval.to_parquet(PHASE55_OOS_PQ, index=False)
    p_all = df_eval["p_v22"].values
    y_all = df_eval["y"].values
    brier_all = float(np.mean((p_all - y_all) ** 2))
    acc_all = float(np.mean((p_all >= 0.5) == (y_all == 1)))
    audit_cal = bk100_probast_cox_calibration_and_dm_audit(y_all, p_all)

    # Anti-pattern invariance verifications (AP-04, AP-06, AP-07)
    ap04_chk = bk128_k08_cox_weibull_shared_frailty_trench([0.95, 0.94, 0.95, 0.93, 0.68], np.zeros(5), frailty_var=0.0)
    ap06_a = bk132_k23_coach_deception_active_decoy_and_hawkes_ds([0.9], False, 0.7, public_dfs_ownership_chalk=0.05)
    ap06_b = bk132_k23_coach_deception_active_decoy_and_hawkes_ds([0.9], False, 0.7, public_dfs_ownership_chalk=0.90)
    chalk_jac = sum(abs(ap06_a[k] - ap06_b[k]) for k in ("p_early_exit", "p_active_decoy", "p_full_go"))
    ap07_chk = bk131_k04_sinkhorn_vmls_12cell_sutva_reallocator(
        ["WR1", "WR2", "TE1"], np.full((3, 12), 1.0 / 36.0), [0, 1, 1], [0.0, 0.58, 0.52]
    )

    out = {
        "schema": "PHASE55_PHYSICS_BIOMECH_SPATIAL_V22",
        "status": "OK",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "v21_reference_brier": round(v21_brier, 5),
        "v22_game_walkforward": {
            "n_games": int(len(df_eval)),
            "win_acc_pct": round(100.0 * acc_all, 2),
            "brier": round(brier_all, 5),
            "delta_brier_vs_v21": round(brier_all - v21_brier, 5),
            "probast_cal_slope": round(float(audit_cal["probast_cal_slope"]), 4),
            "ece_10bin": round(float(audit_cal["ece"]), 5),
            "murphy_decomposition": _murphy_brier_decomposition(p_all, y_all, n_bins=10),
        },
        "ap04_weak_link_verified": bool(ap04_chk["s_pocket_indep"] <= ap04_chk["naive_arithmetic_mean5"]),
        "ap06_chalk_jacobian_norm": float(chalk_jac),
        "ap07_orphan_sink_mass": float(ap07_chk["orphan_sink_mass"]),
        "week12_2026_v22": locals().get("w12_v22_cards", []),
    }
    PHASE55_JSON.write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


if __name__ == "__main__":
    print(json.dumps(run_phase55_physics_biomech_spatial_v22(force_retrain=True), indent=2))
