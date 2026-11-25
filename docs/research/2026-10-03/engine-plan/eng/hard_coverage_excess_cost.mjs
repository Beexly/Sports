/**
 * Cumulative excess prediction-set size from Liu
 * (arXiv:2611.22646). Printed page https://arxiv.org/html/2611.22646v1 :
 *   \mathcal{R}_{T} = E[sum mu(C_t(X_t))] - T j(alpha)
 * Fail closed: no cost invented when inputs are unusable.
 * Picks settled stay 0; this does not score picks.
 */
export function hardCoverageExcessCost(sumMu, T, jAlpha) {
  if (typeof sumMu !== "number" || !Number.isFinite(sumMu) || sumMu < 0) {
    return { ok: false, reason: "sum_mu_not_nonnegative_finite" };
  }
  if (typeof T !== "number" || !Number.isInteger(T) || T <= 0) {
    return { ok: false, reason: "T_not_positive_integer" };
  }
  if (typeof jAlpha !== "number" || !Number.isFinite(jAlpha) || jAlpha < 0) {
    return { ok: false, reason: "j_alpha_not_nonnegative_finite" };
  }
  const excess = sumMu - T * jAlpha;
  if (!Number.isFinite(excess)) {
    return { ok: false, reason: "non_finite_excess" };
  }
  return { ok: true, excess, sumMu, T, jAlpha };
}
