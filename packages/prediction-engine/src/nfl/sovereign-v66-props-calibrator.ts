/**
 * Sovereign V66-Props Clean-Room Mathematical Engine (`BK-579P..BK-586P`).
 *
 * Pure client-safe TypeScript mirror (zero Node.js builtins) with < 1e-8 parity against
 * `intelligence/kernels/sovereign_v66_props_fwl_venn_abers_bivariate_engine.py`:
 *  1. BK-581-Props: 4-Block Frisch-Waugh-Lovell (FWL) Differential Block-Ridge for Props
 *     (Block A Usage/Snap/Volume -> Block B Efficiency/NGS -> Block C Matchup/Trench ->
 *      Block D Environmental/Weather/Rest) with per-block effective-df & BLL deflation.
 *  2. BK-579-Props + BK-580-Props: Inductive & K-Fold Cross-Venn-Abers `[p0, p1]` +
 *     Identity-Anchored Monotone Beta Calibration + Geometric-Odds Pool + Stage-5 Gate.
 *  3. BK-582-Props: Regime-Gated Swap-Antisymmetric Prop Matchup Interactions
 *     (`WR vs CB`, `Edge vs OT x OL Depletion`, `Kicker x Outdoor Wind`, `Short-Week Rest`).
 *  4. BK-584-Props: Bayesian Multilevel Gamma QB Snap-Timing & Silent-Count Volume Modifier.
 *  5. BK-585-Props: Score-Driven Dynamic Bivariate Poisson & EWMA BT for Discrete Count Props.
 *  6. BK-583-Props & BK-586-Props: Continuous Reflected Gaussian `SmoothECE` & `WACI`.
 */

import {
  bk579InductiveAndCrossVennAbersCalibrate,
  bk580FitPredictMonotoneBetaCalibration,
  bk583SmoothKernelEceAndDistanceToCalibration,
  bk586WeightedAdaptiveConformalInterval,
  poolVennAbersAndBetaLogLinearV66,
  type SovereignV66BetaCalibrationResult,
  type SovereignV66SmoothEceResult,
  type SovereignV66VennAbersResult,
  type SovereignV66WaciResult,
} from "./sovereign-v66-venn-abers-beta-fwl-snaptiming.js";

export const SOVEREIGN_V66_PROPS_POLICY = {
  version: "SOVEREIGN_V66_PROPS_ENGINE",
  kernelRange: "BK-579P..BK-586P",
  fwlBlocks: [
    "A_usage_volume",
    "B_efficiency_ngs",
    "C_matchup_trench",
    "D_env_weather_rest",
  ] as const,
  activeKernelsAdded: 8,
  activeKernelsTotal: 607,
  surfaceId: 27,
  strictZeroBookmakerPreStage5: true,
  cleanRoomImplementation: true,
} as const;

export interface RawQuantile50OverResult {
  readonly zQ50: number;
  readonly iqrScale: number;
  readonly pQ50RawOver: number;
}

export interface SovereignV66Props4BlockFwlResult {
  readonly kernelId: "BK-581P";
  readonly intercept: number;
  readonly blockPenaltiesAbcd: readonly [number, number, number, number];
  readonly effectiveDfAbcd: readonly [number, number, number, number];
  readonly effectiveDfTotal: number;
  readonly bllDeflationKappa: number;
  readonly maxCrossBlockCovBeforeFwl: number;
  readonly maxCrossBlockCovAfterFwl: number;
  readonly weightsAbcd: {
    readonly A_usage_volume: readonly number[];
    readonly B_efficiency_ngs: readonly number[];
    readonly C_matchup_trench: readonly number[];
    readonly D_env_weather_rest: readonly number[];
  };
  readonly trainProbs: readonly number[];
  readonly queryProbs: readonly number[];
}

export interface SovereignV66PropsInteractionInput {
  readonly wrSeparationZ?: number;
  readonly cbCoverageGradeZ?: number;
  readonly manCoverageRate?: number;
  readonly edgePrwrZ?: number;
  readonly otPassBlockZ?: number;
  readonly oppOlStartersOut?: number;
  readonly ownDlStartersOut?: number;
  readonly ownKickerSkillZ?: number;
  readonly oppKickerSkillZ?: number;
  readonly windMph?: number;
  readonly isIndoor?: boolean;
  readonly playerRestDays?: number;
  readonly oppRestDays?: number;
  readonly baseSnapShare?: number;
}

export interface SovereignV66PropsInteractionResult {
  readonly ixWrVsCbSeparation: number;
  readonly ixEdgeVsOtPressure: number;
  readonly ixKickerVsWindAntisym: number;
  readonly ixShortWeekSnapCompression: number;
  readonly propRegimeComposite: number;
}

export interface SovereignV66PropsSnapTimingInput {
  readonly baseProjectedSnaps: number;
  readonly qbGammaShapeAlpha?: number;
  readonly motionAtSnapRate?: number;
  readonly isAwayTeam?: boolean;
  readonly isIndoorOrLoudStadium?: boolean;
  readonly crowdDecibels?: number;
  readonly playerRestDays?: number;
  readonly priorLogShapePsi0?: number;
}

