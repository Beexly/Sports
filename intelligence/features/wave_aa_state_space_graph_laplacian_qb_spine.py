"""Wave AA State-Space, Graph-Laplacian Effective Resistance & Decomposed QB-EPA Causal Spine (1999-2026).

Constructs strictly pre-game causal features across all 7,548 NFL games (1999-2026, REG+POST)
with ZERO market-line leakage and ZERO lookahead:
- State-Space Ratings: FiveThirtyEight MOV Elo (`elo_diff`), Bayesian TrueSkill (`ts_diff`)
  & MacKay Evidence-Moderated TrueSkill (`mackay_mod_ts`), 1D Team Kalman Filter (`kalman_margin`),
  causal EWMA momentum (`mom_diff`), dynamic HFA (`eff_hfa`), and Pythagorean expectation (`pyth_diff`).
- Spectral Graph Ratings: Exponentially-decayed Graph Laplacian `L = D - W` rating difference
  (`lap_diff`) and Graph Effective Resistance `r_eff = (e_h - e_a)^T L^+ (e_h - e_a)`.
- Decomposed Starting-QB EPA/Play & QBR Suite (`espn_qbr` 2006-2026):
  `qb_epa_diff`, `qb_pass_epa_diff`, `qb_rush_epa_diff`, `qb_sack_epa_diff`, `qb_qbr_diff`,
  and `qb_backup_shock_diff`.
- Raw RD-Agent Interaction: `rd_roster_qb_synergy_raw = (elo_diff / 5.5) * (qb_epa_diff / 0.042)`.

Strict 7-bit ASCII, zero market lines in feature lists.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from intelligence.audit.multi_season_walkforward_harness import norm_player, norm_team

REPO_ROOT = Path(__file__).resolve().parents[2]

OMEGA_V3_BASE_12_FEATURES: tuple[str, ...] = (
    "elo_diff",
    "ts_diff",
    "kalman_margin",
    "mom_diff",
    "lap_diff",
    "r_eff",
    "mackay_mod_ts",
    "qb_epa_diff",
    "qb_pass_epa_diff",
    "qb_rush_epa_diff",
    "qb_sack_epa_diff",
    "qb_qbr_diff",
)

OMEGA_V2_BASELINE_15_FEATURES: tuple[str, ...] = OMEGA_V3_BASE_12_FEATURES + (
    "eff_hfa",
    "qb_backup_shock_diff",
    "pyth_diff",
)


def compute_causal_graph_laplacian_and_resistance(
    games_df: pd.DataFrame,
    half_life_weeks: float = 18.0,
    window_weeks: int = 36,
    ridge_reg: float = 0.35,
) -> pd.DataFrame:
    """Weekly strictly causal Graph Laplacian ratings (`lap_diff`) & Effective Resistance (`r_eff`)."""
    cols = ["lap_diff", "r_eff"]
    if games_df.empty:
        return pd.DataFrame(columns=cols)

    df = games_df.sort_values(["season", "week", "gameday", "game_id"]).reset_index(drop=True)
    hm_col = "home_n" if "home_n" in df.columns else "home_team"
    aw_col = "away_n" if "away_n" in df.columns else "away_team"

    teams = sorted(set(df[hm_col].map(norm_team)).union(set(df[aw_col].map(norm_team))))
    t_idx = {t: i for i, t in enumerate(teams)}
    n_t = len(teams)
    lam_decay = math.log(2.0) / max(1.0, float(half_life_weeks))

    settled_edges: list[tuple[int, int, int, float]] = []
    out_rows: list[dict[str, float]] = []
    eye_reg = float(ridge_reg) * np.eye(n_t, dtype=np.float64)

    for (szn, wk), wk_df in df.groupby(["season", "week"], sort=True):
        cur_t = int(szn) * 25 + int(wk)
        recent = [e for e in settled_edges if 0 < (cur_t - e[0]) <= int(window_weeks)]
        settled_edges = recent

        if len(recent) >= 8:
            W = np.zeros((n_t, n_t), dtype=np.float64)
            b = np.zeros(n_t, dtype=np.float64)
            for gt, hi, ai, mar in recent:
                dt = max(1, cur_t - gt)
                wt = math.exp(-lam_decay * dt)
                W[hi, ai] += wt
                W[ai, hi] += wt
                b[hi] += wt * mar
                b[ai] -= wt * mar
            deg = np.sum(W, axis=1)
            L = np.diag(deg) - W + eye_reg
            L_pinv = np.linalg.inv(L)
            r_lap = L_pinv @ b
        else:
            L_pinv = np.eye(n_t, dtype=np.float64) * 0.14
            r_lap = np.zeros(n_t, dtype=np.float64)

        for row in wk_df.itertuples():
            hm = norm_team(getattr(row, hm_col))
            aw = norm_team(getattr(row, aw_col))
            hi, ai = t_idx[hm], t_idx[aw]
            r_eff = float(L_pinv[hi, hi] + L_pinv[ai, ai] - 2.0 * L_pinv[hi, ai])
            out_rows.append(
                {
                    "idx": int(row.Index),
                    "lap_diff": float(np.clip(r_lap[hi] - r_lap[ai], -24.0, 24.0)),
                    "r_eff": float(np.clip(r_eff, 0.04, 0.50)),
                }
            )
            hs = getattr(row, "home_score", np.nan)
            aws = getattr(row, "away_score", np.nan)
            if pd.notna(hs) and pd.notna(aws):
                mar = float(np.clip(float(hs) - float(aws), -28.0, 28.0))
                settled_edges.append((cur_t, hi, ai, mar))

    return pd.DataFrame(out_rows).sort_values("idx").drop(columns=["idx"]).reset_index(drop=True)


def _load_merged_schedules(repo_root: Path) -> pd.DataFrame:
    csv_p = repo_root / "data" / "nflverse" / "schedules_2026.csv"
    wh_p = repo_root / "data" / "nflverse" / "pbp" / "warehouse_2016_2026" / "schedules_master.parquet"
    if not csv_p.is_file() and not wh_p.is_file():
        return pd.DataFrame()

    df = pd.read_csv(csv_p, low_memory=False) if csv_p.is_file() else pd.read_parquet(wh_p)
    if wh_p.is_file() and csv_p.is_file():
        wh = pd.read_parquet(wh_p)
        wh_idx = wh.drop_duplicates("game_id").set_index("game_id")
        for col in ("home_score", "away_score", "overtime", "home_qb_name", "away_qb_name"):
            if col in wh_idx.columns:
                mapped = df["game_id"].map(wh_idx[col])
                if col in df.columns:
                    df[col] = df[col].combine_first(mapped)
                else:
                    df[col] = mapped

    df["season"] = pd.to_numeric(df["season"], errors="coerce")
    df["week"] = pd.to_numeric(df["week"], errors="coerce")
    df = df.dropna(subset=["season", "week", "home_team", "away_team"]).copy()
    df["season"] = df["season"].astype(int)
    df["week"] = df["week"].astype(int)
    df["gameday"] = df.get("gameday", pd.Series("", index=df.index)).fillna("").astype(str)
    for qb_col in ("home_qb_name", "away_qb_name"):
        df[qb_col] = df[qb_col].fillna("").astype(str) if qb_col in df.columns else ""
    df["home_n"] = df["home_team"].fillna("").astype(str).map(norm_team)
    df["away_n"] = df["away_team"].fillna("").astype(str).map(norm_team)
    df["home_score"] = pd.to_numeric(df.get("home_score"), errors="coerce")
    df["away_score"] = pd.to_numeric(df.get("away_score"), errors="coerce")
    df["is_settled"] = (df["home_score"].notna() & df["away_score"].notna()).astype(int)
    df["margin"] = df["home_score"] - df["away_score"]
    df["home_win"] = np.where(
        df["is_settled"] == 1,
        np.where(df["margin"].abs() > 1e-6, (df["margin"] > 0.0).astype(float), np.nan),
        np.nan,
    )
    df = df.sort_values(["season", "week", "gameday", "game_id"]).reset_index(drop=True)
    return df


def build_1999_2026_omega_state_space_spine(repo_root: Path = REPO_ROOT) -> pd.DataFrame:
    """Build strictly causal 1999-2026 state-space, Graph Laplacian & decomposed QB-EPA spine."""
    df = _load_merged_schedules(Path(repo_root))
    if df.empty:
        return df

    # Pre-index weekly QBR decomposed stats (2006-2026) chronologically by (season, week)
    qbr_p = Path(repo_root) / "data" / "nflverse" / "espn_qbr_week_through_2026_w10.parquet"
    qbr_by_sw_player: dict[tuple[int, int, str], dict[str, float]] = {}
    qbr_by_sw_team: dict[tuple[int, int, str], dict[str, float]] = {}
    if qbr_p.is_file():
        qbr = pd.read_parquet(qbr_p)
        qbr["season"] = pd.to_numeric(qbr["season"], errors="coerce")
        qbr["game_week"] = pd.to_numeric(qbr.get("game_week"), errors="coerce")
        qbr = qbr.dropna(subset=["season", "game_week"]).copy()
        qbr["szn"] = qbr["season"].astype(int)
        qbr["wk"] = qbr["game_week"].astype(int)
        qbr["nk"] = qbr["name_display"].fillna("").astype(str).map(norm_player)
        qbr["tm"] = qbr["team_abb"].fillna("").astype(str).map(norm_team)
        plays = pd.to_numeric(qbr.get("qb_plays"), errors="coerce").fillna(25.0).clip(lower=1.0)
        qbr["epa_play"] = pd.to_numeric(qbr.get("epa_total"), errors="coerce").fillna(0.0) / plays
        qbr["pass_play"] = pd.to_numeric(qbr.get("pass"), errors="coerce").fillna(0.0) / plays
        qbr["rush_play"] = pd.to_numeric(qbr.get("run"), errors="coerce").fillna(0.0) / plays
        qbr["sack_play"] = pd.to_numeric(qbr.get("sack"), errors="coerce").fillna(0.0) / plays
        qbr["qbr_z"] = (pd.to_numeric(qbr.get("qbr_total"), errors="coerce").fillna(50.0) - 50.0) / 15.0

        # Keep primary starter (most qb_plays) per team-week for clean fallback
        qbr = qbr.sort_values(["szn", "wk", "qb_plays"], ascending=[True, True, False])
        for r in qbr[["szn", "wk", "nk", "tm", "epa_play", "pass_play", "rush_play", "sack_play", "qbr_z"]].itertuples(index=False):
            rec = {
                "epa": float(r.epa_play),
                "pass": float(r.pass_play),
                "rush": float(r.rush_play),
                "sack": float(r.sack_play),
                "qbr": float(r.qbr_z),
            }
            qbr_by_sw_player[(int(r.szn), int(r.wk), str(r.nk))] = rec
            if (int(r.szn), int(r.wk), str(r.tm)) not in qbr_by_sw_team:
                qbr_by_sw_team[(int(r.szn), int(r.wk), str(r.tm))] = rec

    # Sequential team state across 1999-2026
    elo_state: dict[str, float] = {}
    ts_state: dict[str, list[float]] = {}      # [mu, sigma]
    kal_state: dict[str, list[float]] = {}     # [x, P]
    mom_state: dict[str, float] = {}
    pyth_state: dict[str, list[float]] = {}    # [pf, pa]
    hfa_ewm: float = 2.30

    # Sequential causal QB state across 2006-2026
    qb_ewm_state: dict[str, dict[str, float]] = {}
    prev_tm_qb: dict[str, str] = {}
    prev_tm_qb_epa: dict[str, float] = {}

    feat_records: list[dict[str, float]] = []
    last_season: int | None = None
    beta_ts = 13.5

    for (szn, wk), wk_df in df.groupby(["season", "week"], sort=True):
        szn_i, wk_i = int(szn), int(wk)
        if last_season is not None and szn_i > last_season:
            for tm in elo_state:
                elo_state[tm] = (2.0 / 3.0) * elo_state[tm] + (1.0 / 3.0) * 1505.0
            for tm in ts_state:
                ts_state[tm][0] *= 0.68
                ts_state[tm][1] = min(8.33, math.hypot(ts_state[tm][1], 2.8))
            for tm in kal_state:
                kal_state[tm][0] *= 0.65
                kal_state[tm][1] = min(45.0, kal_state[tm][1] + 12.0)
            for tm in mom_state:
                mom_state[tm] *= 0.45
            for tm in pyth_state:
                pyth_state[tm][0] = 0.35 * pyth_state[tm][0] + 0.65 * 210.0
                pyth_state[tm][1] = 0.35 * pyth_state[tm][1] + 0.65 * 210.0
        last_season = szn_i

        pending_team_updates: list[tuple[str, str, float, float, float, bool]] = []
        pending_qb_updates: list[tuple[str, str, dict[str, float]]] = []

        for r in wk_df.itertuples():
            hm, aw = str(r.home_n), str(r.away_n)
            is_neutral = str(getattr(r, "location", "") or "").strip().lower() == "neutral"
            game_hfa = 0.0 if is_neutral else hfa_ewm

            eh = elo_state.setdefault(hm, 1505.0)
            ea = elo_state.setdefault(aw, 1505.0)
            elo_diff = (eh - ea + game_hfa * 20.8) / 25.0

            tsh = ts_state.setdefault(hm, [0.0, 8.33])
            tsa = ts_state.setdefault(aw, [0.0, 8.33])
            ts_diff = (tsh[0] - tsa[0]) + game_hfa
            unc_scale = math.sqrt(1.0 + (math.pi / 8.0) * (tsh[1] ** 2 + tsa[1] ** 2) / (beta_ts ** 2))
            mackay_mod_ts = ts_diff / unc_scale

            kh = kal_state.setdefault(hm, [0.0, 25.0])
            ka = kal_state.setdefault(aw, [0.0, 25.0])
            kalman_margin = (kh[0] - ka[0]) + game_hfa

            mh = mom_state.setdefault(hm, 0.0)
            ma = mom_state.setdefault(aw, 0.0)
            mom_diff = mh - ma

            ph = pyth_state.setdefault(hm, [210.0, 210.0])
            pa = pyth_state.setdefault(aw, [210.0, 210.0])
            pyth_h = (ph[0] ** 2.37) / max(1e-6, (ph[0] ** 2.37 + ph[1] ** 2.37))
            pyth_a = (pa[0] ** 2.37) / max(1e-6, (pa[0] ** 2.37 + pa[1] ** 2.37))
            pyth_diff = pyth_h - pyth_a

            hm_qb_raw = getattr(r, "home_qb_name", "")
            aw_qb_raw = getattr(r, "away_qb_name", "")
            hm_qb = norm_player("" if pd.isna(hm_qb_raw) else str(hm_qb_raw))
            aw_qb = norm_player("" if pd.isna(aw_qb_raw) else str(aw_qb_raw))
            qh = qb_ewm_state.get(hm_qb, {"epa": 0.0, "pass": 0.0, "rush": 0.0, "sack": 0.0, "qbr": 0.0})
            qa = qb_ewm_state.get(aw_qb, {"epa": 0.0, "pass": 0.0, "rush": 0.0, "sack": 0.0, "qbr": 0.0})

            hm_sw = 1.0 if (hm in prev_tm_qb and hm_qb and prev_tm_qb[hm] != hm_qb) else 0.0
            aw_sw = 1.0 if (aw in prev_tm_qb and aw_qb and prev_tm_qb[aw] != aw_qb) else 0.0
            hm_shock = (qh["epa"] - prev_tm_qb_epa.get(hm, qh["epa"])) if hm_sw > 0.0 else 0.0
            aw_shock = (qa["epa"] - prev_tm_qb_epa.get(aw, qa["epa"])) if aw_sw > 0.0 else 0.0

            qb_epa_d = qh["epa"] - qa["epa"]
            feat_records.append(
                {
                    "idx": int(r.Index),
                    "elo_diff": float(elo_diff),
                    "ts_diff": float(ts_diff),
                    "kalman_margin": float(kalman_margin),
                    "mom_diff": float(mom_diff),
                    "mackay_mod_ts": float(mackay_mod_ts),
                    "qb_epa_diff": float(qb_epa_d),
                    "qb_pass_epa_diff": float(qh["pass"] - qa["pass"]),
                    "qb_rush_epa_diff": float(qh["rush"] - qa["rush"]),
                    "qb_sack_epa_diff": float(qh["sack"] - qa["sack"]),
                    "qb_qbr_diff": float(qh["qbr"] - qa["qbr"]),
                    "eff_hfa": float(game_hfa),
                    "qb_backup_shock_diff": float(hm_shock - aw_shock),
                    "pyth_diff": float(pyth_diff),
                    "rd_roster_qb_synergy_raw": float((elo_diff / 5.5) * (qb_epa_d / 0.042)),
                }
            )

            hs, aws = getattr(r, "home_score", np.nan), getattr(r, "away_score", np.nan)
            if pd.notna(hs) and pd.notna(aws):
                pending_team_updates.append((hm, aw, float(hs), float(aws), game_hfa, is_neutral))
            if hm_qb:
                obs_h = qbr_by_sw_player.get((szn_i, wk_i, hm_qb)) or qbr_by_sw_team.get((szn_i, wk_i, hm))
                if obs_h is not None:
                    pending_qb_updates.append((hm, hm_qb, obs_h))
            if aw_qb:
                obs_a = qbr_by_sw_player.get((szn_i, wk_i, aw_qb)) or qbr_by_sw_team.get((szn_i, wk_i, aw))
                if obs_a is not None:
                    pending_qb_updates.append((aw, aw_qb, obs_a))

        # Strictly post-game updates AFTER predicting entire week
        for hm, aw, hs, aws, g_hfa, is_neutral in pending_team_updates:
            mar = hs - aws
            clipped_m = float(np.clip(mar, -28.0, 28.0))
            if not is_neutral:
                hfa_ewm = float(np.clip(0.992 * hfa_ewm + 0.008 * clipped_m, 1.0, 3.2))

            # Elo update (FiveThirtyEight MOV)
            eh, ea = elo_state[hm], elo_state[aw]
            elo_gap = (eh + (0.0 if is_neutral else 48.0)) - ea
            p_elo = 1.0 / (1.0 + 10.0 ** (-elo_gap / 400.0))
            res_h = 0.5 if abs(mar) < 1e-6 else (1.0 if mar > 0.0 else 0.0)
            winner_elo_diff = elo_gap if mar >= 0.0 else -elo_gap
            mult = math.log(abs(mar) + 1.0) * (2.2 / (max(0.001, winner_elo_diff * 0.001 + 2.2)))
            shift_elo = 20.0 * mult * (res_h - p_elo)
            elo_state[hm] += shift_elo
            elo_state[aw] -= shift_elo

            # TrueSkill approximation update
            tsh, tsa = ts_state[hm], ts_state[aw]
            c2 = 2.0 * (beta_ts ** 2) + tsh[1] ** 2 + tsa[1] ** 2 + 1e-6
            pred_ts = (tsh[0] - tsa[0]) + g_hfa
            err_ts = float(np.clip(mar - pred_ts, -24.0, 24.0))
            tsh[0] += (tsh[1] ** 2 / c2) * err_ts * 1.4
            tsa[0] -= (tsa[1] ** 2 / c2) * err_ts * 1.4
            tsh[1] = max(2.2, tsh[1] * math.sqrt(max(0.5, 1.0 - (tsh[1] ** 2 / c2) * 0.25)))
            tsa[1] = max(2.2, tsa[1] * math.sqrt(max(0.5, 1.0 - (tsa[1] ** 2 / c2) * 0.25)))

            # 1D Kalman update
            kh, ka = kal_state[hm], kal_state[aw]
            pred_kal = (kh[0] - ka[0]) + g_hfa
            p_h_pred = kh[1] + 3.2
            p_a_pred = ka[1] + 3.2
            s_kal = p_h_pred + p_a_pred + 169.0
            err_kal = float(np.clip(mar - pred_kal, -24.0, 24.0))
            k_h = p_h_pred / s_kal
            k_a = p_a_pred / s_kal
            kh[0] += k_h * err_kal
            ka[0] -= k_a * err_kal
            kh[1] = max(4.0, (1.0 - k_h) * p_h_pred)
            ka[1] = max(4.0, (1.0 - k_a) * p_a_pred)

            # Momentum & Pythagorean points
            mom_state[hm] = (2.0 / 3.0) * mom_state[hm] + (1.0 / 3.0) * clipped_m
            mom_state[aw] = (2.0 / 3.0) * mom_state[aw] - (1.0 / 3.0) * clipped_m
            pyth_state[hm][0] += float(np.clip(hs, 0.0, 56.0))
            pyth_state[hm][1] += float(np.clip(aws, 0.0, 56.0))
            pyth_state[aw][0] += float(np.clip(aws, 0.0, 56.0))
            pyth_state[aw][1] += float(np.clip(hs, 0.0, 56.0))

        for tm, qb_nm, obs in pending_qb_updates:
            st = qb_ewm_state.setdefault(qb_nm, {"epa": 0.0, "pass": 0.0, "rush": 0.0, "sack": 0.0, "qbr": 0.0})
            for k in ("epa", "pass", "rush", "sack", "qbr"):
                st[k] = 0.85 * st[k] + 0.15 * float(obs[k])
            prev_tm_qb[tm] = qb_nm
            prev_tm_qb_epa[tm] = st["epa"]

    feat_df = pd.DataFrame(feat_records).sort_values("idx").drop(columns=["idx"]).reset_index(drop=True)
    lap_df = compute_causal_graph_laplacian_and_resistance(df)

    base_keep = [
        "game_id", "season", "week", "game_type", "gameday", "home_n", "away_n",
        "home_score", "away_score", "is_settled", "margin", "home_win",
    ]
    out = pd.concat([df[base_keep], feat_df, lap_df], axis=1)
    return out.reset_index(drop=True)


__all__ = [
    "OMEGA_V3_BASE_12_FEATURES",
    "OMEGA_V2_BASELINE_15_FEATURES",
    "compute_causal_graph_laplacian_and_resistance",
    "build_1999_2026_omega_state_space_spine",
]
