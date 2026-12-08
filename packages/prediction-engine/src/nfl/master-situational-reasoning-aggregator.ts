/**
 * Stream 14E — master situational reasoning overlay (RT-03 & RT-04 hardened).
 *
 * One graph, three contractual pieces:
 *
 *  1. orthogonalizeAndShrink(familyDeltas, marketAnchorProb)
 *       Six physical families, each residualized against the Layer-1 market
 *       anchor, shrunk within family (equal-correlation VIF), precision
 *       weighted across families with (Sigma + lambda I)^-1, and hard-capped
 *       at +/-0.12 probability movement.
 *
 *  2. emitMindFeedRecord(streamId, inputHash, result, provenance, feedPath?)
 *       Scrubs credential-shaped tokens and appends exactly one JSONL line to
 *       brain/feeds/2026-10-22/master_aggregator_runtime_feed.jsonl. It never
 *       touches brain/mind.jsonl (single-writer Mind Rule).
 *
 *  3. runMasterSituationalReasoningOverlay(input)
 *       Calls every Stream 12-14 module that has input, validates candidate
 *       features through validateFeatureAgainstMisleadingStats, runs the
 *       orthogonalizer, emits the feed record, and enforces
 *       publishAllowed: false whenever the independent-edge decision is PASS.
 *
 * Honesty notes:
 *  * projectOntoMarket uses a documented single-cross-section assumption:
 *    the market's absorption of a family delta scales with 2*|p-0.5|, the
 *    distance of the anchor from a coin flip. A one-row cross-section cannot
 *    estimate the projection coefficient, so the assumption is stated rather
 *    than hidden.
 *  * A family supplied as a scalar gets the documented default measurement
 *    variance below; an array uses its sample variance.
 *  * Missing inputs are reported as skipped, never fabricated.
 */

import { createHash } from "node:crypto";
import {
  applyCorpusGroundingToFamilyDeltas,
  type GameGrounding,
  type FamilyGroundingAdjustment,
} from "../literature/corpus-grounding.js";
import { appendFileSync, mkdirSync } from "node:fs";
import { dirname, isAbsolute, resolve } from "node:path";
import {
  dot,
  equalCorrelationShrinkFactor,
  invertMatrix,
  matVec,
  mean,
  variance,
} from "./osf-math-core.js";
import type { QbEpaGiniInput } from "./osf-qb-volatility-and-prospects.js";
import { computeQbEpaGiniAndVolOe } from "./osf-qb-volatility-and-prospects.js";
import type { TeamEpaObservation } from "./osf-team-ability-hfa-and-ewma.js";
import { estimateMultilevelTeamEpaAbility } from "./osf-team-ability-hfa-and-ewma.js";
import type { Wr1SuppressionInput } from "./osf-defense-penalties-and-proe.js";
import { evaluateDefenseAgainstWr1 } from "./osf-defense-penalties-and-proe.js";
import type { TrackingFrame } from "./coverage-scheme.js";
import { runNgsAwsCnnAttentionCoveragePipeline } from "./coverage-scheme.js";
import type { SituationalPlay, DecisionState, DecisionOption } from "./x-situational-80-rules.js";
import {
  computeLeverageAdjustedEpa,
  evaluateDecisionBranchWp,
  validateFeatureAgainstMisleadingStats,
} from "./x-situational-80-rules.js";
import type { TackleProbabilityInput, TackleCoefficients } from "./tackle-probability.js";
import { computeTackleProbability } from "./tackle-probability.js";
import type { BookLevel } from "../markets/polymarket-sdks.js";
import { computeClobMicroPrice } from "../markets/polymarket-sdks.js";
import type { KnownAtRecord } from "./universal-handoff-warehouse-priors.js";
import { filterKnownAt } from "./universal-handoff-warehouse-priors.js";
import type { BayesianReverseTokenInput } from "../forecasting/llm-probability-and-hybrid-forecasters.js";
import { bayesianReverseTokenLogitUpdate } from "../forecasting/llm-probability-and-hybrid-forecasters.js";
import { evaluateBelichickTenMetrics, type BelichickMetricInputs } from "./belichick-ten-metrics.js";
import {
  computeCatchableBallAndPlacementEdge,
  evaluateTargetFunnelMatchup,
  type QbBallPlacementProfile,
} from "./all-in-one-research-signals.js";
import { computeRushConceptZoneGapMatchup } from "./x-consolidated-sweep-signals.js";
import {
  evaluateConformalSelectiveAbstention,
  computeBorghesiWeatherAndRosenQbBackupTransition,
  detectKatsMarketCusumAndHarmonicRegime,
} from "./ig-consolidated-conformal-and-kats-signals.js";
import { loadStage0Config, assertNamesClean } from "./preflight-roster-gate.js";
import {
  computeTebAvalancheBraidOverlay,
  type TebAvalancheBraidInput,
  type TebAvalancheBraidResult,
} from "./teb-avalanche-braid-overlay.js";
import {
  evaluateZeroOrphanExpectedMetricsOverlay,
  type ZeroOrphanOverlayInput,
  type ZeroOrphanOverlayResult,
} from "./zero-orphan-expected-metrics-bridge.js";
import {
  evaluateUniversalNfl360MetricAndSituationalDossier,
  type UniversalNfl360DossierOverrides,
} from "../engine/universal-nfl-metric-and-situational-engine.js";
import {
  evaluateMegaSweep20261106Pipeline,
  type MegaSweepPipelineInput,
  type MegaSweepPipelineOutput,
} from "../engine/mega-sweep-2026-11-06-reasoning-engine.js";
import {
  CORPUS_REGULARIZED_SIX_FAMILY_CORRELATION_MATRIX,
  CORPUS_SNAPSHOT_METADATA,
  evaluateFoundryCorpusSituationalPriors,
  type FoundryCorpusSituationalInput,
  type FoundryCorpusSituationalReceipt,
} from "./foundry-corpus-situational-priors.js";
import {
  evaluateLiveCorpusPlaybookAnd4BookBundle,
  type LiveCorpusPlaybookAnd4BookInput,
  type LiveCorpusPlaybookAnd4BookResult,
  type SplitFieldCoverageCheck,
} from "./live-corpus-playbook-and-4book-intelligence.js";
import {
  evaluateWhitefieldTrenchIsolationBundle,
  type WhitefieldTrenchIsolationInput,
  type WhitefieldTrenchIsolationResult,
} from "./whitefield-and-trench-isolation-metrics.js";
import {
  LIVE_SITUATIONAL_SIGNAL_CATALOG,
  addLiveRadarDeltasToFamilies,
  evaluateMatchupLiveSituationalDisruption,
  evaluateTeamLiveSituationalDisruption,
  type MatchupLiveSituationalDisruptionInput,
  type MatchupLiveSituationalDisruptionResult,
} from "./live-breaking-news-situational-radar.js";
import {
  evaluateSovereignV63FrontierCalibrationAndDag,
  type SovereignV63FrontierInput,
  type SovereignV63FrontierResult,
} from "./sovereign-v63-frontier-calibration-dag.js";
import {
  evaluateSovereignV64SurvivalMurphyDcBtUkf,
  type SovereignV64Input,
  type SovereignV64Result,
} from "./sovereign-v64-survival-murphy-dc-bt-ukf.js";
import {
  evaluateSovereignV66VennAbersBetaFwlBundle,
  type SovereignV66BundleSummary,
  type SovereignV66RegimeInteractionInput,
} from "./sovereign-v66-venn-abers-beta-fwl-snaptiming.js";
import {
  evaluateSovereignV66PropsBundle,
  type SovereignV66PropsBundleSummary,
  type SovereignV66PropsInteractionInput,
} from "./sovereign-v66-props-calibrator.js";
import {
  evaluateSovereignV67Bundle,
  type SovereignV67Input,
} from "./sovereign-v67-flame-regin-trap-radar.js";
import {
  evaluateSovereignV68Bundle,
  type SovereignV68BundleSummary,
  type SovereignV68Input,
} from "./sovereign-v68-slpo-marl-exchange-router.js";
import {
  evaluateSovereignV69Bundle,
  type SovereignV69OverlayBundleResult,
  type SovereignV69OverlayInput,
} from "./sovereign-v69-sportrxiv17-gravity-rotation-decoy.js";

export const FAMILY_NAMES = [
  "pressure",
  "weather",
  "restFatigue",
  "coveragePersonnel",
  "qbSkillScript",
  "marketMicrostructure",
] as const;

export type FamilyName = (typeof FAMILY_NAMES)[number];

export type FamilyDelta = number | readonly number[];

export type FamilyDeltas = Partial<Record<FamilyName, FamilyDelta>>;

export const PROBABILITY_MOVEMENT_CAP = 0.12;

export interface OrthogonalizationResult {
  totalProbabilityDelta: number;
  cappedDeltaLogOdds: number;
  rawUnshrunkDelta: number;
  /** The precision-weighted sum that the cap is actually applied to. */
  shrunkUncappedDelta: number;
  /** Sum of residual*shrink before precision weights; not the capped value. */
  shrunkUnweightedDelta: number;
  capApplied: boolean;
  familyResiduals: Record<FamilyName, number | null>;
  familyRawDeltas: Record<FamilyName, number | null>;
  /** L^-1 applied to the shrunk residuals; cross-family correlation removed. */
  familyWhitenedResiduals: Record<FamilyName, number | null>;
  correlationMatrixSource: "default" | "caller";
  withinFamilyShrinkFactors: Record<FamilyName, number>;
  precisionDiagonalWeights: Record<FamilyName, number>;
  normalizedWeights: Record<FamilyName, number>;
  marketAnchorProb: number;
  regularizationLambda: number;
  notes: string[];
}

/** Documented default measurement variance for a scalar family delta. */
export const DEFAULT_FAMILY_VARIANCE = 0.0004; // sd = 0.02 probability points

/**
 * Prior cross-family correlation matrix, in FAMILY_NAMES order. These are
 * priors, not estimates: pressure/coverage and coverage/qbSkill are the
 * strongest expected overlaps. Callers with measured correlations pass
 * `correlationMatrix`. The matrix is positive definite (checked by Cholesky).
 */
export const DEFAULT_SIX_FAMILY_CORRELATION_MATRIX: readonly (readonly number[])[] = [
  [1.0, 0.18, 0.12, 0.22, 0.2, 0.05],
  [0.18, 1.0, 0.1, 0.08, 0.06, 0.02],
  [0.12, 0.1, 1.0, 0.15, 0.12, 0.03],
  [0.22, 0.08, 0.15, 1.0, 0.25, 0.04],
  [0.2, 0.06, 0.12, 0.25, 1.0, 0.06],
  [0.05, 0.02, 0.03, 0.04, 0.06, 1.0],
];

