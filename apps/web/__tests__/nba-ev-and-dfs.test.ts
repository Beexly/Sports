import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { renderToStaticMarkup } from "react-dom/server";
import { afterEach, describe, expect, it, vi } from "vitest";

const dbMocks = vi.hoisted(() => ({
  isStubMode: vi.fn(() => true),
  findUnique: vi.fn(async () => null as unknown),
}));

vi.hoisted(() => {
  if (process.env.FORCE_REAL_PRISMA !== "true") {
    process.env.DATABASE_URL = "stub";
  }
});

vi.mock("@sports/db", () => ({
  isStubMode: dbMocks.isStubMode,
  db: {
    nbaSealedSlatePacket: {
      findUnique: dbMocks.findUnique,
    },
  },
}));

vi.mock("next/navigation", () => ({
  usePathname: () => "/fantasy/nba",
  useRouter: () => ({ push: vi.fn(), replace: vi.fn(), prefetch: vi.fn() }),
  useSearchParams: () => new URLSearchParams(),
}));

vi.mock("@/lib/pricing/tier-access", () => ({
  getViewerEntitlements: vi.fn(async () => ({
    canSeePremiumPicks: true,
    canUseFantasyFull: true,
  })),
}));

import {
  DISCRETE_DISPERSION_R,
  GET as GET_EV,
  STAT_ALIASES,
  __resetEvBoardCacheForTests,
  buildCorrelatedSlips,
  fetchLiveCrossBookBoard,
  loadEvBoard,
  loadStage0NbaScratchedSet,
  normStat,
  readNeonEvBoardSnapshot,
  sanitizeDiskPayload,
  type EvBoardPayload,
  type EvOpportunityRow,
} from "@/app/api/ev/route";
import NbaFantasyPage from "@/app/fantasy/nba/page";

const REPO_ROOT = path.resolve(__dirname, "../../..");
const tempDirs: string[] = [];

function makeTempDir(): string {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "gse-nba-ev-dfs-"));
  tempDirs.push(dir);
  return dir;
}

function isPureAscii(text: string): boolean {
  for (let i = 0; i < text.length; i += 1) {
    if (text.charCodeAt(i) > 127) return false;
  }
  return true;
}

function makeEvEdge(overrides: Partial<EvOpportunityRow>): EvOpportunityRow {
  return {
    id: overrides.id ?? "edge-nba-1",
    edge_type: "SHARP_VS_SOFT",
    sport: overrides.sport ?? "NBA",
    book: overrides.book ?? "PrizePicks",
    compare_book: "Pinnacle",
    player_name: overrides.player_name ?? "Nikola Jokic",
    team: overrides.team ?? "DEN",
    stat_display: overrides.stat_display ?? "Points",
    stat_key: overrides.stat_key ?? "pts",
    direction: overrides.direction ?? "OVER",
    soft_line: overrides.soft_line ?? 26.5,
    sharp_line: overrides.sharp_line ?? 28.5,
    line_gap: 2.0,
    fair_prob: 0.59,
    conviction_score: 59,
    ev_5flex_pct: overrides.ev_5flex_pct ?? 8.5,
    ev_6flex_pct: 8.8,
    kelly_units: 0.68,
    snapshot_age_minutes: 1.0,
    start_time: overrides.start_time,
  };
}

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
  __resetEvBoardCacheForTests();
  dbMocks.isStubMode.mockReset().mockReturnValue(true);
  dbMocks.findUnique.mockReset().mockResolvedValue(null);
  while (tempDirs.length > 0) {
    const dir = tempDirs.pop();
    if (dir && fs.existsSync(dir)) {
      fs.rmSync(dir, { recursive: true, force: true });
    }
  }
});

