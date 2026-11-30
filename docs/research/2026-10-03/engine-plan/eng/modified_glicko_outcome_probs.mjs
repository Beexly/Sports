/**
 * Modified Glicko outcome probabilities from Shelopugin, Sirotkin (arXiv:2611.15378v1).
 * Printed page https://arxiv.org/html/2611.15378v1 eqs (10)-(12):
 *   P(Y=1) = exp(θ_i + x*(α_crowd + α_logistic + α1*(θ_i+θ_j)/2 + α2*g)) / D
 *   P(Y=0) = exp(θ_j - x*(α_crowd + α_logistic + α1*(θ_i+θ_j)/2 + α2*g)) / D
 *   P(Y=0.5) = exp(β0 + β1*(θ_i+θ_j)/2 + β2*g) / D
 *   D = sum of the three numerators
 * Fail closed: no probabilities when inputs invalid.
 * Picks settled stay 0; this does not score picks.
 */
export function modifiedGlickoOutcomeProbs(thetaI, thetaJ, x, g, alphas, betas) {
  if (typeof thetaI !== "number" || !Number.isFinite(thetaI)) {
    return { ok: false, reason: "non_finite_theta_i" };
  }
  if (typeof thetaJ !== "number" || !Number.isFinite(thetaJ)) {
    return { ok: false, reason: "non_finite_theta_j" };
  }
  if (typeof x !== "number" || !Number.isFinite(x) || Math.abs(x) > 1) {
    return { ok: false, reason: "invalid_venue_x" };
  }
  if (typeof g !== "number" || !Number.isFinite(g)) {
    return { ok: false, reason: "non_finite_g" };
  }
  if (!alphas || typeof alphas.crowd !== "number" || typeof alphas.logistic !== "number" ||
      typeof alphas.a1 !== "number" || typeof alphas.a2 !== "number") {
    return { ok: false, reason: "invalid_alphas" };
  }
  if (!betas || typeof betas.b0 !== "number" || typeof betas.b1 !== "number" || typeof betas.b2 !== "number") {
    return { ok: false, reason: "invalid_betas" };
  }
  const avg = (thetaI + thetaJ) / 2;
  const order = alphas.crowd + alphas.logistic + alphas.a1 * avg + alphas.a2 * g;
  const numWin = Math.exp(thetaI + x * order);
  const numLoss = Math.exp(thetaJ - x * order);
  const numDraw = Math.exp(betas.b0 + betas.b1 * avg + betas.b2 * g);
  const D = numWin + numLoss + numDraw;
  if (!Number.isFinite(D) || D <= 0) {
    return { ok: false, reason: "non_positive_denominator" };
  }
  return {
    ok: true,
    pWin: numWin / D,
    pLoss: numLoss / D,
    pDraw: numDraw / D,
    D
  };
}