export interface SovereignV66PropsSnapTimingResult {
  readonly effectiveGammaAlpha: number;
  readonly invAlphaRelativeVariance: number;
  readonly snapTimingCv: number;
  readonly silentCountCompressionActive: number;
  readonly snapVolumeMultiplier: number;
  readonly adjustedProjectedSnaps: number;
}

export interface SovereignV66PropsBivariateCountInput {
  readonly playerCountHistory: readonly number[];
  readonly oppAllowedCountHistory?: readonly number[];
  readonly line: number;
  readonly snapVolumeMultiplier?: number;
  readonly sharedPaceLambda0?: number;
  readonly gasStep?: number;
  readonly decayPhi?: number;
}

export interface SovereignV66PropsBivariateCountResult {
  readonly lambdaPlayerTotal: number;
  readonly dynamicAttackState: number;
  readonly dynamicOppAllowanceState: number;
  readonly ewmaBtAbility: number;
  readonly pPoissonOver: number;
  readonly pEwmaBtOver: number;
  readonly pBivariateCountOver: number;
}

export interface SovereignV66PropsStage5Decision {
  readonly lean: "OVER" | "UNDER";
  readonly pSideCalibrated: number;
  readonly pSideLowerBound: number;
  readonly epistemicWidth: number;
  readonly edgeVsBreakeven: number;
  readonly calibratedConvictionStr: string;
  readonly sniperStage5Eligible: boolean;
  readonly vetoReasons: readonly string[];
}

export interface SovereignV66PropsCalibrationResult {
  readonly vennAbers: SovereignV66VennAbersResult;
  readonly monotoneBeta: SovereignV66BetaCalibrationResult;
  readonly pOverPooled: readonly number[];
  readonly stage5Decisions: readonly SovereignV66PropsStage5Decision[];
}

export interface SovereignV66PropsBundleSummary {
  readonly version: "SOVEREIGN_V66_PROPS_ENGINE";
  readonly activeKernelsTotal: 607;
  readonly calibration: SovereignV66PropsCalibrationResult;
  readonly interactions: SovereignV66PropsInteractionResult;
  readonly snapTiming: SovereignV66PropsSnapTimingResult;
  readonly bivariateCount: SovereignV66PropsBivariateCountResult;
  readonly smoothEce: SovereignV66SmoothEceResult;
  readonly waci: SovereignV66WaciResult;
}

function clipProb(p: number, eps = 1e-6): number {
  return Math.min(1 - eps, Math.max(eps, p));
}

function roundTo(val: number, digits: number): number {
  const f = 10 ** digits;
  return Math.round(val * f) / f;
}

function sigmoid(x: number): number {
  const xc = Math.max(-30, Math.min(30, x));
  if (xc >= 0) {
    const z = Math.exp(-xc);
    return 1 / (1 + z);
  }
  const z = Math.exp(xc);
  return z / (1 + z);
}

function logit(p: number): number {
  const pc = clipProb(p, 1e-6);
  return Math.log(pc / (1 - pc));
}

function erfExact(x: number): number {
  if (x === 0) return 0;
  const sign = x < 0 ? -1 : 1;
  const ax = Math.abs(x);
  if (ax >= 6.0) return sign;
  const x2 = ax * ax;
  let term = ax;
  let sum = ax;
  for (let k = 0; k < 75; k++) {
    term *= (2.0 * x2) / (2 * k + 3);
    sum += term;
    if (term < 1e-16 * sum) break;
  }
  const val = (2.0 / Math.sqrt(Math.PI)) * Math.exp(-x2) * sum;
  return sign * Math.min(1.0, val);
}

export function rawQuantile50GaussianOverProb(
  q25: number,
  q50: number,
  q75: number,
  line: number,
): RawQuantile50OverResult {
  const q25f = Number(q25);
  const q50f = Math.max(q25f, Number(q50));
  const q75f = Math.max(q50f + 0.25, Number(q75));
  const lnf = Number(line);
  const halfIqr = q50f >= lnf ? q75f - q50f : q50f - q25f;
  const iqrScale = Math.max(0.75, halfIqr / 0.67448975);
  const zQ50 = (q50f - lnf) / iqrScale;
  const pOver = clipProb(0.5 * (1.0 + erfExact(zQ50 / Math.sqrt(2.0))), 0.02);
  return {
    zQ50: roundTo(zQ50, 8),
    iqrScale: roundTo(iqrScale, 8),
    pQ50RawOver: roundTo(pOver, 8),
  };
}

function solveLinearMultiRhs(A: number[][], B: number[][]): number[][] {
  const d = A.length;
  const m = B[0]?.length ?? 0;
  if (d === 0 || m === 0) return [];
  const M: number[][] = A.map((row, r) => [...row, ...(B[r] ?? [])]);
  const totalCols = d + m;

  for (let col = 0; col < d; col++) {
    let piv = col;
    for (let r = col + 1; r < d; r++) {
      if (Math.abs(M[r]?.[col] ?? 0) > Math.abs(M[piv]?.[col] ?? 0)) piv = r;
    }
    const rowCol = M[col] ?? [];
    const rowPiv = M[piv] ?? [];
    M[col] = rowPiv;
    M[piv] = rowCol;

    const pivRow = M[col]!;
    const rawDiag = pivRow[col] ?? 0;
    const diag = Math.abs(rawDiag) < 1e-12 ? 1e-12 : rawDiag;
    for (let c = col; c < totalCols; c++) pivRow[c] = (pivRow[c] ?? 0) / diag;
    for (let r = 0; r < d; r++) {
      if (r === col) continue;
      const curRow = M[r];
      if (!curRow) continue;
      const factor = curRow[col] ?? 0;
      for (let c = col; c < totalCols; c++) {
        curRow[c] = (curRow[c] ?? 0) - factor * (pivRow[c] ?? 0);
      }
    }
  }
  return M.map((row) => row.slice(d, totalCols));
}

