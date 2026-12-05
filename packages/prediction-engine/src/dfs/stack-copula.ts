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
  [1.0, 0.274, 0.236, 0.178, 0.054, 0.068, -0.1093, -0.31], // QB
  [0.274, 1.0, 0.02, -0.0268, -0.0239, 0.0428, -0.0775, -0.1442], // WR1
  [0.236, 0.02, 1.0, -0.0394, -0.0481, 0.0539, -0.0819, -0.0933], // WR2
  [0.178, -0.0268, -0.0394, 1.0, -0.02, 0.0397, -0.0966, -0.0401], // TE1
  [0.054, -0.0239, -0.0481, -0.02, 1.0, -0.0018, 0.0728, -0.1934], // RB1
  [0.068, 0.0428, 0.0539, 0.0397, -0.0018, 1.0, -0.1442, -0.0775], // OppWR1
  [-0.1093, -0.0775, -0.0819, -0.0966, 0.0728, -0.1442, 1.0, -0.1347], // DST
  [-0.31, -0.1442, -0.0933, -0.0401, -0.1934, -0.0775, -0.1347, 1.0], // OppDST
] as const;

export const GPP_Q5_STACK_UPLIFT = 1.13;

/** Measured Wave 3 Exp C out-of-sample benchmark & tournament tail-dependency law. */
export const WAVE3_COPULA_OOS_BENCHMARK = {
  primaryCopula: "gaussian",
  gaussianJointLogScore: 0.1011,
  vineJointLogScore: 0.1002,
  studentTJointLogScore: 0.0947,
  empiricalQbWr1UpperTailDep95: 0.2,
  modeledUpperTailDepMax: 0.142,
  mandatoryTournamentTailUplift: GPP_Q5_STACK_UPLIFT,
} as const;

/** Measured 2018-2024 QB-WR1 correlation law: constant across game-environment terciles. */
export const DFS_QB_WR1_CORRELATION_LAW = {
  pooledTotalCorr2018To2024: 0.513,
  tercileQbWr1Corr: {
    lowLe40: 0.432,
    mid41To51: 0.412,
    highGe52: 0.42,
  },
  environmentScalesMomentsOnly: true,
  shootoutOnlyStackFilterAllowed: false,
} as const;

export type ContestType = "gpp" | "cash";
export type CopulaFamily = "gaussian" | "vine" | "student_t";

export interface ContestCopulaOptions {
  readonly copulaFamily?: CopulaFamily;
  readonly allowUnupliftedGpp?: boolean;
}

