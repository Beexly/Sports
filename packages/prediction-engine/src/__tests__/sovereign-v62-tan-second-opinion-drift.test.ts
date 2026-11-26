import { describe, expect, it } from "vitest";
import { execFileSync } from "node:child_process";
import { resolve } from "node:path";
import {
  TWENTY_REPO_WAVE_GOVERNANCE_TABLE_V62,
  applyMonotoneLogoddsRecalibrator,
  auditTwentyRepoWaveCleanRoomGovernance,
  computePsiAndSphericalStadiumGlareDrift,
  evaluateAsymmetricSecondOpinionGate,
  scoreCoarseBenignSurpriseAndNovelty,
} from "../index.js";

const PYTHON_BIN = process.env.PYTHON_BIN || (process.platform === "win32" ? "python" : "python3");

describe("Sovereign V62 TAN Log-Odds Recalibrator, Second-Opinion Gate & 20-Repo Quarantine", () => {
  it("preserves 100% monotone rank order for a > 0 and caps official confidence at 78/100", () => {
    const rawGrid = [-4.2, -1.8, -0.5, 0.0, 0.75, 2.1, 5.4];
    const scored = rawGrid.map((lo) => applyMonotoneLogoddsRecalibrator(lo, 0.68, -0.22));
    for (let i = 1; i < scored.length; i += 1) {
      expect(scored[i]!.calibratedLogodds).toBeGreaterThan(scored[i - 1]!.calibratedLogodds);
      expect(scored[i]!.trapProb).toBeGreaterThan(scored[i - 1]!.trapProb);
    }
    for (const s of scored) {
      expect(s.shrunkConfidenceInt).toBeLessThanOrEqual(78);
      expect(s.shrunkConfidenceInt).toBeGreaterThanOrEqual(1);
    }
    expect(() => applyMonotoneLogoddsRecalibrator(0.5, 0.0, 0.1)).toThrow(RangeError);
    expect(() => applyMonotoneLogoddsRecalibrator(0.5, -0.4, 0.1)).toThrow(RangeError);
  });

  it("enforces asymmetric second-opinion confirmation so forest never creates alerts alone", () => {
    // Primary calm (0.18), forest screaming (0.96) -> forest NEVER creates an alert alone
    const calm = evaluateAsymmetricSecondOpinionGate(0.18, 0.96, 0.5, 0.5, false);
    expect(calm.primaryFired).toBe(false);
    expect(calm.confirmedTrap).toBe(false);
    expect(calm.verdict).toBe("CLEARED_CLEAN_CANDIDATE");

    // Primary fired (0.74), forest disagrees (0.22) -> false alarm withheld
    const overruled = evaluateAsymmetricSecondOpinionGate(0.74, 0.22, 0.5, 0.5, false);
    expect(overruled.withheldBySecondOpinion).toBe(true);
    expect(overruled.confirmedTrap).toBe(false);
    expect(overruled.verdict).toBe("CLEARED_SECOND_OPINION_OVERRULED_FALSE_ALARM");

    // Primary overruled or calm, but 99.5% coarse benign-surprise breached -> NOVEL_ANOMALY
    const novel = evaluateAsymmetricSecondOpinionGate(0.74, 0.22, 0.5, 0.5, true);
    expect(novel.novelAnomaly).toBe(true);
    expect(novel.verdict).toBe("PASS_NOVEL_MARKET_ANOMALY");

    // Both agree -> confirmed trap quarantine
    const both = evaluateAsymmetricSecondOpinionGate(0.81, 0.77, 0.5, 0.5, true);
    expect(both.confirmedTrap).toBe(true);
    expect(both.verdict).toBe("CONFIRMED_TRAP_QUARANTINE");
  });

  it("scores coarse 4-bin benign surprise novelty and PSI + spherical solar-glare drift", () => {
    const logMarg = [
      [Math.log(0.25), Math.log(0.25), Math.log(0.25), Math.log(0.25)],
      [Math.log(0.45), Math.log(0.30), Math.log(0.20), Math.log(0.05)],
    ];
    const normal = scoreCoarseBenignSurpriseAndNovelty(logMarg, [0, 0], 4.1);
    const tail = scoreCoarseBenignSurpriseAndNovelty(logMarg, [3, 3], 4.1);
    expect(normal.isNovelAnomaly).toBe(false);
    expect(tail.isNovelAnomaly).toBe(true);

    const stableIndoor = computePsiAndSphericalStadiumGlareDrift({
      expectedBinCounts: [250, 250, 250, 250],
      observedBinCounts: [247, 253, 249, 251],
      isIndoorOrClosedRoof: true,
    });
    expect(stableIndoor.driftStatus).toBe("STABLE");
    expect(stableIndoor.solarGlareCatchPenaltyIndex).toBe(0);

    const westGlareDrift = computePsiAndSphericalStadiumGlareDrift({
      expectedBinCounts: [400, 300, 200, 100],
      observedBinCounts: [120, 180, 310, 390],
      solarElevationDeg: 22.0,
      solarAzimuthDeg: 255.0,
      stadiumAxisAzimuthDeg: 255.0,
      isIndoorOrClosedRoof: false,
    });
    expect(westGlareDrift.driftStatus).toBe("DRIFT_QUARANTINE");
    expect(westGlareDrift.psi).toBeGreaterThanOrEqual(0.25);
    expect(westGlareDrift.solarGlareCatchPenaltyIndex).toBeGreaterThan(0.95);
  });

  it("audits all 20 unique repos and quarantines all 9 offensive/pentest/OSINT repos", () => {
    const gov = auditTwentyRepoWaveCleanRoomGovernance();
    expect(TWENTY_REPO_WAVE_GOVERNANCE_TABLE_V62).toHaveLength(20);
    expect(gov.uniqueReposAudited).toBe(20);
    expect(gov.cleanRoomConstructiveCount).toBe(11);
    expect(gov.offensiveOrReconQuarantinedCount).toBe(9);
    expect(gov.agplGplCopyleftIsolatedCount).toBe(3);
    expect(gov.zeroOffensiveCodeVendored).toBe(true);
    expect(gov.zeroAgplGplCodeVendored).toBe(true);
    expect(gov.dockerUnverifiedPrebuiltImagesBlocked).toBe(true);

    const kirhash = TWENTY_REPO_WAVE_GOVERNANCE_TABLE_V62.find(
      (r) => r.repo === "KirHash/Bayesian-Network-based-Intrusion-Detection-System",
    );
    expect(kirhash?.commercialUseBlocked).toBe(true);
    expect(kirhash?.learnAndReasonOnly).toBe(true);
  });

  it("matches Python Sovereign V62 kernels to < 1e-9 numerical parity", () => {
    const repoRoot = resolve(__dirname, "../../../..");
    const pyOut = execFileSync(
      PYTHON_BIN,
      [
        "-c",
        [
          "import json",
          "from intelligence.kernels.sovereign_v62_tan_ids_second_opinion_and_drift_firewall import (",
          "  bk558_apply_monotone_logodds_recalibrator,",
          "  bk559_evaluate_asymmetric_second_opinion_gate,",
          "  bk561_compute_psi_and_spherical_stadium_glare_drift,",
          "  bk562_audit_twenty_repo_wave_clean_room_governance,",
          ")",
          "print(json.dumps({",
          "  'cal': bk558_apply_monotone_logodds_recalibrator(1.37, 0.68, -0.22),",
          "  'gate': bk559_evaluate_asymmetric_second_opinion_gate(0.71, 0.34, 0.5, 0.5, True),",
          "  'drift': bk561_compute_psi_and_spherical_stadium_glare_drift([300,250,250,200],[260,240,270,230],0.012,0.005,19.0,250.0,255.0,False),",
          "  'gov': bk562_audit_twenty_repo_wave_clean_room_governance(),",
          "}))",
        ].join("\n"),
      ],
      { cwd: repoRoot, encoding: "utf8" },
    );
    const py = JSON.parse(pyOut.trim());

    const tsCal = applyMonotoneLogoddsRecalibrator(1.37, 0.68, -0.22);
    expect(Math.abs(tsCal.calibratedLogodds - py.cal.calibrated_logodds)).toBeLessThan(1e-9);
    expect(Math.abs(tsCal.trapProb - py.cal.trap_prob)).toBeLessThan(1e-9);
    expect(tsCal.shrunkConfidenceInt).toBe(py.cal.shrunk_confidence_int);

    const tsGate = evaluateAsymmetricSecondOpinionGate(0.71, 0.34, 0.5, 0.5, true);
    expect(tsGate.verdict).toBe(py.gate.verdict);
    expect(tsGate.novelAnomaly).toBe(py.gate.novel_anomaly);

    const tsDrift = computePsiAndSphericalStadiumGlareDrift({
      expectedBinCounts: [300, 250, 250, 200],
      observedBinCounts: [260, 240, 270, 230],
      observedAnomalyRate: 0.012,
      calibratedAnomalyRate: 0.005,
      solarElevationDeg: 19.0,
      solarAzimuthDeg: 250.0,
      stadiumAxisAzimuthDeg: 255.0,
      isIndoorOrClosedRoof: false,
    });
    expect(Math.abs(tsDrift.psi - py.drift.psi)).toBeLessThan(1e-9);
    expect(Math.abs(tsDrift.solarGlareCatchPenaltyIndex - py.drift.solar_glare_catch_penalty_index)).toBeLessThan(1e-9);
    expect(tsDrift.driftStatus).toBe(py.drift.drift_status);

    const tsGov = auditTwentyRepoWaveCleanRoomGovernance();
    expect(tsGov.uniqueReposAudited).toBe(py.gov.unique_repos_audited);
    expect(tsGov.offensiveOrReconQuarantinedCount).toBe(py.gov.offensive_or_recon_quarantined_count);
  });
});
