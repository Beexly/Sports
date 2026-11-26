import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import {
  bk599NoFreeMoneyPinskerVigFrictionGate,
  bk600SlpoTernaryReferenceAbstainCalibrator,
  bk601ComaMarlOffDefShellAdvantage,
  bk602NmfKinematicMuscularSynergyAsymmetry,
  bk604CftcExchangeBestExecutionRouter,
  evaluateSovereignV68Bundle,
} from "../sovereign-v68-slpo-marl-exchange-router.js";
import { runMasterSituationalReasoningOverlay } from "../master-situational-reasoning-aggregator.js";
import { jointThreeLegExceedance, evaluateFiveRegimeRVineSgp } from "../sgp-copula.js";
import {
  americanToImplied,
  solveShinFromImplied,
  consensusDevig,
} from "../../../../../apps/web/lib/data-sources/neon-odds-devig-loader.js";
import { computeFrechetHoeffdingSgp } from "../../../../../apps/web/lib/tools/sgp-frechet-hoeffding.js";

const GOLDEN_PATH = resolve(
  __dirname,
  "../../../../../data/ops/shin_and_sgp_copula_golden_vectors_v68.json",
);

describe("Sovereign V68 Cross-Runtime Golden Parity & SGP/Shin Remediation (WP-A..WP-D)", () => {
  const golden = JSON.parse(readFileSync(GOLDEN_PATH, "utf-8"));

  it("matches Python BK-589 Shin fair probabilities & insider share z to < 1e-7 even when z > 0.50 (REV-05/07/09)", () => {
    for (const vec of golden.shin_vectors) {
      const rawImplied = (vec.american as number[]).map(americanToImplied);
      const solved = solveShinFromImplied(rawImplied);
      expect(solved.z).toBeCloseTo(vec.expected_shin_z, 7);
      for (let i = 0; i < solved.fairProbs.length; i += 1) {
        expect(solved.fairProbs[i]!).toBeCloseTo(vec.expected_fair_probs[i]!, 7);
      }
      const sum = solved.fairProbs.reduce((a: number, b: number) => a + b, 0);
      expect(sum).toBeCloseTo(1.0, 9);
    }

    // Verify 1H/1Q/PLAYER_PROPS expansion in consensusDevig (REV-12)
    const propSnap = consensusDevig([
      {
        gameId: "g12",
        market: "PLAYER_PROPS",
        bookmaker: "pinnacle",
        overPrice: -115,
        underPrice: -105,
        fetchedAt: "2026-11-26T16:00:00Z",
      },
    ]);
    expect(propSnap).not.toBeNull();
    expect(propSnap!.outcomes).toEqual(["over", "under"]);
  });

  it("computes exact 0.25 two-way Shin-devigged independence in computeFrechetHoeffdingSgp (WP-A / REV-01)", () => {
    const devigged = computeFrechetHoeffdingSgp({
      legAmericanOdds: [-110, -110],
      legOppositeAmericanOdds: [-110, -110],
      quotedSgpAmericanOdds: 240,
      correlationLambda: 0,
    });
    expect(devigged.isRawUnadjusted).toBe(false);
    expect(devigged.independentJointProb).toBeCloseTo(0.25, 8);
    expect(devigged.frechetLowerBound).toBeCloseTo(0.0, 8);
    expect(devigged.frechetUpperBound).toBeCloseTo(0.5, 8);
  });

  it("honors heavy-favorite 3-leg Frechet bounds without 0.28 clipping & exact dC/dv R-Vine CDFs (WP-B / REV-02)", () => {
    const fav = jointThreeLegExceedance(0.75, 0.75, 0.75);
    expect(fav).toBeGreaterThanOrEqual(golden.frechet_3leg_heavy_fav.independence);
    expect(fav).toBeLessThanOrEqual(golden.frechet_3leg_heavy_fav.frechet_upper);

    const rvine = evaluateFiveRegimeRVineSgp({
      legExceedanceProbs: [0.75, 0.75, 0.75],
      rawCorrMatrix: [
        [1.0, 0.45, 0.35],
        [0.45, 1.0, 0.30],
        [0.35, 0.30, 1.0],
      ],
    });
    expect(rvine.jointProb).toBeGreaterThanOrEqual(0.25);
    expect(rvine.jointProb).toBeLessThanOrEqual(0.75);
  });

  it("matches Python Sovereign V68 BK-599..BK-604 reference outputs & wires Stream 15T cleanly", () => {
    const ref = golden.v68_smoke_reference;
    const k599 = bk599NoFreeMoneyPinskerVigFrictionGate({
      pLayer2: 0.585,
      pDevigMarket: 0.5,
      bookOverround: 0.0476,
      corroboratingStreamsCount: 4,
    });
    expect(k599.klDivergenceNats).toBeCloseTo(ref.bk599_pinsker_gate.kl_divergence_nats, 8);
    expect(k599.verdict).toBe(ref.bk599_pinsker_gate.verdict);

    const k600 = bk600SlpoTernaryReferenceAbstainCalibrator({
      pLayer2: 0.585,
      pRefShin: 0.5,
      epistemicWidth: 0.045,
    });
    expect(k600.qPlayOver).toBeCloseTo(ref.bk600_slpo_calibrator.q_play_over, 8);
    expect(k600.qAbstainPass).toBeCloseTo(ref.bk600_slpo_calibrator.q_abstain_pass, 8);

    const k601 = bk601ComaMarlOffDefShellAdvantage({
      epaPayoffMatrix: [
        [0.18, 0.04, -0.05],
        [-0.08, 0.14, 0.09],
        [0.11, -0.06, 0.12],
      ],
      chosenOffIdx: 0,
      chosenDefIdx: 0,
    });
    expect(k601.saddlePointEpa).toBeCloseTo(ref.bk601_coma_marl.saddle_point_epa, 7);
    expect(k601.comaCounterfactualAdvantageEpa).toBeCloseTo(
      ref.bk601_coma_marl.coma_counterfactual_advantage_epa,
      7,
    );

    const k602 = bk602NmfKinematicMuscularSynergyAsymmetry({
      athleteKinematicMatrix: [
        [4.45, 6.82, 8.9, 0.92],
        [4.47, 6.79, 8.85, 0.91],
        [4.46, 6.8, 8.88, 0.92],
        [4.68, 5.95, 7.6, 0.74],
      ],
      nSynergies: 2,
    });
    expect(k602.varianceAccountedForVaf).toBeCloseTo(ref.bk602_nmf_synergy.variance_accounted_for_vaf, 7);
    expect(k602.latestSynergyDriftRatio).toBeCloseTo(ref.bk602_nmf_synergy.latest_synergy_drift_ratio, 7);

    const k604 = bk604CftcExchangeBestExecutionRouter({
      fairWinProb: 0.56,
      sportsbookAmericanOdds: -110,
      kalshiYesPriceCents: 51,
      novigAmericanOdds: -102,
      prophetxAmericanOdds: -101,
    });
    expect(k604.bestVenue).toBe(ref.bk604_best_venue);
    expect(k604.venueNetEvPerUnit["novig"]).toBeCloseTo(ref.bk604_venue_net_ev.novig, 7);

    // Stream 15T overlay integration & automationBiasQuarantined safety halt
    const cleanOverlay = runMasterSituationalReasoningOverlay({
      familyDeltas: { pressure: 0.02 },
      marketAnchorProb: 0.5,
      independentEdgeDecision: "SPEAK",
      sovereignV68Input: {
        pLayer2: 0.57,
        pDevigMarket: 0.5,
        corroboratingStreamsCount: 4,
        novigAmericanOdds: -102,
      },
    });
    expect(cleanOverlay.publishAllowed).toBe(true);
    expect(cleanOverlay.streamCalls.some((s) => s.stream === "15T:evaluateSovereignV68Bundle" && s.called)).toBe(true);

    const quarantinedOverlay = runMasterSituationalReasoningOverlay({
      familyDeltas: { pressure: 0.02 },
      marketAnchorProb: 0.5,
      independentEdgeDecision: "SPEAK",
      sovereignV68Input: {
        pLayer2: 0.69,
        pDevigMarket: 0.5,
        corroboratingStreamsCount: 0,
      },
    });
    expect(quarantinedOverlay.sovereignV68Result?.automationBiasQuarantined).toBe(true);
    expect(quarantinedOverlay.publishAllowed).toBe(false);
  });
});
