// Guarded implementation of the split conformal residual quantile from
// Mariya, arXiv:2611.24329 (Distribution-Free UQ for Weather Forecasting).
// Printed definition: for a set of m residuals, Q_{1-α} is the
// ⌈(m+1)(1-α)⌉-th smallest value (infinite if this exceeds m).
// Fail-closed on invalid inputs.

export function weatherSplitConformalQuantile(residuals, alpha) {
  if (!Array.isArray(residuals) || residuals.length === 0) {
    return { ok: false, reason: "empty_or_non_array_residuals" };
  }
  if (typeof alpha !== "number" || !Number.isFinite(alpha) || alpha <= 0 || alpha >= 1) {
    return { ok: false, reason: "invalid_alpha" };
  }
  const m = residuals.length;
  const cleaned = [];
  for (const r of residuals) {
    if (typeof r !== "number" || !Number.isFinite(r) || r < 0) {
      return { ok: false, reason: "invalid_residual" };
    }
    cleaned.push(r);
  }
  cleaned.sort((a, b) => a - b);
  const rank = Math.ceil((m + 1) * (1 - alpha));
  if (rank > m || rank < 1) {
    return { ok: true, quantile: Number.POSITIVE_INFINITY, rank, m };
  }
  return { ok: true, quantile: cleaned[rank - 1], rank, m };
}
