"use client";

import React, { useState } from "react";
import Link from "next/link";
import { capturePostHogEvent } from "@/lib/telemetry/posthog-client";

export interface OfferEmailCaptureBarProps {
  readonly surface: string;
  readonly className?: string;
}

/**
 * Single-field offer-driven email capture wired to POST /api/email-capture.
 * Concrete value framing (injury alerts + SHARP20 offer + live +EV drops),
 * >=44px touch targets, accessible labels, zero percentages, zero em-dashes.
 */
export function OfferEmailCaptureBar({
  surface,
  className = "",
}: OfferEmailCaptureBarProps): JSX.Element {
  const [email, setEmail] = useState("");
  const [consented, setConsented] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [captured, setCaptured] = useState(false);

  const emailId = `offer-email-${surface}`;
  const consentId = `offer-consent-${surface}`;

  async function handleSubmit(e: React.FormEvent<HTMLFormElement>): Promise<void> {
    e.preventDefault();
    setErrorMsg(null);

    const trimmed = email.trim().toLowerCase();
    if (!trimmed || !trimmed.includes("@") || !trimmed.includes(".")) {
      setErrorMsg("Enter a valid email address to receive alerts and offers.");
      return;
    }
    if (!consented) {
      setErrorMsg("Please check the consent box so we can send alerts and offer notices.");
      return;
    }

    setSubmitting(true);
    capturePostHogEvent("offer_email_submitted", { surface });

    try {
      const res = await fetch("/api/email-capture", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: trimmed }),
      });
      const data = (await res.json().catch(() => null)) as
        | { ok?: boolean; error?: string }
        | null;

      if (!res.ok || !data?.ok) {
        setErrorMsg(data?.error || "Could not save your email right now. Please try again.");
        setSubmitting(false);
        return;
      }

      capturePostHogEvent("offer_email_captured", { surface });
      setCaptured(true);
      setEmail("");
    } catch {
      setErrorMsg("Network error while saving your email. Please try again.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section
      data-testid={`offer-email-capture-bar-${surface}`}
      aria-label="Week 13 Injury Alerts and Offer Sign-Up"
      className={`w-full rounded-[14px] border border-mineral-hi bg-eclipse p-5 text-ion-white sm:p-6 ${className}`.trim()}
    >
      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div className="max-w-xl">
          <p className="font-mono text-[13px] font-semibold uppercase tracking-[0.14em] text-plasma-text">
            Pre-Inactives Alerts &amp; Instant Offer Access
          </p>
          <p className="mt-1.5 text-sm font-medium leading-6 text-ion-white sm:text-base">
            Get Week 13 pre-inactives injury alerts + instant{" "}
            <strong className="text-caution">SHARP20</strong> ($23.20 Standard Pack; Credit-Back
            excluded) &amp; live +EV drop notifications.
          </p>
        </div>

        {captured ? (
          <div
            role="status"
            aria-live="polite"
            className="flex flex-col gap-2 rounded-[10px] border border-signal/50 bg-obsidian px-4 py-3.5 text-sm text-ion-white lg:max-w-md"
          >
            <p className="font-semibold text-signal-soft">
              You are on the Week 13 alert list.
            </p>
            <p className="text-[13px] leading-5 text-ion-1">
              Use code <strong className="text-caution">SHARP20</strong> at checkout on Standard
              Packs ($23.20) &amp; Pro/Elite Memberships (Credit-Back excluded), or inspect free
              live edges now.
            </p>
            <div className="mt-1 flex flex-wrap gap-3 text-[13px] font-semibold">
              <Link
                href="/packages#sunday-full-slate-pack"
                className="inline-flex min-h-[44px] items-center text-signal-soft underline underline-offset-4 hover:text-ion-white"
              >
                Open Sunday Packs ($23.20 Std / $39 CB) -&gt;
              </Link>
              <Link
                href="/ev"
                className="inline-flex min-h-[44px] items-center text-ion-white underline underline-offset-4 hover:text-signal-soft"
              >
                Open Free /ev Scanner -&gt;
              </Link>
            </div>
          </div>
        ) : (
          <form onSubmit={handleSubmit} noValidate className="w-full max-w-xl space-y-3">
            <div className="flex flex-col gap-2.5 sm:flex-row">
              <label htmlFor={emailId} className="sr-only">
                Email address for Week 13 injury alerts and SHARP20 offer
              </label>
              <input
                id={emailId}
                name="email"
                type="email"
                autoComplete="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@domain.com"
                className="min-h-[48px] flex-1 rounded-md border border-mineral-hi bg-obsidian px-4 py-2.5 text-sm text-ion-white placeholder:text-ion-2 focus:border-signal focus:outline-none focus:ring-2 focus:ring-signal/40"
              />
              <button
                type="submit"
                disabled={submitting}
                className="inline-flex min-h-[48px] shrink-0 items-center justify-center rounded-md bg-plasma px-5 py-2.5 font-numerals text-[13px] font-bold uppercase tracking-[0.12em] text-plasma-ink transition-[background-color,border-color,color] duration-[180ms] ease-[cubic-bezier(0.22,1,0.36,1)] hover:bg-plasma-glow focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-plasma focus-visible:ring-offset-2 focus-visible:ring-offset-eclipse disabled:cursor-not-allowed disabled:opacity-60"
              >
                {submitting ? "Sending..." : "Get Alerts + SHARP20"}
              </button>
            </div>

            <label
              htmlFor={consentId}
              className="flex min-h-[44px] cursor-pointer items-start gap-3 py-1 text-[13px] leading-5 text-ion-1"
            >
              <input
                id={consentId}
                name="offerConsent"
                type="checkbox"
                checked={consented}
                onChange={(e) => setConsented(e.target.checked)}
                className="mt-0.5 h-5 w-5 shrink-0 rounded border-mineral-hi bg-obsidian accent-plasma"
              />
              <span>
                Yes, email me Week 13 pre-inactives injury alerts, SHARP20 Standard Pack offers, and
                live +EV scanner notifications. Unsubscribe anytime.
              </span>
            </label>

            {errorMsg ? (
              <p role="alert" aria-live="polite" className="text-[13px] font-medium text-alert">
                {errorMsg}
              </p>
            ) : null}
          </form>
        )}
      </div>
    </section>
  );
}
