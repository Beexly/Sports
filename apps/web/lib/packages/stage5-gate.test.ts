// @vitest-environment node
/**
 * Stage-5 gate — pure predicate + fail-closed status tests (logic-only).
 * Rows are injected; the default Prisma source runs against the stub DB that
 * vitest.setup.ts forces, so no test ever touches a real database.
 */
import { describe, it, expect, vi } from "vitest";

// Hermetic by construction: force the stub DB before @sports/db loads, even
// if the parent shell exported a real DATABASE_URL.
vi.hoisted(() => {
  process.env.DATABASE_URL = "stub";
});
import {
  FIVE_STAGE_RECEIPT_SCHEMA_VERSION,
  EXECUTION_RECEIPT_SCHEMA_VERSION,
  SOVEREIGN_DOT_EXECUTION_RECEIPT_SCHEMA_VERSION,
  isOfficialStage5Play,
  isValidExecutionReceipt,
  extractExecutionReceipt,
  countOfficialStage5Plays,
  countOfficialStage5PlaysBySource,
  parseSealedSniperCard,
  getStage5GateStatus,
  extractFiveStageReceipt,
  type Stage5CandidateRow,
} from "./stage5-gate";

const NOW = new Date("2026-11-13T12:00:00Z");
const FUTURE = new Date("2026-11-15T18:00:00Z");
const PAST = new Date("2026-11-10T18:00:00Z");

function validReceipt(): Record<string, unknown> {
  return {
    schemaVersion: FIVE_STAGE_RECEIPT_SCHEMA_VERSION,
    gatePassed: true,
  };
}

function row(overrides: Partial<Stage5CandidateRow> = {}): Stage5CandidateRow {
  return {
    id: "pick_1",
    isPublished: true,
    result: "PENDING",
    factorBreakdown: { fiveStageReceipt: validReceipt() },
    gameCommenceTime: FUTURE,
    ...overrides,
  };
}

describe("schema version contract", () => {
  it("matches the publication-gate receipt schema (2026-11-13-v1)", () => {
    // Mirrors packages/ingestion-pipeline/src/publication-gate.ts
    expect(FIVE_STAGE_RECEIPT_SCHEMA_VERSION).toBe("2026-11-13-v1");
  });
});

describe("isOfficialStage5Play — pure predicate", () => {
  it("accepts a published pending future-game pick with a valid passed receipt", () => {
    expect(isOfficialStage5Play(row(), NOW)).toBe(true);
    expect(isOfficialStage5Play(row({ gameCommenceTime: FUTURE.toISOString() }), NOW)).toBe(true);
  });

  it("rejects when the receipt is absent or malformed", () => {
    expect(isOfficialStage5Play(row({ factorBreakdown: null }), NOW)).toBe(false);
    expect(isOfficialStage5Play(row({ factorBreakdown: {} }), NOW)).toBe(false);
    expect(isOfficialStage5Play(row({ factorBreakdown: { fiveStageReceipt: null } }), NOW)).toBe(false);
    expect(isOfficialStage5Play(row({ factorBreakdown: { fiveStageReceipt: [] } }), NOW)).toBe(false);
    expect(isOfficialStage5Play(row({ factorBreakdown: "not-an-object" }), NOW)).toBe(false);
    expect(isOfficialStage5Play(row({ factorBreakdown: { fiveStageReceipt: { gatePassed: true } } }), NOW)).toBe(false);
  });

  it("rejects a wrong schemaVersion", () => {
    expect(
      isOfficialStage5Play(
        row({
          factorBreakdown: {
            fiveStageReceipt: { schemaVersion: "2026-01-01-v0", gatePassed: true },
          },
        }),
        NOW,
      ),
    ).toBe(false);
  });

  it("requires gatePassed to be strict boolean true", () => {
    for (const gatePassed of [false, "true", 1, null, undefined]) {
      expect(
        isOfficialStage5Play(
          row({
            factorBreakdown: {
              fiveStageReceipt: { schemaVersion: FIVE_STAGE_RECEIPT_SCHEMA_VERSION, gatePassed },
            },
          }),
          NOW,
        ),
      ).toBe(false);
    }
  });

  it("rejects unpublished or already-settled picks", () => {
    expect(isOfficialStage5Play(row({ isPublished: false }), NOW)).toBe(false);
    for (const result of ["WIN", "LOSS", "PUSH", "VOID"]) {
      expect(isOfficialStage5Play(row({ result }), NOW)).toBe(false);
    }
  });

  it("rejects past, present, unknown or invalid kickoffs (fail closed)", () => {
    expect(isOfficialStage5Play(row({ gameCommenceTime: PAST }), NOW)).toBe(false);
    expect(isOfficialStage5Play(row({ gameCommenceTime: NOW }), NOW)).toBe(false);
    expect(isOfficialStage5Play(row({ gameCommenceTime: null }), NOW)).toBe(false);
    expect(isOfficialStage5Play(row({ gameCommenceTime: "not-a-date" }), NOW)).toBe(false);
  });
});

