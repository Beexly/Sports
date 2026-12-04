import crypto from "node:crypto";
import { afterEach, describe, expect, it, vi } from "vitest";
import { buildPostHogZeroWasteInitOptions } from "@/lib/analytics/posthog-config";
import {
  buildUtmUrl,
  extractAttributionFromVisit,
} from "@/lib/analytics/utm-attribution";
import { isPublicStorefrontOrPreviewRoute } from "@/lib/conversion/week12-primetime-config";
import { capturePostHogServerEvent } from "@/lib/telemetry/posthog-server";

const ledgerMock = vi.fn().mockResolvedValue({ id: "ledger_1" });
const revokeMock = vi.fn().mockResolvedValue(undefined);

vi.mock("@sports/db", () => ({
  db: {
    user: { findFirst: vi.fn().mockResolvedValue(null) },
    subscription: {
      upsert: vi.fn().mockResolvedValue(null),
      updateMany: vi.fn().mockResolvedValue({ count: 0 }),
    },
  },
}));

vi.mock("@/lib/packages/purchase-ledger", () => ({
  recordPurchaseLedgerEntry: (...args: unknown[]) => ledgerMock(...args),
  revokePurchaseLedgerAccess: (...args: unknown[]) => revokeMock(...args),
}));

afterEach(() => {
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
  ledgerMock.mockClear();
  revokeMock.mockClear();
});

