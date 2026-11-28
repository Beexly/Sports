import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const mocks = vi.hoisted(() => ({
  sessionsCreate: vi.fn<
    (params: Record<string, unknown>, opts?: { idempotencyKey?: string }) => Promise<Record<string, unknown>>
  >(),
  checkoutAttemptCreate: vi.fn<(args: { data: Record<string, unknown> }) => Promise<Record<string, unknown>>>(),
  checkoutAttemptFindUnique: vi.fn<(args: unknown) => Promise<unknown>>(),
  checkoutAttemptFindFirst: vi.fn<(args: { where: Record<string, unknown> }) => Promise<unknown>>(),
  checkoutAttemptUpdateMany: vi.fn<(args: { where: Record<string, unknown>; data: Record<string, unknown> }) => Promise<{ count: number }>>(),
  requireDurableWriteStore: vi.fn<(capability: string) => void>(),
  DurableWriteStoreUnavailableError: class extends Error {
    readonly kind = "durable_write_store_unavailable" as const;
    readonly httpStatus = 503 as const;
  },
}));

vi.mock("stripe", () => {
  return {
    default: class MockStripe {
      checkout = {
        sessions: {
          create: mocks.sessionsCreate,
        },
      };
    },
  };
});

vi.mock("@sports/db", () => ({
  requireDurableWriteStore: mocks.requireDurableWriteStore,
  DurableWriteStoreUnavailableError: mocks.DurableWriteStoreUnavailableError,
  db: {
    checkoutAttempt: {
      create: mocks.checkoutAttemptCreate,
      findUnique: mocks.checkoutAttemptFindUnique,
      findFirst: mocks.checkoutAttemptFindFirst,
      updateMany: mocks.checkoutAttemptUpdateMany,
    },
  },
}));

import {
  GET as packagesCheckoutGet,
  POST as packagesCheckoutPost,
} from "@/app/api/packages/checkout/route";
import {
  classifyStripeSessionCreateError,
  transitionForOutcome,
} from "@/lib/billing/stripe-outcome";

const savedStripeKey = process.env.STRIPE_SECRET_KEY;

