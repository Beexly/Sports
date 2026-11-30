/**
 * Locally Adaptive Conformal Inference (LACI) weighted alpha update
 * from Sanchela & Anand (arXiv:2611.37953). Printed page
 * https://arxiv.org/html/2611.37953v1 eqs (24)-(25):
 *   alpha_{i+1} = alpha_i + gamma (alpha - sum w~_s * err_s)
 *   w~_s = 0.95^{i-s} * LE_s / sum_k 0.95^{i-k} * LE_k
 * Fail closed: no update invented when inputs are unusable.
 * Picks settled stay 0; this does not score picks.
 */
export function laciWeightedAlphaUpdate(alpha, targetAlpha, gamma, errs, localErrors) {
  if (typeof alpha !== "number" || !Number.isFinite(alpha)) {
    return { ok: false, reason: "alpha_not_finite" };
  }
  if (typeof targetAlpha !== "number" || !(targetAlpha > 0) || !(targetAlpha < 1)) {
    return { ok: false, reason: "target_alpha_not_in_open_unit_interval" };
  }
  if (typeof gamma !== "number" || !Number.isFinite(gamma) || gamma < 0) {
    return { ok: false, reason: "gamma_not_nonnegative_finite" };
  }
  if (!Array.isArray(errs) || !Array.isArray(localErrors) || errs.length !== localErrors.length || errs.length === 0) {
    return { ok: false, reason: "errs_or_local_errors_invalid" };
  }
  for (const e of errs) {
    if (e !== 0 && e !== 1) {
      return { ok: false, reason: "err_not_binary" };
    }
  }
  for (const le of localErrors) {
    if (typeof le !== "number" || !Number.isFinite(le) || le < 0) {
      return { ok: false, reason: "local_error_not_nonnegative_finite" };
    }
  }
  const n = errs.length;
  let denom = 0;
  const weights = new Array(n);
  for (let s = 0; s < n; s++) {
    const recency = Math.pow(0.95, n - 1 - s);
    weights[s] = recency * localErrors[s];
    denom += weights[s];
  }
  if (denom === 0 || !Number.isFinite(denom)) {
    return { ok: false, reason: "weight_denom_zero_or_nonfinite" };
  }
  let weightedErr = 0;
  for (let s = 0; s < n; s++) {
    weightedErr += (weights[s] / denom) * errs[s];
  }
  const next = alpha + gamma * (targetAlpha - weightedErr);
  if (!Number.isFinite(next)) {
    return { ok: false, reason: "non_finite_next_alpha" };
  }
  return { ok: true, alpha: next, targetAlpha, gamma, weightedErr };
}