describe("PostHog exception config, server telemetry, UTM attribution, and /links", () => {
  it("enables capture_exceptions by default and supports explicit opt-out", () => {
    const defaultOpts = buildPostHogZeroWasteInitOptions("/ingest", {});
    expect(defaultOpts.capture_exceptions).toEqual({
      capture_unhandled_errors: true,
      capture_unhandled_rejections: true,
      capture_console_errors: false,
    });

    const optOutOpts = buildPostHogZeroWasteInitOptions("/ingest", {
      NEXT_PUBLIC_POSTHOG_ERROR_TRACKING_ENABLED: "false",
    });
    expect(optOutOpts.capture_exceptions).toBe(false);
  });

  it("sends zero-PII server events with AbortSignal timeout and swallows fetch errors", async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: true });
    vi.stubGlobal("fetch", fetchMock);

    await capturePostHogServerEvent(
      "checkout_completed",
      "whop_usr_42",
      {
        provider: "whop_v2",
        amount_cents: 3900,
        amount_usd: 39,
        currency: "usd",
        email: "should-be-stripped@example.com",
        name: "Should Be Stripped",
      },
      { forceInTest: true, timeoutMs: 1500 },
    );

    expect(fetchMock).toHaveBeenCalledTimes(1);
    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe("https://us.i.posthog.com/capture/");
    expect(init.method).toBe("POST");
    expect(init.signal).toBeDefined();

    const body = JSON.parse(String(init.body)) as {
      event: string;
      distinct_id: string;
      properties: Record<string, unknown>;
    };
    expect(body.event).toBe("checkout_completed");
    expect(body.distinct_id).toBe("whop_usr_42");
    expect(body.properties.amount_cents).toBe(3900);
    expect(body.properties.amount_usd).toBe(39);
    expect(body.properties.email).toBeUndefined();
    expect(body.properties.name).toBeUndefined();

    const failingFetch = vi.fn().mockRejectedValue(new Error("network timeout"));
    vi.stubGlobal("fetch", failingFetch);
    await expect(
      capturePostHogServerEvent("checkout_completed", "whop_usr_42", {}, { forceInTest: true }),
    ).resolves.toBeUndefined();
  });

  it("extracts explicit UTMs and maps social/search referrers while ignoring self-referrals", () => {
    const explicit = extractAttributionFromVisit(
      "?utm_source=X&utm_medium=bio&utm_campaign=week13&utm_content=card",
      "https://t.co/abc",
      "/packages",
      "www.galaxysportsedge.com",
    );
    expect(explicit).toMatchObject({
      utm_source: "x",
      utm_medium: "bio",
      utm_campaign: "week13",
      utm_content: "card",
      referrer_host: "t.co",
      landing_path: "/packages",
      attributed_via_referrer: false,
    });

    expect(
      extractAttributionFromVisit("", "https://t.co/xyz", "/ev", "galaxysportsedge.com"),
    ).toMatchObject({
      utm_source: "x",
      utm_medium: "social",
      attributed_via_referrer: true,
    });

    expect(
      extractAttributionFromVisit("", "https://l.instagram.com/", "/links"),
    ).toMatchObject({
      utm_source: "instagram",
      utm_medium: "social",
    });

    expect(
      extractAttributionFromVisit("", "https://vm.tiktok.com/ZM/", "/links"),
    ).toMatchObject({
      utm_source: "tiktok",
      utm_medium: "social",
    });

    expect(
      extractAttributionFromVisit("", "https://www.google.com/search?q=gse", "/record"),
    ).toMatchObject({
      utm_source: "google",
      utm_medium: "organic",
    });

    expect(
      extractAttributionFromVisit("", "https://www.galaxysportsedge.com/ev", "/packages"),
    ).toBeNull();

    expect(
      buildUtmUrl("/packages#sunday-full-slate-pack", {
        source: "x",
        medium: "bio_hub",
        campaign: "week13",
        content: "card",
      }),
    ).toBe("/packages?utm_source=x&utm_medium=bio_hub&utm_campaign=week13&utm_content=card#sunday-full-slate-pack");
  });

  it("keeps /links public in middleware route checks", () => {
    expect(isPublicStorefrontOrPreviewRoute("/links")).toBe(true);
    expect(isPublicStorefrontOrPreviewRoute("/links/x")).toBe(true);
  });

  it("awaits zero-PII PostHog checkout_completed with revenue on POST /api/v2/webhooks/whop", async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: true });
    vi.stubGlobal("fetch", fetchMock);
    vi.stubEnv("NODE_ENV", "development");
    vi.stubEnv("WHOP_WEBHOOK_SECRET", "ws_test_literal_secret_v2");

    const { POST } = await import("@/app/api/v2/webhooks/whop/route");

    const webhookId = "msg_v2_posthog_revenue_001";
    const nowSec = Math.floor(Date.now() / 1000);
    const rawBody = JSON.stringify({
      id: webhookId,
      type: "payment.succeeded",
      api_version: "v1",
      api_version_date: "2026-08-14",
      timestamp: String(nowSec),
      account_id: "acct_whop_live",
      data: {
        id: "pay_whop_999",
        plan_id: "plan_38ybjdK4BU88I",
        amount: 3900,
        currency: "usd",
        user: {
          id: "usr_whop_public_77",
          email: "buyer-private@example.com",
        },
        metadata: {
          gse_pack_slug: "season-membership",
        },
      },
    });
    const sig = crypto
      .createHmac("sha256", Buffer.from("ws_test_literal_secret_v2", "utf8"))
      .update(`${webhookId}.${nowSec}.${rawBody}`, "utf8")
      .digest("base64");

    const req = new Request("https://www.galaxysportsedge.com/api/v2/webhooks/whop", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "webhook-id": webhookId,
        "webhook-timestamp": String(nowSec),
        "webhook-signature": `v1,${sig}`,
      },
      body: rawBody,
    });

    const res = await POST(req);
    expect(res.status).toBe(200);
    expect(ledgerMock).toHaveBeenCalledTimes(1);
    expect(fetchMock).toHaveBeenCalledTimes(1);

    const [, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    const captured = JSON.parse(String(init.body)) as {
      event: string;
      distinct_id: string;
      properties: Record<string, unknown>;
    };
    expect(captured.event).toBe("checkout_completed");
    expect(captured.distinct_id).toBe("usr_whop_public_77");
    expect(captured.distinct_id).not.toContain("@");
    expect(captured.properties).toMatchObject({
      provider: "whop_v2",
      package_slug: "season-membership",
      amount_cents: 3900,
      amount_usd: 39,
      currency: "usd",
      event_id: webhookId,
    });
  });
});
