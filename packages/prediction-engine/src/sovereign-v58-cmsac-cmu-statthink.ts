/**
 * Phase 138 (Sovereign V58, BK-505..BK-510): CMSAC Research Lab, CMU Stat & DS,
 * CMSACamp, CMU NLP-LLMs & StatThink Sports Analytics Clean-Room TypeScript Bridge
 *
 * Terms & Clean-Room Notices: Scholarly metadata retrieved in compliance with the
 * OpenAlex Terms of Use (https://help.openalex.org/) and arXiv API Terms of Use
 * (https://info.arxiv.org/help/api/index.html; thank you to arXiv for open-access
 * interoperability). Kaggle Big Data Bowl competition datasets (CC BY-NC 4.0) and
 * copyleft/unlicensed repositories are strictly quarantined to clean-room
 * mathematical study (commercial_runtime_allowed: false).
 */

export const SOVEREIGN_V58_CMSAC_CMU_POLICY = {
  version: "GSE_SOVEREIGN_MASTER_ENGINE_V58",
  sourceDomainsSynthesized: 6,
  cataloguedItemsCount: 52,
  unlearnedItemsRemaining: 0,
  externalRestrictedCommercialRuntimeAllowed: false,
  gseProprietaryCleanRoomMathAllowed: true,
} as const;

export interface BattedPassHierarchyResult {
  readonly expectedBattedRate: number;
  readonly rawBattedRate: number;
  readonly ebShrunkBattedRate: number;
  readonly qbRandomEffectOverExpected: number;
}

export interface SwdrSurprisalDisruptionResult {
  readonly preSnapPassProb: number;
  readonly shannonSurprisalBits: number;
  readonly effectiveDisruption: number;
  readonly swdrWeightedCredit: number;
}

export interface ProgressionEntropyResult {
  readonly targetEntropyBits: number;
  readonly readProgressionEntropyBits: number;
  readonly firstReadLockRate: number;
}

export interface LocationScaleSnapTimingResult {
  readonly posteriorMeanSec: number;
  readonly posteriorGammaShapeAlpha: number;
  readonly posteriorVarianceSec2: number;
  readonly snapTimingCv: number;
  readonly expectedHavocRateDelta: number;
}

export interface CircularStepTurnEffortResult {
  readonly scaledArcsinStep: number;
  readonly vonMisesKappa: number;
  readonly circularShiftinessIndex: number;
  readonly positionReSd: number;
  readonly inSituMaxAccelEnvelope: number;
  readonly relativeEffortRatio: number;
}

export interface WpClusterHumilityResult {
  readonly meanPlaysPerGame: number;
  readonly kishDesignEffectDeff: number;
  readonly effectiveSampleSizeNEff: number;
  readonly wp90PctCiWidth: number;
  readonly wpDecisionEdge: number;
  readonly isHumilityTossup: boolean;
  readonly fourthDownVerdict: "HUMILITY_TOSS_UP" | "GO_FOR_IT" | "KICK_OR_PUNT";
}

export interface RaoBlackwellEfficiencyResult {
  readonly rawRate: number;
  readonly raoBlackwellRate: number;
  readonly varianceReductionRatio: number;
}

export interface BiberStylometryResult {
  readonly nominalizationsPer1k: number;
  readonly participialsPer1k: number;
  readonly llmOverbindingPer1k: number;
  readonly concreteFootballPer1k: number;
  readonly sentenceTransitionEntropyBits: number;
  readonly humanScoutAuthenticityScore: number;
}

export interface ConformalPidStepResult {
  readonly covered: number;
  readonly errT: number;
  readonly cumErr: number;
  readonly qNext: number;
}

export interface UniversalSplitLrtResult {
  readonly nTotal: number;
  readonly nEvalD0: number;
  readonly logUStat: number;
  readonly uStatCapped: number;
  readonly anytimeValidPValue: number;
  readonly threshold1OverAlpha: number;
  readonly rejectUnimodalNull: boolean;
}

function roundTo(val: number, decimals: number): number {
  const f = 10 ** decimals;
  return Math.round(val * f) / f;
}

