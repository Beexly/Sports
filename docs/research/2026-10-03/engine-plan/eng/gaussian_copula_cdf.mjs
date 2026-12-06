/**
 * Gaussian copula CDF printed as eq (2) in arXiv:2611.10152v1
 * page https://arxiv.org/html/2611.10152v1 (Section Gaussian Copulas):
 *   C_R(u1,...,ud) = Φ_R(Φ^{-1}(u1), ..., Φ^{-1}(ud))
 * For bivariate: C_rho(u,v) = Φ_2(Φ^{-1}(u), Φ^{-1}(v); rho)
 * Domain: u,v in (0,1), rho in (-1,1).
 * Fail closed outside domain.
 * For rho=0 (independence) reduces to u*v.
 * Picks settled stay 0; this does not score picks.
 */
export function gaussianCopulaCdf(u, v, rho) {
  if (typeof u !== "number" || !Number.isFinite(u) || u <= 0 || u >= 1) {
    return { ok: false, reason: "u_outside_open_unit_interval" };
  }
  if (typeof v !== "number" || !Number.isFinite(v) || v <= 0 || v >= 1) {
    return { ok: false, reason: "v_outside_open_unit_interval" };
  }
  if (typeof rho !== "number" || !Number.isFinite(rho) || rho <= -1 || rho >= 1) {
    return { ok: false, reason: "rho_outside_open_interval" };
  }
  // Independence case matches the printed definition exactly when R = I
  if (rho === 0) {
    return { ok: true, c: u * v, rho, eq: "2" };
  }
  // For nonzero rho, require a full bivariate normal CDF implementation;
  // fail closed until that is wired to avoid incorrect numerical results.
  return { ok: false, reason: "nonzero_rho_not_implemented" };
}
