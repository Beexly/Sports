/**
 * Forecasting Soccer Matches through Distributions
 *
 * arXiv:2501.05873v1 | lane:markets | verdict:ADAPT | owner:Mimo | doctrine:BASELINE
 *
 * Mechanism: Elo-conditioned shot quantity and shot quality (xG/shot) distribution match
 * forecasting (Negative Binomial / Poisson grid) alongside market microstructure devigging/CLV primitives.
 *
 * Improvement (record):
 * Replace independent-marginal generative simulation with joint modeling of plays-per-game and EPA-per-play via a copula or conditional model (EPA-per-play | pace decile), since fast high-play games systematically tilt efficiency, to fix the extreme-tail (blowout) miscalibration that independent sampling produces.
 *
 * ACCEPTANCE GATE:
 * Adopt the simulation-pipeline variant if, on walk-forward 2024 weeks 1-18, its moneyline Brier score beats the bookmaker-consensus-implied Brier by >= 0.002 AND beats GSE's current engine Brier by >= 0.002. Reject if it trails the bookmaker baseline.
 *
 * ADDITIVE utility. Not wired into any live ingestion path (wiring changes production data flow and is a NEEDS HUMAN CALL).
 * Ingest role: match shot-distribution forecaster and market feed normalizer. Live data: NO -- pure offline transforms over stored snapshots / synthetic fixtures.
 * Pure module: no I/O, no network, no credentials. Fail-closed: malformed input returns null.
 */

export const ARXIV_ID = "2501.05873v1" as const;
export const LANE = "markets" as const;
export const VERDICT = "ADAPT" as const;

/** Numeric acceptance gate, verbatim from the record (evaluated offline on backtest data). */
export const ACCEPTANCE_GATE = `Adopt the simulation-pipeline variant if, on walk-forward 2024 weeks 1-18, its moneyline Brier score beats the bookmaker-consensus-implied Brier by >= 0.002 AND beats GSE's current engine Brier by >= 0.002. Reject if it trails the bookmaker baseline.`;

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

export interface EloShotProjection {
  homeShotsMean: number;
  awayShotsMean: number;
  homeXgPerShot: number;
  awayXgPerShot: number;
  homeExpectedGoals: number;
  awayExpectedGoals: number;
}

export interface ShotDistributionForecastParams {
  homeShotsMean: number;
  awayShotsMean: number;
  homeXgPerShot: number;
  awayXgPerShot: number;
  overdispersionKappa?: number;
  maxGoals?: number;
}

export interface MatchOutcomeFromShots {
  homeWinProb: number;
  drawProb: number;
  awayWinProb: number;
  expectedHomeGoals: number;
  expectedAwayGoals: number;
}

function clampFiniteDist(x: number, lo: number, hi: number): number {
  return Math.max(lo, Math.min(hi, x));
}

function goalGridPmf(lambda: number, kappa: number, maxGoals: number): number[] {
  const pmf = new Array<number>(maxGoals + 1).fill(0);
  if (kappa <= 1e-12) {
    let p = Math.exp(-lambda);
    pmf[0] = p;
    for (let k = 1; k <= maxGoals; k++) {
      p = (p * lambda) / k;
      pmf[k] = p;
    }
  } else {
    const r = 1.0 / kappa;
    const scale = r + lambda;
    const pSuccess = r / scale;
    const qFail = lambda / scale;
    let p = Math.exp(r * Math.log(pSuccess));
    pmf[0] = p;
    for (let k = 1; k <= maxGoals; k++) {
      p = p * ((r + k - 1) / k) * qFail;
      pmf[k] = p;
    }
  }
  const total = pmf.reduce((s, v) => s + v, 0);
  if (total <= 0) {
    pmf[0] = 1.0;
    return pmf;
  }
  return pmf.map((v) => v / total);
}

/**
 * Predict shot-quantity and shot-quality (xG/shot) means conditioned on dynamic Elo
 * (Mendes-Neves et al., arXiv:2501.05873v1).
 */
