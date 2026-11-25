/**
 * Fail-Closed Runtime Verifier for the Sovereign 9-Stage DAG + 5-Gate Execution Receipt.
 *
 * Bridges `gse_unified_sovereign_engine.py` (V61, BK-01..BK-556) and
 * `gse_v45_5gate_continuous_verifier.py` directly into `apps/web` (/picks,
 * /board, /, /packages, and /api/engine/connected-workflow).
 *
 * Recomputes the canonical SHA-256 `receipt_sha256` at runtime and fails closed
 * if any of the 9 DAG stages, 5 sovereign gates, Stage-0 inactive exclusions
 * (Josh Jacobs, Micah Parsons, Zaire Franklin), Sinkhorn zero-slot mask, or
 * Chow/ESS abstention bounds (n/ESS <= 12.42, zero 55/100 filler) fail.
 */

import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";

export const CANONICAL_9_STAGE_DAG = [
  "S1_ASOF_LEAK_GUARD_AND_POLARITY",
  "S2_SWITCHING_LDS_QB_AND_GRAPH_LAPLACIAN",
  "S3_MASKED_SINKHORN_AND_COUPLED_RGI_SIMPLEX",
  "S4_UNIVERSE_PHYSICS_CIRCADIAN_BIOMECHANICS",
  "S5_ZERO_BOOKMAKER_FWL_MP_LOWDIN_WHITENING",
  "S6_GBDT45_AND_COUPLED_EQUILIBRIUM_FUSION",
  "S7_RQMC_TO_MIN_KL_KEY_NUMBER_TILTING",
  "S8_HARVEY_HETEROSKEDASTIC_NACI_AND_ESS_ABSTAIN",
  "S9_POSTGAME_MURPHY_HLN_MCS_SUPERMARTINGALE",
] as const;

export interface SovereignExecutionReceipt {
  readonly schema: "gse.sovereign_execution_receipt.v1";
  readonly engine_version: string;
  readonly engine_commit: string;
  readonly season: number;
  readonly week: number;
  readonly primary_matchup: string;
  readonly dag_stages_executed: readonly string[];
  readonly kernels_invoked_count: number;
  readonly equations_verified_count: number;
  readonly gates_1_to_5_pass: boolean;
  readonly gate_verdicts: {
    readonly gate1_clean_room_and_zero_book_guard: boolean;
    readonly gate2_sinkhorn_and_polarity: boolean;
    readonly gate3_topological_9stage_dag: boolean;
    readonly gate4_alphaevolve_19_invariants: boolean;
    readonly gate5_walkforward_mcs_naci_supermartingale: boolean;
  };
  readonly zero_bookmaker_pre_stage5_seal_sha256: string;
  readonly dossier_master_sha256: string;
  readonly sinkhorn_scratched_jacobs_mass: number;
  readonly sinkhorn_l1_residual: number;
  readonly key_number_push_mass_3: number;
  readonly key_number_push_mass_7: number;
  readonly n_aci_conformal_bounds: readonly [number, number];
  readonly barber_spci_status: string;
  readonly dkbt_causal_games_scored: number;
  readonly robust_dfs_status: string;
  readonly n_over_ess_ratio: number;
  readonly ess_max_threshold: number;
  readonly ess_gate_pass: boolean;
  readonly zero_55_filler_enforced: boolean;
  readonly stage0_exclusions_count: number;
  readonly josh_jacobs_excluded: boolean;
  readonly parsons_franklin_active_guarded: boolean;
  readonly generated_at_utc: string;
  readonly receipt_sha256: string;
}

export interface SovereignSlateRow {
  readonly id?: string;
  readonly gameId: string;
  readonly matchup: string;
  readonly category: string;
  readonly selection: string;
  readonly decision: "PUBLISH" | "ABSTAIN" | "PASS";
  readonly publishAllowed: boolean;
  readonly model_p: number;
  readonly market_p: number;
  readonly edge: number;
  readonly model_median: number;
  readonly rationale: string;
  readonly confidence_display: string;
  readonly conviction_score?: number;
  readonly market_line: number;
}

export interface Week12SovereignSealedSlate {
  readonly schema: "gse.week12_sovereign_sealed_slate.v1";
  readonly generated_at: string;
  readonly season: number;
  readonly week: number;
  readonly window_label: string;
  readonly seal_digest: string;
  readonly projection_source_sha256: string;
  readonly execution_receipt: SovereignExecutionReceipt;
  readonly counts: {
    readonly evaluated: number;
    readonly sealed_member_plays: number;
    readonly sealed_plus_money_parlays: number;
    readonly publish_public_unredacted: number;
    readonly documented_passes: number;
  };
  readonly sealed_plays: readonly SovereignSlateRow[];
  readonly documented_passes: readonly SovereignSlateRow[];
}

export class SovereignExecutionReceiptError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "SovereignExecutionReceiptError";
  }
}

function canonicalJson(value: unknown): string {
  if (value === null || typeof value !== "object") {
    return JSON.stringify(value);
  }
  if (Array.isArray(value)) {
    return `[${value.map((item) => canonicalJson(item)).join(",")}]`;
  }
  const obj = value as Record<string, unknown>;
  const keys = Object.keys(obj).sort();
  return `{${keys.map((k) => `${JSON.stringify(k)}:${canonicalJson(obj[k])}`).join(",")}}`;
}

