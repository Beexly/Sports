/**
 * One-sided scores from Wang et al. (arXiv:2612.07369).
 * Printed page https://arxiv.org/html/2612.07369 eq (1):
 *   S^{lo} = Y - Ŷ^{lo}, S^{hi} = Y - Ŷ^{hi}
 * Fail closed on non-finite inputs. Picks settled stay 0.
 */
export function oneSidedScores(y, yLo, yHi) {
  if (typeof y !== "number" || !Number.isFinite(y)) {
    return { ok: false, reason: "non_finite_y" };
  }
  if (typeof yLo !== "number" || !Number.isFinite(yLo)) {
    return { ok: false, reason: "non_finite_ylo" };
  }
  if (typeof yHi !== "number" || !Number.isFinite(yHi)) {
    return { ok: false, reason: "non_finite_yhi" };
  }
  const sLo = y - yLo;
  const sHi = y - yHi;
  return { ok: true, sLo, sHi };
}
