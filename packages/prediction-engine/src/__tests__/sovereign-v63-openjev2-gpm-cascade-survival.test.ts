import { describe, expect, it } from "vitest";
import {
  SOVEREIGN_V63_CLEAN_ROOM_POLICY,
  bk563OpenJev2DualChannelCalibrationAndDag,
  bk564ContextSkewSymmetricGeneralPreference,
  bk565FirthJeffreysBtAndSymmetricDavidsonTie,
  bk566Glicko2VolatilityByeInflationAndShock,
  bk567ImmNisAdaptiveKalmanAndMaternRest,
  bk568HurdleGammaZinbAndPchipPropCdf,
  bk569ComposableDixonColesLumpedAndFullShin,
  bk570BrierOptimalWarrantShrinkageAndSlopeGuard,
  bk571RiskAwareDecisionCascadeAndClopperPearsonGate,
  bk572ConventionCScoringDebiasedEceAndSortedCrps,
  bk573SortedIpcwSurvivalBrierAndCompetingRisks,
  bk574MarsChebyshevSgpCvarAndV63Governance,
  bk575PresimExactShapleyPillarAttribution,
} from "../sovereign-v63-openjev2-gpm-cascade-survival.js";
import { runMasterSituationalReasoningOverlay } from "../nfl/master-situational-reasoning-aggregator.js";