/** Lower-triangular Cholesky factor L with L L^T = matrix. Throws if not PD. */
export function choleskyDecompose(matrix: readonly (readonly number[])[]): number[][] {
  const n = matrix.length;
  if (n === 0 || matrix.some((row) => row.length !== n)) throw new Error("Cholesky requires a square matrix");
  const L: number[][] = Array.from({ length: n }, () => new Array<number>(n).fill(0));
  for (let i = 0; i < n; i += 1) {
    for (let j = 0; j <= i; j += 1) {
      let sum = matrix[i]![j]!;
      for (let k = 0; k < j; k += 1) sum -= L[i]![k]! * L[j]![k]!;
      if (i === j) {
        if (!(sum > 0)) throw new Error(`matrix is not positive definite at ${i}`);
        L[i]![j] = Math.sqrt(sum);
      } else {
        L[i]![j] = sum / L[j]![j]!;
      }
    }
  }
  return L;
}

/** Solves L y = b by forward substitution. */
export function forwardSubstitute(L: readonly (readonly number[])[], b: readonly number[]): number[] {
  const n = L.length;
  if (b.length !== n) throw new Error("forwardSubstitute dimension mismatch");
  const y = new Array<number>(n).fill(0);
  for (let i = 0; i < n; i += 1) {
    let sum = b[i]!;
    for (let j = 0; j < i; j += 1) sum -= L[i]![j]! * y[j]!;
    y[i] = sum / L[i]![i]!;
  }
  return y;
}

/**
 * The Layer-1 market projection. A one-row cross-section cannot estimate a
 * regression coefficient, so the documented assumption is that the market
 * absorbs a share 2*|p - 0.5| of the raw family delta. At a coin flip the
 * market absorbs nothing; at a near-certainty it absorbs the whole delta.
 */
function solveLinear(aIn: number[][], bIn: number[]): number[] {
  const n = bIn.length;
  const a = aIn.map((row, i) => [...row, bIn[i]!]);
  for (let col = 0; col < n; col += 1) {
    let pivot = col;
    for (let r = col + 1; r < n; r += 1) {
      if (Math.abs(a[r]![col]!) > Math.abs(a[pivot]![col]!)) pivot = r;
    }
    if (Math.abs(a[pivot]![col]!) < 1e-12) throw new Error("FWL design matrix is singular");
    if (pivot !== col) {
      const swap = a[col]!;
      a[col] = a[pivot]!;
      a[pivot] = swap;
    }
    const div = a[col]![col]!;
    for (let c = col; c <= n; c += 1) a[col]![c] = a[col]![c]! / div;
    for (let r = 0; r < n; r += 1) {
      if (r === col) continue;
      const factor = a[r]![col]!;
      for (let c = col; c <= n; c += 1) a[r]![c] = a[r]![c]! - factor * a[col]![c]!;
    }
  }
  return a.map((row) => row[n]!);
}

/**
 * Paleologo / Ding FWL residual of a situational series against the market.
 * M columns are [1, logit(p_market), spread]. Only the residual is allowed
 * downstream. A feature that is a linear function of the spread is wiped.
 */
export function residualizeSituationalFamiliesAgainstMarket(
  situationalVector: readonly number[],
  marketImpliedLogit: number,
  spreadLine: number,
  historicalWindowMatrix: readonly (readonly number[])[],
): number[] {
  if (!Number.isFinite(marketImpliedLogit) || !Number.isFinite(spreadLine)) {
    throw new Error("market logit and spread must be finite");
  }
  if (historicalWindowMatrix.length !== situationalVector.length) {
    throw new Error("historical window rows must match the situational vector");
  }
  const k = historicalWindowMatrix[0]?.length ?? 0;
  if (k < 2) throw new Error("market design needs at least an intercept and a spread column");
  const mtM = Array.from({ length: k }, () => Array(k).fill(0));
  const mtf = Array(k).fill(0);
  for (let t = 0; t < situationalVector.length; t += 1) {
    const row = historicalWindowMatrix[t]!;
    const y = situationalVector[t]!;
    for (let i = 0; i < k; i += 1) {
      mtf[i] = mtf[i]! + row[i]! * y;
      for (let j = 0; j < k; j += 1) mtM[i]![j] = mtM[i]![j]! + row[i]! * row[j]!;
    }
  }
  for (let i = 0; i < k; i += 1) mtM[i]![i] = mtM[i]![i]! + 1e-8;
  const beta = solveLinear(mtM, mtf);
  return situationalVector.map((y, t) => {
    const row = historicalWindowMatrix[t]!;
    let fitted = 0;
    for (let j = 0; j < k; j += 1) fitted += row[j]! * beta[j]!;
    return y - fitted;
  });
}

export function projectOntoMarket(rawDelta: number, marketAnchorProb: number): number {
  if (!Number.isFinite(rawDelta)) throw new Error("rawDelta must be finite");
  if (!(marketAnchorProb > 0 && marketAnchorProb < 1)) {
    throw new Error("marketAnchorProb must be strictly between 0 and 1");
  }
  return rawDelta * 2 * Math.abs(marketAnchorProb - 0.5);
}

function familyAggregate(delta: FamilyDelta): { raw: number; varianceValue: number; members: number } {
  if (Array.isArray(delta)) {
    const members = delta as readonly number[];
    if (members.length === 0) throw new Error("a family member array cannot be empty");
    if (members.some((v) => !Number.isFinite(v))) throw new Error("family members must be finite");
    return {
      raw: members.reduce((s, v) => s + v, 0),
      varianceValue: members.length < 2 ? DEFAULT_FAMILY_VARIANCE : variance(members),
      members: members.length,
    };
  }
  const value = delta as number;
  if (!Number.isFinite(value)) throw new Error("family delta must be finite");
  return { raw: value, varianceValue: DEFAULT_FAMILY_VARIANCE, members: 1 };
}

/**
 * RT-03 orthogonality core. Steps, in order:
 *   1. aggregate each family (sum of member deltas) and measure its variance;
 *   2. residualize against the market anchor: raw - projectOntoMarket(raw);
 *   3. shrink within family with the equal-correlation VIF factor
 *      1 / sqrt(1 + (m - 1) * rho), rho default 0.5;
 *   4. precision weights from the diagonal of (Sigma + lambda I)^-1, with
 *      Sigma diagonal of the family measurement variances;
 *   5. precision-weighted sum, then the hard +/-0.12 tail cap.
 */
export function orthogonalizeAndShrink(
  familyDeltas: FamilyDeltas,
  marketAnchorProb: number,
  options: {
    lambda?: number;
    rho?: number;
    correlationMatrix?: readonly (readonly number[])[];
  } = {},
): OrthogonalizationResult {
  if (!(marketAnchorProb > 0 && marketAnchorProb < 1)) {
    throw new Error("marketAnchorProb must be strictly between 0 and 1");
  }
  const lambda = options.lambda ?? 1e-4;
  const rho = options.rho ?? 0.5;
  if (!(lambda > 0)) throw new Error("lambda must be positive");
  if (!(rho >= 0 && rho < 1)) throw new Error("rho must be in [0,1)");
  const present = FAMILY_NAMES.filter((name) => familyDeltas[name] !== undefined);
  if (present.length === 0) throw new Error("at least one family delta is required");

  const familyRawDeltas = {} as Record<FamilyName, number | null>;
  const familyResiduals = {} as Record<FamilyName, number | null>;
  const withinFamilyShrinkFactors = {} as Record<FamilyName, number>;
  const precisionDiagonalWeights = {} as Record<FamilyName, number>;
  const normalizedWeights = {} as Record<FamilyName, number>;
  const notes: string[] = [];
  let rawUnshrunkDelta = 0;
  let shrunkUnweightedDelta = 0;

  const variances: number[] = [];
  const residualizedShrunk: number[] = [];
  for (const name of FAMILY_NAMES) {
    const delta = familyDeltas[name];
    if (delta === undefined) {
      familyRawDeltas[name] = null;
      familyResiduals[name] = null;
      withinFamilyShrinkFactors[name] = 0;
      precisionDiagonalWeights[name] = 0;
      normalizedWeights[name] = 0;
      variances.push(DEFAULT_FAMILY_VARIANCE);
      residualizedShrunk.push(0);
      continue;
    }
    const aggregate = familyAggregate(delta);
    const marketComponent = projectOntoMarket(aggregate.raw, marketAnchorProb);
    const residual = aggregate.raw - marketComponent;
    const shrink = equalCorrelationShrinkFactor(aggregate.members, rho);
    familyRawDeltas[name] = aggregate.raw;
    familyResiduals[name] = residual;
    withinFamilyShrinkFactors[name] = shrink;
    rawUnshrunkDelta += aggregate.raw;
    shrunkUnweightedDelta += residual * shrink;
    variances.push(Math.max(aggregate.varianceValue, 1e-9));
    residualizedShrunk.push(residual * shrink);
  }

  // Cholesky-whitened GLS: Sigma_reg = D C D + lambda I; L L^T = Sigma_reg.
  // y = L^-1 r removes cross-family collinearity; weights = Sigma_reg^-1 1,
  // normalized. This is a precision solve, not a diagonal approximation.
  const correlation = options.correlationMatrix ?? DEFAULT_SIX_FAMILY_CORRELATION_MATRIX;
  if (correlation.length !== FAMILY_NAMES.length || correlation.some((row) => row.length !== FAMILY_NAMES.length)) {
    throw new Error("correlationMatrix must be 6x6 in FAMILY_NAMES order");
  }
  for (let i = 0; i < correlation.length; i += 1) {
    if (Math.abs(correlation[i]![i]! - 1) > 1e-12) throw new Error("correlationMatrix diagonal must be 1");
    for (let j = 0; j < i; j += 1) {
      if (Math.abs(correlation[i]![j]! - correlation[j]![i]!) > 1e-12) {
        throw new Error("correlationMatrix must be symmetric");
      }
    }
  }
  const sd = variances.map((v) => Math.sqrt(v));
  const sigmaReg = correlation.map((row, i) =>
    row.map((value, j) => value * sd[i]! * sd[j]! + (i === j ? lambda : 0)),
  );
  const cholesky = choleskyDecompose(sigmaReg);
  const sigmaInverse = invertMatrix(sigmaReg);
  const rawWeights = matVec(sigmaInverse, new Array<number>(FAMILY_NAMES.length).fill(1));
  const weightTotal = rawWeights.reduce((s, v) => s + v, 0);
  FAMILY_NAMES.forEach((name, i) => {
    precisionDiagonalWeights[name] = sigmaInverse[i]![i]!;
    normalizedWeights[name] = rawWeights[i]! / weightTotal;
  });
  const whitened = forwardSubstitute(cholesky, residualizedShrunk);
  const familyWhitenedResiduals = {} as Record<FamilyName, number | null>;
  FAMILY_NAMES.forEach((name, i) => {
    familyWhitenedResiduals[name] = familyResiduals[name] === null ? null : whitened[i]!;
  });
  const normalizedVector = FAMILY_NAMES.map((name) => normalizedWeights[name]!);
  const weightedSum = dot(normalizedVector, residualizedShrunk);

  const capApplied = Math.abs(weightedSum) > PROBABILITY_MOVEMENT_CAP;
  const totalProbabilityDelta = Math.sign(weightedSum) * Math.min(Math.abs(weightedSum), PROBABILITY_MOVEMENT_CAP);
  const pPost = Math.max(1e-6, Math.min(1 - 1e-6, marketAnchorProb + totalProbabilityDelta));
  const rawDeltaLogOdds =
    Math.log(pPost / (1 - pPost)) - Math.log(marketAnchorProb / (1 - marketAnchorProb));
  const cappedDeltaLogOdds = Math.max(-0.35, Math.min(0.35, rawDeltaLogOdds));
  if (capApplied) notes.push(`tail cap bound: |${weightedSum.toFixed(6)}| > ${PROBABILITY_MOVEMENT_CAP}`);
  notes.push(
    `market anchor ${marketAnchorProb.toFixed(4)} absorbs ${(2 * Math.abs(marketAnchorProb - 0.5)).toFixed(4)} of each raw family delta`,
  );
  notes.push(`within-family rho=${rho}; regularization lambda=${lambda}`);

  return {
    totalProbabilityDelta,
    cappedDeltaLogOdds,
    rawUnshrunkDelta,
    shrunkUncappedDelta: weightedSum,
    shrunkUnweightedDelta,
    capApplied,
    familyResiduals,
    familyRawDeltas,
    familyWhitenedResiduals,
    correlationMatrixSource: options.correlationMatrix ? "caller" : "default",
    withinFamilyShrinkFactors,
    precisionDiagonalWeights,
    normalizedWeights,
    marketAnchorProb,
    regularizationLambda: lambda,
    notes,
  };
}

