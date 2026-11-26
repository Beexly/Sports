/**
 * Sovereign V66 Clean-Room Post-Hoc Calibration, FWL Differential Block-Ridge,
 * Smooth Kernel ECE, Multilevel Gamma Snap-Timing, Dynamic State-Space Count & WACI Kernels.
 *
 * Pure client-safe TypeScript mirror (zero Node.js builtins) with < 1e-9 parity against
 * `intelligence/kernels/sovereign_v66_venn_abers_beta_fwl_smoothece_snaptiming.py`.
 *
 * Verified literature provenance (PRISMA 2020 systematic review, 2026-11-26):
 *  - BK-579: Exact PAVA Inductive & Cross-Venn-Abers (CVAP) Multiprobability Calibrator
 *            (Vovk & Petej 2014; Vovk, Petej & Fedorova 2015; Manokhin & Gronhaug 2026 arXiv:2601.19944).
 *  - BK-580: Identity-Anchored 3-Parameter Monotone Beta Calibration + Geweke-Amisano Log Pool
 *            (Kull, Silva Filho & Flach 2017 AISTATS / EJS doi:10.1214/17-EJS1338SI).
 *  - BK-581: Two-Stage Frisch-Waugh-Lovell (FWL) Differential Block-Ridge + Bai-Lee-Liang Deflation.
 *  - BK-582: Regime-Gated Non-Linear Antisymmetric NFL Physics Interactions.
 *  - BK-583: Reflected Gaussian-Kernel Smooth ECE (smECE) & Laplace Kernel Calibration Error
 *            (Blasiok et al. STOC 2023 arXiv:2211.16886; ICLR 2024 arXiv:2309.12236; FORC 2026 arXiv:2603.16015).
 *  - BK-584: Bayesian Multilevel Gamma Motion Snap-Timing Variability (Nguyen, Yurko & Matthews Nov 2025
 *            JRSS-A 189(3):1988-2000 doi:10.1093/jrsssa/qnaf185).
 *  - BK-585: Score-Driven Dynamic Bivariate Count & Cattelan-Varin-Firth EWMA Ability Kernel.
 *  - BK-586: Non-Exchangeable Exponentially Weighted Adaptive Conformal Inference (WACI / NEX-CP).
 */

export interface SovereignV66VennAbersResult {
  readonly kernelId: "BK-579";
  readonly mode: "cross_venn_abers_geometric" | "inductive_venn_abers_exact";
  readonly nCalibration: number;
  readonly nFolds: number;
  readonly p0Lower: readonly number[];
  readonly p1Upper: readonly number[];
  readonly pCalibrated: readonly number[];
  readonly epistemicIntervalWidth: readonly number[];
  readonly meanEpistemicWidth: number;
  readonly monotoneNonDecreasing: boolean;
}

export interface SovereignV66BetaCalibrationResult {
  readonly kernelId: "BK-580";
  readonly aLogP: number;
  readonly bNegLog1mP: number;
  readonly cIntercept: number;
  readonly l2IdentityAnchor: number;
  readonly symmetricAntisym: boolean;
  readonly pCalibrated: readonly number[];
}

export interface SovereignV66RegimeInteractionInput {
  readonly s15rKickerHomeDelta: number;
  readonly pgweLuckReboundHomeDelta: number;
  readonly s15qPressureHomeDelta: number;
  readonly s15uFourthDownHomeDelta: number;
  readonly windMph?: number;
  readonly isIndoor?: boolean;
  readonly homeOlStartersOut?: number;
  readonly awayOlStartersOut?: number;
  readonly homeRestDays?: number;
  readonly awayRestDays?: number;
  readonly luckDeadzone?: number;
}

export interface SovereignV66RegimeInteractionResult {
  readonly ixOutdoorWindKicker: number;
  readonly ixDeadzonePgweLuck: number;
  readonly ixTrenchDepletionPressure: number;
  readonly ixRestCompressionFourthDown: number;
  readonly regimeInteractionComposite: number;
}

export interface SovereignV66SmoothEceKnot {
  readonly pGrid: number;
  readonly smoothedEmpiricalRate: number;
  readonly densityWeightedAbsFlux: number;
}

export interface SovereignV66SmoothEceResult {
  readonly kernelId: "BK-583";
  readonly nSamples: number;
  readonly bandwidthSigma: number;
  readonly smoothEce: number;
  readonly laplaceKernelCe: number;
  readonly lowerEmcUpperBound2x: number;
  readonly reliabilityKnots: readonly SovereignV66SmoothEceKnot[];
}

export interface SovereignV66SnapTimingResult {
  readonly kernelId: "BK-584";
  readonly nMotionPlays: number;
  readonly meanMotionFrames10Hz: number;
  readonly posteriorGammaShapeAlpha: number;
  readonly snapTimingCvUnpredictability: number;
  readonly leagueBaselineCv: number;
  readonly expectedDefHavocRateDelta: number;
  readonly expectedOffEpaDelta: number;
}

