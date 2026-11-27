import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { ReadinessGates } from "@sports/prediction-engine";
// The REAL grader and lock-selection rule (the prediction-engine mock below
// re-exports the actual implementations): the published-terms tests grade
// the row this pipeline actually wrote, so a stubbed grader would only
// prove the stub agrees with itself.
import { calculatePickResult, selectGradingLine } from "@sports/prediction-engine";
import type { FixtureProbe } from "../fixture-confirmation.js";
import { recordSourceSnapshot } from "../source-snapshot.js";

/**
 * Behavioral tests for processSport — the single pick-generation path
 * shared by the data-refresh worker and the admin trigger-refresh route.
 *
 * Pins the documented invariants:
 *   - isBootstrap derives from gates and flows to picks/enrichment/snapshots
 *   - stale data is rejected (freshness gate)
 *   - the CLV lock is set once at creation and never refreshed
 *   - PickSignalSnapshot is immutable (update: {})
 *   - featured promotion respects the gate
 *   - derived history is never fetched when the gate is off
 *   - errors mark the IngestionRun FAILED and return status:"failed"
 */

const mocks = vi.hoisted(() => ({
  // data-ingestion
  circuitState: vi.fn<() => "closed" | "open" | "half_open">(),
  createGalaxySecondBook: vi.fn<() => { bookmakerFor: (g: unknown) => Promise<unknown> } | undefined>(),
  // Header fields mirror the client contract: number | null (null = header absent), usedRequests optional in older fixtures.
  getOdds: vi.fn<
    (sport: string, markets: string[]) => Promise<{ data: unknown[]; remainingRequests: number | null; usedRequests?: number | null }>
  >(),
  validateFreshness: vi.fn<(at: Date) => boolean>(),
  validateOddsFreshness: vi.fn<(odds: unknown[]) => boolean>(),
  freshGameIds: vi.fn<(odds: unknown[]) => Set<string>>(),
  normalizeGames: vi.fn<(events: unknown[]) => unknown[]>(),
  normalizeOdds: vi.fn<(events: unknown[], at: Date) => unknown[]>(),
  enrichGameContext: vi.fn<(args: unknown) => Promise<void>>(),
  getAtsForm: vi.fn<(...args: unknown[]) => Promise<unknown>>(),
  getHeadToHeadForm: vi.fn<(...args: unknown[]) => Promise<unknown>>(),
  // prediction-engine
  scoreGames: vi.fn<(inputs: unknown[], at: Date) => unknown[]>(),
  buildPickSignalSnapshot: vi.fn<(...args: unknown[]) => Record<string, unknown>>(),
  // db
  ingestionRunCreate: vi.fn<(args: unknown) => Promise<{ id: string }>>(),
  ingestionRunUpdate: vi.fn<(args: unknown) => Promise<unknown>>(),
  sportUpsert: vi.fn<(args: unknown) => Promise<{ id: string }>>(),
  // The game writes return the stored names the fixture guard probes with
  // (process-sport selects them); optional here so older cases stay `{ id }`.
  gameUpsert: vi.fn<(args: unknown) => Promise<{ id: string; homeTeamName?: string; awayTeamName?: string }>>(),
  gameFindUnique: vi.fn<(args: unknown) => Promise<unknown>>(),
  gameFindMany: vi.fn<(args: unknown) => Promise<unknown[]>>(),
  gameUpdate: vi.fn<(args: unknown) => Promise<{ id: string; homeTeamName?: string; awayTeamName?: string }>>(),
  oddsCreateMany: vi.fn<(args: unknown) => Promise<{ count: number }>>(),
  pickUpsert: vi.fn<(args: unknown) => Promise<{ id: string }>>(),
  pickCreate: vi.fn<(args: unknown) => Promise<{ id: string }>>(),
  pickUpdateMany: vi.fn<(args: unknown) => Promise<{ count: number }>>(),
  pickFindUnique: vi.fn<(args: unknown) => Promise<{ id: string; result: string; selection?: string; isPublished?: boolean; line?: number } | null>>(),
  // Mint-side supersede of an unpublished PENDING slot-holder (lane B).
  supersedeUnpublished: vi.fn<(db: unknown, args: unknown) => Promise<boolean>>(),
  snapshotUpsert: vi.fn<(args: unknown) => Promise<unknown>>(),
  gateDecisionCreateMany: vi.fn<(args: unknown) => Promise<{ count: number }>>(),
  resolveRundownApiKey: vi.fn<() => string>(),
  // Mirrors RundownFetchResult: `error` is the human note and `rateLimited`
  // the structured 429 signal the cooldown reads (C-278a); `complete` /
  // `failedDays` are the day-span completeness fields the real client
  // reports (a truncated fan-out is incomplete, never silently whole).
  fetchRundownEventsForSport: vi.fn<
    (sport: string, key: string) => Promise<{
      events: unknown[];
      remaining: number | null;
      error?: string;
      rateLimited?: boolean;
      complete: boolean;
      failedDays: readonly string[];
    }>
  >(),
  eventsBelowBookmakerThreshold: vi.fn<(events: unknown[], min?: number) => unknown[]>(),
  mergeBookmakersIntoPrimary: vi.fn<(primary: unknown[], secondary: unknown[], min?: number) => {
    events: unknown[];
    filledGameIds: string[];
    unmatchedSecondary: number;
    skippedWellCovered: number;
  }>(),
  // fixture confirmation guard (C-111): one batch per sport per cycle
  confirmBatch: vi.fn<(sportKey: string, probes: readonly FixtureProbe[]) => Promise<unknown>>(),
  // Recorder only: the real buildIndependentFairValues still runs (see the passthrough mock below).
  independentsInput: vi.fn<(input: unknown) => void>(),
}));

vi.mock("@sports/db", () => ({
  db: {
    ingestionRun: { create: mocks.ingestionRunCreate, update: mocks.ingestionRunUpdate },
    sport: { upsert: mocks.sportUpsert },
    game: {
      upsert: mocks.gameUpsert,
      findUnique: mocks.gameFindUnique,
      findMany: mocks.gameFindMany,
      update: mocks.gameUpdate,
    },
    odds: { createMany: mocks.oddsCreateMany },
    pick: { upsert: mocks.pickUpsert, findUnique: mocks.pickFindUnique, updateMany: mocks.pickUpdateMany, create: mocks.pickCreate },
    pickSignalSnapshot: { upsert: mocks.snapshotUpsert },
    gateDecision: { createMany: mocks.gateDecisionCreateMany },
  },
}));

vi.mock("@sports/data-ingestion", async () => {
  // The fixture guard's real ESPN parser, sport table and page limit, so a
  // test can run the real FixtureConfirmer against an injected board; every
  // other export stays a test double.
  const actual = await vi.importActual<typeof import("@sports/data-ingestion")>("@sports/data-ingestion");
  return {
  parseEspnScoreboardForSeed: actual.parseEspnScoreboardForSeed,
  SHORT_TO_ODDS_SPORT: actual.SHORT_TO_ODDS_SPORT,
  ESPN_SCOREBOARD_LIMIT: actual.ESPN_SCOREBOARD_LIMIT,
  OddsApiClient: vi.fn().mockImplementation(() => ({ getOdds: mocks.getOdds })),
  DataNormalizer: vi.fn().mockImplementation(() => ({
    validateFreshness: mocks.validateFreshness,
    validateOddsFreshness: mocks.validateOddsFreshness,
    freshGameIds: mocks.freshGameIds,
    normalizeGames: mocks.normalizeGames,
    normalizeOdds: mocks.normalizeOdds,
    // The stale rejection path now embeds freshnessDiagnostics() output in its
    // error; the mock must be shape-complete or the TypeError masks the throw.
    freshnessDiagnostics: () => ({
      thresholdHours: 4,
      rows: 1,
      games: 1,
      unparseableRows: 0,
      newestAgeMinutes: 999,
    }),
  })),
  MARKETS: ["h2h", "spreads", "totals"],
  enrichGameContext: mocks.enrichGameContext,
  getAtsForm: mocks.getAtsForm,
  getHeadToHeadForm: mocks.getHeadToHeadForm,
  // Independent fill path (Kalshi / ESPN FPI / team rates) — honest nulls in unit tests.
  getTeamScoringRecords: vi.fn().mockResolvedValue([]),
  getLeagueAverageScored: vi.fn().mockResolvedValue(null),
  KalshiClient: vi.fn().mockImplementation(() => ({
    getFairValue: vi.fn().mockResolvedValue(null),
  })),
  toIndependentFairValue: vi.fn().mockReturnValue({
    source: "kalshi",
    homeFairProb: null,
    awayFairProb: null,
  }),
  sportKeyToPowerIndexLeague: vi.fn().mockReturnValue(null),
  getCachedEspnPowerIndexMap: vi.fn().mockResolvedValue(new Map()),
  lookupTeamFpi: vi.fn().mockReturnValue(null),
  defaultPowerIndexSeason: vi.fn().mockReturnValue(2025),
  sportKeyToKalshiLeagueCode: vi.fn().mockReturnValue(null),
  getSharedClubEloClient: vi.fn(),
  isClubEloSport: vi.fn().mockReturnValue(false),
  isIngestible: vi.fn().mockReturnValue(false),
  isPolymarketIndependentEnabled: vi.fn().mockReturnValue(false),
  // WP-27 step 2: the paid 402 breaker state the pipeline consults before the paid leg.
  getOddsPaymentCircuitBreaker: () => ({ getState: mocks.circuitState }),
  resolveRundownApiKey: mocks.resolveRundownApiKey,
  fetchRundownEventsForSport: mocks.fetchRundownEventsForSport,
  eventsBelowBookmakerThreshold: mocks.eventsBelowBookmakerThreshold,
  mergeBookmakersIntoPrimary: mocks.mergeBookmakersIntoPrimary,
  THIN_FILL_MIN_BOOKMAKERS: 2,
  fetchEspnOddsForSport: vi.fn().mockResolvedValue({ events: [], provider: "espn_public" }),
  // Second book (Kalshi via PredExon) is OFF by default: no catalog, no seam.
  createGalaxySecondBook: mocks.createGalaxySecondBook,
  NFL_PRESEASON_ODDS_KEY: "americanfootball_nfl_preseason",
  NFL_CANONICAL_SPORT_KEY: "americanfootball_nfl",
  isNflPreseasonFetchWindow: vi.fn().mockReturnValue(false),
  remapPreseasonRows: vi.fn().mockReturnValue({ remapped: [], unmatched: 0 }),
  mergeFeedRowsById: vi.fn((primary: unknown[]) => primary),
  fetchEspnInjuries: vi.fn().mockResolvedValue({ injuries: [], count: 0, byTeam: new Map() }),
  getTeamInjuries: vi.fn().mockReturnValue([]),
  fetchNwsWeather: vi.fn().mockResolvedValue(null),
  computeTeamContinuity: vi.fn().mockReturnValue({ olDelta: 0, dlDelta: 0, dbDelta: 0 }),
  resolveOddsApiKey: vi.fn().mockReturnValue("key"),
  oddsApiKeyPresence: vi.fn().mockReturnValue({ present: true, matchedEnv: "THE_ODDS_API_KEY" }),
  rundownApiKeyPresence: vi.fn().mockReturnValue({ present: false, matchedEnv: null }),
  };
});

vi.mock("@sports/prediction-engine", async () => {
  // selectionIsHomeSide is the REAL, canonical (#119) implementation — not a
  // hand-rolled test double — so these tests prove the actual side-resolution
  // boundary logic, not a stand-in for it.
  const actual = await vi.importActual<typeof import("@sports/prediction-engine")>(
    "@sports/prediction-engine",
  );
  return {
    scoreGames: mocks.scoreGames,
    buildPickSignalSnapshot: mocks.buildPickSignalSnapshot,
    selectionIsHomeSide: actual.selectionIsHomeSide,
    // The REAL grader and the REAL lock-selection rule, for the published-terms
    // tests below. Those grade the row this pipeline actually wrote; a stubbed
    // grader would only prove the stub agrees with itself.
    selectGradingLine: actual.selectGradingLine,
    calculatePickResult: actual.calculatePickResult,
    // Independent fair-value builders — null-safe stubs (network off in unit tests).
    isPoissonValidSport: actual.isPoissonValidSport ?? (() => false),
    poissonIndependentFairValue: vi.fn().mockReturnValue(null),
    fitEloRatingsFromResults: vi.fn().mockReturnValue(new Map()),
    eloFairValueFromRatings: vi.fn().mockReturnValue(null),
    powerIndexToIndependentFairValue: vi.fn().mockReturnValue(null),
  };
});

vi.mock("../source-snapshot.js", () => ({
  recordSourceSnapshot: vi.fn().mockResolvedValue(undefined),
}));

// The supersede void is exercised against its own unit suite
// (supersede-unpublished-pick.test.ts); here it is a spy so the write-loop
// branch tests pin WHO calls it and what the loop does with the answer.
vi.mock("../supersede-unpublished-pick.js", () => ({
  supersedeUnpublishedPendingPick: mocks.supersedeUnpublished,
  SUPERSEDED_UNPUBLISHED_RCA_CODE: "STALE_UNPUBLISHED_SUPERSEDED",
  SUPERSEDE_EVENT_SCHEMA_VERSION: 1,
  SUPERSEDE_ACTOR: "system:ingestion:process-sport",
}));

// The confirmer's fetch is replaced; the pure helpers stay real. The batch
// contract itself is unit-tested in fixture-confirmation.test.ts.
vi.mock("../fixture-confirmation.js", async () => {
  const actual = await vi.importActual<typeof import("../fixture-confirmation.js")>(
    "../fixture-confirmation.js",
  );
  return {
    ...actual,
    FixtureConfirmer: vi.fn().mockImplementation(() => ({ confirmBatch: mocks.confirmBatch })),
  };
});

// Passthrough: records the input every game hands the independent builder,
// then runs the real function, so the kickoff it sees can be asserted.
vi.mock("../build-independent-fair-values.js", async () => {
  const actual = await vi.importActual<typeof import("../build-independent-fair-values.js")>(
    "../build-independent-fair-values.js",
  );
  const recorded: typeof actual.buildIndependentFairValues = (input, eloCache) => {
    mocks.independentsInput(input);
    return actual.buildIndependentFairValues(input, eloCache);
  };
  return { ...actual, buildIndependentFairValues: recorded };
});

import { processSport, pickSelectionSide } from "../process-sport.js";
import { resetRundownCooldowns } from "../rundown-thin-fill.js";
import { fetchEspnOddsForSport, isNflPreseasonFetchWindow } from "@sports/data-ingestion";

/** Default guard behaviour for these tests: every probe is listed on the board. */
function confirmAll(_sportKey: string, probes: readonly { id: string }[]): Promise<unknown> {
  return Promise.resolve({
    status: "ok",
    eventsOnBoard: probes.length,
    byGameId: new Map(
      probes.map((p) => [p.id, { status: "confirmed", event: { externalId: `espn:test:${p.id}` }, correctedCommenceTime: null }]),
    ),
  });
}

const SPORT = { key: "americanfootball_nfl", name: "NFL", displayName: "NFL" } as const;

/**
 * Kickoff fixtures are RELATIVE to real now, not a fixed calendar day.
 *
 * The suite used to anchor every game on a fixed day in June 2026, which has
 * since gone past — and the C-299 kickoff guard refuses a game whose kickoff is
 * not ahead of the run clock, so a rotted fixture would have read as "in play"
 * and silently emptied the board these tests assert on. K is six hours out
 * (inside the quiet-board horizon, like the espnBoard fixture below); every
 * other clock is an offset from K, preserving the original relationships.
 */
