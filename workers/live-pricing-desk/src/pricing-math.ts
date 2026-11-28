export interface DevigOptions {
  tolerance?: number;
  maxIterations?: number;
}

export interface DevigResult {
  method: "multiplicative" | "power" | "shin";
  fairProbs: number[];
  overround: number;
  exponentK?: number;
  insiderShareZ?: number;
}

export interface BakerMcHaleKellyInput {
  fairProb: number;
  decimalOdds: number;
  bankrollUsd: number;
  limitUsd: number;
  probStdErr?: number;
  effectiveSampleSize?: number;
  kellyFraction?: number;
  maxBankrollFraction?: number;
}

export interface BakerMcHaleKellyResult {
  edgeProb: number;
  expectedValueRate: number;
  fullKellyFraction: number;
  shrinkageFactor: number;
  kellyFractionApplied: number;
  maxBankrollFractionApplied: number;
  uncappedFraction: number;
  bankrollCappedFraction: number;
  uncappedStakeUsd: number;
  stakeUsd: number;
  appliedBankrollFraction: number;
  limitUsd: number;
  limitedByBookLimit: boolean;
  limitedByBankrollCeiling: boolean;
}

export const MAX_KELLY_FRACTION_CAP = 0.30;
export const DEFAULT_KELLY_FRACTION = 0.25;
export const MAX_BANKROLL_FRACTION_CEILING = 0.05;
export const DEFAULT_PROB_STD_ERR = 0.025;

export function americanToDecimal(american: number): number {
  if (!Number.isFinite(american) || Math.abs(american) < 100) {
    throw new Error(`Invalid American odds: ${american}`);
  }
  if (american > 0) {
    return 1 + american / 100;
  }
  return 1 + 100 / Math.abs(american);
}

export function decimalToAmerican(decimal: number): number {
  if (!Number.isFinite(decimal) || decimal <= 1) {
    throw new Error(`Invalid decimal odds: ${decimal}`);
  }
  if (decimal >= 2) {
    return Math.round((decimal - 1) * 100);
  }
  return Math.round(-100 / (decimal - 1));
}

export function americanToImpliedProb(american: number): number {
  return 1 / americanToDecimal(american);
}

export function decimalToImpliedProb(decimal: number): number {
  if (!Number.isFinite(decimal) || decimal <= 1) {
    throw new Error(`Invalid decimal odds: ${decimal}`);
  }
  return 1 / decimal;
}

export function impliedProbToDecimal(prob: number): number {
  if (!Number.isFinite(prob) || prob <= 0 || prob >= 1) {
    throw new Error(`Invalid implied probability: ${prob}`);
  }
  return 1 / prob;
}

export function impliedProbToAmerican(prob: number): number {
  return decimalToAmerican(impliedProbToDecimal(prob));
}

export function resolveQuoteOdds(quote: {
  americanOdds?: number;
  decimalOdds?: number;
  impliedProb?: number;
}): { impliedProb: number; decimalOdds: number; americanOdds: number } {
  if (
    quote.decimalOdds !== undefined &&
    Number.isFinite(quote.decimalOdds) &&
    quote.decimalOdds > 1
  ) {
    const decimalOdds = quote.decimalOdds;
    return {
      decimalOdds,
      impliedProb: decimalToImpliedProb(decimalOdds),
      americanOdds: decimalToAmerican(decimalOdds),
    };
  }
  if (
    quote.americanOdds !== undefined &&
    Number.isFinite(quote.americanOdds) &&
    Math.abs(quote.americanOdds) >= 100
  ) {
    const decimalOdds = americanToDecimal(quote.americanOdds);
    return {
      decimalOdds,
      impliedProb: 1 / decimalOdds,
      americanOdds: quote.americanOdds,
    };
  }
  if (
    quote.impliedProb !== undefined &&
    Number.isFinite(quote.impliedProb) &&
    quote.impliedProb > 0 &&
    quote.impliedProb < 1
  ) {
    const impliedProb = quote.impliedProb;
    const decimalOdds = impliedProbToDecimal(impliedProb);
    return {
      decimalOdds,
      impliedProb,
      americanOdds: decimalToAmerican(decimalOdds),
    };
  }
  throw new Error("Quote does not contain valid odds or implied probability");
}

function validateImpliedProbs(impliedProbs: number[]): number {
  if (impliedProbs.length < 2) {
    throw new Error("At least 2 outcomes are required for de-vigging");
  }
  let sum = 0;
  for (const p of impliedProbs) {
    if (!Number.isFinite(p) || p <= 0 || p >= 1) {
      throw new Error(`Invalid implied probability in vector: ${p}`);
    }
    sum += p;
  }
  return sum;
}

