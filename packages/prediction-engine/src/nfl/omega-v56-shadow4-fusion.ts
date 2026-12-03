import { bk579InductiveAndCrossVennAbersCalibrate } from "./sovereign-v66-venn-abers-beta-fwl-snaptiming.js";

const PROB_EPS = 1e-6;

const BANNED_BOOKMAKER_TOKENS = [
  "bookmaker",
  "implied_prob",
  "market_prob",
  "close_prob",
  "open_line",
  "closing_line",
  "moneyline",
  "spread_line",
  "total_line",
  "vegas",
  "pinnacle",
  "draftkings",
  "fanduel",
  "betmgm",
  "caesars",
  "hold_pct",
  "devig",
] as const;

export interface Shadow4ComponentProbs {
  readonly pGbdt: number;
  readonly pCatboost: number;
  readonly pTabicl: number;
  readonly pNeural: number;
}

export interface Shadow4FusionResult {
  readonly pShadow4: number;
  readonly meanLogit: number;
  readonly bookmakerFeaturesCount: 0;
}

export interface VennAbersEpistemicPoint {
  readonly p0: number;
  readonly p1: number;
  readonly pCalibrated: number;
  readonly epistemicWidth: number;
  readonly probSe: number;
}

export interface BakerMcHaleEpistemicKellyResult {
  readonly prob: number;
  readonly decimalOdds: number;
  readonly marketImplied: number;
  readonly edge: number;
  readonly probSe: number;
  readonly rawKelly: number;
  readonly shrunkenKelly: number;
  readonly shrinkageRatio: number;
  readonly maxStakeUsd: number | null;
  readonly passRecommended: boolean;
}

export interface OpenMeteoPhysicsSnapshot {
  readonly isDome: boolean;
  readonly windMphP50?: number;
  readonly windMphP90?: number;
  readonly gustMphP90?: number;
  readonly precipPctP50?: number;
  readonly tempFP10?: number;
}

export interface WeatherPhysicsDeltaResult {
  readonly passEpaDelta: number;
  readonly expectedTotalPointsDelta: number;
  readonly fgMakeProbDeltaOver45Yd: number;
  readonly rushProeShift: number;
  readonly weatherUncertaintyBandMph: number;
  readonly bookmakerFeaturesCount: 0;
}

function clipProb(p: number): number {
  if (!Number.isFinite(p) || p <= 0 || p >= 1) {
    throw new RangeError(`Probability must be finite and strictly in (0, 1), got ${p}`);
  }
  return Math.min(1 - PROB_EPS, Math.max(PROB_EPS, p));
}

export function logit(p: number): number {
  const pc = clipProb(p);
  return Math.log(pc / (1 - pc));
}

export function sigmoid(z: number): number {
  if (!Number.isFinite(z)) {
    throw new RangeError(`Logit must be finite, got ${z}`);
  }
  const zc = Math.min(30, Math.max(-30, z));
  return 1 / (1 + Math.exp(-zc));
}

export function assertZeroBookmakerFeatureNames(featureNames: readonly string[]): void {
  const bad = featureNames.filter((name) => {
    const low = name.toLowerCase();
    return BANNED_BOOKMAKER_TOKENS.some((tok) => low.includes(tok));
  });
  if (bad.length > 0) {
    throw new Error(`Zero-bookmaker invariant violated pre-Stage-5: ${bad.join(", ")}`);
  }
}

export function shadow4LogitEqualFusion(
  probs: Shadow4ComponentProbs,
  featureNames: readonly string[] = [],
): Shadow4FusionResult {
  assertZeroBookmakerFeatureNames(featureNames);
  const components = [probs.pGbdt, probs.pCatboost, probs.pTabicl, probs.pNeural];
  let sumLogit = 0;
  for (const p of components) {
    sumLogit += logit(p);
  }
  const meanLogit = sumLogit * 0.25;
  return {
    pShadow4: Number(sigmoid(meanLogit).toFixed(6)),
    meanLogit: Number(meanLogit.toFixed(6)),
    bookmakerFeaturesCount: 0,
  };
}