export function eloExpectedShotVolumeAndQuality(
  homeElo: number,
  awayElo: number,
  baseShots = 12.5,
  baseXgPerShot = 0.105,
  homeAdvElo = 55,
): EloShotProjection | null {
  if (
    !isFiniteNumber(homeElo) ||
    !isFiniteNumber(awayElo) ||
    !isFiniteNumber(baseShots) ||
    !isFiniteNumber(baseXgPerShot) ||
    !isFiniteNumber(homeAdvElo) ||
    baseShots <= 0 ||
    baseXgPerShot <= 0
  ) {
    return null;
  }

  const eloDiff = homeElo + homeAdvElo - awayElo;
  const homeShotsMean = clampFiniteDist(baseShots * Math.exp(0.00085 * eloDiff), 3.0, 30.0);
  const awayShotsMean = clampFiniteDist(baseShots * Math.exp(-0.00085 * eloDiff), 3.0, 30.0);
  const homeXgPerShot = clampFiniteDist(baseXgPerShot * Math.exp(0.00035 * eloDiff), 0.03, 0.35);
  const awayXgPerShot = clampFiniteDist(baseXgPerShot * Math.exp(-0.00035 * eloDiff), 0.03, 0.35);

  return {
    homeShotsMean,
    awayShotsMean,
    homeXgPerShot,
    awayXgPerShot,
    homeExpectedGoals: homeShotsMean * homeXgPerShot,
    awayExpectedGoals: awayShotsMean * awayXgPerShot,
  };
}

/**
 * Forecast three-way match probabilities {Home, Draw, Away} by summing over Poisson or
 * overdispersed Negative-Binomial goal PMFs parameterized by shot quantity x shot quality
 * (arXiv:2501.05873v1).
 */
export function forecastMatchFromShotDistributions(
  params: ShotDistributionForecastParams,
): MatchOutcomeFromShots | null {
  const {
    homeShotsMean,
    awayShotsMean,
    homeXgPerShot,
    awayXgPerShot,
    overdispersionKappa = 0.15,
    maxGoals = 12,
  } = params;

  if (
    !isFiniteNumber(homeShotsMean) ||
    !isFiniteNumber(awayShotsMean) ||
    !isFiniteNumber(homeXgPerShot) ||
    !isFiniteNumber(awayXgPerShot) ||
    !isFiniteNumber(overdispersionKappa) ||
    !Number.isInteger(maxGoals) ||
    homeShotsMean <= 0 ||
    awayShotsMean <= 0 ||
    homeXgPerShot <= 0 ||
    awayXgPerShot <= 0 ||
    overdispersionKappa < 0 ||
    maxGoals < 1
  ) {
    return null;
  }

  const lambdaH = homeShotsMean * homeXgPerShot;
  const lambdaA = awayShotsMean * awayXgPerShot;
  const pmfH = goalGridPmf(lambdaH, overdispersionKappa, maxGoals);
  const pmfA = goalGridPmf(lambdaA, overdispersionKappa, maxGoals);

  let homeWinProb = 0.0;
  let drawProb = 0.0;
  let awayWinProb = 0.0;
  let expectedHomeGoals = 0.0;
  let expectedAwayGoals = 0.0;

  for (let gh = 0; gh <= maxGoals; gh++) {
    const ph = pmfH[gh]!;
    expectedHomeGoals += gh * ph;
    for (let ga = 0; ga <= maxGoals; ga++) {
      const joint = ph * pmfA[ga]!;
      if (gh > ga) {
        homeWinProb += joint;
      } else if (gh === ga) {
        drawProb += joint;
      } else {
        awayWinProb += joint;
      }
    }
  }
  for (let ga = 0; ga <= maxGoals; ga++) {
    expectedAwayGoals += ga * pmfA[ga]!;
  }

  return {
    homeWinProb,
    drawProb,
    awayWinProb,
    expectedHomeGoals,
    expectedAwayGoals,
  };
}