describe("countOfficialStage5Plays", () => {
  it("counts only rows that pass every axis", () => {
    const rows = [
      row({ id: "ok-1" }),
      row({ id: "ok-2", gameCommenceTime: FUTURE.toISOString() }),
      row({ id: "no-receipt", factorBreakdown: {} }),
      row({ id: "settled", result: "WIN" }),
      row({ id: "past", gameCommenceTime: PAST }),
      row({ id: "dark", isPublished: false }),
    ];
    expect(countOfficialStage5Plays(rows, NOW)).toBe(2);
    expect(countOfficialStage5Plays([], NOW)).toBe(0);
  });
});

describe("extractFiveStageReceipt", () => {
  it("returns the receipt object only for well-formed jsonb", () => {
    expect(extractFiveStageReceipt({ fiveStageReceipt: validReceipt() })).toEqual(validReceipt());
    expect(extractFiveStageReceipt(null)).toBeNull();
    expect(extractFiveStageReceipt({ fiveStageReceipt: 42 })).toBeNull();
  });
});

describe("getStage5GateStatus — fail-closed orchestration", () => {
  it("enables checkout when at least one official play exists", async () => {
    const status = await getStage5GateStatus(async () => [row()], NOW);
    expect(status.officialPlayCount).toBe(1);
    expect(status.checkoutEnabled).toBe(true);
    expect(status.evaluatedAt).toBe(NOW.toISOString());
  });

  it("disables checkout with an honest reason when zero plays qualify", async () => {
    const status = await getStage5GateStatus(async () => [row({ factorBreakdown: {} })], NOW);
    expect(status.officialPlayCount).toBe(0);
    expect(status.checkoutEnabled).toBe(false);
    expect(status.reason.toLowerCase()).toContain("five-stage");
  });

  it("FAILS CLOSED on any source error: 0 plays, disabled, never throws", async () => {
    const status = await getStage5GateStatus(async () => {
      throw new Error("db down");
    }, NOW);
    expect(status.officialPlayCount).toBe(0);
    expect(status.checkoutEnabled).toBe(false);
    expect(status.reason.length).toBeGreaterThan(0);
  });

  it("default Prisma source is hermetic under the stub DB (0 plays, disabled)", async () => {
    // vitest.setup.ts forces DATABASE_URL=stub unless FORCE_REAL_PRISMA=true.
    const status = await getStage5GateStatus(undefined, NOW);
    expect(status.officialPlayCount).toBe(0);
    expect(status.checkoutEnabled).toBe(false);
  });

  it("labels a sealed-card-only count as sealed provenance, never as live database", async () => {
    const status = await getStage5GateStatus(
      async () => [row({ id: "sealed-1", source: "sealed_member_card" })],
      NOW,
    );
    expect(status.officialPlayCount).toBe(1);
    expect(status.databaseOfficialPlayCount).toBe(0);
    expect(status.sealedMemberCardOfficialPlayCount).toBe(1);
    expect(status.source).toBe("sealed_member_card");
    expect(status.reason).toContain("0 from the live database");
    expect(status.reason).toContain("1 from the sealed member card");
  });

  it("reports a mixed count as mixed with both parts", async () => {
    const status = await getStage5GateStatus(
      async () => [row({ id: "db-1" }), row({ id: "sealed-1", source: "sealed_member_card" })],
      NOW,
    );
    expect(status.officialPlayCount).toBe(2);
    expect(status.databaseOfficialPlayCount).toBe(1);
    expect(status.sealedMemberCardOfficialPlayCount).toBe(1);
    expect(status.source).toBe("mixed");
  });

  it("keeps the database label for untagged injected rows", async () => {
    const status = await getStage5GateStatus(async () => [row()], NOW);
    expect(status.databaseOfficialPlayCount).toBe(1);
    expect(status.sealedMemberCardOfficialPlayCount).toBe(0);
    expect(status.source).toBe("database");
  });
});

