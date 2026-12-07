"""PyG Heterogeneous Matchup & Opportunity Redistribution GNN (OOS-Gated Research).

Implements a strictly causal heterogeneous Graph Neural Network over NFL weekly
rosters, team offensive/defensive profiles, and game contexts using PyTorch
Geometric (`HeteroData`, `HeteroConv`, explicit `Linear(-1, ...)` residual/skip
projections per node type, and L2 weight decay).

This module stays quarantined at `PRODUCTION_WEIGHT = 0.0` (`OOS_GATE_REQUIRED = True`)
until a multi-seed walk-forward evaluation strictly outperforms the Empirical Bayes
shrinkage baseline across out-of-sample RMSE, Log-Loss, Brier Score, and CRPS via
`tests/verify_out_of_sample_calibration.py`.

Citations:
- Fey, M., & Lenssen, J. E. (2019). Fast Graph Representation Learning with PyTorch
  Geometric. arXiv:1903.02428. https://arxiv.org/abs/1903.02428
- Kassis, T., Agarwal, V., He, Y., Patel, D., & Brueckner, A. M. (2026). Scientific
  Agent Skills: A Library of Procedural Knowledge for Research Agents. arXiv:2609.00065.
  https://doi.org/10.48550/arXiv.2609.00065
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import math
from pathlib import Path
import re
from typing import Any, Mapping, Sequence

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch_geometric.data import HeteroData
from torch_geometric.nn import GATv2Conv, HeteroConv, Linear as PyGLinear, SAGEConv

from tests.verify_out_of_sample_calibration import (
    calculate_brier_score,
    calculate_crps_bernoulli,
    calculate_log_loss,
    calculate_rmse,
    run_historical_backtest_eval,
)

PRODUCTION_WEIGHT: float = 0.0
OOS_GATE_REQUIRED: bool = True

REPO_ROOT = Path(__file__).resolve().parents[2]

CITATIONS: dict[str, str] = {
    "pyg": (
        "Fey, M., & Lenssen, J. E. (2019). Fast Graph Representation Learning with "
        "PyTorch Geometric. arXiv:1903.02428. https://arxiv.org/abs/1903.02428"
    ),
    "scientific_agent_skills": (
        "Kassis, T., Agarwal, V., He, Y., Patel, D., & Brueckner, A. M. (2026). "
        "Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. "
        "arXiv:2609.00065. https://doi.org/10.48550/arXiv.2609.00065"
    ),
}

SKILL_POSITIONS: tuple[str, ...] = ("QB", "RB", "WR", "TE")
NODE_TYPES: tuple[str, ...] = ("player", "team", "game_context")
EDGE_TYPES: tuple[tuple[str, str, str], ...] = (
    ("player", "plays_for", "team"),
    ("team", "rev_plays_for", "player"),
    ("player", "faces_defense", "team"),
    ("team", "rev_faces_defense", "player"),
    ("player", "competes_with", "player"),
    ("team", "plays_in", "game_context"),
    ("game_context", "rev_plays_in", "team"),
    ("player", "in_game", "game_context"),
    ("game_context", "rev_in_game", "player"),
)

TEAM_ALIASES: dict[str, str] = {
    "LAR": "LA",
    "WSH": "WAS",
    "OAK": "LV",
    "SD": "LAC",
    "STL": "LA",
    "JAC": "JAX",
}

_NAME_SUFFIX_RE = re.compile(r"\b(jr|sr|ii|iii|iv|v)\b")
_NON_ALNUM_RE = re.compile(r"[^a-z0-9 ]+")


@dataclass(frozen=True)
class HeteroGNNConfig:
    """Hyperparameters and L2 weight decay configuration for HeteroMatchupRedistributionGNN."""

    hidden_channels: int = 32
    num_layers: int = 2
    dropout: float = 0.25
    lr: float = 3e-3
    weight_decay: float = 1e-3
    epochs: int = 24
    aggr: str = "mean"
    residual_clip: float = 12.0


def _norm_team(team: object) -> str:
    raw = str(team or "").strip().upper()
    return TEAM_ALIASES.get(raw, raw)


def _norm_player_name(name: object) -> str:
    s = str(name or "").strip().lower().replace(".", "").replace("'", "")
    s = _NON_ALNUM_RE.sub(" ", s)
    s = _NAME_SUFFIX_RE.sub(" ", s)
    return " ".join(s.split())


def _normal_cdf(x: float | np.ndarray) -> float | np.ndarray:
    if isinstance(x, np.ndarray):
        v_erf = np.vectorize(math.erf, otypes=[np.float64])
        return 0.5 * (1.0 + v_erf(x / math.sqrt(2.0)))
    return 0.5 * (1.0 + math.erf(float(x) / math.sqrt(2.0)))


def _parse_game_teams(game_id: object, fallback_team: str, fallback_opp: str) -> tuple[str, str]:
    parts = str(game_id or "").split("_")
    if len(parts) >= 4:
        return _norm_team(parts[2]), _norm_team(parts[3])
    pair = sorted((fallback_team, fallback_opp))
    return pair[0], pair[1]


def validate_causal_split(train_weeks: Sequence[int], eval_week: int) -> list[int]:
    """Enforce strictly causal temporal split (all train_weeks < eval_week)."""
    if not train_weeks:
        raise ValueError("Temporal split requires at least one training week strictly < eval_week")
    eval_w = int(eval_week)
    cleaned: list[int] = []
    for raw_w in train_weeks:
        w = int(raw_w)
        if w >= eval_w:
            raise ValueError(
                f"Temporal leakage detected: train week {w} >= eval_week {eval_w}; "
                "train_weeks must be strictly < eval_week"
            )
        cleaned.append(w)
    return sorted(set(cleaned))


def load_real_nflverse_player_week_frame(repo_root: Path | None = None) -> pd.DataFrame:
    """Load read-only 2026 nflverse player weekly stats merged with causal snap counts."""
    root = repo_root or REPO_ROOT
    stats_path = root / "data" / "nflverse" / "stats_player_week_2026.parquet"
    snaps_path = root / "data" / "nflverse" / "snap_counts_2026.parquet"
    if not stats_path.is_file():
        raise FileNotFoundError(f"Missing read-only parquet: {stats_path}")

    sp = pd.read_parquet(stats_path).copy()
    if "season_type" in sp.columns:
        sp = sp[sp["season_type"].astype(str).str.upper() == "REG"].copy()
    sp = sp[sp["position"].isin(SKILL_POSITIONS)].copy()
    sp["team"] = sp["team"].map(_norm_team)
    sp["opponent_team"] = sp["opponent_team"].map(_norm_team)
    sp["week"] = sp["week"].astype(int)
    sp["season"] = sp["season"].astype(int)
    sp["_norm_name"] = sp["player_display_name"].map(_norm_player_name)

    if snaps_path.is_file():
        sc = pd.read_parquet(
            snaps_path,
            columns=["game_id", "week", "player", "team", "offense_snaps", "offense_pct"],
        ).copy()
        sc["team"] = sc["team"].map(_norm_team)
        sc["week"] = sc["week"].astype(int)
        sc["_norm_name"] = sc["player"].map(_norm_player_name)
        sc = sc.sort_values(["game_id", "team", "_norm_name", "offense_pct"], ascending=[True, True, True, False])
        sc = sc.drop_duplicates(subset=["game_id", "team", "_norm_name"], keep="first")
        merged = sp.merge(
            sc[["game_id", "team", "_norm_name", "offense_snaps", "offense_pct"]],
            on=["game_id", "team", "_norm_name"],
            how="left",
        )
    else:
        merged = sp
        merged["offense_snaps"] = 0.0
        merged["offense_pct"] = 0.0

    for col in (
        "attempts",
        "passing_yards",
        "carries",
        "rushing_yards",
        "targets",
        "receptions",
        "receiving_yards",
        "target_share",
        "air_yards_share",
        "wopr",
        "fantasy_points_ppr",
        "offense_snaps",
        "offense_pct",
    ):
        if col not in merged.columns:
            merged[col] = 0.0
        merged[col] = pd.to_numeric(merged[col], errors="coerce").fillna(0.0)

    merged = merged.drop(columns=["_norm_name"], errors="ignore")
    return merged.sort_values(["season", "week", "game_id", "team", "player_id"]).reset_index(drop=True)


class EmpiricalBayesShrinkageBaseline:
    """Conjugate Normal-Normal Empirical Bayes shrinkage baseline fit strictly on train weeks."""

    def __init__(self, default_k0: float = 4.5, min_sigma: float = 2.5) -> None:
        self.default_k0 = float(default_k0)
        self.min_sigma = float(min_sigma)
        self.pos_means: dict[str, float] = {}
        self.pos_k0: dict[str, float] = {}
        self.pos_stds: dict[str, float] = {}
        self.global_mean: float = 0.0
        self.global_std: float = 6.0
        self.max_train_week: int = 0
        self.is_fitted: bool = False

    def fit(
        self,
        train_df: pd.DataFrame,
        target_col: str = "fantasy_points_ppr",
        eval_week: int | None = None,
    ) -> EmpiricalBayesShrinkageBaseline:
        if train_df.empty:
            raise ValueError("EmpiricalBayesShrinkageBaseline.fit requires non-empty train_df")
        max_w = int(train_df["week"].max())
        if eval_week is not None and max_w >= int(eval_week):
            raise ValueError(
                f"Temporal leakage detected in EB fit: max train week {max_w} >= eval_week {eval_week}"
            )
        self.max_train_week = max_w
        vals = pd.to_numeric(train_df[target_col], errors="coerce").fillna(0.0).to_numpy(dtype=np.float64)
        self.global_mean = float(np.mean(vals))
        self.global_std = max(self.min_sigma, float(np.std(vals)))

        self.pos_means = {}
        self.pos_k0 = {}
        self.pos_stds = {}

        # Estimate positional priors and causal leave-previous-weeks residual scale strictly inside train_df
        for pos in SKILL_POSITIONS:
            sub = train_df[train_df["position"] == pos].sort_values(["player_id", "week"])
            if sub.empty:
                self.pos_means[pos] = self.global_mean
                self.pos_k0[pos] = self.default_k0
                self.pos_stds[pos] = self.global_std
                continue

            p_vals = pd.to_numeric(sub[target_col], errors="coerce").fillna(0.0).to_numpy(dtype=np.float64)
            mu_pos = float(np.mean(p_vals))
            self.pos_means[pos] = mu_pos

            grp_means = sub.groupby("player_id")[target_col].mean().to_numpy(dtype=np.float64)
            grp_vars = sub.groupby("player_id")[target_col].var(ddof=1).dropna().to_numpy(dtype=np.float64)
            between_var = float(np.var(grp_means)) if len(grp_means) > 1 else 0.0
            within_var = float(np.mean(grp_vars)) if len(grp_vars) > 0 else float(np.var(p_vals))
            if between_var > 1e-6 and within_var > 1e-6:
                k_est = float(np.clip(within_var / between_var, 2.0, 14.0))
            else:
                k_est = self.default_k0
            self.pos_k0[pos] = k_est

            resids: list[float] = []
            for _, p_grp in sub.groupby("player_id"):
                ys = pd.to_numeric(p_grp[target_col], errors="coerce").fillna(0.0).to_numpy(dtype=np.float64)
                for idx in range(1, len(ys)):
                    obs_m = float(np.mean(ys[:idx]))
                    eb_hat = (idx / (idx + k_est)) * obs_m + (k_est / (idx + k_est)) * mu_pos
                    resids.append(float(ys[idx] - eb_hat))
            if len(resids) >= 8:
                sigma_pos = max(self.min_sigma, float(np.sqrt(np.mean(np.square(resids)))))
            else:
                sigma_pos = max(self.min_sigma, float(np.std(p_vals)) if len(p_vals) > 1 else self.global_std)
            self.pos_stds[pos] = sigma_pos

        self.is_fitted = True
        return self

    def predict_week(
        self,
        history_df: pd.DataFrame,
        week_df: pd.DataFrame,
        target_col: str = "fantasy_points_ppr",
    ) -> dict[str, np.ndarray]:
        if not self.is_fitted:
            raise RuntimeError("EmpiricalBayesShrinkageBaseline must be fitted before predict_week")
        if week_df.empty:
            return {
                "eb_pred": np.empty(0, dtype=np.float64),
                "line": np.empty(0, dtype=np.float64),
                "eb_prob_over": np.empty(0, dtype=np.float64),
                "prior_games": np.empty(0, dtype=np.int64),
            }
        min_eval_w = int(week_df["week"].min())
        if not history_df.empty and int(history_df["week"].max()) >= min_eval_w:
            raise ValueError(
                f"Temporal leakage detected: history_df max week {int(history_df['week'].max())} >= {min_eval_w}"
            )

        hist_map: dict[str, np.ndarray] = {}
        if not history_df.empty:
            h_sorted = history_df.sort_values(["player_id", "week"])
            for pid, grp in h_sorted.groupby("player_id"):
                hist_map[str(pid)] = pd.to_numeric(grp[target_col], errors="coerce").fillna(0.0).to_numpy(dtype=np.float64)

        n = len(week_df)
        eb_pred = np.zeros(n, dtype=np.float64)
        line_arr = np.zeros(n, dtype=np.float64)
        eb_prob = np.zeros(n, dtype=np.float64)
        prior_games = np.zeros(n, dtype=np.int64)

        for i, row in enumerate(week_df.itertuples(index=False)):
            pid = str(getattr(row, "player_id"))
            pos = str(getattr(row, "position"))
            mu_pos = self.pos_means.get(pos, self.global_mean)
            k0 = self.pos_k0.get(pos, self.default_k0)
            sigma = self.pos_stds.get(pos, self.global_std)
            vals = hist_map.get(pid)
            if vals is not None and len(vals) > 0:
                n_g = len(vals)
                obs_mean = float(np.mean(vals))
                pred_val = (n_g / (n_g + k0)) * obs_mean + (k0 / (n_g + k0)) * mu_pos
            else:
                n_g = 0
                obs_mean = mu_pos
                pred_val = mu_pos
            # Causal player-position benchmark line (matches verify_out_of_sample_calibration pattern)
            line_val = 0.5 * obs_mean + 0.5 * mu_pos
            prob = float(_normal_cdf((pred_val - line_val) / max(1e-6, sigma)))
            eb_pred[i] = pred_val
            line_arr[i] = line_val
            eb_prob[i] = float(np.clip(prob, 0.02, 0.98))
            prior_games[i] = n_g

        return {
            "eb_pred": eb_pred,
            "line": line_arr,
            "eb_prob_over": eb_prob,
            "prior_games": prior_games,
        }


class CausalHeteroFeatureScaler:
    """Per-node-type z-score scaler fit strictly on training graphs only."""

    def __init__(self) -> None:
        self.means: dict[str, torch.Tensor] = {}
        self.stds: dict[str, torch.Tensor] = {}
        self.is_fitted: bool = False

    def fit(self, train_graphs: Sequence[HeteroData]) -> CausalHeteroFeatureScaler:
        if not train_graphs:
            raise ValueError("CausalHeteroFeatureScaler.fit requires at least one training graph")
        self.means = {}
        self.stds = {}
        for nt in NODE_TYPES:
            mats = [g[nt].x.detach().cpu().float() for g in train_graphs if nt in g.node_types and g[nt].x.shape[0] > 0]
            if not mats:
                continue
            stacked = torch.cat(mats, dim=0)
            mean = stacked.mean(dim=0)
            std = stacked.std(dim=0, unbiased=False)
            std = torch.where(std > 1e-6, std, torch.ones_like(std))
            self.means[nt] = mean
            self.stds[nt] = std
        self.is_fitted = True
        return self

    def transform(self, graph: HeteroData) -> HeteroData:
        if not self.is_fitted:
            raise RuntimeError("CausalHeteroFeatureScaler must be fitted before transform")
        out = graph.clone()
        for nt in NODE_TYPES:
            if nt in out.node_types and nt in self.means and out[nt].x.shape[0] > 0:
                x = out[nt].x.float()
                mean = self.means[nt].to(x.device)
                std = self.stds[nt].to(x.device)
                out[nt].x = torch.clamp((x - mean) / std, -8.0, 8.0)
        return out


def _safe_mean(arr: Sequence[float] | np.ndarray, default: float = 0.0) -> float:
    if len(arr) == 0:
        return float(default)
    return float(np.mean(arr))


def _safe_std(arr: Sequence[float] | np.ndarray, default: float = 0.0) -> float:
    if len(arr) <= 1:
        return float(default)
    return float(np.std(arr))


def build_weekly_hetero_graph(
    history_df: pd.DataFrame,
    week_df: pd.DataFrame,
    *,
    eval_week: int,
    eb_baseline: EmpiricalBayesShrinkageBaseline | None = None,
    target_col: str = "fantasy_points_ppr",
) -> HeteroData:
    """Build a strictly causal PyG HeteroData snapshot for `eval_week`."""
    target_wk = int(eval_week)
    if week_df.empty:
        raise ValueError(f"Cannot build HeteroData for empty week_df at eval_week={target_wk}")
    week_vals = set(int(w) for w in week_df["week"].unique().tolist())
    if week_vals != {target_wk}:
        raise ValueError(f"week_df weeks {sorted(week_vals)} must match eval_week={target_wk}")
    if not history_df.empty and int(history_df["week"].max()) >= target_wk:
        raise ValueError(
            f"Temporal leakage detected: history_df contains week {int(history_df['week'].max())} >= {target_wk}"
        )

    wdf = week_df.copy()
    wdf["team"] = wdf["team"].map(_norm_team)
    wdf["opponent_team"] = wdf["opponent_team"].map(_norm_team)
    wdf = wdf.sort_values(["team", "position", "player_id"]).drop_duplicates(subset=["player_id"], keep="first").reset_index(drop=True)

    hdf = history_df.copy()
    if not hdf.empty:
        hdf["team"] = hdf["team"].map(_norm_team)
        hdf["opponent_team"] = hdf["opponent_team"].map(_norm_team)
        hdf = hdf.sort_values(["player_id", "week"]).reset_index(drop=True)

    eb_model = eb_baseline
    if eb_model is None:
        if hdf.empty:
            raise ValueError("eb_baseline is required when history_df is empty")
        eb_model = EmpiricalBayesShrinkageBaseline().fit(hdf, target_col=target_col, eval_week=target_wk)

    eb_out = eb_model.predict_week(hdf, wdf, target_col=target_col)

    # Pre-index strictly causal player histories (< eval_week)
    player_hist: dict[str, pd.DataFrame] = {}
    if not hdf.empty:
        for pid, grp in hdf.groupby("player_id"):
            player_hist[str(pid)] = grp.sort_values("week")

    # Compute causal vacated team usage strictly from recent prior weeks vs week_df active IDs
    active_by_team: dict[str, set[str]] = {}
    for row in wdf.itertuples(index=False):
        tm = str(getattr(row, "team"))
        active_by_team.setdefault(tm, set()).add(str(getattr(row, "player_id")))

    vacated_by_team: dict[str, tuple[float, float]] = {}
    if not hdf.empty:
        recent_h = hdf[hdf["week"] >= max(1, target_wk - 2)]
        for tm, active_pids in active_by_team.items():
            tm_recent = recent_h[recent_h["team"] == tm]
            if tm_recent.empty:
                vacated_by_team[tm] = (0.0, 0.0)
                continue
            vac_ppr = 0.0
            vac_tgts = 0.0
            for pid, p_grp in tm_recent.groupby("player_id"):
                if str(pid) not in active_pids:
                    vac_ppr += float(p_grp[target_col].mean())
                    vac_tgts += float(p_grp["targets"].mean())
            vacated_by_team[tm] = (vac_ppr, vac_tgts)

    # Build team-level causal offense & defense-allowed stats strictly from history_df (< eval_week)
    teams_list = sorted(set(wdf["team"].tolist()) | set(wdf["opponent_team"].tolist()))
    team_to_idx = {t: idx for idx, t in enumerate(teams_list)}

    global_team_off_ppr = float(hdf.groupby(["team", "week"])[target_col].sum().mean()) if not hdf.empty else 55.0
    global_def_pos = {
        pos: float(hdf[hdf["position"] == pos].groupby(["opponent_team", "week"])[target_col].sum().mean())
        if not hdf[hdf["position"] == pos].empty
        else eb_model.pos_means.get(pos, 10.0)
        for pos in SKILL_POSITIONS
    }

    team_feats = np.zeros((len(teams_list), 12), dtype=np.float32)
    team_feat_map: dict[str, np.ndarray] = {}
    for t_idx, tm in enumerate(teams_list):
        if hdf.empty:
            off_sub = pd.DataFrame()
            def_sub = pd.DataFrame()
        else:
            off_sub = hdf[hdf["team"] == tm]
            def_sub = hdf[hdf["opponent_team"] == tm]

        if not off_sub.empty:
            off_wk = off_sub.groupby("week")[
                [target_col, "attempts", "carries", "passing_yards", "rushing_yards"]
            ].sum()
            off_ppr_pg = float(off_wk[target_col].mean())
            off_att_pg = float(off_wk["attempts"].mean())
            off_car_pg = float(off_wk["carries"].mean())
            off_pyds_pg = float(off_wk["passing_yards"].mean())
            off_ryds_pg = float(off_wk["rushing_yards"].mean())
        else:
            off_ppr_pg, off_att_pg, off_car_pg, off_pyds_pg, off_ryds_pg = (
                global_team_off_ppr,
                32.0,
                25.0,
                220.0,
                110.0,
            )

        if not def_sub.empty:
            def_wk = def_sub.groupby("week")[target_col].sum()
            def_ppr_pg = float(def_wk.mean())
            def_pos_vals: list[float] = []
            for pos in SKILL_POSITIONS:
                pos_sub = def_sub[def_sub["position"] == pos]
                if not pos_sub.empty:
                    # Shrink opponent positional DvP toward league positional team-week mean
                    pos_wk = pos_sub.groupby("week")[target_col].sum()
                    n_dw = len(pos_wk)
                    mu_dp = global_def_pos[pos]
                    def_pos_vals.append((n_dw / (n_dw + 3.0)) * float(pos_wk.mean()) + (3.0 / (n_dw + 3.0)) * mu_dp)
                else:
                    def_pos_vals.append(global_def_pos[pos])
        else:
            def_ppr_pg = global_team_off_ppr
            def_pos_vals = [global_def_pos[pos] for pos in SKILL_POSITIONS]

        vac_ppr, vac_tgts = vacated_by_team.get(tm, (0.0, 0.0))
        vec = np.array(
            [
                off_ppr_pg,
                off_att_pg,
                off_car_pg,
                off_pyds_pg,
                off_ryds_pg,
                def_ppr_pg,
                def_pos_vals[0],
                def_pos_vals[1],
                def_pos_vals[2],
                def_pos_vals[3],
                vac_ppr,
                vac_tgts,
            ],
            dtype=np.float32,
        )
        team_feats[t_idx] = vec
        team_feat_map[tm] = vec

    # Build game_context nodes
    games_list = sorted(wdf["game_id"].astype(str).unique().tolist())
    game_to_idx = {g: idx for idx, g in enumerate(games_list)}
    game_feats = np.zeros((len(games_list), 8), dtype=np.float32)
    game_teams: dict[str, tuple[str, str]] = {}
    for row in wdf[["game_id", "team", "opponent_team"]].drop_duplicates("game_id").itertuples(index=False):
        gid = str(getattr(row, "game_id"))
        away_t, home_t = _parse_game_teams(gid, str(getattr(row, "team")), str(getattr(row, "opponent_team")))
        game_teams[gid] = (away_t, home_t)

    for g_idx, gid in enumerate(games_list):
        away_t, home_t = game_teams[gid]
        hf = team_feat_map.get(home_t, np.zeros(12, dtype=np.float32))
        af = team_feat_map.get(away_t, np.zeros(12, dtype=np.float32))
        expected_tot = 0.5 * float(hf[0] + af[5] + af[0] + hf[5])
        game_feats[g_idx] = np.array(
            [
                float(target_wk) / 18.0,
                float(hf[0]),
                float(af[0]),
                float(hf[5]),
                float(af[5]),
                float(hf[1] + af[1]),
                float(hf[2] + af[2]),
                expected_tot,
            ],
            dtype=np.float32,
        )

    # Build player nodes (strictly causal features from history_df < eval_week)
    n_players = len(wdf)
    player_feats = np.zeros((n_players, 24), dtype=np.float32)
    src_play_for: list[int] = []
    dst_play_for: list[int] = []
    src_faces_def: list[int] = []
    dst_faces_def: list[int] = []
    src_in_game: list[int] = []
    dst_in_game: list[int] = []
    team_player_indices: dict[str, list[int]] = {}

    for p_idx, row in enumerate(wdf.itertuples(index=False)):
        pid = str(getattr(row, "player_id"))
        pos = str(getattr(row, "position"))
        tm = str(getattr(row, "team"))
        opp = str(getattr(row, "opponent_team"))
        gid = str(getattr(row, "game_id"))
        _, home_t = game_teams.get(gid, (opp, tm))
        is_home = 1.0 if tm == home_t else 0.0

        ph = player_hist.get(pid)
        if ph is not None and not ph.empty:
            n_g = len(ph)
            ppr_arr = ph[target_col].to_numpy(dtype=np.float64)
            snap_arr = ph["offense_pct"].to_numpy(dtype=np.float64)
            l3_ppr = float(np.mean(ppr_arr[-3:]))
            l3_snap = float(np.mean(snap_arr[-3:]))
            szn_snap = float(np.mean(snap_arr))
            feat_row = [
                min(n_g, 10) / 10.0,
                float(np.mean(ppr_arr)),
                l3_ppr,
                _safe_std(ppr_arr, default=eb_model.pos_stds.get(pos, 5.0)),
                float(eb_out["eb_pred"][p_idx]),
                float(ph["targets"].mean()),
                float(ph["receptions"].mean()),
                float(ph["receiving_yards"].mean()),
                float(ph["carries"].mean()),
                float(ph["rushing_yards"].mean()),
                float(ph["attempts"].mean()),
                float(ph["passing_yards"].mean()),
                float(ph["target_share"].mean()),
                float(ph["air_yards_share"].mean()),
                float(ph["wopr"].mean()),
                szn_snap,
                l3_snap - szn_snap,
            ]
        else:
            mu_pos = eb_model.pos_means.get(pos, eb_model.global_mean)
            std_pos = eb_model.pos_stds.get(pos, eb_model.global_std)
            feat_row = [
                0.0,
                mu_pos,
                mu_pos,
                std_pos,
                float(eb_out["eb_pred"][p_idx]),
                0.0,
                0.0,
                0.0,
                0.0,
                0.0,
                0.0,
                0.0,
                0.0,
                0.0,
                0.0,
                0.0,
                0.0,
            ]

        pos_oh = [1.0 if pos == p_name else 0.0 for p_name in SKILL_POSITIONS]
        vac_ppr, vac_tgts = vacated_by_team.get(tm, (0.0, 0.0))
        player_feats[p_idx] = np.array(
            feat_row + [is_home] + pos_oh + [vac_ppr, vac_tgts],
            dtype=np.float32,
        )

        src_play_for.append(p_idx)
        dst_play_for.append(team_to_idx[tm])
        src_faces_def.append(p_idx)
        dst_faces_def.append(team_to_idx[opp])
        src_in_game.append(p_idx)
        dst_in_game.append(game_to_idx[gid])
        team_player_indices.setdefault(tm, []).append(p_idx)

    # Bidirectional teammate opportunity-redistribution edges within (team, week)
    comp_src: list[int] = []
    comp_dst: list[int] = []
    for indices in team_player_indices.values():
        if len(indices) < 2:
            continue
        for u in indices:
            for v in indices:
                if u != v:
                    comp_src.append(u)
                    comp_dst.append(v)

    t_in_g_src: list[int] = []
    t_in_g_dst: list[int] = []
    seen_tg: set[tuple[int, int]] = set()
    for gid, (away_t, home_t) in game_teams.items():
        g_idx = game_to_idx[gid]
        for tm in (away_t, home_t):
            if tm in team_to_idx:
                pair = (team_to_idx[tm], g_idx)
                if pair not in seen_tg:
                    seen_tg.add(pair)
                    t_in_g_src.append(pair[0])
                    t_in_g_dst.append(pair[1])

    def _edge_tensor(src: list[int], dst: list[int]) -> torch.Tensor:
        if not src:
            return torch.empty((2, 0), dtype=torch.long)
        return torch.tensor([src, dst], dtype=torch.long).contiguous()

    data = HeteroData()
    data["player"].x = torch.from_numpy(np.nan_to_num(player_feats, nan=0.0, posinf=0.0, neginf=0.0))
    data["player"].num_nodes = n_players
    data["team"].x = torch.from_numpy(np.nan_to_num(team_feats, nan=0.0, posinf=0.0, neginf=0.0))
    data["team"].num_nodes = len(teams_list)
    data["game_context"].x = torch.from_numpy(np.nan_to_num(game_feats, nan=0.0, posinf=0.0, neginf=0.0))
    data["game_context"].num_nodes = len(games_list)

    pf_ei = _edge_tensor(src_play_for, dst_play_for)
    fd_ei = _edge_tensor(src_faces_def, dst_faces_def)
    cw_ei = _edge_tensor(comp_src, comp_dst)
    tg_ei = _edge_tensor(t_in_g_src, t_in_g_dst)
    pg_ei = _edge_tensor(src_in_game, dst_in_game)

    data["player", "plays_for", "team"].edge_index = pf_ei
    data["team", "rev_plays_for", "player"].edge_index = pf_ei.flip(0).contiguous()
    data["player", "faces_defense", "team"].edge_index = fd_ei
    data["team", "rev_faces_defense", "player"].edge_index = fd_ei.flip(0).contiguous()
    data["player", "competes_with", "player"].edge_index = cw_ei
    data["team", "plays_in", "game_context"].edge_index = tg_ei
    data["game_context", "rev_plays_in", "team"].edge_index = tg_ei.flip(0).contiguous()
    data["player", "in_game", "game_context"].edge_index = pg_ei
    data["game_context", "rev_in_game", "player"].edge_index = pg_ei.flip(0).contiguous()

    y_actual = pd.to_numeric(wdf[target_col], errors="coerce").fillna(0.0).to_numpy(dtype=np.float32)
    eb_pred_t = torch.from_numpy(eb_out["eb_pred"].astype(np.float32))
    line_t = torch.from_numpy(eb_out["line"].astype(np.float32))
    eb_prob_t = torch.from_numpy(eb_out["eb_prob_over"].astype(np.float32))
    prior_g_t = torch.from_numpy(eb_out["prior_games"].astype(np.int64))
    y_t = torch.from_numpy(y_actual)
    y_over_t = (y_t > line_t).to(torch.float32)

    data["player"].y = y_t
    data["player"].eb_pred = eb_pred_t
    data["player"].line = line_t
    data["player"].eb_prob = eb_prob_t
    data["player"].y_over = y_over_t
    data["player"].prior_games = prior_g_t
    data["player"].eval_mask = prior_g_t >= 1

    data.validate(raise_on_error=True)
    return data


class HeteroMatchupRedistributionGNN(nn.Module):
    """Heterogeneous GNN using HeteroConv + explicit Linear(-1, ...) skip connections per node type."""

    def __init__(self, config: HeteroGNNConfig | None = None) -> None:
        super().__init__()
        self.config = config or HeteroGNNConfig()
        h = int(self.config.hidden_channels)
        n_layers = int(self.config.num_layers)
        if n_layers < 1:
            raise ValueError("num_layers must be >= 1")

        self.convs = nn.ModuleList()
        self.skip_lins = nn.ModuleList()
        self.norms = nn.ModuleList()

        for _ in range(n_layers):
            conv = HeteroConv(
                {
                    ("player", "plays_for", "team"): SAGEConv((-1, -1), h),
                    ("team", "rev_plays_for", "player"): SAGEConv((-1, -1), h),
                    ("player", "faces_defense", "team"): SAGEConv((-1, -1), h),
                    ("team", "rev_faces_defense", "player"): GATv2Conv((-1, -1), h, add_self_loops=False),
                    ("player", "competes_with", "player"): GATv2Conv((-1, -1), h, add_self_loops=False),
                    ("team", "plays_in", "game_context"): SAGEConv((-1, -1), h),
                    ("game_context", "rev_plays_in", "team"): SAGEConv((-1, -1), h),
                    ("player", "in_game", "game_context"): SAGEConv((-1, -1), h),
                    ("game_context", "rev_in_game", "player"): SAGEConv((-1, -1), h),
                },
                aggr=self.config.aggr,
            )
            self.convs.append(conv)
            self.skip_lins.append(nn.ModuleDict({nt: PyGLinear(-1, h) for nt in NODE_TYPES}))
            self.norms.append(nn.ModuleDict({nt: nn.LayerNorm(h) for nt in NODE_TYPES}))

        self.residual_head = nn.Sequential(
            nn.Linear(h, h),
            nn.GELU(),
            nn.Dropout(p=float(self.config.dropout)),
            nn.Linear(h, 1),
        )
        self.prob_logit_head = nn.Sequential(
            nn.Linear(h + 2, h // 2 if h >= 8 else h),
            nn.GELU(),
            nn.Linear(h // 2 if h >= 8 else h, 1),
        )

    def forward(
        self,
        x_dict: Mapping[str, torch.Tensor],
        edge_index_dict: Mapping[tuple[str, str, str], torch.Tensor],
        *,
        eb_prior: torch.Tensor | None = None,
        line: torch.Tensor | None = None,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        h_dict: dict[str, torch.Tensor] = dict(x_dict)
        for layer_idx in range(len(self.convs)):
            conv_out = self.convs[layer_idx](h_dict, edge_index_dict)
            next_h: dict[str, torch.Tensor] = {}
            for nt in NODE_TYPES:
                skip_val = self.skip_lins[layer_idx][nt](h_dict[nt])
                agg = conv_out[nt] + skip_val if nt in conv_out else skip_val
                agg = self.norms[layer_idx][nt](agg)
                agg = F.gelu(agg)
                agg = F.dropout(agg, p=float(self.config.dropout), training=self.training)
                next_h[nt] = agg
            h_dict = next_h

        p_emb = h_dict["player"]
        raw_delta = self.residual_head(p_emb).squeeze(-1)
        clip_lim = float(self.config.residual_clip)
        bounded_delta = clip_lim * torch.tanh(raw_delta / max(1.0, clip_lim))
        if eb_prior is not None:
            pred_cont = torch.clamp(eb_prior + bounded_delta, min=0.0)
            ref_diff = pred_cont - (line if line is not None else eb_prior)
        else:
            pred_cont = raw_delta
            ref_diff = raw_delta

        eb_in = eb_prior if eb_prior is not None else torch.zeros_like(pred_cont)
        prob_in = torch.cat([p_emb, ref_diff.unsqueeze(-1), (pred_cont - eb_in).unsqueeze(-1)], dim=-1)
        prob_logits = self.prob_logit_head(prob_in).squeeze(-1)
        return pred_cont, prob_logits

    def build_optimizer(self) -> torch.optim.Optimizer:
        return torch.optim.AdamW(
            self.parameters(),
            lr=float(self.config.lr),
            weight_decay=float(self.config.weight_decay),
        )


def evaluate_gnn_oos_promotion_gate(
    *,
    y_binary: Sequence[int | float],
    y_cont: Sequence[float],
    eb_pred_cont: Sequence[float],
    eb_probs: Sequence[float],
    gnn_pred_cont: Sequence[float],
    gnn_probs: Sequence[float],
    seed_results: Mapping[str, Mapping[str, float]] | None = None,
    is_verified_real_oos: bool = False,
) -> dict[str, Any]:
    """Wire GNN OOS evaluation directly to `verify_out_of_sample_calibration` gate.

    Enforces `production_weight == 0.0` whenever the GNN does not strictly beat
    the Empirical Bayes baseline across all metrics OR when `is_verified_real_oos`
    is False (never auto-promote an unverified GNN).
    """
    backtest = run_historical_backtest_eval(
        historical_actuals=y_binary,
        baseline_probs=eb_probs,
        advanced_physics_probs=gnn_probs,
    )
    eb_rmse = calculate_rmse(y_cont, eb_pred_cont)
    gnn_rmse = calculate_rmse(y_cont, gnn_pred_cont)
    rmse_delta = eb_rmse - gnn_rmse

    seed_ok = True
    if seed_results:
        for metrics in seed_results.values():
            if not all(
                math.isfinite(float(metrics.get(k, float("nan"))))
                for k in ("rmse", "log_loss", "brier", "crps")
            ):
                seed_ok = False
                break
        if seed_ok:
            mean_seed_rmse = float(np.mean([float(m["rmse"]) for m in seed_results.values()]))
            mean_seed_brier = float(np.mean([float(m["brier"]) for m in seed_results.values()]))
            mean_seed_ll = float(np.mean([float(m["log_loss"]) for m in seed_results.values()]))
            eb_brier = float(backtest["baseline_brier"])
            eb_ll = float(backtest["baseline_log_loss"])
            seed_ok = (
                mean_seed_rmse < eb_rmse
                and mean_seed_brier < eb_brier
                and mean_seed_ll < eb_ll
            )

    strictly_beats_eb = bool(
        backtest["PROMOTION_GATE_STATUS"] == "APPROVED"
        and rmse_delta > 0.0
        and seed_ok
    )
    promoted = bool(strictly_beats_eb and is_verified_real_oos and not OOS_GATE_REQUIRED)
    # Fail-closed: always keep production_weight at 0.0 unless explicitly unlocked after verified OOS dominance.
    # Notice: even with OOS_GATE_REQUIRED=True, module PRODUCTION_WEIGHT remains 0.0 until explicit promotion review.
    effective_weight = 0.0 if (not strictly_beats_eb or not is_verified_real_oos) else PRODUCTION_WEIGHT

    return {
        "schema": "pyg_hetero_gnn_oos_gate_v1",
        "module_production_weight": PRODUCTION_WEIGHT,
        "production_weight": float(effective_weight),
        "oos_gate_required": OOS_GATE_REQUIRED,
        "is_verified_real_oos": bool(is_verified_real_oos),
        "strictly_beats_eb": strictly_beats_eb,
        "promoted": promoted,
        "eb_rmse": round(eb_rmse, 5),
        "gnn_rmse": round(gnn_rmse, 5),
        "rmse_delta": round(rmse_delta, 5),
        "backtest": backtest,
        "status": "APPROVED_CANDIDATE" if (strictly_beats_eb and is_verified_real_oos) else "REJECTED_LOCKED_ZERO_WEIGHT",
    }


def _train_and_predict_single_fold(
    train_graphs_raw: Sequence[HeteroData],
    eval_graph_raw: HeteroData,
    *,
    seed: int,
    config: HeteroGNNConfig,
) -> dict[str, np.ndarray]:
    torch.manual_seed(int(seed))
    np.random.seed(int(seed))

    scaler = CausalHeteroFeatureScaler().fit(train_graphs_raw)
    train_graphs = [scaler.transform(g) for g in train_graphs_raw]
    eval_graph = scaler.transform(eval_graph_raw)

    model = HeteroMatchupRedistributionGNN(config=config)
    with torch.no_grad():
        sample = train_graphs[0]
        model(sample.x_dict, sample.edge_index_dict, eb_prior=sample["player"].eb_pred, line=sample["player"].line)

    optimizer = model.build_optimizer()
    model.train()
    for _ in range(int(config.epochs)):
        for g in train_graphs:
            mask = g["player"].eval_mask
            if int(mask.sum()) == 0:
                mask = torch.ones(g["player"].num_nodes, dtype=torch.bool)
            optimizer.zero_grad()
            pred_cont, prob_logits = model(
                g.x_dict,
                g.edge_index_dict,
                eb_prior=g["player"].eb_pred,
                line=g["player"].line,
            )
            reg_loss = F.smooth_l1_loss(pred_cont[mask], g["player"].y[mask], beta=3.0)
            bce_loss = F.binary_cross_entropy_with_logits(prob_logits[mask], g["player"].y_over[mask])
            loss = reg_loss + 1.5 * bce_loss
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=3.0)
            optimizer.step()

    model.eval()
    with torch.no_grad():
        pred_cont, prob_logits = model(
            eval_graph.x_dict,
            eval_graph.edge_index_dict,
            eb_prior=eval_graph["player"].eb_pred,
            line=eval_graph["player"].line,
        )
        eval_mask = eval_graph["player"].eval_mask
        if int(eval_mask.sum()) == 0:
            eval_mask = torch.ones(eval_graph["player"].num_nodes, dtype=torch.bool)
        prob_over = torch.clamp(torch.sigmoid(prob_logits), 0.02, 0.98)

    return {
        "pred_cont": pred_cont[eval_mask].cpu().numpy().astype(np.float64),
        "prob_over": prob_over[eval_mask].cpu().numpy().astype(np.float64),
        "y_cont": eval_graph["player"].y[eval_mask].cpu().numpy().astype(np.float64),
        "y_over": eval_graph["player"].y_over[eval_mask].cpu().numpy().astype(np.int64),
        "eb_pred": eval_graph["player"].eb_pred[eval_mask].cpu().numpy().astype(np.float64),
        "eb_prob": eval_graph["player"].eb_prob[eval_mask].cpu().numpy().astype(np.float64),
    }


def _score_predictions_summary(
    y_cont: np.ndarray,
    y_over: np.ndarray,
    pred_cont: np.ndarray,
    prob_over: np.ndarray,
) -> dict[str, float]:
    rmse = calculate_rmse(y_cont, pred_cont)
    mae = float(np.mean(np.abs(y_cont - pred_cont)))
    ll = calculate_log_loss(y_over, prob_over)
    brier = calculate_brier_score(y_over, prob_over)
    crps = calculate_crps_bernoulli(y_over, prob_over)
    return {
        "rmse": round(rmse, 5),
        "mae": round(mae, 5),
        "log_loss": round(ll, 5),
        "brier": round(brier, 5),
        "crps": round(crps, 5),
    }


def run_walkforward_gnn_vs_eb(
    df: pd.DataFrame,
    *,
    eval_weeks: Sequence[int] = (4, 5, 6, 7, 8, 9, 10),
    seeds: Sequence[int] = (7, 17, 29),
    config: HeteroGNNConfig | None = None,
    target_col: str = "fantasy_points_ppr",
    is_verified_real_oos: bool = False,
) -> dict[str, Any]:
    """Run strictly causal multi-seed walk-forward comparison of GNN vs Empirical Bayes."""
    cfg = config or HeteroGNNConfig()
    available_weeks = sorted(int(w) for w in df["week"].unique().tolist())
    seed_list = [int(s) for s in seeds]
    if not seed_list:
        raise ValueError("seeds must be non-empty")

    seed_buffers: dict[int, dict[str, list[np.ndarray]]] = {
        s: {"pred_cont": [], "prob_over": []} for s in seed_list
    }
    eb_pred_all: list[np.ndarray] = []
    eb_prob_all: list[np.ndarray] = []
    y_cont_all: list[np.ndarray] = []
    y_over_all: list[np.ndarray] = []
    per_week: dict[str, dict[str, Any]] = {}
    causal_week_graph_cache: dict[int, HeteroData] = {}

    for ew in eval_weeks:
        eval_w = int(ew)
        if eval_w not in available_weeks:
            continue
        candidate_train_weeks = [w for w in available_weeks if 2 <= w < eval_w]
        train_weeks = validate_causal_split(candidate_train_weeks, eval_w)

        train_graphs_raw: list[HeteroData] = []
        for w_tr in train_weeks:
            if w_tr not in causal_week_graph_cache:
                hist_tr = df[df["week"] < w_tr]
                eb_tr = EmpiricalBayesShrinkageBaseline().fit(
                    hist_tr,
                    target_col=target_col,
                    eval_week=w_tr,
                )
                causal_week_graph_cache[w_tr] = build_weekly_hetero_graph(
                    hist_tr,
                    df[df["week"] == w_tr],
                    eval_week=w_tr,
                    eb_baseline=eb_tr,
                    target_col=target_col,
                )
            train_graphs_raw.append(causal_week_graph_cache[w_tr])

        train_df_all = df[df["week"] < eval_w]
        eb_model = EmpiricalBayesShrinkageBaseline().fit(
            train_df_all,
            target_col=target_col,
            eval_week=eval_w,
        )
        eval_graph_raw = build_weekly_hetero_graph(
            train_df_all,
            df[df["week"] == eval_w],
            eval_week=eval_w,
            eb_baseline=eb_model,
            target_col=target_col,
        )

        wk_preds_cont: list[np.ndarray] = []
        wk_preds_prob: list[np.ndarray] = []
        wk_ref: dict[str, np.ndarray] | None = None

        for s in seed_list:
            fold_out = _train_and_predict_single_fold(
                train_graphs_raw,
                eval_graph_raw,
                seed=s,
                config=cfg,
            )
            seed_buffers[s]["pred_cont"].append(fold_out["pred_cont"])
            seed_buffers[s]["prob_over"].append(fold_out["prob_over"])
            wk_preds_cont.append(fold_out["pred_cont"])
            wk_preds_prob.append(fold_out["prob_over"])
            wk_ref = fold_out

        assert wk_ref is not None
        eb_pred_all.append(wk_ref["eb_pred"])
        eb_prob_all.append(wk_ref["eb_prob"])
        y_cont_all.append(wk_ref["y_cont"])
        y_over_all.append(wk_ref["y_over"])

        wk_ens_cont = np.mean(np.stack(wk_preds_cont, axis=0), axis=0)
        wk_ens_prob = np.mean(np.stack(wk_preds_prob, axis=0), axis=0)
        per_week[str(eval_w)] = {
            "n_obs": int(len(wk_ref["y_cont"])),
            "eb": _score_predictions_summary(
                wk_ref["y_cont"], wk_ref["y_over"], wk_ref["eb_pred"], wk_ref["eb_prob"]
            ),
            "gnn_ensemble": _score_predictions_summary(
                wk_ref["y_cont"], wk_ref["y_over"], wk_ens_cont, wk_ens_prob
            ),
        }

    if not y_cont_all:
        raise ValueError("No evaluation folds produced predictions")

    y_cont_cat = np.concatenate(y_cont_all, axis=0)
    y_over_cat = np.concatenate(y_over_all, axis=0)
    eb_pred_cat = np.concatenate(eb_pred_all, axis=0)
    eb_prob_cat = np.concatenate(eb_prob_all, axis=0)

    per_seed_summary: dict[str, dict[str, float]] = {}
    seed_pred_cont_mats: list[np.ndarray] = []
    seed_prob_over_mats: list[np.ndarray] = []

    for s in seed_list:
        s_cont = np.concatenate(seed_buffers[s]["pred_cont"], axis=0)
        s_prob = np.concatenate(seed_buffers[s]["prob_over"], axis=0)
        seed_pred_cont_mats.append(s_cont)
        seed_prob_over_mats.append(s_prob)
        per_seed_summary[str(s)] = _score_predictions_summary(y_cont_cat, y_over_cat, s_cont, s_prob)

    ens_pred_cont = np.mean(np.stack(seed_pred_cont_mats, axis=0), axis=0)
    ens_prob_over = np.mean(np.stack(seed_prob_over_mats, axis=0), axis=0)

    eb_summary = _score_predictions_summary(y_cont_cat, y_over_cat, eb_pred_cat, eb_prob_cat)
    gnn_summary = _score_predictions_summary(y_cont_cat, y_over_cat, ens_pred_cont, ens_prob_over)

    oos_gate = evaluate_gnn_oos_promotion_gate(
        y_binary=y_over_cat,
        y_cont=y_cont_cat,
        eb_pred_cont=eb_pred_cat,
        eb_probs=eb_prob_cat,
        gnn_pred_cont=ens_pred_cont,
        gnn_probs=ens_prob_over,
        seed_results=per_seed_summary,
        is_verified_real_oos=is_verified_real_oos,
    )

    return {
        "schema": "pyg_hetero_gnn_walkforward_eval_v1",
        "target_col": target_col,
        "eval_weeks": [int(w) for w in sorted(int(k) for k in per_week.keys())],
        "seeds": seed_list,
        "n_eval_obs": int(len(y_cont_cat)),
        "config": asdict(cfg),
        "eb_baseline": eb_summary,
        "gnn_ensemble": gnn_summary,
        "per_seed": per_seed_summary,
        "per_week": per_week,
        "oos_gate": oos_gate,
        "citations": CITATIONS,
    }


__all__ = [
    "CITATIONS",
    "EDGE_TYPES",
    "NODE_TYPES",
    "OOS_GATE_REQUIRED",
    "PRODUCTION_WEIGHT",
    "SKILL_POSITIONS",
    "CausalHeteroFeatureScaler",
    "EmpiricalBayesShrinkageBaseline",
    "HeteroGNNConfig",
    "HeteroMatchupRedistributionGNN",
    "build_weekly_hetero_graph",
    "evaluate_gnn_oos_promotion_gate",
    "load_real_nflverse_player_week_frame",
    "run_walkforward_gnn_vs_eb",
    "validate_causal_split",
]
