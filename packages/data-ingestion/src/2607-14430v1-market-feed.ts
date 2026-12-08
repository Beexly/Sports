/**
 * Prices, Probabilities, and Parlays: Systematic Bias in Sports Prediction Markets
 *
 * arXiv:2607.14430v1 - lane:markets - verdict:ADAPT - owner:Mimo - doctrine:BASELINE
 *
 * Mechanism: Market microstructure primitives (American implied prob, devig, CLV, consensus, steam)
 * plus Moshrefi (arXiv:2607.14430v1) TTE-conditioned Platt/Prelec calibration and geometric leg-count
 * parlay markup C_hat(p) = p_cal - delta_k * p_cal * (1 - p_cal) + 2-to-5 leg price-ratio bias audit.
 *
 * Improvement (record):
 * Apply a time-to-expiry-conditioned (TTE-bucketed power-logit/Platt) calibration map to every GSE market-implied probability before it enters the engine, plus a parlay-specific calibration audit comparing SGP quoted prices against the product of book leg prices.
 *
 * ACCEPTANCE GATE:
 * ADAPT the TTE-conditional calibration into GSE's market-implied pipeline if, on one held-out NFL season: (a) the [0,10)-minute bucket gamma-hat differs from the pooled estimate with p<0.05 AND the TTE-conditional map improves log-loss over the pooled map by >=0.005 nats; (b) for parlays, adopt the parlay-specific calibration only if median R deviates from 1.0 by >=2% in the 2-5 leg cells.
 *
 * ADDITIVE utility. Not wired into any live ingestion path (wiring changes production data flow and is a NEEDS HUMAN CALL).
 * Ingest role: market feed normalizer & TTE/parlay bias audit. Live data: NO -- pure offline transforms over stored snapshots / synthetic fixtures.
 * Pure module: no I/O, no network, no credentials. Fail-closed: malformed input returns null.
 */

export const ARXIV_ID = "2607.14430v1" as const;
export const LANE = "markets" as const;
export const VERDICT = "ADAPT" as const;

/** Numeric acceptance gate, verbatim from the record (evaluated offline on backtest data). */
export const ACCEPTANCE_GATE = `ADAPT the TTE-conditional calibration into GSE's market-implied pipeline if, on one held-out NFL season: (a) the [0,10)-minute bucket gamma-hat differs from the pooled estimate with p<0.05 AND the TTE-conditional map improves log-loss over the pooled map by >=0.005 nats; (b) for parlays, adopt the parlay-specific calibration only if median R deviates from 1.0 by >=2% in the 2-5 leg cells.`;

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

function clampProb(p: number, eps = 1e-9): number {
  return Math.min(1 - eps, Math.max(eps, p));
}

function logitProb(p: number): number {
  const pc = clampProb(p, 1e-9);
  return Math.log(pc / (1 - pc));
}

function sigmoidLogit(z: number): number {
  if (z >= 0) {
    const ez = Math.exp(-Math.min(z, 60));
    return 1 / (1 + ez);
  }
  const ez = Math.exp(Math.max(z, -60));
  return ez / (1 + ez);
}

export interface KalshiTteParlayResult {
  rawProb: number;
  calibratedProb: number;
  tteHours: number;
  nearExpiryPrelecWarning: boolean;
  legCount: number;
  deltaParlay: number;
  correctedParlayProb: number;
  parlayOverpricingDrag: number;
  autoQuarantineParlay: boolean;
}

/**
 * Exact parity port of Moshrefi (arXiv:2607.14430v1) TTE Platt/Prelec warning & parlay markup audit:
 *   p_cal = sigmoid(plattA * logit(p_raw) + plattB)
 *   nearExpiryPrelecWarning = tteHours <= 10 / 60
 *   delta_k = min(0.95, baseParlayDelta * legGrowth^(legCount - 2)) for legCount >= 2
 *   C_hat(p) = max(1e-9, p_cal - delta_k * p_cal * (1 - p_cal))
 */
export function evaluateKalshiTteAndParlayOverpricing(
  rawProb: number,
  tteHours: number,
  legCount = 1,
  plattA = 1.0,
  plattB = 0.0,
  baseParlayDelta = 0.08,
  legGrowth = 1.35,
): KalshiTteParlayResult | null {
  if (
    !isFiniteNumber(rawProb) ||
    rawProb <= 0 ||
    rawProb >= 1 ||
    !isFiniteNumber(tteHours) ||
    tteHours < 0 ||
    !Number.isInteger(legCount) ||
    legCount < 1 ||
    !isFiniteNumber(plattA) ||
    plattA <= 0 ||
    !isFiniteNumber(plattB) ||
    !isFiniteNumber(baseParlayDelta) ||
    baseParlayDelta < 0 ||
    !isFiniteNumber(legGrowth) ||
    legGrowth < 1.0
  ) {
    return null;
  }

  const calibratedProb = sigmoidLogit(plattA * logitProb(rawProb) + plattB);
  const nearExpiryPrelecWarning = tteHours <= 10.0 / 60.0;
  const deltaParlay =
    legCount >= 2 ? Math.min(0.95, baseParlayDelta * Math.pow(legGrowth, legCount - 2)) : 0;
  const correctedParlayProb =
    legCount >= 2
      ? Math.max(1e-9, calibratedProb - deltaParlay * calibratedProb * (1 - calibratedProb))
      : calibratedProb;
  const parlayOverpricingDrag = Math.max(0, calibratedProb - correctedParlayProb);
  const autoQuarantineParlay = legCount >= 2 && parlayOverpricingDrag >= 0.02;

  return {
    rawProb,
    calibratedProb,
    tteHours,
    nearExpiryPrelecWarning,
    legCount,
    deltaParlay,
    correctedParlayProb,
    parlayOverpricingDrag,
    autoQuarantineParlay,
  };
}

export interface ParlayPriceRatioAudit {
  legCount: number;
  quotedParlayProb: number;
  independentProductProb: number;
  priceRatioR: number;
  inTwoToFiveLegCell: boolean;
  deviatesByAtLeast2Pct: boolean;
}

/**
 * Audit quoted parlay price relative to the independent product of book leg implied probabilities:
 *   R = quotedParlayProb / prod_i legImpliedProbs[i]
 * Flags deviations |R - 1| >= 0.02 in the 2-5 leg acceptance-gate cell.
 */
export function auditParlayPriceRatioBias(
  quotedParlayProb: number,
  legImpliedProbs: readonly number[],
): ParlayPriceRatioAudit | null {
  if (
    !isFiniteNumber(quotedParlayProb) ||
    quotedParlayProb <= 0 ||
    quotedParlayProb >= 1 ||
    !Array.isArray(legImpliedProbs) ||
    legImpliedProbs.length === 0 ||
    !legImpliedProbs.every((p) => isFiniteNumber(p) && p > 0 && p < 1)
  ) {
    return null;
  }
  const independentProductProb = legImpliedProbs.reduce((acc, p) => acc * p, 1);
  if (independentProductProb <= 0) return null;
  const priceRatioR = quotedParlayProb / independentProductProb;
  const legCount = legImpliedProbs.length;
  const inTwoToFiveLegCell = legCount >= 2 && legCount <= 5;
  return {
    legCount,
    quotedParlayProb,
    independentProductProb,
    priceRatioR,
    inTwoToFiveLegCell,
    deviatesByAtLeast2Pct: Math.abs(priceRatioR - 1) >= 0.02,
  };
}
