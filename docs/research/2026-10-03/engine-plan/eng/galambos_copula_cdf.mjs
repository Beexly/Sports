/**
 * Galambos (negative logistic) copula CDF printed as eq (9) in arXiv:2209.05795v1
 * page https://arxiv.org/html/2209.05795v1 (Appendix A.8):
 *   C(u, v; alpha) = exp{ -x - y + (x^{-alpha} + y^{-alpha})^{-1/alpha} }
 * where x = -log(u), y = -log(v), alpha > 0, u,v in (0,1).
 * Fail closed unless alpha > 0 and u,v in (0,1].
 * Boundary C(1,v)=v, C(u,1)=u handled explicitly.
 * Picks settled stay 0; this does not score picks.
 */
export function galambosCopulaCdf(u, v, alpha) {
  if (typeof u !== "number" || !Number.isFinite(u) || u <= 0 || u > 1) {
    return { ok: false, reason: "u_outside_unit_interval" };
  }
  if (typeof v !== "number" || !Number.isFinite(v) || v <= 0 || v > 1) {
    return { ok: false, reason: "v_outside_unit_interval" };
  }
  if (typeof alpha !== "number" || !Number.isFinite(alpha) || alpha <= 0) {
    return { ok: false, reason: "alpha_not_positive" };
  }
  // Boundary: C(1, v) = v, C(u, 1) = u
  if (u === 1) return { ok: true, c: v, alpha, eq: "9" };
  if (v === 1) return { ok: true, c: u, alpha, eq: "9" };
  const x = -Math.log(u);
  const y = -Math.log(v);
  if (!Number.isFinite(x) || !Number.isFinite(y) || x <= 0 || y <= 0) {
    return { ok: false, reason: "non_finite_or_nonpositive_log" };
  }
  const sumInv = x ** (-alpha) + y ** (-alpha);
  if (!Number.isFinite(sumInv) || sumInv <= 0) {
    return { ok: false, reason: "non_finite_or_nonpositive_sum" };
  }
  const t = sumInv ** (-1 / alpha);
  if (!Number.isFinite(t)) {
    return { ok: false, reason: "non_finite_t" };
  }
  const c = Math.exp(-x - y + t);
  if (!Number.isFinite(c) || c < 0 || c > 1) {
    return { ok: false, reason: "cdf_outside_unit_interval" };
  }
  return { ok: true, c, alpha, eq: "9" };
}
