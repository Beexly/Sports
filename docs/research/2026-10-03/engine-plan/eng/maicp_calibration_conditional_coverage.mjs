/**
 * Calibration-conditional coverage bound for Multi-Agent Interactive Conformal Prediction (MA-ICP)
 * from Cherenson & Panagou (arXiv:2611.29037v1).
 * Printed page https://arxiv.org/html/2611.29037v1 eq (2):
 *   Pr_D { Pr(S ≤ q | D) ≥ 1 - α } ≥ 1 - δ
 * Fail closed: non-finite or out-of-range inputs return not-ok. Picks settled stay 0.
 */
export function maicpCalibrationConditionalCoverage(alpha, delta) {
  if (typeof alpha !== "number" || !Number.isFinite(alpha) || alpha <= 0 || alpha >= 1) {
    return { ok: false, reason: "invalid_alpha" };
  }
  if (typeof delta !== "number" || !Number.isFinite(delta) || delta <= 0 || delta >= 1) {
    return { ok: false, reason: "invalid_delta" };
  }
  const coverage = 1 - alpha;
  const successProb = 1 - delta;
  if (!Number.isFinite(coverage) || !Number.isFinite(successProb)) {
    return { ok: false, reason: "non_finite_result" };
  }
  return { ok: true, coverage, successProb };
}
