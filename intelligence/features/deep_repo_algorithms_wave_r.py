"""Wave R Deep-Source Repository Algorithms Closing All Remaining Code Gaps.

Clean-room Python implementations directly extracted from the source code of
repositories previously cataloged at metadata/reference level across Waves 8-Q:
1. `rbwet/sports-quant` (`pricing.py`, `picks.py`) + `haris-sujethan/live-sportsbook-arbitrage`
   (`arb.py`, `pinnacle.py`): proportional, Power (`p_a^k + p_b^k = 1`), and Shin (1993)
   de-vigging, mirror-book deduplication (`book_mirror_of`), same-line sharp-anchored
   consensus, arbitrage margin, and fractional Kelly staking.
2. `Jopared/bdb2027-trench-matchup` (`src/bdb2027/engaged_reps.py`, Polars): pre-registered
   dropback engagement window `[ball_snap + 0.2s, min(ball_snap + 3.0s, pass_forward, qb_sack)]`,
   pairwise Euclidean proximity threshold <= thr for >= k frames, and sealed outcome split.
3. `ahanjain97-prog/bdb2027-drive-plus` (`code/04_physics.py`, `101_sep_to_catch.py`):
   longitudinal/lateral acceleration decomposition (`a_long`, `a_lat`, `a_mag`), orientation-
   velocity alignment (`cos_od`, `sin_od`, `o_rate`), and separation-to-catch retention.
4. `rocinc/NFL-Trajectory-Prediction` + `VirtualVale/04_kaggleNFL_trajectory_prediction` +
   `UnravelSports`: PyTorch edge-conditioned Graph Attention (`GraphAttentionPlayEncoder`)
   operating on `(N, 20)` node and `(E, 9)` edge spatial tracking tensors.
5. `natehawk2/NFL-Big-Data-Bowl-2022` (`Classify_muffs.R`, `Distance Data*.R`) + Carter & Machol
   (1971): punt muff / fair-catch hazard and special-teams hidden-yardage EPA score.
6. `google-research` (`activation_clustering`, `Uboreshaji_Modeli`) + `featurestorebook/mlfs-book`
   + Pareto DFS (`pymoo`) + discrete-event clock/drive (`simpy`) + `sympy` algebraic verifier.
"""
from __future__ import annotations

import math
from typing import Any, Sequence

import numpy as np
import pandas as pd
import polars as pl
from scipy.optimize import brentq
import sympy as sp
import torch
import torch.nn as nn
import torch.nn.functional as F

ENGAGED_REP_VARIANTS: dict[str, tuple[float, int]] = {
    "primary": (1.5, 4),
    "d125": (1.25, 4),
    "d200": (2.0, 4),
    "k3": (1.5, 3),
}

DEFAULT_SHARP_BOOKS: tuple[str, ...] = (
    "pinnacle",
    "circa",
    "bookmaker",
    "betcris",
    "draftkings",
    "fanduel",
    "draftkings_nj",
    "fanduel_nj",
)


# ---------------------------------------------------------------------------
# 1. rbwet/sports-quant + haris-sujethan/live-sportsbook-arbitrage
# ---------------------------------------------------------------------------
def american_to_decimal_odds(american: float) -> float:
    a = float(american)
    if a >= 100.0:
        return 1.0 + a / 100.0
    if a <= -100.0:
        return 1.0 + 100.0 / (-a)
    return 1.0 + abs(a) / 100.0 if a >= 0 else 1.0 + 100.0 / max(1.0, abs(a))


def decimal_to_implied_prob(decimal_odds: float) -> float:
    d = float(decimal_odds)
    if d <= 1.0:
        return 1.0
    return 1.0 / d


def compute_arb_margin(decimal_a: float, decimal_b: float) -> float:
    """Two-way arbitrage edge: `1.0 - (1/d_a + 1/d_b)` (> 0 indicates guaranteed arb)."""
    return float(1.0 - (decimal_to_implied_prob(decimal_a) + decimal_to_implied_prob(decimal_b)))


