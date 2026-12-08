/**
 * Dynamic Graph-Based Forecasts of Bookmakers' Odds in Professional Tennis
 *
 * arXiv:2508.15956v1 | lane:markets | verdict:ADAPT | owner:Mimo | doctrine:BASELINE
 *
 * Mechanism: Market microstructure primitives: American-to-implied probability conversion, overround devigging by normalization, closing-line value, median consensus lines, and steam-move magnitude.
 *
 * Improvement (record):
 * GSE forecasts bookmaker odds with a dynamic graph model: offensive/defensive ratings fit by weighted least squares on historical log-transformed spreads with geometric time decay, forecasting opening/closing spread+total for any matchup and flagging news-driven anomalies.
 *
 * ACCEPTANCE GATE:
 * ADAPT if on 2024 holdout: (a) closing-spread MAE <=3.0 points AND beats carry-forward by >=0.75 points, or (b) the anomaly detector flags >=10 verifiable news-driven line moves with precision >=50%; REJECT if neither holds.
 *
 * ADDITIVE utility. Not wired into any live ingestion path (wiring changes production data flow and is a NEEDS HUMAN CALL).
 * Ingest role: market feed normalizer. Live data: NO - pure offline transforms over stored snapshots / synthetic fixtures.
 * Pure module: no I/O, no network, no credentials. Fail-closed: malformed input returns null.
 */

export const ARXIV_ID = "2508.15956v1" as const;
export const LANE = "markets" as const;
export const VERDICT = "ADAPT" as const;

/** Numeric acceptance gate, verbatim from the record (evaluated offline on backtest data). */
export const ACCEPTANCE_GATE = `ADAPT if on 2024 holdout: (a) closing-spread MAE <=3.0 points AND beats carry-forward by >=0.75 points, or (b) the anomaly detector flags >=10 verifiable news-driven line moves with precision >=50%; REJECT if neither holds.`;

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

/** Convert American odds to an implied probability. Null on invalid odds. */
export function americanToImplied(odds: number): number | null {
  if (!isFiniteNumber(odds) || odds === 0 || (odds > -100 && odds < 100)) return null;
  return odds > 0 ? 100 / (odds + 100) : -odds / (-odds + 100);
}

/** Remove the overround by normalizing implied probabilities to sum to 1. */
export function devig(probs: number[]): number[] | null {
  if (probs.length === 0) return null;
  if (!probs.every((p) => isFiniteNumber(p) && p > 0)) return null;
  const s = probs.reduce((a, b) => a + b, 0);
  if (s === 0) return null;
  return probs.map((p) => p / s);
}

/**
 * Closing-line value in percentage points: positive means the placed price
 * implied a lower win probability than the close (beat the closing line).
 */
export function clvPct(placedAmerican: number, closingAmerican: number): number | null {
  const p = americanToImplied(placedAmerican);
  const c = americanToImplied(closingAmerican);
  if (p === null || c === null || c === 0) return null;
  return ((c - p) / c) * 100;
}

/** Median consensus line across books (robust to stale outliers). */
export function consensusLine(lines: number[]): number | null {
  if (lines.length === 0 || !lines.every(isFiniteNumber)) return null;
  const s = [...lines].sort((a, b) => a - b);
  const m = Math.floor(s.length / 2);
  if (s.length % 2 === 1) return s[m] as number;
  return ((s[m - 1] as number) + (s[m] as number)) / 2;
}

/** Steam magnitude: largest absolute line move in a sequence. */
export function steamMagnitude(moves: number[]): number | null {
  if (moves.length === 0 || !moves.every(isFiniteNumber)) return null;
  return Math.max(...moves.map((v) => Math.abs(v)));
}

export interface DynamicOddsGraphEdge {
  readonly homeIdx: number;
  readonly awayIdx: number;
  readonly spread: number;
  readonly ageSteps: number;
}

export interface DynamicOddsGraphRatingsResult {
  readonly ratings: number[];
  readonly residualStd: number;
  readonly decayGamma: number;
  readonly ridgeLambda: number;
}

function solveLinearSystem(matrix: number[][], rhs: number[]): number[] | null {
  const n = rhs.length;
  const a = matrix.map((row, r) => [...row, rhs[r] as number]);

  for (let col = 0; col < n; col++) {
    let pivotRow = col;
    let bestAbs = Math.abs(a[col]![col]!);
    for (let r = col + 1; r < n; r++) {
      const cand = Math.abs(a[r]![col]!);
      if (cand > bestAbs) {
        bestAbs = cand;
        pivotRow = r;
      }
    }
    if (bestAbs <= 1e-12) return null;
    if (pivotRow !== col) {
      const tmp = a[col]!;
      a[col] = a[pivotRow]!;
      a[pivotRow] = tmp;
    }

    const pivotVal = a[col]![col]!;
    for (let r = col + 1; r < n; r++) {
      const factor = a[r]![col]! / pivotVal;
      for (let c = col; c <= n; c++) {
        a[r]![c] = a[r]![c]! - factor * a[col]![c]!;
      }
    }
  }

  const sol = new Array<number>(n).fill(0);
  for (let r = n - 1; r >= 0; r--) {
    let acc = a[r]![n]!;
    for (let c = r + 1; c < n; c++) {
      acc -= a[r]![c]! * sol[c]!;
    }
    sol[r] = acc / a[r]![r]!;
  }
  return sol;
}

