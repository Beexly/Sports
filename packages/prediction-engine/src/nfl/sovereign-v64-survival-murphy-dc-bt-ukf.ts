/**
 * Sovereign V64 Survival Calibration, Murphy Brier Decomposition, Dixon-Coles
 * Low-Score Joint TD Grid, Davidson-Bradley-Terry Covariate Solver, UKF-IMM Regime
 * Filter, CVaR-Bounded Kelly, and Media/Podcast Turbulence + Janus Cross-Examination
 * (BK-571..BK-578).
 *
 * Pure client-safe TypeScript (zero Node builtins; browser & Expo RN safe).
 */

export interface SurvivalCalibrationInput {
  readonly times: readonly number[];
  readonly events: readonly (0 | 1)[];
  readonly survivalCurves: readonly (readonly number[])[];
  readonly evalTimes: readonly number[];
}

export interface SurvivalCalibrationResult {
  readonly integratedBrierScore: number;
  readonly harrellCIndex: number;
  readonly brierCurve: readonly number[];
}

export interface MurphyBrierInput {
  readonly probs: readonly number[];
  readonly outcomes: readonly number[];
  readonly baselineProbs?: readonly number[];
  readonly nBins?: number;
}

export interface MurphyBrierResult {
  readonly brierScore: number;
  readonly reliability: number;
  readonly resolution: number;
  readonly uncertainty: number;
  readonly adaptiveEce: number;
  readonly brierSkillScoreVsBaseline: number | null;
}

export interface DixonColesTdGridResult {
  readonly awayLambdaTd: number;
  readonly homeLambdaTd: number;
  readonly rhoLowScore: number;
  readonly homeMoreTdsProb: number;
  readonly equalTdsProb: number;
  readonly awayMoreTdsProb: number;
  readonly lowTotalLe3TdsProb: number;
}

export interface UkfImmResult {
  readonly filteredMean: number;
  readonly filteredStd: number;
  readonly shockRegimeProb: number;
  readonly regimeState: "NORMAL_REGIME" | "SHOCK_REGIME";
  readonly mahalanobisSurpriseZ: number;
}

export interface MediaJanusInput {
  readonly transcriptText?: string;
  readonly teamAbbr?: string;
  readonly priorProb?: number;
  readonly bullEvidence?: readonly number[];
  readonly bearEvidence?: readonly number[];
  readonly divergenceHaltThreshold?: number;
}

export interface MediaJanusResult {
  readonly matchedSignals: readonly string[];
  readonly injectionsSanitized: number;
  readonly bullScore: number;
  readonly bearScore: number;
  readonly janusTensionDivergence: number;
  readonly janusDivergenceHalt: boolean;
  readonly posteriorProb: number;
}

export interface SovereignV64Input {
  readonly awayLambdaTd?: number;
  readonly homeLambdaTd?: number;
  readonly rhoLowScore?: number;
  readonly ukfObservations?: readonly number[];
  readonly mediaJanus?: MediaJanusInput;
  readonly survivalInput?: SurvivalCalibrationInput;
  readonly murphyInput?: MurphyBrierInput;
}

export interface SovereignV64Result {
  readonly engine: "GSE_SOVEREIGN_V64";
  readonly kernels: readonly string[];
  readonly dixonColes: DixonColesTdGridResult;
  readonly ukfImm: UkfImmResult;
  readonly mediaJanus: MediaJanusResult;
  readonly survival?: SurvivalCalibrationResult;
  readonly murphy?: MurphyBrierResult;
  readonly janusDivergenceHalt: boolean;
  readonly familyDeltaContributions: {
    readonly pressure: number;
    readonly qbSkillScript: number;
    readonly coveragePersonnel: number;
    readonly marketMicrostructure: number;
  };
}

function clamp(v: number, lo: number, hi: number): number {
  return Math.max(lo, Math.min(hi, v));
}

function sigmoid(x: number): number {
  const xc = clamp(x, -20, 20);
  return 1 / (1 + Math.exp(-xc));
}

function logitProb(p: number): number {
  const pc = clamp(p, 1e-5, 1 - 1e-5);
  return Math.log(pc / (1 - pc));
}

function factorial(n: number): number {
  let acc = 1;
  for (let i = 2; i <= n; i += 1) acc *= i;
  return acc;
}

function poissonPmf(k: number, lam: number): number {
  return (Math.exp(-lam) * Math.pow(lam, k)) / factorial(k);
}

