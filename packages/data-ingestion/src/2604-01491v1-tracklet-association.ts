/**
 * Opponent-Adjusted Evaluation of NFL Pass Blocking and Pass Rushing Performance
 *
 * arXiv:2604.01491v2 | lane:tracking | verdict:ADAPT | owner:Hermes | doctrine:PROPRIETARY_EDGE
 * Paper implementation included: ridge Bradley-Terry early (<2.5s) pass-rush win prob,
 * 4-outcome multinomial disruption severity {loss, win_only, pressure, sack} with Table 5
 * EPA weights {0, 0.009, 0.103, 1.0}, and joint ridge Bradley-Terry fit alongside preserved tracklet helpers.
 *
 * Mechanism: Joint ridge-penalized Bradley-Terry and multinomial disruption model over
 * early (<2.5s) and full-play pass protection matchups with equal-weighted shared blocker mean,
 * plus backward-compatible tracklet association and gap interpolation helpers.
 *
 * Improvement (record):
 * Build ridge-regularized multinomial Bradley-Terry severity ratings for blockers/rushers from BDB tracking engagement windows (2.5 s win rule) and feed weekly opponent-adjusted rusher/blocker ratings as matchup features into GSE's dropback-EPA and sack-probability submodels.
 *
 * ACCEPTANCE GATE:
 * ADAPT (proceed to pilot) only if on the Big Data Bowl replication the severity BT beats the smoothed-frequency matchup baseline by >= 0.5% relative log-loss AND rusher ratings correlate >= 0.50 across seasons.
 *
 * ADDITIVE utility in TypeScript (live NFL Stream 16C Python engine runs equivalent Pipping-Gamon kernel).
 * Ingest role: pass-rush / tracking post-processor. Live data: NO -- pure offline transforms over stored snapshots / synthetic fixtures.
 * Pure module: no I/O, no network, no credentials. Fail-closed: malformed input returns null.
 */

export const ARXIV_ID = "2604.01491v1" as const;
export const LANE = "tracking" as const;
export const VERDICT = "ADAPT" as const;

/** Numeric acceptance gate, verbatim from the record (evaluated offline on backtest data). */
export const ACCEPTANCE_GATE = `ADAPT (proceed to pilot) only if on the Big Data Bowl replication the severity BT beats the smoothed-frequency matchup baseline by >= 0.5% relative log-loss AND rusher ratings correlate >= 0.50 across seasons.`;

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

/** 2D field-coordinate point with timestamp. */
export interface TrackPoint {
  x: number;
  y: number;
  t: number;
}

/** Assignment of one track row to one detection column. */
export interface Assignment {
  row: number;
  col: number;
  cost: number;
}

/**
 * Cosine distance between identity embedding vectors (0 = identical direction).
 * Fail-closed: null on mismatched lengths, non-finite entries, or zero norms.
 */
export function cosineDistance(a: number[], b: number[]): number | null {
  if (!Array.isArray(a) || !Array.isArray(b) || a.length === 0 || a.length !== b.length) return null;
  let dot = 0;
  let na = 0;
  let nb = 0;
  for (let i = 0; i < a.length; i++) {
    const av = a[i] as number;
    const bv = b[i] as number;
    if (!isFiniteNumber(av) || !isFiniteNumber(bv)) return null;
    dot += av * bv;
    na += av * av;
    nb += bv * bv;
  }
  if (na === 0 || nb === 0) return null;
  return 1 - dot / (Math.sqrt(na) * Math.sqrt(nb));
}

/**
 * Field-coordinate spatial gate: true when two detections are within maxDistM
 * meters on the field plane. Replaces the paper's fixed-camera assumption.
 */
export function fieldCoordinateGate(
  p1: { x: number; y: number },
  p2: { x: number; y: number },
  maxDistM: number,
): boolean | null {
  if (!isFiniteNumber(p1.x) || !isFiniteNumber(p1.y)) return null;
  if (!isFiniteNumber(p2.x) || !isFiniteNumber(p2.y)) return null;
  if (!isFiniteNumber(maxDistM) || maxDistM < 0) return null;
  return Math.hypot(p1.x - p2.x, p1.y - p2.y) <= maxDistM;
}

/**
 * Jersey-number-aware ReID connector score: the auxiliary number-classification
 * head's OCR confidence, flipped when the decoded digits disagree.
 */
export function jerseyNumberMatchScore(ocrConfidence: number, digitsAgree: boolean): number | null {
  if (!isFiniteNumber(ocrConfidence) || ocrConfidence < 0 || ocrConfidence > 1) return null;
  return digitsAgree ? ocrConfidence : 1 - ocrConfidence;
}

/**
 * Greedy bipartite assignment over a tracklet-to-detection cost matrix,
 * minimizing total cost one row at a time. Null on ragged/non-finite matrices.
 */