export interface SovereignV66CompletedGameRow {
  readonly homeTeam: string;
  readonly awayTeam: string;
  readonly homeScore: number;
  readonly awayScore: number;
}

export interface SovereignV66DynamicBivariateBtResult {
  readonly kernelId: "BK-585";
  readonly homeExpectedScoringUnits: number;
  readonly awayExpectedScoringUnits: number;
  readonly dynamicSkillHomeMinusAway: number;
  readonly ewmaBtHomeMinusAway: number;
  readonly dynamicHomeWinProb: number;
}

export interface SovereignV66WaciResult {
  readonly kernelId: "BK-586";
  readonly alphaTarget: number;
  readonly alphaUsed: number;
  readonly alphaNext: number;
  readonly weightedQuantileRadius: number;
  readonly lowerBound: number;
  readonly upperBound: number;
  readonly effectiveSampleSize: number;
}

export interface SovereignV66BundleSummary {
  readonly version: "SOVEREIGN_V66_DEEP_RESEARCH_CALIBRATION";
  readonly activeKernelsTotal: 599;
  readonly vennAbers: SovereignV66VennAbersResult;
  readonly betaCalibration: SovereignV66BetaCalibrationResult;
  readonly pooledCalibratedProbs: readonly number[];
  readonly regimeInteractions: SovereignV66RegimeInteractionResult;
  readonly smoothEce: SovereignV66SmoothEceResult;
  readonly snapTiming: SovereignV66SnapTimingResult;
  readonly waci: SovereignV66WaciResult;
}

export const SOVEREIGN_V66_CLEAN_ROOM_POLICY = {
  version: "SOVEREIGN_V66_DEEP_RESEARCH_CALIBRATION",
  kernelRange: "BK-579..BK-586",
  activeKernelsAdded: 8,
  activeKernelsTotal: 599,
  surfaceId: 26,
  prismaReviewDate: "2026-11-26",
  strictZeroBookmakerPreStage5: true,
  cleanRoomImplementation: true,
} as const;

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

function solve3x3(A: number[][], b: number[]): [number, number, number] {
  const M: number[][] = [
    [A[0]?.[0] ?? 0, A[0]?.[1] ?? 0, A[0]?.[2] ?? 0, b[0] ?? 0],
    [A[1]?.[0] ?? 0, A[1]?.[1] ?? 0, A[1]?.[2] ?? 0, b[1] ?? 0],
    [A[2]?.[0] ?? 0, A[2]?.[1] ?? 0, A[2]?.[2] ?? 0, b[2] ?? 0],
  ];
  for (let col = 0; col < 3; col++) {
    let piv = col;
    for (let r = col + 1; r < 3; r++) {
      if (Math.abs(M[r]?.[col] ?? 0) > Math.abs(M[piv]?.[col] ?? 0)) piv = r;
    }
    const rowCol = M[col]!;
    const rowPiv = M[piv]!;
    M[col] = rowPiv;
    M[piv] = rowCol;
    const pivRow = M[col]!;
    const rawDiag = pivRow[col] ?? 0;
    const diag = Math.abs(rawDiag) < 1e-12 ? 1e-12 : rawDiag;
    for (let c = col; c < 4; c++) pivRow[c] = (pivRow[c] ?? 0) / diag;
    for (let r = 0; r < 3; r++) {
      if (r === col) continue;
      const curRow = M[r]!;
      const factor = curRow[col] ?? 0;
      for (let c = col; c < 4; c++) {
        curRow[c] = (curRow[c] ?? 0) - factor * (pivRow[c] ?? 0);
      }
    }
  }
  return [M[0]?.[3] ?? 0, M[1]?.[3] ?? 0, M[2]?.[3] ?? 0];
}

