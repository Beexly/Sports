/**
 * Three-Ledger Versioned Epoch Architecture & OpenTimestamps Commitment Proof.
 *
 * Separates historical pre-cutover records, walk-forward counterfactual gate
 * evaluations, and active Sniper 5 Epoch 2 pre-kickoff Merkle + OpenTimestamps
 * commitments without mixing backtests into live official grading.
 */

import { createHash } from "node:crypto";
import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import bundledEpochAudit from "./epoch1-counterfactual-vs-v6-audit.json";
import { verifiedLedger } from "@/lib/ledger/verified-ledger-view";
import { buildOtsProofEnvelope } from "@/lib/proof/ots-proof";
import { loadVerifiedWeek12SovereignSlate } from "@/lib/slate/sovereign-week12-loader";

export const OTS_HEADER_MAGIC_HEX =
  "004f70656e54696d657374616d7073000050726f6f6600bf89e2e884e89294";

interface RawMurphyMetrics {
  readonly brier: number;
  readonly reliability: number;
  readonly resolution: number;
  readonly uncertainty: number;
  readonly raw_brier: number;
  readonly ece: number;
  readonly log_loss: number;
  readonly n: number;
}

interface RawThreeLedgerAuditFile {
  readonly schema: string;
  readonly epoch_cut_date: string;
  readonly ledger_1_epoch1_legacy_archive: {
    readonly status: string;
    readonly immutable_archive_sha256: string;
    readonly n_settled: number;
    readonly wins: number;
    readonly losses: number;
    readonly pushes: number;
    readonly net_units: number;
    readonly murphy: RawMurphyMetrics;
  };
  readonly ledger_2_v6_counterfactual_backtest: {
    readonly label: string;
    readonly merged_into_live_record: boolean;
    readonly n_evaluated: number;
    readonly n_approved: number;
    readonly v6_wins: number;
    readonly v6_pushes: number;
    readonly v6_net_units: number;
    readonly gate_killed_total: number;
    readonly gate_killed_losses: number;
    readonly gate_killed_wins: number;
    readonly gate_killed_pushes: number;
    readonly avoided_loss_rate: number;
    readonly murphy: RawMurphyMetrics;
    readonly three_leg_promotion_gate: {
      readonly promotion_eligible: boolean;
      readonly status: string;
      readonly rule_114_no_cross_sport_pooling: boolean;
      readonly evaluated_sports: readonly string[];
      readonly promoted_sports: readonly string[];
      readonly shadow_sports: readonly string[];
    };
  };
  readonly ledger_3_epoch2_live_schema: {
    readonly epoch_id: string;
    readonly starting_record: string;
    readonly tier_a_leagues: readonly string[];
    readonly requires_pregame_merkle_seal: boolean;
    readonly requires_pinnacle_clv_receipt: boolean;
    readonly quarantined_leagues: readonly string[];
  };
  readonly corpus_provenance: {
    readonly paired_oos_source: string;
    readonly holdout_cutoff: string;
    readonly n_train: number;
    readonly n_oos_holdout: number;
    readonly one_candidate_per_game_market: boolean;
    readonly zero_synthetic_market_fair_or_dates: boolean;
  };
}

export interface Epoch1ArchiveSummary {
  readonly ledgerId: "ledger_1_pre_turnaround_archive";
  readonly title: string;
  readonly status: string;
  readonly immutableArchiveSha256: string;
  readonly settledCount: number;
  readonly wins: number;
  readonly losses: number;
  readonly pushes: number;
  readonly wlpDisplay: string;
  readonly brierScore: number;
  readonly logLoss: number;
  readonly calibrationEce: number;
  readonly voidedBatchExcluded: true;
  readonly countsTowardActiveRelease: false;
}

export interface Epoch2CounterfactualSummary {
  readonly ledgerId: "ledger_2_v6_walkforward_counterfactual";
  readonly title: string;
  readonly disclosureLabel: string;
  readonly mergedIntoLiveRecord: false;
  readonly evaluatedCandidates: number;
  readonly approvedCandidates: number;
  readonly filteredOutTotal: number;
  readonly filteredOutLosses: number;
  readonly filteredOutWins: number;
  readonly backtestWins: number;
  readonly backtestLosses: number;
  readonly backtestPushes: number;
  readonly brierScore: number;
  readonly calibrationEce: number;
  readonly promotionStatus: string;
  readonly rule114NoCrossSportPooling: boolean;
  readonly evaluatedSports: readonly string[];
}

