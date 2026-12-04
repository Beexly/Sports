"""
intelligence/nba/nba_hmnn_venn_abers_and_csp.py

NBA Wave 2 Calibration, FWL, HMNN, Venn-Abers, CIR, TA-CQR, 5-Pool CSP,
Conformal PID, and Betting Martingale e-Process Module.

Implements:
  - 4-Block Cascading FWL (BK-579P) + effective degrees of freedom df_eff (BK-582)
    + Layer-1 offset_logit_fuse (BK-581)
  - 3-Head NbaSequentialHMNNFilter (high_altitude_den_uta, b2b_road_fatigue,
    standard_indoor) with DropConnect 90% credible interval [p_low_90, p_high_90]
  - Cross-Venn-Abers [p0, p1] (BK-501) with p_va = p1 / (1 - p0 + p1)
  - Swap-Antisymmetric Beta calibration (BK-579: f(1 - p) = 1 - f(p))
  - Centered Isotonic Regression (CIR) + SmoothECE (BK-580)
  - Asymmetric Time-Adaptive CQR (TA-CQR, BK-583)
  - 5-Pool Conformal Seasonal Pools (BK-596)
  - Conformal PID + Betting Martingale e-Process (BK-592)

Pure 7-bit ASCII only.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import math
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np


NBA_ALTITUDE_TEAMS: frozenset[str] = frozenset({"DEN", "UTA", "UTAH"})

NBA_HMNN_REGIME_HEADS: Tuple[str, str, str] = (
    "high_altitude_den_uta",
    "b2b_road_fatigue",
    "standard_indoor",
)

NBA_SEASONAL_POOL_NAMES: Tuple[str, ...] = (
    "opening_month_pool",
    "midseason_grind_pool",
    "trade_deadline_post_asb_pool",
    "playoff_push_seed_pool",
    "b2b_altitude_stress_pool",
)


def _clip_prob(p: float, eps: float = 1e-6) -> float:
    return max(eps, min(1.0 - eps, float(p)))


def _sigmoid(x: float) -> float:
    if x >= 0.0:
        z = math.exp(-min(x, 40.0))
        return 1.0 / (1.0 + z)
    z = math.exp(max(x, -40.0))
    return z / (1.0 + z)


def _logit(p: float, eps: float = 1e-6) -> float:
    pc = _clip_prob(p, eps=eps)
    return math.log(pc / (1.0 - pc))


def _sigmoid_vec(x: np.ndarray) -> np.ndarray:
    xc = np.clip(x, -40.0, 40.0)
    return 1.0 / (1.0 + np.exp(-xc))


def _logit_vec(p: np.ndarray, eps: float = 1e-6) -> np.ndarray:
    pc = np.clip(p, eps, 1.0 - eps)
    return np.log(pc / (1.0 - pc))


# ============================================================================
# 1. 4-Block Cascading FWL (BK-579P) + df_eff (BK-582) + offset_logit_fuse (BK-581)
# ============================================================================


def fit_predict_4block_cascading_fwl(
    X_blocks_train: Sequence[Sequence[Sequence[float]] | np.ndarray],
    y_train: Sequence[int | float] | np.ndarray,
    X_blocks_query: Sequence[Sequence[Sequence[float]] | np.ndarray],
    *,
    offset_logit_train: Optional[Sequence[float] | np.ndarray] = None,
    offset_logit_query: Optional[Sequence[float] | np.ndarray] = None,
    l2_blocks: Tuple[float, float, float, float] = (14.0, 45.0, 75.0, 110.0),
    fwl_ridge: float = 1.0,
    bll_tau: float = 0.50,
    zero_intercept: bool = False,
) -> Dict[str, Any]:
    """
    BK-579P: 4-Block Cascading Frisch-Waugh-Lovell (FWL) Block-Ridge Logistic Model
    with BK-582 effective degrees of freedom (df_eff) and Bai-Lee-Liang deflation.

    Blocks (in causal SNR order):
      Block 0: efficiency_backbone (net rating, eFG, TOV, OREB)
      Block 1: fatigue_travel (B2B, rest, 3-in-4, timezone)
      Block 2: coaching_scheme (pace, 5-zone shot diet, ref crew)
      Block 3: interactions_aux (regime/altitude/spread interactions)
    """
    if len(X_blocks_train) != 4 or len(X_blocks_query) != 4:
        raise ValueError("fit_predict_4block_cascading_fwl requires exactly 4 feature blocks.")
    if len(l2_blocks) != 4:
        raise ValueError("l2_blocks must have length 4.")

    y = np.array([1.0 if float(v) >= 0.5 else 0.0 for v in y_train], dtype=np.float64)
    n = int(y.shape[0])
    if n < 8:
        raise ValueError("y_train must have at least 8 samples.")

    X_tr_list = [np.asarray(b, dtype=np.float64) for b in X_blocks_train]
    X_q_list = [np.asarray(b, dtype=np.float64) for b in X_blocks_query]
    n_q = int(X_q_list[0].shape[0])

    for idx in range(4):
        if X_tr_list[idx].ndim != 2 or X_q_list[idx].ndim != 2:
            raise ValueError(f"Block {idx} must be 2D.")
        if X_tr_list[idx].shape[0] != n:
            raise ValueError(f"Train block {idx} row count mismatch.")
        if X_q_list[idx].shape[0] != n_q or X_q_list[idx].shape[1] != X_tr_list[idx].shape[1]:
            raise ValueError(f"Query block {idx} shape mismatch.")

    off_tr = (
        np.zeros(n, dtype=np.float64)
        if offset_logit_train is None
        else np.asarray(offset_logit_train, dtype=np.float64)
    )
    off_q = (
        np.zeros(n_q, dtype=np.float64)
        if offset_logit_query is None
        else np.asarray(offset_logit_query, dtype=np.float64)
    )
    if off_tr.shape != (n,) or off_q.shape != (n_q,):
        raise ValueError("offset_logit_train / offset_logit_query shape mismatch.")

    Z_tr_raw: List[np.ndarray] = []
    Z_q_raw: List[np.ndarray] = []
    for X_tr, X_q in zip(X_tr_list, X_q_list):
        if zero_intercept:
            mu = np.zeros(X_tr.shape[1], dtype=np.float64)
            sd = np.sqrt(np.mean(X_tr * X_tr, axis=0))
        else:
            mu = np.mean(X_tr, axis=0)
            sd = np.std(X_tr, axis=0)
        sd = np.where(sd < 1e-8, 1.0, sd)
        Z_tr_raw.append(np.clip((X_tr - mu) / sd, -4.0, 4.0))
        Z_q_raw.append(np.clip((X_q - mu) / sd, -4.0, 4.0))

    b0 = 0.0 if zero_intercept else _logit(float(np.clip(np.mean(y), 0.1, 0.9)))
    cum_eta_tr = off_tr + b0
    cum_eta_q = off_q + b0

    U_tr_blocks: List[np.ndarray] = []
    U_q_blocks: List[np.ndarray] = []
    weights_blocks: List[List[float]] = []
    gam = max(1e-3, float(fwl_ridge))

    for blk_idx in range(4):
        lam_b = max(0.1, float(l2_blocks[blk_idx]))
        Z_tr = Z_tr_raw[blk_idx]
        Z_q = Z_q_raw[blk_idx]

        if blk_idx == 0:
            Z_perp_tr = Z_tr
            Z_perp_q = Z_q
        else:
            U_prev_tr = np.hstack(U_tr_blocks)
            U_prev_q = np.hstack(U_q_blocks)
            p_prev = U_prev_tr.shape[1]
            gram = U_prev_tr.T @ U_prev_tr + gam * np.eye(p_prev, dtype=np.float64)
            proj = np.linalg.solve(gram, U_prev_tr.T @ Z_tr)
            Z_perp_tr = Z_tr - U_prev_tr @ proj
            Z_perp_q = Z_q - U_prev_q @ proj

        p_b = Z_perp_tr.shape[1]
        w_b = np.zeros(p_b, dtype=np.float64)
        lr_b = min(0.25, 2.0 / (lam_b / max(1, n) + 2.0))
        for _ in range(180):
            eta = np.clip(cum_eta_tr + Z_perp_tr @ w_b, -25.0, 25.0)
            prob = _sigmoid_vec(eta)
            err = prob - y
            grad_w = (Z_perp_tr.T @ err + lam_b * w_b) / float(n)
            w_next = w_b - lr_b * grad_w
            if blk_idx == 0 and not zero_intercept:
                b0_step = lr_b * float(np.mean(err))
                b0 -= b0_step
                cum_eta_tr -= b0_step
                cum_eta_q -= b0_step
            if float(np.max(np.abs(w_next - w_b))) < 1e-9:
                w_b = w_next
                break
            w_b = w_next

        cum_eta_tr = cum_eta_tr + Z_perp_tr @ w_b
        cum_eta_q = cum_eta_q + Z_perp_q @ w_b
        U_tr_blocks.append(Z_perp_tr)
        U_q_blocks.append(Z_perp_q)
        weights_blocks.append([round(float(v), 8) for v in w_b])

    # BK-582: Effective degrees of freedom df_eff across the 4 orthogonalized blocks
    p_final_tr = _sigmoid_vec(cum_eta_tr)
    v_diag = np.maximum(1e-6, p_final_tr * (1.0 - p_final_tr))
    df_blocks: List[float] = []
    for blk_idx, U_b in enumerate(U_tr_blocks):
        lam_b = max(0.1, float(l2_blocks[blk_idx]))
        eig_b = np.linalg.eigvalsh((U_b.T * v_diag) @ U_b)
        eig_pos = np.maximum(0.0, eig_b)
        df_b = float(np.sum(eig_pos / (eig_pos + lam_b)))
        df_blocks.append(round(df_b, 6))

    df_eff = float(sum(df_blocks) + (0.0 if zero_intercept else 1.0))
    kappa_bll = 1.0 / math.sqrt(1.0 + max(0.0, float(bll_tau)) * df_eff / max(1.0, float(n)))

    deflated_tr = kappa_bll * (cum_eta_tr - off_tr) + off_tr
    deflated_q = kappa_bll * (cum_eta_q - off_q) + off_q
    probs_tr = [round(_clip_prob(_sigmoid(float(v)), 1e-5), 8) for v in deflated_tr]
    probs_q = [round(_clip_prob(_sigmoid(float(v)), 1e-5), 8) for v in deflated_q]

    # Cross-block covariance reduction check
    max_cov_before = 0.0
    max_cov_after = 0.0
    for i in range(4):
        for j in range(i + 1, 4):
            cb = float(np.max(np.abs(Z_tr_raw[i].T @ Z_tr_raw[j]) / float(n)))
            ca = float(np.max(np.abs(U_tr_blocks[i].T @ U_tr_blocks[j]) / float(n)))
            max_cov_before = max(max_cov_before, cb)
            max_cov_after = max(max_cov_after, ca)

    return {
        "kernel_id": "BK-579P",
        "df_eff_kernel_id": "BK-582",
        "n_train": n,
        "n_query": n_q,
        "intercept": round(float(b0), 8),
        "weights_blocks": weights_blocks,
        "df_blocks": df_blocks,
        "df_eff": round(df_eff, 6),
        "bll_deflation_kappa": round(kappa_bll, 8),
        "max_cross_block_cov_before_fwl": round(max_cov_before, 8),
        "max_cross_block_cov_after_fwl": round(max_cov_after, 8),
        "train_deflated_logits": [round(float(v), 8) for v in deflated_tr],
        "train_probs": probs_tr,
        "query_deflated_logits": [round(float(v), 8) for v in deflated_q],
        "query_probs": probs_q,
    }


def offset_logit_fuse(
    p_market_shin: float,
    p_model_cal: float,
    weight: float = 0.20,
    *,
    b0: float = 0.0,
    max_weight: float = 0.28,
    df_eff_kappa: float = 1.0,
    lineup_confirmed: bool = True,
    injury_divergence_threshold: float = 0.65,
) -> Dict[str, Any]:
    """
    BK-581: Layer-1 Offset-Logit Market Fusion.

    Ends the 22.4% divergence quarantine blowup by fusing shrunk causal
    residuals onto the Shin-devigged market logit rather than unanchored replacement:
      logit(p_fused) = b0 + logit(p_market_shin) + w_eff * (logit(p_model_cal) - logit(p_market_shin))
    Enforces max_weight <= 0.28 (market_weight >= 0.72).
    """
    pm = float(p_market_shin)
    pd = float(p_model_cal)
    if not (math.isfinite(pm) and 0.0 <= pm <= 1.0):
        raise ValueError(f"p_market_shin must lie in [0.0, 1.0], got {p_market_shin!r}.")
    if not (math.isfinite(pd) and 0.0 <= pd <= 1.0):
        raise ValueError(f"p_model_cal must lie in [0.0, 1.0], got {p_model_cal!r}.")

    cap = min(0.28, max(0.0, float(max_weight)))
    kappa = max(0.0, min(1.0, float(df_eff_kappa)))
    w_req = max(0.0, min(cap, float(weight) * kappa))

    logit_mkt = _logit(pm, eps=1e-5)
    logit_model = _logit(pd, eps=1e-5)
    delta_logit = logit_model - logit_mkt

    shock_triggered = (not bool(lineup_confirmed)) and (
        abs(delta_logit) >= float(injury_divergence_threshold)
    )
    if shock_triggered:
        w_eff = 0.0
        guard_reason: Optional[str] = "UNCONFIRMED_LINEUP_SHOCK_SHRINK_TO_MARKET"
    else:
        w_eff = w_req
        guard_reason = None

    eta_fused = float(b0) + logit_mkt + w_eff * delta_logit
    p_fused = _clip_prob(_sigmoid(eta_fused), eps=1e-5)

    return {
        "kernel_id": "BK-581",
        "p_fused": round(p_fused, 8),
        "p_market_shin": round(pm, 8),
        "p_model_cal": round(pd, 8),
        "logit_market": round(logit_mkt, 8),
        "logit_model": round(logit_model, 8),
        "delta_logit": round(delta_logit, 8),
        "w_requested": round(w_req, 8),
        "w_eff": round(w_eff, 8),
        "market_weight": round(1.0 - w_eff, 8),
        "df_eff_kappa": round(kappa, 8),
        "b0": round(float(b0), 8),
        "max_weight_cap": round(cap, 8),
        "lineup_confirmed": bool(lineup_confirmed),
        "lineup_shock_triggered": shock_triggered,
        "guard_reason": guard_reason,
    }


# ============================================================================
# 2. 3-Head NbaSequentialHMNNFilter with DropConnect 90% Credible Interval
# ============================================================================


@dataclass
class NbaTeamLatentState:
    off_rtg_mean: float = 113.0
    off_rtg_var: float = 16.0
    def_rtg_mean: float = 113.0
    def_rtg_var: float = 16.0
    pace_mean: float = 99.0
    net_margin_ewma: float = 0.0
    games_seen: int = 0


@dataclass
class NbaRegimeCalibrationHead:
    head_name: str
    slope: float = 0.65
    intercept: float = 0.0
    temperature: float = 1.15

    def apply(self, raw_logit: np.ndarray | float) -> np.ndarray:
        arr = np.asarray(raw_logit, dtype=np.float64)
        scaled = (self.slope * arr + self.intercept) / max(0.5, float(self.temperature))
        return np.clip(_sigmoid_vec(scaled), 0.02, 0.98)


@dataclass
class NbaSequentialHMNNFilter:
    """
    Causal Bayesian NBA team state filter with DropConnect posterior sampling
    and 3 split regime calibration heads:
      - high_altitude_den_uta
      - b2b_road_fatigue
      - standard_indoor
    """

    decay: float = 0.84
    obs_noise_var: float = 18.0
    weights: np.ndarray = field(
        default_factory=lambda: np.array([0.085, 0.035, 0.055, 0.120, 0.140, 0.110], dtype=np.float64)
    )
    bias: float = 0.08
    high_altitude_head: NbaRegimeCalibrationHead = field(
        default_factory=lambda: NbaRegimeCalibrationHead(
            head_name="high_altitude_den_uta", slope=0.72, intercept=0.06, temperature=1.10
        )
    )
    b2b_fatigue_head: NbaRegimeCalibrationHead = field(
        default_factory=lambda: NbaRegimeCalibrationHead(
            head_name="b2b_road_fatigue", slope=0.62, intercept=0.02, temperature=1.22
        )
    )
    standard_indoor_head: NbaRegimeCalibrationHead = field(
        default_factory=lambda: NbaRegimeCalibrationHead(
            head_name="standard_indoor", slope=0.68, intercept=0.0, temperature=1.14
        )
    )
    team_states: Dict[str, NbaTeamLatentState] = field(default_factory=dict)

    def get_state(self, team: str) -> NbaTeamLatentState:
        key = str(team).strip().upper()
        if key not in self.team_states:
            self.team_states[key] = NbaTeamLatentState()
        return self.team_states[key]

    def select_regime_head(
        self,
        home_team: str,
        away_team: str,
        *,
        is_home_b2b: bool = False,
        is_away_b2b: bool = False,
        rest_diff: float = 0.0,
        neutral_site: bool = False,
    ) -> str:
        ht = str(home_team).strip().upper()
        at = str(away_team).strip().upper()
        if (not neutral_site) and (ht in NBA_ALTITUDE_TEAMS) and (at not in NBA_ALTITUDE_TEAMS):
            return "high_altitude_den_uta"
        if bool(is_home_b2b) or bool(is_away_b2b) or abs(float(rest_diff)) >= 1.5:
            return "b2b_road_fatigue"
        return "standard_indoor"

    def _get_head_obj(self, head_name: str) -> NbaRegimeCalibrationHead:
        if head_name == "high_altitude_den_uta":
            return self.high_altitude_head
        if head_name == "b2b_road_fatigue":
            return self.b2b_fatigue_head
        return self.standard_indoor_head

    def update_game(
        self,
        home_team: str,
        away_team: str,
        home_pts: float,
        away_pts: float,
        possessions: float = 99.0,
        home_spread: float = 0.0,
    ) -> None:
        """Strictly causal post-game Bayesian Kalman-style update."""
        poss = max(70.0, float(possessions))
        h_ortg = 100.0 * float(home_pts) / poss
        a_ortg = 100.0 * float(away_pts) / poss
        margin = float(home_pts) - float(away_pts)
        ats_margin = margin + float(home_spread)

        hs = self.get_state(home_team)
        aws = self.get_state(away_team)

        for st, ortg_obs, drtg_obs, m_obs in (
            (hs, h_ortg, a_ortg, ats_margin),
            (aws, a_ortg, h_ortg, -ats_margin),
        ):
            prior_o_var = st.off_rtg_var / max(0.5, self.decay)
            k_o = prior_o_var / (prior_o_var + self.obs_noise_var)
            st.off_rtg_mean = st.off_rtg_mean + k_o * (ortg_obs - st.off_rtg_mean)
            st.off_rtg_var = max(2.0, (1.0 - k_o) * prior_o_var)

            prior_d_var = st.def_rtg_var / max(0.5, self.decay)
            k_d = prior_d_var / (prior_d_var + self.obs_noise_var)
            st.def_rtg_mean = st.def_rtg_mean + k_d * (drtg_obs - st.def_rtg_mean)
            st.def_rtg_var = max(2.0, (1.0 - k_d) * prior_d_var)

            st.pace_mean = 0.15 * poss + 0.85 * st.pace_mean
            st.net_margin_ewma = 0.18 * m_obs + 0.82 * st.net_margin_ewma
            st.games_seen += 1

    def build_matchup_features(
        self,
        home_team: str,
        away_team: str,
        *,
        spread_line: float = 0.0,
        is_home_b2b: bool = False,
        is_away_b2b: bool = False,
        rest_diff: float = 0.0,
        neutral_site: bool = False,
    ) -> Tuple[np.ndarray, str]:
        h = self.get_state(home_team)
        a = self.get_state(away_team)
        head_name = self.select_regime_head(
            home_team,
            away_team,
            is_home_b2b=is_home_b2b,
            is_away_b2b=is_away_b2b,
            rest_diff=rest_diff,
            neutral_site=neutral_site,
        )
        exp_w = min(1.0, min(h.games_seen, a.games_seen) / 8.0)
        h_net = h.off_rtg_mean - h.def_rtg_mean
        a_net = a.off_rtg_mean - a.def_rtg_mean
        net_diff_vs_spread = exp_w * ((h_net - a_net) + float(spread_line) * 0.90)
        off_matchup = exp_w * ((h.off_rtg_mean - a.def_rtg_mean) - (a.off_rtg_mean - h.def_rtg_mean))
        ats_mom = exp_w * (h.net_margin_ewma - a.net_margin_ewma) / 10.0
        b2b_edge = (1.0 if is_away_b2b else 0.0) - (1.0 if is_home_b2b else 0.0)
        alt_flag = 1.0 if head_name == "high_altitude_den_uta" else 0.0
        rest_adv = float(np.clip(float(rest_diff) / 2.0, -1.5, 1.5))

        feats = np.array(
            [
                float(np.clip(net_diff_vs_spread, -18.0, 18.0)),
                float(np.clip(off_matchup, -18.0, 18.0)),
                float(np.clip(ats_mom, -1.5, 1.5)),
                float(b2b_edge),
                float(alt_flag),
                float(rest_adv),
            ],
            dtype=np.float64,
        )
        return feats, head_name

    def predict_game_posterior(
        self,
        home_team: str,
        away_team: str,
        *,
        spread_line: float = 0.0,
        is_home_b2b: bool = False,
        is_away_b2b: bool = False,
        rest_diff: float = 0.0,
        neutral_site: bool = False,
        n_samples: int = 200,
        drop_prob: float = 0.18,
        seed: int = 42,
    ) -> Dict[str, Any]:
        """Predict win/cover posterior with DropConnect 90% credible interval [p_low_90, p_high_90]."""
        feats, head_name = self.build_matchup_features(
            home_team,
            away_team,
            spread_line=spread_line,
            is_home_b2b=is_home_b2b,
            is_away_b2b=is_away_b2b,
            rest_diff=rest_diff,
            neutral_site=neutral_site,
        )
        head = self._get_head_obj(head_name)
        h = self.get_state(home_team)
        a = self.get_state(away_team)
        min_gp = min(h.games_seen, a.games_seen)

        ns = max(40, int(n_samples))
        exp_w = min(1.0, float(min_gp) / 8.0)
        dp = max(0.01, min(0.5, float(drop_prob) * (1.0 - 0.85 * exp_w)))
        rng = np.random.default_rng(int(seed))

        keep_prob = max(0.2, 1.0 - dp)
        masks = (rng.random((ns, self.weights.shape[0])) < keep_prob).astype(np.float64) / keep_prob
        post_sd = 0.45 / math.sqrt(1.0 + 1.25 * float(min_gp))
        noise = rng.normal(0.0, post_sd, size=ns)

        raw_logits = self.bias + (masks * self.weights[None, :]) @ feats + noise
        probs = head.apply(raw_logits)

        p_mean = float(np.mean(probs))
        p_low_90 = float(np.percentile(probs, 5.0))
        p_high_90 = float(np.percentile(probs, 95.0))

        return {
            "regime_head": head_name,
            "p_mean": round(p_mean, 6),
            "p_low_90": round(p_low_90, 6),
            "p_high_90": round(p_high_90, 6),
            "credible_width_90": round(max(0.0, p_high_90 - p_low_90), 6),
            "epistemic_std": round(float(np.std(probs, ddof=1)), 6),
            "raw_logit_mean": round(float(np.mean(raw_logits)), 6),
            "min_games_seen": int(min_gp),
        }


# ============================================================================
# 3. Cross-Venn-Abers [p0, p1] (BK-501)
# ============================================================================


def _pava_isotonic_non_decreasing(
    scores: Sequence[float],
    labels: Sequence[float],
    weights: Optional[Sequence[float]] = None,
) -> Tuple[List[float], List[float], List[float]]:
    """Pool Adjacent Violators Algorithm (PAVA) returning (block_min, block_max, block_val)."""
    n = len(scores)
    if n == 0:
        return [], [], []
    w_arr = [1.0] * n if weights is None else [max(1e-9, float(w)) for w in weights]
    order = sorted(range(n), key=lambda i: (float(scores[i]), float(labels[i])))

    blocks: List[List[float]] = []  # [s_min, s_max, sum_wy, sum_w]
    for idx in order:
        s_i = float(scores[idx])
        y_i = float(labels[idx])
        w_i = w_arr[idx]
        blocks.append([s_i, s_i, w_i * y_i, w_i])
        while len(blocks) >= 2:
            b1 = blocks[-2]
            b2 = blocks[-1]
            v1 = b1[2] / b1[3]
            v2 = b2[2] / b2[3]
            if v1 > v2 + 1e-12:
                b1[0] = min(b1[0], b2[0])
                b1[1] = max(b1[1], b2[1])
                b1[2] += b2[2]
                b1[3] += b2[3]
                blocks.pop()
            else:
                break

    b_min = [b[0] for b in blocks]
    b_max = [b[1] for b in blocks]
    b_val = [b[2] / b[3] for b in blocks]
    return b_min, b_max, b_val


def _eval_pava_at_score(
    b_min: Sequence[float],
    b_max: Sequence[float],
    b_val: Sequence[float],
    q: float,
) -> float:
    if not b_val:
        return 0.5
    qf = float(q)
    if qf <= b_min[0]:
        return float(b_val[0])
    if qf >= b_max[-1]:
        return float(b_val[-1])
    for lo, hi, val in zip(b_min, b_max, b_val):
        if lo <= qf <= hi:
            return float(val)
    for k in range(len(b_val) - 1):
        if b_max[k] < qf < b_min[k + 1]:
            return 0.5 * (float(b_val[k]) + float(b_val[k + 1]))
    return float(b_val[-1])


def cross_venn_abers_calibrate(
    cal_scores: Sequence[float],
    cal_labels: Sequence[int | float],
    query_scores: Sequence[float],
    fold_ids: Optional[Sequence[int]] = None,
    pseudo_weight: float = 1.0,
) -> Dict[str, Any]:
    """
    BK-501: Inductive & K-Fold Cross-Venn-Abers (CVAP) multiprobability calibrator.
    Produces exact [p0, p1] bounds and minimax log-loss point estimate:
      p_va = p1 / (1 - p0 + p1)
    """
    s_base = [float(s) for s in cal_scores]
    y_base = [1.0 if float(y) >= 0.5 else 0.0 for y in cal_labels]
    if len(s_base) < 4 or len(s_base) != len(y_base):
        raise ValueError("cross_venn_abers_calibrate requires >= 4 equal-length scores and labels.")
    pw = max(0.25, float(pseudo_weight))

    distinct_folds: List[int] = []
    if fold_ids is not None and len(fold_ids) == len(s_base):
        distinct_folds = sorted({int(f) for f in fold_ids})

    use_cvap = len(distinct_folds) >= 2 and all(
        sum(1 for f in (fold_ids or []) if int(f) == fk) >= 3 for fk in distinct_folds
    )

    p0_out: List[float] = []
    p1_out: List[float] = []
    p_va_out: List[float] = []
    width_out: List[float] = []

    for q_raw in query_scores:
        q = float(q_raw)
        if not use_cvap:
            w_aug = [1.0] * len(s_base) + [pw]
            bmin0, bmax0, bval0 = _pava_isotonic_non_decreasing(s_base + [q], y_base + [0.0], w_aug)
            bmin1, bmax1, bval1 = _pava_isotonic_non_decreasing(s_base + [q], y_base + [1.0], w_aug)
            p0 = _clip_prob(_eval_pava_at_score(bmin0, bmax0, bval0, q), 1e-5)
            p1 = _clip_prob(_eval_pava_at_score(bmin1, bmax1, bval1, q), 1e-5)
        else:
            log_p0_sum = 0.0
            log_1mp1_sum = 0.0
            k_used = 0
            for fk in distinct_folds:
                idx_k = [i for i, f in enumerate(fold_ids or []) if int(f) == fk]
                sk = [s_base[i] for i in idx_k]
                yk = [y_base[i] for i in idx_k]
                wk = [1.0] * len(sk) + [pw]
                bmin0, bmax0, bval0 = _pava_isotonic_non_decreasing(sk + [q], yk + [0.0], wk)
                bmin1, bmax1, bval1 = _pava_isotonic_non_decreasing(sk + [q], yk + [1.0], wk)
                p0_k = _clip_prob(_eval_pava_at_score(bmin0, bmax0, bval0, q), 1e-5)
                p1_k = _clip_prob(_eval_pava_at_score(bmin1, bmax1, bval1, q), 1e-5)
                if p1_k < p0_k:
                    p1_k = p0_k
                log_p0_sum += math.log(p0_k)
                log_1mp1_sum += math.log(max(1e-6, 1.0 - p1_k))
                k_used += 1
            p0 = _clip_prob(math.exp(log_p0_sum / max(1, k_used)), 1e-5)
            p1 = _clip_prob(1.0 - math.exp(log_1mp1_sum / max(1, k_used)), 1e-5)

        if p1 < p0:
            p1 = p0
        denom = max(1e-9, 1.0 - p0 + p1)
        p_va = _clip_prob(p1 / denom, 1e-5)
        p0_out.append(round(p0, 8))
        p1_out.append(round(p1, 8))
        p_va_out.append(round(p_va, 8))
        width_out.append(round(max(0.0, p1 - p0), 8))

    mean_w = sum(width_out) / max(1, len(width_out))
    return {
        "kernel_id": "BK-501",
        "mode": "cross_venn_abers_geometric" if use_cvap else "inductive_venn_abers_exact",
        "n_calibration": len(s_base),
        "n_folds": len(distinct_folds) if use_cvap else 1,
        "p0_lower": p0_out,
        "p1_upper": p1_out,
        "p_calibrated": p_va_out,
        "epistemic_interval_width": width_out,
        "mean_epistemic_width": round(mean_w, 8),
        "monotone_non_decreasing": all(
            p_va_out[i] <= p_va_out[i + 1] + 1e-7
            for i in range(len(p_va_out) - 1)
            if query_scores[i] <= query_scores[i + 1]
        ),
    }


# ============================================================================
# 4. Swap-Antisymmetric Beta Calibration (BK-579)
# ============================================================================


def swap_antisymmetric_beta_calibrate(
    cal_probs: Sequence[float],
    cal_labels: Sequence[int | float],
    query_probs: Sequence[float],
    l2_identity_anchor: float = 2.0,
    max_iter: int = 40,
) -> Dict[str, Any]:
    """
    BK-579: Swap-Antisymmetric Beta Calibration.

    Enforces a = b >= 0.05 and c = 0 in logit(f(p)) = c + a * ln(p) - b * ln(1 - p),
    so logit(f(p)) = a * logit(p) and f(1 - p) = 1 - f(p) holds identically.
    """
    n = len(cal_probs)
    if n < 4 or len(cal_labels) != n:
        raise ValueError("swap_antisymmetric_beta_calibrate requires >= 4 equal-length samples.")
    lam = max(1e-4, float(l2_identity_anchor))
    y = np.array([1.0 if float(v) >= 0.5 else 0.0 for v in cal_labels], dtype=np.float64)
    s = np.array([_clip_prob(float(v), 1e-5) for v in cal_probs], dtype=np.float64)
    z = np.log(s / (1.0 - s))

    a_val = 1.0
    for _ in range(max_iter):
        eta = np.clip(a_val * z, -25.0, 25.0)
        p = _sigmoid_vec(eta)
        grad = float(np.dot(p - y, z) + lam * (a_val - 1.0))
        hess = float(np.dot(p * (1.0 - p), z * z) + lam)
        step = grad / max(1e-9, hess)
        a_next = max(0.05, min(4.0, a_val - step))
        if abs(a_next - a_val) < 1e-9:
            a_val = a_next
            break
        a_val = a_next

    preds: List[float] = []
    for q_raw in query_probs:
        qs = _clip_prob(float(q_raw), 1e-5)
        eta_q = a_val * math.log(qs / (1.0 - qs))
        preds.append(round(_clip_prob(_sigmoid(eta_q), 1e-5), 8))

    return {
        "kernel_id": "BK-579",
        "a_log_p": round(float(a_val), 8),
        "b_neg_log_1mp": round(float(a_val), 8),
        "c_intercept": 0.0,
        "l2_identity_anchor": round(lam, 6),
        "swap_antisymmetric": True,
        "p_calibrated": preds,
    }


# ============================================================================
# 5. Centered Isotonic Regression (CIR) + SmoothECE (BK-580)
# ============================================================================


def centered_isotonic_regression(
    cal_scores: Sequence[float],
    cal_labels: Sequence[int | float],
    query_scores: Sequence[float],
    sample_weight: Optional[Sequence[float]] = None,
) -> Dict[str, Any]:
    """
    Oron & Flournoy (2017) Centered Isotonic Regression (CIR).

    Computes PAVA blocks, places each block's knot at its weighted x-centroid
    (x_bar_k, y_bar_k), and piecewise-linearly interpolates between centroids
    (clamped to boundary block values), eliminating step-function flat jumps.
    """
    n = len(cal_scores)
    if n < 4 or len(cal_labels) != n:
        raise ValueError("centered_isotonic_regression requires >= 4 equal-length samples.")
    w_arr = [1.0] * n if sample_weight is None else [max(1e-9, float(w)) for w in sample_weight]
    order = sorted(range(n), key=lambda i: (float(cal_scores[i]), float(cal_labels[i])))

    # [sum_wx, sum_wy, sum_w]
    blocks: List[List[float]] = []
    for idx in order:
        x_i = float(cal_scores[idx])
        y_i = float(cal_labels[idx])
        w_i = w_arr[idx]
        blocks.append([w_i * x_i, w_i * y_i, w_i])
        while len(blocks) >= 2:
            b1 = blocks[-2]
            b2 = blocks[-1]
            v1 = b1[1] / b1[2]
            v2 = b2[1] / b2[2]
            if v1 >= v2 - 1e-12:
                b1[0] += b2[0]
                b1[1] += b2[1]
                b1[2] += b2[2]
                blocks.pop()
            else:
                break

    x_knots = [b[0] / b[2] for b in blocks]
    y_knots = [_clip_prob(b[1] / b[2], 1e-5) for b in blocks]

    xk_arr = np.asarray(x_knots, dtype=np.float64)
    yk_arr = np.asarray(y_knots, dtype=np.float64)
    q_arr = np.asarray([float(q) for q in query_scores], dtype=np.float64)
    p_cal = np.interp(q_arr, xk_arr, yk_arr)
    p_list = [round(_clip_prob(float(v), 1e-5), 8) for v in p_cal]

    return {
        "method": "centered_isotonic_regression",
        "n_calibration": n,
        "n_blocks": len(x_knots),
        "x_knots": [round(float(x), 8) for x in x_knots],
        "y_knots": [round(float(y), 8) for y in y_knots],
        "p_calibrated": p_list,
        "monotone_non_decreasing": all(
            p_list[i] <= p_list[i + 1] + 1e-7
            for i in range(len(p_list) - 1)
            if query_scores[i] <= query_scores[i + 1]
        ),
    }


def compute_smooth_ece(
    probs: Sequence[float],
    labels: Sequence[int | float],
    bandwidth: Optional[float] = None,
    n_grid: int = 101,
) -> Dict[str, Any]:
    """
    BK-580: Reflected Gaussian-Kernel SmoothECE (Blasiok & Nakkiran ICLR 2024)
    plus Laplace Kernel Calibration Error (STOC 2023).
    """
    n = len(probs)
    if n == 0 or len(labels) != n:
        raise ValueError("compute_smooth_ece requires non-empty equal-length probs and labels.")
    p = np.array([_clip_prob(float(v), 1e-6) for v in probs], dtype=np.float64)
    y = np.array([1.0 if float(v) >= 0.5 else 0.0 for v in labels], dtype=np.float64)
    r = y - p

    bw = float(bandwidth) if bandwidth is not None else max(0.05, min(0.18, 0.5 * (float(n) ** (-1.0 / 3.0))))
    bw = max(0.02, bw)
    g = max(21, int(n_grid))
    grid = np.linspace(0.0, 1.0, g)

    inv_norm = 1.0 / (math.sqrt(2.0 * math.pi) * bw)
    diff0 = (grid[:, None] - p[None, :]) / bw
    diff_left = (grid[:, None] + p[None, :]) / bw
    diff_right = (2.0 - grid[:, None] - p[None, :]) / bw
    K_refl = inv_norm * (
        np.exp(-0.5 * diff0 * diff0)
        + np.exp(-0.5 * diff_left * diff_left)
        + np.exp(-0.5 * diff_right * diff_right)
    )

    smoothed_flux = (K_refl @ r) / float(n)
    abs_flux = np.abs(smoothed_flux)
    dt = 1.0 / float(g - 1)
    sm_ece = float(dt * (0.5 * abs_flux[0] + np.sum(abs_flux[1:-1]) + 0.5 * abs_flux[-1]))

    # Laplace kernel calibration error (O(n^2) for moderate n, subsampled if n > 4000)
    if n > 4000:
        step = max(1, n // 4000)
        p_sub = p[::step]
        r_sub = r[::step]
    else:
        p_sub = p
        r_sub = r
    m_sub = len(p_sub)
    abs_pair = np.abs(p_sub[:, None] - p_sub[None, :])
    K_lap = np.exp(-abs_pair / bw)
    laplace_kce_sq = float((r_sub @ K_lap @ r_sub) / float(m_sub * m_sub))
    laplace_kce = math.sqrt(max(0.0, laplace_kce_sq))

    return {
        "kernel_id": "BK-580",
        "n_samples": n,
        "bandwidth_sigma": round(bw, 6),
        "smooth_ece": round(sm_ece, 8),
        "laplace_kernel_ce": round(laplace_kce, 8),
        "lower_emc_upper_bound_2x": round(2.0 * sm_ece, 8),
    }


# ============================================================================
# 6. Asymmetric Time-Adaptive CQR (TA-CQR, BK-583)
# ============================================================================


def _weighted_quantile(values: np.ndarray, weights: np.ndarray, q: float) -> float:
    order = np.argsort(values, kind="mergesort")
    v_s = values[order]
    w_s = weights[order]
    w_sum = float(np.sum(w_s))
    if w_sum <= 0.0:
        return float(np.quantile(v_s, q))
    cdf = np.cumsum(w_s) / w_sum
    idx = int(np.searchsorted(cdf, float(q), side="left"))
    idx = min(max(0, idx), len(v_s) - 1)
    return float(v_s[idx])


def asymmetric_time_adaptive_cqr(
    cal_q_low: Sequence[float],
    cal_q_high: Sequence[float],
    cal_y: Sequence[float],
    pred_q_low: Sequence[float],
    pred_q_high: Sequence[float],
    *,
    alpha: float = 0.10,
    decay: float = 0.96,
    asym_split: float = 0.50,
    y_test: Optional[Sequence[float]] = None,
) -> Dict[str, Any]:
    """
    BK-583: Asymmetric Time-Adaptive Conformalized Quantile Regression (TA-CQR).

    Uses separate lower (`cal_q_low - cal_y`) and upper (`cal_y - cal_q_high`)
    signed nonconformity scores with exponential time-decay weighting so asymmetric
    NBA stat distributions (PTS/REB/3PM right-skew) receive tighter valid bands.
    """
    ql_c = np.asarray(cal_q_low, dtype=np.float64)
    qh_c = np.asarray(cal_q_high, dtype=np.float64)
    yc = np.asarray(cal_y, dtype=np.float64)
    ql_p = np.asarray(pred_q_low, dtype=np.float64)
    qh_p = np.asarray(pred_q_high, dtype=np.float64)

    n = int(yc.shape[0])
    if n < 5 or ql_c.shape != (n,) or qh_c.shape != (n,):
        raise ValueError("asymmetric_time_adaptive_cqr requires >= 5 matching calibration rows.")
    if ql_p.shape != qh_p.shape or ql_p.ndim != 1 or ql_p.shape[0] == 0:
        raise ValueError("pred_q_low and pred_q_high must be non-empty equal-length 1D arrays.")
    alp = float(alpha)
    if not (0.0 < alp < 1.0):
        raise ValueError("alpha must lie in (0, 1).")

    dec = max(0.50, min(0.9999, float(decay)))
    ages = np.arange(n - 1, -1, -1, dtype=np.float64)
    weights = np.power(dec, ages)
    w_sum = float(np.sum(weights))
    w_sq_sum = float(np.sum(weights * weights))
    n_eff = (w_sum * w_sum) / max(1e-12, w_sq_sum)

    s_low = ql_c - yc
    s_high = yc - qh_c

    split = max(0.10, min(0.90, float(asym_split)))
    q_lvl_low = min(0.999, (1.0 - alp * split) * (1.0 + 1.0 / max(1.0, n_eff)))
    q_lvl_high = min(0.999, (1.0 - alp * (1.0 - split)) * (1.0 + 1.0 / max(1.0, n_eff)))

    q_adj_low = _weighted_quantile(s_low, weights, q_lvl_low)
    q_adj_high = _weighted_quantile(s_high, weights, q_lvl_high)

    lo_out = ql_p - q_adj_low
    hi_out = qh_p + q_adj_high
    # Ensure non-crossing intervals
    hi_out = np.maximum(lo_out, hi_out)
    widths = hi_out - lo_out

    emp_cov: Optional[float] = None
    if y_test is not None:
        yt = np.asarray(y_test, dtype=np.float64)
        if yt.shape != lo_out.shape:
            raise ValueError("y_test length must match pred_q_low.")
        emp_cov = round(float(np.mean((yt >= lo_out) & (yt <= hi_out))), 6)

    return {
        "kernel_id": "BK-583",
        "method": "TA-CQR-Asymmetric",
        "n_calibration": n,
        "alpha": alp,
        "decay": dec,
        "asym_split": split,
        "q_adj_low": round(q_adj_low, 6),
        "q_adj_high": round(q_adj_high, 6),
        "interval_lower": [round(float(v), 6) for v in lo_out],
        "interval_upper": [round(float(v), 6) for v in hi_out],
        "mean_width": round(float(np.mean(widths)), 6),
        "empirical_coverage": emp_cov,
    }


# ============================================================================
# 7. 5-Pool Conformal Seasonal Pools (BK-596)
# ============================================================================


def select_nba_seasonal_pool(
    month: int,
    *,
    is_b2b: bool = False,
    is_altitude: bool = False,
) -> str:
    """Route an NBA game/prop to one of the 5 Conformal Seasonal Pools."""
    if bool(is_b2b) or bool(is_altitude):
        return "b2b_altitude_stress_pool"
    m = int(month)
    if m in (10, 11):
        return "opening_month_pool"
    if m in (12, 1):
        return "midseason_grind_pool"
    if m in (2, 3):
        return "trade_deadline_post_asb_pool"
    return "playoff_push_seed_pool"


def _single_pool_csp_forecast(
    history: Sequence[float],
    *,
    season_period: int = 1,
    horizon: int = 1,
    alpha: float = 0.10,
    decay: float = 0.90,
    adaptive: bool = True,
    n_samples: int = 400,
    seed: int = 20261204,
) -> Dict[str, Any]:
    y = np.asarray(history, dtype=np.float64)
    T = int(y.shape[0])
    if T < 6 or np.any(~np.isfinite(y)):
        raise ValueError("Each pool history must have >= 6 finite observations.")
    m = max(1, int(season_period))
    H = max(1, int(horizon))
    alp = float(alpha)

    cal_start = max(m if T > m else 1, T // 2)
    step_lag = m if (m > 1 and cal_start >= m) else 1
    resids = y[cal_start:] - y[cal_start - step_lag : T - step_lag]
    if resids.shape[0] == 0:
        resids = np.diff(y[-max(2, min(T, 8)) :])

    n_cycles = float(T) / float(m) if m > 1 else 0.0
    if adaptive:
        w_season = 0.0 if (m <= 1 or n_cycles < 2.0) else 0.5 * min(1.0, (n_cycles - 1.0) / 4.0)
    else:
        w_season = 0.5 if m > 1 else 0.0

    rng = np.random.default_rng(int(seed))
    ns = max(50, int(n_samples))
    q_lo_level = 100.0 * (0.5 * alp)
    q_hi_level = 100.0 * (1.0 - 0.5 * alp)
    steps_out: List[Dict[str, Any]] = []

    for h in range(1, H + 1):
        target_t = T + h - 1
        src = target_t - m
        while src >= T:
            src -= m
        y_hat = float(y[src]) if (m > 1 and src >= 0) else float(y[-1])
        resid_draws = y_hat + rng.choice(resids, size=ns, replace=True)

        if m > 1 and w_season > 0.0:
            phase = target_t % m
            season_idx = np.arange(phase, T, m, dtype=np.int64)
            if season_idx.shape[0] > 0:
                ages = (T - 1 - season_idx).astype(np.float64) / float(m)
                wts = np.power(max(0.1, min(0.999, float(decay))), ages)
                wts /= np.sum(wts)
                season_draws = rng.choice(y[season_idx], size=ns, replace=True, p=wts)
                mixed = np.where(rng.random(ns) < w_season, season_draws, resid_draws)
            else:
                mixed = resid_draws
        else:
            mixed = resid_draws

        lo_v = float(np.percentile(mixed, q_lo_level))
        med_v = float(np.percentile(mixed, 50.0))
        hi_v = float(np.percentile(mixed, q_hi_level))
        steps_out.append(
            {
                "horizon_step": h,
                "seasonal_naive_anchor": round(y_hat, 6),
                "interval_lower": round(lo_v, 6),
                "median": round(med_v, 6),
                "interval_upper": round(hi_v, 6),
                "interval_width": round(max(0.0, hi_v - lo_v), 6),
            }
        )

    return {
        "n_obs": T,
        "seasonal_pool_weight": round(float(w_season), 6),
        "calibration_residual_count": int(resids.shape[0]),
        "forecasts": steps_out,
    }


def conformal_5pool_seasonal_predict(
    pool_histories: Mapping[str, Sequence[float]],
    active_pool: str,
    *,
    season_period: int = 1,
    horizon: int = 1,
    alpha: float = 0.10,
    decay: float = 0.90,
    adaptive: bool = True,
    n_samples: int = 400,
    seed: int = 20261204,
    actual_future: Optional[Sequence[float]] = None,
) -> Dict[str, Any]:
    """
    BK-596: 5-Pool Conformal Seasonal Pools (Manokhin 2026 CSP-Adaptive).

    Maintains 5 disjoint NBA seasonal/regime pools (`NBA_SEASONAL_POOL_NAMES`)
    and produces calibrated prediction intervals from the active pool.
    """
    if active_pool not in NBA_SEASONAL_POOL_NAMES:
        raise ValueError(f"Unknown active_pool={active_pool!r}; expected one of {NBA_SEASONAL_POOL_NAMES}.")
    missing = [p for p in NBA_SEASONAL_POOL_NAMES if p not in pool_histories]
    if missing:
        raise ValueError(f"pool_histories missing required pools: {missing}")

    pool_summaries: Dict[str, Dict[str, Any]] = {}
    for idx, pname in enumerate(NBA_SEASONAL_POOL_NAMES):
        res = _single_pool_csp_forecast(
            pool_histories[pname],
            season_period=season_period,
            horizon=horizon,
            alpha=alpha,
            decay=decay,
            adaptive=adaptive,
            n_samples=n_samples,
            seed=int(seed) + idx * 31,
        )
        pool_summaries[pname] = res

    active_res = pool_summaries[active_pool]
    eval_metrics: Optional[Dict[str, Any]] = None
    if actual_future is not None:
        fut = np.asarray(actual_future, dtype=np.float64)
        if fut.shape != (int(horizon),):
            raise ValueError("actual_future must have length equal to horizon.")
        covered = [
            1.0
            if (active_res["forecasts"][i]["interval_lower"] <= float(fut[i]) <= active_res["forecasts"][i]["interval_upper"])
            else 0.0
            for i in range(int(horizon))
        ]
        eval_metrics = {
            "empirical_coverage": round(float(np.mean(covered)), 6),
        }

    return {
        "kernel_id": "BK-596",
        "method": "5Pool-CSP-Adaptive" if adaptive else "5Pool-CSP-Fixed",
        "n_pools": len(NBA_SEASONAL_POOL_NAMES),
        "pool_names": list(NBA_SEASONAL_POOL_NAMES),
        "active_pool": active_pool,
        "season_period": int(season_period),
        "horizon": int(horizon),
        "alpha": float(alpha),
        "seasonal_pool_weight": active_res["seasonal_pool_weight"],
        "forecasts": active_res["forecasts"],
        "pool_summaries": pool_summaries,
        "evaluation": eval_metrics,
    }


# ============================================================================
# 8. Conformal PID + Betting Martingale e-Process (BK-592)
# ============================================================================


def step_nba_conformal_pid(
    q_t: float,
    abs_residual_t: float,
    *,
    alpha: float = 0.10,
    lr_eta: float = 0.85,
    ki_gain: float = 0.08,
    kd_gain: float = 0.04,
    cum_err_prev: float = 0.0,
    prev_err: float = 0.0,
    step_t: int = 1,
    min_q: float = 0.5,
) -> Dict[str, float]:
    """Single step of Angelopoulos, Candes & Tibshirani (2023) Conformal PID controller."""
    covered = 1.0 if float(abs_residual_t) <= float(q_t) else 0.0
    err_t = (1.0 - covered) - float(alpha)
    cum_err = float(cum_err_prev) + err_t
    t_scale = math.sqrt(max(1.0, float(step_t)))
    i_term = float(ki_gain) * math.tanh(cum_err / t_scale)
    d_term = float(kd_gain) * (err_t - float(prev_err))
    q_next = max(float(min_q), float(q_t) + float(lr_eta) * err_t + i_term + d_term)
    return {
        "covered": covered,
        "err_t": round(err_t, 6),
        "cum_err": round(cum_err, 6),
        "q_next": round(q_next, 6),
    }


def run_nba_conformal_pid_series(
    abs_residuals: Sequence[float],
    q_init: float,
    *,
    alpha: float = 0.10,
    lr_eta: float = 0.85,
    ki_gain: float = 0.08,
    kd_gain: float = 0.04,
    min_q: float = 0.5,
) -> Dict[str, Any]:
    """Run Conformal PID over a chronological sequence of NBA absolute residuals."""
    q_cur = max(float(min_q), float(q_init))
    cum_err = 0.0
    prev_err = 0.0
    hits: List[float] = []
    q_path: List[float] = []

    for step_t, res_t in enumerate(abs_residuals, start=1):
        st = step_nba_conformal_pid(
            q_cur,
            float(res_t),
            alpha=alpha,
            lr_eta=lr_eta,
            ki_gain=ki_gain,
            kd_gain=kd_gain,
            cum_err_prev=cum_err,
            prev_err=prev_err,
            step_t=step_t,
            min_q=min_q,
        )
        hits.append(st["covered"])
        q_path.append(q_cur)
        cum_err = st["cum_err"]
        prev_err = st["err_t"]
        q_cur = st["q_next"]

    return {
        "n_steps": len(hits),
        "alpha": float(alpha),
        "target_coverage": round(1.0 - float(alpha), 4),
        "empirical_coverage": round(float(np.mean(hits)) if hits else 0.0, 6),
        "q_init": round(float(q_init), 6),
        "q_final": round(q_cur, 6),
        "q_tail": [round(v, 6) for v in q_path[-10:]],
    }


def nba_betting_martingale_e_process(
    predicted_probs: Sequence[float],
    realized_outcomes: Sequence[int | float],
    *,
    alpha: float = 0.05,
    max_bet_lambda: float = 0.45,
) -> Dict[str, Any]:
    """
    BK-592: Anytime-valid GROW / Ville Betting Martingale e-Process Drift Guard.

    Tests calibration null E[y_t | F_{t-1}] = p_t at arbitrary stopping times:
      E_t = prod_{s=1}^t (1 + lambda_s * (y_s - p_s))
    with strictly predictable F_{t-1} bet fraction lambda_s bounded so 1 + lam * (y - p) > 0.
    """
    if len(predicted_probs) != len(realized_outcomes) or len(predicted_probs) == 0:
        raise ValueError("predicted_probs and realized_outcomes must be non-empty and equal length.")
    if not (0.0 < float(alpha) < 1.0):
        raise ValueError("alpha must lie in (0, 1).")

    threshold = 1.0 / float(alpha)
    e_val = 1.0
    max_e = 1.0
    ewma_residual = 0.0
    trajectory: List[float] = []

    for idx, (raw_p, raw_y) in enumerate(zip(predicted_probs, realized_outcomes)):
        p_t = float(raw_p)
        y_t = float(raw_y)
        if not (0.0 <= p_t <= 1.0 and 0.0 <= y_t <= 1.0):
            raise ValueError("predicted_probs and realized_outcomes must lie in [0, 1].")

        if idx == 0:
            lam_t = 0.0
        else:
            raw_lam = max(-float(max_bet_lambda), min(float(max_bet_lambda), 2.5 * ewma_residual))
            if raw_lam > 0.0 and p_t > 1e-6:
                lam_t = min(raw_lam, 0.95 / p_t)
            elif raw_lam < 0.0 and (1.0 - p_t) > 1e-6:
                lam_t = max(raw_lam, -0.95 / (1.0 - p_t))
            else:
                lam_t = 0.0

        mult = max(1e-6, 1.0 + lam_t * (y_t - p_t))
        e_val *= mult
        max_e = max(max_e, e_val)
        trajectory.append(round(float(e_val), 6))
        ewma_residual = 0.85 * ewma_residual + 0.15 * (y_t - p_t)

    return {
        "kernel_id": "BK-592",
        "n_steps": len(predicted_probs),
        "alpha": float(alpha),
        "threshold": round(threshold, 6),
        "final_e_value": round(float(e_val), 6),
        "max_e_value": round(float(max_e), 6),
        "drift_alarm_triggered": bool(max_e >= threshold),
        "trajectory_tail": trajectory[-10:],
    }