describe("Sovereign V63 Clean-Room Kernels (BK-563..BK-575) & Aggregator Ordering", () => {
  it("enforces BK-563 OpenJEV 2.0 dual-channel simplex separation, <=78 cap, and Kahn DAG short-circuit", () => {
    const speakRes = bk563OpenJev2DualChannelCalibrationAndDag([2.5, 0.1, -1.2], 1.1, 0.85, 240, 0.55, false);
    const sumP = speakRes.aleatoricProbs.reduce((a, b) => a + b, 0);
    expect(Math.abs(sumP - 1)).toBeLessThan(1e-12);
    expect(speakRes.convictionInt).toBeLessThanOrEqual(78);
    expect(speakRes.speak).toBe(true);

    const parentAbstain = bk563OpenJev2DualChannelCalibrationAndDag([2.5, 0.1, -1.2], 1.1, 0.85, 240, 0.55, true);
    expect(parentAbstain.speak).toBe(false);
    expect(parentAbstain.verdict).toBe("ABSTAIN_SHORT_CIRCUIT_PARENT");
  });

  it("verifies BK-564 skew-symmetric GPM exact antisymmetry and BK-565 Firth + Davidson conditional fix", () => {
    const uA = [0.75, -0.25, 0.5, 0.3];
    const uB = [-0.2, 0.65, -0.4, 0.55];
    const ab = bk564ContextSkewSymmetricGeneralPreference(0.2, 0.2, uA, uB, [0.6, 0.4], 0);
    const ba = bk564ContextSkewSymmetricGeneralPreference(0.2, 0.2, uB, uA, [0.6, 0.4], 0);
    expect(Math.abs(ab.nonTransitiveSkewTerm + ba.nonTransitiveSkewTerm)).toBeLessThan(1e-15);
    expect(Math.abs(ab.winProbI + ba.winProbI - 1)).toBeLessThan(1e-15);

    const bt = bk565FirthJeffreysBtAndSymmetricDavidsonTie(
      3,
      [
        [0, 1, 1],
        [0, 2, 1],
        [1, 2, 0.5],
      ],
      -1.6,
      25,
      [0, 1],
    );
    expect(Number.isFinite(bt.maxAbsRating)).toBe(true);
    expect(Math.abs(bt.probSum - 1)).toBeLessThan(1e-13);
    expect(bt.pConditionalNonTieI).toBeGreaterThan(bt.pWinI);
  });

  it("verifies BK-566..BK-574 numerical invariants and unsorted-time IPCW fix", () => {
    const g2 = bk566Glicko2VolatilityByeInflationAndShock(1580, 60, 0.06, 1540, 58, 1, 1, true);
    expect(g2.shockBoostApplied).toBeGreaterThanOrEqual(0.32);

    const imm = bk567ImmNisAdaptiveKalmanAndMaternRest(0.55, [0.04, 0.04], [0.02, 0.06], [0.85, 0.15], 4, 28);
    expect(imm.regimeShiftProb).toBeGreaterThan(0.15);

    const hg = bk568HurdleGammaZinbAndPchipPropCdf(
      0.95,
      70,
      25,
      60,
      10,
      [15, 40, 60, 85, 120],
      [0.1, 0.3, 0.54, 0.78, 0.95],
    );
    expect(Math.abs((hg.pchipCdfAtLine ?? 0) - 0.54)).toBeLessThan(1e-12);

    const dc = bk569ComposableDixonColesLumpedAndFullShin(
      2.6,
      2.1,
      0.15,
      4,
      10,
      0.25,
      0.15,
      [310 / 410, 100 / 345],
    );
    expect(dc.rhoEnforcedNonpositive).toBeLessThan(0);
    expect(Math.abs(dc.shinProbSum - 1)).toBeLessThan(1e-12);

    const war = bk570BrierOptimalWarrantShrinkageAndSlopeGuard(
      0.53,
      0.66,
      [1, 0, 1],
      [0.5, 0.5, 0.5],
      [0.65, 0.65, 0.65],
      0.50,
      0.9,
    );
    expect(war.slopeOrAucGuardTriggered).toBe(true);
    expect(war.blendedProb).toBeCloseTo(0.53, 12);

    const casc = bk571RiskAwareDecisionCascadeAndClopperPearsonGate(
      [0.1, 0.15, 0.08, 0.05, 0.1, 0.05],
      70,
      112,
      0.05,
      0.524,
      { brier_delta: -0.002, logloss_delta: -0.004, ece_delta: 0, clv_delta: 0.003, max_drawdown_delta: 0 },
    );
    expect(casc.promotionCleared).toBe(true);

    const crps = bk572ConventionCScoringDebiasedEceAndSortedCrps([40, 52, 61, 75, 88], 60, 42, 84);
    expect(crps.crpsSortedExact).toBeGreaterThan(0);

    const ipcwA = bk573SortedIpcwSurvivalBrierAndCompetingRisks([54, 18, 62, 31, 49], [1, 0, 1, 1, 0], [0.72, 0.8, 0.85, 0.3, 0.68], 45);
    const ipcwB = bk573SortedIpcwSurvivalBrierAndCompetingRisks([18, 31, 49, 54, 62], [0, 1, 0, 1, 1], [0.8, 0.3, 0.68, 0.72, 0.85], 45);
    expect(Math.abs(ipcwA.ipcwBrierScore - ipcwB.ipcwBrierScore)).toBeLessThan(1e-14);

    const mars = bk574MarsChebyshevSgpCvarAndV63Governance(
      [
        [0.075, 0.78, 0.91],
        [0.052, 0.58, 0.7],
      ],
      [0.5, 0.3, 0.2],
      [0.09, 0.85, 0.95],
      [-0.4, -0.2, 0.1, 0.2],
      0.5,
    );
    expect(mars.bestCandidateIdx).toBe(0);
    expect(SOVEREIGN_V63_CLEAN_ROOM_POLICY.janusDemiurgeQuarantined).toBe(true);
  });

  it("feeds zeroOrphanOverlay familyAdjustments into orthogonalizeAndShrink inside Master Aggregator", () => {
    const baseFamilies = {
      pressure: 0.01,
      weather: 0.0,
      restFatigue: 0.0,
      coveragePersonnel: 0.0,
      qbSkillScript: 0.0,
      marketMicrostructure: 0.0,
    };
    const baseOut = runMasterSituationalReasoningOverlay({
      familyDeltas: baseFamilies,
      marketAnchorProb: 0.53,
      independentEdgeDecision: "SPEAK",
    });
    const withOverlay = runMasterSituationalReasoningOverlay({
      familyDeltas: baseFamilies,
      marketAnchorProb: 0.53,
      independentEdgeDecision: "SPEAK",
      zeroOrphanOverlay: {
        cleanBadThrows: 12,
        cleanAttempts: 120,
        pressuredBadThrows: 14,
        pressuredAttempts: 45,
        wrTargetSuccessRate: 0.58,
        wrTargetShare: 0.28,
        qbMofCompletionRate: 0.69,
        defZoneRate: 0.62,
        ryoePerCarry: 0.45,
        yardsBeforeContactPerCarry: 1.85,
        underCenterEpa: 0.11,
        shotgunEpa: 0.03,
        neutralSnapShare: 0.64,
        winPlayoffProb: 0.74,
        lossPlayoffProb: 0.48,
        opponentWinPlayoffSwing: 0.16,
      },
    });
    expect(withOverlay.zeroOrphanResult).toBeDefined();
    expect(withOverlay.orthogonalization.totalProbabilityDelta).not.toBe(
      baseOut.orthogonalization.totalProbabilityDelta,
    );
  });

  it("verifies BK-575 exact interventional pre-sim Shapley pillar waterfall additivity", () => {
    const shapOut = bk575PresimExactShapleyPillarAttribution(
      ["pgwe_play_grade", "circadian_body_clock", "stadium_acoustic_hfa", "stage1_v63_coupled_prior"],
      [0.56, 0.005, 0.015, 0.009],
      [0.28, 1.0, 1.0, 1.0],
      [0.50, 0.0, 0.0, 0.0],
      0.0,
    );
    expect(shapOut.additivityVerified).toBe(true);
    expect(shapOut.additivityError).toBeLessThan(1e-12);
    expect(shapOut.rankedWaterfall[0]?.pillar).toBe("pgwe_play_grade");
  });
});
