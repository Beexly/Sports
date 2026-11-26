/**
 * Classical Frechet-Hoeffding SGP bounds & Hidden-Vig Tax calculator ($0 Open Field tool).
 */
import { shinDevig } from "../data-sources/neon-odds-devig-loader";

export interface FrechetHoeffdingResult {
  readonly legImpliedProbs: readonly number[];
  readonly devigApplied: boolean;
  readonly isRawUnadjusted: boolean;
  readonly independentJointProb: number;
  readonly frechetLowerBound: number;
  readonly frechetUpperBound: number;
  readonly copulaJointProb: number;
  readonly claytonSurvivalJointProb: number;
  readonly quotedImpliedProb: number;
  readonly hiddenVigTaxPct: number;
  readonly fairAmericanOdds: number;
}

export function americanToImpliedProb(american: number): number {
  if (!Number.isFinite(american) || american === 0 || (american > -100 && american < 100)) {
    throw new Error("American odds must be <= -100 or >= +100");
  }
  return american < 0 ? Math.abs(american) / (Math.abs(american) + 100) : 100 / (american + 100);
}

export function probToAmericanOdds(prob: number): number {
  if (!Number.isFinite(prob) || prob <= 0 || prob >= 1) {
    throw new Error("Probability must lie strictly in (0, 1)");
  }
  if (prob >= 0.5) {
    return Math.round((-100 * prob) / (1 - prob));
  }
  return Math.round((100 * (1 - prob)) / prob);
}

export function claytonSurvivalCopulaProb(marginals: readonly number[], theta = 0.35): number {
  const th = Math.max(1e-6, Math.min(8.0, theta));
  if (marginals.length === 0) return 0;
  for (const p of marginals) {
    if (!Number.isFinite(p)) {
      throw new Error("claytonSurvivalCopulaProb requires finite leg probabilities");
    }
  }
  const clean = marginals.map((p) => Math.max(1e-8, Math.min(1 - 1e-8, p)));
  const independent = clean.reduce((a, b) => a * b, 1);
  const lo = Math.max(0, clean.reduce((a, b) => a + b, 0) - (clean.length - 1));
  const hi = Math.min(...clean);
  if (th <= 1e-5 || clean.length < 2) {
    return Math.max(lo, Math.min(hi, independent));
  }
  const u = clean.map((p) => 1 - p);
  if (clean.length === 2) {
    const c = Math.pow(Math.pow(u[0]!, -th) + Math.pow(u[1]!, -th) - 1, -1 / th);
    const joint = 1 - u[0]! - u[1]! + c;
    return Math.min(hi, Math.max(Math.max(independent, lo), joint));
  }
  if (clean.length <= 10) {
    let joint = 1;
    const totalMasks = 1 << clean.length;
    for (let mask = 1; mask < totalMasks; mask += 1) {
      let bits = 0;
      let sumTerm = 0;
      for (let i = 0; i < clean.length; i += 1) {
        if ((mask & (1 << i)) !== 0) {
          bits += 1;
          sumTerm += Math.pow(u[i]!, -th) - 1;
        }
      }
      const cSub = Math.pow(Math.max(1e-12, 1 + sumTerm), -1 / th);
      joint += bits % 2 === 1 ? -cSub : cSub;
    }
    return Math.min(hi, Math.max(Math.max(independent, lo), joint));
  }
  return Math.min(hi, Math.max(independent, lo));
}

export function computeFrechetHoeffdingSgp(params: {
  legAmericanOdds: readonly number[];
  quotedSgpAmericanOdds: number;
  correlationLambda?: number;
  legTwoWayAmericanOdds?: readonly (readonly [number, number])[];
  legOppositeAmericanOdds?: readonly number[];
  claytonTheta?: number;
}): FrechetHoeffdingResult {
  const {
    legAmericanOdds,
    quotedSgpAmericanOdds,
    correlationLambda = 0.0,
    legTwoWayAmericanOdds,
    legOppositeAmericanOdds,
    claytonTheta = 0.0,
  } = params;
  if (!Number.isFinite(correlationLambda) || correlationLambda < -1 || correlationLambda > 1) {
    throw new Error("correlationLambda must lie in [-1, 1]");
  }

  let legProbs: number[];
  let devigApplied = false;
  if (legTwoWayAmericanOdds !== undefined) {
    if (legTwoWayAmericanOdds.length < 2) {
      throw new Error("Provide at least 2 two-way SGP legs");
    }
    legProbs = legTwoWayAmericanOdds.map(([target, opp]) => {
      americanToImpliedProb(target);
      americanToImpliedProb(opp);
      return shinDevig([target, opp])[0]!;
    });
    devigApplied = true;
  } else if (
    legOppositeAmericanOdds !== undefined &&
    legOppositeAmericanOdds.length === legAmericanOdds.length &&
    legAmericanOdds.length >= 2
  ) {
    legProbs = legAmericanOdds.map((target, idx) => {
      const opp = legOppositeAmericanOdds[idx]!;
      americanToImpliedProb(target);
      americanToImpliedProb(opp);
      return shinDevig([target, opp])[0]!;
    });
    devigApplied = true;
  } else {
    if (legAmericanOdds.length < 2) {
      throw new Error("Provide at least 2 SGP legs");
    }
    legProbs = legAmericanOdds.map(americanToImpliedProb);
  }
  const k = legProbs.length;
  const independentJointProb = legProbs.reduce((acc, p) => acc * p, 1);
  const frechetLowerBound = Math.max(0, legProbs.reduce((acc, p) => acc + p, 0) - (k - 1));
  const frechetUpperBound = Math.min(...legProbs);

  const claytonSurvivalJointProb =
    claytonTheta > 0 ? claytonSurvivalCopulaProb(legProbs, claytonTheta) : independentJointProb;

  const baseJoint =
    claytonTheta > 0 && correlationLambda === 0
      ? claytonSurvivalJointProb
      : correlationLambda >= 0
        ? independentJointProb + correlationLambda * (frechetUpperBound - independentJointProb)
        : independentJointProb + Math.abs(correlationLambda) * (frechetLowerBound - independentJointProb);

  const clampedFair = Math.min(0.9999, Math.max(0.0001, baseJoint));
  const quotedImpliedProb = americanToImpliedProb(quotedSgpAmericanOdds);
  const hiddenVigTaxPct = ((quotedImpliedProb - clampedFair) / quotedImpliedProb) * 100;

  return {
    legImpliedProbs: legProbs,
    devigApplied,
    isRawUnadjusted: !devigApplied,
    independentJointProb,
    frechetLowerBound,
    frechetUpperBound,
    copulaJointProb: clampedFair,
    claytonSurvivalJointProb,
    quotedImpliedProb,
    hiddenVigTaxPct,
    fairAmericanOdds: probToAmericanOdds(clampedFair),
  };
}
