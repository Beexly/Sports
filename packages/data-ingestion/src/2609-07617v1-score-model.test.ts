/**
 * Tests for ./2609-07617v1-score-model (Xie & Muppidi 2026, arXiv:2609.07617v1).
 */

import { describe, expect, it } from "vitest";
import * as mod from "./2609-07617v1-score-model";

describe("2609-07617v1 Hierarchical Markov & Trace Conjugate Shrinkage", () => {
  it("computes Eq. (7) deuce probability D(q) = q^2 / (q^2 + (1-q)^2)", () => {
    expect(mod.deuceHoldProb(0.5)).toBeCloseTo(0.5, 10);
    expect(mod.deuceHoldProb(0.65)!).toBeCloseTo((0.65 ** 2) / (0.65 ** 2 + 0.35 ** 2), 10);
    expect(mod.deuceHoldProb(0)).toBeNull();
  });

  it("evaluates exact point-to-game Markov hold probability", () => {
    expect(mod.gameHoldProb(0.5, 0, 0)).toBeCloseTo(0.5, 10);
    expect(mod.gameHoldProb(0.65, 0, 0)!).toBeGreaterThan(0.8);
    expect(mod.gameHoldProb(0.65, 3, 0)!).toBeGreaterThan(mod.gameHoldProb(0.65, 0, 3)!);
    expect(mod.gameHoldProb(1.1, 0, 0)).toBeNull();
  });

  it("evaluates Trace Eq. (14)-(15) Bayesian conjugate shrinkage toward pre-match prior", () => {
    expect(mod.selectTraceKappa(0.25)).toBe(640);
    expect(mod.selectTraceKappa(0.5)).toBe(160);
    expect(mod.selectTraceKappa(0.75)).toBe(40);
    expect(mod.conjugateServeShrinkProb(60, 100, 0.5, 100)).toBeCloseTo(0.55, 8);
    expect(mod.conjugateServeShrinkProb(0, 0, 0.62, 160)).toBeCloseTo(0.62, 8);
    expect(mod.conjugateServeShrinkProb(10, 5, 0.5, 160)).toBeNull();
  });

  it("propagates symmetric serve rates to 0.5 match win probability and breaks symmetry properly", () => {
    expect(mod.matchWinProb({ q1: 0.62, q2: 0.62, bestOfSets: 3 })).toBeCloseTo(0.5, 1);
    const favored = mod.matchWinProb({ q1: 0.68, q2: 0.58, bestOfSets: 5 })!;
    const leading = mod.matchWinProb({ q1: 0.62, q2: 0.62, sets1: 1, sets2: 0, bestOfSets: 3 })!;
    expect(favored).toBeGreaterThan(0.75);
    expect(leading).toBeGreaterThan(0.72);
    expect(mod.matchWinProb({ q1: 0.6, q2: 0.6, sets1: 2, sets2: 0, bestOfSets: 3 })).toBe(1);
  });
});
