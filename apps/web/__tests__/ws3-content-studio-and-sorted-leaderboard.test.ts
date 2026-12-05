import { afterEach, describe, expect, it, vi } from "vitest";

vi.hoisted(() => {
  if (process.env.FORCE_REAL_PRISMA !== "true") {
    process.env.DATABASE_URL = "stub";
  }
});

vi.mock("@/lib/pricing/tier-access", () => ({
  getViewerEntitlements: vi.fn(async () => ({
    canSeePremiumPicks: false,
    canUseFantasyFull: false,
  })),
}));

import { scanStudioContent } from "@/lib/studio/build-assets";
import { LIVE_SLATE_COACH_WRITEUPS } from "@/lib/writeups/coach-writeup-engine";
import {
  fromCoachGameWriteup,
  fromMatchupHubItem,
  loadMatchupHubSnapshot,
  runBrandLockedContentStudio,
} from "@/lib/content-studio/pipeline";
import {
  LEADERBOARD_BOARD_TTL_SECONDS,
  buildLeaderboardKeys,
  createSortedSetLeaderboardCache,
  type LeaderboardSortedEntryDelegate,
  type RedisClientLike,
  type RedisPipelineLike,
} from "@/lib/cache/sorted-set-leaderboard";
import { GET as getLeaderboardRoute } from "@/app/api/leaderboards/[board]/route";

afterEach(() => {
  vi.restoreAllMocks();
});

describe("WS3: Hardened scanStudioContent", () => {
  it("rejects ASCII double-dash, em/en-dashes, raw 64-hex hashes, and AI fluff while accepting clean copy", () => {
    expect(
      scanStudioContent("NEWSLETTER_BLOCK", "Clean game preview. Source: Game Intelligence Room.")
        .status,
    ).toBe("green");

    const dd = scanStudioContent("X_THREAD", "Chiefs at Rams -- watch the front seven.");
    expect(dd.status).toBe("red");
    expect(dd.flags.map((f) => f.id)).toContain("STUDIO-DOUBLE-DASH");

    const em = scanStudioContent("X_THREAD", "Chiefs at Rams \u2014 watch the front seven.");
    expect(em.status).toBe("red");
    expect(em.flags.map((f) => f.id)).toContain("STUDIO-EM-EN-DASH");

    const hex = scanStudioContent(
      "NEWSLETTER_BLOCK",
      "Digest 7c4fc44d18db0bc85761c6e703d23d4d063c433a8e809939a467c1d3d26671e2 leaked.",
    );
    expect(hex.status).toBe("red");
    expect(hex.flags.map((f) => f.id)).toContain("STUDIO-RAW-HEX-HASH");

    const fluff = scanStudioContent(
      "X_THREAD",
      "Let us delve into this game-changer matchup.",
    );
    expect(fluff.status).toBe("red");
    expect(fluff.flags.map((f) => f.id)).toContain("STUDIO-AI-FLUFF");
  });
});