export function vennAbersEpistemicShadow4(
  calScores: readonly number[],
  calLabels: readonly number[],
  queryScores: readonly number[],
  foldIds?: readonly number[],
): readonly VennAbersEpistemicPoint[] {
  const va = bk579InductiveAndCrossVennAbersCalibrate(calScores, calLabels, queryScores, foldIds);
  return va.pCalibrated.map((pCal, i) => {
    const p0 = va.p0Lower[i] ?? pCal;
    const p1 = va.p1Upper[i] ?? pCal;
    const width = Math.max(0, p1 - p0);
    return {
      p0: Number(p0.toFixed(6)),
      p1: Number(p1.toFixed(6)),
      pCalibrated: Number(pCal.toFixed(6)),
      epistemicWidth: Number(width.toFixed(6)),
      probSe: Number((0.5 * width).toFixed(6)),
    };
  });
}

export function bakerMcHaleShrunkKellyFromEpistemic(
  prob: number,
  decimalOdds: number,
  probSe: number,
  options: { readonly maxFraction?: number; readonly bankrollUsd?: number; readonly limitUsd?: number } = {},
): BakerMcHaleEpistemicKellyResult {
  const p = clipProb(prob);
  if (!Number.isFinite(decimalOdds) || decimalOdds <= 1.0) {
    throw new RangeError(`decimalOdds must be > 1.0, got ${decimalOdds}`);
  }
  if (!Number.isFinite(probSe) || probSe < 0) {
    throw new RangeError(`probSe must be finite and >= 0, got ${probSe}`);
  }
  const maxFraction = options.maxFraction ?? 0.05;
  const b = decimalOdds - 1.0;
  const rawKelly = Math.min(maxFraction, Math.max(0, (p * decimalOdds - 1.0) / b));
  const marketImplied = 1.0 / decimalOdds;
  const edge = p - marketImplied;
  const shrink =
    edge > 0 && probSe > 0 ? (edge * edge) / (edge * edge + probSe * probSe) : edge > 0 ? 1.0 : 0.0;
  const shrunkenKelly = rawKelly > 0 ? Math.min(maxFraction, rawKelly * shrink) : 0.0;
  let maxStakeUsd: number | null = null;
  if (options.bankrollUsd !== undefined && options.limitUsd !== undefined) {
    maxStakeUsd = Math.min(options.bankrollUsd * shrunkenKelly, options.limitUsd);
  } else if (options.bankrollUsd !== undefined) {
    maxStakeUsd = options.bankrollUsd * shrunkenKelly;
  } else if (options.limitUsd !== undefined) {
    maxStakeUsd = options.limitUsd;
  }
  const passRecommended = shrunkenKelly <= 1e-4 || edge <= probSe;
  return {
    prob: Number(p.toFixed(6)),
    decimalOdds: Number(decimalOdds.toFixed(4)),
    marketImplied: Number(marketImplied.toFixed(6)),
    edge: Number(edge.toFixed(6)),
    probSe: Number(probSe.toFixed(6)),
    rawKelly: Number(rawKelly.toFixed(6)),
    shrunkenKelly: Number(shrunkenKelly.toFixed(6)),
    shrinkageRatio: rawKelly > 0 ? Number((shrunkenKelly / rawKelly).toFixed(6)) : 0,
    maxStakeUsd: maxStakeUsd !== null ? Number(maxStakeUsd.toFixed(2)) : null,
    passRecommended,
  };
}