/** BK-494 / BK-505: CMSACamp 2024 Hierarchical Binomial-Logit Batted-Pass Adjuster */
export function computeHierarchicalBattedPassRate(
  passAttempts: number,
  battedBalls: number,
  iayPerAtt: number,
  pocketTimeSec: number,
  rpoPaShare: number,
  qbHeightIn = 75.0,
  priorRate = 0.0195,
  priorStrengthK = 160.0,
): BattedPassHierarchyResult {
  const att = Number.isFinite(passAttempts) ? Math.max(0.0, passAttempts) : 0.0;
  const bVal = Number.isFinite(battedBalls) ? battedBalls : 0.0;
  const bat = Math.max(0.0, Math.min(att, bVal));
  const logit0 = Math.log(Math.max(1e-6, priorRate) / Math.max(1e-6, 1.0 - priorRate));
  const logitX =
    logit0 -
    0.045 * (iayPerAtt - 7.8) -
    0.08 * (pocketTimeSec - 2.4) -
    0.12 * (rpoPaShare - 0.22) -
    0.035 * (qbHeightIn - 75.0);
  const expectedRate = 1.0 / (1.0 + Math.exp(-Math.max(-8.0, Math.min(4.0, logitX))));
  const rawRate = att > 0 ? bat / att : expectedRate;
  const shrunkRate = (bat + priorStrengthK * expectedRate) / (att + priorStrengthK);
  return {
    expectedBattedRate: roundTo(expectedRate, 6),
    rawBattedRate: roundTo(rawRate, 6),
    ebShrunkBattedRate: roundTo(shrunkRate, 6),
    qbRandomEffectOverExpected: roundTo(shrunkRate - expectedRate, 6),
  };
}

/** BK-495 / BK-505: CMSACamp 2025 x Commanders Shannon Surprisal Pass-Rush Disruption */
export function computeShannonSurprisalDisruptionWeight(
  preSnapPassProb: number,
  disrupted: boolean,
  qbFaultSack = false,
): SwdrSurprisalDisruptionResult {
  const p = Math.min(0.985, Math.max(0.05, preSnapPassProb));
  const surprisalBits = -Math.log2(p);
  const effectiveDisruption = disrupted && !qbFaultSack ? 1.0 : 0.0;
  return {
    preSnapPassProb: roundTo(p, 6),
    shannonSurprisalBits: roundTo(surprisalBits, 6),
    effectiveDisruption,
    swdrWeightedCredit: roundTo(effectiveDisruption * surprisalBits, 6),
  };
}

/** BK-496 / BK-506: CMSACamp 2025 PassPredictR QB Progression & Target Choice Entropy */
export function computeQbProgressionTargetEntropy(
  targetCounts: readonly number[],
  readCounts: readonly number[],
): ProgressionEntropyResult {
  const tc = targetCounts.map((v) => Math.max(0.0, v));
  const rc = readCounts.map((v) => Math.max(0.0, v));
  const sumT = Math.max(tc.reduce((a, b) => a + b, 0.0), 1e-9);
  const sumR = Math.max(rc.reduce((a, b) => a + b, 0.0), 1e-9);
  let hTarget = 0.0;
  for (const c of tc) {
    const p = c / sumT;
    if (p > 1e-12) hTarget -= p * Math.log2(p);
  }
  let hRead = 0.0;
  for (const c of rc) {
    const p = c / sumR;
    if (p > 1e-12) hRead -= p * Math.log2(p);
  }
  const firstReadLockRate = rc.length > 0 ? (rc[0] ?? 0.0) / sumR : 1.0;
  return {
    targetEntropyBits: roundTo(hTarget, 6),
    readProgressionEntropyBits: roundTo(hRead, 6),
    firstReadLockRate: roundTo(firstReadLockRate, 6),
  };
}

const MOTION_CLUSTER_PRIORS: Readonly<Record<string, readonly [number, number]>> = {
  jet: [-0.42, 0.28],
  fly: [-0.25, 0.14],
  orbit: [0.12, -0.08],
  glide: [0.24, -0.18],
  shift: [0.35, -0.22],
  neutral: [0.0, 0.0],
};

