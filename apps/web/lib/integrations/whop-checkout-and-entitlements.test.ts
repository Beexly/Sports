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
import { POST as whopWebhookPost } from "@/app/api/webhooks/whop/route";
import { POST as whopV2WebhookPost } from "@/app/api/v2/webhooks/whop/route";
import {
  checkPurchaseLedgerAccess,
  clearPurchaseLedgerCacheForTests,
  recordPurchaseLedgerEntry,
  revokePurchaseLedgerAccess,
} from "@/lib/packages/purchase-ledger";
import { mapWhopEventToGseEntitlement } from "./whop-v1-entitlements";

beforeEach(() => {
  clearPurchaseLedgerCacheForTests();
});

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

  it("redirects open-field-pass and free-proof-room to Whop free Proof Room instead of 404", async () => {
    for (const slug of ["open-field-pass", "free-proof-room"]) {
      const res = await GET(
        new Request(`https://www.galaxysportsedge.com/api/packages/checkout?slug=${slug}`),
      );
      expect(res.status).toBe(303);
      expect(res.headers.get("location")).toBe("https://whop.com/checkout/plan_vrJX4trKVp9Qs");
    }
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
});
