/**
 * arXiv:2409.09884v1 -- Dynamic quantification of player value for fantasy basketball
 *
 * Dynamic H_0 category marginal win-probability density weighting (endogenous category
 * punting) and candidate dynamic valuation alongside preserved passerRating decomposition helpers.
 *
 * Improvement: Ship H-scoring-style dynamic drafting in GSE's fantasy products, upgrading the paper's static-rank opponent assumption with a mixture over real opponent archetypes (punters, position-runners, value drafters) fit from actual ADP data.
 *
 * ADDITIVE utility. Not wired into any live model path (wiring changes predictions and is a NEEDS HUMAN CALL).
 *
 * ACCEPTANCE GATE: ADOPT H-scoring-style dynamic drafting if, across 1,000 simulated seasons per seat, it beats static-rank drafting by >= 5 percentage points of playoff rate with SE <= 1.6%. Reject if the gain concentrates only in top seats.
 */

/** Arithmetic mean. */
export function mean(xs: readonly number[]): number {
  if (xs.length === 0) throw new Error("mean: empty");
  return xs.reduce((s, x) => s + x, 0) / xs.length;
}

/** Population standard deviation. */
export function std(xs: readonly number[]): number {
  if (xs.length === 0) throw new Error("std: empty");
  const m = mean(xs);
  return Math.sqrt(xs.reduce((s, x) => s + (x - m) ** 2, 0) / xs.length);
}
/** One pass attempt with tracking context. */
export interface PassAttempt {
  /** In-structure (designed timing) or out-of-structure (extended/improvised). */
  structured: boolean;
  complete: boolean;
  yards: number;
  td: boolean;
  int: boolean;
}

/** NFL passer rating (0-158.3) from component totals. */
export function passerRating(
  att: number,
  comp: number,
  yards: number,
  td: number,
  int: number,
): number {
  if (att <= 0) throw new Error("passerRating: att > 0");
  const clamp = (v: number): number => Math.min(2.375, Math.max(0, v));
  const a = clamp(((comp / att) - 0.3) * 5);
  const b = clamp(((yards / att) - 3) * 0.25);
  const c = clamp((td / att) * 20);
  const d = clamp(2.375 - ((int / att) * 25));
  return ((a + b + c + d) / 6) * 100;
}

/** Aggregate a split's attempts and rate it. */
export function splitRating(atts: readonly PassAttempt[]): number {
  const n = atts.length;
  if (n === 0) throw new Error("splitRating: no attempts");
  return passerRating(
    n,
    atts.filter((a) => a.complete).length,
    atts.reduce((s, a) => s + a.yards, 0),
    atts.filter((a) => a.td).length,
    atts.filter((a) => a.int).length,
  );
}

/**
 * Decomposition: ratings for the in-structure split, the out-of-structure
 * split, and the share of attempts in structure.
 */
export function decomposeRating(atts: readonly PassAttempt[]): {
  inStructure: number | null;
  outOfStructure: number | null;
  structuredShare: number;
} {
  const ins = atts.filter((a) => a.structured);
  const oos = atts.filter((a) => !a.structured);
  return {
    inStructure: ins.length > 0 ? splitRating(ins) : null,
    outOfStructure: oos.length > 0 ? splitRating(oos) : null,
    structuredShare: atts.length > 0 ? ins.length / atts.length : 0,
  };
}

/** R^2 of a simple linear fit (the paper's stability table). */
export function rSquared(xs: readonly number[], ys: readonly number[]): number {
  if (xs.length !== ys.length || xs.length < 3) throw new Error("rSquared: need >= 3 pairs");
  const mx = mean(xs);
  const my = mean(ys);
  let ssRes = 0;
  let ssTot = 0;
  const denom = xs.reduce((s, x) => s + (x - mx) ** 2, 0);
  const slope = denom === 0 ? 0 : xs.reduce((s, x, i) => s + (x - mx) * ((ys[i] ?? 0) - my), 0) / denom;
  xs.forEach((x, i) => {
    const yHat = my + slope * (x - mx);
    ssRes += ((ys[i] ?? 0) - yHat) ** 2;
    ssTot += ((ys[i] ?? 0) - my) ** 2;
  });
  return ssTot === 0 ? 0 : 1 - ssRes / ssTot;
}

