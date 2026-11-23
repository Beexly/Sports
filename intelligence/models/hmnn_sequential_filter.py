"""
Compact Hierarchical Multi-State Neural-Bayesian Sequential Filter (HMNN).

Strictly causal team/environment state-space tracker + DropConnect 200-sample
epistemic uncertainty estimator with separate `indoor_dome` vs `outdoor` calibration heads.
Zero future leakage: week W predictions depend solely on games settled in weeks <= W-1.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import math
from typing import Dict, Iterable, List, Optional, Tuple
import numpy as np


DOME_ROOFS = {"dome", "closed"}


def is_indoor_dome(roof: Optional[str]) -> bool:
    return str(roof or "").strip().lower() in DOME_ROOFS


def american_to_implied_prob(odds: float) -> float:
    if odds == 0:
        return 0.5
    if odds < 0:
        return (-odds) / (-odds + 100.0)
    return 100.0 / (odds + 100.0)


def sigmoid(x: float | np.ndarray) -> float | np.ndarray:
    x_clipped = np.clip(x, -15.0, 15.0)
    return 1.0 / (1.0 + np.exp(-x_clipped))


@dataclass
class TeamLatentState:
    off_epa_mean: float = 0.0
    off_epa_var: float = 0.04
    def_epa_mean: float = 0.0
    def_epa_var: float = 0.04
    pace_plays_mean: float = 63.0
    ats_margin_ewma: float = 0.0
    games_seen: int = 0


@dataclass
class EnvironmentCalibrationHead:
    slope: float = 0.90
    intercept: float = 0.0
    temperature: float = 1.10

    def apply(self, raw_logit: np.ndarray) -> np.ndarray:
        scaled = (self.slope * raw_logit + self.intercept) / max(0.5, self.temperature)
        return np.clip(sigmoid(scaled), 0.02, 0.98)


@dataclass
class CompactHMNNSequentialFilter:
    """
    Causal Bayesian team state filter with DropConnect posterior sampling
    and split `indoor_dome` vs `outdoor` probability calibration heads.
    """

    decay: float = 0.78
    obs_noise_var: float = 0.035
    home_field_ats_prior: float = 0.0
    weights: np.ndarray = field(
        default_factory=lambda: np.array([0.55, -0.55, 0.40, 0.12, 0.06, -0.04], dtype=np.float64)
    )
    bias: float = 0.0
    dome_head: EnvironmentCalibrationHead = field(
        default_factory=lambda: EnvironmentCalibrationHead(slope=0.92, intercept=0.0, temperature=1.08)
    )
    outdoor_head: EnvironmentCalibrationHead = field(
        default_factory=lambda: EnvironmentCalibrationHead(slope=0.82, intercept=-0.02, temperature=1.18)
    )
    team_states: Dict[str, TeamLatentState] = field(default_factory=dict)

    def get_state(self, team: str) -> TeamLatentState:
        key = team.upper()
        if key not in self.team_states:
            self.team_states[key] = TeamLatentState()
        return self.team_states[key]

    def build_matchup_features(
        self,
        home_team: str,
        away_team: str,
        spread_line: float,
        roof: Optional[str],
        wind_mph: float = 0.0,
    ) -> Tuple[np.ndarray, str]:
        """
        Builds strictly pre-game matchup state vector using ONLY states updated
        from prior weeks.

        Features:
        [off_diff, def_diff, net_ats_momentum, experience_conf, dome_flag, spread_contrarian_pressure]
        """
        h = self.get_state(home_team)
        a = self.get_state(away_team)
        env = "indoor_dome" if is_indoor_dome(roof) else "outdoor"

        # Matchup net EPA advantage (home offense vs away defense minus away offense vs home defense)
        home_net = (h.off_epa_mean - a.def_epa_mean) - (a.off_epa_mean - h.def_epa_mean)
        def_diff = a.def_epa_mean - h.def_epa_mean
        ats_momentum_diff = h.ats_margin_ewma - a.ats_margin_ewma
        exp_weight = min(1.0, min(h.games_seen, a.games_seen) / 6.0)
        dome_flag = 1.0 if env == "indoor_dome" else 0.0
        # Penalize large favorite spreads & windy outdoor variance
        wind_penalty = 0.0 if dome_flag > 0.5 else min(1.5, max(0.0, (wind_mph - 10.0) / 10.0))
        spread_pressure = float(spread_line) / 14.0 + (0.10 * wind_penalty)

        feats = np.array(
            [
                float(np.clip(home_net, -0.35, 0.35)),
                float(np.clip(def_diff, -0.35, 0.35)),
                float(np.clip(ats_momentum_diff / 10.0, -1.0, 1.0)),
                float(exp_weight),
                float(dome_flag),
                float(np.clip(spread_pressure, -1.2, 1.2)),
            ],
            dtype=np.float64,
        )
        return feats, env

    def predict_ats_home_posterior(
        self,
        home_team: str,
        away_team: str,
        spread_line: float,
        roof: Optional[str],
        wind_mph: float = 0.0,
        n_samples: int = 200,
        drop_prob: float = 0.18,
        seed: int = 42,
    ) -> Dict[str, float | str]:
        """
        Predicts P(home covers ATS) using DropConnect stochastic weight masking
        scaled by latent team posterior variance (higher uncertainty early season).
        """
        h = self.get_state(home_team)
        a = self.get_state(away_team)
        feats, env = self.build_matchup_features(
            home_team=home_team,
            away_team=away_team,
            spread_line=spread_line,
            roof=roof,
            wind_mph=wind_mph,
        )

        # Epistemic variance expands when either team has few settled observations
        exp_weight = min(1.0, min(h.games_seen, a.games_seen) / 6.0)
        eff_drop = drop_prob * (0.35 + 0.65 * (1.0 - exp_weight))
        combined_epistemic_std = math.sqrt(max(1e-4, h.off_epa_var + a.off_epa_var + h.def_epa_var + a.def_epa_var))
        rng = np.random.default_rng(seed)

        # DropConnect mask across feature-weights scaled by early-season epistemic uncertainty
        keep_mask = rng.binomial(1, 1.0 - eff_drop, size=(n_samples, len(self.weights))).astype(np.float64)
        scaled_mask = keep_mask / max(1e-6, (1.0 - eff_drop))
        weight_noise = rng.normal(0.0, 0.15 * combined_epistemic_std, size=(n_samples, len(self.weights)))
        effective_weights = (self.weights[None, :] + weight_noise) * scaled_mask

        raw_logits = effective_weights @ feats + self.bias + rng.normal(0.0, 0.65 * combined_epistemic_std, size=n_samples)
        head = self.dome_head if env == "indoor_dome" else self.outdoor_head
        probs = head.apply(raw_logits)

        p_mean = float(np.mean(probs))
        p_low_90 = float(np.quantile(probs, 0.05))
        p_high_90 = float(np.quantile(probs, 0.95))

        return {
            "environment": env,
            "p_home_cover": round(p_mean, 4),
            "p_away_cover": round(1.0 - p_mean, 4),
            "p_home_low_90": round(p_low_90, 4),
            "p_home_high_90": round(p_high_90, 4),
            "p_away_low_90": round(1.0 - p_high_90, 4),
            "p_away_high_90": round(1.0 - p_low_90, 4),
            "ci_width_90": round(p_high_90 - p_low_90, 4),
            "posterior_std": round(float(np.std(probs)), 4),
            "games_seen_min": float(min(h.games_seen, a.games_seen)),
        }

    def update_from_settled_game(
        self,
        home_team: str,
        away_team: str,
        home_off_epa: float,
        away_off_epa: float,
        home_margin_vs_spread: float,
        home_plays: float = 63.0,
        away_plays: float = 63.0,
    ) -> None:
        """
        Causal Kalman / Recursive-Bayes state update AFTER a game settles.
        Zero future leakage.
        """
        h = self.get_state(home_team)
        a = self.get_state(away_team)

        def _kalman_step(prior_mean: float, prior_var: float, obs: float) -> Tuple[float, float]:
            pred_var = prior_var / max(0.5, self.decay) + 0.008
            gain = pred_var / (pred_var + self.obs_noise_var)
            post_mean = prior_mean + gain * (obs - prior_mean)
            post_var = max(0.004, (1.0 - gain) * pred_var)
            return float(np.clip(post_mean, -0.40, 0.40)), float(post_var)

        # Home offense observed relative to league mean; defense receives -away_off_epa
        h.off_epa_mean, h.off_epa_var = _kalman_step(h.off_epa_mean, h.off_epa_var, float(home_off_epa))
        h.def_epa_mean, h.def_epa_var = _kalman_step(h.def_epa_mean, h.def_epa_var, float(-away_off_epa))
        a.off_epa_mean, a.off_epa_var = _kalman_step(a.off_epa_mean, a.off_epa_var, float(away_off_epa))
        a.def_epa_mean, a.def_epa_var = _kalman_step(a.def_epa_mean, a.def_epa_var, float(-home_off_epa))

        h.pace_plays_mean = 0.75 * h.pace_plays_mean + 0.25 * float(home_plays)
        a.pace_plays_mean = 0.75 * a.pace_plays_mean + 0.25 * float(away_plays)

        capped_ats = float(np.clip(home_margin_vs_spread, -17.0, 17.0))
        h.ats_margin_ewma = 0.72 * h.ats_margin_ewma + 0.28 * capped_ats
        a.ats_margin_ewma = 0.72 * a.ats_margin_ewma + 0.28 * (-capped_ats)

        h.games_seen += 1
        a.games_seen += 1

    def fit_environment_calibrator(
        self,
        observations: Iterable[Tuple[float, int, str]],
    ) -> None:
        """
        Fits gentle temperature/intercept recalibration from strictly historical OOS predictions:
        each item is `(predicted_prob, y_binary_outcome, environment)`.
        """
        by_env: Dict[str, List[Tuple[float, int]]] = {"indoor_dome": [], "outdoor": []}
        for p, y, env in observations:
            if env in by_env:
                by_env[env].append((float(np.clip(p, 0.05, 0.95)), int(y)))

        for env, rows in by_env.items():
            if len(rows) < 12:
                continue
            ps = np.array([r[0] for r in rows], dtype=np.float64)
            ys = np.array([r[1] for r in rows], dtype=np.float64)
            emp_rate = float(np.mean(ys))
            pred_rate = float(np.mean(ps))
            # Shrink temperature toward honest uncertainty when empirical variance diverges
            raw_shift = float(np.clip((emp_rate - pred_rate) * 1.2, -0.18, 0.18))
            head = self.dome_head if env == "indoor_dome" else self.outdoor_head
            head.intercept = raw_shift
            spread_pred = float(np.std(ps))
            spread_emp = float(np.std(ys))
            if spread_pred > 0.02:
                head.temperature = float(np.clip(head.temperature * (0.85 + 0.30 * (spread_pred / max(0.10, spread_emp))), 0.90, 1.85))


def expected_calibration_error(probs: np.ndarray, outcomes: np.ndarray, n_bins: int = 5) -> float:
    if len(probs) == 0:
        return 0.0
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(probs)
    for idx in range(n_bins):
        lo, hi = bins[idx], bins[idx + 1]
        if idx == n_bins - 1:
            mask = (probs >= lo) & (probs <= hi)
        else:
            mask = (probs >= lo) & (probs < hi)
        if np.any(mask):
            ece += (np.sum(mask) / n) * abs(float(np.mean(outcomes[mask])) - float(np.mean(probs[mask])))
    return round(float(ece), 5)
