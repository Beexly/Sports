import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { NextRequest } from "next/server";
import { afterEach, describe, expect, it, vi } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";

afterEach(() => {
  vi.unstubAllEnvs();
  vi.restoreAllMocks();
});

describe("POST /api/ingest (GSE_FIXES S1)", () => {
  it("fails closed with 401 + WWW-Authenticate when token is missing, wrong, or unconfigured", async () => {
    const { POST } = await import("@/app/api/ingest/route");

    vi.stubEnv("INGEST_TOKEN", "");
    vi.stubEnv("CRON_SECRET", "");
    vi.stubEnv("CRON_SECRET_PREVIOUS", "");

    const unconfigured = await POST(new NextRequest("http://localhost/api/ingest?pack=core", { method: "POST" }));
    expect(unconfigured.status).toBe(401);
    expect(unconfigured.headers.get("www-authenticate")).toContain("Bearer");

    vi.stubEnv("INGEST_TOKEN", "ingest-secret-token");
    const wrong = await POST(
      new NextRequest("http://localhost/api/ingest?pack=core", {
        method: "POST",
        headers: { authorization: "Bearer wrong-token" },
      }),
    );
    expect(wrong.status).toBe(401);
  });

  it("returns 400 when pack is missing or unknown, and 200 {pack, rows, ms} when authorized", async () => {
    const { POST, maxDuration, dynamic } = await import("@/app/api/ingest/route");
    expect(dynamic).toBe("force-dynamic");
    expect(maxDuration).toBe(60);

    vi.stubEnv("INGEST_TOKEN", "ingest-secret-token");

    const missingPack = await POST(
      new NextRequest("http://localhost/api/ingest", {
        method: "POST",
        headers: { authorization: "Bearer ingest-secret-token" },
      }),
    );
    expect(missingPack.status).toBe(400);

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
  });
});

describe("GET /api/intel/[sport] (AGENT_BRIEF Part 2 #4)", () => {
  it("returns capped read-only fair/posted/hold/edge/staleness rows with 60s cache", async () => {
    const { GET } = await import("@/app/api/intel/[sport]/route");
    const res = await GET(new NextRequest("http://localhost/api/intel/nba"), {
      params: { sport: "nba" },
    });
    expect(res.status).toBe(200);
    expect(res.headers.get("cache-control")).toContain("s-maxage=60");
    const body = await res.json();
    expect(body.sport).toBe("NBA");
    expect(body.rows.length).toBeGreaterThan(0);
    expect(body.rows.length).toBeLessThanOrEqual(200);
    const first = body.rows[0];
    expect(typeof first.fair).toBe("number");
    expect(typeof first.posted).toBe("number");
    expect(typeof first.hold).toBe("number");
    expect(typeof first.edge).toBe("number");
    expect(typeof first.staleness).toBe("string");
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
  });

  it("returns {edge, ev, verdict} per book with 60s cache when sidecar responds and enforces max 50 rows", async () => {
    const { POST } = await import("@/app/api/intel/edge/route");
    vi.stubEnv("GSE_ML_SERVICE_URL", "http://ml-sidecar.internal:8000");

    vi.spyOn(globalThis, "fetch").mockImplementation(async (_input, init) => {
      const reqBody = JSON.parse(String(init?.body ?? "{}")) as {
        fair_prob?: number;
        posted_odds: number;
      };
      const fair = reqBody.fair_prob ?? 0.56;
      const dec =
        reqBody.posted_odds > 0
          ? 1 + reqBody.posted_odds / 100
          : 1 + 100 / -reqBody.posted_odds;
      const imp = 1 / dec;
      const ev = Number((fair * dec - 1).toFixed(6));
      const edge = Number((fair - imp).toFixed(6));
      return new Response(
        JSON.stringify({
          fair_prob: fair,
          skewed_prob: fair,
          hold: 0.05,
          quote_odds: -118,
          opposite_quote_odds: 102,
          posted_odds: reqBody.posted_odds,
          posted_implied: imp,
          edge,
          ev,
          kelly: ev > 0 ? 0.02 : 0,
          verdict: ev > 0 ? "bet" : "pass",
        }),
        { status: 200, headers: { "content-type": "application/json" } },
      );
    });

    const okRes = await POST(
      new NextRequest("http://localhost/api/intel/edge", {
        method: "POST",
        body: JSON.stringify({
          sport: "nba",
          event: "Celtics at Knicks",
          market: "moneyline",
          side: "home",
          fairProb: 0.56,
          books: [
            { book: "book_plus_ev", postedOdds: -110 },
            { book: "book_minus_ev", postedOdds: -165 },
          ],
        }),
      }),
    );
    expect(okRes.status).toBe(200);
    expect(okRes.headers.get("cache-control")).toContain("s-maxage=60");
    const body = await okRes.json();
    expect(body.rows[0].books[0].verdict).toBe("bet");
    expect(body.rows[0].books[0].ev).toBeGreaterThan(0);
    expect(body.rows[0].books[1].verdict).toBe("pass");
    expect(body.rows[0].books[1].ev).toBeLessThan(0);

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
  });
});

describe("SharpHoldComparisonPanel server component (AGENT_BRIEF Part 2 #5)", () => {
  it("renders server-side with real numbers and zero client-side fetching", async () => {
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
    expect(html).toContain("NBA");
  });
});