// Pinned to the next 16:00 UTC at least six hours out (noon Eastern in
// summer, 11:00 in winter): every offset below then falls on ONE calendar
// date in both UTC and Eastern, so FixtureConfirmer issues one scoreboard
// request per probe day. A bare `now + 6h` put kickoff between 00:00 and
// 04:00 UTC for part of every day, where the UTC and Eastern date keys
// differ and the confirmer legitimately fetches two days; the "exactly one
// request" assertion then failed on the clock, not the code.
const K_MS = (() => {
  const earliest = Date.now() + 6 * 3_600_000;
  const d = new Date(earliest);
  d.setUTCHours(16, 0, 0, 0);
  if (d.getTime() < earliest) d.setUTCDate(d.getUTCDate() + 1);
  return d.getTime();
})();
const at = (offsetMs: number) => new Date(K_MS + offsetMs).toISOString();
/** kickoff */ const T_KICKOFF = at(0);
/** two hours before kickoff */ const T_RUN_AT = at(-2 * 3_600_000);
/** four hours before kickoff — a contest already under way */ const T_STARTED = at(-4 * 3_600_000);
/** ESPN's corrected clock, 2.5h after the feed's */ const T_CORRECTED = at(2.5 * 3_600_000);
/** five minutes after kickoff */ const T_KICKOFF_P5 = at(5 * 60_000);
/** six hours ten minutes after kickoff */ const T_LATE = at(6 * 3_600_000 + 10 * 60_000);
/** two hours before kickoff (twin row) */ const T_TWIN_EARLY = at(-2 * 3_600_000);
/** two hours after kickoff (twin row) */ const T_TWIN_LATE = at(2 * 3_600_000);
const MLB = { key: "baseball_mlb", name: "MLB", displayName: "MLB" } as const;
/** Inside the 72h board window, measured from real now (fixtures must not rot). */
const KICKOFF_IN_WINDOW = new Date(Date.now() + 6 * 3600 * 1000).toISOString();

function gates(overrides: Partial<ReadinessGates> = {}): ReadinessGates {
  return {
    canPersistCanonicalHistory: true,
    canUseDerivedHistory: true,
    canPromoteFeaturedPicks: true,
    canLearnFromOutcomes: true,
    isBootstrapMode: false,
    minDataQualityForGameLog: 60,
    ...overrides,
  } as unknown as ReadinessGates;
}

function normalizedGame(overrides: Record<string, unknown> = {}): Record<string, unknown> {
  return {
    externalId: "ext-1",
    homeTeam: "Chiefs",
    awayTeam: "Bills",
    commenceTime: new Date(T_KICKOFF),
    ...overrides,
  };
}

function scoredPick(overrides: Record<string, unknown> = {}): Record<string, unknown> {
  return {
    gameId: "game-1",
    pickType: "SPREAD",
    selection: "Chiefs -3.5",
    line: -3.5,
    confidence: 72,
    edgeScore: 61,
    consensusPct: 64,
    bookmakerCount: 8,
    tier: "PREMIUM",
    pickGrade: "SOLID_PLAY",
    riskLevel: "MODERATE",
    reasoning: "Line value against the market consensus.",
    reasoningShort: "Line value.",
    factorBreakdown: { dataQualityScore: 82 },
    modelVersion: "v5.0.0",
    dataFreshnessAt: new Date(),
    ...overrides,
  };
}