function jacobiSymmetricEigenvalues(S: number[][]): number[] {
  const d = S.length;
  if (d === 0) return [];
  if (d === 1) return [S[0]?.[0] ?? 0];
  const A: number[][] = S.map((r) => [...r]);
  for (let sweep = 0; sweep < 60; sweep++) {
    let maxOff = 0;
    for (let p = 0; p < d; p++) {
      for (let q = p + 1; q < d; q++) {
        maxOff = Math.max(maxOff, Math.abs(A[p]?.[q] ?? 0));
      }
    }
    if (maxOff < 1e-12) break;
    for (let p = 0; p < d; p++) {
      const rowP = A[p]!;
      for (let q = p + 1; q < d; q++) {
        const rowQ = A[q]!;
        const apq = rowP[q] ?? 0;
        if (Math.abs(apq) < 1e-14) continue;
        const app = rowP[p] ?? 0;
        const aqq = rowQ[q] ?? 0;
        const diff = aqq - app;
        let t: number;
        if (Math.abs(apq) < 1e-15 * Math.abs(diff)) {
          t = apq / diff;
        } else {
          const tau = diff / (2.0 * apq);
          t = tau >= 0 ? 1.0 / (tau + Math.sqrt(1.0 + tau * tau)) : -1.0 / (-tau + Math.sqrt(1.0 + tau * tau));
        }
        const c = 1.0 / Math.sqrt(1.0 + t * t);
        const s = t * c;
        rowP[p] = app - t * apq;
        rowQ[q] = aqq + t * apq;
        rowP[q] = 0.0;
        rowQ[p] = 0.0;
        for (let r = 0; r < d; r++) {
          if (r === p || r === q) continue;
          const rowR = A[r]!;
          const arp = rowR[p] ?? 0;
          const arq = rowR[q] ?? 0;
          const nrp = c * arp - s * arq;
          const nrq = s * arp + c * arq;
          rowR[p] = nrp;
          rowP[r] = nrp;
          rowR[q] = nrq;
          rowQ[r] = nrq;
        }
      }
    }
  }
  return A.map((r, i) => r[i] ?? 0).sort((a, b) => a - b);
}

function fitSingleBlockLogisticWithOffset(
  ZBlock: number[][],
  yBin: number[],
  offset: number[],
  lam: number,
  fitIntercept: boolean,
  maxIter = 160,
): { b0: number; w: number[] } {
  const n = ZBlock.length;
  const d = ZBlock[0]?.length ?? 0;
  const yMean = yBin.reduce((a, b) => a + b, 0) / Math.max(1, n);
  const b0Init = fitIntercept ? logit(Math.min(0.9, Math.max(0.1, yMean))) : 0.0;
  if (d === 0) return { b0: b0Init, w: [] };

  let w = new Array<number>(d).fill(0.0);
  let b0 = b0Init;
  const lamEff = Math.max(0.25, lam);
  const lr = Math.min(0.25, 2.2 / (lamEff / Math.max(1, n) + 2.2));

  for (let it = 0; it < maxIter; it++) {
    const gradW = w.map((wj) => lamEff * wj);
    let sumErr = 0.0;
    for (let i = 0; i < n; i++) {
      const zRow = ZBlock[i]!;
      let dot = 0.0;
      for (let j = 0; j < d; j++) dot += (zRow[j] ?? 0) * (w[j] ?? 0);
      const eta = Math.max(-25.0, Math.min(25.0, (offset[i] ?? 0) + b0 + dot));
      const p = sigmoid(eta);
      const err = p - (yBin[i] ?? 0);
      sumErr += err;
      for (let j = 0; j < d; j++) gradW[j] = (gradW[j] ?? 0) + (zRow[j] ?? 0) * err;
    }
    const wNext = w.map((wj, j) => wj - lr * ((gradW[j] ?? 0) / Math.max(1, n)));
    const b0Next = fitIntercept ? b0 - lr * (sumErr / Math.max(1, n)) : 0.0;
    let maxStep = 0.0;
    for (let j = 0; j < d; j++) maxStep = Math.max(maxStep, Math.abs((wNext[j] ?? 0) - (w[j] ?? 0)));
    if (maxStep + Math.abs(b0Next - b0) < 1e-9) {
      w = wNext;
      b0 = b0Next;
      break;
    }
    w = wNext;
    b0 = b0Next;
  }
  return { b0, w };
}