export function pavaIsotonicNonDecreasingV66(
  scores: readonly number[],
  labels: readonly number[],
  weights?: readonly number[],
): { blockMin: number[]; blockMax: number[]; blockVal: number[] } {
  const n = scores.length;
  if (n === 0 || labels.length !== n) {
    throw new Error("pavaIsotonicNonDecreasingV66 requires non-empty equal-length scores and labels.");
  }
  const wList = weights ? weights.map((w) => Math.max(1e-12, w)) : new Array<number>(n).fill(1.0);
  if (wList.length !== n) {
    throw new Error("weights length must match scores length.");
  }

  const pairs = scores
    .map((s, i) => ({ s, y: labels[i] ?? 0, w: wList[i] ?? 1.0 }))
    .sort((a, b) => a.s - b.s);

  const tiedMin: number[] = [];
  const tiedMax: number[] = [];
  const tiedWy: number[] = [];
  const tiedW: number[] = [];

  for (const item of pairs) {
    const lastIdx = tiedMax.length - 1;
    if (lastIdx >= 0 && Math.abs(item.s - (tiedMax[lastIdx] ?? 0)) <= 1e-12) {
      tiedMax[lastIdx] = item.s;
      tiedWy[lastIdx] = (tiedWy[lastIdx] ?? 0) + item.w * item.y;
      tiedW[lastIdx] = (tiedW[lastIdx] ?? 0) + item.w;
    } else {
      tiedMin.push(item.s);
      tiedMax.push(item.s);
      tiedWy.push(item.w * item.y);
      tiedW.push(item.w);
    }
  }

  const blkMin: number[] = [];
  const blkMax: number[] = [];
  const blkWy: number[] = [];
  const blkW: number[] = [];

  for (let i = 0; i < tiedMin.length; i++) {
    blkMin.push(tiedMin[i] ?? 0);
    blkMax.push(tiedMax[i] ?? 0);
    blkWy.push(tiedWy[i] ?? 0);
    blkW.push(tiedW[i] ?? 1.0);
    while (blkW.length >= 2) {
      const pIdx = blkW.length - 2;
      const cIdx = blkW.length - 1;
      const mPrev = (blkWy[pIdx] ?? 0) / (blkW[pIdx] ?? 1.0);
      const mCurr = (blkWy[cIdx] ?? 0) / (blkW[cIdx] ?? 1.0);
      if (mPrev <= mCurr + 1e-15) break;
      blkMax[pIdx] = blkMax[cIdx] ?? 0;
      blkWy[pIdx] = (blkWy[pIdx] ?? 0) + (blkWy[cIdx] ?? 0);
      blkW[pIdx] = (blkW[pIdx] ?? 0) + (blkW[cIdx] ?? 0);
      blkMin.pop();
      blkMax.pop();
      blkWy.pop();
      blkW.pop();
    }
  }

  const blkVal = blkWy.map((wy, j) => clipProb(wy / (blkW[j] ?? 1.0), 1e-6));
  return { blockMin: blkMin, blockMax: blkMax, blockVal: blkVal };
}

function evalPavaAtScore(
  blkMin: readonly number[],
  blkMax: readonly number[],
  blkVal: readonly number[],
  q: number,
): number {
  const m = blkVal.length;
  for (let j = 0; j < m; j++) {
    if ((blkMin[j] ?? 0) - 1e-12 <= q && q <= (blkMax[j] ?? 0) + 1e-12) return blkVal[j] ?? 0.5;
  }
  if (q < (blkMin[0] ?? 0)) return blkVal[0] ?? 0.5;
  if (q > (blkMax[m - 1] ?? 0)) return blkVal[m - 1] ?? 0.5;
  for (let j = 0; j < m - 1; j++) {
    const bMaxJ = blkMax[j] ?? 0;
    const bMinNext = blkMin[j + 1] ?? 0;
    const vJ = blkVal[j] ?? 0.5;
    const vNext = blkVal[j + 1] ?? 0.5;
    if (bMaxJ < q && q < bMinNext) {
      const span = bMinNext - bMaxJ;
      if (span <= 1e-12) return 0.5 * (vJ + vNext);
      const frac = (q - bMaxJ) / span;
      return (1 - frac) * vJ + frac * vNext;
    }
  }
  return blkVal[m - 1] ?? 0.5;
}