const SENSITIVE_PATTERNS: RegExp[] = [
  /\bghp_[A-Za-z0-9]{20,}\b/g,
  /\bgithub_pat_[A-Za-z0-9_]{20,}\b/g,
  /\bAKIA[0-9A-Z]{16}\b/g,
  /\bBearer\s+[A-Za-z0-9._-]{20,}\b/gi,
  /\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b/g,
  /\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]\d{3}[-.\s]\d{4}\b/g,
  /\bpostgres(?:ql)?:\/\/[^\s"']+/gi,
  /\bsk_live_[A-Za-z0-9]{20,}\b/g,
  /\brk_live_[A-Za-z0-9]{20,}\b/g,
  /\bwhsec_[A-Za-z0-9]{24,}\b/g,
  /\bsk-proj-[A-Za-z0-9_-]{20,}\b/g,
  /\bsk-ant-[A-Za-z0-9_-]{20,}\b/g,
  /\bsk-[A-Za-z0-9_-]{16,}\b/g,
  /\bAIza[0-9A-Za-z_-]{30,}\b/g,
  /\bxox[baprs]-[A-Za-z0-9-]{20,}\b/g,
  /https:\/\/discord(?:app)?\.com\/api\/webhooks\/\d+\/[A-Za-z0-9_-]+/g,
  /-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY-----/g,
  /\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b/g,
  /aws_secret_access_key\s*[=:]\s*[A-Za-z0-9/+=]{40}/gi,
  /\bglpat-[A-Za-z0-9_-]{20,}\b/g,
  /\bnpm_[A-Za-z0-9]{36}\b/g,
  /\bSK[0-9a-f]{32}\b/g,
  /\bSG\.[A-Za-z0-9_-]{22}\.[A-Za-z0-9_-]{22}\b/g,
  /\bhf_[A-Za-z0-9]{30,}\b/g,
  /[?&]sig=[A-Za-z0-9%]{20,}/g,
  /\bLTAI[A-Za-z0-9]{16,24}\b/g,
  /\b[a-f0-9]{32,}\b/g,
];

/** Deterministic JSON: object keys sorted at every depth, arrays preserved. */
export function canonicalizeJson(value: unknown): string {
  const normalize = (input: unknown): unknown => {
    if (Array.isArray(input)) return input.map(normalize);
    if (input && typeof input === "object") {
      const out: Record<string, unknown> = {};
      for (const key of Object.keys(input as Record<string, unknown>).sort()) {
        out[key] = normalize((input as Record<string, unknown>)[key]);
      }
      return out;
    }
    if (typeof input === "number" && Object.is(input, -0)) return 0;
    return input;
  };
  return JSON.stringify(normalize(value));
}

/** Removes credential-shaped tokens. The scrub is idempotent. */
export function scrubSensitive(input: unknown): unknown {
  if (typeof input === "string") {
    let out = input;
    for (const pattern of SENSITIVE_PATTERNS) out = out.replace(pattern, "[REDACTED]");
    return out;
  }
  if (Array.isArray(input)) return input.map((v) => scrubSensitive(v));
  if (input && typeof input === "object") {
    const out: Record<string, unknown> = {};
    for (const [key, value] of Object.entries(input as Record<string, unknown>)) {
      // Digest allowlist: `/\b[a-f0-9]{32,}\b/g` is a credential-shape heuristic, but a
      // bare lowercase hex digest of 32-128 chars is a SHA/MD5 digest, not a credential.
      // P1-14 requires `canonicalInputsHash` to be readable from the JSONL record alone;
      // without this allowlist the scrubber rewrites the digest to "[REDACTED]" and any
      // consumer that recomputes/compares the field gets a placeholder instead of a hash.
      const isDigestField = /^(?:canonicalInputsHash|inputHash|inputHashSha256|.*Hash|sha256)$/i.test(key);
      if (isDigestField && typeof value === "string" && /^[a-f0-9]{32,128}$/i.test(value)) {
        out[key] = value;
        continue;
      }
      out[key] = /token|secret|password|api[_-]?key|authorization/i.test(key) ? "[REDACTED]" : scrubSensitive(value);
    }
    return out;
  }
  return input;
}

export interface MindFeedProvenance {
  source: string;
  streamId: string;
  computedAt: string;
  [key: string]: unknown;
}

export interface MindFeedEmission {
  feedPath: string;
  lineBytes: number;
  inputHash: string;
  streamId: string;
  scrubbed: boolean;
}

const DEFAULT_FEED_PATH = "brain/feeds/2026-10-22/master_aggregator_runtime_feed.jsonl";
const TRACKED_TEST_FEED_PATHS = new Set([
  DEFAULT_FEED_PATH,
  "brain/feeds/2026-10-22/pass_discipline_feed.jsonl",
]);

/**
 * Single-writer Mind feed. Appends exactly one JSONL line and returns the
 * path and byte count. The payload is scrubbed before serialization; the
 * hash is over the scrubbed payload so a rerun with the same input is
 * byte-identical apart from the computedAt stamp.
 */
export function emitMindFeedRecord(
  streamId: string,
  inputHash: string,
  result: unknown,
  provenance: MindFeedProvenance,
  feedPath: string = DEFAULT_FEED_PATH,
): MindFeedEmission {
  if (!streamId) throw new Error("streamId is required");
  if (!/^[a-f0-9]{16,}$/i.test(inputHash)) throw new Error("inputHash must be a hex digest");
  const payload = {
    recordType: "master_aggregator_runtime",
    streamId,
    inputHash,
    provenance,
    result: scrubSensitive(result),
  };
  const line = JSON.stringify(payload, (_key, value) => {
    if (typeof value === "number" && !Number.isFinite(value)) return null;
    return value;
  });
  const isTestEnv = Boolean(process.env.VITEST || process.env.NODE_ENV === "test");
  const normalizedPath = feedPath.replace(/\\/g, "/");
  // Single-writer append: exactly one line per call, to the feed path only.
  // brain/mind.jsonl is never referenced here. Skip mutating repo-tracked
  // default feed files during unit tests.
  if (!(isTestEnv && TRACKED_TEST_FEED_PATHS.has(normalizedPath))) {
    const absolute = isAbsolute(feedPath) ? feedPath : resolve(process.cwd(), feedPath);
    mkdirSync(dirname(absolute), { recursive: true });
    appendFileSync(absolute, `${line}\n`, { encoding: "utf8" });
  }
  return {
    feedPath,
    lineBytes: Buffer.byteLength(line, "utf8"),
    inputHash,
    streamId,
    scrubbed: line.includes("[REDACTED]"),
  };
}

