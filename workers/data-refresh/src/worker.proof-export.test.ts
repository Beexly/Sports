import assert from "node:assert/strict";
import { test } from "vitest";
import { exportProofReceipt, type ProofExportReceipt } from "./worker";

const VALID_SHA = "a".repeat(64);

function makeReceipt(overrides: Partial<ProofExportReceipt> = {}): ProofExportReceipt {
  return {
    receiptId: "nfl-2026-w12-car-tb",
    season: 2026,
    week: 12,
    status: "STATUS_FINAL",
    sha256: VALID_SHA,
    payload: { home: "TB", away: "CAR", homeScore: 20, awayScore: 38 },
    ...overrides,
  };
}

test("exportProofReceipt fails closed when R2 binding is missing", async () => {
  const res = await exportProofReceipt({}, makeReceipt());
  assert.equal(res.written, false);
  assert.equal(res.reason, "r2_binding_unconfigured");
});

test("exportProofReceipt rejects non-final and unsealed statuses", async () => {
  const puts: string[] = [];
  const env = {
    PROOF_EXPORTS: {
      async put(key: string) {
        puts.push(key);
      },
    },
  };
  const liveRes = await exportProofReceipt(env, makeReceipt({ status: "STATUS_IN_PROGRESS" }));
  assert.equal(liveRes.written, false);
  assert.equal(liveRes.reason, "non_final_status_rejected");

  const unsealedPre = await exportProofReceipt(
    env,
    makeReceipt({ status: "PRE_KICKOFF_SEAL", preKickoffImmutable: false }),
  );
  assert.equal(unsealedPre.written, false);
  assert.equal(unsealedPre.reason, "non_final_status_rejected");
  assert.equal(puts.length, 0);
});

test("exportProofReceipt writes immutable STATUS_FINAL proof to gse-proof-exports key", async () => {
  const captured: Array<{ key: string; value: string; metadata?: Record<string, string> }> = [];
  const env = {
    PROOF_EXPORTS: {
      async put(key: string, value: string, opts?: { customMetadata?: Record<string, string> }) {
        captured.push({ key, value, metadata: opts?.customMetadata });
      },
    },
  };
  const res = await exportProofReceipt(env, makeReceipt());
  assert.equal(res.written, true);
  assert.equal(res.key, "proofs/2026/week-12/nfl-2026-w12-car-tb.json");
  assert.equal(captured.length, 1);
  assert.equal(captured[0]?.metadata?.status, "STATUS_FINAL");
  assert.equal(captured[0]?.metadata?.sha256, VALID_SHA);
});
