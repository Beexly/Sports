/**
 * Player-role Gaussian margin argument from arXiv:2612.03168
 * page https://arxiv.org/html/2612.03168v1 eq (2.6):
 *   F_{ij\ell}(v) = \Phi[ ( (T_j(v)-tbar_j)/s_j - \eta_{i\ell j} ) / (\sigma_{\ell j} exp(-\alpha_j e_i)) ]
 * Returns the argument to \Phi. Fail closed on domain violation.
 * Picks settled stay 0; this does not score picks.
 */
export function playerRoleGaussianMarginArg(T_v, tbar, s, eta, sigma, alpha, e) {
  if (typeof T_v !== "number" || !Number.isFinite(T_v)) {
    return { ok: false, reason: "T_v_not_finite" };
  }
  if (typeof tbar !== "number" || !Number.isFinite(tbar)) {
    return { ok: false, reason: "tbar_not_finite" };
  }
  if (typeof s !== "number" || !Number.isFinite(s) || s <= 0) {
    return { ok: false, reason: "s_not_positive" };
  }
  if (typeof eta !== "number" || !Number.isFinite(eta)) {
    return { ok: false, reason: "eta_not_finite" };
  }
  if (typeof sigma !== "number" || !Number.isFinite(sigma) || sigma <= 0) {
    return { ok: false, reason: "sigma_not_positive" };
  }
  if (typeof alpha !== "number" || !Number.isFinite(alpha)) {
    return { ok: false, reason: "alpha_not_finite" };
  }
  if (typeof e !== "number" || !Number.isFinite(e)) {
    return { ok: false, reason: "e_not_finite" };
  }
  const y = (T_v - tbar) / s;
  const scale = sigma * Math.exp(-alpha * e);
  if (!Number.isFinite(y) || !Number.isFinite(scale) || scale <= 0) {
    return { ok: false, reason: "scale_invalid" };
  }
  const arg = (y - eta) / scale;
  if (!Number.isFinite(arg)) {
    return { ok: false, reason: "arg_not_finite" };
  }
  return { ok: true, arg, eq: "2.6" };
}
