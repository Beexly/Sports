/**
 * Cross-Engine Canonical Spine Coherence Bridge (Engine 3 — TypeScript Storefront / Cron Surface).
 *
 * Keeps Engine 3 (`generate-signal-slate.ts` fair-value signal blend — un-recalibrated per AGENTS.md)
 * strictly aligned with Engine 1 (`build_week12_sunday_sniper_card.py` + `canonical_unified_engine.py`)
 * and Engine 2 (`gse_connected_game_workflow.py`) without altering Signal Slate calibration.
 */

export interface CrossEngineCoherenceInput {
  readonly tsSignalProb: number;
  readonly pythonSpineProb?: number | null;
  readonly connectedDossierProb?: number | null;
  readonly disagreementVetoPp?: number;
}

export interface CrossEngineCoherenceResult {
  readonly schema: "gse.ts_canonical_coherence_bridge.v1";
  readonly tsSignalProb: number;
  readonly pythonSpineProb: number | null;
  readonly connectedDossierProb: number | null;
  readonly maxDisagreementPp: number;
  readonly crossEngineConflict: boolean;
  readonly arbiterStatus:
    | "UNANIMOUS_ALIGNED"
    | "SINGLE_TS_SIGNAL_ONLY"
    | "CROSS_ENGINE_DISAGREEMENT_PASS";
}

export interface PreGameGateSummary {
  readonly valid: boolean;
  readonly passed: boolean;
  readonly invariantsPassed: number;
  readonly invariantsTotal: number;
  readonly gateReceiptSha256: string | null;
}

function clampProb(p: number): number {
  if (!Number.isFinite(p)) return 0.5;
  return Math.min(0.99, Math.max(0.01, p));
}

/**
 * Evaluate directional & probability coherence between Engine 3 (TS Signal Slate)
 * and Engines 1 & 2 (Python Canonical Unified Spine / Connected Workflow).
 */
export function evaluateCrossEngineSignalCoherence(
  input: CrossEngineCoherenceInput,
): CrossEngineCoherenceResult {
  const tsP = clampProb(input.tsSignalProb);
  const pyP =
    typeof input.pythonSpineProb === "number" && Number.isFinite(input.pythonSpineProb)
      ? clampProb(input.pythonSpineProb)
      : null;
  const connP =
    typeof input.connectedDossierProb === "number" && Number.isFinite(input.connectedDossierProb)
      ? clampProb(input.connectedDossierProb)
      : null;
  const threshold =
    typeof input.disagreementVetoPp === "number" && input.disagreementVetoPp > 0
      ? input.disagreementVetoPp
      : 0.08;

  const externals = [pyP, connP].filter((v): v is number => v !== null);
  if (externals.length === 0) {
    return {
      schema: "gse.ts_canonical_coherence_bridge.v1",
      tsSignalProb: Number(tsP.toFixed(6)),
      pythonSpineProb: null,
      connectedDossierProb: null,
      maxDisagreementPp: 0,
      crossEngineConflict: false,
      arbiterStatus: "SINGLE_TS_SIGNAL_ONLY",
    };
  }

  let maxDiff = 0;
  let oppositeSides = false;
  for (const ext of externals) {
    maxDiff = Math.max(maxDiff, Math.abs(tsP - ext));
    if ((tsP - 0.5) * (ext - 0.5) < 0) {
      oppositeSides = true;
    }
  }

  const conflict = oppositeSides && maxDiff >= threshold;
  return {
    schema: "gse.ts_canonical_coherence_bridge.v1",
    tsSignalProb: Number(tsP.toFixed(6)),
    pythonSpineProb: pyP !== null ? Number(pyP.toFixed(6)) : null,
    connectedDossierProb: connP !== null ? Number(connP.toFixed(6)) : null,
    maxDisagreementPp: Number(maxDiff.toFixed(6)),
    crossEngineConflict: conflict,
    arbiterStatus: conflict ? "CROSS_ENGINE_DISAGREEMENT_PASS" : "UNANIMOUS_ALIGNED",
  };
}