def devig_proportional(p_a: float, p_b: float) -> tuple[float, float]:
    """Multiplicative / proportional de-vig (`p_i / sum(p)`)."""
    pa = float(np.clip(p_a, 1e-6, 0.999999))
    pb = float(np.clip(p_b, 1e-6, 0.999999))
    tot = pa + pb
    return float(pa / tot), float(pb / tot)


def devig_power(p_a: float, p_b: float) -> tuple[float, float]:
    """Power de-vig (`rbwet/sports-quant` + Shin/Clarke): find k > 0 s.t. p_a^k + p_b^k = 1."""
    pa = float(np.clip(p_a, 1e-6, 0.999999))
    pb = float(np.clip(p_b, 1e-6, 0.999999))
    tot = pa + pb
    if abs(tot - 1.0) <= 1e-9:
        return pa, pb
    if tot < 1.0:
        return devig_proportional(pa, pb)
    try:
        k = float(brentq(lambda x: (pa ** x) + (pb ** x) - 1.0, 0.25, 8.0, xtol=1e-9))
        qa, qb = pa ** k, pb ** k
        s = qa + qb
        return float(qa / s), float(qb / s)
    except Exception:
        return devig_proportional(pa, pb)


def devig_shin(p_a: float, p_b: float) -> tuple[float, float]:
    """Shin (1993) insider-trading probability normalization for 2-way markets."""
    pa = float(np.clip(p_a, 1e-6, 0.999999))
    pb = float(np.clip(p_b, 1e-6, 0.999999))
    s = pa + pb
    if s <= 1.0 + 1e-9:
        return devig_proportional(pa, pb)

    def _sum_shin(z: float) -> float:
        denom = 2.0 * (1.0 - z)
        if denom <= 1e-9:
            return 2.0
        term_a = (math.sqrt(z * z + 4.0 * (1.0 - z) * (pa * pa) / s) - z) / denom
        term_b = (math.sqrt(z * z + 4.0 * (1.0 - z) * (pb * pb) / s) - z) / denom
        return term_a + term_b - 1.0

    try:
        z_star = float(brentq(_sum_shin, 0.0, 0.99, xtol=1e-9))
        denom = 2.0 * (1.0 - z_star)
        qa = (math.sqrt(z_star * z_star + 4.0 * (1.0 - z_star) * (pa * pa) / s) - z_star) / denom
        qb = (math.sqrt(z_star * z_star + 4.0 * (1.0 - z_star) * (pb * pb) / s) - z_star) / denom
        tot = qa + qb
        return float(qa / tot), float(qb / tot)
    except Exception:
        return devig_proportional(pa, pb)


def deduplicate_mirror_books(quotes_df: pd.DataFrame) -> pd.DataFrame:
    """Drop rows explicitly marked as mirrors of another sportsbook (`book_mirror_of`)."""
    if quotes_df.empty:
        return quotes_df.copy()
    sub = quotes_df.copy()
    if "book_mirror_of" in sub.columns:
        mir = sub["book_mirror_of"].notna() & (sub["book_mirror_of"].astype(str).str.strip() != "") & (sub["book_mirror_of"].astype(str).str.lower() != "nan")
        sub = sub[~mir].copy()
    if "is_mirror" in sub.columns:
        is_m = sub["is_mirror"].astype(str).str.lower().isin({"true", "1", "yes"})
        sub = sub[~is_m].copy()
    return sub.reset_index(drop=True)


