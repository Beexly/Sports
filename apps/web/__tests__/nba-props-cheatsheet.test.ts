// @vitest-environment jsdom
import fs from "node:fs";
import path from "node:path";
import React from "react";
import { describe, expect, it, vi, afterEach, beforeEach } from "vitest";
import { render, fireEvent, screen } from "@testing-library/react";

const dbMocks = vi.hoisted(() => ({
  isStubMode: vi.fn<() => boolean>(() => true),
  findFirst: vi.fn(),
}));

vi.mock("@sports/db", () => ({
  db: {
    nbaSealedSlatePacket: {
      findFirst: dbMocks.findFirst,
    },
  },
  isStubMode: dbMocks.isStubMode,
}));

import {
  GET,
  buildHumanReason,
  buildNbaPropsPayload,
  clampConviction,
  computeAltLines,
  computeEmpiricalFairLine,
  computeFairLine,
  computeHitRatePct,
  normalizeNbaTeamAbbr,
  normalizePlayerKey,
  type NbaPropsApiPayload,
} from "@/app/api/props/nba/route";
import {
  NbaPropCheatsheet,
  PropsSportTabs,
} from "@/components/props/NbaPropCheatsheet";

const OWNED_FILES = [
  "app/api/props/nba/route.ts",
  "components/props/NbaPropCheatsheet.tsx",
  "app/props/page.tsx",
  "__tests__/nba-props-cheatsheet.test.ts",
] as const;

const CRON_ASCII_FILES = [
  "app/api/cron/refresh-nba-slate/route.ts",
] as const;

const JARGON_PATTERN =
  /\b(JEV|Sinkhorn|Cholesky|HMNN|DropConnect|tau_hat|CRPS|LRAPM|Kalman|Brier|ECE)\b|10,000\s+worlds|Romano\s+CQR|\bL(?:0[1-9]|1[1-9]|2[0-6])\b|\bL10_/i;

