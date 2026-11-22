/**
 * Upper copula capacity for two-dimensional convex sets.
 * Printed definition (Section 1 / eq around L32) in arXiv:2611.25237v1
 * page https://arxiv.org/html/2611.25237v1 :
 *   \overline{\mathcal{C}}_n(A) = \sup_{C \in \mathbb{C}_n} C(A)
 * For two-dimensional convex sets the capacity equals the smaller of the two
 * coordinate projection lengths (abstract / Section 4).
 * Inputs are the Lebesgue lengths of the two marginal projections in [0, 1].
 * Fail closed outside that domain. Picks settled stay 0.
 */
export function upperCopulaCapacity2d(projLen1, projLen2) {
  if (typeof projLen1 !== "number" || !Number.isFinite(projLen1) || projLen1 < 0 || projLen1 > 1) {
    return { ok: false, reason: "proj1_outside_unit_interval" };
  }
  if (typeof projLen2 !== "number" || !Number.isFinite(projLen2) || projLen2 < 0 || projLen2 > 1) {
    return { ok: false, reason: "proj2_outside_unit_interval" };
  }
  const capacity = Math.min(projLen1, projLen2);
  return { ok: true, capacity, eq: "upper-copula-capacity-2d-convex" };
}
