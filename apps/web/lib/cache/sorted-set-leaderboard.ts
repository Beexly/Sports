import { db, isStubMode } from "@sports/db";
import { isNeonSleepWindow } from "@/lib/cron/neon-sleep-window";

export type LeaderboardBoard = "ev" | "props" | "dfs" | "trends";

export const VALID_LEADERBOARD_BOARDS: readonly LeaderboardBoard[] = [
  "ev",
  "props",
  "dfs",
  "trends",
];

export const LEADERBOARD_BOARD_TTL_SECONDS: Readonly<Record<LeaderboardBoard, number>> = {
  ev: 60,
  props: 180,
  dfs: 300,
  trends: 300,
};

export interface LeaderboardKeyPair {
  readonly board: LeaderboardBoard;
  readonly sport: string;
  readonly scope: string;
  readonly boardKey: string;
  readonly zsetKey: string;
  readonly hashKey: string;
}

export interface SortedLeaderboardInputEntry<T = Record<string, unknown>> {
  readonly memberId: string;
  readonly score: number;
  readonly payload: T;
}

export interface SortedLeaderboardEntry<T = Record<string, unknown>> {
  readonly memberId: string;
  readonly score: number;
  readonly payload: T;
}

export type LeaderboardCacheBackend = "valkey" | "postgres" | "memory" | "none";

export interface LeaderboardQueryResult<T = Record<string, unknown>> {
  readonly ok: boolean;
  readonly hit: boolean;
  readonly backend: LeaderboardCacheBackend;
  readonly keys: LeaderboardKeyPair;
  readonly entries: readonly SortedLeaderboardEntry<T>[];
}

export interface LeaderboardUpsertResult {
  readonly ok: boolean;
  readonly backend: LeaderboardCacheBackend;
  readonly keys: LeaderboardKeyPair;
  readonly count: number;
  readonly ttlSeconds: number;
}

export interface RedisPipelineLike {
  del(...keys: string[]): RedisPipelineLike;
  zadd(key: string, ...args: Array<string | number>): RedisPipelineLike;
  hset(key: string, ...args: Array<string | number>): RedisPipelineLike;
  expire(key: string, seconds: number): RedisPipelineLike;
  exec(): Promise<Array<[Error | null, unknown]> | null>;
}

export interface RedisClientLike {
  status?: string;
  connect?: () => Promise<void>;
  pipeline(): RedisPipelineLike;
  zrevrange(
    key: string,
    start: number,
    stop: number,
    withScores: "WITHSCORES",
  ): Promise<string[]>;
  hmget(key: string, ...fields: string[]): Promise<Array<string | null>>;
  disconnect?: () => void;
  quit?: () => Promise<unknown>;
  on?: (event: string, listener: (...args: unknown[]) => void) => unknown;
}

export interface LeaderboardPostgresRow {
  readonly memberId: string;
  readonly score: number;
  readonly payloadJson: unknown;
}

export interface LeaderboardSortedEntryDelegate {
  deleteMany(args: { where: { boardKey: string } }): Promise<unknown>;
  createMany?(args: {
    data: ReadonlyArray<{
      boardKey: string;
      memberId: string;
      score: number;
      payloadJson: unknown;
      expiresAt: Date;
    }>;
    skipDuplicates?: boolean;
  }): Promise<unknown>;
  upsert(args: {
    where: { boardKey_memberId: { boardKey: string; memberId: string } };
    create: {
      boardKey: string;
      memberId: string;
      score: number;
      payloadJson: unknown;
      expiresAt: Date;
    };
    update: {
      score: number;
      payloadJson: unknown;
      expiresAt: Date;
    };
  }): Promise<unknown>;
  findMany(args: {
    where: { boardKey: string; expiresAt: { gt: Date } };
    orderBy: { score: "desc" };
    take: number;
  }): Promise<LeaderboardPostgresRow[]>;
}

