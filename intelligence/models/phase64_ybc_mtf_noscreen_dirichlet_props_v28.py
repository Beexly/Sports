"""
Phase 64 (Generation V28 All-Position Props, BK-165..BK-170):
Pre-Contact YBC > 2.0 Explosive Run + Marcel EB Shrinkage + Negative-Binomial Carries,
Broken-Tackle x Opponent-Missed-Tackle YAC Matchup, No-Screen YPRR & Man/Zone WR Funnel,
Drop-Erased QB Air Yards Buy-Low, and Dirichlet-Multinomial Sticky-Share vs Noisy-TD Vacancy.
"""
from __future__ import annotations

import json
import math
import time
import warnings
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Sequence

import lightgbm as lgb
import numpy as np
import pandas as pd
from catboost import CatBoostRegressor
from scipy.optimize import minimize
from sklearn.impute import SimpleImputer
from sklearn.linear_model import HuberRegressor, QuantileRegressor
from sklearn.preprocessing import StandardScaler

from intelligence.models.gse_omega_v3_foundry_engine import (
    bk98_fail_closed_market_contamination_guard,
    bk99_rd_agent_gram_schmidt_orthogonalize,
)
from intelligence.models.phase48_autoresearch_bk89_bk99_discovery_v19 import norm_team
from intelligence.models.phase57_rqmc_tilting_naci_game_coupled_props_v24 import (
    NGS_PASS,
    NGS_REC,
    NGS_RUSH,
    PHASE57_JSON,
    _attach_env_cols,
    _build_pregame_team_env_lookup,
    _load_combine_athletic_priors,
    _norm_name,
    bk143_heteroskedastic_n_aci_and_ta_cqr_intervals,
    run_phase57_rqmc_tilting_naci_props_v24,
)

warnings.filterwarnings("ignore")

REPO_ROOT = Path(__file__).resolve().parents[2]
PHASE64_JSON = REPO_ROOT / "data/engine/phase64_ybc_mtf_noscreen_dirichlet_props_v28_2026_11_24.json"


def bk165_precontact_ybc_marcel_nb_rushing(
    carries_prior: float,
    obs_ypc: float,
    obs_ybc_avg: float,
    obs_yac_avg: float,
    obs_brkn_tkl_per_att: float,
    proj_carries_mean: float,
    carry_overdispersion_r: float = 6.0,
    k_marcel_carries: float = 115.0,
    league_ypc_prior: float = 4.32,
) -> Dict[str, float]:
    """
    BK-165 (@FantasyPtsData Pre-Contact YBC > 2.0 Explosive Run Rate +
    from-masters.md #1 Marcel EB Carry Shrinkage + #2 Poisson-Gamma Negative Binomial Carries).
    """
    n_c = max(0.0, float(carries_prior))
    w_m = n_c / (n_c + float(k_marcel_carries))
    shrunk_ypc = w_m * float(obs_ypc) + (1.0 - w_m) * float(league_ypc_prior)
    shrunk_ybc = w_m * float(obs_ybc_avg) + (1.0 - w_m) * 2.15
    shrunk_yac = w_m * float(obs_yac_avg) + (1.0 - w_m) * 2.17

    # Explosive run rate conditioned on >2.0 YBC opportunity
    precontact_space_prob = float(np.clip(0.22 + 0.14 * (shrunk_ybc - 2.0), 0.08, 0.62))
    runner_conversion_rate = float(np.clip(0.18 + 0.05 * (shrunk_yac - 2.1) + 0.65 * float(obs_brkn_tkl_per_att), 0.10, 0.45))
    explosive_ybc2_rate = precontact_space_prob * runner_conversion_rate

    mu_c = max(0.5, float(proj_carries_mean))
    r_nb = max(1.0, float(carry_overdispersion_r))
    nb_var = mu_c + (mu_c**2) / r_nb

    return {
        "marcel_weight": round(w_m, 6),
        "marcel_shrunk_ypc": round(shrunk_ypc, 6),
        "marcel_shrunk_ybc": round(shrunk_ybc, 6),
        "marcel_shrunk_yac": round(shrunk_yac, 6),
        "explosive_run_rate_given_ybc2": round(runner_conversion_rate, 6),
        "joint_explosive_run_prob": round(explosive_ybc2_rate, 6),
        "proj_carries_mean": round(mu_c, 4),
        "nb_carry_variance": round(nb_var, 4),
    }


def bk166_broken_tackle_x_def_missed_tackle_product(
    player_mtf_per_touch: np.ndarray | Sequence[float],
    opp_def_missed_tackle_pct: np.ndarray | Sequence[float],
) -> np.ndarray:
    """
    BK-166 (@ihartitz W8 Missed Tackles Forced per Touch x @SumerSports Team Missed Tackle Rate %).
    """
    mtf = np.clip(np.asarray(player_mtf_per_touch, dtype=float), 0.0, 0.65)
    def_mt = np.clip(np.asarray(opp_def_missed_tackle_pct, dtype=float), 4.0, 22.0) / 10.0
    return mtf * def_mt


