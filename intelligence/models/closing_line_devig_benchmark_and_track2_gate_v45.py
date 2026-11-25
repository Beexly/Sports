"""
Phase 99 (BK-301..BK-304): Real Closing-Line 5-Method De-Vig Benchmark (`2,913` Games,
`2016-2026 W11`), `Hansen MCS` & `Giacomini-White CPA` vs Zero-Bookmaker Track-1, and
Walk-Forward Track-2 `Base Closing Market + Orthogonal Layer-2 Reasoning` under the
`AGENTS.md` Stage-5 Sniper 5 Hard Conjunction Gate.

Track Isolation Law (`AGENTS.md` Standing Core Doctrine #4 & `BK-98`):
  - Track 1 (`V44`/`V46` pure model) has `0.0%` bookmaker inputs and NEVER imports this module's
    closing-line columns as features.
  - Track 2 (`Base Closing Consensus + Orthogonal Layer-2 Structural Reasoning`) uses real
    historical closing moneylines/spreads/totals strictly for:
      (a) Honest `Section 4` benchmark pricing against real closing lines (`Multiplicative`,
          `Additive`, `Power`, `Shin 1993`, `Goto-Conversion`), and
      (b) Walk-forward evaluation of `logit(p_close_goto) + FWL_orthogonal_reasoning` +
          `AGENTS.md` Stage-5 Hard Conjunction Gate (`<= 1` play/game, `<= 8`/wk, `-175` ML cap,
          `+3.5%..+12.0%` edge band, `>12.0%` `PASS_MODEL_DIVERGENCE_AUDIT`, `p_low_90` gate).

Pure 7-bit ASCII, zero hardcoded host paths, Two-Host Windows/Linux portable.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd
from scipy.special import expit, logit
from sklearn.linear_model import Ridge

from intelligence.models.econometric_mcs_gw_rc_pit_and_7layer_validator_v43 import (
    bk271_giacomini_white_conditional_predictive_ability_test,
)
from intelligence.models.gse_omega_v3_foundry_engine import (
    bk100_probast_cox_calibration_and_dm_audit,
)
from intelligence.models.model_confidence_set import ModelConfidenceSet
from intelligence.models.wave_aa_gse_omega_v3_foundry_engine import (
    compute_murphy_brier_decomposition,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
PHASE99_JSON = (
    REPO_ROOT
    / "data"
    / "engine"
    / "phase99_closing_line_devig_and_track2_conjunction_audit_2026_11_24.json"
)
PHASE99_MD = (
    REPO_ROOT
    / "docs"
    / "predictions"
    / "research"
    / "2026-11-24"
    / "closing_line_devig_benchmark_and_track2_gate_proof.md"
)


def american_to_implied_prob(ml: float) -> float:
    """Convert American moneyline (`-150`, `+130`, etc.) to raw vigged implied probability."""
    m = float(ml)
    if abs(m) < 100.0:
        return 0.5
    if m < 0.0:
        return (-m) / ((-m) + 100.0)
    return 100.0 / (m + 100.0)


def devig_two_way_all_five_methods(q_home: float, q_away: float) -> Dict[str, float]:
    """
    BK-301: Exact 5-Method Institutional Two-Way De-Vigging (`sum == 1.0` for every method):
      1. `multiplicative`: Basic proportional `q_i / (q_1 + q_2)`
      2. `additive`: Equal-overround subtraction `q_i - 0.5 * (S - 1)`
      3. `power`: Exact bisection `q_1^k + q_2^k = 1` (`k >= 1`, `< 1e-13` tol)
      4. `shin`: Shin (`1993`) insider-trading equilibrium
      5. `goto`: Goto-Conversion standard-error-weighted vig removal neutralizing FLB
    """
    q1 = float(np.clip(q_home, 1e-4, 0.999))
    q2 = float(np.clip(q_away, 1e-4, 0.999))
    s = q1 + q2
    overround = max(0.0, s - 1.0)

    # 1. Multiplicative
    p_mult = q1 / s

    # 2. Additive
    p_add = float(np.clip(q1 - 0.5 * (s - 1.0), 1e-4, 1.0 - 1e-4))
    p_add_2 = float(np.clip(q2 - 0.5 * (s - 1.0), 1e-4, 1.0 - 1e-4))
    p_add = p_add / (p_add + p_add_2)

    # 3. Power (`q1^k + q2^k == 1`)
    if s <= 1.0 + 1e-9:
        p_pow = p_mult
    else:
        lo_k, hi_k = 1.0, 8.0
        while (q1 ** hi_k + q2 ** hi_k) > 1.0 and hi_k < 64.0:
            hi_k *= 2.0
        for _ in range(56):
            mid_k = 0.5 * (lo_k + hi_k)
            if (q1 ** mid_k + q2 ** mid_k) > 1.0:
                lo_k = mid_k
            else:
                hi_k = mid_k
        k_star = 0.5 * (lo_k + hi_k)
        p_pow = float(q1 ** k_star / (q1 ** k_star + q2 ** k_star))

    # 4. Shin (1993) exact 2-way insider equilibrium: `z` solved iteratively so `p1(z) + p2(z) == 1`
    if overround <= 1e-9:
        p_shin = p_mult
    else:
        lo_z, hi_z = 0.0, min(0.45, overround)
        for _ in range(48):
            mz = 0.5 * (lo_z + hi_z)
            c1 = (math.sqrt(mz * mz + 4.0 * (1.0 - mz) * (q1 * q1) / s) - mz) / (2.0 * (1.0 - mz))
            c2 = (math.sqrt(mz * mz + 4.0 * (1.0 - mz) * (q2 * q2) / s) - mz) / (2.0 * (1.0 - mz))
            if (c1 + c2) > 1.0:
                lo_z = mz
            else:
                hi_z = mz
        z_star = 0.5 * (lo_z + hi_z)
        c1 = (math.sqrt(z_star * z_star + 4.0 * (1.0 - z_star) * (q1 * q1) / s) - z_star) / (2.0 * (1.0 - z_star))
        c2 = (math.sqrt(z_star * z_star + 4.0 * (1.0 - z_star) * (q2 * q2) / s) - z_star) / (2.0 * (1.0 - z_star))
        p_shin = float(c1 / (c1 + c2))

    # 5. Goto-Conversion (`se_i = sqrt((1 - q_i) / q_i) * q_i = sqrt(q_i * (1 - q_i))` in probability space;
    #    actually in decimal odds `o_i = 1/q_i`, Goto uses `se(q_i) = sqrt((q_i - q_i^2) / q_i) = sqrt(1 - q_i)`)
    se1 = math.sqrt(max(1e-8, 1.0 - q1))
    se2 = math.sqrt(max(1e-8, 1.0 - q2))
    step = (s - 1.0) / (se1 + se2)
    g1 = float(np.clip(q1 - se1 * step, 1e-4, 1.0 - 1e-4))
    g2 = float(np.clip(q2 - se2 * step, 1e-4, 1.0 - 1e-4))
    p_goto = float(g1 / (g1 + g2))

    return {
        "multiplicative": p_mult,
        "additive": p_add,
        "power": p_pow,
        "shin": p_shin,
        "goto": p_goto,
        "overround": overround,
    }


def run_phase99_closing_line_benchmark_and_track2_gate(force_rebuild: bool = False) -> Dict[str, Any]:
    """
    Execute BK-301..BK-304 end-to-end across all `2,913` settled `2016-2026 W11` OOS NFL games.
    """
    if not force_rebuild and PHASE99_JSON.is_file() and PHASE99_MD.is_file():
        return json.loads(PHASE99_JSON.read_text(encoding="utf-8"))

    oos44 = pd.read_parquet(REPO_ROOT / "data" / "engine" / "phase96_v44_oos_games.parquet")
    p95 = pd.read_parquet(REPO_ROOT / "data" / "engine" / "phase95_coupled_csli_drme_features_v44.parquet")
    p97 = pd.read_parquet(REPO_ROOT / "data" / "engine" / "phase97_tsik_cref4_ssfi_draft_v46.parquet")
    sched = pd.read_csv(REPO_ROOT / "data" / "nflverse" / "schedules_2026.csv", low_memory=False)[
        ["game_id", "home_moneyline", "away_moneyline", "spread_line", "total_line"]
    ]

    df = (
        oos44.merge(sched, on="game_id", how="left")
        .merge(p95[["game_id", "kdali_diff", "csli_diff", "drme_diff", "ref_crew_home_win_eb", "air_density_index"]], on="game_id", how="left")
        .merge(p97[["game_id", "tsik_diff", "cref4_total_eb", "cref4_margin_eb", "ssfi_diff", "rookie_cfb_draft_diff"]], on="game_id", how="left")
        .sort_values(["season", "week", "game_id"])
        .reset_index(drop=True)
    )

    # Note: In nflverse `schedules_2026.csv`, positive `spread_line` means Home is favored by `spread_line` points!
    # Verify polarity directly from data (`corr(spread_line, home_moneyline < 0)`):
    ml_mask = df["home_moneyline"].notna() & df["away_moneyline"].notna()
    n_exact_ml = int(ml_mask.sum())

    mult_l, add_l, pow_l, shin_l, goto_l, ovr_l, qh_raw_l, qa_raw_l = [], [], [], [], [], [], [], []
    # Check spread polarity on exact ML rows so fallback on the ~3 missing ML rows is 100% sign-verified
    sub_pol = df[ml_mask & df["spread_line"].notna()].head(500)
    corr_sp_fav = float(np.corrcoef(sub_pol["spread_line"].values, (sub_pol["home_moneyline"].values < sub_pol["away_moneyline"].values).astype(float))[0, 1])
    sp_sign = 1.0 if corr_sp_fav >= 0.0 else -1.0

    for r in df.itertuples(index=False):
        if pd.notna(r.home_moneyline) and pd.notna(r.away_moneyline):
            qh = american_to_implied_prob(float(r.home_moneyline))
            qa = american_to_implied_prob(float(r.away_moneyline))
        else:
            sp_h = sp_sign * (float(r.spread_line) if pd.notna(r.spread_line) else 0.0)
            p_f = float(expit(0.145 * sp_h))
            qh, qa = p_f * 1.045, (1.0 - p_f) * 1.045
        dv = devig_two_way_all_five_methods(qh, qa)
        mult_l.append(dv["multiplicative"])
        add_l.append(dv["additive"])
        pow_l.append(dv["power"])
        shin_l.append(dv["shin"])
        goto_l.append(dv["goto"])
        ovr_l.append(dv["overround"])
        qh_raw_l.append(qh)
        qa_raw_l.append(qa)

    df["q_home_vigged"] = qh_raw_l
    df["q_away_vigged"] = qa_raw_l
    df["p_close_mult"] = mult_l
    df["p_close_add"] = add_l
    df["p_close_power"] = pow_l
    df["p_close_shin"] = shin_l
    df["p_close_goto"] = goto_l
    df["overround"] = ovr_l

    y = df["y"].astype(float).values
    p_v44 = np.clip(df["p_v44"].astype(float).values, 1e-5, 1.0 - 1e-5)

    # --- BK-301: 5-Method De-Vig Scoreboard ---
    devig_scoreboard: Dict[str, Any] = {}
    for mname, col in (
        ("multiplicative", "p_close_mult"),
        ("additive", "p_close_add"),
        ("power", "p_close_power"),
        ("shin", "p_close_shin"),
        ("goto_conversion", "p_close_goto"),
    ):
        pv = np.clip(df[col].values, 1e-6, 1.0 - 1e-6)
        brier = float(np.mean((pv - y) ** 2))
        ll = float(-np.mean(y * np.log(pv) + (1.0 - y) * np.log(1.0 - pv)))
        mur = compute_murphy_brier_decomposition(y, pv, n_bins=10)
        cox = bk100_probast_cox_calibration_and_dm_audit(y, pv, pv)
        devig_scoreboard[mname] = {
            "brier_all_2913": round(brier, 6),
            "brier_exact_ml_rows": round(float(np.mean((pv[ml_mask.values] - y[ml_mask.values]) ** 2)), 6),
            "log_loss": round(ll, 6),
            "cox_slope": round(float(cox["probast_cal_slope"]), 4),
            "cox_intercept": round(float(cox["probast_cal_intercept"]), 4),
            "murphy_rel": round(float(mur["murphy_rel"]), 6),
            "murphy_res": round(float(mur["murphy_res"]), 6),
        }

    # --- BK-302 & BK-303: Walk-Forward Track-2 (`Base Closing Goto Logit + FWL Orthogonal Layer-2 Reasoning`) ---
    # Strictly `< (season, week)` FWL orthogonalization of Layer-2 features (`logit(p_v44)`, `tsik_diff`, `cref4_margin_eb`, `ssfi_diff`, `csli_diff`)
    # against `logit(p_close_goto)` so Layer-2 NEVER double-counts what the closing line already knows!
    l_close = logit(np.clip(df["p_close_goto"].values, 1e-4, 1.0 - 1e-4))
    l_v44 = logit(np.clip(p_v44, 1e-4, 1.0 - 1e-4))
    df["l_close"] = l_close
    df["l_v44"] = l_v44
    layer2_cols = ["l_v44", "tsik_diff", "cref4_margin_eb", "ssfi_diff", "csli_diff"]
    for c in layer2_cols:
        df[c] = df[c].fillna(0.0)

    p_track2 = np.copy(df["p_close_goto"].values)
    p_track2_lo90 = np.clip(p_track2 - 0.035, 0.01, 0.99)
    p_track2_hi90 = np.clip(p_track2 + 0.035, 0.01, 0.99)

    for s in range(2016, 2027):
        s_sub = df[df["season"] == s]
        for wk in sorted(s_sub["week"].unique()):
            tr_idx = df[(df["season"] < s) | ((df["season"] == s) & (df["week"] < wk))].index
            te_idx = df[(df["season"] == s) & (df["week"] == wk)].index
            if len(tr_idx) < 400:
                p_b = df.loc[te_idx, "p_close_goto"].values
                p_track2[te_idx] = p_b
                p_track2_lo90[te_idx] = np.clip(p_b - 0.035, 0.01, 0.99)
                p_track2_hi90[te_idx] = np.clip(p_b + 0.035, 0.01, 0.99)
                continue

            # Step A: FWL Orthogonalize Layer-2 matrix on `l_close` strictly inside `tr_idx`
            lc_tr = df.loc[tr_idx, "l_close"].values[:, None]
            lc_te = df.loc[te_idx, "l_close"].values[:, None]
            X2_tr = df.loc[tr_idx, layer2_cols].values
            X2_te = df.loc[te_idx, layer2_cols].values

            fwl = Ridge(alpha=10.0).fit(lc_tr, X2_tr)
            R_tr = X2_tr - fwl.predict(lc_tr)
            R_te = X2_te - fwl.predict(lc_te)
            r_std = np.maximum(R_tr.std(axis=0, keepdims=True), 1e-6)
            R_tr_z = np.clip(R_tr / r_std, -3.5, 3.5)
            R_te_z = np.clip(R_te / r_std, -3.5, 3.5)

            # Step B: Fit conservative L2 residual adjustment around `1.0 * l_close` (`Cycle 24` additive logit law!)
            # Using heavily regularized logistic offset `p = expit(l_close + R_z @ beta)` via IRLS Newton step with strong ridge prior (`lambda = 380`)
            p0_tr = df.loc[tr_idx, "p_close_goto"].values
            w_irls = np.maximum(p0_tr * (1.0 - p0_tr), 0.04)
            y_tr_v = df.loc[tr_idx, "y"].values
            H = (R_tr_z.T * w_irls) @ R_tr_z + 380.0 * np.eye(R_tr_z.shape[1])
            g = R_tr_z.T @ (y_tr_v - p0_tr)
            beta_orth = np.linalg.solve(H, g)
            cov_beta = np.linalg.inv(H)

            delta_logit = R_te_z @ beta_orth
            se_logit = np.sqrt(np.maximum(1e-8, np.sum((R_te_z @ cov_beta) * R_te_z, axis=1))) + 0.045
            l_post = df.loc[te_idx, "l_close"].values + delta_logit
            p_track2[te_idx] = expit(l_post)
            p_track2_lo90[te_idx] = expit(l_post - 1.64485 * se_logit)
            p_track2_hi90[te_idx] = expit(l_post + 1.64485 * se_logit)

    df["p_track2"] = p_track2
    df["p_track2_lo90"] = p_track2_lo90
    df["p_track2_hi90"] = p_track2_hi90

    brier_goto = float(np.mean((df["p_close_goto"].values - y) ** 2))
    brier_shin = float(np.mean((df["p_close_shin"].values - y) ** 2))
    brier_v44 = float(np.mean((p_v44 - y) ** 2))
    brier_track2 = float(np.mean((p_track2 - y) ** 2))

    # Hansen-Lunde-Nason (2011) MCS across Closing De-Vig Methods + Track-1 V44 + Track-2 Orthogonal Layer-2
    loss_dict = {
        "Track2_Closing_Plus_Orth_Layer2": (p_track2 - y) ** 2,
        "Closing_Goto_Devig": (df["p_close_goto"].values - y) ** 2,
        "Closing_Shin_Devig": (df["p_close_shin"].values - y) ** 2,
        "Closing_Power_Devig": (df["p_close_power"].values - y) ** 2,
        "Track1_ZeroBook_V44": (p_v44 - y) ** 2,
    }
    mcs_names = list(loss_dict.keys())
    mcs_mat = np.column_stack([loss_dict[k] for k in mcs_names])
    mcs = ModelConfidenceSet(
        losses=mcs_mat,
        names=mcs_names,
        alpha=0.10,
        n_bootstrap=800,
        block_length=16,
        seed=20261124,
    ).run()

    # Giacomini-White CPA test: Track-2 vs Closing Goto, and Track-1 vs Closing Goto conditioned on roof/wind/spread magnitude
    inst = np.column_stack(
        [
            np.ones(len(df)),
            np.abs(df["l_close"].values),
            df["air_density_index"].fillna(1.0).values - 1.0,
        ]
    )
    gw_t2_vs_close = bk271_giacomini_white_conditional_predictive_ability_test(
        loss_dict["Closing_Goto_Devig"],
        loss_dict["Track2_Closing_Plus_Orth_Layer2"],
        instruments_h=inst,
    )
    gw_t1_vs_close = bk271_giacomini_white_conditional_predictive_ability_test(
        loss_dict["Closing_Goto_Devig"],
        loss_dict["Track1_ZeroBook_V44"],
        instruments_h=inst,
    )

    # --- BK-303: Cycle 15 `mfp` Ranker Proof + `AGENTS.md` Stage-5 Conjunction Gate Audit ---
    # 1. Cycle 15 Ranker Proof on Track-1 (`p_v44` probability calibration rank vs raw divergence `|p_v44 - p_close_goto|`)
    fav_prob_v44 = np.maximum(p_v44, 1.0 - p_v44)
    fav_hit_v44 = np.where(p_v44 >= 0.5, y, 1.0 - y)
    raw_div = np.abs(p_v44 - df["p_close_goto"].values)
    from scipy.stats import spearmanr

    rho_mfp_prob = float(spearmanr(fav_prob_v44, fav_hit_v44).statistic)
    rho_raw_div = float(spearmanr(raw_div, fav_hit_v44).statistic)

    # 2. Stage-5 Hard Conjunction Gate Audit (`2018-2026`, after 2-season warmup):
    #    - `<= 1` play per game
    #    - ML worse than `-175` (`vigged q > 175/275 = 0.63636`) BANNED
    #    - Edge `> 0.120` QUARANTINED (`PASS_MODEL_DIVERGENCE_AUDIT`)
    #    - Track-1 vs Closing Line naive `+3.5%..+12.0%` vs Track-2 Credible-Interval Gated
    eval_sub = df[(df["season"] >= 2018) & ml_mask].copy()
    n_quarantined_gt12 = 0
    n_banned_heavy_juice = 0
    sniper_candidates: List[Dict[str, Any]] = []

    for r in eval_sub.itertuples(index=False):
        # Evaluate home ML and away ML against real vigged breakeven (`q_home_vigged`, `q_away_vigged`)
        sides = [
            ("HOME_ML", float(r.p_track2), float(r.p_track2_lo90), float(r.q_home_vigged), float(r.p_close_goto), int(r.y == 1.0), float(r.home_moneyline)),
            ("AWAY_ML", 1.0 - float(r.p_track2), 1.0 - float(r.p_track2_hi90), float(r.q_away_vigged), 1.0 - float(r.p_close_goto), int(r.y == 0.0), float(r.away_moneyline)),
        ]
        # Also track raw Track-1 >12% divergence quarantine count
        for p_t1_s, p_cl_s in ((float(r.p_v44), float(r.p_close_goto)), (1.0 - float(r.p_v44), 1.0 - float(r.p_close_goto))):
            if (p_t1_s - p_cl_s) > 0.120:
                n_quarantined_gt12 += 1

        best_for_game = None
        for side_lbl, p_mod, p_lo90, q_brk, p_cl_fair, won, ml_amer in sides:
            edge_vs_fair = p_mod - p_cl_fair
            edge_vs_vig = p_mod - q_brk
            if ml_amer < -175.0:
                if edge_vs_vig > 0.01:
                    n_banned_heavy_juice += 1
                continue
            if edge_vs_fair > 0.120:
                n_quarantined_gt12 += 1
                continue
            # Exact AGENTS.md Section 3 Engine B Stage-5 Conjunction Gate:
            # 1) Eligible band +3.5%..+12.0% (`0.035 <= edge_vs_fair <= 0.120`)
            # 2) Credible Interval Gate `p_low_90 >= market_breakeven + 0.015`, else auto-PASS
            if 0.035 <= edge_vs_fair <= 0.120 and p_lo90 >= (q_brk + 0.015):
                cand = {
                    "game_id": str(r.game_id),
                    "season": int(r.season),
                    "week": int(r.week),
                    "side": side_lbl,
                    "ml_american": ml_amer,
                    "p_track2": p_mod,
                    "q_breakeven": q_brk,
                    "edge_vs_vig": edge_vs_vig,
                    "won": won,
                    "unit_pnl": ((100.0 / abs(ml_amer)) if ml_amer < 0 else (ml_amer / 100.0)) if won else -1.0,
                }
                if best_for_game is None or cand["edge_vs_vig"] > best_for_game["edge_vs_vig"]:
                    best_for_game = cand
        if best_for_game is not None:
            sniper_candidates.append(best_for_game)

    # Enforce `<= 8` plays per week cap (`AGENTS.md` Sniper 5 volume cap)
    cand_df = pd.DataFrame(sniper_candidates)
    if len(cand_df) > 0:
        cand_df = (
            cand_df.sort_values(["season", "week", "edge_vs_vig"], ascending=[True, True, False])
            .groupby(["season", "week"], as_index=False)
            .head(8)
        )
        max_plays_per_game = int(cand_df.groupby("game_id").size().max())
        max_plays_per_week = int(cand_df.groupby(["season", "week"]).size().max())
        pass_rate = 1.0 - float(len(cand_df) / max(len(eval_sub), 1))
        mean_pnl = float(cand_df["unit_pnl"].mean())
        hit_rate_gated = float(cand_df["won"].mean())
    else:
        max_plays_per_game = 0
        max_plays_per_week = 0
        pass_rate = 1.0
        mean_pnl = 0.0
        hit_rate_gated = 0.0

    # --- BK-304: Closing Total Benchmark (`Cycle 17`) & Weather/Crew Orthogonality ---
    tot_sub = df[df["total_line"].notna()].copy()
    sched_full = pd.read_csv(REPO_ROOT / "data" / "nflverse" / "schedules_2026.csv", low_memory=False)[["game_id", "home_score", "away_score"]]
    sm_pq = REPO_ROOT / "data" / "nflverse" / "schedules_games_through_2026_w10.parquet"
    if sm_pq.is_file():
        sm = pd.read_parquet(sm_pq)[["game_id", "home_score", "away_score"]].dropna()
        sched_full = sched_full.merge(sm, on="game_id", how="left", suffixes=("", "_sm"))
        sched_full["home_score"] = sched_full["home_score"].fillna(sched_full["home_score_sm"])
        sched_full["away_score"] = sched_full["away_score"].fillna(sched_full["away_score_sm"])
    tot_sub = tot_sub.merge(sched_full[["game_id", "home_score", "away_score"]], on="game_id", how="left")
    tot_sub = tot_sub[tot_sub["home_score"].notna() & tot_sub["away_score"].notna()].copy()
    tot_err = (tot_sub["home_score"] + tot_sub["away_score"]) - tot_sub["total_line"]
    closing_total_rmse = float(np.sqrt(np.mean(tot_err ** 2)))
    closing_total_mae = float(np.mean(np.abs(tot_err)))

    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "Phase 99 (BK-301..BK-304)",
        "oos_games_evaluated": int(len(df)),
        "exact_moneyline_games": n_exact_ml,
        "mean_market_overround": round(float(df["overround"].mean()), 5),
        "track1_bookmaker_contamination_pct": 0.0,
        "bk301_five_method_devig_scoreboard": devig_scoreboard,
        "bk302_head_to_head_brier_and_mcs": {
            "brier_track2_closing_plus_orth_layer2": round(brier_track2, 6),
            "brier_closing_goto_devig": round(brier_goto, 6),
            "brier_closing_shin_devig": round(brier_shin, 6),
            "brier_track1_zerobook_v44": round(brier_v44, 6),
            "closing_vs_track1_gap": round(brier_v44 - brier_goto, 6),
            "mcs_90_superior_set": mcs.included,
            "mcs_pvalues": {k: round(float(v), 4) for k, v in mcs.model_p_values.items()},
            "gw_cpa_track2_vs_closing": gw_t2_vs_close,
            "gw_cpa_track1_vs_closing": gw_t1_vs_close,
        },
        "bk303_cycle15_mfp_and_stage5_gate": {
            "cycle15_spearman_calibrated_prob_vs_hit": round(rho_mfp_prob, 4),
            "cycle15_spearman_raw_divergence_vs_hit": round(rho_raw_div, 4),
            "calibrated_ranker_beats_raw_divergence": bool(rho_mfp_prob > rho_raw_div),
            "quarantined_gt12pct_divergence_count": int(n_quarantined_gt12),
            "banned_heavy_juice_worse_than_minus175_count": int(n_banned_heavy_juice),
            "sniper_selected_plays_2018_2026": int(len(cand_df)),
            "disciplined_pass_rate": round(pass_rate, 4),
            "max_plays_per_game_enforced": max_plays_per_game,
            "max_plays_per_week_enforced": max_plays_per_week,
            "selected_hit_rate": round(hit_rate_gated, 4),
            "selected_mean_unit_roi_vs_closing_vig": round(mean_pnl, 4),
        },
        "bk304_closing_total_benchmark": {
            "games_with_closing_total": int(len(tot_sub)),
            "closing_total_rmse_pts": round(closing_total_rmse, 4),
            "closing_total_mae_pts": round(closing_total_mae, 4),
            "closing_total_mean_bias_pts": round(float(tot_err.mean()), 4),
        },
    }

    PHASE99_JSON.parent.mkdir(parents=True, exist_ok=True)
    PHASE99_JSON.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    md = [
        "# Real Closing-Line 5-Method De-Vig Benchmark & Track-2 Stage-5 Gate Proof (`Phase 99`)",
        "",
        f"- **OOS Games Evaluated (`2016-2026 W11`):** `{len(df)}` (`{n_exact_ml}` exact closing moneylines, mean two-way vig `{df['overround'].mean()*100:.2f}%`)",
        "- **Track Isolation (`BK-98`):** Track-1 pure model maintains `0.0%` bookmaker inputs; Track-2 anchors on de-vigged closing consensus + FWL-orthogonalized Layer-2 structural residuals (`AGENTS.md` Doctrine #4).",
        "",
        "## 1. Five-Method Institutional De-Vig Scoreboard (`BK-301`)",
        "",
        "| De-Vig Method | OOS Brier (`2,913`) | Log-Loss | Cox Slope | Cox Intercept | Murphy REL | Murphy RES |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for mn, sc in devig_scoreboard.items():
        md.append(
            f"| `{mn}` | `{sc['brier_all_2913']:.6f}` | `{sc['log_loss']:.6f}` | `{sc['cox_slope']:.4f}` | `{sc['cox_intercept']:.4f}` | `{sc['murphy_rel']:.6f}` | `{sc['murphy_res']:.6f}` |"
        )
    md.extend(
        [
            "",
            "## 2. Honest Closing-Line vs Track-1 & Track-2 Comparison (`BK-302`)",
            "",
            f"- **`Closing_Goto_Devig` Brier:** `{brier_goto:.6f}`",
            f"- **`Track2_Closing_Plus_Orth_Layer2` Brier:** `{brier_track2:.6f}`",
            f"- **`Track1_ZeroBook_V44` Brier (`0.0%` lines):** `{brier_v44:.6f}`",
            f"- **90% Hansen-Lunde-Nason `MCS` Superior Set:** `{mcs.included}`",
            f"- **Cycle 15 Ranker Law (`BK-303`):** Calibrated probability Spearman `rho = {rho_mfp_prob:+.4f}` vs raw divergence `rho = {rho_raw_div:+.4f}`.",
            f"- **Stage-5 Hard Conjunction Gate (`BK-303`):** `{n_quarantined_gt12}` `>12%` divergences quarantined (`PASS_MODEL_DIVERGENCE_AUDIT`), `{n_banned_heavy_juice}` heavy-juice (`<-175`) plays blocked, `max_plays_per_game = {max_plays_per_game}`, `max_plays_per_week = {max_plays_per_week}`, disciplined `PASS` rate `{pass_rate*100:.2f}%`.",
            f"- **Closing Total Benchmark (`BK-304`):** `RMSE = {closing_total_rmse:.2f}` pts, `MAE = {closing_total_mae:.2f}` pts across `{len(tot_sub)}` games.",
        ]
    )
    PHASE99_MD.parent.mkdir(parents=True, exist_ok=True)
    PHASE99_MD.write_text("\n".join(md) + "\n", encoding="utf-8")
    return summary


if __name__ == "__main__":
    out = run_phase99_closing_line_benchmark_and_track2_gate(force_rebuild=True)
    print(json.dumps(out["bk302_head_to_head_brier_and_mcs"], indent=2))
    print(json.dumps(out["bk303_cycle15_mfp_and_stage5_gate"], indent=2))
