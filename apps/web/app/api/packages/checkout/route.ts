import { createHash, randomUUID } from "node:crypto";
import { NextResponse } from "next/server";
import Stripe from "stripe";
import { db, requireDurableWriteStore } from "@sports/db";
import {
  CheckoutAttemptIdError,
  CheckoutAttemptUnresolvedError,
  CheckoutIntentConflictError,
  bindCheckoutSessionToAttempt,
  claimCheckoutAttemptForStripeRequest,
  computeRequestFingerprint,
  currentCheckoutCommercialParams,
  getOrCreateCheckoutAttempt,
  recordCheckoutAttemptOutcome,
  type CheckoutAttemptDb,
  type CheckoutAttemptRecord,
} from "@/lib/billing/checkout-attempt";
import {
  classifyStripeSessionCreateError,
  transitionForOutcome,
} from "@/lib/billing/stripe-outcome";
import {
  reconcileOneCheckoutAttempt,
  type CheckoutAttemptRepairDb,
  type RepairableCheckoutAttempt,
} from "@/lib/billing/checkout-attempt-repair";
import { stripeCheckoutSessionLookup } from "@/lib/stripe";
import {
  getPackageBySlug,
  buildStripePackageCheckoutPayload,
} from "@/lib/packages/catalog";
import { resolveStorefrontPackCopy } from "@/lib/packages/slate-aware-copy";
import {
  SEASON_MEMBERSHIP_SLUG,
  MEMBERSHIP_PLANS,
  type MembershipPlanId,
  getSingleSlateOffer,
  isSingleSlateOfferSlug,
  resolveWhopCheckoutUrl,
  singleSlateCheckoutAvailability,
  membershipCheckoutAvailability,
} from "@/lib/packages/two-door-offers";
import { isPackWindowOpen } from "@/lib/packages/current-slate-meta";
import { getStage5GateStatus } from "@/lib/packages/stage5-gate";
import { trackConversionFunnelEvent } from "@/lib/packages/member-delivery";
import { clientIp } from "@/lib/api/rate-limit";

const CANONICAL_ORIGIN = "https://www.galaxysportsedge.com";
const ALLOWED_ORIGINS = new Set([
  "https://www.galaxysportsedge.com",
  "https://galaxysportsedge.com",
]);

function parseAllowedOrigin(raw: string | null): string | null {
  if (!raw) return null;
  try {
    const parsed = new URL(raw);
    if (ALLOWED_ORIGINS.has(parsed.origin)) return parsed.origin;
    if (
      process.env.NODE_ENV !== "production" &&
      (parsed.hostname === "localhost" || parsed.hostname === "127.0.0.1") &&
      (parsed.protocol === "http:" || parsed.protocol === "https:")
    ) {
      return parsed.origin;
    }
  } catch {
    // Ignore malformed origin or host headers
  }
  return null;
}

function buildCorsHeaders(req: Request): Record<string, string> {
  const allowedOrigin = parseAllowedOrigin(req.headers.get("origin")) ?? CANONICAL_ORIGIN;
  return {
    "Access-Control-Allow-Origin": allowedOrigin,
    Vary: "Origin",
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
  };
}

function resolveSafeOrigin(req: Request): string {
  const candidates = [
    req.headers.get("origin"),
    (() => {
      const host = req.headers.get("x-forwarded-host") || req.headers.get("host");
      if (!host) return null;
      const proto =
        req.headers.get("x-forwarded-proto") ||
        (host.startsWith("localhost") ? "http" : "https");
      return `${proto}://${host}`;
    })(),
  ];
  for (const raw of candidates) {
    const allowed = parseAllowedOrigin(raw);
    if (allowed) return allowed;
  }
  return CANONICAL_ORIGIN;
}

const CHECKOUT_RATE_WINDOW_MS = 60_000;
const CHECKOUT_RATE_MAX_REQUESTS = 20;
const CHECKOUT_RATE_MAX_TRACKED_IPS = 2_000;
const checkoutRateHits = new Map<string, number[]>();

