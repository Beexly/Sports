import { describe, expect, it } from "vitest";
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
});