/** BK-497 / BK-506: Nguyen & Yurko (JRSS-A 2025, arXiv:2502.16313) Location-Scale Snap Timing */
export function computeLocationScaleMultilevelSnapTiming(
  deltasSec: readonly number[],
  motionCluster = "glide",
  qbLogShapeRe = 0.0,
  priorStrengthN0 = 25.0,
): LocationScaleSnapTimingResult {
  const pair = MOTION_CLUSTER_PRIORS[motionCluster.toLowerCase().trim()] ?? [0.0, 0.0];
  const bM = pair[0];
  const gM = pair[1];
  const muPrior = Math.exp(0.95 + bM);
  const alphaPrior = Math.exp(1.55 + gM + qbLogShapeRe);

  const clean = deltasSec.filter((x) => Number.isFinite(x) && x > 0.0);
  const n = clean.length;
  if (n < 2) {
    const varPost = (muPrior * muPrior) / Math.max(alphaPrior, 1e-6);
    const cvPost = 1.0 / Math.sqrt(Math.max(alphaPrior, 1e-6));
    return {
      posteriorMeanSec: roundTo(muPrior, 6),
      posteriorGammaShapeAlpha: roundTo(alphaPrior, 6),
      posteriorVarianceSec2: roundTo(varPost, 6),
      snapTimingCv: roundTo(cvPost, 6),
      expectedHavocRateDelta: roundTo(-0.035 * (cvPost - 0.46), 6),
    };
  }

  const empMean = clean.reduce((a, b) => a + b, 0.0) / n;
  const sumSq = clean.reduce((s, x) => s + (x - empMean) * (x - empMean), 0.0);
  const empVar = Math.max(1e-4, sumSq / (n - 1));
  const empAlpha = Math.min(40.0, Math.max(0.35, (empMean * empMean) / empVar));

  const w = n / (n + priorStrengthN0);
  const muPost = w * empMean + (1.0 - w) * muPrior;
  const alphaPost = Math.exp(w * Math.log(empAlpha) + (1.0 - w) * Math.log(alphaPrior));
  const varPost = (muPost * muPost) / alphaPost;
  const cvPost = 1.0 / Math.sqrt(alphaPost);
  return {
    posteriorMeanSec: roundTo(muPost, 6),
    posteriorGammaShapeAlpha: roundTo(alphaPost, 6),
    posteriorVarianceSec2: roundTo(varPost, 6),
    snapTimingCv: roundTo(cvPost, 6),
    expectedHavocRateDelta: roundTo(-0.035 * (cvPost - 0.46), 6),
  };
}

const POSITION_TURN_SD: Readonly<Record<string, number>> = {
  RB: 0.135,
  TE: 0.3,
  WR: 0.304,
};

function factorial(k: number): number {
  let out = 1.0;
  for (let i = 2; i <= k; i++) out *= i;
  return out;
}

