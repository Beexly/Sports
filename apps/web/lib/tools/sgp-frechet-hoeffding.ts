/**
 * Classical Frechet-Hoeffding SGP bounds & Hidden-Vig Tax calculator ($0 Open Field tool).
 */
import { shinDevig } from "../data-sources/neon-odds-devig-loader";

export interface FrechetHoeffdingResult {
  readonly legImpliedProbs: readonly number[];
  readonly devigApplied: boolean;
  readonly independentJointProb: number;
  readonly frechetLowerBound: number;
  readonly frechetUpperBound: number;
  readonly copulaJointProb: number;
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

export function computeFrechetHoeffdingSgp(params: {
  legAmericanOdds: readonly number[];
  quotedSgpAmericanOdds: number;
  correlationLambda?: number;
  legTwoWayAmericanOdds?: readonly (readonly [number, number])[];
}): FrechetHoeffdingResult {
  const {
    legAmericanOdds,
    quotedSgpAmericanOdds,
    correlationLambda = 0.0,
    legTwoWayAmericanOdds,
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

  const copulaJointProb =
    correlationLambda >= 0
      ? independentJointProb + correlationLambda * (frechetUpperBound - independentJointProb)
      : independentJointProb + Math.abs(correlationLambda) * (frechetLowerBound - independentJointProb);

  const clampedFair = Math.min(0.9999, Math.max(0.0001, copulaJointProb));
  const quotedImpliedProb = americanToImpliedProb(quotedSgpAmericanOdds);
  const hiddenVigTaxPct = ((quotedImpliedProb - clampedFair) / quotedImpliedProb) * 100;

  return {
    legImpliedProbs: legProbs,
    devigApplied,
    independentJointProb,
    frechetLowerBound,
    frechetUpperBound,
    copulaJointProb: clampedFair,
    quotedImpliedProb,
    hiddenVigTaxPct,
    fairAmericanOdds: probToAmericanOdds(clampedFair),
  };
}