describe("processSport", () => {
  beforeEach(() => {
    for (const mock of Object.values(mocks)) mock.mockReset();

    mocks.ingestionRunCreate.mockResolvedValue({ id: "run-1" });
    mocks.ingestionRunUpdate.mockResolvedValue({});
    mocks.getOdds.mockResolvedValue({ data: [{ raw: true }], remainingRequests: 400 });
    mocks.validateFreshness.mockReturnValue(true);
    mocks.validateOddsFreshness.mockReturnValue(true);
    mocks.freshGameIds.mockReturnValue(new Set());
    mocks.normalizeGames.mockReturnValue([normalizedGame()]);
    mocks.normalizeOdds.mockReturnValue([]);
    mocks.sportUpsert.mockResolvedValue({ id: "sport-1" });
    // The stored names come back from the write (process-sport selects them).
    mocks.gameUpsert.mockResolvedValue({ id: "game-1", homeTeamName: "Chiefs", awayTeamName: "Bills" });
    mocks.gameFindUnique.mockResolvedValue({ id: "game-1" });
    mocks.gameFindMany.mockResolvedValue([]);
    mocks.gameUpdate.mockResolvedValue({ id: "game-1", homeTeamName: "Chiefs", awayTeamName: "Bills" });
    mocks.enrichGameContext.mockResolvedValue(undefined);
    mocks.getAtsForm.mockResolvedValue(null);
    mocks.getHeadToHeadForm.mockResolvedValue(null);
    mocks.scoreGames.mockReturnValue([scoredPick()]);
    mocks.pickUpsert.mockResolvedValue({ id: "pick-1" });
    mocks.pickCreate.mockResolvedValue({ id: "pick-1" });
    mocks.pickUpdateMany.mockResolvedValue({ count: 0 });
    mocks.oddsCreateMany.mockResolvedValue({ count: 0 });
    // Default: no existing pick → the create/update upsert path runs as before.
    mocks.pickFindUnique.mockResolvedValue(null);
    // Default: the supersede void succeeds when the write loop reaches it.
    mocks.supersedeUnpublished.mockResolvedValue(true);
    mocks.buildPickSignalSnapshot.mockReturnValue({ pickId: "pick-1" });
    mocks.snapshotUpsert.mockResolvedValue({});
    mocks.gateDecisionCreateMany.mockResolvedValue({ count: 1 });
    mocks.circuitState.mockReturnValue("closed");
    mocks.createGalaxySecondBook.mockReturnValue(undefined);
    mocks.resolveRundownApiKey.mockReturnValue("");
    mocks.fetchRundownEventsForSport.mockResolvedValue({
      events: [],
      remaining: null,
      complete: true,
      failedDays: [],
    });
    mocks.eventsBelowBookmakerThreshold.mockImplementation((events: unknown[], min = 2) =>
      (events as { bookmakers?: unknown[] }[]).filter((e) => (e.bookmakers?.length ?? 0) < min),
    );
    mocks.mergeBookmakersIntoPrimary.mockImplementation((primary: unknown[]) => ({
      events: primary,
      filledGameIds: [],
      unmatchedSecondary: 0,
      skippedWellCovered: 0,
    }));
    mocks.confirmBatch.mockImplementation(confirmAll);
    // Default provider selection: the paid Odds API leg is explicit opt-in
    // (ODDS_PROVIDER=odds-api or the-odds-api). Every paid-path test below
    // runs under it.
    process.env["ODDS_PROVIDER"] = "odds-api";
    // The 429 cooldown is module state in a long-lived worker; each test starts
    // from a clean one or the previous test's back-off leaks into this one.
    resetRundownCooldowns();
  });
  afterEach(() => {
    delete process.env["ODDS_PROVIDER"];
  });

  describe("fixture confirmation guard (C-111)", () => {
    it("generates no pick for a game the day's ESPN scoreboard does not list, and skips it before scoring", async () => {
      mocks.confirmBatch.mockResolvedValue({
        status: "ok",
        eventsOnBoard: 68,
        byGameId: new Map([["game-1", { status: "not_listed" }]]),
      });
      const warn = vi.spyOn(console, "warn").mockImplementation(() => {});

      const result = await processSport(SPORT, "key", gates());

      expect(mocks.confirmBatch).toHaveBeenCalledTimes(1);
      expect(mocks.confirmBatch).toHaveBeenCalledWith(
        SPORT.key,
        [expect.objectContaining({ id: "game-1", homeTeamName: "Chiefs", awayTeamName: "Bills" })],
      );
      // Scoring never sees the phantom game, so no pick can be created or refreshed.
      expect(mocks.scoreGames).toHaveBeenCalledWith([], expect.any(Date));
      expect(mocks.pickCreate).not.toHaveBeenCalled();
      expect(mocks.pickUpdateMany).not.toHaveBeenCalled();
      expect(result).toMatchObject({ status: "success", games: 1 });
      expect(warn.mock.calls.some((c) => /fixture not listed/.test(String(c[0])) && /game-1/.test(String(c[0])))).toBe(true);
      warn.mockRestore();
    });

    it("generates no pick and writes no correction when the board lists the fixture but its ESPN kickoff has already passed", async () => {
      // A stale future row matched an event that started 2h before the run:
      // the confirmer reports event_already_started, never a correction.
      mocks.confirmBatch.mockResolvedValue({
        status: "ok",
        eventsOnBoard: 1,
        byGameId: new Map([
          [
            "game-1",
            {
              status: "event_already_started",
              event: { externalId: "espn:nfl:1", commenceTime: new Date(T_STARTED) },
            },
          ],
        ]),
      });
      const warn = vi.spyOn(console, "warn").mockImplementation(() => {});

      const result = await processSport(SPORT, "key", gates());

      expect(mocks.scoreGames).toHaveBeenCalledWith([], expect.any(Date));
      expect(mocks.pickCreate).not.toHaveBeenCalled();
      expect(mocks.pickUpdateMany).not.toHaveBeenCalled();
      const corrections = mocks.gameUpdate.mock.calls.filter(
        (c) => Object.keys((c[0] as { data: Record<string, unknown> }).data).join() === "commenceTime",
      );
      expect(corrections).toHaveLength(0);
      expect(result).toMatchObject({ status: "success", games: 1, picks: 0 });
      expect(warn.mock.calls.some((c) => /fixture already started/.test(String(c[0])) && /game-1/.test(String(c[0])))).toBe(true);
      expect(warn.mock.calls.some((c) => /fixture not listed/.test(String(c[0])))).toBe(false);
      warn.mockRestore();
    });

    it("probes the guard with the names the row stores, not the feed's city-only names (real confirmer, MLB)", async () => {
      // Feed says "New York"; the row keeps "New York Yankees" through the
      // plain-upsert name guard. The board lists the Yankees AND the Mets that
      // day, so a bare "New York" is an ambiguous city the matcher refuses;
      // the stored name confirms. ESPN-shaped TEST FIXTURE, injected fetch.
      const MLB = { key: "baseball_mlb", name: "MLB", displayName: "MLB" } as const;
      const kickoff = new Date(T_KICKOFF);
      const runAt = new Date(T_RUN_AT);
      mocks.gameFindUnique.mockImplementation(async (args: unknown) => {
        const where = (args as { where?: { externalId?: string; id?: string } }).where;
        return where?.externalId === "odds-api-1"
          ? {
              id: "game-1",
              externalId: "odds-api-1",
              sportId: "sport-1",
              homeTeamName: "New York Yankees",
              awayTeamName: "Tampa Bay Rays",
              commenceTime: kickoff,
              mergedIntoGameId: null,
            }
          : { id: "game-1" };
      });
      mocks.normalizeGames.mockReturnValue([
        normalizedGame({ externalId: "odds-api-1", homeTeam: "New York", awayTeam: "Tampa Bay Rays", commenceTime: kickoff }),
      ]);
      // The upsert returns what it wrote: the guarded (longer) names.
      mocks.gameUpsert.mockImplementation(async (args: unknown) => {
        const update = (args as { update: { homeTeamName: string; awayTeamName: string } }).update;
        return { id: "game-1", homeTeamName: update.homeTeamName, awayTeamName: update.awayTeamName };
      });
      const espnEvent = (id: string, date: string, home: string, away: string): Record<string, unknown> => ({
        id,
        date,
        status: { type: { state: "pre", completed: false } },
        competitions: [{ competitors: [
          { homeAway: "home", team: { displayName: home } },
          { homeAway: "away", team: { displayName: away } },
        ] }],
      });
      const board = {
        events: [
          espnEvent("501", T_KICKOFF_P5, "New York Yankees", "Tampa Bay Rays"),
          espnEvent("502", T_LATE, "New York Mets", "Atlanta Braves"),
        ],
      };
      const espnFetch = vi.fn<(url: string) => Promise<Response>>(
        async () => new Response(JSON.stringify(board), { status: 200, headers: { "content-type": "application/json" } }),
      );
      const actual = await vi.importActual<typeof import("../fixture-confirmation.js")>("../fixture-confirmation.js");
      const confirmer = new actual.FixtureConfirmer({ fetchImpl: espnFetch as unknown as typeof fetch, now: runAt });
      mocks.confirmBatch.mockImplementation((sportKey, probes) => confirmer.confirmBatch(sportKey, probes));

      const result = await processSport(MLB, "key", gates());

      expect(mocks.gameUpsert).toHaveBeenCalledWith(
        expect.objectContaining({
          where: { externalId: "odds-api-1" },
          update: expect.objectContaining({ homeTeamName: "New York Yankees", awayTeamName: "Tampa Bay Rays" }),
          select: expect.objectContaining({ homeTeamName: true, awayTeamName: true }),
        }),
      );
      expect(mocks.confirmBatch).toHaveBeenCalledWith(
        "baseball_mlb",
        [expect.objectContaining({ id: "game-1", homeTeamName: "New York Yankees", awayTeamName: "Tampa Bay Rays" })],
      );
      expect(espnFetch).toHaveBeenCalledTimes(1);
      // The board is fetched for the probe's own date. Derived from the same
      // relative clock as the fixture, not a hard-coded day, so this cannot rot.
      const probeDay = new Date(T_KICKOFF).toISOString().slice(0, 10).replace(/-/g, "");
      expect(String(espnFetch.mock.calls[0]![0])).toContain(
        `/baseball/mlb/scoreboard?dates=${probeDay}`,
      );
      expect(mocks.pickCreate).toHaveBeenCalledTimes(1);
      expect(result).toMatchObject({ status: "success", games: 1, picks: 1 });
      // Control on the same cached board: the feed's own name is refused.
      const withFeedName = await confirmer.confirmBatch("baseball_mlb", [
        { id: "game-1", homeTeamName: "New York", awayTeamName: "Tampa Bay Rays", commenceTime: kickoff },
      ]);
      expect(withFeedName.status).toBe("ok");
      if (withFeedName.status === "ok") expect(withFeedName.byGameId.get("game-1")).toEqual({ status: "not_listed" });
      expect(espnFetch).toHaveBeenCalledTimes(1);
    });

    it("skips pick generation for the whole sport this cycle when the scoreboard fetch fails (fail-closed)", async () => {
      mocks.confirmBatch.mockResolvedValue({ status: "fetch_failed", error: "espn nfl 20260612 HTTP 503" });
      mocks.normalizeOdds.mockReturnValue([
        { gameExternalId: "ext-1", bookmaker: "a", market: "SPREADS", spread: -3 },
      ]);
      mocks.freshGameIds.mockReturnValue(new Set(["ext-1"]));
      mocks.oddsCreateMany.mockResolvedValue({ count: 1 });
      const warn = vi.spyOn(console, "warn").mockImplementation(() => {});

      const result = await processSport(SPORT, "key", gates());

      expect(mocks.scoreGames).toHaveBeenCalledWith([], expect.any(Date));
      expect(mocks.pickCreate).not.toHaveBeenCalled();
      expect(mocks.pickUpdateMany).not.toHaveBeenCalled();
      // Odds rows are still archived; only pick generation is gated.
      expect(mocks.oddsCreateMany).toHaveBeenCalledTimes(1);
      expect(result).toMatchObject({ status: "success", picks: 0, note: "fixture_scoreboard_unavailable" });
      expect(warn.mock.calls.some((c) => /fixture scoreboard unavailable/.test(String(c[0])) && /HTTP 503/.test(String(c[0])))).toBe(true);
      warn.mockRestore();
    });

    it("keeps the fixture-scoreboard failure as the note even when the cycle also inserted no odds", async () => {
      // Default mocks insert zero odds rows, which would otherwise produce an
      // emptiness note; the fail-closed reason must win.
      mocks.confirmBatch.mockResolvedValue({ status: "fetch_failed", error: "espn nfl 20260612 HTTP 503" });
      const warn = vi.spyOn(console, "warn").mockImplementation(() => {});

      const result = await processSport(SPORT, "key", gates());

      expect(result).toMatchObject({ status: "success", picks: 0, oddsInserted: 0, note: "fixture_scoreboard_unavailable" });
      warn.mockRestore();
    });

    it("leaves a listed fixture unaffected (happy path still creates the pick)", async () => {
      const result = await processSport(SPORT, "key", gates());
      expect(result).toMatchObject({ status: "success", games: 1, picks: 1 });
      expect(mocks.pickCreate).toHaveBeenCalledTimes(1);
      // No commenceTime-only correction write (the identity path's name+time update is unrelated).
      const corrections = mocks.gameUpdate.mock.calls.filter(
        (c) => Object.keys((c[0] as { data: Record<string, unknown> }).data).join() === "commenceTime",
      );
      expect(corrections).toHaveLength(0);
    });

    it("applies ESPN's kickoff to a confirmed old row when the batch carries a correction", async () => {
      const corrected = new Date(T_CORRECTED);
      mocks.confirmBatch.mockResolvedValue({
        status: "ok",
        eventsOnBoard: 1,
        byGameId: new Map([
          ["game-1", { status: "confirmed", event: { externalId: "espn:nfl:1" }, correctedCommenceTime: corrected }],
        ]),
      });

      const result = await processSport(SPORT, "key", gates());

      expect(mocks.gameUpdate).toHaveBeenCalledWith({
        where: { id: "game-1" },
        data: { commenceTime: corrected },
      });
      expect(result).toMatchObject({ status: "success", picks: 1 });
      // The corrected kickoff is the one every same-cycle consumer reads: the
      // enrichment call, the independent fair-value builder and the OddsInput
      // the scorer receives. None of them may keep the stale feed time.
      expect(mocks.enrichGameContext).toHaveBeenCalledWith(
        expect.objectContaining({ gameId: "game-1", commenceTime: corrected }),
      );
      expect(mocks.independentsInput).toHaveBeenCalledWith(
        expect.objectContaining({ homeTeam: "Chiefs", awayTeam: "Bills", commenceTime: corrected }),
      );
      expect(mocks.scoreGames).toHaveBeenCalledWith(
        [expect.objectContaining({ gameId: "game-1", commenceTime: corrected })],
        expect.any(Date),
      );
    });

    it("keeps the feed kickoff in the row and in every input when the correction write fails", async () => {
      const feedTime = new Date(T_KICKOFF);
      const corrected = new Date(T_CORRECTED);
      mocks.confirmBatch.mockResolvedValue({
        status: "ok",
        eventsOnBoard: 1,
        byGameId: new Map([
          ["game-1", { status: "confirmed", event: { externalId: "espn:nfl:1" }, correctedCommenceTime: corrected }],
        ]),
      });
      // Only the commenceTime-only correction write fails; the identity path's
      // name+time update (unrelated, feed time) still succeeds.
      const isCorrection = (args: unknown): boolean =>
        Object.keys((args as { data: Record<string, unknown> }).data).join() === "commenceTime";
      mocks.gameUpdate.mockImplementation(async (args: unknown) => {
        if (isCorrection(args)) throw new Error("fixture: connection reset");
        return { id: "game-1" };
      });
      const warn = vi.spyOn(console, "warn").mockImplementation(() => {});

      const result = await processSport(SPORT, "key", gates());

      // The correction was attempted once and failed; the row keeps the feed time.
      const corrections = mocks.gameUpdate.mock.calls.filter((c) => isCorrection(c[0]));
      expect(corrections).toHaveLength(1);
      expect(corrections[0]![0]).toEqual({
        where: { id: "game-1" },
        data: { commenceTime: corrected },
      });
      expect(warn.mock.calls.some((c) => /commenceTime correction failed/.test(String(c[0])) && /connection reset/.test(String(c[0])))).toBe(true);
      // Every consumer stays on the feed time, consistently with the row.
      expect(mocks.enrichGameContext).toHaveBeenCalledWith(
        expect.objectContaining({ gameId: "game-1", commenceTime: feedTime }),
      );
      expect(mocks.independentsInput).toHaveBeenCalledWith(
        expect.objectContaining({ commenceTime: feedTime }),
      );
      expect(mocks.scoreGames).toHaveBeenCalledWith(
        [expect.objectContaining({ gameId: "game-1", commenceTime: feedTime })],
        expect.any(Date),
      );
      // The pick still ships: a failed schedule correction is not a reason to sit.
      expect(result).toMatchObject({ status: "success", picks: 1 });
      warn.mockRestore();
    });
  });

  describe("WP-27 keyless Galaxy/ESPN path (C-104)", () => {
    // The ESPN fetch double lives in the module mock, not in `mocks`, so the
    // global mockReset never touches it: clear its call log per test.
    beforeEach(() => vi.mocked(fetchEspnOddsForSport).mockClear());

    const espnBoard = (books: readonly string[] = ["espn_public", "kalshi"]) => ({
      provider: "espn_public" as const,
      events: [
        {
          id: "espn:americanfootball_nfl:401",
          sport_key: "americanfootball_nfl",
          sport_title: "NFL",
          // Within 24h of real now — a stale fixture date trips the quiet-board
          // carve-out and the run is skipped before any persistence.
          commence_time: new Date(Date.now() + 6 * 3600 * 1000).toISOString(),
          home_team: "Chiefs",
          away_team: "Bills",
          bookmakers: books.map((key) => ({ key, title: key, markets: [] })),
        },
      ],
    });
    const oneOddsRow = () => [
      {
        gameExternalId: "ext-1",
        bookmaker: "espn_public",
        market: "SPREADS",
        spread: -3,
        fetchedAt: new Date(),
        bookmakerLastUpdate: new Date(),
      },
    ];

    it("unpaid path: a two-book Galaxy/ESPN board is used BEFORE Rundown and persists odds", async () => {
      // Key absent → paid fetch skipped; ESPN+Kalshi board fully covered →
      // Rundown must not be consulted, and the rows flow through normalize+persist.
      mocks.resolveRundownApiKey.mockReturnValue("rundown-key");
      vi.mocked(fetchEspnOddsForSport).mockResolvedValueOnce(espnBoard());
      mocks.normalizeOdds.mockReturnValue(oneOddsRow());
      // Fresh upstream odds for the game — the default empty set reads as
      // "every game stale" and diverts the run into the quiet-board skip.
      mocks.freshGameIds.mockReturnValue(new Set(["ext-1"]));

      const res = await processSport(SPORT, "", gates());

      expect(vi.mocked(fetchEspnOddsForSport).mock.calls[0]?.[0]).toBe("americanfootball_nfl");
      expect(mocks.getOdds).not.toHaveBeenCalled();
      expect(mocks.fetchRundownEventsForSport).not.toHaveBeenCalled();
      expect(mocks.oddsCreateMany).toHaveBeenCalled();
      expect(res.status).not.toBe("failed");
      // Zero paid requests: the envelope carries no paid accounting at all.
      expect(res.paidRequestCount).toBeUndefined();
    });

    it("unpaid path, single-book ESPN board: Rundown is only a thin-fill bridge (C-103), the board stays espn_public", async () => {
      mocks.resolveRundownApiKey.mockReturnValue("rundown-key");
      vi.mocked(fetchEspnOddsForSport).mockResolvedValueOnce(espnBoard(["espn_public"]));
      mocks.normalizeOdds.mockReturnValue(oneOddsRow());
      mocks.freshGameIds.mockReturnValue(new Set(["ext-1"]));

      await processSport(SPORT, "", gates());

      expect(mocks.getOdds).not.toHaveBeenCalled();
      // Thin-fill (merge into the ESPN primary), never a full replace of the board.
      expect(mocks.fetchRundownEventsForSport).toHaveBeenCalledTimes(1);
      expect(mocks.mergeBookmakersIntoPrimary).toHaveBeenCalledTimes(0);
      expect(mocks.oddsCreateMany).toHaveBeenCalled();
    });

    it("hands the per-cycle second book (Kalshi via PredExon) to the keyless fetch, one catalog per sport per cycle", async () => {
      const catalog = { bookmakerFor: vi.fn(async () => null) };
      mocks.createGalaxySecondBook.mockReturnValue(catalog);
      vi.mocked(fetchEspnOddsForSport).mockResolvedValueOnce(espnBoard());
      mocks.normalizeOdds.mockReturnValue(oneOddsRow());
      mocks.freshGameIds.mockReturnValue(new Set(["ext-1"]));

      await processSport(SPORT, "", gates());

      expect(mocks.createGalaxySecondBook).toHaveBeenCalledTimes(1);
      expect(vi.mocked(fetchEspnOddsForSport).mock.calls[0]?.[1]).toEqual({ secondBook: catalog });
    });

    it("paid circuit OPEN: skips the paid leg entirely and takes the keyless path (no phantom paid request)", async () => {
      mocks.circuitState.mockReturnValue("open");
      vi.mocked(fetchEspnOddsForSport).mockResolvedValueOnce(espnBoard());
      mocks.normalizeOdds.mockReturnValue(oneOddsRow());
      mocks.freshGameIds.mockReturnValue(new Set(["ext-1"]));
      const warn = vi.spyOn(console, "warn").mockImplementation(() => {});

      const res = await processSport(SPORT, "real-paid-key", gates());

      expect(mocks.getOdds).not.toHaveBeenCalled();
      expect(fetchEspnOddsForSport).toHaveBeenCalledTimes(1);
      expect(mocks.oddsCreateMany).toHaveBeenCalled();
      expect(res.status).not.toBe("failed");
      expect(res.paidRequestCount).toBeUndefined();
      expect(warn.mock.calls.some((c) => /payment circuit open/.test(String(c[0])))).toBe(true);
      warn.mockRestore();
    });

    it("paid circuit OPEN must not relabel a board the keyless path already fetched (espn_public stays espn_public)", async () => {
      // Regression: the open-circuit block used to overwrite `espn_public` with
      // `paid-circuit-open` even when ESPN had already returned the board. That
      // made the freshness gate treat ESPN rows (no upstream last_update) as
      // stale, failing the whole run with "unparseableTimestamps=N".
      mocks.circuitState.mockReturnValue("open");
      vi.mocked(fetchEspnOddsForSport).mockResolvedValueOnce(espnBoard());
      mocks.normalizeOdds.mockReturnValue(oneOddsRow());
      mocks.freshGameIds.mockReturnValue(new Set(["ext-1"]));
      const warn = vi.spyOn(console, "warn").mockImplementation(() => {});

      await processSport(SPORT, "real-paid-key", gates());

      const snapshot = vi.mocked(recordSourceSnapshot).mock.calls.at(-1)?.[0] as
        | { provider?: string }
        | undefined;
      expect(snapshot?.provider).toBe("espn_public");
      expect(mocks.getOdds).not.toHaveBeenCalled();
      warn.mockRestore();
    });

    it("ESPN-first: the keyless path runs BEFORE the paid leg; paid follows only on empty ESPN (paid provider selected, circuit closed)", async () => {
      mocks.circuitState.mockReturnValue("closed");
      await processSport(SPORT, "real-paid-key", gates());
      expect(vi.mocked(fetchEspnOddsForSport)).toHaveBeenCalledTimes(1);
      expect(mocks.getOdds).toHaveBeenCalledTimes(1);
      const espnOrder = vi.mocked(fetchEspnOddsForSport).mock.invocationCallOrder[0]!;
      const paidOrder = mocks.getOdds.mock.invocationCallOrder[0]!;
      expect(espnOrder).toBeLessThan(paidOrder);
    });

    it("paid empty AND keyless empty: Rundown is consulted only after the Galaxy/ESPN attempt", async () => {
      mocks.getOdds.mockResolvedValue({ data: [], remainingRequests: 400 });
      mocks.resolveRundownApiKey.mockReturnValue("rundown-key");
      vi.mocked(fetchEspnOddsForSport).mockResolvedValueOnce({ events: [], provider: "espn_public", error: "espn odds empty" });

      await processSport(SPORT, "real-paid-key", gates());

      expect(fetchEspnOddsForSport).toHaveBeenCalledTimes(1);
      expect(mocks.fetchRundownEventsForSport).toHaveBeenCalledTimes(1);
      const espnOrder = vi.mocked(fetchEspnOddsForSport).mock.invocationCallOrder[0]!;
      const rundownOrder = mocks.fetchRundownEventsForSport.mock.invocationCallOrder[0]!;
      expect(espnOrder).toBeLessThan(rundownOrder);
    });
  });

  it("does not call Rundown when every primary event already has two books", async () => {
    mocks.resolveRundownApiKey.mockReturnValue("rundown-key");
    mocks.getOdds.mockResolvedValue({
      data: [
        {
          id: "odds-1",
          home_team: "Chiefs",
          away_team: "Bills",
          commence_time: KICKOFF_IN_WINDOW,
          bookmakers: [{ key: "fanduel" }, { key: "betmgm" }],
        },
      ],
      remainingRequests: 400,
    });

    await processSport(SPORT, "key", gates());

    expect(mocks.fetchRundownEventsForSport).not.toHaveBeenCalled();
  });

  it("calls Rundown only to thin-fill when a primary event has one book", async () => {
    mocks.resolveRundownApiKey.mockReturnValue("rundown-key");
    const primary = {
      id: "odds-1",
      home_team: "Chiefs",
      away_team: "Bills",
      // Relative to real now: the thin-fill gate refuses to spend a rationed
      // Rundown data point on a slate outside the board window.
      commence_time: KICKOFF_IN_WINDOW,
      bookmakers: [{ key: "fanduel" }],
    };
    const secondary = {
      id: "rundown-1",
      home_team: "Chiefs",
      away_team: "Bills",
      commence_time: KICKOFF_IN_WINDOW,
      bookmakers: [{ key: "betmgm" }],
    };
    mocks.getOdds.mockResolvedValue({ data: [primary], remainingRequests: 400 });
    mocks.fetchRundownEventsForSport.mockResolvedValue({
      events: [secondary],
      remaining: 19,
      complete: true,
      failedDays: [],
    });
    mocks.mergeBookmakersIntoPrimary.mockReturnValue({
      events: [{ ...primary, bookmakers: [{ key: "fanduel" }, { key: "betmgm" }] }],
      filledGameIds: ["odds-1"],
      unmatchedSecondary: 0,
      skippedWellCovered: 0,
    });

    await processSport(SPORT, "key", gates());

    expect(mocks.fetchRundownEventsForSport).toHaveBeenCalledTimes(1);
    expect(mocks.fetchRundownEventsForSport).toHaveBeenCalledWith(SPORT.key, "rundown-key");
    expect(mocks.mergeBookmakersIntoPrimary).toHaveBeenCalledWith([primary], [secondary], 2);
  });

  /**
   * C-278a — the thin-fill has to survive the whole day, not just the first
   * cycle. TheRundown's free tier is 20k data-points; production logged
   * `rundown empty (2d): HTTP 429 rate_limited` on EVERY cycle for all four
   * in-season sports because our own cadence burned the quota by morning.
   */
  /**
   * Lane B (2026-09-20) — the write loop's remedy for an UNPUBLISHED PENDING
   * slot-holder. Measured on production: 30 of 30 NFL Week 3 SPREAD/TOTAL
   * picks were isPublished=false (stale-pick policy) while all three scoring
   * gates passed on every game, because unpublish is never undone, the refresh
   * never re-publishes, and the unique (gameId, pickType) slot blocked every
   * future mint. The loop now voids the invisible row through the settlement
   * outbox (supersedeUnpublishedPendingPick) and mints the fresh pick.
   */
  describe("supersede of an unpublished PENDING slot-holder (lane B)", () => {
    it("voids the invisible row through the helper and mints a fresh published pick with a new CLV lock", async () => {
      mocks.pickFindUnique.mockResolvedValue({
        id: "pick-stale",
        result: "PENDING",
        selection: "Bills +3.5",
        isPublished: false,
        line: 3.5,
      });

      await processSport(SPORT, "key", gates());

      expect(mocks.supersedeUnpublished).toHaveBeenCalledTimes(1);
      expect(mocks.supersedeUnpublished).toHaveBeenCalledWith(
        expect.anything(),
        expect.objectContaining({
          pickId: "pick-stale",
          gameId: "game-1",
          sportKey: "americanfootball_nfl",
          pickType: "SPREAD",
          supersededSelection: "Bills +3.5",
          supersededBySelection: "Chiefs -3.5",
        }),
      );
      // The refresh updateMany must not run for a superseded slot: the freed
      // slot is served by a CREATE, not an update of the voided row.
      expect(mocks.pickUpdateMany).not.toHaveBeenCalled();
      expect(mocks.pickCreate).toHaveBeenCalledTimes(1);
      const created = mocks.pickCreate.mock.calls[0]?.[0] as
        | { data: Record<string, unknown> }
        | undefined;
      if (!created) throw new Error("pick.create was not called");
      expect(created.data).toMatchObject({
        gameId: "game-1",
        pickType: "SPREAD",
        selection: "Chiefs -3.5",
        line: -3.5,
        clvLockLine: -3.5,
        ingestionRunId: "run-1",
      });
      // Publication is now FAIL-CLOSED. The create payload always carries an
      // explicit isPublished, and it is false unless PUBLIC_PICKS_ENABLED is
      // "true", a sealed pregame verdict exists for the game, and the
      // walk-forward emission gate has passed. The emission gate reads
      // passed:false today, so this is false. Previously the flag was omitted
      // and the schema default (true) published every pick.
      expect("isPublished" in created.data).toBe(true);
      expect(created.data.isPublished).toBe(false);

      // Gate decision audit must match pick.isPublished (never PUBLISHED when held dark).
      const gdCall = mocks.gateDecisionCreateMany.mock.calls[0]?.[0] as
        | { data: Array<{ status: string; reasonCode: string }> }
        | undefined;
      expect(gdCall?.data?.[0]?.status).toBe("GATED");
      expect(gdCall?.data?.[0]?.reasonCode).toBe("PUBLICATION_GATE_HELD");
    });

    it("mints nothing when the supersede loses the race (row left PENDING+unpublished before the void)", async () => {
      mocks.pickFindUnique.mockResolvedValue({
        id: "pick-stale",
        result: "PENDING",
        selection: "Bills +3.5",
        isPublished: false,
        line: 3.5,
      });
      mocks.supersedeUnpublished.mockResolvedValue(false);
      const warn = vi.spyOn(console, "warn").mockImplementation(() => {});

      await processSport(SPORT, "key", gates());

      // No create against a slot we did not just free, no refresh of the
      // row another lane now owns.
      expect(mocks.pickCreate).not.toHaveBeenCalled();
      expect(mocks.pickUpdateMany).not.toHaveBeenCalled();
      expect(
        warn.mock.calls.some((c) => /supersede lost race/.test(String(c[0]))),
      ).toBe(true);
      warn.mockRestore();
    });

    it("never supersedes a PUBLISHED PENDING pick — the side-flip freeze still protects it", async () => {
      mocks.pickFindUnique.mockResolvedValue({
        id: "pick-live",
        result: "PENDING",
        selection: "Bills +3.5",
        isPublished: true,
        line: 3.5,
      });
      const warn = vi.spyOn(console, "warn").mockImplementation(() => {});

      await processSport(SPORT, "key", gates());

      // The scored pick is "Chiefs -3.5" (home) against a published away
      // pick: that is a SIDE FLIP, frozen exactly as before — never voided,
      // never rewritten.
      expect(mocks.supersedeUnpublished).not.toHaveBeenCalled();
      expect(mocks.pickCreate).not.toHaveBeenCalled();
      expect(mocks.pickUpdateMany).not.toHaveBeenCalled();
      expect(
        warn.mock.calls.some((c) => /SIDE FLIP frozen/.test(String(c[0]))),
      ).toBe(true);
      warn.mockRestore();
    });

    it("leaves the published PENDING refresh path untouched (same side → updateMany, no supersede)", async () => {
      mocks.pickFindUnique.mockResolvedValue({
        id: "pick-live",
        result: "PENDING",
        selection: "Chiefs -3.5",
        isPublished: true,
        line: -3.5,
      });
      mocks.pickUpdateMany.mockResolvedValue({ count: 1 });

      await processSport(SPORT, "key", gates());

      expect(mocks.supersedeUnpublished).not.toHaveBeenCalled();
      expect(mocks.pickCreate).not.toHaveBeenCalled();
      expect(mocks.pickUpdateMany).toHaveBeenCalledTimes(1);
    });
  });

  /**
   * C-299 — a pick is a claim made BEFORE the game, or it is not a pick.
   *
   * Measured on production 2026-09-09: 113 of 477 settled moneyline picks carry
   * generatedAt >= games.commenceTime. One was generated 23 minutes after first
   * pitch off in-play quotes and froze a proof receipt at marketFairProb 0.884
   * on a game the other side went on to win. The existing C-111 guard reads the
   * ESPN scoreboard's clock; this one reads the kickoff we actually priced.
   */
  describe("kickoff guard (C-299)", () => {
    it("creates no pick for a game whose kickoff has already passed, and never reaches the scorer", async () => {
      mocks.normalizeGames.mockReturnValue([
        normalizedGame({ commenceTime: new Date(Date.now() - 23 * 60 * 1000) }),
      ]);
      const warn = vi.spyOn(console, "warn").mockImplementation(() => {});

      const result = await processSport(SPORT, "key", gates());

      // Never scored: the in-play game contributes no OddsInput at all, so no
      // receipt can be minted off a live price either.
      expect(mocks.scoreGames).toHaveBeenCalledWith([], expect.any(Date));
      expect(mocks.pickCreate).not.toHaveBeenCalled();
      expect(result).toMatchObject({ status: "success", skippedInPlay: 1 });
      expect(warn.mock.calls.some((c) => /in-play, no pick/.test(String(c[0])))).toBe(true);
      warn.mockRestore();
    });

    it("refuses at the kickoff instant itself, not only after it", async () => {
      // The scorer's clock is `new Date()` inside processSport, so a kickoff set
      // to "now" is at or a hair behind it — the `<=` boundary, not `<`.
      mocks.normalizeGames.mockReturnValue([normalizedGame({ commenceTime: new Date() })]);
      vi.spyOn(console, "warn").mockImplementation(() => {});

      const result = await processSport(SPORT, "key", gates());

      expect(mocks.pickCreate).not.toHaveBeenCalled();
      expect(result).toMatchObject({ skippedInPlay: 1 });
      vi.mocked(console.warn).mockRestore?.();
    });

    it("never overwrites an existing PENDING pick once the kickoff has passed", async () => {
      // The row exists and is PENDING — exactly the state the refresh cycle
      // would rewrite (selection, line, confidence, factorBreakdown).
      mocks.pickFindUnique.mockResolvedValue({
        id: "pick-1",
        result: "PENDING",
        selection: "Chiefs -3.5",
      });
      mocks.normalizeGames.mockReturnValue([
        normalizedGame({ commenceTime: new Date(Date.now() - 60 * 60 * 1000) }),
      ]);
      vi.spyOn(console, "warn").mockImplementation(() => {});

      const result = await processSport(SPORT, "key", gates());

      expect(mocks.pickUpdateMany).not.toHaveBeenCalled();
      expect(mocks.pickUpsert).not.toHaveBeenCalled();
      expect(mocks.pickCreate).not.toHaveBeenCalled();
      expect(result).toMatchObject({ skippedInPlay: 1, picks: 0 });
      vi.mocked(console.warn).mockRestore?.();
    });

    it("still prices a game five minutes from kickoff — no invented pre-game cushion", async () => {
      mocks.normalizeGames.mockReturnValue([
        normalizedGame({ commenceTime: new Date(Date.now() + 5 * 60 * 1000) }),
      ]);

      const result = await processSport(SPORT, "key", gates());

      expect(mocks.scoreGames).toHaveBeenCalledWith(
        [expect.objectContaining({ gameId: "game-1" })],
        expect.any(Date),
      );
      expect(mocks.pickCreate).toHaveBeenCalledTimes(1);
      expect(result).toMatchObject({ status: "success", picks: 1, skippedInPlay: 0 });
    });

    it("counts every in-play game and still prices the ones still ahead in the same cycle", async () => {
      mocks.normalizeGames.mockReturnValue([
        normalizedGame({ externalId: "ext-past-1", commenceTime: new Date(Date.now() - 3_600_000) }),
        normalizedGame({ externalId: "ext-past-2", commenceTime: new Date(Date.now() - 600_000) }),
        normalizedGame({ externalId: "ext-live", commenceTime: new Date(Date.now() + 3_600_000) }),
      ]);
      // Distinct rows per fixture: the default single-id mocks would collapse
      // all three onto one game and the counter could never read more than 1.
      const idFor = (externalId?: string) => `game-${externalId ?? "x"}`;
      mocks.gameUpsert.mockImplementation(async (args: unknown) => {
        const create = (args as { create?: { externalId?: string } }).create;
        return { id: idFor(create?.externalId), homeTeamName: "Chiefs", awayTeamName: "Bills" };
      });
      mocks.gameFindUnique.mockImplementation(async (args: unknown) => {
        const where = (args as { where?: { externalId?: string; id?: string } }).where;
        return where?.externalId ? { id: idFor(where.externalId), externalId: where.externalId } : null;
      });
      mocks.gameUpdate.mockImplementation(async (args: unknown) => {
        const where = (args as { where?: { id?: string } }).where;
        return { id: where?.id ?? "game-1", homeTeamName: "Chiefs", awayTeamName: "Bills" };
      });
      mocks.confirmBatch.mockImplementation((_s: string, probes: readonly { id: string }[]) =>
        Promise.resolve({
          status: "ok",
          eventsOnBoard: probes.length,
          byGameId: new Map(
            probes.map((p) => [
              p.id,
              { status: "confirmed", event: { externalId: `espn:${p.id}` }, correctedCommenceTime: null },
            ]),
          ),
        }),
      );
      vi.spyOn(console, "warn").mockImplementation(() => {});

      const result = await processSport(SPORT, "key", gates());

      expect(result).toMatchObject({ skippedInPlay: 2 });
      // Only the game still ahead reaches the scorer.
      expect(mocks.scoreGames).toHaveBeenCalledWith(
        [expect.objectContaining({ gameId: "game-ext-live" })],
        expect.any(Date),
      );
      vi.mocked(console.warn).mockRestore?.();
    });
  });

  describe("Rundown thin-fill rationing (C-278a)", () => {
    /** One thin NFL game inside the board window, one Rundown Kalshi quote for it. */
    function thinNflSlate() {
      const primary = {
        id: "odds-1",
        home_team: "Chiefs",
        away_team: "Bills",
        commence_time: KICKOFF_IN_WINDOW,
        bookmakers: [{ key: "fanduel" }],
      };
      const kalshiQuote = {
        id: "rundown-1",
        home_team: "Chiefs",
        away_team: "Bills",
        commence_time: KICKOFF_IN_WINDOW,
        bookmakers: [{ key: "kalshi" }],
      };
      return { primary, kalshiQuote };
    }

    /** One normalized odds row, so the merged board reaches persistence. */
    const mergedOddsRow = () => [
      {
        gameExternalId: "ext-1",
        bookmaker: "fanduel",
        market: "SPREADS",
        spread: -3,
        fetchedAt: new Date(),
        bookmakerLastUpdate: new Date(),
      },
    ];

    it("one paid book plus a Rundown Kalshi quote reaches MIN_BOOKMAKERS and the merged board is priced", async () => {
      const { primary, kalshiQuote } = thinNflSlate();
      mocks.resolveRundownApiKey.mockReturnValue("rundown-key");
      mocks.getOdds.mockResolvedValue({ data: [primary], remainingRequests: 400 });
      mocks.fetchRundownEventsForSport.mockResolvedValue({ events: [kalshiQuote], remaining: null, complete: true, failedDays: [] });
      const twoBooks = { ...primary, bookmakers: [{ key: "fanduel" }, { key: "kalshi" }] };
      mocks.mergeBookmakersIntoPrimary.mockReturnValue({
        events: [twoBooks],
        filledGameIds: ["odds-1"],
        unmatchedSecondary: 0,
        skippedWellCovered: 0,
      });
      mocks.normalizeOdds.mockReturnValue(mergedOddsRow());
      mocks.freshGameIds.mockReturnValue(new Set(["ext-1"]));

      await processSport(SPORT, "key", gates());

      expect(mocks.fetchRundownEventsForSport).toHaveBeenCalledTimes(1);
      expect(mocks.mergeBookmakersIntoPrimary).toHaveBeenCalledWith([primary], [kalshiQuote], 2);
      // The merged two-book board — not the one-book primary — is what gets
      // normalized and persisted, which is the whole point of the fill.
      expect(mocks.normalizeOdds).toHaveBeenCalledWith([twoBooks], expect.any(Date));
      expect(mocks.oddsCreateMany).toHaveBeenCalled();
    });

    it("makes no Rundown call for a sport outside NFL and NCAAF, on a board thin enough that NFL would be filled", async () => {
      const { primary } = thinNflSlate();
      mocks.resolveRundownApiKey.mockReturnValue("rundown-key");
      mocks.fetchRundownEventsForSport.mockResolvedValue({ events: [], remaining: null, complete: true, failedDays: [] });

      // Same one-book slate, same window, same key — only the sport differs.
      mocks.getOdds.mockResolvedValue({
        data: [{ ...primary, home_team: "Yankees", away_team: "Red Sox" }],
        remainingRequests: 400,
      });
      await processSport(MLB, "key", gates());
      expect(mocks.fetchRundownEventsForSport).not.toHaveBeenCalled();

      // The control: this slate IS thin enough to fill, so the refusal above
      // is the sport gate and not an accidentally well-covered board.
      mocks.getOdds.mockResolvedValue({ data: [primary], remainingRequests: 400 });
      await processSport(SPORT, "key", gates());
      expect(mocks.fetchRundownEventsForSport).toHaveBeenCalledTimes(1);
    });

    it("a 429 opens a 30-minute cooldown, and the next cycle inside it makes no call", async () => {
      const { primary, kalshiQuote } = thinNflSlate();
      const t0 = Date.now();
      const nowSpy = vi.spyOn(Date, "now").mockReturnValue(t0);
      const warn = vi.spyOn(console, "warn").mockImplementation(() => {});
      mocks.resolveRundownApiKey.mockReturnValue("rundown-key");
      mocks.getOdds.mockResolvedValue({ data: [primary], remainingRequests: 400 });
      mocks.fetchRundownEventsForSport.mockResolvedValue({
        events: [],
        remaining: null,
        error: "rundown empty (2d): HTTP 429 rate_limited (abort remaining days)",
        rateLimited: true,
        // Refused-read shape, as the real client returns when it cannot
        // read the span (processSport does not consume these fields).
        complete: false,
        failedDays: [],
      });

      await processSport(SPORT, "key", gates());
      expect(mocks.fetchRundownEventsForSport).toHaveBeenCalledTimes(1);

      // 29 minutes later — still inside the cooldown.
      nowSpy.mockReturnValue(t0 + 29 * 60 * 1000);
      mocks.fetchRundownEventsForSport.mockResolvedValue({ events: [kalshiQuote], remaining: null, complete: true, failedDays: [] });
      await processSport(SPORT, "key", gates());

      expect(mocks.fetchRundownEventsForSport).toHaveBeenCalledTimes(1);
      const lines = warn.mock.calls.map((c) => String(c[0]));
      // The 429 line names the resume instant and carries no key material.
      expect(lines.some((l) => /rate_limited \(HTTP 429\).*resumes \d{4}-/.test(l))).toBe(true);
      expect(lines.some((l) => /rundown-key/.test(l))).toBe(false);
      nowSpy.mockRestore();
      warn.mockRestore();
    });

    it("resumes calling once the 30-minute cooldown has passed", async () => {
      const { primary, kalshiQuote } = thinNflSlate();
      const t0 = Date.now();
      const nowSpy = vi.spyOn(Date, "now").mockReturnValue(t0);
      vi.spyOn(console, "warn").mockImplementation(() => {});
      mocks.resolveRundownApiKey.mockReturnValue("rundown-key");
      mocks.getOdds.mockResolvedValue({ data: [primary], remainingRequests: 400 });
      mocks.fetchRundownEventsForSport.mockResolvedValue({
        events: [],
        remaining: null,
        error: "rundown empty (2d): HTTP 429 rate_limited (abort remaining days)",
        rateLimited: true,
        // Refused-read shape, as the real client returns when it cannot
        // read the span (processSport does not consume these fields).
        complete: false,
        failedDays: [],
      });

      await processSport(SPORT, "key", gates());
      expect(mocks.fetchRundownEventsForSport).toHaveBeenCalledTimes(1);

      // 31 minutes later — the cooldown has lapsed and the sport is eligible again.
      nowSpy.mockReturnValue(t0 + 31 * 60 * 1000);
      mocks.fetchRundownEventsForSport.mockResolvedValue({ events: [kalshiQuote], remaining: null, complete: true, failedDays: [] });
      await processSport(SPORT, "key", gates());

      expect(mocks.fetchRundownEventsForSport).toHaveBeenCalledTimes(2);
      nowSpy.mockRestore();
      vi.mocked(console.warn).mockRestore?.();
    });

    it("makes one call per sport per cycle, never one per thin game", async () => {
      const { primary } = thinNflSlate();
      const second = { ...primary, id: "odds-2", home_team: "Jets", away_team: "Dolphins" };
      const third = { ...primary, id: "odds-3", home_team: "Ravens", away_team: "Bengals" };
      mocks.resolveRundownApiKey.mockReturnValue("rundown-key");
      mocks.getOdds.mockResolvedValue({ data: [primary, second, third], remainingRequests: 400 });
      mocks.fetchRundownEventsForSport.mockResolvedValue({ events: [], remaining: null, complete: true, failedDays: [] });

      await processSport(SPORT, "key", gates());

      expect(mocks.fetchRundownEventsForSport).toHaveBeenCalledTimes(1);
    });

    it("makes no call when the sport's only thin fixtures sit outside the board window", async () => {
      const { primary } = thinNflSlate();
      mocks.resolveRundownApiKey.mockReturnValue("rundown-key");
      mocks.getOdds.mockResolvedValue({
        data: [
          // Finished two days ago, and kicking off in eight days: neither is
          // the slate the second book is needed for.
          { ...primary, commence_time: new Date(Date.now() - 48 * 3600 * 1000).toISOString() },
          { ...primary, id: "odds-2", commence_time: new Date(Date.now() + 8 * 24 * 3600 * 1000).toISOString() },
        ],
        remainingRequests: 400,
      });

      await processSport(SPORT, "key", gates());

      expect(mocks.fetchRundownEventsForSport).not.toHaveBeenCalled();
    });
  });

  it("hands the engine the sport KEY, not the display name, so the three-way guard can fire", async () => {
    // The engine suppresses moneylines for three-way markets with
    // isThreeWayMoneylineSport(input.sport), which tests startsWith("soccer").
    // This call site passed sport.name. For soccer_usa_mls that is "MLS", so the
    // guard never fired and soccer moneylines published against an unpriced
    // draw. Every other sport: assignment in this package passes the key; this
    // was the only one that did not, and the engine's own unit test could not
    // see it because it calls the scorer directly with a key.
    const soccer = { key: "soccer_usa_mls", name: "MLS", displayName: "MLS" } as const;

    await processSport(soccer, "key", gates());

    const inputs = mocks.scoreGames.mock.calls[0]?.[0] as Array<{ sport: string }> | undefined;
    expect(inputs?.length ?? 0).toBeGreaterThan(0);
    expect(inputs![0]!.sport).toBe("soccer_usa_mls");
    expect(inputs![0]!.sport).not.toBe("MLS");
  });

  describe("three-way moneyline guard on the production path (C-118 verification)", () => {
    // 2f9f7d90e fixed the one OddsInput.sport site that passed the display name.
    // This drives processSport with the REAL scorer (not the recorder mock) so
    // the assertion is about what gets WRITTEN, not about an input field: a
    // soccer fixture priced by three books writes no MONEYLINE pick, while the
    // identical odds under a two-way sport do.
    // Relative to the file's own clock (K_MS/at()), never absolute. The first
    // draft hardcoded fetchedAt 2026-09-08T19:00Z and a kickoff of
    // 2026-09-12T23:30Z. Both were in the future when written and the kickoff
    // went into the past at 23:30Z on 2026-09-12, at which point isQuietBoard
    // (process-sport.ts:664) saw no game ahead inside the horizon, took the
    // quiet-board early return, and produced a clean zero-pick SUCCESS. The
    // status assertion still passed and only writtenPickTypes() went empty, so
    // the whole repo's CI went red overnight on a test nobody had touched.
    const NOW = new Date(T_RUN_AT);
    function twoWayFavouriteOdds(gameExternalId: string, withDraw: boolean) {
      const books = ["draftkings", "fanduel", "betmgm", "caesars", "betrivers", "pointsbet", "bovada", "betonline", "mybookie", "lowvig", "unibet"];
      // -800/+650, not -400/+320: the 2026-09-27 market-echo rewire removed the
      // market-internal edge component from the moneyline confidence sum, and
      // -400 (de-vigged fair ~0.736, no scorer context in this drive) lands at
      // ~44 on the current scale — under the unchanged MIN_PUBLISH_CONFIDENCE.
      // The heavier favourite (fair ~0.87) clears it at ~52, so this control
      // still discriminates the C-118 guard: the soccer leg mints nothing on
      // byte-identical prices while the two-way leg writes a MONEYLINE.
      return books.map((bookmaker) => ({
        gameExternalId,
        bookmaker,
        market: "H2H" as const,
        homePrice: -800,
        awayPrice: 650,
        ...(withDraw ? { drawPrice: 450 } : {}),
        fetchedAt: NOW,
        bookmakerLastUpdate: NOW,
      }));
    }
    function writtenPickTypes(): string[] {
      const created = mocks.pickCreate.mock.calls.map((c) => (c[0] as { data: { pickType: string } }).data.pickType);
      const upserted = mocks.pickUpsert.mock.calls.map((c) => (c[0] as { create: { pickType: string } }).create.pickType);
      return [...created, ...upserted];
    }
    async function driveWithRealScorer(sport: { key: string; name: string; displayName: string }, home: string, away: string, withDraw: boolean) {
      const actual = await vi.importActual<typeof import("@sports/prediction-engine")>("@sports/prediction-engine");
      mocks.scoreGames.mockImplementation((inputs, at) => actual.scoreGames(inputs as never, at));
      // commenceTime omitted on purpose: normalizedGame defaults to T_KICKOFF,
      // which is always ahead of now, so this fixture cannot rot again.
      mocks.normalizeGames.mockReturnValue([normalizedGame({ homeTeam: home, awayTeam: away })]);
      mocks.normalizeOdds.mockReturnValue(twoWayFavouriteOdds("ext-1", withDraw));
      mocks.freshGameIds.mockReturnValue(new Set(["ext-1"]));
      mocks.gameUpsert.mockResolvedValue({ id: "game-1", homeTeamName: home, awayTeamName: away });
      mocks.gameFindUnique.mockResolvedValue({ id: "game-1" });
      return processSport(sport as never, "key", gates());
    }

    it("control: the same heavy-favourite odds on a two-way sport write a MONEYLINE pick", async () => {
      const result = await driveWithRealScorer(SPORT, "Jacksonville Jaguars", "Cleveland Browns", false);
      expect(result.status).toBe("success");
      expect(writtenPickTypes()).toContain("MONEYLINE");
    });

    it("soccer_usa_mls (display name 'MLS') writes no MONEYLINE pick: the draw is unpriced by construction", async () => {
      const soccer = { key: "soccer_usa_mls", name: "MLS", displayName: "MLS" } as const;
      const result = await driveWithRealScorer(soccer, "Inter Miami CF", "Charlotte FC", true);
      expect(result.status).toBe("success");
      const inputs = mocks.scoreGames.mock.calls[0]?.[0] as Array<{ sport: string }> | undefined;
      expect(inputs?.[0]?.sport).toBe("soccer_usa_mls");
      expect(writtenPickTypes()).not.toContain("MONEYLINE");
    });
  });

  it("runs the happy path and marks the IngestionRun SUCCESS with counts", async () => {
    const result = await processSport(SPORT, "key", gates());

    expect(result).toMatchObject({ sport: SPORT.key, status: "success", games: 1, picks: 1 });
    expect(mocks.ingestionRunUpdate).toHaveBeenCalledWith(
      expect.objectContaining({
        where: { id: "run-1" },
        data: expect.objectContaining({ status: "SUCCESS", gamesUpserted: 1 }),
      })
    );
  });

  it("soft-fails Odds API and succeeds empty when Rundown is also ABSENT (dual free-path)", async () => {
    // Dual-path law: primary Odds API failure must not hard-fail the sport when
    // a free fallback is attempted. With Rundown key ABSENT and no events, the
    // honest outcome is SUCCESS with oddsInserted=0 (does not advance kill-switch).
    mocks.getOdds.mockRejectedValue(new Error("quota exhausted"));
    mocks.normalizeGames.mockReturnValue([]);
    mocks.normalizeOdds.mockReturnValue([]);
    mocks.scoreGames.mockReturnValue([]);

    const result = await processSport(SPORT, "key", gates());

    expect(result).toMatchObject({
      status: "success",
      games: 0,
      picks: 0,
      oddsInserted: 0,
    });
    expect(result.note).toMatch(/no_events/);
    expect(mocks.ingestionRunUpdate).toHaveBeenCalledWith(
      expect.objectContaining({
        data: expect.objectContaining({ status: "SUCCESS", oddsInserted: 0 }),
      })
    );
    expect(mocks.pickCreate).not.toHaveBeenCalled();
    expect(mocks.pickUpdateMany).not.toHaveBeenCalled();
  });

  it("refuses to replace the whole board with a TRUNCATED Rundown slate", async () => {
    // The failure this pins: the primary is empty, so Rundown becomes the board
    // for this sport. If Rundown could only read part of its day span (one day
    // 500'd, or a 429 aborted the remaining fan-out), the games on the unread
    // days are simply absent — yet the events it DID return look like a
    // perfectly ordinary slate. Written through, the run reports SUCCESS,
    // oddsInserted > 0 advances the public freshness clock, and the missing
    // games are indistinguishable from games that were never scheduled.
    // `events.length > 0` cannot detect this; only the adapter's own
    // completeness signal can.
    mocks.resolveRundownApiKey.mockReturnValue("rundown-key");
    mocks.getOdds.mockResolvedValue({ data: [], remainingRequests: 400 });
    const truncatedSlate = {
      id: "rundown-1",
      home_team: "Chiefs",
      away_team: "Bills",
      commence_time: "2026-08-23T17:00:00Z",
      bookmakers: [{ key: "betmgm" }, { key: "fanduel" }],
    };
    mocks.fetchRundownEventsForSport.mockResolvedValue({
      events: [truncatedSlate],
      remaining: null,
      complete: false,
      failedDays: ["2026-08-24"],
      error: "partial (1/2 days unread): 2026-08-24:HTTP 500",
    });
    mocks.normalizeGames.mockReturnValue([]);
    mocks.normalizeOdds.mockReturnValue([]);
    mocks.scoreGames.mockReturnValue([]);

    const result = await processSport(SPORT, "key", gates());

    // The truncated slate never became the board.
    expect(mocks.normalizeGames).toHaveBeenCalledWith([]);
    expect(mocks.normalizeOdds).toHaveBeenCalledWith([], expect.any(Date));
    expect(result.eventsCount).toBe(0);
    expect(result.provider).not.toMatch(/^therundown$/);
    // Nothing was written, so the freshness clock does not advance on it.
    expect(result.oddsInserted).toBe(0);
    expect(mocks.pickCreate).not.toHaveBeenCalled();
  });

  it("still uses a COMPLETE Rundown slate to replace an empty board", async () => {
    // Guard against over-correcting: the refusal above must be about
    // truncation, not about Rundown. A fully-read span still fills the board.
    mocks.resolveRundownApiKey.mockReturnValue("rundown-key");
    mocks.getOdds.mockResolvedValue({ data: [], remainingRequests: 400 });
    const fullSlate = {
      id: "rundown-1",
      home_team: "Chiefs",
      away_team: "Bills",
      commence_time: "2026-08-23T17:00:00Z",
      bookmakers: [{ key: "betmgm" }, { key: "fanduel" }],
    };
    mocks.fetchRundownEventsForSport.mockResolvedValue({
      events: [fullSlate],
      remaining: null,
      complete: true,
      failedDays: [],
    });

    const result = await processSport(SPORT, "key", gates());

    expect(mocks.normalizeGames).toHaveBeenCalledWith([fullSlate]);
    expect(result.eventsCount).toBe(1);
    expect(result.provider).toBe("therundown");
  });

  it("rejects stale data — freshness failure fails the run (no-stale-data rule)", async () => {
    mocks.validateFreshness.mockReturnValue(false);

    const result = await processSport(SPORT, "key", gates());

    expect(result.status).toBe("failed");
    expect(result.error).toMatch(/freshness/i);
    expect(mocks.pickCreate).not.toHaveBeenCalled();
    expect(mocks.pickUpdateMany).not.toHaveBeenCalled();
  });

  it("rejects a STALE UPSTREAM feed even when our fetch clock looks fresh (no-stale-data rule)", async () => {
    // We fetched now (validateFreshness passes) but every game's upstream odds are stale,
    // and a game commences INSIDE the quiet-board horizon — books always touch a live
    // pregame market in the final day, so this is a real incident: fail closed.
    mocks.validateFreshness.mockReturnValue(true);
    mocks.normalizeGames.mockReturnValue([
      normalizedGame({ commenceTime: new Date(Date.now() + 6 * 3_600_000) }),
    ]);
    mocks.normalizeOdds.mockReturnValue([{ gameExternalId: "ext-1", bookmaker: "x" }]);
    mocks.freshGameIds.mockReturnValue(new Set());

    const result = await processSport(SPORT, "key", gates());

    expect(result.status).toBe("failed");
    expect(result.error).toMatch(/stale/i);
    expect(mocks.pickCreate).not.toHaveBeenCalled();
    expect(mocks.pickUpdateMany).not.toHaveBeenCalled();
  });

  it("classifies an all-stale board with every game beyond the horizon as QUIET — zero-work success, no alarm, no picks", async () => {
    // Mid-week MLS shape (2026-07-10 false-alarm incident): weekend games 40h+
    // out, books untouched for 13h. Not an incident — but also NOT fresh: the
    // run records SUCCESS with oddsInserted 0 so the public freshness clock is
    // not reset, and no pick is generated from the stale rows.
    mocks.validateFreshness.mockReturnValue(true);
    mocks.normalizeGames.mockReturnValue([
      normalizedGame({ commenceTime: new Date(Date.now() + 40 * 3_600_000) }),
    ]);
    mocks.normalizeOdds.mockReturnValue([{ gameExternalId: "ext-1", bookmaker: "x" }]);
    mocks.freshGameIds.mockReturnValue(new Set());

    const result = await processSport(SPORT, "key", gates());

    expect(result.status).toBe("success");
    expect(result.note).toBe("quiet_board");
    expect(result.games).toBe(0);
    expect(result.picks).toBe(0);
    expect(mocks.pickCreate).not.toHaveBeenCalled();
    expect(mocks.pickUpdateMany).not.toHaveBeenCalled();
    expect(mocks.oddsCreateMany).not.toHaveBeenCalled();
    expect(mocks.ingestionRunUpdate).toHaveBeenCalledWith(
      expect.objectContaining({
        data: expect.objectContaining({ status: "SUCCESS", gamesUpserted: 0, oddsInserted: 0 }),
      }),
    );
  });

  it("captures bookDisagreementAtLock (max-min book spread) write-once at pick creation", async () => {
    // Three books quoting the SPREAD for the game: -3, -3.5, -2.5 -> dispersion 1.0.
    mocks.normalizeGames.mockReturnValue([normalizedGame()]);
    mocks.normalizeOdds.mockReturnValue([
      { gameExternalId: "ext-1", bookmaker: "a", market: "SPREADS", spread: -3 },
      { gameExternalId: "ext-1", bookmaker: "b", market: "SPREADS", spread: -3.5 },
      { gameExternalId: "ext-1", bookmaker: "c", market: "SPREADS", spread: -2.5 },
    ]);
    mocks.freshGameIds.mockReturnValue(new Set(["ext-1"]));
    // scoredPick default is a SPREAD pick on game-1 (= gameUpsert id).

    await processSport(SPORT, "key", gates());

    const call = mocks.pickCreate.mock.calls[0]![0] as { data: Record<string, unknown> };
    expect(call.data["bookDisagreementAtLock"]).toBeCloseTo(1.0, 10);
    // Write-once: never in the updateMany path (immutable lock-time measurement).
    const upd = (mocks.pickUpdateMany.mock.calls[0]![0] as { data: Record<string, unknown> }).data;
    expect(upd).not.toHaveProperty("bookDisagreementAtLock");
  });

  it("captures an AWAY moneyline pick's bookDisagreementAtLock from the AWAY side, not home (write-once)", async () => {
    // normalizedGame default: home "Chiefs", away "Bills". Books AGREE on the home
    // price (both -150 → 0.6, dispersion 0) but DISAGREE on the away price. The
    // published pick is the AWAY team (Bills), so the lock must reflect the AWAY
    // side's dispersion (> 0). A home-hardcoded capture would (wrongly) persist 0.
    mocks.normalizeGames.mockReturnValue([normalizedGame()]);
    mocks.normalizeOdds.mockReturnValue([
      { gameExternalId: "ext-1", bookmaker: "a", market: "H2H", homePrice: -150, awayPrice: 130 },
      { gameExternalId: "ext-1", bookmaker: "b", market: "H2H", homePrice: -150, awayPrice: 110 },
    ]);
    mocks.freshGameIds.mockReturnValue(new Set(["ext-1"]));
    mocks.scoreGames.mockReturnValue([
      scoredPick({ pickType: "MONEYLINE", selection: "Bills ML (+120)", line: 120 }),
    ]);

    await processSport(SPORT, "key", gates());

    const call = mocks.pickCreate.mock.calls[0]![0] as {
      data: Record<string, unknown>;
    };
    const awayDispersion = 100 / 210 - 100 / 230; // away implied-prob spread (+110 vs +130)
    expect(call.data["bookDisagreementAtLock"]).toBeCloseTo(awayDispersion, 10);
    expect(call.data["bookDisagreementAtLock"] as number).toBeGreaterThan(0);
    // Guard against the home-side regression: the home dispersion here is exactly 0.
    expect(call.data["bookDisagreementAtLock"]).not.toBe(0);
    // Write-once: never in the updateMany path (immutable lock-time measurement).
    expect(mocks.pickUpdateMany.mock.calls[0]![0]).not.toHaveProperty("bookDisagreementAtLock");
  });

  it("resolves an away ML pick to the AWAY dispersion even when the away team name is a SPACED PREFIX of the home team (#119 regression class)", async () => {
    // Fable/#119 bug class: a spaced-prefix heuristic (pickSelectionSide) would
    // match "St. Louis City SC" (the away team) against the home team string
    // "St. Louis City SC 2" and mis-derive the side. The canonical
    // selectionIsHomeSide is boundary-aware and prefers the MOST SPECIFIC match:
    // the away selection "St. Louis City SC ML (+150)" must resolve to the away
    // dispersion, not home.
    mocks.normalizeGames.mockReturnValue([
      normalizedGame({ homeTeam: "St. Louis City SC 2", awayTeam: "St. Louis City SC" }),
    ]);
    mocks.normalizeOdds.mockReturnValue([
      { gameExternalId: "ext-1", bookmaker: "a", market: "H2H", homePrice: -150, awayPrice: 130 },
      { gameExternalId: "ext-1", bookmaker: "b", market: "H2H", homePrice: -150, awayPrice: 110 },
    ]);
    mocks.freshGameIds.mockReturnValue(new Set(["ext-1"]));
    mocks.scoreGames.mockReturnValue([
      scoredPick({
        pickType: "MONEYLINE",
        selection: "St. Louis City SC ML (+130)",
        line: 130,
      }),
    ]);

    await processSport(SPORT, "key", gates());

    const call = mocks.pickCreate.mock.calls[0]![0] as { data: Record<string, unknown> };
    const awayDispersion = 100 / 210 - 100 / 230;
    expect(call.data["bookDisagreementAtLock"]).toBeCloseTo(awayDispersion, 10);
    expect(call.data["bookDisagreementAtLock"]).not.toBe(0);
  });

  it("resolves a selection EXACTLY equal to the home team to the HOME dispersion (#119 regression class)", async () => {
    mocks.normalizeGames.mockReturnValue([
      normalizedGame({ homeTeam: "St. Louis City SC 2", awayTeam: "St. Louis City SC" }),
    ]);
    mocks.normalizeOdds.mockReturnValue([
      { gameExternalId: "ext-1", bookmaker: "a", market: "H2H", homePrice: -150, awayPrice: 130 },
      { gameExternalId: "ext-1", bookmaker: "b", market: "H2H", homePrice: -150, awayPrice: 110 },
    ]);
    mocks.freshGameIds.mockReturnValue(new Set(["ext-1"]));
    mocks.scoreGames.mockReturnValue([
      scoredPick({
        pickType: "MONEYLINE",
        selection: "St. Louis City SC 2 ML (-150)",
        line: -150,
      }),
    ]);

    await processSport(SPORT, "key", gates());

    const call = mocks.pickCreate.mock.calls[0]![0] as { data: Record<string, unknown> };
    // Both books agree on the home price (-150) → home dispersion is exactly 0.
    expect(call.data["bookDisagreementAtLock"]).toBe(0);
  });

  it("writes null bookDisagreementAtLock when fewer than two books quote the kind", async () => {
    mocks.normalizeGames.mockReturnValue([normalizedGame()]);
    mocks.normalizeOdds.mockReturnValue([
      { gameExternalId: "ext-1", bookmaker: "a", market: "SPREADS", spread: -3 },
    ]);
    mocks.freshGameIds.mockReturnValue(new Set(["ext-1"]));

    await processSport(SPORT, "key", gates());

    const call = mocks.pickCreate.mock.calls[0]![0] as { data: Record<string, unknown> };
    expect(call.data["bookDisagreementAtLock"]).toBeNull();
  });

  it("MIGRATION SAFETY: a pre-migration missing-column write failure fails the run gracefully, never throws", async () => {
    // Reproduces the exact historical outage (#69/#70 -> #71): a Prisma Client
    // generated from a schema.prisma that declares bookDisagreementAtLock, run
    // against a database where the additive migration has not yet been applied
    // (the founder applies migrations manually; a deploy can land ahead of the
    // apply). Prisma surfaces this as a runtime Postgres error on the INSERT —
    // not a TypeScript-catchable precondition — so the only safety net is
    // processSport's function-level catch. It MUST swallow this into a FAILED
    // run and never let it escape as an unhandled rejection/throw, which is
    // what would turn a missing column into a 500 for any caller that awaits
    // this (the admin trigger-refresh route, the cron worker).
    mocks.pickCreate.mockRejectedValue(
      Object.assign(
        new Error(
          "The column `picks.bookDisagreementAtLock` does not exist in the current database.",
        ),
        { code: "P2022" },
      ),
    );

    const result = await processSport(SPORT, "key", gates());

    expect(result.status).toBe("failed");
    expect(result.error).toMatch(/bookDisagreementAtLock.*does not exist/);
    expect(mocks.ingestionRunUpdate).toHaveBeenCalledWith(
      expect.objectContaining({
        data: expect.objectContaining({
          status: "FAILED",
          errorMessage: expect.stringContaining("bookDisagreementAtLock"),
        }),
      }),
    );
  });

  it("derives isBootstrap from the canonical-history gate and propagates it", async () => {
    await processSport(SPORT, "key", gates({ canPersistCanonicalHistory: false }));

    expect(mocks.enrichGameContext).toHaveBeenCalledWith(
      expect.objectContaining({ isBootstrap: true })
    );
    expect(mocks.pickCreate).toHaveBeenCalledWith(
      expect.objectContaining({ data: expect.objectContaining({ isBootstrap: true }) })
    );
  });

  it("never lets a refresh overwrite isBootstrap or the CLV lock (immutable creation fields)", async () => {
    await processSport(SPORT, "key", gates());

    const call = mocks.pickCreate.mock.calls[0]![0] as {
      data: Record<string, unknown>;
    };
    expect(call.data["clvLockLine"]).toBe(-3.5);
    // The updateMany path must not touch immutable creation fields.
    const upd = mocks.pickUpdateMany.mock.calls[0]![0] as {
      data: Record<string, unknown>;
    };
    expect(upd.data).not.toHaveProperty("isBootstrap");
    expect(upd.data).not.toHaveProperty("clvLockLine");
    expect(upd.data).not.toHaveProperty("clvLockPrice");
    expect(upd.data).not.toHaveProperty("result");
    expect(upd.data).not.toHaveProperty("settledAt");
  });

  it("freezes a SETTLED pick — a refresh never rewrites a graded row", async () => {
    // The pick already exists and has been graded WIN by settlement.
    mocks.pickFindUnique.mockResolvedValue({ id: "pick-1", result: "WIN" });

    const result = await processSport(SPORT, "key", gates());

    // The run still succeeds, but the settled pick is left exactly as graded:
    // no upsert touches its selection/line/confidence/grade/reasoning.
    expect(result.status).toBe("success");
    expect(mocks.pickCreate).not.toHaveBeenCalled();
    expect(mocks.pickUpdateMany).not.toHaveBeenCalled();
  });

  it("freezes a PENDING pick whose SIDE flipped — published picks are never silently reversed", async () => {
    // Published "Raiders +3.5"; the model now prefers the other side of the
    // same market. The CLV lock and proof receipt were minted for the Raiders
    // side, so the rewrite must be frozen, not applied.
    mocks.pickFindUnique.mockResolvedValue({
      id: "pick-1",
      result: "PENDING",
      selection: "Raiders +3.5",
    });
    mocks.scoreGames.mockReturnValue([scoredPick({ selection: "Chiefs -3.5" })]);

    const result = await processSport(SPORT, "key", gates());

    expect(result.status).toBe("success");
    expect(mocks.pickCreate).not.toHaveBeenCalled();
    expect(mocks.pickUpdateMany).not.toHaveBeenCalled();
  });

  it("a line move on the SAME side still refreshes (no false flip-freeze)", async () => {
    mocks.pickFindUnique.mockResolvedValue({
      id: "pick-1",
      result: "PENDING",
      selection: "Chiefs -4.0",
    });
    mocks.scoreGames.mockReturnValue([scoredPick({ selection: "Chiefs -3.5" })]);
    // Existing PENDING pick → updateMany returns count 1 (update path).
    mocks.pickUpdateMany.mockResolvedValue({ count: 1 });

    await processSport(SPORT, "key", gates());

    expect(mocks.pickUpdateMany).toHaveBeenCalledTimes(1);
  });

  it("locks the American price (not the line) for moneyline picks", async () => {
    mocks.scoreGames.mockReturnValue([scoredPick({ pickType: "MONEYLINE", line: -135 })]);

    await processSport(SPORT, "key", gates());

    const call = mocks.pickCreate.mock.calls[0]![0] as { data: Record<string, unknown> };
    expect(call.data["clvLockLine"]).toBeNull();
    expect(call.data["clvLockPrice"]).toBe(-135);
  });

  it("keeps PickSignalSnapshot immutable (upsert with empty update)", async () => {
    await processSport(SPORT, "key", gates());

    expect(mocks.snapshotUpsert).toHaveBeenCalledWith(
      expect.objectContaining({ where: { pickId: "pick-1" }, update: {} })
    );
  });

  it("a snapshot failure never kills the pick or the run", async () => {
    mocks.snapshotUpsert.mockRejectedValue(new Error("snapshot table locked"));

    const result = await processSport(SPORT, "key", gates());

    expect(result.status).toBe("success");
    expect(result.picks).toBe(1);
  });

  it("suppresses featured promotion when the gate is off", async () => {
    mocks.scoreGames.mockReturnValue([scoredPick({ pickGrade: "ELITE_PLAY", confidence: 90 })]);

    await processSport(SPORT, "key", gates({ canPromoteFeaturedPicks: false }));

    const call = mocks.pickCreate.mock.calls[0]![0] as { data: Record<string, unknown> };
    expect(call.data["isFeatured"]).toBe(false);
  });

  it("promotes elite plays when the gate is on", async () => {
    // `scoreGames` is mocked, so this pick is synthetic and its fields need only
    // be internally legal for the gate under test. `edgeScore` is pinned at the
    // honest-market Edge Index ceiling because Featured promotion now also
    // refuses a pick claiming a pricing edge the engine cannot honestly produce
    // (see isFeaturedPromotionEligible in @sports/types); leaving the default 61
    // here would make this test assert the ceiling guard rather than the gate.
    mocks.scoreGames.mockReturnValue([
      scoredPick({ pickGrade: "ELITE_PLAY", confidence: 90, edgeScore: 50 }),
    ]);

    await processSport(SPORT, "key", gates({ canPromoteFeaturedPicks: true }));

    const call = mocks.pickCreate.mock.calls[0]![0] as { data: Record<string, unknown> };
    expect(call.data["isFeatured"]).toBe(true);
  });

  it("never fetches ATS/H2H history when the derived-history gate is off", async () => {
    await processSport(SPORT, "key", gates({ canUseDerivedHistory: false }));

    expect(mocks.getAtsForm).not.toHaveBeenCalled();
    expect(mocks.getHeadToHeadForm).not.toHaveBeenCalled();
  });

  it("an enrichment failure never blocks pick generation", async () => {
    mocks.enrichGameContext.mockRejectedValue(new Error("signal write failed"));

    const result = await processSport(SPORT, "key", gates());

    expect(result.status).toBe("success");
    expect(result.picks).toBe(1);
  });

  // Nested so it inherits the outer beforeEach (mock resets) like the Pinnacle block below.
  describe("paid Odds API accounting on the result envelope (contract with the odds client, C-109)", () => {
    const ORIGINAL_ENABLED = process.env["LINE_ARCHIVE_ENABLED"];
    const ORIGINAL_EU_PINNACLE = process.env["LINE_ARCHIVE_EU_PINNACLE"];

    beforeEach(() => {
      delete process.env["LINE_ARCHIVE_ENABLED"];
      delete process.env["LINE_ARCHIVE_EU_PINNACLE"];
    });

    afterEach(() => {
      delete process.env["LINE_ARCHIVE_ENABLED"];
      delete process.env["LINE_ARCHIVE_EU_PINNACLE"];
      if (ORIGINAL_ENABLED !== undefined) process.env["LINE_ARCHIVE_ENABLED"] = ORIGINAL_ENABLED;
      if (ORIGINAL_EU_PINNACLE !== undefined) {
        process.env["LINE_ARCHIVE_EU_PINNACLE"] = ORIGINAL_EU_PINNACLE;
      }
    });

    /** Main call answers without options; the Pinnacle leg passes the 3rd `options` arg. */
    function twoLegOdds(
      main: { remainingRequests: number | null; usedRequests: number | null },
      leg: { remainingRequests: number | null; usedRequests: number | null },
    ): void {
      mocks.getOdds.mockImplementation(
        (async (
          _sport: string,
          _markets: string[],
          options?: { regions: string; bookmakers: string[] },
        ) => (options ? { data: [], ...leg } : { data: [{ raw: true }], ...main })) as typeof mocks.getOdds,
      );
    }

    it("a run that fails after a paid response still surfaces the quota headers and the request count", async () => {
      mocks.getOdds.mockResolvedValue({ data: [{ raw: true }], remainingRequests: 250, usedRequests: 19_750 });
      mocks.pickCreate.mockRejectedValue(new Error("fixture: pick write failed"));
      const err = vi.spyOn(console, "error").mockImplementation(() => {});

      const result = await processSport(SPORT, "key", gates());

      expect(result.status).toBe("failed");
      expect(result.error).toMatch(/pick write failed/);
      expect(result.oddsApiRemainingRequests).toBe(250);
      expect(result.oddsApiUsedRequests).toBe(19_750);
      expect(result.paidRequestCount).toBe(1);
      err.mockRestore();
    });

    it("an archive-enabled run counts the Pinnacle leg (paidRequestCount 2) and the latest headers win", async () => {
      process.env["LINE_ARCHIVE_ENABLED"] = "true";
      process.env["LINE_ARCHIVE_EU_PINNACLE"] = "true";
      twoLegOdds({ remainingRequests: 399, usedRequests: 19_601 }, { remainingRequests: 398, usedRequests: 19_602 });

      const result = await processSport(SPORT, "key", gates());

      expect(result.status).toBe("success");
      expect(mocks.getOdds).toHaveBeenCalledTimes(2);
      expect(result.paidRequestCount).toBe(2);
      expect(result.oddsApiRemainingRequests).toBe(398);
      expect(result.oddsApiUsedRequests).toBe(19_602);
    });

    it("absent quota headers surface as null, never 0", async () => {
      mocks.getOdds.mockResolvedValue({ data: [{ raw: true }], remainingRequests: null, usedRequests: null });

      const result = await processSport(SPORT, "key", gates());

      expect(result.status).toBe("success");
      expect(result.paidRequestCount).toBe(1);
      expect(result).toHaveProperty("oddsApiRemainingRequests", null);
      expect(result).toHaveProperty("oddsApiUsedRequests", null);
    });

    it("a later header-less response never erases an earlier reading, and a later reading replaces a null", async () => {
      process.env["LINE_ARCHIVE_ENABLED"] = "true";
      process.env["LINE_ARCHIVE_EU_PINNACLE"] = "true";
      twoLegOdds({ remainingRequests: 400, usedRequests: 100 }, { remainingRequests: null, usedRequests: null });
      const kept = await processSport(SPORT, "key", gates());
      expect(kept.paidRequestCount).toBe(2);
      expect(kept.oddsApiRemainingRequests).toBe(400);
      expect(kept.oddsApiUsedRequests).toBe(100);

      twoLegOdds({ remainingRequests: null, usedRequests: null }, { remainingRequests: 398, usedRequests: 2 });
      const replaced = await processSport(SPORT, "key", gates());
      expect(replaced.paidRequestCount).toBe(2);
      expect(replaced.oddsApiRemainingRequests).toBe(398);
      expect(replaced.oddsApiUsedRequests).toBe(2);
    });

    it("carries no paid accounting when no paid request was made (free-path sentinel key)", async () => {
      const result = await processSport(SPORT, "absent", gates());

      expect(mocks.getOdds).not.toHaveBeenCalled();
      expect(result).not.toHaveProperty("paidRequestCount");
      expect(result).not.toHaveProperty("oddsApiRemainingRequests");
      expect(result).not.toHaveProperty("oddsApiUsedRequests");
    });

    it("a FAILED primary request still surfaces BOTH quota headers its error carried (the client parses them on a 402/429)", async () => {
      mocks.getOdds.mockRejectedValue(
        Object.assign(new Error("The Odds API error: 429"), {
          status: 429,
          remainingRequests: 7,
          usedRequests: 19_993,
        }),
      );
      mocks.normalizeGames.mockReturnValue([]);
      mocks.scoreGames.mockReturnValue([]);
      const warn = vi.spyOn(console, "warn").mockImplementation(() => {});

      const result = await processSport(SPORT, "key", gates());

      expect(result.status).toBe("success");
      expect(result.paidRequestCount).toBe(1);
      expect(result.oddsApiRemainingRequests).toBe(7);
      expect(result.oddsApiUsedRequests).toBe(19_993);
      warn.mockRestore();
    });

    it("a FAILED preseason request records the headers its error carried on top of the primary's (latest wins, no stale used)", async () => {
      vi.mocked(isNflPreseasonFetchWindow).mockReturnValueOnce(true);
      mocks.getOdds.mockImplementation(async (sport) => {
        if (sport === "americanfootball_nfl_preseason") {
          throw Object.assign(new Error("The Odds API error: 402"), {
            status: 402,
            remainingRequests: 399,
            usedRequests: 19_601,
          });
        }
        return { data: [{ raw: true }], remainingRequests: 400, usedRequests: 19_600 };
      });
      const warn = vi.spyOn(console, "warn").mockImplementation(() => {});

      const result = await processSport(SPORT, "key", gates());

      expect(mocks.getOdds).toHaveBeenCalledTimes(2);
      expect(result.paidRequestCount).toBe(2);
      expect(result.oddsApiRemainingRequests).toBe(399);
      expect(result.oddsApiUsedRequests).toBe(19_601);
      warn.mockRestore();
    });

    it("a failed request whose error carries no headers leaves an earlier reading in place and never reads as 0", async () => {
      vi.mocked(isNflPreseasonFetchWindow).mockReturnValueOnce(true);
      mocks.getOdds.mockImplementation(async (sport) => {
        if (sport === "americanfootball_nfl_preseason") throw new Error("The Odds API request timed out");
        return { data: [{ raw: true }], remainingRequests: 400, usedRequests: 19_600 };
      });
      const warn = vi.spyOn(console, "warn").mockImplementation(() => {});

      const result = await processSport(SPORT, "key", gates());

      expect(result.paidRequestCount).toBe(2);
      expect(result.oddsApiRemainingRequests).toBe(400);
      expect(result.oddsApiUsedRequests).toBe(19_600);
      warn.mockRestore();
    });
  });

  // Nested (not a sibling describe) so it inherits the outer beforeEach above,
  // which resets every `mocks.*` call history and default resolved values
  // before each test — without it, mocks.getOdds call counts leak across
  // tests in this block.
  describe("EU Pinnacle line archive leg — double gate", () => {
    const ORIGINAL_ENABLED = process.env["LINE_ARCHIVE_ENABLED"];
    const ORIGINAL_EU_PINNACLE = process.env["LINE_ARCHIVE_EU_PINNACLE"];

    beforeEach(() => {
      delete process.env["LINE_ARCHIVE_ENABLED"];
      delete process.env["LINE_ARCHIVE_EU_PINNACLE"];
    });

    afterEach(() => {
      delete process.env["LINE_ARCHIVE_ENABLED"];
      delete process.env["LINE_ARCHIVE_EU_PINNACLE"];
      if (ORIGINAL_ENABLED !== undefined) process.env["LINE_ARCHIVE_ENABLED"] = ORIGINAL_ENABLED;
      if (ORIGINAL_EU_PINNACLE !== undefined) {
        process.env["LINE_ARCHIVE_EU_PINNACLE"] = ORIGINAL_EU_PINNACLE;
      }
    });

    it("makes exactly one Odds API request per sport when both flags are off (the default)", async () => {
      await processSport(SPORT, "key", gates());

      expect(mocks.getOdds).toHaveBeenCalledTimes(1);
    });

    it("makes a second request (regions=eu, bookmakers=pinnacle) only when both flags are true", async () => {
      process.env["LINE_ARCHIVE_ENABLED"] = "true";
      process.env["LINE_ARCHIVE_EU_PINNACLE"] = "true";

      await processSport(SPORT, "key", gates());

      expect(mocks.getOdds).toHaveBeenCalledTimes(2);
      expect(mocks.getOdds).toHaveBeenNthCalledWith(
        2,
        SPORT.key,
        ["h2h", "spreads", "totals"],
        { regions: "eu", bookmakers: ["pinnacle"] },
      );
    });

    it("does not make the second request when only one of the two flags is true", async () => {
      process.env["LINE_ARCHIVE_ENABLED"] = "true"; // LINE_ARCHIVE_EU_PINNACLE left unset

      await processSport(SPORT, "key", gates());

      expect(mocks.getOdds).toHaveBeenCalledTimes(1);
    });

    it("a Pinnacle-leg fetch failure is swallowed with a warning and never blocks the main run", async () => {
      process.env["LINE_ARCHIVE_ENABLED"] = "true";
      process.env["LINE_ARCHIVE_EU_PINNACLE"] = "true";
      const warnSpy = vi.spyOn(console, "warn").mockImplementation(() => {});

      // First call (main US-region fetch) succeeds; second call (the eu/pinnacle
      // leg, distinguished by the presence of the 3rd `options` arg) fails.
      mocks.getOdds.mockImplementation(
        (async (
          _sport: string,
          _markets: string[],
          options?: { regions: string; bookmakers: string[] },
        ) => {
          if (options) {
            throw new Error("eu region rate limited");
          }
          return { data: [{ raw: true }], remainingRequests: 400 };
        }) as typeof mocks.getOdds,
      );

      const result = await processSport(SPORT, "key", gates());

      expect(result.status).toBe("success");
      expect(result.picks).toBe(1);
      expect(mocks.pickCreate).toHaveBeenCalledTimes(1);
      expect(warnSpy).toHaveBeenCalledWith(
        expect.stringContaining("EU Pinnacle line archive failed"),
      );
      expect(warnSpy).toHaveBeenCalledWith(expect.stringContaining("eu region rate limited"));

      warnSpy.mockRestore();
    });
  });

  /**
   * Duplicate-row prevention. Production evidence (Neon, 2026-09-02): the same
   * contest exists up to three times in `games` (Odds API id, TheRundown
   * event_id, `espn:*` id), each with its own picks, because every writer keyed
   * only on externalId.
   */
  describe("game identity (no duplicate rows)", () => {
    const TWIN = {
      id: "game-espn",
      externalId: "espn:nfl:401872656",
      sportId: "sport-1",
      homeTeamName: "Kansas City Chiefs",
      awayTeamName: "Buffalo Bills",
      commenceTime: new Date(T_KICKOFF),
    };

    beforeEach(() => {
      delete process.env["GAME_IDENTITY_MERGE_DISABLED"];
      // The externalId is NEW (first identity lookup misses); later
      // findUnique calls are the post-enrichment reload.
      mocks.gameFindUnique.mockImplementation(async (args: unknown) => {
        const where = (args as { where?: { externalId?: string; id?: string } }).where;
        return where?.externalId ? null : { id: "game-espn" };
      });
    });

    afterEach(() => {
      delete process.env["GAME_IDENTITY_MERGE_DISABLED"];
    });

    it("writes this cycle's odds onto the existing ESPN-seeded row instead of creating a second one", async () => {
      mocks.normalizeGames.mockReturnValue([
        normalizedGame({
          externalId: "5f9f1b2c3d4e5a6b7c8d9e0f1a2b3c4d",
          homeTeam: "Kansas City Chiefs",
          awayTeam: "Buffalo Bills",
        }),
      ]);
      mocks.gameFindMany.mockResolvedValue([TWIN]);
      mocks.gameUpdate.mockResolvedValue({ id: "game-espn" });

      const result = await processSport(SPORT, "key", gates());

      expect(result.status).toBe("success");
      expect(mocks.gameUpsert).not.toHaveBeenCalled();
      expect(mocks.gameUpdate).toHaveBeenCalledWith(
        expect.objectContaining({ where: { id: "game-espn" } }),
      );
      // Downstream work is keyed to the REUSED row, not a new one.
      expect(mocks.enrichGameContext).toHaveBeenCalledWith(
        expect.objectContaining({ gameId: "game-espn" }),
      );
    });

    it("never downgrades stored full team names to a city-only feed name", async () => {
      // TheRundown failover cycle: city-only home/away names.
      mocks.normalizeGames.mockReturnValue([
        normalizedGame({
          externalId: "rundown-9f2",
          homeTeam: "Kansas City",
          awayTeam: "Buffalo",
        }),
      ]);
      mocks.gameFindMany.mockResolvedValue([TWIN]);
      // The twin update returns the names it kept (process-sport selects them).
      mocks.gameUpdate.mockResolvedValue({ id: "game-espn", homeTeamName: "Kansas City Chiefs", awayTeamName: "Buffalo Bills" });

      await processSport(SPORT, "key", gates());

      expect(mocks.gameUpdate).toHaveBeenCalledWith(
        expect.objectContaining({
          where: { id: "game-espn" },
          data: expect.objectContaining({
            homeTeamName: "Kansas City Chiefs",
            awayTeamName: "Buffalo Bills",
          }),
          select: expect.objectContaining({ homeTeamName: true, awayTeamName: true }),
        }),
      );
      expect(mocks.gameUpsert).not.toHaveBeenCalled();
      // The fixture guard probes with the STORED names, not the feed's city-only ones.
      expect(mocks.confirmBatch).toHaveBeenCalledWith(
        SPORT.key,
        [expect.objectContaining({ id: "game-espn", homeTeamName: "Kansas City Chiefs", awayTeamName: "Buffalo Bills" })],
      );
    });

    it("creates the row as before when the twin match is ambiguous", async () => {
      mocks.normalizeGames.mockReturnValue([
        normalizedGame({
          externalId: "odds-api-1",
          homeTeam: "Kansas City Chiefs",
          awayTeam: "Buffalo Bills",
        }),
      ]);
      // Two rows tie on kickoff distance → no honest winner.
      mocks.gameFindMany.mockResolvedValue([
        { ...TWIN, id: "twin-a", commenceTime: new Date(T_TWIN_EARLY) },
        {
          ...TWIN,
          id: "twin-b",
          externalId: "espn:americanfootball_nfl:401872656",
          commenceTime: new Date(T_TWIN_LATE),
        },
      ]);

      await processSport(SPORT, "key", gates());

      expect(mocks.gameUpdate).not.toHaveBeenCalled();
      expect(mocks.gameUpsert).toHaveBeenCalledWith(
        expect.objectContaining({ where: { externalId: "odds-api-1" } }),
      );
    });

    it("kill switch restores today's behaviour exactly (no twin scan, plain upsert)", async () => {
      process.env["GAME_IDENTITY_MERGE_DISABLED"] = "true";
      mocks.normalizeGames.mockReturnValue([
        normalizedGame({
          externalId: "odds-api-1",
          homeTeam: "Kansas City Chiefs",
          awayTeam: "Buffalo Bills",
        }),
      ]);
      mocks.gameFindMany.mockResolvedValue([TWIN]);

      await processSport(SPORT, "key", gates());

      expect(mocks.gameFindMany).not.toHaveBeenCalled();
      expect(mocks.gameUpdate).not.toHaveBeenCalled();
      expect(mocks.gameUpsert).toHaveBeenCalledWith(
        expect.objectContaining({ where: { externalId: "odds-api-1" } }),
      );
    });

    it("a twin is claimed by at most one feed row per cycle", async () => {
      mocks.normalizeGames.mockReturnValue([
        normalizedGame({
          externalId: "odds-api-1",
          homeTeam: "Kansas City Chiefs",
          awayTeam: "Buffalo Bills",
        }),
        normalizedGame({
          externalId: "odds-api-2",
          homeTeam: "Kansas City Chiefs",
          awayTeam: "Buffalo Bills",
        }),
      ]);
      mocks.gameFindMany.mockResolvedValue([TWIN]);
      const warnSpy = vi.spyOn(console, "warn").mockImplementation(() => {});

      await processSport(SPORT, "key", gates());

      // The first row claims the twin; the second row for the same contest is
      // SKIPPED, not routed to upsert-by-externalId. Falling through used to
      // create a second row (or, when the id was a merged alias, write onto
      // the tombstone) — 2026-09-03 automated review.
      expect(mocks.gameUpdate).toHaveBeenCalledTimes(1);
      expect(mocks.gameUpsert).not.toHaveBeenCalled();
      expect(warnSpy).toHaveBeenCalledWith(
        expect.stringContaining("skipping feed row odds-api-2: its contest was already claimed this cycle"),
      );
      warnSpy.mockRestore();
    });

    it("falls back to the plain upsert when the identity lookup throws", async () => {
      const warnSpy = vi.spyOn(console, "warn").mockImplementation(() => {});
      mocks.normalizeGames.mockReturnValue([
        normalizedGame({ externalId: "odds-api-1", homeTeam: "Kansas City Chiefs", awayTeam: "Buffalo Bills" }),
      ]);
      mocks.gameFindMany.mockRejectedValue(new Error("db down"));

      const result = await processSport(SPORT, "key", gates());

      expect(result.status).toBe("success");
      expect(mocks.gameUpsert).toHaveBeenCalledWith(
        expect.objectContaining({ where: { externalId: "odds-api-1" } }),
      );
      expect(warnSpy).toHaveBeenCalledWith(
        expect.stringContaining("game identity lookup failed"),
      );
      warnSpy.mockRestore();
    });

    /**
     * Name guard on the PLAIN upsert branch (ledger C-106, 2026-09-06). The twin
     * branch already applied preferLongerTeamName; the plain `update` did not,
     * so a city-only feed cycle overwrote "New York Yankees" with "New York"
     * on ten MLB rows and their picks could never be matched to a final.
     * Test fixtures only.
     */
    it("plain upsert update branch keeps the longer stored name in both directions when the identity lookup found the externalId row", async () => {
      const STORED = {
        id: "game-1",
        externalId: "odds-api-1",
        sportId: "sport-1",
        // Stored home is the full name, stored away is city-only.
        homeTeamName: "New York Yankees",
        awayTeamName: "Tampa Bay",
        commenceTime: new Date(T_KICKOFF),
        mergedIntoGameId: null,
      };
      mocks.gameFindUnique.mockImplementation(async (args: unknown) => {
        const where = (args as { where?: { externalId?: string; id?: string } }).where;
        return where?.externalId === "odds-api-1" ? STORED : { id: "game-1" };
      });
      // Feed cycle: home city-only (must not downgrade), away full (must upgrade).
      mocks.normalizeGames.mockReturnValue([
        normalizedGame({ externalId: "odds-api-1", homeTeam: "New York", awayTeam: "Tampa Bay Rays" }),
      ]);

      await processSport(SPORT, "key", gates());

      expect(mocks.gameUpdate).not.toHaveBeenCalled();
      expect(mocks.gameUpsert).toHaveBeenCalledWith(
        expect.objectContaining({
          where: { externalId: "odds-api-1" },
          update: expect.objectContaining({
            homeTeamName: "New York Yankees",
            awayTeamName: "Tampa Bay Rays",
          }),
        }),
      );
    });

    it("plain upsert update branch reads the stored names itself when the kill switch skipped the identity lookup", async () => {
      process.env["GAME_IDENTITY_MERGE_DISABLED"] = "true";
      mocks.gameFindUnique.mockImplementation(async (args: unknown) => {
        const where = (args as { where?: { externalId?: string; id?: string } }).where;
        return where?.externalId === "odds-api-1"
          ? { homeTeamName: "New York Yankees", awayTeamName: "Tampa Bay Rays" }
          : { id: "game-1" };
      });
      mocks.normalizeGames.mockReturnValue([
        normalizedGame({ externalId: "odds-api-1", homeTeam: "New York", awayTeam: "Tampa Bay" }),
      ]);

      await processSport(SPORT, "key", gates());

      // Still no twin scan under the kill switch; only the by-externalId read.
      expect(mocks.gameFindMany).not.toHaveBeenCalled();
      expect(mocks.gameUpsert).toHaveBeenCalledWith(
        expect.objectContaining({
          where: { externalId: "odds-api-1" },
          update: expect.objectContaining({
            homeTeamName: "New York Yankees",
            awayTeamName: "Tampa Bay Rays",
          }),
        }),
      );
    });

    it("plain upsert writes the feed names unchanged for a genuinely new row (no stored name to prefer)", async () => {
      // Identity describe default: the externalId lookup misses -> new row.
      mocks.normalizeGames.mockReturnValue([
        normalizedGame({ externalId: "odds-api-1", homeTeam: "New York", awayTeam: "Tampa Bay" }),
      ]);

      await processSport(SPORT, "key", gates());

      expect(mocks.gameUpsert).toHaveBeenCalledWith(
        expect.objectContaining({
          create: expect.objectContaining({ homeTeamName: "New York", awayTeamName: "Tampa Bay" }),
          update: expect.objectContaining({ homeTeamName: "New York", awayTeamName: "Tampa Bay" }),
        }),
      );
    });
  });
});