/**
 * Dynamic Graph-Based Odds WLS Ridge Solver (arXiv:2508.15956v1):
 * Solves (X^T W X + ridgeLambda * I) r = X^T W y with geometric decay weight w_e = gamma^ageSteps
 * for matchup graph edges (homeIdx vs awayIdx, target spread = r_home - r_away).
 */
export function fitDynamicOddsGraphRatings(
  edges: DynamicOddsGraphEdge[],
  decayGamma = 0.95,
  ridgeLambda = 0.05,
): DynamicOddsGraphRatingsResult | null {
  if (!Array.isArray(edges) || edges.length === 0) return null;
  if (
    !isFiniteNumber(decayGamma) ||
    !isFiniteNumber(ridgeLambda) ||
    decayGamma <= 0 ||
    decayGamma > 1 ||
    ridgeLambda <= 0
  ) {
    return null;
  }

  let maxIdx = -1;
  for (const e of edges) {
    if (
      !Number.isInteger(e.homeIdx) ||
      !Number.isInteger(e.awayIdx) ||
      e.homeIdx < 0 ||
      e.awayIdx < 0 ||
      e.homeIdx === e.awayIdx ||
      !isFiniteNumber(e.spread) ||
      !isFiniteNumber(e.ageSteps) ||
      e.ageSteps < 0
    ) {
      return null;
    }
    if (e.homeIdx > maxIdx) maxIdx = e.homeIdx;
    if (e.awayIdx > maxIdx) maxIdx = e.awayIdx;
  }

  const nNodes = maxIdx + 1;
  const xtwx: number[][] = Array.from({ length: nNodes }, () => new Array<number>(nNodes).fill(0));
  const xtwy: number[] = new Array<number>(nNodes).fill(0);

  for (let i = 0; i < nNodes; i++) {
    xtwx[i]![i] = ridgeLambda;
  }

  for (const e of edges) {
    const w = Math.pow(decayGamma, e.ageSteps);
    const h = e.homeIdx;
    const a = e.awayIdx;
    xtwx[h]![h] = xtwx[h]![h]! + w;
    xtwx[a]![a] = xtwx[a]![a]! + w;
    xtwx[h]![a] = xtwx[h]![a]! - w;
    xtwx[a]![h] = xtwx[a]![h]! - w;
    xtwy[h] = xtwy[h]! + w * e.spread;
    xtwy[a] = xtwy[a]! - w * e.spread;
  }

  const ratings = solveLinearSystem(xtwx, xtwy);
  if (ratings === null || !ratings.every(isFiniteNumber)) return null;

  let wSqErr = 0;
  let wSum = 0;
  for (const e of edges) {
    const w = Math.pow(decayGamma, e.ageSteps);
    const pred = (ratings[e.homeIdx] as number) - (ratings[e.awayIdx] as number);
    const diff = e.spread - pred;
    wSqErr += w * diff * diff;
    wSum += w;
  }
  const residualStd = wSum > 0 ? Math.sqrt(Math.max(0, wSqErr / wSum)) : 0;

  return {
    ratings,
    residualStd,
    decayGamma,
    ridgeLambda,
  };
}

export interface OddsGraphAnomalyResult {
  readonly isAnomaly: boolean;
  readonly residual: number;
  readonly zScore: number;
  readonly zThreshold: number;
}

/** Detect news-driven market spread anomalies against predicted graph spread. */
export function detectOddsGraphLineAnomaly(
  observedSpread: number,
  predictedSpread: number,
  residualStd: number,
  zThreshold = 2.0,
): OddsGraphAnomalyResult | null {
  if (
    !isFiniteNumber(observedSpread) ||
    !isFiniteNumber(predictedSpread) ||
    !isFiniteNumber(residualStd) ||
    !isFiniteNumber(zThreshold)
  ) {
    return null;
  }
  if (residualStd <= 0 || zThreshold <= 0) return null;
  const residual = observedSpread - predictedSpread;
  const zScore = residual / residualStd;
  return {
    isAnomaly: Math.abs(zScore) >= zThreshold,
    residual,
    zScore,
    zThreshold,
  };
}