function isCheckoutRateLimited(ip: string, now = Date.now()): boolean {
  const cutoff = now - CHECKOUT_RATE_WINDOW_MS;
  if (checkoutRateHits.size >= CHECKOUT_RATE_MAX_TRACKED_IPS && !checkoutRateHits.has(ip)) {
    for (const [key, timestamps] of checkoutRateHits) {
      if (timestamps.every((ts) => ts <= cutoff)) {
        checkoutRateHits.delete(key);
      }
    }
    while (checkoutRateHits.size >= CHECKOUT_RATE_MAX_TRACKED_IPS) {
      const oldestKey = checkoutRateHits.keys().next().value;
      if (oldestKey === undefined) break;
      checkoutRateHits.delete(oldestKey);
    }
  }

  const existing = checkoutRateHits.get(ip);
  const recent = existing ? existing.filter((ts) => ts > cutoff) : [];
  if (recent.length >= CHECKOUT_RATE_MAX_REQUESTS) {
    checkoutRateHits.delete(ip);
    checkoutRateHits.set(ip, recent);
    return true;
  }
  recent.push(now);
  checkoutRateHits.delete(ip);
  checkoutRateHits.set(ip, recent);
  return false;
}

const SINGLE_SLATE_SLUG_ALIASES: Record<string, string> = {
  "tonight-nfl-primetime-card": "primetime-showdown-pack",
  "nfl-thanksgiving-week12": "thanksgiving-5game-pack",
  "sunday-standard": "sunday-full-slate-pack",
  "sunday-credit-back": "sunday-full-slate-pack",
};

const MEMBERSHIP_SLUG_ALIAS_PLAN: Record<string, MembershipPlanId> = {
  "gse-pro": "founding-monthly",
  "gse-pro-founding": "founding-monthly",
  "gse-pro-monthly": "founding-monthly",
  "pro": "founding-monthly",
  "pro-monthly": "founding-monthly",
  "gse-elite": "standard-monthly",
  "gse-elite-monthly": "standard-monthly",
  "elite": "standard-monthly",
  "elite-monthly": "standard-monthly",
  "gse-pro-rest-of-season": "rest-of-season",
  "rest-of-season": "rest-of-season",
  "ros": "rest-of-season",
};

const NORMALIZED_MEMBERSHIP_PLAN_ALIASES: Record<string, MembershipPlanId> = {
  "monthly": "founding-monthly",
  "founding-monthly": "founding-monthly",
  "standard-monthly": "standard-monthly",
  "annual": "rest-of-season",
  "rest-of-season": "rest-of-season",
};

export async function OPTIONS(req: Request) {
  return new NextResponse(null, { status: 204, headers: buildCorsHeaders(req) });
}

export async function GET(req: Request) {
  const { searchParams } = new URL(req.url);
  const corsHeaders = buildCorsHeaders(req);

  // Read-only storefront status: Stage-5 gate + Whop configuration booleans.
  // Never exposes checkout URLs or keys; used to render honest disabled states.
  if (searchParams.get("action") === "status") {
    const gate = await getStage5GateStatus();
    return NextResponse.json(
      {
        checkoutEnabled: gate.checkoutEnabled,
        officialPlayCount: gate.officialPlayCount,
        reason: gate.reason,
        evaluatedAt: gate.evaluatedAt,
        singleSlateOffers: singleSlateCheckoutAvailability(),
        membershipPlans: membershipCheckoutAvailability(),
      },
      { headers: corsHeaders },
    );
  }

  // Read-only Whop checkout URL redirects (zero DB or Stripe writes).
  // Legacy Stripe session creation MUST use POST, never GET (CF-32).
  const packageSlug = searchParams.get("packageSlug") || searchParams.get("package") || searchParams.get("slug") || "";
  const normalizedSlug = packageSlug.trim().toLowerCase();
  const rawCreditBack = searchParams.get("creditBack") === "true" || searchParams.get("creditBack") === "1";
  const creditBack = rawCreditBack || normalizedSlug === "sunday-credit-back";
  const rawPlan = searchParams.get("plan") || searchParams.get("planId") || undefined;
  const plan = rawPlan && rawPlan.trim() ? rawPlan.trim() : undefined;
  const origin = resolveSafeOrigin(req);

  if (
    normalizedSlug === "open-field-pass" ||
    normalizedSlug === "free-proof-room" ||
    normalizedSlug === "free-war-room"
  ) {
    const freeProofUrl =
      resolveWhopCheckoutUrl("WHOP_CHECKOUT_FREE_PROOF_ROOM") ??
      "https://whop.com/checkout/plan_vrJX4trKVp9Qs";
    return NextResponse.redirect(freeProofUrl, 303);
  }

  if (packageSlug === SEASON_MEMBERSHIP_SLUG || normalizedSlug in MEMBERSHIP_SLUG_ALIAS_PLAN) {
    const resolvedPlan =
      (plan ? NORMALIZED_MEMBERSHIP_PLAN_ALIASES[plan.toLowerCase()] ?? plan : undefined) ??
      MEMBERSHIP_SLUG_ALIAS_PLAN[normalizedSlug];
    return handleMembershipCheckout({
      plan: resolvedPlan,
      isFormSubmit: true,
      origin,
      corsHeaders,
    });
  }

  const resolvedSingleSlateSlug = SINGLE_SLATE_SLUG_ALIASES[normalizedSlug] ?? packageSlug;
  if (isSingleSlateOfferSlug(resolvedSingleSlateSlug)) {
    return handleSingleSlateCheckout({
      packageSlug: resolvedSingleSlateSlug,
      creditBack,
      isFormSubmit: true,
      origin,
      corsHeaders,
    });
  }

  return NextResponse.json(
    {
      error: "Method not allowed. Use POST /api/packages/checkout to create a session, or GET ?action=status for availability.",
    },
    {
      status: 405,
      headers: {
        ...corsHeaders,
        Allow: "GET, POST, OPTIONS",
      },
    },
  );
}

