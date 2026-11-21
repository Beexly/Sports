import { NextRequest, NextResponse } from "next/server";
import { auth } from "@/lib/auth";
import { getStripe, StripeConfigError } from "@/lib/stripe";
import { db, DurableWriteStoreUnavailableError, requireDurableWriteStore } from "@sports/db";
import {
  GSE_ENT_V2_COOKIE_NAME,
  GSE_ENT_V2_TTL_SECONDS,
  signGseEntV2Cookie,
} from "@/lib/auth/gse-ent-v2-cookie";
import {
  isTerminalV2PricingEnabled,
  resolveTerminalV2StripePriceId,
  STRIPE_AUP_SOFTWARE_DESCRIPTOR,
  type TerminalV2Interval,
  type TerminalV2TierId,
} from "@/lib/pricing/terminal-v2-tiers";

/**
 * Embedded Stripe Checkout session confirm-and-unlock endpoint (POST /api/v2/entitlements/confirm-session).
 * Verifies the Checkout.Session server-to-server against Stripe, upserts the subscription idempotently,
 * and mints the signed HttpOnly gse_ent_v2 cookie with zero external checkout redirects.
 */

export async function POST(req: NextRequest): Promise<NextResponse> {
  const session = await auth();
  const body = (await req.json().catch(() => ({}))) as {
    sessionId?: unknown;
    createEmbeddedSession?: unknown;
    tier?: unknown;
    interval?: unknown;
  };

  if (!isTerminalV2PricingEnabled()) {
    return NextResponse.json(
      { error: "Terminal V2 pricing is gated off pending live price provisioning." },
      { status: 503 },
    );
  }

  let stripeClient;
  try {
    stripeClient = getStripe();
  } catch (err) {
    if (err instanceof StripeConfigError) {
      return NextResponse.json({ error: "Stripe is not configured." }, { status: 503 });
    }
    throw err;
  }

  if (body.createEmbeddedSession === true) {
    const tier = body.tier === "GSE_ELITE" ? "GSE_ELITE" : body.tier === "GSE_PRO" ? "GSE_PRO" : null;
    const interval: TerminalV2Interval = body.interval === "year" ? "year" : "month";
    if (!tier) {
      return NextResponse.json({ error: "Invalid paid tier." }, { status: 400 });
    }
    const priceId = resolveTerminalV2StripePriceId(tier, interval);
    if (!priceId) {
      return NextResponse.json(
        { error: `Missing live Stripe price ID for ${tier} (${interval}).` },
        { status: 503 },
      );
    }
    const origin = req.nextUrl.origin;
    const created = await stripeClient.checkout.sessions.create({
      ui_mode: "embedded",
      mode: "subscription",
      line_items: [{ price: priceId, quantity: 1 }],
      return_url: `${origin}/pricing?session_id={CHECKOUT_SESSION_ID}`,
      payment_intent_data: undefined,
      subscription_data: {
        description: STRIPE_AUP_SOFTWARE_DESCRIPTOR,
        metadata: { tier, interval, userId: session?.user?.id ?? "guest" },
      },
      metadata: { tier, interval, userId: session?.user?.id ?? "guest" },
    });
    return NextResponse.json({
      clientSecret: created.client_secret,
      sessionId: created.id,
    });
  }

  const sessionId = typeof body.sessionId === "string" ? body.sessionId.trim() : "";
  if (!sessionId || !sessionId.startsWith("cs_")) {
    return NextResponse.json({ error: "Invalid Stripe checkout sessionId." }, { status: 400 });
  }

  try {
    requireDurableWriteStore("v2-confirm-session");
  } catch (err) {
    if (err instanceof DurableWriteStoreUnavailableError) {
      return NextResponse.json({ error: "Durable store unavailable" }, { status: 503 });
    }
    throw err;
  }

  const checkout = await stripeClient.checkout.sessions.retrieve(sessionId);
  const paid = checkout.payment_status === "paid" || checkout.status === "complete";
  if (!paid) {
    return NextResponse.json({ error: "Checkout session is not paid/complete." }, { status: 402 });
  }

  const resolvedUserId =
    session?.user?.id ||
    (typeof checkout.metadata?.userId === "string" && checkout.metadata.userId !== "guest"
      ? checkout.metadata.userId
      : checkout.customer_details?.email || checkout.id);
  const tier: TerminalV2TierId =
    checkout.metadata?.tier === "GSE_ELITE"
      ? "GSE_ELITE"
      : checkout.metadata?.tier === "GSE_PRO"
        ? "GSE_PRO"
        : "GSE_PRO";
  const interval: TerminalV2Interval = checkout.metadata?.interval === "year" ? "year" : "month";

  if (typeof checkout.customer === "string" && session?.user?.id) {
    await db.subscription.upsert({
      where: { userId: session.user.id },
      update: {
        tier: tier === "GSE_ELITE" ? "ELITE" : "PRO",
        status: "ACTIVE",
        stripeCustomerId: checkout.customer,
        stripeSubscriptionId: typeof checkout.subscription === "string" ? checkout.subscription : null,
        pastDueSince: null,
      },
      create: {
        userId: session.user.id,
        tier: tier === "GSE_ELITE" ? "ELITE" : "PRO",
        status: "ACTIVE",
        stripeCustomerId: checkout.customer,
        stripeSubscriptionId: typeof checkout.subscription === "string" ? checkout.subscription : null,
      },
    });
  }

  const cookieVal = signGseEntV2Cookie({
    userId: resolvedUserId,
    tier,
    interval,
    status: "ACTIVE",
  });

  const res = NextResponse.json({
    unlocked: true,
    tier,
    interval,
    status: "ACTIVE",
  });
  res.cookies.set(GSE_ENT_V2_COOKIE_NAME, cookieVal, {
    httpOnly: true,
    sameSite: "lax",
    secure: process.env.NODE_ENV === "production",
    path: "/",
    maxAge: GSE_ENT_V2_TTL_SECONDS,
  });
  return res;
}