/** BK-498 / BK-507: Circular von Mises Concentration (2507.06122) + Scaled-Arcsin Step-Turn + RB Effort */
export function computeCircularStepTurnAndRbEffort(
  stepYds: number,
  speedYdsS: number,
  accelYdsS2: number,
  cumDistYds: number,
  isRunPlay: boolean,
  position = "RB",
  playerTurnReU = 0.0,
  sMaxYds = 1.25,
  vMaxYdsS = 10.6,
  a0MaxYdsS2 = 8.4,
): CircularStepTurnEffortResult {
  const pos = position.toUpperCase().trim();
  const ratio = Math.min(1.0 - 1e-6, Math.max(1e-6, stepYds / Math.max(0.2, sMaxYds)));
  const sTilde = Math.asin(Math.sqrt(ratio));

  const iRun = isRunPlay ? 1.0 : 0.0;
  const iTe = pos === "TE" ? 1.0 : 0.0;
  const iWr = pos === "WR" ? 1.0 : 0.0;
  const logKappa =
    1.309 +
    0.709 * speedYdsS -
    0.094 * accelYdsS2 -
    0.015 * cumDistYds +
    0.044 * iRun +
    0.064 * iTe -
    0.134 * iWr +
    playerTurnReU;
  const kappa = Math.exp(Math.max(-4.0, Math.min(8.0, logKappa)));

  let a1Ratio = 0.0;
  if (kappa < 1e-4) {
    a1Ratio = 0.5 * kappa;
  } else if (kappa < 3.5) {
    let i0 = 0.0;
    let i1 = 0.0;
    for (let m = 0; m < 14; m++) {
      const fm = factorial(m);
      const pTerm = (0.25 * kappa * kappa) ** m;
      i0 += pTerm / (fm * fm);
      i1 += (0.5 * kappa * pTerm) / (fm * factorial(m + 1));
    }
    a1Ratio = i1 / Math.max(i0, 1e-12);
  } else {
    a1Ratio = 1.0 - 1.0 / (2.0 * kappa) - 1.0 / (8.0 * kappa * kappa);
  }
  const circularShiftiness = Math.max(0.0, Math.min(1.0, 1.0 - a1Ratio));
  const aEnv = a0MaxYdsS2 * Math.max(0.08, 1.0 - speedYdsS / Math.max(4.0, vMaxYdsS));
  const effortRatio = Math.min(1.0, Math.max(0.0, Math.max(0.0, accelYdsS2) / aEnv));

  return {
    scaledArcsinStep: roundTo(sTilde, 6),
    vonMisesKappa: roundTo(kappa, 6),
    circularShiftinessIndex: roundTo(circularShiftiness, 6),
    positionReSd: POSITION_TURN_SD[pos] ?? 0.2,
    inSituMaxAccelEnvelope: roundTo(aEnv, 6),
    relativeEffortRatio: roundTo(effortRatio, 6),
  };
}

/** BK-498 / BK-507: Nguyen et al. (Sci. Rep. 2025) Fractional Tackles */
export function computeFractionalTacklesCredit(
  carrierForwardVelPre: number,
  defenderVelDeltas: readonly number[],
): number[] {
  const v0 = Math.max(0.25, carrierForwardVelPre);
  const halts = defenderVelDeltas.map((dv) => Math.max(0.0, dv));
  const totalHalt = halts.reduce((a, b) => a + b, 0.0);
  if (totalHalt <= 1e-9) return halts.map(() => 0.0);
  const cappedFraction = Math.min(1.0, totalHalt / v0);
  return halts.map((h) => roundTo(cappedFraction * (h / totalHalt), 6));
}

/** BK-499 / BK-508: Brill, Yurko & Wyner (arXiv:2406.16171v5) Cluster N_eff & WP Humility Gate */
export function computeClusterEffectiveSampleSizeAndWpHumility(
  nTotalPlays: number,
  nGames: number,
  intraGameCorrRho: number,
  wpGo: number,
  wpKickOrPunt: number,
): WpClusterHumilityResult {
  const g = Math.max(1, Math.trunc(nGames));
  const n = Math.max(g, Math.trunc(nTotalPlays));
  const mBar = n / g;
  const rho = Math.min(0.99, Math.max(0.0, intraGameCorrRho));
  const deff = 1.0 + Math.max(0.0, mBar - 1.0) * rho;
  const nEff = n / deff;
  const pMid = Math.min(0.98, Math.max(0.02, 0.5 * (wpGo + wpKickOrPunt)));
  const stateVarScale = Math.sqrt(4.0 * pMid * (1.0 - pMid));
  const ci90HalfWidth = 0.0315 * stateVarScale * Math.sqrt(2600.0 / Math.max(150.0, nEff));
  const wpDiff = wpGo - wpKickOrPunt;
  const isHumilityTossup = Math.abs(wpDiff) < ci90HalfWidth;
  const fourthDownVerdict = isHumilityTossup ? "HUMILITY_TOSS_UP" : wpDiff > 0 ? "GO_FOR_IT" : "KICK_OR_PUNT";
  return {
    meanPlaysPerGame: roundTo(mBar, 3),
    kishDesignEffectDeff: roundTo(deff, 4),
    effectiveSampleSizeNEff: roundTo(nEff, 2),
    wp90PctCiWidth: roundTo(2.0 * ci90HalfWidth, 5),
    wpDecisionEdge: roundTo(wpDiff, 5),
    isHumilityTossup,
    fourthDownVerdict,
  };
}

