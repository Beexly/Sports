import { beforeEach, describe, expect, it, vi } from "vitest";
import { reconcileWhopEntitlements } from "./reconcile-whop-entitlements";
import {
  checkPurchaseLedgerAccess,
  clearPurchaseLedgerCacheForTests,
} from "@/lib/packages/purchase-ledger";

describe("reconcileWhopEntitlements", () => {
  beforeEach(() => {
    clearPurchaseLedgerCacheForTests();
  });

  it("skips cleanly when WHOP_API_KEY is unset", async () => {
    const prevKey = process.env.WHOP_API_KEY;
    delete process.env.WHOP_API_KEY;
    try {
      const summary = await reconcileWhopEntitlements({ apiKey: "" });
      expect(summary.skipped).toBe(true);
      expect(summary.reason).toBe("WHOP_API_KEY_UNSET");
      expect(summary.errors).toBe(0);
    } finally {
      if (prevKey !== undefined) process.env.WHOP_API_KEY = prevKey;
    }
  });

  it("grants single-slate paid packs idempotently from Whop active memberships", async () => {
    const fetchFn = vi.fn(async () =>
      new Response(
        JSON.stringify({
          data: [
            {
              id: "mem_tnf_01",
              valid: true,
              status: "active",
              plan_id: "plan_0hpAyNY6P0kCg",
              product_id: "prod_gaOKwBQQcPLi2",
              user: { id: "user_whop_1", email: "buyer.tnf@example.com" },
            },
          ],
          pagination: { current_page: 1, total_pages: 1 },
        }),
        { status: 200 },
      ),
    ) as unknown as typeof fetch;

    const summary = await reconcileWhopEntitlements({
      apiKey: "whop_test_key",
      fetchFn,
    });

    expect(summary.granted).toBe(1);
    expect(summary.revoked).toBe(0);
    expect(summary.errors).toBe(0);
    const check = await checkPurchaseLedgerAccess({
      slug: "primetime-showdown-pack",
      email: "buyer.tnf@example.com",
    });
    expect(check.unlocked).toBe(true);
  });

  it("grants PRO ($39) without cross-escalating and maps ELITE ($79) cleanly", async () => {
    const fetchFn = vi.fn(async () =>
      new Response(
        JSON.stringify({
          data: [
            {
              id: "mem_pro_01",
              valid: true,
              status: "active",
              plan_id: "plan_38ybjdK4BU88I",
              product_id: "prod_nZCodleRfIA18",
              user: { id: "user_pro", email: "pro.buyer@example.com" },
            },
            {
              id: "mem_elite_01",
              valid: true,
              status: "active",
              plan_id: "plan_RfS7KJHdLIbA3",
              product_id: "prod_nZCodleRfIA18",
              user: { id: "user_elite", email: "elite.buyer@example.com" },
            },
          ],
        }),
        { status: 200 },
      ),
    ) as unknown as typeof fetch;

    const summary = await reconcileWhopEntitlements({
      apiKey: "whop_test_key",
      fetchFn,
    });

    expect(summary.granted).toBe(2);
    const proRec = await checkPurchaseLedgerAccess({
      slug: "global-multisport-pro",
      email: "pro.buyer@example.com",
    });
    expect(proRec.record?.metadata?.subscriptionTier).toBe("PRO");
    const eliteRec = await checkPurchaseLedgerAccess({
      slug: "global-multisport-pro",
      email: "elite.buyer@example.com",
    });
    expect(eliteRec.record?.metadata?.subscriptionTier).toBe("ELITE");
  });

  it("strictly ignores Free Proof Room (plan_vrJX4trKVp9Qs)", async () => {
    const fetchFn = vi.fn(async () =>
      new Response(
        JSON.stringify({
          data: [
            {
              id: "mem_free_01",
              valid: true,
              status: "active",
              plan_id: "plan_vrJX4trKVp9Qs",
              product_id: "prod_62WWBPsQBESk7",
              user: { id: "user_free", email: "freeroom@example.com" },
            },
          ],
        }),
        { status: 200 },
      ),
    ) as unknown as typeof fetch;

    const summary = await reconcileWhopEntitlements({
      apiKey: "whop_test_key",
      fetchFn,
    });

    expect(summary.ignoredFree).toBe(1);
    expect(summary.granted).toBe(0);
    const check = await checkPurchaseLedgerAccess({
      slug: "global-multisport-pro",
      email: "freeroom@example.com",
    });
    expect(check.unlocked).toBe(false);
  });

  it("revokes cancelled/refunded memberships immediately", async () => {
    // First grant, then simulate next hourly cron pass returning canceled
    const grantFetch = vi.fn(async () =>
      new Response(
        JSON.stringify({
          data: [
            {
              id: "mem_rev_01",
              valid: true,
              status: "active",
              plan_id: "plan_7PAdKsKwd0I4e",
              product_id: "prod_Al5hkLeaotlra",
              user: { id: "user_rev", email: "revoked.buyer@example.com" },
            },
          ],
        }),
        { status: 200 },
      ),
    ) as unknown as typeof fetch;

    await reconcileWhopEntitlements({ apiKey: "whop_test_key", fetchFn: grantFetch });
    expect(
      (
        await checkPurchaseLedgerAccess({
          slug: "thanksgiving-5game-pack",
          email: "revoked.buyer@example.com",
        })
      ).unlocked,
    ).toBe(true);

    const revokeFetch = vi.fn(async () =>
      new Response(
        JSON.stringify({
          data: [
            {
              id: "mem_rev_01",
              valid: false,
              status: "canceled",
              plan_id: "plan_7PAdKsKwd0I4e",
              product_id: "prod_Al5hkLeaotlra",
              user: { id: "user_rev", email: "revoked.buyer@example.com" },
            },
          ],
        }),
        { status: 200 },
      ),
    ) as unknown as typeof fetch;

    const revSummary = await reconcileWhopEntitlements({ apiKey: "whop_test_key", fetchFn: revokeFetch });
    expect(revSummary.revoked).toBe(1);
    expect(
      (
        await checkPurchaseLedgerAccess({
          slug: "thanksgiving-5game-pack",
          email: "revoked.buyer@example.com",
        })
      ).unlocked,
    ).toBe(false);
  });

  it("fails safe on Whop API HTTP errors without revoking anything", async () => {
    const errFetch = vi.fn(async () => new Response("upstream error", { status: 503 })) as unknown as typeof fetch;
    const summary = await reconcileWhopEntitlements({
      apiKey: "whop_test_key",
      fetchFn: errFetch,
    });

    expect(summary.listReliable).toBe(false);
    expect(summary.errors).toBe(1);
    expect(summary.revoked).toBe(0);
    expect(summary.reason).toBe("WHOP_API_HTTP_503");
  });
});
