import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const dbMocks = vi.hoisted(() => ({
  isStubMode: vi.fn<() => boolean>(),
  pickFindMany: vi.fn(),
  packetFindUnique: vi.fn(),
}));

vi.mock("@sports/db", () => ({
  db: {
    pick: { findMany: dbMocks.pickFindMany },
    nbaSealedSlatePacket: { findUnique: dbMocks.packetFindUnique },
  },
  isStubMode: () => dbMocks.isStubMode(),
}));

import {
  getStage5GateStatus,
  prismaStage5PickSource,
  resetNeonStage5GateCacheForTests,
} from "@/lib/packages/stage5-gate";
import {
  loadActiveDkNflPool,
  NFL_ACTIVE_DFS_POOL_PACKET_ID,
  resetDkNflPoolCacheForTests,
  selectPrimaryClassicSlate,
} from "@/lib/fantasy/live-nfl-dfs-store";
import {
  loadPublicNflPostgameFeed,
  NFL_LIVE_SCHEDULE_STANDINGS_PACKET_ID,
  resetPublicFeedNeonOverlayCacheForTests,
} from "@/lib/nfl-postgame/public-feed";

describe("Autonomous Neon Storefront Hydration (Week 14+)", () => {
  const prevSleepFlag = process.env["ENFORCE_NEON_SLEEP_IN_TESTS"];

  beforeEach(() => {
    vi.clearAllMocks();
    process.env["ENFORCE_NEON_SLEEP_IN_TESTS"] = "true";
    dbMocks.isStubMode.mockReturnValue(false);
    dbMocks.pickFindMany.mockResolvedValue([]);
    resetNeonStage5GateCacheForTests();
    resetDkNflPoolCacheForTests();
    resetPublicFeedNeonOverlayCacheForTests();
  });

  afterEach(() => {
    if (prevSleepFlag === undefined) {
      delete process.env["ENFORCE_NEON_SLEEP_IN_TESTS"];
    } else {
      process.env["ENFORCE_NEON_SLEEP_IN_TESTS"] = prevSleepFlag;
    }
    vi.restoreAllMocks();
  });

  it("hydrates Stage-5 gate from Neon nfl_public_sniper_gate_v1_latest in Week 14 and skips DB during sleep window", async () => {
    const w14Now = new Date("2026-12-10T18:00:00Z");
    dbMocks.packetFindUnique.mockResolvedValue({
      payloadJson: {
        schema: "gse.sniper_card.v1",
        status: "ACTIVE",
        unlocked: true,
        plays: [
          {
            id: "w14_min_ne_1",
            gameId: "2026_14_MIN_NE",
            market: "SPREAD",
            isPublished: true,
            result: "PENDING",
            commenceTime: "2026-12-11T01:15:00Z",
            fiveStageReceipt: {
              schemaVersion: "2026-11-13-v1",
              gatePassed: true,
            },
          },
        ],
      },
    });

    const gate = await getStage5GateStatus(prismaStage5PickSource, w14Now);
    expect(gate.checkoutEnabled).toBe(true);
    expect(gate.officialPlayCount).toBeGreaterThanOrEqual(1);
    expect(dbMocks.packetFindUnique).toHaveBeenCalledTimes(1);

    // During 08:30-12:30 UTC Neon sleep window, zero DB queries execute and warm cache serves
    dbMocks.packetFindUnique.mockClear();
    dbMocks.pickFindMany.mockClear();
    const sleepNow = new Date("2026-12-10T10:00:00Z");
    const sleepGate = await getStage5GateStatus(prismaStage5PickSource, sleepNow);
    expect(dbMocks.packetFindUnique).not.toHaveBeenCalled();
    expect(dbMocks.pickFindMany).not.toHaveBeenCalled();
    expect(sleepGate.checkoutEnabled).toBe(true);
  });

  it("hydrates Week 14 DraftKings pool via Neon without hardcoding 157298", async () => {
    const w14Now = new Date("2026-12-10T18:00:00Z");
    dbMocks.packetFindUnique.mockResolvedValue({
      dfsJson: {
        schema: "gse-active-dk-nfl-pool-v1",
        season: 2026,
        week: 14,
        generatedUtc: "2026-12-10T17:50:00Z",
        slates: [
          {
            draftGroupId: 157854,
            slateLabel: "(MIN @ NE)",
            gameType: "Showdown Captain Mode",
            gameCount: 1,
            startDateEst: "2026-12-10T20:15:00",
            contestCount: 500,
            uniquePlayersCount: 54,
          },
          {
            draftGroupId: 157848,
            slateLabel: "(Main Classic)",
            gameType: "Classic",
            gameCount: 12,
            startDateEst: "2026-12-13T13:00:00",
            contestCount: 1200,
            uniquePlayersCount: 624,
          },
        ],
        games: [
          {
            matchup: "TEN @ DET",
            homeTeam: "DET",
            awayTeam: "TEN",
            kickoffUtc: "2026-12-13T18:00:00Z",
            status: "STATUS_SCHEDULED",
            spread: -9.5,
            overUnder: 48.5,
            homeImpliedPts: 29.0,
            awayImpliedPts: 19.5,
            isIndoor: true,
            venue: "Ford Field",
          },
        ],
        players: [
          {
            id: "dk_1214154",
            name: "Jahmyr Gibbs",
            pos: "RB",
            team: "DET",
            opp: "TEN",
            salary: 9700,
            slateIds: [157848],
            status: "S",
            proj: 28.4,
            floor: 18.2,
            ceiling: 41.0,
            projOwn: 0.25,
          },
        ],
      },
    });

    const loaded = await loadActiveDkNflPool(w14Now);
    expect(dbMocks.packetFindUnique).toHaveBeenCalledWith({
      where: { id: NFL_ACTIVE_DFS_POOL_PACKET_ID },
      select: { dfsJson: true },
    });
    expect(loaded.source).toBe("neon");
    expect(loaded.pool.week).toBe(14);
    const primary = selectPrimaryClassicSlate(loaded.pool.slates);
    expect(primary?.draftGroupId).toBe(157848);
  });

  it("overlays Week 14 games, finals, and 16+16 standings onto loadPublicNflPostgameFeed", async () => {
    const fetchSpy = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValue(new Response("not found", { status: 404 }));

    const afc = Array.from({ length: 16 }, (_, i) => ({
      team: `AFC Team ${i + 1}`,
      division: "AFC East",
      conference: "AFC",
      wins: 10 - (i % 5),
      losses: 3 + (i % 5),
      ties: 0,
      winPct: ".769",
      winPctNum: 0.769,
      pf: 310,
      pa: 210,
      pd: 100,
    }));
    const nfc = Array.from({ length: 16 }, (_, i) => ({
      team: `NFC Team ${i + 1}`,
      division: "NFC North",
      conference: "NFC",
      wins: 11 - (i % 5),
      losses: 2 + (i % 5),
      ties: 0,
      winPct: ".846",
      winPctNum: 0.846,
      pf: 340,
      pa: 205,
      pd: 135,
    }));

    dbMocks.packetFindUnique.mockResolvedValue({
      payloadJson: {
        schema: "gse.nfl_live_schedule_standings.v1",
        generatedAtUtc: "2026-12-11T16:00:00Z",
        asOf: "2026-12-11T16:00:00Z",
        season: 2026,
        activeWeek: 14,
        eyebrow: "Active NFL Slate | 2026 Week 14",
        headline: "Week 14 Active Window: TEN @ DET",
        summary: "1 of 14 Week 14 games final; 13 remaining on the active slate.",
        games: [
          {
            day: "Thu",
            date: "2026-12-10",
            timeEt: "8:15 PM ET",
            matchup: "MIN @ NE",
            away: "Minnesota Vikings",
            home: "New England Patriots",
            label: "Thursday Night",
            kickoffIso: "2026-12-11T01:15:00Z",
          },
          {
            day: "Sun",
            date: "2026-12-13",
            timeEt: "1:00 PM ET",
            matchup: "TEN @ DET",
            away: "Tennessee Titans",
            home: "Detroit Lions",
            label: "Sunday Early",
            kickoffIso: "2026-12-13T18:00:00Z",
          },
        ],
        completedResults: {
          "MIN @ NE": {
            scoreLine: "MIN 24 @ NE 20",
            margin: "Minnesota Vikings +4",
          },
        },
        afcStandings: afc,
        nfcStandings: nfc,
      },
    });

    const w14Now = new Date("2026-12-11T18:00:00Z");
    const feed = await loadPublicNflPostgameFeed({ now: w14Now });
    expect(fetchSpy).toHaveBeenCalledTimes(1);
    expect(dbMocks.packetFindUnique).toHaveBeenCalledWith({
      where: { id: NFL_LIVE_SCHEDULE_STANDINGS_PACKET_ID },
      select: { payloadJson: true },
    });
    expect(feed.sourceMode).toBe("neon-live");
    expect(feed.activeWeek).toBe(14);
    expect(feed.activeSlate.games).toHaveLength(2);
    expect(feed.afcStandings).toHaveLength(16);
    expect(feed.nfcStandings).toHaveLength(16);
    expect(feed.completedResultsByMatchup?.["MIN @ NE"]?.scoreLine).toBe("MIN 24 @ NE 20");
  });

  it("revokes Stage-5 checkout and clears warm cache when Neon explicitly returns PASS_ONLY", async () => {
    const activeNow = new Date("2026-12-10T18:00:00Z");
    dbMocks.packetFindUnique.mockResolvedValueOnce({
      payloadJson: {
        schema: "gse.sniper_card.v1",
        status: "ACTIVE",
        unlocked: true,
        plays: [
          {
            id: "w14_min_ne_1",
            gameId: "2026_14_MIN_NE",
            market: "SPREAD",
            isPublished: true,
            result: "PENDING",
            commenceTime: "2026-12-11T01:15:00Z",
            fiveStageReceipt: {
              schemaVersion: "2026-11-13-v1",
              gatePassed: true,
            },
          },
        ],
      },
    });

    const activeGate = await getStage5GateStatus(prismaStage5PickSource, activeNow);
    expect(activeGate.checkoutEnabled).toBe(true);
    expect(activeGate.officialPlayCount).toBe(1);

    dbMocks.packetFindUnique.mockResolvedValueOnce({
      payloadJson: {
        schema: "gse.sniper_card.v1",
        status: "PASS_ONLY",
        unlocked: false,
        plays: [],
      },
    });

    const revokedGate = await getStage5GateStatus(
      prismaStage5PickSource,
      new Date("2026-12-10T18:30:00Z"),
    );
    expect(revokedGate.checkoutEnabled).toBe(false);
    expect(revokedGate.officialPlayCount).toBe(0);

    dbMocks.packetFindUnique.mockClear();
    const sleepRevokedGate = await getStage5GateStatus(
      prismaStage5PickSource,
      new Date("2026-12-11T10:00:00Z"),
    );
    expect(dbMocks.packetFindUnique).not.toHaveBeenCalled();
    expect(sleepRevokedGate.checkoutEnabled).toBe(false);
    expect(sleepRevokedGate.officialPlayCount).toBe(0);
  });
});
