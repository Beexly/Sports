import { afterEach, describe, expect, it, vi } from "vitest";

vi.hoisted(() => {
  if (process.env.FORCE_REAL_PRISMA !== "true") {
    process.env.DATABASE_URL = "stub";
  }
});

vi.mock("@/lib/pricing/tier-access", () => ({
  getViewerEntitlements: vi.fn(async () => ({
    canSeePremiumPicks: false,
    canUseFantasyFull: false,
  })),
}));

afterEach(() => {
  vi.unstubAllGlobals();
  vi.resetModules();
});

describe("/api/ev upstream diagnostic headers", () => {
  it("reports upstream counts and non-200 status codes in response headers without leaking secrets or changing JSON shape", async () => {
    const freshDate = new Date(Date.now() - 30_000).toUTCString();
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      const { hostname } = new URL(url);
      if (hostname === "guest.api.arcadia.pinnacle.com") {
        return new Response("[]", { status: 200, headers: { date: freshDate } });
      }
      if (hostname === "partner-api.prizepicks.com") {
        return new Response("Forbidden", { status: 403, headers: { date: freshDate } });
      }
      if (hostname === "api.underdogfantasy.com") {
        return new Response("Service Unavailable", { status: 503, headers: { date: freshDate } });
      }
      return new Response("Not Found", { status: 404 });
    });
    vi.stubGlobal("fetch", fetchMock);
    vi.resetModules();

    const { GET } = await import("@/app/api/ev/route");
    const res = await GET(new Request("https://www.galaxysportsedge.com/api/ev"));
    expect(res.status).toBe(200);

    const countsHeader = res.headers.get("X-EV-Upstream-Counts");
    const statusHeader = res.headers.get("X-EV-Upstream-Status");
    expect(countsHeader).toBe("pin=0;pp=0;ud=0");
    expect(statusHeader).toContain("pp=403");
    expect(statusHeader).toContain("ud=NBA:503,NFL:503,NHL:503");
    expect(statusHeader).toContain("pin=NBA:200,NFL:200,NHL:200");

    const body = (await res.json()) as {
      unlocked: boolean;
      counts: { total_edges: number };
      edges: unknown[];
      correlatedSlips: unknown[];
      hiddenCount: number;
    };
    expect(body.unlocked).toBe(false);
    expect(body.counts.total_edges).toBe(0);
    expect(body.edges).toEqual([]);
    expect(body.correlatedSlips).toEqual([]);
    expect(body.hiddenCount).toBe(0);
  });
});
