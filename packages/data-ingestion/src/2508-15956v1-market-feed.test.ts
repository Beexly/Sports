/**
 * Tests for ./2508-15956v1-market-feed (arXiv:2508.15956v1, lane=markets).
 *
 * ACCEPTANCE GATE: ADAPT if on 2024 holdout: (a) closing-spread MAE <=3.0 points AND beats carry-forward by >=0.75 points, or (b) the anomaly detector flags >=10 verifiable news-driven line moves with precision >=50%; REJECT if neither holds.
 */

import { describe, expect, it } from "vitest";
import * as mod from "./2508-15956v1-market-feed";

describe("2508-15956v1 Dynamic Graph-Based Forecasts of Bookmakers' Odds", () => {
  it("american odds convert to implied probability", () => {
    expect(mod.americanToImplied(-110)).toBeCloseTo(0.5238, 3);
    expect(mod.americanToImplied(150)).toBeCloseTo(0.4, 10);
    expect(mod.americanToImplied(50)).toBeNull();
    expect(mod.americanToImplied(0)).toBeNull();
  });
  it("devig normalizes the overround away", () => {
    const d = mod.devig([0.55, 0.55])!;
    expect(d[0]! + d[1]!).toBeCloseTo(1, 10);
    expect(mod.devig([0.5, -0.1])).toBeNull();
  });
  it("clv is positive when beating the close", () => {
    expect(mod.clvPct(-110, -130)!).toBeGreaterThan(0);
    expect(mod.clvPct(-130, -110)!).toBeLessThan(0);
    expect(mod.clvPct(-110, -110)).toBeCloseTo(0, 10);
  });
  it("consensus line is the median", () => {
    expect(mod.consensusLine([-3, -3.5, -7])).toBeCloseTo(-3.5, 10);
    expect(mod.consensusLine([-3, -4])).toBeCloseTo(-3.5, 10);
    expect(mod.consensusLine([])).toBeNull();
  });
  it("steam magnitude takes the largest absolute move", () => {
    expect(mod.steamMagnitude([0.5, -2.5, 1])).toBeCloseTo(2.5, 10);
  });
  it("dynamic odds graph WLS solver recovers relative team strengths and detects anomalies", () => {
    const fit = mod.fitDynamicOddsGraphRatings(
      [
        { homeIdx: 0, awayIdx: 1, spread: 4.0, ageSteps: 1 },
        { homeIdx: 1, awayIdx: 2, spread: 3.0, ageSteps: 1 },
        { homeIdx: 0, awayIdx: 2, spread: 7.0, ageSteps: 0 },
      ],
      0.95,
      0.01,
    );
    expect(fit).not.toBeNull();
    expect(fit!.ratings).toHaveLength(3);
    const pred02 = fit!.ratings[0]! - fit!.ratings[2]!;
    expect(pred02).toBeCloseTo(7.0, 1);

    const anomaly = mod.detectOddsGraphLineAnomaly(10.5, pred02, 1.0, 2.0);
    expect(anomaly?.isAnomaly).toBe(true);
    const normal = mod.detectOddsGraphLineAnomaly(7.2, pred02, 1.0, 2.0);
    expect(normal?.isAnomaly).toBe(false);
    expect(mod.fitDynamicOddsGraphRatings([])).toBeNull();
    expect(mod.detectOddsGraphLineAnomaly(1, 1, 0)).toBeNull();
  });
});