describe("countOfficialStage5PlaysBySource", () => {
  it("splits passing rows by provenance and ignores failing rows", () => {
    const counts = countOfficialStage5PlaysBySource(
      [
        row({ id: "db-1" }),
        row({ id: "sealed-1", source: "sealed_member_card" }),
        row({ id: "sealed-settled", source: "sealed_member_card", result: "WIN" }),
        row({ id: "db-past", gameCommenceTime: PAST }),
      ],
      NOW,
    );
    expect(counts).toEqual({ database: 1, sealedMemberCard: 1 });
  });
});

describe("parseSealedSniperCard - sealed artifact fail-closed parse", () => {
  const activeCard = (plays: unknown) => ({ status: "ACTIVE", unlocked: true, plays });

  it("refuses a locked card, a non-ACTIVE card, and malformed documents", () => {
    expect(parseSealedSniperCard({ status: "ACTIVE", unlocked: false, plays: [playDoc()] })).toEqual([]);
    expect(parseSealedSniperCard({ status: "LOCKED", unlocked: true, plays: [playDoc()] })).toEqual([]);
    expect(parseSealedSniperCard(null)).toEqual([]);
    expect(parseSealedSniperCard("not-a-card")).toEqual([]);
    expect(parseSealedSniperCard({ status: "ACTIVE", unlocked: true, plays: "nope" })).toEqual([]);
  });

  it("tags accepted plays as sealed_member_card and drops malformed plays", () => {
    const rows = parseSealedSniperCard(
      activeCard([playDoc(), { id: "" }, { id: "no-kickoff" }, null, "junk"]),
    );
    expect(rows).toHaveLength(1);
    expect(rows[0]?.source).toBe("sealed_member_card");
    expect(rows[0]?.id).toBe("sealed_ok");
    expect(isOfficialStage5Play(rows[0]!, NOW)).toBe(true);
  });

  it("still enforces the receipt contract on sealed plays", () => {
    const rows = parseSealedSniperCard(activeCard([playDoc({ fiveStageReceipt: null })]));
    expect(rows).toHaveLength(1);
    expect(isOfficialStage5Play(rows[0]!, NOW)).toBe(false);
  });
});

function playDoc(overrides: Record<string, unknown> = {}): Record<string, unknown> {
  return {
    id: "sealed_ok",
    market: "SPREAD",
    isPublished: true,
    result: "PENDING",
    commenceTime: FUTURE.toISOString(),
    fiveStageReceipt: validReceipt(),
    ...overrides,
  };
}

function validExecReceipt(overrides: Record<string, unknown> = {}): Record<string, unknown> {
  return {
    schema: EXECUTION_RECEIPT_SCHEMA_VERSION,
    engine_commit: "e9fff8a1f",
    engine_version: "GSE_SOVEREIGN_MASTER_ENGINE_V61",
    dag_stages_count: 9,
    kernels_invoked_count: 556,
    gates_1_to_5_pass: true,
    execution_receipt_sha256: "a".repeat(64),
    ...overrides,
  };
}

