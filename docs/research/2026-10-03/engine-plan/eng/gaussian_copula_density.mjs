/**
 * Gaussian copula density from arXiv:2611.22882v1
 * page https://arxiv.org/html/2611.22882v1 :
 *   c_P(u) = phi_P(Phi^{-1}(u1),...,Phi^{-1}(ud)) / prod phi(Phi^{-1}(ui))
 * Bivariate independence (P = I) density is identically 1 on (0,1)^2.
 * Fail closed on domain violation or non-identity correlation (full MVN density not wired).
 * Picks settled stay 0; this does not score picks.
 */
export function gaussianCopulaDensity(u, v, rho) {
  if (typeof u !== "number" || !Number.isFinite(u) || u <= 0 || u >= 1) {
    return { ok: false, reason: "u_outside_open_unit_interval" };
  }
  if (typeof v !== "number" || !Number.isFinite(v) || v <= 0 || v >= 1) {
    return { ok: false, reason: "v_outside_open_unit_interval" };
  }
  if (typeof rho !== "number" || !Number.isFinite(rho) || rho < -1 || rho > 1) {
    return { ok: false, reason: "rho_outside_correlation_range" };
  }
  if (rho === 0) {
    return { ok: true, c: 1, rho, eq: "gaussian_density", note: "independence" };
  }
  return { ok: false, reason: "mvn_density_not_implemented", eq: "gaussian_density" };
}