export interface SortedSetLeaderboardCacheOptions {
  readonly env?: Record<string, string | undefined>;
  readonly redisClient?: RedisClientLike | null;
  readonly redisUrl?: string | null;
  readonly postgresDelegate?: LeaderboardSortedEntryDelegate | null;
  readonly disablePostgres?: boolean;
  readonly maxMemoryBoards?: number;
  readonly now?: () => Date;
}

interface MemoryBoardRecord {
  readonly expiresAtMs: number;
  readonly entries: readonly SortedLeaderboardEntry<Record<string, unknown>>[];
}

const DEFAULT_MAX_MEMORY_BOARDS = 64;
const DEFAULT_CONNECT_TIMEOUT_MS = 800;

function sanitizeKeySegment(raw: string | undefined, fallback: string, uppercase: boolean): string {
  const cleaned = (raw ?? "")
    .trim()
    .replace(/[^a-zA-Z0-9_-]+/g, "_")
    .replace(/^_+|_+$/g, "");
  const out = cleaned.length > 0 ? cleaned : fallback;
  return uppercase ? out.toUpperCase() : out.toLowerCase();
}

export function isLeaderboardBoard(value: string): value is LeaderboardBoard {
  return (VALID_LEADERBOARD_BOARDS as readonly string[]).includes(value);
}

export function buildLeaderboardKeys(params: {
  readonly board: LeaderboardBoard;
  readonly sport?: string;
  readonly scope?: string;
}): LeaderboardKeyPair {
  const sport = sanitizeKeySegment(params.sport, "ALL", true);
  const scope = sanitizeKeySegment(params.scope, "live", false);
  const zsetKey = `gse:z:${params.board}:${sport}:${scope}`;
  const hashKey = `gse:h:${params.board}:${sport}:${scope}`;
  return {
    board: params.board,
    sport,
    scope,
    boardKey: zsetKey,
    zsetKey,
    hashKey,
  };
}

function getDefaultPostgresDelegate(): LeaderboardSortedEntryDelegate | null {
  try {
    const dbRecord = db as unknown as {
      leaderboardSortedEntry?: Partial<LeaderboardSortedEntryDelegate>;
    };
    const model = dbRecord?.leaderboardSortedEntry;
    if (
      model &&
      typeof model.deleteMany === "function" &&
      typeof model.findMany === "function" &&
      (typeof model.createMany === "function" || typeof model.upsert === "function")
    ) {
      return model as LeaderboardSortedEntryDelegate;
    }
  } catch {
    return null;
  }
  return null;
}

async function connectWithTimeout(client: RedisClientLike, timeoutMs: number): Promise<boolean> {
  if (!client.connect) return true;
  if (client.status === "ready" || client.status === "connect") return true;
  if (client.status === "end" || client.status === "close") return false;
  let timer: ReturnType<typeof setTimeout> | null = null;
  try {
    await Promise.race([
      client.connect(),
      new Promise<never>((_, reject) => {
        timer = setTimeout(() => reject(new Error("valkey_connect_timeout")), timeoutMs);
      }),
    ]);
    return true;
  } catch {
    return false;
  } finally {
    if (timer) clearTimeout(timer);
  }
}

export class SortedSetLeaderboardCache {
  private readonly env: Record<string, string | undefined>;
  private readonly injectedRedis: RedisClientLike | null;
  private readonly redisUrl: string | null;
  private readonly postgresDelegate: LeaderboardSortedEntryDelegate | null;
  private readonly disablePostgres: boolean;
  private readonly maxMemoryBoards: number;
  private readonly nowFn: () => Date;
  private readonly memoryStore = new Map<string, MemoryBoardRecord>();
  private ownedRedis: RedisClientLike | null = null;
  private redisFailed = false;

  constructor(options: SortedSetLeaderboardCacheOptions = {}) {
    this.env = options.env ?? process.env;
    this.injectedRedis = options.redisClient ?? null;
    const rawUrl =
      options.redisUrl !== undefined
        ? options.redisUrl
        : (this.env["VALKEY_URL"] ?? this.env["REDIS_URL"] ?? null);
    this.redisUrl = rawUrl && rawUrl.trim().length > 0 ? rawUrl.trim() : null;
    this.postgresDelegate = options.postgresDelegate ?? null;
    this.disablePostgres = Boolean(options.disablePostgres);
    this.maxMemoryBoards = Math.max(8, options.maxMemoryBoards ?? DEFAULT_MAX_MEMORY_BOARDS);
    this.nowFn = options.now ?? (() => new Date());
  }

