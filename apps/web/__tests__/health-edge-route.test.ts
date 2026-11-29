import { afterEach, describe, expect, it } from "vitest";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { GET } from "@/app/api/health/edge/route";

const savedCronSecret = process.env.CRON_SECRET;

afterEach(() => {
  if (savedCronSecret === undefined) {
    delete process.env.CRON_SECRET;
  } else {
    process.env.CRON_SECRET = savedCronSecret;
  }
});

describe("/api/health/edge", () => {
  it("never imports @sports/db or Prisma so Neon sleep window is preserved", () => {
    const src = readFileSync(resolve(__dirname, "../app/api/health/edge/route.ts"), "utf8");
    expect(src).not.toContain("@sports/db");
    expect(src).not.toContain("@prisma/client");
    expect(src).toContain('runtime = "edge"');
  });

  it("returns redacted public payload for anonymous probes", async () => {
    process.env.CRON_SECRET = "edge-secret-123";
    const req = new Request("https://www.galaxysportsedge.com/api/health/edge");
    const res = await GET(req);
    expect(res.status).toBe(200);
    expect(res.headers.get("cache-control")).toBe("no-store");
    const body = (await res.json()) as Record<string, unknown>;
    expect(body.ok).toBe(true);
    expect(body.surface).toBe("edge");
    expect(body.neonTouch).toBe(false);
    expect(body.detail).toBe("public");
    expect(body.deploymentSha).toBeUndefined();
  });

  it("fails closed on invalid Bearer token and discloses operator metadata only on valid CRON_SECRET", async () => {
    process.env.CRON_SECRET = "edge-secret-123";
    const badReq = new Request("https://www.galaxysportsedge.com/api/health/edge", {
      headers: { Authorization: "Bearer wrong-token" },
    });
    const badRes = await GET(badReq);
    expect(badRes.status).toBe(200);
    const badBody = (await badRes.json()) as Record<string, unknown>;
    expect(badBody.detail).toBe("public");
    expect(badBody.deploymentSha).toBeUndefined();

    const okReq = new Request("https://www.galaxysportsedge.com/api/health/edge", {
      headers: { Authorization: "Bearer edge-secret-123" },
    });
    const okRes = await GET(okReq);
    expect(okRes.status).toBe(200);
    const okBody = (await okRes.json()) as Record<string, unknown>;
    expect(okBody.detail).toBe("operator");
    expect(typeof okBody.deploymentSha).toBe("string");
    expect(typeof okBody.observedAt).toBe("string");
  });
});