/** BK-499 / BK-508: Daly-Grafstein & Bornn Rao-Blackwellized Efficiency Shrinkage */
export function computeRaoBlackwellShrunkEfficiency(
  realizedBinaryOutcomes: readonly number[],
  conditionalExpectedProbs: readonly number[],
  priorMean = 0.21,
  priorK = 20.0,
): RaoBlackwellEfficiencyResult {
  const n = conditionalExpectedProbs.length;
  if (n === 0) {
    return { rawRate: roundTo(priorMean, 6), raoBlackwellRate: roundTo(priorMean, 6), varianceReductionRatio: 1.0 };
  }
  const q = conditionalExpectedProbs.map((v) => Math.min(0.999, Math.max(0.001, v)));
  const yLenMatch = realizedBinaryOutcomes.length === n;
  const rawMean = yLenMatch ? realizedBinaryOutcomes.reduce((a, b) => a + b, 0.0) / n : priorMean;
  const rbMean = q.reduce((a, b) => a + b, 0.0) / n;
  let sumResid = 0.0;
  if (yLenMatch) {
    for (let i = 0; i < n; i++) {
      sumResid += (realizedBinaryOutcomes[i] ?? 0.0) - (q[i] ?? 0.0);
    }
  }
  const shrunkSkillResid = yLenMatch ? sumResid / (n + priorK) : 0.0;
  const rbShrunk = Math.min(
    0.99,
    Math.max(0.01, (n * rbMean + priorK * priorMean) / (n + priorK) + 0.35 * shrunkSkillResid),
  );
  const rbVar = q.reduce((s, v) => s + (v - rbMean) * (v - rbMean), 0.0) / n;
  const meanBernoulliCondVar = q.reduce((s, v) => s + v * (1.0 - v), 0.0) / n;
  const bernoulliVar = meanBernoulliCondVar + rbVar;
  return {
    rawRate: roundTo(rawMean, 6),
    raoBlackwellRate: roundTo(rbShrunk, 6),
    varianceReductionRatio: roundTo(rbVar / Math.max(bernoulliVar, 1e-9), 6),
  };
}

const LLM_OVERBINDING_SET = new Set([
  "delve", "delving", "underscores", "pivotal", "tapestry", "testament",
  "moreover", "furthermore", "consequently", "notably", "crucially", "multifaceted",
]);

const CONCRETE_FOOTBALL_SET = new Set([
  "snap", "snaps", "dropback", "pocket", "blitz", "motion", "yard", "yards",
  "tackle", "sack", "route", "box", "wind", "dome", "injury", "practice",
  "quarterback", "rush", "target", "targets", "redzone", "pressure", "coverage",
]);

