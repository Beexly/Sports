/**
 * PREGAME LANE LAW: a public pass row describes a PREGAME decision, so a fixture
 * that has kicked off leaves the live pass lane at its kickoff.
 *
 * Named 2026-11-28 after reading the live board on a Saturday afternoon. Of 96
 * Zone-2 rows, 57 were games already under way or final — 34 of them college
 * football, every one carrying "Fixture unconfirmed on official ESPN scoreboard
 * schedule" hours after kickoff. ESPN listed all 34; the confirmer had refused
 * them as `event_already_started` and the publisher stored the generic
 * unconfirmed reason for that branch too. Nothing filtered the lane by kickoff,
 * so the board kept advertising finished contests as "held before publication"
 * and pushed the 39 genuinely upcoming fixtures underneath them.
 *
 * Both loaders are pinned here, for the reason this repo keeps rediscovering:
 * the Pass List (`@/lib/board/passes`) and Gated Today (`@/lib/board/state`)
 * describe the SAME fixtures on one page. Gated Today's FALLBACK query already
 * read `commenceTime > now`; its decision lane did not, so one loader disagreed
 * with itself about whether a started game belongs on the board.
 *
 * Every value below is a labelled fixture. No DB, no network.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const mocks = vi.hoisted(() => ({
  gateDecisionFindMany: vi.fn<(args?: unknown) => Promise<unknown[]>>(),
  gateDecisionGroupBy: vi.fn<(args?: unknown) => Promise<unknown[]>>(),
  gameFindMany: vi.fn<(args?: unknown) => Promise<unknown[]>>(),
  pickFindMany: vi.fn<(args?: unknown) => Promise<unknown[]>>(),
}));

vi.mock("@sports/db", () => ({
  db: {
    gateDecision: { findMany: mocks.gateDecisionFindMany, groupBy: mocks.gateDecisionGroupBy },
    game: { findMany: mocks.gameFindMany },
    pick: { findMany: mocks.pickFindMany },
  },
  getSamplePicks: () => [],
  isDemoPicksEnabled: () => false,
  isStubMode: () => false,
}));

vi.mock("@sports/prediction-engine", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@sports/prediction-engine")>();
  return {
    ...actual,
    getReadinessGates: () => ({ isBootstrapMode: false }),
    MODEL_VERSION: "v5.0.0",
    toEdgeIndex: (v: number | null | undefined) =>
      v == null || !Number.isFinite(v) ? null : Math.max(0, Math.min(100, Math.round(v))),
  };
});

import { isPreKickoff, dropKickedOffFixtures } from "@/lib/board/pregame-lane";
import { loadBoardPasses } from "@/lib/board/passes";
import { loadBoardState } from "@/lib/board/state";

const NOW = new Date("2026-11-28T20:51:00.000Z");
/** Michigan @ Ohio State: kicked off 17:00Z, final by the time this was read. */
const STARTED = new Date("2026-11-28T17:00:00.000Z");
/** Jets @ Dolphins, Week 12 Sunday: still ahead of the board clock. */
const UPCOMING = new Date("2026-11-29T18:00:00.000Z");

function game(overrides: Record<string, unknown> = {}): Record<string, unknown> {
  return {
    awayTeamName: "Away Fixture",
    homeTeamName: "Home Fixture",
    currentEdgeIndex: 45,
    bookmakerCoverageMax: 9,
    dataQualityScore: 80,
    commenceTime: UPCOMING,
    updatedAt: NOW,
    sport: { name: "NCAAF", key: "ncaaf" },
    picks: [],
    ...overrides,
  };
}

function decision(overrides: Record<string, unknown> = {}): Record<string, unknown> {
  return {
    id: "dec-fixture",
    gameId: "game-fixture",
    status: "GATED",
    reason: "Fixture reason: edge below threshold",
    reasonCode: "NO_CONVICTION_EDGE",
    edgeIndex: 40,
    confidence: 51,
    modelVersion: "v5.2.7",
    evidenceRefs: null,
    evaluatedAt: new Date("2026-11-28T15:00:00.000Z"),
    game: game(),
    pick: null,
    ...overrides,
  };
}

