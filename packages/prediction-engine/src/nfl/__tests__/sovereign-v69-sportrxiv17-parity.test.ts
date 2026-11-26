import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import {
  bk605MagnetPlayerOffballGravityAndSpillover,
  bk606ShortRestRotationAndSequentialKickoffGate,
  bk607HierarchicalLogRatioMondrianTranslation,
  bk608WellockContinuityBaselineAndNarrativeGate,
  bk610KalkhovenBoundedTelemetryDecoyRmst,
  bk611RichardsonEconomicCostLossAndFairBrier,
  bk612ArmstrongDampedTrendRuizRegimeInterval,
} from "../sovereign-v69-sportrxiv17-gravity-rotation-decoy.js";
import { runMasterSituationalReasoningOverlay } from "../master-situational-reasoning-aggregator.js";

const SRX17_JSON = resolve(
  __dirname,
  "../../../../../docs/arxiv-program/research/2026-11-26/SPORTRXIV_17_TARGET_PREPRINTS_RESOLVED_2026_11_26.json",
);

describe("Sovereign V69 SportRxiv-17 Cross-Runtime Golden Parity & Stream 15U", () => {
  const payload = JSON.parse(readFileSync(SRX17_JSON, "utf-8"));
  const ref = payload.sovereign_v69_reference_outputs;

  it("matches Python BK-605..BK-610 reference outputs to < 1e-6", () => {
    expect(payload.resolved_count).toBe(17);

    const k605 = bk605MagnetPlayerOffballGravityAndSpillover({
      defenderDistancesYards: [
        [1.4, 2.1, 6.5, 8.0],
        [4.8, 6.2, 7.5, 9.1],
        [5.2, 6.8, 8.0, 9.4],
        [3.9, 5.4, 7.1, 8.8],
      ],
      baseTargetShares: [0.32, 0.24, 0.22, 0.22],
      validationTier: "convergent_verified",
    });
    expect(k605.magnetReceiverIndex).toBe(ref.bk605_magnet_gravity.magnet_receiver_index);
    expect(k605.magnetGravityZ).toBeCloseTo(ref.bk605_magnet_gravity.magnet_gravity_z, 6);
    expect(k605.circularityShiftPct).toBeCloseTo(ref.bk605_magnet_gravity.circularity_shift_pct, 4);
    for (let i = 0; i < 4; i += 1) {
      expect(k605.adjustedTargetShares[i]!).toBeCloseTo(
        ref.bk605_magnet_gravity.adjusted_target_shares[i]!,
        6,
      );
    }

    const k606 = bk606ShortRestRotationAndSequentialKickoffGate({
      restDays: 4.0,
      opponentRestDays: 7.0,
      sport: "NFL",
      claimedRestOnlyGameEdge: 0.025,
      unpricedInjuryOrQbCatalyst: false,
    });
    expect(k606.massRotationProb).toBeCloseTo(ref.bk606_short_rest_rotation.mass_rotation_prob, 6);
    expect(k606.starterSnapShareAdjusted).toBeCloseTo(
      ref.bk606_short_rest_rotation.starter_snap_share_adjusted,
      6,
    );
    expect(k606.permittedRestGameEdge).toBe(0);

    const k607 = bk607HierarchicalLogRatioMondrianTranslation({
      sourceRate: 2.65,
      sourceTierOffsetLog: -0.16,
      teamContextOffsetLog: 0.03,
      athleteAge: 21.1,
      cohortMeanAge: 22.0,
      biologicalMaturityEarlyDeveloper: false,
    });
    expect(k607.translatedPointRate).toBeCloseTo(
      ref.bk607_mondrian_translation.translated_point_rate,
      6,
    );
    expect(k607.conformalLower90).toBeCloseTo(ref.bk607_mondrian_translation.conformal_lower_90, 6);
    expect(k607.conformalUpper90).toBeCloseTo(ref.bk607_mondrian_translation.conformal_upper_90, 6);

    const k608 = bk608WellockContinuityBaselineAndNarrativeGate({
      continuityProb: 0.52,
      challengerProb: 0.63,
      narrativeTags: ["Champion Mindset playoff DNA"],
    });
    expect(k608.auditedPosteriorProb).toBeCloseTo(
      ref.bk608_continuity_gate.audited_posterior_prob,
      6,
    );
    expect(k608.narrativeFirewallTriggered).toBe(true);

    const k610 = bk610KalkhovenBoundedTelemetryDecoyRmst({
      declaredActive: true,
      practiceParticipationCodes: ["DNP", "LP", "LP"],
      weeklyContactLoads: [410.0, 430.0, 420.0, 620.0],
      withinPersonSorenessScores: [2.8, 3.0, 2.9, 5.6],
      priorSpeedDropPct: 4.5,
    });
    expect(k610.latentTissueCapacity).toBeCloseTo(
      ref.bk610_kalkhoven_decoy_rmst.latent_tissue_capacity,
      6,
    );
    expect(k610.rmstRetainedSnapFraction).toBeCloseTo(
      ref.bk610_kalkhoven_decoy_rmst.rmst_retained_snap_fraction,
      6,
    );
    expect(k610.structuralDecoyProb).toBeCloseTo(
      ref.bk610_kalkhoven_decoy_rmst.structural_decoy_prob,
      6,
    );
    expect(k610.decoyOverVeto).toBe(true);

    const k611 = bk611RichardsonEconomicCostLossAndFairBrier({
      forecasts: [0.62, 0.58, 0.41, 0.66, 0.36, 0.59, 0.44, 0.64],
      outcomes: [1, 1, 0, 1, 0, 0, 0, 1],
      costLossAlpha: 0.52380952,
      ensembleSizeM: 250,
    });
    expect(k611.economicRelativeValue).toBeCloseTo(
      ref.bk611_economic_cost_loss_fair_brier.economic_relative_value,
      6,
    );
    expect(k611.ferroFairBrierScore).toBeCloseTo(
      ref.bk611_economic_cost_loss_fair_brier.ferro_fair_brier_score,
      8,
    );

    const k612 = bk612ArmstrongDampedTrendRuizRegimeInterval({
      series: [58.0, 62.0, 61.0, 67.0, 74.0, 83.0, 91.0],
      horizon: 2,
      regimeFlags: [0, 0, 0, 0, 1, 1, 1],
      queryRegime: 1,
    });
    expect(k612.mosPostprocessedForecast).toBeCloseTo(
      ref.bk612_armstrong_damped_ruiz_mos.mos_postprocessed_forecast,
      6,
    );
    expect(k612.intervalLower90).toBeCloseTo(
      ref.bk612_armstrong_damped_ruiz_mos.interval_lower_90,
      6,
    );
  });

  it("wires Stream 15U in runMasterSituationalReasoningOverlay and blocks structural decoy OVERs", () => {
    const healthy = runMasterSituationalReasoningOverlay({
      familyDeltas: { restFatigue: 0.01 },
      marketAnchorProb: 0.5,
      independentEdgeDecision: "SPEAK",
      sovereignV69Input: {
        restDays: 7,
        continuityProb: 0.53,
        challengerProb: 0.56,
        practiceParticipationCodes: ["FP", "FP", "FP"],
        candidateSide: "OVER",
      },
    });
    expect(healthy.publishAllowed).toBe(true);
    expect(
      healthy.streamCalls.some((s) => s.stream === "15U:evaluateSovereignV69Bundle" && s.called),
    ).toBe(true);

    const decoyBlocked = runMasterSituationalReasoningOverlay({
      familyDeltas: { restFatigue: 0.01 },
      marketAnchorProb: 0.5,
      independentEdgeDecision: "SPEAK",
      sovereignV69Input: {
        restDays: 4,
        practiceParticipationCodes: ["DNP", "DNP", "LP"],
        weeklyContactLoads: [400, 420, 415, 650],
        withinPersonSorenessScores: [2.8, 2.9, 2.8, 6.0],
        priorSpeedDropPct: 5.5,
        candidateSide: "OVER",
      },
    });
    expect(decoyBlocked.sovereignV69Result?.decoyOverVetoTriggered).toBe(true);
    expect(decoyBlocked.publishAllowed).toBe(false);
  });
});