export async function POST(req: Request) {
  const corsHeaders = buildCorsHeaders(req);
  const ip = clientIp(req) || "anon";
  if (isCheckoutRateLimited(ip)) {
    return NextResponse.json(
      { error: "Too many checkout requests. Please wait a minute and try again." },
      { status: 429, headers: { ...corsHeaders, "Retry-After": "60" } },
    );
  }

  try {
    const contentType = req.headers.get("content-type") || "";
    const isFormSubmit =
      contentType.includes("application/x-www-form-urlencoded") ||
      contentType.includes("multipart/form-data");

    let packageSlug: string | undefined;
    let creditBack = false;
    let email: string | undefined;
    let returnToStorefront = false;
    let plan: string | undefined;
    let clientIntentId: string | null = req.headers.get("x-client-intent-id")?.trim() || null;

    if (isFormSubmit) {
      const formData = await req.formData().catch(() => null);
      if (formData) {
        packageSlug = String(formData.get("packageSlug") || "");
        const gVal = String(formData.get("creditBack") || "false");
        creditBack = gVal === "true" || gVal === "1";
        const rVal = String(formData.get("returnToStorefront") || "false");
        returnToStorefront = rVal === "true" || rVal === "1";
        const eVal = formData.get("email");
        email = typeof eVal === "string" && eVal.trim() ? eVal.trim() : undefined;
        const pVal = formData.get("plan") || formData.get("planId");
        plan = typeof pVal === "string" && pVal.trim() ? pVal.trim() : undefined;
        const cVal = formData.get("clientIntentId");
        if (typeof cVal === "string" && cVal.trim()) clientIntentId = cVal.trim();
      }
    } else {
      const body = await req.json().catch(() => ({}));
      packageSlug = body.packageSlug;
      creditBack = Boolean(body.creditBack);
      returnToStorefront = Boolean(body.returnToStorefront);
      email = typeof body.email === "string" ? body.email : undefined;
      const rawPlan = body.plan ?? body.planId;
      plan = typeof rawPlan === "string" && rawPlan.trim() ? rawPlan.trim() : undefined;
      if (typeof body.clientIntentId === "string" && body.clientIntentId.trim()) {
        clientIntentId = body.clientIntentId.trim();
      }
    }

    if (!packageSlug || typeof packageSlug !== "string") {
      return NextResponse.json(
        { error: "Missing or invalid 'packageSlug'" },
        { status: 400, headers: corsHeaders },
      );
    }
    const normalizedSlug = packageSlug.trim().toLowerCase();
    const resolvedCreditBack = creditBack || normalizedSlug === "sunday-credit-back";
    void trackConversionFunnelEvent("checkout_started", {
      packageSlug,
      creditBack: resolvedCreditBack,
      plan,
    });

    const origin = resolveSafeOrigin(req);

    // -- Free Proof Room ($0 Open Field Whop door) --
    if (
      normalizedSlug === "open-field-pass" ||
      normalizedSlug === "free-proof-room" ||
      normalizedSlug === "free-war-room"
    ) {
      const freeProofUrl =
        resolveWhopCheckoutUrl("WHOP_CHECKOUT_FREE_PROOF_ROOM") ??
        "https://whop.com/checkout/plan_vrJX4trKVp9Qs";
      if (isFormSubmit) {
        return NextResponse.redirect(freeProofUrl, 303);
      }
      return NextResponse.json(
        {
          checkoutEnabled: true,
          provider: "whop",
          url: freeProofUrl,
          offerSlug: "free-proof-room",
          tier: "free",
        },
        { headers: corsHeaders },
      );
    }

    // -- New two-door offers: Stage-5 gate + Whop only. Never Stripe, never a
    //    mock success. Legacy slugs below keep the existing Stripe path. --
    const resolvedSingleSlateSlug = SINGLE_SLATE_SLUG_ALIASES[normalizedSlug] ?? packageSlug;

    if (packageSlug === SEASON_MEMBERSHIP_SLUG || normalizedSlug in MEMBERSHIP_SLUG_ALIAS_PLAN) {
      const resolvedPlan =
        (plan ? NORMALIZED_MEMBERSHIP_PLAN_ALIASES[plan.trim().toLowerCase()] ?? plan : undefined) ??
        MEMBERSHIP_SLUG_ALIAS_PLAN[normalizedSlug];
      return handleMembershipCheckout({
        plan: resolvedPlan,
        isFormSubmit,
        origin,
        corsHeaders,
      });
    }
    if (isSingleSlateOfferSlug(resolvedSingleSlateSlug)) {
      return handleSingleSlateCheckout({
        packageSlug: resolvedSingleSlateSlug,
        creditBack: resolvedCreditBack,
        isFormSubmit,
        origin,
        corsHeaders,
      });
    }

    const pkg = getPackageBySlug(packageSlug);
    if (!pkg) {
      return NextResponse.json(
        { error: `Package with slug '${packageSlug}' not found in catalog.` },
        { status: 404, headers: corsHeaders },
      );
    }

    if (pkg.forSale === false) {
      if (isFormSubmit) {
        return NextResponse.redirect(
          `${origin}/packages?checkout=closed#${pkg.slug}`,
          303,
        );
      }
      return NextResponse.json(
        {
          checkoutEnabled: false,
          error: `Package '${pkg.slug}' is closed and no longer for sale.`,
          reason: "This slate window is final and closed. Active Thanksgiving, Sunday, and Pro passes remain open.",
        },
        { status: 410, headers: corsHeaders },
      );
    }

    const isProd = process.env.NODE_ENV === "production";
    if (isProd && pkg.includesProps) {
      const stage5Gate = await getStage5GateStatus();
      if (!stage5Gate.checkoutEnabled) {
        if (isFormSubmit) {
          return NextResponse.redirect(
            `${origin}/packages?checkout=closed#${pkg.slug}`,
            303,
          );
        }
        return NextResponse.json(
          {
            checkoutEnabled: false,
            officialPlayCount: stage5Gate.officialPlayCount,
            error: "Stage-5 gate is closed; prop-bearing pack checkout is paused on PASS.",
            reason: stage5Gate.reason,
          },
          { status: 503, headers: corsHeaders },
        );
      }
    }

    const resolvedPkg = resolveStorefrontPackCopy(pkg);
    const payload = buildStripePackageCheckoutPayload(
      resolvedPkg,
      Boolean(creditBack),
      typeof email === "string" ? email : undefined,
      origin,
      returnToStorefront,
    );

    const stripeKey = process.env.STRIPE_SECRET_KEY;

    if (!stripeKey || stripeKey.startsWith("sk_test_dummy")) {
      if (isProd) {
        return NextResponse.json(
          { error: "Live Stripe checkout is initializing. Please try again momentarily or unlock via Whop." },
          { status: 503, headers: corsHeaders },
        );
      }
      // In offline / test / dev mode without live Stripe credentials, generate deterministic mock session
      const mockSessionId = `cs_test_mock_${pkg.slug}_${Date.now()}`;
      const mockUrl = returnToStorefront
        ? `${origin}/packages?unlocked=1&package=${pkg.slug}&session_id=${mockSessionId}#${pkg.slug}`
        : `${origin}/packages/${pkg.slug}?session_id=${mockSessionId}`;
      if (isFormSubmit) {
        return NextResponse.redirect(mockUrl, 303);
      }
      return NextResponse.json(
        {
          sessionId: mockSessionId,
          url: mockUrl,
          stripeProductId: pkg.stripeProductId,
          stripePriceId: pkg.stripePriceId,
          mode: "mock",
          payload,
        },
        { headers: corsHeaders },
      );
    }

    const subjectUserId = payload.customer_email || `pkg_ip:${ip}`;
    const commercialParams = {
      ...currentCheckoutCommercialParams({
        userId: subjectUserId,
        tier: "PRO",
        interval: "one_time",
        priceId: pkg.stripePriceId || pkg.slug,
        currency: "usd",
      }),
      promotionPolicy: (creditBack ? "codes-allowed" : "none") as "codes-allowed" | "none",
      termsVersion: "packages-v1",
    };
    const requestFingerprint = computeRequestFingerprint(commercialParams);

    let attempt: CheckoutAttemptRecord | null = null;
    try {
      if (isProd) {
        requireDurableWriteStore("stripe-checkout");
      }
      const attemptResult = await getOrCreateCheckoutAttempt(db as unknown as CheckoutAttemptDb, {
        userId: null,
        subjectUserId,
        clientIntentId,
        subjectEmail: payload.customer_email ?? null,
        customerId: null,
        tier: "PRO",
        interval: "one_time",
        priceId: pkg.stripePriceId || pkg.slug,
        currency: "usd",
        requestFingerprint,
        reconcileUnresolved: (unresolved) =>
          reconcileOneCheckoutAttempt(
            {
              db: db as unknown as CheckoutAttemptRepairDb,
              stripeSessions: stripeCheckoutSessionLookup(),
            },
            unresolved as RepairableCheckoutAttempt,
            new Date(),
          ).then(() => undefined),
      });
      attempt = attemptResult.attempt;
      const claimed = await claimCheckoutAttemptForStripeRequest(
        db as unknown as CheckoutAttemptDb,
        attempt.id,
      );
      if (!claimed) {
        return NextResponse.json(
          {
            error: "This checkout is already being started. Please retry in a moment.",
            code: "checkout_attempt_in_progress",
          },
          { status: 409, headers: corsHeaders },
        );
      }
    } catch (attemptErr) {
      if (attemptErr instanceof CheckoutAttemptIdError) {
        return NextResponse.json(
          { error: attemptErr.message, code: attemptErr.kind },
          { status: 400, headers: corsHeaders },
        );
      }
      if (
        attemptErr instanceof CheckoutIntentConflictError ||
        attemptErr instanceof CheckoutAttemptUnresolvedError
      ) {
        return NextResponse.json(
          { error: attemptErr.message, code: attemptErr.kind },
          { status: 409, headers: corsHeaders },
        );
      }
      if (isProd) {
        const errMsg = attemptErr instanceof Error ? attemptErr.message : "unknown";
        console.error(
          `[INCIDENT][packages-checkout] CheckoutAttempt persistence/claim failed in production: ${errMsg}`,
        );
        return NextResponse.json(
          { error: "Checkout persistence is temporarily unavailable. Please try again shortly." },
          { status: 503, headers: corsHeaders },
        );
      }
      // In non-production stub/local dev mode without DATABASE_URL, keep deterministic
      // single-attempt fallback without minting bogus production charges.
      attempt = null;
    }

    try {
      const stripe = new Stripe(stripeKey, {
        apiVersion: "2024-06-20",
      });

      // Always pass inline `price_data` from `buildStripePackageCheckoutPayload`
      // so Stripe Checkout displays active pack details without mutating live
      // Stripe Product or Account objects on every request.
      const stripeSessionCreateParams: Stripe.Checkout.SessionCreateParams = {
        mode: "payment",
        line_items: payload.line_items.map((li) => ({
          price_data: li.price_data,
          quantity: li.quantity,
        })),
        metadata: {
          ...payload.metadata,
          ...(attempt ? { checkoutAttemptId: attempt.id } : {}),
        },
        allow_promotion_codes: true,
        success_url: payload.success_url,
        cancel_url: payload.cancel_url,
        ...(payload.customer_email ? { customer_email: payload.customer_email } : {}),
      };

      const idempotencyWindowBucket = Math.floor(Date.now() / 600_000);
      const idempotencyKey =
        attempt?.stripeIdempotencyKey ??
        (payload.customer_email
          ? `pkg_${createHash("sha256")
              .update(`${pkg.slug}|${creditBack ? 1 : 0}|${payload.customer_email}|${returnToStorefront ? 1 : 0}|${idempotencyWindowBucket}`)
              .digest("hex")
              .slice(0, 32)}`
          : `pkg_${pkg.slug}_${randomUUID()}`);
      const session = await stripe.checkout.sessions.create(
        stripeSessionCreateParams,
        { idempotencyKey },
      );
      if (attempt) {
        const bound = await bindCheckoutSessionToAttempt(
          db as unknown as CheckoutAttemptDb,
          attempt.id,
          session.id,
          null,
        ).catch((bindErr: unknown) => {
          const message = bindErr instanceof Error ? bindErr.message : "unknown";
          console.error(
            `[INCIDENT][packages-checkout] failed to bind session ${session.id} to attempt ` +
              `${attempt.id} -- repair job will reconcile: ${message}`,
          );
          return false;
        });
        if (!bound) {
          console.warn(
            `[packages-checkout] session ${session.id} not bound to attempt ${attempt.id} ` +
              `(repair/webhook reconciliation owns it)`,
          );
        }
      }
      const targetUrl =
        session.url ||
        (returnToStorefront
          ? `${origin}/packages?unlocked=1&package=${pkg.slug}&session_id=${session.id}#${pkg.slug}`
          : `${origin}/packages/${pkg.slug}?session_id=${session.id}`);

      if (isFormSubmit) {
        return NextResponse.redirect(targetUrl, 303);
      }
      return NextResponse.json(
        {
          sessionId: session.id,
          url: targetUrl,
          stripeProductId: pkg.stripeProductId,
          stripePriceId: pkg.stripePriceId,
          ...(attempt ? { checkoutAttemptId: attempt.id } : {}),
        },
        { headers: corsHeaders },
      );
    } catch (stripeErr) {
      const outcomeClass = classifyStripeSessionCreateError(stripeErr);
      const transition = transitionForOutcome(outcomeClass);
      if (attempt) {
        await recordCheckoutAttemptOutcome(db as unknown as CheckoutAttemptDb, attempt.id, {
          status: transition.status,
          releasesActiveKey: transition.releasesActiveKey,
          outcomeClass,
          errorKind: "stripe_session_create_failed",
        }).catch(() => undefined);
      }
      if (isProd) {
        return NextResponse.json(
          {
            error:
              outcomeClass === "AMBIGUOUS_NETWORK_OUTCOME"
                ? "We could not confirm your checkout with the payment provider. It is safe to retry -- you will never be double-charged."
                : "Checkout could not be started. Please try again shortly.",
            code: transition.errorCode,
          },
          { status: transition.httpStatus, headers: corsHeaders },
        );
      }
      if (!isProd && (stripeKey.includes("test") || stripeKey.includes("dummy") || !process.env.CI)) {
        const fallbackSessionId = `cs_test_mock_${pkg.slug}_${Date.now()}`;
        const fallbackUrl = returnToStorefront
          ? `${origin}/packages?unlocked=1&package=${pkg.slug}&session_id=${fallbackSessionId}#${pkg.slug}`
          : `${origin}/packages/${pkg.slug}?session_id=${fallbackSessionId}`;
        if (isFormSubmit) {
          return NextResponse.redirect(fallbackUrl, 303);
        }
        return NextResponse.json(
          {
            sessionId: fallbackSessionId,
            url: fallbackUrl,
            stripeProductId: pkg.stripeProductId,
            stripePriceId: pkg.stripePriceId,
            fallback: true,
            error: stripeErr instanceof Error ? stripeErr.message : "Stripe checkout failed",
          },
          { headers: corsHeaders },
        );
      }
      throw stripeErr;
    }
  } catch (error) {
    return NextResponse.json(
      { error: error instanceof Error ? error.message : "Failed to create checkout session" },
      { status: 400, headers: corsHeaders },
    );
  }
}

