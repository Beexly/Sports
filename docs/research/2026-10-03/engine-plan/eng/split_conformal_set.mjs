/**
 * Split conformal prediction set membership from Wu et al. (arXiv:2612.00622v1).
 * Printed page https://arxiv.org/html/2612.00622v1 eq (1):
 *   C(x_{n+1}) = { y in Y : s(x_{n+1}, y) <= lambda_cp }
 * Fail closed: no membership is returned when inputs are unusable.
 * Picks settled stay 0; this does not score picks.
 */
export function splitConformalSetMembership(score, lambdaCp) {
  if (typeof score !== "number" || !Number.isFinite(score)) {
    return { ok: false, reason: "invalid_score" };
  }
  if (typeof lambdaCp !== "number" || !Number.isFinite(lambdaCp)) {
    return { ok: false, reason: "invalid_lambda" };
  }
  const isInSet = score <= lambdaCp;
  return { ok: true, isInSet, score, lambdaCp };
}