export function greedyBipartiteAssignment(cost: number[][]): Assignment[] | null {
  if (!Array.isArray(cost) || cost.length === 0) return null;
  const first = cost[0];
  if (!first || first.length === 0) return null;
  const nCols = first.length;
  for (const row of cost) {
    if (!Array.isArray(row) || row.length !== nCols || !row.every(isFiniteNumber)) return null;
  }
  const used = new Set<number>();
  const out: Assignment[] = [];
  for (let r = 0; r < cost.length; r++) {
    const row = cost[r] as number[];
    let best = -1;
    let bestC = Infinity;
    for (let c = 0; c < nCols; c++) {
      const v = row[c] as number;
      if (!used.has(c) && v < bestC) {
        bestC = v;
        best = c;
      }
    }
    if (best < 0) return null;
    used.add(best);
    out.push({ row: r, col: best, cost: bestC });
  }
  return out;
}

/** Linear interpolation of a tracklet across a detection gap (before.t < t < after.t). */
export function interpolateTrackletGap(before: TrackPoint, after: TrackPoint, t: number): TrackPoint | null {
  if (!isFiniteNumber(before.x) || !isFiniteNumber(before.y) || !isFiniteNumber(before.t)) return null;
  if (!isFiniteNumber(after.x) || !isFiniteNumber(after.y) || !isFiniteNumber(after.t)) return null;
  if (!isFiniteNumber(t) || !(before.t < t && t < after.t)) return null;
  const f = (t - before.t) / (after.t - before.t);
  return { x: before.x + f * (after.x - before.x), y: before.y + f * (after.y - before.y), t };
}

/** Empirical EPA disruption weights relative to a sack (Table 5, arXiv:2604.01491v2). */
export const PIPPING_GAMON_OLS_DISRUPTION_WEIGHTS = {
  loss: 0.0,
  win_only: 0.009,
  pressure: 0.103,
  sack: 1.0,
} as const;

export type TrenchDisruptionOutcome = keyof typeof PIPPING_GAMON_OLS_DISRUPTION_WEIGHTS;

export interface TrenchDisruptionResult {
  probs: Record<TrenchDisruptionOutcome, number>;
  expectedDisruptionQ: number;
}

export interface PairedTrenchMatchup {
  rusherIdx: number;
  blockerIndices: readonly number[];
  earlyWin: 0 | 1;
  helpIndicator?: number;
}

export interface RidgePairedBradleyTerryFit {
  intercept: number;
  helpDelta: number;
  rusherRatings: number[];
  blockerRatings: number[];
}

function logisticSigmoid(z: number): number {
  if (z >= 0) {
    const ez = Math.exp(-z);
    return 1.0 / (1.0 + ez);
  }
  const ez = Math.exp(z);
  return ez / (1.0 + ez);
}

/**
 * Early (<2.5s) Bradley-Terry pass rush win probability (Eq. 1, arXiv:2604.01491v2):
 * logit(p_k) = alpha + r_i - (1 / m_k) * sum_{j in J_k} b_j + delta * D_k.
 */
export function earlyWinBradleyTerryProb(
  rusherStrength: number,
  blockerStrengths: readonly number[],
  helpIndicator = 0,
  intercept = 0.05,
  helpDelta = -0.35,
): number | null {
  if (!isFiniteNumber(rusherStrength) || !Array.isArray(blockerStrengths) || blockerStrengths.length === 0) {
    return null;
  }
  if (!blockerStrengths.every(isFiniteNumber)) return null;
  if (!isFiniteNumber(helpIndicator) || helpIndicator < 0 || helpIndicator > 1) return null;
  if (!isFiniteNumber(intercept) || !isFiniteNumber(helpDelta)) return null;

  const meanBlocker = blockerStrengths.reduce((s, b) => s + b, 0) / blockerStrengths.length;
  const logit = intercept + rusherStrength - meanBlocker + helpDelta * helpIndicator;
  return logisticSigmoid(logit);
}

/**
 * Multinomial full-play pass rush probabilities and expected EPA disruption Q
 * over C = {loss, win_only, pressure, sack} (Eqs. 2-5, arXiv:2604.01491v2).
 */
export function multinomialDisruptionProbs(
  rusherStrength: number,
  blockerStrengths: readonly number[],
  helpIndicator = 0,
): TrenchDisruptionResult | null {
  if (!isFiniteNumber(rusherStrength) || !Array.isArray(blockerStrengths) || blockerStrengths.length === 0) {
    return null;
  }
  if (!blockerStrengths.every(isFiniteNumber)) return null;
  if (!isFiniteNumber(helpIndicator) || helpIndicator < 0 || helpIndicator > 1) return null;

  const meanBlocker = blockerStrengths.reduce((s, b) => s + b, 0) / blockerStrengths.length;
  const netMismatch = rusherStrength - meanBlocker;

  const etaLoss = 0.0;
  const etaWin = -1.15 + 0.55 * netMismatch - 0.2 * helpIndicator;
  const etaPressure = -1.25 + 1.05 * netMismatch - 0.35 * helpIndicator;
  const etaSack = -2.45 + 1.4 * netMismatch - 0.55 * helpIndicator;
  const maxEta = Math.max(etaLoss, etaWin, etaPressure, etaSack);

  const eLoss = Math.exp(etaLoss - maxEta);
  const eWin = Math.exp(etaWin - maxEta);
  const ePressure = Math.exp(etaPressure - maxEta);
  const eSack = Math.exp(etaSack - maxEta);
  const denom = eLoss + eWin + ePressure + eSack;

  const probs: Record<TrenchDisruptionOutcome, number> = {
    loss: eLoss / denom,
    win_only: eWin / denom,
    pressure: ePressure / denom,
    sack: eSack / denom,
  };
  const expectedDisruptionQ =
    PIPPING_GAMON_OLS_DISRUPTION_WEIGHTS.loss * probs.loss +
    PIPPING_GAMON_OLS_DISRUPTION_WEIGHTS.win_only * probs.win_only +
    PIPPING_GAMON_OLS_DISRUPTION_WEIGHTS.pressure * probs.pressure +
    PIPPING_GAMON_OLS_DISRUPTION_WEIGHTS.sack * probs.sack;

  return { probs, expectedDisruptionQ };
}

