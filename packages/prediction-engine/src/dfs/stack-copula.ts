/**
 * WS5 — 8x8 Empirical Residual Copula, GPP Stack Uplift, Duplication Dilution,
 * Exposure-Banded Field Sampling, and Conditional Late-Swap Clamping.
 *
 * Pure TypeScript, zero market inputs, zero I/O.
 */

import { highamNearestCorrelation } from "../nfl/sgp-copula.js";

export const STACK_COPULA_SLOTS = [
  "QB",
  "WR1",
  "WR2",
  "TE1",
  "RB1",
  "OppWR1",
  "DST",
  "OppDST",
] as const;

export type StackCopulaSlot = (typeof STACK_COPULA_SLOTS)[number];

/** Verified core 6 residual correlations + locally measured 2019-2025 DST & cross pairs. */
export const STACK_COPULA_RESIDUAL_8X8: readonly (readonly number[])[] = [
  //  QB      WR1     WR2     TE1     RB1    OppWR1    DST     OppDST
  [1.0, 0.274, 0.236, 0.178, 0.054, 0.068, -0.1092, -0.3045], // QB
  [0.274, 1.0, 0.02, -0.0268, -0.0239, 0.0428, -0.077, -0.1396], // WR1
  [0.236, 0.02, 1.0, -0.0394, -0.0481, 0.0539, -0.085, -0.0891], // WR2
  [0.178, -0.0268, -0.0394, 1.0, -0.02, 0.0397, -0.099, -0.0367], // TE1
  [0.054, -0.0239, -0.0481, -0.02, 1.0, -0.0018, 0.0748, -0.1895], // RB1
  [0.068, 0.0428, 0.0539, 0.0397, -0.0018, 1.0, -0.1396, -0.077], // OppWR1
  [-0.1092, -0.077, -0.085, -0.099, 0.0748, -0.1396, 1.0, -0.1871], // DST
  [-0.3045, -0.1396, -0.0891, -0.0367, -0.1895, -0.077, -0.1871, 1.0], // OppDST
] as const;

export const GPP_Q5_STACK_UPLIFT = 1.13;

export type ContestType = "gpp" | "cash";

export interface ContestStackCopulaResult {
  readonly contestType: ContestType;
  readonly upliftFactor: number;
  readonly matrix: number[][];
  readonly minEigenvalue: number;
}

function assertCholeskySpd(mat: readonly (readonly number[])[]): void {
  const n = mat.length;
  const lMat = Array.from({ length: n }, () => new Array<number>(n).fill(0));
  for (let i = 0; i < n; i++) {
    for (let j = 0; j <= i; j++) {
      let sum = 0;
      for (let k = 0; k < j; k++) sum += lMat[i]![k]! * lMat[j]![k]!;
      if (i === j) {
        const diag = mat[i]![i]! - sum;
        if (!(diag > 0)) {
          throw new Error(`Matrix is not strictly positive definite at index ${i}: ${diag}`);
        }
        lMat[i]![j] = Math.sqrt(diag);
      } else {
        lMat[i]![j] = (mat[i]![j]! - sum) / lMat[j]![j]!;
      }
    }
  }
}

export const STACK_COPULA_MIN_EIGENVALUE = 0.539985;

/**
 * Return SPD 8x8 residual correlation matrix, applying `1.13x` Q5 stack uplift
 * ONLY to GPP contests (never to cash games -> exact 1.0x baseline matrix).
 */
export function getContestStackCopulaMatrix(
  contestType: ContestType,
): ContestStackCopulaResult {
  if (contestType === "cash") {
    const exactCash = STACK_COPULA_RESIDUAL_8X8.map((row) => [...row]);
    assertCholeskySpd(exactCash);
    return {
      contestType: "cash",
      upliftFactor: 1.0,
      matrix: exactCash,
      minEigenvalue: STACK_COPULA_MIN_EIGENVALUE,
    };
  }
  const scaled = STACK_COPULA_RESIDUAL_8X8.map((row, i) =>
    row.map((val, j) => {
      if (i === j) return 1.0;
      const v = val * GPP_Q5_STACK_UPLIFT;
      return Math.max(-0.99, Math.min(0.99, v));
    }),
  );
  const proj = highamNearestCorrelation(scaled, 1e-5, 40);
  assertCholeskySpd(proj.matrix);
  return {
    contestType: "gpp",
    upliftFactor: GPP_Q5_STACK_UPLIFT,
    matrix: proj.matrix,
    minEigenvalue: proj.minEigenvalue,
  };
}

/**
 * Variance-components identity reconciling total correlation to prior + residual correlations:
 *   `r_tot = sqrt(R1^2 * R2^2) * r_mu + sqrt((1 - R1^2) * (1 - R2^2)) * r_eps`
 */
