import fs from "node:fs";
import path from "node:path";
import { describe, expect, it, vi } from "vitest";
import { buildGlobalSearchAndAiJsonLd } from "@/lib/seo/ai-agent-and-search-seo";
import { SITE_URL } from "@/lib/seo/site-url";

const mocks = vi.hoisted(() => ({
  gameFindMany: vi.fn<() => Promise<unknown[]>>(async () => []),
  blogFindMany: vi.fn<() => Promise<unknown[]>>(async () => []),
}));

vi.mock("@sports/db", () => ({
  db: {
    game: { findMany: mocks.gameFindMany },
    blogPost: { findMany: mocks.blogFindMany },
  },
  isStubMode: () => true,
}));

vi.mock("@/lib/journal/load", () => ({
  loadPublicJournalEntries: async () => [],
}));

const WEB_ROOT = path.resolve(__dirname, "..");

function isPureAscii(text: string): boolean {
  for (let i = 0; i < text.length; i += 1) {
    if (text.charCodeAt(i) > 127) {
      return false;
    }
  }
  return true;
}

describe("Wave 5 SEO & Sitemap uniqueness integrity", () => {
  it("emits zero duplicate URLs in sitemap() and includes /picks, /pricing, and /fantasy/dfs exactly once", async () => {
    const { default: sitemap } = await import("@/app/sitemap");
    const entries = await sitemap();
    const urls = entries.map((e) => e.url);

    expect(new Set(urls).size).toBe(urls.length);
    for (const route of ["/picks", "/pricing", "/fantasy/dfs"]) {
      const target = `${SITE_URL}${route}`;
      expect(urls.filter((u) => u === target)).toHaveLength(1);
    }
  });

  it("lists no URL that next.config redirects (a sitemap entry for a redirect is a crawl error)", async () => {
    const { default: sitemap } = await import("@/app/sitemap");
    const { default: nextConfig } = (await import("../../next.config.mjs")) as {
      default: { redirects: () => Promise<Array<{ source: string; permanent: boolean }>> };
    };
    const redirects = await nextConfig.redirects();
    // Only literal paths can collide with a sitemap URL; skip the legacy
    // dynamic aliases (":slug", ":path*") that never appear in ROUTES.
    const literalSources = new Set(
      redirects.map((r) => r.source).filter((s) => !s.includes(":") && !s.includes("*")),
    );
    const urls = (await sitemap()).map((e) => new URL(e.url).pathname);
    const listed = urls.filter((p) => literalSources.has(p));
    expect(listed, `sitemap lists redirecting URLs: ${listed.join(", ")}`).toEqual([]);
    // The retired-intelligence hub is gone from the product entirely.
    expect(urls.some((p) => p === "/intelligence" || p.startsWith("/intelligence/"))).toBe(false);
  });

  it("buildGlobalSearchAndAiJsonLd() defaults to canonical www SITE_URL and valid breadcrumb routes", () => {
    const graph = buildGlobalSearchAndAiJsonLd()["@graph"];
    const serialized = JSON.stringify(graph);

    expect(serialized).toContain("https://www.galaxysportsedge.com");
    expect(serialized).not.toContain("https://galaxysportsedge.com");

    const breadcrumbs = graph.find((node) => (node as Record<string, unknown>)["@type"] === "BreadcrumbList") as
      | { itemListElement?: Array<{ position: number; item: string }> }
      | undefined;
    expect(breadcrumbs?.itemListElement?.find((x) => x.position === 4)?.item).toBe(
      "https://www.galaxysportsedge.com/fantasy/dfs",
    );
  });

  it("keeps sitemap.ts and ai-agent-and-search-seo.ts pure 7-bit ASCII", () => {
    for (const rel of ["app/sitemap.ts", "lib/seo/ai-agent-and-search-seo.ts"]) {
      const src = fs.readFileSync(path.join(WEB_ROOT, rel), "utf8");
      expect(isPureAscii(src), `${rel} must remain pure 7-bit ASCII`).toBe(true);
    }
  });
});