export function computeOpenMeteoEnvironmentalPhysics(
  weather: OpenMeteoPhysicsSnapshot,
): WeatherPhysicsDeltaResult {
  if (weather.isDome) {
    return {
      passEpaDelta: 0,
      expectedTotalPointsDelta: 0,
      fgMakeProbDeltaOver45Yd: 0,
      rushProeShift: 0,
      weatherUncertaintyBandMph: 0,
      bookmakerFeaturesCount: 0,
    };
  }
  const windP50 = Math.max(0, weather.windMphP50 ?? 0);
  const windP90 = Math.max(windP50, weather.windMphP90 ?? windP50);
  const gustP90 = Math.max(windP50, weather.gustMphP90 ?? windP90);
  const precipP50 = Math.max(0, Math.min(100, weather.precipPctP50 ?? 0));
  const tempFP10 = weather.tempFP10 ?? 60;

  const sustainedExcess = Math.max(0, windP50 - 12.0);
  const gustExcess = Math.max(0, gustP90 - 20.0);
  const precipFactor = precipP50 >= 40 ? (precipP50 - 30) / 70.0 : 0.0;
  const freezingExcess = tempFP10 < 32.0 ? (32.0 - tempFP10) / 32.0 : 0.0;

  const passEpaDelta = -Math.min(
    0.18,
    0.0065 * sustainedExcess + 0.0022 * gustExcess + 0.032 * precipFactor + 0.024 * freezingExcess,
  );
  const expectedTotalPointsDelta = -Math.min(
    6.5,
    0.26 * sustainedExcess + 0.09 * gustExcess + 1.35 * precipFactor + 0.85 * freezingExcess,
  );
  const fgMakeProbDeltaOver45Yd = -Math.min(
    0.22,
    0.008 * Math.max(0, windP50 - 10.0) + 0.004 * Math.max(0, windP90 - 15.0) + 0.03 * precipFactor,
  );
  const rushProeShift = -Math.min(0.12, 0.0045 * sustainedExcess + 0.0015 * gustExcess + 0.025 * precipFactor);
  const windMinP10 = Math.max(0, windP50 * 0.7);
  return {
    passEpaDelta: Number(passEpaDelta.toFixed(6)),
    expectedTotalPointsDelta: Number(expectedTotalPointsDelta.toFixed(4)),
    fgMakeProbDeltaOver45Yd: Number(fgMakeProbDeltaOver45Yd.toFixed(6)),
    rushProeShift: Number(rushProeShift.toFixed(6)),
    weatherUncertaintyBandMph: Number(Math.max(0, windP90 - windMinP10).toFixed(3)),
    bookmakerFeaturesCount: 0,
  };
}

export interface SmoothEceKernelResult {
  readonly n: number;
  readonly bandwidth: number;
  readonly smEce: number;
  readonly brier: number;
}

export function computeSmoothEceKernel(
  probs: readonly number[],
  outcomes: readonly number[],
  bandwidth = 0.05,
): SmoothEceKernelResult {
  if (!Number.isFinite(bandwidth) || bandwidth <= 0) {
    throw new RangeError(`bandwidth must be positive, got ${bandwidth}`);
  }
  if (probs.length === 0 || probs.length !== outcomes.length) {
    throw new RangeError("probs and outcomes must have equal non-empty length");
  }
  const gridSteps = 49;
  const resid = probs.map((p, i) => (outcomes[i] ?? 0) - clipProb(p));
  const wSum = new Float64Array(gridSteps);
  const wResid = new Float64Array(gridSteps);
  for (let g = 0; g < gridSteps; g++) {
    const u = 0.02 + (g * 0.96) / (gridSteps - 1);
    let sW = 0;
    let sWR = 0;
    for (let i = 0; i < probs.length; i++) {
      const pi = clipProb(probs[i] ?? 0.5);
      const d = (u - pi) / bandwidth;
      const rLo = (u + pi) / bandwidth;
      const rHi = (2 - u - pi) / bandwidth;
      const k = Math.exp(-0.5 * d * d) + Math.exp(-0.5 * rLo * rLo) + Math.exp(-0.5 * rHi * rHi);
      sW += k;
      sWR += k * (resid[i] ?? 0);
    }
    wSum[g] = Math.max(1e-12, sW);
    wResid[g] = sWR;
  }
  let totMass = 0;
  for (let g = 0; g < gridSteps; g++) totMass += wSum[g] ?? 0;
  let smEce = 0;
  for (let g = 0; g < gridSteps; g++) {
    const wg = wSum[g] ?? 1e-12;
    smEce += (wg / totMass) * Math.abs((wResid[g] ?? 0) / wg);
  }
  const brier = resid.reduce((acc, r) => acc + r * r, 0) / resid.length;
  return {
    n: probs.length,
    bandwidth,
    smEce: Number(smEce.toFixed(6)),
    brier: Number(brier.toFixed(6)),
  };
}

export interface AdaptiveCptcSummary {
  readonly n: number;
  readonly targetCoverage: number;
  readonly empiricalCoverage: number;
  readonly resetCount: number;
  readonly finalQuantile: number;
}

