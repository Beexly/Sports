/**
 * Pinball (check) loss from Romano, Patterson, Candès (arXiv:1905.03222).
 * Printed page https://arxiv.org/html/1905.03222 eq (8):
 *   ρ_α(y, ŷ) = α (y - ŷ) if y > ŷ, else (1-α)(ŷ - y)
 * Fail closed on non-finite inputs or alpha outside (0,1). Picks settled stay 0.
 */
export function pinballLoss(y, yHat, alpha) {
  if (typeof y !== "number" || !Number.isFinite(y)) {
    return { ok: false, reason: "non_finite_y" };
  }
  if (typeof yHat !== "number" || !Number.isFinite(yHat)) {
    return { ok: false, reason: "non_finite_yhat" };
  }
  if (typeof alpha !== "number" || !(alpha > 0) || !(alpha < 1)) {
    return { ok: false, reason: "alpha_out_of_unit_interval" };
  }
  const residual = y - yHat;
  const loss = residual > 0 ? alpha * residual : (1 - alpha) * (-residual);
  return { ok: true, loss, residual, alpha };
}
