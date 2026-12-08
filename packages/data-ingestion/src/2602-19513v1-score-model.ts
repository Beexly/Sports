/**
 * Real-time Win Probability and Latent Player Ability via STATS X in Team Sports
 *
 * arXiv:2602.19513v2 - lane:win_spread_total - verdict:ADAPT - owner:Hermes - doctrine:PROPRIETARY_EDGE
 *
 * Mechanism: Continuous T-score dominance mapping T(a,b), diffusion standardization
 * S_i(t) = (eS_i(t) - m_i*t)/v_i, predicted T-process T*(t,a,b) = (1-t)T(alpha0,beta0) + t*T(a,b),
 * closed-form Brownian win probability PW_t = 1 - Phi((c - T*)/sqrt((1-t)(tau^2+sigma^2)))
 * (Theorem 5.1 Eq. 5.2), PCS_{k,j} (Eq. 3.7), and STATS X delta-Interval on Fire (Def. 6.1-6.2).
 *
 * Improvement (record):
 * GSE adopts a closed-form Brownian live win-probability model estimated from drive-level cumulative EPA/success-rate stats with a T-score dominance target, plus an IoF/X-index latent player metric measuring flow traits.
 *
 * ACCEPTANCE GATE:
 * ADOPT the Brownian closed-form WP if on 2023-2024 its Brier score is <= the nfl4th-grid Brier (within 0.0005) with max decile deviation <0.03; ADOPT the X-index player metric if season X-index has test-retest stability >=0.5 across season halves.
 *
 * ADDITIVE utility. Not wired into any live ingestion path (wiring changes production data flow and is a NEEDS HUMAN CALL).
 * Ingest role: score-distribution & T-process win-probability feature builder. Live data: NO -- pure offline transforms over stored snapshots / synthetic fixtures.
 * Pure module: no I/O, no network, no credentials. Fail-closed: malformed input returns null.
 */

export const ARXIV_ID = "2602.19513v1" as const;
export const LANE = "win_spread_total" as const;
export const VERDICT = "ADAPT" as const;

/** Numeric acceptance gate, verbatim from the record (evaluated offline on backtest data). */
export const ACCEPTANCE_GATE = `ADOPT the Brownian closed-form WP if on 2023-2024 its Brier score is <= the nfl4th-grid Brier (within 0.0005) with max decile deviation <0.03; ADOPT the X-index player metric if season X-index has test-retest stability >=0.5 across season halves.`;

/**
 * Disabled by default: the acceptance gate above requires live/backtest data not
 * available inside this module. Flip only after the gate is evaluated offline and
 * a human approves wiring into a live ingestion path.
 */
export const ENABLED = false;
/** Type guard for finite numbers (rejects NaN/Infinity/non-numbers). */
function isFiniteNumber(x: unknown): x is number {
  return typeof x === "number" && Number.isFinite(x);
}

function factorial(n: number): number {
  let f = 1;
  for (let i = 2; i <= n; i++) f *= i;
  return f;
}

/** Poisson probability of exactly k events with rate lambda. */
export function poissonPmf(k: number, lambda: number): number | null {
  if (!Number.isInteger(k) || k < 0 || !isFiniteNumber(lambda) || lambda <= 0) return null;
  return (Math.exp(-lambda) * Math.pow(lambda, k)) / factorial(k);
}

/** Standard normal CDF via the Abramowitz-Stegun erf approximation. */
export function normalCdf(x: number): number | null {
  if (!isFiniteNumber(x)) return null;
  const t = 1 / (1 + 0.2316419 * Math.abs(x));
  const d = 0.3989423 * Math.exp(-(x * x) / 2);
  let p = d * t * (0.3193815 + t * (-0.3565638 + t * (1.781478 + t * (-1.821256 + t * 1.330274))));
  if (x > 0) p = 1 - p;
  return p;
}

/**
 * Win probability from a point spread (negative spread = favorite),
 * assuming margin ~ Normal(-spread, sd).
 */
export function spreadToWinProb(spread: number, sd = 13.5): number | null {
  if (!isFiniteNumber(spread) || !isFiniteNumber(sd) || sd <= 0) return null;
  return normalCdf(-spread / sd);
}

/** Over probability from a total line and a projection, sd = total volatility. */
export function totalToOverProb(total: number, projection: number, sd = 10): number | null {
  if (!isFiniteNumber(total) || !isFiniteNumber(projection) || !isFiniteNumber(sd) || sd <= 0) return null;
  const c = normalCdf((total - projection) / sd);
  if (c === null) return null;
  return 1 - c;
}

/**
 * Dixon-Coles tau adjustment for low scorelines (0-0, 0-1, 1-0, 1-1);
 * 1 elsewhere. rho is the dependence parameter (negative in the paper).
 */
