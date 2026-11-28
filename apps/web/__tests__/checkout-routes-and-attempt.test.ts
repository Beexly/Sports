import { afterEach, describe, expect, it } from "vitest";
import {
  GET as packagesCheckoutGet,
  POST as packagesCheckoutPost,
} from "@/app/api/packages/checkout/route";
import {
  classifyStripeSessionCreateError,
  transitionForOutcome,
} from "@/lib/billing/stripe-outcome";

const savedStripeKey = process.env.STRIPE_SECRET_KEY;

afterEach(() => {
  if (savedStripeKey === undefined) {
    delete process.env.STRIPE_SECRET_KEY;
  } else {
    process.env.STRIPE_SECRET_KEY = savedStripeKey;
  }
});

describe("Stage-1 CF-32 checkout guards: /api/packages/checkout & CheckoutAttempt transitions", () => {
  it("keeps GET /api/packages/checkout?action=status strictly non-mutating", async () => {
    const req = new Request("https://www.galaxysportsedge.com/api/packages/checkout?action=status", {
      method: "GET",
    });
    const res = await packagesCheckoutGet(req);
    expect(res.status).toBe(200);
    const body = (await res.json()) as {
      checkoutEnabled: boolean;
      singleSlateOffers: unknown;
      membershipPlans: unknown;
    };
    expect(typeof body.checkoutEnabled).toBe("boolean");
    expect(body.singleSlateOffers).toBeDefined();
    expect(body.membershipPlans).toBeDefined();
  });

  it("refuses unknown GET checkout mutation requests with HTTP 405 and Allow header", async () => {
    const req = new Request("https://www.galaxysportsedge.com/api/packages/checkout?packageSlug=unknown-pack", {
      method: "GET",
    });
    const res = await packagesCheckoutGet(req);
    expect(res.status).toBe(405);
    expect(res.headers.get("allow")).toContain("POST");
  });

  it("validates POST /api/packages/checkout rejects missing packageSlug with 400", async () => {
    const req = new Request("https://www.galaxysportsedge.com/api/packages/checkout", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({}),
    });
    const res = await packagesCheckoutPost(req);
    expect(res.status).toBe(400);
  });

  it("classifies Stripe errors fail-closed and retains AMBIGUOUS/CREATED idempotency keys", () => {
    const connOutcome = classifyStripeSessionCreateError({ type: "StripeConnectionError" });
    expect(connOutcome).toBe("AMBIGUOUS_NETWORK_OUTCOME");
    const connTrans = transitionForOutcome(connOutcome);
    expect(connTrans.status).toBe("AMBIGUOUS");
    expect(connTrans.releasesActiveKey).toBe(false);

    const cardOutcome = classifyStripeSessionCreateError({ type: "StripeCardError" });
    expect(cardOutcome).toBe("DEFINITIVE_REJECTION");
    expect(transitionForOutcome(cardOutcome).releasesActiveKey).toBe(true);

    const rateOutcome = classifyStripeSessionCreateError({ type: "StripeRateLimitError" });
    expect(rateOutcome).toBe("RETRIABLE_NO_REQUEST_SENT");
    expect(transitionForOutcome(rateOutcome).releasesActiveKey).toBe(false);
  });
});