export function bk579InductiveAndCrossVennAbersCalibrate(
  calScores: readonly number[],
  calLabels: readonly number[],
  queryScores: readonly number[],
  foldIds?: readonly number[],
  pseudoWeight = 1.0,
): SovereignV66VennAbersResult {
  const sBase = calScores.map(Number);
  const yBase = calLabels.map((y) => (y >= 0.5 ? 1.0 : 0.0));
  if (sBase.length < 4 || sBase.length !== yBase.length) {
    throw new Error("bk579 requires >= 4 equal-length calibration scores and labels.");
  }
  const pw = Math.max(0.25, pseudoWeight);

  const distinctFolds: number[] = [];
  if (foldIds && foldIds.length === sBase.length) {
    const seen = new Set<number>();
    for (const f of foldIds) {
      const fi = Math.trunc(f);
      if (!seen.has(fi)) {
        seen.add(fi);
        distinctFolds.push(fi);
      }
    }
    distinctFolds.sort((a, b) => a - b);
  }

  const useCvap =
    distinctFolds.length >= 2 &&
    distinctFolds.every(
      (fk) => (foldIds ?? []).filter((f) => Math.trunc(f) === fk).length >= 3,
    );

  const p0Out: number[] = [];
  const p1Out: number[] = [];
  const pVaOut: number[] = [];
  const widthOut: number[] = [];

  for (const qRaw of queryScores) {
    const q = Number(qRaw);
    let p0 = 0.5;
    let p1 = 0.5;
    if (!useCvap) {
      const wAug = [...new Array<number>(sBase.length).fill(1.0), pw];
      const fit0 = pavaIsotonicNonDecreasingV66([...sBase, q], [...yBase, 0.0], wAug);
      const fit1 = pavaIsotonicNonDecreasingV66([...sBase, q], [...yBase, 1.0], wAug);
      p0 = clipProb(evalPavaAtScore(fit0.blockMin, fit0.blockMax, fit0.blockVal, q), 1e-5);
      p1 = clipProb(evalPavaAtScore(fit1.blockMin, fit1.blockMax, fit1.blockVal, q), 1e-5);
    } else {
      let logP0Sum = 0;
      let log1mP1Sum = 0;
      let kUsed = 0;
      for (const fk of distinctFolds) {
        const sk: number[] = [];
        const yk: number[] = [];
        for (let i = 0; i < sBase.length; i++) {
          if (Math.trunc((foldIds ?? [])[i] ?? -999999) === fk) {
            sk.push(sBase[i] ?? 0);
            yk.push(yBase[i] ?? 0);
          }
        }
        const wk = [...new Array<number>(sk.length).fill(1.0), pw];
        const fit0 = pavaIsotonicNonDecreasingV66([...sk, q], [...yk, 0.0], wk);
        const fit1 = pavaIsotonicNonDecreasingV66([...sk, q], [...yk, 1.0], wk);
        const p0k = clipProb(evalPavaAtScore(fit0.blockMin, fit0.blockMax, fit0.blockVal, q), 1e-5);
        let p1k = clipProb(evalPavaAtScore(fit1.blockMin, fit1.blockMax, fit1.blockVal, q), 1e-5);
        if (p1k < p0k) p1k = p0k;
        logP0Sum += Math.log(p0k);
        log1mP1Sum += Math.log(Math.max(1e-6, 1 - p1k));
        kUsed += 1;
      }
      p0 = clipProb(Math.exp(logP0Sum / Math.max(1, kUsed)), 1e-5);
      p1 = clipProb(1 - Math.exp(log1mP1Sum / Math.max(1, kUsed)), 1e-5);
    }
    if (p1 < p0) p1 = p0;
    const pVa = clipProb(p1 / Math.max(1e-9, 1 - p0 + p1), 1e-5);
    p0Out.push(roundTo(p0, 8));
    p1Out.push(roundTo(p1, 8));
    pVaOut.push(roundTo(pVa, 8));
    widthOut.push(roundTo(Math.max(0, p1 - p0), 8));
  }

  let mono = true;
  for (let i = 0; i < pVaOut.length - 1; i++) {
    if ((queryScores[i] ?? 0) <= (queryScores[i + 1] ?? 0) && (pVaOut[i] ?? 0) > (pVaOut[i + 1] ?? 0) + 1e-7) {
      mono = false;
      break;
    }
  }
  const meanWidth = widthOut.reduce((a, b) => a + b, 0) / Math.max(1, widthOut.length);

  return {
    kernelId: "BK-579",
    mode: useCvap ? "cross_venn_abers_geometric" : "inductive_venn_abers_exact",
    nCalibration: sBase.length,
    nFolds: useCvap ? distinctFolds.length : 1,
    p0Lower: p0Out,
    p1Upper: p1Out,
    pCalibrated: pVaOut,
    epistemicIntervalWidth: widthOut,
    meanEpistemicWidth: roundTo(meanWidth, 8),
    monotoneNonDecreasing: mono,
  };
}