export function dixonColesAdjustment(homeGoals: number, awayGoals: number, rho = -0.1): number | null {
  if (!isFiniteNumber(homeGoals) || !isFiniteNumber(awayGoals) || !isFiniteNumber(rho)) return null;
  if (homeGoals === 0 && awayGoals === 0) return 1 - rho;
  if (homeGoals === 0 && awayGoals === 1) return 1 + rho;
  if (homeGoals === 1 && awayGoals === 0) return 1 + rho;
  if (homeGoals === 1 && awayGoals === 1) return 1 - rho;
  return 1;
}

/**
 * Symmetric ratio T-score function (arXiv:2602.19513v2 Sec. 2.2 Eq. 2.1):
 *   T(a, b) = 1 + (a - b) / max(a, b) for max(a, b) > 0, and T(0, 0) = 1.
 * Benchmark c = 1, satisfying exact antisymmetry T(a, b) - 1 = -(T(b, a) - 1).
 */
export function symmetricRatioTScore(a: number, b: number): number | null {
  if (!isFiniteNumber(a) || !isFiniteNumber(b) || a < 0 || b < 0) return null;
  const denom = Math.max(a, b);
  if (denom === 0) return 1;
  return 1 + (a - b) / denom;
}

/**
 * Normalized difference T-score (arXiv:2602.19513v2 Example 2.5):
 *   T(a, b) = (a - b) / sqrt(a + b + kappa), benchmark c = 0.
 */
export function normalizedDiffTScore(a: number, b: number, kappa = 1.0): number | null {
  if (!isFiniteNumber(a) || !isFiniteNumber(b) || !isFiniteNumber(kappa) || a < 0 || b < 0 || kappa <= 0) {
    return null;
  }
  return (a - b) / Math.sqrt(a + b + kappa);
}

/**
 * Diffusion standardization of cumulative STATS process (arXiv:2602.19513v2 Def. 4.1 Eq. 4.1):
 *   S_i(t) = (eS_i(t) - m_i * t) / v_i
 * Intentionally omits sqrt(t) in denominator so Var(S_i(t)) scales linearly with t like Brownian motion.
 */
export function diffusionStandardizeStat(
  cumulativeStatAtT: number,
  elapsedFractionT: number,
  fullGameMean: number,
  fullGameSd: number,
): number | null {
  if (
    !isFiniteNumber(cumulativeStatAtT) ||
    !isFiniteNumber(elapsedFractionT) ||
    !isFiniteNumber(fullGameMean) ||
    !isFiniteNumber(fullGameSd) ||
    elapsedFractionT < 0 ||
    elapsedFractionT > 1 ||
    fullGameSd <= 0
  ) {
    return null;
  }
  return (cumulativeStatAtT - fullGameMean * elapsedFractionT) / fullGameSd;
}

export type TScoreMode = "symmetric_ratio" | "normalized_diff";

export interface BrownianTProcessWinProbInput {
  elapsedFractionT: number;
  scoreA: number;
  scoreB: number;
  alpha0OwnTfs: number;
  beta0OppTfs: number;
  alphaWeights?: readonly number[];
  residualSigma: number;
  mode?: TScoreMode;
  kappa?: number;
}

export interface BrownianTProcessWinProbResult {
  elapsedFractionT: number;
  t0: number;
  tNow: number;
  tStar: number;
  benchmarkC: number;
  tauSq: number;
  futureVariance: number;
  winProb: number;
}

/**
 * Closed-form Brownian predicted T-process live win probability (Theorem 5.1 Eq. 5.2):
 *   T*(t, a, b) = (1 - t) * T(alpha0, beta0) + t * T(a, b)   (Eq. 4.6)
 *   PW_t = 1 - Phi((c - T*(t, a, b)) / sqrt((1 - t) * (tau^2 + sigma^2)))
 */
export function brownianPredictedTProcessWinProb(
  input: BrownianTProcessWinProbInput,
): BrownianTProcessWinProbResult | null {
  const {
    elapsedFractionT: t,
    scoreA,
    scoreB,
    alpha0OwnTfs,
    beta0OppTfs,
    alphaWeights = [],
    residualSigma,
    mode = "symmetric_ratio",
    kappa = 1.0,
  } = input;

  if (
    !isFiniteNumber(t) ||
    t < 0 ||
    t > 1 ||
    !isFiniteNumber(alpha0OwnTfs) ||
    !isFiniteNumber(beta0OppTfs) ||
    alpha0OwnTfs <= 0 ||
    beta0OppTfs <= 0 ||
    !isFiniteNumber(residualSigma) ||
    residualSigma < 0 ||
    !Array.isArray(alphaWeights) ||
    !alphaWeights.every(isFiniteNumber)
  ) {
    return null;
  }

  const benchmarkC = mode === "symmetric_ratio" ? 1 : 0;
  const t0 =
    mode === "symmetric_ratio"
      ? symmetricRatioTScore(alpha0OwnTfs, beta0OppTfs)
      : normalizedDiffTScore(alpha0OwnTfs, beta0OppTfs, kappa);
  const tNow =
    mode === "symmetric_ratio"
      ? symmetricRatioTScore(scoreA, scoreB)
      : normalizedDiffTScore(scoreA, scoreB, kappa);
  if (t0 === null || tNow === null) return null;

  const tStar = (1 - t) * t0 + t * tNow;
  const tauSq = alphaWeights.reduce((acc, w) => acc + w * w, 0);
  const totalNoiseVar = tauSq + residualSigma * residualSigma;
  if (t < 1 && totalNoiseVar <= 0) return null;

  const futureVariance = (1 - t) * totalNoiseVar;
  if (t === 1) {
    const winProb = tStar > benchmarkC ? 1 : tStar === benchmarkC ? 0.5 : 0;
    return { elapsedFractionT: t, t0, tNow, tStar, benchmarkC, tauSq, futureVariance: 0, winProb };
  }

  const z = (benchmarkC - tStar) / Math.sqrt(futureVariance);
  const cdfVal = normalCdf(z);
  if (cdfVal === null) return null;
  return {
    elapsedFractionT: t,
    t0,
    tNow,
    tStar,
    benchmarkC,
    tauSq,
    futureVariance,
    winProb: 1 - cdfVal,
  };
}