export function adaptiveCptcQuantile(
  residuals: readonly number[],
  alpha = 0.2,
  rho = 0.985,
  cusumThreshold = 0.35,
  driftMargin = 0.04,
  minWindow = 15,
): AdaptiveCptcSummary {
  if (residuals.length === 0) {
    throw new RangeError("residuals must be non-empty");
  }
  let buf: number[] = [];
  let emaMean = residuals[0] ?? 0;
  let cusum = 0;
  let resets = 0;
  let covCount = 0;
  let evalCount = 0;
  let lastQ = 1.0;

  for (let idx = 0; idx < residuals.length; idx++) {
    const r = residuals[idx];
    if (r === undefined || !Number.isFinite(r) || r < 0) {
      throw new RangeError(`Non-negative finite residual required, got ${r}`);
    }
    let qHat = 1.0;
    if (buf.length >= minWindow) {
      const nB = buf.length;
      const weights = buf.map((_, j) => Math.pow(rho, nB - j));
      const totalW = weights.reduce((a, b) => a + b, 0) + 1.0;
      const pairs = buf.map((val, j) => ({ val, w: (weights[j] ?? 0) / totalW })).sort((a, b) => a.val - b.val);
      let cum = 0;
      const target = 1.0 - alpha;
      for (const pair of pairs) {
        cum += pair.w;
        if (cum >= target) {
          qHat = pair.val;
          break;
        }
      }
    } else if (buf.length > 0) {
      qHat = Math.max(...buf);
    }
    lastQ = qHat;
    if (idx >= minWindow) {
      evalCount += 1;
      if (r <= qHat) covCount += 1;
      cusum = Math.max(0, cusum + (r - emaMean - driftMargin));
    }
    if (cusum >= cusumThreshold && buf.length > Math.floor(minWindow / 2)) {
      resets += 1;
      buf = buf.slice(-Math.max(5, Math.floor(minWindow / 2)));
      cusum = 0;
      emaMean = r;
    }
    buf.push(r);
    emaMean = 0.9 * emaMean + 0.1 * r;
  }

  return {
    n: residuals.length,
    targetCoverage: Number((1.0 - alpha).toFixed(4)),
    empiricalCoverage: evalCount > 0 ? Number((covCount / evalCount).toFixed(6)) : 1,
    resetCount: resets,
    finalQuantile: Number(lastQ.toFixed(6)),
  };
}

export interface CorrelatedKellyLegInput {
  readonly legId: string;
  readonly prob: number;
  readonly decimalOdds: number;
  readonly probSe?: number;
}

export interface CorrelatedKellyOptions {
  readonly fractional?: number;
  readonly maxSingleFraction?: number;
  readonly maxTotalFraction?: number;
  readonly minEig?: number;
}

export interface CorrelatedMultiBetKellyResult {
  readonly legIds: readonly string[];
  readonly fractions: readonly number[];
  readonly independentFractions: readonly number[];
  readonly totalFraction: number;
  readonly expectedLogGrowth: number;
  readonly portfolioVariance: number;
  readonly psdShrinkageLambda: number;
  readonly passMask: readonly boolean[];
}

export function computeEmpiricalKendallTau(x: readonly number[], y: readonly number[]): number {
  if (x.length !== y.length || x.length < 2) {
    throw new RangeError("x and y must have equal length >= 2");
  }
  const n = x.length;
  let concordant = 0;
  let discordant = 0;
  let tiesXOnly = 0;
  let tiesYOnly = 0;
  for (let i = 0; i < n - 1; i++) {
    const xi = x[i]!;
    const yi = y[i]!;
    if (!Number.isFinite(xi) || !Number.isFinite(yi)) {
      throw new RangeError("Non-finite input to computeEmpiricalKendallTau");
    }
    for (let j = i + 1; j < n; j++) {
      const xj = x[j]!;
      const yj = y[j]!;
      if (!Number.isFinite(xj) || !Number.isFinite(yj)) {
        throw new RangeError("Non-finite input to computeEmpiricalKendallTau");
      }
      const dx = xj - xi;
      const dy = yj - yi;
      if (dx === 0 && dy === 0) continue;
      if (dx === 0) tiesXOnly += 1;
      else if (dy === 0) tiesYOnly += 1;
      else if ((dx > 0 && dy > 0) || (dx < 0 && dy < 0)) concordant += 1;
      else discordant += 1;
    }
  }
  const denomX = concordant + discordant + tiesYOnly;
  const denomY = concordant + discordant + tiesXOnly;
  const denomSq = denomX * denomY;
  if (denomSq <= 0) return 0;
  const tau = (concordant - discordant) / Math.sqrt(denomSq);
  return Number(Math.max(-1, Math.min(1, tau)).toFixed(6));
}

