import assert from "node:assert/strict";
import { describe, it } from "node:test";
import {
  adaptiveCptcQuantile,
  assertZeroBookmakerFeatureNames,
  bakerMcHaleShrunkKellyFromEpistemic,
  computeCorrelatedMultiBetKelly,
  computeEmpiricalKendallTau,
  computeOpenMeteoEnvironmentalPhysics,
  computeSmoothEceKernel,
  kendallTauToEllipticalRho,
  shadow4LogitEqualFusion,
  vennAbersEpistemicShadow4,
} from "./omega-v56-shadow4-fusion.js";

describe("Omega v5.6 shadow4_logit_equal + Venn-ABERS + Baker-McHale Kelly", () => {
  it("computes equal-weight logit fusion with zero bookmaker features", () => {
    const res = shadow4LogitEqualFusion(
      { pGbdt: 0.62, pCatboost: 0.58, pTabicl: 0.61, pNeural: 0.59 },
      ["home_epa_prior", "away_pressure_rate", "dome_flag"],
    );
    assert.equal(res.bookmakerFeaturesCount, 0);
    assert.ok(res.pShadow4 > 0.59 && res.pShadow4 < 0.61);
  });

  it("fails closed on bookmaker leakage or NaN inputs", () => {
    assert.throws(
      () => assertZeroBookmakerFeatureNames(["off_epa_prior", "pinnacle_close_prob"]),
      /Zero-bookmaker invariant violated/,
    );
    assert.throws(
      () =>
        shadow4LogitEqualFusion({
          pGbdt: Number.NaN,
          pCatboost: 0.5,
          pTabicl: 0.5,
          pNeural: 0.5,
        }),
      /must be finite/,
    );
  });

  it("couples Venn-ABERS prob_se into Baker-McHale Kelly shrinkage and enforces PASS when edge <= probSe", () => {
    const calScores = [0.22, 0.31, 0.42, 0.49, 0.56, 0.63, 0.72, 0.81];
    const calLabels = [0, 0, 0, 1, 0, 1, 1, 1];
    const va = vennAbersEpistemicShadow4(calScores, calLabels, [0.58]);
    assert.equal(va.length, 1);
    const pt = va[0];
    assert.ok(pt.p0 <= pt.pCalibrated + 1e-6 && pt.pCalibrated <= pt.p1 + 1e-6);

    const kPass = bakerMcHaleShrunkKellyFromEpistemic(0.54, 1.91, 0.05);
    assert.equal(kPass.passRecommended, true);

    const kPlay = bakerMcHaleShrunkKellyFromEpistemic(0.62, 1.91, 0.03, {
      bankrollUsd: 1000,
      limitUsd: 150,
    });
    assert.equal(kPlay.passRecommended, false);
    assert.ok(kPlay.shrunkenKelly < kPlay.rawKelly && kPlay.shrunkenKelly > 0);
  });

  it("keeps indoor SoFi/dome weather adjustments exactly zero and applies wind physics outdoors", () => {
    const dome = computeOpenMeteoEnvironmentalPhysics({ isDome: true });
    assert.equal(dome.expectedTotalPointsDelta, 0);
    assert.equal(dome.bookmakerFeaturesCount, 0);

    const windy = computeOpenMeteoEnvironmentalPhysics({
      isDome: false,
      windMphP50: 21,
      windMphP90: 28,
      gustMphP90: 34,
      precipPctP50: 55,
      tempFP10: 29,
    });
    assert.ok(windy.passEpaDelta < 0);
    assert.ok(windy.expectedTotalPointsDelta < 0);
    assert.ok(windy.fgMakeProbDeltaOver45Yd < 0);
  });

  it("computes Smooth ECE kernel and Adaptive CPTC change-point resets", () => {
    const wellCal = computeSmoothEceKernel([0.08, 0.12, 0.88, 0.92], [0, 0, 1, 1], 0.05);
    const misCal = computeSmoothEceKernel([0.85, 0.9, 0.1, 0.15], [0, 0, 1, 1], 0.05);
    assert.ok(wellCal.smEce >= 0 && wellCal.smEce < 0.15);
    assert.ok(wellCal.smEce < misCal.smEce);
    assert.ok(wellCal.brier >= 0);

    const resids = [
      ...Array.from({ length: 25 }, () => 0.12),
      ...Array.from({ length: 30 }, () => 0.48),
    ];
    const cptc = adaptiveCptcQuantile(resids, 0.2, 0.985, 0.35, 0.04, 15);
    assert.ok(cptc.resetCount >= 1);
    assert.ok(cptc.empiricalCoverage >= 0.7);
  });

  it("computes tie-adjusted Kendall tau and elliptical rho conversion", () => {
    assert.equal(computeEmpiricalKendallTau([1, 2, 3, 4], [10, 20, 30, 40]), 1);
    assert.equal(computeEmpiricalKendallTau([1, 2, 3, 4], [40, 30, 20, 10]), -1);
    assert.equal(computeEmpiricalKendallTau([1, 1, 1], [1, 2, 3]), 0);
    assert.ok(Math.abs(kendallTauToEllipticalRho(1 / 3) - 0.5) < 1e-5);
  });

  it("shrinks correlated multi-bet Kelly vs independent Kelly and repairs indefinite matrices", () => {
    const legs = [
      { legId: "qb_pass", prob: 0.58, decimalOdds: 1.91, probSe: 0.02 },
      { legId: "wr1_rec", prob: 0.58, decimalOdds: 1.91, probSe: 0.02 },
    ];
    const indep = computeCorrelatedMultiBetKelly(
      legs,
      [
        [1, 0],
        [0, 1],
      ],
      { fractional: 0.5, maxSingleFraction: 0.05, maxTotalFraction: 0.2 },
    );
    const corr = computeCorrelatedMultiBetKelly(
      legs,
      [
        [1, 0.72],
        [0.72, 1],
      ],
      { fractional: 0.5, maxSingleFraction: 0.05, maxTotalFraction: 0.2 },
    );
    assert.ok(corr.totalFraction < indep.totalFraction);

    const indef = computeCorrelatedMultiBetKelly(
      [
        ...legs,
        { legId: "rb_rush", prob: 0.58, decimalOdds: 1.91, probSe: 0.02 },
      ],
      [
        [1, 0.9, 0.9],
        [0.9, 1, -0.9],
        [0.9, -0.9, 1],
      ],
      { fractional: 0.5 },
    );
    assert.ok(indef.psdShrinkageLambda > 0);
  });

  it("enforces fail-closed PASS zero allocation when edge <= probSe", () => {
    const res = computeCorrelatedMultiBetKelly(
      [
        { legId: "weak_leg", prob: 0.54, decimalOdds: 1.91, probSe: 0.05 },
        { legId: "neg_ev", prob: 0.45, decimalOdds: 2.0, probSe: 0.01 },
      ],
      [
        [1, 0.2],
        [0.2, 1],
      ],
    );
    assert.deepEqual(res.passMask, [true, true]);
    assert.deepEqual(res.fractions, [0, 0]);
    assert.equal(res.totalFraction, 0);
  });
});