export interface DynamicH0WeightsResult {
  rawMarginalSlopes: number[];
  normalizedWeights: number[];
  dominantSwingCategoryIdx: number;
}

export interface DynamicH0ScoreResult {
  staticZTotal: number;
  dynamicH0Value: number;
  categoryWeights: number[];
  puntedCategoriesMask: boolean[];
}

const INV_SQRT_2PI_TS = 1.0 / Math.sqrt(2.0 * Math.PI);

/**
 * Rosenof H_0 dynamic marginal category win-probability density weighting (arXiv:2409.09884v1).
 * Matches `compute_rosenof_dynamic_h0_weights` in intelligence/nba/rosenof_fantasy_basketball_valuation.py:
 * contested categories (margin ~ 0) carry peak slope while lopsided/punted categories taper toward 0.
 */
export function computeDynamicH0CategoryWeights(
  teamCatMargins: readonly number[],
  catDiffStds: readonly number[],
): DynamicH0WeightsResult | null {
  if (!Array.isArray(teamCatMargins) || !Array.isArray(catDiffStds)) return null;
  if (teamCatMargins.length === 0 || teamCatMargins.length !== catDiffStds.length) return null;

  const nCats = teamCatMargins.length;
  const rawMarginalSlopes: number[] = [];
  let totalSlope = 0.0;

  for (let c = 0; c < nCats; c++) {
    const margin = teamCatMargins[c];
    const sd = catDiffStds[c];
    if (
      typeof margin !== "number" ||
      typeof sd !== "number" ||
      !Number.isFinite(margin) ||
      !Number.isFinite(sd) ||
      sd <= 0
    ) {
      return null;
    }
    const z = margin / sd;
    const slope = (INV_SQRT_2PI_TS / sd) * Math.exp(-0.5 * z * z);
    rawMarginalSlopes.push(slope);
    totalSlope += slope;
  }

  const normalizedWeights =
    totalSlope <= 1e-15
      ? new Array<number>(nCats).fill(1.0)
      : rawMarginalSlopes.map((s) => (s * nCats) / totalSlope);

  let dominantSwingCategoryIdx = 0;
  let bestWeight = -Infinity;
  for (let c = 0; c < nCats; c++) {
    const w = normalizedWeights[c]!;
    if (w > bestWeight) {
      bestWeight = w;
      dominantSwingCategoryIdx = c;
    }
  }

  return {
    rawMarginalSlopes,
    normalizedWeights,
    dominantSwingCategoryIdx,
  };
}

/**
 * Dynamically score a player candidate using H_0 category weights (arXiv:2409.09884v1).
 * Endogenously down-weights categories already won or punted (w_c < 0.35).
 */
export function scoreCandidateDynamicH0Value(
  candidateCatZ: readonly number[],
  teamCatMargins: readonly number[],
  catDiffStds: readonly number[],
  remainingWeeksWeight = 1.0,
): DynamicH0ScoreResult | null {
  if (
    !Array.isArray(candidateCatZ) ||
    candidateCatZ.length !== teamCatMargins.length ||
    typeof remainingWeeksWeight !== "number" ||
    !Number.isFinite(remainingWeeksWeight) ||
    remainingWeeksWeight <= 0
  ) {
    return null;
  }
  for (const val of candidateCatZ) {
    if (typeof val !== "number" || !Number.isFinite(val)) return null;
  }

  const weightsRes = computeDynamicH0CategoryWeights(teamCatMargins, catDiffStds);
  if (weightsRes === null) return null;

  let staticZTotal = 0.0;
  let weightedZSum = 0.0;
  const puntedCategoriesMask: boolean[] = [];

  for (let c = 0; c < candidateCatZ.length; c++) {
    const z = candidateCatZ[c]!;
    const w = weightsRes.normalizedWeights[c]!;
    staticZTotal += z;
    weightedZSum += w * z;
    puntedCategoriesMask.push(w < 0.35);
  }

  return {
    staticZTotal,
    dynamicH0Value: remainingWeeksWeight * weightedZSum,
    categoryWeights: weightsRes.normalizedWeights,
    puntedCategoriesMask,
  };
}