export function multiplicativeDevig(impliedProbs: number[]): DevigResult {
  const overround = validateImpliedProbs(impliedProbs);
  const fairProbs = impliedProbs.map((p) => p / overround);
  return {
    method: "multiplicative",
    fairProbs,
    overround,
  };
}

/**
 * Power de-vigging: solves sum_i(p_i^k) = 1 via bisection.
 * For overround > 1, k > 1, which penalizes longshots proportionally more
 * than favorites to remove favorite-longshot bias.
 */
export function powerDevig(
  impliedProbs: number[],
  options?: DevigOptions,
): DevigResult {
  const overround = validateImpliedProbs(impliedProbs);
  const tolerance = options?.tolerance ?? 1e-12;
  const maxIterations = options?.maxIterations ?? 120;

  if (Math.abs(overround - 1) <= tolerance) {
    return {
      method: "power",
      fairProbs: [...impliedProbs],
      overround,
      exponentK: 1,
    };
  }

  const evalSum = (k: number): number => {
    let acc = 0;
    for (const p of impliedProbs) {
      acc += Math.pow(p, k);
    }
    return acc;
  };

  let lo = overround > 1 ? 1 : 1e-4;
  let hi = overround > 1 ? 2 : 1;

  if (overround > 1) {
    while (evalSum(hi) > 1 && hi < 1e6) {
      hi *= 2;
    }
  } else {
    while (evalSum(lo) < 1 && lo > 1e-9) {
      lo *= 0.5;
    }
  }

  let kMid = (lo + hi) / 2;
  for (let i = 0; i < maxIterations; i++) {
    kMid = (lo + hi) / 2;
    const val = evalSum(kMid);
    if (Math.abs(val - 1) <= tolerance) {
      break;
    }
    // evalSum(k) is strictly decreasing in k since 0 < p_i < 1
    if (val > 1) {
      lo = kMid;
    } else {
      hi = kMid;
    }
  }

  const powered = impliedProbs.map((p) => Math.pow(p, kMid));
  const poweredSum = powered.reduce((a, b) => a + b, 0);
  const fairProbs = powered.map((v) => v / poweredSum);

  return {
    method: "power",
    fairProbs,
    overround,
    exponentK: kMid,
  };
}

/**
 * Shin (1993) insider-trading de-vigging solver.
 * Solves for insider share z in [0, 1) such that:
 *   sum_i ((sqrt(z^2 + 4 * (1 - z) * (p_i^2 / S)) - z) / (2 * (1 - z))) = 1
 * where S = sum_i p_i (overround).
 */
export function shinDevig(
  impliedProbs: number[],
  options?: DevigOptions,
): DevigResult {
  const overround = validateImpliedProbs(impliedProbs);
  const tolerance = options?.tolerance ?? 1e-12;
  const maxIterations = options?.maxIterations ?? 120;

  if (Math.abs(overround - 1) <= tolerance) {
    return {
      method: "shin",
      fairProbs: [...impliedProbs],
      overround,
      insiderShareZ: 0,
    };
  }

  if (overround < 1) {
    // Negative-vig (arbitrage) market has no positive insider share z >= 0.
    const mult = multiplicativeDevig(impliedProbs);
    return {
      method: "shin",
      fairProbs: mult.fairProbs,
      overround,
      insiderShareZ: 0,
    };
  }

  const shinProbsForZ = (z: number): number[] => {
    const oneMinusZ = 1 - z;
    const denom = 2 * oneMinusZ;
    const zSq = z * z;
    return impliedProbs.map((p) => {
      const term = Math.sqrt(zSq + (4 * oneMinusZ * (p * p)) / overround) - z;
      return term / denom;
    });
  };

  let lo = 0;
  let hi = 1 - 1e-12;
  let zMid = 0;

  for (let i = 0; i < maxIterations; i++) {
    zMid = (lo + hi) / 2;
    const probs = shinProbsForZ(zMid);
    const sum = probs.reduce((a, b) => a + b, 0);
    if (Math.abs(sum - 1) <= tolerance) {
      break;
    }
    if (sum > 1) {
      lo = zMid;
    } else {
      hi = zMid;
    }
  }

  const rawFair = shinProbsForZ(zMid);
  const rawSum = rawFair.reduce((a, b) => a + b, 0);
  const fairProbs = rawFair.map((q) => q / rawSum);

  return {
    method: "shin",
    fairProbs,
    overround,
    insiderShareZ: zMid,
  };
}

