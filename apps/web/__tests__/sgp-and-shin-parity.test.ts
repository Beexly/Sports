import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import {
  consensusDevig,
  shinDevig as neonShinDevig,
  shinSolveFromImplied,
} from "../lib/data-sources/neon-odds-devig-loader";
import { computeFrechetHoeffdingSgp } from "../lib/tools/sgp-frechet-hoeffding";
import { shinDevig as engineShinDevig } from "../../../packages/prediction-engine/src/shin-devig";
import {
  frechetHoeffdingNBounds,
  jointThreeLegExceedance,
} from "../../../packages/prediction-engine/src/nfl/sgp-copula";

interface ParityFixture {
  shin_cases: Array<{
    id: string;
    american_odds: number[] | null;
    decimal_odds: number[];
    raw_implied: number[];
    expected_fair_probs: number[];
    expected_shin_z: number;
  }>;
  frechet_cases: Array<{
    id: string;
    leg_probs: number[];
    expected_lower: number;
    expected_upper: number;
    expected_indep: number;
  }>;
}

const FIXTURE: ParityFixture = JSON.parse(
  readFileSync(
    resolve(__dirname, "../../../data/fixtures/sgp_and_shin_parity_vectors_v1.json"),
    "utf8",
  ),
);

describe("Cross-runtime Wave 3 parity: Python BK-589/591 <-> TypeScript", () => {
  it("matches Python BK-589 Shin probabilities and insider share z across all fixture cases", () => {
    for (const c of FIXTURE.shin_cases) {
      const neonSolved = shinSolveFromImplied(c.raw_implied);
      const engineSolved = engineShinDevig(c.raw_implied);

      expect(neonSolved.z).toBeCloseTo(c.expected_shin_z, 5);
      expect(engineSolved.z).toBeCloseTo(c.expected_shin_z, 5);

      for (let i = 0; i < c.expected_fair_probs.length; i += 1) {
        expect(neonSolved.probabilities[i]).toBeCloseTo(c.expected_fair_probs[i]!, 5);
        expect(engineSolved.probabilities[i]).toBeCloseTo(c.expected_fair_probs[i]!, 5);
      }

      if (c.american_odds !== null) {
        const fromAm = neonShinDevig(c.american_odds);
        for (let i = 0; i < c.expected_fair_probs.length; i += 1) {
          expect(fromAm[i]).toBeCloseTo(c.expected_fair_probs[i]!, 5);
        }
      }
    }
  });

  it("matches Python BK-591 Frechet-Hoeffding bounds and removes the artificial 0.28 ceiling", () => {
    for (const c of FIXTURE.frechet_cases) {
      const [lo, hi] = frechetHoeffdingNBounds(c.leg_probs);
      expect(lo).toBeCloseTo(c.expected_lower, 6);
      expect(hi).toBeCloseTo(c.expected_upper, 6);
    }

    const jointHigh = jointThreeLegExceedance(0.85, 0.85, 0.85);
    expect(jointHigh).toBeGreaterThanOrEqual(0.55 - 1e-12);
    expect(jointHigh).toBeLessThanOrEqual(0.85 + 1e-12);
    expect(jointHigh).toBeGreaterThan(0.28);
  });

  it("supports optional two-way Shin de-vig in computeFrechetHoeffdingSgp while keeping single-sided backwards-compatible", () => {
    const legacy = computeFrechetHoeffdingSgp({
      legAmericanOdds: [-110, -110],
      quotedSgpAmericanOdds: 240,
      correlationLambda: 0,
    });
    expect(legacy.devigApplied).toBe(false);
    expect(legacy.independentJointProb).toBeCloseTo((110 / 210) ** 2, 6);

    const devigged = computeFrechetHoeffdingSgp({
      legAmericanOdds: [-110, -110],
      legTwoWayAmericanOdds: [
        [-110, -110],
        [-110, -110],
      ],
      quotedSgpAmericanOdds: 240,
      correlationLambda: 0,
    });
    expect(devigged.devigApplied).toBe(true);
    expect(devigged.independentJointProb).toBeCloseTo(0.25, 6);
    expect(devigged.frechetLowerBound).toBeCloseTo(0.0, 6);
  });

  it("consensusDevig handles PLAYER_PROPS, QUARTERS, HALVES, and H2H_3WAY market families", () => {
    for (const family of ["PLAYER_PROPS", "QUARTERS", "HALVES"]) {
      const res = consensusDevig([
        {
          gameId: "g1",
          market: family,
          bookmaker: "dk",
          overPrice: -115,
          underPrice: -105,
          fetchedAt: "2026-11-26T00:00:00Z",
        },
      ]);
      expect(res, `${family} should be supported`).not.toBeNull();
      expect(res!.outcomes).toEqual(["over", "under"]);
      expect(res!.fairProbs[0]! + res!.fairProbs[1]!).toBeCloseTo(1.0, 9);
    }

    const h3 = consensusDevig([
      {
        gameId: "g1",
        market: "H2H_3WAY",
        bookmaker: "dk",
        homePrice: 100,
        drawPrice: 200,
        awayPrice: 300,
        fetchedAt: "2026-11-26T00:00:00Z",
      },
    ]);
    expect(h3).not.toBeNull();
    expect(h3!.outcomes).toEqual(["home", "draw", "away"]);
    expect(h3!.fairProbs.reduce((a, b) => a + b, 0)).toBeCloseTo(1.0, 9);
  });
});