export function reconcileTotalToResidualCorr(params: {
  readonly rMu: number;
  readonly rEps: number;
  readonly r2A: number;
  readonly r2B: number;
}): number {
  const { rMu, rEps, r2A, r2B } = params;
  for (const [k, v] of [
    ["rMu", rMu],
    ["rEps", rEps],
    ["r2A", r2A],
    ["r2B", r2B],
  ] as const) {
    if (!Number.isFinite(v)) {
      throw new Error(`reconcileTotalToResidualCorr: ${k} must be finite`);
    }
  }
  if (r2A < 0 || r2A > 1 || r2B < 0 || r2B > 1) {
    throw new Error("reconcileTotalToResidualCorr: r2A and r2B must be in [0, 1]");
  }
  if (rMu < -1 || rMu > 1 || rEps < -1 || rEps > 1) {
    throw new Error("reconcileTotalToResidualCorr: correlations must be in [-1, 1]");
  }
  return Math.sqrt(r2A * r2B) * rMu + Math.sqrt((1 - r2A) * (1 - r2B)) * rEps;
}

/**
 * Expected contest duplicate count `m = max(1.0, N_entries * p_field(L))`.
 */
export function expectedDuplicateCount(totalEntries: number, pFieldLineup: number): number {
  if (!Number.isFinite(totalEntries) || totalEntries <= 0) {
    throw new Error(`expectedDuplicateCount: totalEntries must be > 0, got ${totalEntries}`);
  }
  if (!Number.isFinite(pFieldLineup) || pFieldLineup < 0) {
    throw new Error(`expectedDuplicateCount: pFieldLineup must be >= 0, got ${pFieldLineup}`);
  }
  return Math.max(1.0, totalEntries * pFieldLineup);
}

/**
 * Normalize a contest payout schedule so entry-weighted field ROI equals `-rake`.
 */
export function normalizePayoutTableToRake(
  payoutTable: readonly number[],
  totalEntries: number,
  entryFee: number,
  rake: number,
): number[] {
  if (totalEntries <= 0 || entryFee <= 0 || rake < 0 || rake >= 1) {
    throw new Error("normalizePayoutTableToRake: invalid totalEntries, entryFee, or rake");
  }
  const grossPool = totalEntries * entryFee * (1 - rake);
  const rawSum = payoutTable.reduce((acc, v) => acc + Math.max(0, v), 0);
  if (rawSum <= 0) {
    throw new Error("normalizePayoutTableToRake: payoutTable total must be > 0");
  }
  const scale = grossPool / rawSum;
  return payoutTable.map((v) => Math.max(0, v) * scale);
}

/**
 * Rank-band duplicate-diluted GPP payout averaging prizes across `[r, r + ceil/frac(m))`
 * preserving exact pool mass over the field so entry-weighted ROI === `-rake`.
 *
 * `rank` is 1-based finishing rank BEFORE ties (`1 <= rank <= payoutTable.length`),
 * and `m` is duplicate count (`m >= 1.0`, e.g. `max(1, N_entries * p_field(L))`).
 */
export function dilutedGppPayout(
  rank: number,
  duplicateCount: number,
  normalizedPayoutTable: readonly number[],
): number {
  if (!Number.isFinite(rank) || rank < 1) {
    throw new Error(`dilutedGppPayout: rank must be >= 1, got ${rank}`);
  }
  const m = Math.max(1.0, duplicateCount);
  const rStart = rank - 1; // 0-based start in [0, N)
  const rEnd = rStart + m;
  let totalPrize = 0.0;

  const firstIdx = Math.floor(rStart);
  const lastIdx = Math.min(normalizedPayoutTable.length - 1, Math.floor(rEnd - 1e-12));
  for (let idx = firstIdx; idx <= lastIdx; idx++) {
    const overlapLo = Math.max(rStart, idx);
    const overlapHi = Math.min(rEnd, idx + 1);
    const frac = Math.max(0.0, overlapHi - overlapLo);
    totalPrize += frac * (normalizedPayoutTable[idx] ?? 0);
  }
  return totalPrize / m;
}

export interface ExposureFieldPlayer {
  readonly id: string;
  readonly pos: "DST" | "TE" | "QB" | "RB" | "WR";
  readonly projectedOwnership: number; // decimal in [0, 1]
}

export interface ExposureSampleOpts {
  readonly seed?: number;
  readonly slotCounts?: Partial<Record<ExposureFieldPlayer["pos"], number>>;
}

const DEFAULT_SLOT_COUNTS: Record<ExposureFieldPlayer["pos"], number> = {
  DST: 1,
  TE: 1,
  QB: 1,
  RB: 2,
  WR: 3,
};

