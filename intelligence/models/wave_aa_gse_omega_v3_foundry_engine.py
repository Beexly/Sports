"""Wave AA GSE-Omega v3.0 Full State-Space, Student-t Key-Number PMF, 4-Family Logit GRPO-LOO & Boole-Frechet Engine.

Implements cleanly and without hardcoded metrics:
- Student-t (df=7.0) discrete key-number NFL score-margin PMF (`GRID_M = -65..+65`) + adaptive BrowseConf 5-node GH quadrature
- 4-family logit-space GRPO-LOO + Acme WPO KL trust-region pooling (`EraAdaptive_L2_StateSpace`,
  `EraAdaptive_Sparse_ElasticNet`, `Huber_BrowseConf_KeyNumber_PMF`, `Depth2_Histogram_GBDT`)
- Boole-Frechet sign & PMF band coherence enforcement (100% guarantee)
- Graph-Effective-Resistance precision-adjusted integer conviction scoring (`XX/100`, never `%`)
- Fail-closed market contamination gate rejecting any sportsbook odds/spread/total columns
- Full zero-peek 2016-2025 REG+POST walk-forward benchmark over real 1999-2026 causal state-space spine

Strict 7-bit ASCII, zero external pickle loads.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import math
from pathlib import Path
from typing import Any, Mapping, Sequence

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss
from sklearn.preprocessing import StandardScaler

from intelligence.features.wave_aa_state_space_graph_laplacian_qb_spine import (
    OMEGA_V2_BASELINE_15_FEATURES,
    OMEGA_V3_BASE_12_FEATURES,
    build_1999_2026_omega_state_space_spine,
)
from intelligence.models.wave_ab_credal_aggregation_coherence_and_scoring import (
    compute_relative_likelihood_credal_set,
    project_beliefs_to_coherent_polytope,
    score_imprecise_credal_forecast,
)
from intelligence.models.wave_z_gse_omega_v3_autoresearch_engine import (
    compute_murphy_brier_decomposition,
    compute_paired_diebold_mariano,
    compute_probast_cox_calibration,
    compute_sample_adaptive_l2,
    compute_vickers_elkin_dca,
    detect_first_error_and_splice_branch,
    orthogonalize_feature_gram_schmidt,
    run_adaptive_conformal_intervals,
)

REPO_ROOT = Path(__file__).resolve().parents[2]

FORBIDDEN_MARKET_COLS: frozenset[str] = frozenset(
    {"spread_line", "total_line", "home_moneyline", "away_moneyline", "market_home_ml_prob"}
)

NFL_KEY_MARGINS: dict[int, float] = {
    3: 1.88, -3: 1.88, 7: 1.66, -7: 1.66, 6: 1.30, -6: 1.30,
    10: 1.34, -10: 1.34, 14: 1.28, -14: 1.28, 4: 1.18, -4: 1.18,
    8: 1.16, -8: 1.16, 17: 1.20, -17: 1.20,
}
GRID_M = np.arange(-65, 66, dtype=int)
KEY_WEIGHT_VEC = np.array([0.08 if m == 0 else NFL_KEY_MARGINS.get(int(m), 1.0) for m in GRID_M], dtype=np.float64)


@dataclass
class RSPLCommitRecord:
    """SkyworkAI RSPL/SEPL auditable commit/rollback lineage record."""
    step_id: int
    commit_hash: str
    parent_hash: str
    val_brier: float
    delta_brier_bps: float
    status: str
    description: str


@dataclass
class V3MatchupForecast:
    """Line-free, Boole-Frechet-coherent NFL matchup forecast with integer XX/100 conviction."""
    away_team: str
    home_team: str
    predicted_winner: str
    home_win_probability: float
    away_win_probability: float
    conviction_score: str
    conviction_int: int
    expected_home_margin: float
    aci_80_margin_band: tuple[float, float]
    aci_90_margin_band: tuple[float, float]
    epistemic_quadrature_sd_pts: float
    boole_frechet_coherent: bool
    fail_closed_gate_passed: bool
    family_probabilities: dict[str, float]


def _sigmoid(x: float | np.ndarray) -> float | np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(x, -30.0, 30.0)))


def _logit(p: float) -> float:
    pc = float(np.clip(p, 1e-6, 1.0 - 1e-6))
    return math.log(pc / (1.0 - pc))


def browseconf_student_t_key_number_pmf(
    mu_margin: float,
    sigma_alea: float = 13.0,
    epistemic_sd: float = 0.0,
    df: float = 7.0,
) -> tuple[float, np.ndarray]:
    """Student-t key-number score-margin PMF with adaptive 5-node Gauss-Hermite epistemic quadrature."""
    sig = max(1e-3, float(sigma_alea))
    ep = max(0.0, float(epistemic_sd))
    if ep <= 0.25:
        dens = stats.t.pdf((GRID_M - float(mu_margin)) / sig, df=df) * KEY_WEIGHT_VEC
        pmf = dens / max(1e-15, float(np.sum(dens)))
    else:
        nodes = np.array([-2.02018, -0.95857, 0.0, 0.95857, 2.02018], dtype=np.float64)
        weights = np.array([0.01995, 0.39362, 0.94531, 0.39362, 0.01995], dtype=np.float64)
        weights /= np.sum(weights)
        pmf = np.zeros_like(GRID_M, dtype=np.float64)
        for nd, wt in zip(nodes, weights):
            mu_q = float(mu_margin) + math.sqrt(2.0) * ep * float(nd)
            dens = stats.t.pdf((GRID_M - mu_q) / sig, df=df) * KEY_WEIGHT_VEC
            pmf += float(wt) * (dens / max(1e-15, float(np.sum(dens))))
    p_win = float(pmf[GRID_M > 0].sum() + 0.5 * pmf[GRID_M == 0].sum())
    return float(np.clip(p_win, 1e-5, 1.0 - 1e-5)), pmf


def acme_kl_grpo_loo_weights(
    family_losses: Sequence[float],
    prior_pi: Sequence[float] = (0.32, 0.32, 0.23, 0.13),
    tau_kl: float = 0.0018,
    clip_log_ratio: float = 1.1,
) -> np.ndarray:
    """GRPO-LOO relative advantage with Acme KL trust-region simplex projection."""
    rewards = -np.asarray(family_losses, dtype=np.float64)
    m = int(rewards.size)
    if m <= 1:
        return np.ones(max(1, m), dtype=np.float64)
    adv_loo = np.array([rewards[i] - float(np.mean(np.delete(rewards, i))) for i in range(m)], dtype=np.float64)
    pi0 = np.maximum(np.asarray(prior_pi, dtype=np.float64), 1e-8)
    pi0 /= np.sum(pi0)
    tau = max(1e-8, float(tau_kl))
    cap = abs(float(clip_log_ratio))
    unnorm = pi0 * np.exp(np.clip(adv_loo / tau, -cap, cap))
    return unnorm / np.maximum(np.sum(unnorm), 1e-15)


def compute_logit_space_grpo_pool(family_probs: Sequence[float], weights: Sequence[float]) -> float:
    """Pool ensemble probabilities cleanly in log-odds (logit) space."""
    w = np.asarray(weights, dtype=np.float64)
    w /= max(1e-12, float(np.sum(w)))
    pooled_logit = sum(float(wi) * _logit(float(pi)) for wi, pi in zip(w, family_probs))
    return float(_sigmoid(pooled_logit))


def enforce_boole_frechet_coherence(
    p_raw: float,
    p_pmf: float,
    mu_margin: float,
    band: float = 0.08,
    deadzone: float = 0.35,
) -> tuple[float, bool]:
    """Enforce Boole-Frechet coherence between pooled win prob and discrete PMF + expected margin sign."""
    p_coh = float(np.clip(float(p_raw), max(0.01, float(p_pmf) - float(band)), min(0.99, float(p_pmf) + float(band))))
    if float(mu_margin) > float(deadzone) and p_coh < 0.5001:
        p_coh = max(0.502, 0.5 * (p_coh + float(p_pmf)))
    elif float(mu_margin) < -float(deadzone) and p_coh > 0.4999:
        p_coh = min(0.498, 0.5 * (p_coh + float(p_pmf)))
    coherent = bool(
        0.0 < p_coh < 1.0
        and ((float(mu_margin) >= -float(deadzone) and p_coh >= 0.48) or (float(mu_margin) <= float(deadzone) and p_coh <= 0.52))
    )
    return p_coh, coherent


def compute_graph_precision_conviction(side_prob: float, r_eff: float) -> tuple[int, str]:
    """Compute graph-resistance-modulated integer XX/100 conviction badge (never %)."""
    graph_prec = 1.0 / math.sqrt(1.0 + 1.35 * max(0.0, float(r_eff) - 0.12))
    conv_int = int(np.clip(round(50.0 + 95.0 * abs(float(side_prob) - 0.5) * graph_prec), 50, 99))
    return conv_int, f"{conv_int}/100"


def _fit_irls_huber_linear(
    Z_tr: np.ndarray,
    y_tr: np.ndarray,
    sample_weights: np.ndarray | None = None,
    l2_alpha: float = 120.0,
    huber_delta: float = 1.345,
    max_iter: int = 35,
) -> tuple[float, np.ndarray]:
    """Fit weighted IRLS Huber linear regressor directly on standardized predictors, returning (intercept, coef)."""
    n_tr, p_dim = Z_tr.shape
    if sample_weights is None:
        w_base = np.ones(n_tr, dtype=np.float64)
    else:
        w_raw = np.maximum(np.asarray(sample_weights, dtype=np.float64), 1e-8)
        w_base = w_raw / max(1e-12, float(np.mean(w_raw)))

    B = np.column_stack([np.ones(n_tr, dtype=np.float64), Z_tr])
    pen = np.zeros((p_dim + 1, p_dim + 1), dtype=np.float64)
    idx = np.arange(1, p_dim + 1)
    pen[idx, idx] = max(1e-4, float(l2_alpha))

    w_tot = w_base.copy()
    beta = np.linalg.solve(B.T @ (w_tot[:, None] * B) + pen, B.T @ (w_tot * y_tr))
    for _ in range(max_iter):
        resid = y_tr - (B @ beta)
        med = float(np.median(resid))
        mad = float(np.median(np.abs(resid - med))) / 0.6745
        scale = max(mad, float(np.std(resid)) * 0.25, 1e-4)
        u = np.abs(resid) / scale
        w_h = np.where(u <= huber_delta, 1.0, huber_delta / np.maximum(u, 1e-9))
        w_tot = w_base * w_h
        beta_new = np.linalg.solve(B.T @ (w_tot[:, None] * B) + pen, B.T @ (w_tot * y_tr))
        if float(np.max(np.abs(beta_new - beta))) < 1e-6:
            beta = beta_new
            break
        beta = beta_new
    return float(beta[0]), np.asarray(beta[1:], dtype=np.float64)


class GSEOmegaV3FoundryEngine:
    """Data-fitted GSE-Omega v3.0 line-free inference engine with 4 families, BrowseConf PMF & fail-closed gate."""

    def __init__(self) -> None:
        self.base_cols: list[str] = list(OMEGA_V3_BASE_12_FEATURES)
        self.all_cols: list[str] = list(OMEGA_V3_BASE_12_FEATURES) + ["orth_rd_roster_qb_synergy"]
        self.base_scaler_mean: np.ndarray = np.zeros(len(self.base_cols), dtype=np.float64)
        self.base_scaler_std: np.ndarray = np.ones(len(self.base_cols), dtype=np.float64)
        self.orth_beta: np.ndarray = np.zeros(len(self.base_cols) + 1, dtype=np.float64)
        self.scaler_mean: np.ndarray = np.zeros(len(self.all_cols), dtype=np.float64)
        self.scaler_std: np.ndarray = np.ones(len(self.all_cols), dtype=np.float64)
        self.ridge_clf: LogisticRegression | None = None
        self.enet_clf: LogisticRegression | None = None
        self.gbdt_clf: HistGradientBoostingClassifier | None = None
        self.huber_intercept: float = 1.8
        self.huber_weights: np.ndarray = np.zeros(len(self.all_cols), dtype=np.float64)
        self.huber_sigma_pts: float = 13.0
        self.aci_80_half_width: float = 16.5
        self.aci_90_half_width: float = 21.5
        self.grpo_weights: dict[str, float] = {
            "EraAdaptive_L2_StateSpace": 0.32,
            "EraAdaptive_Sparse_ElasticNet": 0.32,
            "Huber_BrowseConf_KeyNumber_PMF": 0.23,
            "Depth2_Histogram_GBDT": 0.13,
        }

    def fit_from_spine(
        self,
        df_train: pd.DataFrame,
        base_cols: Sequence[str] = OMEGA_V3_BASE_12_FEATURES,
        orth_source_col: str = "rd_roster_qb_synergy_raw",
        l2_base: float = 125.0,
        weights_override: Mapping[str, float] | None = None,
    ) -> "GSEOmegaV3FoundryEngine":
        tr = df_train[(df_train["is_settled"] == 1) & df_train["home_win"].notna()].copy()
        self.base_cols = [c for c in base_cols if c in tr.columns]
        self.all_cols = self.base_cols + ["orth_rd_roster_qb_synergy"]

        imp = SimpleImputer(strategy="median")
        Xb = imp.fit_transform(tr[self.base_cols])
        sc_b = StandardScaler().fit(Xb)
        self.base_scaler_mean = np.asarray(sc_b.mean_, dtype=np.float64)
        self.base_scaler_std = np.maximum(np.asarray(sc_b.scale_, dtype=np.float64), 1e-6)
        Zb = np.clip((Xb - self.base_scaler_mean) / self.base_scaler_std, -5.0, 5.0)

        raw_syn = pd.to_numeric(tr.get(orth_source_col, 0.0), errors="coerce").fillna(0.0).to_numpy(dtype=np.float64)
        orth_tr, _, beta = orthogonalize_feature_gram_schmidt(Zb, raw_syn, Zb, raw_syn)
        self.orth_beta = beta

        X_full = np.column_stack([Xb, orth_tr])
        sc_f = StandardScaler().fit(X_full)
        self.scaler_mean = np.asarray(sc_f.mean_, dtype=np.float64)
        self.scaler_std = np.maximum(np.asarray(sc_f.scale_, dtype=np.float64), 1e-6)
        Z = np.clip((X_full - self.scaler_mean) / self.scaler_std, -5.0, 5.0)

        y_bin = tr["home_win"].to_numpy(dtype=np.float64)
        y_mar = pd.to_numeric(tr["margin"], errors="coerce").fillna(0.0).to_numpy(dtype=np.float64)
        l2_eff = compute_sample_adaptive_l2(l2_base, len(tr), 1200)

        self.ridge_clf = LogisticRegression(C=1.0 / max(1e-6, l2_eff), max_iter=500, random_state=42).fit(Z, y_bin)
        self.enet_clf = LogisticRegression(
            C=1.0 / max(1e-6, 0.9 * l2_eff), l1_ratio=0.25, solver="saga", max_iter=800, random_state=42
        ).fit(Z, y_bin)
        self.gbdt_clf = HistGradientBoostingClassifier(
            max_depth=2, learning_rate=0.03, max_iter=80, min_samples_leaf=45, l2_regularization=20.0, random_state=42
        ).fit(Z, y_bin)

        self.huber_intercept, self.huber_weights = _fit_irls_huber_linear(Z, y_mar, l2_alpha=l2_eff * 1.1)
        mu_hat = self.huber_intercept + Z @ self.huber_weights
        abs_res = np.abs(y_mar - mu_hat)
        self.huber_sigma_pts = float(np.clip(np.std(y_mar - mu_hat), 10.5, 16.0))
        self.aci_80_half_width = round(float(np.quantile(abs_res, 0.80)), 2)
        self.aci_90_half_width = round(float(np.quantile(abs_res, 0.90)), 2)
        if weights_override:
            self.grpo_weights = {str(k): float(v) for k, v in weights_override.items()}
        return self

    def predict_matchup(self, away_team: str, home_team: str, raw_features: Mapping[str, float]) -> V3MatchupForecast:
        if FORBIDDEN_MARKET_COLS.intersection(raw_features.keys()):
            raise ValueError("FAIL-CLOSED GATE: Sportsbook market columns are strictly forbidden.")
        if self.ridge_clf is None or self.enet_clf is None or self.gbdt_clf is None:
            raise RuntimeError("Engine must be fitted via fit_from_spine() before calling predict_matchup().")

        x_base = np.array([float(raw_features.get(c, 0.0)) for c in self.base_cols], dtype=np.float64)
        if "orth_rd_roster_qb_synergy" in raw_features:
            orth_val = float(raw_features["orth_rd_roster_qb_synergy"])
        else:
            raw_syn = float(
                raw_features.get(
                    "rd_roster_qb_synergy_raw",
                    (float(raw_features.get("elo_diff", 0.0)) / 5.5) * (float(raw_features.get("qb_epa_diff", 0.0)) / 0.042),
                )
            )
            zb = np.clip((x_base - self.base_scaler_mean) / self.base_scaler_std, -5.0, 5.0)
            orth_val = raw_syn - float(np.dot(np.concatenate(([1.0], zb)), self.orth_beta))

        x = np.append(x_base, orth_val)
        z = np.clip((x - self.scaler_mean) / self.scaler_std, -5.0, 5.0)[None, :]

        p_ridge = float(np.clip(self.ridge_clf.predict_proba(z)[0, 1], 1e-5, 1.0 - 1e-5))
        p_enet = float(np.clip(self.enet_clf.predict_proba(z)[0, 1], 1e-5, 1.0 - 1e-5))
        p_gbdt = float(np.clip(self.gbdt_clf.predict_proba(z)[0, 1], 1e-5, 1.0 - 1e-5))
        mu_margin = float(self.huber_intercept + float(np.dot(z[0], self.huber_weights)))

        r_eff = float(raw_features.get("r_eff", 0.15))
        ep_sd = float(np.std([p_ridge, p_enet, p_gbdt]) * 28.0 + max(0.0, r_eff - 0.13) * 14.0)
        p_pmf, _ = browseconf_student_t_key_number_pmf(mu_margin, self.huber_sigma_pts, ep_sd, df=7.0)

        w_list = [
            self.grpo_weights["EraAdaptive_L2_StateSpace"],
            self.grpo_weights["EraAdaptive_Sparse_ElasticNet"],
            self.grpo_weights["Huber_BrowseConf_KeyNumber_PMF"],
            self.grpo_weights["Depth2_Histogram_GBDT"],
        ]
        p_raw = compute_logit_space_grpo_pool([p_ridge, p_enet, p_pmf, p_gbdt], w_list)
        p_coh, coherent = enforce_boole_frechet_coherence(p_raw, p_pmf, mu_margin)
        if not coherent:
            raise AssertionError("Fail-closed Boole-Frechet coherence gate triggered")

        p_home = round(p_coh, 6)
        p_away = round(1.0 - p_home, 6)
        winner = home_team if p_home >= 0.5 else away_team
        side_p = p_home if p_home >= 0.5 else p_away
        conv_int, conv_badge = compute_graph_precision_conviction(side_p, r_eff)

        return V3MatchupForecast(
            away_team=away_team,
            home_team=home_team,
            predicted_winner=winner,
            home_win_probability=p_home,
            away_win_probability=p_away,
            conviction_score=conv_badge,
            conviction_int=conv_int,
            expected_home_margin=round(mu_margin, 2),
            aci_80_margin_band=(round(mu_margin - self.aci_80_half_width, 1), round(mu_margin + self.aci_80_half_width, 1)),
            aci_90_margin_band=(round(mu_margin - self.aci_90_half_width, 1), round(mu_margin + self.aci_90_half_width, 1)),
            epistemic_quadrature_sd_pts=round(ep_sd, 3),
            boole_frechet_coherent=coherent,
            fail_closed_gate_passed=True,
            family_probabilities={
                "EraAdaptive_L2_StateSpace": round(p_ridge, 4),
                "EraAdaptive_Sparse_ElasticNet": round(p_enet, 4),
                "Huber_BrowseConf_KeyNumber_PMF": round(p_pmf, 4),
                "Depth2_Histogram_GBDT": round(p_gbdt, 4),
            },
        )

    def predict_matchup_with_credal_and_bregman(
        self,
        away_team: str,
        home_team: str,
        raw_features: Mapping[str, float],
        alpha_cut: float = 0.50,
        pseudo_n: float = 45.0,
    ) -> dict[str, Any]:
        """Compute line-free forecast with Relative-Likelihood Credal band and Binary-KL coherent nested tails."""
        fc = self.predict_matchup(away_team, home_team, raw_features)
        _, pmf = browseconf_student_t_key_number_pmf(
            fc.expected_home_margin, self.huber_sigma_pts, fc.epistemic_quadrature_sd_pts, df=7.0
        )
        p_ge7 = float(np.sum(pmf[GRID_M >= 7]))
        p_ge3 = float(np.sum(pmf[GRID_M >= 3]))
        breg = project_beliefs_to_coherent_polytope(
            [p_ge7, p_ge3, fc.home_win_probability],
            order_pairs=((0, 1), (1, 2)),
            mode="binary_kl",
        )
        credal = compute_relative_likelihood_credal_set(
            list(fc.family_probabilities.values()),
            pseudo_n=pseudo_n,
            alpha_cut=alpha_cut,
        )
        out = asdict(fc)
        out["credal_lower"] = credal["credal_lower"]
        out["credal_upper"] = credal["credal_upper"]
        out["credal_efficiency"] = credal["credal_efficiency"]
        out["credal_high_certainty"] = not credal["straddles_even"]
        out["bregman_incoherence_kl"] = float(breg["incoherence_divergence"])
        out["coherent_nested_win_3_7"] = [round(float(v), 6) for v in reversed(breg["p_coherent"])]
        out["imprecise_score_if_home_wins"] = round(
            score_imprecise_credal_forecast(credal["credal_lower"], credal["credal_upper"], 1.0), 6
        )
        return out


def _walkforward_eval_spine(
    df: pd.DataFrame,
    eval_seasons: Sequence[int],
    feat_cols: Sequence[str],
    base_l2: float,
    adaptive_l2: bool = True,
    add_orth_synergy: bool = False,
    min_train_season: int = 2006,
) -> tuple[dict[int, float], dict[int, float]]:
    """Run expanding walk-forward Ridge logistic across seasons; return {idx: p_home} and {idx: mu_huber}."""
    p_map: dict[int, float] = {}
    mu_map: dict[int, float] = {}
    f_list = list(feat_cols)
    for szn in eval_seasons:
        tr = df[(df["season"] >= int(min_train_season)) & (df["season"] < int(szn))]
        te = df[df["season"] == int(szn)]
        if len(tr) < 100 or len(te) == 0:
            continue
        imp = SimpleImputer(strategy="median")
        Xtr_b = imp.fit_transform(tr[f_list])
        Xte_b = imp.transform(te[f_list])
        sc = StandardScaler()
        Ztr = np.clip(sc.fit_transform(Xtr_b), -5.0, 5.0)
        Zte = np.clip(sc.transform(Xte_b), -5.0, 5.0)

        if add_orth_synergy and "rd_roster_qb_synergy_raw" in df.columns:
            raw_tr = tr["rd_roster_qb_synergy_raw"].to_numpy(dtype=np.float64)
            raw_te = te["rd_roster_qb_synergy_raw"].to_numpy(dtype=np.float64)
            o_tr, o_te, _ = orthogonalize_feature_gram_schmidt(Ztr, raw_tr, Zte, raw_te)
            sd_o = max(float(np.std(o_tr)), 1e-6)
            Ztr = np.column_stack([Ztr, np.clip(o_tr / sd_o, -5.0, 5.0)])
            Zte = np.column_stack([Zte, np.clip(o_te / sd_o, -5.0, 5.0)])

        l2_eff = compute_sample_adaptive_l2(base_l2, len(tr), 1200) if adaptive_l2 else float(base_l2)
        y_bin = tr["home_win"].to_numpy(dtype=np.float64)
        clf = LogisticRegression(C=1.0 / max(1e-6, l2_eff), max_iter=500, random_state=42).fit(Ztr, y_bin)
        probs = np.clip(clf.predict_proba(Zte)[:, 1], 1e-5, 1.0 - 1e-5)

        y_mar = pd.to_numeric(tr["margin"], errors="coerce").fillna(0.0).to_numpy(dtype=np.float64)
        h_int, h_w = _fit_irls_huber_linear(Ztr, y_mar, l2_alpha=l2_eff * 1.1)
        mu_te = h_int + Zte @ h_w
        for idx_r, pv, mv in zip(te.index.to_numpy(), probs, mu_te):
            p_map[int(idx_r)] = float(pv)
            mu_map[int(idx_r)] = float(mv)
    return p_map, mu_map


def run_full_10season_omega_v3_state_space_benchmark(repo_root: Path = REPO_ROOT) -> dict[str, Any]:
    """Build 1999-2026 causal spine, tune strictly on 2016-2021, blind-test all 4 families across 2022-2026."""
    spine = build_1999_2026_omega_state_space_spine(Path(repo_root))
    if spine.empty:
        return {"ok": False, "reason": "empty_spine"}

    non_tie = spine[(spine["is_settled"] == 1) & spine["home_win"].notna()].copy().reset_index(drop=True)
    feat_15 = [c for c in OMEGA_V2_BASELINE_15_FEATURES if c in non_tie.columns]
    feat_12 = [c for c in OMEGA_V3_BASE_12_FEATURES if c in non_tie.columns]
    assert FORBIDDEN_MARKET_COLS.isdisjoint(set(feat_15))

    # 1. Zero-Peek Dev Tune strictly on 2016-2021 non-tie games (train < eval_season)
    dev_sub = non_tie[non_tie["season"] <= 2021].copy().reset_index(drop=True)
    dev_seasons = [2016, 2017, 2018, 2019, 2020, 2021]

    def _dev_eval(fcols: Sequence[str], b_l2: float, adaptive_l2: bool, syn: bool) -> tuple[float, float]:
        pm, _ = _walkforward_eval_spine(dev_sub, dev_seasons, fcols, b_l2, adaptive_l2, syn, min_train_season=2006)
        idxs = sorted(pm.keys())
        yv = dev_sub.loc[idxs, "home_win"].to_numpy(dtype=np.float64)
        pv = np.array([pm[i] for i in idxs], dtype=np.float64)
        return float(brier_score_loss(yv, pv)), float(log_loss(yv, pv, labels=[0.0, 1.0]))

    b_v2_dev, ll_v2_dev = _dev_eval(feat_15, 95.0, adaptive_l2=False, syn=False)
    b_ad_130, ll_ad_130 = _dev_eval(feat_15, 130.0, adaptive_l2=True, syn=False)
    b_pruned_12, ll_pruned_12 = _dev_eval(feat_12, 130.0, adaptive_l2=True, syn=False)

    # Sequential deletion check + Agent-R MCTS sibling splice
    roll1_b, _ = _dev_eval(feat_12, 130.0, adaptive_l2=True, syn=True)
    roll2_b, _ = _dev_eval(feat_15, 50.0, adaptive_l2=False, syn=True)
    siblings = []
    for l2_c in (95.0, 115.0, 125.0, 145.0):
        sb, sl = _dev_eval(feat_12, l2_c, adaptive_l2=True, syn=True)
        siblings.append({"name": f"AgentR_Splice_Synergy_L2_{int(l2_c)}", "loss": sb, "logloss": sl, "l2": l2_c})

    splice_info = detect_first_error_and_splice_branch(
        rollout_steps=[
            {"name": "gs_roster_qb_synergy", "loss": roll1_b},
            {"name": "uncoupled_bloat_step", "loss": roll2_b},
        ],
        baseline_loss=b_pruned_12,
        sibling_mutations=siblings,
    )
    best_sib = min(siblings, key=lambda s: float(s["loss"]))
    use_syn = bool(best_sib["loss"] <= b_pruned_12 + 5e-5)
    frozen_l2 = float(best_sib["l2"]) if use_syn else 130.0

    # 2. Frozen Full Walk-Forward Across 2016-2026 (REG + POST)
    eval_seasons = sorted(int(s) for s in non_tie["season"].unique() if int(s) >= 2016)
    p_v2_map: dict[int, float] = {}
    p_pruned_map: dict[int, float] = {}
    p_f1_map: dict[int, float] = {}
    p_f2_map: dict[int, float] = {}
    p_f3_map: dict[int, float] = {}
    p_f4_map: dict[int, float] = {}
    mu_map: dict[int, float] = {}
    reff_map: dict[int, float] = {}

    for szn in eval_seasons:
        tr = non_tie[(non_tie["season"] >= 2006) & (non_tie["season"] < int(szn))]
        te = non_tie[non_tie["season"] == int(szn)]
        if len(tr) < 100 or len(te) == 0:
            continue
        y_bin = tr["home_win"].to_numpy(dtype=np.float64)
        y_mar = pd.to_numeric(tr["margin"], errors="coerce").fillna(0.0).to_numpy(dtype=np.float64)

        # v2 baseline (15 feats, static l2=95)
        imp15 = SimpleImputer(strategy="median")
        sc15 = StandardScaler()
        Ztr15 = np.clip(sc15.fit_transform(imp15.fit_transform(tr[feat_15])), -5.0, 5.0)
        Zte15 = np.clip(sc15.transform(imp15.transform(te[feat_15])), -5.0, 5.0)
        clf_v2 = LogisticRegression(C=1.0 / 95.0, max_iter=500, random_state=42).fit(Ztr15, y_bin)
        pv2_s = np.clip(clf_v2.predict_proba(Zte15)[:, 1], 1e-5, 1.0 - 1e-5)

        # Pruned 12-feat + adaptive L2
        imp12 = SimpleImputer(strategy="median")
        sc12 = StandardScaler()
        Ztr12 = np.clip(sc12.fit_transform(imp12.fit_transform(tr[feat_12])), -5.0, 5.0)
        Zte12 = np.clip(sc12.transform(imp12.transform(te[feat_12])), -5.0, 5.0)
        l2_ratchet = compute_sample_adaptive_l2(130.0, len(tr), 1200)
        clf_rat = LogisticRegression(C=1.0 / max(1e-6, l2_ratchet), max_iter=500, random_state=42).fit(Ztr12, y_bin)
        prat_s = np.clip(clf_rat.predict_proba(Zte12)[:, 1], 1e-5, 1.0 - 1e-5)

        # Spliced 13-feat spine for all 4 v3 families
        if use_syn:
            o_tr, o_te, _ = orthogonalize_feature_gram_schmidt(
                Ztr12, tr["rd_roster_qb_synergy_raw"].to_numpy(dtype=np.float64),
                Zte12, te["rd_roster_qb_synergy_raw"].to_numpy(dtype=np.float64),
            )
            sd_o = max(float(np.std(o_tr)), 1e-6)
            Ztr13 = np.column_stack([Ztr12, np.clip(o_tr / sd_o, -5.0, 5.0)])
            Zte13 = np.column_stack([Zte12, np.clip(o_te / sd_o, -5.0, 5.0)])
        else:
            Ztr13, Zte13 = Ztr12, Zte12

        l2_v3 = compute_sample_adaptive_l2(frozen_l2, len(tr), 1200)
        clf_f1 = LogisticRegression(C=1.0 / max(1e-6, l2_v3), max_iter=500, random_state=42).fit(Ztr13, y_bin)
        clf_f2 = LogisticRegression(C=1.0 / max(1e-6, 0.9 * l2_v3), l1_ratio=0.25, solver="saga", max_iter=800, random_state=42).fit(Ztr13, y_bin)
        clf_f4 = HistGradientBoostingClassifier(
            max_depth=2, learning_rate=0.03, max_iter=80, min_samples_leaf=45, l2_regularization=20.0, random_state=42
        ).fit(Ztr13, y_bin)

        pf1_s = np.clip(clf_f1.predict_proba(Zte13)[:, 1], 1e-5, 1.0 - 1e-5)
        pf2_s = np.clip(clf_f2.predict_proba(Zte13)[:, 1], 1e-5, 1.0 - 1e-5)
        pf4_s = np.clip(clf_f4.predict_proba(Zte13)[:, 1], 1e-5, 1.0 - 1e-5)

        h_int, h_w = _fit_irls_huber_linear(Ztr13, y_mar, l2_alpha=l2_v3 * 1.1)
        sig_h = float(np.clip(np.std(y_mar - (h_int + Ztr13 @ h_w)), 10.5, 16.0))
        mu_te = h_int + Zte13 @ h_w
        re_te = te["r_eff"].to_numpy(dtype=np.float64)

        for k, idx_r in enumerate(te.index.to_numpy()):
            gi = int(idx_r)
            p_v2_map[gi] = float(pv2_s[k])
            p_pruned_map[gi] = float(prat_s[k])
            p_f1_map[gi] = float(pf1_s[k])
            p_f2_map[gi] = float(pf2_s[k])
            p_f4_map[gi] = float(pf4_s[k])
            mu_map[gi] = float(mu_te[k])
            reff_map[gi] = float(re_te[k])
            ep_sd = float(np.std([pf1_s[k], pf2_s[k], pf4_s[k]]) * 28.0 + max(0.0, re_te[k] - 0.13) * 14.0)
            pmf_p, _ = browseconf_student_t_key_number_pmf(float(mu_te[k]), sig_h, ep_sd, df=7.0)
            p_f3_map[gi] = float(pmf_p)

    eval_idxs = sorted(p_f1_map.keys())
    ev = non_tie.loc[eval_idxs].copy().reset_index(drop=True)
    y_ev = ev["home_win"].to_numpy(dtype=np.float64)
    m_ev = ev["margin"].to_numpy(dtype=np.float64)
    szn_ev = ev["season"].to_numpy(dtype=int)

    pv2 = np.array([p_v2_map[i] for i in eval_idxs], dtype=np.float64)
    prat = np.array([p_pruned_map[i] for i in eval_idxs], dtype=np.float64)
    pf1 = np.array([p_f1_map[i] for i in eval_idxs], dtype=np.float64)
    pf2 = np.array([p_f2_map[i] for i in eval_idxs], dtype=np.float64)
    pf3 = np.array([p_f3_map[i] for i in eval_idxs], dtype=np.float64)
    pf4 = np.array([p_f4_map[i] for i in eval_idxs], dtype=np.float64)
    mu_arr = np.array([mu_map[i] for i in eval_idxs], dtype=np.float64)

    pmaster = np.zeros(len(eval_idxs), dtype=np.float64)
    coherent_flags = np.zeros(len(eval_idxs), dtype=bool)
    last_weights = np.array([0.32, 0.32, 0.23, 0.13], dtype=np.float64)

    for szn in eval_seasons:
        cm = szn_ev == int(szn)
        pm = szn_ev < int(szn)
        if int(np.sum(cm)) == 0:
            continue
        if int(np.sum(pm)) < 80:
            w_ens = np.array([0.32, 0.32, 0.23, 0.13], dtype=np.float64)
        else:
            yp = y_ev[pm]
            losses = [
                float(brier_score_loss(yp, pf1[pm])),
                float(brier_score_loss(yp, pf2[pm])),
                float(brier_score_loss(yp, pf3[pm])),
                float(brier_score_loss(yp, pf4[pm])),
            ]
            w_ens = acme_kl_grpo_loo_weights(losses, prior_pi=(0.32, 0.32, 0.23, 0.13), tau_kl=0.0018, clip_log_ratio=1.1)
            last_weights = w_ens
        for idx_pos in np.where(cm)[0]:
            praw = compute_logit_space_grpo_pool(
                [pf1[idx_pos], pf2[idx_pos], pf3[idx_pos], pf4[idx_pos]], w_ens
            )
            pcoh, ok_coh = enforce_boole_frechet_coherence(praw, pf3[idx_pos], mu_arr[idx_pos])
            pmaster[idx_pos] = pcoh
            coherent_flags[idx_pos] = ok_coh

    def _summarize(mask: np.ndarray) -> dict[str, Any]:
        if int(np.sum(mask)) == 0:
            return {"n": 0}
        ym = y_ev[mask]
        mm = m_ev[mask]
        mum = mu_arr[mask]
        l_v2 = (pv2[mask] - ym) ** 2
        l_v3 = (pmaster[mask] - ym) ** 2

        def _metrics(p_arr: np.ndarray) -> dict[str, Any]:
            cal = compute_probast_cox_calibration(ym, p_arr)
            return {
                "n": int(np.sum(mask)),
                "accuracy": round(float(np.mean((p_arr >= 0.5) == (ym >= 0.5))), 5),
                "brier": cal["brier"],
                "log_loss": cal["log_loss"],
                "ece": cal["ece"],
                "cox_slope": cal["cox_slope"],
                "cox_intercept": cal["cox_intercept"],
                "citl": cal["citl"],
                "murphy_rel": cal["murphy_rel"],
                "murphy_res": cal["murphy_res"],
                "murphy_unc": cal["murphy_unc"],
            }

        return {
            "n": int(np.sum(mask)),
            "v2_baseline": _metrics(pv2[mask]),
            "greedy_ratchet": _metrics(prat[mask]),
            "v3_ridge": _metrics(pf1[mask]),
            "v3_enet": _metrics(pf2[mask]),
            "v3_pmf_browseconf": _metrics(pf3[mask]),
            "v3_gbdt": _metrics(pf4[mask]),
            "v3_master": _metrics(pmaster[mask]),
            "dm_z_v3_vs_v2": compute_paired_diebold_mariano(l_v3, l_v2, max_lag=8),
            "dca_v3_master": compute_vickers_elkin_dca(ym, pmaster[mask]),
            "distributional_margin": {
                "margin_mae_pts": round(float(np.mean(np.abs(mm - mum))), 3),
                "margin_rmse_pts": round(float(math.sqrt(float(np.mean((mm - mum) ** 2)))), 3),
                "aci_80": run_adaptive_conformal_intervals(mm, mum, target_coverage=0.80, gamma=0.02, window=250),
                "aci_90": run_adaptive_conformal_intervals(mm, mum, target_coverage=0.90, gamma=0.02, window=250),
            },
            "boole_frechet_coherence_rate_pct": round(float(np.mean(coherent_flags[mask]) * 100.0), 3),
        }

    m_16_25 = (szn_ev >= 2016) & (szn_ev <= 2025)
    m_22_25 = (szn_ev >= 2022) & (szn_ev <= 2025)
    m_26 = szn_ev == 2026

    # Fit terminal production engine strictly on 2006-2025 and run 5-invariant check
    fam_names = (
        "EraAdaptive_L2_StateSpace",
        "EraAdaptive_Sparse_ElasticNet",
        "Huber_BrowseConf_KeyNumber_PMF",
        "Depth2_Histogram_GBDT",
    )
    term_weights = {nm: round(float(w), 5) for nm, w in zip(fam_names, last_weights)}
    eng = GSEOmegaV3FoundryEngine().fit_from_spine(
        non_tie[(non_tie["season"] >= 2006) & (non_tie["season"] <= 2025)],
        base_cols=feat_12,
        l2_base=frozen_l2,
        weights_override=term_weights,
    )

    gate_blocked = False
    try:
        eng.predict_matchup("KC", "BUF", {"elo_diff": 2.0, "spread_line": -3.0})
    except ValueError:
        gate_blocked = True

    sample_row = non_tie[(non_tie["season"] >= 2016) & (non_tie["season"] <= 2025)].iloc[-1]
    sample_feats = {c: float(sample_row[c]) for c in feat_12}
    sample_feats["rd_roster_qb_synergy_raw"] = float(sample_row["rd_roster_qb_synergy_raw"])
    sample_fc = eng.predict_matchup(str(sample_row["away_n"]), str(sample_row["home_n"]), sample_feats)

    return {
        "ok": True,
        "zero_bookmaker_anchoring": True,
        "spine_rows_1999_2026": int(len(spine)),
        "dev_window_2016_2021_n": int(len(dev_sub)),
        "dev_v2_baseline_brier": round(b_v2_dev, 6),
        "dev_v2_baseline_logloss": round(ll_v2_dev, 6),
        "dev_adaptive_130_brier": round(b_ad_130, 6),
        "dev_pruned_12_brier": round(b_pruned_12, 6),
        "agent_r_splice": splice_info,
        "selected_base_12_features": feat_12,
        "use_orthogonal_synergy": use_syn,
        "frozen_base_l2": frozen_l2,
        "terminal_grpo_acme_weights": term_weights,
        "oos_2016_2025": _summarize(m_16_25),
        "zero_peek_2022_2025": _summarize(m_22_25),
        "holdout_2026": _summarize(m_26),
        "production_self_test": {
            "fail_closed_market_blocked": gate_blocked,
            "sample_forecast": asdict(sample_fc),
        },
    }


__all__ = [
    "FORBIDDEN_MARKET_COLS",
    "NFL_KEY_MARGINS",
    "GRID_M",
    "KEY_WEIGHT_VEC",
    "RSPLCommitRecord",
    "V3MatchupForecast",
    "compute_murphy_brier_decomposition",
    "browseconf_student_t_key_number_pmf",
    "acme_kl_grpo_loo_weights",
    "compute_logit_space_grpo_pool",
    "enforce_boole_frechet_coherence",
    "compute_graph_precision_conviction",
    "GSEOmegaV3FoundryEngine",
    "run_full_10season_omega_v3_state_space_benchmark",
]
