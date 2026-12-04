import { describe, it, expect, beforeEach, afterEach, vi } from "vitest";
import { NextRequest } from "next/server";

/**
 * Affiliate click redirect (/go/[slug]) — the click-time safety + geo-aware
 * routing + attribution gate.
 */

const mocks = vi.hoisted(() => ({
  findUnique: vi.fn(),
  evaluate: vi.fn(),
  captureEvent: vi.fn().mockResolvedValue(undefined),
}));

vi.mock("@sports/db", () => ({
  db: { promotion: { findUnique: mocks.findUnique } },
}));

vi.mock("@/lib/promotions/guards", () => ({
  evaluatePromotionForPublish: mocks.evaluate,
}));

vi.mock("@/lib/telemetry/posthog-server", () => ({
  capturePostHogServerEvent: mocks.captureEvent,
}));

import { GET } from "../app/go/[slug]/route";
import {
  buildPartnerDestinationUrl,
  isPartnerBookActive,
  resolveEligibleBooksForRegion,
} from "../lib/affiliate/affiliates";

function req(slug: string, qs = "", headers: Record<string, string> = {}) {
  return new NextRequest(`https://gse.test/go/${slug}${qs}`, { headers });
}

const PUBLISHABLE = { publishable: true, blockers: [] };
const BLOCKED = { publishable: false, blockers: [{ code: "EXPIRED" }] };

const ENV_BACKUP: Record<string, string | undefined> = {};
const MANAGED_ENV_KEYS = [
  "PARTNER_LINKS_ENABLED",
  "NEXT_PUBLIC_PARTNER_LINKS_ENABLED",
  "PARTNER_URL_DRAFTKINGS",
  "PARTNER_CODE_DRAFTKINGS",
  "PARTNER_PROMO_PARAM_DRAFTKINGS",
  "PARTNER_URL_BOVADA",
  "PARTNER_CODE_BOVADA",
  "PARTNER_URL_PRIZEPICKS",
  "PARTNER_CODE_PRIZEPICKS",
  "AFFILIATE_SUBID",
  "ENFORCE_NEON_SLEEP_IN_TESTS",
];

beforeEach(() => {
  for (const key of MANAGED_ENV_KEYS) {
    ENV_BACKUP[key] = process.env[key];
    delete process.env[key];
  }
  mocks.findUnique.mockReset();
  mocks.evaluate.mockReset();
  mocks.captureEvent.mockReset().mockResolvedValue(undefined);
  mocks.evaluate.mockReturnValue(PUBLISHABLE);
});

afterEach(() => {
  vi.useRealTimers();
  for (const key of MANAGED_ENV_KEYS) {
    if (ENV_BACKUP[key] === undefined) {
      delete process.env[key];
    } else {
      process.env[key] = ENV_BACKUP[key];
    }
  }
});

describe("GET /go/[slug]", () => {
  it("redirects a publishable promo to the affiliate URL with a subid", async () => {
    mocks.findUnique.mockResolvedValue({
      slug: "dk-bonus",
      sportsbookKey: "draftkings",
      affiliateUrl: "https://sportsbook.draftkings.com/promo?aff=123",
    });
    const res = await GET(req("dk-bonus"), { params: { slug: "dk-bonus" } });
    expect(res.status).toBe(302);
    const loc = res.headers.get("location")!;
    expect(loc).toContain("sportsbook.draftkings.com");
    expect(loc).toContain("subid=gse");
    expect(loc).toContain("aff=123");
  });

  it("falls back to /promotions when the promo is not publishable at click time", async () => {
    mocks.findUnique.mockResolvedValue({
      slug: "dk-bonus",
      sportsbookKey: "draftkings",
      affiliateUrl: "https://sportsbook.draftkings.com/promo",
    });
    mocks.evaluate.mockReturnValue(BLOCKED);
    const res = await GET(req("dk-bonus"), { params: { slug: "dk-bonus" } });
    expect(res.status).toBe(302);
    expect(res.headers.get("location")).toContain("/promotions");
  });

  it("returns 404 when the promo is missing", async () => {
    mocks.findUnique.mockResolvedValue(null);
    const res = await GET(req("nope"), { params: { slug: "nope" } });
    expect(res.status).toBe(404);
  });

  it("returns 404 when there is no affiliate URL", async () => {
    mocks.findUnique.mockResolvedValue({ slug: "x", sportsbookKey: "draftkings", affiliateUrl: null });
    const res = await GET(req("x"), { params: { slug: "x" } });
    expect(res.status).toBe(404);
  });

  it("refuses a non-http affiliate URL (no javascript: forwarding)", async () => {
    mocks.findUnique.mockResolvedValue({
      slug: "x",
      sportsbookKey: "draftkings",
      affiliateUrl: "javascript:alert(1)",
    });
    const res = await GET(req("x"), { params: { slug: "x" } });
    expect(res.headers.get("location")).toContain("/promotions");
  });

  it("falls back when the DB read throws", async () => {
    mocks.findUnique.mockRejectedValue(new Error("db down"));
    const res = await GET(req("x"), { params: { slug: "x" } });
    expect(res.headers.get("location")).toContain("/promotions");
  });

  it("normalizes uppercase /go/DK-BONUS to lowercase 'dk-bonus' when querying DB", async () => {
    mocks.findUnique.mockResolvedValue({
      slug: "dk-bonus",
      sportsbookKey: "draftkings",
      affiliateUrl: "https://sportsbook.draftkings.com/promo?aff=123",
    });
    const res = await GET(req("DK-BONUS"), { params: { slug: "DK-BONUS" } });
    expect(mocks.findUnique).toHaveBeenCalledWith({ where: { slug: "dk-bonus" } });
    expect(res.status).toBe(302);
    const loc = res.headers.get("location")!;
    expect(loc).toContain("sportsbook.draftkings.com");
    expect(loc).toContain("subid=gse");
  });

  it("forwards ?src=footer&utm_source=x onto the affiliate redirect URL", async () => {
    mocks.findUnique.mockResolvedValue({
      slug: "dk-bonus",
      sportsbookKey: "draftkings",
      affiliateUrl: "https://sportsbook.draftkings.com/promo?aff=123",
    });
    const res = await GET(req("DK-BONUS", "?src=footer&utm_source=x"), {
      params: { slug: "DK-BONUS" },
    });
    expect(mocks.findUnique).toHaveBeenCalledWith({ where: { slug: "dk-bonus" } });
    expect(res.status).toBe(302);
    const loc = new URL(res.headers.get("location")!);
    expect(loc.hostname).toBe("sportsbook.draftkings.com");
    expect(loc.searchParams.get("aff")).toBe("123");
    expect(loc.searchParams.get("subid")).toBe("gse");
    expect(loc.searchParams.get("src")).toBe("footer");
    expect(loc.searchParams.get("utm_source")).toBe("x");
  });
});