export interface Rules106To112GuardrailInput {
  readonly market: string;
  readonly lean: string;
  readonly mlOriginAgainstCandidate?: boolean;
  readonly settlementSeriesRiskVeto?: boolean;
  readonly olStartersOut?: number;
  readonly misleadingStatViolation?: boolean;
  readonly decoyOrQb3TrapVeto?: boolean;
  readonly refereeOrRuleDivergenceFlag?: boolean;
  readonly propEdgeInsideSharpHoldVeto?: boolean;
  readonly rawImpliedOrBlendedSportViolation?: boolean;
  readonly dfsPortfolioOverlapViolation?: boolean;
  readonly singleBookUnshoppedNhlNbaVeto?: boolean;
}

export interface Rules106To112GuardrailResult {
  readonly blocked: boolean;
  readonly vetoes: readonly string[];
  readonly warnings: readonly string[];
}

export function evaluateRules106To112Guardrails(
  input: Rules106To112GuardrailInput,
): Rules106To112GuardrailResult {
  const mkt = String(input.market || "").trim().toUpperCase();
  const lean = String(input.lean || "").trim().toUpperCase();
  const vetoes: string[] = [];
  const warnings: string[] = [];

  if (input.mlOriginAgainstCandidate && ["SPREAD", "ATS", "POINT_SPREAD"].includes(mkt)) {
    vetoes.push("RULE_106_ML_ORIGIN_CONFLICT_ON_SPREAD_VETO");
  }
  if (input.settlementSeriesRiskVeto) {
    vetoes.push("RULE_108_SETTLEMENT_SOURCE_DEAD_PAYWALLED_OR_MULTISOURCE_VETO");
  }
  if (
    Number(input.olStartersOut ?? 0) >= 2 &&
    ["PASS_YDS", "PASS_TD", "PASS_COMP", "LONGEST_COMP", "QB_PASS_YDS", "REC_YDS"].includes(mkt) &&
    lean === "OVER"
  ) {
    vetoes.push("RULE_109_OL_ATTRITION_CLUSTER_PASS_OVER_VETO");
  }
  if (input.misleadingStatViolation) {
    vetoes.push("RULE_110_MISLEADING_RAW_STAT_WITHOUT_NEUTRAL_LEVERAGE_FILTER_VETO");
  }
  if (input.decoyOrQb3TrapVeto) {
    vetoes.push("RULE_111_DECOY_PITCH_COUNT_AND_EMERGENCY_QB3_TRAP_VETO");
  }
  if (input.refereeOrRuleDivergenceFlag) {
    warnings.push("RULE_112_REFEREE_CREW_AND_HOUSE_RULE_DIVERGENCE_WARNING");
  }
  if (input.propEdgeInsideSharpHoldVeto) {
    vetoes.push("RULE_113_PINNACLE_PROP_HOLD_409_AND_MAX_RISK_STAKE_VETO");
  }
  if (input.rawImpliedOrBlendedSportViolation) {
    vetoes.push("RULE_114_DEVIGGED_FAIR_ATTRIBUTION_AND_PERSPORT_CALIBRATION_VETO");
  }
  if (input.dfsPortfolioOverlapViolation) {
    vetoes.push("RULE_115_DFS_PORTFOLIO_MAX_OVERLAP_EXCEEDED_VETO");
  }
  if (input.singleBookUnshoppedNhlNbaVeto) {
    vetoes.push("RULE_116_SINGLE_BOOK_UNSHOPPED_NHL_NBA_VETO");
  }
  return { blocked: vetoes.length > 0, vetoes, warnings };
}

/**
 * Fail-closed parser for `data/audits/pregame_consistency_gate_s*_w*_latest.json`.
 */
export function parsePreGameGateReceipt(rawJson: string): PreGameGateSummary {
  try {
    const parsed = JSON.parse(rawJson) as Record<string, unknown>;
    const passed = parsed.passed === true;
    const invPassed = Number(parsed.invariants_passed ?? 0);
    const invTotal = Number(parsed.invariants_total ?? 0);
    const sha = typeof parsed.gate_receipt_sha256 === "string" ? parsed.gate_receipt_sha256 : null;
    const valid =
      Number.isFinite(invPassed) &&
      Number.isFinite(invTotal) &&
      invTotal >= 12 &&
      sha !== null &&
      sha.length === 64;
    return { valid, passed: valid && passed, invariantsPassed: invPassed, invariantsTotal: invTotal, gateReceiptSha256: sha };
  } catch {
    return { valid: false, passed: false, invariantsPassed: 0, invariantsTotal: 0, gateReceiptSha256: null };
  }
}
