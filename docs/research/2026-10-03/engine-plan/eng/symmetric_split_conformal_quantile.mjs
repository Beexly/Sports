/**
 * Symmetric split conformal quantile index and threshold from Das et al. (arXiv:2606.31600v1).
 * Printed page https://arxiv.org/html/2606.31600v1 lines 106-115:
 *   m_alpha = ceil((n2 + 1) * (1 - alpha))
 *   q_hat = m_alpha-th order statistic of absolute residual scores on calibration set
 *   C_hat(X) = [f_hat(X) - q_hat, f_hat(X) + q_hat]
 * Fail closed: no finite threshold when the index is out of range, or inputs invalid.
 * Picks settled stay 0; this does not score picks.
 */
export function symmetricSplitConformalQuantile(scores, alpha) {
  if (!Array.isArray(scores) || scores.length === 0) {
    return { ok: false, reason: "empty_calibration" };
  }
  if (typeof alpha !== "number" || !(alpha > 0) || !(alpha < 1)) {
    return { ok: false, reason: "alpha_out_of_unit_interval" };
  }
  const n2 = scores.length;
  for (let i = 0; i < n2; i++) {
    if (typeof scores[i] !== "number" || !Number.isFinite(scores[i])) {
      return { ok: false, reason: "non_finite_score" };
    }
  }
  const m = Math.ceil((n2 + 1) * (1 - alpha));
  if (!Number.isInteger(m) || m < 1 || m > n2) {
    return { ok: false, reason: "quantile_index_out_of_range", n2, m };
  }
  const ordered = scores.slice().sort((a, b) => a - b);
  return { ok: true, threshold: ordered[m - 1], n2, m, mu: m / (n2 + 1) };
}
