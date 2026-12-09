/**
 * Class-conditional conformal prediction set from Muresan et al.
 * (arXiv:2612.09113). Printed page https://arxiv.org/html/2612.09113v1 :
 *   C(x_i) = { y : f_hat(x_i)_y >= 1 - q_hat_y }
 * Fail closed: no set invented when inputs are unusable.
 * Picks settled stay 0; this does not score picks.
 */
export function classConditionalCpSet(probs, qHats) {
  if (!Array.isArray(probs) || probs.length === 0) {
    return { ok: false, reason: "probs_not_nonempty_array" };
  }
  if (!Array.isArray(qHats) || qHats.length !== probs.length) {
    return { ok: false, reason: "qHats_length_mismatch" };
  }
  for (let i = 0; i < probs.length; i++) {
    const p = probs[i];
    const q = qHats[i];
    if (typeof p !== "number" || !Number.isFinite(p) || p < 0 || p > 1) {
      return { ok: false, reason: "prob_not_unit_interval_finite" };
    }
    if (typeof q !== "number" || !Number.isFinite(q) || q < 0 || q > 1) {
      return { ok: false, reason: "qHat_not_unit_interval_finite" };
    }
  }
  const set = [];
  for (let y = 0; y < probs.length; y++) {
    if (probs[y] >= 1 - qHats[y]) {
      set.push(y);
    }
  }
  return { ok: true, set, probs, qHats };
}