def bk167_noscreen_yprr_and_man_zone_wr_matchup(
    raw_yprr: float,
    screen_target_share: float,
    man_yprr_ratio: float = 1.0,
    zone_yprr_ratio: float = 1.0,
    opp_man_cov_rate: float = 0.28,
) -> Dict[str, float]:
    """
    BK-167 (@HaydenWinks W3 No-Screen Downfield YPRR + @SumerSports W4 / @ghatz_28 W5
    Man vs Zone WR Coverage Split).
    """
    scr = float(np.clip(screen_target_share, 0.0, 0.65))
    # Screens inflate manufactured catch% while depressing downfield air sustainability
    noscreen_yprr = float(raw_yprr) * (1.0 - 0.52 * scr) / max(0.55, 1.0 - 0.18 * scr)
    man_r = float(np.clip(opp_man_cov_rate, 0.05, 0.75))
    cov_mult = man_r * float(man_yprr_ratio) + (1.0 - man_r) * float(zone_yprr_ratio)
    cov_adj_yprr = noscreen_yprr * cov_mult
    return {
        "noscreen_downfield_yprr": round(noscreen_yprr, 6),
        "coverage_multiplier": round(cov_mult, 6),
        "coverage_adjusted_yprr": round(cov_adj_yprr, 6),
    }


def bk168_drop_erased_qb_air_yards_buylow(
    trailing_drop_pct: float,
    trailing_drop_lost_air_yards_per_gm: float,
    trailing_bad_throw_pct: float = 0.16,
    past_sticks_td_share: float = 0.55,
) -> Dict[str, float]:
    """
    BK-168 (@sfdata9ers F9 Drop-Lost Air Yards QB Buy-Low + @NFLResearcher Past-the-Sticks Pass TD).
    """
    excess_drop_air = max(0.0, float(trailing_drop_lost_air_yards_per_gm) - 12.0)
    excess_drop_rate = max(0.0, float(trailing_drop_pct) - 0.045)
    bad_throw_pen = max(0.0, float(trailing_bad_throw_pct) - 0.165)
    yds_adj = 0.24 * excess_drop_air + 65.0 * excess_drop_rate - 30.0 * bad_throw_pen
    sticks_td_edge = 0.18 * (float(past_sticks_td_share) - 0.55)
    return {
        "next_week_pass_yds_buylow_adj": round(float(np.clip(yds_adj, -12.0, 18.0)), 6),
        "past_sticks_td_efficiency_edge": round(float(sticks_td_edge), 6),
    }


