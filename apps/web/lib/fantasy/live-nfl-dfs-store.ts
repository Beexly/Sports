import { db, isStubMode } from "@sports/db";
import {
  isNeonSleepWindow,
  shouldEnforceNeonSleepWindow,
} from "@/lib/cron/neon-sleep-window";
import activeDkPoolData from "./active-dk-nfl-pool.json";

export interface ActiveDkSlateMeta {
  readonly draftGroupId: number;
  readonly slateLabel: string;
  readonly gameType: string;
  readonly gameCount: number;
  readonly startDateEst: string;
  readonly contestCount: number;
  readonly uniquePlayersCount: number;
  readonly competitions?: ReadonlyArray<{
    readonly competitionId: number;
    readonly name: string;
    readonly startTime: string;
  }>;
}

export interface ActiveDkGameMeta {
  readonly matchup: string;
  readonly homeTeam: string;
  readonly awayTeam: string;
  readonly kickoffUtc: string;
  readonly status: string;
  readonly spread: number;
  readonly overUnder: number;
  readonly homeImpliedPts: number;
  readonly awayImpliedPts: number;
  readonly isIndoor: boolean;
  readonly venue: string;
}

export interface ActiveDkNflPoolShape {
  readonly schema: string;
  readonly season: number;
  readonly week: number;
  readonly generatedUtc: string;
  readonly ownershipModel?: string;
  readonly slates: readonly ActiveDkSlateMeta[];
  readonly games: readonly ActiveDkGameMeta[];
  readonly confirmedQb1?: Readonly<Record<string, string>>;
  readonly players: readonly Record<string, unknown>[];
  readonly showdownLineups?: readonly Record<string, unknown>[];
}

export interface LoadedActiveDkNflPool {
  readonly pool: ActiveDkNflPoolShape;
  readonly source: "neon" | "warm-cache" | "bundled";
}

export const NFL_ACTIVE_DFS_POOL_PACKET_ID = "nfl_active_dfs_pool_v1_latest";

let lastWarmDkNflPool: ActiveDkNflPoolShape | null = null;

export function resetDkNflPoolCacheForTests(): void {
  lastWarmDkNflPool = null;
}

function isValidDkNflPool(value: unknown): value is ActiveDkNflPoolShape {
  if (!value || typeof value !== "object" || Array.isArray(value)) return false;
  const v = value as Record<string, unknown>;
  return (
    typeof v.season === "number" &&
    typeof v.week === "number" &&
    typeof v.generatedUtc === "string" &&
    Array.isArray(v.slates) &&
    v.slates.length > 0 &&
    Array.isArray(v.players) &&
    v.players.length > 0 &&
    Array.isArray(v.games)
  );
}

/**
 * Resolve the primary DraftKings Classic slate cleanly without hardcoding a weekly DraftGroupId.
 */
export function selectPrimaryClassicSlate(
  slates: readonly ActiveDkSlateMeta[],
): ActiveDkSlateMeta | undefined {
  if (slates.length === 0) return undefined;
  const classicSlates = slates.filter(
    (s) =>
      s.gameType.toLowerCase() === "classic" ||
      !s.gameType.toLowerCase().includes("showdown"),
  );
  const pool = classicSlates.length > 0 ? classicSlates : slates;
  const mainHit = pool.find((s) => s.slateLabel.toLowerCase().includes("main"));
  if (mainHit) return mainHit;
  return [...pool].sort((a, b) => (b.contestCount ?? 0) - (a.contestCount ?? 0))[0];
}

/**
 * Loads the live DraftKings NFL DFS pool from Neon (`nba_sealed_slate_packets`
 * id=`nfl_active_dfs_pool_v1_latest`) outside the 02:30-06:30 CT Neon sleep window,
 * falling back cleanly to warm memory or bundled `active-dk-nfl-pool.json`.
 */
export async function loadActiveDkNflPool(
  now: Date = new Date(),
): Promise<LoadedActiveDkNflPool> {
  const bundled = activeDkPoolData as unknown as ActiveDkNflPoolShape;
  const sleepActive = shouldEnforceNeonSleepWindow() && isNeonSleepWindow(now);

  if (sleepActive) {
    if (lastWarmDkNflPool) {
      return { pool: lastWarmDkNflPool, source: "warm-cache" };
    }
    return { pool: bundled, source: "bundled" };
  }

  if (!isStubMode()) {
    try {
      const delegate = (
        db as unknown as {
          nbaSealedSlatePacket?: {
            findUnique?: (args: {
              where: { id: string };
              select: { dfsJson: true };
            }) => Promise<{ dfsJson: unknown } | null>;
          };
        }
      ).nbaSealedSlatePacket;

      if (typeof delegate?.findUnique === "function") {
        const row = await delegate.findUnique({
          where: { id: NFL_ACTIVE_DFS_POOL_PACKET_ID },
          select: { dfsJson: true },
        });
        if (row && isValidDkNflPool(row.dfsJson)) {
          lastWarmDkNflPool = row.dfsJson;
          return { pool: row.dfsJson, source: "neon" };
        }
      }
    } catch (err) {
      console.warn(
        "[live-nfl-dfs-store] Neon lookup failed, falling back to bundled DK pool:",
        err instanceof Error ? err.message : String(err),
      );
    }
  }

  return { pool: bundled, source: "bundled" };
}
