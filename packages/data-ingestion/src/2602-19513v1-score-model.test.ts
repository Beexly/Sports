/**
 * Tests for ./2602-19513v1-score-model (arXiv:2602.19513v1, lane=win_spread_total).
 *
 * ACCEPTANCE GATE: ADOPT the Brownian closed-form WP if on 2023-2024 its Brier score is <= the nfl4th-grid Brier (within 0.0005) with max decile deviation <0.03; ADOPT the X-index player metric if season X-index has test-retest stability >=0.5 across season halves.
 */

import { describe, expect, it } from "vitest";
import * as mod from "./2602-19513v1-score-model";

describe("2602-19513v1 Real-time Win Probability and Latent Player", () => {
  it("poisson pmf matches e^-1 at k=0, lambda=1", () => {
    expect(mod.poissonPmf(0, 1)).toBeCloseTo(0.3679, 3);
    expect(mod.poissonPmf(2, 2)).toBeCloseTo(0.2707, 3);
    expect(mod.poissonPmf(-1, 1)).toBeNull();
  });
  it("normal cdf is 0.5 at zero and monotone", () => {
    expect(mod.normalCdf(0)).toBeCloseTo(0.5, 6);
    expect(mod.normalCdf(1.96)).toBeCloseTo(0.975, 2);
    expect(mod.normalCdf(-1.96)).toBeCloseTo(0.025, 2);
  });
  it("spread converts to win prob with favorite > 0.5", () => {
    expect(mod.spreadToWinProb(0)).toBeCloseTo(0.5, 4);
    expect(mod.spreadToWinProb(-7)).toBeGreaterThan(0.5);
    expect(mod.spreadToWinProb(7)).toBeLessThan(0.5);
    expect(mod.spreadToWinProb(0, -1)).toBeNull();
  });
  it("total over-probability rises with the projection", () => {
    const lo = mod.totalToOverProb(45, 40)!;
    const hi = mod.totalToOverProb(45, 50)!;
    expect(hi).toBeGreaterThan(lo);
    expect(mod.totalToOverProb(45, 45)).toBeCloseTo(0.5, 6);
  });
  it("dixon-coles tau adjusts only low scorelines", () => {
    expect(mod.dixonColesAdjustment(0, 0, -0.1)).toBeCloseTo(1.1, 10);
    expect(mod.dixonColesAdjustment(1, 1, -0.1)).toBeCloseTo(1.1, 10);
    expect(mod.dixonColesAdjustment(2, 1, -0.1)).toBe(1);
  });
  it("computes antisymmetric T-scores and diffusion standardization", () => {
    const tWin = mod.symmetricRatioTScore(120, 100)!;
    const tLoss = mod.symmetricRatioTScore(100, 120)!;
    expect(tWin - 1).toBeCloseTo(-(tLoss - 1), 12);
    expect(mod.symmetricRatioTScore(0, 0)).toBe(1);
    expect(mod.symmetricRatioTScore(-1, 5)).toBeNull();
    expect(mod.normalizedDiffTScore(80, 0, 0.0001)).toBeGreaterThan(mod.normalizedDiffTScore(40, 0, 0.0001)!);
    expect(mod.diffusionStandardizeStat(60, 0.5, 100, 10)).toBeCloseTo(1.0, 10);
    expect(mod.diffusionStandardizeStat(0, 0, 100, 10)).toBeCloseTo(0.0, 10);
    expect(mod.diffusionStandardizeStat(60, 1.2, 100, 10)).toBeNull();
  });
  it("computes Theorem 5.1 closed-form Brownian T-process win probability", () => {
    const pre = mod.brownianPredictedTProcessWinProb({
      elapsedFractionT: 0.0,
      scoreA: 0,
      scoreB: 0,
      alpha0OwnTfs: 1.14,
      beta0OppTfs: 0.95,
      alphaWeights: [0.06, 0.05],
      residualSigma: 0.12,
    })!;
    expect(pre.winProb).toBeGreaterThan(0.5);
    const trailing = mod.brownianPredictedTProcessWinProb({
      elapsedFractionT: 0.9,
      scoreA: 68,
      scoreB: 85,
      alpha0OwnTfs: 1.14,
      beta0OppTfs: 0.95,
      alphaWeights: [0.06, 0.05],
      residualSigma: 0.12,
    })!;
    expect(trailing.winProb).toBeLessThan(0.5);
    const fin = mod.brownianPredictedTProcessWinProb({
      elapsedFractionT: 1.0,
      scoreA: 90,
      scoreB: 82,
      alpha0OwnTfs: 1.0,
      beta0OppTfs: 1.0,
      residualSigma: 0.1,
    })!;
    expect(fin.winProb).toBe(1);
    expect(mod.brownianPredictedTProcessWinProb({
      elapsedFractionT: 0.5,
      scoreA: 50,
      scoreB: 50,
      alpha0OwnTfs: 1.0,
      beta0OppTfs: 1.0,
      residualSigma: 0,
    })).toBeNull();
  });
  it("computes STATS X Interval on Fire and conservative PCS sums", () => {
    const mTGrid = [1.0, 1.15, 1.35, 1.32, 1.55];
    const teamPss = [0.25, 0.10, -0.05, 0.02];
    const pcsValues = teamPss.map((_, idx) =>
      mod.computeStatsXIntervalOnFire({
        mTGrid,
        onCourtMask: [true, true, false, false],
        deltaThreshold: 0.5,
        alpha0OwnTfs: 1.14,
        playerPssIndex: idx,
        teamPssVector: teamPss,
      })!.pcs!,
    );
    expect(pcsValues.reduce((a, b) => a + b, 0)).toBeCloseTo(1.14, 10);
    const res = mod.computeStatsXIntervalOnFire({
      mTGrid,
      onCourtMask: [true, true, false, false],
      deltaThreshold: 0.5,
      alpha0OwnTfs: 1.14,
      playerPssIndex: 0,
      teamPssVector: teamPss,
    })!;
    expect(res.iofFraction).toBeCloseTo(0.75, 10);
    expect(res.xIndex).toBeCloseTo(0.5, 10);
    expect(res.xIndex).toBeLessThanOrEqual(res.iofFraction);
    expect(res.statsXLinear).toBeCloseTo(0.25, 10);
    expect(res.pts).toBeCloseTo((res.pcs ?? 0) + 0.25, 10);
  });
});