describe("WS3: Brand-Locked Content Studio pipeline", () => {
  it("produces STAGED_VERIFIED dark-mode FIELD output from a real CoachGameWriteup with hashes isolated to backendTelemetry", async () => {
    const writeup = LIVE_SLATE_COACH_WRITEUPS[0]!;
    const cardInput = fromCoachGameWriteup(writeup);
    const result = await runBrandLockedContentStudio(cardInput);

    expect(result.draftOnly).toBe(true);
    expect(result.autoPostEnabled).toBe(false);
    expect(result.stageStatus).toBe("STAGED_VERIFIED");
    expect(result.gateReport.ok).toBe(true);

    expect(result.visualSpec).toMatchObject({
      canvasBg: "#08090C",
      panelBg: "#12141A",
      elevatedBg: "#191C23",
      hairlineBorder: "#23262E",
      textPrimary: "#EDE8E0",
      textSecondary: "#C4BFB6",
      accentEmber: "#FF4D2E",
      verifyMint: "#5FD9A3",
      fontDisplay: "Syne",
      fontBody: "Geist",
      tabularNums: true,
      layoutDensity: "terminal_editorial_compact",
      allowGoldCasinoAccents: false,
    });

    expect(result.narrative.plainEnglishOnly).toBe(true);
    expect(result.narrative.doubleDashFree).toBe(true);
    expect(result.narrative.hexHashFree).toBe(true);

    const publicJson = JSON.stringify({
      narrative: result.narrative,
      visualSpec: result.visualSpec,
    });
    expect(publicJson).not.toContain("--");
    expect(publicJson).not.toMatch(/[\u2014\u2013]/);
    expect(publicJson).not.toMatch(/\b[a-f0-9]{64}\b/i);

    expect(result.backendTelemetry.sealedBaselineSha256).toMatch(/^[a-f0-9]{64}$/);
    expect(result.backendTelemetry.sourceReceiptSha256).toMatch(/^[a-f0-9]{64}$/);
    expect(result.backendTelemetry.inputDigestSha256).toMatch(/^[a-f0-9]{64}$/);
  });

  it("produces STAGED_VERIFIED output from real MatchupHubSnapshot without leaking starterFingerprintSha256", async () => {
    const snapshot = loadMatchupHubSnapshot();
    const game = snapshot.games[0]!;
    const cardInput = fromMatchupHubItem(game);
    const result = await runBrandLockedContentStudio(cardInput);

    expect(result.stageStatus).toBe("STAGED_VERIFIED");
    expect(result.backendTelemetry.sealedBaselineSha256).toBe(game.starterFingerprintSha256);

    const publicJson = JSON.stringify({
      narrative: result.narrative,
      visualSpec: result.visualSpec,
    });
    expect(publicJson).not.toContain(game.starterFingerprintSha256);
    expect(publicJson).not.toMatch(/\b[a-f0-9]{64}\b/i);
  });

  it("fails closed to BLOCKED_BY_SCORER on injected double-dash, AI fluff, or raw 64-hex hash", async () => {
    const base = fromCoachGameWriteup(LIVE_SLATE_COACH_WRITEUPS[0]!);

    const blockedDoubleDash = await runBrandLockedContentStudio({
      ...base,
      overrideThesis: `${base.thesisFacts[0] ?? "Houston coverage hold"} -- strong trench spot.`,
    });
    expect(blockedDoubleDash.stageStatus).toBe("BLOCKED_BY_SCORER");
    expect(blockedDoubleDash.narrative.doubleDashFree).toBe(false);

    const blockedFluff = await runBrandLockedContentStudio({
      ...base,
      overrideSocialDraft: "It is important to note this game changer on Sunday.",
    });
    expect(blockedFluff.stageStatus).toBe("BLOCKED_BY_SCORER");
    expect(blockedFluff.gateReport.studioFlags).toContain("studio.social:STUDIO-AI-FLUFF");

    const blockedHash = await runBrandLockedContentStudio({
      ...base,
      overrideThesis:
        "Receipt 7c4fc44d18db0bc85761c6e703d23d4d063c433a8e809939a467c1d3d26671e2 leaked.",
    });
    expect(blockedHash.stageStatus).toBe("BLOCKED_BY_SCORER");
    expect(blockedHash.narrative.hexHashFree).toBe(false);
  });
});

