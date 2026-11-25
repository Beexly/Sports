// @vitest-environment node
import { describe, it, expect, vi } from "vitest";

vi.hoisted(() => {
  process.env.STRIPE_SECRET_KEY = "sk_tes...door";
  if (process.env.FORCE_REAL_PRISMA !== "true") {
    process.env.DATABASE_URL = "stub";
  }
});

vi.mock("stripe", () => {
  class MockStripe {
    checkout = { sessions: { create: vi.fn() } };
    products = { update: vi.fn() };
    accounts = { retrieve: vi.fn(), update: vi.fn() };
  }
  return { default: MockStripe };
});

import { GET } from "@/app/api/packages/checkout/route";
import { mapWhopEventToGseEntitlement } from "./whop-v1-entitlements";

describe("GET /api/packages/checkout query plan forwarding & aliases", () => {
  it("forwards explicit ?plan= on season-membership form/redirect calls to exact distinct Whop URLs", async () => {
    const cases: Array<[string, string]> = [
      ["founding-monthly", "https://whop.com/checkout/plan_38ybjdK4BU88I"],
      ["standard-monthly", "https://whop.com/checkout/plan_RfS7KJHdLIbA3"],
      ["rest-of-season", "https://whop.com/checkout/plan_lyi84loo2aMJ0"],
    ];
    for (const [plan, expectedUrl] of cases) {
      const res = await GET(
        new Request(
          `https://www.galaxysportsedge.com/api/packages/checkout?packageSlug=season-membership&plan=${plan}`,
        ),
      );
      expect(res.status).toBe(303);
      expect(res.headers.get("location")).toBe(expectedUrl);
    }
  });

  it("resolves friendly membership slug aliases directly to their Whop checkout plans", async () => {
    const cases: Array<[string, string]> = [
      ["gse-pro-founding", "https://whop.com/checkout/plan_38ybjdK4BU88I"],
      ["gse-elite", "https://whop.com/checkout/plan_RfS7KJHdLIbA3"],
      ["gse-pro-rest-of-season", "https://whop.com/checkout/plan_lyi84loo2aMJ0"],
    ];
    for (const [slug, expectedUrl] of cases) {
      const res = await GET(
        new Request(
          `https://www.galaxysportsedge.com/api/packages/checkout?packageSlug=${slug}`,
        ),
      );
      expect(res.status).toBe(303);
      expect(res.headers.get("location")).toBe(expectedUrl);
    }
  });
});

describe("Whop v1 entitlement mapping fallback when custom metadata is omitted", () => {
  it("falls back to plan_id and product_id without requiring metadata.gse_pack_slug", () => {
    const cases: Array<[string, string, "ONE_TIME_PACK" | "MONTHLY_SUBSCRIPTION"]> = [
      ["plan_0hpAyNY6P0kCg", "primetime-showdown-pack", "ONE_TIME_PACK"],
      ["plan_7PAdKsKwd0I4e", "thanksgiving-5game-pack", "ONE_TIME_PACK"],
      ["plan_38ybjdK4BU88I", "global-multisport-pro", "MONTHLY_SUBSCRIPTION"],
    ];
    for (const [planId, expectedSlug, expectedType] of cases) {
      const grant = mapWhopEventToGseEntitlement({
        id: `evt_${planId}`,
        type: "payment.succeeded",
        api_version: "v1",
        timestamp: "2026-11-25T23:00:00Z",
        data: {
          id: `pay_${planId}`,
          plan_id: planId,
          user: { id: "user_1", email: "buyer@example.com" },
        },
      });
      expect(grant.action).toBe("GRANT");
      expect(grant.gsePackSlug).toBe(expectedSlug);
      expect(grant.entitlementType).toBe(expectedType);
    }
  });
});