describe("NBA +EV Scanner & DFS Slate Integration", () => {
  it("loads Stage-0 NBA scratched, doubtful, and book-pulled sets from latest and dated files", () => {
    vi.useFakeTimers();
    vi.setSystemTime(new Date("2026-12-02T18:00:00Z"));
    const liveSet = loadStage0NbaScratchedSet();
    expect(liveSet.size).toBeGreaterThan(0);
    expect(liveSet.has("anthony edwards")).toBe(true);
    expect(liveSet.has("lebron james")).toBe(true);

    vi.setSystemTime(new Date("2026-12-04T18:00:00Z"));
    const staleSet = loadStage0NbaScratchedSet();
    expect(staleSet.size).toBe(0);
    vi.useRealTimers();

    const tmpRoot = makeTempDir();
    fs.mkdirSync(path.join(tmpRoot, "data", "nba"), { recursive: true });
    fs.writeFileSync(
      path.join(tmpRoot, "data", "nba", "stage0_truth_2026-12-03.json"),
      JSON.stringify({
        scratched_players: ["Jaren Jackson Jr."],
        doubtful_players: ["Kawhi Leonard"],
        book_pulled_star_names: ["Stephen Curry"],
      }),
      "utf-8",
    );
    const datedSet = loadStage0NbaScratchedSet(tmpRoot);
    expect(datedSet.has("jaren jackson")).toBe(true);
    expect(datedSet.has("kawhi leonard")).toBe(true);
    expect(datedSet.has("stephen curry")).toBe(true);
  });

  it("filters scratched NBA players at sanitizeDiskPayload and buildCorrelatedSlips", () => {
    const nowMs = Date.now();
    const nbaScratched = new Set(["anthony edwards", "lebron james"]);
    const payload: EvBoardPayload = {
      generated_at: new Date(nowMs - 60_000).toISOString(),
      counts: {
        total_edges: 4,
        sharp_vs_soft: 4,
        cross_book_gaps: 0,
        correlated_slips: 0,
        by_sport: { NFL: 0, NBA: 4, NHL: 0, CFB: 0 },
      },
      edges: [
        makeEvEdge({ id: "ant-pts", player_name: "Anthony Edwards", team: "MIN", stat_key: "pts", stat_display: "Points" }),
        makeEvEdge({ id: "ant-ast", player_name: "Anthony Edwards", team: "MIN", stat_key: "ast", stat_display: "Assists" }),
        makeEvEdge({ id: "jokic-pts", player_name: "Nikola Jokic", team: "DEN", stat_key: "pts", stat_display: "Points" }),
        makeEvEdge({ id: "murray-ast", player_name: "Jamal Murray", team: "DEN", stat_key: "ast", stat_display: "Assists" }),
      ],
      correlated_slips: [],
    };

    const sanitized = sanitizeDiskPayload(payload, nowMs, new Set(), nbaScratched);
    expect(sanitized).not.toBeNull();
    expect(sanitized!.edges.map((e) => e.player_name)).toEqual([
      "Nikola Jokic",
      "Jamal Murray",
    ]);
    expect(sanitized!.counts.by_sport.NBA).toBe(2);
    expect(sanitized!.correlated_slips).toHaveLength(1);
    expect(sanitized!.correlated_slips[0]?.team).toBe("DEN");

    const directSlips = buildCorrelatedSlips(
      [
        makeEvEdge({ player_name: "LeBron James", team: "LAL", stat_key: "pts" }),
        makeEvEdge({ player_name: "Austin Reaves", team: "LAL", stat_key: "ast" }),
      ],
      8,
      nbaScratched,
    );
    expect(directSlips).toEqual([]);
  });

  it("filters scratched NBA players across Pinnacle Arcadia, PrizePicks, and Underdog live fetch sites", async () => {
    const freshHeader = new Date(Date.now() - 60_000).toUTCString();
    const futureTipoff = new Date(Date.now() + 3 * 3600_000).toISOString();
    const nbaScratched = new Set(["anthony edwards", "lebron james"]);

    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.includes("/leagues/487/matchups")) {
        return new Response(
          JSON.stringify([
            { id: 10, parentId: null, startTime: futureTipoff },
            {
              id: 401,
              parentId: 10,
              startTime: futureTipoff,
              special: { category: "Player Props", description: "Anthony Edwards Total Points" },
              participants: [{ id: 1, name: "Over" }, { id: 2, name: "Under" }],
            },
            {
              id: 402,
              parentId: 10,
              startTime: futureTipoff,
              special: { category: "Player Props", description: "LeBron James Total Assists" },
              participants: [{ id: 3, name: "Over" }, { id: 4, name: "Under" }],
            },
            {
              id: 403,
              parentId: 10,
              startTime: futureTipoff,
              special: { category: "Player Props", description: "Nikola Jokic Total Steals" },
              participants: [{ id: 5, name: "Over" }, { id: 6, name: "Under" }],
            },
          ]),
          { status: 200, headers: { date: freshHeader } },
        );
      }
      if (url.includes("/leagues/487/markets/straight")) {
        return new Response(
          JSON.stringify([
            {
              matchupId: 401,
              type: "total",
              isAlternate: false,
              cutoffAt: futureTipoff,
              prices: [
                { participantId: 1, points: 26.5, price: -145 },
                { participantId: 2, points: 26.5, price: 115 },
              ],
            },
            {
              matchupId: 402,
              type: "total",
              isAlternate: false,
              cutoffAt: futureTipoff,
              prices: [
                { participantId: 3, points: 8.5, price: -145 },
                { participantId: 4, points: 8.5, price: 115 },
              ],
            },
            {
              matchupId: 403,
              type: "total",
              isAlternate: false,
              cutoffAt: futureTipoff,
              prices: [
                { participantId: 5, points: 1.5, price: -145 },
                { participantId: 6, points: 1.5, price: 115 },
              ],
            },
          ]),
          { status: 200, headers: { date: freshHeader } },
        );
      }
      const { hostname } = new URL(url);
      if (hostname === "guest.api.arcadia.pinnacle.com") {
        return new Response("[]", { status: 200, headers: { date: freshHeader } });
      }
      if (hostname === "partner-api.prizepicks.com") {
        return new Response(
          JSON.stringify({
            data: [
              {
                attributes: {
                  odds_type: "standard",
                  stat_type: "Points",
                  line_score: 24.5,
                  start_time: futureTipoff,
                  status: "pre_game",
                },
                relationships: { new_player: { data: { id: "pp_ant" } }, league: { data: { id: "7" } } },
              },
              {
                attributes: {
                  odds_type: "standard",
                  stat_type: "Steals",
                  line_score: 1.5,
                  start_time: futureTipoff,
                  status: "pre_game",
                },
                relationships: { new_player: { data: { id: "pp_jok" } }, league: { data: { id: "7" } } },
              },
            ],
            included: [
              { type: "new_player", id: "pp_ant", attributes: { display_name: "Anthony Edwards", team: "MIN" } },
              { type: "new_player", id: "pp_jok", attributes: { display_name: "Nikola Jokic", team: "DEN" } },
            ],
          }),
          { status: 200, headers: { date: freshHeader } },
        );
      }
      if (url.includes("sport_id=NBA")) {
        return new Response(
          JSON.stringify({
            games: [{ id: 500, abbreviated_title: "LAL@DEN", away_team_id: "t_lal", home_team_id: "t_den", scheduled_at: futureTipoff }],
            appearances: [
              { id: "a_leb", player_id: "u_leb", match_id: 500, team_id: "t_lal" },
              { id: "a_jok", player_id: "u_jok", match_id: 500, team_id: "t_den" },
            ],
            players: [
              { id: "u_leb", first_name: "LeBron", last_name: "James", team: "LAL" },
              { id: "u_jok", first_name: "Nikola", last_name: "Jokic", team: "DEN" },
            ],
            over_under_lines: [
              {
                status: "active",
                stat_value: 7.5,
                expires_at: futureTipoff,
                over_under: { appearance_stat: { appearance_id: "a_leb", stat: "assists", display_stat: "Assists" } },
                options: [{ choice: "higher", payout_multiplier: 1.0 }, { choice: "lower", payout_multiplier: 1.0 }],
              },
              {
                status: "active",
                stat_value: 1.5,
                expires_at: futureTipoff,
                over_under: { appearance_stat: { appearance_id: "a_jok", stat: "steals", display_stat: "Steals" } },
                options: [{ choice: "higher", payout_multiplier: 1.0 }, { choice: "lower", payout_multiplier: 1.0 }],
              },
            ],
          }),
          { status: 200, headers: { date: freshHeader } },
        );
      }
      return new Response(JSON.stringify({ over_under_lines: [] }), {
        status: 200,
        headers: { date: freshHeader },
      });
    });

    vi.stubGlobal("fetch", fetchMock);
    const board = await fetchLiveCrossBookBoard(nbaScratched);
    const names = board.edges.map((e) => e.player_name);
    expect(names).not.toContain("Anthony Edwards");
    expect(names).not.toContain("LeBron James");
    expect(names).toContain("Nikola Jokic");
    expect(board.edges.every((e) => e.stat_key === "stl")).toBe(true);

    const routeSrc = fs.readFileSync(
      path.join(REPO_ROOT, "apps/web/app/api/ev/route.ts"),
      "utf-8",
    );
    const matches = routeSrc.match(/nbaScratched\.has\(normPlayer\)/g) ?? [];
    expect(matches.length).toBeGreaterThanOrEqual(4);
  });

  it("includes all required NBA STAT_ALIASES and DISCRETE_DISPERSION_R entries", () => {
    expect(STAT_ALIASES.steals).toBe("stl");
    expect(STAT_ALIASES.blocks).toBe("blk");
    expect(STAT_ALIASES.blks_stls).toBe("stocks");
    expect(STAT_ALIASES.blocks_steals).toBe("stocks");
    expect(STAT_ALIASES.stocks).toBe("stocks");
    expect(STAT_ALIASES.turnovers).toBe("tov");
    expect(STAT_ALIASES.tov).toBe("tov");
    expect(STAT_ALIASES.points_rebounds_assists).toBe("pra");
    expect(STAT_ALIASES["3pm"]).toBe("threes");
    expect(STAT_ALIASES["3_pointers_made"]).toBe("threes");
    expect(STAT_ALIASES.three_pointers).toBe("threes");

    expect(normStat("Steals", "NBA")).toBe("stl");
    expect(normStat("Blocks", "NBA")).toBe("blk");
    expect(normStat("Blks+Stls", "NBA")).toBe("stocks");
    expect(normStat("Turnovers", "NBA")).toBe("tov");
    expect(normStat("3PM", "NBA")).toBe("threes");
    expect(normStat("3-Pointers Made", "NBA")).toBe("threes");

    expect(DISCRETE_DISPERSION_R.stl).toBe(2.8);
    expect(DISCRETE_DISPERSION_R.blk).toBe(2.4);
    expect(DISCRETE_DISPERSION_R.stocks).toBe(3.4);
    expect(DISCRETE_DISPERSION_R.tov).toBe(4.5);
  });

  it("removes all fictional players and enforces pure ASCII, zero jargon, zero % badges, and zero affiliate links on /fantasy/nba", async () => {
    const slateSrc = fs.readFileSync(
      path.join(REPO_ROOT, "apps/web/lib/fantasy/nba-slate.ts"),
      "utf-8",
    );
    const pageSrc = fs.readFileSync(
      path.join(REPO_ROOT, "apps/web/app/fantasy/nba/page.tsx"),
      "utf-8",
    );
    const routeSrc = fs.readFileSync(
      path.join(REPO_ROOT, "apps/web/app/api/ev/route.ts"),
      "utf-8",
    );
    const scannerSrc = fs.readFileSync(
      path.join(REPO_ROOT, "scripts/ops/gse_ev_pickem_scanner.py"),
      "utf-8",
    );

    for (const src of [slateSrc, pageSrc, routeSrc, scannerSrc]) {
      expect(isPureAscii(src)).toBe(true);
      expect(src).not.toMatch(/[\u2014\u2013]/);
    }

    const html = renderToStaticMarkup(await NbaFantasyPage());
    const mainStart = html.indexOf("<main");
    const mainEnd = html.indexOf("</main>");
    expect(mainStart).toBeGreaterThan(-1);
    expect(mainEnd).toBeGreaterThan(mainStart);
    const mainHtml = html.slice(mainStart, mainEnd + "</main>".length);
    expect(isPureAscii(mainHtml)).toBe(true);
    expect(mainHtml).not.toMatch(/[\u2014\u2013]/);
    expect(mainHtml).toContain("NBA Daily Fantasy Slate");
    expect(mainHtml).not.toContain("Verified DraftKings salaries");

    for (const fakeName of [
      "Marcus Bell",
      "DeAndre Cole",
      "Tyrone Webb",
      "Julian Frost",
      "Aaron Steele",
      "Jonah Pierce",
      "NBA_SLATE",
    ]) {
      expect(slateSrc).not.toContain(fakeName);
      expect(pageSrc).not.toContain(fakeName);
      expect(html).not.toContain(fakeName);
    }

    for (const jargon of [
      "JEV",
      "Sinkhorn",
      "Cholesky",
      "HMNN",
      "DropConnect",
      "tau_hat",
      "Romano CQR",
      "10,000 worlds",
      "Optimal Transport",
    ]) {
      expect(pageSrc).not.toContain(jargon);
      expect(html).not.toContain(jargon);
    }

    const mainText = mainHtml.replace(/<[^>]+>/g, " ");
    expect(mainText).not.toMatch(/\d+\s*%/);
    expect(pageSrc).not.toMatch(/[?&](?:ref|aff)=|draftkings\.com\/r\/|fanduel\.com\/r\/|prizepicks\.com|underdogfantasy\.com/i);
  });

  it("races live cross-book fetch in loadEvBoard without disk short-circuit and filters GET(?sport=NBA)", async () => {
    const freshHeader = new Date(Date.now() - 60_000).toUTCString();
    const futureTipoff = new Date(Date.now() + 3 * 3600_000).toISOString();

    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.includes("/leagues/487/matchups")) {
        return new Response(
          JSON.stringify([
            { id: 10, parentId: null, startTime: futureTipoff },
            {
              id: 501,
              parentId: 10,
              startTime: futureTipoff,
              special: { category: "Player Props", description: "Nikola Jokic Total Steals" },
              participants: [{ id: 1, name: "Over" }, { id: 2, name: "Under" }],
            },
          ]),
          { status: 200, headers: { date: freshHeader } },
        );
      }
      if (url.includes("/leagues/487/markets/straight")) {
        return new Response(
          JSON.stringify([
            {
              matchupId: 501,
              type: "total",
              isAlternate: false,
              cutoffAt: futureTipoff,
              prices: [
                { participantId: 1, points: 1.5, price: -145 },
                { participantId: 2, points: 1.5, price: 115 },
              ],
            },
          ]),
          { status: 200, headers: { date: freshHeader } },
        );
      }
      if (url.includes("/leagues/1456/matchups")) {
        return new Response(
          JSON.stringify([
            { id: 20, parentId: null, startTime: futureTipoff },
            {
              id: 601,
              parentId: 20,
              startTime: futureTipoff,
              special: { category: "Player Props", description: "Connor McDavid Total Shots on Goal" },
              participants: [{ id: 1, name: "Over" }, { id: 2, name: "Under" }],
            },
          ]),
          { status: 200, headers: { date: freshHeader } },
        );
      }
      if (url.includes("/leagues/1456/markets/straight")) {
        return new Response(
          JSON.stringify([
            {
              matchupId: 601,
              type: "total",
              isAlternate: false,
              cutoffAt: futureTipoff,
              prices: [
                { participantId: 1, points: 3.5, price: -145 },
                { participantId: 2, points: 3.5, price: 115 },
              ],
            },
          ]),
          { status: 200, headers: { date: freshHeader } },
        );
      }
      const { hostname } = new URL(url);
      if (hostname === "guest.api.arcadia.pinnacle.com") {
        return new Response("[]", { status: 200, headers: { date: freshHeader } });
      }
      if (hostname === "partner-api.prizepicks.com") {
        return new Response(
          JSON.stringify({
            data: [
              {
                attributes: {
                  odds_type: "standard",
                  stat_type: "Steals",
                  line_score: 1.5,
                  start_time: futureTipoff,
                  status: "pre_game",
                },
                relationships: { new_player: { data: { id: "pp_jok" } }, league: { data: { id: "7" } } },
              },
              {
                attributes: {
                  odds_type: "standard",
                  stat_type: "Shots On Goal",
                  line_score: 3.5,
                  start_time: futureTipoff,
                  status: "pre_game",
                },
                relationships: { new_player: { data: { id: "pp_mcd" } }, league: { data: { id: "8" } } },
              },
            ],
            included: [
              { type: "new_player", id: "pp_jok", attributes: { display_name: "Nikola Jokic", team: "DEN" } },
              { type: "new_player", id: "pp_mcd", attributes: { display_name: "Connor McDavid", team: "EDM" } },
            ],
          }),
          { status: 200, headers: { date: freshHeader } },
        );
      }
      return new Response(JSON.stringify({ over_under_lines: [] }), {
        status: 200,
        headers: { date: freshHeader },
      });
    });

    vi.stubGlobal("fetch", fetchMock);
    const board = await loadEvBoard(new Set());
    expect(board.source).toBe("live");
    expect(board.edges.some((e) => e.sport === "NBA")).toBe(true);
    expect(board.edges.some((e) => e.sport === "NHL")).toBe(true);

    // Calling GET() with no args still returns all sports
    const allRes = await GET_EV();
    expect(allRes.status).toBe(200);
    const allJson = (await allRes.json()) as {
      counts: { total_edges: number; by_sport: Record<string, number> };
      edges: EvOpportunityRow[];
    };
    expect(allJson.counts.by_sport.NBA).toBeGreaterThanOrEqual(1);
    expect(allJson.counts.by_sport.NHL).toBeGreaterThanOrEqual(1);
    expect(allJson.edges.length).toBeGreaterThanOrEqual(2);

    // Calling GET(?sport=NBA) filters edges to NBA while preserving full by_sport counts
    const nbaRes = await GET_EV(new Request("http://localhost:3000/api/ev?sport=NBA"));
    expect(nbaRes.status).toBe(200);
    const nbaJson = (await nbaRes.json()) as {
      counts: { total_edges: number; by_sport: Record<string, number> };
      edges: EvOpportunityRow[];
      correlatedSlips: Array<{ sport: string }>;
    };
    expect(nbaJson.edges.length).toBeGreaterThanOrEqual(1);
    expect(nbaJson.edges.every((e) => e.sport === "NBA")).toBe(true);
    expect(nbaJson.counts.total_edges).toBe(nbaJson.edges.length);
    expect(nbaJson.counts.by_sport.NHL).toBeGreaterThanOrEqual(1);
    expect(nbaJson.correlatedSlips.every((s) => s.sport === "NBA")).toBe(true);
  });

  it("reads fresh Neon EV snapshot outside 08:30-12:30 UTC sleep window and applies Stage-0 NBA scratch filtering", async () => {
    const outsideSleepMs = Date.parse("2026-12-03T18:00:00.000Z");
    vi.useFakeTimers();
    vi.setSystemTime(outsideSleepMs);

    dbMocks.isStubMode.mockReturnValue(false);
    const snapshotPayload: EvBoardPayload = {
      generated_at: new Date(outsideSleepMs - 10 * 60_000).toISOString(),
      counts: {
        total_edges: 3,
        sharp_vs_soft: 3,
        cross_book_gaps: 0,
        correlated_slips: 0,
        by_sport: { NFL: 0, NBA: 2, NHL: 1, CFB: 0 },
      },
      edges: [
        makeEvEdge({
          id: "neon-nba-ant",
          sport: "NBA",
          player_name: "Anthony Edwards",
          team: "MIN",
          stat_key: "pts",
          stat_display: "Points",
        }),
        makeEvEdge({
          id: "neon-nba-jokic",
          sport: "NBA",
          player_name: "Nikola Jokic",
          team: "DEN",
          stat_key: "pts",
          stat_display: "Points",
        }),
        makeEvEdge({
          id: "neon-nhl-mcdavid",
          sport: "NHL",
          player_name: "Connor McDavid",
          team: "EDM",
          stat_key: "sog",
          stat_display: "Shots on Goal",
        }),
      ],
      correlated_slips: [],
    };
    dbMocks.findUnique.mockResolvedValue({
      id: "ev_board_v1_latest",
      sealedAt: new Date(outsideSleepMs - 10 * 60_000),
      payloadJson: snapshotPayload,
    });

    const board = await readNeonEvBoardSnapshot(outsideSleepMs, new Set(["anthony edwards"]));
    expect(dbMocks.findUnique).toHaveBeenCalledTimes(1);
    expect(dbMocks.findUnique).toHaveBeenCalledWith({
      where: { id: "ev_board_v1_latest" },
    });
    expect(board).not.toBeNull();
    expect(board!.source).toBe("neon_live");
    expect(board!.edges.map((e) => e.player_name)).toEqual([
      "Nikola Jokic",
      "Connor McDavid",
    ]);
    expect(board!.counts.by_sport.NBA).toBe(1);
    expect(board!.counts.by_sport.NHL).toBe(1);
  });

  it("issues zero Neon DB queries during the 08:30-12:30 UTC sleep window", async () => {
    const insideSleepMs = Date.parse("2026-12-03T10:00:00.000Z");
    vi.useFakeTimers();
    vi.setSystemTime(insideSleepMs);

    dbMocks.isStubMode.mockReturnValue(false);
    const board = await readNeonEvBoardSnapshot(insideSleepMs, new Set());
    expect(board).toBeNull();
    expect(dbMocks.findUnique).not.toHaveBeenCalled();
  });

  it("serves ?sport=NBA filtered Neon EV board with Cache-Control: no-store", async () => {
    const outsideSleepMs = Date.parse("2026-12-03T18:15:00.000Z");
    vi.useFakeTimers();
    vi.setSystemTime(outsideSleepMs);

    dbMocks.isStubMode.mockReturnValue(false);
    const snapshotPayload: EvBoardPayload = {
      generated_at: new Date(outsideSleepMs - 5 * 60_000).toISOString(),
      counts: {
        total_edges: 2,
        sharp_vs_soft: 2,
        cross_book_gaps: 0,
        correlated_slips: 0,
        by_sport: { NFL: 0, NBA: 1, NHL: 1, CFB: 0 },
      },
      edges: [
        makeEvEdge({
          id: "neon-nba-jokic-2",
          sport: "NBA",
          player_name: "Nikola Jokic",
          team: "DEN",
          stat_key: "pts",
          stat_display: "Points",
        }),
        makeEvEdge({
          id: "neon-nhl-mcdavid-2",
          sport: "NHL",
          player_name: "Connor McDavid",
          team: "EDM",
          stat_key: "sog",
          stat_display: "Shots on Goal",
        }),
      ],
      correlated_slips: [],
    };
    dbMocks.findUnique.mockResolvedValue({
      id: "ev_board_v1_latest",
      sealedAt: new Date(outsideSleepMs - 5 * 60_000),
      payloadJson: snapshotPayload,
    });

    const loaded = await loadEvBoard(new Set());
    expect(loaded.source).toBe("neon_live");

    const res = await GET_EV(new Request("http://localhost:3000/api/ev?sport=NBA"));
    expect(res.status).toBe(200);
    expect(res.headers.get("Cache-Control")).toContain("no-store");
    const json = (await res.json()) as {
      source: string;
      counts: { total_edges: number; by_sport: Record<string, number> };
      edges: EvOpportunityRow[];
    };
    expect(json.source).toBe("neon_live");
    expect(json.edges).toHaveLength(1);
    expect(json.edges[0]?.sport).toBe("NBA");
    expect(json.counts.total_edges).toBe(1);
    expect(json.counts.by_sport.NHL).toBe(1);
  });

  it("enforces 15m Neon snapshot max age, filters start_time <= now, and isolates windowSlot", async () => {
    const nowMs = Date.parse("2026-12-04T18:00:00.000Z");
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(nowMs);
    dbMocks.isStubMode.mockReturnValue(false);

    // 1) Stale (> 15m) Neon snapshot is rejected
    dbMocks.findUnique.mockResolvedValueOnce({
      id: "ev_board_v1_latest",
      windowSlot: "EV_BOARD_LATEST",
      sealedAt: new Date(nowMs - 20 * 60_000),
      payloadJson: {
        generated_at: new Date(nowMs - 20 * 60_000).toISOString(),
        counts: { total_edges: 1, correlated_slips: 0, by_sport: { NBA: 1 } },
        edges: [makeEvEdge({ id: "stale-edge", start_time: new Date(nowMs + 3600_000).toISOString() })],
        correlated_slips: [],
      },
    });
    expect(await readNeonEvBoardSnapshot(nowMs, new Set())).toBeNull();

    // 2) Wrong windowSlot (DAILY_MORNING) is rejected
    dbMocks.findUnique.mockResolvedValueOnce({
      id: "ev_board_v1_latest",
      windowSlot: "DAILY_MORNING",
      sealedAt: new Date(nowMs - 2 * 60_000),
      payloadJson: {
        generated_at: new Date(nowMs - 2 * 60_000).toISOString(),
        counts: { total_edges: 1, correlated_slips: 0, by_sport: { NBA: 1 } },
        edges: [makeEvEdge({ id: "wrong-slot", start_time: new Date(nowMs + 3600_000).toISOString() })],
        correlated_slips: [],
      },
    });
    expect(await readNeonEvBoardSnapshot(nowMs, new Set())).toBeNull();

    // 3) Past start_time <= now is filtered out while future start_time > now is kept
    dbMocks.findUnique.mockResolvedValueOnce({
      id: "ev_board_v1_latest",
      windowSlot: "EV_BOARD_LATEST",
      sealedAt: new Date(nowMs - 2 * 60_000),
      payloadJson: {
        generated_at: new Date(nowMs - 2 * 60_000).toISOString(),
        counts: { total_edges: 2, correlated_slips: 0, by_sport: { NBA: 2 } },
        edges: [
          makeEvEdge({ id: "past-edge", player_name: "Past Player", start_time: new Date(nowMs - 60_000).toISOString() }),
          makeEvEdge({ id: "future-edge", player_name: "Future Player", start_time: new Date(nowMs + 3600_000).toISOString() }),
        ],
        correlated_slips: [],
      },
    });
    const fresh = await readNeonEvBoardSnapshot(nowMs, new Set());
    expect(fresh).not.toBeNull();
    expect(fresh!.edges.map((e) => e.player_name)).toEqual(["Future Player"]);
  });
});