  private async resolveRedisClient(): Promise<RedisClientLike | null> {
    if (this.injectedRedis) {
      return this.injectedRedis;
    }
    if (!this.redisUrl || this.redisFailed) {
      return null;
    }
    if (!this.ownedRedis) {
      try {
        const mod = await import("ioredis");
        const RedisCtor = mod.default;
        const client = new RedisCtor(this.redisUrl, {
          connectTimeout: DEFAULT_CONNECT_TIMEOUT_MS,
          maxRetriesPerRequest: 1,
          lazyConnect: true,
          enableOfflineQueue: false,
          retryStrategy: () => null,
        }) as unknown as RedisClientLike;
        client.on?.("error", () => {
          // Non-fatal: fallback layers handle unreachable Redis/Valkey cleanly
        });
        this.ownedRedis = client;
      } catch {
        this.redisFailed = true;
        return null;
      }
    }
    const connected = await connectWithTimeout(this.ownedRedis, DEFAULT_CONNECT_TIMEOUT_MS);
    if (!connected) {
      this.redisFailed = true;
      try {
        this.ownedRedis.disconnect?.();
      } catch {
        // Ignore disconnect error on failed socket
      }
      this.ownedRedis = null;
      return null;
    }
    return this.ownedRedis;
  }

  private resolvePostgresDelegate(now: Date): LeaderboardSortedEntryDelegate | null {
    if (this.disablePostgres) return null;
    if (isNeonSleepWindow(now)) return null;
    if (this.postgresDelegate) return this.postgresDelegate;
    if (isStubMode()) return null;
    return getDefaultPostgresDelegate();
  }

  private writeMemory<T>(
    keys: LeaderboardKeyPair,
    entries: readonly SortedLeaderboardInputEntry<T>[],
    ttlSeconds: number,
    now: Date,
  ): void {
    const sorted = [...entries]
      .filter((e) => e.memberId.trim().length > 0 && Number.isFinite(e.score))
      .sort((a, b) => b.score - a.score)
      .map((e) => ({
        memberId: e.memberId,
        score: e.score,
        payload: e.payload as unknown as Record<string, unknown>,
      }));
    if (this.memoryStore.has(keys.boardKey)) {
      this.memoryStore.delete(keys.boardKey);
    }
    this.memoryStore.set(keys.boardKey, {
      expiresAtMs: now.getTime() + ttlSeconds * 1000,
      entries: sorted,
    });
    while (this.memoryStore.size > this.maxMemoryBoards) {
      const oldestKey = this.memoryStore.keys().next().value;
      if (oldestKey === undefined) break;
      this.memoryStore.delete(oldestKey);
    }
  }

  private readMemory<T>(
    keys: LeaderboardKeyPair,
    limit: number,
    now: Date,
  ): readonly SortedLeaderboardEntry<T>[] | null {
    const record = this.memoryStore.get(keys.boardKey);
    if (!record) return null;
    if (record.expiresAtMs <= now.getTime()) {
      this.memoryStore.delete(keys.boardKey);
      return null;
    }
    return record.entries.slice(0, limit) as unknown as readonly SortedLeaderboardEntry<T>[];
  }

