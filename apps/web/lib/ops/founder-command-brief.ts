import { db, isStubMode } from "@sports/db";
import {
  isNeonSleepWindow,
  shouldEnforceNeonSleepWindow,
} from "@/lib/cron/neon-sleep-window";

export const FOUNDER_COMMAND_BRIEF_PACKET_ID = "founder_daily_command_brief_v1_latest";
export const MEMBER_SNIPER_CARD_PACKET_ID = "member_sniper_card_v1_latest";
export const EV_BOARD_PACKET_ID = "ev_board_v1_latest";
export const NFL_PUBLIC_GATE_PACKET_ID = "nfl_public_sniper_gate_v1_latest";
export const NFL_DFS_POOL_PACKET_ID = "nfl_active_dfs_pool_v1_latest";
export const NFL_SCHEDULE_STANDINGS_PACKET_ID = "nfl_live_schedule_standings_v1_latest";

export interface PipelineHeartbeat {
  readonly key: string;
  readonly label: string;
  readonly status: "OK" | "STALE" | "MISSING";
  readonly updatedAtUtc: string | null;
  readonly itemCount: number;
  readonly detail: string;
}

export interface FounderBriefPayload {
  readonly schema: string;
  readonly generatedAtUtc: string;
  readonly systemHealth: "GREEN" | "DEGRADED";
  readonly actionSummary: string;
  readonly heartbeats: readonly PipelineHeartbeat[];
  readonly nflCard: {
    readonly season: number | null;
    readonly week: number | null;
    readonly slateKey: string;
    readonly frozenAtUtc: string | null;
    readonly plays: readonly Record<string, unknown>[];
    readonly sgps: readonly Record<string, unknown>[];
    readonly parlays: readonly Record<string, unknown>[];
  };
  readonly nbaCard: {
    readonly slateDate: string | null;
    readonly readinessTier: string;
    readonly publishOfficialPicksAllowed: boolean;
    readonly plays: readonly Record<string, unknown>[];
    readonly dkTopLineupsCount: number;
  };
  readonly evSlips: readonly Record<string, unknown>[];
  readonly dfsLineups: {
    readonly season: number | null;
    readonly week: number | null;
    readonly showdownLineups: readonly Record<string, unknown>[];
  };
  readonly filmRoomSummary: {
    readonly nflGamesAnalyzed: number;
    readonly nflPlaysAnalyzed: number;
    readonly nflUpdatedAtUtc: string | null;
    readonly nbaGamesAnalyzed: number;
    readonly nbaUpdatedAtUtc: string | null;
    readonly highlights: readonly string[];
  };
}

export interface FounderCommandBriefResponse {
  readonly ok: boolean;
  readonly sleepWindowActive: boolean;
  readonly source: "neon" | "warm-cache" | "unavailable";
  readonly generatedAtUtc: string;
  readonly brief: FounderBriefPayload | null;
}

let lastWarmFounderBrief: FounderBriefPayload | null = null;

export function resetFounderCommandBriefCacheForTests(): void {
  lastWarmFounderBrief = null;
}

type PacketDelegate = {
  findUnique?: (args: {
    where: { id: string };
    select: {
      payloadJson?: true;
      dfsJson?: true;
      sealedAt?: true;
      updatedAt?: true;
      slateDate?: true;
      readinessTier?: true;
      publishOfficialPicksAllowed?: true;
    };
  }) => Promise<Record<string, unknown> | null>;
  findFirst?: (args: {
    where: { windowSlot: string | { in: readonly string[] } };
    orderBy: unknown;
    select: {
      payloadJson?: true;
      dfsJson?: true;
      sealedAt?: true;
      slateDate?: true;
      readinessTier?: true;
      publishOfficialPicksAllowed?: true;
    };
  }) => Promise<Record<string, unknown> | null>;
};

function asRecord(val: unknown): Record<string, unknown> | null {
  return val && typeof val === "object" && !Array.isArray(val)
    ? (val as Record<string, unknown>)
    : null;
}

function asRecordArray(val: unknown): Record<string, unknown>[] {
  if (!Array.isArray(val)) return [];
  return val.filter((x): x is Record<string, unknown> => Boolean(asRecord(x)));
}