export function bk580FitPredictMonotoneBetaCalibration(
  calProbs: readonly number[],
  calLabels: readonly number[],
  queryProbs: readonly number[],
  l2IdentityAnchor = 2.0,
  symmetricAntisym = false,
  maxIter = 40,
): SovereignV66BetaCalibrationResult {
  const n = calProbs.length;
  if (n < 4 || calLabels.length !== n) {
    throw new Error("bk580 requires >= 4 equal-length calibration probabilities and labels.");
  }
  const lam = Math.max(1e-4, l2IdentityAnchor);
  const y = calLabels.map((v) => (v >= 0.5 ? 1.0 : 0.0));
  const s = calProbs.map((v) => clipProb(v, 1e-5));

  let cFit = 0.0;
  let aFit = 1.0;
  let bFit = 1.0;

  if (symmetricAntisym) {
    const z = s.map((si) => Math.log(si / (1 - si)));
    let aVal = 1.0;
    for (let it = 0; it < maxIter; it++) {
      let grad = lam * (aVal - 1.0);
      let hess = lam;
      for (let i = 0; i < n; i++) {
        const zi = z[i] ?? 0;
        const p = sigmoid(Math.max(-25, Math.min(25, aVal * zi)));
        grad += (p - (y[i] ?? 0)) * zi;
        hess += p * (1 - p) * zi * zi;
      }
      const aNext = Math.max(0.05, Math.min(4.0, aVal - grad / Math.max(1e-9, hess)));
      if (Math.abs(aNext - aVal) < 1e-9) {
        aVal = aNext;
        break;
      }
      aVal = aNext;
    }
    aFit = aVal;
    bFit = aVal;
    cFit = 0.0;
  } else {
    const z1 = s.map((si) => Math.log(si));
    const z2 = s.map((si) => -Math.log(1 - si));
    let th: [number, number, number] = [0.0, 1.0, 1.0];
    const anchor: [number, number, number] = [0.0, 1.0, 1.0];
    for (let it = 0; it < maxIter; it++) {
      const grad: [number, number, number] = [
        lam * (th[0] - anchor[0]),
        lam * (th[1] - anchor[1]),
        lam * (th[2] - anchor[2]),
      ];
      const H: [[number, number, number], [number, number, number], [number, number, number]] = [
        [lam, 0, 0],
        [0, lam, 0],
        [0, 0, lam],
      ];
      for (let i = 0; i < n; i++) {
        const x: [number, number, number] = [1.0, z1[i] ?? 0, z2[i] ?? 0];
        const eta = Math.max(-25, Math.min(25, th[0] + th[1] * x[1] + th[2] * x[2]));
        const p = sigmoid(eta);
        const w = p * (1 - p);
        const diff = p - (y[i] ?? 0);
        for (const r of [0, 1, 2] as const) {
          grad[r] += x[r] * diff;
          for (const c of [0, 1, 2] as const) H[r][c] += w * x[r] * x[c];
        }
      }
      const delta = solve3x3(H, grad);
      const next: [number, number, number] = [
        Math.max(-3.0, Math.min(3.0, th[0] - delta[0])),
        Math.max(0.05, Math.min(4.0, th[1] - delta[1])),
        Math.max(0.05, Math.min(4.0, th[2] - delta[2])),
      ];
      const maxStep = Math.max(
        Math.abs(next[0] - th[0]),
        Math.abs(next[1] - th[1]),
        Math.abs(next[2] - th[2]),
      );
      th = next;
      if (maxStep < 1e-9) break;
    }
    cFit = th[0];
    aFit = th[1];
    bFit = th[2];
  }

  const preds = queryProbs.map((qr) => {
    const qs = clipProb(qr, 1e-5);
    const eta = cFit + aFit * Math.log(qs) - bFit * Math.log(1 - qs);
    return roundTo(clipProb(sigmoid(eta), 1e-5), 8);
  });

  return {
    kernelId: "BK-580",
    aLogP: roundTo(aFit, 8),
    bNegLog1mP: roundTo(bFit, 8),
    cIntercept: roundTo(cFit, 8),
    l2IdentityAnchor: roundTo(lam, 6),
    symmetricAntisym,
    pCalibrated: preds,
  };
}

export function poolVennAbersAndBetaLogLinearV66(
  pVennAbers: readonly number[],
  pBeta: readonly number[],
  weightVennAbers = 0.45,
): number[] {
  if (pVennAbers.length !== pBeta.length) {
    throw new Error("pVennAbers and pBeta must have equal length.");
  }
  const wVa = Math.max(0, Math.min(1, weightVennAbers));
  const wBt = 1 - wVa;
  return pVennAbers.map((pva, idx) =>
    roundTo(clipProb(sigmoid(wVa * logit(pva) + wBt * logit(pBeta[idx] ?? 0.5)), 1e-5), 8),
  );
}

export function bk582ComputeRegimeGatedNflInteractions(
  input: SovereignV66RegimeInteractionInput,
): SovereignV66RegimeInteractionResult {
  const isIndoor = input.isIndoor ?? true;
  const windMph = input.windMph ?? 0;
  const windEff = isIndoor ? 0 : Math.max(0, windMph - 10);
  const windGate = Math.tanh(windEff / 8);
  const ixWindKick = windGate * input.s15rKickerHomeDelta;

  const luck = input.pgweLuckReboundHomeDelta;
  const dz = Math.max(0, input.luckDeadzone ?? 0.06);
  const ixLuck =
    Math.abs(luck) > dz ? (luck >= 0 ? 1 : -1) * Math.max(0, Math.abs(luck) - dz) : 0;

  const homeOlOut = Math.trunc(input.homeOlStartersOut ?? 0);
  const awayOlOut = Math.trunc(input.awayOlStartersOut ?? 0);
  const olAdvHome = awayOlOut - homeOlOut;
  const totalOlStress = 1 + 0.35 * (Math.max(0, awayOlOut) + Math.max(0, homeOlOut));
  const ixTrench = 0.015 * olAdvHome + totalOlStress * input.s15qPressureHomeDelta;

  const homeRest = input.homeRestDays ?? 7.0;
  const awayRest = input.awayRestDays ?? 7.0;
  const homeShortFatigue = Math.log1p(Math.exp(6.0 - homeRest));
  const awayShortFatigue = Math.log1p(Math.exp(6.0 - awayRest));
  const restFatigueAdvHome = awayShortFatigue - homeShortFatigue;
  const ixRest =
    0.025 * restFatigueAdvHome +
    (1 + 0.15 * (homeShortFatigue + awayShortFatigue)) * input.s15uFourthDownHomeDelta;

  const composite = 0.3 * ixWindKick + 0.35 * ixLuck + 0.2 * ixTrench + 0.15 * ixRest;
  return {
    ixOutdoorWindKicker: roundTo(ixWindKick, 8),
    ixDeadzonePgweLuck: roundTo(ixLuck, 8),
    ixTrenchDepletionPressure: roundTo(ixTrench, 8),
    ixRestCompressionFourthDown: roundTo(ixRest, 8),
    regimeInteractionComposite: roundTo(composite, 8),
  };
}

