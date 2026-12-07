import { afterEach, describe, expect, it, vi } from "vitest";

vi.hoisted(() => {
  if (process.env.FORCE_REAL_PRISMA !== "true") {
    process.env.DATABASE_URL = "stub";
  }
});

vi.mock("@/lib/pricing/tier-access", () => ({
  getViewerEntitlements: vi.fn(async () => ({
    canSeePremiumPicks: true,
    canUseFantasyFull: true,
  })),
}));

afterEach(() => {
  vi.unstubAllGlobals();
  vi.resetModules();
});

describe("/api/ev Pinnacle related/straight NFL player prop fallback", () => {
  it("fetches /matchups/{parentId}/markets/related/straight when league /markets/straight omits NFL Player Props", async () => {
    const nowMs = Date.now();
    const freshDate = new Date(nowMs - 20_000).toUTCString();
    const freshIso = new Date(nowMs - 20_000).toISOString();
    const futureIso = new Date(nowMs + 8 * 3600_000).toISOString();

    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.includes("/leagues/889/matchups")) {
        return new Response(
          JSON.stringify([
            { id: 1640935540, parentId: null, startTime: futureIso },
            {
              id: 1641572140,
              parentId: 1640935540,
              startTime: futureIso,
              special: { category: "Player Props", description: "Javonte Williams Total Rushing Yards" },
              participants: [
                { id: 1, name: "Over" },
                { id: 2, name: "Under" },
              ],
            },
          ]),
          { status: 200, headers: { date: freshDate } },
        );
      }
      if (url.includes("/leagues/889/markets/straight")) {
        return new Response("[]", { status: 200, headers: { date: freshDate } });
      }
      if (url.includes("/matchups/1640935540/markets/related/straight")) {
        return new Response(
          JSON.stringify([
            {
              matchupId: 1641572140,
              key: "s;0;ou",
              period: 0,
              type: "total",
              isAlternate: false,
              cutoffAt: futureIso,
              prices: [
                { participantId: 1, points: 57.5, price: -105 },
                { participantId: 2, points: 57.5, price: -120 },
              ],
            },
          ]),
          { status: 200, headers: { date: freshDate } },
        );
      }
      if (url.includes("guest.api.arcadia.pinnacle.com")) {
        return new Response("[]", { status: 200, headers: { date: freshDate } });
      }
      if (url.includes("partner-api.prizepicks.com")) {
        return new Response(
          JSON.stringify({
            data: [
              {
                id: "pp-1",
                attributes: {
                  odds_type: "standard",
                  stat_type: "Rush Yards",
                  line_score: 59.5,
                  updated_at: freshIso,
                  start_time: futureIso,
                  description: "DAL @ SEA",
                },
                relationships: {
                  league: { data: { id: "9" } },
                  new_player: { data: { id: "pl-1" } },
                },
              },
            ],
            included: [
              {
                type: "new_player",
                id: "pl-1",
                attributes: { display_name: "Javonte Williams", team: "DAL" },
              },
            ],
          }),
          { status: 200, headers: { date: freshDate } },
        );
      }
      if (url.includes("api.underdogfantasy.com")) {
        return new Response(JSON.stringify({ over_under_lines: [], appearances: [], players: [] }), {
          status: 200,
          headers: { date: freshDate },
        });
      }
      return new Response("Not Found", { status: 404 });
    });

    vi.stubGlobal("fetch", fetchMock);
    vi.resetModules();

    const { GET } = await import("@/app/api/ev/route");
    const res = await GET(new Request("https://www.galaxysportsedge.com/api/ev"));
    expect(res.status).toBe(200);

    const body = (await res.json()) as {
      counts: { by_sport: { NFL: number }; total_edges: number };
      edges: Array<{
        sport: string;
        player_name: string;
        direction: string;
        soft_line: number;
        sharp_line: number;
      }>;
    };
    expect(body.counts.by_sport.NFL).toBe(1);
    expect(body.edges[0]?.player_name).toBe("Javonte Williams");
    expect(body.edges[0]?.direction).toBe("UNDER");
    expect(body.edges[0]?.soft_line).toBe(59.5);
    expect(body.edges[0]?.sharp_line).toBe(57.5);
  });
});