  async upsert<T = Record<string, unknown>>(params: {
    readonly board: LeaderboardBoard;
    readonly sport?: string;
    readonly scope?: string;
    readonly entries: readonly SortedLeaderboardInputEntry<T>[];
    readonly ttlSeconds?: number;
  }): Promise<LeaderboardUpsertResult> {
    const now = this.nowFn();
    const keys = buildLeaderboardKeys({
      board: params.board,
      sport: params.sport,
      scope: params.scope,
    });
    const ttlSeconds = Math.max(
      1,
      Math.round(params.ttlSeconds ?? LEADERBOARD_BOARD_TTL_SECONDS[params.board]),
    );
    const cleanEntries = params.entries.filter(
      (entry) => entry.memberId.trim().length > 0 && Number.isFinite(entry.score),
    );

    this.writeMemory(keys, cleanEntries, ttlSeconds, now);

    const redis = await this.resolveRedisClient();
    if (redis) {
      try {
        const pipe = redis.pipeline().del(keys.zsetKey, keys.hashKey);
        if (cleanEntries.length > 0) {
          const zaddArgs: Array<string | number> = [];
          const hsetArgs: Array<string | number> = [];
          for (const entry of cleanEntries) {
            zaddArgs.push(entry.score, entry.memberId);
            hsetArgs.push(entry.memberId, JSON.stringify(entry.payload));
          }
          pipe.zadd(keys.zsetKey, ...zaddArgs);
          pipe.hset(keys.hashKey, ...hsetArgs);
          pipe.expire(keys.zsetKey, ttlSeconds);
          pipe.expire(keys.hashKey, ttlSeconds);
        }
        const results = await pipe.exec();
        const hadError = Array.isArray(results) && results.some(([err]) => err !== null);
        if (!hadError) {
          return {
            ok: true,
            backend: "valkey",
            keys,
            count: cleanEntries.length,
            ttlSeconds,
          };
        }
      } catch {
        // Fall through to Postgres / L1 memory
      }
    }

    const pg = this.resolvePostgresDelegate(now);
    if (pg) {
      try {
        const expiresAt = new Date(now.getTime() + ttlSeconds * 1000);
        await pg.deleteMany({ where: { boardKey: keys.boardKey } });
        if (cleanEntries.length > 0) {
          if (typeof pg.createMany === "function") {
            await pg.createMany({
              data: cleanEntries.map((entry) => ({
                boardKey: keys.boardKey,
                memberId: entry.memberId,
                score: entry.score,
                payloadJson: entry.payload as unknown,
                expiresAt,
              })),
              skipDuplicates: true,
            });
          } else {
            await Promise.all(
              cleanEntries.map((entry) =>
                pg.upsert({
                  where: {
                    boardKey_memberId: {
                      boardKey: keys.boardKey,
                      memberId: entry.memberId,
                    },
                  },
                  create: {
                    boardKey: keys.boardKey,
                    memberId: entry.memberId,
                    score: entry.score,
                    payloadJson: entry.payload as unknown,
                    expiresAt,
                  },
                  update: {
                    score: entry.score,
                    payloadJson: entry.payload as unknown,
                    expiresAt,
                  },
                }),
              ),
            );
          }
        }
        return {
          ok: true,
          backend: "postgres",
          keys,
          count: cleanEntries.length,
          ttlSeconds,
        };
      } catch {
        // Fall through to L1 memory
      }
    }

    return {
      ok: true,
      backend: "memory",
      keys,
      count: cleanEntries.length,
      ttlSeconds,
    };
  }