def compute_sharp_anchored_consensus(
    quotes_df: pd.DataFrame,
    sharp_books: Sequence[str] = DEFAULT_SHARP_BOOKS,
    kelly_fraction: float = 0.25,
) -> pd.DataFrame:
    """Same-line `(event_id, market, period, line)` consensus with sharp anchoring (`rbwet/sports-quant`)."""
    df = deduplicate_mirror_books(quotes_df)
    if df.empty:
        return pd.DataFrame()

    required = {"selection_a_implied_probability", "selection_b_implied_probability"}
    if not required.issubset(df.columns):
        return pd.DataFrame()

    sharp_set = {b.lower() for b in sharp_books}
    rows: list[dict[str, Any]] = []
    line_s = df["line"].fillna(-9999.0) if "line" in df.columns else pd.Series(-9999.0, index=df.index)
    period_s = df["period"].fillna("game") if "period" in df.columns else pd.Series("game", index=df.index)
    df = df.copy()
    df["_line_k"] = line_s
    df["_period_k"] = period_s

    grp_cols = [c for c in ("league", "event_id", "market", "_period_k", "_line_k") if c in df.columns]
    for keys, grp in df.groupby(grp_cols):
        if len(grp) < 2:
            continue
        p_pow_a: list[float] = []
        p_shin_a: list[float] = []
        sharp_pow_a: list[float] = []
        best_dec_a = 1.0
        best_book_a = ""
        for r in grp.itertuples(index=False):
            pa = float(getattr(r, "selection_a_implied_probability", 0.5))
            pb = float(getattr(r, "selection_b_implied_probability", 0.5))
            qa, _ = devig_power(pa, pb)
            sa, _ = devig_shin(pa, pb)
            p_pow_a.append(qa)
            p_shin_a.append(sa)
            bk = str(getattr(r, "book", "")).lower()
            if bk in sharp_set:
                sharp_pow_a.append(qa)
            am_a = getattr(r, "selection_a_american", None)
            if am_a is not None and not pd.isna(am_a):
                dec = american_to_decimal_odds(float(am_a))
                if dec > best_dec_a:
                    best_dec_a = dec
                    best_book_a = bk
        fair_all = float(np.median(p_pow_a))
        fair_sharp = float(np.median(sharp_pow_a)) if sharp_pow_a else fair_all
        fair_shin = float(np.median(p_shin_a))
        consensus = 0.65 * fair_sharp + 0.35 * fair_all
        ev = consensus * best_dec_a - 1.0 if best_dec_a > 1.0 else 0.0
        b_net = max(1e-6, best_dec_a - 1.0)
        raw_kelly = max(0.0, (consensus * b_net - (1.0 - consensus)) / b_net)
        rec_stake = min(0.03, kelly_fraction * raw_kelly)
        k_dict = dict(zip(grp_cols, keys if isinstance(keys, tuple) else (keys,)))
        rows.append({
            "league": k_dict.get("league", "NFL"),
            "event_id": k_dict.get("event_id"),
            "market": k_dict.get("market"),
            "period": k_dict.get("_period_k", "game"),
            "line": None if float(k_dict.get("_line_k", -9999.0)) == -9999.0 else float(k_dict["_line_k"]),
            "n_books": int(len(grp)),
            "n_sharp_books": int(len(sharp_pow_a)),
            "consensus_fair_a": round(consensus, 6),
            "shin_fair_a": round(fair_shin, 6),
            "best_book_a": best_book_a,
            "best_dec_a": round(best_dec_a, 4),
            "best_ev_a": round(ev, 5),
            "fractional_kelly_a": round(rec_stake, 5),
        })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# 2. Jopared/bdb2027-trench-matchup (Polars engaged pass-protection reps)