export function bk581PropsFitPredict4BlockFwlRidge(params: {
  readonly xUsageTrain: readonly (readonly number[])[];
  readonly xEfficiencyTrain: readonly (readonly number[])[];
  readonly xMatchupTrain: readonly (readonly number[])[];
  readonly xEnvTrain: readonly (readonly number[])[];
  readonly yOverTrain: readonly number[];
  readonly xUsageQuery: readonly (readonly number[])[];
  readonly xEfficiencyQuery: readonly (readonly number[])[];
  readonly xMatchupQuery: readonly (readonly number[])[];
  readonly xEnvQuery: readonly (readonly number[])[];
  readonly l2PenaltiesAbcd?: readonly [number, number, number, number];
  readonly fwlRidge?: number;
  readonly bllTau?: number;
}): SovereignV66Props4BlockFwlResult {
  const y = params.yOverTrain.map((v) => (v >= 0.5 ? 1.0 : 0.0));
  const n = y.length;
  if (n < 6) {
    throw new Error("bk581Props requires >= 6 training observations.");
  }
  const nQ = params.xUsageQuery.length;
  const trRaw = [
    params.xUsageTrain,
    params.xEfficiencyTrain,
    params.xMatchupTrain,
    params.xEnvTrain,
  ] as const;
  const qRaw = [
    params.xUsageQuery,
    params.xEfficiencyQuery,
    params.xMatchupQuery,
    params.xEnvQuery,
  ] as const;

  const zTrList: number[][][] = [];
  const zQList: number[][][] = [];
  for (const b of [0, 1, 2, 3] as const) {
    const xbTr = trRaw[b];
    const xbQ = qRaw[b];
    const d = xbTr[0]?.length ?? 0;
    if (xbTr.length !== n || xbQ.length !== nQ || (xbQ[0]?.length ?? 0) !== d) {
      throw new Error("All 4 prop blocks must share row counts and matching feature widths.");
    }
    if (d === 0) {
      zTrList.push(Array.from({ length: n }, () => []));
      zQList.push(Array.from({ length: nQ }, () => []));
      continue;
    }
    const mu = new Array<number>(d).fill(0);
    for (let i = 0; i < n; i++) {
      const row = xbTr[i]!;
      for (let j = 0; j < d; j++) mu[j] = (mu[j] ?? 0) + (row[j] ?? 0) / n;
    }
    const sd = new Array<number>(d).fill(0);
    for (let i = 0; i < n; i++) {
      const row = xbTr[i]!;
      for (let j = 0; j < d; j++) {
        const df = (row[j] ?? 0) - (mu[j] ?? 0);
        sd[j] = (sd[j] ?? 0) + (df * df) / n;
      }
    }
    for (let j = 0; j < d; j++) {
      const sVal = Math.sqrt(sd[j] ?? 0);
      sd[j] = sVal < 1e-8 ? 1.0 : sVal;
    }
    zTrList.push(
      xbTr.map((row) =>
        row.map((v, j) => Math.max(-3.5, Math.min(3.5, (v - (mu[j] ?? 0)) / (sd[j] ?? 1.0)))),
      ),
    );
    zQList.push(
      xbQ.map((row) =>
        row.map((v, j) => Math.max(-3.5, Math.min(3.5, (v - (mu[j] ?? 0)) / (sd[j] ?? 1.0)))),
      ),
    );
  }

  const gam = Math.max(1e-3, params.fwlRidge ?? 1.0);
  const zPerpTr: number[][][] = [zTrList[0]!];
  const zPerpQ: number[][][] = [zQList[0]!];
  let maxCovBefore = 0.0;
  let maxCovAfter = 0.0;

  for (let k = 1; k < 4; k++) {
    const basisTr: number[][] = Array.from({ length: n }, (_, r) => {
      const acc: number[] = [];
      for (const blk of zPerpTr) acc.push(...(blk[r] ?? []));
      return acc;
    });
    const basisQ: number[][] = Array.from({ length: nQ }, (_, r) => {
      const acc: number[] = [];
      for (const blk of zPerpQ) acc.push(...(blk[r] ?? []));
      return acc;
    });
    const zkTr = zTrList[k]!;
    const zkQ = zQList[k]!;
    const dBasis = basisTr[0]?.length ?? 0;
    const dZk = zkTr[0]?.length ?? 0;

    if (dBasis > 0 && dZk > 0) {
      const btZk: number[][] = Array.from({ length: dBasis }, () => new Array<number>(dZk).fill(0));
      for (let i = 0; i < n; i++) {
        const bRow = basisTr[i]!;
        const zRow = zkTr[i]!;
        for (let r = 0; r < dBasis; r++) {
          const br = bRow[r] ?? 0;
          const btRow = btZk[r]!;
          for (let c = 0; c < dZk; c++) {
            btRow[c] = (btRow[c] ?? 0) + br * (zRow[c] ?? 0);
          }
        }
      }
      for (let r = 0; r < dBasis; r++) {
        const btRow = btZk[r]!;
        for (let c = 0; c < dZk; c++) {
          maxCovBefore = Math.max(maxCovBefore, Math.abs(btRow[c] ?? 0) / n);
        }
      }
      const gram: number[][] = Array.from({ length: dBasis }, (_, r) =>
        Array.from({ length: dBasis }, (__, c) => (r === c ? gam : 0)),
      );
      for (let i = 0; i < n; i++) {
        const bRow = basisTr[i]!;
        for (let r = 0; r < dBasis; r++) {
          const br = bRow[r] ?? 0;
          const gRowR = gram[r]!;
          for (let c = r; c < dBasis; c++) {
            const prod = br * (bRow[c] ?? 0);
            gRowR[c] = (gRowR[c] ?? 0) + prod;
            if (r !== c) {
              const gRowC = gram[c]!;
              gRowC[r] = (gRowC[r] ?? 0) + prod;
            }
          }
        }
      }
      const pk = solveLinearMultiRhs(gram, btZk);
      const rkTr = zkTr.map((row, i) => {
        const bRow = basisTr[i]!;
        return row.map((val, c) => {
          let proj = 0.0;
          for (let r = 0; r < dBasis; r++) proj += (bRow[r] ?? 0) * (pk[r]?.[c] ?? 0);
          return val - proj;
        });
      });
      const rkQ = zkQ.map((row, i) => {
        const bRow = basisQ[i]!;
        return row.map((val, c) => {
          let proj = 0.0;
          for (let r = 0; r < dBasis; r++) proj += (bRow[r] ?? 0) * (pk[r]?.[c] ?? 0);
          return val - proj;
        });
      });
      for (let r = 0; r < dBasis; r++) {
        for (let c = 0; c < dZk; c++) {
          let dot = 0.0;
          for (let i = 0; i < n; i++) dot += (basisTr[i]?.[r] ?? 0) * (rkTr[i]?.[c] ?? 0);
          maxCovAfter = Math.max(maxCovAfter, Math.abs(dot) / n);
        }
      }
      zPerpTr.push(rkTr);
      zPerpQ.push(rkQ);
    } else {
      zPerpTr.push(zkTr);
      zPerpQ.push(zkQ);
    }
  }

  const l2Base: readonly [number, number, number, number] =
    params.l2PenaltiesAbcd ?? [12.0, 45.0, 85.0, 140.0];
  const offsetTr = new Array<number>(n).fill(0.0);
  const offsetQ = new Array<number>(nQ).fill(0.0);
  let intercept = 0.0;
  const weightsByBlock: [number[], number[], number[], number[]] = [[], [], [], []];
  const blockLamsUsed: [number, number, number, number] = [0, 0, 0, 0];

  for (const bIdx of [0, 1, 2, 3] as const) {
    const zbTr = zPerpTr[bIdx]!;
    const zbQ = zPerpQ[bIdx]!;
    const dB = zbTr[0]?.length ?? 0;
    const lamB = roundTo(l2Base[bIdx] * Math.sqrt(Math.max(1.0, dB / 3.0)), 6);
    blockLamsUsed[bIdx] = lamB;
    const fit = fitSingleBlockLogisticWithOffset(zbTr, y, offsetTr, lamB, bIdx === 0);
    if (bIdx === 0) {
      intercept = fit.b0;
      for (let i = 0; i < n; i++) offsetTr[i] = (offsetTr[i] ?? 0) + fit.b0;
      for (let i = 0; i < nQ; i++) offsetQ[i] = (offsetQ[i] ?? 0) + fit.b0;
    }
    if (dB > 0) {
      for (let i = 0; i < n; i++) {
        const zRow = zbTr[i]!;
        let dot = 0.0;
        for (let j = 0; j < dB; j++) dot += (zRow[j] ?? 0) * (fit.w[j] ?? 0);
        offsetTr[i] = (offsetTr[i] ?? 0) + dot;
      }
      for (let i = 0; i < nQ; i++) {
        const zRow = zbQ[i]!;
        let dot = 0.0;
        for (let j = 0; j < dB; j++) dot += (zRow[j] ?? 0) * (fit.w[j] ?? 0);
        offsetQ[i] = (offsetQ[i] ?? 0) + dot;
      }
    }
    weightsByBlock[bIdx] = fit.w.map((v) => roundTo(v, 8));
  }

  const vDiag = offsetTr.map((et) => {
    const p = sigmoid(Math.max(-25.0, Math.min(25.0, et)));
    return p * (1.0 - p);
  });
  const dfBlocks: [number, number, number, number] = [0, 0, 0, 0];
  for (const bIdx of [0, 1, 2, 3] as const) {
    const zbTr = zPerpTr[bIdx]!;
    const dB = zbTr[0]?.length ?? 0;
    if (dB === 0) {
      dfBlocks[bIdx] = 0.0;
      continue;
    }
    const hMat: number[][] = Array.from({ length: dB }, () => new Array<number>(dB).fill(0.0));
    for (let i = 0; i < n; i++) {
      const vi = vDiag[i] ?? 0;
      const zRow = zbTr[i]!;
      for (let r = 0; r < dB; r++) {
        const zr = (zRow[r] ?? 0) * vi;
        const hRowR = hMat[r]!;
        for (let c = r; c < dB; c++) {
          const prod = zr * (zRow[c] ?? 0);
          hRowR[c] = (hRowR[c] ?? 0) + prod;
          if (r !== c) {
            const hRowC = hMat[c]!;
            hRowC[r] = (hRowC[r] ?? 0) + prod;
          }
        }
      }
    }
    const eigs = jacobiSymmetricEigenvalues(hMat);
    let dfB = 0.0;
    for (const ev of eigs) {
      const ep = Math.max(0.0, ev);
      dfB += ep / (ep + blockLamsUsed[bIdx]);
    }
    dfBlocks[bIdx] = roundTo(dfB, 6);
  }

  const dfTotal = 1.0 + dfBlocks[0] + dfBlocks[1] + dfBlocks[2] + dfBlocks[3];
  const bllTau = Math.max(0.0, params.bllTau ?? 0.65);
  const kappaBll = 1.0 / Math.sqrt(1.0 + (bllTau * dfTotal) / n);
  const probsTr = offsetTr.map((et) => roundTo(clipProb(sigmoid(kappaBll * et), 1e-5), 8));
  const probsQ = offsetQ.map((et) => roundTo(clipProb(sigmoid(kappaBll * et), 1e-5), 8));

  return {
    kernelId: "BK-581P",
    intercept: roundTo(intercept, 8),
    blockPenaltiesAbcd: [
      blockLamsUsed[0],
      blockLamsUsed[1],
      blockLamsUsed[2],
      blockLamsUsed[3],
    ],
    effectiveDfAbcd: [dfBlocks[0], dfBlocks[1], dfBlocks[2], dfBlocks[3]],
    effectiveDfTotal: roundTo(dfTotal, 6),
    bllDeflationKappa: roundTo(kappaBll, 8),
    maxCrossBlockCovBeforeFwl: roundTo(maxCovBefore, 8),
    maxCrossBlockCovAfterFwl: roundTo(maxCovAfter, 8),
    weightsAbcd: {
      A_usage_volume: weightsByBlock[0],
      B_efficiency_ngs: weightsByBlock[1],
      C_matchup_trench: weightsByBlock[2],
      D_env_weather_rest: weightsByBlock[3],
    },
    trainProbs: probsTr,
    queryProbs: probsQ,
  };
}