describe("isPreKickoff", () => {
  it("is true strictly before kickoff and false at or after it", () => {
    expect(isPreKickoff(UPCOMING, NOW)).toBe(true);
    expect(isPreKickoff(NOW, NOW)).toBe(false);
    expect(isPreKickoff(STARTED, NOW)).toBe(false);
  });

  it("fails OPEN on an unknown kickoff rather than hiding a real pass", () => {
    expect(isPreKickoff(null, NOW)).toBe(true);
    expect(isPreKickoff(undefined, NOW)).toBe(true);
    expect(isPreKickoff(new Date(Number.NaN), NOW)).toBe(true);
  });

  it("keeps query order and drops only the started rows", () => {
    const rows = [
      { id: "started", game: { commenceTime: STARTED } },
      { id: "upcoming", game: { commenceTime: UPCOMING } },
    ];
    expect(dropKickedOffFixtures(rows, NOW).map((r) => r.id)).toEqual(["upcoming"]);
  });
});

describe("Pass List carries no kicked-off fixture", () => {
  beforeEach(() => {
    vi.useFakeTimers();
    vi.setSystemTime(NOW);
    for (const fn of Object.values(mocks)) fn.mockReset();
    mocks.gateDecisionGroupBy.mockResolvedValue([]);
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("drops a gated decision whose game has kicked off and keeps the upcoming one", async () => {
    mocks.gateDecisionFindMany.mockResolvedValue([
      decision({
        id: "dec-started",
        gameId: "game-started",
        reason: "Fixture unconfirmed on official ESPN scoreboard schedule",
        game: game({
          awayTeamName: "Michigan Wolverines",
          homeTeamName: "Ohio State Buckeyes",
          commenceTime: STARTED,
        }),
      }),
      decision({
        id: "dec-upcoming",
        gameId: "game-upcoming",
        reason: "Line within market efficiency band; model conviction below publishing threshold",
        game: game({
          awayTeamName: "New York Jets",
          homeTeamName: "Miami Dolphins",
          sport: { name: "NFL", key: "nfl" },
          commenceTime: UPCOMING,
        }),
      }),
    ]);

    const passes = await loadBoardPasses(NOW);

    expect(passes.data.passes.map((p) => p.gameId)).toEqual(["game-upcoming"]);
    // The false claim itself must not survive anywhere in the payload.
    const serialized = JSON.stringify(passes);
    expect(serialized).not.toContain("Fixture unconfirmed on official ESPN scoreboard schedule");
  });

  it("asks the fallback game query for fixtures still ahead of the clock", async () => {
    mocks.gateDecisionFindMany.mockResolvedValue([]);
    mocks.gameFindMany.mockResolvedValue([game()]);

    await loadBoardPasses(NOW);

    const call = mocks.gameFindMany.mock.calls[0]?.[0] as
      | { where?: { commenceTime?: { gt?: Date; lt?: Date } } }
      | undefined;
    expect(call?.where?.commenceTime?.gt?.toISOString()).toBe(NOW.toISOString());
    expect(call?.where?.commenceTime?.lt).toBeInstanceOf(Date);
  });
});

describe("Gated Today carries no kicked-off fixture, but published rows stay", () => {
  beforeEach(() => {
    vi.useFakeTimers();
    vi.setSystemTime(NOW);
    for (const fn of Object.values(mocks)) fn.mockReset();
    mocks.gateDecisionGroupBy.mockResolvedValue([]);
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("suppresses a GATED row on a started game", async () => {
    mocks.gateDecisionFindMany.mockResolvedValue([
      decision({
        id: "dec-started",
        gameId: "game-started",
        game: game({ commenceTime: STARTED }),
      }),
      decision({
        id: "dec-upcoming",
        gameId: "game-upcoming",
        game: game({ commenceTime: UPCOMING }),
      }),
    ]);

    const state = await loadBoardState(NOW);

    expect(state.data.gatedTodayRows.map((r) => r.gameId)).toEqual(["game-upcoming"]);
    expect(state.data.gatedToday).toBe(1);
  });

  it("still shows a PUBLISHED pick on a game that has kicked off", async () => {
    mocks.gateDecisionFindMany.mockResolvedValue([
      decision({
        id: "dec-published",
        gameId: "game-live-pick",
        status: "PUBLISHED",
        reason: "Cleared publish threshold.",
        confidence: 74,
        game: game({ commenceTime: STARTED, picks: [{ id: "pick-live" }] }),
        pick: { selection: "Home Fixture -3.5", confidence: 74, isPublished: true },
      }),
    ]);

    const state = await loadBoardState(NOW);

    expect(state.data.publishedToday.map((r) => r.gameId)).toEqual(["game-live-pick"]);
  });
});