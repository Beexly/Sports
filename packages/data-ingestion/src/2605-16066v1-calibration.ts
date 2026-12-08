/**
 * A Market-Calibrated Accelerated Failure Time Model for In-Play Football Forecasting
 *
 * arXiv:2605.16066v1 | lane:calibration | verdict:ADAPT | owner:Mimo | doctrine:BASELINE
 *
 * Mechanism: Calibration diagnostics: Brier score, clamped log-loss, binned reliability diagrams with expected calibration error, and pool-adjacent-violators isotonic recalibration.
 *
 * Improvement (record):
 * Calibrate GSE NFL team strengths per game to kickoff consensus lines (The Odds API consensus): minimize the sum of squared gaps between market-implied and engine probs over spread/moneyline/total implied probs, with the totals market fixing the absolute scoring level (identifiability fix), and report the calibration-shift distribution per team as an engine-honesty diagnostic.
 *
 * ACCEPTANCE GATE:
 * Accept into the engine lane if: (1) the kickoff-calibration objective is implemented and its identifiability fix (totals-equivalent market) documented; (2) held-out accuracy/RPS/log-loss reported against market-implied probabilities; (3) any profitability claim passes the goal-window-style timing control.
 *
 * ADDITIVE utility. Not wired into any live ingestion path (wiring changes production data flow and is a NEEDS HUMAN CALL).
 * Ingest role: calibration diagnostic. Live data: NO - pure offline transforms over stored snapshots / synthetic fixtures.
 * Pure module: no I/O, no network, no credentials. Fail-closed: malformed input returns null.
 */

export const ARXIV_ID = "2605.16066v1" as const;
export const LANE = "calibration" as const;
export const VERDICT = "ADAPT" as const;

/** Numeric acceptance gate, verbatim from the record (evaluated offline on backtest data). */
export const ACCEPTANCE_GATE = `Accept into the engine lane if: (1) the kickoff-calibration objective is implemented and its identifiability fix (totals-equivalent market) documented; (2) held-out accuracy/RPS/log-loss reported against market-implied probabilities; (3) any profitability claim passes the goal-window-style timing control.`;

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

/** One bin of a reliability diagram. */
export interface ReliabilityBin {
  bin: number;
  n: number;
  avgProb: number;
  avgOutcome: number;
}

function checkPairs(probs: number[], outcomes: number[]): boolean {
  if (probs.length !== outcomes.length || probs.length === 0) return false;
  for (let i = 0; i < probs.length; i++) {
    const p = probs[i] as number;
    const o = outcomes[i] as number;
    if (!isFiniteNumber(p) || p < 0 || p > 1 || (o !== 0 && o !== 1)) return false;
  }
  return true;
}

/** Mean squared error between predicted probabilities and 0/1 outcomes. */
export function brierScore(probs: number[], outcomes: number[]): number | null {
  if (!checkPairs(probs, outcomes)) return null;
  let s = 0;
  for (let i = 0; i < probs.length; i++) {
    const p = probs[i] as number;
    const o = outcomes[i] as number;
    s += (p - o) * (p - o);
  }
  return s / probs.length;
}

/** Binary log-loss with probability clamping to [eps, 1-eps]. */
export function logLoss(probs: number[], outcomes: number[], eps = 1e-15): number | null {
  if (!checkPairs(probs, outcomes)) return null;
  if (!isFiniteNumber(eps) || eps <= 0 || eps >= 0.5) return null;
  let s = 0;
  for (let i = 0; i < probs.length; i++) {
    const p = probs[i] as number;
    const o = outcomes[i] as number;
    const c = Math.min(1 - eps, Math.max(eps, p));
    s += o === 1 ? -Math.log(c) : -Math.log(1 - c);
  }
  return s / probs.length;
}

/** Binned reliability diagram (equal-width bins over [0,1]). */
export function reliabilityBins(probs: number[], outcomes: number[], bins = 10): ReliabilityBin[] | null {
  if (!checkPairs(probs, outcomes)) return null;
  if (!Number.isInteger(bins) || bins <= 0) return null;
  const sums: Array<{ sp: number; so: number; n: number }> = Array.from({ length: bins }, () => ({
    sp: 0,
    so: 0,
    n: 0,
  }));
  for (let i = 0; i < probs.length; i++) {
    const p = probs[i] as number;
    const o = outcomes[i] as number;
    const b = Math.min(bins - 1, Math.floor(p * bins));
    const slot = sums[b] as { sp: number; so: number; n: number };
    slot.sp += p;
    slot.so += o;
    slot.n += 1;
  }
  return sums.map((s, bin) => ({
    bin,
    n: s.n,
    avgProb: s.n > 0 ? s.sp / s.n : 0,
    avgOutcome: s.n > 0 ? s.so / s.n : 0,
  }));
}