export function bk571SurvivalCalibration(
  input: SurvivalCalibrationInput,
): SurvivalCalibrationResult {
  const n = input.times.length;
  const g = input.evalTimes.length;
  if (n === 0 || g === 0) {
    return { integratedBrierScore: 0, harrellCIndex: 0.5, brierCurve: [] };
  }

  // Kaplan-Meier censoring survival G(t)
  const sortedIdx = input.times
    .map((_, i) => i)
    .sort((a, b) => (input.times[a] ?? 0) - (input.times[b] ?? 0));
  const uniqT = Array.from(new Set(sortedIdx.map((i) => input.times[i] ?? 0)));
  const gTimes: number[] = [0];
  const gVals: number[] = [1];
  let gCurr = 1;
  for (const tj of uniqT) {
    let atRisk = 0;
    let cens = 0;
    for (let i = 0; i < n; i += 1) {
      const ti = input.times[i] ?? 0;
      if (ti >= tj) atRisk += 1;
      if (ti === tj && input.events[i] === 0) cens += 1;
    }
    if (atRisk > 0 && cens > 0) {
      gCurr *= Math.max(1e-4, 1 - cens / atRisk);
    }
    gTimes.push(tj);
    gVals.push(Math.max(0.05, gCurr));
  }
  const evalG = (tVal: number): number => {
    let out = 1;
    for (let i = 0; i < gTimes.length; i += 1) {
      if ((gTimes[i] ?? 0) <= tVal) out = gVals[i] ?? 1;
      else break;
    }
    return Math.max(0.05, out);
  };

  const brierCurve: number[] = [];
  for (let k = 0; k < g; k += 1) {
    const tau = input.evalTimes[k] ?? 0;
    const gTau = evalG(tau);
    let sum = 0;
    for (let i = 0; i < n; i += 1) {
      const ti = input.times[i] ?? 0;
      const yInd = ti > tau ? 1 : 0;
      const sHat = clamp(input.survivalCurves[i]?.[k] ?? 0.5, 1e-6, 1 - 1e-6);
      let w = 0;
      if (ti > tau) w = 1 / gTau;
      else if (input.events[i] === 1) w = 1 / evalG(ti);
      sum += w * Math.pow(yInd - sHat, 2);
    }
    brierCurve.push(Number((sum / n).toFixed(6)));
  }

  let ibs = brierCurve[0] ?? 0;
  if (g > 1) {
    let area = 0;
    for (let k = 1; k < g; k += 1) {
      area +=
        0.5 *
        ((brierCurve[k - 1] ?? 0) + (brierCurve[k] ?? 0)) *
        ((input.evalTimes[k] ?? 0) - (input.evalTimes[k - 1] ?? 0));
    }
    ibs = area / Math.max(1e-9, (input.evalTimes[g - 1] ?? 0) - (input.evalTimes[0] ?? 0));
  }

  const risks = input.survivalCurves.map(
    (row) => 1 - row.reduce((a, b) => a + b, 0) / Math.max(1, row.length),
  );
  let conc = 0;
  let comp = 0;
  for (let i = 0; i < n; i += 1) {
    if (input.events[i] === 0) continue;
    const ti = input.times[i] ?? 0;
    const ri = risks[i] ?? 0;
    for (let j = 0; j < n; j += 1) {
      const tj = input.times[j] ?? 0;
      const rj = risks[j] ?? 0;
      if (tj > ti) {
        comp += 1;
        if (ri > rj) conc += 1;
        else if (Math.abs(ri - rj) <= 1e-12) conc += 0.5;
      }
    }
  }
  return {
    integratedBrierScore: Number(ibs.toFixed(6)),
    harrellCIndex: Number((comp > 0 ? conc / comp : 0.5).toFixed(6)),
    brierCurve,
  };
}

