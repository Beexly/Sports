import { describe, expect, it } from "vitest";
import { claytonSurvivalCopulaProb, computeFrechetHoeffdingSgp } from "../lib/tools/sgp-frechet-hoeffding";
import { jointExceedance } from "@sports/prediction-engine/src/nfl/sgp-copula";

describe("SGP Frechet-Hoeffding Hidden-Vig Calculator", () => {
  it("computes classical Frechet bounds, independent product, and hidden vig tax", () => {
    const out = computeFrechetHoeffdingSgp({
      legAmericanOdds: [-110, -110],
      quotedSgpAmericanOdds: 240,
      correlationLambda: 0,
    });
    // Each -110 leg is 110/210 = 0.5238095; independent product = 0.274376; FH lower = 0.047619
    expect(out.independentJointProb).toBeCloseTo((110 / 210) ** 2, 6);
    expect(out.frechetLowerBound).toBeCloseTo(2 * (110 / 210) - 1, 6);
    expect(out.frechetUpperBound).toBeCloseTo(110 / 210, 6);
    expect(out.quotedImpliedProb).toBeCloseTo(100 / 340, 6);
    expect(out.hiddenVigTaxPct).toBeGreaterThan(5);
  });

  it("matches sgp-copula survival Clayton exceedance exactly across low and high marginals", () => {
    expect(claytonSurvivalCopulaProb([0.2, 0.2], 1.5)).toBeCloseTo(jointExceedance(0.2, 0.2, 1.5), 10);
    expect(claytonSurvivalCopulaProb([0.8, 0.8], 1.5)).toBeCloseTo(jointExceedance(0.8, 0.8, 1.5), 10);
    expect(() => claytonSurvivalCopulaProb([0.5, Number.NaN], 1.5)).toThrow(/finite/);
  });
});
