/**
 * Gaussian copula CDF from arXiv:2611.10152v2
 * page https://arxiv.org/html/2611.10152v2 eq (2):
 *   C_R(u1,...,ud) = Phi_R(Phi^{-1}(u1),...,Phi^{-1}(ud))
 * Bivariate specialization: C_rho(u,v) = Phi_2(Phi^{-1}(u), Phi^{-1}(v); rho)
 * Fail closed on domain violation. Independence (rho=0) reduces to product.
 * Full bivariate normal CDF not implemented here; only independence path and guards.
 * Picks settled stay 0; this does not score picks.
 */
export function gaussianCopulaCdf(u, v, rho) {
  if (typeof u !== "number" || !Number.isFinite(u) || u <= 0 || u >= 1) {
    return { ok: false, reason: "u_outside_open_unit_interval" };
  }
  if (typeof v !== "number" || !Number.isFinite(v) || v <= 0 || v >= 1) {
    return { ok: false, reason: "v_outside_open_unit_interval" };
  }
  if (typeof rho !== "number" || !Number.isFinite(rho) || rho < -1 || rho > 1) {
    return { ok: false, reason: "rho_outside_correlation_range" };
  }
  // Independence case implements the equation exactly when R = I
  if (rho === 0) {
    const c = u * v;
    if (!Number.isFinite(c) || c < 0 || c > 1) {
      return { ok: false, reason: "product_invalid" };
    }
    return { ok: true, c, rho, eq: "2", note: "independence" };
  }
  // Non-zero correlation requires bivariate normal CDF (not wired in this guard)
  return { ok: false, reason: "bivariate_normal_cdf_not_implemented", eq: "2" };
}