/** Expected calibration error: n-weighted mean |avgProb - avgOutcome|. */
export function ece(probs: number[], outcomes: number[], bins = 10): number | null {
  const rb = reliabilityBins(probs, outcomes, bins);
  if (rb === null) return null;
  const n = probs.length;
  let e = 0;
  for (const b of rb) e += (b.n / n) * Math.abs(b.avgProb - b.avgOutcome);
  return e;
}

/**
 * Pool Adjacent Violators Algorithm: isotonic (non-decreasing) regression fit
 * over a sequence, used as a recalibration map. Returns fitted values.
 */
export function poolAdjacentViolators(y: number[]): number[] | null {
  if (y.length === 0 || !y.every(isFiniteNumber)) return null;
  const blocks: Array<{ vals: number[]; avg: number }> = y.map((v) => ({ vals: [v], avg: v }));
  let i = 0;
  while (i < blocks.length - 1) {
    const cur = blocks[i] as { vals: number[]; avg: number };
    const nxt = blocks[i + 1] as { vals: number[]; avg: number };
    if (cur.avg <= nxt.avg) {
      i++;
      continue;
    }
    const merged = cur.vals.concat(nxt.vals);
    const avg = merged.reduce((s, v) => s + v, 0) / merged.length;
    blocks.splice(i, 2, { vals: merged, avg });
    if (i > 0) i--;
  }
  const out: number[] = [];
  for (const b of blocks) {
    for (const _v of b.vals) out.push(b.avg);
  }
  return out;
}

export interface WeibullAftGoalResult {
  readonly timeT: number;
  readonly shapeK: number;
  readonly linearPredictor: number;
  readonly scaleLambda: number;
  readonly survival: number;
  readonly cdf: number;
  readonly hazard: number;
}

/**
 * Market-Calibrated Accelerated Failure Time Weibull Goal Survival (arXiv:2605.16066v1):
 *   S(t) = exp(-(t * exp(-eta))^k), h(t) = k * exp(-eta) * (t * exp(-eta))^(k - 1).
 */
export function weibullAftGoalSurvival(
  t: number,
  shapeK: number,
  linearPredictor: number,
): WeibullAftGoalResult | null {
  if (!isFiniteNumber(t) || !isFiniteNumber(shapeK) || !isFiniteNumber(linearPredictor)) {
    return null;
  }
  if (t < 0 || shapeK <= 0) return null;
  const clampedEta = Math.max(-30, Math.min(30, linearPredictor));
  const scaleLambda = Math.exp(-clampedEta);
  const u = t * scaleLambda;
  const survival = Math.exp(-Math.pow(u, shapeK));
  const hazard =
    t === 0
      ? shapeK === 1
        ? scaleLambda
        : 0
      : shapeK * scaleLambda * Math.pow(u, shapeK - 1);

  return {
    timeT: t,
    shapeK,
    linearPredictor,
    scaleLambda,
    survival,
    cdf: 1 - survival,
    hazard,
  };
}

export interface MarketInitialisedStrengthResult {
  readonly normHomeWin: number;
  readonly normDraw: number;
  readonly normAwayWin: number;
  readonly totalPaceFactor: number;
  readonly homeAttackStrength: number;
  readonly awayAttackStrength: number;
  readonly drawSuppressionFactor: number;
  readonly identifiabilityAnchoredByTotal: true;
}

/**
 * Anchor AFT scoring level and team strength priors using de-vigged kickoff 3-way odds
 * (resolving early-season identifiability via total scoring / draw-rate anchoring).
 */
export function fitMarketInitialisedTeamStrengths(
  impliedHomeWin: number,
  impliedDraw: number,
  impliedAwayWin: number,
  alphaScale = 1.0,
): MarketInitialisedStrengthResult | null {
  if (
    !isFiniteNumber(impliedHomeWin) ||
    !isFiniteNumber(impliedDraw) ||
    !isFiniteNumber(impliedAwayWin) ||
    !isFiniteNumber(alphaScale)
  ) {
    return null;
  }
  if (impliedHomeWin <= 0 || impliedDraw <= 0 || impliedAwayWin <= 0 || alphaScale <= 0) {
    return null;
  }
  const s = impliedHomeWin + impliedDraw + impliedAwayWin;
  if (s <= 0) return null;
  const normHomeWin = impliedHomeWin / s;
  const normDraw = impliedDraw / s;
  const normAwayWin = impliedAwayWin / s;

  const totalPaceFactor = alphaScale * (1 - normDraw);
  const halfLogDiff = 0.5 * Math.log(normHomeWin / normAwayWin);
  const baseLevel = Math.log(Math.max(1e-6, totalPaceFactor));

  return {
    normHomeWin,
    normDraw,
    normAwayWin,
    totalPaceFactor,
    homeAttackStrength: baseLevel + halfLogDiff,
    awayAttackStrength: baseLevel - halfLogDiff,
    drawSuppressionFactor: 1 - normDraw,
    identifiabilityAnchoredByTotal: true,
  };
}

