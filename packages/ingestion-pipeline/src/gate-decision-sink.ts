/**
 * gate-decision-sink.ts — Writer sink for the gate_decisions audit table.
 *
 * Restores the missing writer for `gate_decisions` (unwritten for 94 days since 2026-06-11).
 * Records an immutable audit decision for EVERY fixture evaluated by the engine:
 *  - PUBLISHED: when a pick passed all conviction, edge, and freshness gates.
 *  - GATED: when a fixture was evaluated but withheld (no edge, adverse edge, unconfirmed, in-play, etc.).
 *
 * Consumed by:
 *  - apps/web/lib/board/passes.ts (Pass List / Held board lane)
 *  - apps/web/lib/board/state.ts (loadBoardState)
 *  - apps/web/lib/bot-outbox/load.ts (Twitter / Discord bot outbox)
 */

import { db, Prisma } from "@sports/db";

export type GateReasonCode =
  | "PUBLISHED"
  | "PUBLICATION_GATE_HELD"
  | "PRICES_WORSE_THAN_MARKET"
  | "NO_CONVICTION_EDGE"
  | "INSUFFICIENT_BOOKMAKERS"
  | "UNCONFIRMED_FIXTURE"
  | "FIXTURE_CHECK_UNAVAILABLE"
  | "IN_PLAY"
  | "ODDS_STALE";

export interface GateDecisionInput {
  readonly gameId: string;
  readonly pickId?: string | null;
  readonly status: "PUBLISHED" | "GATED" | "SCORING";
  readonly reasonCode: GateReasonCode | string;
  readonly reason: string;
  readonly confidence?: number | null;
  readonly edgeIndex?: number | null;
  readonly modelVersion: string;
  readonly isBootstrap: boolean;
  readonly evaluatedAt: Date;
  readonly evidenceRefs?: Record<string, unknown> | null;
}

export interface GateDecisionSinkResult {
  readonly attempted: number;
  readonly persisted: number;
  readonly inserted?: number;
  readonly updated?: number;
  readonly error?: string;
}

function toJsonValue(
  refs: Record<string, unknown> | null | undefined,
): Prisma.InputJsonValue | undefined {
  if (!refs) return undefined;
  return JSON.parse(JSON.stringify(refs)) as Prisma.InputJsonValue;
}

/**
 * Persists a batch of gate decisions safely.
 * De-duplicates within the batch (preferring PUBLISHED over GATED for the same gameId)
 * and updates matching latest rows in place to prevent cross-cycle table bloat.
 */
export async function persistGateDecisions(
  decisions: readonly GateDecisionInput[]
): Promise<GateDecisionSinkResult> {
  if (!decisions.length) {
    return { attempted: 0, persisted: 0, inserted: 0, updated: 0 };
  }

  // De-duplicate in memory by gameId; PUBLISHED wins over GATED/SCORING if both appear
  const byGameId = new Map<string, Prisma.GateDecisionCreateManyInput>();

  for (const d of decisions) {
    if (!d.gameId) continue;
    const prev = byGameId.get(d.gameId);
    if (prev && !(prev.status !== "PUBLISHED" && d.status === "PUBLISHED")) {
      continue;
    }
    byGameId.set(d.gameId, {
      gameId: d.gameId,
      pickId: d.pickId ?? null,
      status: d.status,
      reason: d.reason.slice(0, 240),
      reasonCode: d.reasonCode.slice(0, 80),
      confidence: d.confidence != null ? Math.round(d.confidence) : null,
      edgeIndex: d.edgeIndex != null ? Number(d.edgeIndex) : null,
      modelVersion: d.modelVersion,
      isBootstrap: d.isBootstrap,
      evaluatedAt: d.evaluatedAt,
      evidenceRefs: toJsonValue(d.evidenceRefs),
    });
  }

  const deduplicated = Array.from(byGameId.values());
  if (!deduplicated.length) {
    return { attempted: decisions.length, persisted: 0, inserted: 0, updated: 0 };
  }

  try {
    const canLookupAndUpsert =
      typeof db.gateDecision.findMany === "function" &&
      typeof db.gateDecision.update === "function";

    const toInsert: Prisma.GateDecisionCreateManyInput[] = [];
    const toUpdate: { readonly id: string; readonly row: Prisma.GateDecisionCreateManyInput }[] = [];

    if (canLookupAndUpsert) {
      const gameIds = deduplicated.map((row) => row.gameId);
      const existingRows = await db.gateDecision.findMany({
        where: { gameId: { in: gameIds } },
        orderBy: [{ evaluatedAt: "desc" }, { id: "desc" }],
        select: {
          id: true,
          gameId: true,
          pickId: true,
          status: true,
          reasonCode: true,
          reason: true,
          modelVersion: true,
          isBootstrap: true,
        },
      });

      const latestByGameId = new Map<string, (typeof existingRows)[number]>();
      for (const existing of existingRows) {
        if (!latestByGameId.has(existing.gameId)) {
          latestByGameId.set(existing.gameId, existing);
        }
      }

      for (const row of deduplicated) {
        const latest = latestByGameId.get(row.gameId);
        if (
          latest &&
          (latest.pickId ?? null) === (row.pickId ?? null) &&
          latest.status === row.status &&
          latest.reasonCode === row.reasonCode &&
          latest.reason === row.reason &&
          latest.modelVersion === row.modelVersion &&
          latest.isBootstrap === row.isBootstrap
        ) {
          toUpdate.push({ id: latest.id, row });
        } else {
          toInsert.push(row);
        }
      }
    } else {
      toInsert.push(...deduplicated);
    }

    let updatedCount = 0;
    for (const item of toUpdate) {
      await db.gateDecision.update({
        where: { id: item.id },
        data: {
          evaluatedAt: item.row.evaluatedAt,
          confidence: item.row.confidence ?? null,
          edgeIndex: item.row.edgeIndex ?? null,
          ...(item.row.evidenceRefs !== undefined ? { evidenceRefs: item.row.evidenceRefs } : {}),
        },
      });
      updatedCount += 1;
    }

    let insertedCount = 0;
    if (toInsert.length > 0) {
      const result = await db.gateDecision.createMany({
        data: toInsert,
        skipDuplicates: true,
      });
      insertedCount = result.count;
    }

    return {
      attempted: decisions.length,
      persisted: insertedCount + updatedCount,
      inserted: insertedCount,
      updated: updatedCount,
    };
  } catch (err) {
    const message = err instanceof Error ? err.message : String(err);
    console.warn(`[gate-decision-sink] Warning: Failed to persist gate decisions: ${message}`);
    return {
      attempted: decisions.length,
      persisted: 0,
      inserted: 0,
      updated: 0,
      error: message,
    };
  }
}
