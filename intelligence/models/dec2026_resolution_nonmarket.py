"""WS4 -- Resolution-First Non-Market NFL Model & Injury Delta Primitives.

Strict Hard Doctrine: ZERO sportsbook/market inputs (no spreads, totals,
implied totals, closing lines, or vegas_wp/vegas_wpa) may ever enter model
feature matrices, Ridge fits, Kalman states, or injury adjustments.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np

FORBIDDEN_MARKET_COLS: frozenset[str] = frozenset(
    {
        "spread",
        "spread_line",
        "total",
        "total_line",
        "impliedtotal",
        "implied_total",
        "away_moneyline",
        "home_moneyline",
        "away_spread_odds",
        "home_spread_odds",
        "over_odds",
        "under_odds",
        "vegas_wp",
        "vegas_wpa",
        "vegas_home_wp",
        "vegas_home_wpa",
        "closing_line",
        "opening_line",
        "market_fair_prob",
    }
)

PFF_SNAP_BASELINES: dict[str, float] = {
    "iOL": 0.996,
    "IOL": 0.996,
    "G": 0.996,
    "C": 0.996,
    "OT": 0.974,
    "T": 0.974,
    "LT": 0.974,
    "RT": 0.974,
    "S": 0.952,
    "LB": 0.923,
    "CB": 0.923,
    "WR": 0.853,
    "QB": 0.830,
    "EDGE": 0.811,
    "DE": 0.811,
    "DI": 0.717,
    "DT": 0.717,
    "TE": 0.713,
    "RB": 0.564,
}

FRIDAY_P_MISS: dict[str, float] = {
    "OUT": 1.00,
    "IR": 1.00,
    "DOUBTFUL": 0.95,
    "Q-FP": 0.11,
    "Q-LP": 0.28,
    "Q-DNP": 0.54,
    "Q-DNPX3": 0.95,
    "Q-NA": 0.30,
}

QB_REPLACEMENT_PRIOR_EPA_DB = -0.08
QB_EB_DROPBACK_STRENGTH = 100.0
TEAM_HONESTY_EB_K = 25.0
HFA_POINTS_PRIOR = 1.56
STATIC_BYE_BOOST = 0.0  # Post-2011 NFL rule elimination: strictly 0 static bye boost


class MarketLeakageError(ValueError):
    """Raised when a forbidden sportsbook/market column enters a model matrix."""


def assert_zero_market_columns(columns: Iterable[str]) -> None:
    """Fail closed if any sportsbook/market column is passed to a model matrix."""
    bad = [str(c) for c in columns if str(c).strip().lower() in FORBIDDEN_MARKET_COLS]
    if bad:
        raise MarketLeakageError(
            f"Forbidden sportsbook/market columns detected in model matrix: {bad}"
        )


def resolve_friday_p_miss(
    status_tag: str,
    *,
    team_q_misses: float = 0.0,
    team_q_reported: float = 0.0,
    eb_k: float = TEAM_HONESTY_EB_K,
) -> float:
    """Map injury/Friday practice designation to P(miss) with team-honesty EB shrinkage k=25."""
    tag = str(status_tag or "Q-NA").strip().upper()
    if tag in {"OUT", "O", "IR", "INA", "RES", "PUP", "NFI", "SUS", "SUSP", "SUSPENDED"}:
        return FRIDAY_P_MISS["OUT"]
    if tag in {"DOUBTFUL", "D"}:
        return FRIDAY_P_MISS["DOUBTFUL"]
    prior = FRIDAY_P_MISS.get(tag, FRIDAY_P_MISS["Q-NA"])
    if team_q_reported <= 0.0:
        return prior
    return float((max(0.0, team_q_misses) + eb_k * prior) / (team_q_reported + eb_k))


def compute_team_injury_delta(
    team_injuries: Sequence[Mapping[str, Any]],
    *,
    qb_starter_epa_db: float | None = None,
    qb_backup_epa_db: float | None = None,
    qb_backup_dropbacks: float = 0.0,
    team_q_misses: float = 0.0,
    team_q_reported: float = 0.0,
) -> dict[str, float]:
    """Compute snap-weighted team injury delta + EB starter/backup QB EPA/DB gap."""
    total_snap_lost = 0.0
    off_snap_lost = 0.0
    def_snap_lost = 0.0
    qb_p_miss = 0.0

    for item in team_injuries:
        pos = str(item.get("position") or "WR").strip().upper()
        snap_base = float(item.get("snap_baseline") or PFF_SNAP_BASELINES.get(pos, 0.70))
        tag = str(item.get("practice_tag") or item.get("status") or "Q-NA").strip().upper()
        p_miss = resolve_friday_p_miss(
            tag, team_q_misses=team_q_misses, team_q_reported=team_q_reported
        )
        weighted = p_miss * snap_base * float(item.get("war_weight", 1.0))
        total_snap_lost += weighted
        if pos in {"QB", "RB", "WR", "TE", "OT", "T", "LT", "RT", "IOL", "G", "C"}:
            off_snap_lost += weighted
        else:
            def_snap_lost += weighted
        if pos == "QB" and bool(item.get("is_starter", True)):
            qb_p_miss = max(qb_p_miss, p_miss)

    qb_epa_gap = 0.0
    if qb_p_miss > 0.0:
        starter = float(qb_starter_epa_db) if qb_starter_epa_db is not None else 0.06
        if qb_backup_epa_db is None or qb_backup_dropbacks <= 0.0:
            backup_eb = QB_REPLACEMENT_PRIOR_EPA_DB
        else:
            n = max(0.0, float(qb_backup_dropbacks))
            backup_eb = (
                n * float(qb_backup_epa_db) + QB_EB_DROPBACK_STRENGTH * QB_REPLACEMENT_PRIOR_EPA_DB
            ) / (n + QB_EB_DROPBACK_STRENGTH)
        qb_epa_gap = qb_p_miss * (backup_eb - starter)

    return {
        "total_snap_weighted_loss": round(total_snap_lost, 6),
        "off_snap_weighted_loss": round(off_snap_lost, 6),
        "def_snap_weighted_loss": round(def_snap_lost, 6),
        "qb_p_miss": round(qb_p_miss, 6),
        "qb_epa_db_gap": round(qb_epa_gap, 6),
    }


def compute_wp_play_weight(wp: float) -> float:
    """Leverage weighting `w_WP = 4*WP*(1-WP) + 0.25` in [0.05, 0.95], `0.15` outside."""
    if not math.isfinite(wp):
        return 0.15
    w_clamped = min(1.0, max(0.0, float(wp)))
    if 0.05 <= w_clamped <= 0.95:
        return float(4.0 * w_clamped * (1.0 - w_clamped) + 0.25)
    return 0.15


def _fit_ridge_two_sided(
    teams: list[str],
    posteam_idx: np.ndarray,
    defteam_idx: np.ndarray,
    is_home: np.ndarray,
    y_epa: np.ndarray,
    weights: np.ndarray,
    ridge_alpha: float,
) -> tuple[dict[str, float], dict[str, float], float]:
    n_teams = len(teams)
    if len(y_epa) == 0 or n_teams == 0:
        return {t: 0.0 for t in teams}, {t: 0.0 for t in teams}, 0.0

    # Design: [0..T-1] offense EPA, [T..2T-1] defense allowed EPA, [2T] HFA intercept
    dim = 2 * n_teams + 1
    x_mat = np.zeros((len(y_epa), dim), dtype=np.float64)
    rows = np.arange(len(y_epa))
    x_mat[rows, posteam_idx] = 1.0
    x_mat[rows, n_teams + defteam_idx] = 1.0
    x_mat[:, 2 * n_teams] = is_home

    w_sqrt = np.sqrt(np.maximum(0.0, weights))
    xw = x_mat * w_sqrt[:, None]
    yw = y_epa * w_sqrt

    gram = xw.T @ xw
    reg = np.eye(dim, dtype=np.float64) * float(ridge_alpha)
    reg[-1, -1] = 1.0
    beta = np.linalg.solve(gram + reg, xw.T @ yw)

    off_raw = beta[:n_teams] - np.mean(beta[:n_teams])
    def_raw = beta[n_teams : 2 * n_teams] - np.mean(beta[n_teams : 2 * n_teams])
    off_map = {t: float(off_raw[i]) for i, t in enumerate(teams)}
    def_map = {t: float(def_raw[i]) for i, t in enumerate(teams)}
    return off_map, def_map, float(beta[2 * n_teams])


def fit_opp_adj_epa(
    plays: Sequence[Mapping[str, Any]],
    *,
    teams: Sequence[str] | None = None,
    ridge_pass: float = 350.0,
    ridge_rush: float = 350.0,
    epa_clip: float = 4.5,
) -> dict[str, Any]:
    """Fit separate Passing and Rushing opponent-adjusted Ridge EPA (zero market inputs)."""
    if plays:
        assert_zero_market_columns(plays[0].keys())

    all_teams = sorted(
        set(teams or [])
        | {str(p.get("posteam") or "") for p in plays if p.get("posteam")}
        | {str(p.get("defteam") or "") for p in plays if p.get("defteam")}
    )
    team_to_idx = {t: i for i, t in enumerate(all_teams)}

    pass_p, pass_d, pass_h, pass_y, pass_w = [], [], [], [], []
    rush_p, rush_d, rush_h, rush_y, rush_w = [], [], [], [], []

    for p in plays:
        pos_t = str(p.get("posteam") or "")
        def_t = str(p.get("defteam") or "")
        if pos_t not in team_to_idx or def_t not in team_to_idx:
            continue
        sec_rem = float(
            p.get("game_seconds_remaining")
            if p.get("game_seconds_remaining") is not None
            else 999.0
        )
        is_kneel = int(p.get("qb_kneel") or 0) == 1
        is_spike = int(p.get("qb_spike") or 0) == 1
        if sec_rem <= 120.0 and (is_kneel or is_spike):
            continue

        raw_epa = p.get("epa")
        if raw_epa is None or not math.isfinite(float(raw_epa)):
            continue
        epa_val = max(-epa_clip, min(epa_clip, float(raw_epa)))
        wp_raw = p.get("wp")
        w = compute_wp_play_weight(float(wp_raw) if wp_raw is not None else 0.5)
        home_flag = 1.0 if p.get("posteam_type") == "home" or bool(p.get("is_home")) else 0.0

        is_pass = int(p.get("pass_attempt") or 0) == 1 or int(p.get("qb_dropback") or 0) == 1
        is_rush = int(p.get("rush_attempt") or 0) == 1 and not is_pass

        if is_pass:
            pass_p.append(team_to_idx[pos_t])
            pass_d.append(team_to_idx[def_t])
            pass_h.append(home_flag)
            pass_y.append(epa_val)
            pass_w.append(w)
        elif is_rush:
            rush_p.append(team_to_idx[pos_t])
            rush_d.append(team_to_idx[def_t])
            rush_h.append(home_flag)
            rush_y.append(epa_val)
            rush_w.append(w)

    pass_off, pass_def, pass_hfa = _fit_ridge_two_sided(
        all_teams,
        np.asarray(pass_p, dtype=np.int64),
        np.asarray(pass_d, dtype=np.int64),
        np.asarray(pass_h, dtype=np.float64),
        np.asarray(pass_y, dtype=np.float64),
        np.asarray(pass_w, dtype=np.float64),
        ridge_pass,
    )
    rush_off, rush_def, rush_hfa = _fit_ridge_two_sided(
        all_teams,
        np.asarray(rush_p, dtype=np.int64),
        np.asarray(rush_d, dtype=np.int64),
        np.asarray(rush_h, dtype=np.float64),
        np.asarray(rush_y, dtype=np.float64),
        np.asarray(rush_w, dtype=np.float64),
        ridge_rush,
    )
    return {
        "pass_off": pass_off,
        "pass_def": pass_def,
        "pass_hfa": pass_hfa,
        "rush_off": rush_off,
        "rush_def": rush_def,
        "rush_hfa": rush_hfa,
        "n_pass_plays": len(pass_y),
        "n_rush_plays": len(rush_y),
    }


@dataclass
class TeamKalmanRating:
    """Per-team Kalman filter latent state for separate Pass/Rush EPA strength."""

    pass_off: float = 0.0
    pass_def: float = 0.0
    rush_off: float = 0.0
    rush_def: float = 0.0
    variance: float = 0.015


class KalmanTeamStateSpace:
    """State-space Kalman filter tracking team Pass/Rush ratings without lookahead."""

    def __init__(
        self,
        *,
        q_process: float = 0.0012,
        r_obs: float = 0.018,
        season_carryover: float = 0.65,
        hfa_pts: float = HFA_POINTS_PRIOR,
        short_week_road_penalty: float = 0.65,
        wc_night_weight: float = 0.0,
    ) -> None:
        """Initialize state-space noise covariances and contextual offsets (0 static bye boost)."""
        self.q_process = float(q_process)
        self.r_obs = float(r_obs)
        self.season_carryover = float(season_carryover)
        self.hfa_pts = float(hfa_pts)
        self.bye_boost = STATIC_BYE_BOOST
        self.short_week_road_penalty = float(short_week_road_penalty)
        self.wc_night_weight = float(wc_night_weight)
        self.states: dict[str, TeamKalmanRating] = {}

    def apply_offseason_mean_reversion(self) -> None:
        """Regress latent ratings toward league average across season boundaries."""
        for st in self.states.values():
            st.pass_off *= self.season_carryover
            st.pass_def *= self.season_carryover
            st.rush_off *= self.season_carryover
            st.rush_def *= self.season_carryover
            st.variance = min(0.03, st.variance + 4.0 * self.q_process)

    def _get(self, team: str) -> TeamKalmanRating:
        if team not in self.states:
            self.states[team] = TeamKalmanRating()
        return self.states[team]

    def predict_game_edge(
        self,
        *,
        home_team: str,
        away_team: str,
        is_neutral_site: bool = False,
        away_rest: int = 7,
        home_rest: int = 7,
        west_coast_night_away: bool = False,
        home_inj_delta: Mapping[str, float] | None = None,
        away_inj_delta: Mapping[str, float] | None = None,
    ) -> dict[str, float]:
        """Compute non-market expected point differential & component features prior to kickoff."""
        hs = self._get(home_team)
        as_ = self._get(away_team)

        pass_diff = (hs.pass_off + as_.pass_def) - (as_.pass_off + hs.pass_def)
        rush_diff = (hs.rush_off + as_.rush_def) - (as_.rush_off + hs.rush_def)
        epa_pts_diff = 34.0 * pass_diff + 22.0 * rush_diff

        hfa = 0.0 if is_neutral_site else self.hfa_pts
        short_week_road = (
            self.short_week_road_penalty if (away_rest <= 5 and not is_neutral_site) else 0.0
        )
        wc_night_adj = self.wc_night_weight if west_coast_night_away else 0.0
        _ = (home_rest, self.bye_boost)

        h_inj_pts = 0.0
        a_inj_pts = 0.0
        if home_inj_delta:
            h_inj_pts = (
                -1.8 * float(home_inj_delta.get("total_snap_weighted_loss", 0.0))
                + 32.0 * float(home_inj_delta.get("qb_epa_db_gap", 0.0))
            )
        if away_inj_delta:
            a_inj_pts = (
                -1.8 * float(away_inj_delta.get("total_snap_weighted_loss", 0.0))
                + 32.0 * float(away_inj_delta.get("qb_epa_db_gap", 0.0))
            )

        expected_margin = (
            epa_pts_diff + hfa + short_week_road + wc_night_adj + (h_inj_pts - a_inj_pts)
        )
        return {
            "expected_margin": float(expected_margin),
            "epa_pts_diff": float(epa_pts_diff),
            "pass_diff": float(pass_diff),
            "rush_diff": float(rush_diff),
            "hfa": float(hfa),
            "short_week_road_adj": float(short_week_road),
            "wc_night_adj": float(wc_night_adj),
            "inj_pts_diff": float(h_inj_pts - a_inj_pts),
        }

    def update_from_opp_adj_observations(
        self,
        obs_pass_off: Mapping[str, float],
        obs_pass_def: Mapping[str, float],
        obs_rush_off: Mapping[str, float],
        obs_rush_def: Mapping[str, float],
    ) -> None:
        """Run one Kalman predict + measurement update step across active teams."""
        teams = set(obs_pass_off) | set(obs_rush_off)
        for tm in teams:
            st = self._get(tm)
            p_pred = st.variance + self.q_process
            k_gain = p_pred / (p_pred + self.r_obs)
            if tm in obs_pass_off:
                st.pass_off += k_gain * (obs_pass_off[tm] - st.pass_off)
            if tm in obs_pass_def:
                st.pass_def += k_gain * (obs_pass_def[tm] - st.pass_def)
            if tm in obs_rush_off:
                st.rush_off += k_gain * (obs_rush_off[tm] - st.rush_off)
            if tm in obs_rush_def:
                st.rush_def += k_gain * (obs_rush_def[tm] - st.rush_def)
            st.variance = (1.0 - k_gain) * p_pred


def murphy_brier_decomposition(
    y_true: Sequence[float],
    y_prob: Sequence[float],
    *,
    n_bins: int = 10,
) -> dict[str, float]:
    """Compute exact Murphy decomposition including continuous within-bin accounting identity.

    `raw_brier == reliability - resolution + uncertainty + within_bin_residual`.
    """
    y = np.asarray(y_true, dtype=np.float64)
    p = np.clip(np.asarray(y_prob, dtype=np.float64), 1e-9, 1.0 - 1e-9)
    n = len(y)
    if n == 0 or len(p) != n:
        raise ValueError("y_true and y_prob must be non-empty equal-length sequences")

    raw_brier = float(np.mean((p - y) ** 2))
    log_loss = float(-np.mean(y * np.log(p) + (1.0 - y) * np.log(1.0 - p)))
    y_bar = float(np.mean(y))
    uncertainty = y_bar * (1.0 - y_bar)

    edges = np.linspace(0.0, 1.0, n_bins + 1)
    reliability = 0.0
    resolution = 0.0
    within_bin_var = 0.0
    for b in range(n_bins):
        lo, hi = edges[b], edges[b + 1]
        mask = (p >= lo) & (p <= hi) if b == n_bins - 1 else (p >= lo) & (p < hi)
        cnt = int(np.sum(mask))
        if cnt == 0:
            continue
        p_bin = p[mask]
        p_k = float(np.mean(p_bin))
        o_k = float(np.mean(y[mask]))
        reliability += (cnt / float(n)) * ((p_k - o_k) ** 2)
        resolution += (cnt / float(n)) * ((o_k - y_bar) ** 2)
        within_bin_var += float(np.sum((p_bin - p_k) ** 2)) / float(n)

    within_bin_residual = raw_brier - (reliability - resolution + uncertainty)
    return {
        "n": float(n),
        "raw_brier": round(raw_brier, 6),
        "reliability": round(reliability, 6),
        "resolution": round(resolution, 6),
        "uncertainty": round(uncertainty, 6),
        "within_bin_variance": round(within_bin_var, 6),
        "within_bin_residual": round(within_bin_residual, 6),
        "log_loss": round(log_loss, 6),
    }