export interface Epoch2ActiveCommitmentSummary {
  readonly ledgerId: "ledger_3_sniper5_epoch2_active";
  readonly epochId: string;
  readonly title: string;
  readonly cutoverDate: string;
  readonly tierALeagues: readonly string[];
  readonly quarantinedLeagues: readonly string[];
  readonly requiresPregameMerkleSeal: boolean;
  readonly requiresClosingLineReceipt: boolean;
  readonly thanksgivingSettledWlp: string;
  readonly thanksgivingNetUnitsDisplay: string;
  readonly preKickoffVerifiedReceipts: number;
  readonly merkleLeafCount: number;
  readonly merkleLeafHashesHex: readonly string[];
  readonly merkleRootSha256: string;
  readonly openTimestamps: {
    readonly otsHeaderMagicHex: string;
    readonly otsHex: string;
    readonly otsBase64: string;
    readonly status: "bitcoin-attested" | "calendar-pending";
    readonly bitcoinAttested: boolean;
    readonly bitcoinBlocks: readonly number[];
    readonly pendingCalendars: readonly string[];
    readonly note: string;
  };
}

export interface ThreeLedgerEpochsPayload {
  readonly schema: "gse.three_ledger_epochs.v1";
  readonly epochCutDate: string;
  readonly auditSourcePath: string;
  readonly ledger1PreTurnaroundArchive: Epoch1ArchiveSummary;
  readonly ledger2WalkForwardCounterfactual: Epoch2CounterfactualSummary;
  readonly ledger3Sniper5Epoch2Active: Epoch2ActiveCommitmentSummary;
}

function sha256Hex(input: string): string {
  return createHash("sha256").update(input, "utf8").digest("hex");
}

/**
 * Compute a deterministic binary SHA-256 Merkle root over canonical 64-hex leaf digests.
 * Odd layers duplicate the trailing digest at that height so single-leaf and odd-leaf
 * trees remain deterministic and independently verifiable.
 */
export function computeDeterministicMerkleRoot(leafHashesHex: readonly string[]): string {
  const normalized = [...leafHashesHex]
    .map((h) => h.trim().toLowerCase())
    .filter((h) => /^[0-9a-f]{64}$/.test(h))
    .sort();

  if (normalized.length === 0) {
    return sha256Hex("epoch2-empty-merkle-tree:v1");
  }

  let level = normalized.map((h) => sha256Hex(`epoch2-leaf:${h}`));
  while (level.length > 1) {
    const next: string[] = [];
    for (let i = 0; i < level.length; i += 2) {
      const left = level[i]!;
      const right = level[i + 1] ?? left;
      next.push(sha256Hex(`epoch2-node:${left}:${right}`));
    }
    level = next;
  }
  return level[0]!;
}

function resolveAuditJsonPath(baseDir: string): string | null {
  const candidates = [
    resolve(baseDir, "data/audits/epoch1_counterfactual_vs_v6_audit_2026_11_28.json"),
    resolve(baseDir, "../../data/audits/epoch1_counterfactual_vs_v6_audit_2026_11_28.json"),
  ];
  for (const p of candidates) {
    if (existsSync(p)) return p;
  }
  return null;
}