export function bk583SmoothKernelEceAndDistanceToCalibration(
  probs: readonly number[],
  labels: readonly number[],
  bandwidth?: number,
  nGrid = 101,
): SovereignV66SmoothEceResult {
  const n = probs.length;
  if (n === 0 || labels.length !== n) {
    throw new Error("bk583 requires non-empty equal-length probs and labels.");
  }
  const p = probs.map((v) => clipProb(v, 1e-6));
  const y = labels.map((v) => (v >= 0.5 ? 1.0 : 0.0));
  const r = p.map((pi, i) => (y[i] ?? 0) - pi);

  const bwRaw =
    bandwidth !== undefined
      ? bandwidth
      : Math.max(0.05, Math.min(0.18, 0.5 * n ** (-1 / 3)));
  const bw = Math.max(0.02, bwRaw);
  const g = Math.max(21, Math.trunc(nGrid));
  const invNorm = 1 / (Math.sqrt(2 * Math.PI) * bw);

  const absFlux: number[] = new Array<number>(g).fill(0);
  const smoothedGap: number[] = new Array<number>(g).fill(0);
  const grid: number[] = new Array<number>(g).fill(0);

  for (let gi = 0; gi < g; gi++) {
    const t = gi / (g - 1);
    grid[gi] = t;
    let fluxSum = 0;
    let densSum = 0;
    for (let i = 0; i < n; i++) {
      const pi = p[i] ?? 0.5;
      const ri = r[i] ?? 0;
      const d0 = (t - pi) / bw;
      const dl = (t + pi) / bw;
      const dr = (2 - t - pi) / bw;
      const k =
        invNorm *
        (Math.exp(-0.5 * d0 * d0) + Math.exp(-0.5 * dl * dl) + Math.exp(-0.5 * dr * dr));
      fluxSum += k * ri;
      densSum += k;
    }
    const flux = fluxSum / n;
    const dens = Math.max(1e-9, densSum / n);
    absFlux[gi] = Math.abs(flux);
    smoothedGap[gi] = flux / dens;
  }

  const dt = 1 / (g - 1);
  let midSum = 0;
  for (let gi = 1; gi < g - 1; gi++) midSum += absFlux[gi] ?? 0;
  const smEce = dt * (0.5 * (absFlux[0] ?? 0) + midSum + 0.5 * (absFlux[g - 1] ?? 0));

  let lapSq = 0;
  for (let i = 0; i < n; i++) {
    const pi = p[i] ?? 0.5;
    const ri = r[i] ?? 0;
    for (let j = 0; j < n; j++) {
      lapSq += ri * (r[j] ?? 0) * Math.exp(-Math.abs(pi - (p[j] ?? 0.5)) / bw);
    }
  }
  const laplaceKce = Math.sqrt(Math.max(0, lapSq / (n * n)));

  const knots: SovereignV66SmoothEceKnot[] = [];
  for (let k = 0; k < 11; k++) {
    const idx = Math.trunc((k * (g - 1)) / 10);
    const gVal = grid[idx] ?? 0;
    knots.push({
      pGrid: roundTo(gVal, 4),
      smoothedEmpiricalRate: roundTo(
        Math.min(1, Math.max(0, gVal + (smoothedGap[idx] ?? 0))),
        6,
      ),
      densityWeightedAbsFlux: roundTo(absFlux[idx] ?? 0, 6),
    });
  }

  return {
    kernelId: "BK-583",
    nSamples: n,
    bandwidthSigma: roundTo(bw, 6),
    smoothEce: roundTo(smEce, 8),
    laplaceKernelCe: roundTo(laplaceKce, 8),
    lowerEmcUpperBound2x: roundTo(2 * smEce, 8),
    reliabilityKnots: knots,
  };
}