  async queryTop<T = Record<string, unknown>>(params: {
    readonly board: LeaderboardBoard;
    readonly sport?: string;
    readonly scope?: string;
    readonly limit?: number;
  }): Promise<LeaderboardQueryResult<T>> {
    const now = this.nowFn();
    const keys = buildLeaderboardKeys({
      board: params.board,
      sport: params.sport,
      scope: params.scope,
    });
    const limit = Math.max(1, Math.min(200, Math.round(params.limit ?? 25)));

    const redis = await this.resolveRedisClient();
    if (redis) {
      try {
        const rawPairs = await redis.zrevrange(keys.zsetKey, 0, limit - 1, "WITHSCORES");
        if (!Array.isArray(rawPairs) || rawPairs.length === 0) {
          return {
            ok: true,
            hit: false,
            backend: "valkey",
            keys,
            entries: [],
          };
        }
        const memberIds: string[] = [];
        const scores: number[] = [];
        for (let i = 0; i + 1 < rawPairs.length; i += 2) {
          const memberId = rawPairs[i];
          const score = Number(rawPairs[i + 1]);
          if (typeof memberId === "string" && memberId.length > 0 && Number.isFinite(score)) {
            memberIds.push(memberId);
            scores.push(score);
          }
        }
        if (memberIds.length === 0) {
          return {
            ok: true,
            hit: false,
            backend: "valkey",
            keys,
            entries: [],
          };
        }
        const rawPayloads = await redis.hmget(keys.hashKey, ...memberIds);
        const entries: SortedLeaderboardEntry<T>[] = [];
        for (let i = 0; i < memberIds.length; i++) {
          const memberId = memberIds[i];
          const score = scores[i];
          const rawJson = rawPayloads[i];
          if (!memberId || score === undefined || typeof rawJson !== "string") continue;
          try {
            const payload = JSON.parse(rawJson) as T;
            entries.push({ memberId, score, payload });
          } catch {
            // Skip malformed JSON entry
          }
        }
        return {
          ok: true,
          hit: entries.length > 0,
          backend: "valkey",
          keys,
          entries,
        };
      } catch {
        // Fall through to Postgres / L1 memory
      }
    }

    const pg = this.resolvePostgresDelegate(now);
    if (pg) {
      try {
        const rows = await pg.findMany({
          where: {
            boardKey: keys.boardKey,
            expiresAt: { gt: now },
          },
          orderBy: { score: "desc" },
          take: limit,
        });
        const entries: SortedLeaderboardEntry<T>[] = rows.map((row) => ({
          memberId: row.memberId,
          score: row.score,
          payload: row.payloadJson as T,
        }));
        return {
          ok: true,
          hit: entries.length > 0,
          backend: "postgres",
          keys,
          entries,
        };
      } catch {
        // Fall through to L1 memory
      }
    }

    const memEntries = this.readMemory<T>(keys, limit, now);
    if (memEntries && memEntries.length > 0) {
      return {
        ok: true,
        hit: true,
        backend: "memory",
        keys,
        entries: memEntries,
      };
    }

    return {
      ok: true,
      hit: false,
      backend: "memory",
      keys,
      entries: [],
    };
  }

  async close(): Promise<void> {
    if (this.ownedRedis) {
      const client = this.ownedRedis;
      this.ownedRedis = null;
      try {
        if (typeof client.quit === "function" && client.status === "ready") {
          await client.quit();
        } else {
          client.disconnect?.();
        }
      } catch {
        try {
          client.disconnect?.();
        } catch {
          // Ignore close cleanup errors
        }
      }
    }
  }

  clearMemory(): void {
    this.memoryStore.clear();
  }
}

let sharedLeaderboardCache: SortedSetLeaderboardCache | null = null;

function getSharedLeaderboardCache(): SortedSetLeaderboardCache {
  if (!sharedLeaderboardCache) {
    sharedLeaderboardCache = new SortedSetLeaderboardCache();
  }
  return sharedLeaderboardCache;
}

export function createSortedSetLeaderboardCache(
  options?: SortedSetLeaderboardCacheOptions,
): SortedSetLeaderboardCache {
  return new SortedSetLeaderboardCache(options);
}

export async function upsertSortedLeaderboard<T = Record<string, unknown>>(
  params: {
    readonly board: LeaderboardBoard;
    readonly sport?: string;
    readonly scope?: string;
    readonly entries: readonly SortedLeaderboardInputEntry<T>[];
    readonly ttlSeconds?: number;
  },
  cache?: SortedSetLeaderboardCache,
): Promise<LeaderboardUpsertResult> {
  const target = cache ?? getSharedLeaderboardCache();
  return target.upsert(params);
}

export async function queryTopLeaderboard<T = Record<string, unknown>>(
  params: {
    readonly board: LeaderboardBoard;
    readonly sport?: string;
    readonly scope?: string;
    readonly limit?: number;
  },
  cache?: SortedSetLeaderboardCache,
): Promise<LeaderboardQueryResult<T>> {
  const target = cache ?? getSharedLeaderboardCache();
  return target.queryTop(params);
}