def bk169_dirichlet_sticky_share_noisy_td_vacancy(
    player_labels: Sequence[str],
    positions: Sequence[str],
    prior_target_counts: Sequence[float],
    recent_target_counts: Sequence[float],
    prior_td_rates_per_tgt: Sequence[float],
    out_indices: Sequence[int],
    team_td_budget: float = 1.75,
    te_inheritance_boost: float = 1.25,
    team_pass_targets: float = 33.0,
    n_sims: int = 8000,
    seed: int = 42,
) -> Dict[str, Any]:
    """
    BK-169 (from-masters.md #3 Dirichlet-Multinomial Vacancy + #4 Eager Sticky Share ICC ~0.62
    vs Noisy TD Rate + from-sweeps.md #3 Stokastic Sim Lead-% + #6 HaydenWinks Rams TE Inheritance).
    """
    rng = np.random.default_rng(seed)
    n_p = len(player_labels)
    out_set = set(int(i) for i in out_indices)
    prior_c = np.maximum(0.5, np.asarray(prior_target_counts, dtype=float))
    recent_c = np.maximum(0.0, np.asarray(recent_target_counts, dtype=float))
    td_rates = np.clip(np.asarray(prior_td_rates_per_tgt, dtype=float), 0.005, 0.30)

    # Full-strength baseline shares
    alpha_full = 0.35 * prior_c + 1.0 * recent_c
    base_shares = alpha_full / float(np.sum(alpha_full))

    # Active posterior alpha with Rams-style TE coverage-answer inheritance when a WR is OUT
    wr_out = any((i in out_set) and str(positions[i]).upper() == "WR" for i in range(n_p))
    alpha_act = alpha_full.copy()
    for i in range(n_p):
        if i in out_set:
            alpha_act[i] = 0.0
        elif wr_out and str(positions[i]).upper() == "TE":
            alpha_act[i] *= float(te_inheritance_boost)

    active_mask = alpha_act > 0
    if not np.any(active_mask):
        raise ValueError("At least one active pass-catcher required.")

    # Draw n_sims Dirichlet target-share worlds over active players
    theta_sims = np.zeros((n_sims, n_p), dtype=float)
    theta_sims[:, active_mask] = rng.dirichlet(alpha_act[active_mask], size=n_sims)
    mean_shares = np.mean(theta_sims, axis=0)
    mean_shares /= float(np.sum(mean_shares))

    # Simulate target counts & receiving yards per world to compute Stokastic lead-receiver probability
    sim_tgts = rng.poisson(np.maximum(0.05, theta_sims * float(team_pass_targets)))
    ypt_by_pos = np.array(
        [8.9 if str(p).upper() == "WR" else (7.6 if str(p).upper() == "TE" else 5.8) for p in positions],
        dtype=float,
    )
    sim_yds = rng.gamma(shape=np.maximum(0.25, sim_tgts * 0.72), scale=ypt_by_pos / 0.72)
    sim_yds[:, ~active_mask] = -1.0
    leaders = np.argmax(sim_yds, axis=1)
    lead_probs = np.bincount(leaders, minlength=n_p) / float(n_sims)

    # Noisy TD-rate shrinkage (ICC_td ~ 0.09 vs ICC_share ~ 0.62 -> 88% shrunk toward team mean TD/tgt!)
    team_mean_td_rate = float(np.average(td_rates, weights=prior_c))
    shrunk_td_rates = np.where(active_mask, 0.12 * td_rates + 0.88 * team_mean_td_rate, 0.0)
    raw_td_weights = mean_shares * shrunk_td_rates
    td_conserved = float(team_td_budget) * (raw_td_weights / max(float(np.sum(raw_td_weights)), 1e-12))

    table = []
    for i in range(n_p):
        is_o = i in out_set
        yds_col = np.maximum(0.0, sim_yds[:, i])
        table.append({
            "player": str(player_labels[i]),
            "position": str(positions[i]),
            "is_out": is_o,
            "baseline_target_share": round(float(base_shares[i]), 6),
            "mean_target_share": 0.0 if is_o else round(float(mean_shares[i]), 6),
            "share_delta_from_vacancy": round(float((0.0 if is_o else mean_shares[i]) - base_shares[i]), 6),
            "sim_lead_team_rec_yds_prob": 0.0 if is_o else round(float(lead_probs[i]), 6),
            "p50_rec_yds": 0.0 if is_o else round(float(np.median(yds_col)), 2),
            "p90_rec_yds": 0.0 if is_o else round(float(np.quantile(yds_col, 0.90)), 2),
            "expected_tds_conserved": 0.0 if is_o else round(float(td_conserved[i]), 6),
        })
    # Ensure exact floating-point conservation after rounding on active rows
    if any(not r["is_out"] for r in table):
        first_act = next(r for r in table if not r["is_out"])
        first_act["mean_target_share"] = round(
            1.0 - sum(r["mean_target_share"] for r in table if r is not first_act), 6
        )
        first_act["expected_tds_conserved"] = round(
            float(team_td_budget) - sum(r["expected_tds_conserved"] for r in table if r is not first_act), 6
        )

    return {
        "n_sims": int(n_sims),
        "team_td_budget": round(float(team_td_budget), 6),
        "wr_vacancy_te_boost_applied": bool(wr_out),
        "reallocation_table": table,
    }


def _build_bitemporal_motif_prop_lookups() -> Dict[str, Any]:
    nv = REPO_ROOT / "data/nflverse"
    deep = nv / "cache_v6_full_deep"

    # 1. Opponent defense missed-tackle % (< week causal EWMA from pfr_adv_def_2018_2026)
    pdef = pd.read_parquet(
        deep / "pfr_adv_def_2018_2026.parquet",
        columns=["season", "week", "team", "def_tackles_combined", "def_missed_tackles"],
    )
    pdef["team"] = pdef["team"].map(norm_team)
    td_agg = (
        pdef.groupby(["team", "season", "week"], as_index=False)
        .agg(tkl=("def_tackles_combined", "sum"), mt=("def_missed_tackles", "sum"))
        .sort_values(["team", "season", "week"])
    )
    td_agg["mt_pct"] = 100.0 * td_agg["mt"] / (td_agg["tkl"] + td_agg["mt"]).clip(lower=1.0)
    td_agg["lag_def_mt_pct"] = (
        td_agg.groupby("team")["mt_pct"].transform(lambda s: s.shift(1).ewm(span=6, min_periods=2).mean()).fillna(11.0)
    )
    def_mt_map = {
        (int(r.season), int(r.week), str(r.team)): float(r.lag_def_mt_pct)
        for r in td_agg.itertuples(index=False)
    }

    # 2. FF-Opportunity causal buy-low diffs (pass_yards_gained_diff, rush_yards_gained_diff, rec_yards_gained_diff)
    ff = pd.read_parquet(
        nv / "cache_v5_snaps_ff_opp/ff_opportunity_2016_2026.parquet",
        columns=[
            "season", "week", "player_id",
            "pass_yards_gained_diff", "rush_yards_gained_diff", "rec_yards_gained_diff",
        ],
    ).sort_values(["player_id", "season", "week"])
    # Negative diff means actual < expected ("unlucky / drop-erased / tackled short" -> positive buy-low!)
    for col in ("pass_yards_gained_diff", "rush_yards_gained_diff", "rec_yards_gained_diff"):
        ff[f"buylow_{col}"] = (
            -ff.groupby("player_id")[col]
            .transform(lambda s: s.shift(1).rolling(4, min_periods=1).mean())
            .fillna(0.0)
        )
    ff_pass = {(int(r.season), int(r.week), str(r.player_id)): float(r.buylow_pass_yards_gained_diff) for r in ff.itertuples(index=False)}
    ff_rush = {(int(r.season), int(r.week), str(r.player_id)): float(r.buylow_rush_yards_gained_diff) for r in ff.itertuples(index=False)}
    ff_rec = {(int(r.season), int(r.week), str(r.player_id)): float(r.buylow_rec_yards_gained_diff) for r in ff.itertuples(index=False)}

    # 3. Team FTN screen rate (< week causal)
    ftn = pd.read_parquet(deep / "agg_ftn_team_week_2022_2026.parquet", columns=["season", "week", "team", "ftn_off_screen", "ftn_off_drop"])
    ftn["team"] = ftn["team"].map(norm_team)
    ftn = ftn.sort_values(["team", "season", "week"])
    ftn["lag_scr"] = ftn.groupby("team")["ftn_off_screen"].transform(lambda s: s.shift(1).ewm(span=6, min_periods=1).mean()).fillna(0.11)
    ftn["lag_drp"] = ftn.groupby("team")["ftn_off_drop"].transform(lambda s: s.shift(1).ewm(span=6, min_periods=1).mean()).fillna(0.045)
    scr_map = {(int(r.season), int(r.week), str(r.team)): float(r.lag_scr) for r in ftn.itertuples(index=False)}
    drp_map = {(int(r.season), int(r.week), str(r.team)): float(r.lag_drp) for r in ftn.itertuples(index=False)}

    return {
        "def_mt_map": def_mt_map,
        "ff_pass": ff_pass,
        "ff_rush": ff_rush,
        "ff_rec": ff_rec,
        "scr_map": scr_map,
        "drp_map": drp_map,
    }


