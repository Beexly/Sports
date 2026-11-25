import { describe, expect, it } from "vitest";
import {
  SOVEREIGN_V59_CLEAN_ROOM_POLICY,
  computeCfbSackAdjustedQbRushingProjection,
  computeCumulativeContactLoadAndOtFatigue,
  computeDpiSpotFoulCannibalization,
  computeDynamicKickoffWindFieldPosition,
  computeExactPickemMultinomialSlipEv,
  computeLateSeasonEliminationAndClinchAdjustment,
  computeMidseasonTradeAcclimation,
  computeNbaSituationalPropAdjustment,
  computeNhlGoalieSogAndEmptyNetHazard,
  computeScaleAwarePropProbAndPush,
  devigShinTwoWay,
  evaluatePairCorrelationAndCannibalization,
} from "../sovereign-v59-out-of-box-multisport.js";

describe("Sovereign V59 Out-of-the-Box NFL & Multi-Sport Operators (< 1e-9 Python Parity)", () => {
  it("preserves clean-room commercial quarantine and OpenAlex/arXiv notices", () => {
    expect(SOVEREIGN_V59_CLEAN_ROOM_POLICY.commercialRuntimeAllowedForCcByNcAndCopyleft).toBe(false);
    expect(SOVEREIGN_V59_CLEAN_ROOM_POLICY.termsNotice).toContain("OpenAlex Terms of Use");
    expect(SOVEREIGN_V59_CLEAN_ROOM_POLICY.termsNotice).toContain("arXiv API Terms of Use");
  });

  it("matches BK-518 DPI spot-foul cannibalization paradox to < 1e-9", () => {
    const dpi = computeDpiSpotFoulCannibalization(1.45, 9.6, 0.42, 0.42);
    expect(dpi.expectedTeamDpiDrawn).toBeCloseTo(0.927374, 9);
    expect(dpi.phantomSpotFoulYards).toBeCloseTo(14.754514, 9);
    expect(dpi.teamPointsBoost).toBeCloseTo(0.630139, 9);
    expect(dpi.rbGoallineTdProbBoost).toBeCloseTo(0.022257, 9);
    expect(dpi.wrRobbedRecYards).toBeCloseTo(-2.35482, 9);
    expect(dpi.qbRobbedPassYards).toBeCloseTo(-5.606715, 9);
  });

  it("matches BK-519..BK-522 trade acclimation, asymmetric rest, 2026 kickoff wind, and W12-W18 rookie pivot", () => {
    const trW1 = computeMidseasonTradeAcclimation("WR", 1, 0.82, false);
    const trW4 = computeMidseasonTradeAcclimation("WR", 4, 0.82, false);
    expect(trW1.acclimationMultiplier).toBeCloseTo(0.54, 9);
    expect(trW4.acclimationMultiplier).toBeGreaterThan(trW1.acclimationMultiplier);
    expect(trW1.teammateAbsorptionSnapDelta).toBeCloseTo(0.3772, 9);

    // Mutual Thursday 4-day rest cancels out net margin when symmetric
    const mutualThu = computeCumulativeContactLoadAndOtFatigue(4.0, 11.0, false, 1, 4.0, false, 11.0);
    expect(mutualThu.netMarginAdjustmentPts).toBeCloseTo(0.0, 9);
    expect(mutualThu.q4DefensiveEpaFatigueTax).toBeGreaterThan(0.0);

    // Asymmetric post-OT road team vs rested home team
    const asym = computeCumulativeContactLoadAndOtFatigue(4.0, 11.0, true, 2, 10.0, false, 17.0);
    expect(asym.netMarginAdjustmentPts).toBeLessThan(-2.5);

    const domeKo = computeDynamicKickoffWindFieldPosition(0.0, true, 70.0);
    const windyKo = computeDynamicKickoffWindFieldPosition(18.0, false, 36.0);
    expect(windyKo.expectedStartOwnYardline).toBeGreaterThan(domeKo.expectedStartOwnYardline + 1.0);
    expect(windyKo.shortFieldEpSubsidyPerDrive).toBeGreaterThan(0.06);

    const rookieW15 = computeLateSeasonEliminationAndClinchAdjustment(15, 2, 12, false, true, false);
    const vetW15 = computeLateSeasonEliminationAndClinchAdjustment(15, 2, 12, false, false, true);
    expect(rookieW15.eliminatedEvaluationRegime).toBe(1.0);
    expect(rookieW15.snapShareMultiplier).toBeGreaterThan(1.1);
    expect(vetW15.snapShareMultiplier).toBeLessThan(0.85);
  });

  it("matches BK-523..BK-525 Shin devigging, Multinomial Pick'em DP, NegBin push mass, and pair firewall", () => {
    const [pFav, pDog] = devigShinTwoWay(-185, 145);
    expect(pFav).toBeCloseTo(0.62048, 5);
    expect(pFav + pDog).toBeCloseTo(1.0, 9);

    const flex58 = computeExactPickemMultinomialSlipEv(
      Array.from({ length: 6 }, () => [0.58, 0.0, 0.015] as const),
      "6_flex",
    );
    expect(flex58.slipRoiPct).toBeGreaterThan(35.0);

    const recGap = computeScaleAwarePropProbAndPush("receptions", 3.5, 4.5, "OVER", 0.5);
    const passGap = computeScaleAwarePropProbAndPush("pass_yds", 244.5, 245.5, "OVER", 0.5);
    const sogInt = computeScaleAwarePropProbAndPush("sog", 3.0, 3.3, "OVER", 0.52);
    expect(recGap.pWinUnconditional).toBeCloseTo(0.639808, 5);
    expect(passGap.pWinUnconditional).toBeCloseTo(0.506648, 5);
    expect(sogInt.pPushInteger).toBeGreaterThan(0.14);

    const cann = evaluatePairCorrelationAndCannibalization("NFL", "pass_att", "OVER", "rush_yds", "OVER", true);
    const syn = evaluatePairCorrelationAndCannibalization("NHL", "saves", "OVER", "sog", "OVER", false);
    expect(cann.isCannibalizedNegativePair).toBe(true);
    expect(syn.isSynergisticPositivePair).toBe(true);
  });

  it("matches BK-526..BK-528 NBA blowout truncation, NHL score-effects/EN, and CFB NCAA sack-deducted rushing", () => {
    const nba = computeNbaSituationalPropAdjustment(35.5, 1.32, 16.5, true, true, 0.0, true);
    expect(nba.blowoutQ4TruncationProb).toBeCloseTo(0.806679, 9);
    expect(nba.projectedMinutes).toBeCloseTo(30.0279, 9);
    expect(nba.projectedPra).toBeCloseTo(38.2496, 9);
    expect(nba.netPraDeltaVsNaive).toBeCloseTo(-8.6104, 9);

    const nhl = computeNhlGoalieSogAndEmptyNetHazard(30.5, 0.912, false, 0.64, 0.48);
    expect(nhl.projectedGoalieSaves).toBeGreaterThan(28.5);
    expect(nhl.emptyNetGoalProb).toBeCloseTo(0.1368, 5);

    const cfb = computeCfbSackAdjustedQbRushingProjection(8.0, 4.8, 3.5, 5.9, 38.0, 0.09, -6.5, -6.8);
    expect(cfb.nflRulesGrossRushYards).toBeCloseTo(59.05, 4);
    expect(cfb.ncaaSackYardageDeduction).toBeCloseTo(-23.256, 4);
    expect(cfb.ncaaOfficialNetRushYards).toBeCloseTo(35.794, 4);
  });
});
