"use client";

/**
 * Two-door storefront checkout controls (client).
 *
 * Honesty contract:
 * - Buttons are DISABLED unless the server-side Stage-5 gate reports at least
 *   one official play AND a Whop checkout link is configured for that tier.
 * - A click POSTs to /api/packages/checkout; only a real returned URL navigates.
 * - Disabled / failed states always show a plain-language reason. No fake
 *   success, ever.
 */

import React, { useState } from "react";
import Link from "next/link";
import type { Stage5GateStatus } from "@/lib/packages/stage5-gate";
import type {
  SingleSlatePackOffer,
  MembershipPlanId,
} from "@/lib/packages/two-door-offers";
import { MEMBERSHIP_PLANS } from "@/lib/packages/two-door-offers";
import { isPackWindowOpen } from "@/lib/packages/current-slate-meta";
import {
  capturePostHogCtaClick,
  capturePostHogEvent,
  capturePostHogFunnelEvent,
  capturePostHogMoneyEvent,
} from "@/lib/telemetry/posthog-client";

type CheckoutState = "idle" | "loading" | "error";

function useWhopCheckout() {
  const [state, setState] = useState<CheckoutState>("idle");
  const [message, setMessage] = useState<string | null>(null);

  async function startCheckout(
    payload: Record<string, unknown>,
    telemetryMeta: { packageName?: string; price?: number; week?: number } = {},
  ) {
    setState("loading");
    setMessage(null);
    const pkgSlug = typeof payload.packageSlug === "string" ? payload.packageSlug : "unknown";
    const planId = typeof payload.plan === "string" ? payload.plan : "single-slate";
    capturePostHogFunnelEvent("checkout_initiated", {
      surface: "packages_card",
      package_slug: pkgSlug,
      plan: planId,
      credit_back: payload.creditBack === true,
    });
    capturePostHogMoneyEvent("checkout_started", {
      surface: "packages_card",
      package_name: telemetryMeta.packageName ?? pkgSlug,
      package_slug: pkgSlug,
      plan: planId,
      ...(typeof telemetryMeta.price === "number" ? { price: telemetryMeta.price } : {}),
      ...(typeof telemetryMeta.week === "number" ? { week: telemetryMeta.week } : {}),
      credit_back: payload.creditBack === true,
    });
    capturePostHogCtaClick({
      surface: "packages_card",
      cta_id: `checkout_${pkgSlug}`,
      destination: "/api/packages/checkout",
      variant: planId,
    });
    capturePostHogEvent("checkout_cta_clicked", {
      surface: "packages_card",
      package_slug: typeof payload.packageSlug === "string" ? payload.packageSlug : null,
      plan: typeof payload.plan === "string" ? payload.plan : null,
      credit_back: payload.creditBack === true,
    });
    try {
      const res = await fetch("/api/packages/checkout", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = (await res.json().catch(() => ({}))) as {
        checkoutEnabled?: boolean;
        url?: string;
        reason?: string;
        message?: string;
        error?: string;
      };
      if (res.ok && data.checkoutEnabled && typeof data.url === "string" && data.url) {
        capturePostHogEvent("checkout_redirect_ready", {
          surface: "packages_card",
          package_slug: typeof payload.packageSlug === "string" ? payload.packageSlug : null,
          plan: typeof payload.plan === "string" ? payload.plan : null,
          credit_back: payload.creditBack === true,
        });
        // Real provider URL only - never a mock.
        window.location.assign(data.url);
        return;
      }
      setState("error");
      setMessage(
        data.message ||
          data.reason ||
          data.error ||
          "Checkout is not available right now. Nothing has been charged.",
      );
    } catch {
      setState("error");
      setMessage("We could not reach checkout. Nothing has been charged - please try again.");
    }
  }

  return { state, message, startCheckout };
}

const eyebrow = "font-numerals text-[13px] font-semibold uppercase tracking-[0.12em]";

function DisabledNote({ children }: { children: React.ReactNode }) {
  return (
    <p className="mt-3 border-t border-mineral pt-3 text-sm leading-6 text-ion-1">
      {children}
    </p>
  );
}

/** Free, transparent PASS reasoning shown when no official play cleared Stage 5. */
export function PassReasoningPanel({ slateLabel }: { slateLabel: string }) {
  return (
    <div
      data-testid="pass-reasoning-panel"
      className="pt-2"
    >
      <div className="flex flex-wrap items-center gap-3">
        <span className={`${eyebrow} rounded border border-plasma-text/50 bg-obsidian px-2.5 py-1 text-plasma-text`}>
          Pass | free reasoning
        </span>
        <span className={`${eyebrow} text-ion-2`}>Badge of honor, not a hidden state</span>
      </div>
      <p className="mt-4 font-display text-lg leading-snug text-ion-white">
        No official play cleared our five-stage check for {slateLabel} yet - here&apos;s why we pass.
      </p>
      <ul className="mt-4 space-y-2.5 text-sm leading-6 text-ion-1">
        <li className="flex gap-3">
          <span aria-hidden className="mt-0.5 font-numerals text-plasma-text">01</span>
          Every matchup failed at least one pre-game check: fresh injury news, real price edge, or
          final release safety.
        </li>
        <li className="flex gap-3">
          <span aria-hidden className="mt-0.5 font-numerals text-plasma-text">02</span>
          When oddsmakers already took away the good number, sitting out saves bankroll. We never
          force a pick just to sell a pack.
        </li>
        <li className="flex gap-3">
          <span aria-hidden className="mt-0.5 font-numerals text-plasma-text">03</span>
          Checkout opens only when a play clears all five checks. Reading why we passed stays free
          right here.
        </li>
      </ul>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Door 2 - Single-Slate Pack card
// ---------------------------------------------------------------------------

export interface SingleSlateCardProps {
  offer: SingleSlatePackOffer;
  gate: Stage5GateStatus;
  standardConfigured: boolean;
  creditBackConfigured: boolean;
}

export function SingleSlateCard({
  offer,
  gate,
  standardConfigured,
  creditBackConfigured,
}: SingleSlateCardProps) {
  const isSundayFeatured = offer.slateKey === "sunday-full-slate";
  const [tier, setTier] = useState<"standard" | "credit-back">(
    isSundayFeatured ? "credit-back" : "standard",
  );
  const { state, message, startCheckout } = useWhopCheckout();

  const priceCents = tier === "credit-back" ? offer.creditBackPriceCents : offer.standardPriceCents;
  const tierConfigured = tier === "credit-back" ? creditBackConfigured : standardConfigured;
  const windowOpen = isPackWindowOpen(offer.windowSlot);
  const checkoutOpen = offer.forSale !== false && gate.checkoutEnabled && tierConfigured && windowOpen;
  const slateLabel =
    offer.slateKey === "primetime-showdown"
      ? "this primetime showdown slate"
      : offer.slateKey === "thanksgiving-slate"
        ? "this holiday slate"
        : "this Sunday slate";

  return (
    <article
      id={offer.slug}
      data-testid={`single-slate-card-${offer.slateKey}`}
      className={`flex h-full flex-col rounded-[14px] border bg-eclipse ${
        isSundayFeatured ? "border-mineral-hi border-t-2 border-t-plasma" : "border-mineral"
      }`}
    >
      <header className="border-b border-mineral p-5 sm:p-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className={`${eyebrow} text-plasma-text`}>{offer.badge}</span>
          {isSundayFeatured && (
            <span
              data-testid="sharp20-promo-badge"
              className={`${eyebrow} rounded-md border px-2.5 py-1 ${
                tier === "credit-back"
                  ? "border-signal/50 bg-obsidian text-signal-soft"
                  : "border-caution/50 bg-caution/10 text-caution"
              }`}
            >
              {tier === "credit-back" ? "7-Day Free Replacement" : "Code SHARP20 - $29 -> $23.20"}
            </span>
          )}
        </div>
        <h3 className="mt-2.5 font-display text-2xl leading-[1.08] tracking-[-0.02em] text-ion-white sm:text-3xl">
          {offer.title}
        </h3>
        <p className="mt-1.5 text-sm leading-6 text-ion-1">{offer.subtitle}</p>
      </header>

      <div className="flex flex-1 flex-col p-6">
        {/* Tier selector */}
        <div role="group" aria-label={`Choose a tier for ${offer.title}`} className="grid grid-cols-2 gap-2.5">
          <button
            type="button"
            aria-pressed={tier === "standard"}
            onClick={() => {
              setTier("standard");
              capturePostHogFunnelEvent("package_selected", {
                package_slug: offer.slug,
                tier: "standard",
                price_cents: offer.standardPriceCents,
              });
            }}
            className={`min-h-[56px] rounded-md border px-3.5 py-3 text-left transition-[background-color,border-color,color] duration-[180ms] ease-[cubic-bezier(0.22,1,0.36,1)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-signal focus-visible:ring-offset-2 focus-visible:ring-offset-eclipse ${
              tier === "standard"
                ? "border-signal bg-signal text-signal-ink"
                : "border-mineral-hi bg-obsidian text-ion-1 hover:border-signal/60 hover:text-ion-white"
            }`}
          >
            <span className={`${eyebrow} block`}>Standard</span>
            <span className="mt-1 block font-numerals text-xl font-bold tabular-nums">
              ${(offer.standardPriceCents / 100).toFixed(0)}
            </span>
          </button>
          <button
            type="button"
            aria-pressed={tier === "credit-back"}
            onClick={() => {
              setTier("credit-back");
              capturePostHogFunnelEvent("package_selected", {
                package_slug: offer.slug,
                tier: "credit-back",
                price_cents: offer.creditBackPriceCents,
              });
            }}
            className={`min-h-[56px] rounded-md border px-3.5 py-3 text-left transition-[background-color,border-color,color] duration-[180ms] ease-[cubic-bezier(0.22,1,0.36,1)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-signal focus-visible:ring-offset-2 focus-visible:ring-offset-eclipse ${
              tier === "credit-back"
                ? "border-signal bg-signal text-signal-ink"
                : "border-mineral-hi bg-obsidian text-ion-1 hover:border-signal/60 hover:text-ion-white"
            }`}
          >
            <span className={`${eyebrow} block`}>Credit-Back</span>
            <span className="mt-1 block font-numerals text-xl font-bold tabular-nums">
              ${(offer.creditBackPriceCents / 100).toFixed(0)}
            </span>
          </button>
        </div>

        {/* Plain-language protection terms */}
        <p className="mt-4 border-l-2 border-l-mineral-hi pl-3.5 text-[13px] leading-5 text-ion-1">
          <strong className="text-ion-white">Credit-Back (7 Days):</strong> {offer.protectionCopy}
        </p>

        {/* What's inside */}
        <ul className="mt-5 space-y-2 text-sm leading-6 text-ion-1">
          {offer.highlights.map((h) => (
            <li key={h} className="flex gap-2">
              <span aria-hidden className="font-bold text-signal-soft">-</span>
              <span>{h}</span>
            </li>
          ))}
        </ul>

        {/* PASS-only state: collapsible reasoning so cards stay clean and easy to scan */}
        {!gate.checkoutEnabled && (
          <details className="group mt-4 border-t border-mineral pt-3">
            <summary className="flex min-h-[44px] cursor-pointer list-none select-none items-center justify-between gap-2 py-2 text-sm font-semibold text-ion-white transition-colors hover:text-plasma-text focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-plasma [&::-webkit-details-marker]:hidden">
              <span>Why is single-slate checkout paused right now?</span>
              <svg
                aria-hidden="true"
                viewBox="0 0 16 16"
                fill="none"
                className="h-4 w-4 shrink-0 text-ion-2 transition-transform duration-[180ms] ease-[cubic-bezier(0.22,1,0.36,1)] group-open:rotate-180"
              >
                <path
                  d="M4 6l4 4 4-4"
                  stroke="currentColor"
                  strokeWidth="1.5"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
            </summary>
            <PassReasoningPanel slateLabel={slateLabel} />
          </details>
        )}

        <div className="mt-6 flex-1" />

        {/* Price + action */}
        <div className="border-t border-mineral pt-5">
          <div className="flex items-baseline justify-between gap-3">
            <span className={`${eyebrow} text-ion-2`}>
              One-time - {tier === "credit-back" ? "credit-back tier" : "standard tier"}
            </span>
            <span className="font-numerals text-3xl font-semibold tabular-nums text-ion-white">
              ${(priceCents / 100).toFixed(0)}
            </span>
          </div>

          <button
            type="button"
            disabled={!checkoutOpen || state === "loading"}
            onClick={() =>
              startCheckout(
                { packageSlug: offer.slug, creditBack: tier === "credit-back" },
                { packageName: offer.title, price: priceCents / 100 },
              )
            }
            className={`mt-4 min-h-[48px] w-full rounded-md px-5 py-3 font-numerals text-sm font-bold uppercase tracking-[0.12em] transition-[background-color,border-color,color] duration-[180ms] ease-[cubic-bezier(0.22,1,0.36,1)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-plasma focus-visible:ring-offset-2 focus-visible:ring-offset-eclipse ${
              checkoutOpen
                ? "bg-plasma text-plasma-ink hover:bg-plasma-glow"
                : "cursor-not-allowed border border-mineral-hi bg-obsidian text-ion-2"
            }`}
          >
            {state === "loading"
              ? "Opening checkout..."
              : checkoutOpen
                ? isSundayFeatured && tier === "credit-back"
                  ? "Unlock Sunday Credit-Back - $39"
                  : `Get ${offer.title} - $${(priceCents / 100).toFixed(0)}`
                : gate.checkoutEnabled && (!windowOpen || offer.forSale === false)
                  ? "Slate window closed"
                  : "Paused until plays clear"}
          </button>

          {!gate.checkoutEnabled ? (
            <>
              <DisabledNote>
                Paused until a play clears all five checks - nothing is charged until checkout opens.
              </DisabledNote>
              <Link
                href="/waitlist"
                onClick={() =>
                  capturePostHogEvent("waitlist_cta_clicked", {
                    surface: "packages_paused_door2",
                    package_slug: offer.slug,
                  })
                }
                className="mt-3 inline-flex min-h-[48px] w-full items-center justify-center rounded-md border border-plasma/50 px-4 py-2.5 text-sm font-medium text-plasma transition-colors hover:bg-plasma/10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-plasma focus-visible:ring-offset-2 focus-visible:ring-offset-eclipse"
              >
                Get notified the moment plays clear
              </Link>
            </>
          ) : !tierConfigured ? (
            <DisabledNote>
              Checkout for this tier is not open yet: our payment provider is still being
              set up. Nothing has been charged.
            </DisabledNote>
          ) : !windowOpen || offer.forSale === false ? (
            <DisabledNote>
              This slate window has kicked off or closed. Active Sunday ($29 / $39 Credit-Back)
              and Pro ($39/mo) doors are open.
            </DisabledNote>
          ) : null}

          {state === "error" && message && (
            <p role="alert" className="mt-3 text-sm leading-6 text-plasma-glow">
              {message}
            </p>
          )}
        </div>
      </div>
    </article>
  );
}

// ---------------------------------------------------------------------------
// Door 1 - Season Membership plan buttons
// ---------------------------------------------------------------------------

export interface MembershipPlansProps {
  gate: Stage5GateStatus;
  availability: Readonly<Record<MembershipPlanId, boolean>>;
}

export function MembershipPlans({ gate, availability }: MembershipPlansProps) {
  const { state, message, startCheckout } = useWhopCheckout();
  const [activePlan, setActivePlan] = useState<MembershipPlanId | null>(null);
  const [claimToken, setClaimToken] = useState("");
  const [claimLoading, setClaimLoading] = useState(false);
  const [claimError, setClaimError] = useState<string | null>(null);

  async function handleMembershipClaim(e: React.FormEvent) {
    e.preventDefault();
    const trimmed = claimToken.trim();
    if (!trimmed) {
      setClaimError("Enter your Whop Membership ID (mem_...) to claim access.");
      return;
    }
    setClaimLoading(true);
    setClaimError(null);
    try {
      const res = await fetch("/api/packages/unlock", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "same-origin",
        body: JSON.stringify({
          package: "season-membership",
          whopToken: trimmed,
        }),
      });
      const data = (await res.json().catch(() => ({}))) as {
        unlocked?: boolean;
        error?: string;
      };
      if (res.ok && data.unlocked) {
        window.location.assign("/packages/success?package=season-membership");
        return;
      }
      setClaimError(
        data.error ||
          "We could not verify that Whop Membership ID. Check your mem_... receipt and try again.",
      );
    } catch {
      setClaimError("We could not reach verification right now. Please try again shortly.");
    } finally {
      setClaimLoading(false);
    }
  }

  return (
    <div>
      <div className="grid gap-4 md:grid-cols-3">
        {MEMBERSHIP_PLANS.map((plan) => {
          const configured = availability[plan.id];
          const enabled = configured;
          const isFounding = plan.id === "founding-monthly";
          return (
            <button
              key={plan.id}
              type="button"
              disabled={!enabled || state === "loading"}
              onClick={() => {
                setActivePlan(plan.id);
                capturePostHogFunnelEvent("package_selected", {
                  package_slug: "season-membership",
                  plan: plan.id,
                  price_cents: plan.priceCents,
                });
                startCheckout(
                  { packageSlug: "season-membership", plan: plan.id },
                  { packageName: plan.id, price: plan.priceCents / 100 },
                );
              }}
              className={`min-h-[132px] rounded-[10px] border px-5 py-5 text-left transition-[background-color,border-color,color] duration-[180ms] ease-[cubic-bezier(0.22,1,0.36,1)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-plasma focus-visible:ring-offset-2 focus-visible:ring-offset-eclipse ${
                enabled
                  ? isFounding
                    ? "border-plasma bg-plasma text-plasma-ink hover:bg-plasma-glow"
                    : "border-mineral-hi bg-obsidian text-ion-white hover:border-plasma hover:bg-titanium"
                  : "cursor-not-allowed border-mineral bg-obsidian/50 text-ion-2"
              }`}
            >
              <span className={`${eyebrow} block ${enabled && isFounding ? "text-plasma-ink" : "text-ion-2"}`}>
                {plan.id === "founding-monthly"
                  ? "Pro - Best for most"
                  : plan.id === "standard-monthly"
                    ? "Elite full suite"
                    : "Rest-of-Season + Playoffs"}
              </span>
              <span className="mt-1.5 block font-numerals text-3xl font-semibold tabular-nums">
                ${(plan.priceCents / 100).toFixed(2).replace(/\.00$/, "")}
                {plan.cadence === "monthly" && (
                  <span className="text-sm font-normal">/mo</span>
                )}
              </span>
              <span className={`mt-2 block text-[13px] leading-5 ${enabled && isFounding ? "font-medium text-plasma-ink" : "text-ion-1"}`}>
                {plan.id === "founding-monthly"
                  ? "Live Price Gaps + Galaxy Picks + DraftKings DFS"
                  : plan.id === "standard-monthly"
                    ? "Full Price Gaps + Correlated Slips + 150-Lineup Builder"
                    : "$149 Rest-of-Season one-time through Playoffs"}
              </span>
              {state === "loading" && activePlan === plan.id && (
                <span className="mt-1.5 block text-[13px] font-semibold">Opening checkout...</span>
              )}
            </button>
          );
        })}
      </div>

      {!gate.checkoutEnabled ? (
        <DisabledNote>
          Members get immediate access to Live Price Gaps and DraftKings DFS tools today.
          Single-slate NFL packs stay paused until an upcoming play clears all five checks.
        </DisabledNote>
      ) : (
        <DisabledNote>
          {Object.values(availability).some(Boolean)
            ? "Instant Whop checkout with direct browser unlock and 30-Day Positive-CLV Pledge."
            : "Checkout is not open yet: our payment provider is still being set up. Nothing has been charged."}
        </DisabledNote>
      )}

      {state === "error" && message && (
        <p role="alert" className="mt-3 text-sm leading-6 text-plasma-glow">
          {message}
        </p>
      )}

      <details className="mt-4 border-t border-mineral pt-3">
        <summary className="inline-flex min-h-[48px] cursor-pointer select-none items-center rounded text-sm font-semibold text-ion-white hover:text-plasma focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-plasma">
          Already purchased on Whop? Claim access with your Membership ID
        </summary>
        <form onSubmit={handleMembershipClaim} className="mt-3 flex flex-col gap-3 sm:flex-row sm:items-end">
          <div className="flex-1">
            <label htmlFor="whop-membership-claim-id" className="block text-sm font-medium text-ion-1">
              Whop Membership ID
            </label>
            <input
              id="whop-membership-claim-id"
              type="text"
              value={claimToken}
              onChange={(e) => setClaimToken(e.target.value)}
              placeholder="mem_..."
              autoComplete="off"
              aria-describedby={claimError ? "whop-membership-claim-error" : undefined}
              className="mt-1.5 min-h-[48px] w-full rounded-lg border border-mineral-hi bg-obsidian px-4 text-sm text-ion-white placeholder:text-ion-2 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-plasma"
            />
          </div>
          <button
            type="submit"
            disabled={claimLoading}
            className="min-h-[48px] rounded-lg border border-plasma bg-plasma px-5 py-3 font-numerals text-sm font-semibold uppercase tracking-[0.14em] text-plasma-ink transition-colors hover:bg-plasma-glow focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-plasma disabled:opacity-60"
          >
            {claimLoading ? "Checking..." : "Claim Access"}
          </button>
        </form>
        {claimError && (
          <p id="whop-membership-claim-error" role="alert" className="mt-2.5 text-sm leading-6 text-plasma-glow">
            {claimError}
          </p>
        )}
      </details>
    </div>
  );
}