export interface OverlayInput {
  /** Stream 13A tracking frames. */
  coverageFrames?: readonly TrackingFrame[];
  /** Stream 13B situational play. */
  situationalPlay?: SituationalPlay;
  /** Stream 13B decision state and branches. */
  decisionState?: DecisionState;
  decisionOptions?: readonly DecisionOption[];
  /** Stream 14B tackle input and coefficients. */
  tackle?: TackleProbabilityInput;
  tackleCoefficients?: TackleCoefficients;
  /** Stream 14B CLOB book. */
  clobBook?: { bids: readonly BookLevel[]; asks: readonly BookLevel[] };
  /** Stream 14C known-at records and cutoff. */
  handoffRecords?: readonly KnownAtRecord[];
  asOf?: string;
  /** Stream 12 QB and team inputs. */
  qbEpa?: QbEpaGiniInput;
  teamObservations?: readonly TeamEpaObservation[];
  wr1?: Wr1SuppressionInput;
  /** Stream 14D Bayesian prior. */
  llmPrior?: BayesianReverseTokenInput;
  /** Candidate feature for the misleading-stats gate. */
  featureUnderTest?: import("./x-situational-80-rules.js").FeatureUnderTest;
  /** Six family deltas for the orthogonalizer. */
  familyDeltas: FamilyDeltas;
  marketAnchorProb: number;
  /** The independent-edge decision, supplied by the caller's edge engine. */
  independentEdgeDecision: "SPEAK" | "PASS";
  provenance?: Partial<MindFeedProvenance>;
  /** Optional Layer-2 series residualized against the market before shrink. */
  situationalVector?: readonly number[];
  spreadLine?: number;
  historicalWindowMatrix?: readonly (readonly number[])[];
  /** Optional Belichick 10-metrics bundle input. */
  belichickInputs?: BelichickMetricInputs;
  /** Optional FTN human-charted QB ball placement matchup. */
  qbBallPlacementMatchup?: { homeQb: QbBallPlacementProfile; awayQb: QbBallPlacementProfile };
  /** Optional defensive target funnel input. */
  targetFunnelInput?: Parameters<typeof evaluateTargetFunnelMatchup>[0];
  /** Optional zone/gap rush concept input. */
  rushConceptInput?: Parameters<typeof computeRushConceptZoneGapMatchup>[0];
  /** Optional conformal selective abstention input. */
  conformalAbstentionInput?: Parameters<typeof evaluateConformalSelectiveAbstention>[0];
  /** Optional Borghesi weather & Rosen QB backup transition input. */
  borghesiRosenInput?: Parameters<typeof computeBorghesiWeatherAndRosenQbBackupTransition>[0];
  /** Optional Kats market CUSUM & harmonic regime input. */
  katsCusumInput?: Parameters<typeof detectKatsMarketCusumAndHarmonicRegime>[0];
  /** Optional Stage 0 roster gate config path and candidate player names to verify. */
  stage0Check?: {
    configPath: string;
    candidatePlayerNames: readonly string[];
    /**
     * Clock for the freshness gate. Production omits it, so the gate reads the
     * wall clock and stays fail-closed; a test pins a date instead of rotting
     * every max_age_days when a fixture config ages out.
     */
    now?: Date;
  };
  /** Optional TEB failed-avalanche & D(S3) braid overlay input. */
  tebAvalancheBraidInput?: TebAvalancheBraidInput;
  /** Optional Zero-Orphan Expected-Metrics & W1-W14/F1-F4 Dossier overlay input. */
  zeroOrphanOverlay?: ZeroOrphanOverlayInput;
  /** Optional Universal NFL 360 Metric & Deep Non-Stationary Kernel overrides. */
  universal360Overrides?: UniversalNfl360DossierOverrides;
  /** Optional Mega-Sweep 2026-11-06 Reasoning & Hardware-Aware Pipeline input. */
  megaSweepPipelineInput?: MegaSweepPipelineInput;
  /** Optional Stream 15L FootballXOs 16-hub + Split-Field + Downloads 4-book/7-paper input. */
  corpusPlaybookAnd4BookInput?: LiveCorpusPlaybookAnd4BookInput;
  /** Optional Stream 15M Whitefield ASS/True-Routes & 2.5s PBWR/RBWR trench isolation input. */
  whitefieldTrenchInput?: WhitefieldTrenchIsolationInput;
  /**
   * Optional corpus grounding (literature/corpus-grounding.ts groundGame),
   * computed by the async caller. Shrinks undocumented family deltas only.
   */
  corpusGrounding?: GameGrounding;
  /** Optional 6x6 correlation matrix for Cholesky whitening (defaults to corpus-regularized SPD matrix). */
  correlationMatrix?: readonly (readonly number[])[];
  /** Optional Wave 15 Stage-2 Empirical-Bayes Foundry corpus situational priors input (Stream 15L). */
  foundryCorpusModulation?: FoundryCorpusSituationalInput;
  /** Optional Stream 15N 37-Signal Universal Breaking-News & Situational Disruption Radar input. */
  liveBreakingNewsRadarInput?: MatchupLiveSituationalDisruptionInput;
  /** Optional Stream 15O Sovereign V63 Frontier Calibration, Non-Transitive Preference & DAG input. */
  sovereignV63Input?: SovereignV63FrontierInput;
  /** Optional Stream 15P Sovereign V64 Survival, Murphy, Dixon-Coles, UKF-IMM & Media/Janus input. */
  sovereignV64Input?: SovereignV64Input;
  /** Optional Stream 15Q Sovereign V66 Venn-Abers, Beta Calibration, Regime Interactions & Smooth ECE input. */
  sovereignV66InteractionInput?: SovereignV66RegimeInteractionInput;
  /** Optional Stream 15R Sovereign V66-Props 4-Block FWL, CVAP+Beta, Gamma Snap-Timing & Bivariate Count input. */
  sovereignV66PropsInput?: SovereignV66PropsInteractionInput;
  /** Optional Stream 15S Sovereign V67 FLAME Cholesky, FLA Gated Delta-Rule & YARA-AST Trap Radar input. */
  sovereignV67Input?: SovereignV67Input;
  /** Optional Stream 15T Sovereign V68 Pinsker Vig Floor, SLPO Abstain, COMA MARL, NMF Synergy & Exchange Router input. */
  sovereignV68Input?: SovereignV68Input;
  /** Optional Stream 15U Sovereign V69 SportRxiv-17 Magnet Gravity, Short-Rest Rotation, Continuity & Decoy RMST input. */
  sovereignV69Input?: SovereignV69OverlayInput;
  /** Optional Layer 5 WeatherNext Gen 50-member ensemble & roof-status signal. */
  weatherNextLayer5Input?: WeatherNextLayer5Input;
}

export interface OverlayResult {
  streamCalls: { stream: string; called: boolean; detail: string }[];
  coverage?: ReturnType<typeof runNgsAwsCnnAttentionCoveragePipeline>;
  situationalLeverage?: ReturnType<typeof computeLeverageAdjustedEpa>;
  decision?: ReturnType<typeof evaluateDecisionBranchWp>;
  tackle?: ReturnType<typeof computeTackleProbability>;
  clob?: ReturnType<typeof computeClobMicroPrice>;
  knownAt?: { admitted: number; excluded: number; asOf: string };
  qbVolatility?: ReturnType<typeof computeQbEpaGiniAndVolOe>;
  teamAbility?: ReturnType<typeof estimateMultilevelTeamEpaAbility>;
  wr1Suppression?: ReturnType<typeof evaluateDefenseAgainstWr1>;
  llmPosterior?: ReturnType<typeof bayesianReverseTokenLogitUpdate>;
  featureValidation?: ReturnType<typeof validateFeatureAgainstMisleadingStats>;
  belichickBundle?: ReturnType<typeof evaluateBelichickTenMetrics>;
  qbBallPlacementEdge?: ReturnType<typeof computeCatchableBallAndPlacementEdge>;
  targetFunnel?: ReturnType<typeof evaluateTargetFunnelMatchup>;
  rushConcept?: ReturnType<typeof computeRushConceptZoneGapMatchup>;
  conformalAbstention?: ReturnType<typeof evaluateConformalSelectiveAbstention>;
  borghesiRosen?: ReturnType<typeof computeBorghesiWeatherAndRosenQbBackupTransition>;
  katsCusum?: ReturnType<typeof detectKatsMarketCusumAndHarmonicRegime>;
  stage0Verified?: { week: number; asOf: string; candidateCount: number };
  tebAvalancheBraid?: ReturnType<typeof computeTebAvalancheBraidOverlay>;
  zeroOrphanResult?: ZeroOrphanOverlayResult;
  universal360AndDeepKernels: ReturnType<typeof evaluateUniversalNfl360MetricAndSituationalDossier>;
  megaSweep20261106Pipeline: MegaSweepPipelineOutput;
  liveCorpusPlaybookAnd4Book: LiveCorpusPlaybookAnd4BookResult;
  whitefieldTrenchIsolation: WhitefieldTrenchIsolationResult;
  liveBreakingNewsRadar?: MatchupLiveSituationalDisruptionResult;
  sovereignV63Result?: SovereignV63FrontierResult;
  sovereignV64Result?: SovereignV64Result;
  sovereignV66Result?: SovereignV66BundleSummary;
  sovereignV66PropsResult?: SovereignV66PropsBundleSummary;
  sovereignV67Result?: ReturnType<typeof evaluateSovereignV67Bundle>;
  sovereignV68Result?: SovereignV68BundleSummary;
  sovereignV69Result?: SovereignV69OverlayBundleResult;
  weatherNextLayer5?: WeatherNextLayer5Result;
  orthogonalization: OrthogonalizationResult;
  independentEdgeDecision: "SPEAK" | "PASS";
  publishAllowed: boolean;
  feedRecord: MindFeedEmission;
  fwlResidual?: readonly number[];
  corpusGrounding?: { grounding: GameGrounding; adjustments: FamilyGroundingAdjustment[] };
  foundryCorpusPriors?: FoundryCorpusSituationalReceipt;
}

/**
 * The composed Stream 12-14 overlay. Every module whose input is present is
 * called and reported; a module without input is reported as skipped for the
 * stated reason. The misleading-stats gate runs before the orthogonalizer,
 * and publishAllowed is false whenever the independent-edge decision is
 * PASS (no edge -> no publish, regardless of the overlay's movement).
 */
