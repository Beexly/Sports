import { describe, expect, it } from "vitest";
import {
  SOVEREIGN_V66_PROPS_POLICY,
  bk581PropsFitPredict4BlockFwlRidge,
  bk582PropsSwapAntisymmetricInteractions,
  bk584PropsSnapTimingVolumeModifier,
  bk585PropsDynamicBivariatePoissonAndEwmaBt,
  calibrateV66PropProjection,
  evaluateSovereignV66PropsBundle,
  rawQuantile50GaussianOverProb,
} from "./sovereign-v66-props-calibrator.js";
import { runMasterSituationalReasoningOverlay } from "./master-situational-reasoning-aggregator.js";

describe("Sovereign V66-Props Calibrator & 4-Block FWL Engine (BK-579P..BK-586P)", () => {
  it("exposes Sovereign V66-Props policy metadata with 607 kernels and Surface 27", () => {
    expect(SOVEREIGN_V66_PROPS_POLICY.version).toBe("SOVEREIGN_V66_PROPS_ENGINE");
    expect(SOVEREIGN_V66_PROPS_POLICY.activeKernelsTotal).toBe(607);
    expect(SOVEREIGN_V66_PROPS_POLICY.surfaceId).toBe(27);
    expect(SOVEREIGN_V66_PROPS_POLICY.fwlBlocks).toEqual([
      "A_usage_volume",
      "B_efficiency_ngs",
      "C_matchup_trench",
      "D_env_weather_rest",
    ]);
  });

  it("computes raw Quantile-50 asymmetric IQR Gaussian probability accurately", () => {
    const r = rawQuantile50GaussianOverProb(42.0, 58.0, 76.0, 52.5);
    expect(r.pQ50RawOver).toBeGreaterThan(0.55);
    expect(r.pQ50RawOver).toBeLessThan(0.95);
    const rSym = rawQuantile50GaussianOverProb(40.0, 50.0, 60.0, 50.0);
    expect(Math.abs(rSym.pQ50RawOver - 0.5)).toBeLessThan(1e-8);
  });

  it("orthogonalizes 4 collinear prop feature blocks via cascading FWL and applies BLL deflation", () => {
    const n = 40;
    const xA: number[][] = [];
    const xB: number[][] = [];
    const xC: number[][] = [];
    const xD: number[][] = [];
    const y: number[] = [];
    for (let i = 0; i < n; i++) {
      const a0 = Math.sin(i * 0.43) * 1.3;
      const a1 = Math.cos(i * 0.29);
      const b0 = 0.75 * a0 + 0.35 * Math.sin(i * 0.91);
      const c0 = 0.55 * a0 - 0.4 * Math.cos(i * 0.73);
      const d0 = Math.sin(i * 1.17);
      xA.push([a0, a1]);
      xB.push([b0]);
      xC.push([c0]);
      xD.push([d0]);
      y.push(a0 + 0.3 * b0 - 0.2 * d0 > 0 ? 1 : 0);
    }
    const res = bk581PropsFitPredict4BlockFwlRidge({
      xUsageTrain: xA,
      xEfficiencyTrain: xB,
      xMatchupTrain: xC,
      xEnvTrain: xD,
      yOverTrain: y,
      xUsageQuery: xA.slice(0, 4),
      xEfficiencyQuery: xB.slice(0, 4),
      xMatchupQuery: xC.slice(0, 4),
      xEnvQuery: xD.slice(0, 4),
    });
    expect(res.kernelId).toBe("BK-581P");
    expect(res.maxCrossBlockCovBeforeFwl).toBeGreaterThan(0.35);
    expect(res.maxCrossBlockCovAfterFwl).toBeLessThan(0.05);
    expect(res.bllDeflationKappa).toBeGreaterThan(0.7);
    expect(res.bllDeflationKappa).toBeLessThan(1.0);
    expect(res.queryProbs).toHaveLength(4);
  });

  it("enforces strict swap-antisymmetry I(A, B) = -I(B, A) across all 4 prop matchup interactions", () => {
    const ab = bk582PropsSwapAntisymmetricInteractions({
      wrSeparationZ: 1.25,
      cbCoverageGradeZ: -0.45,
      manCoverageRate: 0.42,
      edgePrwrZ: 0.95,
      otPassBlockZ: -0.55,
      oppOlStartersOut: 2,
      ownDlStartersOut: 0,
      ownKickerSkillZ: 0.6,
      oppKickerSkillZ: -0.3,
      windMph: 17.0,
      isIndoor: false,
      playerRestDays: 10,
      oppRestDays: 4,
      baseSnapShare: 0.74,
    });
    const ba = bk582PropsSwapAntisymmetricInteractions({
      wrSeparationZ: -0.45,
      cbCoverageGradeZ: 1.25,
      manCoverageRate: 0.42,
      edgePrwrZ: -0.55,
      otPassBlockZ: 0.95,
      oppOlStartersOut: 0,
      ownDlStartersOut: 2,
      ownKickerSkillZ: -0.3,
      oppKickerSkillZ: 0.6,
      windMph: 17.0,
      isIndoor: false,
      playerRestDays: 4,
      oppRestDays: 10,
      baseSnapShare: 0.74,
    });
    expect(Math.abs(ab.ixWrVsCbSeparation + ba.ixWrVsCbSeparation)).toBeLessThan(1e-8);
    expect(Math.abs(ab.ixEdgeVsOtPressure + ba.ixEdgeVsOtPressure)).toBeLessThan(1e-8);
    expect(Math.abs(ab.ixKickerVsWindAntisym + ba.ixKickerVsWindAntisym)).toBeLessThan(1e-8);
    expect(Math.abs(ab.ixShortWeekSnapCompression + ba.ixShortWeekSnapCompression)).toBeLessThan(
      1e-8,
    );
    expect(Math.abs(ab.propRegimeComposite + ba.propRegimeComposite)).toBeLessThan(1e-8);
  });

  it("shrinks road silent-count & short-week snap volume via Gamma snap-timing modifier (BK-584P)", () => {
    const roadLoud = bk584PropsSnapTimingVolumeModifier({
      baseProjectedSnaps: 50,
      qbGammaShapeAlpha: 6.2,
      motionAtSnapRate: 0.25,
      isAwayTeam: true,
      isIndoorOrLoudStadium: true,
      crowdDecibels: 104,
      playerRestDays: 4,
    });
    const homeRested = bk584PropsSnapTimingVolumeModifier({
      baseProjectedSnaps: 50,
      qbGammaShapeAlpha: 3.4,
      motionAtSnapRate: 0.4,
      isAwayTeam: false,
      isIndoorOrLoudStadium: true,
      crowdDecibels: 104,
      playerRestDays: 10,
    });
    expect(roadLoud.silentCountCompressionActive).toBe(1);
    expect(roadLoud.adjustedProjectedSnaps).toBeLessThan(50);
    expect(homeRested.adjustedProjectedSnaps).toBeGreaterThan(roadLoud.adjustedProjectedSnaps);
  });

  it("models discrete prop counts via dynamic bivariate Poisson + EWMA BT (BK-585P)", () => {
    const high = bk585PropsDynamicBivariatePoissonAndEwmaBt({
      playerCountHistory: [5, 6, 7, 6, 8],
      oppAllowedCountHistory: [6, 7, 6],
      line: 4.5,
      snapVolumeMultiplier: 1.04,
    });
    const low = bk585PropsDynamicBivariatePoissonAndEwmaBt({
      playerCountHistory: [2, 3, 2, 1, 3],
      oppAllowedCountHistory: [3, 4, 3],
      line: 4.5,
      snapVolumeMultiplier: 0.94,
    });
    expect(high.pBivariateCountOver).toBeGreaterThan(0.6);
    expect(low.pBivariateCountOver).toBeLessThan(0.35);
  });

  it("enforces Cross-Venn-Abers + Beta calibration and Stage-5 >12% / decoy / surge vetoes", () => {
    const cal = calibrateV66PropProjection({
      calRawProbs: [0.18, 0.25, 0.33, 0.41, 0.48, 0.52, 0.58, 0.64, 0.71, 0.79, 0.86, 0.91],
      calOverLabels: [0, 0, 0, 0, 1, 0, 1, 1, 1, 1, 1, 1],
      queryRawProbs: [0.88, 0.62],
      calFoldWeeks: [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3],
      isQuestionable: true,
    });
    expect(cal.stage5Decisions[0].vetoReasons).toContain("OVER_12PCT_MODEL_DIVERGENCE_QUARANTINE");
    expect(cal.stage5Decisions[0].vetoReasons).toContain("QUESTIONABLE_INJURY_DECOY_OVER_VETO");
    expect(cal.stage5Decisions[0].sniperStage5Eligible).toBe(false);
  });

  it("wires Stream 15R into runMasterSituationalReasoningOverlay cleanly", () => {
    const bundle = evaluateSovereignV66PropsBundle({
      calRawProbs: [0.25, 0.35, 0.45, 0.55, 0.65, 0.75, 0.3, 0.7],
      calOverLabels: [0, 0, 0, 1, 1, 1, 0, 1],
      queryRawProbs: [0.58],
      calFoldWeeks: [0, 0, 0, 0, 1, 1, 1, 1],
      interactionInput: { wrSeparationZ: 0.8, cbCoverageGradeZ: -0.3 },
      snapTimingInput: { baseProjectedSnaps: 46 },
      bivariateCountInput: { playerCountHistory: [4, 5, 6], line: 4.5 },
    });
    expect(bundle.activeKernelsTotal).toBe(607);

    const overlay = runMasterSituationalReasoningOverlay({
      familyDeltas: {
        pressure: 0.01,
        weather: 0.0,
        restFatigue: 0.0,
        coveragePersonnel: 0.01,
        qbSkillScript: 0.0,
        marketMicrostructure: 0.0,
      },
      marketAnchorProb: 0.54,
      independentEdgeDecision: "SPEAK",
      sovereignV66PropsInput: { wrSeparationZ: 0.9, cbCoverageGradeZ: -0.2, edgePrwrZ: 0.5 },
    });
    expect(overlay.sovereignV66PropsResult?.activeKernelsTotal).toBe(607);
    const s15r = overlay.streamCalls.find(
      (c) => c.stream === "15R:evaluateSovereignV66PropsBundle",
    );
    expect(s15r?.called).toBe(true);
  });
});