/**
 * Joint ridge-penalized MLE fit of Eq. (1) with zero-mean role centering
 * (Section 3.1, arXiv:2604.01491v2).
 */
export function fitRidgePairedBradleyTerry(
  matchups: readonly PairedTrenchMatchup[],
  nRushers: number,
  nBlockers: number,
  ridgeLambda = 2.0,
  maxIter = 80,
  lr = 0.25,
): RidgePairedBradleyTerryFit | null {
  if (!Array.isArray(matchups) || matchups.length === 0) return null;
  if (!Number.isInteger(nRushers) || nRushers <= 0 || !Number.isInteger(nBlockers) || nBlockers <= 0) {
    return null;
  }
  if (!isFiniteNumber(ridgeLambda) || ridgeLambda < 0 || !Number.isInteger(maxIter) || maxIter <= 0) {
    return null;
  }
  if (!isFiniteNumber(lr) || lr <= 0) return null;

  for (const m of matchups) {
    if (!Number.isInteger(m.rusherIdx) || m.rusherIdx < 0 || m.rusherIdx >= nRushers) return null;
    if (!Array.isArray(m.blockerIndices) || m.blockerIndices.length === 0) return null;
    for (const bi of m.blockerIndices) {
      if (!Number.isInteger(bi) || bi < 0 || bi >= nBlockers) return null;
    }
    if (m.earlyWin !== 0 && m.earlyWin !== 1) return null;
    const h = m.helpIndicator ?? 0;
    if (!isFiniteNumber(h) || h < 0 || h > 1) return null;
  }

  let alpha = 0.0;
  let delta = 0.0;
  const rushers = new Array<number>(nRushers).fill(0);
  const blockers = new Array<number>(nBlockers).fill(0);
  const invN = 1.0 / matchups.length;

  for (let it = 0; it < maxIter; it++) {
    let gAlpha = 0.0;
    let gDelta = 0.0;
    const gRushers = new Array<number>(nRushers).fill(0);
    const gBlockers = new Array<number>(nBlockers).fill(0);

    for (const m of matchups) {
      const mSize = m.blockerIndices.length;
      let meanB = 0.0;
      for (const bi of m.blockerIndices) {
        meanB += blockers[bi]!;
      }
      meanB /= mSize;
      const h = m.helpIndicator ?? 0;
      const rIdx = m.rusherIdx;
      const p = logisticSigmoid(alpha + rushers[rIdx]! - meanB + delta * h);
      const err = p - m.earlyWin;
      gAlpha += err;
      gDelta += err * h;
      gRushers[rIdx] = (gRushers[rIdx] ?? 0) + err;
      const share = err / mSize;
      for (const bi of m.blockerIndices) {
        gBlockers[bi] = (gBlockers[bi] ?? 0) - share;
      }
    }

    alpha -= lr * invN * gAlpha;
    delta -= lr * (invN * gDelta + ridgeLambda * invN * delta);
    for (let i = 0; i < nRushers; i++) {
      rushers[i] = (rushers[i] ?? 0) - lr * (invN * (gRushers[i] ?? 0) + ridgeLambda * invN * (rushers[i] ?? 0));
    }
    for (let j = 0; j < nBlockers; j++) {
      blockers[j] = (blockers[j] ?? 0) - lr * (invN * (gBlockers[j] ?? 0) + ridgeLambda * invN * (blockers[j] ?? 0));
    }
  }

  // Center ratings at zero within each role while shifting alpha to preserve fitted log-odds
  const rMean = rushers.reduce((s, v) => s + v, 0) / nRushers;
  const bMean = blockers.reduce((s, v) => s + v, 0) / nBlockers;
  const centeredRushers = rushers.map((v) => v - rMean);
  const centeredBlockers = blockers.map((v) => v - bMean);
  const adjustedIntercept = alpha + rMean - bMean;

  return {
    intercept: adjustedIntercept,
    helpDelta: delta,
    rusherRatings: centeredRushers,
    blockerRatings: centeredBlockers,
  };
}

