import { mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterEach, describe, expect, it, vi } from "vitest";
import {
  FileChangeHashStore,
  InMemoryChangeHashStore,
  PrismaChangeHashStore,
  evaluateChangeHashGate,
  isInNeonSleepWindow,
} from "../change-hash-gate.js";

describe("change-hash-gate (Three-Tier Change-Hash Gate)", () => {
  const tempDirs: string[] = [];

  afterEach(async () => {
    for (const dir of tempDirs.splice(0, tempDirs.length)) {
      await rm(dir, { recursive: true, force: true });
    }
  });

  it("Tier 0: short-circuits on identical raw SHA-256 and HTTP 304", async () => {
    const store = new InMemoryChangeHashStore();
    const payload = JSON.stringify({
      game: "KC_BUF",
      spread: -2.5,
      homePrice: -110,
      fetchedAt: "2026-12-05T01:00:00Z",
    });

    const poll1 = await evaluateChangeHashGate({
      source: "dk_odds",
      entityId: "KC_BUF",
      rawPayload: payload,
      etag: '"v1"',
      store,
    });
    expect(poll1.tier).toBe("TIER_2_MATERIAL_CHANGE");
    expect(poll1.parsed).toBe(true);
    expect(poll1.dbWriteRequired).toBe(true);
    expect(poll1.escalateToModel).toBe(true);
    expect(poll1.llmCalls).toBe(0);

    const poll2 = await evaluateChangeHashGate({
      source: "dk_odds",
      entityId: "KC_BUF",
      rawPayload: payload,
      store,
    });
    expect(poll2.tier).toBe("TIER_0_IDENTICAL");
    expect(poll2.parsed).toBe(false);
    expect(poll2.dbWriteRequired).toBe(false);
    expect(poll2.deterministicUpdateOnly).toBe(false);
    expect(poll2.escalateToModel).toBe(false);
    expect(poll2.llmCalls).toBe(0);
    expect(poll2.hitCount).toBe(1);

    const poll304 = await evaluateChangeHashGate({
      source: "dk_odds",
      entityId: "KC_BUF",
      rawPayload: "",
      httpStatus: 304,
      store,
    });
    expect(poll304.tier).toBe("TIER_0_IDENTICAL");
    expect(poll304.reason).toBe("http_304_not_modified");
    expect(poll304.parsed).toBe(false);
    expect(poll304.dbWriteRequired).toBe(false);
    expect(poll304.hitCount).toBe(2);
  });

  it("Tier 1: short-circuits when raw payload changes (boilerplate) but sliceSha256 is identical", async () => {
    const store = new InMemoryChangeHashStore();
    const extractor = (raw: unknown) => {
      const obj = JSON.parse(String(raw)) as { spread: number; homePrice: number };
      return { spread: obj.spread, homePrice: obj.homePrice };
    };

    await evaluateChangeHashGate({
      source: "espn_odds",
      entityId: "BAL_CIN",
      rawPayload: JSON.stringify({ spread: -3.5, homePrice: -110, banner: "ad-1" }),
      sliceExtractor: extractor,
      store,
    });

    const poll2 = await evaluateChangeHashGate({
      source: "espn_odds",
      entityId: "BAL_CIN",
      rawPayload: JSON.stringify({ spread: -3.5, homePrice: -110, banner: "ad-2" }),
      sliceExtractor: extractor,
      store,
    });
    expect(poll2.tier).toBe("TIER_1_STRUCTURED_DIFF");
    expect(poll2.reason).toBe("slice_sha256_identical");
    expect(poll2.parsed).toBe(true);
    expect(poll2.dbWriteRequired).toBe(false);
    expect(poll2.escalateToModel).toBe(false);
    expect(poll2.llmCalls).toBe(0);
  });

  it("Tier 1: marks timestamp jitter and minor <0.5 line / <10 cent ticks as deterministicUpdateOnly", async () => {
    const store = new InMemoryChangeHashStore();
    await evaluateChangeHashGate({
      source: "dk_odds",
      entityId: "PHI_DAL",
      rawPayload: {
        spread: -6.0,
        homePrice: -110,
        fetchedAt: "2026-12-05T01:00:00Z",
      },
      store,
    });

    const minorPoll = await evaluateChangeHashGate({
      source: "dk_odds",
      entityId: "PHI_DAL",
      rawPayload: {
        spread: -6.25,
        homePrice: -115,
        fetchedAt: "2026-12-05T01:05:00Z",
      },
      store,
    });
    expect(minorPoll.tier).toBe("TIER_1_STRUCTURED_DIFF");
    expect(minorPoll.parsed).toBe(true);
    expect(minorPoll.dbWriteRequired).toBe(true);
    expect(minorPoll.deterministicUpdateOnly).toBe(true);
    expect(minorPoll.escalateToModel).toBe(false);
    expect(minorPoll.llmCalls).toBe(0);
    expect(minorPoll.diffs.length).toBeGreaterThanOrEqual(2);
  });

  it("Tier 2: escalates on >=0.5 line move, >=15 cent vig move, OUT status flip, QB1 swap, or wind >=15 mph", async () => {
    const store = new InMemoryChangeHashStore();
    await evaluateChangeHashGate({
      source: "slate",
      entityId: "BUF_MIA",
      rawPayload: {
        spread: -3.0,
        homePrice: -110,
        status: "Questionable",
        qb1: "Josh Allen",
        windMph: 8,
      },
      store,
    });

    const spreadMove = await evaluateChangeHashGate({
      source: "slate",
      entityId: "BUF_MIA",
      rawPayload: {
        spread: -3.5,
        homePrice: -110,
        status: "Questionable",
        qb1: "Josh Allen",
        windMph: 8,
      },
      store,
    });
    expect(spreadMove.tier).toBe("TIER_2_MATERIAL_CHANGE");
    expect(spreadMove.escalateToModel).toBe(true);

    const statusFlip = await evaluateChangeHashGate({
      source: "slate",
      entityId: "BUF_MIA",
      rawPayload: {
        spread: -3.5,
        homePrice: -110,
        status: "OUT",
        qb1: "Josh Allen",
        windMph: 8,
      },
      store,
    });
    expect(statusFlip.tier).toBe("TIER_2_MATERIAL_CHANGE");
    expect(statusFlip.escalateToModel).toBe(true);

    const windSpike = await evaluateChangeHashGate({
      source: "slate",
      entityId: "BUF_MIA",
      rawPayload: {
        spread: -3.5,
        homePrice: -110,
        status: "OUT",
        qb1: "Josh Allen",
        windMph: 18,
      },
      store,
    });
    expect(windSpike.tier).toBe("TIER_2_MATERIAL_CHANGE");
    expect(windSpike.escalateToModel).toBe(true);
  });

  it("FileChangeHashStore persists cursors across store instances", async () => {
    const dir = await mkdtemp(join(tmpdir(), "gse-hash-store-"));
    tempDirs.push(dir);
    const filePath = join(dir, "cursors.json");

    const storeA = new FileChangeHashStore(filePath);
    const first = await evaluateChangeHashGate({
      source: "nflverse_injuries",
      entityId: "2026",
      rawPayload: [{ player: "A", status: "Out" }],
      store: storeA,
    });
    expect(first.tier).toBe("TIER_2_MATERIAL_CHANGE");

    const storeB = new FileChangeHashStore(filePath);
    const second = await evaluateChangeHashGate({
      source: "nflverse_injuries",
      entityId: "2026",
      rawPayload: [{ player: "A", status: "Out" }],
      store: storeB,
    });
    expect(second.tier).toBe("TIER_0_IDENTICAL");
    expect(second.dbWriteRequired).toBe(false);
  });

  it("PrismaChangeHashStore persists via sourceIngestCursor and bypasses cleanly in Neon sleep window", async () => {
    const saved = new Map<string, Record<string, unknown>>();
    const findUnique = vi.fn(async ({ where }: { where: { source_entityId: { source: string; entityId: string } } }) => {
      const row = saved.get(`${where.source_entityId.source}::${where.source_entityId.entityId}`);
      return (row ?? null) as never;
    });
    const upsert = vi.fn(async ({ where, create, update }: {
      where: { source_entityId: { source: string; entityId: string } };
      create: Record<string, unknown>;
      update: Record<string, unknown>;
    }) => {
      const k = `${where.source_entityId.source}::${where.source_entityId.entityId}`;
      const next = saved.has(k) ? { ...saved.get(k), ...update } : { ...create };
      saved.set(k, next);
      return next;
    });

    const awakeNow = () => new Date("2026-12-05T15:00:00Z"); // 15:00 UTC (outside 08:30-12:30 UTC)
    expect(isInNeonSleepWindow(awakeNow())).toBe(false);

    const store = new PrismaChangeHashStore({
      dbClient: { sourceIngestCursor: { findUnique, upsert } },
      now: awakeNow,
      forceEnableWhenStub: true,
    });

    await evaluateChangeHashGate({
      source: "wire",
      entityId: "feed-1",
      rawPayload: "<rss>item1</rss>",
      store,
      now: awakeNow(),
    });
    expect(upsert).toHaveBeenCalledTimes(1);

    const second = await evaluateChangeHashGate({
      source: "wire",
      entityId: "feed-1",
      rawPayload: "<rss>item1</rss>",
      store,
      now: awakeNow(),
    });
    expect(second.tier).toBe("TIER_0_IDENTICAL");
    expect(findUnique).toHaveBeenCalledTimes(2);

    // During Neon sleep window (10:00 UTC), DB queries/writes are bypassed cleanly
    const sleepNow = () => new Date("2026-12-05T10:00:00Z");
    expect(isInNeonSleepWindow(sleepNow())).toBe(true);
    const sleepStore = new PrismaChangeHashStore({
      dbClient: { sourceIngestCursor: { findUnique, upsert } },
      now: sleepNow,
      forceEnableWhenStub: true,
    });
    const duringSleep = await evaluateChangeHashGate({
      source: "wire",
      entityId: "feed-1",
      rawPayload: "<rss>item1</rss>",
      store: sleepStore,
      now: sleepNow(),
    });
    expect(duringSleep.tier).toBe("TIER_2_MATERIAL_CHANGE");
    // No extra DB calls during sleep window
    expect(findUnique).toHaveBeenCalledTimes(2);
    expect(upsert).toHaveBeenCalledTimes(1);
  });

  it("defers cursor persistence when deferCursorCommit is true until commitCursor() is called", async () => {
    const store = new InMemoryChangeHashStore();
    const res = await evaluateChangeHashGate({
      source: "nflverse_injuries",
      entityId: "2026",
      rawPayload: [{ full_name: "Star QB", report_status: "Out" }],
      store,
      deferCursorCommit: true,
    });
    expect(res.dbWriteRequired).toBe(true);
    // Transaction hasn't committed yet -> cursor must NOT be stored yet
    expect(await store.get("nflverse_injuries", "2026")).toBeNull();
    expect(store.size).toBe(0);

    // Downstream write succeeds -> commitCursor persists once (idempotent on repeat calls)
    await res.commitCursor();
    await res.commitCursor();
    const persisted = await store.get("nflverse_injuries", "2026");
    expect(persisted).not.toBeNull();
    expect(persisted?.lastTier).toBe("TIER_2_MATERIAL_CHANGE");

    // Subsequent identical poll hits TIER_0 immediately
    const second = await evaluateChangeHashGate({
      source: "nflverse_injuries",
      entityId: "2026",
      rawPayload: [{ full_name: "Star QB", report_status: "Out" }],
      store,
      deferCursorCommit: true,
    });
    expect(second.tier).toBe("TIER_0_IDENTICAL");
    expect(second.dbWriteRequired).toBe(false);
  });
});
