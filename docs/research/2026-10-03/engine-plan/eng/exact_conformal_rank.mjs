/**
 * Exact conformal rank from Lalakiya (arXiv:2611.23329v1).
 * Printed page https://arxiv.org/html/2611.23329v1:
 *   k^★ = ⌈(n+1)(1-α)⌉
 * the smallest rank whose k*/(n+1) reaches the requested 1-α.
 * Fail closed: no rank is returned when inputs are unusable.
 * Picks settled stay 0; this does not score picks.
 */
export function exactConformalRank(n, alpha) {
  if (typeof n !== "number" || !Number.isInteger(n) || n < 1) {
    return { ok: false, reason: "invalid_n" };
  }
  if (typeof alpha !== "number" || !(alpha > 0) || !(alpha < 1) || !Number.isFinite(alpha)) {
    return { ok: false, reason: "alpha_out_of_range" };
  }
  const level = 1 - alpha;
  const raw = (n + 1) * level;
  const kStar = Math.ceil(raw);
  if (kStar < 1 || kStar > n) {
    return { ok: false, reason: "infeasible_rank", n, alpha, kStar };
  }
  return { ok: true, kStar, n, alpha, level };
}
