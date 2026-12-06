/**
 * Full conformal p-value from Watson et al. (arXiv:2612.04605v1).
 * Printed page https://arxiv.org/html/2612.04605v1 equation (1.1):
 *   p_s(y) = [1 + sum_{i=1}^n 1{s(Y_i) >= s(y)} ] / (n + 1)
 *   C_n^α(s) = { y : p_s(y) > α }
 * Fail closed: no p-value when inputs are unusable.
 * Picks settled stay 0; this does not score picks.
 */
export function cprFullConformalPvalue(observedScores, candidateScore) {
  if (!Array.isArray(observedScores) || observedScores.length < 1) {
    return { ok: false, reason: "invalid_observed_scores" };
  }
  if (typeof candidateScore !== "number" || !Number.isFinite(candidateScore)) {
    return { ok: false, reason: "invalid_candidate_score" };
  }
  for (const s of observedScores) {
    if (typeof s !== "number" || !Number.isFinite(s)) {
      return { ok: false, reason: "nonfinite_observed_score" };
    }
  }
  const n = observedScores.length;
  let count = 0;
  for (const s of observedScores) {
    if (s >= candidateScore) count += 1;
  }
  const p = (1 + count) / (n + 1);
  if (!(p > 0) || !(p <= 1) || !Number.isFinite(p)) {
    return { ok: false, reason: "invalid_pvalue", p };
  }
  return { ok: true, p, n, count, candidateScore };
}