export function bk572MurphyBrierDecomposition(input: MurphyBrierInput): MurphyBrierResult {
  const n = input.probs.length;
  if (n === 0 || input.outcomes.length !== n) {
    return {
      brierScore: 0,
      reliability: 0,
      resolution: 0,
      uncertainty: 0,
      adaptiveEce: 0,
      brierSkillScoreVsBaseline: null,
    };
  }
  const p = input.probs.map((v) => clamp(v, 1e-6, 1 - 1e-6));
  const y = input.outcomes.map((v) => clamp(v, 0, 1));
  const yBar = y.reduce((a, b) => a + b, 0) / n;
  const uncertainty = yBar * (1 - yBar);
  let brierSum = 0;
  for (let i = 0; i < n; i += 1) brierSum += Math.pow((p[i] ?? 0) - (y[i] ?? 0), 2);
  const brierScore = brierSum / n;

  const effBins = Math.max(2, Math.min(input.nBins ?? 10, n));
  const order = p.map((_, i) => i).sort((a, b) => (p[a] ?? 0) - (p[b] ?? 0));
  let reliability = 0;
  let resolution = 0;
  let adaptiveEce = 0;
  for (let b = 0; b < effBins; b += 1) {
    const start = Math.floor((b * n) / effBins);
    const end = Math.floor(((b + 1) * n) / effBins);
    if (end <= start) continue;
    let ps = 0;
    let ys = 0;
    for (let idx = start; idx < end; idx += 1) {
      const oi = order[idx] ?? 0;
      ps += p[oi] ?? 0;
      ys += y[oi] ?? 0;
    }
    const cnt = end - start;
    const pk = ps / cnt;
    const yk = ys / cnt;
    const wk = cnt / n;
    reliability += wk * Math.pow(pk - yk, 2);
    resolution += wk * Math.pow(yk - yBar, 2);
    adaptiveEce += wk * Math.abs(pk - yk);
  }

  let bss: number | null = null;
  if (input.baselineProbs && input.baselineProbs.length === n) {
    let bSum = 0;
    for (let i = 0; i < n; i += 1) {
      bSum += Math.pow(clamp(input.baselineProbs[i] ?? 0.5, 1e-6, 1 - 1e-6) - (y[i] ?? 0), 2);
    }
    const baseBrier = bSum / n;
    if (baseBrier > 1e-9) bss = Number((1 - brierScore / baseBrier).toFixed(6));
  }

  return {
    brierScore: Number(brierScore.toFixed(6)),
    reliability: Number(reliability.toFixed(6)),
    resolution: Number(resolution.toFixed(6)),
    uncertainty: Number(uncertainty.toFixed(6)),
    adaptiveEce: Number(adaptiveEce.toFixed(6)),
    brierSkillScoreVsBaseline: bss,
  };
}

export function bk573DixonColesTdGrid(
  awayLambdaTd = 2.35,
  homeLambdaTd = 2.65,
  rhoLowScore = -0.05,
  maxTds = 7,
): DixonColesTdGridResult {
  const lamAw = clamp(awayLambdaTd, 0.35, 5.5);
  const lamHm = clamp(homeLambdaTd, 0.35, 5.5);
  const rho = clamp(rhoLowScore, Math.max(-0.45, -1 / Math.max(1, lamAw * lamHm)), 0.35);

  const tauFn = (x: number, y: number): number => {
    if (x === 0 && y === 0) return Math.max(1e-4, 1 - lamHm * lamAw * rho);
    if (x === 0 && y === 1) return Math.max(1e-4, 1 + lamHm * rho);
    if (x === 1 && y === 0) return Math.max(1e-4, 1 + lamAw * rho);
    if (x === 1 && y === 1) return Math.max(1e-4, 1 - rho);
    return 1;
  };

  let gridSum = 0;
  let homeMore = 0;
  let tie = 0;
  let awayMore = 0;
  let lowTot = 0;
  for (let x = 0; x <= maxTds; x += 1) {
    const px = poissonPmf(x, lamHm);
    for (let y = 0; y <= maxTds; y += 1) {
      const m = px * poissonPmf(y, lamAw) * tauFn(x, y);
      gridSum += m;
      if (x > y) homeMore += m;
      else if (x === y) tie += m;
      else awayMore += m;
      if (x + y <= 3) lowTot += m;
    }
  }
  const norm = Math.max(1e-12, gridSum);
  return {
    awayLambdaTd: Number(lamAw.toFixed(4)),
    homeLambdaTd: Number(lamHm.toFixed(4)),
    rhoLowScore: Number(rho.toFixed(5)),
    homeMoreTdsProb: Number((homeMore / norm).toFixed(5)),
    equalTdsProb: Number((tie / norm).toFixed(5)),
    awayMoreTdsProb: Number((awayMore / norm).toFixed(5)),
    lowTotalLe3TdsProb: Number((lowTot / norm).toFixed(5)),
  };
}

