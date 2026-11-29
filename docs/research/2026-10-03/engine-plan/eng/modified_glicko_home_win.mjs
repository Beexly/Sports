/**
 * Modified Glicko home-win probability printed as eq (10) in arXiv:2611.15378
 * page https://arxiv.org/html/2611.15378v1 :
 *   P(Y_ij=1) = exp( θ_i + x_ij (α_crowd + α_logistic + α1*(θ_i+θ_j)/2 + α2*g_ij) ) / D_ij
 * D_ij is the sum of the three numerators of eqs (10)-(12).
 * Fail closed when any argument is non-finite, x_ij not in {0,1}, or the resulting probability is not usable.
 * Picks settled stay 0; this does not score picks.
 */
export function modifiedGlickoHomeWin(thetaI, thetaJ, xIj, alphaCrowd, alphaLogistic, alpha1, alpha2, gIj, beta0, beta1, beta2) {
  const nums = [thetaI, thetaJ, xIj, alphaCrowd, alphaLogistic, alpha1, alpha2, gIj, beta0, beta1, beta2];
  if (nums.some(n => typeof n !== "number" || !Number.isFinite(n))) {
    return { ok: false, reason: "non_finite_argument" };
  }
  if (xIj !== 0 && xIj !== 1) {
    return { ok: false, reason: "x_ij_not_binary" };
  }
  const avg = (thetaI + thetaJ) / 2;
  const order = alphaCrowd + alphaLogistic + alpha1 * avg + alpha2 * gIj;
  const num1 = Math.exp(thetaI + xIj * order);
  const num0 = Math.exp(thetaJ - xIj * order);
  const numHalf = Math.exp(beta0 + beta1 * avg + beta2 * gIj);
  const D = num1 + num0 + numHalf;
  if (!Number.isFinite(D) || D <= 0) {
    return { ok: false, reason: "non_positive_denominator" };
  }
  const p = num1 / D;
  if (!Number.isFinite(p) || p < 0 || p > 1) {
    return { ok: false, reason: "probability_outside_unit_interval" };
  }
  return { ok: true, p, eq: "10", D };
}
