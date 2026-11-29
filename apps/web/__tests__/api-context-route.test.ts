import { describe, expect, it, vi } from "vitest";
import { NextRequest } from "next/server";
import { GET } from "@/app/api/context/route";

describe("Wave G2: GET /api/context zero-Neon NFL weather & injury feed", () => {
  it("returns 200 with valid scoreboard summary, mlSidecar status, and injuries summary", async () => {
    const req = new NextRequest("https://www.galaxysportsedge.com/api/context");
    const res = await GET(req);
    expect(res.status).toBe(200);
    const body = (await res.json()) as {
      ok: boolean;
      scoreboard: { week: number; gameCount: number; games: unknown[] };
      injuries: { teamsTracked: number; totalTrackedPlayers: number };
      mlSidecar: { status: string };
    };
    expect(body.ok).toBe(true);
    expect(typeof body.scoreboard.week).toBe("number");
    expect(Array.isArray(body.scoreboard.games)).toBe(true);
    expect(body.scoreboard.gameCount).toBe(body.scoreboard.games.length);
    expect(typeof body.injuries.teamsTracked).toBe("number");
    expect(typeof body.mlSidecar.status).toBe("string");
  });

  it("supports ?team=WAS filtering with teamRoster array", async () => {
    const req = new NextRequest("https://www.galaxysportsedge.com/api/context?team=WAS");
    const res = await GET(req);
    expect(res.status).toBe(200);
    const body = (await res.json()) as {
      ok: boolean;
      teamFilter: string | null;
      scoreboard: { games: Array<{ home_team?: string; away_team?: string }> };
      injuries: { team?: string; teamRoster?: unknown[] };
    };
    expect(body.ok).toBe(true);
    expect(body.teamFilter).toBe("WAS");
    expect(Array.isArray(body.injuries.teamRoster)).toBe(true);
    for (const g of body.scoreboard.games) {
      const teams = [g.home_team?.toUpperCase(), g.away_team?.toUpperCase()];
      expect(teams).toContain("WAS");
    }
  });

  it("overlays live ESPN status on past-kickoff games the snapshot still lists as scheduled", async () => {
    vi.resetModules();
    const kickoff = new Date(Date.now() - 4 * 60 * 60 * 1000).toISOString();
    const snapshot = {
      schema: "gse.live_context_snapshot.v1",
      generated_at_utc: new Date().toISOString(),
      scoreboard: {
        season: 2026,
        week: 12,
        game_count: 1,
        status_counts: { STATUS_SCHEDULED: 1 },
        games: [
          {
            event_id: "401873081",
            matchup: "CHI@DET",
            home_team: "DET",
            away_team: "CHI",
            kickoff_utc: kickoff,
            status: "STATUS_SCHEDULED",
            home_score: 0,
            away_score: 0,
            referee: { status: "POSTED_FOOTBALL_ZEBRAS", crew_name: "Shawn Hochuli" },
          },
        ],
      },
      injuries: { teams_tracked: 0, total_tracked_players: 0, counts_by_status: {}, by_team: {} },
    };
    vi.doMock("node:fs", () => {
      const api = { existsSync: () => true, readFileSync: () => JSON.stringify(snapshot) };
      return { ...api, default: api };
    });
    const espn = {
      season: { year: 2026 },
      week: { number: 12 },
      events: [
        {
          id: "401873081",
          date: kickoff,
          competitions: [
            {
              status: { type: { name: "STATUS_FINAL" } },
              competitors: [
                { homeAway: "home", score: "35", team: { abbreviation: "DET" } },
                { homeAway: "away", score: "39", team: { abbreviation: "CHI" } },
              ],
            },
          ],
        },
      ],
    };
    vi.stubGlobal("fetch", vi.fn(async () => new Response(JSON.stringify(espn), { status: 200 })));
    try {
      const { GET: freshGet } = await import("@/app/api/context/route");
      const res = await freshGet(new NextRequest("https://www.galaxysportsedge.com/api/context"));
      const body = (await res.json()) as {
        source: string;
        scoreboard: {
          statusCounts: Record<string, number>;
          games: Array<{ status: string; home_score: number; away_score: number; referee?: { crew_name?: string } }>;
        };
      };
      expect(body.source).toBe("disk_snapshot_live_status");
      expect(body.scoreboard.games[0]?.status).toBe("STATUS_FINAL");
      expect(body.scoreboard.games[0]?.home_score).toBe(35);
      expect(body.scoreboard.games[0]?.away_score).toBe(39);
      expect(body.scoreboard.games[0]?.referee?.crew_name).toBe("Shawn Hochuli");
      expect(body.scoreboard.statusCounts.STATUS_FINAL).toBe(1);
      expect(body.scoreboard.statusCounts.STATUS_SCHEDULED).toBe(0);
    } finally {
      vi.unstubAllGlobals();
      vi.doUnmock("node:fs");
      vi.resetModules();
    }
  });
});
