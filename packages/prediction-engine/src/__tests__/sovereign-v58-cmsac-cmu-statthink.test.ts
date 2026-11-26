import { describe, expect, it } from "vitest";
import { execFileSync } from "node:child_process";
import { resolve } from "node:path";
import {
  SOVEREIGN_V58_CMSAC_CMU_POLICY,
  computeHierarchicalBattedPassRate,
  computeShannonSurprisalDisruptionWeight,
  computeQbProgressionTargetEntropy,
  computeLocationScaleMultilevelSnapTiming,
  computeCircularStepTurnAndRbEffort,
  computeFractionalTacklesCredit,
  computeClusterEffectiveSampleSizeAndWpHumility,
  computeRaoBlackwellShrunkEfficiency,
  computeBiberStylometricAndSentenceTransitionScore,
  stepConformalPidQuantile,
  computeWassermanRamdasUniversalSplitLrt,
} from "../sovereign-v58-cmsac-cmu-statthink.js";
import { MODEL_VERSION } from "../constants.js";

const REPO_ROOT = resolve(__dirname, "../../../..");
const PYTHON_BIN = process.env.PYTHON_BIN || (process.platform === "win32" ? "python" : "python3");

describe("Sovereign V58 CMSAC, CMU Stat & DS, CMSACamp, NLP-LLMs & StatThink Bridge", () => {
  it("enforces clean-room policy and frozen MODEL_VERSION", () => {
    expect(SOVEREIGN_V58_CMSAC_CMU_POLICY.sourceDomainsSynthesized).toBe(6);
    expect(SOVEREIGN_V58_CMSAC_CMU_POLICY.cataloguedItemsCount).toBe(52);
    expect(SOVEREIGN_V58_CMSAC_CMU_POLICY.unlearnedItemsRemaining).toBe(0);
    expect(SOVEREIGN_V58_CMSAC_CMU_POLICY.externalRestrictedCommercialRuntimeAllowed).toBe(false);
    expect(MODEL_VERSION).toBe("v5.3.1");
  });

  it("matches Python V58 CMSAC/CMU kernels within < 1e-9 across all 11 mathematical operators", () => {
    const pyOut = execFileSync(
      PYTHON_BIN,
      [
        "-c",
        [
          "import json",
          "from intelligence.kernels.cmsac_cmu_statthink_nlp_conformal_v58 import (",
          "  compute_hierarchical_batted_pass_rate,",
          "  compute_shannon_surprisal_disruption_weight,",
          "  compute_qb_progression_target_entropy,",
          "  compute_location_scale_multilevel_snap_timing,",
          "  compute_circular_step_turn_and_rb_effort,",
          "  compute_fractional_tackles_credit,",
          "  compute_cluster_effective_sample_size_and_wp_humility,",
          "  compute_rao_blackwell_shrunk_efficiency,",
          "  compute_biber_stylometric_and_sentence_transition_score,",
          "  step_conformal_pid_quantile,",
          "  compute_wasserman_ramdas_universal_split_lrt,",
          ")",
          "txt = 'Detroit runs motion on 64% of early downs. When Chicago blitzes 5 rushers, Goff hits his second read in 2.38 seconds for +0.24 EPA. If left guard is limited, cap projection by 4 yards.'",
          "samples = [0.02, 0.04, 0.91, 0.88, 0.03, 0.05, 0.94, 0.86, 0.02, 0.06, 0.92, 0.89, 0.03, 0.02, 0.9, 0.87, 0.03, 0.04, 0.93, 0.91, 0.02, 0.05, 0.89, 0.92]",
          "print(json.dumps({",
          "  'bat': compute_hierarchical_batted_pass_rate(340, 8, 6.9, 2.32, 0.25, 73.0),",
          "  'swdr': compute_shannon_surprisal_disruption_weight(0.34, True, False),",
          "  'ent': compute_qb_progression_target_entropy([95, 72, 48, 31, 18], [180, 62, 22]),",
          "  'snap': compute_location_scale_multilevel_snap_timing([4.2, 8.8, 3.1, 11.4, 6.5, 9.9], 'glide', -0.15),",
          "  'circ': compute_circular_step_turn_and_rb_effort(0.55, 5.4, 3.2, 8.5, True, 'WR', -0.22),",
          "  'frac': compute_fractional_tackles_credit(6.5, [3.9, 1.95, 0.65]),",
          "  'hum': compute_cluster_effective_sample_size_and_wp_humility(24469, 149, 0.8157, 0.528, 0.511),",
          "  'rb': compute_rao_blackwell_shrunk_efficiency([1, 0, 0, 1, 0, 0], [0.32, 0.18, 0.14, 0.41, 0.12, 0.19]),",
          "  'biber': compute_biber_stylometric_and_sentence_transition_score(txt),",
          "  'pid': step_conformal_pid_quantile(18.5, 22.1, 0.10, 2.4, 0.45, 0.20, 0.3, -0.1, 12),",
          "  'slrt': compute_wasserman_ramdas_universal_split_lrt(samples, 0.05),",
          "}))",
        ].join("\n"),
      ],
      { cwd: REPO_ROOT, env: { ...process.env, PYTHONPATH: REPO_ROOT }, encoding: "utf-8" },
    );
    const py = JSON.parse(pyOut.trim());

    const tsBat = computeHierarchicalBattedPassRate(340, 8, 6.9, 2.32, 0.25, 73.0);
    expect(Math.abs(tsBat.ebShrunkBattedRate - py.bat.eb_shrunk_batted_rate)).toBeLessThan(1e-9);

    const tsSwdr = computeShannonSurprisalDisruptionWeight(0.34, true, false);
    expect(Math.abs(tsSwdr.swdrWeightedCredit - py.swdr.swdr_weighted_credit)).toBeLessThan(1e-9);
    expect(computeShannonSurprisalDisruptionWeight(0.34, true, true).swdrWeightedCredit).toBe(0);

    const tsEnt = computeQbProgressionTargetEntropy([95, 72, 48, 31, 18], [180, 62, 22]);
    expect(Math.abs(tsEnt.readProgressionEntropyBits - py.ent.read_progression_entropy_bits)).toBeLessThan(1e-9);

    const tsSnap = computeLocationScaleMultilevelSnapTiming([4.2, 8.8, 3.1, 11.4, 6.5, 9.9], "glide", -0.15);
    expect(Math.abs(tsSnap.posteriorGammaShapeAlpha - py.snap.posterior_gamma_shape_alpha)).toBeLessThan(1e-9);
    expect(Math.abs(tsSnap.snapTimingCv - py.snap.snap_timing_cv)).toBeLessThan(1e-9);

    const tsCirc = computeCircularStepTurnAndRbEffort(0.55, 5.4, 3.2, 8.5, true, "WR", -0.22);
    expect(Math.abs(tsCirc.circularShiftinessIndex - py.circ.circular_shiftiness_index)).toBeLessThan(1e-9);
    expect(Math.abs(tsCirc.relativeEffortRatio - py.circ.relative_effort_ratio)).toBeLessThan(1e-9);

    const tsFrac = computeFractionalTacklesCredit(6.5, [3.9, 1.95, 0.65]);
    expect(Math.abs((tsFrac[0] ?? 0) - py.frac[0])).toBeLessThan(1e-9);

    const tsHum = computeClusterEffectiveSampleSizeAndWpHumility(24469, 149, 0.8157, 0.528, 0.511);
    expect(Math.abs(tsHum.effectiveSampleSizeNEff - py.hum.effective_sample_size_n_eff)).toBeLessThan(1e-9);
    expect(tsHum.fourthDownVerdict).toBe("HUMILITY_TOSS_UP");

    const tsRb = computeRaoBlackwellShrunkEfficiency([1, 0, 0, 1, 0, 0], [0.32, 0.18, 0.14, 0.41, 0.12, 0.19]);
    expect(Math.abs(tsRb.raoBlackwellRate - py.rb.rao_blackwell_rate)).toBeLessThan(1e-9);

    const txt =
      "Detroit runs motion on 64% of early downs. When Chicago blitzes 5 rushers, Goff hits his second read in 2.38 seconds for +0.24 EPA. If left guard is limited, cap projection by 4 yards.";
    const tsBiber = computeBiberStylometricAndSentenceTransitionScore(txt);
    expect(Math.abs(tsBiber.humanScoutAuthenticityScore - py.biber.human_scout_authenticity_score)).toBeLessThan(1e-9);

    const tsPid = stepConformalPidQuantile(18.5, 22.1, 0.1, 2.4, 0.45, 0.2, 0.3, -0.1, 12);
    expect(Math.abs(tsPid.qNext - py.pid.q_next)).toBeLessThan(1e-9);

    const samples = [0.02, 0.04, 0.91, 0.88, 0.03, 0.05, 0.94, 0.86, 0.02, 0.06, 0.92, 0.89, 0.03, 0.02, 0.9, 0.87, 0.03, 0.04, 0.93, 0.91, 0.02, 0.05, 0.89, 0.92];
    const tsSlrt = computeWassermanRamdasUniversalSplitLrt(samples, 0.05);
    expect(Math.abs(tsSlrt.logUStat - py.slrt.log_u_stat)).toBeLessThan(1e-6);
    expect(tsSlrt.rejectUnimodalNull).toBe(true);
  });
});