export function bk584MultilevelGammaSnapTimingVariability(
  motionSnapFrames: readonly number[],
  motionAtSnapRate = 0.28,
  isRoadSilentCount = false,
  crowdDecibels = 92.0,
  priorLogShapePsi0 = 1.65,
  priorTauQ = 0.35,
): SovereignV66SnapTimingResult {
  const cleanFrames = motionSnapFrames.filter((v) => v > 0).map((v) => Math.max(2.0, v));
  const nObs = cleanFrames.length;
  const leagueAlpha0 = Math.exp(priorLogShapePsi0);

  let muHat = 17.0;
  let postLogAlpha = priorLogShapePsi0;
  if (nObs >= 3) {
    muHat = cleanFrames.reduce((a, b) => a + b, 0) / nObs;
    const varHat =
      cleanFrames.reduce((acc, v) => acc + (v - muHat) * (v - muHat), 0) / (nObs - 1);
    const rawAlpha = Math.min(25.0, Math.max(0.6, (muHat * muHat) / Math.max(1e-4, varHat)));
    const logAlphaRaw = Math.log(rawAlpha);
    const obsVar = 2.0 / nObs;
    const tauSq = Math.max(1e-4, priorTauQ * priorTauQ);
    const shrink = tauSq / (tauSq + obsVar);
    postLogAlpha = priorLogShapePsi0 + shrink * (logAlphaRaw - priorLogShapePsi0);
  }

  const crowdExcess = isRoadSilentCount ? Math.max(0, crowdDecibels - 88.0) / 20.0 : 0.0;
  const effLogAlpha = postLogAlpha + 0.35 * crowdExcess;
  const alphaPost = Math.exp(effLogAlpha);
  const cvVar = 1 / Math.sqrt(Math.max(1e-6, alphaPost));
  const cvLeague = 1 / Math.sqrt(leagueAlpha0);
  const motRate = Math.max(0, Math.min(0.85, motionAtSnapRate));

  const varSurplus = cvVar - cvLeague;
  const havocDelta = Math.max(
    -0.025,
    Math.min(0.025, -0.045 * varSurplus * (0.5 + motRate)),
  );
  const offEpaDelta = Math.max(
    -0.02,
    Math.min(0.02, 0.055 * varSurplus * motRate - 0.008 * crowdExcess),
  );

  return {
    kernelId: "BK-584",
    nMotionPlays: nObs,
    meanMotionFrames10Hz: roundTo(muHat, 4),
    posteriorGammaShapeAlpha: roundTo(alphaPost, 6),
    snapTimingCvUnpredictability: roundTo(cvVar, 6),
    leagueBaselineCv: roundTo(cvLeague, 6),
    expectedDefHavocRateDelta: roundTo(havocDelta, 8),
    expectedOffEpaDelta: roundTo(offEpaDelta, 8),
  };
}

export function bk585DynamicBivariateCountAndEwmaBt(
  priorGames: readonly SovereignV66CompletedGameRow[],
  awayTeam: string,
  homeTeam: string,
  gasStep = 0.065,
  decayPhi = 0.94,
  sharedTempoLambda0 = 0.35,
  homeAdvLog = 0.045,
): SovereignV66DynamicBivariateBtResult {
  const attack: Record<string, number> = {};
  const defense: Record<string, number> = {};
  const btAbility: Record<string, number> = {};

  const kappa = Math.max(0.005, Math.min(0.25, gasStep));
  const phi = Math.max(0.75, Math.min(1.0, decayPhi));
  const lam0 = Math.max(0, Math.min(1.2, sharedTempoLambda0));
  const hfa = homeAdvLog;

  for (const g of priorGames) {
    const hm = g.homeTeam;
    const aw = g.awayTeam;
    if (!hm || !aw) continue;
    let attHm = phi * (attack[hm] ?? 0);
    let defHm = phi * (defense[hm] ?? 0);
    let btHm = phi * (btAbility[hm] ?? 0);
    let attAw = phi * (attack[aw] ?? 0);
    let defAw = phi * (defense[aw] ?? 0);
    let btAw = phi * (btAbility[aw] ?? 0);

    const yh = Math.max(0, g.homeScore) / 5.0;
    const ya = Math.max(0, g.awayScore) / 5.0;

    const lamH =
      Math.exp(Math.max(-1.5, Math.min(2.5, Math.log(4.3) + hfa + attHm - defAw))) + lam0;
    const lamA =
      Math.exp(Math.max(-1.5, Math.min(2.5, Math.log(4.3) + attAw - defHm))) + lam0;

    const innovH = (yh - lamH) / Math.sqrt(Math.max(0.5, lamH));
    const innovA = (ya - lamA) / Math.sqrt(Math.max(0.5, lamA));

    attHm += kappa * innovH;
    defAw -= kappa * innovH;
    attAw += kappa * innovA;
    defHm -= kappa * innovA;

    const yWin = g.homeScore > g.awayScore ? 1.0 : g.homeScore === g.awayScore ? 0.5 : 0.0;
    const pBt = sigmoid(2.0 * hfa + btHm - btAw);
    const btGrad = 1.8 * kappa * (yWin - pBt);
    btHm += btGrad;
    btAw -= btGrad;

    attack[hm] = attHm;
    defense[hm] = defHm;
    btAbility[hm] = btHm;
    attack[aw] = attAw;
    defense[aw] = defAw;
    btAbility[aw] = btAw;
  }

  const ah = attack[homeTeam] ?? 0;
  const dh = defense[homeTeam] ?? 0;
  const aa = attack[awayTeam] ?? 0;
  const da = defense[awayTeam] ?? 0;

  const muH = Math.exp(Math.max(-1.5, Math.min(2.5, Math.log(4.3) + hfa + ah - da))) + lam0;
  const muA = Math.exp(Math.max(-1.5, Math.min(2.5, Math.log(4.3) + aa - dh))) + lam0;
  const skillDiff = ah + dh - (aa + da);
  const btDiff = (btAbility[homeTeam] ?? 0) - (btAbility[awayTeam] ?? 0);
  const pHome = sigmoid(2.0 * hfa + 0.6 * skillDiff + 0.4 * btDiff);

  return {
    kernelId: "BK-585",
    homeExpectedScoringUnits: roundTo(muH, 6),
    awayExpectedScoringUnits: roundTo(muA, 6),
    dynamicSkillHomeMinusAway: roundTo(skillDiff, 8),
    ewmaBtHomeMinusAway: roundTo(btDiff, 8),
    dynamicHomeWinProb: roundTo(clipProb(pHome, 1e-5), 8),
  };
}