/**
 * FINDING 2 — the pick the customer sees must be the pick that gets graded.
 *
 * Settlement grades SPREAD/TOTAL against the write-once CLV lock
 * (`selectGradingLine` → `clvLockLine ?? line`, settle-sport.ts). The refresh
 * cycle used to rewrite `selection`, `line`, `reasoning` and `reasoningShort`
 * on every pass while the row was PENDING, so the published artifact walked
 * away from the number it would be settled at:
 *
 *   Tue  created at consensus -3.0 → clvLockLine = -3.0, card "Chiefs -3.0"
 *   Thu  consensus moves to -4.5   → card "Chiefs -4.5", lock still -3.0
 *   Chiefs win by 4 → we book a WIN at -3.0; every customer who opened /picks
 *                     after Thursday saw -4.5, which LOST.
 *
 * Grading at lock time is correct and is NOT changed here. What is fixed is the
 * published artifact drifting off it. These tests run the real pipeline write
 * path and then grade the row it produced with the real grader.
 */
describe("published bet terms are write-once (Finding 2 — display must equal the graded line)", () => {
  /** The number a customer reads off a card — parsed back out of `selection`. */
  function displayedNumber(selection: string): number {
    const match = selection.match(/[+-]?\d+(?:\.\d+)?$/);
    expect(match, `no number in selection "${selection}"`).toBeTruthy();
    return Number(match![0]);
  }

  beforeEach(() => {
    // This describe sits OUTSIDE `describe("processSport")`, so the reset in that
    // block's beforeEach does not reach it. Reset here or call history leaks in
    // from earlier tests and `mock.calls[0]` reads someone else's write.
    for (const mock of Object.values(mocks)) mock.mockReset();

    mocks.ingestionRunCreate.mockResolvedValue({ id: "run-1" });
    mocks.ingestionRunUpdate.mockResolvedValue({});
    mocks.getOdds.mockResolvedValue({ data: [{ raw: true }], remainingRequests: 400 });
    mocks.validateFreshness.mockReturnValue(true);
    mocks.validateOddsFreshness.mockReturnValue(true);
    mocks.freshGameIds.mockReturnValue(new Set());
    mocks.normalizeGames.mockReturnValue([normalizedGame()]);
    mocks.normalizeOdds.mockReturnValue([]);
    mocks.sportUpsert.mockResolvedValue({ id: "sport-1" });
    mocks.gameUpsert.mockResolvedValue({ id: "game-1", homeTeamName: "Chiefs", awayTeamName: "Bills" });
    mocks.gameUpdate.mockResolvedValue({ id: "game-1", homeTeamName: "Chiefs", awayTeamName: "Bills" });
    mocks.gameFindUnique.mockResolvedValue({ id: "game-1", homeTeamName: "Chiefs", awayTeamName: "Bills" });
    mocks.enrichGameContext.mockResolvedValue(undefined);
    mocks.getAtsForm.mockResolvedValue(null);
    mocks.getHeadToHeadForm.mockResolvedValue(null);
    mocks.pickCreate.mockResolvedValue({ id: "pick-1" });
    mocks.oddsCreateMany.mockResolvedValue({ count: 0 });
    mocks.buildPickSignalSnapshot.mockReturnValue({ pickId: "pick-1" });
    mocks.snapshotUpsert.mockResolvedValue({});
    mocks.gateDecisionCreateMany.mockResolvedValue({ count: 1 });
    mocks.resolveRundownApiKey.mockReturnValue("");
    mocks.fetchRundownEventsForSport.mockResolvedValue({ events: [], remaining: null, complete: true, failedDays: [] });
    // The reset above also wipes the C-111 confirmer stub the main describe
    // sets; without it the batch result is undefined, the guard refuses
    // every game, and no pick write is ever reached — the write-once terms
    // under test here live downstream of a CONFIRMED fixture.
    mocks.confirmBatch.mockImplementation(confirmAll);
    mocks.circuitState.mockReturnValue("closed");
    mocks.gameFindMany.mockResolvedValue([]);
    // The identity resolver matches the bare gameFindUnique row and routes
    // through the twin branch, whose record IS the gameUpdate result: it
    // must carry the id (and names), exactly as the main describe stubs it,
    // or confirmedGameIds fills with undefined and no pick is ever written.
    mocks.gameUpdate.mockResolvedValue({ id: "game-1", homeTeamName: "Chiefs", awayTeamName: "Bills" });
    mocks.pickUpsert.mockResolvedValue({ id: "pick-1" });
    mocks.supersedeUnpublished.mockResolvedValue(true);
    mocks.createGalaxySecondBook.mockReturnValue(undefined);
    mocks.eventsBelowBookmakerThreshold.mockReturnValue([]);
    mocks.mergeBookmakersIntoPrimary.mockImplementation((primary: unknown[]) => ({
      events: primary,
      filledGameIds: [],
      unmatchedSecondary: 0,
      skippedWellCovered: 0,
    }));
    process.env["ODDS_PROVIDER"] = "odds-api";
  });

  afterEach(() => {
    delete process.env["ODDS_PROVIDER"];
  });

  it("a refresh never rewrites selection / line / reasoning on a PENDING pick", async () => {
    mocks.scoreGames.mockReturnValue([scoredPick({ selection: "Chiefs -4.5", line: -4.5 })]);
    mocks.pickFindUnique.mockResolvedValue({
      id: "pick-1",
      result: "PENDING",
      selection: "Chiefs -3.0",
    });
    mocks.pickUpdateMany.mockResolvedValue({ count: 1 });

    await processSport(SPORT, "key", gates());

    const upd = mocks.pickUpdateMany.mock.calls[0]![0] as { data: Record<string, unknown> };
    // The four published-bet fields. `line` is what `selectGradingLine` falls
    // back to for legacy rows and what the TOTAL card prints; `selection` is the
    // SPREAD card's only number; the two reasoning strings QUOTE the handicap.
    expect(upd.data).not.toHaveProperty("selection");
    expect(upd.data).not.toHaveProperty("line");
    expect(upd.data).not.toHaveProperty("reasoning");
    expect(upd.data).not.toHaveProperty("reasoningShort");
    // Genuinely live fields still refresh — freezing the bet is not freezing the row.
    expect(upd.data).toHaveProperty("confidence");
    expect(upd.data).toHaveProperty("bookmakerCount");
  });

  it("mints display, lock and graded line as ONE value at creation", async () => {
    mocks.scoreGames.mockReturnValue([
      scoredPick({
        selection: "Chiefs -3.0",
        line: -3,
        // The engine's real reasoning QUOTES the handicap (scoring.ts), which is
        // why it is frozen with the other published terms.
        reasoning: "Chiefs -3.0 backed by 83% of 6 bookmakers.",
      }),
    ]);
    mocks.pickFindUnique.mockResolvedValue(null);
    mocks.pickUpdateMany.mockResolvedValue({ count: 0 });

    await processSport(SPORT, "key", gates());

    const created = (mocks.pickCreate.mock.calls[0]![0] as { data: Record<string, unknown> }).data;
    expect(created["clvLockLine"]).toBe(-3);
    expect(created["line"]).toBe(created["clvLockLine"]);
    expect(displayedNumber(created["selection"] as string)).toBe(created["line"]);
    expect(created["reasoning"]).toContain("-3.0");
  });

  it("END-TO-END: after the consensus moves, the number on the card is still the number settlement grades", async () => {
    // ── Tuesday: the pick is published at the consensus -3.0. ──
    mocks.scoreGames.mockReturnValue([
      scoredPick({
        selection: "Chiefs -3.0",
        line: -3,
        reasoning: "Chiefs -3.0 backed by 83% of 6 bookmakers.",
        reasoningShort: "83% of bookmakers favor Chiefs -3.0.",
      }),
    ]);
    mocks.pickFindUnique.mockResolvedValue(null);
    mocks.pickUpdateMany.mockResolvedValue({ count: 0 });

    await processSport(SPORT, "key", gates());

    const created = (mocks.pickCreate.mock.calls[0]![0] as { data: Record<string, unknown> }).data;
    // The stored row, exactly as the DB now holds it.
    const row = {
      selection: created["selection"] as string,
      line: created["line"] as number,
      reasoning: created["reasoning"] as string,
      clvLockLine: created["clvLockLine"] as number | null,
    };
    expect(row.clvLockLine).toBe(-3);

    // ── Thursday: the market moves to -4.5 and the refresh cycle runs again. ──
    // Clear BOTH write mocks: the create-path cycle above also calls updateMany
    // first (it returns count 0 before falling through to create), so reading
    // `calls[0]` below would read Tuesday's payload and the test would pass
    // against pre-fix code.
    mocks.pickCreate.mockClear();
    mocks.pickUpdateMany.mockClear();
    mocks.scoreGames.mockReturnValue([
      scoredPick({
        selection: "Chiefs -4.5",
        line: -4.5,
        reasoning: "Chiefs -4.5 backed by 91% of 6 bookmakers.",
        reasoningShort: "91% of bookmakers favor Chiefs -4.5.",
      }),
    ]);
    mocks.pickFindUnique.mockResolvedValue({
      id: "pick-1",
      result: "PENDING",
      selection: row.selection,
    });
    mocks.pickUpdateMany.mockResolvedValue({ count: 1 });

    await processSport(SPORT, "key", gates());

    // Apply the refresh payload to the stored row, the way Postgres would.
    const upd = (mocks.pickUpdateMany.mock.calls[0]![0] as { data: Record<string, unknown> }).data;
    Object.assign(row, upd);

    // The published bet is untouched by the move.
    expect(row.selection).toBe("Chiefs -3.0");
    expect(row.line).toBe(-3);
    expect(row.reasoning).toContain("-3.0");
    expect(row.clvLockLine).toBe(-3);

    // ── Saturday: Chiefs win 24-20 (by 4). Settlement grades the LOCK. ──
    const gradingLine = selectGradingLine(row);
    // THE FINDING-2 INVARIANT: the number a customer reads off the card is the
    // number settlement grades. Asserted at settlement time, on the real row.
    expect(displayedNumber(row.selection)).toBe(gradingLine);

    const graded = calculatePickResult(
      "SPREAD",
      row.selection,
      gradingLine,
      "Chiefs",
      24,
      20,
      "americanfootball_nfl",
      "Bills",
    );
    // Grading the DISPLAYED number and grading the LOCKED number must not be
    // two different bets. Pre-fix the card read "Chiefs -4.5" (4 - 4.5 < 0 =
    // LOSS) while we booked this WIN at -3.0.
    const gradedAtDisplayed = calculatePickResult(
      "SPREAD",
      row.selection,
      displayedNumber(row.selection),
      "Chiefs",
      24,
      20,
      "americanfootball_nfl",
      "Bills",
    );
    expect(graded).toBe("WIN");
    expect(gradedAtDisplayed).toBe(graded);
  });

  it("END-TO-END (TOTAL): the printed total and the graded total stay one number", async () => {
    mocks.scoreGames.mockReturnValue([
      scoredPick({ pickType: "TOTAL", selection: "OVER 45.0", line: 45 }),
    ]);
    mocks.pickFindUnique.mockResolvedValue(null);
    mocks.pickUpdateMany.mockResolvedValue({ count: 0 });

    await processSport(SPORT, "key", gates());
    const created = (mocks.pickCreate.mock.calls[0]![0] as { data: Record<string, unknown> }).data;
    const row = {
      selection: created["selection"] as string,
      line: created["line"] as number,
      clvLockLine: created["clvLockLine"] as number | null,
    };

    // The total drifts up to 48.5 on the next cycle. Clear the create-cycle's
    // own updateMany call first — see the SPREAD test above.
    mocks.pickCreate.mockClear();
    mocks.pickUpdateMany.mockClear();
    mocks.scoreGames.mockReturnValue([
      scoredPick({ pickType: "TOTAL", selection: "OVER 48.5", line: 48.5 }),
    ]);
    mocks.pickFindUnique.mockResolvedValue({
      id: "pick-1",
      result: "PENDING",
      selection: row.selection,
    });
    mocks.pickUpdateMany.mockResolvedValue({ count: 1 });

    await processSport(SPORT, "key", gates());
    Object.assign(
      row,
      (mocks.pickUpdateMany.mock.calls[0]![0] as { data: Record<string, unknown> }).data,
    );

    // A TOTAL card prints BOTH `selection` and `line`; they must agree with each
    // other and with the lock, or the same card contradicts itself.
    expect(row.selection).toBe("OVER 45.0");
    expect(row.line).toBe(45);
    expect(displayedNumber(row.selection)).toBe(selectGradingLine(row));
    expect(row.line).toBe(selectGradingLine(row));

    // A 45-point final pushes at the printed number — and is graded a PUSH.
    expect(
      calculatePickResult(
        "TOTAL",
        row.selection,
        selectGradingLine(row),
        "Chiefs",
        24,
        21,
        "americanfootball_nfl",
        "Bills",
      ),
    ).toBe("PUSH");
  });
});

