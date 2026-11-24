/**
 * Adaptive conformal inference quantile-threshold update from Gui, Barber, Ma
 * (arXiv:2611.21542). Printed page https://arxiv.org/html/2611.21542v1 eq (8):
 *   q_{t+1} = q_t + η_t (e_t - α)
 * Fail closed: no update invented when inputs are unusable.
 * Picks settled stay 0; this does not score picks.
 */
export function aciQuantileThresholdUpdate(q, e, alpha, eta) {
  if (typeof q !== "number" || !Number.isFinite(q)) {
    return { ok: false, reason: "q_not_finite" };
  }
  if (e !== 0 && e !== 1) {
    return { ok: false, reason: "e_not_binary" };
  }
  if (typeof alpha !== "number" || !(alpha > 0) || !(alpha < 1)) {
    return { ok: false, reason: "alpha_not_in_open_unit_interval" };
  }
  if (typeof eta !== "number" || !Number.isFinite(eta) || eta < 0) {
    return { ok: false, reason: "eta_not_nonnegative_finite" };
  }
  const next = q + eta * (e - alpha);
  if (!Number.isFinite(next)) {
    return { ok: false, reason: "non_finite_next_q" };
  }
  return { ok: true, q: next, e, alpha, eta };
}
