/**
 * Joint law of skills and match results from Duffield, Power, Rimella (arXiv:2308.02414v3).
 * Printed page https://arxiv.org/html/2308.02414v3 eq (1):
 * P(x_0:K^[N], y_1:K) = prod_i { m0^i(x0^i) * prod_k M_{k-1,k}^i(x_{k-1}^i, x_k^i) } * prod_k G_k(y_k | x_k^{h(k)}, x_k^{a(k)})
 * Fail closed: no density is invented when inputs are incomplete or non-finite.
 * Picks settled stay 0.
 */
export function ssmJointLogDensity(initialLogProbs, transitionLogProbs, observationLogProbs) {
  if (!Array.isArray(initialLogProbs) || initialLogProbs.length === 0) {
    return { ok: false, reason: "empty_initial" };
  }
  if (!Array.isArray(transitionLogProbs) || !Array.isArray(observationLogProbs)) {
    return { ok: false, reason: "non_array_inputs" };
  }
  let logP = 0;
  for (const p of initialLogProbs) {
    if (typeof p !== "number" || !Number.isFinite(p)) return { ok: false, reason: "non_finite_initial" };
    logP += p;
  }
  for (const p of transitionLogProbs) {
    if (typeof p !== "number" || !Number.isFinite(p)) return { ok: false, reason: "non_finite_transition" };
    logP += p;
  }
  for (const p of observationLogProbs) {
    if (typeof p !== "number" || !Number.isFinite(p)) return { ok: false, reason: "non_finite_observation" };
    logP += p;
  }
  return { ok: true, logDensity: logP };
}
