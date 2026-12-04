import { describe, expect, it } from "vitest";
import {
  alternateLineLogAdjustment,
  clampProbabilityToMarket,
  computeCompositePropRating,
  defensiveMatchupScore,
  detectConsensusLineOutliers,
  gameEnvironmentScore,
  powerDevig,
  quarterKellyUnits,
} from "./composite-prop-rating-and-edge.js";

describe("composite-prop-rating-and-edge", () => {
  it("matches exact game environment and defensive matchup curves", () => {
    expect(gameEnvironmentScore(39.0, "over")).toBe(0);
    expect(gameEnvironmentScore(44.5, "over")).toBeCloseTo(37.3333, 3);
    expect(gameEnvironmentScore(46.0, "over")).toBe(50);
    expect(gameEnvironmentScore(44.5, "under")).toBeCloseTo(62.6667, 3);
    expect(defensiveMatchupScore(28, "over", 32)).toBe(12.5);
    expect(defensiveMatchupScore(28, "under", 32)).toBe(87.5);
  });

  it("computes the 6-factor weighted rating with binary avg steps", () => {
    const res = computeCompositePropRating({
      gameTotal: 44.5,
      matchupRank: 28,
      l5HitPct: 20,
      seasonHitPct: 25,
      seasonAvg: 8.2,
      l5Avg: 7.5,
      line: 9.5,
      side: "over",
    });
    expect(res.criteriaWaterfall).toHaveLength(6);
    expect(res.compositeRating).toBeCloseTo(15.85, 2);
  });

  it("enforces +/-0.20 market clamping, power devig, and positive-edge-only quarter-Kelly", () => {
    const [pOver, pUnder] = powerDevig(-115, -105);
    expect(pOver + pUnder).toBeCloseTo(1, 5);
    expect(clampProbabilityToMarket(0.92, 0.5, 0.2)).toBeCloseTo(0.7, 5);
    expect(quarterKellyUnits(0.45, -110)).toBe(0);
    expect(quarterKellyUnits(0.6, -110)).toBeGreaterThan(0);
  });

  it("scales alternate lines logarithmically and detects consensus outliers", () => {
    const alt = alternateLineLogAdjustment(0.55, 50.5, 65.5, "rec_yds", "over");
    expect(alt).toBeLessThan(0.55);
    const report = detectConsensusLineOutliers([
      { book: "book_a", line: 54.5 },
      { book: "book_b", line: 54.5 },
      { book: "book_c", line: 51.5 },
    ]);
    expect(report.consensusMedian).toBe(54.5);
    expect(report.outliers).toHaveLength(1);
    expect(report.outliers[0]?.signal).toBe("EASIER_OVER");
  });
});
