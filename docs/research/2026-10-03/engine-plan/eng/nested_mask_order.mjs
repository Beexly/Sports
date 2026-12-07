/**
 * Nested modality mask order from Moayedikia (arXiv:2612.02928v1).
 * Printed page https://arxiv.org/html/2612.02928v1 eq (1):
 *   s' ⪯ s  iff  s'_m ≤ s_m for all m
 * Fail closed: invalid masks (not binary vectors, empty, length mismatch).
 * Picks settled stay 0; this does not score picks.
 */
export function isNestedMask(sPrime, s) {
  if (!Array.isArray(sPrime) || !Array.isArray(s) || sPrime.length === 0 || s.length === 0 || sPrime.length !== s.length) {
    return { ok: false, reason: "invalid_mask_shape" };
  }
  for (let m = 0; m < s.length; m++) {
    if (sPrime[m] !== 0 && sPrime[m] !== 1) {
      return { ok: false, reason: "non_binary_mask_prime" };
    }
    if (s[m] !== 0 && s[m] !== 1) {
      return { ok: false, reason: "non_binary_mask" };
    }
    if (sPrime[m] > s[m]) {
      return { ok: true, nested: false };
    }
  }
  return { ok: true, nested: true };
}