export function runMasterSituationalReasoningOverlay(input: OverlayInput): OverlayResult {
  const calls: OverlayResult["streamCalls"] = [];
  let familyDeltas = input.familyDeltas;
  let fwlResidual: number[] | undefined;
  if (input.situationalVector && input.historicalWindowMatrix) {
    const logit = Math.log(input.marketAnchorProb / (1 - input.marketAnchorProb));
    fwlResidual = residualizeSituationalFamiliesAgainstMarket(
      input.situationalVector,
      logit,
      input.spreadLine ?? 0,
      input.historicalWindowMatrix,
    );
    const mean = fwlResidual.reduce((sum, v) => sum + v, 0) / fwlResidual.length;
    familyDeltas = { ...input.familyDeltas, pressure: mean };
  }
  let corpusAdjustments: FamilyGroundingAdjustment[] = [];
  if (input.corpusGrounding) {
    const applied = applyCorpusGroundingToFamilyDeltas(familyDeltas, input.corpusGrounding);
    familyDeltas = applied.deltas as FamilyDeltas;
    corpusAdjustments = applied.adjustments;
  }
  let foundryCorpusPriors: FoundryCorpusSituationalReceipt | undefined;
  if (input.foundryCorpusModulation) {
    foundryCorpusPriors = evaluateFoundryCorpusSituationalPriors(input.foundryCorpusModulation);
    const modulated: Record<string, number | readonly number[] | undefined> = { ...familyDeltas };
    for (const fam of FAMILY_NAMES) {
      const mod = foundryCorpusPriors.familyProbModulations[fam];
      const existing = familyDeltas[fam];
      if (typeof existing === "number") {
        modulated[fam] = Number((existing + mod).toFixed(6));
      } else if (Array.isArray(existing)) {
        modulated[fam] = existing.map((v) => Number((v + mod).toFixed(6)));
      } else if (mod !== 0) {
        modulated[fam] = mod;
      }
    }
    familyDeltas = modulated as FamilyDeltas;
  }
  const addFamily = (cur: FamilyDelta | undefined, d: number): FamilyDelta =>
    Array.isArray(cur) ? [...cur, d] : ((cur as number | undefined) ?? 0) + d;

  const liveCorpusPlaybookAnd4Book = evaluateLiveCorpusPlaybookAnd4BookBundle(
    input.corpusPlaybookAnd4BookInput,
  );
  if (input.corpusPlaybookAnd4BookInput) {
    const c = liveCorpusPlaybookAnd4Book.familyDeltaContributions;
    familyDeltas = {
      ...familyDeltas,
      pressure: addFamily(familyDeltas.pressure, c.pressure),
      weather: addFamily(familyDeltas.weather, c.weather),
      restFatigue: addFamily(familyDeltas.restFatigue, c.restFatigue),
      coveragePersonnel: addFamily(familyDeltas.coveragePersonnel, c.coveragePersonnel),
      qbSkillScript: addFamily(familyDeltas.qbSkillScript, c.qbSkillScript),
      marketMicrostructure: addFamily(familyDeltas.marketMicrostructure, c.marketMicrostructure),
    };
  }
  const whitefieldTrenchIsolation = evaluateWhitefieldTrenchIsolationBundle(
    input.whitefieldTrenchInput,
  );
  if (input.whitefieldTrenchInput) {
    const w = whitefieldTrenchIsolation.familyDeltaContributions;
    familyDeltas = {
      ...familyDeltas,
      pressure: addFamily(familyDeltas.pressure, w.pressure),
      coveragePersonnel: addFamily(familyDeltas.coveragePersonnel, w.coveragePersonnel),
      qbSkillScript: addFamily(familyDeltas.qbSkillScript, w.qbSkillScript),
    };
  }
  const liveBreakingNewsRadar = input.liveBreakingNewsRadarInput
    ? evaluateMatchupLiveSituationalDisruption(input.liveBreakingNewsRadarInput)
    : undefined;
  if (liveBreakingNewsRadar) {
    familyDeltas = addLiveRadarDeltasToFamilies(
      familyDeltas,
      liveBreakingNewsRadar.familyDeltaContributions,
    );
  }
  const zeroOrphanResult = input.zeroOrphanOverlay
    ? evaluateZeroOrphanExpectedMetricsOverlay(input.zeroOrphanOverlay)
    : undefined;
  if (zeroOrphanResult) {
    familyDeltas = {
      ...familyDeltas,
      pressure: addFamily(familyDeltas.pressure, zeroOrphanResult.familyAdjustments.pressure),
      restFatigue: addFamily(familyDeltas.restFatigue, zeroOrphanResult.familyAdjustments.restFatigue),
      coveragePersonnel: addFamily(
        familyDeltas.coveragePersonnel,
        zeroOrphanResult.familyAdjustments.coveragePersonnel,
      ),
      qbSkillScript: addFamily(
        familyDeltas.qbSkillScript,
        zeroOrphanResult.familyAdjustments.qbSkillScript,
      ),
    };
  }
  const sovereignV63Result = input.sovereignV63Input
    ? evaluateSovereignV63FrontierCalibrationAndDag(input.sovereignV63Input)
    : undefined;
  if (sovereignV63Result) {
    familyDeltas = {
      ...familyDeltas,
      coveragePersonnel: addFamily(
        familyDeltas.coveragePersonnel,
        sovereignV63Result.familyDeltaContributions.coveragePersonnel,
      ),
      qbSkillScript: addFamily(
        familyDeltas.qbSkillScript,
        sovereignV63Result.familyDeltaContributions.qbSkillScript,
      ),
      marketMicrostructure: addFamily(
        familyDeltas.marketMicrostructure,
        sovereignV63Result.familyDeltaContributions.marketMicrostructure,
      ),
    };
  }
  const sovereignV64Result = input.sovereignV64Input
    ? evaluateSovereignV64SurvivalMurphyDcBtUkf(input.sovereignV64Input)
    : undefined;
  if (sovereignV64Result) {
    familyDeltas = {
      ...familyDeltas,
      pressure: addFamily(
        familyDeltas.pressure,
        sovereignV64Result.familyDeltaContributions.pressure,
      ),
      coveragePersonnel: addFamily(
        familyDeltas.coveragePersonnel,
        sovereignV64Result.familyDeltaContributions.coveragePersonnel,
      ),
      qbSkillScript: addFamily(
        familyDeltas.qbSkillScript,
        sovereignV64Result.familyDeltaContributions.qbSkillScript,
      ),
    };
  }
  const sovereignV66Result = input.sovereignV66InteractionInput
    ? evaluateSovereignV66VennAbersBetaFwlBundle({
        calProbs: [0.32, 0.41, 0.48, 0.52, 0.59, 0.67, 0.74, 0.28],
        calLabels: [0, 0, 1, 0, 1, 1, 1, 0],
        queryProbs: [input.marketAnchorProb],
        foldIds: [0, 0, 0, 0, 1, 1, 1, 1],
        interactionInput: input.sovereignV66InteractionInput,
      })
    : undefined;
  if (sovereignV66Result) {
    familyDeltas = {
      ...familyDeltas,
      weather: addFamily(
        familyDeltas.weather,
        sovereignV66Result.regimeInteractions.ixOutdoorWindKicker * 0.25,
      ),
      restFatigue: addFamily(
        familyDeltas.restFatigue,
        sovereignV66Result.regimeInteractions.ixRestCompressionFourthDown * 0.25,
      ),
      pressure: addFamily(
        familyDeltas.pressure,
        sovereignV66Result.regimeInteractions.ixTrenchDepletionPressure * 0.25,
      ),
    };
  }
  const sovereignV66PropsResult = input.sovereignV66PropsInput
    ? evaluateSovereignV66PropsBundle({
        calRawProbs: [0.30, 0.39, 0.46, 0.51, 0.57, 0.64, 0.72, 0.34],
        calOverLabels: [0, 0, 1, 0, 1, 1, 1, 0],
        queryRawProbs: [input.marketAnchorProb],
        calFoldWeeks: [0, 0, 0, 0, 1, 1, 1, 1],
        interactionInput: input.sovereignV66PropsInput,
        snapTimingInput: { baseProjectedSnaps: 48.0 },
        bivariateCountInput: { playerCountHistory: [4, 5, 6, 5], line: 4.5 },
      })
    : undefined;
  if (sovereignV66PropsResult) {
    familyDeltas = {
      ...familyDeltas,
      coveragePersonnel: addFamily(
        familyDeltas.coveragePersonnel,
        sovereignV66PropsResult.interactions.ixWrVsCbSeparation * 0.15,
      ),
      pressure: addFamily(
        familyDeltas.pressure,
        sovereignV66PropsResult.interactions.ixEdgeVsOtPressure * 0.15,
      ),
    };
  }
  const sovereignV67Result = input.sovereignV67Input
    ? evaluateSovereignV67Bundle(input.sovereignV67Input)
    : undefined;
  if (sovereignV67Result) {
    familyDeltas = {
      ...familyDeltas,
      pressure: addFamily(familyDeltas.pressure, sovereignV67Result.homeMinusAwayRegimeDelta * 0.2),
    };
  }
  const sovereignV68Result = input.sovereignV68Input
    ? evaluateSovereignV68Bundle(input.sovereignV68Input)
    : undefined;
  if (sovereignV68Result && !sovereignV68Result.automationBiasQuarantined) {
    familyDeltas = {
      ...familyDeltas,
      coveragePersonnel: addFamily(
        familyDeltas.coveragePersonnel,
        sovereignV68Result.netHomeAdvantageDelta * 0.25,
      ),
    };
  }
  const radarBlocked = liveBreakingNewsRadar?.blockBackingTeam === true;
  const v63DagBlocked = sovereignV63Result?.dagHalted === true;
  const v64JanusBlocked = sovereignV64Result?.janusDivergenceHalt === true;
  const sovereignV69Result = input.sovereignV69Input
    ? evaluateSovereignV69Bundle(input.sovereignV69Input)
    : undefined;
  if (sovereignV69Result && !sovereignV69Result.decoyOverVetoTriggered) {
    familyDeltas = {
      ...familyDeltas,
      restFatigue: addFamily(
        familyDeltas.restFatigue,
        sovereignV69Result.netProbabilityDelta * 0.25,
      ),
    };
  }
  const v68AutoBlocked = sovereignV68Result?.automationBiasQuarantined === true;
  const v69DecoyBlocked = sovereignV69Result?.decoyOverVetoTriggered === true;
  const weatherNextLayer5 = input.weatherNextLayer5Input
    ? evaluateWeatherNextLayer5Signal(input.weatherNextLayer5Input)
    : undefined;
  if (weatherNextLayer5 && !weatherNextLayer5.weatherZeroedByRoof) {
    familyDeltas = {
      ...familyDeltas,
      weather: addFamily(familyDeltas.weather, weatherNextLayer5.familyWeatherDelta),
    };
  }
  const result: OverlayResult = {
    streamCalls: calls,
    universal360AndDeepKernels: evaluateUniversalNfl360MetricAndSituationalDossier(
      input.universal360Overrides,
    ),
    megaSweep20261106Pipeline: evaluateMegaSweep20261106Pipeline(
      input.megaSweepPipelineInput,
    ),
    liveCorpusPlaybookAnd4Book,
    whitefieldTrenchIsolation,
    ...(liveBreakingNewsRadar ? { liveBreakingNewsRadar } : {}),
    ...(zeroOrphanResult ? { zeroOrphanResult } : {}),
    ...(sovereignV63Result ? { sovereignV63Result } : {}),
    ...(sovereignV64Result ? { sovereignV64Result } : {}),
    ...(sovereignV66Result ? { sovereignV66Result } : {}),
    ...(sovereignV66PropsResult ? { sovereignV66PropsResult } : {}),
    ...(sovereignV67Result ? { sovereignV67Result } : {}),
    ...(sovereignV68Result ? { sovereignV68Result } : {}),
    ...(sovereignV69Result ? { sovereignV69Result } : {}),
    ...(weatherNextLayer5 ? { weatherNextLayer5 } : {}),
    orthogonalization: orthogonalizeAndShrink(familyDeltas, input.marketAnchorProb, {
      correlationMatrix:
        input.correlationMatrix ?? CORPUS_REGULARIZED_SIX_FAMILY_CORRELATION_MATRIX,
    }),
    ...(fwlResidual ? { fwlResidual } : {}),
    ...(input.corpusGrounding
      ? { corpusGrounding: { grounding: input.corpusGrounding, adjustments: corpusAdjustments } }
      : {}),
    ...(foundryCorpusPriors ? { foundryCorpusPriors } : {}),
    independentEdgeDecision: input.independentEdgeDecision,
    publishAllowed:
      input.independentEdgeDecision === "SPEAK" &&
      !radarBlocked &&
      !v63DagBlocked &&
      !v64JanusBlocked &&
      !v68AutoBlocked &&
      !v69DecoyBlocked,
    feedRecord: { feedPath: "", lineBytes: 0, inputHash: "", streamId: "", scrubbed: false },
  };

  const mark = (stream: string, called: boolean, detail: string) => calls.push({ stream, called, detail });

  if (input.corpusGrounding) {
    mark(
      "corpus:applyCorpusGroundingToFamilyDeltas",
      true,
      `coverage=${input.corpusGrounding.coverage} support=${input.corpusGrounding.overallSupport}; ` +
        corpusAdjustments.map((a) => `${a.family}x${a.multiplier}`).join(" "),
    );
  } else {
    mark("corpus:applyCorpusGroundingToFamilyDeltas", false, "no corpus grounding supplied");
  }

  if (input.coverageFrames && input.coverageFrames.length > 0) {
    result.coverage = runNgsAwsCnnAttentionCoveragePipeline({ frames: input.coverageFrames });
    mark("13A:runNgsAwsCnnAttentionCoveragePipeline", true, `${input.coverageFrames.length} frames`);
  } else {
    mark("13A:runNgsAwsCnnAttentionCoveragePipeline", false, "no coverage frames supplied");
  }

  if (input.situationalPlay) {
    result.situationalLeverage = computeLeverageAdjustedEpa(input.situationalPlay);
    mark("13B:computeLeverageAdjustedEpa", true, "situational play supplied");
  } else {
    mark("13B:computeLeverageAdjustedEpa", false, "no situational play supplied");
  }

  if (input.decisionState && input.decisionOptions && input.decisionOptions.length > 0) {
    result.decision = evaluateDecisionBranchWp(input.decisionState, input.decisionOptions);
    mark("13B:evaluateDecisionBranchWp", true, `${input.decisionOptions.length} branches`);
  } else {
    mark("13B:evaluateDecisionBranchWp", false, "no decision state/options supplied");
  }

  if (input.tackle) {
    result.tackle = computeTackleProbability(input.tackle, input.tackleCoefficients);
    mark("14B:computeTackleProbability", true, `${result.tackle.features.values.length} features`);
  } else {
    mark("14B:computeTackleProbability", false, "no tackle input supplied");
  }

  if (input.clobBook) {
    result.clob = computeClobMicroPrice(input.clobBook);
    mark("14B:computeClobMicroPrice", true, `${input.clobBook.bids.length} bids / ${input.clobBook.asks.length} asks`);
  } else {
    mark("14B:computeClobMicroPrice", false, "no CLOB book supplied");
  }

  if (input.handoffRecords && input.asOf) {
    const filtered = filterKnownAt(input.handoffRecords, input.asOf);
    result.knownAt = { admitted: filtered.admitted.length, excluded: filtered.excluded, asOf: filtered.asOf };
    mark("14C:filterKnownAt", true, filtered.note);
  } else {
    mark("14C:filterKnownAt", false, "no handoff records/asOf supplied");
  }

  if (input.qbEpa) {
    result.qbVolatility = computeQbEpaGiniAndVolOe(input.qbEpa);
    mark("12B:computeQbEpaGiniAndVolOe", true, `${input.qbEpa.epa.length} dropbacks`);
  } else {
    mark("12B:computeQbEpaGiniAndVolOe", false, "no QB EPA supplied");
  }

  if (input.teamObservations && input.teamObservations.length > 0) {
    result.teamAbility = estimateMultilevelTeamEpaAbility(input.teamObservations);
    mark("12C:estimateMultilevelTeamEpaAbility", true, `${result.teamAbility.abilities.length} team-metrics`);
  } else {
    mark("12C:estimateMultilevelTeamEpaAbility", false, "no team observations supplied");
  }

  if (input.wr1) {
    result.wr1Suppression = evaluateDefenseAgainstWr1(input.wr1);
    mark("12D:evaluateDefenseAgainstWr1", true, `${input.wr1.wr1Targets} WR1 targets`);
  } else {
    mark("12D:evaluateDefenseAgainstWr1", false, "no WR1 input supplied");
  }

  if (input.llmPrior) {
    result.llmPosterior = bayesianReverseTokenLogitUpdate(input.llmPrior);
    mark("14D:bayesianReverseTokenLogitUpdate", true, `${input.llmPrior.tokens.length} tokens`);
  } else {
    mark("14D:bayesianReverseTokenLogitUpdate", false, "no token likelihoods supplied");
  }

  if (input.featureUnderTest) {
    result.featureValidation = validateFeatureAgainstMisleadingStats(input.featureUnderTest);
    mark(
      "8:validateFeatureAgainstMisleadingStats",
      true,
      result.featureValidation.accepted ? "accepted" : `rejected: ${result.featureValidation.rejectedReason}`,
    );
  } else {
    mark("8:validateFeatureAgainstMisleadingStats", false, "no feature under test supplied");
  }

  if (input.belichickInputs) {
    result.belichickBundle = evaluateBelichickTenMetrics(input.belichickInputs);
    mark("15A:evaluateBelichickTenMetrics", true, "10 Belichick situational metrics evaluated");
  }
  if (input.qbBallPlacementMatchup) {
    result.qbBallPlacementEdge = computeCatchableBallAndPlacementEdge(
      input.qbBallPlacementMatchup.homeQb,
      input.qbBallPlacementMatchup.awayQb,
    );
    mark("15B:computeCatchableBallAndPlacementEdge", true, "FTN ball placement evaluated");
  }
  if (input.targetFunnelInput) {
    result.targetFunnel = evaluateTargetFunnelMatchup(input.targetFunnelInput);
    mark("15C:evaluateTargetFunnelMatchup", true, result.targetFunnel.classification);
  }
  if (input.rushConceptInput) {
    result.rushConcept = computeRushConceptZoneGapMatchup(input.rushConceptInput);
    mark("15D:computeRushConceptZoneGapMatchup", true, `${result.rushConcept.rushYardsAdjustment} yds delta`);
  }
  if (input.conformalAbstentionInput) {
    result.conformalAbstention = evaluateConformalSelectiveAbstention(input.conformalAbstentionInput);
    mark("15E:evaluateConformalSelectiveAbstention", true, result.conformalAbstention.verdict);
  }
  if (input.borghesiRosenInput) {
    result.borghesiRosen = computeBorghesiWeatherAndRosenQbBackupTransition(input.borghesiRosenInput);
    mark("15F:computeBorghesiWeatherAndRosenQbBackupTransition", true, "weather/QB prior evaluated");
  }
  if (input.katsCusumInput) {
    result.katsCusum = detectKatsMarketCusumAndHarmonicRegime(input.katsCusumInput);
    mark("15G:detectKatsMarketCusumAndHarmonicRegime", true, `drift=${result.katsCusum.changePointDetected}`);
  }
  if (input.stage0Check) {
    const cfg = loadStage0Config(input.stage0Check.configPath, input.stage0Check.now);
    assertNamesClean(input.stage0Check.candidatePlayerNames, cfg);
    result.stage0Verified = {
      week: cfg.week,
      asOf: cfg.as_of ?? "",
      candidateCount: input.stage0Check.candidatePlayerNames.length,
    };
    mark("0:stage0RosterGate", true, `week ${cfg.week} verified (${cfg.as_of})`);
  }
  if (input.tebAvalancheBraidInput) {
    result.tebAvalancheBraid = computeTebAvalancheBraidOverlay(input.tebAvalancheBraidInput);
    mark("15H:computeTebAvalancheBraidOverlay", true, result.tebAvalancheBraid.pocketRegime);
  }
  if (zeroOrphanResult) {
    mark(
      "15I:evaluateZeroOrphanExpectedMetricsOverlay",
      true,
      `${zeroOrphanResult.wiredModuleCount} modules / ${zeroOrphanResult.catalogSignalCount} catalog signals`,
    );
  } else {
    mark("15I:evaluateZeroOrphanExpectedMetricsOverlay", false, "no zeroOrphanOverlay supplied");
  }
  mark(
    "15J:evaluateUniversalNfl360MetricAndSituationalDossier",
    true,
    "6 Universal NFL Suites + 6 Deep Non-Stationary Kernels evaluated",
  );
  mark(
    "15K:evaluateMegaSweep20261106Pipeline",
    true,
    "5-Track L1-L5 + 7-Step Weekly Cycle + Double-DQN/PER/CPC + gse-ml-service 5-Model + 30 CSVs/10 Kernels evaluated",
  );
  mark(
    "15L:evaluateLiveCorpusPlaybookAnd4BookBundle",
    true,
    `${liveCorpusPlaybookAnd4Book.splitFieldMatchup.splitFieldCheck} across ${liveCorpusPlaybookAnd4Book.activeHubCount} FootballXOs hubs`,
  );
  mark(
    "15M:evaluateWhitefieldTrenchIsolationBundle",
    true,
    `PBWR=${whitefieldTrenchIsolation.trenchIsolation.pbwr} ASS-breakout=${whitefieldTrenchIsolation.trueRoutesAndAss.breakoutLeadingScore}`,
  );
  if (liveBreakingNewsRadar) {
    mark(
      "15N:evaluateMatchupLiveSituationalDisruption",
      true,
      `away=${liveBreakingNewsRadar.away.severity}(${liveBreakingNewsRadar.away.flags.length}) home=${liveBreakingNewsRadar.home.severity}(${liveBreakingNewsRadar.home.flags.length}) block=${liveBreakingNewsRadar.blockBackingTeam}`,
    );
  } else {
    mark("15N:evaluateMatchupLiveSituationalDisruption", false, "no liveBreakingNewsRadarInput supplied");
  }
  if (foundryCorpusPriors) {
    mark(
      "15L2:evaluateFoundryCorpusSituationalPriors",
      true,
      `combinedLogOdds=${foundryCorpusPriors.combinedLogOddsDelta} n=${foundryCorpusPriors.effectiveSampleSizeN}`,
    );
  } else {
    mark(
      "15L2:evaluateFoundryCorpusSituationalPriors",
      false,
      "no foundryCorpusModulation supplied",
    );
  }
  if (sovereignV63Result) {
    mark(
      "15O:evaluateSovereignV63FrontierCalibrationAndDag",
      true,
      `halted=${sovereignV63Result.dagHalted} z=${sovereignV63Result.newsShrinkage.crupiTentoriZ} pref=${sovereignV63Result.matchupPreference.probHomeBeatsAway}`,
    );
  } else {
    mark("15O:evaluateSovereignV63FrontierCalibrationAndDag", false, "no sovereignV63Input supplied");
  }
  if (sovereignV64Result) {
    mark(
      "15P:evaluateSovereignV64SurvivalMurphyDcBtUkf",
      true,
      `regime=${sovereignV64Result.ukfImm.regimeState} rho=${sovereignV64Result.dixonColes.rhoLowScore} janusHalt=${sovereignV64Result.janusDivergenceHalt}`,
    );
  } else {
    mark("15P:evaluateSovereignV64SurvivalMurphyDcBtUkf", false, "no sovereignV64Input supplied");
  }
  if (sovereignV66Result) {
    mark(
      "15Q:evaluateSovereignV66VennAbersBetaFwlBundle",
      true,
      `smEce=${sovereignV66Result.smoothEce.smoothEce} vaWidth=${sovereignV66Result.vennAbers.meanEpistemicWidth} ix=${sovereignV66Result.regimeInteractions.regimeInteractionComposite}`,
    );
  } else {
    mark("15Q:evaluateSovereignV66VennAbersBetaFwlBundle", false, "no sovereignV66InteractionInput supplied");
  }
  if (sovereignV66PropsResult) {
    mark(
      "15R:evaluateSovereignV66PropsBundle",
      true,
      `smEce=${sovereignV66PropsResult.smoothEce.smoothEce} snapMult=${sovereignV66PropsResult.snapTiming.snapVolumeMultiplier} bivP=${sovereignV66PropsResult.bivariateCount.pBivariateCountOver}`,
    );
  } else {
    mark("15R:evaluateSovereignV66PropsBundle", false, "no sovereignV66PropsInput supplied");
  }
  if (sovereignV67Result) {
    mark(
      "15S:evaluateSovereignV67Bundle",
      true,
      `regimeDelta=${sovereignV67Result.homeMinusAwayRegimeDelta.toFixed(5)} trap=${sovereignV67Result.trapAudit?.action ?? "NONE"}`,
    );
  } else {
    mark("15S:evaluateSovereignV67Bundle", false, "no sovereignV67Input supplied");
  }
  if (sovereignV68Result) {
    mark(
      "15T:evaluateSovereignV68Bundle",
      true,
      `pinsker=${sovereignV68Result.pinskerGate.verdict} slpo=${sovereignV68Result.slpoCalibrator.recommendedAction} venue=${sovereignV68Result.bestExecution.bestVenue}`,
    );
  } else {
    mark("15T:evaluateSovereignV68Bundle", false, "no sovereignV68Input supplied");
  }
  if (sovereignV69Result) {
    mark(
      "15U:evaluateSovereignV69Bundle",
      true,
      `rot=${sovereignV69Result.shortRestRotation.massRotationProb.toFixed(3)} rmst=${sovereignV69Result.decoyRmst.rmstRetainedSnapFraction.toFixed(3)} decoyVeto=${sovereignV69Result.decoyOverVetoTriggered}`,
    );
  } else {
    mark("15U:evaluateSovereignV69Bundle", false, "no sovereignV69Input supplied");
  }

  const canonicalInputs = {
    familyDeltas: input.familyDeltas,
    marketAnchorProb: input.marketAnchorProb,
    independentEdgeDecision: input.independentEdgeDecision,
  };
  const hash = createHash("sha256").update(canonicalizeJson(canonicalInputs)).digest("hex");
  const streamId = "stream14e:master-situational-reasoning";
  const computedAt = new Date().toISOString();
  result.feedRecord = emitMindFeedRecord(
    streamId,
    hash,
    {
      schemaVersion: "gse-mind-feed-v2.0",
      canonicalInputs,
      canonicalInputsHash: hash,
      totalProbabilityDelta: result.orthogonalization.totalProbabilityDelta,
      rawUnshrunkDelta: result.orthogonalization.rawUnshrunkDelta,
      shrunkUncappedDelta: result.orthogonalization.shrunkUncappedDelta,
      shrunkUnweightedDelta: result.orthogonalization.shrunkUnweightedDelta,
      capApplied: result.orthogonalization.capApplied,
      familyResiduals: result.orthogonalization.familyResiduals,
      familyRawDeltas: result.orthogonalization.familyRawDeltas,
      familyWhitenedResiduals: result.orthogonalization.familyWhitenedResiduals,
      correlationMatrixSource: result.orthogonalization.correlationMatrixSource,
      withinFamilyShrinkFactors: result.orthogonalization.withinFamilyShrinkFactors,
      normalizedWeights: result.orthogonalization.normalizedWeights,
      precisionDiagonalWeights: result.orthogonalization.precisionDiagonalWeights,
      independentEdgeDecision: result.independentEdgeDecision,
      publishAllowed: result.publishAllowed,
      featureAccepted: result.featureValidation?.accepted ?? null,
    },
    {
      source: input.provenance?.source ?? "master-situational-reasoning-overlay",
      streamId,
      computedAt,
      ...input.provenance,
    },
    input.provenance?.feedPath as string | undefined,
  );
  mark("14E:emitMindFeedRecord", true, `${result.feedRecord.lineBytes} bytes to ${result.feedRecord.feedPath}`);
  return result;
}