export interface StatsXIoFInput {
  mTGrid: readonly number[];
  onCourtMask: readonly boolean[];
  deltaThreshold: number;
  alpha0OwnTfs?: number;
  playerPssIndex?: number;
  teamPssVector?: readonly number[];
}

export interface StatsXIoFResult {
  iofFraction: number;
  xIndex: number;
  statsXLinear: number;
  pcs: number | null;
  pts: number;
  intervalCount: number;
  activeIofIntervals: number;
  onCourtIofIntervals: number;
}

/**
 * STATS X delta-Interval on Fire (Def. 6.1-6.2 Eq. 6.1, Remark 6.2) & Player Contribution Score (Eq. 3.7):
 *   IoF_delta = { r : (mT(t_{r+1}) - mT(t_r)) / dt > delta }
 *   X_delta   = integral_{I_{k,j}} 1_{IoF_delta}(t) dt
 *   STATS X   = delta * X_delta  (Remark 6.2 h(x) = delta * x)
 *   PCS_{k,j} = alpha0/J + (D_k > 0 ? alpha0 * (PSS_{k,j} - TSS_k/J) / D_k : 0)
 *   PTS_{k,j} = PCS_{k,j} + STATS X
 */
export function computeStatsXIntervalOnFire(input: StatsXIoFInput): StatsXIoFResult | null {
  const { mTGrid, onCourtMask, deltaThreshold, alpha0OwnTfs, playerPssIndex, teamPssVector } = input;
  if (
    !Array.isArray(mTGrid) ||
    !Array.isArray(onCourtMask) ||
    mTGrid.length < 2 ||
    onCourtMask.length !== mTGrid.length - 1 ||
    !mTGrid.every(isFiniteNumber) ||
    !onCourtMask.every((b) => typeof b === "boolean") ||
    !isFiniteNumber(deltaThreshold) ||
    deltaThreshold <= 0
  ) {
    return null;
  }

  const rCount = onCourtMask.length;
  const dt = 1 / rCount;
  let activeIofIntervals = 0;
  let onCourtIofIntervals = 0;

  for (let r = 0; r < rCount; r++) {
    const rate = ((mTGrid[r + 1] as number) - (mTGrid[r] as number)) / dt;
    if (rate > deltaThreshold) {
      activeIofIntervals++;
      if (onCourtMask[r]) {
        onCourtIofIntervals++;
      }
    }
  }

  const iofFraction = activeIofIntervals * dt;
  const xIndex = onCourtIofIntervals * dt;
  const statsXLinear = deltaThreshold * xIndex;

  let pcs: number | null = null;
  if (alpha0OwnTfs !== undefined || playerPssIndex !== undefined || teamPssVector !== undefined) {
    if (
      alpha0OwnTfs === undefined ||
      playerPssIndex === undefined ||
      teamPssVector === undefined ||
      !isFiniteNumber(alpha0OwnTfs) ||
      !Number.isInteger(playerPssIndex) ||
      !Array.isArray(teamPssVector) ||
      teamPssVector.length === 0 ||
      !teamPssVector.every(isFiniteNumber) ||
      playerPssIndex < 0 ||
      playerPssIndex >= teamPssVector.length
    ) {
      return null;
    }
    const jCount = teamPssVector.length;
    const meanPss = teamPssVector.reduce((acc, v) => acc + v, 0) / jCount;
    const dk = teamPssVector.reduce((acc, v) => acc + Math.abs(v - meanPss), 0);
    const pssJ = teamPssVector[playerPssIndex] as number;
    pcs = alpha0OwnTfs / jCount + (dk > 0 ? (alpha0OwnTfs * (pssJ - meanPss)) / dk : 0);
  }

  const pts = pcs !== null ? pcs + statsXLinear : statsXLinear;
  return {
    iofFraction,
    xIndex,
    statsXLinear,
    pcs,
    pts,
    intervalCount: rCount,
    activeIofIntervals,
    onCourtIofIntervals,
  };
}