function toIsoString(val: unknown): string | null {
  if (val instanceof Date) return val.toISOString();
  if (typeof val === "string" && val.trim()) return val.trim();
  return null;
}

export async function loadFounderCommandBrief(
  now: Date = new Date(),
): Promise<FounderCommandBriefResponse> {
  const sleepActive = shouldEnforceNeonSleepWindow() && isNeonSleepWindow(now);
  const nowIso = now.toISOString();

  if (sleepActive) {
    return {
      ok: true,
      sleepWindowActive: true,
      source: lastWarmFounderBrief ? "warm-cache" : "unavailable",
      generatedAtUtc: nowIso,
      brief: lastWarmFounderBrief,
    };
  }

  if (isStubMode()) {
    return {
      ok: true,
      sleepWindowActive: false,
      source: "unavailable",
      generatedAtUtc: nowIso,
      brief: null,
    };
  }

  const delegate = (
    db as unknown as {
      nbaSealedSlatePacket?: PacketDelegate;
    }
  ).nbaSealedSlatePacket;

  if (typeof delegate?.findUnique !== "function") {
    return {
      ok: true,
      sleepWindowActive: false,
      source: "unavailable",
      generatedAtUtc: nowIso,
      brief: null,
    };
  }

  try {
    const [briefPkt, memberPkt, evPkt, nflGatePkt, nflDfsPkt, nflSchedPkt, nbaPkt] =
      await Promise.all([
        delegate.findUnique({
          where: { id: FOUNDER_COMMAND_BRIEF_PACKET_ID },
          select: { payloadJson: true, sealedAt: true, updatedAt: true },
        }),
        delegate.findUnique({
          where: { id: MEMBER_SNIPER_CARD_PACKET_ID },
          select: { payloadJson: true, sealedAt: true },
        }),
        delegate.findUnique({
          where: { id: EV_BOARD_PACKET_ID },
          select: { payloadJson: true, sealedAt: true },
        }),
        delegate.findUnique({
          where: { id: NFL_PUBLIC_GATE_PACKET_ID },
          select: { payloadJson: true, sealedAt: true },
        }),
        delegate.findUnique({
          where: { id: NFL_DFS_POOL_PACKET_ID },
          select: { dfsJson: true, payloadJson: true, sealedAt: true },
        }),
        delegate.findUnique({
          where: { id: NFL_SCHEDULE_STANDINGS_PACKET_ID },
          select: { payloadJson: true, sealedAt: true },
        }),
        typeof delegate.findFirst === "function"
          ? delegate.findFirst({
              where: { windowSlot: { in: ["DAILY_MORNING", "daily_slate"] } },
              orderBy: [{ slateDate: "desc" }, { sealedAt: "desc" }],
              select: {
                payloadJson: true,
                dfsJson: true,
                sealedAt: true,
                slateDate: true,
                readinessTier: true,
                publishOfficialPicksAllowed: true,
              },
            })
          : Promise.resolve(null),
      ]);

    const storedBrief = asRecord(briefPkt?.payloadJson);
    const memberPayload = asRecord(memberPkt?.payloadJson);
    const evPayload = asRecord(evPkt?.payloadJson);
    const gatePayload = asRecord(nflGatePkt?.payloadJson);
    const dfsPayload = asRecord(nflDfsPkt?.dfsJson);
    const schedPayload = asRecord(nflSchedPkt?.payloadJson);
    const nbaPayload = asRecord(nbaPkt?.payloadJson);
    const nbaSummary = asRecord(nbaPayload?.summary);
    const nbaStage5 = asRecord(nbaSummary?.stage5_slate_selection);

    const nflPlays = asRecordArray(memberPayload?.sniper_card);
    const nflSgps = asRecordArray(memberPayload?.sgp_constructions);
    const nflParlays = asRecordArray(memberPayload?.cross_game_parlays);
    const nbaPlays = asRecordArray(nbaStage5?.selected_paper_plays);
    const evEdges = asRecordArray(evPayload?.edges).slice(0, 12);
    const showdownLineups = asRecordArray(dfsPayload?.showdownLineups);
    const schedGames = asRecordArray(schedPayload?.games);
    const gatePlays = asRecordArray(gatePayload?.plays);

    const liveHeartbeats: PipelineHeartbeat[] = [
      {
        key: "nfl_member_sniper",
        label: "NFL Member Sniper Card",
        status: memberPayload ? "OK" : "MISSING",
        updatedAtUtc: toIsoString(memberPkt?.sealedAt),
        itemCount: nflPlays.length,
        detail: memberPayload ? `${nflPlays.length} member plays` : "Awaiting Neon sync",
      },
      {
        key: "nfl_public_gate",
        label: "NFL Public Stage-5 Gate",
        status: gatePayload ? "OK" : "MISSING",
        updatedAtUtc: toIsoString(nflGatePkt?.sealedAt),
        itemCount: gatePlays.length,
        detail: gatePayload ? `${gatePlays.length} gate entries` : "Awaiting Neon sync",
      },
      {
        key: "nfl_dfs_pool",
        label: "NFL DraftKings Pool & Lineups",
        status: dfsPayload ? "OK" : "MISSING",
        updatedAtUtc: toIsoString(nflDfsPkt?.sealedAt),
        itemCount: showdownLineups.length || asRecordArray(dfsPayload?.slates).length,
        detail: dfsPayload
          ? `Week ${String(dfsPayload.week ?? "?")} (${showdownLineups.length} Showdown lineups)`
          : "Awaiting Neon sync",
      },
      {
        key: "nfl_schedule_standings",
        label: "NFL Schedule & 32-Team Standings",
        status: schedPayload ? "OK" : "MISSING",
        updatedAtUtc: toIsoString(nflSchedPkt?.sealedAt),
        itemCount: schedGames.length,
        detail: schedPayload
          ? `Week ${String(schedPayload.activeWeek ?? "?")} (${schedGames.length} games)`
          : "Awaiting Neon sync",
      },
      {
        key: "nba_daily_slate",
        label: "NBA Daily Slate & Paper Card",
        status: nbaPayload ? "OK" : "MISSING",
        updatedAtUtc: toIsoString(nbaPkt?.sealedAt),
        itemCount: nbaPlays.length,
        detail: nbaPayload
          ? `Date ${String(nbaPkt?.slateDate ?? "?")} (${nbaPlays.length} paper plays)`
          : "Awaiting Neon sync",
      },
      {
        key: "ev_live_scanner",
        label: "PrizePicks & Underdog +EV Scanner",
        status: evPayload ? "OK" : "MISSING",
        updatedAtUtc: toIsoString(evPkt?.sealedAt),
        itemCount: evEdges.length,
        detail: evPayload ? `${evEdges.length} live +EV edges` : "Awaiting Neon sync",
      },
    ];

    const fallbackBriefHeartbeats = asRecordArray(storedBrief?.heartbeats).map(
      (hb): PipelineHeartbeat => ({
        key: String(hb.key ?? ""),
        label: String(hb.label ?? hb.key ?? "Pipeline"),
        status: hb.status === "OK" || hb.status === "STALE" ? hb.status : "MISSING",
        updatedAtUtc: toIsoString(hb.updatedAtUtc),
        itemCount: Number(hb.itemCount ?? 0),
        detail: String(hb.detail ?? ""),
      }),
    );

    const anyLiveFound = liveHeartbeats.some((h) => h.status === "OK");
    if (!storedBrief && !anyLiveFound) {
      return {
        ok: true,
        sleepWindowActive: false,
        source: "unavailable",
        generatedAtUtc: nowIso,
        brief: null,
      };
    }

    const storedNflCard = asRecord(storedBrief?.nflCard);
    const storedNbaCard = asRecord(storedBrief?.nbaCard);
    const storedDfs = asRecord(storedBrief?.dfsLineups);
    const storedFilm = asRecord(storedBrief?.filmRoomSummary);

    const heartbeats = anyLiveFound ? liveHeartbeats : fallbackBriefHeartbeats;
    const allGreen = heartbeats.length > 0 && heartbeats.every((h) => h.status === "OK");

    const composed: FounderBriefPayload = {
      schema: "gse.founder_command_brief.v1",
      generatedAtUtc:
        toIsoString(storedBrief?.generatedAtUtc) ?? toIsoString(briefPkt?.sealedAt) ?? nowIso,
      systemHealth: allGreen ? "GREEN" : "DEGRADED",
      actionSummary:
        typeof storedBrief?.actionSummary === "string"
          ? storedBrief.actionSummary
          : allGreen
            ? "All 6 autonomous NFL + NBA pipelines are synchronized in Neon."
            : "One or more Neon pipeline packets are pending the next scheduled sync.",
      heartbeats,
      nflCard: {
        season:
          typeof memberPayload?.season === "number"
            ? memberPayload.season
            : typeof storedNflCard?.season === "number"
              ? storedNflCard.season
              : null,
        week:
          typeof memberPayload?.week === "number"
            ? memberPayload.week
            : typeof storedNflCard?.week === "number"
              ? storedNflCard.week
              : null,
        slateKey:
          typeof memberPayload?.slate_key === "string"
            ? memberPayload.slate_key
            : String(storedNflCard?.slateKey ?? "nfl_sniper_card"),
        frozenAtUtc:
          toIsoString(memberPayload?.frozen_at_utc) ??
          toIsoString(storedNflCard?.frozenAtUtc),
        plays: nflPlays.length > 0 ? nflPlays : asRecordArray(storedNflCard?.plays),
        sgps: nflSgps.length > 0 ? nflSgps : asRecordArray(storedNflCard?.sgps),
        parlays: nflParlays.length > 0 ? nflParlays : asRecordArray(storedNflCard?.parlays),
      },
      nbaCard: {
        slateDate:
          toIsoString(nbaPkt?.slateDate) ?? toIsoString(storedNbaCard?.slateDate),
        readinessTier:
          typeof nbaPkt?.readinessTier === "string"
            ? nbaPkt.readinessTier
            : String(
                storedNbaCard?.readinessTier ?? "TIER_B_ENVIRONMENT_INTEL_AND_PAPER_LEARNING",
              ),
        publishOfficialPicksAllowed: Boolean(
          nbaPkt?.publishOfficialPicksAllowed ?? storedNbaCard?.publishOfficialPicksAllowed,
        ),
        plays: nbaPlays.length > 0 ? nbaPlays : asRecordArray(storedNbaCard?.plays),
        dkTopLineupsCount: Number(
          storedNbaCard?.dkTopLineupsCount ?? storedNbaCard?.dfsTopLineupsCount ?? 0,
        ),
      },
      evSlips: evEdges.length > 0 ? evEdges : asRecordArray(storedBrief?.evSlips),
      dfsLineups: {
        season:
          typeof dfsPayload?.season === "number"
            ? dfsPayload.season
            : typeof storedDfs?.season === "number"
              ? storedDfs.season
              : null,
        week:
          typeof dfsPayload?.week === "number"
            ? dfsPayload.week
            : typeof storedDfs?.week === "number"
              ? storedDfs.week
              : null,
        showdownLineups:
          showdownLineups.length > 0
            ? showdownLineups
            : asRecordArray(storedDfs?.showdownLineups),
      },
      filmRoomSummary: {
        nflGamesAnalyzed: Number(storedFilm?.nflGamesAnalyzed ?? 0),
        nflPlaysAnalyzed: Number(storedFilm?.nflPlaysAnalyzed ?? 0),
        nflUpdatedAtUtc: toIsoString(storedFilm?.nflUpdatedAtUtc),
        nbaGamesAnalyzed: Number(storedFilm?.nbaGamesAnalyzed ?? 0),
        nbaUpdatedAtUtc: toIsoString(storedFilm?.nbaUpdatedAtUtc),
        highlights: Array.isArray(storedFilm?.highlights)
          ? storedFilm.highlights.map((x) => String(x))
          : [],
      },
    };

    lastWarmFounderBrief = composed;
    return {
      ok: true,
      sleepWindowActive: false,
      source: "neon",
      generatedAtUtc: nowIso,
      brief: composed,
    };
  } catch (err) {
    console.warn(
      "[founder-command-brief] Neon read failed:",
      err instanceof Error ? err.message : String(err),
    );
    return {
      ok: true,
      sleepWindowActive: false,
      source: lastWarmFounderBrief ? "warm-cache" : "unavailable",
      generatedAtUtc: nowIso,
      brief: lastWarmFounderBrief,
    };
  }
}