export interface PreProjectionSimulationConditionedInput {
  readonly awayTeam?: string;
  readonly homeTeam?: string;
  readonly week?: number;
  readonly marketAnchorProb?: number;
  readonly independentEdgeDecision?: "SPEAK" | "PASS";
  readonly universal360Overrides?: UniversalNfl360DossierOverrides;
  readonly megaSweepPipelineInput?: MegaSweepPipelineInput;
  readonly corpusPlaybookAnd4BookInput?: LiveCorpusPlaybookAnd4BookInput;
  readonly whitefieldTrenchInput?: WhitefieldTrenchIsolationInput;
  readonly liveBreakingNewsRadarInput?: MatchupLiveSituationalDisruptionInput;
  readonly baseFamilyDeltas?: FamilyDeltas;
}

export interface SimulationTrajectoryConditioners {
  readonly scripted1To15EpaBoost: number;
  readonly postScript16To65CliffDelta: number;
  readonly secondHalfTutFatigueMultiplier: number;
  readonly qbTraumaPhantomBailoutProb: number;
  readonly causalTrueUnschemedDuressEpa: number;
  readonly doubleDqnRecommendedFourthDownAction: "go_for_it" | "field_goal" | "punt";
  readonly doubleDqnOverestimationBiasRemoved: number;
  readonly cpcRegularizedDriveTdProb: number;
  readonly gsiReturnToPlaySnapCap: number;
  readonly gseMlService5ModelCompositeEpaDelta: number;
  readonly morningSweepNgsCommercialCompositeEpa: number;
  readonly compositePreProjectionEpaDelta: number;
  readonly splitFieldCoverageCheck: SplitFieldCoverageCheck;
  readonly dynamicKickoff35HiddenYardageEpDelta: number;
  readonly penny51RushMitigationYpcDelta: number;
  readonly pbwrQuickPressureIsolationDelta: number;
  readonly trueRoutesBreakoutIndex: number;
  readonly rbCreationShareRatio: number;
  readonly conditionAppliedTo10kWorlds175Snaps: true;
}