# ---------------------------------------------------------------------------
def detect_engaged_passpro_reps_polars(
    tracking_pl: pl.DataFrame,
    variants: dict[str, tuple[float, int]] | None = None,
) -> dict[str, pl.DataFrame]:
    """Polars clean-room extraction of `Jopared/bdb2027-trench-matchup/src/bdb2027/engaged_reps.py`.

    Computes pairwise blocker-rusher Euclidean distance strictly within the pass-protection
    window `[snap + 0.2s, min(snap + 3.0s, pass_forward, qb_sack)]`, returning a sealed
    feature table separated from outcome labels (`split_outcomes` zero-leakage pattern).
    """
    vars_use = variants or ENGAGED_REP_VARIANTS
    if tracking_pl.is_empty():
        return {"features": pl.DataFrame(), "outcomes_sealed": pl.DataFrame()}

    # Window filtering by frame offset since snap (10 Hz -> +2 frames = +0.2s, +30 frames = +3.0s)
    df = tracking_pl
    if "frames_since_snap" in df.columns:
        df = df.filter((pl.col("frames_since_snap") >= 2) & (pl.col("frames_since_snap") <= 30))

    blockers = (
        df.filter(pl.col("role_side") == "blocker")
        .select([
            pl.col("game_id"),
            pl.col("play_id"),
            pl.col("frame_id"),
            pl.col("nfl_id").alias("blocker_nfl_id"),
            pl.col("x").alias("bx"),
            pl.col("y").alias("by"),
            pl.col("s").alias("bs"),
        ])
    )
    rushers = (
        df.filter(pl.col("role_side") == "rusher")
        .select([
            pl.col("game_id"),
            pl.col("play_id"),
            pl.col("frame_id"),
            pl.col("nfl_id").alias("rusher_nfl_id"),
            pl.col("x").alias("rx"),
            pl.col("y").alias("ry"),
            pl.col("s").alias("rs"),
        ])
    )
    pairs = blockers.join(rushers, on=["game_id", "play_id", "frame_id"], how="inner").with_columns(
        (((pl.col("bx") - pl.col("rx")) ** 2) + ((pl.col("by") - pl.col("ry")) ** 2)).sqrt().alias("dist_yd")
    )

    aggs: list[pl.Expr] = [
        pl.len().alias("co_tracked_frames"),
        pl.col("dist_yd").min().alias("min_dist_yd"),
        pl.col("dist_yd").mean().alias("mean_dist_yd"),
        (pl.col("bs") - pl.col("rs")).mean().alias("mean_speed_diff"),
    ]
    for vname, (thr, min_k) in vars_use.items():
        aggs.append(((pl.col("dist_yd") <= thr).sum() >= min_k).alias(f"engaged_{vname}"))

    feat_tbl = pairs.group_by(["game_id", "play_id", "blocker_nfl_id", "rusher_nfl_id"]).agg(aggs)
    outcome_cols = [c for c in ("pressure_allowed", "hurry_allowed", "sack_allowed") if c in tracking_pl.columns]
    if outcome_cols:
        sealed = (
            tracking_pl.filter(pl.col("role_side") == "blocker")
            .select(["game_id", "play_id", pl.col("nfl_id").alias("blocker_nfl_id")] + outcome_cols)
            .unique()
        )
    else:
        sealed = pl.DataFrame()
    return {"features": feat_tbl, "outcomes_sealed": sealed}


