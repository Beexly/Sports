/**
 * Markov PAC-style bound on input-conditional coverage from Colombo (arXiv:2611.33023v1).
 * Printed page https://arxiv.org/html/2611.33023v1 eq (9):
 *   P_X ( P >= 1 - alpha/delta ) >= 1 - delta
 * Fail closed: non-finite or out-of-range inputs return not-ok. Picks settled stay 0.
 */
export function markovConditionalCoverageBound(alpha, delta) {
  if (typeof alpha !== "number" || !Number.isFinite(alpha) || alpha <= 0 || alpha >= 1) {
    return { ok: false, reason: "invalid_alpha" };
  }
  if (typeof delta !== "number" || !Number.isFinite(delta) || delta <= 0 || delta >= 1) {
    return { ok: false, reason: "invalid_delta" };
  }
  const threshold = 1 - alpha / delta;
  const successProb = 1 - delta;
  if (!Number.isFinite(threshold) || !Number.isFinite(successProb)) {
    return { ok: false, reason: "non_finite_result" };
  }
  return { ok: true, threshold, successProb };
}