export function kendallTauToEllipticalRho(tau: number): number {
  if (!Number.isFinite(tau) || tau < -1 || tau > 1) {
    throw new RangeError(`tau must be in [-1, 1], got ${tau}`);
  }
  const rho = Math.sin(0.5 * Math.PI * tau);
  return Number(Math.max(-1, Math.min(1, rho)).toFixed(6));
}

function isMatrixSpd(mat: readonly (readonly number[])[], jitter: number): boolean {
  const n = mat.length;
  const lMat = Array.from({ length: n }, () => new Float64Array(n));
  for (let i = 0; i < n; i++) {
    for (let j = 0; j <= i; j++) {
      let s = mat[i]![j]! - (i === j ? jitter : 0);
      for (let k = 0; k < j; k++) {
        s -= lMat[i]![k]! * lMat[j]![k]!;
      }
      if (i === j) {
        if (s <= 0 || !Number.isFinite(s)) return false;
        lMat[i]![j] = Math.sqrt(s);
      } else {
        lMat[i]![j] = s / lMat[j]![j]!;
      }
    }
  }
  return true;
}

function shrinkCorrPsd(
  corr: readonly (readonly number[])[],
  minEig = 1e-4,
): { readonly matrix: number[][]; readonly lambdaUsed: number } {
  const n = corr.length;
  if (n === 0 || corr.some((row) => row.length !== n)) {
    throw new RangeError("corr must be a non-empty square matrix");
  }
  const sym = Array.from({ length: n }, () => new Array<number>(n).fill(0));
  for (let i = 0; i < n; i++) {
    sym[i]![i] = 1;
    for (let j = i + 1; j < n; j++) {
      const val = 0.5 * (corr[i]![j]! + corr[j]![i]!);
      if (!Number.isFinite(val) || val < -1 - 1e-9 || val > 1 + 1e-9) {
        throw new RangeError(`Correlation entries must be finite in [-1, 1], got ${val}`);
      }
      const c = Math.max(-1, Math.min(1, val));
      sym[i]![j] = c;
      sym[j]![i] = c;
    }
  }
  if (isMatrixSpd(sym, minEig)) {
    return { matrix: sym, lambdaUsed: 0 };
  }
  let lo = 0;
  let hi = 1;
  for (let iter = 0; iter < 32; iter++) {
    const mid = 0.5 * (lo + hi);
    const cand = sym.map((row, i) => row.map((v, j) => (i === j ? 1 : (1 - mid) * v)));
    if (isMatrixSpd(cand, minEig)) hi = mid;
    else lo = mid;
  }
  const out = sym.map((row, i) => row.map((v, j) => (i === j ? 1 : (1 - hi) * v)));
  return { matrix: out, lambdaUsed: hi };
}

function projectBoxCappedSimplex(
  v: readonly number[],
  upperBounds: readonly number[],
  totalCap: number,
): number[] {
  const clipped = v.map((val, i) => Math.max(0, Math.min(upperBounds[i]!, val)));
  const sumClip = clipped.reduce((a, b) => a + b, 0);
  if (sumClip <= totalCap + 1e-12) return clipped;
  let lo = 0;
  let hi = Math.max(0, ...v);
  for (let iter = 0; iter < 60; iter++) {
    const tau = 0.5 * (lo + hi);
    let s = 0;
    for (let i = 0; i < v.length; i++) {
      s += Math.max(0, Math.min(upperBounds[i]!, v[i]! - tau));
    }
    if (s > totalCap) lo = tau;
    else hi = tau;
  }
  const tauFinal = 0.5 * (lo + hi);
  return v.map((val, i) => Math.max(0, Math.min(upperBounds[i]!, val - tauFinal)));
}

