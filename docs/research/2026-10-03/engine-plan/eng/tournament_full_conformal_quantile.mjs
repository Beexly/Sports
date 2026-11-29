/**
 * Inflated quantile helper for full conformal score comparison.
 * Printed page https://arxiv.org/html/2605.29200v5 eq (2):
 *   C_full = { y : s(Z^{y}, D^{y}) <= Q_{(1-alpha)*(1+1/n)} ( {s(Z_i, D^{y})} ) }
 * Fail closed on bad inputs. Picks settled stay 0.
 */
export function tournamentFullConformalQuantile(scores, alpha) {
  if (!Array.isArray(scores) || scores.length === 0) {
    return { ok: false, reason: "empty_scores" };
  }
  if (typeof alpha !== "number" || !(alpha > 0) || !(alpha < 1)) {
    return { ok: false, reason: "alpha_out_of_unit_interval" };
  }
  const n = scores.length;
  for (const s of scores) {
    if (typeof s !== "number" || !Number.isFinite(s)) {
      return { ok: false, reason: "non_finite_score" };
    }
  }
  const level = (1 - alpha) * (1 + 1 / n);
  if (!(level > 0) || level > 1) {
    return { ok: false, reason: "level_out_of_range", level };
  }
  const k = Math.ceil(level * n);
  if (!Number.isInteger(k) || k < 1 || k > n) {
    return { ok: false, reason: "quantile_index_invalid", n, k, level };
  }
  const ordered = scores.slice().sort((a, b) => a - b);
  return { ok: true, quantile: ordered[k - 1], n, k, level };
}
