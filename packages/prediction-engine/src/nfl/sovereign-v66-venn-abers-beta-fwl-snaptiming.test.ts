import { describe, expect, it } from "vitest";
import {
  SOVEREIGN_V66_CLEAN_ROOM_POLICY,
  bk579InductiveAndCrossVennAbersCalibrate,
  bk580FitPredictMonotoneBetaCalibration,
  bk582ComputeRegimeGatedNflInteractions,
  bk583SmoothKernelEceAndDistanceToCalibration,
  bk584MultilevelGammaSnapTimingVariability,
  bk585DynamicBivariateCountAndEwmaBt,
  bk586WeightedAdaptiveConformalInterval,
  evaluateSovereignV66VennAbersBetaFwlBundle,
  pavaIsotonicNonDecreasingV66,
  poolVennAbersAndBetaLogLinearV66,
} from "./sovereign-v66-venn-abers-beta-fwl-snaptiming.js";
import { runMasterSituationalReasoningOverlay } from "./master-situational-reasoning-aggregator.js";
import os from "node:os";
import path from "node:path";

describe("Sovereign V66 Clean-Room Post-Hoc Calibration, Regime Physics & Smooth ECE (BK-579..BK-586)", () => {
  it("enforces pure 599-kernel zero-bookmaker policy invariants", () => {
    expect(SOVEREIGN_V66_CLEAN_ROOM_POLICY.activeKernelsTotal).toBe(599);
    expect(SOVEREIGN_V66_CLEAN_ROOM_POLICY.strictZeroBookmakerPreStage5).toBe(true);
    expect(SOVEREIGN_V66_CLEAN_ROOM_POLICY.kernelRange).toBe("BK-579..BK-586");
  });

  it("BK-579 PAVA and Cross-Venn-Abers maintain p0 <= p_calibrated <= p1 and monotonicity", () => {
    const pava = pavaIsotonicNonDecreasingV66(
      [0.2, 0.2, 0.4, 0.5, 0.7, 0.85],
      [0, 1, 0, 1, 0, 1],
    );
    for (let i = 0; i < pava.blockVal.length - 1; i++) {
      expect(pava.blockVal[i]).toBeLessThanOrEqual(pava.blockVal[i + 1] + 1e-12);
    }

    const calScores = [0.18, 0.24, 0.33, 0.42, 0.49, 0.55, 0.62, 0.71, 0.79, 0.86, 0.31, 0.68];
    const calLabels = [0, 0, 0, 1, 0, 1, 1, 1, 1, 1, 0, 1];
    const folds = [0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1];
    const queries = [0.22, 0.38, 0.52, 0.66, 0.82];
    const va = bk579InductiveAndCrossVennAbersCalibrate(calScores, calLabels, queries, folds);

    expect(va.mode).toBe("cross_venn_abers_geometric");
    expect(va.monotoneNonDecreasing).toBe(true);
    for (let i = 0; i < queries.length; i++) {
      expect(va.p0Lower[i]).toBeLessThanOrEqual(va.pCalibrated[i] + 1e-7);
      expect(va.pCalibrated[i]).toBeLessThanOrEqual(va.p1Upper[i] + 1e-7);
    }
  });

  it("BK-580 Monotone Beta Calibration preserves monotonicity and complement symmetry when requested", () => {
    const calP = [0.15, 0.25, 0.35, 0.45, 0.55, 0.65, 0.75, 0.85];
    const calY = [0, 0, 0, 1, 0, 1, 1, 1];
    const sym = bk580FitPredictMonotoneBetaCalibration(
      calP,
      calY,
      [0.32, 0.68],
      2.0,
      true,
    );
    expect(sym.aLogP).toBeGreaterThan(0);
    expect(sym.aLogP).toBeCloseTo(sym.bNegLog1mP, 10);
    expect(sym.cIntercept).toBe(0);
    expect(sym.pCalibrated[0] + sym.pCalibrated[1]).toBeCloseTo(1.0, 6);

    const asym = bk580FitPredictMonotoneBetaCalibration(
      calP,
      calY,
      [0.2, 0.4, 0.6, 0.8],
      2.0,
      false,
    );
    for (let i = 0; i < asym.pCalibrated.length - 1; i++) {
      expect(asym.pCalibrated[i]).toBeLessThanOrEqual(asym.pCalibrated[i + 1]);
    }
    const pooled = poolVennAbersAndBetaLogLinearV66([0.4, 0.7], [0.44, 0.66], 0.5);
    expect(pooled[0]).toBeGreaterThan(0.4);
    expect(pooled[1]).toBeLessThan(0.7);
  });

  it("BK-582 Regime-Gated NFL Physics Interactions satisfy exact away<->home swap antisymmetry", () => {
    const ab = bk582ComputeRegimeGatedNflInteractions({
      s15rKickerHomeDelta: 0.035,
      pgweLuckReboundHomeDelta: 0.145,
      s15qPressureHomeDelta: 0.028,
      s15uFourthDownHomeDelta: -0.015,
      windMph: 18.0,
      isIndoor: false,
      homeOlStartersOut: 0,
      awayOlStartersOut: 2,
      homeRestDays: 11.0,
      awayRestDays: 4.0,
    });
    const ba = bk582ComputeRegimeGatedNflInteractions({
      s15rKickerHomeDelta: -0.035,
      pgweLuckReboundHomeDelta: -0.145,
      s15qPressureHomeDelta: -0.028,
      s15uFourthDownHomeDelta: 0.015,
      windMph: 18.0,
      isIndoor: false,
      homeOlStartersOut: 2,
      awayOlStartersOut: 0,
      homeRestDays: 4.0,
      awayRestDays: 11.0,
    });

    expect(ab.ixOutdoorWindKicker + ba.ixOutdoorWindKicker).toBeCloseTo(0, 10);
    expect(ab.ixDeadzonePgweLuck + ba.ixDeadzonePgweLuck).toBeCloseTo(0, 10);
    expect(ab.ixTrenchDepletionPressure + ba.ixTrenchDepletionPressure).toBeCloseTo(0, 10);
    expect(ab.ixRestCompressionFourthDown + ba.ixRestCompressionFourthDown).toBeCloseTo(0, 10);
    expect(ab.regimeInteractionComposite + ba.regimeInteractionComposite).toBeCloseTo(0, 10);

    // Indoor stadium zeroes out wind-kicker interaction completely
    const indoor = bk582ComputeRegimeGatedNflInteractions({
      s15rKickerHomeDelta: 0.05,
      pgweLuckReboundHomeDelta: 0.03,
      s15qPressureHomeDelta: 0.0,
      s15uFourthDownHomeDelta: 0.0,
      windMph: 25.0,
      isIndoor: true,
    });
    expect(indoor.ixOutdoorWindKicker).toBe(0);
    expect(indoor.ixDeadzonePgweLuck).toBe(0);
  });

  it("BK-583 Smooth ECE is continuous and smaller for calibrated probabilities than overconfident ones", () => {
    const y = [0, 0, 1, 0, 1, 0, 1, 1, 0, 1, 1, 0];
    const wellCal = [0.25, 0.3, 0.65, 0.35, 0.7, 0.4, 0.6, 0.75, 0.3, 0.68, 0.72, 0.32];
    const overConf = [0.02, 0.03, 0.98, 0.92, 0.99, 0.91, 0.97, 0.99, 0.88, 0.98, 0.99, 0.85];

    const smGood = bk583SmoothKernelEceAndDistanceToCalibration(wellCal, y);
    const smBad = bk583SmoothKernelEceAndDistanceToCalibration(overConf, y);
    expect(smGood.smoothEce).toBeLessThan(smBad.smoothEce);
    expect(smGood.reliabilityKnots.length).toBe(11);
  });

  it("BK-584 Multilevel Gamma Snap-Timing rewards high timing variability and penalizes road silent count", () => {
    const mahomesLike = bk584MultilevelGammaSnapTimingVariability(
      [6, 11, 28, 9, 41, 15, 36, 8, 29, 44],
      0.38,
      false,
    );
    const predictableRoad = bk584MultilevelGammaSnapTimingVariability(
      [16, 17, 17, 18, 16, 17, 18, 17, 16, 17],
      0.38,
      true,
      106.0,
    );
    expect(mahomesLike.snapTimingCvUnpredictability).toBeGreaterThan(
      predictableRoad.snapTimingCvUnpredictability,
    );
    expect(mahomesLike.expectedDefHavocRateDelta).toBeLessThan(
      predictableRoad.expectedDefHavocRateDelta,
    );
    expect(mahomesLike.expectedOffEpaDelta).toBeGreaterThan(predictableRoad.expectedOffEpaDelta);
  });

  it("BK-585 Dynamic Bivariate BT and BK-586 WACI behave causally and wire into Stream 15Q", () => {
    const games = [
      { homeTeam: "DET", awayTeam: "MIN", homeScore: 31, awayScore: 17 },
      { homeTeam: "GB", awayTeam: "DET", homeScore: 14, awayScore: 27 },
    ];
    const dynDetHome = bk585DynamicBivariateCountAndEwmaBt(games, "MIN", "DET", 0.065, 0.94, 0.35, 0.0);
    const dynMinHome = bk585DynamicBivariateCountAndEwmaBt(games, "DET", "MIN", 0.065, 0.94, 0.35, 0.0);
    expect(dynDetHome.dynamicSkillHomeMinusAway + dynMinHome.dynamicSkillHomeMinusAway).toBeCloseTo(0, 10);
    expect(dynDetHome.dynamicHomeWinProb).toBeGreaterThan(0.5);

    const waciMiss = bk586WeightedAdaptiveConformalInterval(
      [2.0, 3.5, 5.0, 6.5, 8.0, 9.5],
      24.0,
      0.1,
      0.1,
      true,
    );
    expect(waciMiss.alphaNext).toBeLessThan(0.1);
    expect(waciMiss.upperBound).toBeGreaterThan(24.0);

    const bundle = evaluateSovereignV66VennAbersBetaFwlBundle({
      calProbs: [0.25, 0.35, 0.45, 0.55, 0.65, 0.75],
      calLabels: [0, 0, 1, 0, 1, 1],
      queryProbs: [0.58],
      interactionInput: {
        s15rKickerHomeDelta: 0.02,
        pgweLuckReboundHomeDelta: 0.12,
        s15qPressureHomeDelta: 0.03,
        s15uFourthDownHomeDelta: 0.01,
        windMph: 15,
        isIndoor: false,
      },
    });
    expect(bundle.activeKernelsTotal).toBe(599);

    const tmpFeed = path.join(os.tmpdir(), `v66_agg_test_${Date.now()}.jsonl`);
    const overlay = runMasterSituationalReasoningOverlay({
      familyDeltas: { pressure: 0.01 },
      marketAnchorProb: 0.54,
      independentEdgeDecision: "SPEAK",
      sovereignV66InteractionInput: {
        s15rKickerHomeDelta: 0.02,
        pgweLuckReboundHomeDelta: 0.12,
        s15qPressureHomeDelta: 0.03,
        s15uFourthDownHomeDelta: 0.01,
        windMph: 15,
        isIndoor: false,
      },
      provenance: { feedPath: tmpFeed },
    });
    expect(overlay.sovereignV66Result?.activeKernelsTotal).toBe(599);
    const s15q = overlay.streamCalls.find(
      (c) => c.stream === "15Q:evaluateSovereignV66VennAbersBetaFwlBundle",
    );
    expect(s15q?.called).toBe(true);
  });
});
