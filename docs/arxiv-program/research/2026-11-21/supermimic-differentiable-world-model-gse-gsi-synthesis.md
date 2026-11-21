# SuperMimic: Differentiable World Model & Short-Horizon Analytic Gradient Synthesis (`arXiv:SuperMimic`, 2026)

- **Title:** *SuperMimic: Scaling Humanoid Whole-Body Control with One Differentiable World Model*
- **Authors:** Qiayuan Liao, Yiyang Shao, Junfeng Long, Kevin Zakka, Roberto Horowitz, Pieter Abbeel, Koushil Sreenath (UC Berkeley)
- **Dataset & Simulator Substrate:** MuJoCo Warp (GPU rigid-body simulation at 50 Hz control with four 5 ms substeps); BONES-SEED G1-retargeted motion library filtered from `142,220` raw clips -> `129,667` after name filter -> `129,514` (`264.56 h`) after MuJoCo forward-kinematics feasibility checks (elevated support, ground penetration, floating feet via `mj_geomDistance`); LAFAN1 (`40` clips, `2.45 h`).

---

## 1. Core Mathematical Architecture
SuperMimic replaces high-variance black-box likelihood-ratio policy gradients (PPO) across large motion libraries with one shared learned differentiable dynamics surrogate `f_omega`:

1. **Deterministic Contextual Dynamics Surrogate (Eq. 1):**
   Given logged replay transitions `(s_t, a_t + eps_t, xi)` with domain-randomization context `xi` (friction `mu ~ U[0.3, 1.2]`, joint calibration offsets `Delta q_0 ~ U[-0.01, 0.01]`, torso CoM offsets), `f_omega` fits `k = 8`-step autoregressive windows over replay buffer `B`:
   ```text
   s_hat_{t+1} = f_omega(s_hat_t, a_t, xi)
   r_hat_{t+1} = r_omega(s_hat_t, a_t, g_t)
   o_bar_hat_t = g_omega(s_hat_t, xi)
   d_hat_t     = d_omega(s_hat_t, g_t) in [0, 1]
   L_WM(omega) = E_B[ sum_{j=1..k} (||s_hat_j - s_j||^2 + (r_hat_j - r_j)^2 + ||o_bar_hat_j - o_bar_j||^2 + BCE(d_hat_j, d_j)) ]
   ```
   Hard simulator terminations are relaxed into differentiable survival probabilities `c_hat_0 = 1`, `c_hat_{t+1} = c_hat_t * (1 - d_hat_{t+1})`. Observation noise `eta_t` is sampled outside `f_omega` (`o_t = o_bar_t + eta_t`).

2. **Short-Horizon Truncated BPTT Actor-Critic (Eq. 2 & Eq. 3):**
   Holding `omega` frozen, the policy `pi_theta` (with interface-specific encoder `enc_{theta,i}(g) -> z in [-1, 1]^{32}` and shared decoder `dec_theta(z, o)`) and value critic `V_psi` optimize over `H = 32` imagined rollout steps:
   ```text
   J_hat(theta) = E[ sum_{t=0..H-1} gamma^t c_hat_t r_hat_{t+1} + gamma^H c_hat_H V_psi(s_hat_H, g_H, xi) ]
   R_hat_t      = r_hat_{t+1} + gamma * (1 - d_hat_{t+1}) * ((1 - lambda) V_{t+1} + lambda R_hat_{t+1}),  lambda = 0.95
   ```
   Backpropagation-through-time computes analytic first-order policy gradients `grad_theta J_hat` directly through the sequence of dynamics Jacobians `(ds_{t+1}/ds_t, ds_{t+1}/da_t)`. Crucially, without the terminal critic (`V_psi`), `H <= 16` fails to reach target `0.82` and perturbed static T-pose pushes (`0.5..4 m/s`) cause stumbles or falls, whereas the critic stabilizes push recovery within `0.5..2.4 s`.

3. **Empirical Compute & Scaling Benchmarks:**
   - Surpasses released SONIC checkpoint (`128 L40 GPUs x 168 h` ~ `21,000 GPU-h`, `179` failed clips) within `3 h` on `1 H100 GPU` (`>50x` wall-clock, `>1000x` GPU-hour reduction; `25` failed clips after `3 h` on `1 H100`, `0/129,514` failed clips after `9.8 h` on `2 H100 GPUs`).
   - Amortizes shared physics across dataset scales `1..264 h`: 8-step world-model state prediction error remains `0.007..0.011`.
   - `10x` to `62x` faster than MuJoCo Warp during batched imagined rollouts (`64k` envs) and `~64x` fewer imagined steps than PPO trained on world-model rollouts (`PPO-WM`).
   - Downstream RL velocity encoder outperforms reference-motion distillation on `650/672` step commands (median relative error `0.16` vs `0.49`, eliminating `7` fast-turn falls where reference motion data was sparse).

---

## 2. Dual GSI / GSE Engineering Mapping
1. **GSI Isolated Differentiable Biomechanical Kinematics (`evaluation/gsi/differentiable_world_model_kinematics.py`):**
   - Implements a strictly isolated (zero imports from `intelligence`, `scripts`, `apps`, `packages`) short-horizon lower-extremity step-and-cut rigid-body dynamics layer with exact analytic state and control Jacobians `(F_t = d s_{t+1}/d s_t, B_t = d s_{t+1}/d u_t)`, BPTT adjoint sensitivity propagation across `H`-step rollouts, spectral-norm conditioning bounds, and asymmetric plantar/knee valgus torque residual flagging under strict ADR-0003 RUO governance (`return_to_play_clearance_permitted = False`, `standalone_lesion_diagnosis_permitted = False`, `mmp13_excluded = True`, `clinical_ruo_sports_weight = 0.0`).
2. **GSE Trajectory Amortization & Sensitivity Propagation Insight (Research / R&D Only):**
   - Informs future GSE multi-horizon state-space drive/fatigue transition surrogates where differentiating expected drive-outcome value through smooth win-probability survival weights `c_hat_t` avoids noisy likelihood-ratio estimation while bounding Jacobian Lipschitz amplification across multi-play rollouts.
