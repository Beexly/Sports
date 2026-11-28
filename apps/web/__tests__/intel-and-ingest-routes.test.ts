import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { NextRequest } from "next/server";
import { afterEach, describe, expect, it, vi } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllEnvs();
  vi.restoreAllMocks();
});

describe("POST /api/ingest (GSE_FIXES S1)", () => {
  it("fails closed with 503 when unconfigured and 401 + WWW-Authenticate when token is missing or wrong", async () => {
    const { POST } = await import("@/app/api/ingest/route");

    vi.stubEnv("INGEST_TOKEN", "");
    vi.stubEnv("CRON_SECRET", "");
    vi.stubEnv("CRON_SECRET_PREVIOUS", "");

    const unconfigured = await POST(
      new NextRequest("http://localhost/api/ingest?pack=core", { method: "POST" }),
    );
    expect(unconfigured.status).toBe(503);
    expect(unconfigured.headers.get("cache-control")).toContain("no-store");

    vi.stubEnv("INGEST_TOKEN", "ingest-secret-token");
    const missing = await POST(
      new NextRequest("http://localhost/api/ingest?pack=core", { method: "POST" }),
    );
    expect(missing.status).toBe(401);
    expect(missing.headers.get("www-authenticate")).toContain("Bearer");

    const wrongLength = await POST(
      new NextRequest("http://localhost/api/ingest?pack=core", {
        method: "POST",
        headers: { authorization: "Bearer short" },
      }),
    );
    expect(wrongLength.status).toBe(401);

    const wrongSameLength = await POST(
      new NextRequest("http://localhost/api/ingest?pack=core", {
        method: "POST",
        headers: { authorization: "Bearer ingest-secret-tokeX" },
      }),
    );
    expect(wrongSameLength.status).toBe(401);
  });

  it("blocks during Neon sleep window (08:30-12:30 UTC -> 503), returns 422 on missing/unknown pack, and 200 {pack, rows, ms} outside sleep window", async () => {
    const { POST, maxDuration, dynamic } = await import("@/app/api/ingest/route");
    expect(dynamic).toBe("force-dynamic");
    expect(maxDuration).toBe(60);

    vi.stubEnv("INGEST_TOKEN", "ingest-secret-token");

    // 1. Inside 02:30-06:30 America/Chicago Neon sleep window (both CST 09:15Z and summer CDT 08:00Z == 03:00 CDT) -> 503
    vi.useFakeTimers();
    vi.setSystemTime(new Date("2026-11-28T09:15:00Z"));
    const sleepBlocked = await POST(
      new NextRequest("http://localhost/api/ingest?pack=core&force=1", {
        method: "POST",
        headers: { authorization: "Bearer ingest-secret-token" },
      }),
    );
    expect(sleepBlocked.status).toBe(503);

    vi.setSystemTime(new Date("2026-07-15T08:00:00Z")); // 03:00 CDT (08:00Z is outside 08:30Z raw UTC!)
    const summerCdtSleepBlocked = await POST(
      new NextRequest("http://localhost/api/ingest?pack=core&force=1", {
        method: "POST",
        headers: { authorization: "Bearer ingest-secret-token" },
      }),
    );
    expect(summerCdtSleepBlocked.status).toBe(503);

    // 2. Outside sleep window -> 422 on missing or unknown pack, 200 on valid pack
    vi.setSystemTime(new Date("2026-11-28T15:00:00Z"));
    const missingPack = await POST(
      new NextRequest("http://localhost/api/ingest", {
        method: "POST",
        headers: { authorization: "Bearer ingest-secret-token" },
      }),
    );
    expect(missingPack.status).toBe(422);

    const badPack = await POST(
      new NextRequest("http://localhost/api/ingest?pack=not_a_pack", {
        method: "POST",
        headers: { authorization: "Bearer ingest-secret-token" },
      }),
    );
    expect(badPack.status).toBe(422);

    const okRes = await POST(
      new NextRequest("http://localhost/api/ingest?pack=core", {
        method: "POST",
        headers: { authorization: "Bearer ingest-secret-token" },
      }),
    );
    expect(okRes.status).toBe(200);
    const body = await okRes.json();
    expect(body.pack).toBe("core");
    expect(body.rows).toBeGreaterThan(0);
    expect(typeof body.ms).toBe("number");
    expect(body.manifestSha256).toMatch(/^[a-f0-9]{64}$/);
  });
});

