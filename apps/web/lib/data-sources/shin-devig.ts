/**
 * Pure Shin de-vig math (H.S. Shin 1992/1993).
 *
 * Extracted from neon-odds-devig-loader so client-safe consumers (e.g. the
 * Frechet-Hoeffding SGP calculators in lib/tools) can import the de-vig math
 * WITHOUT pulling the loader's `pg` / `node:child_process` dependency graph
 * into the browser bundle. The loader still re-exports every symbol here, so
 * existing importers keep working unchanged.
 *
 * Pure math only. No I/O, no Node built-ins, no credentials.
 */

/** American odds -> raw implied probability (margin included). */
export function americanToImplied(price: number): number {
  if (!Number.isFinite(price) || price === 0) return 0;
  if (price < 0) return -price / (-price + 100);
  return 100 / (price + 100);
}

function shinProbsForZ(raw: readonly number[], booksum: number, z: number): number[] {
  const denom = 2 * (1 - z);
  return raw.map((pi) => {
    const term = Math.sqrt(z * z + (4 * (1 - z) * (pi * pi)) / booksum);
    return (term - z) / denom;
  });
}

/**
 * Shin de-vig solver returning both fair probabilities and the estimated insider
 * share `z` in a single pass. Uses full-domain bisection `z in [0, 1 - 1e-6)`.
 */
export function shinSolveFromImplied(rawImplied: readonly number[]): {
  probabilities: number[];
  z: number;
} {
  const n = rawImplied.length;
  if (n === 0) return { probabilities: [], z: 0 };
  const raw = rawImplied.map((p) => (Number.isFinite(p) && p > 0 ? p : 0));
  const booksum = raw.reduce((a, b) => a + b, 0);
  if (booksum <= 0) return { probabilities: raw.map(() => 0), z: 0 };
  if (booksum <= 1 + 1e-9) {
    const probs = raw.map((p) => p / booksum);
    return { probabilities: closeSum(probs), z: 0 };
  }
  // At z = 0 the recovered sum is sqrt(booksum) > 1; it falls monotonically as z -> 1.
  let lo = 0;
  let hi = 1 - 1e-9;
  let z = 0;
  for (let i = 0; i < 100; i++) {
    z = 0.5 * (lo + hi);
    const sum = shinProbsForZ(raw, booksum, z).reduce((a, p) => a + p, 0);
    if (sum > 1) lo = z;
    else hi = z;
    if (hi - lo < 1e-12) break;
  }
  z = 0.5 * (lo + hi);
  const probs = shinProbsForZ(raw, booksum, z);
  const total = probs.reduce((a, p) => a + p, 0);
  const normalized = total > 0 ? probs.map((p) => p / total) : probs;
  return { probabilities: closeSum(normalized), z };
}

export function solveShinFromImplied(rawImplied: readonly number[]): {
  fairProbs: number[];
  z: number;
} {
  const solved = shinSolveFromImplied(rawImplied);
  return { fairProbs: solved.probabilities, z: solved.z };
}

/**
 * Shin de-vig of raw implied probabilities. Returns fair probabilities that
 * sum to exactly 1 (the last outcome absorbs floating-point residue).
 * A margin-free or under-round book is proportionally normalized with z = 0.
 */
export function shinFromImplied(rawImplied: readonly number[]): number[] {
  return shinSolveFromImplied(rawImplied).probabilities;
}

/** Force the probability vector to sum to exactly 1 (last element absorbs). */
export function closeSum(probs: readonly number[]): number[] {
  if (probs.length === 0) return [];
  const out = probs.slice();
  const head = out.slice(0, -1).reduce((a, p) => a + p, 0);
  out[out.length - 1] = Math.max(0, 1 - head);
  return out;
}

/**
 * Shin de-vig directly from American prices.
 * [-110, -110] -> [0.5, 0.5]; [-150, 130] -> favourite strictly higher.
 * The retired 0.5238 anchor is the RAW -110 implied prob — de-vigged fair
 * probabilities never reproduce it for a balanced book.
 */
export function shinDevig(prices: number[]): number[] {
  return shinFromImplied(prices.map(americanToImplied));
}