export interface ContestStackCopulaResult {
  readonly contestType: ContestType;
  readonly copulaFamily: "gaussian";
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

export const STACK_COPULA_MIN_EIGENVALUE = 0.547345;

/**
 * Return SPD 8x8 Gaussian residual correlation matrix, enforcing OOS Gaussian dominance
 * (`0.1011` vs vine `0.1002` vs Student-t `0.0947`) and mandatory `1.13x` uplift on GPP.
 */
export function getContestStackCopulaMatrix(
  contestType: ContestType,
  opts: ContestCopulaOptions = {},
): ContestStackCopulaResult {
  if (opts.copulaFamily && opts.copulaFamily !== "gaussian") {
    throw new Error(
      `getContestStackCopulaMatrix: ${opts.copulaFamily} is forbidden as primary; Gaussian wins OOS (${WAVE3_COPULA_OOS_BENCHMARK.gaussianJointLogScore} vs ${WAVE3_COPULA_OOS_BENCHMARK.vineJointLogScore} vine vs ${WAVE3_COPULA_OOS_BENCHMARK.studentTJointLogScore} Student-t)`,
    );
  }
  if (contestType === "gpp" && opts.allowUnupliftedGpp) {
    throw new Error(
      "getContestStackCopulaMatrix: un-uplifted Gaussian is forbidden on GPP due to empirical 0.200 vs 0.142 upper-tail dependency gap; 1.13x uplift is mandatory",
    );
  }
  if (contestType === "cash") {
    const exactCash = STACK_COPULA_RESIDUAL_8X8.map((row) => [...row]);
    assertCholeskySpd(exactCash);
    return {
      contestType: "cash",
      copulaFamily: "gaussian",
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
    copulaFamily: "gaussian",
    upliftFactor: GPP_Q5_STACK_UPLIFT,
    matrix: proj.matrix,
    minEigenvalue: proj.minEigenvalue,
  };
}

/**
 * Apply environment intensity purely to player means and standard deviations while
 * keeping the correlation matrix strictly constant across environment terciles.
 */
export function scaleStackMomentsByEnvironment(params: {
  readonly baseMeans: readonly number[];
  readonly baseStdDevs: readonly number[];
  readonly environmentMultiplier: number;
  readonly corrMatrix: readonly (readonly number[])[];
  readonly shootoutOnlyFilter?: boolean;
}): {
  readonly means: number[];
  readonly stdDevs: number[];
  readonly corrMatrix: number[][];
} {
  const { baseMeans, baseStdDevs, environmentMultiplier, corrMatrix, shootoutOnlyFilter } = params;
  if (shootoutOnlyFilter) {
    throw new Error(
      "scaleStackMomentsByEnvironment: 'shootout-only' stack filter is forbidden; QB-WR1 correlation stays flat (0.432 / 0.412 / 0.420) across game environments",
    );
  }
  if (!Number.isFinite(environmentMultiplier) || environmentMultiplier <= 0) {
    throw new Error("scaleStackMomentsByEnvironment: environmentMultiplier must be > 0");
  }
  if (baseMeans.length !== baseStdDevs.length || corrMatrix.length !== baseMeans.length) {
    throw new Error("scaleStackMomentsByEnvironment: vector and matrix dimensions must match");
  }
  return {
    means: baseMeans.map((m) => m * environmentMultiplier),
    stdDevs: baseStdDevs.map((sd) => sd * Math.sqrt(environmentMultiplier)),
    corrMatrix: corrMatrix.map((row) => [...row]),
  };
}

/**
 * Validate measured slate QB-WR1 correlation & upper-tail dependency stay within acceptance bands.
 */
export function assertSlateCorrelationAcceptanceBands(params: {
  readonly qbWr1Corr: number;
  readonly contestType: ContestType;
  readonly appliedTailUplift: number;
}): void {
  const { qbWr1Corr, contestType, appliedTailUplift } = params;
  if (!Number.isFinite(qbWr1Corr) || qbWr1Corr < 0.35 || qbWr1Corr > 0.65) {
    throw new Error(`assertSlateCorrelationAcceptanceBands: QB-WR1 corr ${qbWr1Corr} outside [0.35, 0.65]`);
  }
  if (contestType === "gpp" && appliedTailUplift < GPP_Q5_STACK_UPLIFT - 1e-6) {
    throw new Error(
      `assertSlateCorrelationAcceptanceBands: GPP requires >= ${GPP_Q5_STACK_UPLIFT}x tail uplift, got ${appliedTailUplift}`,
    );
  }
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

export type ExposureSlotKey = ExposureFieldPlayer["pos"] | "FLEX";

export interface ExposureSampleOpts {
  readonly seed?: number;
  readonly slotCounts?: Partial<Record<ExposureSlotKey, number>>;
}

const DEFAULT_SLOT_COUNTS: Record<ExposureSlotKey, number> = {
  DST: 1,
  TE: 1,
  QB: 1,
  RB: 2,
  WR: 3,
  FLEX: 1,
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

function shuffledLineupIndices(nLineups: number, rng: () => number): number[] {
  const order = Array.from({ length: nLineups }, (_, i) => i);
  for (let i = order.length - 1; i > 0; i--) {
    const j = Math.floor(rng() * (i + 1));
    [order[i], order[j]] = [order[j]!, order[i]!];
  }
  return order;
}

/**
 * Sample an N-lineup 9-slot DK Classic field obeying exposure bands
 * `min(+/-2.0 pp abs, +/-15% rel)`, capping sub-1% ownership strictly `< 1%`,
 * filling scarce `DST` and `TE` slots first with zero intra-lineup duplicates.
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
  const slotCounts: Record<ExposureSlotKey, number> = {
    ...DEFAULT_SLOT_COUNTS,
    ...(opts.slotCounts ?? {}),
  };
  // Fill scarce positions DST and TE FIRST
  const fillOrder: readonly ExposureFieldPlayer["pos"][] = ["DST", "TE", "QB", "RB", "WR"];

  const lineups: string[][] = Array.from({ length: nLineups }, () => []);
  const lineupSets: Set<string>[] = Array.from({ length: nLineups }, () => new Set<string>());
  const realizedCounts: Record<string, number> = {};
  for (const p of players) realizedCounts[p.id] = 0;

  for (const pos of fillOrder) {
    const kSlots = slotCounts[pos] ?? 0;
    if (kSlots <= 0) continue;
    const pool = players.filter((p) => p.pos === pos);
    if (pool.length < kSlots) {
      throw new Error(
        `sampleExposureBandedField: insufficient ${pos} candidates (${pool.length} < ${kSlots})`,
      );
    }

    // Normalize projected ownership within position so expected picks match kSlots * nLineups
    const rawSum = pool.reduce((s, p) => s + Math.max(0, p.projectedOwnership), 0);
    const targets = pool.map((p) => {
      const pScaled =
        rawSum > 0 ? (Math.max(0, p.projectedOwnership) / rawSum) * kSlots : kSlots / pool.length;
      const bandTol = Math.min(0.02, 0.15 * pScaled);
      const rawCap =
        p.projectedOwnership < 0.01 ? Math.min(0.0099, pScaled + bandTol) : pScaled + bandTol;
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
    if (diff !== 0) {
      throw new Error(
        `sampleExposureBandedField: infeasible exposure bounds for ${pos} (unallocated diff=${diff})`,
      );
    }

    // Round-robin assignment across shuffled lineups guarantees <=1 copy of any player per lineup
    const order = shuffledLineupIndices(nLineups, rng);
    let cursor = 0;
    for (let i = 0; i < targets.length; i++) {
      const pid = targets[i]!.p.id;
      const cnt = counts[i]!;
      for (let step = 0; step < cnt; step++) {
        const lIdx = order[(cursor + step) % nLineups]!;
        lineups[lIdx]!.push(pid);
        lineupSets[lIdx]!.add(pid);
        realizedCounts[pid] = (realizedCounts[pid] ?? 0) + 1;
      }
      cursor = (cursor + cnt) % nLineups;
    }
  }

  // Fill FLEX slot(s) from remaining capacity across RB | WR | TE without intra-lineup collisions
  const kFlex = slotCounts.FLEX ?? 0;
  if (kFlex > 0) {
    const flexPool = players.filter((p) => p.pos === "RB" || p.pos === "WR" || p.pos === "TE");
    const flexReqTotal = kFlex * nLineups;
    const capacities = flexPool.map((p) => Math.max(0, nLineups - (realizedCounts[p.id] ?? 0)));
    const totalRemCap = capacities.reduce((a, b) => a + b, 0);
    if (totalRemCap < flexReqTotal) {
      throw new Error(
        `sampleExposureBandedField: insufficient remaining FLEX capacity (${totalRemCap} < ${flexReqTotal})`,
      );
    }
    const flexOwnSum = flexPool.reduce(
      (s, p, idx) => s + (capacities[idx]! > 0 ? Math.max(1e-6, p.projectedOwnership) : 0),
      0,
    );
    const flexCounts = flexPool.map((p, idx) => {
      if (capacities[idx]! === 0) return 0;
      const share = flexOwnSum > 0 ? Math.max(1e-6, p.projectedOwnership) / flexOwnSum : 1 / flexPool.length;
      return Math.min(capacities[idx]!, Math.round(share * flexReqTotal));
    });
    let fDiff = flexReqTotal - flexCounts.reduce((a, b) => a + b, 0);
    let fGuard = 0;
    while (fDiff !== 0 && fGuard < 10_000) {
      fGuard += 1;
      for (let i = 0; i < flexPool.length && fDiff !== 0; i++) {
        if (fDiff > 0 && flexCounts[i]! < capacities[i]!) {
          flexCounts[i]! += 1;
          fDiff -= 1;
        } else if (fDiff < 0 && flexCounts[i]! > 0) {
          flexCounts[i]! -= 1;
          fDiff += 1;
        }
      }
    }
    if (fDiff !== 0) {
      throw new Error(`sampleExposureBandedField: infeasible FLEX allocation (diff=${fDiff})`);
    }

    const flexTickets: string[] = [];
    for (let i = 0; i < flexPool.length; i++) {
      for (let c = 0; c < flexCounts[i]!; c++) flexTickets.push(flexPool[i]!.id);
    }
    for (let i = flexTickets.length - 1; i > 0; i--) {
      const j = Math.floor(rng() * (i + 1));
      [flexTickets[i], flexTickets[j]] = [flexTickets[j]!, flexTickets[i]!];
    }

    for (let fSlot = 0; fSlot < kFlex; fSlot++) {
      const slotOffset = lineups[0]!.length;
      const assigned: string[] = new Array<string>(nLineups);
      const deferred: number[] = [];
      for (let lIdx = 0; lIdx < nLineups; lIdx++) {
        const cand = flexTickets[fSlot * nLineups + lIdx]!;
        if (!lineupSets[lIdx]!.has(cand)) {
          assigned[lIdx] = cand;
        } else {
          deferred.push(lIdx);
        }
      }
      // Resolve every collision against a compatible already-assigned FLEX ticket via 2-swap
      for (const lIdx of deferred) {
        const myCand = flexTickets[fSlot * nLineups + lIdx]!;
        let placed = false;
        for (let o = 0; o < nLineups; o++) {
          const otherCand = assigned[o];
          if (!otherCand) continue;
          if (!lineupSets[lIdx]!.has(otherCand) && !lineupSets[o]!.has(myCand)) {
            assigned[lIdx] = otherCand;
            assigned[o] = myCand;
            placed = true;
            break;
          }
        }
        if (!placed) {
          // Fallback: scan unused eligible player not already in lineup lIdx
          const free = flexPool.find((p) => !lineupSets[lIdx]!.has(p.id));
          if (!free) {
            throw new Error(`sampleExposureBandedField: unable to fill unique FLEX for lineup ${lIdx}`);
          }
          assigned[lIdx] = free.id;
        }
      }
      for (let lIdx = 0; lIdx < nLineups; lIdx++) {
        const pid = assigned[lIdx]!;
        lineups[lIdx]!.splice(slotOffset, 0, pid);
        lineupSets[lIdx]!.add(pid);
        realizedCounts[pid] = (realizedCounts[pid] ?? 0) + 1;
      }
    }
  }

  const expectedLen =
    (slotCounts.DST ?? 0) +
    (slotCounts.TE ?? 0) +
    (slotCounts.QB ?? 0) +
    (slotCounts.RB ?? 0) +
    (slotCounts.WR ?? 0) +
    (slotCounts.FLEX ?? 0);
  for (let i = 0; i < nLineups; i++) {
    if (lineups[i]!.length !== expectedLen || new Set(lineups[i]!).size !== expectedLen) {
      throw new Error(`sampleExposureBandedField: lineup ${i} violated uniqueness (${lineups[i]!.join(",")})`);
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