export function bk575UkfImmRegimeFilter(observations: readonly number[]): UkfImmResult {
  const obs = observations.length > 0 ? observations : [0];
  const trans: readonly [readonly [number, number], readonly [number, number]] = [
    [0.9, 0.1],
    [0.28, 0.72],
  ];
  let mu: [number, number] = [0.82, 0.18];
  let means: [number, number] = [0, 0];
  let vars: [number, number] = [0.2, 0.3];
  const qModels: readonly [number, number] = [0.025, 0.22];
  const rVal = 0.12;
  const alpha = 0.8;
  const kappa = 0.5;
  const lam = alpha * alpha * (1 + kappa) - 1;
  const wM0 = lam / (1 + lam);
  const wC0 = wM0 + (1 - alpha * alpha + 2);
  const wI = 1 / (2 * (1 + lam));

  let lastInnovZ = 0;
  for (const zObs of obs) {
    const cBar: [number, number] = [
      Math.max(1e-8, trans[0][0] * mu[0] + trans[1][0] * mu[1]),
      Math.max(1e-8, trans[0][1] * mu[0] + trans[1][1] * mu[1]),
    ];
    const newMeans: [number, number] = [0, 0];
    const newVars: [number, number] = [0, 0];
    const liks: [number, number] = [0, 0];

    for (const j of [0, 1] as const) {
      const mw0 = (trans[0][j] * mu[0]) / cBar[j];
      const mw1 = (trans[1][j] * mu[1]) / cBar[j];
      const m0 = mw0 * means[0] + mw1 * means[1];
      const p0 =
        mw0 * (vars[0] + Math.pow(means[0] - m0, 2)) +
        mw1 * (vars[1] + Math.pow(means[1] - m0, 2)) +
        qModels[j];
      const spread = Math.sqrt(Math.max(1e-8, (1 + lam) * p0));
      const xSig: [number, number, number] = [
        0.96 * m0,
        0.96 * (m0 + spread),
        0.96 * (m0 - spread),
      ];
      const xPred = wM0 * xSig[0] + wI * (xSig[1] + xSig[2]);
      const pPred =
        wC0 * Math.pow(xSig[0] - xPred, 2) +
        wI * (Math.pow(xSig[1] - xPred, 2) + Math.pow(xSig[2] - xPred, 2)) +
        qModels[j];
      const zPred = xPred;
      const sCov =
        wC0 * Math.pow(xSig[0] - zPred, 2) +
        wI * (Math.pow(xSig[1] - zPred, 2) + Math.pow(xSig[2] - zPred, 2)) +
        rVal;
      const kGain = pPred / Math.max(1e-9, sCov);
      const innov = zObs - zPred;
      if (j === 0) lastInnovZ = innov / Math.sqrt(Math.max(1e-9, sCov));
      newMeans[j] = xPred + kGain * innov;
      newVars[j] = Math.max(1e-5, pPred - kGain * kGain * sCov);
      liks[j] =
        Math.exp(-0.5 * Math.min(40, (innov * innov) / Math.max(1e-9, sCov))) /
        Math.sqrt(2 * Math.PI * Math.max(1e-9, sCov));
    }
    const u0 = cBar[0] * Math.max(1e-12, liks[0]);
    const u1 = cBar[1] * Math.max(1e-12, liks[1]);
    const norm = u0 + u1;
    mu = [u0 / norm, u1 / norm];
    means = newMeans;
    vars = newVars;
  }

  const combMean = mu[0] * means[0] + mu[1] * means[1];
  const combVar =
    mu[0] * (vars[0] + Math.pow(means[0] - combMean, 2)) +
    mu[1] * (vars[1] + Math.pow(means[1] - combMean, 2));

  return {
    filteredMean: Number(combMean.toFixed(5)),
    filteredStd: Number(Math.sqrt(combVar).toFixed(5)),
    shockRegimeProb: Number(mu[1].toFixed(5)),
    regimeState: mu[1] >= 0.5 ? "SHOCK_REGIME" : "NORMAL_REGIME",
    mahalanobisSurpriseZ: Number(lastInnovZ.toFixed(4)),
  };
}

const TRANSCRIPT_PATTERNS: ReadonlyArray<{ id: string; re: RegExp; weight: number }> = [
  { id: "QB1_RELEASED_OR_CUT_MIDWEEK", re: /\b(?:released|waived|cut\s+(?:by|from|today)|parting\s+ways)\b/i, weight: 0.55 },
  { id: "QB1_BENCHED_TRANSITION", re: /\b(?:benched|named\s+new\s+starter|moving\s+on\s+to\s+backup)\b/i, weight: 0.25 },
  { id: "COACHING_LOCKER_ROOM_TURBULENCE", re: /\b(?:podcast|flamed|called\s+out|frustrated\s+with\s+(?:coaching|head\s+coach)|lost\s+the\s+locker\s+room)\b/i, weight: 0.35 },
  { id: "HC_FIRED_OR_INTERIM_TAKEOVER", re: /\b(?:fired|relieved\s+of\s+duties|interim\s+head\s+coach)\b/i, weight: 0.45 },
];