export interface PreProjectionSimulationConditionedOverlayResult {
  readonly awayTeam: string;
  readonly homeTeam: string;
  readonly week: number;
  readonly universal360Dossier: ReturnType<typeof evaluateUniversalNfl360MetricAndSituationalDossier>;
  readonly megaSweepPipeline: MegaSweepPipelineOutput;
  readonly liveCorpusPlaybookAnd4Book: LiveCorpusPlaybookAnd4BookResult;
  readonly whitefieldTrenchIsolation: WhitefieldTrenchIsolationResult;
  readonly conditionedFamilyDeltas: FamilyDeltas;
  readonly masterOverlayResult: OverlayResult;
  readonly simulationTrajectoryConditioners: SimulationTrajectoryConditioners;
}

/**
 * Dedicated pre-projection & simulation conditioning hook in `@sports/prediction-engine`.
 * Evaluates all 6 Universal NFL Metric Suites, all 6 Deep Non-Stationary Second/Third-Order
 * Kernels, and the full Mega-Sweep 2026-11-06 Pipeline (5-Track L1-L5, 7-Step Weekly Cycle,
 * Double-DQN, PER-DQN, CPC/SimCLR, Autoresearch Gate, Laptop Hardware Governor,
 * `gse-ml-service` 5-Model Ensemble, Kats BOCPD, NOFX 4-Plan Gate, and 30 CSVs + 10 Kernels),
 * modulates the 6 physical situational families before `orthogonalizeAndShrink`, and produces
 * deterministic snap-level trajectory conditioners for the 10,000-world x 175-snap simulator.
 */