function solveQuadraticKellyTs(
  mu: readonly number[],
  sigma: readonly (readonly number[])[],
  upperBounds: readonly number[],
  totalCap: number,
): number[] {
  const n = mu.length;
  if (n === 0 || mu.every((m) => m <= 0)) return new Array<number>(n).fill(0);
  let frobSq = 0;
  for (let i = 0; i < n; i++) {
    for (let j = 0; j < n; j++) {
      const s = sigma[i]![j]!;
      frobSq += s * s;
    }
  }
  const step = 1 / (Math.sqrt(frobSq) + 1e-9);
  let f = new Array<number>(n).fill(0);
  for (let iter = 0; iter < 500; iter++) {
    const cand = new Array<number>(n);
    for (let i = 0; i < n; i++) {
      let s = 0;
      for (let j = 0; j < n; j++) s += sigma[i]![j]! * f[j]!;
      cand[i] = f[i]! + step * (mu[i]! - s);
    }
    const fNext = projectBoxCappedSimplex(cand, upperBounds, totalCap);
    let diffSq = 0;
    for (let i = 0; i < n; i++) {
      const d = fNext[i]! - f[i]!;
      diffSq += d * d;
    }
    f = fNext;
    if (Math.sqrt(diffSq) < 1e-11) break;
  }
  return f;
}

export function computeCorrelatedMultiBetKelly(
  legs: readonly CorrelatedKellyLegInput[],
  corrMatrix: readonly (readonly number[])[],
  options: CorrelatedKellyOptions = {},
): CorrelatedMultiBetKellyResult {
  const n = legs.length;
  if (n === 0) throw new RangeError("legs must be non-empty");
  const fractional = options.fractional ?? 0.25;
  const maxSingle = options.maxSingleFraction ?? 0.05;
  const maxTotal = options.maxTotalFraction ?? 0.2;
  const minEig = options.minEig ?? 1e-4;
  if (fractional <= 0 || fractional > 1 || maxSingle <= 0 || maxTotal <= 0) {
    throw new RangeError("Invalid fractional or cap options");
  }
  const { matrix: corrPsd, lambdaUsed } = shrinkCorrPsd(corrMatrix, minEig);
  if (corrPsd.length !== n) {
    throw new RangeError("corrMatrix dimension must match legs.length");
  }

  const passMask: boolean[] = [];
  const mu: number[] = [];
  const stds: number[] = [];
  for (const leg of legs) {
    const p = clipProb(leg.prob);
    if (!Number.isFinite(leg.decimalOdds) || leg.decimalOdds <= 1) {
      throw new RangeError(`decimalOdds must be > 1, got ${leg.decimalOdds}`);
    }
    const se = leg.probSe ?? 0;
    if (!Number.isFinite(se) || se < 0) {
      throw new RangeError(`probSe must be >= 0, got ${se}`);
    }
    const edge = p - 1 / leg.decimalOdds;
    const isPass = edge <= 0 || (leg.probSe !== undefined && edge <= se);
    passMask.push(isPass);
    if (isPass) {
      mu.push(0);
    } else {
      const shrink = se > 0 ? (edge * edge) / (edge * edge + se * se) : 1;
      mu.push(shrink * (p * leg.decimalOdds - 1));
    }
    stds.push(leg.decimalOdds * Math.sqrt(p * (1 - p)));
  }

  const sigma = corrPsd.map((row, i) => row.map((r, j) => r * stds[i]! * stds[j]!));
  const diagSigma = sigma.map((row, i) => row.map((v, j) => (i === j ? v : 0)));
  const fullSingle = maxSingle / fractional;
  const fullTotal = maxTotal / fractional;
  const upperBounds = passMask.map((isPass) => (isPass ? 0 : fullSingle));

  const fullCorr = solveQuadraticKellyTs(mu, sigma, upperBounds, fullTotal);
  const fullIndep = solveQuadraticKellyTs(mu, diagSigma, upperBounds, fullTotal);
  const fractions = fullCorr.map((v) => Number(Math.min(maxSingle, fractional * v).toFixed(6)));
  const independentFractions = fullIndep.map((v) => Number(Math.min(maxSingle, fractional * v).toFixed(6)));

  let portMean = 0;
  let portVar = 0;
  for (let i = 0; i < n; i++) {
    portMean += mu[i]! * fractions[i]!;
    for (let j = 0; j < n; j++) {
      portVar += fractions[i]! * sigma[i]![j]! * fractions[j]!;
    }
  }
  const totalFraction = fractions.reduce((a, b) => a + b, 0);
  return {
    legIds: legs.map((l) => l.legId),
    fractions,
    independentFractions,
    totalFraction: Number(totalFraction.toFixed(6)),
    expectedLogGrowth: Number((portMean - 0.5 * portVar).toFixed(8)),
    portfolioVariance: Number(portVar.toFixed(8)),
    psdShrinkageLambda: Number(lambdaUsed.toFixed(6)),
    passMask,
  };
}