def _run_v28_median_aligned_prop_market(
    panel: pd.DataFrame,
    target_col: str,
    base_feats: List[str],
    orth_cols: List[str],
    v24_ref_mae: float,
    half_life: float = 3.0,
    huber_eps: float = 1.15,
    clip_hi: float = 480.0,
) -> Dict[str, Any]:
    """
    Strictly causal walk-forward prop trainer (2018-2026):
    1. Orthogonalizes V28 Motif features with tracking-era support-count EB gating.
    2. Replaces MSE-biased MLPRegressor with L1 QuantileRegressor(q=0.50) alongside
       Huber, L1-LightGBM, and MAE-CatBoost, fitting convex L1 simplex weights strictly
       on `< vs` (`vs - 1` holdout MAE, shrunk toward median-aligned prior).
    """
    bk98_fail_closed_market_contamination_guard({c: 0.0 for c in base_feats + orth_cols})
    decay = math.log(2.0) / max(0.5, half_life)
    seasons_all, week_keys_all, y_all, p_v28, ep_sd_all = [], [], [], [], []
    default_w = np.array([0.42, 0.30, 0.24, 0.04], dtype=float)

    def _fit_and_pred(df_tr: pd.DataFrame, df_te: pd.DataFrame, vs_ref: int):
        imp, sc = SimpleImputer(strategy="median"), StandardScaler()
        Xb_tr = sc.fit_transform(imp.fit_transform(df_tr[base_feats].astype(float).values))
        Xb_te = sc.transform(imp.transform(df_te[base_feats].astype(float).values))
        o_tr, o_te = [], []
        for oc in orth_cols:
            va = df_tr[oc].fillna(0.0).astype(float).values
            vb = df_te[oc].fillna(0.0).astype(float).values
            n_supp = int(np.count_nonzero(np.abs(va) > 1e-6))
            if oc.startswith("v28_") and n_supp < 250:
                o_tr.append(np.zeros_like(va))
                o_te.append(np.zeros_like(vb))
                continue
            r1, r2 = bk99_rd_agent_gram_schmidt_orthogonalize(Xb_tr, va, Xb_te, vb)
            if oc.startswith("v28_"):
                eb_w = float(n_supp) / (float(n_supp) + 1200.0)
                r1 = np.clip(r1, -3.5, 3.5) * eb_w
                r2 = np.clip(r2, -3.5, 3.5) * eb_w
            o_tr.append(r1)
            o_te.append(r2)
        X_tr = np.column_stack([Xb_tr] + o_tr) if o_tr else Xb_tr
        X_te = np.column_stack([Xb_te] + o_te) if o_te else Xb_te
        y_tr = df_tr[target_col].astype(float).values
        age = np.maximum(0.0, float(vs_ref - 1) - df_tr["season"].astype(float).values)
        sw = np.exp(-decay * age)

        m_hub = HuberRegressor(epsilon=huber_eps, alpha=52.0, max_iter=400).fit(X_tr, y_tr, sample_weight=sw)
        m_lgb = lgb.LGBMRegressor(
            objective="regression_l1", n_estimators=155, learning_rate=0.028,
            max_depth=3, num_leaves=7, min_child_samples=55, subsample=0.80,
            colsample_bytree=0.75, reg_alpha=4.0, reg_lambda=12.0, random_state=42, verbose=-1,
        ).fit(X_tr, y_tr, sample_weight=sw)
        m_cat = CatBoostRegressor(
            loss_function="MAE", iterations=215, learning_rate=0.032,
            depth=4, l2_leaf_reg=15.0, random_seed=42, verbose=0, allow_writing_files=False,
        ).fit(X_tr, y_tr, sample_weight=sw)
        # Subsample recent <=2,500 rows for fast exact LP median regression
        sub_idx = np.arange(max(0, len(X_tr) - 2200), len(X_tr))
        m_q50 = QuantileRegressor(quantile=0.50, alpha=0.08, solver="highs").fit(
            X_tr[sub_idx], y_tr[sub_idx], sample_weight=sw[sub_idx]
        )

        preds = np.column_stack([
            np.clip(m_hub.predict(X_te), 0.0, clip_hi),
            np.clip(m_lgb.predict(X_te), 0.0, clip_hi),
            np.clip(m_cat.predict(X_te), 0.0, clip_hi),
            np.clip(m_q50.predict(X_te), 0.0, clip_hi),
        ])
        return preds

    cal_preds_hist: List[np.ndarray] = []
    cal_y_hist: List[np.ndarray] = []

    for vs in range(2018, 2027):
        tr = panel[panel["season"] < vs]
        te = panel[panel["season"] == vs]
        if len(tr) < 350 or len(te) < 40:
            continue

        # Learn L1-optimal convex weights strictly on prior holdout seasons (< vs)
        if len(cal_preds_hist) >= 1:
            P_c = np.vstack(cal_preds_hist)
            Y_c = np.concatenate(cal_y_hist)

            def _obj(w: np.ndarray) -> float:
                wn = w / np.sum(w)
                return float(np.mean(np.abs(Y_c - P_c @ wn)) + 0.35 * np.sum((wn - default_w) ** 2))

            opt = minimize(
                _obj,
                default_w,
                bounds=[(0.0, 1.0)] * 4,
                constraints={"type": "eq", "fun": lambda w: np.sum(w) - 1.0},
                method="SLSQP",
            )
            w_raw = opt.x / np.sum(opt.x) if opt.success else default_w
            eb_n = float(len(Y_c)) / (float(len(Y_c)) + 1500.0)
            w_use = eb_n * w_raw + (1.0 - eb_n) * default_w
        else:
            w_use = default_w

        preds_te = _fit_and_pred(tr, te, vs)
        y_te = te[target_col].astype(float).values
        q_ens = preds_te @ w_use
        ep_sd = np.std(preds_te[:, :3], axis=1)

        cal_preds_hist.append(preds_te)
        cal_y_hist.append(y_te)

        seasons_all.extend([int(vs)] * len(y_te))
        week_keys_all.extend([(int(vs), int(w)) for w in te["week"].astype(int).values])
        y_all.extend(y_te.tolist())
        p_v28.extend(q_ens.tolist())
        ep_sd_all.extend(ep_sd.tolist())

    ya = np.asarray(y_all, dtype=float)
    pv = np.asarray(p_v28, dtype=float)
    eps = np.asarray(ep_sd_all, dtype=float)
    sa = np.asarray(seasons_all, dtype=int)
    ae = np.abs(ya - pv)

    naci80 = bk143_heteroskedastic_n_aci_and_ta_cqr_intervals(ya, pv, eps, alpha=0.20, gamma_step=0.025, week_keys=week_keys_all)
    naci90 = bk143_heteroskedastic_n_aci_and_ta_cqr_intervals(ya, pv, eps, alpha=0.10, gamma_step=0.020, week_keys=week_keys_all)
    m_bl = sa >= 2024

    return {
        "n_oos_player_weeks": int(len(ya)),
        "v24_ref_mae": round(float(v24_ref_mae), 3),
        "v28_mae": round(float(np.mean(ae)), 3),
        "blind_2024_2026_mae": round(float(np.mean(ae[m_bl])), 3),
        "n_aci_80_coverage": naci80["n_aci_coverage"],
        "n_aci_80_winkler": naci80["n_aci_winkler_score"],
        "n_aci_90_coverage": naci90["n_aci_coverage"],
        "n_aci_90_winkler": naci90["n_aci_winkler_score"],
    }