const BANNED_HYPE_PATTERN =
  /\b(lock|locked|locks|guaranteed|hammer|smash|free money|easy money|sure thing|sharp money|smart money|can't lose|cant lose)\b/i;

function readOwnedWebFile(relPath: string): string {
  const candidates = [
    path.resolve(process.cwd(), relPath),
    path.resolve(process.cwd(), "apps", "web", relPath),
  ];
  for (const p of candidates) {
    if (fs.existsSync(p)) {
      return fs.readFileSync(p, "utf-8");
    }
  }
  throw new Error(`Could not locate ${relPath}`);
}

function readRepoRelativeFile(relPath: string): string {
  const candidates = [
    path.resolve(process.cwd(), relPath),
    path.resolve(process.cwd(), "..", relPath),
    path.resolve(process.cwd(), "..", "..", relPath),
  ];
  for (const p of candidates) {
    if (fs.existsSync(p)) {
      return fs.readFileSync(p, "utf-8");
    }
  }
  throw new Error(`Could not locate ${relPath}`);
}

describe("NBA Props Cheatsheet API and UI", () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date("2026-12-02T18:00:00Z"));
    dbMocks.isStubMode.mockReset().mockReturnValue(true);
    dbMocks.findFirst.mockReset().mockResolvedValue(null);
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("returns sleep-window-safe NBA prop cheatsheet rows from /api/props/nba with no-store cache header", async () => {
    const req = new Request("http://localhost:3000/api/props/nba");
    const res = await GET(req);
    expect(res.status).toBe(200);
    expect(res.headers.get("Cache-Control")).toContain("no-store");

    const payload = (await res.json()) as NbaPropsApiPayload;
    expect(payload.ok).toBe(true);
    expect(payload.sport).toBe("NBA");
    expect(payload.tierStatus).toBe("TIER_B");
    expect(payload.readinessTier).toBe("TIER_B_ENVIRONMENT_INTEL_AND_PAPER_LEARNING");
    expect(payload.badge).toBe("Shadow Calibration Research");
    expect(payload.convictionCap).toBe(78);
    expect(payload.sleepWindow.neonTouched).toBe(false);
    expect(payload.rows.length).toBeGreaterThan(0);

    for (const row of payload.rows) {
      expect(row.conviction).toBeLessThanOrEqual(78);
      expect(row.conviction).toBeGreaterThanOrEqual(0);
      expect(row.convictionDisplay).toMatch(/^\d{1,2}\/100$/);
      expect(row.badge).toBe("Shadow Calibration Research");
      expect(row.tierStatus).toBe("TIER_B");
      expect(["OVER", "UNDER"]).toContain(row.side);
      expect(row.fairLine === null || typeof row.fairLine === "number").toBe(true);
      expect(typeof row.edgePct).toBe("number");
      expect(Array.isArray(row.l5GameLogs)).toBe(true);
      expect(Array.isArray(row.altLines)).toBe(true);
      expect(row.altLines.length).toBeGreaterThanOrEqual(3);
      expect(row.reason.length).toBeGreaterThan(10);
      expect(row.reason).not.toMatch(JARGON_PATTERN);
      expect(row.reason).not.toMatch(BANNED_HYPE_PATTERN);
    }
  });

  it("computes real L5/L10 hit rates, empirical survival fairLine, and altLines while returning null when sample < 5", () => {
    expect(computeHitRatePct(null)).toBeNull();
    expect(computeHitRatePct(undefined)).toBeNull();
    expect(computeHitRatePct(Number.NaN)).toBeNull();
    expect(computeHitRatePct(0.6)).toBe(60);
    expect(computeHitRatePct(80)).toBe(80);

    expect(computeFairLine(undefined)).toBeNull();
    expect(computeFairLine(null)).toBeNull();
    expect(computeFairLine(0)).toBeNull();
    expect(computeFairLine(-3.5)).toBeNull();
    expect(computeFairLine(24.36)).toBe(24.4);

    // Fewer than 5 games must return null (never fabricated)
    expect(computeEmpiricalFairLine([20, 22, 18, 25], "PTS")).toBeNull();

    const ptsFair = computeEmpiricalFairLine([20, 22, 24, 26, 28, 21, 23, 25, 27, 24], "PTS");
    expect(ptsFair).toBe(24);

    const rebFair = computeEmpiricalFairLine([3, 8, 2, 11, 5, 1, 9, 4, 12, 6], "REB");
    expect(rebFair).not.toBeNull();
    expect(rebFair!).toBeGreaterThan(0);

    const altLines = computeAltLines({
      line: 1.5,
      market: "3PM",
      values: [1, 2, 3, 0, 2, 1, 4, 2, 1, 3],
      fairLine: 2.0,
    });
    expect(altLines.map((a) => a.line)).toEqual([0.5, 1.5, 2.5, 3.5]);
    for (const alt of altLines) {
      expect(alt.overProb).toBeGreaterThan(0);
      expect(alt.overProb).toBeLessThan(1);
      expect(Math.abs(alt.overProb + alt.underProb - 1)).toBeLessThan(0.001);
    }

    const payload = buildNbaPropsPayload();
    const withLogs = payload.rows.filter((r) => r.l5GameLogs.length >= 5);
    expect(withLogs.length).toBeGreaterThan(0);
    for (const row of withLogs) {
      expect(row.l5HitRate).not.toBeNull();
      expect(row.l5HitRate!).toBeGreaterThanOrEqual(0);
      expect(row.l5HitRate!).toBeLessThanOrEqual(100);
      expect(row.fairLine).not.toBeNull();
    }
  });

  it("writes non-contradictory human reasons when fairLine < line on OVER and when fairLine is null", () => {
    const overBelowReason = buildHumanReason({
      player: "Test Player",
      team: "BOS",
      opponent: "MIA",
      market: "PTS",
      side: "OVER",
      line: 24.5,
      fairLine: 22.8,
      paceFactor: 1.0,
      matchupFactor: 1.0,
      oppDefRating: 112.0,
      oppB2b: false,
      sampleGames: 5,
    });
    expect(overBelowReason).toContain("below the 24.5 line");
    expect(overBelowReason).not.toContain("above the 24.5 line");

    const nullFairReason = buildHumanReason({
      player: "Test Player",
      team: "BOS",
      opponent: "MIA",
      market: "PTS",
      side: "OVER",
      line: 24.5,
      fairLine: null,
      paceFactor: 1.03,
      matchupFactor: 1.0,
      oppDefRating: 114.2,
      oppB2b: false,
      sampleGames: 5,
    });
    expect(nullFairReason).not.toContain("projects around");
    expect(nullFairReason).toContain("over 24.5 PTS");
  });

  it("strips generational suffixes in normalizePlayerKey and resolves Trey Murphy III to NOP", () => {
    expect(normalizePlayerKey("Trey Murphy III")).toBe("trey murphy");
    expect(normalizePlayerKey("Jaime Jaquez Jr.")).toBe("jaime jaquez");

    const payload = buildNbaPropsPayload();
    const treyRows = payload.rows.filter((r) => r.player === "Trey Murphy III");
    if (treyRows.length > 0) {
      for (const row of treyRows) {
        expect(row.team).toBe("NOP");
      }
    }
  });

  it("caps conviction strictly at <= 78/100", () => {
    expect(clampConviction(99)).toBe(78);
    expect(clampConviction(79)).toBe(78);
    expect(clampConviction(78)).toBe(78);
    expect(clampConviction(64.4)).toBe(64);
    expect(clampConviction(-5)).toBe(0);
  });

  it("respects Neon sleep window (08:30-12:30 UTC) without touching Neon", async () => {
    // 10:00 UTC = 04:00 CT (inside 02:30-06:30 CT sleep window)
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date("2026-12-02T10:00:00Z"));
    dbMocks.isStubMode.mockReturnValue(false);

    const req = new Request("http://localhost:3000/api/props/nba");
    const res = await GET(req);
    expect(res.status).toBe(200);
    const payload = (await res.json()) as NbaPropsApiPayload;

    expect(payload.sleepWindow.active).toBe(true);
    expect(payload.sleepWindow.neonTouched).toBe(false);
    expect(dbMocks.findFirst).not.toHaveBeenCalled();
    expect(payload.rows.length).toBeGreaterThan(0);

    const routeSrc = readOwnedWebFile("app/api/props/nba/route.ts");
    expect(routeSrc).toMatch(/isNeonSleepWindow/);
    expect(routeSrc).toMatch(/isStubMode/);
    expect(routeSrc).not.toMatch(/from\s+["']pg["']/);
    expect(routeSrc).not.toMatch(/neondatabase/);
  });

  it("queries NbaSealedSlatePacket from Neon when awake and not in stub mode", async () => {
    // 18:00 UTC = 12:00 CT (outside 08:30-12:30 UTC sleep window)
    vi.useFakeTimers();
    vi.setSystemTime(new Date("2026-12-03T18:00:00Z"));
    dbMocks.isStubMode.mockReturnValue(false);
    dbMocks.findFirst.mockResolvedValue({
      id: "nba_daily_2026-12-03_v1",
      slateDate: "2026-12-03",
      windowSlot: "daily_slate",
      lockVersion: "v1",
      payloadJson: {
        summary: {
          slate_date: "2026-12-03",
          generated_at_utc: "2026-12-03T18:00:00Z",
          games: [],
        },
        stage0: {
          team_allowlists: {
            BOS: ["Jayson Tatum"],
            MIA: ["Bam Adebayo"],
          },
        },
        dossiers: [
          {
            game_id: "nba_neon_test_01",
            away_team: "MIA",
            home_team: "BOS",
            matchup: "MIA@BOS",
            kickoff_utc: "2026-12-04T00:30:00Z",
            stage1_26_layer_context: {
              l01_schedule: { away_is_b2b: false, home_is_b2b: false },
              l03_efficiency: { away_drtg_adj: 114.2, home_drtg_adj: 109.5 },
            },
            stage5_pinnacle_487: {
              evaluations: [
                {
                  pickId: "neon_pkt_tatum_pts",
                  gameId: "nba_neon_test_01",
                  market_group: "PLAYER_PROP",
                  player_name: "Jayson Tatum",
                  prop_family: "PTS",
                  line: 27.5,
                  selection: "OVER 27.5",
                  american_odds: -112,
                  p_market_fair: 0.51,
                  p_model: 0.56,
                  edge: 0.05,
                  ev_pct: 4.5,
                  conviction_score: 92,
                  decision: "PAPER_PLAY",
                  analytic_meta: { causal_games_n: 10, pace_ratio: 1.02, matchup_ratio: 1.04 },
                },
              ],
            },
          },
        ],
      },
    });

    const req = new Request("http://localhost:3000/api/props/nba");
    const res = await GET(req);
    expect(res.status).toBe(200);
    const payload = (await res.json()) as NbaPropsApiPayload;

    expect(dbMocks.findFirst).toHaveBeenCalledWith({
      where: { windowSlot: { in: ["DAILY_MORNING", "daily_slate"] } },
      orderBy: [{ slateDate: "desc" }, { sealedAt: "desc" }],
    });
    expect(payload.sleepWindow.active).toBe(false);
    expect(payload.sleepWindow.neonTouched).toBe(true);
    expect(payload.slateDate).toBe("2026-12-03");
    expect(payload.rows).toHaveLength(1);
    expect(payload.rows[0]?.player).toBe("Jayson Tatum");
    expect(payload.rows[0]?.conviction).toBe(78);
    expect(payload.rows[0]?.convictionDisplay).toBe("78/100");
    expect(payload.rows[0]?.badge).toBe("Shadow Calibration Research");
  });

  it("renders NbaPropCheatsheet with L5 bar chart, interactive Alt-Line Slider, and <= 78/100 conviction", () => {
    const payload = buildNbaPropsPayload();
    render(React.createElement(NbaPropCheatsheet, { initialData: payload }));

    expect(screen.getByRole("heading", { level: 1, name: "NBA Player Props" })).toBeTruthy();
    expect(screen.getAllByText("Shadow Calibration Research").length).toBeGreaterThan(0);
    expect(screen.getByText("TIER_B")).toBeTruthy();

    for (const m of ["All", "PTS", "REB", "AST", "3PM", "PRA", "STL", "BLK"]) {
      expect(
        screen.getByRole("button", { name: new RegExp(`^${m}\\b`) }),
      ).toBeTruthy();
    }

    // Filter by PTS and search Herro
    fireEvent.click(screen.getByRole("button", { name: /^PTS\b/ }));
    const searchInput = screen.getByLabelText("Search NBA player or team");
    fireEvent.change(searchInput, { target: { value: "Herro" } });
    expect(screen.getByText("Tyler Herro")).toBeTruthy();
    expect(screen.getAllByText("78/100").length).toBeGreaterThan(0);

    // L5 bar chart renders for Tyler Herro
    const l5Chart = screen.getByLabelText("L5 game logs for Tyler Herro");
    expect(l5Chart).toBeTruthy();

    // Alt-line slider updates displayed line and hit rates in real time
    const slider = screen.getByLabelText("Alt line slider for Tyler Herro PTS") as HTMLInputElement;
    expect(slider).toBeTruthy();
    fireEvent.change(slider, { target: { value: "0" } });
    expect(screen.getByText(/Base 20\.5/)).toBeTruthy();
  });

  it("switches cleanly between NFL and NBA tabs while preserving NFL content and rendering an h1 in NBA tab", () => {
    const payload = buildNbaPropsPayload();
    const nflNode = React.createElement(
      "div",
      null,
      React.createElement("h1", null, "Sealed props"),
      React.createElement("p", null, "360-degree watchlist"),
    );

    render(
      React.createElement(PropsSportTabs, {
        nflContent: nflNode,
        nbaInitialData: payload,
      }),
    );

    expect(screen.getByText("Sealed props")).toBeTruthy();
    expect(screen.getByText("360-degree watchlist")).toBeTruthy();

    fireEvent.click(screen.getByRole("tab", { name: "NBA" }));
    expect(screen.getByLabelText("NBA Player Prop Cheatsheet")).toBeTruthy();
    expect(screen.getByRole("heading", { level: 1, name: "NBA Player Props" })).toBeTruthy();
    expect(screen.queryByText("Sealed props")).not.toBeTruthy();

    fireEvent.click(screen.getByRole("tab", { name: "NFL" }));
    expect(screen.getByText("Sealed props")).toBeTruthy();
  });

  it("keeps api-route-boundary.baseline.json count synchronized with unguarded.length", () => {
    const baseline = JSON.parse(
      readRepoRelativeFile("scripts/guardrails/api-route-boundary.baseline.json"),
    ) as { count: number; unguarded: string[] };
    expect(baseline.count).toBe(baseline.unguarded.length);
  });

  it("enforces pure 7-bit ASCII and zero jargon/hype across all owned files", () => {
    for (const relPath of [...OWNED_FILES, ...CRON_ASCII_FILES]) {
      const content = readOwnedWebFile(relPath);
      for (let i = 0; i < content.length; i++) {
        const code = content.charCodeAt(i);
        expect(code, `${relPath} has non-ASCII char at index ${i}`).toBeLessThanOrEqual(127);
      }

      if (
        !relPath.endsWith(".test.ts") &&
        (OWNED_FILES as readonly string[]).includes(relPath)
      ) {
        expect(content, `${relPath} must not contain banned hype`).not.toMatch(
          BANNED_HYPE_PATTERN,
        );
      }
      if (relPath === "components/props/NbaPropCheatsheet.tsx" || relPath === "app/props/page.tsx") {
        expect(content, `${relPath} must not contain internal jargon`).not.toMatch(
          JARGON_PATTERN,
        );
      }
    }
  });

  it("rejects stale slateDate < currentUsSlateDate, normalizes ESPN team abbrs, and renders zero % strings in NbaPropCheatsheet", () => {
    expect(normalizeNbaTeamAbbr("GS")).toBe("GSW");
    expect(normalizeNbaTeamAbbr("NY")).toBe("NYK");
    expect(normalizeNbaTeamAbbr("NO")).toBe("NOP");
    expect(normalizeNbaTeamAbbr("SA")).toBe("SAS");
    expect(normalizeNbaTeamAbbr("UTAH")).toBe("UTA");
    expect(normalizeNbaTeamAbbr("WSH")).toBe("WAS");

    const payload = buildNbaPropsPayload();
    const { container } = render(React.createElement(NbaPropCheatsheet, { initialData: payload }));
    const textContent = container.textContent ?? "";
    expect(textContent).not.toMatch(/\d+(?:\.\d+)?\s*%/);
    expect(textContent).toMatch(/L5\d+\/5/);
    expect(textContent).toMatch(/L10\d+\/10/);
    expect(textContent).toMatch(/Delta\s+[+-]?\d+\.\d+/);

    // Advance date to 2026-12-04 -> 2026-12-02 on-disk slate is rejected as stale
    vi.setSystemTime(new Date("2026-12-04T18:00:00Z"));
    const stalePayload = buildNbaPropsPayload();
    expect(stalePayload.slateDate).toBe("2026-12-02");
    expect(stalePayload.rows).toEqual([]);
    expect(stalePayload.counts.total).toBe(0);
  });

  it("never labels 107.0 DRtg as Soft, computes 30-team defensive ranks, and queries DAILY_MORNING/daily_slate on Neon", async () => {
    const toughReason = buildHumanReason({
      player: "Jalen Brunson",
      team: "NYK",
      opponent: "BOS",
      market: "PTS",
      side: "OVER",
      line: 25.5,
      fairLine: 26.8,
      paceFactor: 1.0,
      matchupFactor: 1.06,
      oppDefRating: 107.0,
      defRank: 2,
      oppB2b: false,
      sampleGames: 10,
    });
    expect(toughReason).toContain("Tough defensive matchup (107.0 def rating).");
    expect(toughReason).not.toContain("Soft defensive matchup");

    const softReason = buildHumanReason({
      player: "Jalen Brunson",
      team: "NYK",
      opponent: "BKN",
      market: "PTS",
      side: "OVER",
      line: 25.5,
      fairLine: 27.4,
      paceFactor: 1.0,
      matchupFactor: 1.04,
      oppDefRating: 118.2,
      defRank: 29,
      oppB2b: false,
      sampleGames: 10,
    });
    expect(softReason).toContain("Soft defensive matchup (118.2 def rating).");

    const singleGamePayload = buildNbaPropsPayload(null, {
      summary: { slate_date: "2026-12-02", generated_at_utc: "2026-12-02T18:00:00Z", games: [] },
      dossiers: [
        {
          game_id: "g_nyk_bos",
          away_team: "NYK",
          home_team: "BOS",
          kickoff_utc: "2026-12-02T23:30:00Z",
          stage1_26_layer_context: {
            l03_efficiency: { home_drtg_adj: 107.0, away_drtg_adj: 110.7 },
          },
          stage5_pinnacle_487: {
            evaluations: [
              {
                market_group: "PLAYER_PROP",
                player_name: "Jalen Brunson",
                prop_family: "PTS",
                line: 25.5,
                selection: "OVER",
                edge: 0.04,
                ev_pct: 4.5,
                conviction_score: 64,
                analytic_meta: { pace_ratio: 1.0, matchup_ratio: 1.05, causal_games_n: 8 },
              },
            ],
          },
        },
      ],
    });
    expect(singleGamePayload.rows.length).toBe(1);
    expect(singleGamePayload.rows[0]?.defensiveMatchup.totalTeamsRated).toBe(30);
    expect(singleGamePayload.rows[0]?.defensiveMatchup.label).toBe("Tough Defense");
    expect(singleGamePayload.rows[0]?.reason).not.toContain("Soft defensive matchup");

    // Verify awake Neon query uses windowSlot in ["DAILY_MORNING", "daily_slate"]
    dbMocks.isStubMode.mockReturnValue(false);
    dbMocks.findFirst.mockResolvedValueOnce(null);
    await GET(new Request("http://localhost:3000/api/props/nba"));
    expect(dbMocks.findFirst).toHaveBeenCalledWith(
      expect.objectContaining({
        where: { windowSlot: { in: ["DAILY_MORNING", "daily_slate"] } },
      }),
    );
  });
});