describe("GET /api/intel/[sport] (AGENT_BRIEF Part 2 #4)", () => {
  it("returns capped Law-1 soft-vs-sharp fair/posted/hold/edge/staleness rows across sports with 60s cache and zero numeric IDs", async () => {
    const { GET } = await import("@/app/api/intel/[sport]/route");
    for (const sp of ["nba", "nfl", "nhl", "ncaaf", "ncaab"]) {
      const res = await GET(new NextRequest(`http://localhost/api/intel/${sp}`), {
        params: { sport: sp },
      });
      expect(res.status).toBe(200);
      expect(res.headers.get("cache-control")).toContain("s-maxage=60");
      const body = await res.json();
      expect(body.sport).toBe(sp.toUpperCase());
      expect(body.rows.length).toBeGreaterThan(0);
      expect(body.rows.length).toBeLessThanOrEqual(200);
      const first = body.rows[0];
      expect(first.event).not.toMatch(/^\d+$/);
      expect(first.book).not.toBe("pinnacle");
      expect(typeof first.fair).toBe("number");
      expect(typeof first.posted).toBe("number");
      expect(typeof first.hold).toBe("number");
      expect(typeof first.edge).toBe("number");
      expect(typeof first.staleness).toBe("string");
    }
  });

  it("answers 404 on an unknown sport", async () => {
    const { GET } = await import("@/app/api/intel/[sport]/route");
    const res = await GET(new NextRequest("http://localhost/api/intel/curling"), {
      params: { sport: "curling" },
    });
    expect(res.status).toBe(404);
  });
});