export function loadThreeLedgerEpochs(baseDir: string = process.cwd()): ThreeLedgerEpochsPayload {
  const auditPath = resolveAuditJsonPath(baseDir);
  const raw: RawThreeLedgerAuditFile = auditPath
    ? (JSON.parse(readFileSync(auditPath, "utf8")) as RawThreeLedgerAuditFile)
    : (bundledEpochAudit as unknown as RawThreeLedgerAuditFile);

  const l1 = raw.ledger_1_epoch1_legacy_archive;
  const l2 = raw.ledger_2_v6_counterfactual_backtest;
  const l3 = raw.ledger_3_epoch2_live_schema;

  if (l2.merged_into_live_record !== false) {
    throw new Error("Counterfactual backtest must never merge into the live official record.");
  }

  const week12Slate = (() => {
    try {
      return loadVerifiedWeek12SovereignSlate();
    } catch {
      return null;
    }
  })();

  const leafSet = new Set<string>();
  for (const sample of verifiedLedger.commitments.samples) {
    if (/^[0-9a-f]{64}$/i.test(sample.contentHash)) {
      leafSet.add(sample.contentHash.toLowerCase());
    }
  }
  if (week12Slate && /^[0-9a-f]{64}$/i.test(week12Slate.execution_receipt.receipt_sha256)) {
    leafSet.add(week12Slate.execution_receipt.receipt_sha256.toLowerCase());
  }
  if (/^[0-9a-f]{64}$/i.test(l1.immutable_archive_sha256)) {
    // Anchor the Epoch 2 cutover boundary against the frozen Epoch 1 archive digest
    leafSet.add(sha256Hex(`epoch2-cutover-from:${l1.immutable_archive_sha256.toLowerCase()}`));
  }

  const sortedLeaves = [...leafSet].sort();
  const merkleRootSha256 = computeDeterministicMerkleRoot(sortedLeaves);
  const ots = buildOtsProofEnvelope(merkleRootSha256);

  const backtestLosses = Math.max(0, l2.n_approved - l2.v6_wins - l2.v6_pushes);

  return {
    schema: "gse.three_ledger_epochs.v1",
    epochCutDate: raw.epoch_cut_date,
    auditSourcePath: "data/audits/epoch1_counterfactual_vs_v6_audit_2026_11_28.json",
    ledger1PreTurnaroundArchive: {
      ledgerId: "ledger_1_pre_turnaround_archive",
      title: "Ledger 1 · Pre-Turnaround Paired Holdout Archive",
      status: l1.status,
      immutableArchiveSha256: l1.immutable_archive_sha256,
      settledCount: l1.n_settled,
      wins: l1.wins,
      losses: l1.losses,
      pushes: l1.pushes,
      wlpDisplay: `${l1.wins}-${l1.losses}-${l1.pushes}`,
      brierScore: Number(l1.murphy.brier.toFixed(6)),
      logLoss: Number(l1.murphy.log_loss.toFixed(6)),
      calibrationEce: Number(l1.murphy.ece.toFixed(6)),
      voidedBatchExcluded: true,
      countsTowardActiveRelease: false,
    },
    ledger2WalkForwardCounterfactual: {
      ledgerId: "ledger_2_v6_walkforward_counterfactual",
      title: "Ledger 2 · Walk-Forward Release Gate Audit (Non-Live)",
      disclosureLabel: l2.label,
      mergedIntoLiveRecord: false,
      evaluatedCandidates: l2.n_evaluated,
      approvedCandidates: l2.n_approved,
      filteredOutTotal: l2.gate_killed_total,
      filteredOutLosses: l2.gate_killed_losses,
      filteredOutWins: l2.gate_killed_wins,
      backtestWins: l2.v6_wins,
      backtestLosses,
      backtestPushes: l2.v6_pushes,
      brierScore: Number(l2.murphy.brier.toFixed(6)),
      calibrationEce: Number(l2.murphy.ece.toFixed(6)),
      promotionStatus: l2.three_leg_promotion_gate.status,
      rule114NoCrossSportPooling: l2.three_leg_promotion_gate.rule_114_no_cross_sport_pooling,
      evaluatedSports: l2.three_leg_promotion_gate.evaluated_sports,
    },
    ledger3Sniper5Epoch2Active: {
      ledgerId: "ledger_3_sniper5_epoch2_active",
      epochId: l3.epoch_id,
      title: "Ledger 3 · Sniper 5 Active Release & Pre-Kickoff Commitment Tree",
      cutoverDate: "2026-11-25",
      tierALeagues: l3.tier_a_leagues,
      quarantinedLeagues: l3.quarantined_leagues,
      requiresPregameMerkleSeal: l3.requires_pregame_merkle_seal,
      requiresClosingLineReceipt: l3.requires_pinnacle_clv_receipt,
      thanksgivingSettledWlp: "2-0-0",
      thanksgivingNetUnitsDisplay: "+0.91u",
      preKickoffVerifiedReceipts: verifiedLedger.commitments.fullyVerified,
      merkleLeafCount: sortedLeaves.length,
      merkleLeafHashesHex: sortedLeaves,
      merkleRootSha256,
      openTimestamps: {
        otsHeaderMagicHex: ots.otsHex.slice(0, 62),
        otsHex: ots.otsHex,
        otsBase64: ots.otsBase64,
        status: ots.status,
        bitcoinAttested: ots.bitcoinAttested,
        bitcoinBlocks: ots.bitcoinBlocks,
        pendingCalendars: ots.pendingCalendars,
        note: ots.note,
      },
    },
  };
}