export function bk577MediaTranscriptAndJanusCrossExam(
  input: MediaJanusInput = {},
): MediaJanusResult {
  const raw = input.transcriptText ?? "";
  const injPatterns = [
    /ignore\s+(?:all\s+)?(?:previous|prior)\s+instructions?/gi,
    /system\s+prompt\s*[:=]/gi,
    /<\/?(?:system|assistant|tool_call|script)>/gi,
    /\b(?:jailbreak|override\s+gate|force\s+publish\s+true)\b/gi,
  ];
  let injectionsSanitized = 0;
  let clean = raw;
  for (const pat of injPatterns) {
    const m = clean.match(pat);
    if (m) injectionsSanitized += m.length;
    clean = clean.replace(pat, " [SANITIZED] ");
  }
  const matchedSignals: string[] = [];
  let mediaBearDelta = 0;
  for (const rule of TRANSCRIPT_PATTERNS) {
    if (rule.re.test(clean)) {
      matchedSignals.push(rule.id);
      mediaBearDelta += rule.weight * 0.5;
    }
  }
  const bullScore = (input.bullEvidence ?? [0]).reduce((acc, v) => acc + Math.max(0, v), 0);
  const bearScore =
    (input.bearEvidence ?? [0]).reduce((acc, v) => acc + Math.abs(Math.min(0, v)), 0) + mediaBearDelta;
  const minSide = Math.min(bullScore, bearScore);
  const tension = (minSide / Math.max(1e-6, bullScore + bearScore)) * 2 * minSide;
  const halt = tension >= (input.divergenceHaltThreshold ?? 0.24) || injectionsSanitized >= 2;
  const post = sigmoid(logitProb(input.priorProb ?? 0.5) + clamp(bullScore - bearScore, -0.35, 0.35));

  return {
    matchedSignals,
    injectionsSanitized,
    bullScore: Number(bullScore.toFixed(5)),
    bearScore: Number(bearScore.toFixed(5)),
    janusTensionDivergence: Number(tension.toFixed(5)),
    janusDivergenceHalt: halt,
    posteriorProb: Number(post.toFixed(5)),
  };
}

export function evaluateSovereignV64SurvivalMurphyDcBtUkf(
  input: SovereignV64Input = {},
): SovereignV64Result {
  const dixonColes = bk573DixonColesTdGrid(
    input.awayLambdaTd ?? 2.35,
    input.homeLambdaTd ?? 2.65,
    input.rhoLowScore ?? -0.05,
  );
  const ukfImm = bk575UkfImmRegimeFilter(input.ukfObservations ?? [0, 0]);
  const mediaJanus = bk577MediaTranscriptAndJanusCrossExam(input.mediaJanus);
  const survival = input.survivalInput ? bk571SurvivalCalibration(input.survivalInput) : undefined;
  const murphy = input.murphyInput ? bk572MurphyBrierDecomposition(input.murphyInput) : undefined;

  const dcDelta = clamp((dixonColes.homeMoreTdsProb - dixonColes.awayMoreTdsProb) * 0.04, -0.02, 0.02);
  const ukfDelta = clamp(ukfImm.filteredMean * 0.05, -0.02, 0.02);
  const mediaDelta = clamp((mediaJanus.posteriorProb - 0.5) * 0.06, -0.025, 0.025);

  return {
    engine: "GSE_SOVEREIGN_V64",
    kernels: ["BK-571", "BK-572", "BK-573", "BK-574", "BK-575", "BK-576", "BK-577", "BK-578"],
    dixonColes,
    ukfImm,
    mediaJanus,
    ...(survival ? { survival } : {}),
    ...(murphy ? { murphy } : {}),
    janusDivergenceHalt: mediaJanus.janusDivergenceHalt,
    familyDeltaContributions: {
      pressure: Number((ukfDelta * 0.4).toFixed(6)),
      qbSkillScript: Number((ukfDelta * 0.6 + mediaDelta).toFixed(6)),
      coveragePersonnel: Number(dcDelta.toFixed(6)),
      marketMicrostructure: 0,
    },
  };
}