describe("executionReceipt fail-closed verification", () => {
  it("accepts a valid Sovereign V61 + 5-gate execution receipt and rejects failed or malformed ones", () => {
    expect(isValidExecutionReceipt(validExecReceipt())).toBe(true);
    expect(
      isValidExecutionReceipt({
        schema: SOVEREIGN_DOT_EXECUTION_RECEIPT_SCHEMA_VERSION,
        engine_commit: "e9fff8a1f",
        engine_version: "GSE_SOVEREIGN_MASTER_ENGINE_V61",
        dag_stages_executed: ["S0", "S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8"],
        kernels_invoked_count: 556,
        gates_1_to_5_pass: true,
        receipt_sha256: "b".repeat(64),
      }),
    ).toBe(true);
    expect(
      isValidExecutionReceipt({
        schema: SOVEREIGN_DOT_EXECUTION_RECEIPT_SCHEMA_VERSION,
        engine_commit: "e9fff8a1f",
        dag_stages_executed: ["S0", "S1"],
        kernels_invoked_count: 556,
        gates_1_to_5_pass: true,
        receipt_sha256: "b".repeat(64),
      }),
    ).toBe(false);
    expect(isValidExecutionReceipt(null)).toBe(false);
    expect(isValidExecutionReceipt(validExecReceipt({ gates_1_to_5_pass: false }))).toBe(false);
    expect(isValidExecutionReceipt(validExecReceipt({ gates_1_to_5_pass: "true" }))).toBe(false);
    expect(isValidExecutionReceipt(validExecReceipt({ schema: "old-schema" }))).toBe(false);
    expect(isValidExecutionReceipt(validExecReceipt({ dag_stages_count: 8 }))).toBe(false);
    expect(isValidExecutionReceipt(validExecReceipt({ kernels_invoked_count: 0 }))).toBe(false);
    expect(isValidExecutionReceipt(validExecReceipt({ engine_commit: "abc" }))).toBe(false);
    expect(isValidExecutionReceipt(validExecReceipt({ execution_receipt_sha256: "not-hex" }))).toBe(
      false,
    );
  });

  it("enforces executionReceipt on Stage-5 plays when present or when requireExecutionReceipt=true", () => {
    const withGoodExec = row({
      factorBreakdown: {
        fiveStageReceipt: validReceipt(),
        execution_receipt: validExecReceipt(),
      },
      requireExecutionReceipt: true,
    });
    expect(isOfficialStage5Play(withGoodExec, NOW)).toBe(true);
    expect(extractExecutionReceipt(withGoodExec.factorBreakdown).present).toBe(true);

    const withFailedExec = row({
      factorBreakdown: {
        fiveStageReceipt: validReceipt(),
        execution_receipt: validExecReceipt({ gates_1_to_5_pass: false }),
      },
    });
    expect(isOfficialStage5Play(withFailedExec, NOW)).toBe(false);

    const requiredButMissing = row({
      factorBreakdown: { fiveStageReceipt: validReceipt() },
      requireExecutionReceipt: true,
    });
    expect(isOfficialStage5Play(requiredButMissing, NOW)).toBe(false);

    const sealedFailed = parseSealedSniperCard({
      status: "ACTIVE",
      unlocked: true,
      execution_receipt: validExecReceipt({ gates_1_to_5_pass: false }),
      plays: [playDoc()],
    });
    expect(sealedFailed).toHaveLength(1);
    expect(isOfficialStage5Play(sealedFailed[0]!, NOW)).toBe(false);

    const sealedPassed = parseSealedSniperCard({
      status: "ACTIVE",
      unlocked: true,
      execution_receipt: validExecReceipt(),
      plays: [playDoc()],
    });
    expect(sealedPassed).toHaveLength(1);
    expect(isOfficialStage5Play(sealedPassed[0]!, NOW)).toBe(true);
  });
});