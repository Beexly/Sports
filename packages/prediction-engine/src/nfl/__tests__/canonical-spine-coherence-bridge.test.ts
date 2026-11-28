import { describe, expect, it } from "vitest";
import {
  evaluateCrossEngineSignalCoherence,
  evaluateRules106To112Guardrails,
  parsePreGameGateReceipt,
} from "../canonical-spine-coherence-bridge.js";

describe("canonical spine coherence bridge + Rules 106-112 TS parity", () => {
  it("enforces Rules 106, 108, 109, 110, 111 vetoes and Rule 112 warning identically to Python engine", () => {
    const blocked = evaluateRules106To112Guardrails({
      market: "PASS_YDS",
      lean: "OVER",
      settlementSeriesRiskVeto: true,
      olStartersOut: 2,
      misleadingStatViolation: true,
      decoyOrQb3TrapVeto: true,
      refereeOrRuleDivergenceFlag: true,
      propEdgeInsideSharpHoldVeto: true,
      rawImpliedOrBlendedSportViolation: true,
      dfsPortfolioOverlapViolation: true,
      singleBookUnshoppedNhlNbaVeto: true,
    });
    expect(blocked.blocked).toBe(true);
    expect(blocked.vetoes).toContain("RULE_108_SETTLEMENT_SOURCE_DEAD_PAYWALLED_OR_MULTISOURCE_VETO");
    expect(blocked.vetoes).toContain("RULE_109_OL_ATTRITION_CLUSTER_PASS_OVER_VETO");
    expect(blocked.vetoes).toContain("RULE_110_MISLEADING_RAW_STAT_WITHOUT_NEUTRAL_LEVERAGE_FILTER_VETO");
    expect(blocked.vetoes).toContain("RULE_111_DECOY_PITCH_COUNT_AND_EMERGENCY_QB3_TRAP_VETO");
    expect(blocked.vetoes).toContain("RULE_113_PINNACLE_PROP_HOLD_409_AND_MAX_RISK_STAKE_VETO");
    expect(blocked.vetoes).toContain("RULE_114_DEVIGGED_FAIR_ATTRIBUTION_AND_PERSPORT_CALIBRATION_VETO");
    expect(blocked.vetoes).toContain("RULE_115_DFS_PORTFOLIO_MAX_OVERLAP_EXCEEDED_VETO");
    expect(blocked.vetoes).toContain("RULE_116_SINGLE_BOOK_UNSHOPPED_NHL_NBA_VETO");
    expect(blocked.warnings).toContain("RULE_112_REFEREE_CREW_AND_HOUSE_RULE_DIVERGENCE_WARNING");

    const spreadConflict = evaluateRules106To112Guardrails({
      market: "SPREAD",
      lean: "AWAY",
      mlOriginAgainstCandidate: true,
    });
    expect(spreadConflict.blocked).toBe(true);
    expect(spreadConflict.vetoes).toEqual(["RULE_106_ML_ORIGIN_CONFLICT_ON_SPREAD_VETO"]);
  });

  it("parses valid 16-invariant receipts and detects cross-engine disagreement", () => {
    const receipt = parsePreGameGateReceipt(
      JSON.stringify({
        passed: true,
        invariants_passed: 16,
        invariants_total: 16,
        gate_receipt_sha256: "a".repeat(64),
      }),
    );
    expect(receipt.valid).toBe(true);
    expect(receipt.passed).toBe(true);
    expect(receipt.invariantsTotal).toBe(16);

    const coh = evaluateCrossEngineSignalCoherence({
      tsSignalProb: 0.61,
      pythonSpineProb: 0.42,
      connectedDossierProb: 0.44,
    });
    expect(coh.crossEngineConflict).toBe(true);
    expect(coh.arbiterStatus).toBe("CROSS_ENGINE_DISAGREEMENT_PASS");
  });
});