describe("/api/intel/edge (TASK-108 Step 3)", () => {
  it("answers 503 with no-store rather than fabricating a verdict when sidecar is down or unset", async () => {
    const { GET, POST } = await import("@/app/api/intel/edge/route");
    vi.stubEnv("GSE_ML_SERVICE_URL", "");

    const getRes = await GET(new NextRequest("http://localhost/api/intel/edge?sport=nba&limit=3"));
    expect(getRes.status).toBe(503);
    expect(getRes.headers.get("cache-control")).toContain("no-store");

    vi.stubEnv("GSE_ML_SERVICE_URL", "http://127.0.0.1:9");
    vi.spyOn(globalThis, "fetch").mockRejectedValue(new Error("connect ECONNREFUSED"));

    const postRes = await POST(
      new NextRequest("http://localhost/api/intel/edge", {
        method: "POST",
        body: JSON.stringify({
          sport: "nba",
          market: "moneyline",
          side: "home",
          fairProb: 0.56,
          books: [{ book: "softbook_a", postedOdds: -110 }],
        }),
      }),
    );
    expect(postRes.status).toBe(503);
    const emptySportDown = await GET(new NextRequest("http://localhost/api/intel/edge?sport=mlb"));
    expect(emptySportDown.status).toBe(503);
    expect(emptySportDown.headers.get("cache-control")).toContain("no-store");
  });

  it("caches GET 60s, marks POST no-store, forwards two_way_prices/devig_method/prob_se/limit_usd/money_pct/ticket_pct, rejects |moneyGap|>100, and enforces max 50 rows", async () => {
    const { GET, POST } = await import("@/app/api/intel/edge/route");
    vi.stubEnv("GSE_ML_SERVICE_URL", "http://ml-sidecar.internal:8000");

    const capturedBodies: Record<string, unknown>[] = [];
    vi.spyOn(globalThis, "fetch").mockImplementation(async (_input, init) => {
      const reqBody = JSON.parse(String(init?.body ?? "{}")) as Record<string, unknown>;
      capturedBodies.push(reqBody);
      const fair =
        typeof reqBody["fair"] === "number"
          ? reqBody["fair"]
          : typeof reqBody["fair_prob"] === "number"
            ? reqBody["fair_prob"]
            : 0.5;
      const postedOdds = Number(reqBody["book_price"] ?? reqBody["posted_odds"] ?? -110);
      const dec = postedOdds > 0 ? 1 + postedOdds / 100 : 1 + 100 / -postedOdds;
      const imp = 1 / dec;
      const ev = Number((fair * dec - 1).toFixed(6));
      const edge = Number((fair - imp).toFixed(6));
      return new Response(
        JSON.stringify({
          fair,
          fair_prob: fair,
          skewed_prob: fair,
          hold: 0.05,
          quote_odds: -118,
          opposite_quote_odds: 102,
          posted_odds: postedOdds,
          posted_implied: imp,
          edge,
          ev,
          kelly: ev > 0 ? 0.02 : 0,
          kelly_fraction: ev > 0 ? 0.02 : 0,
          verdict: ev > 0 ? "bet" : "pass",
        }),
        { status: 200, headers: { "content-type": "application/json" } },
      );
    });

    const getOk = await GET(new NextRequest("http://localhost/api/intel/edge?sport=nhl&limit=2"));
    expect(getOk.status).toBe(200);
    expect(getOk.headers.get("cache-control")).toContain("s-maxage=60");

    capturedBodies.length = 0;
    const okRes = await POST(
      new NextRequest("http://localhost/api/intel/edge", {
        method: "POST",
        body: JSON.stringify({
          sport: "nba",
          event: "Celtics at Knicks",
          market: "moneyline",
          side: "home",
          two_way_prices: [-135, 118],
          devig_method: "shin",
          prob_se: 0.03,
          limit_usd: 500,
          money_pct: 68,
          ticket_pct: 42,
          books: [
            { book: "book_plus_ev", postedOdds: 115 },
            { book: "book_minus_ev", postedOdds: -165 },
          ],
        }),
      }),
    );
    expect(okRes.status).toBe(200);
    expect(okRes.headers.get("cache-control")).toContain("no-store");
    expect(capturedBodies[0]?.["two_way_prices"]).toEqual([-135, 118]);
    expect(capturedBodies[0]?.["devig_method"]).toBe("shin");
    expect(capturedBodies[0]?.["prob_se"]).toBe(0.03);
    expect(capturedBodies[0]?.["limit_usd"]).toBe(500);
    expect(capturedBodies[0]?.["money_pct"]).toBe(68);
    expect(capturedBodies[0]?.["ticket_pct"]).toBe(42);

    const body = await okRes.json();
    expect(body.rows[0].books[0].verdict).toBe("bet");
    expect(body.rows[0].books[0].ev).toBeGreaterThan(0);
    expect(body.rows[0].books[1].verdict).toBe("pass");
    expect(body.rows[0].books[1].ev).toBeLessThan(0);

    const outOfRangeGap = await POST(
      new NextRequest("http://localhost/api/intel/edge", {
        method: "POST",
        body: JSON.stringify({
          sport: "nba",
          market: "moneyline",
          side: "home",
          fair: 0.55,
          moneyGap: 150,
          books: [{ book: "b", postedOdds: -105 }],
        }),
      }),
    );
    expect(outOfRangeGap.status).toBe(400);

    const bothFairAndTwoWay = await POST(
      new NextRequest("http://localhost/api/intel/edge", {
        method: "POST",
        body: JSON.stringify({
          sport: "nba",
          market: "moneyline",
          side: "home",
          fair: 0.55,
          two_way_prices: [-110, -110],
          books: [{ book: "b", postedOdds: -105 }],
        }),
      }),
    );
    expect(bothFairAndTwoWay.status).toBe(400);

    const tooMany = Array.from({ length: 51 }, (_, i) => ({
      sport: "nba",
      market: "total",
      side: "over",
      fairProb: 0.52,
      books: [{ book: `b_${i}`, postedOdds: -110 }],
    }));
    const capRes = await POST(
      new NextRequest("http://localhost/api/intel/edge", {
        method: "POST",
        body: JSON.stringify({ rows: tooMany }),
      }),
    );
    expect(capRes.status).toBe(400);

    const invalidHold = await POST(
      new NextRequest("http://localhost/api/intel/edge", {
        method: "POST",
        body: JSON.stringify({
          sport: "nba",
          market: "moneyline",
          side: "home",
          fair: 0.55,
          hold: 0.85,
          books: [{ book: "b", postedOdds: -105 }],
        }),
      }),
    );
    expect(invalidHold.status).toBe(400);

    const conflictingSplitGap = await POST(
      new NextRequest("http://localhost/api/intel/edge", {
        method: "POST",
        body: JSON.stringify({
          sport: "nba",
          market: "moneyline",
          side: "home",
          fair: 0.55,
          money_pct: 70,
          ticket_pct: 40,
          moneyGap: -10,
          books: [{ book: "b", postedOdds: -105 }],
        }),
      }),
    );
    expect(conflictingSplitGap.status).toBe(400);

    const conflictingBookAliases = await POST(
      new NextRequest("http://localhost/api/intel/edge", {
        method: "POST",
        body: JSON.stringify({
          sport: "nba",
          market: "moneyline",
          side: "home",
          fair: 0.55,
          books: [{ book: "b", postedOdds: 115, book_price: -150 }],
        }),
      }),
    );
    expect(conflictingBookAliases.status).toBe(400);

    const conflictingFairAliases = await POST(
      new NextRequest("http://localhost/api/intel/edge", {
        method: "POST",
        body: JSON.stringify({
          sport: "nba",
          market: "moneyline",
          side: "home",
          fairProb: 0.55,
          fair: 0.62,
          books: [{ book: "b", postedOdds: -105 }],
        }),
      }),
    );
    expect(conflictingFairAliases.status).toBe(400);

    vi.stubEnv("GSE_INTEL_API_KEY", "valid-intel-key");
    vi.stubEnv("GSE_INTEL_REQUIRE_API_KEY", "true");
    const badApiKey = await GET(
      new NextRequest("http://localhost/api/intel/edge?sport=nba", {
        headers: { "x-api-key": "wrong-key" },
      }),
    );
    expect(badApiKey.status).toBe(401);

    const authedEdgeGet = await GET(
      new NextRequest("http://localhost/api/intel/edge?sport=nhl&limit=2", {
        headers: { "x-api-key": "valid-intel-key" },
      }),
    );
    expect(authedEdgeGet.status).toBe(200);
    expect(authedEdgeGet.headers.get("cache-control")).toBe("private, no-store");
    expect(authedEdgeGet.headers.get("vary")).toContain("x-api-key");

    const { GET: getSport } = await import("@/app/api/intel/[sport]/route");
    const authedSportGet = await getSport(
      new NextRequest("http://localhost/api/intel/nba", {
        headers: { "x-api-key": "valid-intel-key" },
      }),
      { params: { sport: "nba" } },
    );
    expect(authedSportGet.status).toBe(200);
    expect(authedSportGet.headers.get("cache-control")).toBe("private, no-store");
    expect(authedSportGet.headers.get("vary")).toContain("x-api-key");
  });
});

describe("SharpHoldComparisonPanel server component (AGENT_BRIEF Part 2 #5)", () => {
  it("renders server-side with interpolated /api/intel/<sport>, real numbers, and zero client-side fetching", async () => {
    const panelSrc = readFileSync(
      resolve(__dirname, "../components/intel/SharpHoldComparisonPanel.tsx"),
      "utf8",
    );
    expect(panelSrc).not.toMatch(/["']use client["']/);
    expect(panelSrc).not.toMatch(/\bfetch\s*\(/);

    const { SharpHoldComparisonPanel } = await import(
      "@/components/intel/SharpHoldComparisonPanel"
    );
    const element = SharpHoldComparisonPanel({ sport: "nba", maxRows: 6 });
    expect(element).not.toBeNull();
    const html = renderToStaticMarkup(element!);
    expect(html).toContain("Market Fair Value &amp; Hold Monitor");
    expect(html).toContain("/api/intel/nba");
    expect(html).not.toContain("{normalized}");
    expect(html).toContain("NBA");
  });
});