describe("WS3: SortedSetLeaderboardCache", () => {
  it("builds compact ZSET and HASH keys with per-board TTLs", () => {
    const keys = buildLeaderboardKeys({ board: "ev", sport: "nfl", scope: "live" });
    expect(keys.zsetKey).toBe("gse:z:ev:NFL:live");
    expect(keys.hashKey).toBe("gse:h:ev:NFL:live");
    expect(LEADERBOARD_BOARD_TTL_SECONDS).toEqual({
      ev: 60,
      props: 180,
      dfs: 300,
      trends: 300,
    });
  });

  it("supports L1 memory fallback with descending rank ordering and TTL expiration", async () => {
    let nowMs = Date.parse("2026-12-05T18:00:00Z");
    const cache = createSortedSetLeaderboardCache({
      disablePostgres: true,
      redisUrl: null,
      now: () => new Date(nowMs),
    });

    const upsertRes = await cache.upsert({
      board: "ev",
      sport: "NFL",
      scope: "live",
      entries: [
        { memberId: "p1", score: 4.2, payload: { name: "Alpha" } },
        { memberId: "p2", score: 8.9, payload: { name: "Beta" } },
        { memberId: "p3", score: 6.1, payload: { name: "Gamma" } },
      ],
    });
    expect(upsertRes.backend).toBe("memory");
    expect(upsertRes.count).toBe(3);

    const top2 = await cache.queryTop<{ name: string }>({
      board: "ev",
      sport: "NFL",
      scope: "live",
      limit: 2,
    });
    expect(top2.hit).toBe(true);
    expect(top2.backend).toBe("memory");
    expect(top2.entries.map((e) => e.memberId)).toEqual(["p2", "p3"]);

    nowMs += 65_000;
    const expired = await cache.queryTop({ board: "ev", sport: "NFL", scope: "live", limit: 2 });
    expect(expired.hit).toBe(false);
    expect(expired.entries).toEqual([]);
    await cache.close();
  });

  it("executes atomic Redis/Valkey pipeline on upsert and ZREVRANGE + HMGET on queryTop", async () => {
    const storeZ = new Map<string, Array<{ memberId: string; score: number }>>();
    const storeH = new Map<string, Map<string, string>>();
    const ops: string[] = [];

    const mockPipeline: RedisPipelineLike = {
      del(...keys: string[]) {
        ops.push(`del:${keys.join(",")}`);
        for (const k of keys) {
          storeZ.delete(k);
          storeH.delete(k);
        }
        return mockPipeline;
      },
      zadd(key: string, ...args: Array<string | number>) {
        ops.push(`zadd:${key}`);
        const rows: Array<{ memberId: string; score: number }> = [];
        for (let i = 0; i + 1 < args.length; i += 2) {
          rows.push({ score: Number(args[i]), memberId: String(args[i + 1]) });
        }
        rows.sort((a, b) => b.score - a.score);
        storeZ.set(key, rows);
        return mockPipeline;
      },
      hset(key: string, ...args: Array<string | number>) {
        ops.push(`hset:${key}`);
        const h = new Map<string, string>();
        for (let i = 0; i + 1 < args.length; i += 2) {
          h.set(String(args[i]), String(args[i + 1]));
        }
        storeH.set(key, h);
        return mockPipeline;
      },
      expire(key: string, seconds: number) {
        ops.push(`expire:${key}:${seconds}`);
        return mockPipeline;
      },
      async exec() {
        return [[null, "OK"]];
      },
    };

    const mockRedis: RedisClientLike = {
      pipeline: () => mockPipeline,
      async zrevrange(key: string, start: number, stop: number) {
        const rows = (storeZ.get(key) ?? []).slice(start, stop + 1);
        const flat: string[] = [];
        for (const r of rows) {
          flat.push(r.memberId, String(r.score));
        }
        return flat;
      },
      async hmget(key: string, ...fields: string[]) {
        const h = storeH.get(key) ?? new Map<string, string>();
        return fields.map((f) => h.get(f) ?? null);
      },
    };

    const cache = createSortedSetLeaderboardCache({
      redisClient: mockRedis,
      disablePostgres: true,
    });

    const upsertRes = await cache.upsert({
      board: "props",
      sport: "NBA",
      scope: "2026-12-05",
      entries: [
        { memberId: "nba-1", score: 1742.5, payload: { player: "Player A" } },
        { memberId: "nba-2", score: 1810.2, payload: { player: "Player B" } },
      ],
    });
    expect(upsertRes.backend).toBe("valkey");
    expect(ops).toContain("del:gse:z:props:NBA:2026-12-05,gse:h:props:NBA:2026-12-05");
    expect(ops).toContain("zadd:gse:z:props:NBA:2026-12-05");
    expect(ops).toContain("hset:gse:h:props:NBA:2026-12-05");
    expect(ops).toContain("expire:gse:z:props:NBA:2026-12-05:180");

    const top = await cache.queryTop<{ player: string }>({
      board: "props",
      sport: "NBA",
      scope: "2026-12-05",
      limit: 5,
    });
    expect(top.hit).toBe(true);
    expect(top.backend).toBe("valkey");
    expect(top.entries.map((e) => e.memberId)).toEqual(["nba-2", "nba-1"]);
    expect(top.entries[0]?.payload.player).toBe("Player B");
    await cache.close();
  });

  it("skips Postgres during 02:30-06:30 CT sleep window and queries Postgres when awake", async () => {
    const pgRows: Array<{
      boardKey: string;
      memberId: string;
      score: number;
      payloadJson: unknown;
      expiresAt: Date;
    }> = [];
    const deleteMany = vi.fn(async () => {
      pgRows.length = 0;
      return { count: 0 };
    });
    const createMany = vi.fn(async ({ data }: { data: typeof pgRows }) => {
      pgRows.push(...data);
      return { count: data.length };
    });
    const findMany = vi.fn(async () =>
      [...pgRows].sort((a, b) => b.score - a.score).map((r) => ({
        memberId: r.memberId,
        score: r.score,
        payloadJson: r.payloadJson,
      })),
    );
    const delegate: LeaderboardSortedEntryDelegate = {
      deleteMany,
      createMany,
      upsert: vi.fn(async () => ({})),
      findMany,
    };

    // 03:15 America/Chicago = 09:15 UTC -> inside Neon sleep window
    const sleepCache = createSortedSetLeaderboardCache({
      redisUrl: null,
      postgresDelegate: delegate,
      now: () => new Date("2026-12-05T09:15:00Z"),
    });
    const sleepUpsert = await sleepCache.upsert({
      board: "dfs",
      sport: "NFL",
      scope: "live",
      entries: [{ memberId: "dk-1", score: 39.4, payload: { name: "Gibbs" } }],
    });
    expect(sleepUpsert.backend).toBe("memory");
    expect(deleteMany).not.toHaveBeenCalled();
    expect(findMany).not.toHaveBeenCalled();

    // 14:00 America/Chicago = 20:00 UTC -> awake
    const awakeCache = createSortedSetLeaderboardCache({
      redisUrl: null,
      postgresDelegate: delegate,
      now: () => new Date("2026-12-05T20:00:00Z"),
    });
    const awakeUpsert = await awakeCache.upsert({
      board: "dfs",
      sport: "NFL",
      scope: "live",
      entries: [{ memberId: "dk-1", score: 39.4, payload: { name: "Gibbs" } }],
    });
    expect(awakeUpsert.backend).toBe("postgres");
    expect(createMany).toHaveBeenCalledOnce();

    const awakeRead = await awakeCache.queryTop<{ name: string }>({
      board: "dfs",
      sport: "NFL",
      scope: "live",
      limit: 5,
    });
    expect(awakeRead.hit).toBe(true);
    expect(awakeRead.backend).toBe("postgres");
    expect(awakeRead.entries[0]?.memberId).toBe("dk-1");
  });

  it.runIf(Boolean(process.env["TEST_VALKEY_URL"]))(
    "connects to real Valkey/Redis when TEST_VALKEY_URL is set",
    async () => {
      const cache = createSortedSetLeaderboardCache({
        redisUrl: process.env["TEST_VALKEY_URL"]!,
        disablePostgres: true,
      });
      const scope = `ws3_smoke_${Date.now()}`;
      const upsert = await cache.upsert({
        board: "ev",
        sport: "NFL",
        scope,
        entries: [
          { memberId: "real-a", score: 4.5, payload: { player: "A" } },
          { memberId: "real-b", score: 9.1, payload: { player: "B" } },
        ],
      });
      expect(upsert.backend).toBe("valkey");

      const read = await cache.queryTop<{ player: string }>({
        board: "ev",
        sport: "NFL",
        scope,
        limit: 2,
      });
      expect(read.hit).toBe(true);
      expect(read.backend).toBe("valkey");
      expect(read.entries.map((e) => e.memberId)).toEqual(["real-b", "real-a"]);
      await cache.close();
    },
  );
});

