// @vitest-environment node
import crypto from "node:crypto";
import { describe, it, expect, vi, beforeEach } from "vitest";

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
import { GET as productsJsonGet } from "@/app/products.json/route";
import { POST as whopWebhookPost } from "@/app/api/webhooks/whop/route";
import { POST as whopV2WebhookPost } from "@/app/api/v2/webhooks/whop/route";
import {
  checkPurchaseLedgerAccess,
  clearPurchaseLedgerCacheForTests,
  recordPurchaseLedgerEntry,
  revokePurchaseLedgerAccess,
} from "@/lib/packages/purchase-ledger";
import { resolveWhopCheckoutUrl } from "@/lib/packages/two-door-offers";
import { WHOP_CHECKOUT_PLAN_MAP } from "@/lib/conversion/week12-primetime-config";
import { mapWhopEventToGseEntitlement } from "./whop-v1-entitlements";

beforeEach(() => {
  clearPurchaseLedgerCacheForTests();
});

describe("GET /api/packages/checkout query plan forwarding & aliases", () => {
  it("forwards explicit ?plan= on season-membership form/redirect calls to exact distinct Whop URLs", async () => {
    const cases: Array<[string, string]> = [
      ["founding-monthly", "https://whop.com/checkout/plan_38ybjdK4BU88I"],
      ["standard-monthly", "https://whop.com/checkout/plan_RfS7KJHdLIbA3"],
      ["rest-of-season", "https://whop.com/checkout/plan_uQBNjfb1VOsWu"],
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

  it("resolves friendly membership slug aliases directly to their live Whop checkout plans and pins Sunday/ROS defaults", async () => {
    const cases: Array<[string, string]> = [
      ["gse-pro-founding", "https://whop.com/checkout/plan_38ybjdK4BU88I"],
      ["gse-elite", "https://whop.com/checkout/plan_RfS7KJHdLIbA3"],
      ["gse-pro-rest-of-season", "https://whop.com/checkout/plan_uQBNjfb1VOsWu"],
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

    expect(resolveWhopCheckoutUrl("WHOP_CHECKOUT_SUNDAY_STANDARD")).toBe(
      "https://whop.com/checkout/plan_dtbuLS510yf7z",
    );
    expect(resolveWhopCheckoutUrl("WHOP_CHECKOUT_SUNDAY_CREDIT_BACK")).toBe(
      "https://whop.com/checkout/plan_sJD1XkNEFaPS4",
    );
    expect(resolveWhopCheckoutUrl("WHOP_CHECKOUT_MEMBERSHIP_REST_OF_SEASON")).toBe(
      "https://whop.com/checkout/plan_uQBNjfb1VOsWu",
    );
    expect(WHOP_CHECKOUT_PLAN_MAP["sunday-full-slate-pack"]?.planId).toBe("plan_dtbuLS510yf7z");
    expect(WHOP_CHECKOUT_PLAN_MAP["gse-pro-rest-of-season"]?.planId).toBe("plan_uQBNjfb1VOsWu");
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

  it("blocks legacy GET checkout delegation with HTTP 405 while keeping Whop 303 redirects", async () => {
    for (const slug of ["open-field-pass", "free-proof-room"]) {
      const res = await GET(
        new Request(`https://www.galaxysportsedge.com/api/packages/checkout?slug=${slug}`),
      );
      expect(res.status).toBe(303);
      expect(res.headers.get("location")).toBe("https://whop.com/checkout/plan_vrJX4trKVp9Qs");
    }

    const legacyGet = await GET(
      new Request("https://www.galaxysportsedge.com/api/packages/checkout?packageSlug=sunday-nfl-5pct-slate"),
    );
    expect(legacyGet.status).toBe(405);
    expect(legacyGet.headers.get("allow")).toContain("POST");

    const unknownGet = await GET(
      new Request("https://www.galaxysportsedge.com/api/packages/checkout?packageSlug=non-existent-slug"),
    );
    expect(unknownGet.status).toBe(405);
  });

  it("never grants ELITE or paid access from free Proof Room events on /api/v2/webhooks/whop", async () => {
    const secret = "ws_test_literal_secret_v2";
    const nowSec = Math.floor(Date.now() / 1000);
    const webhookId = "msg_free_room_block_1";
    const rawBody = JSON.stringify({
      id: webhookId,
      type: "membership.activated",
      api_version: "v1",
      timestamp: String(nowSec),
      data: {
        id: "mem_free_1",
        plan_id: "plan_vrJX4trKVp9Qs",
        user: { id: "user_free_1", email: "freerooms@example.com" },
      },
    });
    const sig = crypto
      .createHmac("sha256", Buffer.from(secret, "utf8"))
      .update(`${webhookId}.${nowSec}.${rawBody}`, "utf8")
      .digest("base64");

    const res = await whopV2WebhookPost(
      new Request("https://www.galaxysportsedge.com/api/v2/webhooks/whop", {
        method: "POST",
        headers: {
          "webhook-id": webhookId,
          "webhook-timestamp": String(nowSec),
          "webhook-signature": `v1,${sig}`,
        },
        body: rawBody,
      }),
    );
    expect(res.status).toBe(200);
    const body = (await res.json()) as { status: string; packageSlug: string };
    expect(body.status).toBe("FREE_IGNORED");
    expect(body.packageSlug).toBe("free-proof-room");

    const access = await checkPurchaseLedgerAccess({ email: "freerooms@example.com" });
    expect(access.unlocked).toBe(false);
  });

  it("matches Whop purchases by email across NextAuth userIds and revokes cleanly on refund", async () => {
    await recordPurchaseLedgerEntry({
      sessionId: "pay_whop_test_999",
      packageSlug: "primetime-showdown-pack",
      customerEmail: "Buyer@Example.com",
      userId: "user_whop_999",
      amountCents: 900,
      currency: "usd",
    });

    const unlocked = await checkPurchaseLedgerAccess({
      slug: "primetime-showdown-pack",
      email: "buyer@example.com",
      userId: "nextauth_cuid_abc",
    });
    expect(unlocked.unlocked).toBe(true);

    const revRes = await whopWebhookPost(
      new Request("https://www.galaxysportsedge.com/api/webhooks/whop", {
        method: "POST",
        body: JSON.stringify({
          action: "refund.created",
          data: { id: "pay_whop_test_999", email: "buyer@example.com", user_id: "user_whop_999" },
        }),
      }),
    );
    expect(revRes.status).toBe(200);

    await revokePurchaseLedgerAccess({ email: "buyer@example.com" });
    const afterRefund = await checkPurchaseLedgerAccess({
      slug: "primetime-showdown-pack",
      email: "buyer@example.com",
    });
    expect(afterRefund.unlocked).toBe(false);
  });

  it("maps all 4 Nov 26 Whop plans, 2 new product IDs, and nested membership.plan / access_pass payloads", () => {
    const planCases: Array<[string, string, "ONE_TIME_PACK" | "MONTHLY_SUBSCRIPTION", "PRO" | "ELITE"]> = [
      ["plan_dtbuLS510yf7z", "sunday-full-slate-pack", "ONE_TIME_PACK", "PRO"],
      ["plan_sJD1XkNEFaPS4", "sunday-full-slate-pack", "ONE_TIME_PACK", "PRO"],
      ["plan_kwZsIGavKmNNQ", "sunday-full-slate-pack", "MONTHLY_SUBSCRIPTION", "PRO"],
      ["plan_uQBNjfb1VOsWu", "season-membership", "ONE_TIME_PACK", "ELITE"],
    ];
    for (const [planId, expectedSlug, expectedType, expectedTier] of planCases) {
      const grant = mapWhopEventToGseEntitlement({
        id: `evt_nov26_${planId}`,
        type: "payment.succeeded",
        api_version: "v1",
        timestamp: "2026-11-26T20:00:00Z",
        data: {
          id: `pay_${planId}`,
          plan_id: planId,
          user: { id: "user_nov26", email: "buyer26@example.com" },
        },
      });
      expect(grant.action).toBe("GRANT");
      expect(grant.gsePackSlug).toBe(expectedSlug);
      expect(grant.entitlementType).toBe(expectedType);
      expect(grant.subscriptionTier).toBe(expectedTier);
    }

    const nestedGrant = mapWhopEventToGseEntitlement({
      id: "evt_nested_v1",
      type: "payment.succeeded",
      api_version: "v1",
      timestamp: "2026-11-26T20:05:00Z",
      data: {
        id: "pay_nested_1",
        member: { id: "mber_nested_1", email: "NestedBuyer@Example.com" },
        membership: {
          id: "mem_nested_1",
          plan: { id: "plan_uQBNjfb1VOsWu" },
          access_pass: { id: "prod_AMfKV7HsjETHF" },
        },
      },
    });
    expect(nestedGrant.action).toBe("GRANT");
    expect(nestedGrant.gsePackSlug).toBe("season-membership");
    expect(nestedGrant.subscriptionTier).toBe("ELITE");
    expect(nestedGrant.buyerEmail).toBe("NestedBuyer@Example.com");

    const prodFallback = mapWhopEventToGseEntitlement({
      id: "evt_prod_fallback",
      type: "membership.activated",
      api_version: "v1",
      timestamp: "2026-11-26T20:06:00Z",
      data: {
        id: "mem_prod_fb",
        access_pass: { id: "prod_UpMpbWPaiv0eo" },
        user: { id: "user_fb", email: "fb@example.com" },
      },
    });
    expect(prodFallback.action).toBe("GRANT");
    expect(prodFallback.gsePackSlug).toBe("sunday-full-slate-pack");
    expect(prodFallback.subscriptionTier).toBe("PRO");
  });

  it("opens Week 13 TNF primetime-showdown-pack in /products.json and publishes active plan IDs", async () => {
    vi.useFakeTimers();
    try {
      vi.setSystemTime(new Date("2026-12-03T20:00:00Z"));
      const res = await productsJsonGet();
      expect(res.status).toBe(200);
      const body = (await res.json()) as {
        singleSlateOffers: Array<{ slug: string; forSale: boolean }>;
        whopProducts: Array<{ planId: string }>;
      };
      const primetime = body.singleSlateOffers.find((o) => o.slug === "primetime-showdown-pack");
      expect(primetime?.forSale).toBe(true);
      const planIds = new Set(body.whopProducts.map((p) => p.planId));
      expect(planIds.has("plan_dtbuLS510yf7z")).toBe(true);
      expect(planIds.has("plan_sJD1XkNEFaPS4")).toBe(true);
      expect(planIds.has("plan_kwZsIGavKmNNQ")).toBe(true);
      expect(planIds.has("plan_uQBNjfb1VOsWu")).toBe(true);

      // Post-kickoff Week 13 TNF closes primetime-showdown-pack cleanly.
      vi.setSystemTime(new Date("2026-12-04T02:00:00Z"));
      const postRes = await productsJsonGet();
      expect(postRes.status).toBe(200);
      const postBody = (await postRes.json()) as {
        singleSlateOffers: Array<{ slug: string; forSale: boolean }>;
      };
      const postPrimetime = postBody.singleSlateOffers.find(
        (o) => o.slug === "primetime-showdown-pack",
      );
      expect(postPrimetime?.forSale).toBe(false);
    } finally {
      vi.useRealTimers();
    }
  });
});