function mulberry32(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/**
 * Sample an N-lineup opponent field obeying exposure bands `min(+/-2.0 pp abs, +/-15% rel)`,
 * capping sub-1% ownership strictly `< 1%`, filling scarce `DST` and `TE` slots first.
 */
export function sampleExposureBandedField(
  players: readonly ExposureFieldPlayer[],
  nLineups: number,
  opts: ExposureSampleOpts = {},
): {
  readonly lineups: string[][];
  readonly realizedExposures: Record<string, number>;
  readonly fillOrder: readonly ExposureFieldPlayer["pos"][];
} {
  if (nLineups <= 0) {
    throw new Error(`sampleExposureBandedField: nLineups must be > 0, got ${nLineups}`);
  }
  const rng = mulberry32(opts.seed ?? 20261205);
  const slotCounts = { ...DEFAULT_SLOT_COUNTS, ...(opts.slotCounts ?? {}) };
  // Fill scarce positions DST and TE FIRST
  const fillOrder: readonly ExposureFieldPlayer["pos"][] = ["DST", "TE", "QB", "RB", "WR"];

  const lineups: string[][] = Array.from({ length: nLineups }, () => []);
  const realizedCounts: Record<string, number> = {};
  for (const p of players) realizedCounts[p.id] = 0;

  for (const pos of fillOrder) {
    const kSlots = slotCounts[pos] ?? 0;
    if (kSlots <= 0) continue;
    const pool = players.filter((p) => p.pos === pos);
    if (pool.length < kSlots) {
      throw new Error(`sampleExposureBandedField: insufficient ${pos} candidates (${pool.length} < ${kSlots})`);
    }

    // Normalize projected ownership within position so expected picks match kSlots * nLineups
    const rawSum = pool.reduce((s, p) => s + Math.max(0, p.projectedOwnership), 0);
    const targets = pool.map((p) => {
      const pScaled = rawSum > 0 ? (Math.max(0, p.projectedOwnership) / rawSum) * kSlots : kSlots / pool.length;
      const bandTol = Math.min(0.02, 0.15 * pScaled);
      const rawCap = p.projectedOwnership < 0.01 ? Math.min(0.0099, pScaled + bandTol) : pScaled + bandTol;
      const minCnt = Math.max(0, Math.min(nLineups, Math.round((pScaled - bandTol) * nLineups)));
      const maxCnt = Math.max(minCnt, Math.min(nLineups, Math.floor(rawCap * nLineups)));
      const targetCnt = Math.max(minCnt, Math.min(maxCnt, Math.round(pScaled * nLineups)));
      return { p, targetCnt, minCnt, maxCnt };
    });

    // Distribute exact slot picks across lineups honoring per-player [minCnt, maxCnt]
    const counts = targets.map((t) => t.targetCnt);
    let diff = kSlots * nLineups - counts.reduce((a, b) => a + b, 0);
    let guard = 0;
    while (diff !== 0 && guard < 10_000) {
      guard += 1;
      for (let i = 0; i < targets.length && diff !== 0; i++) {
        if (diff > 0 && counts[i]! < targets[i]!.maxCnt) {
          counts[i]! += 1;
          diff -= 1;
        } else if (diff < 0 && counts[i]! > targets[i]!.minCnt) {
          counts[i]! -= 1;
          diff += 1;
        }
      }
    }

    // Build slot-shuffled assignment ensuring distinct players within a lineup
    const tickets: string[] = [];
    for (let i = 0; i < targets.length; i++) {
      for (let c = 0; c < counts[i]!; c++) tickets.push(targets[i]!.p.id);
    }
    for (let i = tickets.length - 1; i > 0; i--) {
      const j = Math.floor(rng() * (i + 1));
      [tickets[i], tickets[j]] = [tickets[j]!, tickets[i]!];
    }

    for (let lIdx = 0; lIdx < nLineups; lIdx++) {
      for (let sIdx = 0; sIdx < kSlots; sIdx++) {
        const pid = tickets[lIdx * kSlots + sIdx];
        if (pid) {
          lineups[lIdx]!.push(pid);
          realizedCounts[pid] = (realizedCounts[pid] ?? 0) + 1;
        }
      }
    }
  }

  const realizedExposures: Record<string, number> = {};
  for (const p of players) {
    realizedExposures[p.id] = (realizedCounts[p.id] ?? 0) / nLineups;
  }
  return { lineups, realizedExposures, fillOrder };
}

function invertSymMatrix(mat: number[][]): number[][] {
  const n = mat.length;
  if (n === 0) return [];
  const a = mat.map((r, i) => r.map((v, j) => (i === j ? v + 1e-9 : v)));
  const inv: number[][] = Array.from({ length: n }, (_, i) =>
    Array.from({ length: n }, (_, j): number => (i === j ? 1 : 0)),
  );
  for (let col = 0; col < n; col++) {
    let pivotRow = col;
    for (let r = col + 1; r < n; r++) {
      if (Math.abs(a[r]![col]!) > Math.abs(a[pivotRow]![col]!)) pivotRow = r;
    }
    if (pivotRow !== col) {
      [a[col], a[pivotRow]] = [a[pivotRow]!, a[col]!];
      [inv[col], inv[pivotRow]] = [inv[pivotRow]!, inv[col]!];
    }
    const piv = a[col]![col]!;
    if (Math.abs(piv) < 1e-12) throw new Error("Singular locked covariance block");
    for (let j = 0; j < n; j++) {
      a[col]![j] = a[col]![j]! / piv;
      inv[col]![j] = inv[col]![j]! / piv;
    }
    for (let r = 0; r < n; r++) {
      if (r === col) continue;
      const f = a[r]![col]!;
      if (f === 0) continue;
      for (let j = 0; j < n; j++) {
        a[r]![j] = a[r]![j]! - f * a[col]![j]!;
        inv[r]![j] = inv[r]![j]! - f * inv[col]![j]!;
      }
    }
  }
  return inv;
}

/**
 * Conditional Gaussian late-swap update clamping locked/completed games strictly to
 * observed `actual` (`mean = actual`, `variance = 0.0`, zero cross-covariance).
 */
export function conditionalLateSwapClamped(
  meanVec: readonly number[],
  covMatrix: readonly (readonly number[])[],
  lockedIndices: readonly number[],
  lockedActuals: readonly number[],
): { readonly mean: number[]; readonly covariance: number[][] } {
  const n = meanVec.length;
  if (covMatrix.length !== n || covMatrix.some((r) => r.length !== n)) {
    throw new Error("conditionalLateSwapClamped: meanVec and covMatrix dimensions must match");
  }
  if (lockedIndices.length !== lockedActuals.length) {
    throw new Error("conditionalLateSwapClamped: lockedIndices and lockedActuals lengths must match");
  }

  const outMean = [...meanVec];
  const outCov = covMatrix.map((r) => [...r]);
  if (lockedIndices.length === 0) {
    return { mean: outMean, covariance: outCov };
  }

  const lockedSet = new Set(lockedIndices);
  const freeIndices = Array.from({ length: n }, (_, i) => i).filter((i) => !lockedSet.has(i));

  if (freeIndices.length > 0) {
    const sigmaLL = lockedIndices.map((i) => lockedIndices.map((j) => covMatrix[i]![j]!));
    const sigmaLLInv = invertSymMatrix(sigmaLL);
    const diffL = lockedIndices.map((idx, k) => lockedActuals[k]! - meanVec[idx]!);

    // invSigmaDiff = Sigma_LL^-1 * (x_L - mu_L)
    const invSigmaDiff = sigmaLLInv.map((row) =>
      row.reduce((s, val, k) => s + val * diffL[k]!, 0),
    );

    // Update free means & covariances
    for (let a = 0; a < freeIndices.length; a++) {
      const ia = freeIndices[a]!;
      let shift = 0;
      for (let k = 0; k < lockedIndices.length; k++) {
        shift += covMatrix[ia]![lockedIndices[k]!]! * invSigmaDiff[k]!;
      }
      outMean[ia] = meanVec[ia]! + shift;

      for (let b = a; b < freeIndices.length; b++) {
        const ib = freeIndices[b]!;
        let quad = 0;
        for (let k1 = 0; k1 < lockedIndices.length; k1++) {
          const cAk1 = covMatrix[ia]![lockedIndices[k1]!]!;
          for (let k2 = 0; k2 < lockedIndices.length; k2++) {
            quad += cAk1 * sigmaLLInv[k1]![k2]! * covMatrix[lockedIndices[k2]!]![ib]!;
          }
        }
        const condVar = ia === ib ? Math.max(0, covMatrix[ia]![ib]! - quad) : covMatrix[ia]![ib]! - quad;
        outCov[ia]![ib] = condVar;
        outCov[ib]![ia] = condVar;
      }
    }
  }

  // Clamp every locked slot to realized value with exact 0.0 variance & 0.0 cross-covariance
  for (let k = 0; k < lockedIndices.length; k++) {
    const li = lockedIndices[k]!;
    outMean[li] = lockedActuals[k]!;
    for (let j = 0; j < n; j++) {
      outCov[li]![j] = 0.0;
      outCov[j]![li] = 0.0;
    }
  }

  return { mean: outMean, covariance: outCov };
}