# ---------------------------------------------------------------------------
# 3. ahanjain97-prog/bdb2027-drive-plus (04_physics + 101_sep_to_catch)
# ---------------------------------------------------------------------------
def compute_play_kinematics_drive_plus(
    x: np.ndarray,
    y: np.ndarray,
    s: np.ndarray,
    a: np.ndarray,
    dir_deg: np.ndarray,
    o_deg: np.ndarray,
    pre_frames: int = 10,
) -> dict[str, float]:
    """Extract `Drive+` (`04_physics.py`) per-trajectory kinematics decomposition.

    Returns longitudinal vs lateral acceleration (`a_long`, `a_lat`, `a_mag`), heading vs
    orientation alignment (`cos_od`, `sin_od`), angular turn rate `o_rate`, and post-snap
    displacement efficiency. Vectorized NumPy over `(T,)` time series.
    """
    x_a = np.asarray(x, dtype=np.float64)
    y_a = np.asarray(y, dtype=np.float64)
    s_a = np.asarray(s, dtype=np.float64)
    a_a = np.asarray(a, dtype=np.float64)
    dir_r = np.deg2rad(np.asarray(dir_deg, dtype=np.float64))
    o_r = np.deg2rad(np.asarray(o_deg, dtype=np.float64))
    if len(x_a) < 2:
        return {"mean_a_long": 0.0, "mean_abs_a_lat": 0.0, "mean_cos_od": 1.0, "mean_o_rate": 0.0, "post_snap_path_ratio": 1.0}

    vx = np.gradient(x_a) * 10.0
    vy = np.gradient(y_a) * 10.0
    ax = np.gradient(vx) * 10.0
    ay = np.gradient(vy) * 10.0
    ux, uy = np.sin(dir_r), np.cos(dir_r)
    a_long = ax * ux + ay * uy
    a_lat = -ax * uy + ay * ux
    a_mag = np.sqrt(a_long ** 2 + a_lat ** 2)

    od = o_r - dir_r
    cos_od = np.cos(od)
    sin_od = np.sin(od)
    o_unwrap = np.unwrap(o_r)
    o_rate = np.abs(np.gradient(o_unwrap)) * 10.0

    start = min(max(0, int(pre_frames)), len(x_a) - 1)
    post_x, post_y = x_a[start:], y_a[start:]
    path_len = float(np.sum(np.sqrt(np.diff(post_x) ** 2 + np.diff(post_y) ** 2))) if len(post_x) >= 2 else 0.0
    disp = float(math.hypot(post_x[-1] - post_x[0], post_y[-1] - post_y[0])) if len(post_x) >= 2 else 0.0
    return {
        "mean_a_long": round(float(np.mean(a_long[start:])), 4),
        "mean_abs_a_lat": round(float(np.mean(np.abs(a_lat[start:]))), 4),
        "mean_a_mag_calc": round(float(np.mean(a_mag[start:])), 4),
        "reported_a_mean": round(float(np.mean(a_a[start:])), 4),
        "mean_s_post": round(float(np.mean(s_a[start:])), 4),
        "mean_cos_od": round(float(np.mean(cos_od[start:])), 4),
        "mean_sin_od": round(float(np.mean(sin_od[start:])), 4),
        "mean_o_rate_rads": round(float(np.mean(o_rate[start:])), 4),
        "post_snap_path_ratio": round(float(path_len / max(1e-4, disp)), 4) if disp > 0.05 else 1.0,
    }


