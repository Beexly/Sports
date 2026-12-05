/**
 * FGM-copula expected score for Test cricket Glicko from Bandyopadhyay & Mukherjee (arXiv:2603.02574v1).
 * Printed page https://arxiv.org/html/2603.02574v1 eq (17):
 *   E(R_A, R_B, RD_B, h, t) = F(H) G(T) [1 + ω (1 - F(H)) (1 - G(T))]
 * where F and G are the logistic CDFs with scale 85 and g(RD).
 * Fail closed on non-finite or out-of-range inputs.
 * Picks settled stay 0; this does not score picks.
 */
export function gRd(rd) {
  if (typeof rd !== "number" || !Number.isFinite(rd) || rd < 0) {
    return { ok: false, reason: "invalid_rd" };
  }
  const denom = Math.sqrt(1 + (3 * rd * rd) / (Math.PI * Math.PI));
  if (!Number.isFinite(denom) || denom <= 0) {
    return { ok: false, reason: "invalid_g_denom" };
  }
  return { ok: true, g: 1 / denom };
}

export function fgmGlickoExpectedScore(rA, rB, rdB, h, t, omega = -0.5436) {
  const checks = [
    ["rA", rA],
    ["rB", rB],
    ["h", h],
    ["t", t],
    ["omega", omega],
  ];
  for (const [name, v] of checks) {
    if (typeof v !== "number" || !Number.isFinite(v)) {
      return { ok: false, reason: `invalid_${name}` };
    }
  }
  if (omega < -1 || omega > 1) {
    return { ok: false, reason: "omega_out_of_fgm_range" };
  }
  const gRes = gRd(rdB);
  if (!gRes.ok) return gRes;
  const g = gRes.g;
  const scale = 85;
  const argH = (g / scale) * (h - (rB - rA));
  const argT = (g / scale) * (t - (rB - rA));
  if (!Number.isFinite(argH) || !Number.isFinite(argT)) {
    return { ok: false, reason: "non_finite_arg" };
  }
  const fH = 1 / (1 + Math.exp(-argH));
  const gT = 1 / (1 + Math.exp(-argT));
  if (!Number.isFinite(fH) || !Number.isFinite(gT) || fH < 0 || fH > 1 || gT < 0 || gT > 1) {
    return { ok: false, reason: "cdf_outside_unit" };
  }
  const e = fH * gT * (1 + omega * (1 - fH) * (1 - gT));
  if (!Number.isFinite(e) || e < 0 || e > 1) {
    return { ok: false, reason: "expected_score_outside_unit" };
  }
  return { ok: true, e, fH, gT, omega, eq: "17" };
}