// ---------------------------------------------------------------------------
// Two-door offers -- Stage-5 gated, Whop-only checkout
// ---------------------------------------------------------------------------

const WHOP_NOT_CONFIGURED_REASON =
  "Checkout for this offer is not open yet: our payment provider is still being set up. Nothing has been charged, and this page will open for purchase as soon as checkout is ready.";

interface WhopCheckoutContext {
  readonly isFormSubmit: boolean;
  readonly origin: string;
  readonly corsHeaders: Record<string, string>;
}

/**
 * Shared fail-closed responder. Enabled only when the Stage-5 gate reports at
 * least one official play AND a real Whop checkout link is configured.
 */
async function respondWhopCheckout(
  ctx: WhopCheckoutContext & {
    offerSlug: string;
    tier: string;
    envKey: string;
    anchor: string;
    requireStage5Play?: boolean;
  },
): Promise<NextResponse> {
  const gate = await getStage5GateStatus();
  const requireStage5 = ctx.requireStage5Play !== false;
  if (requireStage5 && !gate.checkoutEnabled) {
    if (ctx.isFormSubmit) {
      return NextResponse.redirect(
        `${ctx.origin}/packages?checkout=closed#${ctx.anchor}`,
        303,
      );
    }
    return NextResponse.json(
      {
        checkoutEnabled: false,
        officialPlayCount: gate.officialPlayCount,
        error: gate.reason,
        reason: gate.reason,
      },
      { status: 503, headers: ctx.corsHeaders },
    );
  }

  const url = resolveWhopCheckoutUrl(ctx.envKey);
  if (!url) {
    if (ctx.isFormSubmit) {
      return NextResponse.redirect(
        `${ctx.origin}/packages?checkout=unavailable#${ctx.anchor}`,
        303,
      );
    }
    return NextResponse.json(
      {
        checkoutEnabled: false,
        officialPlayCount: gate.officialPlayCount,
        error: WHOP_NOT_CONFIGURED_REASON,
        reason: "whop_not_configured",
        message: WHOP_NOT_CONFIGURED_REASON,
      },
      { status: 503, headers: ctx.corsHeaders },
    );
  }

  if (ctx.isFormSubmit) {
    return NextResponse.redirect(url, 303);
  }
  return NextResponse.json(
    {
      checkoutEnabled: true,
      provider: "whop",
      url,
      offerSlug: ctx.offerSlug,
      tier: ctx.tier,
      officialPlayCount: gate.officialPlayCount,
    },
    { headers: ctx.corsHeaders },
  );
}