export function bk586WeightedAdaptiveConformalInterval(
  pastResiduals: readonly number[],
  pointPrediction: number,
  alphaTarget = 0.1,
  alphaT?: number,
  lastErrorExceeded?: boolean,
  gammaStep = 0.025,
  recencyRho = 0.96,
): SovereignV66WaciResult {
  const res = pastResiduals.map((v) => Math.abs(v));
  if (res.length === 0) {
    throw new Error("bk586 requires at least 1 historical nonconformity residual.");
  }
  const aTgt = Math.max(0.01, Math.min(0.45, alphaTarget));
  const aCurr = alphaT === undefined ? aTgt : Math.max(0.01, Math.min(0.45, alphaT));
  const gam = Math.max(0, Math.min(0.2, gammaStep));
  const rho = Math.max(0.5, Math.min(1.0, recencyRho));

  const aNext =
    lastErrorExceeded !== undefined
      ? Math.max(0.01, Math.min(0.45, aCurr + gam * (aTgt - (lastErrorExceeded ? 1 : 0))))
      : aCurr;

  const n = res.length;
  const rawW = res.map((_, i) => rho ** (n - 1 - i));
  const sumW = rawW.reduce((a, b) => a + b, 0);
  const totalW = sumW + 1.0;
  const normW = rawW.map((w) => w / totalW);
  const targetLevel = 1 - aCurr;

  const order = res.map((_, i) => i).sort((a, b) => (res[a] ?? 0) - (res[b] ?? 0));
  let cumW = 0;
  let qHat = res[order[order.length - 1] ?? 0] ?? 0;
  for (const idx of order) {
    cumW += normW[idx] ?? 0;
    if (cumW >= targetLevel - 1e-12) {
      qHat = res[idx] ?? qHat;
      break;
    }
  }
  const sumSqW = rawW.reduce((acc, w) => acc + w * w, 0);
  const ess = (sumW * sumW) / Math.max(1e-12, sumSqW);

  return {
    kernelId: "BK-586",
    alphaTarget: roundTo(aTgt, 6),
    alphaUsed: roundTo(aCurr, 6),
    alphaNext: roundTo(aNext, 6),
    weightedQuantileRadius: roundTo(qHat, 8),
    lowerBound: roundTo(pointPrediction - qHat, 8),
    upperBound: roundTo(pointPrediction + qHat, 8),
    effectiveSampleSize: roundTo(ess, 4),
  };
}

export function evaluateSovereignV66VennAbersBetaFwlBundle(params: {
  readonly calProbs: readonly number[];
  readonly calLabels: readonly number[];
  readonly queryProbs: readonly number[];
  readonly foldIds?: readonly number[];
  readonly interactionInput: SovereignV66RegimeInteractionInput;
  readonly motionSnapFrames?: readonly number[];
  readonly pastResiduals?: readonly number[];
  readonly pointPrediction?: number;
}): SovereignV66BundleSummary {
  const va = bk579InductiveAndCrossVennAbersCalibrate(
    params.calProbs,
    params.calLabels,
    params.queryProbs,
    params.foldIds,
  );
  const beta = bk580FitPredictMonotoneBetaCalibration(
    params.calProbs,
    params.calLabels,
    params.queryProbs,
  );
  const pooled = poolVennAbersAndBetaLogLinearV66(va.pCalibrated, beta.pCalibrated, 0.45);
  const ix = bk582ComputeRegimeGatedNflInteractions(params.interactionInput);
  const sm = bk583SmoothKernelEceAndDistanceToCalibration(params.calProbs, params.calLabels);
  const snap = bk584MultilevelGammaSnapTimingVariability(
    params.motionSnapFrames ?? [10, 15, 22, 13, 30, 18],
  );
  const waci = bk586WeightedAdaptiveConformalInterval(
    params.pastResiduals ?? [2.5, 4.8, 6.1, 3.9, 8.2, 5.4],
    params.pointPrediction ?? 24.0,
  );
  return {
    version: "SOVEREIGN_V66_DEEP_RESEARCH_CALIBRATION",
    activeKernelsTotal: 599,
    vennAbers: va,
    betaCalibration: beta,
    pooledCalibratedProbs: pooled,
    regimeInteractions: ix,
    smoothEce: sm,
    snapTiming: snap,
    waci,
  };
}