describe("WS3: GET /api/leaderboards/[board]", () => {
  it("hydrates and caches dfs and trends boards cleanly and rejects invalid boards", async () => {
    const dfsMiss = await getLeaderboardRoute(
      new Request("https://www.galaxysportsedge.com/api/leaderboards/dfs?sport=NFL&limit=10"),
      { params: { board: "dfs" } },
    );
    expect(dfsMiss.status).toBe(200);
    expect(dfsMiss.headers.get("Cache-Control")).toContain("public");
    const dfsBody = (await dfsMiss.json()) as {
      ok: boolean;
      board: string;
      sport: string;
      total: number;
      entries: Array<{ memberId: string; score: number }>;
    };
    expect(dfsBody.ok).toBe(true);
    expect(dfsBody.board).toBe("dfs");
    expect(dfsBody.sport).toBe("NFL");
    expect(dfsBody.total).toBe(10);
    expect(dfsBody.entries[0]!.score).toBeGreaterThanOrEqual(dfsBody.entries[1]!.score);

    const dfsHit = await getLeaderboardRoute(
      new Request("https://www.galaxysportsedge.com/api/leaderboards/dfs?sport=NFL&limit=10"),
      { params: { board: "dfs" } },
    );
    const dfsHitBody = (await dfsHit.json()) as { cacheHit: boolean; total: number };
    expect(dfsHitBody.cacheHit).toBe(true);
    expect(dfsHitBody.total).toBe(10);

    const trendsRes = await getLeaderboardRoute(
      new Request("https://www.galaxysportsedge.com/api/leaderboards/trends?sport=NFL&limit=8"),
      { params: { board: "trends" } },
    );
    expect(trendsRes.status).toBe(200);
    const trendsBody = (await trendsRes.json()) as {
      ok: boolean;
      board: string;
      total: number;
      entries: Array<{ memberId: string; score: number }>;
    };
    expect(trendsBody.ok).toBe(true);
    expect(trendsBody.board).toBe("trends");
    expect(trendsBody.total).toBe(8);
    expect(trendsBody.entries[0]!.score).toBeGreaterThanOrEqual(trendsBody.entries[1]!.score);

    const badRes = await getLeaderboardRoute(
      new Request("https://www.galaxysportsedge.com/api/leaderboards/invalid"),
      { params: { board: "invalid" } },
    );
    expect(badRes.status).toBe(400);
  });
});
