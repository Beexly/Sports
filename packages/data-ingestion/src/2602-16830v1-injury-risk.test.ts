/**
 * Tests for ./2602-16830v1-injury-risk (arXiv:2602.16830v1, lane=causal_injury).
 *
 * ACCEPTANCE GATE: ADAPT the DML harness if the placebo test passes (|beta_hat_placebo| < 0.2*|beta_hat_real|) AND estimates are stable across two nuisance learners with sign agreement on all significant effects.
 */

import { describe, expect, it } from "vitest";
import * as mod from "./2602-16830v1-injury-risk";

describe("2602-16830v1 The Impact of Formations on Football", () => {
  it("decay-weighted window nests rectangular windows at decay 0", () => {
    expect(mod.decayWeightedWindow([10, 10, 10], 0)).toBeCloseTo(10, 10);
    expect(mod.decayWeightedWindow([10, 0, 0], 10)).toBeCloseTo(10, 2);
    expect(mod.decayWeightedWindow([], 0)).toBeNull();
    expect(mod.decayWeightedWindow([1], -1)).toBeNull();
  });
  it("window sweep returns one row per requested window", () => {
    const r = mod.windowSweepProtocol([10, 20, 30, 40], [2, 3]);
    expect(r).not.toBeNull();
    expect(r![0]!.value).toBeCloseTo(15, 10);
    expect(r![1]!.value).toBeCloseTo(20, 10);
    expect(mod.windowSweepProtocol([1], [0])![0]!.value).toBeNull();
  });
  it("logistic risk head is 0.5 at zero logit", () => {
    expect(mod.injuryRiskScore([0, 0], [1, 1])).toBeCloseTo(0.5, 10);
    expect(mod.injuryRiskScore([10], [1])).toBeGreaterThan(0.99);
    expect(mod.injuryRiskScore([1], [1, 2])).toBeNull();
  });
  it("acute:chronic ratio flags spikes", () => {
    expect(mod.acuteChronicRatio(1.5, 1)).toBeCloseTo(1.5, 10);
    expect(mod.acuteChronicRatio(1, 0)).toBeNull();
  });
  it("DML partialling-out estimator and placebo refutation gate", () => {
    const est = mod.dmlPartiallingOutEffect([0.6, -0.3, 0.9, -0.6], [2.0, -1.0, 3.0, -2.0]);
    expect(est).not.toBeNull();
    expect(est!.thetaHat).toBeCloseTo(0.3, 10);
    expect(mod.dmlPartiallingOutEffect([], [])).toBeNull();
    expect(mod.dmlPartiallingOutEffect([1, 2], [0, 0])).toBeNull();

    const passChk = mod.dmlPlaceboRefutationCheck(0.3, 0.04, 0.2);
    expect(passChk?.passed).toBe(true);
    const failChk = mod.dmlPlaceboRefutationCheck(0.3, 0.08, 0.2);
    expect(failChk?.passed).toBe(false);
    expect(mod.dmlPlaceboRefutationCheck(0, 0.1)).toBeNull();
  });
});

