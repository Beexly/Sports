import { NextResponse } from "next/server";
import { db } from "@sports/db";
import { verifyWhopWebhookSignature } from "@/lib/integrations/whop";
import {
  mapWhopEventToGseEntitlement,
  resolveWhopSubscriptionTier,
  verifyWhopStandardWebhook,
  WHOP_PLAN_ID_TO_PACK_SLUG,
  WHOP_PRODUCT_ID_TO_PACK_SLUG,
  WHOP_SLUG_ALLOWLIST,
} from "@/lib/integrations/whop-v1-entitlements";
import {
  recordPurchaseLedgerEntry,
  revokePurchaseLedgerAccess,
} from "@/lib/packages/purchase-ledger";
import { capturePostHogServerEvent } from "@/lib/telemetry/posthog-server";

export async function POST(req: Request) {
  try {
    const rawBody = await req.text();
    const webhookId = req.headers.get("webhook-id");
    const webhookTs = req.headers.get("webhook-timestamp");
    const webhookSig = req.headers.get("webhook-signature");
    const isStandardWebhookV1 = Boolean(webhookId && webhookTs && webhookSig);

    const signature =
      req.headers.get("whop-signature") ||
      req.headers.get("x-whop-signature") ||
      webhookSig;

    const isProd = process.env.NODE_ENV === "production";
    const configuredSecret = (process.env.WHOP_WEBHOOK_SECRET || "").trim();

    if (isProd && !configuredSecret) {
      return NextResponse.json(
        { error: "Whop webhook secret not configured." },
        { status: 500 },
      );
    }

    const webhookSecret = configuredSecret || "whop_whsec_test_secret";

    if (isStandardWebhookV1 && (isProd || configuredSecret)) {
      try {
        const { duplicate, envelope } = verifyWhopStandardWebhook({
          rawBody,
          headers: {
            "webhook-id": webhookId ?? undefined,
            "webhook-timestamp": webhookTs ?? undefined,
            "webhook-signature": webhookSig ?? undefined,
          },
          secret: webhookSecret,
        });
        if (duplicate) {
          return NextResponse.json({ received: true, status: "duplicate_ignored", id: envelope.id });
        }
        const decision = mapWhopEventToGseEntitlement(envelope);
        if (decision.action === "GRANT" && decision.gsePackSlug && decision.gsePackSlug !== "free-proof-room" && decision.subscriptionTier !== "FREE") {
          const dataObj = (envelope.data ?? {}) as Record<string, unknown>;
          const rawAmt = Number(dataObj.amount ?? dataObj.final_amount ?? 0);
          const defaultAmt =
            decision.gsePackSlug === "season-membership"
              ? 14900
              : decision.subscriptionTier === "ELITE"
                ? 7900
                : decision.entitlementType === "MONTHLY_SUBSCRIPTION"
                  ? 3900
                  : decision.gsePackSlug === "primetime-showdown-pack"
                    ? 900
                    : decision.gsePackSlug === "thanksgiving-5game-pack"
                      ? 1400
                      : 2900;
          const amountCents = rawAmt > 0 ? rawAmt : defaultAmt;
          await recordPurchaseLedgerEntry({
            sessionId: String(decision.whopPaymentOrMembershipId || envelope.id),
            packageSlug: decision.gsePackSlug,
            customerEmail: decision.buyerEmail,
            userId: decision.whopUserId,
            amountCents,
            currency: "usd",
            metadata: {
              provider: "whop_v1",
              whopEventId: envelope.id,
              entitlementType: decision.entitlementType,
              subscriptionTier: decision.subscriptionTier,
              receiptSha256: decision.receiptSha256,
            },
          });
          await capturePostHogServerEvent(
            "checkout_completed",
            String(decision.whopUserId || decision.whopPaymentOrMembershipId || envelope.id),
            {
              provider: "whop_v1",
              packageSlug: decision.gsePackSlug,
              package_slug: decision.gsePackSlug,
              tier: decision.subscriptionTier,
              plan: decision.entitlementType,
              amount_cents: amountCents,
              amount_usd: Number((amountCents / 100).toFixed(2)),
              currency: "usd",
              event_id: envelope.id,
            },
          );
          if (
            (decision.entitlementType === "MONTHLY_SUBSCRIPTION" ||
              decision.gsePackSlug === "season-membership") &&
            decision.buyerEmail
          ) {
            try {
              const existingUser = await db.user.findFirst({
                where: { email: decision.buyerEmail.trim().toLowerCase() },
                select: { id: true },
              });
              if (existingUser?.id) {
                await db.subscription.upsert({
                  where: { userId: existingUser.id },
                  update: { tier: decision.subscriptionTier, status: "ACTIVE", pastDueSince: null },
                  create: {
                    userId: existingUser.id,
                    stripeCustomerId: `whop:${decision.whopUserId || existingUser.id}`,
                    tier: decision.subscriptionTier,
                    status: "ACTIVE",
                  },
                });
              }
            } catch {
              // Purchase ledger entry above already grants entitlement via resolvePackEntitlementTier.
            }
          }
        } else if (decision.action === "REVOKE") {
          await revokePurchaseLedgerAccess({
            email: decision.buyerEmail,
            userId: decision.whopUserId,
            sessionId: decision.whopPaymentOrMembershipId,
          });
          await capturePostHogServerEvent(
            "membership_revoked",
            String(decision.whopUserId || decision.whopPaymentOrMembershipId || envelope.id),
            {
              provider: "whop_v1",
              action: decision.action,
              event_id: envelope.id,
            },
          );
          if (decision.buyerEmail) {
            try {
              const existingUser = await db.user.findFirst({
                where: { email: decision.buyerEmail.trim().toLowerCase() },
                select: { id: true },
              });
              if (existingUser?.id) {
                await db.subscription.updateMany({
                  where: { userId: existingUser.id },
                  data: { tier: "FREE", status: "CANCELED" },
                });
              }
            } catch {
              // Ledger revocation above already cleared access.
            }
          }
        }
        return NextResponse.json({
          received: true,
          status: "accepted",
          action: decision.action,
          gsePackSlug: decision.gsePackSlug,
          receiptSha256: decision.receiptSha256,
        });
      } catch (sigErr) {
        return NextResponse.json(
          { error: sigErr instanceof Error ? sigErr.message : "Invalid Whop v1 signature." },
          { status: 401 },
        );
      }
    }

    // Fail closed when signature verification fails in production (or whenever configured).
    if (isProd || configuredSecret) {
      const isValid = verifyWhopWebhookSignature(rawBody, signature, webhookSecret);
      if (!isValid) {
        return NextResponse.json(
          { error: "Invalid Whop webhook signature." },
          { status: 401 },
        );
      }
    }

    const payload = JSON.parse(rawBody || "{}");
    const action = payload.action || payload.type || payload.event || "unknown";
    const data = payload.data || payload;

    switch (action) {
      case "payment.succeeded": {
        const userId = data.user_id || data.user?.id || null;
        const email = data.email || data.user?.email || null;
        const planId = data.plan_id || data.plan?.id || null;
        const productId = data.product_id || data.product?.id || "unknown_product";
        const rawSlug =
          data.metadata?.gse_pack_slug ||
          data.metadata?.packageSlug ||
          data.metadata?.slug ||
          data.product?.slug ||
          (planId ? WHOP_PLAN_ID_TO_PACK_SLUG[String(planId)] : undefined) ||
          (productId ? WHOP_PRODUCT_ID_TO_PACK_SLUG[String(productId)] : undefined) ||
          null;
        const packageSlug =
          rawSlug && WHOP_SLUG_ALLOWLIST.has(String(rawSlug)) ? String(rawSlug) : null;
        if (!packageSlug) {
          return NextResponse.json(
            {
              received: true,
              action: "unmapped_product_ignored",
              productId,
              planId,
            },
            { status: 202 },
          );
        }
        const resolvedTier = resolveWhopSubscriptionTier(
          planId ? String(planId) : null,
          productId ? String(productId) : null,
          (data.metadata as Record<string, unknown>) || {},
          packageSlug,
        );
        if (packageSlug === "free-proof-room" || resolvedTier === "FREE") {
          return NextResponse.json({
            received: true,
            action: "free_preview_ignored",
            packageSlug,
          });
        }
        const amountCents = Number(data.amount ?? data.final_amount ?? 0) || 0;
        const paymentId = String(data.id || data.payment_id || `whop_${Date.now()}`);

        await recordPurchaseLedgerEntry({
          sessionId: paymentId,
          packageSlug: String(packageSlug),
          customerEmail: typeof email === "string" ? email : null,
          userId: typeof userId === "string" ? userId : null,
          amountCents,
          currency: String(data.currency || "usd"),
          metadata: { provider: "whop", productId: String(productId), planId: String(planId ?? "") },
        });
        await capturePostHogServerEvent(
          "checkout_completed",
          String(userId || paymentId),
          {
            provider: "whop",
            packageSlug: String(packageSlug),
            package_slug: String(packageSlug),
            tier: resolvedTier,
            amount_cents: amountCents,
            amount_usd: Number((amountCents / 100).toFixed(2)),
            currency: String(data.currency || "usd"),
            event_id: paymentId,
          },
        );

        return NextResponse.json({
          received: true,
          action: "payment.unlocked",
          userId: userId || "guest",
          email: email || "unknown@example.com",
          productId,
          packageSlug,
          amountCents,
          unlockedAt: new Date().toISOString(),
        });
      }

      case "membership.activated":
      case "membership.went_valid": {
        const membershipId = String(data.id || data.membership_id || `whop_mem_${Date.now()}`);
        const userId = data.user_id || data.user?.id || null;
        const email = typeof (data.email || data.user?.email) === "string"
          ? String(data.email || data.user?.email).trim().toLowerCase()
          : null;
        const planId = data.plan_id || data.plan?.id || null;
        const productId = data.product_id || data.product?.id || null;
        const rawSlug =
          data.metadata?.gse_pack_slug ||
          data.metadata?.packageSlug ||
          (planId ? WHOP_PLAN_ID_TO_PACK_SLUG[String(planId)] : undefined) ||
          (productId ? WHOP_PRODUCT_ID_TO_PACK_SLUG[String(productId)] : undefined) ||
          null;
        const packageSlug =
          rawSlug && WHOP_SLUG_ALLOWLIST.has(String(rawSlug)) ? String(rawSlug) : null;
        if (!packageSlug) {
          return NextResponse.json(
            {
              received: true,
              action: "unmapped_product_ignored",
              membershipId,
              planId,
              productId,
            },
            { status: 202 },
          );
        }
        const resolvedTier = resolveWhopSubscriptionTier(
          planId ? String(planId) : null,
          productId ? String(productId) : null,
          (data.metadata as Record<string, unknown>) || {},
          packageSlug,
        );
        if (packageSlug === "free-proof-room" || resolvedTier === "FREE") {
          return NextResponse.json({
            received: true,
            action: "free_membership_ignored",
            membershipId,
          });
        }
        const amountCents = Number(data.amount ?? data.final_amount ?? (resolvedTier === "ELITE" ? 7900 : 3900)) || 3900;

        await recordPurchaseLedgerEntry({
          sessionId: membershipId,
          packageSlug,
          customerEmail: email,
          userId: typeof userId === "string" ? userId : null,
          amountCents,
          currency: String(data.currency || "usd"),
          metadata: { provider: "whop_membership", action, planId: String(planId ?? ""), subscriptionTier: resolvedTier },
        });
        await capturePostHogServerEvent(
          "checkout_completed",
          String(userId || membershipId),
          {
            provider: "whop_membership",
            packageSlug,
            package_slug: packageSlug,
            tier: resolvedTier,
            amount_cents: amountCents,
            amount_usd: Number((amountCents / 100).toFixed(2)),
            currency: String(data.currency || "usd"),
            event_id: membershipId,
          },
        );

        if (email) {
          await db.user
            .findFirst({ where: { email }, select: { id: true } })
            .then((u) => {
              if (!u?.id) return null;
              return db.subscription.upsert({
                where: { userId: u.id },
                update: { tier: resolvedTier, status: "ACTIVE", pastDueSince: null },
                create: {
                  userId: u.id,
                  stripeCustomerId: `whop:${typeof userId === "string" ? userId : u.id}`,
                  tier: resolvedTier,
                  status: "ACTIVE",
                },
              });
            })
            .catch(() => null);
        }

        return NextResponse.json({
          received: true,
          action: "membership.granted",
          membershipId,
          userId,
          planId,
          status: "active",
        });
      }

      case "refund.created":
      case "dispute.created":
      case "membership.went_invalid": {
        const userId = typeof (data.user_id || data.user?.id) === "string" ? String(data.user_id || data.user?.id) : null;
        const email = typeof (data.email || data.user?.email) === "string"
          ? String(data.email || data.user?.email).trim().toLowerCase()
          : null;
        const sessionId = typeof data.id === "string" ? data.id : null;
        await revokePurchaseLedgerAccess({ email, userId, sessionId });
        await capturePostHogServerEvent(
          "membership_revoked",
          String(userId || sessionId || `whop_${action}`),
          { provider: "whop", action },
        );
        if (email) {
          await db.user
            .findFirst({ where: { email }, select: { id: true } })
            .then((u) =>
              u?.id
                ? db.subscription.updateMany({ where: { userId: u.id }, data: { tier: "FREE", status: "CANCELED" } })
                : null,
            )
            .catch(() => null);
        }
        return NextResponse.json({ received: true, action: "membership.revoked", email });
      }

      default: {
        return NextResponse.json({
          received: true,
          action: `ignored_${action}`,
        });
      }
    }
  } catch (error) {
    return NextResponse.json(
      { error: error instanceof Error ? error.message : "Failed to process Whop webhook" },
      { status: 400 },
    );
  }
}