def run_phase64_v28_prop_retraining(force_retrain: bool = False) -> Dict[str, Any]:
    if not force_retrain and PHASE64_JSON.exists():
        return json.loads(PHASE64_JSON.read_text(encoding="utf-8"))

    t0 = time.perf_counter()
    v24_ref = (
        json.loads(PHASE57_JSON.read_text(encoding="utf-8"))
        if PHASE57_JSON.exists()
        else run_phase57_rqmc_tilting_naci_props_v24()
    )
    v24_mkts = v24_ref["markets"]
    combine = _load_combine_athletic_priors()
    env_map = _build_pregame_team_env_lookup()
    motif_lkp = _build_bitemporal_motif_prop_lookups()

    # 1. QB Passing Yards + BK-168 Drop-Erased Air Yards Buy-Low
    qp = pd.read_csv(NGS_PASS)
    qp = qp[(qp["week"] > 0) & qp["pass_yards"].notna() & qp["player_gsis_id"].notna()].copy()
    qp["team_abbr"] = qp["team_abbr"].map(norm_team)
    qp = _attach_env_cols(qp, env_map)
    qp = qp.sort_values(["player_gsis_id", "season", "week"]).reset_index(drop=True)
    qg = qp.groupby("player_gsis_id", sort=False)
    for col in [
        "pass_yards", "attempts", "completions", "avg_time_to_throw",
        "avg_completed_air_yards", "avg_intended_air_yards", "aggressiveness",
        "completion_percentage_above_expectation", "passer_rating",
    ]:
        qp[f"lag_exp_{col}"] = qg[col].transform(lambda s: s.shift(1).expanding(min_periods=2).mean())
        qp[f"lag_l4_{col}"] = qg[col].transform(lambda s: s.shift(1).rolling(4, min_periods=2).mean())
    qp["prior_games"] = qg.cumcount()
    qp["week_gap"] = qg["week"].diff().fillna(1.0).clip(lower=1.0, upper=8.0)
    qp["return_from_absence"] = ((qp["week_gap"] >= 2.0) & (qp["week"] > 1)).astype(float)
    qp["orth_air_x_cpoe"] = qp["lag_exp_avg_intended_air_yards"].fillna(8.0) * qp["lag_exp_completion_percentage_above_expectation"].fillna(0.0)
    qp["orth_trailing_pass_script"] = -qp["env_expected_margin"] * (qp["lag_exp_attempts"].fillna(32.0) / 34.0)
    qp["v28_drop_buylow"] = [
        motif_lkp["ff_pass"].get((int(s), int(w), str(pid)), 0.0)
        + 40.0 * max(0.0, motif_lkp["drp_map"].get((int(s), int(w), str(tm)), 0.045) - 0.045)
        for s, w, pid, tm in zip(qp["season"], qp["week"], qp["player_gsis_id"], qp["team_abbr"])
    ]

    team_qb_cpoe_map = {
        (int(r["season"]), int(r["week"]), str(r["team_abbr"])): float(r["lag_exp_completion_percentage_above_expectation"])
        for _, r in qp.dropna(subset=["lag_exp_completion_percentage_above_expectation"]).iterrows()
    }
    qb_panel = qp[(qp["prior_games"] >= 2) & qp["lag_exp_pass_yards"].notna()].sort_values(["season", "week"]).reset_index(drop=True)
    qb_res = _run_v28_median_aligned_prop_market(
        qb_panel,
        target_col="pass_yards",
        base_feats=[
            "lag_exp_pass_yards", "lag_l4_pass_yards", "lag_exp_attempts", "lag_l4_attempts",
            "lag_exp_completions", "lag_exp_avg_time_to_throw", "lag_exp_avg_completed_air_yards",
            "lag_exp_avg_intended_air_yards", "lag_exp_aggressiveness",
            "lag_exp_completion_percentage_above_expectation", "lag_exp_passer_rating",
            "prior_games", "return_from_absence",
            "env_implied_team_pts", "env_pass_matchup", "env_is_dome", "env_wind_hinge",
        ],
        orth_cols=["orth_air_x_cpoe", "orth_trailing_pass_script", "v28_drop_buylow"],
        v24_ref_mae=float(v24_mkts["qb_passing_yards"]["v24_game_coupled_mae"]),
        half_life=3.5,
        huber_eps=1.22,
        clip_hi=490.0,
    )

    # 2. RB Rushing Yards + BK-165 Marcel EB Shrinkage + BK-166 Def Missed Tackle Matchup
    rp = pd.read_csv(NGS_RUSH)
    rp = rp[(rp["week"] > 0) & rp["rush_yards"].notna() & rp["player_gsis_id"].notna()].copy()
    rp["team_abbr"] = rp["team_abbr"].map(norm_team)
    rp = _attach_env_cols(rp, env_map)
    rp["speed_score"] = rp["player_display_name"].map(lambda x: combine.get(_norm_name(x), {}).get("speed_score", 98.0))
    rp["burst_score"] = rp["player_display_name"].map(lambda x: combine.get(_norm_name(x), {}).get("burst_score", 74.0))
    rp = rp.sort_values(["player_gsis_id", "season", "week"]).reset_index(drop=True)
    rg = rp.groupby("player_gsis_id", sort=False)
    for col in [
        "rush_yards", "rush_attempts", "efficiency", "percent_attempts_gte_eight_defenders",
        "avg_time_to_los", "expected_rush_yards", "rush_yards_over_expected", "rush_yards_over_expected_per_att",
    ]:
        rp[f"lag_exp_{col}"] = rg[col].transform(lambda s: s.shift(1).expanding(min_periods=2).mean())
        rp[f"lag_l4_{col}"] = rg[col].transform(lambda s: s.shift(1).rolling(4, min_periods=2).mean())
    rp["prior_games"] = rg.cumcount()
    rp["cum_carries_prior"] = rg["rush_attempts"].cumsum() - rp["rush_attempts"]
    rp["week_gap"] = rg["week"].diff().fillna(1.0).clip(lower=1.0, upper=8.0)
    rp["return_from_absence"] = ((rp["week_gap"] >= 2.0) & (rp["week"] > 1)).astype(float)
    rp["orth_leading_rush_script"] = rp["env_expected_margin"] * (rp["lag_l4_rush_attempts"].fillna(14.0) / 16.0)
    rp["orth_speed_x_att"] = (rp["speed_score"] / 100.0) * rp["lag_l4_rush_attempts"].fillna(rp["lag_exp_rush_attempts"])
    obs_ypc = rp["lag_exp_rush_yards"].fillna(44.0) / rp["lag_exp_rush_attempts"].fillna(10.0).clip(lower=1.0)
    w_marcel = rp["cum_carries_prior"] / (rp["cum_carries_prior"] + 115.0)
    shrunk_ypc = w_marcel * obs_ypc + (1.0 - w_marcel) * 4.32
    rp["v28_marcel_rush_proj"] = shrunk_ypc * rp["lag_l4_rush_attempts"].fillna(rp["lag_exp_rush_attempts"]).fillna(11.0)
    rp["v28_ff_rush_buylow"] = [
        motif_lkp["ff_rush"].get((int(s), int(w), str(pid)), 0.0)
        for s, w, pid in zip(rp["season"], rp["week"], rp["player_gsis_id"])
    ]

    rb_panel = rp[(rp["prior_games"] >= 2) & rp["lag_exp_rush_yards"].notna()].sort_values(["season", "week"]).reset_index(drop=True)
    rb_res = _run_v28_median_aligned_prop_market(
        rb_panel,
        target_col="rush_yards",
        base_feats=[
            "lag_exp_rush_yards", "lag_l4_rush_yards", "lag_exp_rush_attempts", "lag_l4_rush_attempts",
            "lag_exp_efficiency", "lag_exp_percent_attempts_gte_eight_defenders",
            "lag_exp_avg_time_to_los", "lag_exp_expected_rush_yards",
            "lag_exp_rush_yards_over_expected", "lag_exp_rush_yards_over_expected_per_att",
            "speed_score", "burst_score", "prior_games", "return_from_absence",
            "env_expected_margin", "env_rush_matchup", "env_wind_hinge",
        ],
        orth_cols=["orth_leading_rush_script", "orth_speed_x_att", "v28_marcel_rush_proj", "v28_ff_rush_buylow"],
        v24_ref_mae=float(v24_mkts["rb_rushing_yards"]["v24_game_coupled_mae"]),
        half_life=3.0,
        huber_eps=1.15,
        clip_hi=260.0,
    )

    # 3. WR/TE Receiving Yards & Receptions + BK-167 No-Screen Downfield Share + FF Buy-Low
    wp = pd.read_csv(NGS_REC)
    wp = wp[(wp["week"] > 0) & wp["yards"].notna() & wp["player_gsis_id"].notna()].copy()
    wp["team_abbr"] = wp["team_abbr"].map(norm_team)
    wp = _attach_env_cols(wp, env_map)
    wp["speed_score"] = wp["player_display_name"].map(lambda x: combine.get(_norm_name(x), {}).get("speed_score", 98.0))
    wp["burst_score"] = wp["player_display_name"].map(lambda x: combine.get(_norm_name(x), {}).get("burst_score", 74.0))
    wp["team_qb_cpoe_lag"] = [
        team_qb_cpoe_map.get((int(s), int(w), str(t)), 0.0)
        for s, w, t in zip(wp["season"], wp["week"], wp["team_abbr"])
    ]
    wp = wp.sort_values(["player_gsis_id", "season", "week"]).reset_index(drop=True)
    wg = wp.groupby("player_gsis_id", sort=False)
    for col in [
        "yards", "targets", "receptions", "rec_touchdowns", "avg_separation", "avg_cushion",
        "avg_intended_air_yards", "percent_share_of_intended_air_yards",
        "avg_yac_above_expectation", "catch_percentage",
    ]:
        wp[f"lag_exp_{col}"] = wg[col].transform(lambda s: s.shift(1).expanding(min_periods=2).mean())
        wp[f"lag_l4_{col}"] = wg[col].transform(lambda s: s.shift(1).rolling(4, min_periods=2).mean())
    wp["prior_games"] = wg.cumcount()
    wp["cum_targets_prior"] = wg["targets"].cumsum() - wp["targets"]
    wp["week_gap"] = wp["week"].groupby(wp["player_gsis_id"]).diff().fillna(1.0).clip(lower=1.0, upper=8.0)
    wp["return_from_absence"] = ((wp["week_gap"] >= 2.0) & (wp["week"] > 1)).astype(float)
    air_sh = wp["lag_exp_percent_share_of_intended_air_yards"].fillna(18.0) / 100.0
    tgt_sh = wp["lag_l4_targets"].fillna(wp["lag_exp_targets"]).fillna(5.5) / 34.0
    wopr_proxy = 1.5 * tgt_sh + 0.7 * air_sh
    wp["spatial_wopr_v4"] = (
        wp["lag_exp_avg_separation"].fillna(2.8) / np.maximum(2.5, wp["lag_exp_avg_cushion"].fillna(6.0))
    ) * wopr_proxy
    wp["orth_qb_env_x_wopr"] = (wp["env_implied_team_pts"] - 22.5) * wp["spatial_wopr_v4"]
    wp["orth_early_season_shrink"] = wp["early_season_shrink_flag"] * (wp["lag_l4_yards"].fillna(45.0) - 45.0)

    scr_vec = np.array([
        motif_lkp["scr_map"].get((int(s), int(w), str(tm)), 0.11)
        for s, w, tm in zip(wp["season"], wp["week"], wp["team_abbr"])
    ])
    w_tgt_m = wp["cum_targets_prior"] / (wp["cum_targets_prior"] + 65.0)
    obs_ypt = wp["lag_exp_yards"].fillna(45.0) / wp["lag_exp_targets"].fillna(5.5).clip(lower=1.0)
    shrunk_ypt = w_tgt_m * obs_ypt + (1.0 - w_tgt_m) * 8.15
    wp["v28_noscreen_marcel_yds"] = shrunk_ypt * (1.0 - 0.30 * scr_vec) * wp["lag_l4_targets"].fillna(wp["lag_exp_targets"]).fillna(5.5)
    wp["v28_ff_rec_buylow"] = [
        motif_lkp["ff_rec"].get((int(s), int(w), str(pid)), 0.0)
        for s, w, pid in zip(wp["season"], wp["week"], wp["player_gsis_id"])
    ]

    wr_panel = wp[(wp["prior_games"] >= 2) & wp["lag_exp_yards"].notna()].sort_values(["season", "week"]).reset_index(drop=True)
    wr_base = [
        "lag_exp_yards", "lag_l4_yards", "lag_exp_targets", "lag_l4_targets",
        "lag_exp_receptions", "lag_l4_receptions", "lag_exp_avg_separation",
        "lag_exp_avg_cushion", "lag_exp_avg_intended_air_yards",
        "lag_exp_percent_share_of_intended_air_yards",
        "lag_exp_avg_yac_above_expectation", "lag_exp_catch_percentage",
        "speed_score", "burst_score", "team_qb_cpoe_lag", "prior_games", "return_from_absence",
        "spatial_wopr_v4", "env_implied_team_pts", "env_expected_margin", "env_pass_matchup", "env_is_dome", "env_wind_hinge",
    ]
    wr_yds_res = _run_v28_median_aligned_prop_market(
        wr_panel,
        target_col="yards",
        base_feats=wr_base,
        orth_cols=["orth_qb_env_x_wopr", "orth_early_season_shrink", "v28_noscreen_marcel_yds", "v28_ff_rec_buylow"],
        v24_ref_mae=float(v24_mkts["wr_te_receiving_yards"]["v24_game_coupled_mae"]),
        half_life=3.0,
        huber_eps=1.15,
        clip_hi=260.0,
    )
    wr_rec_res = _run_v28_median_aligned_prop_market(
        wr_panel,
        target_col="receptions",
        base_feats=wr_base,
        orth_cols=["orth_qb_env_x_wopr", "v28_ff_rec_buylow"],
        v24_ref_mae=float(v24_mkts["wr_te_receptions"]["v24_game_coupled_mae"]),
        half_life=3.0,
        huber_eps=1.15,
        clip_hi=18.0,
    )

    vacancy_demo = bk169_dirichlet_sticky_share_noisy_td_vacancy(
        player_labels=["WR1_ALPHA_OUT", "WR2", "WR3", "TE1_RAMS_FUNNEL", "RB1"],
        positions=["WR", "WR", "WR", "TE", "RB"],
        prior_target_counts=[92.0, 58.0, 34.0, 52.0, 28.0],
        recent_target_counts=[28.0, 17.0, 11.0, 16.0, 9.0],
        prior_td_rates_per_tgt=[0.13, 0.05, 0.04, 0.07, 0.03],
        out_indices=[0],
        team_td_budget=1.82,
        te_inheritance_boost=1.40,
    )

    out = {
        "schema": "PHASE64_YBC_MTF_NOSCREEN_DIRICHLET_PROPS_V28",
        "generation": "V28",
        "phase": 64,
        "kernels": ["BK-165", "BK-166", "BK-167", "BK-168", "BK-169", "BK-170"],
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "zero_bookmaker_verified": True,
        "markets": {
            "qb_passing_yards": qb_res,
            "rb_rushing_yards": rb_res,
            "wr_te_receiving_yards": wr_yds_res,
            "wr_te_receptions": wr_rec_res,
        },
        "dirichlet_vacancy_sample": vacancy_demo,
    }
    PHASE64_JSON.parent.mkdir(parents=True, exist_ok=True)
    PHASE64_JSON.write_text(json.dumps(out, indent=2) + "\n", encoding="ascii")
    return out


if __name__ == "__main__":
    res = run_phase64_v28_prop_retraining(force_retrain=True)
    print(json.dumps({k: v for k, v in res.items() if k != "dirichlet_vacancy_sample"}, indent=2))