export function verifySovereignExecutionReceipt(
  receipt: SovereignExecutionReceipt,
): boolean {
  if (!receipt || receipt.schema !== "gse.sovereign_execution_receipt.v1") {
    throw new SovereignExecutionReceiptError("Invalid sovereign execution_receipt schema");
  }
  if (receipt.gates_1_to_5_pass !== true) {
    throw new SovereignExecutionReceiptError("Sovereign 5-Gate Verifier did not pass");
  }
  const gv = receipt.gate_verdicts;
  if (
    !gv ||
    gv.gate1_clean_room_and_zero_book_guard !== true ||
    gv.gate2_sinkhorn_and_polarity !== true ||
    gv.gate3_topological_9stage_dag !== true ||
    gv.gate4_alphaevolve_19_invariants !== true ||
    gv.gate5_walkforward_mcs_naci_supermartingale !== true
  ) {
    throw new SovereignExecutionReceiptError("One or more individual G1..G5 verdicts failed");
  }
  if (
    !Array.isArray(receipt.dag_stages_executed) ||
    receipt.dag_stages_executed.length !== CANONICAL_9_STAGE_DAG.length ||
    receipt.dag_stages_executed.some((s, idx) => s !== CANONICAL_9_STAGE_DAG[idx])
  ) {
    throw new SovereignExecutionReceiptError("DAG topological stage mismatch vs CANONICAL_9_STAGE_DAG");
  }
  if (typeof receipt.kernels_invoked_count !== "number" || receipt.kernels_invoked_count < 416) {
    throw new SovereignExecutionReceiptError("Insufficient verified Sovereign kernels invoked");
  }
  if (
    typeof receipt.zero_bookmaker_pre_stage5_seal_sha256 !== "string" ||
    receipt.zero_bookmaker_pre_stage5_seal_sha256.length !== 64
  ) {
    throw new SovereignExecutionReceiptError("Missing Stage 0..4 zero-bookmaker seal SHA-256");
  }
  if (receipt.sinkhorn_scratched_jacobs_mass !== 0 || receipt.sinkhorn_l1_residual > 1e-12) {
    throw new SovereignExecutionReceiptError("Sinkhorn zero-mask or L1 tolerance violated");
  }
  if (
    receipt.ess_gate_pass !== true ||
    typeof receipt.n_over_ess_ratio !== "number" ||
    receipt.n_over_ess_ratio > 12.42
  ) {
    throw new SovereignExecutionReceiptError("Chow/ESS abstention ratio violated (> 12.42)");
  }
  if (
    receipt.josh_jacobs_excluded !== true ||
    receipt.parsons_franklin_active_guarded !== true ||
    receipt.zero_55_filler_enforced !== true
  ) {
    throw new SovereignExecutionReceiptError("Stage-0 exclusion or 55/100 filler guard violated");
  }

  const canonicalLeaf = [
    "sovereign_v1",
    receipt.schema,
    receipt.engine_version,
    receipt.engine_commit,
    String(receipt.season),
    String(receipt.week),
    receipt.primary_matchup,
    receipt.dag_stages_executed.join(","),
    String(receipt.kernels_invoked_count),
    String(receipt.equations_verified_count),
    String(receipt.gates_1_to_5_pass),
    String(gv.gate1_clean_room_and_zero_book_guard),
    String(gv.gate2_sinkhorn_and_polarity),
    String(gv.gate3_topological_9stage_dag),
    String(gv.gate4_alphaevolve_19_invariants),
    String(gv.gate5_walkforward_mcs_naci_supermartingale),
    receipt.zero_bookmaker_pre_stage5_seal_sha256,
    receipt.dossier_master_sha256,
    receipt.n_over_ess_ratio.toFixed(4),
    String(receipt.josh_jacobs_excluded),
    String(receipt.parsons_franklin_active_guarded),
    String(receipt.zero_55_filler_enforced),
  ].join("|");

  const expectedSha = crypto.createHash("sha256").update(canonicalLeaf, "ascii").digest("hex");

  if (expectedSha !== receipt.receipt_sha256) {
    throw new SovereignExecutionReceiptError(
      `Cryptographic receipt_sha256 mismatch: expected ${expectedSha}, got ${receipt.receipt_sha256}`,
    );
  }
  return true;
}

function resolveWeek12SlatePath(): string | null {
  const candidates = [
    path.resolve(process.cwd(), "lib", "slate", "week12-sovereign-sealed-slate.json"),
    path.resolve(process.cwd(), "apps", "web", "lib", "slate", "week12-sovereign-sealed-slate.json"),
    path.resolve(__dirname, "week12-sovereign-sealed-slate.json"),
  ];
  for (const cand of candidates) {
    if (fs.existsSync(cand)) return cand;
  }
  return null;
}

export function loadVerifiedWeek12SovereignSlate(): Week12SovereignSealedSlate | null {
  const filePath = resolveWeek12SlatePath();
  if (!filePath) return null;
  const parsed = JSON.parse(fs.readFileSync(filePath, "utf-8")) as Week12SovereignSealedSlate;
  verifySovereignExecutionReceipt(parsed.execution_receipt);

  for (const row of parsed.sealed_plays) {
    if (row.publishAllowed !== false) {
      throw new SovereignExecutionReceiptError(
        "Paid Sovereign play cannot carry publishAllowed=true on public surface",
      );
    }
    if (typeof row.conviction_score === "number" && row.conviction_score <= 56) {
      throw new SovereignExecutionReceiptError("55/100 filler play blocked by Sovereign gate");
    }
  }
  return parsed;
}