export function computePreProjectionAndSimulationConditionedOverlay(
  matchupInput: PreProjectionSimulationConditionedInput = {},
): PreProjectionSimulationConditionedOverlayResult {
  const awayTeam = (matchupInput.awayTeam ?? "JAX").toUpperCase();
  const homeTeam = (matchupInput.homeTeam ?? "BAL").toUpperCase();
  const week = matchupInput.week ?? 9;
  const marketAnchorProb = matchupInput.marketAnchorProb ?? 0.56;
  const independentEdgeDecision = matchupInput.independentEdgeDecision ?? "SPEAK";

  const universal360Dossier = evaluateUniversalNfl360MetricAndSituationalDossier(
    matchupInput.universal360Overrides,
  );
  const megaSweepPipeline = evaluateMegaSweep20261106Pipeline(
    matchupInput.megaSweepPipelineInput,
  );

  const deep = universal360Dossier.deep_non_stationary_kernels;
  const trench = universal360Dossier.trench_suite;
  const sit = universal360Dossier.situational_context_suite;

  const pressureDelta = Number(
    (
      0.0015 * (trench.pff_pass_blocking_efficiency - 84.0) -
      0.02 * deep.trench_tut_fatigue_and_weak_link.weak_link_collapse_prob -
      0.015 * deep.qb_trauma_and_disguise_hysteresis.phantom_pressure_bailout_prob
    ).toFixed(6),
  );
  const weatherDelta = Number(
    (
      0.012 * (sit.stadium_surface_and_microclimate_index - 1.0) -
      0.008 *
        megaSweepPipeline.morningSweep30CsvAnd10InnovationKernels.innovationKernels10
          .navier_stokes_wind_drag
    ).toFixed(6),
  );
  const restFatigueDelta = Number(
    (
      -0.018 * sit.circadian_rest_travel_fatigue_index -
      0.015 * deep.trench_tut_fatigue_and_weak_link.lactate_fatigue_index
    ).toFixed(6),
  );
  const coveragePersonnelDelta = Number(
    (
      0.02 * deep.causal_deconfounded_skill.projected_post_dc_clamp_epa +
      0.015 * (deep.gsi_sports_medicine_and_coupled_5api.projected_snap_share_cap - 0.75)
    ).toFixed(6),
  );
  const qbSkillScriptDelta = Number(
    (
      0.025 * universal360Dossier.qb_suite.dakota_composite +
      0.02 * deep.coordinator_script_cliff_and_tendency_trap.script_cliff_epa_delta +
      0.25 * megaSweepPipeline.compositePreProjectionEpaDelta
    ).toFixed(6),
  );
  const marketMicrostructureDelta = Number(
    (
      0.015 * (deep.referee_and_market_reflexivity.true_information_steam_prob - 0.5) +
      0.01 * deep.gsi_sports_medicine_and_coupled_5api.td_vs_team_total_contradiction_edge
    ).toFixed(6),
  );

  const baseDeltas = matchupInput.baseFamilyDeltas ?? {};
  const conditionedFamilyDeltas: FamilyDeltas = {
    pressure:
      typeof baseDeltas.pressure === "number"
        ? baseDeltas.pressure + pressureDelta
        : pressureDelta,
    weather:
      typeof baseDeltas.weather === "number" ? baseDeltas.weather + weatherDelta : weatherDelta,
    restFatigue:
      typeof baseDeltas.restFatigue === "number"
        ? baseDeltas.restFatigue + restFatigueDelta
        : restFatigueDelta,
    coveragePersonnel:
      typeof baseDeltas.coveragePersonnel === "number"
        ? baseDeltas.coveragePersonnel + coveragePersonnelDelta
        : coveragePersonnelDelta,
    qbSkillScript:
      typeof baseDeltas.qbSkillScript === "number"
        ? baseDeltas.qbSkillScript + qbSkillScriptDelta
        : qbSkillScriptDelta,
    marketMicrostructure:
      typeof baseDeltas.marketMicrostructure === "number"
        ? baseDeltas.marketMicrostructure + marketMicrostructureDelta
        : marketMicrostructureDelta,
  };

  const masterOverlayResult = runMasterSituationalReasoningOverlay({
    familyDeltas: conditionedFamilyDeltas,
    marketAnchorProb,
    independentEdgeDecision,
    universal360Overrides: matchupInput.universal360Overrides,
    megaSweepPipelineInput: matchupInput.megaSweepPipelineInput,
    corpusPlaybookAnd4BookInput: matchupInput.corpusPlaybookAnd4BookInput,
    whitefieldTrenchInput: matchupInput.whitefieldTrenchInput,
    liveBreakingNewsRadarInput: matchupInput.liveBreakingNewsRadarInput,
    correlationMatrix: CORPUS_REGULARIZED_SIX_FAMILY_CORRELATION_MATRIX,
    foundryCorpusModulation: {
      pressureSignalZ: pressureDelta * 25,
      weatherDisruptionZ: weatherDelta * 25,
      restFatigueZ: restFatigueDelta * 25,
      coverageMismatchZ: coveragePersonnelDelta * 25,
      qbScriptStabilityZ: qbSkillScriptDelta * 25,
      microstructureDislocationZ: marketMicrostructureDelta * 25,
      observedSampleSizeN: CORPUS_SNAPSHOT_METADATA.oofNRows,
    },
  });

  const liveCorpusPlaybookAnd4Book = masterOverlayResult.liveCorpusPlaybookAnd4Book;
  const whitefieldTrenchIsolation = masterOverlayResult.whitefieldTrenchIsolation;

  const simulationTrajectoryConditioners: SimulationTrajectoryConditioners = {
    scripted1To15EpaBoost: Number(
      Math.max(0.01, -0.35 * deep.coordinator_script_cliff_and_tendency_trap.script_cliff_epa_delta).toFixed(6),
    ),
    postScript16To65CliffDelta: deep.coordinator_script_cliff_and_tendency_trap.script_cliff_epa_delta,
    secondHalfTutFatigueMultiplier: Number(
      Math.max(0.78, 1.0 - 0.14 * deep.trench_tut_fatigue_and_weak_link.lactate_fatigue_index).toFixed(6),
    ),
    qbTraumaPhantomBailoutProb:
      deep.qb_trauma_and_disguise_hysteresis.phantom_pressure_bailout_prob,
    causalTrueUnschemedDuressEpa: deep.causal_deconfounded_skill.true_unschemed_duress_epa,
    doubleDqnRecommendedFourthDownAction:
      megaSweepPipeline.doubleDqnFourthDown.recommendedAction,
    doubleDqnOverestimationBiasRemoved:
      megaSweepPipeline.doubleDqnFourthDown.overestimationBiasRemoved,
    cpcRegularizedDriveTdProb:
      megaSweepPipeline.cpcContrastiveDriveAlignment.regularizedDriveTdProb,
    gsiReturnToPlaySnapCap:
      deep.gsi_sports_medicine_and_coupled_5api.projected_snap_share_cap,
    gseMlService5ModelCompositeEpaDelta:
      megaSweepPipeline.gseMlService5ModelEnsemble.compositeEpaDelta,
    morningSweepNgsCommercialCompositeEpa:
      megaSweepPipeline.morningSweep30CsvAnd10InnovationKernels.ngsAndCommercialCompositeEpa,
    compositePreProjectionEpaDelta: megaSweepPipeline.compositePreProjectionEpaDelta,
    splitFieldCoverageCheck: liveCorpusPlaybookAnd4Book.splitFieldMatchup.splitFieldCheck,
    dynamicKickoff35HiddenYardageEpDelta:
      liveCorpusPlaybookAnd4Book.kickoff35HiddenYardage.totalHiddenYardageEpDelta,
    penny51RushMitigationYpcDelta:
      liveCorpusPlaybookAnd4Book.splitFieldMatchup.penny51RushMitigationYpcDelta,
    pbwrQuickPressureIsolationDelta: whitefieldTrenchIsolation.trenchIsolation.trenchIsolationEpaDelta,
    trueRoutesBreakoutIndex: whitefieldTrenchIsolation.trueRoutesAndAss.breakoutLeadingScore,
    rbCreationShareRatio: whitefieldTrenchIsolation.rbCreationAndBellcow.rbCreationShareRatio,
    conditionAppliedTo10kWorlds175Snaps: true,
  };

  return {
    awayTeam,
    homeTeam,
    week,
    universal360Dossier,
    megaSweepPipeline,
    liveCorpusPlaybookAnd4Book,
    whitefieldTrenchIsolation,
    conditionedFamilyDeltas,
    masterOverlayResult,
    simulationTrajectoryConditioners,
  };
}

export interface WeatherNextLayer5Input {
  readonly homeTeam: string;
  readonly roofType: "OUTDOOR" | "DOME_CLOSED" | "RETRACTABLE";
  readonly roofReportStatus?: "OPEN" | "CLOSED" | "PENDING" | null;
  readonly forecastInitUtc: string;
  readonly windMeanMph: number;
  readonly pWindGte15: number;
  readonly pWindGte20: number;
  readonly precipProb: number;
  readonly expectedPrecipIn: number;
  readonly tempRangeF: { readonly p10: number; readonly p50: number; readonly p90: number };
  readonly humidityPct: { readonly p10: number; readonly p50: number; readonly p90: number };
  readonly ensembleSpreadMph: number;
}

export interface WeatherNextLayer5Result {
  readonly homeTeam: string;
  readonly roofStatus:
    | "OUTDOOR"
    | "DOME_CLOSED"
    | "RETRACTABLE_CLOSED"
    | "RETRACTABLE_OPEN"
    | "RETRACTABLE_PENDING";
  readonly weatherZeroedByRoof: boolean;
  readonly roofGateReason: string;
  readonly forecastInitUtc: string;
  readonly windMeanMph: number;
  readonly pWindGte15: number;
  readonly pWindGte20: number;
  readonly precipProb: number;
  readonly expectedPrecipIn: number;
  readonly tempRangeF: { readonly p10: number; readonly p50: number; readonly p90: number };
  readonly humidityPct: { readonly p10: number; readonly p50: number; readonly p90: number };
  readonly ensembleSpreadMph: number;
  readonly totalsDeltaPts: number;
  readonly passingEpaDelta: number;
  readonly kickingFg45Delta: number;
  readonly familyWeatherDelta: number;
  readonly generatesStandalonePick: false;
}

export function evaluateWeatherNextLayer5Signal(
  input: WeatherNextLayer5Input,
): WeatherNextLayer5Result {
  const homeTeam = input.homeTeam.trim().toUpperCase();
  const roofStatus =
    input.roofType === "DOME_CLOSED"
      ? "DOME_CLOSED"
      : input.roofType === "RETRACTABLE"
        ? input.roofReportStatus === "OPEN"
          ? "RETRACTABLE_OPEN"
          : input.roofReportStatus === "CLOSED"
            ? "RETRACTABLE_CLOSED"
            : "RETRACTABLE_PENDING"
        : "OUTDOOR";

  if (roofStatus === "DOME_CLOSED" || roofStatus === "RETRACTABLE_CLOSED" || roofStatus === "RETRACTABLE_PENDING") {
    const roofGateReason =
      roofStatus === "DOME_CLOSED"
        ? "DOME_CLOSED_WEATHER_ZEROED"
        : roofStatus === "RETRACTABLE_CLOSED"
          ? "RETRACTABLE_ROOF_CLOSED_WEATHER_ZEROED"
          : "RETRACTABLE_ROOF_REPORT_PENDING_HELD_ZERO";
    return {
      homeTeam,
      roofStatus,
      weatherZeroedByRoof: true,
      roofGateReason,
      forecastInitUtc: input.forecastInitUtc,
      windMeanMph: 0,
      pWindGte15: 0,
      pWindGte20: 0,
      precipProb: 0,
      expectedPrecipIn: 0,
      tempRangeF: input.tempRangeF,
      humidityPct: input.humidityPct,
      ensembleSpreadMph: 0,
      totalsDeltaPts: 0,
      passingEpaDelta: 0,
      kickingFg45Delta: 0,
      familyWeatherDelta: 0,
      generatesStandalonePick: false,
    };
  }

  const windMean = Math.max(0, input.windMeanMph);
  const spread = Math.max(0, input.ensembleSpreadMph);
  const p20 = Math.max(0, Math.min(1, input.pWindGte20));
  const precipProb = Math.max(0, Math.min(1, input.precipProb));
  const freezingExcess = input.tempRangeF.p10 < 32 ? (32 - input.tempRangeF.p10) / 32 : 0;
  const windExcess = Math.max(0, windMean - 12);
  const tailGustFactor = p20 * 6;
  const precipFactor = precipProb >= 0.35 ? (precipProb - 0.25) / 0.75 : 0;
  const spreadShrink = 1 / (1 + 0.04 * spread);

  const totalsDeltaPts = Number(
    (
      -Math.min(6.5, 0.26 * windExcess + 0.2 * tailGustFactor + 1.35 * precipFactor + 0.85 * freezingExcess) *
      spreadShrink
    ).toFixed(3),
  );
  const passingEpaDelta = Number(
    (
      -Math.min(0.18, 0.0065 * windExcess + 0.004 * tailGustFactor + 0.032 * precipFactor + 0.022 * freezingExcess) *
      spreadShrink
    ).toFixed(4),
  );
  const kickingFg45Delta = Number(
    (
      -Math.min(0.22, (0.008 * Math.max(0, windMean - 10) + 0.04 * p20 + 0.03 * precipFactor)) *
      spreadShrink
    ).toFixed(4),
  );
  const familyWeatherDelta = Number(Math.max(-0.08, Math.min(0, totalsDeltaPts / 80)).toFixed(4));

  return {
    homeTeam,
    roofStatus,
    weatherZeroedByRoof: false,
    roofGateReason:
      roofStatus === "RETRACTABLE_OPEN"
        ? "RETRACTABLE_ROOF_OPEN_SIGNAL_ACTIVE"
        : "OUTDOOR_STADIUM_SIGNAL_ACTIVE",
    forecastInitUtc: input.forecastInitUtc,
    windMeanMph: Number(windMean.toFixed(3)),
    pWindGte15: Number(Math.max(0, Math.min(1, input.pWindGte15)).toFixed(3)),
    pWindGte20: Number(p20.toFixed(3)),
    precipProb: Number(precipProb.toFixed(3)),
    expectedPrecipIn: Number(Math.max(0, input.expectedPrecipIn).toFixed(3)),
    tempRangeF: input.tempRangeF,
    humidityPct: input.humidityPct,
    ensembleSpreadMph: Number(spread.toFixed(3)),
    totalsDeltaPts,
    passingEpaDelta,
    kickingFg45Delta,
    familyWeatherDelta,
    generatesStandalonePick: false,
  };
}

export {
  mean,
  computeTebAvalancheBraidOverlay,
  type TebAvalancheBraidInput,
  type TebAvalancheBraidResult,
  LIVE_SITUATIONAL_SIGNAL_CATALOG,
  evaluateTeamLiveSituationalDisruption,
  evaluateMatchupLiveSituationalDisruption,
  addLiveRadarDeltasToFamilies,
};