beforeEach(() => {
  mocks.sessionsCreate.mockReset();
  mocks.checkoutAttemptCreate.mockReset();
  mocks.checkoutAttemptFindUnique.mockReset();
  mocks.checkoutAttemptFindFirst.mockReset();
  mocks.checkoutAttemptUpdateMany.mockReset();
  mocks.requireDurableWriteStore.mockReset();

  const storedRows: Record<string, unknown>[] = [];
  mocks.checkoutAttemptCreate.mockImplementation(async ({ data }) => {
    const row = { ...data, updatedAt: new Date() };
    storedRows.push(row);
    return row;
  });
  mocks.checkoutAttemptFindFirst.mockImplementation(async ({ where }) => {
    return (
      storedRows.find(
        (r) =>
          r.subjectUserId === where.subjectUserId &&
          r.activeClientIntentId === where.activeClientIntentId,
      ) ?? null
    );
  });
  mocks.checkoutAttemptUpdateMany.mockResolvedValue({ count: 1 });
});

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

  it("persists a durable CheckoutAttempt, stamps checkoutAttemptId metadata, passes idempotencyKey, and binds SESSION_CREATED", async () => {
    process.env.STRIPE_SECRET_KEY = "sk_test_durable_attempt_key_12345";
    mocks.sessionsCreate.mockResolvedValue({
      id: "cs_test_pkg_901",
      url: "https://checkout.stripe.com/c/pay/cs_test_pkg_901",
    });

    const req = new Request("https://www.galaxysportsedge.com/api/packages/checkout", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        packageSlug: "sunday-nfl-5pct-slate",
        email: "buyer@example.com",
      }),
    });
    const res = await packagesCheckoutPost(req);
    expect(res.status).toBe(200);
    const body = (await res.json()) as { sessionId: string; checkoutAttemptId?: string };
    expect(body.sessionId).toBe("cs_test_pkg_901");
    expect(body.checkoutAttemptId).toMatch(/^ca_/);

    expect(mocks.checkoutAttemptCreate).toHaveBeenCalledTimes(1);
    const createdData = mocks.checkoutAttemptCreate.mock.calls[0]![0].data;
    expect(createdData.userId).toBeNull();
    expect(createdData.subjectUserId).toBe("buyer@example.com");
    expect(createdData.status).toBe("CREATED");

    expect(mocks.checkoutAttemptUpdateMany).toHaveBeenCalledTimes(2);
    expect(mocks.checkoutAttemptUpdateMany.mock.calls[0]![0].data.status).toBe("REQUEST_IN_FLIGHT");
    expect(mocks.checkoutAttemptUpdateMany.mock.calls[1]![0].data.status).toBe("SESSION_CREATED");
    expect(mocks.checkoutAttemptUpdateMany.mock.calls[1]![0].data.stripeSessionId).toBe("cs_test_pkg_901");

    expect(mocks.sessionsCreate).toHaveBeenCalledTimes(1);
    const [stripeParams, stripeOpts] = mocks.sessionsCreate.mock.calls[0]!;
    expect((stripeParams.metadata as Record<string, string>).checkoutAttemptId).toBe(body.checkoutAttemptId);
    expect(stripeOpts?.idempotencyKey).toBe(createdData.stripeIdempotencyKey);
  });

  it("retains the active intent key and transitions to AMBIGUOUS on ambiguous Stripe network error", async () => {
    process.env.STRIPE_SECRET_KEY = "sk_test_durable_attempt_key_12345";
    mocks.sessionsCreate.mockRejectedValue({ type: "StripeConnectionError", message: "network timeout" });

    const req = new Request("https://www.galaxysportsedge.com/api/packages/checkout", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        packageSlug: "sunday-nfl-5pct-slate",
        email: "buyer@example.com",
      }),
    });
    const res = await packagesCheckoutPost(req);
    expect(res.status).toBe(200); // non-prod fallback response after recording AMBIGUOUS outcome

    expect(mocks.checkoutAttemptUpdateMany).toHaveBeenCalledTimes(2);
    const outcomeUpdate = mocks.checkoutAttemptUpdateMany.mock.calls[1]![0].data;
    expect(outcomeUpdate.status).toBe("AMBIGUOUS");
    expect(outcomeUpdate.lastOutcomeClass).toBe("AMBIGUOUS_NETWORK_OUTCOME");
    expect(outcomeUpdate).not.toHaveProperty("activeClientIntentId");
  });

  it("reuses the existing CheckoutAttempt and Stripe idempotencyKey on duplicate clientIntentId retries and rejects changed params with 409", async () => {
    process.env.STRIPE_SECRET_KEY = "sk_test_durable_attempt_key_12345";
    mocks.sessionsCreate.mockResolvedValue({
      id: "cs_test_pkg_dup_1",
      url: "https://checkout.stripe.com/c/pay/cs_test_pkg_dup_1",
    });
    const intentUuid = "11111111-2222-4333-8444-555555555555";

    const firstRes = await packagesCheckoutPost(
      new Request("https://www.galaxysportsedge.com/api/packages/checkout", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          packageSlug: "sunday-nfl-5pct-slate",
          email: "repeat-buyer@example.com",
          clientIntentId: intentUuid,
        }),
      }),
    );
    expect(firstRes.status).toBe(200);
    const firstBody = (await firstRes.json()) as { checkoutAttemptId: string };

    const retryRes = await packagesCheckoutPost(
      new Request("https://www.galaxysportsedge.com/api/packages/checkout", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          packageSlug: "sunday-nfl-5pct-slate",
          email: "repeat-buyer@example.com",
          clientIntentId: intentUuid,
        }),
      }),
    );
    expect(retryRes.status).toBe(200);
    const retryBody = (await retryRes.json()) as { checkoutAttemptId: string };
    expect(retryBody.checkoutAttemptId).toBe(firstBody.checkoutAttemptId);
    expect(mocks.checkoutAttemptCreate).toHaveBeenCalledTimes(1);
    expect(mocks.sessionsCreate.mock.calls[1]![1]?.idempotencyKey).toBe(
      mocks.sessionsCreate.mock.calls[0]![1]?.idempotencyKey,
    );

    const changedRes = await packagesCheckoutPost(
      new Request("https://www.galaxysportsedge.com/api/packages/checkout", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          packageSlug: "sgp-correlation-basket",
          email: "repeat-buyer@example.com",
          clientIntentId: intentUuid,
        }),
      }),
    );
    expect(changedRes.status).toBe(409);
  });

  it("fails closed (503) with ZERO Stripe calls in production on any CheckoutAttempt DB error", async () => {
    const prevEnv = process.env.NODE_ENV;
    (process.env as Record<string, string | undefined>).NODE_ENV = "production";
    process.env.STRIPE_SECRET_KEY = "sk_test_durable_attempt_key_12345";
    mocks.checkoutAttemptCreate.mockRejectedValueOnce(new Error("P1001 DB unreachable"));
    try {
      const res = await packagesCheckoutPost(
        new Request("https://www.galaxysportsedge.com/api/packages/checkout", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            packageSlug: "sunday-nfl-5pct-slate",
            email: "prod-buyer@example.com",
          }),
        }),
      );
      expect(res.status).toBe(503);
      expect(mocks.sessionsCreate).not.toHaveBeenCalled();
    } finally {
      (process.env as Record<string, string | undefined>).NODE_ENV = prevEnv;
    }
  });
});
