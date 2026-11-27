import { describe, expect, it } from "vitest";
import { GET } from "@/app/api/og/route";

describe("GET /api/og — Surface Allowlist", () => {
  it("returns 200 PNG with max-age=86400 for a known ?page=home surface", async () => {
    const res = await GET(new Request("https://www.galaxysportsedge.com/api/og?page=home"));
    expect(res.status).toBe(200);
    expect(res.headers.get("content-type")).toContain("image/png");
    const cacheControl = res.headers.get("Cache-Control") ?? "";
    expect(cacheControl).toContain("public");
    expect(cacheControl).toContain("max-age=86400");
  });

  it("returns 404 JSON with max-age=60 for an unknown ?page=evil-cache-poison surface", async () => {
    const res = await GET(
      new Request("https://www.galaxysportsedge.com/api/og?page=evil-cache-poison"),
    );
    expect(res.status).toBe(404);
    expect(res.headers.get("Cache-Control")).toContain("max-age=60");
    const body = (await res.json()) as { error?: string };
    expect(body.error).toBe("Unknown OG surface");
  });
});
