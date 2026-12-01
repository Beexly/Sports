/**
 * Decision-Aware Online Conformal Prediction (DCP) scalar offset update
 * from Wang, Zhou, Dobriban (arXiv:2611.38217). Printed page
 * https://arxiv.org/html/2611.38217v1 :
 *   b_t = η_b ∑_{s<t} (e_s - α)
 * Fail closed: no update invented when inputs are unusable.
 * Picks settled stay 0; this does not score picks.
 */
export function dcpOffsetUpdate(b, e, alpha, etaB) {
  if (typeof b !== "number" || !Number.isFinite(b)) {
    return { ok: false, reason: "b_not_finite" };
  }
  if (e !== 0 && e !== 1) {
    return { ok: false, reason: "e_not_binary" };
  }
  if (typeof alpha !== "number" || !(alpha > 0) || !(alpha < 1)) {
    return { ok: false, reason: "alpha_not_in_open_unit_interval" };
  }
  if (typeof etaB !== "number" || !Number.isFinite(etaB) || etaB < 0) {
    return { ok: false, reason: "etaB_not_nonnegative_finite" };
  }
  const next = b + etaB * (e - alpha);
  if (!Number.isFinite(next)) {
    return { ok: false, reason: "non_finite_next_b" };
  }
  return { ok: true, b: next, e, alpha, etaB };
}
