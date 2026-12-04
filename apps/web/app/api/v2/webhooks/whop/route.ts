import { NextResponse } from "next/server";
import { db } from "@sports/db";
import {
  extractWhopPlanAndProductIds,
  resolveWhopSubscriptionTier,
  WHOP_PLAN_ID_TO_PACK_SLUG,
  WHOP_PRODUCT_ID_TO_PACK_SLUG,
  WHOP_SLUG_ALLOWLIST,
} from "@/lib/integrations/whop-v1-entitlements";
import {
  DISCORD_ROLE_SYNC_QUEUE,
  REVOKED_USERS,
  verifyWhopV2LiteralSecretHmac,
  WHOP_V2_PINNED_API_VERSION_DATE,
} from "@/lib/integrations/whop-v2-webhook";
import {
  recordPurchaseLedgerEntry,
  revokePurchaseLedgerAccess,
} from "@/lib/packages/purchase-ledger";
import { capturePostHogServerEvent } from "@/lib/telemetry/posthog-server";

export async function POST(req: Request): Promise<NextResponse> {
  const rawBody = await req.text();
  const isProd = process.env.NODE_ENV === "production";
  const secret = (process.env.WHOP_WEBHOOK_SECRET || "").trim();
  if (isProd && !secret) {
    return NextResponse.json({ error: "WHOP_WEBHOOK_SECRET not configured" }, { status: 503 });
  }
  const activeSecret = secret || "ws_test_literal_secret_v2";

  const webhookId = req.headers.get("webhook-id");
  const webhookTimestamp = req.headers.get("webhook-timestamp");
  const webhookSignature = req.headers.get("webhook-signature") || req.headers.get("whop-signature");

  let verified;
  try {
    verified = verifyWhopV2LiteralSecretHmac({
      rawBody,
      webhookId,
      webhookTimestamp,
      webhookSignature,
      secret: activeSecret,
    });
  } catch (err) {
    return NextResponse.json(
      { error: err instanceof Error ? err.message : "Invalid whop-signature" },
      { status: 401 },
    );
  }

  if (verified.duplicate) {
    return NextResponse.json({ received: true, duplicate: true, id: webhookId });
  }

  const { envelope } = verified;
  const accountOrCompanyId = envelope.account_id ?? envelope.company_id ?? null;
  const data = (envelope.data ?? {}) as Record<string, unknown>;
  const {
    planId,
    productId,
    buyerEmail: email,
    whopUserId: extractedUserId,
    metadata,
  } = extractWhopPlanAndProductIds(data);
  const userId =
    extractedUserId ||
    (email ? email.trim().toLowerCase() : null) ||
    String(data.id ?? envelope.id);
  // Keep PostHog distinct_id strictly PII-free (never use buyer email).
  const posthogDistinctId = extractedUserId || String(data.id ?? envelope.id);
  const rawSlug =
    (typeof metadata.gse_pack_slug === "string" ? metadata.gse_pack_slug : null) ??
    (planId ? WHOP_PLAN_ID_TO_PACK_SLUG[planId] ?? null : null) ??
    (productId ? WHOP_PRODUCT_ID_TO_PACK_SLUG[productId] ?? null : null);
  const packageSlug =
    rawSlug && (WHOP_SLUG_ALLOWLIST.has(rawSlug) || rawSlug === "open-field-pass")
      ? rawSlug
      : null;
  const mappedTier = packageSlug
    ? resolveWhopSubscriptionTier(planId, productId, metadata, packageSlug)
    : "FREE";

  let nextStatus: "ACTIVE" | "PAST_DUE_GRACE" | "CANCELED" | "REVOKED" | "FREE_IGNORED" | "IGNORED" = "IGNORED";
  if (
    envelope.type === "membership.activated" ||
    envelope.type === "membership.went_valid" ||
    envelope.type === "payment.succeeded"
  ) {
    if (!packageSlug) {
      return NextResponse.json(
        {
          received: true,
          pinnedApiVersionDate: WHOP_V2_PINNED_API_VERSION_DATE,
          accountOrCompanyId,
          eventType: envelope.type,
          planId,
          productId,
          status: "UNMAPPED_PRODUCT_IGNORED",
        },
        { status: 202 },
      );
    }
    if (mappedTier === "FREE" || packageSlug === "free-proof-room" || packageSlug === "open-field-pass") {
      nextStatus = "FREE_IGNORED";
      return NextResponse.json({
        received: true,
        pinnedApiVersionDate: WHOP_V2_PINNED_API_VERSION_DATE,
        accountOrCompanyId,
        eventType: envelope.type,
        packageSlug,
        status: nextStatus,
      });
    }
    nextStatus = "ACTIVE";
    REVOKED_USERS.delete(userId);
    DISCORD_ROLE_SYNC_QUEUE.push({
      userId,
      action: "ADD_ROLE",
      tier: mappedTier,
      enqueuedAt: Date.now(),
    });
    const defaultAmountCents =
      packageSlug === "season-membership" ? 14900 : mappedTier === "ELITE" ? 7900 : 3900;
    const amountCents = Number(data.amount ?? data.final_amount ?? defaultAmountCents) || defaultAmountCents;
    const currency = String(data.currency || "usd");
    await recordPurchaseLedgerEntry({
      sessionId: String(data.id || envelope.id),
      packageSlug,
      customerEmail: email ? email.trim().toLowerCase() : null,
      userId,
      amountCents,
      currency,
      metadata: {
        provider: "whop_v2",
        whopEventId: envelope.id,
        planId: planId ?? "",
        tier: mappedTier,
        discordSyncAction: "ADD_ROLE",
      },
    });
    await capturePostHogServerEvent(
      "checkout_completed",
      posthogDistinctId,
      {
        provider: "whop_v2",
        packageSlug,
        package_slug: packageSlug,
        tier: mappedTier,
        amount_cents: amountCents,
        amount_usd: Number((amountCents / 100).toFixed(2)),
        currency,
        event_type: envelope.type,
        event_id: envelope.id,
      },
    );
    if (email) {
      await db.user
        .findFirst({ where: { email: email.trim().toLowerCase() }, select: { id: true } })
        .then((u) => {
          if (!u?.id) return null;
          return db.subscription.upsert({
            where: { userId: u.id },
            update: { tier: mappedTier, status: "ACTIVE", pastDueSince: null },
            create: {
              userId: u.id,
              stripeCustomerId: `whop:${userId}`,
              tier: mappedTier,
              status: "ACTIVE",
            },
          });
        })
        .catch(() => null);
    }
  } else if (envelope.type === "payment.failed" || envelope.type === "payment.requires_action") {
    nextStatus = "PAST_DUE_GRACE";
    if (email) {
      await db.user
        .findFirst({ where: { email: email.trim().toLowerCase() }, select: { id: true } })
        .then((u) =>
          u?.id
            ? db.subscription.updateMany({
                where: { userId: u.id },
                data: { status: "PAST_DUE", pastDueSince: new Date() },
              })
            : null,
        )
        .catch(() => null);
    }
  } else if (
    (envelope.type === "membership.updated" && data.status === "canceled") ||
    envelope.type === "membership.went_invalid"
  ) {
    nextStatus = "CANCELED";
    REVOKED_USERS.add(userId);
    await revokePurchaseLedgerAccess({ email, userId, sessionId: typeof data.id === "string" ? data.id : null });
    await capturePostHogServerEvent("membership_revoked", posthogDistinctId, {
      provider: "whop_v2",
      status: nextStatus,
      event_type: envelope.type,
      event_id: envelope.id,
    });
    DISCORD_ROLE_SYNC_QUEUE.push({
      userId,
      action: "REMOVE_ROLE",
      tier: "OPEN_FIELD",
      enqueuedAt: Date.now(),
    });
    if (email) {
      await db.user
        .findFirst({ where: { email: email.trim().toLowerCase() }, select: { id: true } })
        .then((u) =>
          u?.id
            ? db.subscription.updateMany({
                where: { userId: u.id },
                data: { tier: "FREE", status: "CANCELED" },
              })
            : null,
        )
        .catch(() => null);
    }
  } else if (envelope.type === "refund.created" || envelope.type === "dispute.created") {
    nextStatus = "REVOKED";
    REVOKED_USERS.add(userId);
    await revokePurchaseLedgerAccess({ email, userId, sessionId: typeof data.id === "string" ? data.id : null });
    await capturePostHogServerEvent("membership_revoked", posthogDistinctId, {
      provider: "whop_v2",
      status: nextStatus,
      event_type: envelope.type,
      event_id: envelope.id,
    });
    DISCORD_ROLE_SYNC_QUEUE.push({
      userId,
      action: "REMOVE_ROLE",
      tier: "OPEN_FIELD",
      enqueuedAt: Date.now(),
    });
    if (email) {
      await db.user
        .findFirst({ where: { email: email.trim().toLowerCase() }, select: { id: true } })
        .then((u) =>
          u?.id
            ? db.subscription.updateMany({
                where: { userId: u.id },
                data: { tier: "FREE", status: "CANCELED" },
              })
            : null,
        )
        .catch(() => null);
    }
  }

  return NextResponse.json({
    received: true,
    pinnedApiVersionDate: WHOP_V2_PINNED_API_VERSION_DATE,
    accountOrCompanyId,
    eventType: envelope.type,
    status: nextStatus,
  });
}
