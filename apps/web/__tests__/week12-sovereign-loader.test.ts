import { describe, expect, it } from "vitest";
import { createHash } from "node:crypto";
import {
  CANONICAL_9_STAGE_DAG,
  SovereignExecutionReceiptError,
  loadVerifiedWeek12SovereignSlate,
  verifySovereignExecutionReceipt,
  type SovereignExecutionReceipt,
} from "@/lib/slate/sovereign-week12-loader";
import bundledSlate from "@/lib/slate/week12-sovereign-sealed-slate.json";

/**
 * The Week-12 Sovereign sealed-slate loader is a fail-closed runtime gate on a
 * PUBLIC surface (/picks, /packages, /board, /). If it ever returns a slate
 * whose receipt does not cryptographically reconcile, or leaks a
 * publishAllowed / 55-100 filler play, a visitor sees an unverified board.
 * These tests pin the happy path AND every fail-closed branch, using a clone of
 * the bundled receipt so a future edit to the real artifact cannot silently
 * weaken the guard.
 */

function realReceipt(): SovereignExecutionReceipt {
  return structuredClone(
    (bundledSlate as unknown as { execution_receipt: SovereignExecutionReceipt })
      .execution_receipt,
  );
}

/** Mirror of the loader's canonical leaf so tamper tests can re-seal a mutation. */
function reseal(receipt: SovereignExecutionReceipt): string {
  const gv = receipt.gate_verdicts;
  return createHash("sha256")
    .update(
      [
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
      ].join("|"),
      "ascii",
    )
    .digest("hex");
}

describe("loadVerifiedWeek12SovereignSlate — happy path", () => {
  it("returns the sealed Week-12 slate", () => {
    const slate = loadVerifiedWeek12SovereignSlate();
    expect(slate).not.toBeNull();
    expect(slate!.week).toBe(12);
    expect(slate!.season).toBe(2026);
    expect(slate!.counts.sealed_member_plays).toBeGreaterThan(0);
    expect(slate!.counts.publish_public_unredacted).toBe(0);
  });

  it("carries a receipt whose sha256 reconciles with its own fields", () => {
    const slate = loadVerifiedWeek12SovereignSlate()!;
    expect(slate.execution_receipt.receipt_sha256).toBe(reseal(slate.execution_receipt));
  });

  it("never exposes a sealed play as publishable or as 55/100 filler", () => {
    const slate = loadVerifiedWeek12SovereignSlate()!;
    for (const row of slate.sealed_plays) {
      expect(row.publishAllowed).toBe(false);
      if (typeof row.conviction_score === "number") {
        expect(row.conviction_score).toBeGreaterThan(56);
      }
    }
  });
});

describe("verifySovereignExecutionReceipt — fail-closed branches", () => {
  it("passes the untouched bundled receipt", () => {
    expect(verifySovereignExecutionReceipt(realReceipt())).toBe(true);
  });

  it("throws when a non-canonical DAG stage is substituted (resealed, so only topology can fail)", () => {
    const r = realReceipt();
    r.dag_stages_executed = [...CANONICAL_9_STAGE_DAG] as unknown as string[];
    r.dag_stages_executed[3] = "S4_TAMPERED_STAGE";
    r.receipt_sha256 = reseal(r);
    expect(() => verifySovereignExecutionReceipt(r)).toThrow(SovereignExecutionReceiptError);
  });

  it("throws when gates_1_to_5_pass is flipped off", () => {
    const r = realReceipt();
    r.gates_1_to_5_pass = false;
    r.receipt_sha256 = reseal(r);
    expect(() => verifySovereignExecutionReceipt(r)).toThrow(/5-Gate Verifier did not pass/);
  });

  it("throws when a single G1..G5 verdict is flipped off", () => {
    const r = realReceipt();
    r.gate_verdicts = { ...r.gate_verdicts, gate3_topological_9stage_dag: false };
    r.receipt_sha256 = reseal(r);
    expect(() => verifySovereignExecutionReceipt(r)).toThrow(/individual G1..G5/);
  });

  it("throws when the receipt schema is wrong", () => {
    const r = realReceipt();
    r.schema = "gse.not_the_sovereign_receipt.v0" as never;
    expect(() => verifySovereignExecutionReceipt(r)).toThrow(/schema/);
  });

  it("throws when the Sinkhorn Jacobs zero-mask is non-zero", () => {
    const r = realReceipt();
    r.sinkhorn_scratched_jacobs_mass = 0.01;
    r.receipt_sha256 = reseal(r);
    expect(() => verifySovereignExecutionReceipt(r)).toThrow(/Sinkhorn/);
  });

  it("throws when the Stage-0 exclusion guard is disabled", () => {
    const r = realReceipt();
    r.josh_jacobs_excluded = false;
    r.receipt_sha256 = reseal(r);
    expect(() => verifySovereignExecutionReceipt(r)).toThrow(/Stage-0 exclusion/);
  });

  it("throws on a field mutation that leaves receipt_sha256 stale (crypto mismatch)", () => {
    const r = realReceipt();
    r.n_over_ess_ratio = r.n_over_ess_ratio + 0.5; // not resealed
    expect(() => verifySovereignExecutionReceipt(r)).toThrow(/receipt_sha256 mismatch/);
  });
});
