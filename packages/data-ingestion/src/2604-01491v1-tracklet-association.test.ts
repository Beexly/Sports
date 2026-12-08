/**
 * Tests for ./2604-01491v1-tracklet-association (arXiv:2604.01491v2, lane=tracking).
 *
 * ACCEPTANCE GATE: ADAPT (proceed to pilot) only if on the Big Data Bowl replication the severity BT beats the smoothed-frequency matchup baseline by >= 0.5% relative log-loss AND rusher ratings correlate >= 0.50 across seasons.
 */

import { describe, expect, it } from "vitest";
import * as mod from "./2604-01491v1-tracklet-association";

describe("2604-01491v1 Opponent-Adjusted Evaluation of NFL Pass Blocking", () => {
  it("cosine distance: identical=0, orthogonal=1, invalid=null", () => {
    expect(mod.cosineDistance([1, 0], [1, 0])).toBeCloseTo(0, 10);
    expect(mod.cosineDistance([1, 0], [0, 1])).toBeCloseTo(1, 10);
    expect(mod.cosineDistance([1, 2], [1])).toBeNull();
    expect(mod.cosineDistance([0, 0], [1, 1])).toBeNull();
  });
  it("field-coordinate gate respects max distance", () => {
    expect(mod.fieldCoordinateGate({ x: 0, y: 0 }, { x: 3, y: 4 }, 5)).toBe(true);
    expect(mod.fieldCoordinateGate({ x: 0, y: 0 }, { x: 3, y: 4 }, 4.9)).toBe(false);
    expect(mod.fieldCoordinateGate({ x: 0, y: 0 }, { x: 3, y: 4 }, -1)).toBeNull();
  });
  it("jersey-number score flips on digit disagreement", () => {
    expect(mod.jerseyNumberMatchScore(0.9, true)).toBeCloseTo(0.9, 10);
    expect(mod.jerseyNumberMatchScore(0.9, false)).toBeCloseTo(0.1, 10);
    expect(mod.jerseyNumberMatchScore(1.5, true)).toBeNull();
  });
  it("greedy assignment picks the minimum-cost pairing", () => {
    const a = mod.greedyBipartiteAssignment([[1, 5], [4, 2]]);
    expect(a).not.toBeNull();
    expect(a!.map((x) => x.col)).toEqual([0, 1]);
    expect(a!.reduce((s, x) => s + x.cost, 0)).toBe(3);
    expect(mod.greedyBipartiteAssignment([[1, 2], [3]])).toBeNull();
  });
  it("gap interpolation hits the midpoint", () => {
    const p = mod.interpolateTrackletGap({ x: 0, y: 0, t: 0 }, { x: 10, y: 20, t: 10 }, 5);
    expect(p).not.toBeNull();
    expect(p!.x).toBeCloseTo(5, 10);
    expect(p!.y).toBeCloseTo(10, 10);
    expect(mod.interpolateTrackletGap({ x: 0, y: 0, t: 0 }, { x: 10, y: 20, t: 10 }, 11)).toBeNull();
  });

  it("Pipping-Gamon early (<2.5s) Bradley-Terry win probability responds monotonically to mismatch & help", () => {
    expect(mod.PIPPING_GAMON_OLS_DISRUPTION_WEIGHTS).toEqual({
      loss: 0.0,
      win_only: 0.009,
      pressure: 0.103,
      sack: 1.0,
    });
    const pLow = mod.earlyWinBradleyTerryProb(-0.5, [0.4], 0)!;
    const pHigh = mod.earlyWinBradleyTerryProb(0.9, [-0.3], 0)!;
    const pHelped = mod.earlyWinBradleyTerryProb(0.9, [-0.3], 1)!;
    expect(pHigh).toBeGreaterThan(pLow);
    expect(pHelped).toBeLessThan(pHigh);
    expect(mod.earlyWinBradleyTerryProb(0.5, [], 0)).toBeNull();
    expect(mod.earlyWinBradleyTerryProb(0.5, [0.1], 1.5)).toBeNull();
  });

  it("multinomial disruption probabilities form a simplex and Q increases with rusher dominance", () => {
    const weak = mod.multinomialDisruptionProbs(-0.6, [0.5], 0)!;
    const strong = mod.multinomialDisruptionProbs(1.1, [-0.4], 0)!;
    const sumWeak = weak.probs.loss + weak.probs.win_only + weak.probs.pressure + weak.probs.sack;
    expect(sumWeak).toBeCloseTo(1.0, 10);
    expect(strong.expectedDisruptionQ).toBeGreaterThan(weak.expectedDisruptionQ);
    expect(mod.multinomialDisruptionProbs(NaN, [0.0], 0)).toBeNull();
  });

  it("fitRidgePairedBradleyTerry centers ratings per role and recovers rusher ordering", () => {
    const matchups: mod.PairedTrenchMatchup[] = [
      { rusherIdx: 0, blockerIndices: [0], earlyWin: 1, helpIndicator: 0 },
      { rusherIdx: 0, blockerIndices: [1], earlyWin: 1, helpIndicator: 0 },
      { rusherIdx: 0, blockerIndices: [0, 1], earlyWin: 1, helpIndicator: 1 },
      { rusherIdx: 1, blockerIndices: [0], earlyWin: 0, helpIndicator: 0 },
      { rusherIdx: 1, blockerIndices: [1], earlyWin: 0, helpIndicator: 0 },
      { rusherIdx: 1, blockerIndices: [1], earlyWin: 0, helpIndicator: 1 },
    ];
    const fit = mod.fitRidgePairedBradleyTerry(matchups, 2, 2, 1.0, 120, 0.4);
    expect(fit).not.toBeNull();
    const rMean = (fit!.rusherRatings[0]! + fit!.rusherRatings[1]!) / 2;
    const bMean = (fit!.blockerRatings[0]! + fit!.blockerRatings[1]!) / 2;
    expect(Math.abs(rMean)).toBeLessThan(1e-10);
    expect(Math.abs(bMean)).toBeLessThan(1e-10);
    expect(fit!.rusherRatings[0]!).toBeGreaterThan(fit!.rusherRatings[1]!);
  });
});

