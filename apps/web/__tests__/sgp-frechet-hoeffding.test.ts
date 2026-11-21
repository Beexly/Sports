import { describe, expect, it } from "vitest";
import { computeFrechetHoeffdingSgp } from "../lib/tools/sgp-frechet-hoeffding";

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
});