/**
 * Baker-McHale (2013) parameter-uncertainty shrunken fractional Kelly sizing.
 *
 * Applies:
 *   1. Full Kelly fraction f* = max(0, (p * d - 1) / (d - 1))
 *   2. Parameter-uncertainty shrinkage s = e^2 / (e^2 + sigma_p^2),
 *      where e = p - 1/d is probability edge over breakeven
 *   3. Fractional Kelly cap (<= 0.30, default 0.25)
 *   4. Bankroll ceiling (<= 0.05)
 *   5. Strict venue limitUsd ceiling
 */
export function bakerMcHaleShrunkenKelly(
  input: BakerMcHaleKellyInput,
): BakerMcHaleKellyResult {
  const { fairProb, decimalOdds, bankrollUsd, limitUsd } = input;

  if (!Number.isFinite(fairProb) || fairProb <= 0 || fairProb >= 1) {
    throw new Error(`Invalid fairProb for Kelly sizing: ${fairProb}`);
  }
  if (!Number.isFinite(decimalOdds) || decimalOdds <= 1) {
    throw new Error(`Invalid decimalOdds for Kelly sizing: ${decimalOdds}`);
  }
  if (!Number.isFinite(bankrollUsd) || bankrollUsd < 0) {
    throw new Error(`Invalid bankrollUsd for Kelly sizing: ${bankrollUsd}`);
  }
  if (!Number.isFinite(limitUsd) || limitUsd < 0) {
    throw new Error(`Invalid limitUsd for Kelly sizing: ${limitUsd}`);
  }

  const requestedKelly = input.kellyFraction ?? DEFAULT_KELLY_FRACTION;
  const kellyFractionApplied = Math.min(
    MAX_KELLY_FRACTION_CAP,
    Math.max(0, requestedKelly),
  );

  const requestedMaxBankroll =
    input.maxBankrollFraction ?? MAX_BANKROLL_FRACTION_CEILING;
  const maxBankrollFractionApplied = Math.min(
    MAX_BANKROLL_FRACTION_CEILING,
    Math.max(0, requestedMaxBankroll),
  );

  const breakevenProb = 1 / decimalOdds;
  const edgeProb = fairProb - breakevenProb;
  const expectedValueRate = fairProb * decimalOdds - 1;

  if (edgeProb <= 0 || expectedValueRate <= 0 || bankrollUsd === 0 || limitUsd === 0) {
    return {
      edgeProb,
      expectedValueRate,
      fullKellyFraction: 0,
      shrinkageFactor: 0,
      kellyFractionApplied,
      maxBankrollFractionApplied,
      uncappedFraction: 0,
      bankrollCappedFraction: 0,
      uncappedStakeUsd: 0,
      stakeUsd: 0,
      appliedBankrollFraction: 0,
      limitUsd,
      limitedByBookLimit: false,
      limitedByBankrollCeiling: false,
    };
  }

  const netOdds = decimalOdds - 1;
  const fullKellyFraction = Math.max(0, expectedValueRate / netOdds);

  let sigmaP = input.probStdErr;
  if (sigmaP === undefined) {
    if (
      input.effectiveSampleSize !== undefined &&
      Number.isFinite(input.effectiveSampleSize) &&
      input.effectiveSampleSize > 0
    ) {
      sigmaP = Math.sqrt(
        (fairProb * (1 - fairProb)) / input.effectiveSampleSize,
      );
    } else {
      sigmaP = DEFAULT_PROB_STD_ERR;
    }
  }
  const safeSigmaP = Math.max(0, sigmaP);
  const edgeSq = edgeProb * edgeProb;
  const shrinkageFactor =
    safeSigmaP === 0 ? 1 : edgeSq / (edgeSq + safeSigmaP * safeSigmaP);

  const uncappedFraction =
    fullKellyFraction * shrinkageFactor * kellyFractionApplied;
  const limitedByBankrollCeiling =
    uncappedFraction > maxBankrollFractionApplied;
  const bankrollCappedFraction = Math.min(
    uncappedFraction,
    maxBankrollFractionApplied,
  );

  const uncappedStakeUsd = bankrollUsd * bankrollCappedFraction;
  const limitedByBookLimit = uncappedStakeUsd > limitUsd;
  const stakeUsd = Math.min(uncappedStakeUsd, limitUsd);
  const appliedBankrollFraction = stakeUsd / bankrollUsd;

  return {
    edgeProb,
    expectedValueRate,
    fullKellyFraction,
    shrinkageFactor,
    kellyFractionApplied,
    maxBankrollFractionApplied,
    uncappedFraction,
    bankrollCappedFraction,
    uncappedStakeUsd,
    stakeUsd,
    appliedBankrollFraction,
    limitUsd,
    limitedByBookLimit,
    limitedByBankrollCeiling,
  };
}