export function bk582PropsSwapAntisymmetricInteractions(
  input: SovereignV66PropsInteractionInput,
): SovereignV66PropsInteractionResult {
  const manR = Math.max(0.0, Math.min(1.0, input.manCoverageRate ?? 0.3));
  const wrZ = input.wrSeparationZ ?? 0.0;
  const cbZ = input.cbCoverageGradeZ ?? 0.0;
  const ixWrCb = (wrZ - cbZ) * (1.0 + 0.3 * manR);

  const oppOlOut = Math.trunc(input.oppOlStartersOut ?? 0);
  const ownDlOut = Math.trunc(input.ownDlStartersOut ?? 0);
  const totTrenchOut = Math.max(0, oppOlOut) + Math.max(0, ownDlOut);
  const depletionAmp = 1.0 + 0.35 * totTrenchOut;
  const trenchCountDiff = oppOlOut - ownDlOut;
  const ixEdgeOt =
    depletionAmp * ((input.edgePrwrZ ?? 0.0) - (input.otPassBlockZ ?? 0.0)) +
    0.12 * trenchCountDiff;

  const isIndoor = input.isIndoor ?? true;
  const windEff = isIndoor ? 0.0 : Math.max(0.0, (input.windMph ?? 0.0) - 10.0);
  const windGate = Math.tanh(windEff / 8.0);
  const ixKickWind =
    windGate * ((input.ownKickerSkillZ ?? 0.0) - (input.oppKickerSkillZ ?? 0.0));

  const ownFatigue = Math.log1p(Math.exp(6.0 - (input.playerRestDays ?? 7.0)));
  const oppFatigue = Math.log1p(Math.exp(6.0 - (input.oppRestDays ?? 7.0)));
  const snapS = Math.max(0.05, Math.min(1.0, input.baseSnapShare ?? 0.65));
  const ixRestSnap = (oppFatigue - ownFatigue) * (0.35 + 0.65 * snapS);

  const composite =
    0.35 * ixWrCb + 0.3 * ixEdgeOt + 0.15 * ixKickWind + 0.2 * ixRestSnap;
  return {
    ixWrVsCbSeparation: roundTo(ixWrCb, 8),
    ixEdgeVsOtPressure: roundTo(ixEdgeOt, 8),
    ixKickerVsWindAntisym: roundTo(ixKickWind, 8),
    ixShortWeekSnapCompression: roundTo(ixRestSnap, 8),
    propRegimeComposite: roundTo(composite, 8),
  };
}