describe("pickSelectionSide", () => {
  it("derives OVER/UNDER for totals regardless of the number", () => {
    expect(pickSelectionSide("TOTAL", "OVER 8.5")).toBe("OVER");
    expect(pickSelectionSide("TOTAL", "UNDER 9.0")).toBe("UNDER");
    expect(pickSelectionSide("TOTAL", "OVER 8.5")).not.toBe(
      pickSelectionSide("TOTAL", "UNDER 8.5"),
    );
  });

  it("derives the team for moneylines (multi-word names included)", () => {
    expect(pickSelectionSide("MONEYLINE", "Kansas City Chiefs ML (-150)")).toBe(
      "Kansas City Chiefs",
    );
    expect(pickSelectionSide("MONEYLINE", "Jets ML (+130)")).toBe("Jets");
  });

  it("derives the team for spreads by stripping only the trailing points token", () => {
    expect(pickSelectionSide("SPREAD", "Los Angeles Lakers -3.5")).toBe("Los Angeles Lakers");
    expect(pickSelectionSide("SPREAD", "Chiefs +7")).toBe("Chiefs");
    // A pure line move is NOT a side change…
    expect(pickSelectionSide("SPREAD", "Chiefs -4.0")).toBe(
      pickSelectionSide("SPREAD", "Chiefs -3.5"),
    );
    // …but the other team is.
    expect(pickSelectionSide("SPREAD", "Raiders +3.5")).not.toBe(
      pickSelectionSide("SPREAD", "Chiefs -3.5"),
    );
  });
});