/** Door 1 -- Continuous GSE Pro/Elite Membership (live +EV Scanner, DK DFS & Sniper 5). */
async function handleMembershipCheckout(
  ctx: WhopCheckoutContext & { plan?: string },
): Promise<NextResponse> {
  const planId = (ctx.plan ?? "founding-monthly") as MembershipPlanId;
  const plan = MEMBERSHIP_PLANS.find((p) => p.id === planId);
  if (!plan) {
    return NextResponse.json(
      { error: `Unknown membership plan '${ctx.plan}'.` },
      { status: 400, headers: ctx.corsHeaders },
    );
  }
  return respondWhopCheckout({
    ...ctx,
    offerSlug: SEASON_MEMBERSHIP_SLUG,
    tier: plan.id,
    envKey: plan.whopCheckoutEnv,
    anchor: "season-membership",
    requireStage5Play: false,
  });
}

/** Door 2 -- Single-Slate Packs (standard or credit-back tier). */
async function handleSingleSlateCheckout(
  ctx: WhopCheckoutContext & { packageSlug: string; creditBack: boolean },
): Promise<NextResponse> {
  const offer = getSingleSlateOffer(ctx.packageSlug);
  if (!offer) {
    return NextResponse.json(
      { error: `Package with slug '${ctx.packageSlug}' not found in catalog.` },
      { status: 404, headers: ctx.corsHeaders },
    );
  }
  if (offer.forSale === false || !isPackWindowOpen(offer.windowSlot)) {
    if (ctx.isFormSubmit) {
      return NextResponse.redirect(
        `${ctx.origin}/packages?checkout=closed#${offer.slug}`,
        303,
      );
    }
    const closedReason =
      offer.forSale === false
        ? "This single-slate offer is closed because no plays cleared our pre-kickoff discipline gate."
        : "This single-slate window has kicked off or closed. Active Sunday and Pro passes remain open.";
    return NextResponse.json(
      {
        checkoutEnabled: false,
        officialPlayCount: 0,
        error: closedReason,
        reason: closedReason,
      },
      { status: 503, headers: ctx.corsHeaders },
    );
  }
  const tier = ctx.creditBack ? "credit-back" : "standard";
  const envKey = ctx.creditBack
    ? offer.whopCheckoutEnv.creditBack
    : offer.whopCheckoutEnv.standard;
  return respondWhopCheckout({
    ...ctx,
    offerSlug: offer.slug,
    tier,
    envKey,
    anchor: offer.slug,
  });
}
