/**
 * Nonconformity score for LatentCP-DPO (Xu et al., arXiv:2611.34275v1).
 * Printed page https://arxiv.org/html/2611.34275v1 eq (6):
 *   ŝ(D, y) = -log p_{M, π̂_pil}(y | D)
 * Fail closed: no score when pilot probability is not a finite number in (0, 1].
 * Picks settled stay 0; this does not score picks.
 */
export function latentcpDpoNonconformity(pilotProb) {
  if (typeof pilotProb !== "number" || !Number.isFinite(pilotProb)) {
    return { ok: false, reason: "non_finite_pilot_prob" };
  }
  if (!(pilotProb > 0) || pilotProb > 1) {
    return { ok: false, reason: "pilot_prob_out_of_unit_interval" };
  }
  const s = -Math.log(pilotProb);
  if (!Number.isFinite(s) || s < 0) {
    return { ok: false, reason: "non_finite_or_negative_score" };
  }
  return { ok: true, score: s === 0 ? 0 : s, pilotProb };
}