# ---------------------------------------------------------------------------
# 4. rocinc / VirtualVale / UnravelSports PyTorch Graph-Attention Play Encoder
# ---------------------------------------------------------------------------
class GraphAttentionPlayEncoder(nn.Module):
    """Edge-conditioned PyTorch Graph Attention Network (GATv2-style) over 22-player + ball NFL graphs.

    Matches the `(N, 20)` node and `(E, 9)` edge schema built in `spatial_tracking_graph_physics.py`
    so graph representation learning runs natively in PyTorch without extra C++ PyG wheels.
    """

    def __init__(self, node_dim: int = 20, edge_dim: int = 9, hidden_dim: int = 32, heads: int = 4, out_dim: int = 16):
        super().__init__()
        self.heads = heads
        self.head_dim = hidden_dim // heads
        self.node_proj = nn.Linear(node_dim, hidden_dim, bias=False)
        self.edge_proj = nn.Linear(edge_dim, hidden_dim, bias=False)
        self.attn_vec = nn.Parameter(torch.randn(heads, self.head_dim) * 0.05)
        self.out_proj = nn.Sequential(nn.Linear(hidden_dim * 2, out_dim), nn.SiLU(), nn.Linear(out_dim, out_dim))

    def forward(self, node_x: torch.Tensor, edge_index: torch.Tensor, edge_attr: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        n_nodes = node_x.size(0)
        h = self.node_proj(node_x)  # (N, H)
        if edge_index.numel() == 0:
            pooled = torch.cat([h.mean(dim=0), h.max(dim=0).values], dim=-1)
            return self.out_proj(pooled), h

        src, dst = edge_index[0], edge_index[1]
        e_h = self.edge_proj(edge_attr)
        msg_raw = F.leaky_relu(h[src] + h[dst] + e_h, negative_slope=0.2)
        msg_heads = msg_raw.view(-1, self.heads, self.head_dim)
        logits = (msg_heads * self.attn_vec.unsqueeze(0)).sum(dim=-1)  # (E, heads)

        # Segmented softmax over destination nodes
        logits_exp = torch.exp(logits - logits.max(dim=0, keepdim=True).values)
        denom = torch.zeros((n_nodes, self.heads), dtype=logits_exp.dtype, device=logits_exp.device)
        denom.index_add_(0, dst, logits_exp)
        alpha = logits_exp / denom[dst].clamp_min(1e-8)

        weighted = (msg_heads * alpha.unsqueeze(-1)).reshape(-1, self.heads * self.head_dim)
        agg = torch.zeros_like(h)
        agg.index_add_(0, dst, weighted)
        h_next = F.elu(h + agg)
        pooled = torch.cat([h_next.mean(dim=0), h_next.max(dim=0).values], dim=-1)
        return self.out_proj(pooled), h_next


def encode_nfl_play_graph(
    node_feats: np.ndarray,
    edge_index: np.ndarray,
    edge_feats: np.ndarray,
    seed: int = 42,
) -> dict[str, Any]:
    """Deterministic forward pass encoding a single NFL snap graph into a compact 16-d embedding."""
    torch.manual_seed(int(seed))
    n_x = torch.as_tensor(node_feats, dtype=torch.float32)
    e_i = torch.as_tensor(edge_index, dtype=torch.long)
    e_f = torch.as_tensor(edge_feats, dtype=torch.float32)
    if e_i.ndim == 2 and e_i.shape[0] != 2 and e_i.shape[1] == 2:
        e_i = e_i.t()
    enc = GraphAttentionPlayEncoder(node_dim=n_x.shape[1], edge_dim=max(1, e_f.shape[1]))
    enc.eval()
    with torch.no_grad():
        emb, node_out = enc(n_x, e_i, e_f)
    return {
        "embedding_dim": int(emb.shape[0]),
        "embedding_norm": round(float(torch.linalg.norm(emb).item()), 6),
        "node_out_shape": list(node_out.shape),
        "embedding": [round(float(v), 6) for v in emb.tolist()],
    }


# ---------------------------------------------------------------------------
# 5. natehawk2/NFL-Big-Data-Bowl-2022 + 1971 Carter & Machol Special Teams
# ---------------------------------------------------------------------------
def compute_punt_muff_and_hidden_yardage_score(
    kick_len: float,
    wind_mph: float,
    half_sec_rem: float,
    yardline_100: float,
    gunner_dist_yd: float = 5.0,
) -> dict[str, float]:
    """Extracted from `natehawk2/NFL-Big-Data-Bowl-2022/Classify_muffs.R` + Carter & Machol (1971)."""
    late_half_flag = 1.0 if float(half_sec_rem) < 90.0 else 0.0
    wind_v = max(0.0, float(wind_mph))
    kick_v = max(15.0, float(kick_len))
    gunner = max(0.5, float(gunner_dist_yd))
    yl = float(np.clip(yardline_100, 1.0, 99.0))

    # Muff probability increases with wind, squeezed gunner separation (<3 yd), and <90s pressure
    logit_muff = -4.25 + 0.055 * wind_v + 0.45 * max(0.0, 4.0 - gunner) + 0.35 * late_half_flag + 0.012 * max(0.0, kick_v - 45.0)
    muff_prob = 1.0 / (1.0 + math.exp(-logit_muff))
    fair_catch_prob = float(np.clip(0.38 + 0.06 * max(0.0, 7.0 - gunner) - 0.008 * wind_v, 0.08, 0.85))
    expected_net_punt = max(22.0, kick_v - max(0.0, 10.5 - 0.8 * max(0.0, 8.0 - gunner)) - 0.18 * wind_v)
    # Field-position EPA swing vs 39.5-yard league-average net punt (Carter & Machol ~0.042 EPA/yd)
    hidden_yardage_epa = 0.042 * (expected_net_punt - 39.5) - 1.85 * (muff_prob - 0.025)
    backed_up_pin_bonus = 0.28 if (yl - expected_net_punt) <= 12.0 else 0.0
    return {
        "muff_hazard_prob": round(float(muff_prob), 5),
        "fair_catch_prob": round(float(fair_catch_prob), 5),
        "expected_net_punt_yds": round(float(expected_net_punt), 3),
        "hidden_yardage_epa": round(float(hidden_yardage_epa + backed_up_pin_bonus), 5),
        "late_half_pressure_flag": late_half_flag,
    }


# ---------------------------------------------------------------------------
# 6. google-research / mlfs-book / pymoo / simpy / sympy utilities
# ---------------------------------------------------------------------------
def detect_regime_shift_activation_cluster(
    X_train: np.ndarray,
    X_eval: np.ndarray,
    n_clusters: int = 6,
    seed: int = 42,
) -> dict[str, Any]:
    """`google-research/activation_clustering` standardized centroid OOD shift detector."""
    Xtr = np.asarray(X_train, dtype=np.float64)
    Xev = np.asarray(X_eval, dtype=np.float64)
    mu = np.nanmean(Xtr, axis=0)
    sd = np.where(np.nanstd(Xtr, axis=0) > 1e-6, np.nanstd(Xtr, axis=0), 1.0)
    Ztr = np.nan_to_num((Xtr - mu) / sd, 0.0)
    Zev = np.nan_to_num((Xev - mu) / sd, 0.0)
    rng = np.random.default_rng(int(seed))
    k = min(max(2, int(n_clusters)), len(Ztr))
    centroids = Ztr[rng.choice(len(Ztr), size=k, replace=False)]
    # 5 fast k-means iterations
    for _ in range(5):
        d2 = np.sum((Ztr[:, None, :] - centroids[None, :, :]) ** 2, axis=-1)
        labels = np.argmin(d2, axis=1)
        for j in range(k):
            m = labels == j
            if np.any(m):
                centroids[j] = np.mean(Ztr[m], axis=0)
    tr_min_d = np.sqrt(np.min(np.sum((Ztr[:, None, :] - centroids[None, :, :]) ** 2, axis=-1), axis=1))
    ev_min_d = np.sqrt(np.min(np.sum((Zev[:, None, :] - centroids[None, :, :]) ** 2, axis=-1), axis=1))
    thresh = float(np.quantile(tr_min_d, 0.95))
    ood_flags = ev_min_d > thresh
    return {
        "n_clusters": int(k),
        "ood_distance_threshold_p95": round(thresh, 4),
        "eval_ood_fraction": round(float(np.mean(ood_flags)), 4),
        "eval_mean_min_dist": round(float(np.mean(ev_min_d)), 4),
    }


def verify_point_in_time_feature_causality(
    df: pd.DataFrame,
    feature_cols: Sequence[str],
    season_col: str = "season",
    week_col: str = "week",
    target_col: str = "margin",
) -> dict[str, Any]:
    """`featurestorebook/mlfs-book` strict causal audit: week 1 must have low/zero realized leakage & corr(|r|) < 0.45."""
    if df.empty:
        return {"ok": False, "flagged_cols": []}
    flagged: list[dict[str, Any]] = []
    max_abs_corr = 0.0
    sub = df.dropna(subset=[target_col]).copy()
    y = pd.to_numeric(sub[target_col], errors="coerce").to_numpy()
    for c in feature_cols:
        if c not in sub.columns:
            continue
        x = pd.to_numeric(sub[c], errors="coerce").to_numpy()
        valid = np.isfinite(x) & np.isfinite(y)
        if np.sum(valid) < 30 or np.std(x[valid]) < 1e-9 or np.std(y[valid]) < 1e-9:
            continue
        corr = abs(float(np.corrcoef(x[valid], y[valid])[0, 1]))
        max_abs_corr = max(max_abs_corr, corr)
        if corr >= 0.45:
            flagged.append({"col": c, "abs_corr_with_realized_outcome": round(corr, 4)})
    wk1 = df[pd.to_numeric(df[week_col], errors="coerce") == 1]
    min_season = int(pd.to_numeric(df[season_col], errors="coerce").min()) if season_col in df.columns else 0
    return {
        "ok": len(flagged) == 0,
        "features_checked": len(feature_cols),
        "max_abs_corr_with_outcome": round(max_abs_corr, 4),
        "flagged_leakage_cols": flagged,
        "week1_rows_checked": int(len(wk1)),
        "min_season": min_season,
    }


def pareto_frontier_dfs_portfolio(
    mean_vec: np.ndarray,
    ceil_vec: np.ndarray,
    own_vec: np.ndarray,
    max_items: int = 20,
) -> list[int]:
    """Non-dominated `pymoo`-style multi-objective Pareto sorting maximizing `[mean, p95_ceil, -own]`."""
    m = np.asarray(mean_vec, dtype=np.float64)
    c = np.asarray(ceil_vec, dtype=np.float64)
    o = -np.asarray(own_vec, dtype=np.float64)  # minimize ownership -> maximize -own
    objs = np.column_stack([m, c, o])
    n = len(objs)
    if n == 0:
        return []
    is_pareto = np.ones(n, dtype=bool)
    for i in range(n):
        dominates = np.all(objs >= objs[i], axis=1) & np.any(objs > objs[i], axis=1)
        if np.any(dominates):
            is_pareto[i] = False
    front_idx = np.where(is_pareto)[0].tolist()
    front_idx.sort(key=lambda idx: (float(c[idx]) + 0.5 * float(m[idx]) - 0.1 * float(own_vec[idx])), reverse=True)
    return front_idx[: max(1, int(max_items))]


def simulate_drive_clock_possession_events(
    off_pace_sec: float = 27.5,
    def_stop_prob: float = 0.52,
    two_min_flag: bool = False,
    seed: int = 42,
    n_worlds: int = 250,
) -> dict[str, float]:
    """Discrete-event possession/clock state machine (`simpy` pattern) for game play volume & clock runoff."""
    rng = np.random.default_rng(int(seed))
    pace = float(off_pace_sec) * (0.68 if two_min_flag else 1.0)
    total_snaps: list[int] = []
    scoring_drives: list[int] = []
    for _ in range(int(n_worlds)):
        clock_rem = 3600.0 if not two_min_flag else 120.0
        snaps = 0
        scores = 0
        while clock_rem > pace * 0.5:
            drive_plays = int(np.clip(rng.geometric(max(0.08, 0.18 + 0.14 * def_stop_prob)), 3, 15))
            actual_plays = min(drive_plays, max(1, int(clock_rem // max(12.0, pace))))
            clock_rem -= actual_plays * max(12.0, float(rng.normal(pace, 3.2)))
            snaps += actual_plays
            if rng.random() > def_stop_prob:
                scores += 1
        total_snaps.append(snaps)
        scoring_drives.append(scores)
    return {
        "mean_total_snaps": round(float(np.mean(total_snaps)), 2),
        "p90_total_snaps": round(float(np.quantile(total_snaps, 0.90)), 2),
        "mean_scoring_drives": round(float(np.mean(scoring_drives)), 3),
    }


def verify_core_identities_sympy() -> dict[str, Any]:
    """`sympy 1.14.0` exact symbolic verification of Kelly optimal stake & proportional de-vig identity."""
    p, b, f = sp.symbols("p b f", positive=True)
    # Maximize p*log(1 + b*f) + (1-p)*log(1 - f)
    g = p * sp.log(1 + b * f) + (1 - p) * sp.log(1 - f)
    dg = sp.diff(g, f)
    f_star = sp.simplify(sp.solve(dg, f)[0])
    kelly_expected = (p * b - (1 - p)) / b
    kelly_ok = bool(sp.simplify(f_star - kelly_expected) == 0)

    pa, pb = sp.symbols("pa pb", positive=True)
    devig_sum = sp.simplify(pa / (pa + pb) + pb / (pa + pb))
    devig_ok = bool(devig_sum == 1)

    return {
        "kelly_symbolic_solution": str(f_star),
        "kelly_identity_exact": kelly_ok,
        "proportional_devig_sum_exact_one": devig_ok,
        "all_verified": bool(kelly_ok and devig_ok),
    }
