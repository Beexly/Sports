/**
 * OFF-score printed in arXiv:2611.24801v1 (hematological module of ABP).
 * page https://arxiv.org/html/2611.24801v1:
 *   OFFs = 10 * Hgb - 60 * sqrt(RET%)
 * Hgb hemoglobin concentration (g/dL), RET% reticulocyte percentage.
 * Fail closed when inputs are non-positive, non-finite, or RET% outside usable range.
 * Picks settled stay 0; this does not score picks.
 */
export function offScore(hgb, retPct) {
  if (typeof hgb !== "number" || !Number.isFinite(hgb) || hgb <= 0) {
    return { ok: false, reason: "invalid_hgb" };
  }
  if (typeof retPct !== "number" || !Number.isFinite(retPct) || retPct < 0 || retPct > 100) {
    return { ok: false, reason: "invalid_ret_pct" };
  }
  const sqrtRet = Math.sqrt(retPct);
  if (!Number.isFinite(sqrtRet)) {
    return { ok: false, reason: "sqrt_not_finite" };
  }
  const offs = 10 * hgb - 60 * sqrtRet;
  if (!Number.isFinite(offs)) {
    return { ok: false, reason: "offs_not_finite" };
  }
  return { ok: true, offs, hgb, retPct, eq: "OFFs" };
}