describe("Wave 5 geo-aware partner registry & fail-closed /go/[slug] routing", () => {
  it("fails closed when partner env config is unset", async () => {
    expect(isPartnerBookActive("draftkings")).toBe(false);
    expect(resolveEligibleBooksForRegion("US", "NJ")).toEqual([]);
    expect(buildPartnerDestinationUrl("draftkings")).toBeNull();

    mocks.findUnique.mockResolvedValue(null);
    const res = await GET(req("draftkings"), { params: { slug: "draftkings" } });
    expect(res.status).toBe(404);
  });

  it("applies geo filtering for TX vs NJ and constructs pre-filled partner code URLs", async () => {
    process.env["PARTNER_LINKS_ENABLED"] = "true";
    process.env["PARTNER_URL_DRAFTKINGS"] = "https://sportsbook.draftkings.com/offer";
    process.env["PARTNER_CODE_DRAFTKINGS"] = "GSEDK250";
    process.env["PARTNER_URL_PRIZEPICKS"] = "https://app.prizepicks.com/sign-up";
    process.env["PARTNER_CODE_PRIZEPICKS"] = "GSEPP";

    const njBooks = resolveEligibleBooksForRegion("US", "NJ").map((b) => b.slug);
    const txBooks = resolveEligibleBooksForRegion("US", "TX").map((b) => b.slug);
    expect(njBooks).toContain("draftkings");
    expect(njBooks).not.toContain("prizepicks");
    expect(txBooks).toContain("prizepicks");
    expect(txBooks).not.toContain("draftkings");

    // NJ visitor -> DraftKings 302 with pre-applied promoCode + subid + zero DB wakeup
    const njRes = await GET(
      req("draftkings", "?market=Spread&game=buf-ne", {
        "x-vercel-ip-country": "US",
        "x-vercel-ip-country-region": "NJ",
      }),
      { params: { slug: "draftkings" } },
    );
    expect(njRes.status).toBe(302);
    expect(mocks.findUnique).not.toHaveBeenCalled();
    const njLoc = new URL(njRes.headers.get("location")!);
    expect(njLoc.hostname).toBe("sportsbook.draftkings.com");
    expect(njLoc.searchParams.get("promocode")).toBe("GSEDK250");
    expect(njLoc.searchParams.get("subid")).toBe("gse");
    expect(njLoc.searchParams.get("market")).toBe("Spread");
    expect(mocks.captureEvent).toHaveBeenCalledWith(
      "affiliate_odds_click",
      "geo:US:NJ",
      expect.objectContaining({ slug: "draftkings", region: "NJ" }),
    );

    // TX visitor -> DraftKings is geo-restricted -> redirects to /promotions?from=draftkings&geo=restricted
    const txRes = await GET(
      req("draftkings", "", {
        "x-vercel-ip-country": "US",
        "x-vercel-ip-country-region": "TX",
      }),
      { params: { slug: "draftkings" } },
    );
    expect(txRes.status).toBe(302);
    expect(txRes.headers.get("location")).toContain("/promotions?from=draftkings&geo=restricted");
  });

  it("suppresses Neon DB lookups during 02:30-06:30 CT sleep window", async () => {
    vi.useFakeTimers();
    // 03:30 America/Chicago (CST = UTC-6 => 09:30 UTC in December)
    vi.setSystemTime(new Date("2026-12-04T09:30:00.000Z"));
    process.env["ENFORCE_NEON_SLEEP_IN_TESTS"] = "true";

    const res = await GET(req("dk-bonus"), { params: { slug: "dk-bonus" } });
    expect(res.status).toBe(302);
    expect(res.headers.get("location")).toContain("/promotions?from=dk-bonus&sleep=1");
    expect(mocks.findUnique).not.toHaveBeenCalled();

    // Unconfigured registry partner during sleep window -> fail-closed 404 with 0 DB calls
    const regRes = await GET(req("draftkings"), { params: { slug: "draftkings" } });
    expect(regRes.status).toBe(404);
    expect(mocks.findUnique).not.toHaveBeenCalled();
  });
});
