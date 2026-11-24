"""Wave AB Clean-Room Kernels: Covariate-Driven Sticky HMM, Copula HMM, Tracking GCA,
Ridge Bradley-Terry Pass-Block, Step-and-Turn von Mises, Catalytic Multinomial EP,
Fuzzy Spatial Trajectory, Quantity-Quality Simulation, Adaptive Glicko-2, Elo SDR,
Dynamic Bivariate Poisson & Fast Resistance Graph Laplacian (15 alphaXiv/arXiv papers).

Strict 7-bit ASCII, acyclic (zero imports from wave_z / wave_aa).
"""
from __future__ import annotations

import math
from typing import Any, Mapping, Sequence

import numpy as np
from scipy import optimize, special, stats
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler


def _sigmoid(x: np.ndarray | float) -> np.ndarray | float:
    return 1.0 / (1.0 + np.exp(-np.clip(x, -30.0, 30.0)))


def _softmax_rows(logits: np.ndarray) -> np.ndarray:
    shifted = logits - np.max(logits, axis=-1, keepdims=True)
    ex = np.exp(shifted)
    return ex / np.maximum(np.sum(ex, axis=-1, keepdims=True), 1e-15)


class CovariateDrivenStickyHMM:
    """K-state Covariate-Driven Sticky HMM (arXiv:2303.17863, 2611.08445, 2003.10791, 2308.02414).

    Step-varying transition logits depend on covariates x_t and stickiness kappa >= 0:
        log_tilde_Gamma_{ij}(x_t) = kappa * I[i == j] + eta_{ij,0} + eta_{ij}^T x_t
    and within-state binary action emission follows covariate logistic regression:
        P(a_t = 1 | s_t = k, x_t) = sigmoid(beta_{k,0} + beta_k^T x_t).
    """

    def __init__(self, n_states: int = 2, kappa: float = 0.85, random_state: int = 42) -> None:
        if int(n_states) < 2:
            raise ValueError("n_states must be >= 2")
        self.n_states: int = int(n_states)
        self.kappa: float = float(kappa)
        self.random_state: int = int(random_state)
        self.n_features: int = 0
        self.scaler_mean_: np.ndarray = np.zeros(0, dtype=np.float64)
        self.scaler_std_: np.ndarray = np.ones(0, dtype=np.float64)
        self.init_probs_: np.ndarray = np.full(self.n_states, 1.0 / self.n_states, dtype=np.float64)
        self.trans_intercept_: np.ndarray = np.zeros((self.n_states, self.n_states), dtype=np.float64)
        self.trans_coef_: np.ndarray = np.zeros((self.n_states, self.n_states, 0), dtype=np.float64)
        self.emit_intercept_: np.ndarray = np.zeros(self.n_states, dtype=np.float64)
        self.emit_coef_: np.ndarray = np.zeros((self.n_states, 0), dtype=np.float64)
        self._fitted: bool = False

    def _scale(self, X: np.ndarray) -> np.ndarray:
        arr = np.asarray(X, dtype=np.float64)
        if arr.ndim == 1:
            arr = arr[None, :]
        return np.clip((arr - self.scaler_mean_) / self.scaler_std_, -6.0, 6.0)

    def _transition_matrices(self, Z_seq: np.ndarray) -> np.ndarray:
        K = self.n_states
        eye_k = self.kappa * np.eye(K, dtype=np.float64)[None, :, :]
        logits = (
            eye_k
            + self.trans_intercept_[None, :, :]
            + np.einsum("td,ijd->tij", Z_seq, self.trans_coef_)
        )
        return _softmax_rows(logits)

    def _emission_probs(self, Z_seq: np.ndarray) -> np.ndarray:
        logits = self.emit_intercept_[None, :] + Z_seq @ self.emit_coef_.T
        return np.clip(np.asarray(_sigmoid(logits), dtype=np.float64), 1e-5, 1.0 - 1e-5)

    def _forward_backward_z(
        self, Z_seq: np.ndarray, y_seq: np.ndarray
    ) -> tuple[float, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        t_len = Z_seq.shape[0]
        K = self.n_states
        Gamma = self._transition_matrices(Z_seq)
        p_one = self._emission_probs(Z_seq)
        y = np.asarray(y_seq, dtype=np.float64).ravel()
        emit = np.where(y[:, None] > 0.5, p_one, 1.0 - p_one)

        alpha = np.zeros((t_len, K), dtype=np.float64)
        pred_state = np.zeros((t_len, K), dtype=np.float64)
        scales = np.zeros(t_len, dtype=np.float64)

        pred_state[0] = self.init_probs_ / max(1e-15, float(np.sum(self.init_probs_)))
        raw0 = pred_state[0] * emit[0]
        s0 = max(1e-30, float(np.sum(raw0)))
        alpha[0] = raw0 / s0
        scales[0] = s0

        for t in range(1, t_len):
            pred_state[t] = alpha[t - 1] @ Gamma[t]
            raw_t = pred_state[t] * emit[t]
            st = max(1e-30, float(np.sum(raw_t)))
            alpha[t] = raw_t / st
            scales[t] = st

        ll = float(np.sum(np.log(np.maximum(scales, 1e-30))))
        beta = np.ones((t_len, K), dtype=np.float64)
        for t in range(t_len - 2, -1, -1):
            b_next = beta[t + 1] * emit[t + 1]
            raw_b = Gamma[t + 1] @ b_next
            beta[t] = raw_b / max(1e-30, float(np.sum(raw_b)))

        gamma = alpha * beta
        gamma /= np.maximum(np.sum(gamma, axis=1, keepdims=True), 1e-15)

        xi = np.zeros((max(0, t_len - 1), K, K), dtype=np.float64)
        for t in range(t_len - 1):
            m = np.outer(alpha[t], beta[t + 1] * emit[t + 1]) * Gamma[t + 1]
            ms = float(np.sum(m))
            xi[t] = m / max(1e-30, ms)

        pred_y = np.sum(pred_state * p_one, axis=1)
        return ll, np.clip(pred_y, 1e-5, 1.0 - 1e-5), alpha, gamma, pred_state, xi

    def fit(
        self,
        sequences_X: Sequence[np.ndarray],
        sequences_y: Sequence[np.ndarray],
        max_iter: int = 20,
        l2_reg: float = 2.0,
    ) -> "CovariateDrivenStickyHMM":
        """Fit Sticky Covariate-Transition HMM via regularized EM Baum-Welch."""
        if not sequences_X or len(sequences_X) != len(sequences_y):
            raise ValueError("sequences_X and sequences_y must be matching non-empty sequences")

        X_all = np.vstack([np.asarray(x, dtype=np.float64) for x in sequences_X])
        y_all = np.concatenate([np.asarray(y, dtype=np.float64).ravel() for y in sequences_y])
        self.n_features = X_all.shape[1]
        sc = StandardScaler().fit(X_all)
        self.scaler_mean_ = np.asarray(sc.mean_, dtype=np.float64)
        self.scaler_std_ = np.maximum(np.asarray(sc.scale_, dtype=np.float64), 1e-6)
        Z_seqs = [self._scale(np.asarray(x, dtype=np.float64)) for x in sequences_X]
        y_seqs = [np.asarray(y, dtype=np.float64).ravel() for y in sequences_y]

        # Break state symmetry via pooled logistic fit + aggressive/conservative intercept offset
        Z_all = np.vstack(Z_seqs)
        base_lr = LogisticRegression(C=1.0 / max(1e-3, float(l2_reg)), max_iter=300, random_state=self.random_state).fit(
            Z_all, y_all
        )
        K = self.n_states
        self.init_probs_ = np.full(K, 1.0 / K, dtype=np.float64)
        self.trans_intercept_ = np.zeros((K, K), dtype=np.float64)
        self.trans_coef_ = np.zeros((K, K, self.n_features), dtype=np.float64)
        offsets = np.linspace(-0.65, 0.65, K)
        self.emit_intercept_ = np.array([float(base_lr.intercept_[0]) + float(offsets[k]) for k in range(K)], dtype=np.float64)
        self.emit_coef_ = np.tile(np.asarray(base_lr.coef_[0], dtype=np.float64), (K, 1))
        for k in range(K):
            if k == K - 1:
                self.emit_coef_[k] *= 1.15

        reg_val = max(1e-2, float(l2_reg))
        for _ in range(max(1, int(max_iter))):
            init_acc = np.zeros(K, dtype=np.float64)
            gammas: list[np.ndarray] = []
            xis: list[np.ndarray] = []
            z_steps_trans: list[np.ndarray] = []

            for Zs, ys in zip(Z_seqs, y_seqs):
                if Zs.shape[0] == 0:
                    continue
                _, _, _, g_s, _, x_s = self._forward_backward_z(Zs, ys)
                init_acc += g_s[0]
                gammas.append(g_s)
                if Zs.shape[0] > 1:
                    xis.append(x_s)
                    z_steps_trans.append(Zs[1:])

            self.init_probs_ = np.maximum(init_acc / max(1.0, float(np.sum(init_acc))), 1e-4)
            self.init_probs_ /= float(np.sum(self.init_probs_))

            G_all = np.vstack(gammas)
            for k in range(K):
                wk = np.maximum(G_all[:, k], 1e-6)
                lr_k = LogisticRegression(
                    C=1.0 / reg_val, max_iter=200, random_state=self.random_state
                ).fit(Z_all, y_all, sample_weight=wk)
                self.emit_intercept_[k] = float(lr_k.intercept_[0])
                self.emit_coef_[k] = np.asarray(lr_k.coef_[0], dtype=np.float64)

            if xis:
                Xi_all = np.vstack(xis)
                Zt_all = np.vstack(z_steps_trans)
                for i_s in range(K):
                    xi_row = Xi_all[:, i_s, :]

                    def _trans_obj(theta: np.ndarray, i_idx: int = i_s, xm: np.ndarray = xi_row) -> float:
                        mat = theta.reshape(K, self.n_features + 1)
                        b0 = mat[:, 0]
                        W = mat[:, 1:]
                        eye_vec = np.zeros(K, dtype=np.float64)
                        eye_vec[i_idx] = self.kappa
                        logits = eye_vec[None, :] + b0[None, :] + Zt_all @ W.T
                        logits -= np.max(logits, axis=1, keepdims=True)
                        lse = np.log(np.maximum(np.sum(np.exp(logits), axis=1, keepdims=True), 1e-15))
                        logp = logits - lse
                        nll = -float(np.sum(xm * logp)) / max(1.0, float(len(Zt_all)))
                        pen = 0.5 * (reg_val / max(10.0, float(len(Zt_all)))) * float(np.sum(W ** 2) + 0.1 * np.sum(b0 ** 2))
                        return nll + pen

                    x0 = np.column_stack([self.trans_intercept_[i_s], self.trans_coef_[i_s]]).ravel()
                    res = optimize.minimize(_trans_obj, x0=x0, method="L-BFGS-B", options={"maxiter": 25})
                    fitted_mat = res.x.reshape(K, self.n_features + 1)
                    self.trans_intercept_[i_s] = fitted_mat[:, 0]
                    self.trans_coef_[i_s] = fitted_mat[:, 1:]

        self._fitted = True
        return self

    def forward_filter_and_smooth(self, X_seq: np.ndarray, y_seq: np.ndarray) -> dict[str, Any]:
        """Causal forward Predict_{k+1|k} / Filter_k plus backward Smooth_{0:K|K}."""
        if not self._fitted:
            raise RuntimeError("CovariateDrivenStickyHMM must be fitted first")
        Z_seq = self._scale(np.asarray(X_seq, dtype=np.float64))
        ll, pred_y, alpha, gamma, _, _ = self._forward_backward_z(Z_seq, y_seq)
        return {
            "log_likelihood": ll,
            "predictive_probs": pred_y,
            "filtered_states": alpha,
            "smoothed_states": gamma,
        }

    def predict_masked_action_probs(
        self,
        x_t: Sequence[float] | np.ndarray,
        prev_filtered_state: Sequence[float] | np.ndarray,
        feasible_mask: Sequence[bool] | Sequence[float] | None = None,
    ) -> np.ndarray:
        """Daruna et al. (2611.08445) feasibility-masked binary [p_run, p_pass] forecast."""
        if not self._fitted:
            raise RuntimeError("CovariateDrivenStickyHMM must be fitted first")
        Zt = self._scale(np.asarray(x_t, dtype=np.float64).reshape(1, -1))
        Gamma_t = self._transition_matrices(Zt)[0]
        p_prev = np.maximum(np.asarray(prev_filtered_state, dtype=np.float64).ravel(), 0.0)
        p_prev /= max(1e-12, float(np.sum(p_prev)))
        next_state = p_prev @ Gamma_t
        p1 = float(np.dot(next_state, self._emission_probs(Zt)[0]))
        probs = np.array([1.0 - p1, p1], dtype=np.float64)
        if feasible_mask is not None:
            mask = np.maximum(np.asarray(feasible_mask, dtype=np.float64).ravel(), 0.0)
            masked = probs * mask
            tot = float(np.sum(masked))
            probs = masked / tot if tot > 1e-12 else mask / max(1e-12, float(np.sum(mask)))
        return probs

    def stationary_and_sojourn_metrics(self, x_mean: Sequence[float] | np.ndarray | None = None) -> dict[str, Any]:
        """Calvo et al. (2303.17863) stationary occupancy pi and expected state sojourn times."""
        if not self._fitted:
            raise RuntimeError("CovariateDrivenStickyHMM must be fitted first")
        Z_bar = (
            self._scale(np.asarray(x_mean, dtype=np.float64).reshape(1, -1))
            if x_mean is not None
            else np.zeros((1, self.n_features), dtype=np.float64)
        )
        Gamma = self._transition_matrices(Z_bar)[0]
        eigvals, eigvecs = np.linalg.eig(Gamma.T)
        idx = int(np.argmin(np.abs(eigvals - 1.0)))
        pi = np.real(eigvecs[:, idx])
        if float(np.sum(pi)) < 0.0:
            pi = -pi
        pi = np.maximum(pi, 0.0)
        pi /= max(1e-12, float(np.sum(pi)))
        diag = np.clip(np.diag(Gamma), 0.0, 0.9999)
        sojourn = [round(1.0 / (1.0 - float(d)), 3) for d in diag]
        return {
            "transition_matrix_at_mean": np.round(Gamma, 5).tolist(),
            "stationary_distribution": [round(float(v), 5) for v in pi],
            "expected_sojourn_steps": sojourn,
        }


def compute_gaussian_copula_hmm_emission(
    u1: float | Sequence[float] | np.ndarray,
    u2: float | Sequence[float] | np.ndarray,
    rho: float,
) -> np.ndarray:
    """Otting et al. (2002.01193) bivariate Gaussian copula emission density c_rho(u1, u2)."""
    r = float(np.clip(rho, -0.98, 0.98))
    u1_a = np.clip(np.asarray(u1, dtype=np.float64), 1e-6, 1.0 - 1e-6)
    u2_a = np.clip(np.asarray(u2, dtype=np.float64), 1e-6, 1.0 - 1e-6)
    z1 = stats.norm.ppf(u1_a)
    z2 = stats.norm.ppf(u2_a)
    denom = 1.0 - r * r
    exponent = -(r * r * (z1 * z1 + z2 * z2) - 2.0 * r * z1 * z2) / (2.0 * denom)
    return np.asarray(np.exp(np.clip(exponent, -50.0, 50.0)) / math.sqrt(denom), dtype=np.float64)


def compute_defensive_convergence_and_gca(
    att_pos: Sequence[float] | np.ndarray,
    att_vel: Sequence[float] | np.ndarray,
    def_pos: Sequence[float] | np.ndarray,
    def_vel: Sequence[float] | np.ndarray,
    actual_threat_probs: Sequence[float] | np.ndarray,
    counterfactual_ghost_threat_probs: Sequence[Sequence[float]] | np.ndarray,
) -> dict[str, float]:
    """Groom, Wang & Belo (2601.00748) closing convergence, v_perp and Ghosting Counterfactual Advantage."""
    pa = np.asarray(att_pos, dtype=np.float64).ravel()
    va = np.asarray(att_vel, dtype=np.float64).ravel()
    pd_ = np.asarray(def_pos, dtype=np.float64).ravel()
    vd = np.asarray(def_vel, dtype=np.float64).ravel()
    diff = pd_ - pa
    dist = float(np.linalg.norm(diff))
    if dist < 1e-8:
        v_conv = 0.0
        v_perp = float(np.linalg.norm(vd - va))
    else:
        u = diff / dist
        rel_v = va - vd
        v_conv = float(np.dot(rel_v, u))
        v_orth = rel_v - v_conv * u
        v_perp = float(np.linalg.norm(v_orth))

    p_act = np.asarray(actual_threat_probs, dtype=np.float64).ravel()
    p_ghost = np.asarray(counterfactual_ghost_threat_probs, dtype=np.float64)
    if p_ghost.ndim == 1:
        p_ghost = p_ghost[None, :]
    min_ghost_threat = float(np.min(np.sum(p_ghost, axis=1)))
    gca = min_ghost_threat - float(np.sum(p_act))
    return {
        "separation_distance": dist,
        "closing_velocity_convergence": v_conv,
        "orthogonal_velocity": v_perp,
        "gca_advantage": gca,
    }


def fit_ridge_bradley_terry_pass_block(
    rusher_ids: Sequence[str],
    blocker_id_lists: Sequence[Sequence[str]],
    win_under_25s: Sequence[float] | Sequence[int],
    l2_rush: float = 2.0,
    l2_block: float = 2.0,
    disruption_betas: Mapping[str, float] | None = None,
) -> dict[str, Any]:
    """Pipping-Gamon et al. (2604.01491) opponent-adjusted ridge Bradley-Terry pass rush/block."""
    n_obs = len(rusher_ids)
    if n_obs == 0 or len(blocker_id_lists) != n_obs or len(win_under_25s) != n_obs:
        raise ValueError("rusher_ids, blocker_id_lists, and win_under_25s must have identical non-zero length")

    rushers = sorted({str(r) for r in rusher_ids})
    blockers = sorted({str(b) for bs in blocker_id_lists for b in bs})
    r_map = {r: i for i, r in enumerate(rushers)}
    b_map = {b: i for i, b in enumerate(blockers)}
    nr, nb = len(rushers), len(blockers)

    X_r = np.zeros((n_obs, nr), dtype=np.float64)
    X_b = np.zeros((n_obs, nb), dtype=np.float64)
    dbl = np.zeros(n_obs, dtype=np.float64)
    for k in range(n_obs):
        X_r[k, r_map[str(rusher_ids[k])]] = 1.0
        bs = list(blocker_id_lists[k])
        mk = max(1, len(bs))
        for b in bs:
            X_b[k, b_map[str(b)]] -= 1.0 / mk
        if len(bs) >= 2:
            dbl[k] = 1.0
    y = np.asarray(win_under_25s, dtype=np.float64).ravel()

    def _obj(theta: np.ndarray) -> float:
        alpha = theta[0]
        delta = theta[1]
        r_vec = theta[2 : 2 + nr]
        b_vec = theta[2 + nr :]
        logits = alpha + delta * dbl + X_r @ r_vec + X_b @ b_vec
        p = np.clip(_sigmoid(logits), 1e-8, 1.0 - 1e-8)
        nll = -float(np.sum(y * np.log(p) + (1.0 - y) * np.log(1.0 - p)))
        pen = 0.5 * float(l2_rush) * float(np.sum(r_vec ** 2)) + 0.5 * float(l2_block) * float(np.sum(b_vec ** 2)) + 0.05 * float(delta ** 2)
        return nll + pen

    x0 = np.zeros(2 + nr + nb, dtype=np.float64)
    res = optimize.minimize(_obj, x0=x0, method="L-BFGS-B", options={"maxiter": 250})
    alpha_hat = float(res.x[0])
    delta_hat = float(res.x[1])
    r_hat = res.x[2 : 2 + nr] - float(np.mean(res.x[2 : 2 + nr]))
    b_hat = res.x[2 + nr :] - float(np.mean(res.x[2 + nr :]))

    betas = dict(disruption_betas or {"sack": -1.65, "hit": -0.62, "hurry": -0.28})
    b_sack = betas.get("sack", -1.65)
    b_sack_denom = b_sack if abs(b_sack) > 1e-8 else -1.0
    disruption_weights = {str(k): round(float(v) / b_sack_denom, 5) for k, v in betas.items()}

    return {
        "intercept": alpha_hat,
        "double_team_delta": delta_hat,
        "rusher_ratings": {r: float(r_hat[i]) for i, r in enumerate(rushers)},
        "blocker_ratings": {b: float(b_hat[i]) for i, b in enumerate(blockers)},
        "sack_normalized_disruption_weights": disruption_weights,
    }


def evaluate_step_and_turn_von_mises(
    X: np.ndarray | Sequence[Sequence[float]],
    step_lengths: Sequence[float] | np.ndarray,
    turn_angles_rad: Sequence[float] | np.ndarray,
    beta_sl: Sequence[float] | np.ndarray,
    sigma_sl: float,
    alpha_ta: float,
    beta_ta: Sequence[float] | np.ndarray,
    yardline_start: Sequence[float] | np.ndarray,
    kappa: float = 4.0,
) -> dict[str, np.ndarray]:
    """Nguyen & Yurko (2603.17866) NFL Step-and-Turn Gaussian step + von Mises half-tangent link."""
    X_arr = np.asarray(X, dtype=np.float64)
    if X_arr.ndim == 1:
        X_arr = X_arr[None, :]
    sl = np.asarray(step_lengths, dtype=np.float64).ravel()
    ta = np.asarray(turn_angles_rad, dtype=np.float64).ravel()
    ys = np.asarray(yardline_start, dtype=np.float64).ravel()

    mu_sl = X_arr @ np.asarray(beta_sl, dtype=np.float64).ravel()
    sig = max(1e-4, float(sigma_sl))
    logp_sl = -0.5 * np.log(2.0 * math.pi * sig * sig) - 0.5 * ((sl - mu_sl) / sig) ** 2

    lin_ta = float(alpha_ta) + X_arr @ np.asarray(beta_ta, dtype=np.float64).ravel()
    mu_ta = 2.0 * np.arctan(lin_ta)
    kap = max(1e-4, float(kappa))
    # special.i0e(k) = exp(-k) * I0(k) => log I0(k) = k + log(i0e(k))
    log_norm = math.log(2.0 * math.pi) + kap + float(np.log(max(1e-30, float(special.i0e(kap)))))
    logp_ta = kap * np.cos(ta - mu_ta) - log_norm

    expected_end_yardline = ys - mu_sl * np.cos(mu_ta)
    return {
        "mu_step_length": mu_sl,
        "mu_turn_angle": mu_ta,
        "log_likelihood": logp_sl + logp_ta,
        "expected_end_yardline": expected_end_yardline,
    }


def fit_catalytic_prior_multinomial_ep(
    X_tr: np.ndarray | Sequence[Sequence[float]],
    y_tr_7class: Sequence[int] | np.ndarray,
    drive_play_counts_tr: Sequence[int] | np.ndarray,
    X_te: np.ndarray | Sequence[Sequence[float]],
    tau_catalytic: float = 40.0,
    point_values: Sequence[float] = (7.0, 3.0, -0.7, -2.2, -2.5, 0.0, -6.5),
) -> dict[str, Any]:
    """Brill, Yee & Deshpande (2409.04889) drive-weighted + catalytic-prior 7-class multinomial NFL EP."""
    Xtr = np.asarray(X_tr, dtype=np.float64)
    Xte = np.asarray(X_te, dtype=np.float64)
    ytr = np.asarray(y_tr_7class, dtype=np.int64).ravel()
    dcounts = np.maximum(np.asarray(drive_play_counts_tr, dtype=np.float64).ravel(), 1.0)
    n_classes = len(point_values)
    pv = np.asarray(point_values, dtype=np.float64)

    w_obs = 1.0 / dcounts
    w_obs *= float(len(ytr)) / max(1e-9, float(np.sum(w_obs)))

    sc = StandardScaler().fit(Xtr)
    Ztr = np.clip(sc.transform(Xtr), -6.0, 6.0)
    Zte = np.clip(sc.transform(Xte), -6.0, 6.0)

    # Catalytic synthetic pseudo-grid spanning observed feature ranges across all 7 classes
    rng = np.random.default_rng(20261124)
    n_syn_points = 42
    q_lo = np.quantile(Ztr, 0.05, axis=0)
    q_hi = np.quantile(Ztr, 0.95, axis=0)
    syn_locs = rng.uniform(q_lo, q_hi, size=(n_syn_points, Ztr.shape[1]))

    # Domain-informed smooth empirical base rates adjusted mildly by field-position coordinate
    counts = np.bincount(np.clip(ytr, 0, n_classes - 1), minlength=n_classes).astype(np.float64) + 1.0
    base_prior = counts / float(np.sum(counts))

    X_cat_list: list[np.ndarray] = []
    y_cat_list: list[int] = []
    w_cat_list: list[float] = []
    tau_total = max(0.0, float(tau_catalytic))
    for i_pt in range(n_syn_points):
        loc = syn_locs[i_pt]
        # Nudge TD vs Punt prior gently with first standardized axis if informative
        tilt = float(np.clip(-0.15 * loc[min(2, Ztr.shape[1] - 1)], -0.4, 0.4))
        p_loc = base_prior.copy()
        p_loc[0] *= math.exp(tilt)
        p_loc[2] *= math.exp(-tilt)
        p_loc /= float(np.sum(p_loc))
        for cls_k in range(n_classes):
            X_cat_list.append(loc)
            y_cat_list.append(cls_k)
            w_cat_list.append((tau_total / float(n_syn_points)) * float(p_loc[cls_k]))

    if tau_total > 0.0 and X_cat_list:
        Z_aug = np.vstack([Ztr, np.asarray(X_cat_list, dtype=np.float64)])
        y_aug = np.concatenate([ytr, np.asarray(y_cat_list, dtype=np.int64)])
        w_aug = np.concatenate([w_obs, np.asarray(w_cat_list, dtype=np.float64)])
    else:
        Z_aug, y_aug, w_aug = Ztr, ytr, w_obs

    clf = LogisticRegression(C=1.5, max_iter=500, random_state=42).fit(Z_aug, y_aug, sample_weight=w_aug)
    raw_probs = clf.predict_proba(Zte)
    probs_full = np.full((Zte.shape[0], n_classes), 1e-6, dtype=np.float64)
    for col_j, cls_val in enumerate(clf.classes_):
        if 0 <= int(cls_val) < n_classes:
            probs_full[:, int(cls_val)] = np.clip(raw_probs[:, col_j], 1e-6, 1.0)
    probs_full /= np.maximum(np.sum(probs_full, axis=1, keepdims=True), 1e-12)
    ep_te = probs_full @ pv
    return {
        "probs_te": probs_full,
        "ep_te": ep_te,
        "tau_catalytic": tau_total,
    }


def encode_fuzzy_spatial_formation(
    positions_xy: np.ndarray | Sequence[Sequence[float]],
    velocities_xy: np.ndarray | Sequence[Sequence[float]] | None = None,
    x_centers: Sequence[float] = (20.0, 50.0, 80.0),
    y_centers: Sequence[float] = (13.3, 26.65, 40.0),
    sigma_xy: float = 18.0,
) -> np.ndarray:
    """Shokrollahi, Rohani & Nobakhti (2109.07570) permutation-invariant fuzzy spatial-velocity zones."""
    pos = np.asarray(positions_xy, dtype=np.float64)
    if pos.ndim != 2 or pos.shape[1] != 2 or pos.shape[0] == 0:
        raise ValueError("positions_xy must be non-empty (N, 2)")
    if velocities_xy is not None:
        vel = np.asarray(velocities_xy, dtype=np.float64)
        speeds = np.linalg.norm(vel, axis=1) + 1.0
    else:
        speeds = np.ones(pos.shape[0], dtype=np.float64)

    grid = np.array([(xc, yc) for xc in x_centers for yc in y_centers], dtype=np.float64)
    sig2 = max(1e-3, float(sigma_xy) ** 2)
    d2 = np.sum((pos[:, None, :] - grid[None, :, :]) ** 2, axis=2)
    mem = np.exp(-0.5 * d2 / sig2)
    mem /= np.maximum(np.sum(mem, axis=1, keepdims=True), 1e-12)
    spatial_mass = np.mean(mem, axis=0)
    vel_mass = np.mean(mem * speeds[:, None], axis=0)
    vel_mass /= max(1e-12, float(np.sum(vel_mass)))
    return np.concatenate([spatial_mass, vel_mass])


def simulate_quantity_quality_match_outcomes(
    elo_diff: float,
    base_drives: float = 11.2,
    drive_sd: float = 1.35,
    base_epa_per_drive: float = 0.12,
    qual_sd: float = 1.15,
    n_sims: int = 4000,
    seed: int = 42,
) -> dict[str, float]:
    """Mendes-Neves et al. (2501.05873) two-stage Elo-conditioned quantity x quality match simulation."""
    rng = np.random.default_rng(int(seed))
    n = max(200, int(n_sims))
    adv = float(elo_diff) / 40.0
    lam_h = max(4.0, float(base_drives) + 0.35 * adv)
    lam_a = max(4.0, float(base_drives) - 0.35 * adv)
    q_h_mu = 1.85 + 0.55 * adv + 0.25 * float(base_epa_per_drive)
    q_a_mu = 1.85 - 0.55 * adv

    n_h = np.maximum(1.0, rng.normal(lam_h, float(drive_sd), size=n))
    n_a = np.maximum(1.0, rng.normal(lam_a, float(drive_sd), size=n))
    pts_h = np.maximum(0.0, n_h * rng.normal(q_h_mu, float(qual_sd) / math.sqrt(float(base_drives)), size=n))
    pts_a = np.maximum(0.0, n_a * rng.normal(q_a_mu, float(qual_sd) / math.sqrt(float(base_drives)), size=n))
    margin = pts_h - pts_a
    p_win = float(np.mean(margin > 0.0) + 0.5 * np.mean(margin == 0.0))
    return {
        "home_win_prob": round(float(np.clip(p_win, 1e-4, 1.0 - 1e-4)), 6),
        "expected_margin": round(float(np.mean(margin)), 4),
        "margin_sd": round(float(np.std(margin)), 4),
        "total_mean": round(float(np.mean(pts_h + pts_a)), 4),
    }


def adaptive_glicko2_shock_update(
    r_home: float,
    rd_home: float,
    sigma_home: float,
    r_away: float,
    rd_away: float,
    margin: float,
    dominance_ratio: float = 1.0,
    roster_shock: float = 0.0,
    tie_cutpoint: float = 0.06,
    gamma_shock: float = 900.0,
) -> dict[str, Any]:
    """Nguyen & Tran (2607.01722) adaptive Glicko-2 with shock RD inflation & ordered-logit 3-way probs."""
    rd_h_inf = math.sqrt(max(100.0, float(rd_home) ** 2 + float(sigma_home) ** 2 + float(gamma_shock) * max(0.0, float(roster_shock))))
    rd_a_inf = math.sqrt(max(100.0, float(rd_away) ** 2 + float(sigma_home) ** 2))
    q_scale = 173.7178
    mu_h = (float(r_home) - 1500.0) / q_scale
    mu_a = (float(r_away) - 1500.0) / q_scale
    phi_h = rd_h_inf / q_scale
    phi_a = rd_a_inf / q_scale
    g_opp = 1.0 / math.sqrt(1.0 + 3.0 * (phi_a ** 2) / (math.pi ** 2))

    # Ordered-logit 3-way probability partition with tie cutpoint
    c = max(0.0, float(tie_cutpoint))
    diff_g = g_opp * (mu_h - mu_a)
    p_home_strict = float(_sigmoid(diff_g - c))
    p_le_tie = float(_sigmoid(diff_g + c))
    p_away = float(np.clip(1.0 - p_le_tie, 1e-5, 1.0 - 1e-5))
    p_tie = float(max(0.0, p_le_tie - p_home_strict))
    e_score = p_home_strict + 0.5 * p_tie

    if float(margin) > 0:
        s_obs = 1.0
    elif float(margin) < 0:
        s_obs = 0.0
    else:
        s_obs = 0.5
    dom_mult = math.log1p(abs(float(margin))) * (0.75 + 0.25 * max(0.1, float(dominance_ratio)))
    dom_mult = float(np.clip(dom_mult, 0.5, 4.5))
    v_inv = (g_opp ** 2) * max(1e-4, e_score * (1.0 - e_score))
    phi_post = 1.0 / math.sqrt((1.0 / max(1e-6, phi_h ** 2)) + dom_mult * v_inv)
    mu_post = mu_h + (phi_post ** 2) * g_opp * dom_mult * (s_obs - e_score)

    return {
        "rd_home_pre_inflated": round(rd_h_inf, 4),
        "p_home": round(p_home_strict, 6),
        "p_tie": round(p_tie, 6),
        "p_away": round(p_away, 6),
        "r_home_post": round(1500.0 + q_scale * mu_post, 4),
        "rd_home_post": round(q_scale * phi_post, 4),
    }


def fit_transform_elo_history_sdr(
    X_elo_lags_tr: np.ndarray | Sequence[Sequence[float]],
    y_tr: Sequence[float] | np.ndarray,
    X_elo_lags_te: np.ndarray | Sequence[Sequence[float]],
    n_slices: int = 5,
    n_components: int = 2,
    ridge_eps: float = 1e-3,
) -> dict[str, Any]:
    """Rezaei & Samadi (2606.24171) Sliced Inverse Regression (SIR) over multi-lag Elo histories."""
    Xtr = np.asarray(X_elo_lags_tr, dtype=np.float64)
    Xte = np.asarray(X_elo_lags_te, dtype=np.float64)
    y = np.asarray(y_tr, dtype=np.float64).ravel()
    sc = StandardScaler().fit(Xtr)
    Ztr = np.clip(sc.transform(Xtr), -6.0, 6.0)
    Zte = np.clip(sc.transform(Xte), -6.0, 6.0)

    n_obs, p_dim = Ztr.shape
    uniq_y = np.unique(y)
    if uniq_y.size <= max(2, int(n_slices)):
        slices = [np.where(y == val)[0] for val in uniq_y]
    else:
        qs = np.quantile(y, np.linspace(0.0, 1.0, int(n_slices) + 1))
        qs[0] -= 1e-9
        qs[-1] += 1e-9
        slices = []
        for s_i in range(len(qs) - 1):
            idx = np.where((y > qs[s_i]) & (y <= qs[s_i + 1]))[0]
            if idx.size > 0:
                slices.append(idx)

    cov_z = (Ztr.T @ Ztr) / max(1, n_obs) + float(ridge_eps) * np.eye(p_dim, dtype=np.float64)
    sigma_inv_sqrt = np.linalg.cholesky(np.linalg.inv(cov_z))
    Wtr = Ztr @ sigma_inv_sqrt

    M_sir = np.zeros((p_dim, p_dim), dtype=np.float64)
    for idx in slices:
        if idx.size == 0:
            continue
        p_h = float(idx.size) / max(1, n_obs)
        m_h = np.mean(Wtr[idx], axis=0)
        M_sir += p_h * np.outer(m_h, m_h)

    evals, evecs = np.linalg.eigh(M_sir)
    order = np.argsort(evals)[::-1]
    k_comp = min(max(1, int(n_components)), p_dim)
    dirs = sigma_inv_sqrt @ evecs[:, order[:k_comp]]
    # Sign-normalize directions so correlation with mean lag is non-negative
    for c_i in range(k_comp):
        if float(np.sum(dirs[:, c_i])) < 0.0:
            dirs[:, c_i] *= -1.0

    return {
        "X_sdr_tr": Ztr @ dirs,
        "X_sdr_te": Zte @ dirs,
        "eigenvalues": evals[order[:k_comp]].tolist(),
        "projection_matrix": dirs,
    }


def dynamic_commensurate_bivariate_poisson_probs(
    lam_home_prev: float,
    lam_away_prev: float,
    lam_cov_prev: float,
    new_signal_home: float,
    new_signal_away: float,
    commensurate_tau: float = 4.0,
    max_goals: int = 12,
) -> dict[str, float]:
    """Macri-Demartino et al. (2508.05891) commensurate dynamic bivariate Poisson outcome probs."""
    tau = max(0.0, float(commensurate_tau))
    wt = tau / (tau + 1.0)
    lam1 = max(0.05, wt * float(lam_home_prev) + (1.0 - wt) * float(new_signal_home))
    lam2 = max(0.05, wt * float(lam_away_prev) + (1.0 - wt) * float(new_signal_away))
    lam3 = max(0.0, float(lam_cov_prev))

    # P(X=x, Y=y) for Holgate/Karlis-Ntzoufras bivariate Poisson via exact summation over k <= min(x,y)
    m_max = max(2, int(max_goals))
    l1_net = max(0.01, lam1)
    l2_net = max(0.01, lam2)

    joint = np.zeros((m_max + 1, m_max + 1), dtype=np.float64)
    p_k = np.array(
        [math.exp(-lam3 + k * math.log(max(1e-12, lam3)) - math.lgamma(k + 1)) if lam3 > 1e-12 else (1.0 if k == 0 else 0.0)
         for k in range(m_max + 1)],
        dtype=np.float64,
    )
    for x in range(m_max + 1):
        for y in range(m_max + 1):
            lim = min(x, y)
            s = 0.0
            for k in range(lim + 1):
                px = math.exp(-l1_net + (x - k) * math.log(l1_net) - math.lgamma(x - k + 1))
                py = math.exp(-l2_net + (y - k) * math.log(l2_net) - math.lgamma(y - k + 1))
                s += p_k[k] * px * py
            joint[x, y] = s
    joint /= max(1e-12, float(np.sum(joint)))
    idx = np.arange(m_max + 1)
    xg, yg = np.meshgrid(idx, idx, indexing="ij")
    p_home = float(np.sum(joint[xg > yg]))
    p_draw = float(np.sum(joint[xg == yg]))
    p_away = float(np.sum(joint[xg < yg]))
    return {
        "p_home": round(p_home, 6),
        "p_draw": round(p_draw, 6),
        "p_away": round(p_away, 6),
        "expected_diff": round(float(np.sum((xg - yg) * joint)), 5),
        "commensurate_weight": round(wt, 5),
    }


def estimate_fast_resistance_graph_laplacian(
    X_team_returns: np.ndarray | Sequence[Sequence[float]],
    power_gamma: float = 1.0,
    ridge_eps: float = 1e-2,
) -> dict[str, Any]:
    """Kjellson, Altafini & Tegling (2609.23668) fast non-iterative effective-resistance Laplacian (works for n < p)."""
    X = np.asarray(X_team_returns, dtype=np.float64)
    if X.ndim != 2 or X.shape[0] < 2 or X.shape[1] < 2:
        raise ValueError("X_team_returns must be 2D with n >= 2 rows and p >= 2 nodes")
    n_obs, p_nodes = X.shape
    Xc = X - np.mean(X, axis=0, keepdims=True)
    S = (Xc.T @ Xc) / max(1, n_obs) + 1e-4 * np.eye(p_nodes, dtype=np.float64)
    diag_s = np.diag(S)
    r_hat = np.maximum(1e-4, diag_s[:, None] + diag_s[None, :] - 2.0 * S)
    r_reg = np.power(r_hat, float(power_gamma))

    W_full = 1.0 / (r_reg + max(1e-5, float(ridge_eps)))
    np.fill_diagonal(W_full, 0.0)
    off_vals = W_full[np.triu_indices(p_nodes, k=1)]
    thresh = float(np.quantile(off_vals, 0.25)) if off_vals.size > 0 else 0.0
    W = np.where(W_full >= thresh, W_full, 0.0)
    W = 0.5 * (W + W.T)
    np.fill_diagonal(W, 0.0)

    deg = np.sum(W, axis=1)
    L = np.diag(deg) - W
    evals = np.linalg.eigvalsh(L)
    fiedler = float(max(0.0, evals[1])) if p_nodes >= 2 else 0.0
    L_pinv = np.linalg.inv(L + (1.0 / p_nodes) * np.ones((p_nodes, p_nodes), dtype=np.float64))
    d_pinv = np.diag(L_pinv)
    R_eff = np.maximum(0.0, d_pinv[:, None] + d_pinv[None, :] - 2.0 * L_pinv)

    return {
        "n_samples": int(n_obs),
        "n_nodes": int(p_nodes),
        "laplacian": L,
        "weights": W,
        "effective_resistance_matrix": R_eff,
        "fiedler_algebraic_connectivity": fiedler,
        "max_off_diag_weight": float(np.max(W)),
    }


__all__ = [
    "CovariateDrivenStickyHMM",
    "compute_gaussian_copula_hmm_emission",
    "compute_defensive_convergence_and_gca",
    "fit_ridge_bradley_terry_pass_block",
    "evaluate_step_and_turn_von_mises",
    "fit_catalytic_prior_multinomial_ep",
    "encode_fuzzy_spatial_formation",
    "simulate_quantity_quality_match_outcomes",
    "adaptive_glicko2_shock_update",
    "fit_transform_elo_history_sdr",
    "dynamic_commensurate_bivariate_poisson_probs",
    "estimate_fast_resistance_graph_laplacian",
]
