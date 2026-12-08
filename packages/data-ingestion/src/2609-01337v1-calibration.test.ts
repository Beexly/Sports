/**
 * Tests for ./2609-01337v1-calibration (arXiv:2609.01337v1, lane=calibration).
 *
 * ACCEPTANCE GATE: ADOPT if on the 2024-2025 window the posterior achieves Brier improvement >=0.010 over the engine-only forecast AND ECE improves by >=25% relative with no accuracy degradation; REJECT if Brier worsens on the test window or removing the engine prior performs comparably (the LLM evidence adds nothing beyond the prior).
 */

import { describe, expect, it } from "vitest";
import * as mod from "./2609-01337v1-calibration";

describe("2609-01337v1 LEAP: Likelihood Elicitation and Aggregation for", () => {
  it("brier score is 0 for perfect forecasts", () => {
    expect(mod.brierScore([1, 0, 1], [1, 0, 1])).toBeCloseTo(0, 10);
    expect(mod.brierScore([0.5, 0.5], [1, 0])).toBeCloseTo(0.25, 10);
    expect(mod.brierScore([0.5], [2])).toBeNull();
  });
  it("log-loss is ~0 for confident correct forecasts", () => {
    expect(mod.logLoss([1], [1])).toBeCloseTo(0, 6);
    expect(mod.logLoss([0.5], [1])).toBeCloseTo(Math.LN2, 10);
  });
  it("ece on a two-point example", () => {
    expect(mod.ece([0.1, 0.9], [0, 1], 2)).toBeCloseTo(0.1, 10);
    expect(mod.ece([0.4, 0.6], [1, 0], 2)).toBeCloseTo(0.6, 10);
  });
  it("PAV returns a non-decreasing fit", () => {
    expect(mod.poolAdjacentViolators([3, 1, 2])).toEqual([2, 2, 2]);
    const fit = mod.poolAdjacentViolators([1, 3, 2, 4])!;
    for (let i = 1; i < fit.length; i++) expect(fit[i]).toBeGreaterThanOrEqual(fit[i - 1]!);
    expect(mod.poolAdjacentViolators([])).toBeNull();
  });
  it("LEAP tempered likelihood aggregation computes posterior and LOO deltas", () => {
    const res = mod.leapLikelihoodAggregate(0.5, [0.4, -0.1], 1.0);
    expect(res).not.toBeNull();
    expect(res!.posteriorProb).toBeCloseTo(0.574442516811659, 12);
    expect(res!.looDeltas).toHaveLength(2);
    expect(res!.looDeltas[0]!).toBeCloseTo(0.09942170429059904, 12);
    expect(res!.looDeltas[1]!).toBeCloseTo(-0.02424514330079297, 12);
    expect(mod.leapLikelihoodAggregate(0, [0.2])).toBeNull();
    expect(mod.leapLikelihoodAggregate(0.5, [0.2], 0)).toBeNull();
  });
});