export function bk584PropsSnapTimingVolumeModifier(
  input: SovereignV66PropsSnapTimingInput,
): SovereignV66PropsSnapTimingResult {
  const alphaRaw = Math.max(0.6, Math.min(25.0, input.qbGammaShapeAlpha ?? 5.2));
  const alpha0 = Math.exp(input.priorLogShapePsi0 ?? 1.65);

  const isAway = input.isAwayTeam ?? false;
  const isLoud = input.isIndoorOrLoudStadium ?? false;
  const dB = input.crowdDecibels ?? 92.0;
  const silentActive = isAway && (isLoud || dB >= 95.0);
  const crowdExcess = silentActive ? Math.max(0.0, dB - 88.0) / 20.0 : 0.0;
  const alphaEff = alphaRaw * Math.exp(0.35 * crowdExcess);

  const invAlphaVar = 1.0 / alphaEff;
  const invAlpha0 = 1.0 / alpha0;
  const cvEff = Math.sqrt(invAlphaVar);
  const cv0 = Math.sqrt(invAlpha0);

  const motR = Math.max(0.0, Math.min(0.85, input.motionAtSnapRate ?? 0.28));
  const timingDriveDelta = 0.14 * (cvEff - cv0) * (0.4 + 0.6 * motR) - 0.055 * crowdExcess;
  const shortWeekExcess = Math.max(0.0, 6.5 - (input.playerRestDays ?? 7.0));
  const restSnapTax = -0.015 * Math.min(3.5, shortWeekExcess);

  const volumeMult = Math.max(
    0.82,
    Math.min(1.14, 1.0 + timingDriveDelta + restSnapTax),
  );
  const adjSnaps = Math.max(0.0, input.baseProjectedSnaps * volumeMult);

  return {
    effectiveGammaAlpha: roundTo(alphaEff, 6),
    invAlphaRelativeVariance: roundTo(invAlphaVar, 6),
    snapTimingCv: roundTo(cvEff, 6),
    silentCountCompressionActive: silentActive ? 1.0 : 0.0,
    snapVolumeMultiplier: roundTo(volumeMult, 8),
    adjustedProjectedSnaps: roundTo(adjSnaps, 6),
  };
}

