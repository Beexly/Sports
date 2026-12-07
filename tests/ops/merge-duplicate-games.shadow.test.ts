import { describe, expect, it } from "vitest";
import {
  repointShadowSignals,
  type ShadowSignalRepointClient,
} from "../../scripts/ops/merge-duplicate-games";

class MockShadowSignalDB implements ShadowSignalRepointClient {
  findManyCount = 0;
  findUniqueCount = 0;
  updateCount = 0;

  rows: Array<{ id: string; gameId: string; modelVersion: string }> = [];

  readonly shadowSignal: ShadowSignalRepointClient["shadowSignal"] & {
    findUnique: () => Promise<never>;
  };

  constructor() {
    this.reset();
    const getRows = () => this.rows;
    const incFindMany = () => {
      this.findManyCount += 1;
    };

    function findMany(args: {
      where: { gameId: string };
      select: { id: true; modelVersion: true };
    }): Promise<Array<{ id: string; modelVersion: string }>>;
    function findMany(args: {
      where: { gameId: string };
      select: { modelVersion: true };
    }): Promise<Array<{ modelVersion: string }>>;
    async function findMany(args: {
      where: { gameId: string };
      select: { id?: boolean; modelVersion?: boolean };
    }): Promise<Array<{ id?: string; modelVersion: string }>> {
      incFindMany();
      const filtered = getRows().filter((r) => r.gameId === args.where.gameId);
      if (args.select.id) {
        return filtered.map((r) => ({ id: r.id, modelVersion: r.modelVersion }));
      }
      return filtered.map((r) => ({ modelVersion: r.modelVersion }));
    }

    this.shadowSignal = {
      findMany,
      findUnique: async () => {
        this.findUniqueCount += 1;
        throw new Error("N+1 findUnique must not be called by batched repointShadowSignals");
      },
      update: async (args: { where: { id: string }; data: { gameId: string } }) => {
        this.updateCount += 1;
        const row = this.rows.find((r) => r.id === args.where.id);
        if (row) row.gameId = args.data.gameId;
        return row;
      },
    };
  }

  reset(): void {
    this.findManyCount = 0;
    this.findUniqueCount = 0;
    this.updateCount = 0;
    this.rows = [
      { id: "1", gameId: "alias-1", modelVersion: "v1" },
      { id: "2", gameId: "alias-1", modelVersion: "v2" }, // collides with canon
      { id: "3", gameId: "alias-1", modelVersion: "v3" },
      { id: "4", gameId: "alias-1", modelVersion: "v3" }, // intra-alias duplicate
      { id: "5", gameId: "canon", modelVersion: "v2" },
    ];
  }
}

describe("repointShadowSignals (batched PR #1264 port)", () => {
  it("detects both canonical and intra-alias duplicates in dryRun without DB writes or findUnique", async () => {
    const db = new MockShadowSignalDB();
    const outcome = await repointShadowSignals(db, "alias-1", "canon", true);

    expect(outcome.table).toBe("shadow_signals");
    expect(outcome.moved).toBe(2);
    expect(outcome.skipped.map((s) => s.id)).toEqual(["2", "4"]);
    expect(db.findManyCount).toBe(2);
    expect(db.findUniqueCount).toBe(0);
    expect(db.updateCount).toBe(0);
    // Dry-run must never mutate underlying gameId values
    expect(db.rows.filter((r) => r.gameId === "alias-1").map((r) => r.id)).toEqual(["1", "2", "3", "4"]);
  });

  it("moves non-colliding rows atomically on execute with identical collision set", async () => {
    const db = new MockShadowSignalDB();
    const outcome = await repointShadowSignals(db, "alias-1", "canon", false);

    expect(outcome.table).toBe("shadow_signals");
    expect(outcome.moved).toBe(2);
    expect(outcome.skipped.map((s) => s.id)).toEqual(["2", "4"]);
    expect(db.findManyCount).toBe(2);
    expect(db.findUniqueCount).toBe(0);
    expect(db.updateCount).toBe(2);
    expect(db.rows.filter((r) => r.gameId === "canon").map((r) => r.id).sort()).toEqual(["1", "3", "5"]);
    expect(db.rows.filter((r) => r.gameId === "alias-1").map((r) => r.id)).toEqual(["2", "4"]);
  });
});
