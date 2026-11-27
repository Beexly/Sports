import crypto from "node:crypto";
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
  recordPurchaseLedgerEntry,
  revokePurchaseLedgerAccess,
} from "@/lib/packages/purchase-ledger";

export const WHOP_V2_PINNED_API_VERSION_DATE = "2026-08-14";

const SEEN_WEBHOOK_IDS = new Set<string>();
const REVOKED_USERS = new Set<string>();
const DISCORD_ROLE_SYNC_QUEUE: Array<{
  userId: string;
  action: "ADD_ROLE" | "REMOVE_ROLE";
  tier: string;
  enqueuedAt: number;
}> = [];

export interface WhopV2Envelope {
  id: string;
  type: string;
  api_version?: string;
  api_version_date?: string | null;
  timestamp: string;
  account_id?: string | null;
  company_id?: string | null;
  data?: Record<string, unknown>;
}

/**
 * Verifies Standard Webhooks HMAC-SHA256 over `${webhookId}.${webhookTimestamp}.${rawBody}`
 * using the LITERAL UTF-8 bytes of the `ws_...` secret (never stripping `ws_` and never base64-decoding).
 */
export function verifyWhopV2LiteralSecretHmac(params: {
  rawBody: string;
  webhookId: string | null;
  webhookTimestamp: string | null;
  webhookSignature: string | null;
  secret: string;
  nowSec?: number;
  toleranceSec?: number;
}): { duplicate: boolean; envelope: WhopV2Envelope } {
  const {
    rawBody,
    webhookId,
    webhookTimestamp,
    webhookSignature,
    secret,
    toleranceSec = 300,
  } = params;
  const nowSec = params.nowSec ?? Math.floor(Date.now() / 1000);

  if (!secret || secret.trim().length < 8) {
    throw new Error("WHOP_WEBHOOK_SECRET is missing or too short");
  }
  if (!webhookId || !webhookTimestamp || !webhookSignature) {
    throw new Error("Missing required Standard Webhooks headers");
  }
  const tsNum = Number(webhookTimestamp);
  if (!Number.isFinite(tsNum) || Math.abs(nowSec - tsNum) > toleranceSec) {
    throw new Error("Webhook timestamp outside 300s replay window");
  }

  const signedPayload = `${webhookId}.${webhookTimestamp}.${rawBody}`;
  const keyCandidates: Buffer[] = [Buffer.from(secret, "utf8")];
  if (secret.startsWith("whsec_")) {
    const decoded = Buffer.from(secret.slice(6), "base64");
    if (decoded.length > 0) {
      keyCandidates.push(decoded);
    }
  }

  const sigTokens = webhookSignature
    .split(" ")
    .map((s) => s.trim())
    .filter((s) => s.startsWith("v1,"));
  if (sigTokens.length === 0) {
    throw new Error("Missing v1, signature");
  }

  let matched = false;
  for (const keyBuf of keyCandidates) {
    const expectedB64 = crypto
      .createHmac("sha256", keyBuf)
      .update(signedPayload, "utf8")
      .digest("base64");
    const expectedBuf = Buffer.from(expectedB64, "utf8");
    for (const tok of sigTokens) {
      const actualBuf = Buffer.from(tok.slice(3), "utf8");
      if (expectedBuf.length === actualBuf.length && crypto.timingSafeEqual(expectedBuf, actualBuf)) {
        matched = true;
        break;
      }
    }
    if (matched) break;
  }
  if (!matched) {
    throw new Error("Invalid Whop webhook signature");
  }

  const envelope = JSON.parse(rawBody) as WhopV2Envelope;
  if (SEEN_WEBHOOK_IDS.has(webhookId)) {
    return { duplicate: true, envelope };
  }
  if (SEEN_WEBHOOK_IDS.size > 5000) {
    const oldest = SEEN_WEBHOOK_IDS.values().next().value;
    if (oldest) SEEN_WEBHOOK_IDS.delete(oldest);
  }
  SEEN_WEBHOOK_IDS.add(webhookId);
  return { duplicate: false, envelope };
}

export function isUserRevokedInMemoryV2(userId: string): boolean {
  return REVOKED_USERS.has(userId);
}

export function drainDiscordRoleQueueBatch(maxPer5Sec = 4) {
  return DISCORD_ROLE_SYNC_QUEUE.splice(0, maxPer5Sec);
}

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
    await recordPurchaseLedgerEntry({
      sessionId: String(data.id || envelope.id),
      packageSlug,
      customerEmail: email ? email.trim().toLowerCase() : null,
      userId,
      amountCents,
      currency: String(data.currency || "usd"),
      metadata: {
        provider: "whop_v2",
        whopEventId: envelope.id,
        planId: planId ?? "",
        tier: mappedTier,
        discordSyncAction: "ADD_ROLE",
      },
    });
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