function poissonSurvivalGtLine(lam: number, line: number): number {
  const lamC = Math.max(0.02, Math.min(45.0, lam));
  const kMax = Math.floor(line + 1e-9);
  if (kMax < 0) return 1.0;
  let term = Math.exp(-lamC);
  let cdf = term;
  for (let k = 1; k <= kMax; k++) {
    term *= lamC / k;
    cdf += term;
    if (cdf >= 1.0 - 1e-12) {
      cdf = 1.0;
      break;
    }
  }
  return clipProb(1.0 - cdf, 1e-5);
}

export function bk585PropsDynamicBivariatePoissonAndEwmaBt(
  input: SovereignV66PropsBivariateCountInput,
): SovereignV66PropsBivariateCountResult {
  const pHist = input.playerCountHistory.map((v) => Math.max(0.0, Number(v)));
  const oHist = (input.oppAllowedCountHistory ?? []).map((v) => Math.max(0.0, Number(v)));
  if (pHist.length === 0) {
    throw new Error("bk585Props requires at least 1 prior player count observation.");
  }

  const priorMean = Math.max(0.15, pHist.reduce((a, b) => a + b, 0) / pHist.length);
  const oppPrior =
    oHist.length > 0
      ? Math.max(0.15, oHist.reduce((a, b) => a + b, 0) / oHist.length)
      : priorMean;
  const lam0 = Math.max(0.0, Math.min(0.5 * priorMean, input.sharedPaceLambda0 ?? 0.25));
  const omegaP = Math.log(Math.max(0.08, priorMean - lam0));
  const omegaO = Math.log(Math.max(0.08, oppPrior - lam0));

  const kappa = Math.max(0.02, Math.min(0.35, input.gasStep ?? 0.14));
  const phi = Math.max(0.7, Math.min(0.99, input.decayPhi ?? 0.9));
  const lnF = Number(input.line);

  let aPlayer = 0.0;
  let btBeatLine = 0.0;
  for (const yt of pHist) {
    aPlayer *= phi;
    btBeatLine *= phi;
    const lamT = Math.exp(Math.max(-3.0, Math.min(3.8, omegaP + aPlayer))) + lam0;
    const innov = (yt - lamT) / Math.sqrt(Math.max(0.25, lamT));
    aPlayer += kappa * innov;
    const yBeat = yt > lnF ? 1.0 : Math.abs(yt - lnF) <= 1e-9 ? 0.5 : 0.0;
    const pBt = sigmoid(btBeatLine);
    btBeatLine += 1.6 * kappa * (yBeat - pBt);
  }

  let dOppAllow = 0.0;
  for (const yot of oHist) {
    dOppAllow *= phi;
    const lamOt = Math.exp(Math.max(-3.0, Math.min(3.8, omegaO + dOppAllow))) + lam0;
    const innovO = (yot - lamOt) / Math.sqrt(Math.max(0.25, lamOt));
    dOppAllow += 0.65 * kappa * innovO;
  }

  const volM = Math.max(0.75, Math.min(1.25, input.snapVolumeMultiplier ?? 1.0));
  const lamIndep =
    Math.exp(Math.max(-3.0, Math.min(3.8, omegaP + aPlayer + 0.35 * dOppAllow))) * volM;
  const lamTotal = Math.max(0.03, lamIndep + lam0 * volM);

  const pPoisOver = poissonSurvivalGtLine(lamTotal, lnF);
  const pEwmaBt = clipProb(sigmoid(btBeatLine + 0.25 * dOppAllow), 1e-5);
  const pBlend = clipProb(
    sigmoid(0.72 * logit(pPoisOver) + 0.28 * logit(pEwmaBt)),
    1e-5,
  );

  return {
    lambdaPlayerTotal: roundTo(lamTotal, 8),
    dynamicAttackState: roundTo(aPlayer, 8),
    dynamicOppAllowanceState: roundTo(dOppAllow, 8),
    ewmaBtAbility: roundTo(btBeatLine, 8),
    pPoissonOver: roundTo(pPoisOver, 8),
    pEwmaBtOver: roundTo(pEwmaBt, 8),
    pBivariateCountOver: roundTo(pBlend, 8),
  };
}