/** BK-500 / BK-509: CMU Stat & DS NLP-LLMs Biber Stylometry & Sentence-Transition Entropy */
export function computeBiberStylometricAndSentenceTransitionScore(text: string): BiberStylometryResult {
  const words = text.match(/[A-Za-z']+/g) ?? [];
  const nW = Math.max(1, words.length);
  const scale = 1000.0 / nW;
  const lw = words.map((w) => w.toLowerCase());

  let nomCount = 0;
  let partCount = 0;
  let llmCount = 0;
  let fbCount = 0;
  for (const w of lw) {
    if (w.length >= 7 && (w.endsWith("tion") || w.endsWith("ment") || w.endsWith("ness") || w.endsWith("ity"))) {
      nomCount += 1;
    }
    if (w.length >= 6 && w.endsWith("ing")) {
      partCount += 1;
    }
    if (LLM_OVERBINDING_SET.has(w)) llmCount += 1;
    if (CONCRETE_FOOTBALL_SET.has(w)) fbCount += 1;
  }

  const nominalizations = nomCount * scale;
  const participials = partCount * scale;
  const llmOverbind = llmCount * scale;
  const concreteFb = fbCount * scale;

  const sents = text.split(/[.!?]+/).map((s) => s.trim()).filter((s) => s.length > 0);
  const states: number[] = [];
  for (const s of sents) {
    const sl = s.toLowerCase();
    if (sl.includes("if ") || sl.includes("unless") || sl.includes("risk") || sl.includes("cap") || sl.includes("gate") || sl.includes("pass")) {
      states.push(2);
    } else if (sl.includes("because") || sl.includes("due to") || sl.includes("forces") || sl.includes("drives") || sl.includes("via") || sl.includes("when")) {
      states.push(1);
    } else if (/\d/.test(s)) {
      states.push(0);
    } else {
      states.push(3);
    }
  }

  const trans = new Array<number>(16).fill(0);
  let totalTr = 0;
  for (let i = 0; i + 1 < states.length; i++) {
    const a = states[i] ?? 0;
    const b = states[i + 1] ?? 0;
    const idx = a * 4 + b;
    trans[idx] = (trans[idx] ?? 0) + 1;
    totalTr += 1;
  }
  let markovEntropy = 0.0;
  if (totalTr > 0) {
    for (const c of trans) {
      const p = c / totalTr;
      if (p > 1e-12) markovEntropy -= p * Math.log2(p);
    }
  }

  const rawLogit =
    0.95 +
    0.028 * concreteFb +
    0.22 * markovEntropy -
    0.018 * Math.max(0.0, nominalizations - 45.0) -
    0.095 * llmOverbind;
  const humanAuthenticity = 1.0 / (1.0 + Math.exp(-Math.max(-8.0, Math.min(8.0, rawLogit))));
  return {
    nominalizationsPer1k: roundTo(nominalizations, 4),
    participialsPer1k: roundTo(participials, 4),
    llmOverbindingPer1k: roundTo(llmOverbind, 4),
    concreteFootballPer1k: roundTo(concreteFb, 4),
    sentenceTransitionEntropyBits: roundTo(markovEntropy, 4),
    humanScoutAuthenticityScore: roundTo(humanAuthenticity, 6),
  };
}

/** BK-501 / BK-510: CMU Stat Conformal PID Quantile Controller */
export function stepConformalPidQuantile(
  qT: number,
  absResidualT: number,
  alpha = 0.1,
  lrEta = 0.85,
  kiGain = 0.08,
  kdGain = 0.04,
  cumErrPrev = 0.0,
  prevErr = 0.0,
  stepT = 1,
): ConformalPidStepResult {
  const covered = absResidualT <= qT ? 1.0 : 0.0;
  const errT = (1.0 - covered) - alpha;
  const cumErr = cumErrPrev + errT;
  const tScale = Math.sqrt(Math.max(1.0, stepT));
  const iTerm = kiGain * Math.tanh(cumErr / tScale);
  const dTerm = kdGain * (errT - prevErr);
  const qNext = Math.max(0.5, qT + lrEta * errT + iTerm + dTerm);
  return {
    covered,
    errT: roundTo(errT, 6),
    cumErr: roundTo(cumErr, 6),
    qNext: roundTo(qNext, 6),
  };
}

function lgammaLanczos(z: number): number {
  const g = 7;
  const p = [
    0.99999999999980993,
    676.5203681218851,
    -1259.1392167224028,
    771.32342877765313,
    -176.61502916214059,
    12.507343278686905,
    -0.13857109526572012,
    9.9843695780195716e-6,
    1.5056327351493116e-7,
  ];
  let x = p[0] ?? 1.0;
  for (let i = 1; i < g + 2; i++) {
    x += (p[i] ?? 0.0) / (z + i - 1.0);
  }
  const t = z + g - 0.5;
  return 0.5 * Math.log(2.0 * Math.PI) + (z - 0.5) * Math.log(t) - t + Math.log(x);
}

/** BK-502 / BK-510: Wasserman-Ramdas (PNAS 2020) Universal Inference Split-LRT */
export function computeWassermanRamdasUniversalSplitLrt(
  samples: readonly number[],
  alpha = 0.05,
): UniversalSplitLrtResult {
  const arr = samples.map((v) => Math.min(0.985, Math.max(0.015, v)));
  const n = arr.length;
  if (n < 10) {
    return {
      nTotal: n,
      nEvalD0: Math.ceil(n / 2),
      logUStat: 0.0,
      uStatCapped: 1.0,
      anytimeValidPValue: 1.0,
      threshold1OverAlpha: roundTo(1.0 / alpha, 4),
      rejectUnimodalNull: false,
    };
  }
  const d0: number[] = [];
  const d1: number[] = [];
  for (let i = 0; i < n; i++) {
    const val = arr[i] ?? 0.5;
    if (i % 2 === 0) d0.push(val);
    else d1.push(val);
  }

  const fitBetaMom = (x: readonly number[], floor: number): readonly [number, number] => {
    const len = Math.max(1, x.length);
    const meanRaw = x.reduce((a, b) => a + b, 0.0) / len;
    const m = Math.min(0.96, Math.max(0.04, meanRaw));
    const varRaw = x.reduce((s, v) => s + (v - meanRaw) * (v - meanRaw), 0.0) / len;
    const v = Math.min(m * (1.0 - m) * 0.92, Math.max(1e-4, varRaw));
    const conc = Math.max(1.1, (m * (1.0 - m)) / v - 1.0);
    return [Math.max(floor, m * conc), Math.max(floor, (1.0 - m) * conc)];
  };

  const logBetaPdf = (x: number, a: number, b: number): number => {
    const logB = lgammaLanczos(a) + lgammaLanczos(b) - lgammaLanczos(a + b);
    return (a - 1.0) * Math.log(x) + (b - 1.0) * Math.log(1.0 - x) - logB;
  };

  let bestLl0 = -1e18;
  const [a0Mom, b0Mom] = fitBetaMom(d0, 1.0);
  const gridVals = [1.0, 1.25, 1.6, 2.2, 3.2, 5.0, 8.0];
  const candidates: Array<readonly [number, number]> = [[a0Mom, b0Mom]];
  for (const ag of gridVals) {
    for (const bg of gridVals) candidates.push([ag, bg]);
  }
  for (const [ac, bc] of candidates) {
    let ll = 0.0;
    for (const xv of d0) ll += logBetaPdf(xv, ac, bc);
    if (ll > bestLl0) bestLl0 = ll;
  }

  const lowCount = d1.filter((v) => v < 0.45).length;
  const piLow = Math.min(0.9, Math.max(0.1, lowCount / Math.max(1, d1.length)));
  const lowD1 = lowCount >= 3 ? d1.filter((v) => v < 0.45) : d1.slice(0, Math.max(3, Math.floor(d1.length / 2)));
  const hiCount = d1.filter((v) => v >= 0.45).length;
  const hiD1 = hiCount >= 3 ? d1.filter((v) => v >= 0.45) : d1.slice(Math.floor(d1.length / 2));
  const [aLo, bLo] = fitBetaMom(lowD1, 0.45);
  const [aHi, bHi] = fitBetaMom(hiD1, 0.45);

  let llAltD0 = 0.0;
  for (const xv of d0) {
    const fMix = piLow * Math.exp(logBetaPdf(xv, aLo, bLo)) + (1.0 - piLow) * Math.exp(logBetaPdf(xv, aHi, bHi));
    llAltD0 += Math.log(Math.max(fMix, 1e-30));
  }
  const logU = llAltD0 - bestLl0;
  const uCapped = Math.exp(Math.min(60.0, Math.max(-60.0, logU)));
  const pVal = Math.min(1.0, 1.0 / Math.max(uCapped, 1e-30));
  return {
    nTotal: n,
    nEvalD0: d0.length,
    logUStat: roundTo(logU, 5),
    uStatCapped: roundTo(Math.min(1e9, uCapped), 4),
    anytimeValidPValue: roundTo(pVal, 8),
    threshold1OverAlpha: roundTo(1.0 / alpha, 4),
    rejectUnimodalNull: logU >= Math.log(1.0 / alpha),
  };
}