export function calibrateV66PropProjection(params: {
  readonly calRawProbs: readonly number[];
  readonly calOverLabels: readonly number[];
  readonly queryRawProbs: readonly number[];
  readonly calFoldWeeks?: readonly number[];
  readonly l2BetaIdentityAnchor?: number;
  readonly cvapPoolWeight?: number;
  readonly marketImpliedBreakeven?: number;
  readonly isQuestionable?: boolean;
  readonly isSurgingRoleTakeover?: boolean;
}): SovereignV66PropsCalibrationResult {
  const vaRes = bk579InductiveAndCrossVennAbersCalibrate(
    params.calRawProbs,
    params.calOverLabels,
    params.queryRawProbs,
    params.calFoldWeeks,
    1.0,
  );
  const betaRes = bk580FitPredictMonotoneBetaCalibration(
    params.calRawProbs,
    params.calOverLabels,
    params.queryRawProbs,
    params.l2BetaIdentityAnchor ?? 3.0,
  );
  const pooledOver = poolVennAbersAndBetaLogLinearV66(
    vaRes.pCalibrated,
    betaRes.pCalibrated,
    params.cvapPoolWeight ?? 0.45,
  );

  const be = clipProb(params.marketImpliedBreakeven ?? 0.5238, 0.05);
  const isQ = params.isQuestionable ?? false;
  const isSurge = params.isSurgingRoleTakeover ?? false;

  const decisions: SovereignV66PropsStage5Decision[] = pooledOver.map((pOv, idx) => {
    const p0Ov = vaRes.p0Lower[idx] ?? pOv;
    const p1Ov = vaRes.p1Upper[idx] ?? pOv;
    const width = vaRes.epistemicIntervalWidth[idx] ?? 0;
    const lean: "OVER" | "UNDER" = pOv >= 0.5 ? "OVER" : "UNDER";
    const pSide = lean === "OVER" ? pOv : roundTo(1.0 - pOv, 8);
    const pSideLower =
      lean === "OVER" ? p0Ov : roundTo(Math.max(1e-5, 1.0 - p1Ov), 8);

    const edge = pSide - be;
    const vetoReasons: string[] = [];
    if (edge < 0.035) vetoReasons.push("EDGE_BELOW_3P5_PCT_FLOOR");
    if (edge > 0.12) vetoReasons.push("OVER_12PCT_MODEL_DIVERGENCE_QUARANTINE");
    if (width > 0.28) vetoReasons.push("EXCESS_VENN_ABERS_EPISTEMIC_WIDTH");
    if (pSideLower < be - 0.025) vetoReasons.push("LOWER_MULTIPROBABILITY_BELOW_SAFETY_FLOOR");
    if (isQ && lean === "OVER") vetoReasons.push("QUESTIONABLE_INJURY_DECOY_OVER_VETO");
    if (isSurge && lean === "UNDER") vetoReasons.push("SURGING_L3_ROLE_TAKEOVER_UNDER_VETO");

    const eligible = vetoReasons.length === 0;
    const convInt = Math.min(
      78,
      Math.max(50, Math.round(50.0 + Math.max(0.0, Math.min(0.12, edge)) * 210.0)),
    );
    return {
      lean,
      pSideCalibrated: roundTo(pSide, 8),
      pSideLowerBound: roundTo(pSideLower, 8),
      epistemicWidth: roundTo(width, 8),
      edgeVsBreakeven: roundTo(edge, 8),
      calibratedConvictionStr: `${convInt}/100`,
      sniperStage5Eligible: eligible,
      vetoReasons,
    };
  });

  return {
    vennAbers: vaRes,
    monotoneBeta: betaRes,
    pOverPooled: pooledOver,
    stage5Decisions: decisions,
  };
}

export function evaluateSovereignV66PropsBundle(params: {
  readonly calRawProbs: readonly number[];
  readonly calOverLabels: readonly number[];
  readonly queryRawProbs: readonly number[];
  readonly calFoldWeeks?: readonly number[];
  readonly interactionInput: SovereignV66PropsInteractionInput;
  readonly snapTimingInput: SovereignV66PropsSnapTimingInput;
  readonly bivariateCountInput: SovereignV66PropsBivariateCountInput;
  readonly pastResiduals?: readonly number[];
  readonly pointPrediction?: number;
}): SovereignV66PropsBundleSummary {
  const calibration = calibrateV66PropProjection({
    calRawProbs: params.calRawProbs,
    calOverLabels: params.calOverLabels,
    queryRawProbs: params.queryRawProbs,
    calFoldWeeks: params.calFoldWeeks,
  });
  const interactions = bk582PropsSwapAntisymmetricInteractions(params.interactionInput);
  const snapTiming = bk584PropsSnapTimingVolumeModifier(params.snapTimingInput);
  const bivariateCount = bk585PropsDynamicBivariatePoissonAndEwmaBt(
    params.bivariateCountInput,
  );
  const smoothEce = bk583SmoothKernelEceAndDistanceToCalibration(
    params.calRawProbs,
    params.calOverLabels,
  );
  const waci = bk586WeightedAdaptiveConformalInterval(
    params.pastResiduals ?? [6.0, 11.5, 18.0, 9.5, 14.0, 21.0],
    params.pointPrediction ?? 54.5,
    0.2,
  );
  return {
    version: "SOVEREIGN_V66_PROPS_ENGINE",
    activeKernelsTotal: 607,
    calibration,
    interactions,
    snapTiming,
    bivariateCount,
    smoothEce,
    waci,
  };
}
